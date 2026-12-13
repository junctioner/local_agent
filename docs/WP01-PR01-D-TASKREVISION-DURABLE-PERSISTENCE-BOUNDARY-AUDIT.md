# WP01 PR01-D — TaskRevision Durable Persistence Boundary Audit

- Status: **IMPLEMENTATION GAP CONFIRMED IN THE REVIEWED PR #102 HEAD**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Audited branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Audited HEAD before this document: `f8c0fde1c785d0d7ebe1672593f710548a57e80e`
- Nature: documentation-only source audit; no runtime tests executed
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive result

The reviewed repository contains an implemented SQLite `TaskStore` for a bounded, single-row-per-task registry and a separate immutable TaskRequest construction path. It does **not** contain an implemented durable `TaskRevision` model/table/repository, exact revision read API, or the M2.9.3 Task + revision + event + projection UnitOfWork transaction.

M2.9.2, M2.9.3 and M2.10.7 specify the intended schema, invariants, migration and transaction behavior. Those documents are design contracts, not evidence that the corresponding persistence adapters or migration runner exist in the reviewed Host source tree.

**Disposition: TaskRevision durable persistence is NOT IMPLEMENTED / NOT VERIFIED in the reviewed repository head.** The in-memory TaskRequest digest cannot be treated as a digest read from an authoritative immutable TaskRevision record.

## 2. Audited source scope

Inspected current branch tree and these exact source files:

| Source | Reviewed revision / scope |
|---|---|
| `host/clea_native_host.py` | Blob `80e729e1786f764ba6009dd80768f7e43b92695b`; TaskStore schema, connection scope, task query, result report/query, task submit insertion path. |
| `host/clea_host/domain/task.py` | Blob `d5b0f2f636d8959fa36d9e591236a9563d4628e6`; immutable in-memory TaskRequest entity. |
| `host/clea_host/application/task_request_factory.py` | Blob `698e6217a720255cc280e31a446fd5fd47eed907`; strict input validation, canonicalization and TaskRequest construction. |
| `host/clea_host/infrastructure/jcs_canonicalizer.py` | Reviewed as the JCS utility implementation; no persistence adapter. |
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | Blob `31440375e405d1468b1ae852e7fb210ad26b4f09`; target `task_revisions` DDL and migration design. |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | Blob `609df3545d13d8a7520f126a952f880d0e1c11e8`; Task aggregate, repository/RO-UoW/UoW contracts and transaction invariants. |
| `docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md` | Blob `6b8308e2d5aa73a2f9d3c64cab4c70250560a077`; connection, migration and UoW design. |
| `docs/PR01-F-7-47-EXISTING-REPOSITORY-ADAPTER-SURFACE-INVENTORY-AND-EVIDENCE-AVAILABILITY-AUDIT.md` | Blob `e8d2d5c83a22c1d5b21fe42e1e2f3cd9a25a1079`; prior bounded inventory, used only as corroborating history, not as substitute for current-tree inspection. |

The current `host/` tree contains the Native Host and the `clea_host` application/domain/infrastructure/ports/transport modules, but no concrete persistence package, TaskRevision repository, SQLite UoW adapter, or migration runner path.

## 3. Implemented behavior found

### 3.1 TaskRequest is immutable in memory

`host/clea_host/domain/task.py` describes an immutable TaskRequest entity. It holds immutable JSON values, validated payload and a `TaskDigest`. `TaskRequestFactory` validates the incoming task, canonicalizes the immutable payload and constructs that entity. This proves request validation and in-memory immutability only; it does not persist a TaskRevision.

### 3.2 Native Host TaskStore is a legacy single-row task registry

`host/clea_native_host.py` `TaskStore.__init__` creates:

- `tasks(task_id PRIMARY KEY, payload_json, payload_sha256, status, created_at, updated_at)`;
- `task_conflicts(conflict_key PRIMARY KEY, task_id, attempted_sha256, detected_at)`;
- `task_results(task_id PRIMARY KEY, result_id UNIQUE, result_json, result_sha256, recorded_at)`.

The task-submit path inserts one row into `tasks` and records conflict metadata for a duplicate task ID with a different payload digest. The row has no `request_revision`, `schema_version`, `canonicalization_version`, or immutable canonical revision record. The table has one row per task ID; this is not the M2.9.2 `task_revisions` relation.

`TaskStore.get(task_id)` returns metadata including the stored payload SHA-256, status and timestamps. It does not accept a revision number and does not return an exact immutable revision. The result query is separately keyed by task ID.

The `task_results` table and `execution_verified=false` behavior concern unverified result reports; they do not supply TaskRevision persistence or authority.

## 4. Required durable contract versus current evidence

| Capability | Required design | Current source evidence | Finding |
|---|---|---|---|
| Immutable TaskRevision record | M2.9.2 `task_revisions` keyed by `(task_id, request_revision)`; no UPDATE/DELETE; new content creates a new revision. | Current TaskStore has one `tasks` row per `task_id`; no `task_revisions` table in its schema. | NOT IMPLEMENTED in inspected Host source. |
| Version-bound revision digest | `task_digest`, `canonical_payload_json`, `schema_version`; digest binds canonicalization version. | TaskRequestFactory computes a JCS digest and stores it on an in-memory TaskRequest; legacy TaskStore stores `payload_sha256` with no schema/canonicalization version. | NOT PROVEN for durable TaskRevision. |
| Exact revision lookup | Read a specific `(task_id, request_revision)` and return the exact immutable revision. | `TaskStore.get` accepts only `task_id` and returns current task metadata. M2.9.3 read Port `TaskReadRepository.get` returns TaskRecord, with no revision-specific read method in the shown contract. | NOT IMPLEMENTED / CONTRACT GAP. |
| Task + revision atomic write | Insert TaskRecord + TaskRevision and update current revision. | Current task submit inserts the legacy `tasks` row; no TaskRevision insertion/current_revision pointer. | NOT IMPLEMENTED. |
| Event + projection atomicity | TaskRecord pointer, revision, task event(s), projection and audit metadata in one UoW transaction. | No concrete EventStore, projection repository, or UoW adapter in reviewed Host tree. | NOT IMPLEMENTED. |
| Read-only snapshot | RO-UoW with consistent snapshot, no mutation or migration. | `TaskStore.get` opens an individual SQLite read-only connection, not a multi-repository snapshot UoW. | PARTIAL, NOT CONFORMANT TO DESIGN. |
| Migration to canonical schema | WP02 migration runner imports legacy rows into `tasks` + `task_revisions`, validates identity/digest and records migration ledger. | M2.10.7 specifies the migration; no concrete migration runner/module was found in the current Host tree. | DESIGN ONLY. |

## 5. Design requirements confirmed

### M2.9.2

Section 3.2 defines `task_revisions` with composite primary key `(task_id, request_revision)`, `task_digest`, `canonical_payload_json`, `schema_version`, `source_type` and `created_at_utc`. The design requires revisions to be immutable and the digest to bind the canonicalization version (§3.2, around lines 191–214).

### M2.9.3

Section 4.3 requires revision numbering from 1, no overwrite, current_revision pointing to a real revision, and the current_revision pointer, revision insertion, task events and projection update to commit in the same UoW. Sections 7.1–7.2 define Repository, TaskReadRepository, ReadOnlyUnitOfWork and UnitOfWork Protocols. Section 12.3 specifies integration acceptance for Task + revision + event + projection atomicity.

These are normative design requirements. The existence of Protocol examples in a Markdown design document does not establish a concrete Python adapter.

### M2.10.7

Sections 5.1–5.3 require a single connection per UoW, explicit transaction ownership, read-only snapshot semantics and fail-closed handling of commit uncertainty. Sections 7.1–7.3 define the legacy import plan that creates canonical tasks/task_revisions and preserves legacy payload/digest facts. The current Host tree does not implement this runner.

## 6. Findings and status

| ID | Finding | Status |
|---|---|---|
| TDP-01 | Current TaskRequestFactory creates an immutable in-memory request, not a durable TaskRevision. | CONFIRMED |
| TDP-02 | Current TaskStore persists one task row per task ID, not immutable revision rows. | CONFIRMED |
| TDP-03 | Current task query cannot address or return a specific request revision. | CONFIRMED |
| TDP-04 | Current TaskStore digest field is legacy `payload_sha256` without a persisted canonicalization/schema version binding. | CONFIRMED |
| TDP-05 | Concrete TaskRepository/TaskRevision repository and TaskReadRepository adapters were not found in the reviewed Host tree. | NOT IDENTIFIED |
| TDP-06 | Concrete UoW/RO-UoW and Task + revision + event + projection atomic commit were not found in the reviewed Host tree. | NOT IDENTIFIED |
| TDP-07 | Concrete WP02 migration runner and migration ledger were not found in the reviewed Host tree. | NOT IDENTIFIED |
| TDP-08 | M2.9.2/M2.9.3/M2.10.7 define the intended future contract and migration behavior. | DESIGN ONLY |

## 7. Gate disposition

**TaskRevision durable persistence gate: NOT PASSED.**

The following claims must remain unavailable:

- “TaskRevision is durably persisted and immutable.”
- “A caller can retrieve the exact authoritative revision by `(task_id, request_revision)`.”
- “The stored revision digest is bound to the approved canonicalization/schema version.”
- “Task + revision + event + projection commit atomically.”
- “The current TaskStore is the M2.9.2 canonical schema implementation.”

Current TaskStore functionality may continue to be described narrowly as a legacy task registry and unverified result-report store. Its stored `payload_sha256` must not be promoted to a version-bound TaskRevision digest.

## 8. Required next work, in dependency order

1. **Close digest contract ownership first:** complete the pending TaskRevision digest-envelope owner decision request. No digest formula or version mapping is inferred by this audit.
2. **Specify exact revision read authority:** the TaskReadRepository / RO-UoW contract must expose an exact revision lookup or an explicitly approved aggregate read that returns the selected immutable revision and its version metadata. The owner must decide the contract; this audit does not invent a method signature.
3. **Implement the canonical persistence package only after authorization:** task/revision repository, immutable insert constraints, current_revision pointer, schema/migration runner and read-side adapter.
4. **Implement transaction integration:** task + revision + event(s) + projection + audit metadata in one UoW, with rollback and commit-uncertain behavior per WP02/WP03.
5. **Add integration acceptance:** exact revision round-trip, digest recomputation under the stored version, immutability/UPDATE-DELETE rejection, FK integrity, same-UoW atomicity, rollback, consistent RO snapshot, migration idempotency and legacy compatibility.
6. **Re-audit source and test evidence:** only implementation and test evidence from an exact immutable commit may close the gate.

## 9. Explicit non-authorization

This document is a bounded repository-source audit only. It does not:

- change any code, schema, migration, API, Ports, repositories, EventStore, projections or UoW;
- define the TaskRevision digest envelope, canonicalization version alias, or historical migration formula;
- authorize implementation, integration tests or CI execution;
- activate an Executor, issue production credentials, or enable process execution;
- authorize merging PR #102, closing it, or changing its Draft state.

**Final result:** the reviewed repository still has a legacy single-row TaskStore and in-memory TaskRequest canonicalization, while the durable immutable TaskRevision architecture remains design-only. The next technical dependency is an approved digest contract and exact revision read contract, followed by separately authorized persistence implementation. All execution and credential safety boundaries remain unchanged.