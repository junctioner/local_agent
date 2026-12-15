# WP01 PR01 — TaskRevision Exact Read Protocol Candidate v2

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **PROPOSAL ONLY — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Scope: C-02 exact immutable TaskRevision read contract.
- Supersedes: `WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v1.md` as the current author-side proposal only.
- Reconciled sources: M2.9.2 §4.3; M2.9.3 §7.1–§7.2 and §11; M2.10.6 shared contracts; C-06 alignment delta; project-owner adoption record; F02/F05 candidates and decisions.

## 1. Purpose and hard boundaries

This proposal defines authoritative retrieval of one immutable TaskRevision by the exact composite identity:

`(task_id, request_revision)`.

It is not a latest-revision query, current-revision lookup, projection read, generic binding repository, or legacy TaskStore fallback. It does not authorize implementation.

The read is performed by a Repository owned by the caller's already-active `ReadOnlyUnitOfWork`. The Repository must use the connection and snapshot owned by that UoW. It must not receive, create, enter, commit, roll back, close, replace, or otherwise control the UoW.

The following remain mandatory:
- exact composite identity lookup;
- no substitution by `current_revision`, projection, cache, newer revision, or any other key;
- no independent connection or transaction;
- no new global error identifier, ReasonCode, status, persisted column, or generic binding abstraction;
- no claim that a stored record is cryptographically verified merely because it was read successfully.

## 2. Architecture-aligned Port and UoW contract

M2.9.3 establishes that Repository interfaces are exposed by the UoW, all repositories share its connection, Application owns UoW lifecycle, and `ReadOnlyUnitOfWork` has no commit/write methods.

Accordingly, this proposal replaces v1's standalone-reader signature with a UoW-owned read Repository:

```python
class TaskRevisionReadRepository(Protocol):
    def get_exact(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionStoredRecord | None: ...


class ReadOnlyUnitOfWork(Protocol):
    # Existing read repositories remain unchanged.
    task_revisions: TaskRevisionReadRepository

    def __enter__(self) -> "ReadOnlyUnitOfWork": ...
    def __exit__(self, exc_type, exc, traceback) -> bool | None: ...
```

Application usage:

```python
with read_only_uow_factory() as uow:
    stored = uow.task_revisions.get_exact(
        task_id=task_id,
        request_revision=request_revision,
    )
    # Application applies predicate-specific absence and verification rules.
```

Contract:

1. The Application Service obtains the RO-UoW from the injected `ReadOnlyUnitOfWorkFactory`.
2. Entering the RO-UoW creates one read-only SQLite connection configured according to M2.9.3; all repositories exposed by that UoW share it.
3. The first authoritative read establishes the SQLite read snapshot; all subsequent reads in that UoW, including any required binding reads, use the same connection and snapshot until UoW exit.
4. The Repository must not open another connection, begin/commit/rollback a transaction, or close the connection.
5. The Repository must not expose sqlite3.Connection, Cursor, Row, or other Infrastructure objects to Application.
6. `ReadOnlyUnitOfWork` exposes no commit, add, update, or delete operation.
7. Application owns UoW entry/exit. UoW exit performs the established cleanup; the Repository does not control lifecycle.
8. The exact concrete module path and dependency-injection registration are implementation details to be aligned with the final package layout; no code path is authorized here.

The owner-adopted READ-02 requirement for one stable snapshot is normative. If the existing SQLite adapter cannot guarantee the snapshot behavior above, the read is unavailable/incomplete; it must not silently open a second connection.

## 3. Exact query contract

The TaskRevision repository query is logically equivalent to:

```sql
SELECT
    task_id,
    request_revision,
    task_digest,
    canonical_payload_json,
    schema_version,
    typeof(canonical_payload_json) AS canonical_payload_storage_class
FROM task_revisions
WHERE task_id = ?
  AND request_revision = ?;
```

Rules:

- Both key predicates are mandatory and bound parameters are used.
- No query on TaskId alone is sufficient.
- No `ORDER BY`, `LIMIT 1`, `MAX(request_revision)`, current pointer, or projection lookup may stand in for the composite key.
- The schema's composite primary key means at most one row is valid. More than one result is a persisted/schema integrity contradiction.
- The storage-class observation is an Infrastructure validation fact. It is not part of the public Domain record.
- The Repository returns `None` only after the exact query completes successfully on the active valid snapshot and confirms zero rows.
- SQL, connection, decode, malformed-row, or snapshot failures are not converted to `None`.

The query is a design-level statement of required columns and predicates, not an authorization to create or alter DDL. The current schema fields are defined by M2.9.2 §4.3.

## 4. Immutable stored record

Candidate immutable record:

```python
@dataclass(frozen=True, slots=True)
class TaskRevisionStoredRecord:
    task_id: TaskId
    request_revision: int
    task_digest: HexDigest
    canonical_payload_json: str
    schema_version: str
```

Required construction checks:

1. `task_id` is reconstructed through the existing TaskId value-object validation; no trim, case-fold, normalization, or replacement.
2. `request_revision` is an exact positive integer in the SQLite signed INTEGER range 1 through `2^63 - 1`; bool and implicit coercion are rejected.
3. `task_digest` is validated by the existing HexDigest contract (64 lowercase hexadecimal characters). This shape check does not prove that the digest is correct.
4. `canonical_payload_json` is obtained from SQLite TEXT through the supported adapter without parse/reserialize, trimming, normalization, pretty-printing, newline conversion, BOM substitution, or lossy decoding.
5. `schema_version` is returned exactly as persisted and is case-sensitive. It is resolved only through the authoritative complete ContractVersion registry; no alias, partial selector, fallback, or inferred version is permitted.
6. The returned identity must equal the requested `(task_id, request_revision)` exactly.
7. The record is frozen and exposes no mutable dict/list, sqlite3.Row, cursor, or connection.

Do not add `source_type`, `created_at_utc`, `current_revision`, mutable task state, projection fields, or inferred binding fields to this read record. A consuming predicate may require other authoritative facts, but they must be fetched through their own owning read ports in the same UoW snapshot.

## 5. Separate retrieval from verification

C-01 DIG-04–DIG-06 remains open. F05 adapter evidence also remains open. Therefore the exact-read contract must not claim cryptographic or byte-level verification that the controlling contracts and adapter evidence do not yet support.

There are three distinct stages:

1. **Stored-row retrieval:** exact key query completes and an immutable stored record is reconstructed.
2. **Contract resolution:** persisted `schema_version` resolves exactly to a supported complete ContractVersion. Unknown, partial, ambiguous, or unsupported values fail closed.
3. **Content verification:** the selected canonicalization/digest implementation verifies the exact payload bytes and TaskRevision digest under the adopted digest contract; the supported TEXT adapter proves byte round-trip.

A successful stage 1 is not proof of stage 2 or stage 3. The stored record may be returned to an internal verification pipeline, but a caller requiring verified TaskRevision content must not treat it as verified until all required stages succeed.

### 5.1 Payload TEXT byte boundary

F05's required invariant remains:

`canonical_utf8_bytes_supplied == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)`.

The adapter must require SQLite TEXT storage class. It must not parse and reserialize JSON, normalize Unicode, alter line endings, add/remove BOM, trim, pretty-print, or use lossy decoding. A byte mismatch or inability to complete the proof is not a successful verification.

Until the adapter and reproducible evidence exist, the read may establish that a TEXT value was retrieved, but any operation requiring byte-identity proof is incomplete/unverifiable. `CAST(TEXT AS BLOB)` and `PRAGMA encoding` are not substitutes for the application-level invariant.

### 5.2 Digest verification

- The persisted digest must first pass the existing HexDigest shape contract.
- Actual recomputation and equality comparison require the adopted C-01 TaskRevision digest profile and exact ContractVersion mapping.
- The existing PR01-D payload digest remains a separate historical digest and must never be substituted for `task_digest`.
- No candidate formula, including v2 Digest Envelope Candidate, is treated as normative until adopted.
- A digest mismatch is an integrity contradiction only after the correct supported profile, canonical bytes, and complete verification inputs have been positively established. Missing profile support or unavailable byte proof is not proof of mismatch.

## 6. Application outcome semantics

The Repository's successful storage-level return is deliberately narrow:

- one valid row -> `TaskRevisionStoredRecord`;
- zero rows after a complete successful exact query -> `None`;
- operational, decoding, schema, or snapshot failure -> existing Infrastructure-to-Application error path, never `None`.

The consuming Application operation then maps the result to the operation-level semantics already adopted from AUTH-31.2.3 and M2.9.6. The following labels are semantic descriptions only, not new global error identifiers, ReasonCodes, persisted statuses, or exception classes:

| Established condition | Semantic disposition | Required handling |
|---|---|---|
| Complete exact read; no row; owning predicate permits absence | MISSING / valid absence | May return predicate-defined absence |
| No row but predicate does not permit absence, or required read-set member absent | INCOMPLETE / UNVERIFIABLE | Fail closed; never treat as negative proof |
| Query interrupted, connection/snapshot unavailable or invalidated | UNAVAILABLE | Preserve operational failure; not MISSING |
| Row has unknown/partial/ambiguous/unsupported ContractVersion | UNSUPPORTED / UNVERIFIABLE | No fallback or reinterpretation |
| Required digest profile or canonical-byte proof unavailable | INCOMPLETE / UNVERIFIABLE | Do not claim verified content |
| Persisted identity, digest, or payload facts positively contradict one another | FAIL / integrity contradiction | Only after contradiction is established |
| Evidence is insufficient to establish contradiction | UNVERIFIABLE / INCOMPLETE / UNAVAILABLE as applicable | Do not classify as FAIL |

No exact Application error identifier has been verified for every row in this matrix. The implementation must map each condition to the existing authoritative Application error taxonomy after source-level verification. If the taxonomy has no accurate existing representation, record a separate taxonomy gap and block closure; do not invent a new identifier here.

## 7. Binding read-set boundary

The exact TaskRevision read itself requires only the composite key and immutable TaskRevision fields listed above.

Additional binding facts are required only if an approved consuming predicate explicitly names them and an authoritative owning contract defines:
1. referenced entity and exact key;
2. owning read Repository/Port;
3. association predicate to verify;
4. required fields;
5. same-RO-UoW snapshot requirement.

Each required read must use the same UoW and snapshot. No generic BindingRepository, binding table, binding digest, TaskRevision binding column, or inferred relationship is introduced.

The complete predicate-to-reference/read-capability/association-check map remains OPEN. Until supplied, any operation whose predicate requires an undefined binding fact is INCOMPLETE/UNVERIFIABLE and must fail closed.

## 8. Absence, errors, and retry boundary

A Repository `None` is evidence only of a completed exact-key query returning zero rows in the active valid snapshot. It is not automatically a business-level MISSING result; the owning predicate decides whether absence is meaningful.

The following must never be converted to `None`:
- SQLite or connection error;
- snapshot invalidation or loss;
- partial/truncated row;
- invalid storage class;
- TEXT decode or byte-round-trip failure;
- unsupported ContractVersion;
- missing required binding read;
- adapter failure.

Default retry policy: **no automatic retry**. The current ReasonCode catalog's `retryable` metadata is classification only and does not authorize retry. No retry budget or transient classification is invented here. If a future owning Application contract explicitly authorizes retry for a known transient failure, it must:
1. exit the failed RO-UoW normally;
2. create a new RO-UoW and new snapshot;
3. repeat the complete read set, including every required binding read;
4. repeat identity, ContractVersion, digest, and byte-round-trip verification;
5. never combine facts from different snapshots.

Retry eligibility and budget remain OPEN pending the authoritative Application error and transaction policy. Until then, fail closed without retry.

## 9. Fresh-only scope and prohibited legacy fallback

The current WP01/WP02 scope is the fresh/empty profile. The user/project direction is to use the new schema and not make historical table layouts or historical rows a prerequisite.

Accordingly:
- this Protocol reads only the active new `task_revisions` table;
- it does not read, import, transform, or fall back to the historical TaskStore;
- no legacy snapshot, legacy result, or historical digest is fabricated into `TaskRevisionStoredRecord`;
- no `LEGACY_IMPORT_DEFERRED` runtime admission behavior is introduced by this fresh-only contract;
- any future legacy-import requirement needs a separate explicit product and technical contract.

This section supersedes v1 §7's conditional legacy-deferred admission discussion for the current fresh-only design baseline.

## 10. Required conformance tests after adoption and implementation authorization

1. Repository is exposed by RO-UoW; it does not receive or manage UoW lifecycle.
2. Exact SQL predicate constrains both `task_id` and `request_revision`.
3. Composite-key no-row result versus operational failure distinction.
4. No current_revision/projection/newer-revision/cache substitution.
5. All repositories in one RO-UoW use the same connection and stable snapshot.
6. Reader does not create, commit, roll back, or close the UoW connection.
7. Requested identity equals returned identity; malformed identity fails closed.
8. Duplicate rows or schema/PK contradiction is not treated as ordinary absence.
9. Unknown/partial/ambiguous ContractVersion fails closed.
10. HexDigest shape validation is distinct from cryptographic verification.
11. Digest verification cannot run under an unadopted C-01 formula.
12. TEXT storage-class and strict UTF-8 byte-round-trip tests under F05 adapter evidence plan.
13. Required binding reads use the same snapshot once the predicate map is defined.
14. No historical TaskStore fallback under fresh-only scope.
15. Retry is absent by default; any future approved retry creates a new UoW and repeats the entire read set.

No tests are run or authorized by this design proposal.

## 11. Open items required to close C-02

1. Verify and cite exact existing Application error types/identifiers in authoritative M2.9.3, AUTH-31.2.3, M2.9.6, and the current WP01 Domain/Application error catalog.
2. Complete the predicate-to-reference/read-capability/association-check map.
3. Confirm the final module path and dependency-injection location when the package layout is frozen.
4. Complete retryable operational failure classification and retry budget in the owning Application transaction policy; default remains no retry.
5. Reconcile the stored-record verification boundary with adopted C-01 digest bytes and F05 adapter evidence.
6. Obtain explicit technical adoption of the Repository/UoW interface, immutable record, absence semantics, verification boundary, binding boundary, and error mapping.
7. Complete independent review against the exact immutable candidate revision.

## 12. Status and safety

- C-02: **OPEN — v2 candidate drafted; taxonomy mapping, binding map, digest adoption, F05 evidence, and explicit technical adoption remain open.**
- C-01 / DIG-04–DIG-06: **OPEN — separate digest candidate remains unadopted.**
- C-03: OPEN pending C-01/C-02 contract freeze and schema reconciliation.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- No runtime code, DDL, migration, test expectation, production behavior, or historical data is changed or authorized by this document.
