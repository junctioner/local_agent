# WP04 Task Intake Service — Initial Registration Contract

Status: initial implementation slice, Windows validation required.

## Scope

This slice accepts CLEA Task Protocol 1.0 requests and registers the first immutable TaskRevision. It is a persistence boundary only. It does not evaluate policy, authorize, issue capability tokens, create execution attempts, dispatch executors, or run commands.

## Atomic write boundary

One SQLite write Unit of Work owns all effects for one intake request:

1. Validate the untrusted payload through `TaskRequestFactory`.
2. Append the appropriate audit event group.
3. For a new task, insert `tasks`, immutable `task_revisions`, and the initial `task_state_projection`.
4. For a conflicting task ID, insert an immutable `task_conflicts` row.
5. Commit once, after all writes succeed.

The Unit of Work is never committed by repositories. Any exception before commit rolls back database and audit writes together.

## First registration

For a valid, previously unseen task ID:

- Insert `tasks.current_revision = 1`.
- Insert `task_revisions` with the TaskRevision Digest v1 in `task_digest`, the exact composite contract string in `schema_version`, canonical payload JSON, and source type.
- Append `task.received` followed by `task.schema_validated` in one `task_intake` audit transaction.
- Initialize `task_state_projection` to `RECEIVED`, anchored to the `task.received` event.
- Do not create authorization, token, attempt, result, or evidence records.

## Replay and conflict behavior

For an existing task ID:

- Exact match means equal TaskRevision digest, equal composite schema version, and byte-identical canonical payload. Return `duplicate`; do not create a new revision. Append `task.received` and `task.duplicate_received(digest_match=true)`.
- Different digest means task ID conflict. Preserve the original task and revision; insert a `task_conflicts` row; append `task.received` and `task.duplicate_received(digest_match=false)` with rejection outcome and `TASK_ID_CONFLICT`.
- Equal digest but different schema version or canonical payload is treated as an integrity contradiction. Preserve the original and record `TASK_DIGEST_COLLISION`; do not silently accept it.

The current event catalog has no separate task-conflict event schema. The existing `task.duplicate_received` schema is used for the received task-ID collision and carries the explicit `digest_match` discriminator.

## Invalid request behavior

A TaskRequestFactory validation failure appends one `task.validation_failed` event with the stable reason code and redacted JSON Pointer field path. No task or revision row is created.

## Identifiers and time

Transaction IDs, event IDs, and host session IDs are host-generated. The request ID is the host-generated audit transaction ID for this intake operation. Event occurrence and recording timestamps use the injected host clock.

## Deferred work

- Subsequent immutable task revision creation requires a separately defined revision workflow and is not implemented in this slice.
- The existing projection reducer currently handles the five-event token-consumption group only. Initial `RECEIVED` projection creation is performed inside this same atomic intake transaction and is not yet part of a general replay/rebuild reducer.
- Native Host transport wiring remains separate; this service is not yet called from the legacy monolithic `TaskStore`.
- No execution path is enabled.
