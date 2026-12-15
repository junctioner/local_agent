# WP01 PR01 C-02 — Unified Read Contract Closure Package v1

- Status: AUTHOR-SIDE INTEGRATED CANDIDATE; **NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Scope: consolidate TaskRevision exact-read, WP03 PolicyEvaluation event query, WP05/WP06 read sets, error/absence semantics, UoW transaction binding, and event-chain verification requirements.
- Supersedes: none. This package consolidates, but does not replace, its source audits and candidates.
- Safety baseline: fresh-only; no historical import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

## 1. Executive disposition

C-02 remains OPEN. This package establishes one integrated candidate boundary and identifies the decisions still required. It does not claim that any proposed Port, error code, query implementation, or verification shortcut has been approved.

The source review establishes five findings:

1. M2.9.3 already provides Task and Task Projection reads in both RO-UoW and Write UoW. Do not add duplicate repositories for those facts.
2. M2.9.3 does not provide exact TaskRevision reads. WP05 Phase B and WP06 admission need this read inside their active Write UoW, not merely in an earlier RO snapshot.
3. WP03's existing `AuditEventRepository.read_after(sequence_no, limit)` is global sequence pagination and must retain its existing signature. It is not a TaskId/revision query.
4. WP06 must verify authoritative PolicyEvaluation event facts in the same admission Write UoW. Task Projection=ELIGIBLE is not a substitute for those events. No `policy_evaluations` table or dedicated PolicyEvaluation projection is introduced by this candidate.
5. A TaskId/revision-filtered event subset cannot, by itself, prove the global audit hash chain. Until a sound chain-verification boundary is specified and implemented, the queried PolicyEvaluation facts are not eligible to authorize WP06 admission.

## 2. Source baseline and non-regression constraints

### 2.1 Existing UoW capabilities

M2.9.3 defines Task reads and Task Projection reads on both UoW surfaces:

- RO-UoW: `tasks.get(task_id)`, `projections.get_task(task_id)`.
- Write UoW: `tasks.get(task_id)`, `projections.get_task(task_id)`.

M2.9.3 also requires one SQLite connection per UoW, with all repositories sharing that connection. Repositories do not create connections, own transactions, commit, roll back, or close the UoW.

Consequences:

- Reuse the existing Task and Task Projection repositories.
- Any new read Port is a repository surface owned by the active UoW.
- The RO-UoW's first read establishes/uses its SQLite snapshot; all reads in that UoW share it.
- The Write UoW reads and writes on its single connection under its active `BEGIN IMMEDIATE` transaction.

### 2.2 Existing EventStore boundary

WP03 defines `AuditEventRepository.append(events)` and `read_after(sequence_no, limit)`. The signatures remain unchanged. `read_after` remains global sequence pagination; it must not be overloaded or silently reinterpreted as a task/revision exact query.

M2.9.2 already defines `audit_events` fields including `event_type`, `event_schema_version`, `sequence_no`, `task_id`, `request_revision`, `transaction_id`, `transaction_ordinal`, `payload_json`, `previous_event_hash`, and `event_hash`. It also defines `audit_transactions` and the indexes `idx_audit_events_task_sequence(task_id, sequence_no)` and `idx_audit_events_type_sequence(event_type, sequence_no)`.

This package does not require a new table, column, or index. The existing task-prefix index can support the initial task filter; revision remains a residual predicate. Any new composite index requires measured query-plan and workload evidence.

### 2.3 Owner-adopted constraints

This candidate does not alter owner-adopted decisions, including RFC 8785 JCS, the exact PR01-D payload digest semantics, the independent version-bound TaskRevision digest, the complete case-sensitive ContractVersion selector, F02 duplicate semantics, and `UNIQUE(task_id, task_digest)`.

No digest envelope byte framing is declared adopted by this document. The C-01 v2 envelope remains a separate candidate until explicitly adopted.

## 3. Candidate read Ports

The following interfaces are proposed for review. They are not current implemented contracts.

### 3.1 TaskRevision exact read

```python
class TaskRevisionReadRepository(Protocol):
    def get_exact(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionStoredRecord | None: ...
```

Candidate immutable stored record fields:

- `task_id`
- `request_revision`
- `task_digest`
- `canonical_payload_json` (exact text returned by the supported SQLite adapter)
- `schema_version`
- storage-class evidence sufficient to establish that the stored value is SQLite TEXT

The exact SELECT shape in the TaskRevision exact-read candidate is retained as a query proposal, not a frozen SQL implementation. The adapter must not parse and reserialize the payload to establish byte identity.

Candidate UoW exposure:

```python
class ReadOnlyUnitOfWork(Protocol):
    task_revisions: TaskRevisionReadRepository
    # existing repositories remain unchanged

class UnitOfWork(Protocol):
    task_revisions: TaskRevisionReadRepository  # read-only surface
    # existing write repositories remain unchanged
```

The same typed read-only Port is exposed on both UoWs. On Write UoW it remains read-only as a repository surface, while sharing the current write transaction's connection. It must not create a second connection or snapshot.

The supported adapter must enforce the F05 byte invariant:

`canonical_utf8_bytes_supplied == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)`

A successful row retrieval alone does not prove complete ContractVersion resolution, canonical payload validity, or TaskRevision digest validity. These are distinct validation stages and must not be collapsed into a single “verified” label.

### 3.2 PolicyEvaluation event query

Candidate separate read-only Port:

```python
class AuditEventQueryRepository(Protocol):
    def list_for_task_revision(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
        event_types: tuple[EventType, ...] | None = None,
    ) -> tuple[AuditEventReadRecord, ...]: ...
```

Expose the same read-only query surface from RO-UoW and Write UoW. The repository:

- reuses the active UoW's one connection and snapshot/transaction;
- returns immutable typed records, not sqlite3 rows, cursors, or connections;
- performs no append, update, delete, commit, projection mutation, repair, or migration;
- accepts only a Host-owned EventType allowlist, never caller-supplied SQL identifiers;
- returns rows ordered strictly by `sequence_no ASC`;
- joins each event to its `audit_transactions` row and retains transaction metadata needed for validation;
- never treats a missing transaction row as a successful filtered-out event.

The query must not sort by event timestamps. `evaluation_id` is in the event payload, not a dedicated indexed column; it is validated after the task/revision event set is read. Do not invent an `evaluation_id` SQL predicate.

### 3.3 Preserve existing repository contracts

- Keep `AuditEventRepository.append` and `read_after` unchanged.
- Keep existing Task and Task Projection repositories unchanged.
- Do not add a physical `policy_evaluations` table.
- Do not add a PolicyEvaluation projection solely to avoid querying authoritative events.
- Do not route F02 TaskId-prefix duplicate scanning to RO-UoW; it remains part of the existing Write UoW idempotency operation.

## 4. UoW and transaction binding rules

These rules are proposed as a common contract:

1. Each UoW owns exactly one SQLite connection.
2. Every repository attached to that UoW uses that connection.
3. RO-UoW reads share one valid read snapshot.
4. Write UoW reads and writes share the active `BEGIN IMMEDIATE` transaction.
5. Repository methods never begin/commit/rollback transactions and never open hidden connections.
6. Returned records are detached immutable values; no live cursor/connection escapes the UoW.
7. A successful empty result is possible only after the complete query succeeds against a valid snapshot/transaction.
8. SQL, connection, snapshot, decode, storage-class, schema, transaction-linkage, or integrity failures are never converted to an empty result.
9. Phase A data from a closed RO-UoW is not evidence of current state during Phase B or admission. The owning Write UoW must reread and compare the required facts.
10. No automatic retry is authorized. Any future approved read retry must create a new UoW/snapshot and repeat the complete read set, not retry an isolated repository call.

## 5. Consumer read sets

### 5.1 WP05 PolicyEvaluation — Phase A (RO-UoW)

Within one RO-UoW snapshot, read:

- TaskRecord, including `task_id`, `current_revision`, and `request_digest`;
- Task Projection;
- exact TaskRevision by `(task_id, request_revision)`;
- the authoritative policy-event facts required by the owning WP05 predicate, if that predicate requires persisted prior events.

Validate that the TaskRecord's current revision, TaskRevision identity/digest, and Projection state agree under the WP05 contract. Resolve the complete ContractVersion mapping and verify the exact TaskRevision payload/digest using the adopted C-01/F05 contract when available.

After the RO-UoW closes, Catalog/Settings loading, ResourceResolver work, and pure policy computation occur outside the SQLite write transaction as WP05 specifies. The closed snapshot is not retained as an authorization token or as proof that the data is still current.

### 5.2 WP05 PolicyEvaluation — Phase B (Write UoW)

Before appending policy events, reread inside the same Write UoW:

- TaskRecord and current revision/request digest;
- exact TaskRevision for the expected revision;
- Task Projection;
- any persisted policy binding facts required by the WP05 contract.

Compare them with the immutable Phase A inputs and the independently established Catalog/Settings revision/digest and ResourceIdentity facts. If any binding changed, the evaluation is stale and must not be committed as eligible.

Only after all owning predicates pass may the policy event batch, task state transition, and Task Projection update be written in the same UoW transaction. The policy-event transaction grouping must follow the adopted WP03/WP05 event contract; this candidate does not create a new event type or alter the event payload schema.

### 5.3 WP06 Authorization admission (Write UoW)

Inside the admission `BEGIN IMMEDIATE` Write UoW, read and validate as one consistent read set:

- TaskRecord, including current revision and request digest;
- exact TaskRevision at that revision;
- Task Projection, which must satisfy the WP06 ELIGIBLE predicate;
- authoritative PolicyEvaluation events for the exact task/revision;
- the associated policy, resource, and settings bindings required by WP06;
- any existing authorization facts needed to enforce admission idempotency/cardinality.

The TaskRevision digest must bind to the TaskRecord request digest under the approved contract. The PolicyEvaluation must still satisfy the WP06 allow-candidate predicate and match the current bindings. Projection=ELIGIBLE alone is insufficient.

Only after the full read set is validated may authorization admission facts be written. Reads, authorization writes, and their required audit events must be within the same Write UoW transaction. A mismatch, missing required fact, incomplete event group, or unverifiable event history must fail closed and must not create an authorization request.

This candidate does not enable production authorization, credential issuance/consumption, attempt creation, or execution.

## 6. PolicyEvaluation event-set validation

The event query returns a candidate event set; it does not by itself establish semantic completeness. The Application-level owning predicate must validate:

1. Every event envelope and event-type/version pair against the authoritative WP03 registry.
2. Every payload against its exact schema and domain invariants.
3. Every event's task/revision identity against the query key.
4. Every event's transaction reference against a real `audit_transactions` row.
5. Transaction purpose, expected event count, first/last sequence, transaction ordinal continuity, and actual membership against the authoritative transaction contract.
6. The required `policy.evaluated@2` event and its matching terminal policy event(s) through the same `evaluation_id`.
7. Any required `task.state_changed` event and Task Projection relationship under the owning WP05/WP06 predicate.
8. Event sequence ordering by `sequence_no`, never by timestamps.

The existing source documents establish that `policy.evaluated@2` contains the PolicyEvaluation snapshot and that `policy.denied@2` or `policy.candidate_eligible@2` refers to the same `evaluation_id`. They also establish same-UoW transaction grouping for the policy event batch and associated state/projection changes.

However, this candidate does **not** silently freeze a new terminal-cardinality rule. The exact cardinality of terminal policy events per evaluation, whether every evaluation must have exactly one terminal event, and the precise `causing_event_id` linkage requirements must be reconciled against the authoritative event contract and explicitly adopted. Until then, these are unresolved validation-contract fields, not assumed facts.

A partial event set, missing transaction row, malformed payload, duplicate/contradictory evaluation linkage, or incomplete transaction group cannot be interpreted as “no policy evaluation” or “policy denied” by default. The owning predicate must classify the outcome using an adopted error/result contract.

## 7. Global hash-chain verification boundary

### 7.1 Non-negotiable limitation

Filtering `audit_events` by `task_id` and `request_revision` yields a subset of the global event stream. The subset does not contain all intervening events and therefore cannot independently prove:

- global sequence continuity;
- the predecessor hash for every omitted event;
- the global chain head at the relevant boundary;
- absence of tampering or deletion outside the filtered subset.

Consequently, validating the hashes of only the returned task/revision events is not equivalent to verifying the global hash chain. No WP06 admission decision may treat such subset-only validation as proof of a valid global ledger.

### 7.2 Acceptable strategy families — not yet selected

A future adopted design must choose and fully specify one of the following families:

**A. Verify the complete authoritative prefix.** Starting from the trusted genesis state, read and verify every global event through the maximum relevant sequence in strict sequence order, including transaction metadata and each previous/event hash relation. The verification must be bound to the same database snapshot/transaction used for the admission read set. Performance, memory, paging, and bounded resource behavior require explicit design and measurement; no truncation or “verify only nearby events” shortcut is allowed.

**B. Use a verified checkpoint with a complete trust contract.** A checkpoint may be used only if its authenticity and binding to the exact database snapshot are independently established. The contract must define how the checkpoint was produced, what sequence and chain hash it certifies, how it is protected against rollback/replacement, how it is bound to the current database identity and snapshot, how checkpoint gaps are detected, and how the suffix from checkpoint to target sequence is fully verified. A checkpoint that is merely stored in the same mutable database without an independently established trust anchor is not sufficient.

The current design baseline does not supply an admission-trusted checkpoint contract. Therefore strategy B is not currently available for WP06 admission.

### 7.3 Required fail-closed disposition

Until strategy A is implemented and accepted, or a complete strategy B is adopted and independently validated, the event history result for an admission requiring ledger integrity is `UNVERIFIABLE`. It must not be downgraded to PASS based on the filtered event subset, nor translated into a business-level “no eligible policy evaluation” result.

The query Port and the chain verifier are separate responsibilities. Query success means only that the requested rows were retrieved successfully; it does not imply ledger integrity.

## 8. Absence, error, and integrity semantics

The following distinctions are mandatory at the semantic level. Concrete Application error identifiers remain unresolved and must not be invented here.

| Condition | Repository-level result | Owning-predicate disposition |
|---|---|---|
| Exact key query completed on a valid snapshot; zero rows | `None` | Predicate decides whether absence is MISSING or a contradiction |
| Full event query completed on a valid snapshot; zero rows | empty tuple | Predicate decides whether no events is valid or missing required facts |
| TaskRecord.current_revision points to no corresponding TaskRevision | not ordinary absence | established referential/integrity contradiction; fail closed |
| SQL/connection/snapshot failure | error, never `None`/empty | UNAVAILABLE or UNVERIFIABLE per authoritative contract |
| Non-TEXT storage class, decode/strict UTF-8 failure, malformed row | error, never `None` | integrity/adapter failure; fail closed |
| Unknown or incomplete ContractVersion mapping | validation error | fail closed; do not guess or fall back |
| Digest mismatch or contradictory identity/binding | validation error | established integrity contradiction when evidence is conclusive; otherwise UNVERIFIABLE |
| Missing transaction metadata or invalid transaction grouping | validation error | FAIL or UNVERIFIABLE according to whether contradiction is established |
| Filtered event subset without global chain proof | query may succeed | ledger integrity remains UNVERIFIABLE |

Important distinctions:

- `None` and empty tuple are reserved for successful complete queries that found no matching rows.
- A missing TaskRevision referenced by TaskRecord.current_revision is a proven relationship contradiction if the snapshot and exact read are valid; it is not an ordinary optional absence.
- `PASS/FAIL/UNVERIFIABLE` are verification dispositions, not Application error codes.
- Event ReasonCodes are event-scoped domain vocabulary, not general SQLite/Repository error identifiers.
- Existing `ApplicationError(code, safe_message, retryable=False)` is a generic shape; the authoritative stable code set and exact infrastructure-to-Application mapping remain undefined.
- No retry is implied by `retryable`; no automatic retry is authorized by this package.

## 9. Explicit unresolved decisions required to close C-02

C-02 cannot be marked closed until all of the following have an authoritative disposition:

1. **Port adoption:** approve, amend, or reject `TaskRevisionReadRepository.get_exact` and its exposure on both RO-UoW and Write UoW.
2. **Stored record contract:** freeze immutable fields, SQLite storage-class evidence, strict text adapter boundary, and the separation between row retrieval and full digest verification.
3. **Event query adoption:** approve, amend, or reject `AuditEventQueryRepository.list_for_task_revision`, including its event-type filter and typed result.
4. **Transaction metadata contract:** identify the authoritative validator and exact transaction membership/ordinal/count rules the query consumer must invoke.
5. **Policy event cardinality:** resolve terminal-event cardinality and `evaluation_id` / `causing_event_id` linkage against the authoritative event schema.
6. **Error taxonomy:** define stable Application error identifiers and exact mappings for SQL, connection, snapshot, decode, storage-class, schema, selector, digest, binding, transaction, and integrity outcomes.
7. **Absence ownership:** specify per consumer which successful zero-row outcomes are valid MISSING, and which referenced-but-absent records are integrity contradictions.
8. **WP05 read-set adoption:** freeze Phase A and Phase B required facts and stale-input comparison rules.
9. **WP06 admission read-set adoption:** freeze the exact Task/TaskRevision/Projection/PolicyEvaluation/binding read set and same-Write-UoW atomic boundary.
10. **Global chain verification:** select and specify complete-prefix verification or a fully trusted checkpoint protocol. No current trusted checkpoint is assumed.
11. **Performance evidence:** measure the task/revision query plan and, if needed, propose a composite index with evidence. Measure complete-prefix verification cost before proposing any checkpoint optimization.
12. **Independent review:** independently verify source traceability, interface compatibility, failure semantics, transaction binding, and security fail-closed behavior.
13. **Formal adoption record:** record the authorized decisions in the owning technical contract/adoption record before implementation.

## 10. Implementation and schema impact

If the candidate Ports are adopted, the likely implementation impact is limited to UoW repository surfaces and their SQLite adapters, plus application-level read-set orchestration and verification. That is a prospective impact statement, not an implementation plan authorization.

This package does not authorize:

- runtime code changes;
- DDL, migration, table, column, trigger, or index changes;
- new PolicyEvaluation table or projection;
- changes to existing EventStore append/read_after signatures;
- changes to owner-adopted digest, F02, F05, or fresh-only decisions;
- tests being represented as passed without execution;
- production authorization, credential, attempt, or Executor activation.

## 11. Status

- C-02: **OPEN**.
- WP01 E1: **NOT PASSED**.
- WP03 implementation: **NOT STARTED / BLOCKED by WP01 E1**.
- Runtime/DDL/tests modified by this package: **none**.
- Tests executed by this package: **none**.
- Owner adoption or independent review claimed: **none**.

## 12. Source documents inspected

- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md`
- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/M2.10.10-WP05-HOST-POLICY-ENGINE-RESOURCE-RESOLVER-DESIGN.md`
- `docs/M2.10.11-WP06-CONFIRMATION-RENDERER-AUTHORIZATION-DOMAIN-DESIGN.md`
- `docs/WP01-PR01-C02-M2-9-3-DUAL-UOW-READ-PORT-CLOSURE-CANDIDATE-v1.md`
- `docs/WP01-PR01-C02-WP03-POLICY-EVALUATION-EVENT-QUERY-CANDIDATE-v1.md`
- `docs/WP01-PR01-C02-ERROR-TAXONOMY-AND-READ-PORT-AUDIT-v2.md`
- `docs/WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v2.md`

This integrated package is an author-side proposal only. It does not amend or supersede the authoritative source documents or the owner adoption record.
