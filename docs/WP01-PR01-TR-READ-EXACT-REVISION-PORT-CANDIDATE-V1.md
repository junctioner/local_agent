# WP01 PR01 — TR-READ Exact TaskRevision Port Candidate v1

- Status: **PROJECT-OWNER DESIGN BASELINE — EXACT-READ CONTRACT ADOPTED; IMPLEMENTATION NOT AUTHORIZED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Design decision: project-owner adopts the minimal exact-revision read contract below
- Architecture source: M2.9.3 §7.1 and AUTH-31.2.7
- Implementation: **NOT AUTHORIZED**

## 1. Purpose and authority boundary

This document records the project-owner's selected exact-revision read contract. It is a design decision, not a claim of separate role approval or independent review.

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
5. The concrete exact-revision Protocol is not present in the current M2.9.3 read-only inventory and is specified by this PR01 design baseline.
6. The TR-DIGEST design baseline defines the complete version tuple selected by `schema_version`; this reader returns stored digest/version facts but does not compute or repair them.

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
- The returned value is immutable and detached from mutable SQLite row/dict objects. It is a snapshot value, not a live ORM/SQLite object.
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
5. A contradictory row identity, unsupported stored contract version, corrupt/non-canonical stored payload, or incomplete read is not represented as `None`; it raises a typed read failure which is mapped at the Application boundary.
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

The precise SQLite statement used to establish the read snapshot is governed by AUTH-31.2.7 and the concrete adapter contract; this Port does not open or establish a second snapshot.

## 6. Binding facts and aggregate relationships

The exact revision read is necessary but does not itself authorize inventing or duplicating policy/binding relationships.

- The requested revision must be the revision referenced by the caller's already-approved authoritative predicate/reference.
- Any required binding facts must be resolved through their existing authoritative owner-defined readers and relationships, enlisted in the same RO-UoW.
- A projection may not substitute for an authoritative immutable revision or binding record.
- If the current authoritative contracts do not expose a required binding fact, the owning contract must close that separate gap; this candidate does not add speculative fields to `TaskRevisionReadRecord`.
- The complete read-set must remain inside one stable RO-UoW snapshot.

## 7. Outcome and error semantics

This contract does not mint new Native Messaging error codes. Repository-level failures are typed internal failures; the Application boundary maps them to the existing stable Host error envelope (`code`, safe `message`, `retryable`) using the authoritative error catalogue. Raw SQLite exceptions, paths, SQL, payload text and stack traces never cross the boundary.

| Semantic condition | Required behavior |
|---|---|
| Exact key exists and row identity matches | Return immutable `TaskRevisionReadRecord`. |
| Exact key absent in a complete, valid snapshot | Return `None`; caller may classify this as valid absence according to the predicate. |
| Returned row identity contradicts requested key | Raise typed internal integrity failure; never return the row as a match. |
| Stored schema/digest profile unsupported | Raise typed internal unsupported-contract failure; never use current Host defaults. |
| Stored payload is malformed or violates its persisted canonical representation | Raise typed internal corrupt-record failure; do not repair it during read. |
| SQLite/adapter error, interrupted read, or incomplete result | Raise typed internal unavailable/incomplete-read failure; never convert to `None`. |
| Snapshot unavailable or invalidated | Raise typed internal snapshot-invalid failure; abort the attempt and never mix a replacement snapshot into the same result. |
| UoW closed before result consumption | Raise typed internal lifecycle failure; do not lazily fetch after close. |

The semantic categories above are normative. Their stable Host error-code mapping must reuse the existing error catalogue; if that catalogue has no suitable code, record the gap before implementation rather than silently collapsing distinct failures. Valid absence is the only condition represented by `None`.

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

## 10. Adopted project design decisions

| Decision | Candidate proposal | Status |
|---|---|---|
| Port name | `TaskRevisionReadRepository` | PROJECT DESIGN BASELINE ADOPTED |
| Method | `get_revision(task_id, request_revision)` | PROJECT DESIGN BASELINE ADOPTED |
| Return type | Immutable view containing all seven existing M2.9.2 revision fields | PROJECT DESIGN BASELINE ADOPTED |
| Missing semantics | `None` only for valid absence in a complete active snapshot | PROJECT DESIGN BASELINE ADOPTED |
| RO-UoW property | `task_revisions` | PROJECT DESIGN BASELINE ADOPTED |
| Same-connection/snapshot rule | Mandatory; no independent connection/cache | SEMANTICALLY ADOPTED; ADAPTER CONTRACT PENDING |
| Binding facts | Existing authoritative readers/relationships only | SEMANTICALLY ADOPTED; EXACT READER MAPPING PENDING |
| Error mapping | Typed internal failures mapped through existing Host error catalogue; no new transport codes | PROJECT DESIGN BASELINE ADOPTED; catalogue mapping check remains |

The selected interface is an additive internal read-only Port. It does not expose write capabilities or add a Native Messaging operation.

## 11. Dependencies and implementation boundary

- TR-DIGEST: project design baseline recorded; exact envelope and version selector must be used consistently.
- TR-READ semantic rule: established by AUTH-31.2.7.
- TR-READ concrete Protocol/signature: project design baseline adopted in this document.
- RO-UoW snapshot lifecycle and adapter proof: existing broader AUTH-31.2.4 / AUTH-31.2.5 gaps remain separately applicable.
- Schema alignment: must be reconciled against the final approved digest and read contracts.
- TaskRevision implementation authorization: not granted.

## 12. Explicit non-authorization

This design baseline does not modify runtime code, Domain types, Ports, Repository implementations, SQLite schema, migrations, APIs, UoW adapters, or storage. It does not claim durable TaskRevision persistence exists. It does not run tests/CI, create digest golden vectors, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 13. Superseding addendum — stable Application read-error catalogue
Date: 2026-12-16

The Application read-error mapping gap identified in §7 and §10 is resolved at design level by `docs/WP01-PR01-C05-F04-APPLICATION-READ-ERROR-CATALOGUE-AND-CONSUMER-SEMANTICS.md`.

The selected catalogue defines seven stable Application identifiers:
- `TASK_REVISION_READ_IDENTITY_CONFLICT`
- `TASK_REVISION_READ_CONTRACT_UNSUPPORTED`
- `TASK_REVISION_READ_PAYLOAD_CORRUPT`
- `TASK_REVISION_READ_INCOMPLETE`
- `TASK_REVISION_READ_UNAVAILABLE`
- `TASK_REVISION_READ_SNAPSHOT_INVALID`
- `TASK_REVISION_READ_UOW_CLOSED`

Valid absence remains `None`, and only after a complete successful exact-key read in a valid active snapshot. The Application layer maps typed internal failures through the existing `ApplicationError(code, safe_message, retryable=False)` envelope. These identifiers are not event ReasonCodes or Native Messaging message types.

This addendum supersedes the earlier statement that stable identifiers must be sourced from an existing catalogue or separately approved before design closure. No existing catalogue was suitable; the project design now defines the missing read-specific identifiers. Runtime implementation and tests remain outstanding engineering work.
