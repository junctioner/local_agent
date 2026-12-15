# WP02 Legacy TaskStore Semantic Import Contract Gap

> **Retired historical note:** This document records an abandoned prior-schema import design. WP02 now supports fresh/empty database creation only. Nothing in this document is a current requirement, supported behavior, runnable migration, or release acceptance criterion. See `B-02-WP02-FRESH-ONLY-SCHEMA-DECISION.md`.

- Status: `RETIRED / HISTORICAL ONLY / NOT IMPLEMENTED`
- Branch: `design/clea-v1-b01-ddl`
- Date: 2026-12-15
- Scope: the remaining semantic gap after the exact SQLite 3.37.0 schema-only legacy v1→v6 path passed.

## 1. Verified source and target facts

The supported legacy TaskStore v0 source is exactly the three-table fingerprint:

`a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`

Its source columns are:
- `tasks(task_id,payload_json,payload_sha256,status,created_at,updated_at)`
- `task_conflicts(conflict_key,task_id,attempted_sha256,detected_at)`
- `task_results(task_id,result_id,result_json,result_sha256,recorded_at)`

The candidate v2 import:
- creates canonical `tasks` with `current_revision=1`;
- creates `task_revisions` with the original payload/digest and `source_type='legacy_migration'`;
- imports task conflict facts;
- retains old results in the read-only `legacy_task_results` snapshot and does not promote them to canonical Results;
- preserves original source rows as read-only snapshots.

Exact SQLite 3.37.0 run [49463822063](https://github.com/junctioner/local_agent/actions/runs/49463822063) passes the complete six-version **schema-only** legacy path. The final schema-only fingerprint is:

`759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`

The intermediate fingerprint chain is recorded in `sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md` §2.1.

## 2. Why the legacy profile is not yet runnable

The schema-only path intentionally leaves:
- `audit_events` empty;
- `task_state_projection` empty.

WP02's reconciled contract requires each imported logical task to have a migration-observation `task.received` Audit Event and a `RECEIVED` task-state Projection. This is not permission to recreate historical authorization, execution, result-verification, or side-effect events.

The authoritative M2.9.6 `task.received` contract requires:
- envelope references: `task_id`, `request_revision`;
- payload: `request_id`, `task_digest`, `source_type`;
- `outcome='accepted'`;
- `source_type='legacy_migration'` is explicitly allowed.

The legacy source schema contains no `request_id` field. The v2 import creates revision 1 but cannot recover the original transport request identity. Therefore the following mapping must not be silently invented:

**G-LEGACY-01 is resolved** by the M2.9.6 §3.2.1 Legacy TaskStore Migration Request Identity Addendum. Host allocates a fresh typed `RequestId` through `IdGenerator.new_request_id()` for each imported task. This ID identifies the migration observation, not the original historical request. It is never derived from task_id, digest, conflict key or timestamp. The event remains explicitly tagged `source_type='legacy_migration'`; original legacy timestamps remain on the imported task/revision, while the migration event uses the Host migration time.

The additive Host Port/adapter implementation is committed in `IdGenerator.new_request_id()` and `SecureIdGenerator.new_request_id()`. Both dedicated tests passed in exact SQLite 3.37.0 run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126), as part of the 301-test B-01 suite.

## 3. Event and Projection rules already explicit

- `task.received` is the authoritative task-intake event; it is the only task-state fact that may be created from the available legacy payload and digest.
- The imported revision is revision 1 and has `source_type='legacy_migration'`.
- `task_state_projection` must reference the actual `task.received` event ID, its sequence number, task ID and request revision through the v5 composite FK.
- The initial projection state is `RECEIVED`; do not map the legacy `tasks.status` value into a guessed modern state or synthesize unobserved state transitions.
- Legacy `task_results` remain forensic snapshots; do not synthesize `result.received`, verification, or completion events from them.
- No authorization, confirmation, capability token, execution attempt, idempotency claim, process start/stop, or external side-effect event may be invented.
- Event envelope/payload validation, canonical JCS bytes, event hash, transaction ordinal, sequence allocation, audit transaction, ledger-head advancement and Projection reduction must follow WP03. A SQL-only INSERT that bypasses the EventStore contract is not acceptable.
- `transaction_purpose='schema_migration'` is in the WP03 allowlist. This does not authorize ordinary application writes to masquerade as schema migrations.

## 4. Required implementation boundary

The legacy v1→v6 semantic path should be a separate source-profile execution strategy:

1. Detect the exact three-table source fingerprint before any mutation.
2. Apply the v1 legacy rename + baseline bundle and v2 task/revision/conflict import in their migration transactions.
3. Reconcile source/target row counts, primary-key sets and payload digests in Host code.
4. At v5, after Audit Event and Projection tables exist, use the WP03 EventStore/TransactionCoordinator contract to append one `task.received` migration-observation event per imported task and create the matching `RECEIVED` Projection.
5. Update audit transaction metadata, event sequence/hash head and schema migration ledger atomically in the same v5 migration UoW.
6. Verify every projection checkpoint FK, event payload association, event chain, migration ledger and source snapshot.
7. Publish a legacy Manifest v2 profile only after the semantic path and exact-runtime file-backed tests pass.

The migration must be idempotent at the whole-version boundary. On a COMMIT error, read-only inspection must classify complete committed state, unchanged prior state, or unknown state; never retry blindly.

## 5. Explicit non-decisions

G-LEGACY-01 is now resolved, but the legacy profile remains non-runnable until the event/projection implementation is complete:
- allocate one Host-owned RequestId per imported task using `IdGenerator.new_request_id()`;
- keep the event explicitly marked `source_type='legacy_migration'`; never claim the ID is the original transport request;
- do not publish the legacy source profile as runnable in `manifest-wp02-candidate-v2.json` until EventStore/Projection integration and full tests pass;
- do not use SQL-only INSERTs that bypass EventStore or create synthetic events solely to satisfy an FK;
- do not treat the schema-only fingerprint chain as proof of semantic legacy import.

## 6. Acceptance tests

- exact legacy source fingerprint accepted; any unknown/partial source rejected before mutation;
- migration request IDs are Host-generated, unique, and explicitly tagged as migration observations (once the contract is frozen);
- every imported task has exactly one `task.received` event and one `RECEIVED` Projection;
- every event has a valid canonical payload, transaction group, sequence and hash chain;
- event and Projection rows, audit transaction, ledger head and v5 migration ledger commit or rollback together;
- legacy task/conflict/result snapshots remain read-only and byte/digest consistent;
- no historical result, authorization, execution or side-effect events are fabricated;
- exact SQLite 3.37.0 full legacy v1→v6 file-backed run passes all integrity and fingerprint checks.



## 7. Request identity rule resolution

M2.9.6 §3.2.1 now authoritatively specifies the Host-generated migration-observation RequestId. The Host Port and secure generator expose `new_request_id()`; the source legacy row is not claimed to contain or recover that ID.

The remaining work is implementation, not an unresolved request identity decision: use the new Host-generated ID in the `task.received` event, append it through WP03 EventStore under `transaction_purpose='schema_migration'`, and update the `RECEIVED` Projection in the same v5 migration UoW.


The latest verification run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126) passed 301 B-01 tests and 99 WP02 tests. The RequestId contract and generator are verified. Only the EventStore/TransactionCoordinator and Projection implementation remains for the legacy semantic path.


## 8. Superseded by the detailed contract-gap register

This early gap note is retained as history. Its RequestId resolution remains valid, but its event-payload summary is incomplete because M2.9.2 §6.4 requires legacy created_at_utc to be retained in the task.received payload while strict task.received@1 does not declare that property. Use [B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md) as the current authoritative WP02 gap register for LEG-01 through LEG-07.


## 8. Final contract closure

The former unresolved legacy receipt payload and Projection timestamp rules are now closed by:
- M2.9.6 §3.2.2 — `task.received@2`, conditional `legacy_created_at_utc`, Host actor/source, batch occurrence time, and event-time Projection semantics;
- M2.10.8 §12.1 — EventStore/Reducer and active v5 UoW mapping;
- WP02 Legacy task.received Event / RECEIVED Projection Contract Gap §7 — consolidated acceptance boundary.

Current event registry totals: 70 event types / 78 event_type@version schemas; 62@v1 + 8@v2 current write versions; 8 historical v1 validators remain read-only.

The remaining work is implementation and verification, not unresolved contract design:
1. after the WP03 stage gate is met, implement task.received@2 through EventSchemaRegistry/TransactionCoordinator;
2. integrate it with the active v5 migration UoW and build the RECEIVED Projection through the Reducer;
3. verify exact one-to-one task/event/Projection coverage, digest/source reconciliation, transaction group, hash head and Ledger state;
4. publish a legacy source profile only after exact SQLite 3.37.0 file-backed success.

Until then, legacy TaskStore v0 remains schema-only and the legacy Manifest profile remains non-runnable.
