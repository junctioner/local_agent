# WP01 PR01 — C05-F04 Application Read-Error Catalogue and Consumer Semantics

- Status: **PROJECT DESIGN DECISION — ERROR IDENTIFIERS AND CONSUMER SEMANTICS CLOSED**
- Date: 2026-12-16
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: TaskRevision exact-read and RO-UoW Application error mapping
- Workflow: single-developer; assistant-led technical recommendation
- Change class: documentation-only design decision
- Runtime code, DDL, migrations, adapters and tests: **NOT CHANGED**

## 1. Decision

Adopt the seven stable Host Application error identifiers in §3. They are values of the existing `ApplicationError(code, safe_message, retryable=False)` envelope; they are not Domain ReasonCodes, event payload ReasonCodes, Native Messaging message types, or new public operations.

The Application layer is the sole boundary that maps typed repository/adapter failures to these stable identifiers. Infrastructure exception names, SQLite messages, SQL, file paths, payload contents and stack traces MUST NOT cross that boundary.

The seven identifiers preserve distinct failure semantics. A valid missing exact revision is not an error and MUST return `None`.

## 2. Scope and classification boundary

The catalogue applies to the general exact TaskRevision read Port and any RO-UoW consumer that uses it. It does not add TaskRevision or binding reads to the currently admitted Launch Evidence predicate: AUTH-31.2.10 XCR-01 remains closed with the current Launch association based on `task_id + execution_attempt_id`.

The read Port remains:
`TaskRevisionReadRepository.get_revision(task_id, request_revision)`.

Only an exact lookup in a complete, valid active snapshot may establish absence. No current-revision, projection, cache, legacy-row or newer-revision fallback is allowed.

## 3. Stable Application error catalogue

All identifiers are uppercase ASCII constants. Their spelling is stable API data; do not derive them from Python exception class names or SQLite result codes.

| Stable code | Semantic condition | retryable | Safe message |
|---|---|---:|---|
| `TASK_REVISION_READ_IDENTITY_CONFLICT` | A returned row's persisted identity contradicts the requested `(task_id, request_revision)`, or equivalent identity facts are internally contradictory. | false | The stored task revision could not be verified. |
| `TASK_REVISION_READ_CONTRACT_UNSUPPORTED` | The persisted ContractVersion is unknown, incomplete, ambiguous, or not supported by the exact registry. | false | This task revision uses an unsupported data contract. |
| `TASK_REVISION_READ_PAYLOAD_CORRUPT` | The stored canonical payload is malformed, fails canonical representation checks, or contradicts the persisted revision facts. | false | The stored task revision is invalid. |
| `TASK_REVISION_READ_INCOMPLETE` | The read was interrupted or did not produce a complete result, and no valid absence can be established. | true | The task revision could not be read completely. |
| `TASK_REVISION_READ_UNAVAILABLE` | The required database connection or reader is unavailable, or the read cannot begin/continue due to a transient infrastructure availability failure. | true | Task revision data is temporarily unavailable. |
| `TASK_REVISION_READ_SNAPSHOT_INVALID` | The active read snapshot is unavailable, invalidated, or cannot guarantee a single consistent view. | true | A consistent task revision view could not be obtained. |
| `TASK_REVISION_READ_UOW_CLOSED` | A repository is used outside its owning active RO-UoW lifecycle, including lazy access after close. | false | The task revision read operation is no longer active. |

### 3.1 Precedence where multiple symptoms appear

Classify the first authoritative semantic failure, not the lowest-level symptom:

1. If the adapter has positively read a row and its identity contradicts the requested key, use IDENTITY_CONFLICT.
2. If the row identity is valid but its persisted contract cannot be resolved, use CONTRACT_UNSUPPORTED.
3. If the contract resolves but stored payload validation fails, use PAYLOAD_CORRUPT.
4. If the UoW lifecycle has already closed, use UOW_CLOSED.
5. If snapshot validity cannot be established, use SNAPSHOT_INVALID.
6. If the operation is incomplete without a more specific proven cause, use INCOMPLETE.
7. If the reader/connection is unavailable before a complete read can be established, use UNAVAILABLE.

Do not downgrade a proven integrity or contract failure into a retryable availability failure. Do not infer corruption from a generic I/O error.

## 4. Valid absence is not an error

`get_revision(task_id, request_revision)` returns `None` only when all of the following hold:

- the exact composite-key query completed successfully;
- the owning RO-UoW remains active;
- the snapshot is valid and complete;
- the adapter can establish that no row exists for the exact requested key.

The Application consumer then applies the owning use-case's explicit absence disposition. Depending on that use case, absence may mean “not found”, “not applicable”, or a failed precondition. The repository does not choose among those business outcomes.

A query failure, interrupted cursor, invalid snapshot, closed UoW, or unverified row is never converted to `None`.

## 5. Retry semantics

The `retryable` field is a classification hint, not permission to retry and not a retry schedule.

- Only INCOMPLETE, UNAVAILABLE and SNAPSHOT_INVALID carry `retryable=true`.
- A retry, if the calling use case permits it, MUST start a new RO-UoW, establish a new valid snapshot, and repeat the complete read set.
- Never resume a partially consumed cursor or mix results from two snapshots.
- Never retry IDENTITY_CONFLICT, CONTRACT_UNSUPPORTED, PAYLOAD_CORRUPT or UOW_CLOSED as though they were transient.
- The repository and adapter MUST NOT implement hidden retry loops.
- Security-sensitive or authorization decisions must follow their own owning predicate's retry policy; this catalogue alone does not authorize automatic retry.
- If a consumer elects to retry an idempotent read, use a bounded policy and preserve correlation between attempts. The default is no automatic retry unless the use case explicitly opts in.

## 6. Consumer handling matrix

| Consumer situation | Repository result | Application behavior |
|---|---|---|
| Exact revision exists and validates | Immutable record | Continue with that exact revision. |
| Exact revision absent in a complete valid snapshot | `None` | Apply the use-case-specific absence disposition; do not substitute another revision. |
| Stored identity contradiction | IDENTITY_CONFLICT | Fail closed; record diagnostic correlation; no retry or fallback. |
| Unsupported persisted ContractVersion | CONTRACT_UNSUPPORTED | Fail closed; require a supported reader/explicit data migration; no current-default fallback. |
| Corrupt/non-canonical stored payload | PAYLOAD_CORRUPT | Fail closed; preserve evidence; do not repair during read. |
| Interrupted/incomplete result | INCOMPLETE | Abort the whole read; optional bounded retry only under §5. |
| Connection/reader unavailable | UNAVAILABLE | Report temporary unavailability; optional bounded retry only under §5. |
| Snapshot invalid/unavailable | SNAPSHOT_INVALID | Discard all values from that UoW; optional full retry under §5. |
| Repository called after UoW exit | UOW_CLOSED | Treat as programming/lifecycle defect; correct scope; no retry. |

Current Launch Evidence consumers do not request TaskRevision under the admitted predicate. This table defines the general Port behavior for future or other legitimate consumers; it does not expand the Launch read set.

## 7. Layer ownership and information disclosure

- Domain: immutable value invariants and domain-level validation; no SQLite exception knowledge.
- Infrastructure adapter: detects storage/row/snapshot/lifecycle conditions and raises typed internal failures. It does not select public Application error codes.
- Application service: maps typed internal failures to exactly one catalogue code and safe message, sets the retryable hint, and decides any use-case-level retry policy.
- Consumer/UI: renders safe messages and applies the business-specific absence/error disposition. It does not inspect raw adapter exceptions.

Safe messages are fixed, non-interpolated text. Diagnostic detail belongs only in restricted local logs/diagnostics, correlated by a non-sensitive operation identifier. Never include task payloads, secrets, absolute paths, SQL, exception text or stack traces in the public error envelope.

## 8. Required internal failure taxonomy

The adapter/repository implementation must preserve at least these typed internal distinctions before Application mapping:

- row identity contradiction;
- unsupported persisted contract;
- corrupt persisted payload;
- incomplete/interrupted read;
- connection/reader unavailable;
- snapshot invalid/unavailable;
- UoW lifecycle misuse.

These are internal implementation categories, not additional public codes. A small internal exception hierarchy may use descriptive class names; it must not duplicate or drift from the stable Application catalogue.

## 9. Acceptance criteria for implementation

1. Every stable code in §3 has exactly one documented semantic definition and safe message.
2. Each internal failure category maps deterministically to the matching code.
3. No raw SQLite/OS/Python exception details cross the Application boundary.
4. Exact absence returns `None` only after a complete successful query in a valid active snapshot.
5. No failure category is collapsed into absence.
6. Only the three transient categories have `retryable=true`.
7. No retry occurs inside the repository/adapter; any permitted retry starts a new RO-UoW and repeats the entire read set.
8. Integrity, unsupported-contract, corruption and lifecycle failures fail closed.
9. The currently admitted Launch Evidence predicate does not acquire TaskRevision/binding reads as a side effect of this catalogue.
10. Tests cover each category, mapping, safe message, retryable flag, no-fallback behavior and absence semantics.

These are acceptance requirements; no runtime test is claimed as executed by this document.

## 10. Rationale and rejected alternatives

- Reusing event ReasonCodes was rejected because those identifiers are event-scoped and have owning-domain/allowed-event constraints.
- Reusing `JCS_INPUT_INVALID` was rejected because it describes invalid canonicalization input, not persisted read outcomes.
- Reusing generic `DomainError` was rejected because it has no stable read-side semantic identifier.
- Using SQLite error names/messages was rejected because they are adapter-specific, unstable and may disclose implementation details.
- A single `READ_FAILED` code was rejected because it would erase the distinction between integrity defects, unsupported persisted contracts, lifecycle misuse and transient availability failures.
- Returning `None` for all failures was rejected because it would misrepresent unknown/unavailable data as valid absence.

The seven-code catalogue is the selected project design. No further owner/role approval or independent review is required under the single-developer workflow.

## 11. Non-authorization and safety

This document changes design documentation only. It does not implement the error catalogue, create runtime exception classes, modify the Application envelope, change Native Messaging, alter the Launch predicate, modify DDL/migrations/adapters/tests, or activate execution.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
