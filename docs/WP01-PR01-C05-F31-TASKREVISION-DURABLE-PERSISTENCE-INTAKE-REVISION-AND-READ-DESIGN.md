# WP01 PR01 — TaskRevision Durable Persistence, Intake, Revision Creation and Read Design

- Status: **END-TO-END TECHNICAL DESIGN ADDENDUM — DESIGN ONLY**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-readiness-closure`
- Related: M2.9.2 §§3.2, 4.3, 4.6–4.7; M2.9.3 §§4.3, 6.2, 7.1–7.3, 12.3; M2.10.7 WP02; TR-DIGEST v1; TR-READ v1; M2.9.2 TaskRevision Schema Alignment Candidate v1; C05-F22; C05-F23; C05-F30
- Scope: complete persistence lifecycle for TaskRecord and immutable TaskRevision, including initial intake, duplicate/conflict behavior, controlled later revision creation, atomic event/projection writes, exact reads and failure recovery.
- Implementation status: **NOT IMPLEMENTED / NOT TESTED**. No DDL, migration, runtime source, database, CI, or PR metadata is changed by this design.

## 1. Design objective and key decisions

This document joins the existing schema, digest, exact-read and UoW contracts into a complete persistence lifecycle. It separates three operations that must not be conflated:

1. **Initial task intake:** creates TaskRecord + immutable revision 1 + required event(s) + task projection in one write UoW.
2. **Duplicate or conflicting intake:** same task identity and same version-bound content returns the existing receipt; same task identity with different content records a conflict and leaves the original aggregate unchanged.
3. **Later revision creation:** an internal aggregate operation may append a higher immutable revision and move `current_revision` atomically. This is not exposed by Native Messaging v1 and is not a way to reinterpret a conflicting `task_submit` as an update.

The persistence model remains M2.9.2:
- `tasks` is the logical aggregate anchor and current-revision pointer;
- `task_revisions` is the immutable request-content history;
- `task_state_projection` is an event-derived read model;
- `audit_events` and `audit_transactions` preserve append-only event facts and transaction grouping.

No new table, column, public message type, capability, or persisted status is proposed.

## 2. Authoritative persisted shape and invariants

### 2.1 TaskRecord

`tasks` persists:
- `task_id` — aggregate identity;
- `current_revision` — positive pointer to a revision belonging to this task;
- `created_at_utc` and `updated_at_utc` — UTC RFC 3339 timestamps with the M2.9.2 fixed precision.

Invariants:
1. One `task_id` identifies exactly one TaskRecord.
2. `current_revision` must reference an existing `task_revisions(task_id, request_revision)` row for the same task at commit.
3. A normal revision append may only move the pointer to a strictly greater revision number.
4. The pointer must never be advanced before the corresponding immutable revision has been inserted in the same transaction.
5. The TaskRecord is not the authoritative store for task payload or task state; payload belongs to TaskRevision and state belongs to event-derived projection.

### 2.2 TaskRevision

`task_revisions` persists exactly these existing fields:

| Field | Contract |
|---|---|
| `task_id` | Parent aggregate identity |
| `request_revision` | Positive integer, composite-key component |
| `task_digest` | 64 lowercase hexadecimal characters; version-bound TaskRevision envelope digest |
| `canonical_payload_json` | Exact canonical payload JSON text; UTF-8 round-trip must preserve bytes |
| `schema_version` | Exact opaque complete contract registry key |
| `source_type` | Existing enum: `extension_request`, `host_import`, `legacy_migration` |
| `created_at_utc` | UTC RFC 3339 timestamp |

The primary key is `(task_id, request_revision)`; uniqueness on `(task_id, task_digest)` is retained. Revision rows are immutable: no UPDATE or DELETE. A content change is represented by a new revision row, never by rewriting an existing row.

The selected v1 contract key is exactly:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.

It is an opaque exact-match registry key for the tuple:
- Task Protocol schema: `task-schema/1.0`;
- canonicalization: `rfc8785/1`;
- digest profile: `clea-task-revision-jcs-sha256-v1`.

No loose parsing, alias, current-default fallback, or automatic historical relabeling is permitted.

### 2.3 Digest type separation

The current in-memory TaskRequest canonicalization path and the proposed persisted TaskRevision digest have different semantic domains unless source implementation proves otherwise. Keep these concepts distinct:

- **Payload canonical bytes:** JCS bytes for the Task Protocol payload itself.
- **Payload digest:** any existing payload-only SHA-256 value retained for its original contract.
- **TaskRevision envelope digest:** SHA-256 over the exact four-member JCS envelope defined by TR-DIGEST v1.

The persisted `task_revisions.task_digest` stores the third value. It must not be populated by copying a legacy `payload_sha256` or a payload-only digest. Use semantically distinct Domain value types (for example `PayloadDigest` and `TaskRevisionDigest`) even if both serialize as 64-character hex strings.

## 3. TaskRevision construction pipeline

Construction is deterministic and occurs before opening the write transaction.

1. Parse the untrusted Task Protocol object using the existing strict parser; reject duplicate keys, invalid Unicode, NaN/Infinity, unsupported numeric values, unknown fields, and size/depth/node-limit violations.
2. Validate the Task Protocol 1.0 schema and produce an immutable JSON value.
3. Canonicalize the payload using RFC 8785/JCS profile `rfc8785/1`.
4. Retain the exact canonical payload UTF-8 bytes and corresponding text for persistence. Do not pretty-print or serialize with ordinary `json.dumps(sort_keys=True)`.
5. Resolve the complete contract key through an exact registry entry. No default substitution is allowed.
6. Construct the exact four-member digest envelope from TR-DIGEST v1:
   - `canonicalization_version`;
   - `digest_profile`;
   - `payload` as a JSON value, not a quoted JSON string;
   - `task_schema_version`.
7. JCS-canonicalize the envelope, encode UTF-8 without BOM or framing bytes, calculate SHA-256, and emit 64 lowercase hexadecimal characters.
8. Construct an immutable TaskRevision value containing the seven persisted fields.

The envelope excludes `task_id`, `request_revision`, `source_type`, timestamps, policy facts, Evidence, Result and Audit Event data. The row identity is the composite key, not the digest. The digest establishes content-and-contract equality, not source authenticity or authorization.

### 3.1 Construction validation

Before persistence:
- payload canonical bytes must be non-empty/within the Task Protocol size limit;
- stored text re-encoded as UTF-8 must equal the original canonical payload bytes;
- digest format must be exactly 64 lowercase hexadecimal characters;
- registry key must resolve to one and only one complete tuple;
- revision number must be a positive integer (booleans rejected);
- source_type must be one of the three persisted enum values;
- timestamp must use the M2.9.2 UTC format.

A failed validation creates no TaskRecord or TaskRevision. Where M2.9.3 requires `task.validation_failed` audit, that fact is appended through its own minimal audit UoW; inability to persist that required audit prevents a success/accepted response.

## 4. Initial intake transaction

### 4.1 Pre-transaction work

Transport validates the Native Messaging v1 Envelope and maps its `request_id` and `task` payload into an Application `SubmitTaskCommand`. The Host must ignore any Extension-provided policy verdict, approval, execution flag, or local storage status.

The Application Service completes strict TaskRequest validation, payload canonicalization, TaskRevision envelope digest construction, and immutable Domain object construction before opening the write UoW. No SQLite lock is held during parsing or canonicalization.

### 4.2 Transaction algorithm

The Application Service opens exactly one write UoW. Infrastructure opens one configured connection, applies and verifies connection PRAGMAs, and starts `BEGIN IMMEDIATE`. Every Repository used below is bound to that same connection.

Within that transaction:

1. Read TaskRecord by `task_id`.
2. If no TaskRecord exists:
   - assign `request_revision = 1`;
   - allocate the Host-owned event and transaction identifiers;
   - insert TaskRecord with `current_revision = 1` and initial timestamps;
   - insert the immutable TaskRevision row with `source_type = extension_request`;
   - append the catalog-defined initial task event(s), including `task.received` and any required `task.revision_created` fact, using the exact existing event schemas and lifecycle semantics;
   - update/insert `task_state_projection` from the persisted event result, including its event ID and sequence number;
   - update audit transaction/head metadata through the existing AuditEventRepository in the same UoW.
3. If TaskRecord exists, resolve the exact existing revision whose `task_digest` matches the incoming TaskRevision digest:
   - if the stored digest, canonical payload text and schema_version all agree, classify as duplicate content; do not allocate a revision or overwrite any row;
   - if digest matches but payload text or schema_version differs, classify as an integrity contradiction; do not treat it as duplicate;
   - if no digest match exists for this task, classify as a task-ID content conflict under the existing TaskIntake contract. Do not silently create a new revision from a repeated v1 `task_submit`.
4. For duplicate content, follow M2.9.3 duplicate behavior: return the existing RECEIVED receipt and, where the existing event catalogue/contract requires it, append `task.duplicate_received` with `digest_match=true` and an exact reference to the first receipt event. This is a duplicate observation, not a new TaskRevision.
5. For a different digest under the same task_id, insert the independent TaskConflict record and append the existing `task.duplicate_received` conflict event with `digest_match=false` and reference to the first receipt event. Preserve TaskRecord, all revisions, and projection unchanged; return the existing stable `TASK_ID_CONFLICT` Application outcome.
6. Commit once. Only after a confirmed successful commit may the Application Service return an accepted or duplicate receipt.

The initial TaskRecord and TaskRevision have mutually dependent deferred foreign keys in the existing schema. The transaction may insert the TaskRecord first with `current_revision=1`, then the revision, because both deferred constraints are checked at commit. No intermediate state is externally visible. If the deployed SQLite/schema contract does not support this exact deferred-constraint behavior, the implementation must stop and reconcile the schema; it must not bypass the FK.

### 4.3 Idempotency and concurrency

- `BEGIN IMMEDIATE` serializes competing writers before the authoritative existence/digest check.
- The database primary key and unique constraint remain the final integrity backstop; application pre-checks alone are not sufficient.
- If two concurrent submissions race with the same task_id and digest, one creates the aggregate; the next observes the committed row and returns duplicate.
- If two concurrent submissions race with the same task_id but different digests, one creates the aggregate; the other records a conflict and leaves the winner unchanged.
- A uniqueness/FK/trigger failure is not reinterpreted as a duplicate unless the transaction is rolled back and a fresh complete transaction re-reads authoritative state and proves the exact duplicate condition.
- The Native Messaging `request_id` is connection-scoped replay detection only. It is not a durable cross-session idempotency key and does not replace `task_id + task_digest` semantics.

## 5. Controlled later revision creation

A later revision append is a separate internal aggregate operation, not a reinterpretation of the current Native Messaging v1 `task_submit` contract.

Preconditions:
- the caller has an already-defined internal use case that legitimately requests a new TaskRevision;
- the TaskRecord exists;
- the new payload is validated and its version-bound digest is computed before the write transaction;
- the caller supplies no arbitrary revision number; the next number is derived from authoritative aggregate state inside the write UoW.

Transaction algorithm:
1. Open one write UoW with `BEGIN IMMEDIATE`.
2. Read TaskRecord and its current revision in that transaction.
3. Resolve the current immutable revision exactly; do not trust a projection or caller cache.
4. Compare incoming digest/content/contract:
   - exact same digest + same canonical payload + same schema_version → return existing matching revision as duplicate; do not allocate;
   - digest collision/contradictory content or version → integrity failure;
   - changed content under an allowed revision-producing use case → allocate `current_revision + 1`.
5. Insert the new immutable TaskRevision row.
6. Update only TaskRecord.current_revision and updated_at_utc; never UPDATE the old revision.
7. Append the exact event(s) required by the owning lifecycle contract (including `task.revision_created` where applicable) and update the task projection from those persisted events.
8. Commit once; on any error rollback the revision, pointer, event, projection and audit metadata together.

The current design set does not define a public revision-update message or a complete business rule authorizing arbitrary new revisions. Therefore this section specifies persistence mechanics only. A concrete caller/use case must be defined by its owning contract before any implementation exposes revision creation. Until then, the only active intake behavior remains revision 1 creation, duplicate detection and conflict handling.

## 6. Repository and Port contracts

Retain the existing M2.9.3 aggregate write Port shape:

```python
class TaskRepository(Protocol):
    def get(self, task_id: TaskId) -> TaskRecord | None: ...
    def add(self, task: TaskRecord, revision: TaskRevision) -> None: ...
    def set_current_revision(self, task_id: TaskId, revision: int) -> None: ...
```

The exact-read Port remains the C05-F30/TR-READ addition:

```python
class TaskRevisionReadRepository(Protocol):
    def get_revision(
        self,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionReadRecord | None: ...
```

The write-side Repository contract must ensure:
- `TaskRepository.add(task, revision)` inserts the aggregate anchor and its initial immutable revision in the active UoW; it does not commit;
- `set_current_revision` changes only the TaskRecord pointer/timestamp and may only point to an already inserted revision of that task;
- a later-revision append needs an explicit aggregate-safe method (candidate: `add_revision(task_id, revision)`) or an equivalent method with the same invariant. Do not create a second independent TaskRevision writer if the aggregate Repository remains the authority;
- all revision reads/writes use the same UoW connection;
- no Repository opens a connection, commits, rolls back, retries, or writes an audit event independently.

Any Protocol signature adjustment must be reconciled once in the authoritative M2.9.3 Port inventory before implementation. This addendum does not claim the new method already exists in source.

## 7. Read-side contracts and query behavior

### 7.1 Exact revision read

Use the C05-F30 exact query:

`WHERE task_id = ? AND request_revision = ?`

Return all seven persisted fields as an immutable detached value. Only a complete valid snapshot with zero exact rows may return `None`. Unsupported contract version, malformed payload, identity contradiction, incomplete read, snapshot loss or adapter failure must raise a typed read failure and map through C05-F22. Never substitute current_revision, a newer revision, a projection, legacy TaskStore row or cache.

### 7.2 Read current aggregate and current revision

An internal consumer that needs the current request must:
1. enter one RO-UoW;
2. read TaskRecord;
3. if absent, return aggregate absence only after the lookup completes in a valid snapshot;
4. read exactly `(task_id, TaskRecord.current_revision)` through the TaskRevision reader;
5. if TaskRecord exists but the referenced revision is absent, raise an integrity failure; do not report TaskRevision absence as a normal not-found result;
6. consume the immutable revision and any other required authoritative facts before leaving the same UoW.

TaskRecord and TaskRevision must never be read from separate snapshots for one logical result.

### 7.3 Projection boundary and public API

- `task_state_projection` answers current task-state questions; it is not a source of payload, digest, schema_version or revision history.
- TaskRevision is authoritative for the immutable request content and version metadata.
- Existing `TaskQueryService` and Native Messaging v1 `task_get` must continue to return only the already-approved metadata fields. They must not expose `canonical_payload_json`, task parameters, or the full TaskRevision record.
- Internal verifier/read consumers may use the exact-read Port only within their approved predicate read-set. This design does not add a public Native Messaging message or capability.

## 8. Immutability, integrity and SQL failure behavior

The implementation must preserve the M2.9.2 no-UPDATE/no-DELETE triggers for TaskRevision. These triggers are a database backstop, not a substitute for Application invariants.

| Condition | Required outcome |
|---|---|
| Exact row insert succeeds | Continue within current UoW |
| Duplicate composite key | Roll back current write attempt; re-read in a new transaction only if classifying a proven duplicate is allowed |
| Duplicate `(task_id, task_digest)` | Same: prove exact payload/version equality before duplicate disposition |
| Same digest but different payload or schema_version | Integrity contradiction; never duplicate |
| FK failure at commit | Entire UoW fails; no accepted receipt |
| UPDATE/DELETE against TaskRevision | Trigger rejects; integrity/implementation defect |
| TaskRecord pointer references missing or foreign-task revision | FK/integrity failure; never repair silently |
| Unsupported schema_version | Fail closed before accepting persistence or authoritative read |
| Payload bytes do not round-trip exactly | Reject; never normalize or rewrite stored row |
| Disk full, I/O, busy timeout, read-only DB, corruption | Stable infrastructure/Application failure; never success |
| Commit outcome uncertain | Return no accepted receipt; close old connection and leave resolution to the existing recovery/commit-uncertain contract |

No failure is converted into an empty revision, `None`, zero matches or successful duplicate without a fresh authoritative proof.

## 9. Transaction and audit ordering

The complete new-task transaction contains:
- TaskRecord;
- TaskRevision revision 1;
- required task lifecycle event(s);
- task_state_projection;
- audit transaction grouping, sequence/hash-chain advancement and installation metadata updates owned by AuditEventRepository.

All are committed or rolled back together. The exact event payload fields, event order where normative, transaction membership and hash computation remain owned by the event catalogue and M2.9.6/M2.9.2 contracts. This document does not invent new event types or payload fields.

A successful Repository insert is not a successful TaskIntake operation. The only success boundary is a confirmed UoW commit. If commit result is uncertain, do not replay automatically and do not return accepted; apply the existing commit-uncertain/recovery process.

## 10. Focused implementation and integration test matrix

These are test specifications, not executed results.

| ID | Scenario | Required assertion |
|---|---|---|
| TRP-01 | New task intake | Revision 1, TaskRecord, required event(s), projection and audit head commit together |
| TRP-02 | Same task_id + same envelope digest + same payload/version | Existing revision returned as duplicate; no new revision |
| TRP-03 | Same task_id + different digest | Conflict row/event committed; original aggregate/revisions/projection unchanged |
| TRP-04 | Same digest but different payload text or schema_version | Integrity contradiction, never duplicate |
| TRP-05 | New revision via approved internal use case | Strictly increasing revision, old row unchanged, pointer/event/projection atomic |
| TRP-06 | Attempt to UPDATE/DELETE revision | Database trigger rejects |
| TRP-07 | Concurrent same-ID/same-digest intake | Exactly one revision 1; other observes duplicate |
| TRP-08 | Concurrent same-ID/different-digest intake | One winner; other records conflict; no overwrite |
| TRP-09 | Failure after TaskRecord insert | Rollback leaves no aggregate/revision/event/projection partial state |
| TRP-10 | Failure after revision insert | Rollback removes the uncommitted revision and TaskRecord |
| TRP-11 | Failure during event append or projection update | Whole transaction rolls back, including audit head metadata |
| TRP-12 | FK/unique/trigger constraint failure | No accepted receipt; stable mapped failure |
| TRP-13 | Commit error / process termination around commit | No false success; commit-uncertain path is exercised |
| TRP-14 | Exact revision exists | All seven persisted fields round-trip exactly |
| TRP-15 | Requested revision absent in valid snapshot | Only this case returns `None` |
| TRP-16 | TaskRecord points to missing revision | Integrity failure, not ordinary absence |
| TRP-17 | Current TaskRecord and revision read | Both resolve from one RO-UoW connection/snapshot |
| TRP-18 | Newer revision exists | Exact older revision read returns the requested older row, not current |
| TRP-19 | Unknown contract key | Fail closed; no current-default substitution |
| TRP-20 | Payload Unicode/numeric boundary vectors | Exact JCS bytes and digest agree with shared golden vectors |
| TRP-21 | Legacy payload_sha256 presented as TaskRevision digest | Rejected by type/profile boundary |
| TRP-22 | Native Messaging task_get | No canonical payload or revision body leaks to Extension |
| TRP-23 | RO-UoW query path | No DDL/DML/migration and all readers share the same snapshot |
| TRP-24 | Repository method called outside UoW | Lifecycle failure; no hidden connection or lazy read |

Test fixtures must use an isolated temporary database created from the exact supported schema/migration revision. Concurrency tests use a separate writer connection. Tests pin Python and SQLite versions, verify connection identity, inspect forbidden fallback queries, and assert both committed rows and absence of partial rows after rollback.

## 11. Module responsibility map

| Module | Responsibility |
|---|---|
| `application/task_request_factory.py` | Strict input validation and payload JCS canonicalization |
| TaskRevision construction service/factory | Resolve exact contract key and compute version-bound envelope digest |
| `domain/task.py` or existing Domain aggregate module | Immutable TaskRecord/TaskRevision and distinct digest value types |
| `ports/repositories.py` | Aggregate TaskRepository write contract and exact TaskRevision read Protocol |
| `ports/unit_of_work.py` | Expose task, revision reader, conflict, audit and projection repositories |
| `application/services/task_intake.py` | Own initial-intake UoW, duplicate/conflict classification and result mapping |
| Internal revision-producing Application service | Own separately defined authorized revision append use case |
| `infrastructure/sqlite/task_repository.py` | TaskRecord and TaskRevision aggregate writes; pointer update |
| `infrastructure/sqlite/task_revision_read_repository.py` | Exact composite-key read and strict row conversion |
| `infrastructure/sqlite/unit_of_work.py` | One connection, BEGIN IMMEDIATE, commit/rollback and lifecycle |
| AuditEventRepository / ProjectionRepository | Append events, update audit head and projections inside same transaction |
| `bootstrap.py` | Construct connection-scoped repositories; no global connection |

These are target responsibilities, not claims that the named modules already exist. Reuse existing modules and types where possible; do not create duplicate Ports or parallel persistence implementations.

## 12. Design closure and remaining implementation gates

**Specified in this design:**
- persisted aggregate and revision fields/invariants;
- distinction between initial intake, duplicate/conflict, and later revision append;
- payload canonicalization and version-bound envelope digest pipeline;
- same-task duplicate and conflict semantics;
- deferred-FK-safe initial insertion order;
- single-connection write transaction and atomic event/projection integration;
- exact revision read and current-revision read composition;
- projection and Native Messaging disclosure boundaries;
- immutable-row enforcement, commit-uncertain behavior and a 24-case test matrix.

**Still required before implementation can be considered complete:**
1. Reconcile the exact TaskRevision digest value type with the existing TaskRequestFactory/Domain `TaskDigest` representation; do not reuse the current field until its semantic input is proven.
2. Reconcile the proposed later-revision append method with the authoritative M2.9.3 Repository Protocol inventory.
3. Ensure event payloads and transaction membership use the exact owning event catalogue; this document deliberately does not invent missing event schema.
4. Define the caller/business rule for any later-revision creation operation before exposing it.
5. Implement only after the separate implementation authorization gate is satisfied; then execute TRP-01..TRP-24 and record exact source commit/test evidence.

This closes the end-to-end technical design description. It does not assert that TaskRevision persistence exists in the current Host source, that the design has been implemented, or that any test passed.

## 13. Explicit non-authorization

No runtime source, DDL, migration, database, test, CI workflow, Native Messaging contract, Executor, credential, PR state, or operating-system process was changed or executed. `execution_enabled=false`; all Executors remain disabled.
