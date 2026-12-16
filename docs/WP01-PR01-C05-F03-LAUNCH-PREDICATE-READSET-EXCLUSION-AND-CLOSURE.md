# WP01 PR01 — C05-F03 Launch Predicate Read-Set Exclusion and Closure

- Date: 2026-12-16
- Status: **C05-F03 CLOSED — CURRENT LAUNCH PREDICATE DESIGN**
- Scope: resolve whether TaskRevision, revision binding, Policy/Authorization binding or Projection reads are mandatory for the currently admitted Launch Evidence predicate.
- Controlling predicate: AUTH-31.2.9, reconciled by AUTH-31.2.10.
- Implementation status: NOT IMPLEMENTED; Launch Evidence verification remains BLOCKED by separate LA-01, LV-01/LV-02, VS-01 and adapter-evidence gates.

## 1. Decision

For the currently admitted Launch case:
- EvidenceType = `launch`;
- Evidence `source_type=native_host`;
- owning event = `execution.start_failed@1`;
- Evidence association = exact `task_id + execution_attempt_id`;
- event envelope association = exact `task_id + execution_attempt_id + host_session_id`, with `host_session_id` remaining event-envelope-only.

**TaskRevision and all revision-specific/policy-binding reads are explicitly EXCLUDED from the mandatory Launch read set.** The existence of TaskRevision, `TaskRecord.current_revision`, request digests, Policy bindings or other versioned records does not make them dependencies of this Launch predicate.

This closes C05-F03 for the current Launch predicate. It does not prohibit a separate future predicate from requiring an exact revision or binding; such a predicate must independently name its source contract, identity, reader, same-snapshot association and failure behavior before implementation.

## 2. Authoritative reconciliation

AUTH-31.2.10 XCR-01 resolves the question: the current Launch predicate does not require TaskRevision, `current_revision`, `request_revision`, `request_digest` or Policy binding. It validates Task identity and the Evidence/Attempt/event associations using the exact admitted identifiers.

AUTH-31.2.10 XCR-02 resolves the projection scope: Projection cursor references are not required to prove transaction-group membership. That proof uses authoritative transaction metadata and complete event membership. Projections remain excluded from Launch event existence, absence, uniqueness, authority and association.

The prior C05-F03 document's blank conditional rows are therefore resolved for this predicate; they are not blockers and are not silently treated as optional.

## 3. Closed predicate-to-reader mapping

| Predicate facts | Status for Launch | Authoritative read capability | Required check |
|---|---|---|---|
| Evidence identity, type, source type, task_id, execution_attempt_id | REQUIRED | Immutable Evidence reader | Exact Evidence ID; type=launch; source_type=native_host; preserve exact association pair |
| Attempt identity and task association | REQUIRED | Authoritative ExecutionAttempt reader | Exact attempt ID; Attempt.task_id equals Evidence.task_id |
| Task identity | REQUIRED | Authoritative Task reader | Exact task ID; equality across Evidence, Attempt and event |
| TaskRevision exact row | **EXCLUDED** | None in Launch predicate | No read of request_revision/current_revision/digest/version |
| Revision-specific binding | **EXCLUDED** | None | No inferred or generic binding relation |
| Policy/Authorization binding | **EXCLUDED** | None | M2.9.5 authorization requirements are not imported into Launch |
| Event envelope and payload | REQUIRED | Authoritative event-ledger reader | Exact event type/version, Host authority, evidence_id, task_id, attempt_id and existing payload semantics |
| Complete event prefix and uniqueness | REQUIRED | Event-page reader + ledger-head/hash-profile reader | Complete contiguous scan from genesis through captured head; cardinality only after complete proof |
| Transaction-group metadata and membership | REQUIRED | Transaction-group metadata/membership reader | Exact group identity, expected count, ordinal/sequence continuity and complete membership |
| Projection cursor / derived projection row | **EXCLUDED** | None in Launch event/transaction proof | No projection establishes event existence, uniqueness, association or transaction membership |
| Schema/authority validators | REQUIRED | Existing owning schema/authority contracts | Validate existing event and record contracts; no new format/version inferred |
| RO-UoW lifecycle | REQUIRED cross-cutting | One ReadOnlyUnitOfWork, one connection, one stable snapshot | All required readers enlisted; invalidation discards the entire read set |

No new reader, repository, field, foreign key, digest, table, projection dependency, ReasonCode or event is created by this decision.

## 4. Relationship and association rules

1. The Launch Evidence association remains `task_id + execution_attempt_id`; no `request_revision` is added.
2. The Attempt is resolved by the exact Evidence.execution_attempt_id; its task_id must equal Evidence.task_id.
3. The Task is resolved by the exact shared task_id; no current_revision read is needed for this predicate.
4. The event must reference the exact Evidence ID and match the same task_id and execution_attempt_id. `host_session_id` is validated as an event-envelope field, not a new Evidence association or HostSession lookup.
5. Transaction membership is established from the authoritative transaction-group metadata and complete event member set, not from Projection cursors, timestamps, sequence proximity alone, or aggregate state.
6. All required facts are read in one active RO-UoW snapshot. No independent connection, cache, current-state fallback, projection fallback or partial-result reuse is permitted.

## 5. Boundaries with other contracts

- C-02 `TaskRevisionReadRepository.get_revision(task_id, request_revision)` remains a valid exact-read capability for use cases that actually require TaskRevision. This decision does not delete or weaken that port.
- C-03/F01 continues to govern the persisted TaskRevision ContractVersion selector and registry.
- F02 continues to govern duplicate/atomic revision writes.
- F05 continues to govern UTF-8 database encoding and TEXT byte roundtrip.
- M2.9.5 AuthorizationService's revision/digest/Policy-binding checks remain applicable to its own authorization workflow. They are not silently transplanted into Launch Evidence.
- A future Launch predicate change that adds revision or binding dependency requires a new explicit predicate revision and a new read-set mapping; no existing data field is enough to imply the dependency.

## 6. Remaining Launch blockers are separate

This closure does not make Launch Evidence verification ready. The following remain blocked and are not solved by adding TaskRevision reads:
- LA-01: durable independent revalidation of the Host process-creation API observation;
- LV-01/LV-02: Evidence record format/version authority and historical compatibility;
- VS-01: explicit failed/rejected status vocabulary and transition mapping;
- concrete M2.9.3/M2.9.6 reader implementations, same-snapshot adapter conformance, complete event pagination, transaction-group membership and hash-chain evidence.

These are independent gates. No generic BindingRepository or extra TaskRevision association is a substitute.

## 7. Acceptance criteria

Implementation acceptance must prove:
1. Launch use case does not call TaskRevision or Policy/Authorization binding readers under the current predicate.
2. Launch association validation uses exact Evidence.task_id + Evidence.execution_attempt_id and the event's existing envelope fields.
3. Attempt.task_id and Task identity equality are checked from authoritative records.
4. Complete event scan, ledger head/hash proof and transaction-group membership use authoritative readers in one RO-UoW snapshot.
5. Projection rows/cursors are not consulted to determine event existence, uniqueness or transaction membership.
6. A future predicate revision cannot silently expand the read set without explicit contract and tests.
7. All unrelated LA-01/LV-01/LV-02/VS-01 and adapter readiness gates remain blocked until their own evidence passes.

No implementation or tests are claimed as executed.

## 8. Closure

**C05-F03 is CLOSED — DESIGN for the current admitted Launch predicate.** The exact predicate-to-reader scope is explicit: TaskRevision, revision binding, Policy/Authorization binding and Projection cursor reads are excluded; Evidence, Attempt, Task, event ledger, ledger head/hash metadata, transaction-group metadata and RO-UoW lifecycle are required.

This is a project technical decision under the single-developer workflow. No owner signature or independent review is a gate. Runtime adapter evidence remains required.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
## 9. LA-01 durable observation reader added — 2026-12-16

This section supersedes the required-reader enumeration in §§6–8 only to add the LA-01 authority established by `docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md`.

The current Launch predicate additionally requires exactly one ProcessCreationObservation for the referenced execution_attempt_id. It must be read through its dedicated repository in the same active RO-UoW and stable snapshot as Task, Attempt, Evidence, the authoritative event ledger, ledger head/hash metadata and transaction-group metadata/membership. The observation's task_id, execution_attempt_id and host_session_id must match the exact Task/Attempt and event envelope. Its captured API result, adapter identity, format and digest must validate, and its observation commit must precede the business event transaction.

The following exclusions remain unchanged: TaskRevision, request_revision, current_revision, request_digest, revision-specific binding, Policy/Authorization binding and Projection cursor reads are not part of this predicate. host_session_id remains event-envelope context and is not added to the Evidence manifest association. The existing Launch association remains task_id + execution_attempt_id.

C05-F03 remains CLOSED — DESIGN for the updated current predicate read set, including ProcessCreationObservation. Physical schema/migration, concrete adapter, exact Windows failure eligibility matrix and implementation evidence remain open under LA-01. No runtime readiness or verification PASS is implied.
