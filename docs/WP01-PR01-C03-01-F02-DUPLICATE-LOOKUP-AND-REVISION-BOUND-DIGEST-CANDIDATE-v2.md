# WP01 PR01 — C03-01 F02 Duplicate Lookup and Revision-Bound Digest Candidate v2

- Date: 2026-12-15
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE CANDIDATE — PROPOSAL ONLY; NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Supersedes as the active recommendation: `WP01-PR01-C03-01-DIGEST-AND-IDEMPOTENCY-RECONCILIATION-CANDIDATE-v1.md`
- Related evidence: M2.9.2 TaskRevision Schema Alignment Delta v1; M2.9.3 Host Layering and Interface Contracts §§4.3, 7.2–7.3; M2.10.8 WP03 EventStore/TransactionCoordinator design §§6.4, 7.1–7.3; Write-UoW Concurrency Boundary Audit v1.
- No controlling owner decision, DDL, migration, runtime code, test expectation, or schema fingerprint is changed.

## 1. Correction and recommended resolution

The prior C03-01 reconciliation candidate v1 recommended removing `request_revision` from the digest envelope. That recommendation is **withdrawn as the active recommendation**.

The existing M2.9.2 schema alignment delta already identifies a more conservative preferred resolution: keep duplicate identity separate from the revision-bound digest. This preserves the distinction between:
- F02 content idempotency: whether this TaskId has already stored the same canonical payload under the same complete ContractVersion;
- TaskRevision identity: the immutable row key `(task_id, request_revision)`;
- TaskRevision digest: the separately version-bound digest, whose exact envelope remains unadopted.

**Recommended candidate direction: retain the revision-bound digest candidate semantics and perform an exact pre-allocation duplicate lookup by:**

`(task_id, complete ContractVersion, exact canonical payload bytes)`

The lookup MUST occur inside the existing Write UoW after it has successfully executed `BEGIN IMMEDIATE` and acquired the writer reservation. Only if no duplicate exists may the command allocate a new revision and compute the revision-bound digest.

This is aligned with the preferred resolution already recorded in the C-03 schema alignment delta. It avoids silently changing the digest formula or digest profile identifier.

## 2. Adopted invariants preserved

This candidate does not reopen the following owner-adopted requirements:

1. PR01-D payload digest remains SHA-256(JCS canonical payload bytes), identifier `rfc8785/1`.
2. TaskRevision `task_digest` is distinct from the PR01-D payload digest and version-bound.
3. The complete ContractVersion selector binds Task Protocol schema, canonicalization profile/version, and TaskRevision digest profile/version.
4. ContractVersion matching is complete, case-sensitive, registry-resolved, and fail-closed.
5. Same TaskId + same complete ContractVersion + same exact canonical payload bytes is an idempotent duplicate.
6. A duplicate returns the existing immutable revision; it does not allocate a revision, mutate a TaskRevision row, or advance `current_revision`.
7. Changed payload or a different approved complete ContractVersion may create a new revision.
8. A digest match with contradictory payload or contract facts is an integrity contradiction.
9. TaskRevision exact identity remains `(task_id, request_revision)`.
10. No new persisted duplicate-key, binding, or digest-profile column is introduced by this candidate.

## 3. Candidate F02 duplicate predicate

The authoritative duplicate predicate is the exact tuple:

- TaskId: exact canonical TaskId value;
- ContractVersion: exact complete persisted selector in `task_revisions.schema_version`;
- canonical payload: exact JCS canonical UTF-8 byte sequence, with the F05 strict TEXT adapter round-trip invariant.

The predicate is not:
- `task_digest` alone;
- PR01-D payload digest alone;
- JSON semantic equivalence after parsing;
- TaskId alone;
- a request_id or event_id alone;
- the current_revision pointer.

### 3.1 Candidate lookup

The authoritative adapter must not rely on SQL TEXT comparison alone as proof of canonical UTF-8 byte identity. The F05 application-level adapter invariant is authoritative.

Candidate query shape (illustrative only; not normative SQL):

```sql
SELECT
    request_revision,
    schema_version,
    canonical_payload_json,
    typeof(canonical_payload_json) AS canonical_payload_storage_class,
    task_digest
FROM task_revisions
WHERE task_id = ?
ORDER BY request_revision;
```

The query uses the existing TaskRevision primary-key prefix `(task_id, request_revision)` to scan only the revisions for the target TaskId. It introduces no payload-derived index or persisted lookup field.

For each row, the adapter/application boundary must:
- compare the complete ContractVersion selector exactly, with no aliasing or case folding;
- require `typeof(canonical_payload_json) = 'text'`;
- obtain the exact text through the supported SQLite driver without lossy decoding;
- strictly encode that exact returned text as UTF-8;
- compare the resulting bytes with the incoming canonical JCS UTF-8 bytes.

A driver decoding error, non-TEXT storage class, or strict encoding failure is a read/integrity failure. It must not be converted into an empty query result or valid duplicate absence. Do not use `CAST(TEXT AS BLOB)` or `PRAGMA encoding` as the acceptance oracle.

The TaskId-prefix scan relies on the existing primary-key access path. M2.9.2 also lists a descending index over the same key columns; its redundancy and the per-task scan cost must be evaluated before schema freeze. No maximum per-task revision count is currently established, so do not assume one. See `WP01-PR01-C05-F05-TASKREVISION-TEXT-ADAPTER-CONTRACT-CANDIDATE-v1.md` for the proposed adapter boundary and evidence matrix.

### 3.2 Lookup result classification

- **Zero rows:** no duplicate exists in this stable write transaction; proceed to revision allocation.
- **Exactly one row and exact tuple equality verified:** return that stored revision and stored task_digest as the F02 duplicate; do not allocate or mutate.
- **No exact tuple match:** proceed only if all rows needed for the authoritative TaskId scan were successfully read and validated; any malformed/unreadable row fails closed rather than becoming absence.
- **A matching digest with differing payload or ContractVersion facts:** fail closed as an integrity contradiction using the existing authoritative mapping. Do not silently overwrite.
- **More than one exact tuple match:** persisted duplicate-invariant contradiction; fail closed.
- **More than one row:** stored-state invariant contradiction; fail closed. Do not select an arbitrary row or treat the first result as authoritative.

The complete Application error mapping remains open until the existing authoritative error taxonomy is located and confirmed. This candidate invents no new ReasonCode or DomainError identifier.

## 4. Candidate write transaction sequence

This sequence binds F02 to the existing Write UoW; it does not add a new UnitOfWork or Repository Port.

1. Validate the complete ContractVersion through the authoritative exact registry.
2. Validate and canonicalize the incoming task before opening the write transaction where these operations are pure and independent of mutable persisted state. Retain the exact JCS canonical UTF-8 bytes and exact canonical text.
3. Open the existing Write UoW on one SQLite connection. Execute `BEGIN IMMEDIATE`; do not perform authoritative duplicate or revision-state reads until writer reservation acquisition succeeds.
4. Using that same connection, execute the exact duplicate predicate in §3.
5. If one exact duplicate is found, return the existing immutable revision and its stored digest. Do not allocate a revision, insert a row, update `current_revision`, or emit a new-revision event. Any optional duplicate-observation event must follow its own existing event contract and must not mutate TaskRevision identity.
6. If no duplicate exists, read the current revision under the same writer reservation and allocate the next valid signed-64-bit SQLite INTEGER revision.
7. Construct the revision-bound TaskRevision digest using the exact adopted envelope once DIG-04–DIG-06 are approved. The envelope candidate's inclusion of `request_revision` is preserved as a candidate only; it is not yet normative.
8. Insert the immutable TaskRevision row.
9. Update `tasks.current_revision` to the new revision.
10. Write required task events and projections in the same UoW transaction as required by M2.9.3 and WP03.
11. Verify row identity, current-revision pointer, event references, projections, and all relevant constraints within the transaction.
12. Commit once. Return success only after COMMIT succeeds without exception.
13. On pre-commit failure, rollback the whole unit. Do not leave a revision without its corresponding pointer/event/projection lifecycle.

The duplicate lookup, revision read/allocation, TaskRevision insert, pointer update, and required event/projection writes must not be split across connections or transactions.

## 5. Concurrency guarantee

M2.9.3 §7.2 and M2.10.8 §§6.4 and 7.1–7.2 already specify:
- one connection per UoW;
- `BEGIN IMMEDIATE` for write use cases;
- writer reservation before authoritative state reads;
- repository reuse of the UoW connection;
- no repository-owned independent commit/rollback;
- idempotency decisions inside the write transaction.

If the TaskRevision command follows §4, two concurrent submissions of the same exact tuple serialize:
- writer A obtains the reservation, observes no duplicate, allocates/inserts one revision and commits;
- writer B obtains the reservation afterward, observes A's committed revision, and returns it as the duplicate without allocating another revision.

This is a design proof conditional on the TaskRevision command being explicitly bound to the existing UoW contract. It is not runtime or concurrency-test evidence.

SQLite's writer reservation is database-wide, not per TaskId. This may serialize unrelated writes; performance measurement is separate and cannot replace the correctness boundary.

## 6. Digest and UNIQUE constraint semantics

The digest formula is deliberately not changed by this proposal.

If the eventual adopted envelope includes `request_revision`, then the digest is revision-bound and cannot itself serve as the F02 same-content duplicate lookup key across proposed revisions.

The project owner has already adopted retention of `UNIQUE(task_id, task_digest)`. This candidate does not reopen or remove that decision. The constraint is **not** the F02 duplicate detector: the authoritative duplicate predicate remains the pre-allocation exact tuple lookup in §3.

The eventual DDL review must document the constraint's integrity role under the final approved digest envelope and test its conflict path. If the final envelope makes the constraint logically redundant with another key, that observation alone does not authorize dropping an owner-adopted constraint; any change requires an explicit owner decision.

If insertion encounters this uniqueness constraint despite the pre-allocation exact tuple lookup returning no duplicate, fail closed as an integrity contradiction unless an existing approved taxonomy explicitly defines another disposition. Do not reinterpret the constraint conflict as an ordinary duplicate without re-running the exact tuple verification.

## 7. Commit outcome unknown and safe retry

M2.10.8 §7.3 defines the general CommitOutcomeUnknown handling:
- do not immediately replay;
- close the old connection;
- return CommitOutcomeUnknown(transaction_id);
- use a new read-only connection to reconcile the transaction and its business records/events/projections/hash head;
- complete consistency means treat as committed;
- complete absence plus consistent ledger head allows the upper idempotent use case to decide whether to retry;
- partial records or mismatches block recovery;
- inability to confirm remains unknown/recovery-required.

TaskRevision-specific binding candidate:

1. A caller must not respond to an unknown commit by blindly allocating the next revision.
2. First execute the general transaction reconciliation using a fresh connection and the stable transaction identity plus the exact TaskRevision/business facts covered by that transaction.
3. If the transaction is confirmed committed, return the committed result.
4. If the entire transaction is confirmed absent and the database state is valid, a retry may start a **new** Write UoW. It must execute BEGIN IMMEDIATE and repeat the exact F02 tuple lookup before allocating any revision.
5. If the exact tuple now exists, return that revision as the duplicate. If it does not exist, only then may the retry allocate a revision.
6. Partial or contradictory state, unavailable reads, or invalid ledger state must fail closed under the existing recovery taxonomy; they must not become “no duplicate”.

This section does not invent a new recovery identifier or replace the general CommitOutcomeUnknown protocol.

## 8. Reconciliation with prior candidate v1

The earlier C03-01 reconciliation candidate v1 recommended removing `request_revision` from the digest envelope. That is no longer the preferred direction because:
- M2.9.2 C-03 already identifies the exact pre-allocation tuple lookup as its preferred resolution;
- preserving the digest candidate avoids silently changing the hash-input formula and profile identifier;
- duplicate identity and revision-bound digest have distinct responsibilities and need not be conflated.

The earlier v1 candidate is retained as historical design discussion only and must be marked superseded. Its content-bound digest proposal remains an alternative requiring a separate explicit owner decision if the preferred pre-allocation scan proves unacceptable.

## 9. Remaining decisions and evidence before closure

- [ ] Explicitly approve the exact pre-allocation duplicate tuple as F02's authoritative predicate.
- [ ] Explicitly bind TaskRevision command to M2.9.3 §7.2 / M2.10.8 BEGIN IMMEDIATE sequence.
- [ ] Confirm the TaskRevision per-task revision-count bound or measure query cost for the TaskId-prefix scan.
- [ ] Adopt/complete the F05 TaskRevision TEXT adapter contract and later produce same-connection, close/reopen, read-only, and backup/restore byte-round-trip evidence.
- [ ] Decide the exact DIG-04–DIG-06 byte envelope and golden vector; the existing Digest Envelope Candidate v1 is not adopted.
- [ ] Confirm whether `UNIQUE(task_id, task_digest)` remains necessary and define its integrity-conflict mapping.
- [ ] Map integrity contradictions and CommitOutcomeUnknown to existing authoritative Application error/recovery taxonomy; do not invent identifiers.
- [ ] Add deterministic two-connection concurrent duplicate/new-payload tests only after explicit implementation authorization.
- [ ] Reconcile the owner adoption record, C-06, C-03 schema delta, M2.9.3, and M2.10.8 after explicit owner decision.

## 10. Status and non-authorization

- This is proposal-only and does not amend the owner adoption record.
- Revision-bound digest Candidate v1 remains unadopted; its exact bytes and golden vector are not normative.
- The content-bound digest recommendation in C03-01 reconciliation candidate v1 is superseded as the active recommendation.
- No DDL, migration, schema fingerprint, runtime code, Port, Repository, UoW API, test expectation, or CI gate is changed.
- Fresh-only remains the active design direction; no legacy import or compatibility path is added.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`.
- All Executors remain disabled.
- Production Credential Issuer remains disabled.
- No implementation, migration, production credential issuance, or process execution is authorized.
