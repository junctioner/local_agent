# WP01 PR01 — F02/F05 Integrated TaskRevision Persistence Closure Candidate v1

- Status: **AUTHOR-SIDE INTEGRATION CANDIDATE — NOT ADOPTED; NO IMPLEMENTATION AUTHORIZATION**
- Branch: `design/clea-v1-b01-ddl`
- Scope: reconcile F02 duplicate semantics, F05 SQLite TEXT byte round-trip, TaskRevision digest separation, and v1 schema obligations into one executable-boundary contract candidate.
- Controlling documents:
  - `WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`
  - `WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md`
  - `WP01-PR01-C03-01-F02-DUPLICATE-LOOKUP-AND-REVISION-BOUND-DIGEST-CANDIDATE-v2.md`
  - `WP01-PR01-C05-F05-TASKREVISION-TEXT-ADAPTER-CONTRACT-CANDIDATE-v1.md`
  - `WP01-PR01-FRESH-CORE-SCHEMA-V1-ALIGNMENT-CANDIDATE-v1.md`
  - `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
  - `M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- Changes: design document only. No DDL, migration, runtime code, tests, or CI changed or executed.

## 1. Executive disposition

F02 and F05 are not independent implementation details. Together they define the only safe boundary for deciding whether an incoming TaskRevision is a duplicate before allocating a new revision:

- F02 determines *which persisted rows must be compared* and *when* the comparison occurs.
- F05 determines whether the adapter has faithfully recovered the exact canonical UTF-8 bytes needed for that comparison.
- The complete ContractVersion selector determines whether the stored row belongs to the same protocol/canonicalization/digest contract.
- The TaskRevision digest is a separate revision-bound integrity value; it is not the duplicate lookup key.

**Integrated candidate rule:**

Within the existing Write UoW, after `BEGIN IMMEDIATE` obtains the writer reservation, scan all TaskRevision rows for the TaskId using the existing composite-primary-key prefix. For every row in the authoritative scan, require successful TEXT retrieval and strict UTF-8 encoding, then compare the complete ContractVersion and exact canonical payload bytes. A verified single match returns the existing immutable revision. Only a fully successful scan with no match permits revision allocation.

Any incomplete, undecodable, non-TEXT, unavailable, or contradictory row makes the duplicate decision unavailable/integrity-failed; it must never be treated as an empty scan or ordinary absence.

This candidate does not close the digest byte envelope, error identifiers, SQLite/driver support matrix, or implementation evidence. F02/F05 remain open.

## 2. Invariants that are already adopted and must not be reopened here

1. PR01-D payload digest remains SHA-256 over JCS canonical payload bytes with profile identifier exactly `rfc8785/1`.
2. `canonical-json/1` is not an alias for `rfc8785/1`.
3. TaskRevision `task_digest` is distinct from PR01-D payload digest and is version-bound.
4. `schema_version` is the single persisted complete ContractVersion selector; no separate digest-profile column is added.
5. The candidate selector value is `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`; its exact registry and technical approval remain open.
6. Selector matching is case-sensitive and complete. Unknown, partial, ambiguous, or unmapped selectors fail closed.
7. The project-owner adoption record explicitly retains `UNIQUE(task_id, task_digest)`. This candidate does not remove or weaken it.
8. Same TaskId + same complete ContractVersion + same exact canonical payload bytes is an idempotent duplicate: return the original immutable revision; do not insert a revision or advance `tasks.current_revision`.
9. Changed canonical payload or a different approved complete ContractVersion may create a new revision.
10. Same digest accompanied by contradictory payload or contract facts is an integrity contradiction, not a duplicate.
11. F05 invariant:
   `canonical_utf8_bytes_supplied == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)`.
12. No legacy TaskStore import, no `legacy_migration` TaskRevision source, no inferred legacy digest, and no compatibility fallback.

## 3. Canonical input boundary

Before opening the Write UoW, the pure request-validation path may:

1. Resolve the exact complete ContractVersion through the authoritative registry.
2. Validate the Task Protocol object.
3. Produce the canonical JCS UTF-8 byte sequence using the approved `rfc8785/1` canonicalization profile.
4. Strictly decode those bytes as UTF-8 to obtain the exact text value to bind as SQLite TEXT.
5. Retain both exact bytes and exact decoded text as one immutable in-process value for the duration of the operation.

No intermediate parse/reserialize, Unicode normalization, newline conversion, whitespace trimming, pretty-printing, BOM insertion/removal, replacement decoding, or lossy transformation is permitted.

This input boundary does not calculate a TaskRevision digest until the exact DIG-04–DIG-06 envelope is approved. PR01-D payload digest and TaskRevision digest must not be conflated.

## 4. Authoritative duplicate lookup boundary

### 4.1 Transaction and connection

Use the existing Write UoW only:

1. Open the designated connection using the supported connection factory.
2. Apply and verify the controlling connection PRAGMAs before transaction start.
3. Execute `BEGIN IMMEDIATE`.
4. Do not read mutable task/revision state before writer reservation acquisition.
5. Perform the complete duplicate scan, revision allocation, TaskRevision insert, current-revision update, and required event/projection writes on this same connection and in this same transaction.
6. Repositories do not independently commit, rollback, or open a replacement connection.

This binds the F02 operation to M2.9.3/M2.10.8's existing transaction boundary; it does not introduce a new UoW.

### 4.2 Query shape

Candidate query:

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

The composite primary key `(task_id, request_revision)` provides the TaskId-leading access path. Do not use SQL TEXT equality, `COLLATE BINARY`, `CAST(TEXT AS BLOB)`, or `PRAGMA encoding` as the F05 byte-identity proof.

### 4.3 Per-row adapter checks

For every row returned:

1. Require `canonical_payload_storage_class = 'text'`.
2. Require the driver to return the exact text value without lossy decoding.
3. Strictly UTF-8 encode the exact returned text.
4. Compare the complete persisted `schema_version` string to the incoming complete ContractVersion exactly; no alias, case-folding, partial match, or selector inference.
5. Compare the returned UTF-8 bytes to the incoming canonical JCS UTF-8 bytes.
6. Retain row identity and stored `task_digest` for the result/integrity checks.

A row read, decode, storage-class, or adapter failure invalidates the whole duplicate decision. The adapter must not silently skip the row and continue.

### 4.4 Result classification

| Scan result | Candidate disposition |
|---|---|
| Exactly one row matches complete ContractVersion and exact payload bytes | Return that existing immutable revision and its stored `task_digest`; no new revision, no pointer update |
| No row matches and every row was read and validated successfully | Duplicate absence is established; continue to revision allocation |
| More than one exact match | Persisted duplicate-invariant contradiction; fail closed |
| A row has non-TEXT storage class | F05 integrity/availability failure; never treat as absence |
| Driver cannot decode/return a row | Read unavailable/incomplete; never treat as absence |
| SQL, connection, or snapshot error | Operation unavailable/incomplete; no revision allocation |
| Complete selector is unknown/unmapped | Unsupported contract; fail closed |
| Persisted selector is malformed/partial/ambiguous | Integrity/contract failure; fail closed |
| A digest equality/collision is observed with contradictory facts | Integrity contradiction only under the finally adopted digest contract; never silently classify as duplicate |

The final Application error identifiers and retry policy must map to the existing authoritative taxonomy. This candidate adds no ReasonCode or DomainError.

## 5. Revision allocation and write sequence

Only after the complete authoritative scan has succeeded and established no duplicate:

1. Read the current task anchor/revision state under the same `BEGIN IMMEDIATE` reservation.
2. Allocate the next valid positive SQLite signed-64-bit `request_revision`; overflow fails closed.
3. Construct `task_digest` using the final approved TaskRevision digest envelope. Until DIG-04–DIG-06 close, this step is not implementable as normative behavior.
4. Insert the new immutable TaskRevision with the exact ContractVersion and canonical TEXT payload.
5. Verify inserted storage class is TEXT.
6. Read the exact stored text back through the same connection/adapter.
7. Strictly UTF-8 encode it and compare byte-for-byte with the original canonical bytes.
8. Any mismatch or read failure rolls back the entire UoW.
9. Update `tasks.current_revision` and `updated_at_utc` under the same UoW.
10. Insert required audit event(s) and update required projections in the same transaction, following their owning contracts.
11. Verify pointer, revision identity, event/projection references, and all relevant constraints.
12. Commit once. Success is returned only after COMMIT is known to have succeeded.

The existing owner-adopted `UNIQUE(task_id, task_digest)` remains active. If it conflicts after the authoritative duplicate scan found no exact duplicate, do not convert that conflict into an ordinary duplicate. Reconcile the stored row and exact tuple under the approved integrity protocol; otherwise fail closed.

## 6. Commit outcome unknown

A COMMIT exception/unknown result must use the existing M2.10.8 §7.3 CommitOutcomeUnknown protocol:

- Do not blindly replay or allocate another revision.
- Close the old connection as prescribed by the UoW recovery contract.
- Reconcile using a new authoritative connection and stable transaction identity plus the complete business/event/projection read set.
- If the transaction is confirmed committed, return its committed result.
- If the complete transaction is confirmed absent and the database is otherwise valid, a new Write UoW may retry; it must repeat the full F02 duplicate scan after acquiring `BEGIN IMMEDIATE`.
- Partial, contradictory, or unavailable reconciliation remains recovery-required/unknown under the existing taxonomy.

A retry is never allowed to assume that the previous duplicate scan remains valid.

## 7. F05 supported-runtime proof obligations

The adapter contract cannot be considered implemented merely because SQLite declares the column as TEXT.

Before F05 closure, the M2.9.2 owner must specify:
- supported SQLite database encodings;
- exact supported SQLite runtime versions;
- exact Python SQLite driver/runtime combinations;
- driver TEXT decoding behavior and exception propagation;
- approved backup/restore paths and whether encoding preservation is required.

After separate implementation authorization, evidence must cover:

1. same-connection insert/read;
2. close/reopen read-write;
3. read-only connection read;
4. isolated SQLite backup/restore;
5. multi-byte UTF-8 vectors;
6. exact JCS escape behavior;
7. deliberate non-TEXT storage class;
8. invalid/undecodable stored text;
9. normalization, newline, BOM, trimming, and reformatting mutations;
10. failure after INSERT but before verification, proving full UoW rollback;
11. read failure during F02 scan, proving no revision allocation;
12. exact duplicate retry, proving no new revision and no current_revision advance.

Each vector records canonical input bytes (hex), exact decoded text, and strict UTF-8 re-encoded bytes (hex). TaskRevision digest golden vectors are a separate C-01 artifact and must not be inferred from the F05 payload vectors.

## 8. Index and capacity decision

No new index or persisted column is needed for the candidate F02 lookup. The primary key prefix supports the scan.

The additional M2.9.2 index `(task_id, request_revision DESC)` is not included in the fresh v1 candidate unless a distinct history-list query is specified and EXPLAIN QUERY PLAN evidence demonstrates a benefit.

The controlling documents do not establish a maximum revisions-per-task value. Therefore:
- do not invent a numeric limit;
- record realistic and stress distributions;
- measure rows visited and latency for the TaskId-prefix scan;
- measure write amplification and storage cost for any proposed additional index;
- if an explicit cap is required, adopt it as a product/schema contract with overflow behavior, not as an undocumented implementation constant.

## 9. DDL implications for Fresh Core v1

The integrated boundary implies the following v1 schema obligations:

- Keep `task_revisions(task_id, request_revision)` composite primary key.
- Keep owner-adopted `UNIQUE(task_id, task_digest)`.
- Keep `canonical_payload_json TEXT NOT NULL`; do not add a payload-derived digest/index/column to bypass F05.
- Keep complete ContractVersion in `schema_version`; do not add a profile column.
- Enforce exact source allowlist only after ingress contract closure; current candidate is `extension_request` only.
- Install explicit immutable UPDATE/DELETE triggers for TaskRevision rows.
- Keep task anchor/revision reciprocal deferred FK semantics and atomic first revision creation.
- Do not freeze a TaskRevision digest CHECK beyond the agreed storage representation until digest output casing/encoding is normative.
- Do not treat SQL TEXT equality as duplicate proof.
- Do not let business services start until all migrations and post-migration checks reach READY.

## 10. Closure queue and dependency order

| ID | Closure item | Current state | Required artifact/evidence |
|---|---|---|---|
| F02-A | Exact duplicate tuple semantics | Recommended semantics adopted; technical clause approval pending | Technical disposition against this integrated sequence |
| F02-B | Existing Write UoW binding | Candidate aligned to M2.10.8 | Exact clause mapping and eventual implementation evidence |
| F02-C | Error/contradiction mapping | Open | Map to existing Application/recovery taxonomy; no invented IDs |
| F02-D | Per-TaskId scan capacity | Open | Explicit approved cap or measured performance evidence |
| F02-E | Digest uniqueness conflict handling | Retention adopted; precise conflict mapping open | Align with final digest envelope and integrity taxonomy |
| F05-A | Canonical bytes to exact TEXT | Acceptance invariant adopted; adapter absent | Supported adapter implementation and vector evidence |
| F05-B | Runtime/driver/encoding matrix | Open | M2.9.2 owner-authored supported matrix |
| F05-C | Same-connection/reopen/RO/backup evidence | Not run | Reproducible post-authorization test results |
| DIG-04/05/06 | Exact TaskRevision digest bytes | Open | Complete owner-authored normative envelope and golden vectors after approval |
| SCHEMA | v1 DDL alignment | Candidate only | Update v1 candidate after F02/F05 and digest contract closure |

Dependency order:
1. Close C-01 digest byte contract and the exact complete ContractVersion registry.
2. Confirm F02 tuple predicate and error semantics against the authoritative taxonomy.
3. Define F05 supported runtime/driver/encoding behavior.
4. Only after implementation authorization, implement the adapter and collect F05 evidence.
5. Update v1 DDL/trigger manifest and schema fingerprint from the approved contracts.
6. Conduct the independent review required by the existing closure queue.
7. Prepare a separate implementation-readiness package; do not infer authorization.

## 11. Explicitly rejected shortcuts

- Using `task_digest` alone as the F02 duplicate key.
- Dropping the adopted `UNIQUE(task_id, task_digest)`.
- Treating same digest as sufficient proof of same canonical payload.
- Using SQL TEXT equality or BINARY collation as proof of UTF-8 byte equality.
- Using `CAST(TEXT AS BLOB)` or `PRAGMA encoding` as the F05 oracle.
- Parsing and reserializing stored JSON before comparing.
- Skipping a row that cannot be decoded.
- Treating a failed/incomplete scan as zero matches.
- Allocating a revision before the authoritative duplicate scan.
- Performing duplicate lookup and revision insertion on separate connections/transactions.
- Blindly retrying after unknown commit outcome.
- Inventing digest bytes, golden vectors, error identifiers, maximum revision counts, or runtime support claims.

## 12. Status and non-authorization

This candidate consolidates the F02/F05 interaction but does not close either item. The owner-adopted invariants listed in §2 remain intact. The digest envelope, exact error mapping, supported driver matrix, adapter implementation/evidence, query-capacity bound, technical clause approval, and independent review remain open.

No DDL, migration, schema fingerprint, runtime code, Port, Repository, UoW API, test expectation, or CI gate changed. No tests were executed. No implementation, migration, production credential issuance, Executor activation, or process execution is authorized.

WP01 E1 remains **NOT PASSED**. WP03 remains **BLOCKED**. `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
