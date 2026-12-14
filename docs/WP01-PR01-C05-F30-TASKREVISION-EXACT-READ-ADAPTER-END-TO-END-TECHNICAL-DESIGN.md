# WP01 PR01 — TaskRevision Exact-Read Adapter End-to-End Technical Design

- Status: **TECHNICAL DESIGN ADDENDUM — READY FOR IMPLEMENTATION-SPECIFICATION REVIEW; NOT IMPLEMENTED**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Working branch: `design/wp01-pr01-readiness-closure`
- Related contracts: M2.9.2 §§3–4.3; M2.9.3 §§3, 7.1–7.2, 11; TR-DIGEST; TR-READ; C05-F22; C05-F23; AUTH-31.2.4, AUTH-31.2.7, AUTH-31.2.9
- Scope: concrete internal read path for immutable TaskRevision rows, from Application use case through RO-UoW and SQLite adapter back to typed Application outcomes.
- Exclusions: schema changes, migration execution, runtime source changes, database access, tests, Native Messaging changes, Executor activation.

## 1. Purpose and design decision

The existing design documents separately define (a) immutable TaskRevision identity and stored fields, (b) the exact-read Port, (c) one-connection/one-snapshot RO-UoW behavior, and (d) Application-scoped read errors. This addendum joins them into one implementable call path and makes the boundaries explicit.

**Selected path:**

`Application Query → ReadOnlyUnitOfWorkFactory → one read-only SQLite connection → snapshot anchor → TaskRevisionReadRepository.get_revision(task_id, request_revision) → immutable TaskRevisionReadRecord → Application validation/mapping → UoW close`.

The read adapter is not a digest calculator, migration engine, current-task resolver, projection reader, or Launch predicate evaluator. It returns the exact persisted revision and its stored contract metadata. The caller decides which already-defined predicate/reference requires that revision.

## 2. Existing persistence contract

The only permitted row source is `task_revisions`, whose M2.9.2 logical shape is:

| Column | Read representation | Meaning |
|---|---|---|
| `task_id` | TaskId | First part of immutable composite identity |
| `request_revision` | positive integer | Second part of immutable composite identity |
| `task_digest` | TaskDigest | Persisted TaskRevision digest |
| `canonical_payload_json` | exact TEXT | Stored canonical payload text; do not parse and reserialize for return |
| `schema_version` | ContractVersion | Complete persisted contract selector |
| `source_type` | TaskSourceType | Existing source classification |
| `created_at_utc` | UtcTimestamp | Existing creation timestamp |

The key is exactly `(task_id, request_revision)`; `UNIQUE(task_id, task_digest)` and immutability remain governed by M2.9.2. This design adds no column, table, index, binding field, or alternate identity.

## 3. Internal Port and immutable result

The internal Port remains the TR-READ candidate:

```python
class TaskRevisionReadRepository(Protocol):
    def get_revision(
        self,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionReadRecord | None: ...
```

The returned frozen record contains precisely the seven existing fields. The adapter must construct value objects from a detached row before returning; it must not expose `sqlite3.Row`, cursor, connection, mutable dictionary, or lazy property.

Input validation occurs before SQL:
- `task_id` must already be a validated TaskId;
- `request_revision` must be an integer greater than zero; booleans are rejected even though Python treats `bool` as an `int`;
- no string-to-integer coercion, trimming, case folding, or alternate ID normalization is allowed at this boundary.

## 4. RO-UoW composition and lifecycle

The Application Service owns the full UoW lifetime. The factory must perform the C05-F23 entry sequence before exposing repositories:

1. Open one configured SQLite URI using `mode=ro`.
2. Apply and verify `PRAGMA query_only=ON`; verify the required WAL mode and connection settings before the transaction.
3. Execute explicit `BEGIN`.
4. Execute the first authoritative anchor read on this same connection:
   `SELECT value FROM installation_metadata WHERE key = 'installation_id'`.
5. Require exactly one valid non-empty identity. Only then mark the UoW active and expose its enlisted repositories.
6. Bind every repository to the same private connection object and transaction. No repository creates or retains another connection.
7. On exit, invalidate all repository handles, roll back/close the read transaction as specified by the adapter lifecycle, and close the one connection. Cleanup failure invalidates the complete operation.

The anchor is a snapshot-establishment operation, not a user identity and not a new TaskRevision predicate. The raw connection is private to Infrastructure. Application receives only the UoW Protocol and immutable records.

## 5. Exact SQL and row handling

The repository issues one parameterized statement:

```sql
SELECT
    task_id,
    request_revision,
    task_digest,
    canonical_payload_json,
    schema_version,
    source_type,
    created_at_utc
FROM task_revisions
WHERE task_id = ?
  AND request_revision = ?;
```

No `ORDER BY`, `LIMIT 1`, `current_revision` lookup, join to a projection, or fallback query is needed. The composite primary key is expected to return at most one row.

Handling:
- zero rows after a successfully completed statement in a valid active snapshot → return `None`;
- one row → validate SQLite storage classes and convert all seven fields strictly;
- more than one row → classify as persisted integrity contradiction / adapter failure; never choose an arbitrary row;
- SQL exception, interrupted cursor, malformed row, invalid storage class, invalid value-object conversion, or inability to establish query completeness → raise a typed internal read failure, never return `None`.

The adapter must not use `tasks.current_revision` to fill, select, or validate the requested revision. It must not consult `task_state_projection`, cached Task objects, legacy TaskStore rows, or a newer revision.

## 6. Stored contract and payload treatment

The repository returns the persisted `schema_version` unchanged as a validated opaque ContractVersion value. A separate registry/validator must resolve the exact complete selector:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.

Rules:
- unknown, incomplete, legacy-unmapped, or unsupported selector → `TASK_REVISION_CONTRACT_UNSUPPORTED`;
- do not substitute the current Host default or alias `canonical-json/1` to `rfc8785/1`;
- do not rewrite, normalize, repair, pretty-print, parse/reserialize, or silently re-digest the stored payload in this repository;
- any digest recomputation/verification belongs to the separately specified TR-DIGEST verifier using the exact stored selector and payload bytes;
- a positive finding that the stored payload violates its supported persisted canonical contract maps to `TASK_REVISION_PAYLOAD_INVALID`;
- inability to obtain or interpret enough bytes to establish validity maps to an incomplete/unavailable read failure, not a positive invalid-payload finding.

The repository's responsibility is faithful exact retrieval. It does not declare a revision valid merely because the row exists.

## 7. Typed failure and Application mapping

Infrastructure defines private typed failures (names are implementation-local and must not leak as transport codes):
- `RowIdentityMismatch`
- `UnsupportedStoredContract`
- `InvalidStoredPayload`
- `SnapshotUnavailable`
- `SnapshotInvalidated`
- `ReadSetIncomplete`
- `UowLifecycleViolation`
- `SqliteReadFailure`

Application maps them using the existing C05-F22 identifiers:

| Infrastructure finding | Application identifier | Operation-level meaning |
|---|---|---|
| Returned key contradicts requested key | `TASK_REVISION_IDENTITY_MISMATCH` | FAIL / INVALID_ASSOCIATION per predicate |
| Complete stored selector is unsupported | `TASK_REVISION_CONTRACT_UNSUPPORTED` | UNVERIFIABLE |
| Positive invalidity under supported selector | `TASK_REVISION_PAYLOAD_INVALID` | FAIL |
| Connection/UoW/read capability unavailable | `READ_UOW_UNAVAILABLE` | UNAVAILABLE |
| Established snapshot/connection invalidated | `READ_UOW_INVALIDATED` | UNAVAILABLE / UNVERIFIABLE |
| Required read/proof incomplete | `READ_SET_INCOMPLETE` | INCOMPLETE / UNVERIFIABLE |
| Repository used outside active UoW | `READ_UOW_LIFECYCLE_VIOLATION` | UNVERIFIABLE; integrity incident only if escape is positively established |
| Unclassified SQLite/adapter failure | `READ_ADAPTER_FAILURE` | UNAVAILABLE / UNVERIFIABLE |

The predicate/ledger contract owns the final disposition. Application must not collapse a positive contradiction into infrastructure unavailability, and must not upgrade insufficient evidence to FAIL. No new Domain ReasonCode, Evidence status, persisted status, or Native Messaging error code is created.

## 8. Application call sequence

Illustrative synchronous flow:

```python
def read_exact_task_revision(query, uow_factory):
    try:
        with uow_factory.read_only() as uow:
            record = uow.task_revisions.get_revision(
                query.task_id,
                query.request_revision,
            )
            # Consume/copy the immutable value before leaving the UoW.
            if record is None:
                return ExactRevisionAbsent()
            return ExactRevisionFound(record)
    except TaskRevisionReadFailure as failure:
        return map_read_failure_to_application_result(failure)
```

The actual result types must be the repository's existing Application result conventions; the sketch does not introduce a public API. The immutable record is detached, but the caller must not perform additional reads after UoW exit and pretend they belong to the same snapshot.

If a larger predicate read-set is required, the exact revision read is one enlisted operation inside that same UoW. The UoW must remain open until every required reader, association check, and integrity proof in that attempt has completed.

## 9. Retry and failure atomicity

Automatic retry is disabled. On any snapshot invalidation, UoW lifecycle violation, incomplete required read, or adapter failure:
- abort the entire attempt;
- discard every record, cursor, candidate and result derived from that snapshot;
- close the UoW and connection;
- do not continue from a partial read or convert the failure to absence.

A future explicitly authorized caller policy may retry only a classified transient failure by creating a new UoW and repeating the complete read-set from its first read. It may not reuse any object or page from the prior snapshot. No retry count or transient classification is introduced here.

## 10. Focused implementation test design

The following cases are the minimum adapter test matrix. They are test specifications only; none is claimed executed.

| ID | Setup / fault | Expected result |
|---|---|---|
| TRR-01 | Exact composite key exists | All seven stored fields returned unchanged in immutable record |
| TRR-02 | Exact key absent; valid snapshot | `None` only |
| TRR-03 | Different revision exists for same task | Requested revision returns absence; no current/newer substitution |
| TRR-04 | Same task has multiple revisions | Exact requested revision selected only |
| TRR-05 | Unsupported stored ContractVersion | Application maps to `TASK_REVISION_CONTRACT_UNSUPPORTED` |
| TRR-06 | Supported selector with positively malformed/non-canonical payload | `TASK_REVISION_PAYLOAD_INVALID` after verifier establishes invalidity |
| TRR-07 | Connection fails before anchor read | `READ_UOW_UNAVAILABLE`; repository never exposed |
| TRR-08 | Anchor row missing, duplicate or malformed | UoW entry fails closed; no query result |
| TRR-09 | Writer commits after anchor read | Existing UoW remains on original snapshot; new UoW can observe committed state |
| TRR-10 | Repository attempts hidden second connection | Test fails; all repositories must share exact connection identity |
| TRR-11 | Repository used after UoW exit | `READ_UOW_LIFECYCLE_VIOLATION` |
| TRR-12 | Connection loss during fetch | Whole attempt invalidated; never `None` |
| TRR-13 | Read-only write attempt | SQLite rejects it; no persistent mutation |
| TRR-14 | Cleanup/rollback/close fails | Whole operation treated as failed |
| TRR-15 | Unicode payload and exact TEXT round-trip | Returned text re-encodes to the original canonical UTF-8 bytes |
| TRR-16 | Duplicate/contradictory row identity injected despite schema | Integrity failure; never arbitrary selection |

Test harness must use an isolated temporary database built from the exact supported schema revision, deterministic fixture builders, and a separate writer connection for concurrency cases. Tests must pin the supported Python and SQLite versions. The test suite must verify both returned values and absence of forbidden fallback queries. This document does not generate expected digest values; TR-DIGEST golden vectors remain a separate deliverable.

## 11. Implementation module mapping

| Concern | Target module | Responsibility |
|---|---|---|
| Query input and result | `application/queries.py`, `application/results.py` | Validated query and safe Application result |
| Use-case orchestration | `application/services/task_revision_query.py` | Own UoW lifetime; map typed failure |
| Port | `ports/repositories.py` | `TaskRevisionReadRepository` Protocol |
| UoW Port | `ports/unit_of_work.py` | Expose enlisted `task_revisions` reader |
| SQLite adapter | `infrastructure/sqlite/task_revision_read_repository.py` | Exact parameterized SELECT and strict row conversion |
| SQLite UoW | `infrastructure/sqlite/read_only_unit_of_work.py` | One connection, anchor, snapshot, lifecycle |
| Error mapping | `application/errors.py` | C05-F22 stable internal identifiers |
| Bootstrap | `bootstrap.py` | Construct one adapter per UoW connection; no global connection |

These are target module placements consistent with M2.9.3, not assertions that these files currently exist. Reuse existing modules/types where present; do not create duplicate abstractions.

## 12. Exit criteria and remaining work

**Design closure achieved by this addendum:**
- exact SQL predicate and selected columns specified;
- row-count and storage conversion behavior specified;
- valid absence separated from all read failures;
- exact contract-version and payload-verification boundaries specified;
- UoW entry/exit and repository enlistment connected to the read path;
- Application error mapping and retry semantics connected;
- minimum focused test matrix and target module mapping provided.

**Implementation evidence still required later:**
- inspect actual source types and adapt names without changing semantics;
- implement the Port, adapter and Application mapping after implementation is separately authorized;
- execute TRR-01..TRR-16 against the supported SQLite/Python matrix;
- demonstrate same-snapshot concurrency, connection identity, lifecycle invalidation and byte-exact TEXT round-trip;
- reconcile any discovered source/schema mismatch before coding around it.

This closes a technical design gap; it does not make the adapter implemented, tested, or ready for a blanket PR01 launch.

## 13. Explicit non-authorization

No runtime source, DDL, schema, migration, database, Native Messaging contract, PR metadata, test suite, Executor, credential, or operating-system process was changed or executed. `execution_enabled=false`; all Executors remain disabled.
