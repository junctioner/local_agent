# WP01 PR01 — C05-F02 TaskRevision Duplicate and Atomic Revision Write Closure

- Date: 2026-12-16
- Status: **F02 CLOSED — PROJECT DESIGN**
- Scope: `UNIQUE(task_id, task_digest)`, duplicate classification, revision allocation, transactional ordering and integrity mismatch behavior.
- Related decisions: C-01 digest, C-02 exact read/error semantics, C-03/F01 ContractVersion registry.
- Implementation status: NOT IMPLEMENTED; no DDL, runtime, adapter, test or CI evidence is claimed.

## 1. Normative decision

Retain the M2.9.2 constraints:
- `PRIMARY KEY (task_id, request_revision)`;
- `UNIQUE (task_id, task_digest)`;
- immutable TaskRevision rows (no UPDATE/DELETE).

The revision model is content-and-contract based. An identical canonical payload under the same complete registered ContractVersion is a duplicate of the existing immutable revision, not a new revision. A changed payload or a different registered contract produces a different digest and may create a new revision, subject to the aggregate's other invariants.

This decision adopts the F02 recommendation as the project's technical design decision under the single-developer workflow. Earlier clause approval, reviewer and separate implementation-authorization language in the historical F02 record is superseded.

## 2. Duplicate identity predicate

A candidate is a duplicate only when all of the following facts match:
1. exact `task_id`;
2. exact 64-character lowercase `task_digest`;
3. exact canonical payload UTF-8 bytes;
4. exact persisted opaque ContractVersion selector;
5. exact resolved tuple of Task Protocol schema, canonicalization profile and digest profile;
6. exact envelope construction and digest algorithm selected by that registry entry.

The digest alone is not sufficient proof of duplicate identity. If the digest matches but any other fact differs, classify it as a persisted integrity contradiction, not as a duplicate. Never overwrite, repair, reinterpret or silently select one side.

A different `task_id` with the same digest is allowed because uniqueness is task-scoped.

## 3. Required write transaction algorithm

TaskRevision insertion and revision allocation occur inside the existing business Unit of Work and one SQLite write transaction. The write transaction MUST acquire SQLite's writer reservation before reading the current revision or checking duplicate identity (the selected SQLite transaction mode is `BEGIN IMMEDIATE` for this operation).

Ordered algorithm:

1. Before opening the write transaction, validate the untrusted Task Protocol request, produce exact canonical payload UTF-8 bytes, resolve the exact registered ContractVersion, and compute the candidate digest. No persistence side effect occurs in this stage.
2. Begin the business UoW write transaction using `BEGIN IMMEDIATE`.
3. Load/validate the TaskRecord and its current revision under this transaction.
4. Query by exact `(task_id, task_digest)` using the existing unique index.
5. If a row exists, load all seven persisted TaskRevision fields and apply the complete duplicate identity predicate in §2.
   - If all facts match: return/reference that existing immutable revision with an explicit duplicate/no-op outcome. Do not allocate a revision; do not update `current_revision`; do not insert a revision, conflict, event or projection row; do not modify the existing row.
   - If any fact differs: abort the transaction and raise a typed integrity failure. Do not report duplicate and do not write a second row.
6. If no digest row exists, allocate `request_revision = current_revision + 1` (or 1 for a new aggregate) while still holding the writer reservation.
7. Insert the immutable TaskRevision, update TaskRecord.current_revision, append the required `task.received` or `task.revision_created` event as applicable, and update the event-derived projection in the same UoW transaction.
8. Commit once all aggregate, event and projection invariants pass. Any failure rolls back the complete write set.

No revision ordinal is reserved outside the transaction. No event or projection mutation may precede duplicate classification.

## 4. Concurrency and constraint handling

SQLite serializes writers. Acquiring `BEGIN IMMEDIATE` before reading `current_revision` and the duplicate index prevents two cooperating Host writers from both observing the same pre-insert state and allocating the same next revision.

The UNIQUE constraint remains the final database guard, not the primary duplicate-classification algorithm.

If an unexpected uniqueness/primary-key constraint failure occurs:
- do not catch all `IntegrityError` values and convert them to duplicate success;
- roll back the complete write transaction;
- if a defensive re-read is needed, perform it in a fresh read UoW and apply the full duplicate predicate;
- return duplicate only if the exact existing row satisfies every §2 predicate;
- otherwise preserve the failure as a persistence/integrity error;
- foreign-key, trigger, CHECK, unrelated UNIQUE and other constraint failures must never be translated to duplicate success.

The implementation must test two concurrent submissions of the same task/content/contract and prove one immutable revision is persisted, one outcome is duplicate, and no duplicate event/projection is created. It must also test concurrent different-content submissions and prove distinct monotonic revision ordinals with consistent current_revision.

## 5. Changed content, changed contract and conflict boundaries

| Candidate condition | Required result |
|---|---|
| Same task, same payload bytes, same complete ContractVersion, same digest | Duplicate/no-op; return existing revision |
| Same task, changed payload, same ContractVersion, different digest | Create next revision |
| Same task, same payload, different registered ContractVersion and different digest | Create next contract-bound revision |
| Same task and digest but payload bytes differ | Integrity contradiction; fail closed; no write |
| Same task and digest but ContractVersion/descriptor differs | Integrity contradiction; fail closed; no write |
| Same task and request_revision already exists with a different digest | Revision identity conflict; never replace |
| Different task, same digest | Allowed |

Content duplication is independent of Native Messaging `request_id` replay detection and the separate idempotency-key/attempt scope. A content duplicate is not evidence of authorization, policy approval, token issuance, or execution eligibility.

A content duplicate is a successful no-op, not a business conflict. It does not create a TaskConflict row or a TaskRevision-created event. This document does not add a new event type or ReasonCode. A digest/payload/contract mismatch is an integrity failure, not a normal content conflict; it must not be forced into an unrelated TaskConflict reason code. If a future audit requirement needs a durable integrity-incident record, that requires an explicit event/schema and ReasonCode decision before implementation.

## 6. Error taxonomy boundary

- A normal exact duplicate is not an error.
- A persisted-row mismatch is a typed integrity failure and must fail closed.
- A pre-existing request/revision identity collision remains a revision identity conflict.
- C-02 read identifiers are not reused as write-side error identifiers. In particular, `TASK_REVISION_READ_IDENTITY_CONFLICT` and `TASK_REVISION_READ_CONTRACT_UNSUPPORTED` remain read-side classifications.
- No new public error code is invented here. The write-side safe error mapping must use an existing authoritative write taxonomy or be resolved in a separate error-catalogue decision before implementation.

## 7. C-01 / C-02 / C-03 integration

- C-01 digest is over the complete four-member JCS envelope; `task_id` and `request_revision` remain excluded.
- C-02 exact read remains keyed by `(task_id, request_revision)`; valid absence remains distinct from a corrupt/unsupported persisted row.
- C-03/F01 resolves the opaque ContractVersion selector by exact immutable registry lookup. Duplicate comparison uses the resolved descriptor and exact selector; it does not parse or infer components.
- The same payload under a different registered contract is digest-distinct because the envelope binds the contract identifiers.

## 8. Acceptance criteria

Implementation must provide:
1. duplicate exact-match tests over all seven persisted fields and envelope descriptor;
2. negative tests for same digest with different payload bytes, selector, tuple or envelope facts;
3. no-op tests proving no new revision, current_revision update, event, projection or TaskConflict row on duplicate;
4. transaction rollback tests proving no partial aggregate/event/projection write;
5. concurrent same-content and concurrent different-content writer tests under the exact supported SQLite runtime;
6. constraint-classification tests proving unrelated integrity errors are not swallowed as duplicate success;
7. tests proving a different task may persist the same digest;
8. tests proving duplicate content does not bypass policy, authorization, idempotency-key or execution gates.

## 9. Closure

**F02 design is CLOSED.** The schema constraints, duplicate predicate, transaction algorithm, concurrency behavior and error-taxonomy boundary are selected. Implementation and exact SQLite-version evidence remain required engineering acceptance work. This decision does not close F05 byte round-trip or F08/F20 legacy migration lineage.

No runtime code, DDL, migration, adapter, test, CI, credential or Executor state was changed.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
