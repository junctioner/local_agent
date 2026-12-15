# WP01 PR01 — C03-01 Write-UoW Concurrency Boundary Audit v1

- Date: 2026-12-15
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE DESIGN AUDIT — GENERIC UOW EVIDENCE FOUND; TASKREVISION PATH BINDING OPEN; DIGEST-LOOKUP DETAIL SUPERSEDED; NOT IMPLEMENTATION AUTHORIZATION**
- Follow-up candidate: `docs/WP01-PR01-C03-01-F02-DUPLICATE-LOOKUP-AND-REVISION-BOUND-DIGEST-CANDIDATE-v2.md`
- Scope: Audit existing transaction design for the concurrency guarantee required by F02 TaskRevision idempotency.
- Related candidate: `WP01-PR01-C03-01-DIGEST-AND-IDEMPOTENCY-RECONCILIATION-CANDIDATE-v1.md`
- No runtime code, DDL, migration, schema fingerprint, test expectation, or owner-adopted decision is changed.

## 1. Executive finding

The repository already specifies a suitable general SQLite writer-serialization primitive:

- write UnitOfWork uses one SQLite connection;
- it starts with `BEGIN IMMEDIATE` and obtains the writer reservation;
- authoritative business-state reads and idempotency checks occur inside that transaction;
- all writes remain in that transaction until one COMMIT or ROLLBACK;
- repositories do not open another connection or commit independently.

This is explicit in:
- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`, §§7.1–7.2 and §6.4;
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`, §§6.2 and 11.

**However, the existing documents do not explicitly bind the TaskRevision F02 exact tuple lookup, revision allocation, immutable insert, and current-revision advancement to that exact write-UoW sequence.**

Therefore:
- the generic concurrency mechanism is already designed;
- its use for TaskRevision F02 is not yet contractually closed;
- no concurrency test or runtime implementation evidence is claimed;
- C03-01 remains OPEN.

## 2. Source audit

### 2.1 M2.10.8 — general write-UoW contract

The current WP03 design states:

- §7.1: UnitOfWork holds one SQLite connection and performs BEGIN IMMEDIATE / COMMIT / ROLLBACK.
- §7.2 step 1: begin BEGIN IMMEDIATE and obtain the writer reservation.
- §7.2 steps 2–4: re-read metadata head, hash profile, and relevant business state inside the transaction.
- §7.2 steps 5–12: validate and persist business records, append events, update projections, and verify invariants within the same transaction.
- §7.2 step 13: commit once.
- §7.2 step 14: return success only after COMMIT completes without exception.
- §6.4: all deduplication decisions must occur inside a BEGIN IMMEDIATE write transaction; checking outside the transaction before insertion is prohibited.

This is a sufficient *design-level serialization primitive* for competing SQLite writers when the TaskRevision command actually uses this UoW and performs its duplicate lookup after BEGIN IMMEDIATE.

### 2.2 M2.9.6 — event idempotency is not TaskRevision idempotency

M2.9.6 §3.2 defines event-specific behavior:
- `task.received` uses request_id + digest deduplication;
- `task.revision_created` treats revision identity as unique and does not overwrite older revisions;
- `task.duplicate_received` records a duplicate delivery referencing the first event.

M2.9.6 §11 requires event deduplication inside BEGIN IMMEDIATE and requires database-level uniqueness for any newly introduced deduplication object.

These rules support the general transactional pattern, but they do **not** by themselves define F02's exact TaskRevision duplicate key:
`(task_id, complete ContractVersion, exact canonical payload bytes)`.

Event delivery deduplication must not be substituted for the TaskRevision content-idempotency contract.

### 2.3 M2.4.4 — legacy intake contract is not the new TaskRevision write path

M2.4.4 describes an earlier bounded local registry where identical task_id + payload returns an original receipt and conflicting content returns TASK_ID_CONFLICT. It is a distinct older intake design and storage model.

The current project direction is fresh-only/new schema. M2.4.4 therefore cannot serve as proof that the new TaskRevision command is wired to the WP03 Write UoW. Its old API behavior is contextual only and is not adopted as the new F02 implementation contract.

## 3. Required TaskRevision transaction sequence

The following sequence is the recommended explicit binding to the existing M2.10.8 Write-UoW contract. It adds no new UoW type or public Port.

1. Validate the complete ContractVersion and canonicalize/validate the incoming Task payload before opening the write transaction where those operations are pure and do not depend on mutable database state.
2. Compute the candidate content-bound TaskRevision digest from TaskId + complete ContractVersion + exact JCS bytes. This step does not allocate a revision.
3. Open the existing Write UoW on one connection using BEGIN IMMEDIATE. The writer reservation must be acquired successfully before any authoritative duplicate or revision-state read.
4. Using that same connection, query for an existing TaskRevision by the exact F02 tuple `(task_id, complete ContractVersion, exact canonical payload bytes)`; do not use the revision-bound digest as the duplicate key.
5. If exactly one row exists, verify exact TaskId, complete ContractVersion and canonical payload bytes:
   - all facts agree: return the existing immutable revision as the F02 duplicate; do not allocate a revision, insert a row, or update current_revision;
   - any fact disagrees: fail closed as an integrity contradiction.
6. If no row exists, read the task's current revision under the same writer reservation, allocate the next revision, and insert the new immutable TaskRevision.
7. Update the task current_revision pointer in the same transaction.
8. Perform any required audit/event/projection writes through the same UoW contract where mandated by WP03.
9. Commit once. Report success only after COMMIT succeeds.
10. On any failure before successful commit, rollback the whole unit. If commit outcome is unknown, do not blindly allocate/replay; use the already-authoritative commit-outcome recovery contract and a fresh UoW to determine the persisted result.

The duplicate query, revision allocation, TaskRevision insert, and current_revision update must not be split across connections or transactions.

## 4. Concurrency proof sketch

Assume two writers A and B submit the same TaskId, ContractVersion and canonical payload concurrently.

- A successfully executes BEGIN IMMEDIATE first and obtains SQLite's writer reservation.
- B cannot obtain a competing writer reservation while A's write transaction remains active.
- A performs the duplicate lookup; if no prior row exists, it allocates a revision, inserts the immutable row, updates current_revision, and commits.
- B then obtains the writer reservation and performs its duplicate lookup against the now-committed database state.
- B finds A's row, verifies exact facts, and returns the existing revision without allocating another revision.

This proof depends on the actual command obeying the sequence in §3. It does not hold if the duplicate lookup is performed before BEGIN IMMEDIATE, if another connection is used, or if revision allocation is committed separately.

SQLite's writer reservation is database-wide rather than per-TaskId. This is acceptable as a correctness serialization mechanism, though it serializes unrelated writers too. Performance tuning is a separate measured concern and must not weaken the correctness boundary.

## 5. Remaining contract gaps

| ID | Required closure | Finding |
|---|---|---|
| C03-01-TX-01 | Explicitly bind TaskRevision duplicate lookup to existing Write UoW after BEGIN IMMEDIATE | OPEN |
| C03-01-TX-02 | Bind revision read/allocation, TaskRevision insert and current_revision update to the same transaction | OPEN |
| C03-01-TX-03 | Define exact conflict-resolution behavior for UNIQUE(task_id, task_digest) using existing error taxonomy | OPEN |
| C03-01-TX-04 | Define commit-outcome-unknown handling for a retried duplicate submission | Existing general contract exists; TaskRevision-specific binding OPEN |
| C03-01-TX-05 | Verify F05 exact canonical UTF-8 byte comparison on the TaskRevision persistence adapter | OPEN; adapter evidence not yet available |
| C03-01-TX-06 | Add deterministic concurrent-writer acceptance tests after implementation authorization | NOT RUN; implementation not authorized |

## 6. Required concurrency tests after authorization

The future acceptance suite should include at least:

1. Two independent connections, same TaskId + ContractVersion + payload, synchronized concurrent start: exactly one revision row; both callers resolve to the same revision.
2. Same TaskId + same payload with different request arrival order: duplicate caller never advances current_revision.
3. Two independent connections, same TaskId but different payloads: two distinct sequential revisions; no lost current_revision update.
4. Same digest with deliberately contradictory stored payload or ContractVersion facts: integrity contradiction, not duplicate.
5. Duplicate lookup attempted before BEGIN IMMEDIATE: architecture/test guard rejects this ordering or proves the code path cannot do it.
6. Writer lock acquisition timeout/failure: no revision allocation and no false duplicate/absence result.
7. Commit outcome unknown: recovery does not blindly allocate a second revision; a fresh authoritative read resolves the outcome.
8. All operations use the same connection and one transaction; injected failure at each write stage rolls back all changes.

These are proposed acceptance cases only. No test has been run or authorized by this document.

## 7. C03-01 disposition

**Finding: the repository has an adequate general writer-serialization design, but TaskRevision F02 has not yet been explicitly attached to it.**

Recommended next action:
- amend the TaskRevision write-path contract (not the generic UoW implementation) to normatively reference M2.10.8 §7.2 and §6.4;
- include the exact sequence in §3 above;
- close the TaskRevision-specific conflict and commit-unknown mappings;
- only then evaluate C03-01 concurrency design closure.

This audit does not select or adopt the content-bound digest proposal. The digest envelope, profile identifier, and F02 reconciliation still require explicit project-owner decision.

## 8. Safety and status

- Digest Envelope Candidate v1: PROPOSAL ONLY; NOT ADOPTED.
- C03-01 reconciliation candidate v1: PROPOSAL ONLY; NOT ADOPTED.
- This audit: EVIDENCE FOUND; TASKREVISION PATH BINDING OPEN.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- No DDL, migration, runtime code, schema fingerprint, test expectation or CI gate changed.
- `execution_enabled=false`.
- All Executors remain disabled.
- Production Credential Issuer remains disabled.
- No implementation, migration, production credential issuance, or process execution is authorized.
