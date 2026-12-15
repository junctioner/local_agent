# WP01 PR01-C02 — Exact-Read Error Taxonomy and Port Audit v2

- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE SOURCE-CLOSURE AUDIT; C-02 REMAINS OPEN**
- Supersedes: `docs/WP01-PR01-C02-ERROR-TAXONOMY-AND-READ-PORT-AUDIT-v1.md` as the current audit snapshot; v1 remains historical.
- Scope: verify the actual branch sources and identify the exact contract delta required to map TaskRevision exact-read outcomes without inventing error identifiers, ports, or retry permissions.
- Safety: no runtime code, DDL, migration, tests, production behavior, or owner-adopted decision is changed or authorized.

## 1. Executive result

The v1 audit's central conclusion remains valid after direct source inspection:

1. M2.9.3 defines only the generic Application result shape `ApplicationError(code, safe_message, retryable=False)`; it does not define a TaskRevision read error-code namespace or concrete error mapping.
2. The current M2.9.3 `ReadOnlyUnitOfWork` interface exposes `tasks`, `results`, `projections`, and `legacy_results`; it does not expose `task_revisions`. The C-02 v2 Repository property is therefore a proposed interface extension.
3. The implemented Domain error module contains only `DomainError`, `InvalidStateTransitionError`, `UnknownReasonCodeError`, `ReasonCodeEventMismatchError`, and `CanonicalizationFailure`. None is an exact-read infrastructure, snapshot, ContractVersion, or TaskRevision integrity error.
4. The implemented ReasonCode registry is closed, event-scoped, contains 44 entries, and constructs every entry with `retryable=False`. It is not an Application/Infrastructure error catalogue.
5. M2.9.6 §10.2 provides ledger-integrity dispositions `PASS`, `FAIL`, and `UNVERIFIABLE`; these are verification outcomes, not concrete Application error identifiers. §7.4's UNKNOWN/commit reconciliation rules concern write-transaction uncertainty and do not authorize read retries.
6. The adopted owner record references AUTH-31.2.3 and the C05-F04 decision artifact, but neither exact source artifact is present in the inspected branch tree. Their full operation-level taxonomy cannot be independently reconstructed from the branch. The owner adoption record's semantic summary remains the available controlling evidence.

Therefore C-02 cannot be closed by reusing existing ReasonCodes or Domain exceptions. An authoritative Application contract revision must define the result/error representation and exact mapping, and the owning predicate must define when zero rows mean valid absence.

## 2. Direct source verification

### 2.1 M2.9.3 Application error contract

M2.9.3 §6.1 (lines 364–380) defines:
- `TaskReceipt`, `TaskView`, and `TaskResultView` as examples of Application result types;
- `ApplicationError(code, safe_message, retryable=False)` as a generic failure shape.

M2.9.3 §11 (lines 700–716) states:
- DomainError contains stable code and safe message;
- sqlite3 errors are converted at the Infrastructure-to-Application boundary;
- ApplicationError represents use-case failure and its retryable flag does not promise automatic retry;
- unknown exceptions are handled at the Host boundary.

The document does not specify:
- a closed Application error-code enum or registry;
- typed Application error subclasses for exact-read conditions;
- the stable code values for unavailable, incomplete, unverifiable, or established integrity failure;
- a mapping from adapter exceptions to those values;
- retry eligibility or retry budgets for exact reads.

Do not infer a code from a safe-message key or from an event ReasonCode.

### 2.2 M2.9.3 read-only UoW Port

M2.9.3 §7's current interface example (lines 520–550) exposes:
`tasks`, `results`, `projections`, and `legacy_results`.

It does not expose `task_revisions`. The current C-02 proposal:

```python
class TaskRevisionReadRepository(Protocol):
    def get_exact(
        self, *, task_id: TaskId, request_revision: int
    ) -> TaskRevisionStoredRecord | None: ...

class ReadOnlyUnitOfWork(Protocol):
    task_revisions: TaskRevisionReadRepository
```

is a candidate Port extension. It is consistent with the M2.9.3 ownership rule that repositories share the active UoW connection and do not own transactions, but it is not yet an adopted or implemented interface.

The active read-only UoW must own the snapshot. A TaskRevision repository must not open a second connection or manage UoW lifecycle.

### 2.3 Actual Domain errors and ReasonCode registry

The inspected `host/clea_host/domain/errors.py` defines exactly:
- `DomainError`
- `InvalidStateTransitionError`
- `UnknownReasonCodeError`
- `ReasonCodeEventMismatchError`
- `CanonicalizationFailure` (code `JCS_INPUT_INVALID`)

The inspected `host/clea_host/domain/reason_codes.py` defines a closed event-scoped registry with 44 entries. Its `_spec(...)` factory hard-codes `retryable=False`. `parse_reason_code` also validates event scope.

Consequences:
- `POLICY_UNAVAILABLE` is not a general database or TaskRevision read failure.
- `RESOURCE_UNAVAILABLE`, `SECRET_UNAVAILABLE`, and `POLICY_VERSION_UNSUPPORTED` remain restricted to their registered domains/events.
- `JCS_INPUT_INVALID` concerns invalid canonicalization input; it is not a persisted TEXT decode, byte-roundtrip, or SQLite read error.
- No current ReasonCode or DomainError may be repurposed as a generic exact-read error.
- The ReasonCode registry's retry metadata grants no retry permission.

### 2.4 M2.9.6 verification and transaction semantics

M2.9.6 §10.2 defines:
- `PASS`: all checks in the selected range passed;
- `FAIL`: a hash, sequence, schema, FK, transaction, or projection violation was positively found;
- `UNVERIFIABLE`: the database is unreadable, version unsupported, lock timed out, schema missing, or the check could not be completed.

This establishes the important evidence boundary: a positive contradiction is not the same as an inability to complete proof. It does not define the TaskRevision Application error identifiers.

M2.9.6 §7.4 addresses write commit uncertainty. A failed/unknown COMMIT is UNKNOWN and must not be blindly replayed. This is not a read retry policy. C-02's default no-automatic-retry proposal remains the only safe interim behavior until an owning Application policy explicitly says otherwise.

### 2.5 AUTH-31.2.3 and C05-F04 source availability

The owner adoption record §2H states that its semantic disposition is adopted from:
- AUTH-31.2.3 operation-level dispositions; and
- the C05-F04 read outcome and error taxonomy decision.

However, a recursive tree inspection of the target branch found no path named or indexed as AUTH-31.2.3 and no file named `WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`.

The owner adoption record itself is present and states the following controlling semantics:
- valid absence requires a complete successful authoritative lookup in an active, valid, stable snapshot and only where the owning predicate permits absence;
- read failure, unsupported data, incomplete results, missing required readers, and snapshot invalidation must never become `None`, empty results, MISSING, or negative verification;
- preserve FAIL for a positively established persisted integrity contradiction and UNVERIFIABLE when proof could not be completed;
- exact Application identifiers/types, owner mapping, and retry eligibility remain open;
- any approved retry must start a new RO-UoW and repeat the complete read set.

This v2 audit does not claim independent review of the missing AUTH-31.2.3 or C05-F04 source artifacts. Their absence is a source-evidence gap, not permission to infer their contents.

## 3. Exact-read disposition matrix

The following are semantic outcomes, not new public identifiers, ReasonCodes, or exception classes.

| Observed condition | Required semantic disposition | Repository `None` allowed? | Exact Application mapping |
|---|---|---:|---|
| Exact composite-key query completes successfully, active snapshot is valid, and owning predicate permits absence | MISSING | Yes, as repository-level absence | OPEN |
| Exact query returns no row but owning predicate requires the revision or another read-set member | INCOMPLETE / UNVERIFIABLE | No business-level MISSING | OPEN |
| SQL, connection, driver, or snapshot operation cannot complete | UNAVAILABLE / UNVERIFIABLE | No | OPEN |
| Required reader or Port is not defined or not executed | INCOMPLETE / UNVERIFIABLE | No | OPEN |
| Required binding row is absent | Determined by the authoritative owner predicate; may be absence or contradiction | Not without that predicate | OPEN |
| Binding facts contradict an authoritative association invariant | FAIL only when the contradiction is positively established | No | OPEN |
| Persisted storage class violates the required TEXT contract | FAIL when the stored class is directly observed to violate the invariant | No | OPEN |
| TEXT decoding cannot complete | UNVERIFIABLE unless separate evidence proves persisted corruption | No | OPEN |
| Strict UTF-8 re-encoding differs from expected canonical bytes | FAIL when exact byte mismatch is positively established | No | OPEN |
| ContractVersion is unknown, partial, ambiguous, or unsupported | UNVERIFIABLE / unsupported; fail closed | No | OPEN |
| Digest profile cannot be resolved | INCOMPLETE / UNVERIFIABLE | No | OPEN |
| Recomputed digest differs from persisted digest after all inputs and profile are valid | FAIL | No | OPEN |
| Returned row identity contradicts requested `(task_id, request_revision)` | FAIL when the persisted identity contradiction is established | No | OPEN |
| Required row field cannot be decoded or inspected | UNVERIFIABLE unless a concrete persisted invariant violation is positively established | No | OPEN |
| More than one row exists for a key that the authoritative schema makes unique | FAIL | No | OPEN |

A Repository-level `None` means only: the exact query completed successfully and returned zero rows in the active valid snapshot. It does not itself decide whether the consuming operation may report business-level MISSING.

## 4. Binding read-set: no additional Port can yet be specified

The owner-adopted C05-F03 boundary remains controlling:
- no generic `BindingRepository`;
- no invented binding table, digest, TaskRevision column, or inferred relationship;
- each additional fact must be named by an approved consuming predicate;
- the fact must have an authoritative Task, Policy, or Authorization owner and an existing/approved owner-defined reader;
- all required reads must share the active RO-UoW snapshot.

The current branch evidence does not provide a complete predicate-to-reference-to-owner-to-reader-to-association-check matrix for the exact-read consumer. Therefore this audit does not add any repository property beyond the proposed `task_revisions` reader. Any consuming operation that requires an undefined binding remains INCOMPLETE / UNVERIFIABLE and blocked.

## 5. Retry decision

No automatic read retry is authorized.

If a future authoritative Application/transaction policy approves a retry for a specifically identified transient failure, it must define:
1. the exact eligible failure classes;
2. bounded attempt count and backoff/timeout behavior;
3. the point at which the failed RO-UoW is exited;
4. creation of a new RO-UoW and new snapshot;
5. repetition of the complete read-set, including all required binding reads;
6. prohibition on combining facts from different snapshots.

Do not derive retry permission from ReasonCode metadata, generic `ApplicationError.retryable`, SQLite exception type alone, or M2.9.6 write-commit recovery rules.

## 6. Required authoritative closure work

C-02 remains open until all of the following are supplied:

1. **Source restoration or authoritative replacement:** make AUTH-31.2.3 and the adopted C05-F04 source available on the design branch, or explicitly replace them with a versioned authoritative contract.
2. **Application error contract:** define the closed Application error/result representation and stable identifiers for read unavailable, incomplete, unverifiable, and established integrity failure. Define Infrastructure exception conversion and safe-message behavior.
3. **Absence admission:** enumerate the exact predicates for which a zero-row TaskRevision result is valid MISSING, including the installation/profile/gate state conditions.
4. **Typed adapter mapping:** map SQL/connection/snapshot, non-TEXT, TEXT decode, byte mismatch, unsupported ContractVersion, missing digest profile, digest mismatch, malformed row, and identity contradiction to the authoritative Application contract without collapsing FAIL and UNVERIFIABLE.
5. **Binding read-set:** enumerate each predicate-required reference, owning aggregate/domain, owner-defined reader, same-snapshot query, and association invariant. Do not invent missing readers.
6. **Retry policy:** explicitly retain no retry or define eligible transient classes, bounded attempts, and fresh-UoW whole-read-set semantics.
7. **Port adoption:** approve the TaskRevision Repository signature, immutable return representation, and RO-UoW exposure in the owning M2.9.3 contract.
8. **Independent review:** review the exact final contract revision and its cross-document consistency.

## 7. Status and non-authorization

- C-02: **OPEN** — source taxonomy is incomplete; no exact Application mapping exists.
- C-01: remains independently open; C-02 does not adopt the digest candidate.
- C-03: remains independently open.
- WP01 E1: NOT PASSED.
- No new error identifier, ReasonCode, status, repository, binding abstraction, retry policy, schema field, or fallback is adopted.
- No runtime code, SQL/DDL, migration, or tests were modified or run.
- `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 8. Sources inspected

- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` §§6.1, 7, 11.
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §§7.4, 10.2.
- `host/clea_host/domain/errors.py`.
- `host/clea_host/domain/reason_codes.py`.
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md` §§2G, 2H, 2I.
- `docs/WP01-PR01-C02-ERROR-TAXONOMY-AND-READ-PORT-AUDIT-v1.md`.
- `docs/WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v2.md`.

