# WP01 PR01 — TR-READ Exact TaskRevision Port Candidate v1

- Status: **DECISION-READY INTERFACE CANDIDATE — NOT AN OWNER-AUTHORED CONTRACT; NOT APPROVED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Intended decision holder: M2.9.3 / TR-READ role (`bjw`, per project-owner role allocation)
- Independent review: **NOT COMPLETED**
- Implementation: **NOT AUTHORIZED**

## 1. Purpose and authority boundary

This document proposes the smallest read-only capability that closes the identified exact TaskRevision read-port gap. It is a candidate for the assigned M2.9.3 owner to accept or revise. It does not claim that `bjw` authored or approved the interface.

The candidate preserves the existing M2.9.3 architecture:
- read-only and writable repositories remain separate;
- the Application Service owns the RO-UoW lifecycle;
- one SQLite connection is created on UoW entry and shared by every enlisted reader;
- no repository opens its own connection;
- RO-UoW exposes no commit or write methods;
- no Native Messaging message type or capability is added.

## 2. Controlling facts

1. M2.9.2 defines immutable TaskRevision identity as `(task_id, request_revision)` and persists `task_digest`, `canonical_payload_json`, `schema_version`, `source_type`, and `created_at_utc`.
2. M2.9.3 currently exposes `TaskReadRepository.get(task_id) -> TaskRecord | None` but no exact revision reader.
3. AUTH-31.2.7 requires the exact immutable revision and required binding facts to be resolved in the same stable RO-UoW snapshot.
4. The semantic contract prohibits substituting `TaskRecord.current_revision`, a projection, or a newer revision for the requested revision.
5. The exact Protocol name/signature and outcome taxonomy were deliberately left to an owner-authored M2.9.3 contract revision.
6. The TR-DIGEST contract remains independently open; this reader returns stored digest/version facts but does not define or approve their computation.

## 3. Proposed domain read representation

The reader returns an immutable view of the persisted TaskRevision. The candidate representation contains only fields already present in the M2.9.2 design:

```python
@dataclass(frozen=True)
class TaskRevisionReadRecord:
    task_id: TaskId
    request_revision: int
    task_digest: TaskDigest
    canonical_payload_json: str
    schema_version: ContractVersion
    source_type: TaskSourceType
    created_at_utc: UtcTimestamp
```

Requirements:

- `task_id` and `request_revision` together identify the exact row.
- `canonical_payload_json` is the stored canonical payload text, not a reconstructed payload from a TaskRecord or projection.
- `task_digest` and `schema_version` are returned together with the exact revision they describe.
- `source_type` and `created_at_utc` are included because they are existing M2.9.2 persisted fields; they are not digest inputs by virtue of appearing here.
- The returned value is immutable and detached from mutable SQLite row/dict objects.
- No new binding digest, policy field, or relationship is introduced by this candidate.

If the authoritative TaskRevision domain type already exists under another name, the owner should reuse it rather than create a duplicate type.

## 4. Proposed read-only Protocol

Candidate Python Protocol:

```python
from typing import Protocol

class TaskRevisionReadRepository(Protocol):
    def get_revision(
        self,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionReadRecord | None: ...
```

Semantics:

1. Both arguments are required. `request_revision` must satisfy the existing positive-revision invariant.
2. The lookup predicate is exactly `task_id = requested_task_id AND request_revision = requested_request_revision`.
3. The method must not query by `task_id` alone and then return `current_revision`.
4. `None` means only: the exact key was not present in a successfully completed read against the active, valid snapshot.
5. A contradictory row identity, unsupported stored contract version, corrupt/non-canonical stored payload, or incomplete read is not represented as `None`.
6. The method is read-only and has no add/update/delete/commit methods.
7. No fallback to a newer revision, current revision, projection, legacy task row, or cached object is permitted.

## 5. Proposed RO-UoW composition

Extend the existing M2.9.3 RO-UoW by one read-only property:

```python
class ReadOnlyUnitOfWork(Protocol):
    tasks: TaskReadRepository
    task_revisions: TaskRevisionReadRepository
    results: ResultReadRepository
    projections: ProjectionReadRepository
    legacy_results: LegacyResultReader

    def __enter__(self) -> "ReadOnlyUnitOfWork": ...
    def __exit__(self, exc_type, exc, traceback) -> bool | None: ...
```

This is an additive internal Port only. It does not add a Native Messaging message, capability, or public Extension operation.

### Connection and snapshot rules

1. Application Service creates and enters exactly one RO-UoW for the complete read operation.
2. Infrastructure creates one SQLite connection on UoW entry, applies the existing read-only/query-only settings, and establishes the stable snapshot at the lifecycle point defined by the approved RO-UoW snapshot contract.
3. `tasks`, `task_revisions`, and every other reader exposed by that UoW are bound to that same connection and snapshot.
4. `TaskRevisionReadRepository` must not open a connection, start an independent transaction, defer the lookup until after UoW exit, or use a cache populated outside the snapshot.
5. The Application Service must consume the returned immutable record before leaving the UoW.
6. UoW exit closes/cleans up under the existing M2.9.3 lifecycle rules and must not swallow exceptions.
7. The concrete SQLite adapter must provide integration evidence that concurrent commits do not cause mixed-snapshot reads across enlisted repositories.

The precise SQLite statement used to establish the read snapshot must be defined by the owning RO-UoW snapshot contract and adapter, not invented by this Port proposal.

## 6. Binding facts and aggregate relationships

The exact revision read is necessary but does not itself authorize inventing or duplicating policy/binding relationships.

- The requested revision must be the revision referenced by the caller's already-approved authoritative predicate/reference.
- Any required binding facts must be resolved through their existing authoritative owner-defined readers and relationships, enlisted in the same RO-UoW.
- A projection may not substitute for an authoritative immutable revision or binding record.
- If the current authoritative contracts do not expose a required binding fact, the owning contract must close that separate gap; this candidate does not add speculative fields to `TaskRevisionReadRecord`.
- The complete read-set must remain inside one stable RO-UoW snapshot.

## 7. Outcome and error semantics

This candidate intentionally does not mint new global error-code names. The owner must map these semantic outcomes to the existing authoritative error taxonomy and document the exact stable codes/messages at the Application boundary.

| Semantic condition | Required behavior |
|---|---|
| Exact key exists and row identity matches | Return immutable `TaskRevisionReadRecord`. |
| Exact key absent in a complete, valid snapshot | Return `None`; caller may classify this as valid absence according to the predicate. |
| Returned row identity contradicts requested key | Fail closed as integrity/identity contradiction; never return the row as a match. |
| Stored schema/digest profile unsupported | Fail closed as unsupported contract/version; never use current Host defaults. |
| Stored payload is malformed or violates its persisted canonical representation | Fail closed as invalid/corrupt persisted revision; do not repair it during read. |
| SQLite/adapter error, interrupted page/read, or incomplete result | Propagate as a mapped read failure; never convert to `None`. |
| Snapshot unavailable or invalidated | Abort the read operation; never mix a replacement snapshot into the same result. |
| UoW closed before result consumption | Treat as lifecycle misuse; do not lazily fetch after close. |

The exact distinction between “unsupported version” and “corrupt persisted record,” and the exact public/internal error identifiers, must follow the existing Domain/Application error catalogue. This document does not invent those identifiers.

## 8. Application usage sketch

Illustrative control flow only:

```python
with read_only_uow_factory() as uow:
    task = uow.tasks.get(task_id)
    revision = uow.task_revisions.get_revision(
        task_id=referenced_task_id,
        request_revision=referenced_request_revision,
    )

    if revision is None:
        # Valid absence in this complete snapshot; caller applies
        # the owning predicate's explicit absence disposition.
        ...

    # Verify the returned identity and consume all required binding
    # facts through readers on this same UoW before leaving the scope.
    ...
```

The caller must not derive `referenced_request_revision` from `task.current_revision` unless the already-approved authoritative reference itself explicitly says so. This example does not define a new predicate or binding source.

## 9. Required adapter evidence after separate implementation authorization

The future adapter acceptance package should prove:

1. Exact lookup returns the requested `(task_id, request_revision)` and never a newer revision.
2. A missing exact revision returns `None` only after a complete successful query in the active snapshot.
3. A deliberately mismatched adapter row cannot be accepted as the requested identity.
4. A revision's payload, digest, schema version, source type and creation time are returned from the same immutable row.
5. All RO-UoW readers use one connection/snapshot; a concurrent writer cannot produce a mixed view.
6. The RO reader exposes no write methods and cannot mutate persisted state.
7. Unsupported versions, corrupt payloads, SQLite failures, interrupted reads and invalidated snapshots remain distinguishable from valid absence.
8. The returned object remains immutable and does not retain a live sqlite3.Row or mutable dictionary.
9. No new Native Messaging message type/capability is introduced.
10. No TaskRevision implementation, migration, or adapter is claimed until the separate implementation authorization gate is passed.

These are future acceptance requirements, not tests run by this document.

## 10. Owner decisions required

| Decision | Candidate proposal | Status |
|---|---|---|
| Port name | `TaskRevisionReadRepository` | OWNER DECISION REQUIRED |
| Method | `get_revision(task_id, request_revision)` | OWNER DECISION REQUIRED |
| Return type | Immutable view containing all existing M2.9.2 revision fields | OWNER DECISION REQUIRED |
| Missing semantics | `None` only for valid absence in a complete active snapshot | OWNER DECISION REQUIRED |
| RO-UoW property | `task_revisions` | OWNER DECISION REQUIRED |
| Same-connection/snapshot rule | Mandatory; no independent connection/cache | SEMANTICALLY ADOPTED; ADAPTER CONTRACT PENDING |
| Binding facts | Existing authoritative readers/relationships only | SEMANTICALLY ADOPTED; EXACT READER MAPPING PENDING |
| Error mapping | Existing authoritative taxonomy; no new names invented here | OWNER DECISION REQUIRED |

The assigned M2.9.3 owner must accept/revise each item against this exact document revision and identify the controlling source section. The project-owner adoption of general READ principles is not a substitute for this owner-authored concrete Protocol decision.

## 11. Dependencies and gate status

- TR-DIGEST byte-exact candidate: separate document; still requires owner decision and independent review.
- TR-READ semantic rule: established by AUTH-31.2.7.
- TR-READ concrete Protocol/signature: candidate supplied here; owner decision pending.
- RO-UoW snapshot lifecycle and adapter proof: existing broader AUTH-31.2.4 / AUTH-31.2.5 gaps remain separately applicable.
- Schema alignment: must be reconciled against the final approved digest and read contracts.
- Independent reviewer: not appointed.
- TaskRevision implementation authorization: not granted.

## 12. Explicit non-authorization

This candidate does not modify runtime code, Domain types, Ports, Repository implementations, SQLite schema, migrations, APIs, UoW adapters, or storage. It does not claim durable TaskRevision persistence exists. It does not run tests/CI, create digest golden vectors, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
