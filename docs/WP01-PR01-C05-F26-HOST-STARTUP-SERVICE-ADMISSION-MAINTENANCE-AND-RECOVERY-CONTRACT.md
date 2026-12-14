# WP01 PR01 — C05-F26 Host Startup, Service Admission, Maintenance and Recovery Contract

- Status: **D11 DESIGN CONTRACT CLOSED — IMPLEMENTATION / CROSS-PROCESS EVIDENCE REMAIN OPEN**
- Date: 2026-12-14
- Audited baseline: `design/wp01-pr01-readiness-closure`
- Related: M2.9.2 §§6–9; M2.9.3 §§7, 11–12; C05-F10, F13, F18, F20, F24, F25; C05-F21 D05/D11/D12; AUTH-31.2.7; TR-READ
- Scope: one authoritative Host lifecycle/admission contract for startup, normal serving, deferred maintenance, migration transition and recovery
- Runtime code, API/Port changes, DDL, migration, database access, backup/restore and tests: **NOT AUTHORIZED / NOT PERFORMED**

## 1. Decision

Adopt the following Host lifecycle as the project design baseline. Process launch is not business admission. Every process starts non-serving; no Transport handler, Application Service, business Repository, TaskRevision reader, RO-UoW factory or business-write capability is exposed until startup preflight and postchecks derive one permitted mode.

Host admission is a derived runtime decision. It is not stored as a substitute for migration progress or legacy source disposition. Three facts remain separate:

1. Schema migration progress: authoritative migration ledger and exact immutable artifact lineage.
2. Legacy source disposition: `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED`, or `LEGACY_IMPORT_COMPLETED`, bound to a complete immutable source inventory.
3. Host admission mode: derived from migration lineage, source disposition, physical/data integrity, recovery status and Host compatibility.

## 2. Canonical Host modes and terminology reconciliation

Use these canonical Host modes:

| Host mode | Meaning | Admission |
|---|---|---|
| `STARTING` | Process has started; startup preflight is in progress | Internal initialization and bounded diagnostics only; no application service/UoW |
| `NORMAL_ACTIVE` | All required preflight, source/lineage reconciliation and postchecks passed | Only capabilities supported by the verified population and Host contract |
| `MAINTENANCE_DEFERRED` | Valid preserved legacy source is explicitly `LEGACY_IMPORT_DEFERRED` | Maintenance diagnostics only; no business services, TaskRevision reads, predicate RO-UoW or business writes |
| `MIGRATION_BLOCKED` | Migration/source/schema/compatibility state is missing, unknown, partial, corrupt or contradictory | Non-serving; restricted diagnostics/recovery coordination only |
| `RECOVERY_BLOCKED` | Backup/restore/recovery state cannot be proven consistent | Non-serving; isolated recovery workflow only |
| `STOPPED_FOR_TRANSITION` | Host is quiescing or exclusively performing authorized migration/import/restore | No new application UoW; all existing UoWs must drain and close |

Terminology reconciliation:
- `LEGACY_IMPORT_DEFERRED` remains a **source disposition**, not a persisted Host mode.
- `MAINTENANCE_DEFERRED` from F18 is the canonical Host mode for a valid deferred disposition.
- F10/F13 uses of `LEGACY_IMPORT_DEFERRED` to label a Host mode are normalized to `MAINTENANCE_DEFERRED`; the underlying source disposition remains unchanged.
- `MIGRATION_BLOCKED` and `RECOVERY_BLOCKED` are derived admission outcomes, not source dispositions.
- `NORMAL_ACTIVE` is never persisted as proof of source disposition or reused across process restart.

This naming clarification does not introduce a new global ReasonCode, Evidence status, event type, database enum or persisted column.

## 3. Startup admission sequence

Every process launch and restart must follow this order:

1. Enter `STARTING` before opening Transport/business admission.
2. Resolve the configured database path and file identity. If an existing expected database cannot be opened, do not fall back to creating an empty database.
3. Validate supported SQLite runtime and required connection/file preconditions using the approved read-only initialization path.
4. Inspect physical schema, integrity, foreign keys, migration ledger continuity, exact migration names/checksums, and `PRAGMA user_version` agreement. Reject unsupported/newer schemas and unknown migration lineage.
5. Validate the active lineage/manifest and any compatibility fence required by that lineage. A lineage marker alone is insufficient.
6. Inventory original legacy tables and protected snapshots; validate exact schema, counts, keys and inventory digest against the durable source-disposition record and append-only transition history.
7. Reconcile the source disposition with the active Task/TaskRevision/Conflict graph and, where applicable, event/projection provenance. Do not infer completed import from table presence or ledger version alone.
8. Validate backup/recovery state and all required postconditions.
9. Derive exactly one canonical Host mode. Any missing, unsupported, partial or contradictory fact selects `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED`, never the most permissive plausible state.
10. Construct/expose only the service and UoW capabilities allowed by that mode. Publish business readiness only in `NORMAL_ACTIVE` after all gates pass.

No business request may race ahead of or bypass these gates. A process liveness response may indicate only that the process exists; it must not be represented as business readiness.

## 4. Capability policy

| Mode | Maintenance diagnostics | Historical snapshot view | TaskRevision exact read | Predicate RO-UoW | Business writes / fresh intake | Migration/import | Recovery/restore |
|---|---|---|---|---|---|---|---|
| `STARTING` | Internal only | No | No | No | No | Only controlled startup initialization after explicit authorization and verified backup/preconditions | Only controlled startup recovery workflow |
| `NORMAL_ACTIVE` | Yes, bounded | No implicit access | Yes, exact `(task_id, request_revision)` only | Yes, one complete stable-snapshot RO-UoW per attempt | Yes, within existing application contracts | No runtime migration; transition required | Only after transition/quiescence |
| `MAINTENANCE_DEFERRED` | Yes, read-only | Not authorized by default; requires a separate explicit history-view contract | No | No | No, including fresh task intake | Later import only through a separately versioned, authorized forward operation | Isolated approved recovery only |
| `MIGRATION_BLOCKED` | Restricted diagnostics only | No | No | No | No | No automatic continuation/repair | Isolated approved recovery only |
| `RECOVERY_BLOCKED` | Recovery diagnostics only | No | No | No | No | No | Isolated recovery procedure only; no active-path admission before validation |
| `STOPPED_FOR_TRANSITION` | Transition diagnostics only | No | No | No new UoW | No | Sole authorized transition operation | Sole authorized recovery operation if that is the transition |

Historical snapshot access is not a `TaskReadRepository`, `TaskRevisionReadRepository`, or predicate reader. It must not return legacy rows as active tasks or produce a valid exact-read `MISSING` result.

## 5. Population classification

The P0–P7 matrix from F12/F13 remains authoritative. This contract does not collapse the evidence populations:

- P0 may enter `NORMAL_ACTIVE` only after a verified fresh baseline, explicit `NO_LEGACY_SOURCE`, and all postchecks.
- P1/P2 with a valid preserved/deferred legacy source enter `MAINTENANCE_DEFERRED`; inconsistent or incomplete disposition enters `MIGRATION_BLOCKED`.
- P3/P4 (v2/v5 already applied) are not reclassified as deferred. They remain restricted until exact artifact, active graph, TaskRevision provenance, event/projection reconciliation and compatibility are proven; otherwise `MIGRATION_BLOCKED`.
- P5 enters `NORMAL_ACTIVE` only if the exact Host version declares compatibility and all schema/provenance checks pass; newer-than-Host or unknown versions are blocked.
- P6/P7 always remain non-serving pending evidence-preserving remediation/classification. Missing evidence is not proof of a fresh database.

## 6. UoW lifecycle and transition race prevention

1. Only `NORMAL_ACTIVE` may admit normal application RO-UoWs or write UoWs.
2. One verification attempt owns exactly one RO-UoW and one stable logical SQLite snapshot. All predicate-required repositories share that UoW connection; no repository opens an independent connection.
3. The startup preflight is not a substitute for the per-attempt snapshot. A separate pre-check connection cannot bind admission facts atomically to a later RO-UoW.
4. Host admission mode is immutable for the lifetime of one admitted service generation.
5. Before migration/import/restore or any mode-changing transition, stop new request/UoW admission, drain in-flight requests, close all UoWs and repository connections, then enter `STOPPED_FOR_TRANSITION`.
6. No migration/import/restore may run while any application UoW remains active. No new UoW may enter after transition shutdown begins.
7. After the transition, do not directly flip an in-memory mode to `NORMAL_ACTIVE`. Re-enter `STARTING`, repeat complete preflight and derive the next mode from durable facts and postchecks.
8. If drain/close fails or an active UoW cannot be accounted for, do not start the state-changing operation; remain non-serving/blocked.

## 7. Process ownership and cross-process boundary

The supported initial design assumption is **one Host process owns a given database at a time**. A second process attempting to serve or migrate the same database must fail closed. The repository currently has no migration runner implementation, and no cross-process ownership mechanism has been implemented or tested.

Before supporting multiple Host processes/instances, a separate implementation contract must define and test an enforceable cross-process ownership/serialization mechanism for serving, migration and recovery. Do not assume that an in-process mutex or a check-then-act preflight is sufficient. This document does not select a lock primitive or claim cross-process safety evidence.

## 8. Migration, backup, restore and restart

- Migration/import/restore is never triggered by ordinary ping, health check, task query or result query.
- Any state-changing migration requires an exact immutable artifact/lineage, classified population, explicit authorization, Host quiescence, closed UoWs, and a verified SQLite Online Backup API backup before mutation.
- A raw copy of the main SQLite file is not accepted as a complete WAL-consistent backup.
- Migration failure must leave the prior verified state intact or produce a clearly blocked/recovery-required state; no partial state is served.
- A process crash before commit requires restart classification from durable ledger/schema/source evidence; do not assume success or failure from process exit alone.
- A crash after commit but before service admission still restarts in `STARTING` and reruns every postcheck.
- Restore is first performed and validated in an isolated path. Active-path replacement requires the separately authorized recovery procedure and verified postchecks.
- Every restart returns to `STARTING`; no cached `NORMAL_ACTIVE` or prior readiness result survives.
- Any disagreement among restored lineage, ledger, source inventory/disposition, guards, schema or active graph results in `RECOVERY_BLOCKED`/`MIGRATION_BLOCKED`.

## 9. Failure behavior

| Condition | Required outcome | Forbidden behavior |
|---|---|---|
| Database missing unexpectedly or existing DB open fails | Remain non-serving; diagnose path/open failure | Silent CREATE_NEW fallback |
| Unknown/partial legacy schema or incomplete inventory | `MIGRATION_BLOCKED` | Treat as no legacy source |
| Ledger gap/checksum/user_version/lineage mismatch | `MIGRATION_BLOCKED` | Rewrite checksum, synthesize ledger row, choose default lineage |
| Deferred disposition but active graph contains deferred-source rows | `MIGRATION_BLOCKED` | Silently delete/reclassify rows |
| RO-UoW snapshot establishment/invalidation/close failure | Attempt unavailable/unverifiable; discard the entire attempt read set | Convert failure to `MISSING` or retry within a mixed snapshot |
| Transition requested while UoWs remain active | Do not begin transition; continue draining or block | Concurrent migration/restore |
| Migration/restore postcheck failure | Remain blocked/non-serving | Reopen services because SQL transaction returned success |
| Restore and source/lineage state disagree | `RECOVERY_BLOCKED` | Guess repair or carry forward old in-memory readiness |

Use existing authoritative outcome/error catalogues. This contract invents no global error identifiers, ReasonCodes, event types or Evidence statuses.

## 10. D11 closure and remaining evidence

D11 is **closed at the design-contract level** by this document, reconciling F10/F13/F18/F20/F24 and M2.9.3 layering/UoW boundaries. It resolves the Host mode naming distinction and specifies admission order, capability gates, quiescence, restart and recovery behavior.

Still open, and not misrepresented as design gaps:
- Migration Runner/lineage/bootstrap implementation and actual v2 guard-bypass/atomicity evidence (D05; C05-F25).
- Exact physical schema, migration artifacts and trigger/ledger ownership (D12; dependent on D05).
- Cross-process exclusivity implementation/evidence if multi-process support is required; initial contract remains single-owner.
- Actual SQLite adapter, Host lifecycle implementation, fault-injection tests, backup/restore tests and runtime observations.
- External release/deployment history and deployed database population evidence.

## 11. Non-authorization

This document is a design contract only. It does not change M2.9.2/M2.9.3 runtime code, API/Port signatures, database schema, migration files, error catalogues, or Host service registration. It does not access or modify any database, run tests, create backups, restore data, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.