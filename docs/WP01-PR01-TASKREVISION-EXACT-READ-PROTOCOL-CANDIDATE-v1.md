# WP01 PR01 — TaskRevision Exact Read Protocol Candidate v1

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **PROPOSAL ONLY — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Scope: C-02 exact immutable TaskRevision read contract.
- Depends on: current project-owner adoption record, C-06 alignment delta, and the fresh-profile scope.
- Supersedes: nothing.

## 1. Purpose and boundaries

This proposal defines a narrow authoritative read of one immutable TaskRevision by the exact composite identity:

`(task_id, request_revision)`.

It does not define a latest-revision query, a current-revision lookup, a projection read, a generic binding repository, or a fallback to legacy TaskStore data. It does not authorize implementation.

The read must execute inside the caller's already-active read-only Unit of Work (RO-UoW). The reader must use that UoW's connection and snapshot; it must not open an independent connection or transaction.

## 2. Candidate Protocol and signature

Candidate port name:

`TaskRevisionExactReader`

Candidate method:

```python
class TaskRevisionExactReader(Protocol):
    def get_exact(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
        uow: ReadOnlyUnitOfWork,
    ) -> TaskRevisionReadOutcome: ...
```

Contract requirements:

- `task_id` is the existing validated TaskId value object; the reader does not normalize or reinterpret it.
- `request_revision` is a positive SQLite-compatible integer in the range 1 through 2^63-1.
- `uow` is the active RO-UoW supplied by the application service. It must be active, read-only, and own the snapshot/connection used by the query.
- The reader must not commit, roll back, close, replace, or otherwise control the caller's UoW lifecycle.
- The reader must not silently create a UoW if the supplied one is missing or invalid.
- SQL predicate must constrain both `task_id = ?` and `request_revision = ?`. A query constrained only by task ID is not an exact read.
- No ordering/limit trick, current-revision pointer, projection, cache, or newer revision may be used as a substitute for the exact key.

The concrete Python module path and dependency-injection registration belong to the implementation design and must be aligned with the repository's final package layout before coding.

## 3. Immutable successful record

Candidate return record:

```python
@dataclass(frozen=True, slots=True)
class TaskRevisionReadRecord:
    task_id: TaskId
    request_revision: int
    task_digest: str
    canonical_payload_json: str
    schema_version: str
```

Required validation before returning the record:

1. The stored row exists for the exact requested composite key.
2. The returned `task_id` and `request_revision` equal the requested values exactly.
3. `task_digest` has the adopted TaskRevision digest representation and is verified against the selected, supported digest profile before the record is trusted by a caller that requires verified content.
4. `schema_version` is the complete, exact, case-sensitive ContractVersion selector. It must resolve through the supported one-to-one registry; no partial selector, alias, fallback, or implicit version selection is permitted.
5. `canonical_payload_json` is returned as stored TEXT without parse/reserialize, trimming, normalization, pretty-printing, newline conversion, BOM substitution, or lossy decoding.
6. The strict UTF-8 bytes of the returned text must be checked against the authoritative canonical payload byte source under the approved TaskRevision persistence adapter contract. Until that adapter and byte-round-trip evidence exist, callers requiring this proof must treat the read as incomplete/unverifiable rather than assume success.

The record contains no `current_revision`, mutable status, projection fields, or inferred binding fields. The record is immutable after construction.

## 4. Outcome model

The Protocol returns a typed outcome rather than using `None` to collapse distinct conditions.

Candidate structural variants (these are local result-shape names, not new DomainError identifiers, ReasonCodes, or persisted statuses):

- `FOUND(record: TaskRevisionReadRecord)`
- `ABSENT`
- `UNSUPPORTED_VERSION`
- `INCOMPLETE`
- `UNAVAILABLE`
- `INTEGRITY_CONTRADICTION`

The final implementation may express these variants using the repository's established result/union convention. It must not add new global error identifiers merely to match these candidate labels.

### 4.1 FOUND

Return FOUND only after a complete exact-key lookup and all mandatory identity, version, and record-shape checks have succeeded. If the consuming predicate requires digest verification or TEXT byte-round-trip proof, those checks must also have succeeded before the caller treats the record as verified.

### 4.2 ABSENT

Return ABSENT only if all of the following are true:

- the exact-key query completed successfully;
- it ran on the active, valid, stable RO-UoW snapshot;
- the authoritative reader confirms no row exists for the exact composite key;
- no required secondary read or binding fact remains unresolved;
- the owning predicate explicitly defines absence as a meaningful result.

A missing row is not ABSENT when the read was partial, interrupted, unsupported, deferred by Host admission policy, or performed against an invalidated/unavailable snapshot.

### 4.3 UNSUPPORTED_VERSION

Use when a row is present but its persisted `schema_version` is unknown, partial, ambiguous, unmapped, or unsupported, or when the corresponding digest/canonicalization implementation is unavailable. Do not fall back to another version or reinterpret historical metadata.

### 4.4 INCOMPLETE

Use when the authoritative proof cannot be completed, including a missing required reader, unresolved required binding relationship, missing required field, truncated/partial result, unavailable adapter evidence, or a required same-snapshot read that was not performed.

INCOMPLETE is not a negative verification and must never be translated to ABSENT.

### 4.5 UNAVAILABLE

Use when the RO-UoW/snapshot/connection is unavailable, invalidated, interrupted, or cannot provide a stable authoritative read. Database operational failures must remain distinguishable from a successful no-row result.

### 4.6 INTEGRITY_CONTRADICTION

Use only when contradictory persisted facts are positively established, for example a row returned under the exact key whose stored identity contradicts the requested identity, or a digest matches while authoritative payload/ContractVersion facts contradict the digest identity.

If the system cannot obtain enough evidence to establish a contradiction, use INCOMPLETE or UNAVAILABLE, not INTEGRITY_CONTRADICTION.

## 5. Mapping to the existing outcome taxonomy

The project-owner adoption record already adopts the semantic boundary from AUTH-31.2.3 and the M2.9.6 distinction:

- valid absence is predicate-scoped and requires a complete authoritative read in a valid stable snapshot;
- operation-level MISSING / INCOMPLETE / UNAVAILABLE / UNVERIFIABLE remain semantically distinct;
- M2.9.6 FAIL means a persisted integrity contradiction has been positively established;
- M2.9.6 UNVERIFIABLE means required proof could not be completed;
- event-scoped ReasonCodes must not be reused for infrastructure/read failures.

This candidate therefore proposes the following semantic mapping only:

| Reader condition | Required semantic disposition | Taxonomy identifier |
|---|---|---|
| Complete exact lookup; row absent; predicate permits absence | MISSING / valid absence | **OPEN — exact existing identifier not verified** |
| Required read-set member or proof missing | INCOMPLETE; no negative verification | **OPEN — exact existing identifier not verified** |
| Snapshot/connection/read operation unavailable or invalidated | UNAVAILABLE | **OPEN — exact existing identifier not verified** |
| Unsupported persisted contract or unverifiable required proof | UNVERIFIABLE / unsupported | **OPEN — exact existing identifier not verified** |
| Positively established contradictory persisted identity/digest facts | FAIL / integrity contradiction | **OPEN — exact existing identifier not verified** |

No identifier is invented in this proposal. Before adoption, the exact existing Application error types/identifiers and their mapping must be verified against the authoritative AUTH-31.2.3, M2.9.3, and M2.9.6 source documents. If no existing identifier accurately represents a condition, record that as a separate taxonomy gap; do not create an identifier here.

## 6. Binding read-set boundary

The exact TaskRevision lookup itself requires only the composite key and immutable TaskRevision fields.

Additional binding facts are not implicitly part of this Protocol. They may be read only when an approved consuming predicate explicitly requires them and an authoritative owning contract defines:

1. the referenced entity and exact key;
2. the owning reader/port;
3. the association predicate that must be checked;
4. the required fields;
5. the requirement that the read uses the same active RO-UoW snapshot.

No generic BindingRepository, binding table, binding digest, TaskRevision binding column, or inferred relationship is introduced.

The complete predicate-to-reference/read-capability/association-check map remains OPEN. Until it is supplied, any operation whose predicate requires an undefined binding fact is INCOMPLETE/UNVERIFIABLE and must fail closed.

## 7. Legacy-deferred admission boundary

This Protocol reads only the active TaskRevision store. It must never synthesize a TaskRevisionReadRecord from a legacy snapshot or use legacy TaskStore as a fallback.

If the Host is in an approved future `LEGACY_IMPORT_DEFERRED` state, the Host admission gate must block TaskRevision-dependent operations according to the separately approved deferred-state contract. An exact-read miss during that state is not valid ABSENT/MISSING.

The current fresh-only implementation scope does not require legacy data import or historical table compatibility.

## 8. Retry rules

Default: do not retry inside the same RO-UoW.

A retry is eligible only when the owning Application operation explicitly declares the underlying failure transient and retry-safe. If eligible:

1. end the failed RO-UoW using its normal lifecycle;
2. create a new RO-UoW and therefore a new snapshot/connection;
3. repeat the entire authoritative read set, including all required binding facts;
4. re-run identity, ContractVersion, digest, and byte-round-trip checks;
5. return an outcome only from the new complete attempt.

Never retry only the failed secondary read while retaining earlier facts from the prior snapshot. Never convert exhausted retries to ABSENT or a negative verification. The exact transient-failure classification and retry budget remain OPEN pending the existing Application error taxonomy and transaction policy.

## 9. Required conformance tests after adoption and implementation authorization

- Exact composite-key SQL predicate test.
- Requested identity equals returned identity test.
- No current_revision/projection/newer-revision fallback test.
- Same-connection/same-snapshot enlistment test.
- Reader does not create, commit, roll back, or close the caller's UoW test.
- Valid ABSENT versus interrupted/partial/unavailable read distinction tests.
- Unsupported/partial/unknown ContractVersion fail-closed tests.
- Positive contradiction versus inability-to-prove distinction tests.
- Required binding reader same-snapshot tests, once the predicate map is defined.
- Legacy-deferred Host admission test; no legacy fallback.
- Retry creates a new RO-UoW and repeats the complete read set.
- Digest verification and TEXT byte-round-trip tests, once their adapters are implemented under separate authorization.

No tests are run or authorized by this design proposal.

## 10. Open items required to close C-02

1. Verify the exact existing Application error types/identifiers in authoritative AUTH-31.2.3, M2.9.3, and M2.9.6 source files.
2. Complete the predicate-to-reference/read-capability/association-check map.
3. Confirm the repository's established Protocol/result-union conventions and final module path.
4. Define retryable operational failures and retry budget using the existing transaction policy.
5. Reconcile the candidate record fields with the frozen TaskRevision schema and adopted digest profile.
6. Obtain explicit technical adoption of the exact Protocol/signature, record fields, semantic outcomes, binding boundary, and retry contract.

## 11. Status and safety

- C-02: **OPEN — candidate drafted; taxonomy identifiers, binding map, and retry policy unresolved.**
- C-01 / DIG-04–DIG-06: **OPEN — separate digest candidate remains unadopted.**
- C-03: OPEN pending contract freeze and schema reconciliation.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- No runtime code, DDL, migration, test expectation, or production behavior is changed or authorized by this document.
