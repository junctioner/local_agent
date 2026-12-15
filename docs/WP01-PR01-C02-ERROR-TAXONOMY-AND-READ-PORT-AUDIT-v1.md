# WP01 PR01-C02 — Exact-Read Error Taxonomy and Port Audit v1

- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE AUDIT; C-02 REMAINS OPEN**
- Scope: cross-check the TaskRevision exact-read candidate against the existing Domain ReasonCode registry, Domain errors, M2.9.3 Application/Ports contracts, and the project-owner adoption record.
- Safety: no runtime code, DDL, migration, tests, production behavior, or owner-adopted decision is changed or authorized.

## 1. Executive finding

The existing design has a generic Application result/error shape, but it does not yet provide an authoritative TaskRevision read-error taxonomy or a concrete TaskRevision read Port.

M2.9.3 §6.1 names `ApplicationError(code, safe_message, retryable=False)`. Its §11 says ApplicationError represents use-case failure, while §7 establishes read-only UoW and repository ownership. However, the current WP01 implementation contains only the small Domain error set in `host/clea_host/domain/errors.py`; there is no implemented ApplicationError class/module and no registered stable Application error-code catalogue in the inspected branch.

The closed ReasonCode registry is event-scoped and currently contains 44 explicitly named codes. Its metadata sets every code's `retryable` value to false. The registry is not a generic infrastructure/read-failure catalogue and must not be extended with invented TaskRevision/SQLite codes merely to fill this gap.

The project-owner adoption record's C05-F04 disposition is controlling for semantics:
- valid absence requires a complete successful authoritative lookup in an active, valid, stable snapshot;
- read failure, unsupported data, incomplete results, missing required readers, and snapshot invalidation cannot become `None`, empty results, MISSING, or negative verification;
- preserve M2.9.6's distinction between FAIL (positively established persisted integrity contradiction) and UNVERIFIABLE (proof could not be completed);
- exact Application error identifiers/typed exceptions, owner mapping, and retry eligibility remain OPEN;
- any approved retry must begin a new RO-UoW and repeat the complete read set.

The detailed F04 decision artifact is referenced by the adoption record but is not present in the inspected branch tree. This audit therefore relies on the adopted F04 semantic summary recorded in the owner adoption record and does not claim to have independently reviewed the missing source artifact.

## 2. Existing authoritative surface

### 2.1 Domain errors actually implemented

`host/clea_host/domain/errors.py` currently defines:
- `DomainError`
- `InvalidStateTransitionError`
- `UnknownReasonCodeError`
- `ReasonCodeEventMismatchError`
- `CanonicalizationFailure` (with `code = "JCS_INPUT_INVALID"`)

None is a typed SQLite read, UoW snapshot, TaskRevision integrity, ContractVersion resolution, or binding-read error. Do not overload `CanonicalizationFailure` for persisted-row decode or database adapter failures.

### 2.2 ReasonCode registry actually implemented

`host/clea_host/domain/reason_codes.py` defines a closed, event-scoped registry. The tested registry contains 44 codes; every current registry entry has `retryable=False`. `parse_reason_code(value, event_type)` rejects unknown values and event-scope mismatches.

Consequences:
- Existing `POLICY_UNAVAILABLE` is a policy-domain event ReasonCode, not a general database/reader unavailable code.
- Existing `RESOURCE_UNAVAILABLE`, `SECRET_UNAVAILABLE`, and `POLICY_VERSION_UNSUPPORTED` are scoped to their registered domains/events; they are not reusable aliases for TaskRevision reads.
- `ExecutionBlocker` is a separate enum and is not an error taxonomy.
- Do not emit read/adapter failures as audit event ReasonCodes unless an authoritative event contract explicitly requires and scopes that code.

### 2.3 M2.9.3 Application and Port contracts

M2.9.3 §6.1 defines the generic ApplicationError shape:
`ApplicationError(code, safe_message, retryable=False)`.

M2.9.3 §7 establishes:
- repositories do not own transactions or connections;
- repositories share the active UoW connection;
- read-only repository interfaces are distinct from writable interfaces;
- `ReadOnlyUnitOfWork` owns the stable read transaction/snapshot and exposes no commit/add/update/delete;
- Application Services receive UoW factories by constructor injection;
- SQL/SQLite exceptions are converted at the Infrastructure-to-Application boundary;
- commit failures do not return success; unknown exceptions are not swallowed.

The current M2.9.3 `ReadOnlyUnitOfWork` example exposes `tasks`, `results`, and `projections`, but no `task_revisions` repository. The C-02 v2 proposal's `task_revisions: TaskRevisionReadRepository` is therefore a proposed Port extension, not an already adopted or implemented Port.

M2.9.3 §11's ApplicationError is a design shape only in the inspected current code: no concrete ApplicationError class, stable code enum/registry, or TaskRevision mapping is implemented.

## 3. Required semantic outcome model

The following labels describe read/proof dispositions. They are not proposed new ReasonCodes or new public API identifiers.

| Semantic disposition | Meaning | May return record/None? | Required handling |
|---|---|---|---|
| FOUND | Complete exact lookup returned one row and row identity matches request | record | Continue version resolution and digest verification as separate stages |
| MISSING | Complete successful exact lookup returned zero rows in a valid stable snapshot, and the owning predicate permits absence | None/absence result | Do not substitute current_revision, projection, newer revision, or legacy snapshot |
| INCOMPLETE | Required reader/read-set member is not defined or not executed | No | Cannot conclude MISSING or verification |
| UNAVAILABLE | Connection, SQL, driver, or snapshot operation cannot complete | No | Surface safe Application failure; no false absence |
| UNVERIFIABLE | Proof cannot be completed (including unsupported version/data or invalidated snapshot) | No positive verification | Preserve this disposition; never map to PASS or MISSING |
| FAIL | A persisted integrity contradiction is positively established | No success result | Fail closed; do not normalize to ordinary absence or retry |

A semantic disposition may be carried by an Application result only after the authoritative Application contract defines its exact type and stable code. This audit does not create that type.

## 4. Condition-by-condition mapping audit

| Condition | Evidence-backed semantic classification | Existing exact Application error identifier/type? | C-02 disposition |
|---|---|---|---|
| Exact query returns zero rows | MISSING only after complete authoritative lookup in valid stable snapshot and where predicate permits absence | None defined | OPEN: owner must define which query predicates permit absence and how absence is represented |
| SQL/query/connection failure | UNAVAILABLE / UNVERIFIABLE; never `None` | No TaskRevision/Application identifier implemented | OPEN |
| RO-UoW snapshot invalidated or cannot be established | UNAVAILABLE / UNVERIFIABLE; repeat only under separately approved retry policy and a new UoW | No identifier/type implemented | OPEN |
| Required binding reader/Port absent | INCOMPLETE / UNVERIFIABLE; not optional and not MISSING | No identifier/type implemented | OPEN |
| Required binding row absent after complete read | Determined only by its authoritative owning predicate; may be meaningful absence or contradiction | Owning predicate/read capability not yet fully mapped | OPEN |
| Binding facts contradict one another or the requested TaskRevision identity | FAIL only when the authoritative association invariant positively establishes contradiction | No TaskRevision-specific integrity error type implemented | OPEN |
| SQLite storage class is not TEXT where the adapter contract requires TEXT | Positive persisted storage-contract violation; FAIL | No TaskRevision-specific integrity error type implemented | OPEN |
| TEXT decode or strict UTF-8 adapter read fails | Proof unavailable; UNVERIFIABLE unless independent evidence establishes persisted corruption | No identifier/type implemented | OPEN |
| Strict UTF-8 re-encode differs from canonical bytes supplied/expected | Positive byte-round-trip contradiction; FAIL | No identifier/type implemented | OPEN |
| Unknown, partial, ambiguous, or unsupported ContractVersion selector | Fail closed; proof UNVERIFIABLE, not fallback and not MISSING | Existing `UnknownReasonCodeError` is unrelated; no ContractVersion error type/code | OPEN |
| Digest profile unavailable or unmapped | UNVERIFIABLE; no default profile or inferred mapping | No identifier/type implemented | OPEN |
| Computed revision-bound digest differs from persisted digest after all inputs/profile are valid | Positive integrity contradiction; FAIL | No identifier/type implemented | OPEN |
| Persisted row identity differs from requested `(task_id, request_revision)` | Positive identity contradiction; FAIL | No identifier/type implemented | OPEN |
| Malformed row (missing/invalid required field, invalid selector, impossible typed value) | FAIL only for a positively established persisted invariant violation; otherwise UNVERIFIABLE where decoding/proof itself is incomplete | No identifier/type implemented | OPEN |
| More than one exact row for a composite primary key | Positive schema/data integrity contradiction; FAIL | No identifier/type implemented | OPEN |

Important boundary: not every malformed or unreadable row is automatically FAIL. A positive, observable contradiction is FAIL; inability to inspect or complete proof is UNVERIFIABLE. The adapter must preserve this distinction rather than classify solely by caught exception class.

## 5. Retry audit

1. Existing ReasonCode metadata is uniformly `retryable=False`; it grants no retry permission.
2. M2.9.3's `ApplicationError.retryable` is a generic field and explicitly does not promise automatic retry.
3. M2.9.6 §7.4 treats uncertain COMMIT as UNKNOWN and prohibits blind immediate replay. That write-commit rule must not be misapplied as permission to retry a read.
4. The adopted C05-F04 decision leaves exact retry eligibility OPEN and states that any approved retry must create a new RO-UoW and repeat the complete read set.
5. C-02 v2's default no-retry position is a conservative proposal, not an adopted retry policy.

Therefore: no automatic retry is authorized. No failure may be converted to MISSING after retry exhaustion. If a future owner-approved policy permits a retry for a particular transient read failure, the retry must use a fresh RO-UoW and repeat the complete predicate read-set under one snapshot.

## 6. Binding read-set and Port boundary

The owner-adopted C05-F03 boundary prohibits inventing:
- a generic BindingRepository;
- a binding table, binding digest, or TaskRevision field;
- inferred relationships or projection fallbacks.

The exact TaskRevision row is retrieved by `(task_id, request_revision)` through the TaskRevision repository proposed in C-02 v2, exposed by the active RO-UoW.

Any additional binding fact must be:
1. named by the approved read predicate;
2. owned by an authoritative Task, Policy, or Authorization contract;
3. retrieved through that owner's defined reader;
4. checked in the same RO-UoW snapshot.

The C-02 v2 candidate correctly states this no-invention boundary, but the complete predicate-to-owner-to-reader-to-association-check matrix is not yet evidenced by an authoritative, fully enumerated read predicate in the inspected materials. Consequently no additional repository property or query is specified here.

## 7. Required closure deltas

C-02 cannot close until the following are authored against authoritative sources:

1. **Application error contract:** define the exact Application-level result/error types and stable identifiers for read unavailable, incomplete, unverifiable, and established integrity failure. Reuse `ApplicationError` only after its code namespace and mapping are normatively specified; do not invent codes in this audit.
2. **Disposition boundary:** define which exact-read zero-row cases are valid MISSING, and which installation/profile/gate states make the read incomplete or unavailable.
3. **Typed adapter failures:** define how storage-class violation, text decode failure, byte mismatch, unsupported selector, digest mismatch, and row identity contradiction are represented without collapsing FAIL and UNVERIFIABLE.
4. **Binding read-set:** enumerate each predicate-required binding, authoritative owner, existing reader/Port, same-snapshot query, and association invariant. If no owner-defined reader exists, record the predicate as blocked rather than inventing one.
5. **Retry:** retain no automatic retry unless an explicit owner decision defines eligible transient classes, attempt bound, and fresh-UoW semantics. No retry flag is inferred from ReasonCode metadata.
6. **Implementation alignment:** when authorized, add the TaskRevision reader to the active RO-UoW and wire it through composition/bootstrap; no runtime implementation is authorized by this audit.

## 8. Non-authorization and status

- C-02 exact-read Protocol v2 remains an author-side candidate, not adopted.
- This audit does not close C-02 or WP01 E1.
- No new Domain error, Application error code, ReasonCode, event, table, column, repository, retry rule, or fallback is adopted.
- No runtime code, SQL/DDL, migration, or tests were modified or run.
- `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 9. Sources cross-checked

- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` §§4.4, 6.1, 7, 11.
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §§7.4, 10 and integrity verification rules.
- `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` WP01 Domain/ReasonCode contract.
- `docs/WP01-PR01-B-ENUMS-STATES-REASON-CODES-IMPLEMENTATION.md` §§3, 4 and 7.
- `host/clea_host/domain/errors.py`.
- `host/clea_host/domain/reason_codes.py`.
- `tests/test_wp01_enums_states_reason_codes.py`.
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md` §§2G, 2H, 2I.
- `docs/WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v2.md`.

