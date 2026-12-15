# WP01 PR01 C-02 — TaskRevision Exact-Read Port and UoW Contract Candidate v3

- Status: AUTHOR-SIDE TECHNICAL CANDIDATE; NOT TECHNICAL-OWNER-ADOPTED; NOT IMPLEMENTATION-AUTHORIZED
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Supersedes: `WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v2.md` as the current author-side proposal only.
- Controlling architecture: `M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` §§7.1–7.2.
- C-01 input: `WP01-PR01-TASKREVISION-DIGEST-NORMATIVE-CONTRACT-v1.md`.
- Purpose: close the interface-shape ambiguity exposed by the v2 candidate and the WP05/WP06 write-boundary audit. This document does not close the separate Application error taxonomy, binding-read-set, F05 adapter evidence, or technical-owner adoption obligations.

## 1. Decisions proposed by this candidate

1. Define one typed, read-only `TaskRevisionReadRepository` Protocol.
2. Expose that same read-only Protocol on both `ReadOnlyUnitOfWork` and `UnitOfWork`.
3. Require every repository on a UoW to use that UoW's one SQLite connection and transaction/snapshot.
4. Use only the exact composite identity `(task_id, request_revision)`; never substitute current/latest revision, projection, cache, or legacy TaskStore.
5. Return an immutable storage record, not a verified TaskRevision claim. ContractVersion resolution and digest/byte verification are separate stages.
6. Keep the Repository result `None` limited to a completed, successful exact query returning zero rows.
7. Keep error identifiers, operation-level absence semantics, binding Port inventory, and retry permission under their owning contracts; invent none here.

## 2. Port contract

The proposed Protocol is:

```python
from typing import Protocol

class TaskRevisionReadRepository(Protocol):
    def get_exact(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionStoredRecord | None: ...

class ReadOnlyUnitOfWork(Protocol):
    tasks: TaskReadRepository
    task_revisions: TaskRevisionReadRepository
    results: ResultReadRepository
    projections: ProjectionReadRepository
    legacy_results: LegacyResultReader
    ...

class UnitOfWork(Protocol):
    tasks: TaskRepository
    task_revisions: TaskRevisionReadRepository
    # existing write repositories remain unchanged
    ...
```

The exact method signature is identical in both UoWs. The repository surface is read-only even when exposed by a writable UoW. It has no add/update/delete, commit, rollback, connection, cursor, or lifecycle method.

The Write UoW property is not a second connection and is not a nested RO-UoW. It is a read capability enlisted in the already-active Write UoW transaction.

## 3. Immutable storage record

```python
@dataclass(frozen=True, slots=True)
class TaskRevisionStoredRecord:
    task_id: TaskId
    request_revision: int
    task_digest: HexDigest
    canonical_payload_json: str
    schema_version: str
    source_type: str
    created_at_utc: str
```

The storage record carries all seven persisted TaskRevision facts defined by the M2.9.2 schema and the project-owner C05-F03 read boundary. The last two fields are metadata and are not added to the C-01 digest envelope.

Construction invariants:

- `task_id` is the existing validated TaskId value object; preserve exact value.
- `request_revision` is exact Python int (bool rejected), range 1 through `2^63 - 1`.
- `task_digest` is parsed by the existing lowercase 64-hex HexDigest contract; shape validity is not digest verification.
- `canonical_payload_json` is the exact decoded SQLite TEXT value; no parse/reserialize, normalization, trimming, BOM or newline alteration, pretty-printing, or lossy decoding.
- `schema_version` is returned byte-for-byte at the text/value level as stored, case-sensitive, without aliases or inferred defaults.
- Returned identity must equal the requested composite key.
- No sqlite Row, cursor, connection, mutable JSON tree, projection fields, Task current_revision, timestamps, or inferred binding fields escape the adapter.

The record is evidence of a successfully reconstructed stored row only. It is not yet a verified canonical payload or verified TaskRevision digest.

## 4. Exact query and absence semantics

Logical SQL:

```sql
SELECT
    task_id,
    request_revision,
    task_digest,
    canonical_payload_json,
    schema_version
FROM task_revisions
WHERE task_id = ?
  AND request_revision = ?;
```

The query must constrain both identity columns. The primary key/unique constraint is expected to guarantee at most one row; if the actual authoritative schema does not, that is a C-03 schema contradiction and must be reported rather than hidden with `LIMIT 1`.

Repository behavior:

- Exactly one valid row: return `TaskRevisionStoredRecord`.
- Zero rows after the exact query completes successfully on a valid active snapshot: return `None`.
- More than one row: persisted integrity/schema contradiction; do not choose one.
- SQL, connection, transaction, cursor, storage-class, decoding, row-shape, or snapshot failure: propagate through the Infrastructure-to-Application error path; never return `None`.
- A row whose identity differs from the requested identity is an integrity contradiction.

No `ORDER BY`, `LIMIT 1`, `MAX(request_revision)`, current pointer, task projection, cache, or TaskView may substitute for the exact composite-key lookup.

## 5. UoW connection and snapshot contract

M2.9.3 already requires one SQLite connection per UoW, all repositories sharing it, Application ownership of lifecycle, and no nested UoWs.

### 5.1 ReadOnlyUnitOfWork

- Application enters one RO-UoW.
- Infrastructure opens its read-only connection and configures it per M2.9.3.
- The first database read establishes the SQLite read snapshot; all Task, TaskRevision, Projection, and any future approved binding reads use the same connection and snapshot.
- Application exits the RO-UoW; the UoW closes the connection.
- The Repository never opens, commits, rolls back, or closes a connection.

### 5.2 Write UnitOfWork

- Application enters one Write UoW.
- Infrastructure opens one connection and executes `BEGIN IMMEDIATE` as specified by M2.9.3.
- `tasks`, `task_revisions`, `projections`, audit events, and all other repositories share this connection and transaction.
- The TaskRevision reader observes the transaction's own consistent database state and any writes already performed in that same transaction, according to SQLite transaction semantics.
- Application alone commits or rolls back.
- The reader never opens an independent RO connection and never creates a nested UoW.

If the SQLite adapter cannot satisfy the one-connection rule, the use case is unavailable/incomplete and must fail closed; it must not silently fall back to another connection.

## 6. Consumer sequences

### 6.1 WP05 PolicyEvaluation — Phase A

Within one RO-UoW snapshot:

1. Read `TaskRecord` by TaskId.
2. Require the TaskRecord to exist and obtain its authoritative `current_revision`.
3. Read `TaskRevisionStoredRecord` using exactly `(task_id, current_revision)`.
4. Require the returned composite identity to match exactly.
5. Resolve `schema_version` through the exact C-01 ContractVersion registry.
6. Verify canonical payload bytes and TaskRevision digest only when the supported F05 adapter evidence and digest implementation are available.
7. Read Task Projection in the same snapshot.
8. Require the owning WP05 predicate's RECEIVED/current-state conditions and compare the TaskRevision digest with the request digest used by the policy evaluation.
9. Close the RO-UoW before Catalog/Settings external providers and ResourceResolver work, as WP05 requires.

A TaskRecord that points to a missing exact TaskRevision is not ordinary optional absence. If the valid snapshot positively establishes that broken association, it is a persisted association contradiction. If the snapshot/read is incomplete or unavailable, classify as inability to prove, not as contradiction.

### 6.2 WP05 PolicyEvaluation — Phase B

After external resolution/calculation, enter one new Write UoW and re-read all authoritative mutable database facts needed for commit:

1. Read TaskRecord.
2. Read TaskRevision by exactly the TaskRecord's current `(task_id, current_revision)`.
3. Read Task Projection.
4. Compare the current revision, TaskRevision identity, `task_digest`, and other immutable TaskRevision facts against the Phase A snapshot used for calculation.
5. Revalidate Catalog/Settings/Resource facts through their owning contracts as required by WP05.
6. Only if the complete read-set matches, append the events and update projections using the existing single-transaction rules.

Do not use a Phase A object as a substitute for a Phase B database re-read. Do not read TaskRevision on a second connection inside the Write UoW.

### 6.3 WP06 Authorization admission

Within the actual admission Write UoW, re-read:

1. TaskRecord and its `current_revision`;
2. exact TaskRevision for `(task_id, current_revision)`;
3. Task Projection;
4. Read exact Host-authored PolicyEvaluation facts only through a formally owner-defined read capability. Current M2.9.4/M2.10.11 and AUTH-31.4.1–4.3 establish policy.evaluated@2 as the canonical event-backed evaluation fact and evaluation_id + task_id + request_revision association, but do not define a PolicyEvaluation read Repository/Port, exact SQL/query, lookup index, or uniqueness proof. Until that capability and its same-Write-UoW enlistment are specified and adopted, WP06 admission remains blocked as incomplete; do not infer that WP03 already supplies it.
5. every additional policy/resource/settings/installation binding fact explicitly required by the approved WP06 predicate.

Require exact identity association and equality between the stored TaskRevision `task_digest` and the AuthorizationRequest `request_digest`. A previous RO snapshot is not sufficient for an authorization write. This candidate does not define or invent a PolicyEvaluation table, projection, or generic binding repository.

## 7. Retrieval, ContractVersion resolution, and content verification are distinct

1. **Retrieval:** exact key query returns a well-formed immutable storage record.
2. **Contract resolution:** exact persisted `schema_version` resolves to the complete C-01 ContractVersion. Unknown, partial, ambiguous, case-mutated, or unsupported selector fails closed.
3. **Byte verification:** supported TaskRevision adapter establishes that strict UTF-8 encoding of exact returned TEXT equals the canonical UTF-8 bytes originally supplied. F05 evidence is still required.
4. **Digest verification:** recompute using the adopted C-01 formula and compare with `task_digest`.

A successful earlier stage does not imply success of a later stage. Until F05 adapter evidence exists, any predicate requiring byte-identity proof remains incomplete/unverifiable; do not infer success from SQLite TEXT storage class, `CAST(TEXT AS BLOB)`, or `PRAGMA encoding`.

PR01-D payload digest remains a distinct digest domain and must not be substituted for TaskRevision `task_digest`.

## 8. Operation-level outcomes and error taxonomy boundary

The Repository exposes only `record | None` for successful storage lookup. It does not return business statuses such as MISSING, INVALID_ASSOCIATION, FAIL, or UNVERIFIABLE.

- `None` means exact query success + zero rows only.
- Whether zero rows are valid MISSING is decided by the owning consumer predicate.
- A required TaskRevision missing behind a TaskRecord current-revision pointer is an association contradiction only when positively established by a complete valid snapshot.
- SQL/connection/snapshot failure, required reader absence, incomplete read-set, unsupported ContractVersion, and unavailable byte proof must not be converted into absence or negative proof.
- A positively established persisted invariant contradiction maps to the authoritative integrity-failure path.
- An inability to complete proof maps to the authoritative incomplete/unverifiable/unavailable path.

No exact Application error identifiers have been located in M2.9.3 for these cases. Existing DomainError, generic ApplicationError shape, event-scoped ReasonCodes, and M2.9.6 PASS/FAIL/UNVERIFIABLE are not interchangeable error identifiers. Therefore this document deliberately does not mint identifiers or repurpose ReasonCodes. C-02 cannot close until the owning M2.9.3 Application contract supplies an exact mapping.

No automatic retry is authorized. Any future approved retry must exit the failed UoW, create a fresh UoW/snapshot, and repeat the entire required read-set. Never combine facts from different snapshots.

## 9. Binding read-set boundary

The TaskRevision exact-read itself requires no generic binding abstraction. Additional binding reads may be added only where an approved WP05/WP06 predicate names the exact referenced entity, key, owning aggregate, authoritative reader, and association invariant.

The predicate-to-reference/read-capability/association-check map remains OPEN. Until its owning contracts define those facts, operations requiring them remain blocked as incomplete/unverifiable. Do not infer a binding from field names or introduce a binding table, column, digest, or generic repository.

## 10. C-02 closure items still open

1. M2.9.3 technical owner explicitly adopts or revises the Protocol, record, and dual-UoW exposure in §§2–5.
2. M2.9.3 technical owner defines the closed Application error representation and stable mapping for exact-read failures; no identifiers may be invented by this candidate.
3. WP05/WP06 owners complete the predicate-to-reference/read-capability/association-check map, including PolicyEvaluation source/association.
4. M2.9.2 owner aligns persisted columns, constraints, schema selector and immutable composite identity against C-01 and this read contract (C-03).
5. F05 supported adapter behavior and reproducible byte-round-trip evidence remain required before claiming payload-byte verification.
6. Retry remains disabled unless the owning transaction policy explicitly defines eligible failure classes and a bounded whole-read-set retry.
7. Formal independent review is required under the WP01 E1 process.

## 11. Conformance tests required after adoption and implementation authorization

- exact SQL binds both key values and returns no more than one row;
- valid row / zero row / malformed row / impossible duplicate row;
- TaskId and revision exact-type/range validation, including bool rejection;
- no latest/current/projection/cache/legacy substitution;
- same connection identity across all repositories within RO-UoW and Write UoW;
- stable RO snapshot and Write UoW transaction behavior;
- TaskRevision reads in Write UoW observe the same transaction, not a second connection;
- no lifecycle or write methods on TaskRevisionReadRepository;
- exact identity association checks for WP05 Phase A/B and WP06;
- unsupported ContractVersion fails closed;
- F05 byte round-trip tests across supported adapter lifecycle paths;
- C-01 V1-001 digest conformance;
- exact mapping of infrastructure failures without converting to None;
- no automatic retry and no cross-snapshot read-set mixing.

No tests are run or claimed by this design candidate.

## 12. Status

- C-02: **OPEN**.
- Dual-UoW interface ambiguity: resolved at candidate level; technical-owner adoption pending.
- Exact query and immutable record: specified at candidate level; technical-owner adoption pending.
- Application error taxonomy: OPEN.
- Predicate/binding read-set: OPEN.
- F05 byte-round-trip evidence: OPEN / not available.
- C-03 schema alignment: OPEN.
- Independent review: pending.
- Implementation authorization: NOT GRANTED.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
