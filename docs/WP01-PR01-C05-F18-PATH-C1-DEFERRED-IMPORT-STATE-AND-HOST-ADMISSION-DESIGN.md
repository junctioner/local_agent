# WP01 PR01 — C05-F18 Path C1 Deferred-Import State and Host Admission Design

- Status: **PROJECT-OWNER TECHNICAL DESIGN BASELINE — DESIGN ONLY**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- PR: #102
- Related: M2.9.2 §§4.2, 6.1–6.4, 8, 9.2, 9.5; C05-F06 through F11; TR-DIGEST; TR-READ; AUTH-31.2.7
- Scope: historical TaskStore snapshot-only deferral, durable source disposition, startup admission, later import boundary
- Runtime code, DDL, migrations, database access, tests: **NOT AUTHORIZED / NOT PERFORMED**

## 1. Decision

Adopt **Path C / C1 — snapshot-only deferral** as the project design baseline.

When a recognized legacy TaskStore source exists but authoritative TaskRevision digest/version provenance cannot be proven:

1. Preserve the legacy source as immutable, read-only migration snapshots.
2. Do not create active `tasks`, `task_revisions`, `task_conflicts`, task events, or task projections for deferred legacy rows.
3. Do not reinterpret legacy `payload_sha256` as `task_digest`; do not infer Task Protocol, canonicalization, digest profile, or composite `schema_version`.
4. Record the source disposition separately from schema migration progress.
5. Keep the Host in a non-serving maintenance/deferred mode. **Block all business writes and all TaskRevision-dependent reads**, including fresh task intake, until the deferred source is imported under a separately established authoritative mapping/contract.
6. Permit only bounded diagnostics that do not mutate the database or expose legacy rows as active tasks.
7. Later import is a separate, versioned, all-or-nothing operation. It cannot rewrite an applied migration or silently change the meaning of an existing ledger row.

This choice is conservative but coherent with the current active-schema invariants: an active task anchor must reference an authoritative TaskRevision; an unproven legacy row cannot satisfy that invariant.

## 2. Separate state dimensions

The design distinguishes three independent facts:

| Dimension | Authority | Meaning |
|---|---|---|
| Schema migration progress | `schema_migrations` | Which immutable schema migration artifacts committed |
| Legacy source disposition | Dedicated deferred-import state contract defined here | Whether legacy source was absent, preserved/deferred, or fully imported under an approved contract |
| Host admission mode | Derived at startup; never trusted from an in-memory cache alone | Whether normal services and UoWs may be exposed |

`PRAGMA user_version` remains only a mirror of the maximum applied schema migration version. It must never encode import disposition.

Recovery status is a fourth independent safety condition. Existing recovery rules remain authoritative; a recovery failure yields the existing `RECOVERY_BLOCKED` condition and is not rewritten as a source disposition.

## 3. Durable source-disposition vocabulary

The durable source disposition has exactly three terminal/operational values:

| Value | Normative meaning |
|---|---|
| `NO_LEGACY_SOURCE` | A complete authoritative inventory found no recognized legacy source tables/rows for this installation and schema baseline |
| `LEGACY_IMPORT_DEFERRED` | A recognized legacy source was positively identified and preserved; no active TaskRevision import was performed |
| `LEGACY_IMPORT_COMPLETED` | Every source row in the bound immutable inventory was imported under one exact approved mapping/contract and all required reconciliation passed |

The following are **Host admission outcomes**, not source dispositions:

- `STARTING`: transient process state while preflight is running.
- `NORMAL_ACTIVE`: derived only after all schema, source, integrity and recovery checks pass.
- `MAINTENANCE_DEFERRED`: derived from a valid `LEGACY_IMPORT_DEFERRED` disposition and matching preserved source inventory.
- `MIGRATION_BLOCKED`: derived when migration/source/schema facts are absent, unknown, partial, corrupt, contradictory or incompatible.
- `RECOVERY_BLOCKED`: derived from failed or unresolved recovery validation.

Do not persist `MIGRATION_BLOCKED` or `NORMAL_ACTIVE` as if they were source-import facts. A blocked condition must not erase the underlying deferred/completed disposition.

## 4. Durable persistence contract

### 4.1 Authority and location

Use a dedicated, versioned source-disposition relation in the target database, not `schema_migrations`, `PRAGMA user_version`, or an unversioned in-memory flag.

The logical design requires:

1. **Current disposition record** — exactly one record per installation/database identity, holding the current source disposition, its contract version, the exact immutable source-inventory identity, the import-contract identity when completed, and the timestamps/evidence references needed to validate the transition.
2. **Append-only disposition transition history** — records every transition, including initial classification, deferral, later import completion, and any explicitly authorized remediation. Existing rows are never overwritten or deleted.
3. Both relations are created by a versioned schema migration and protected by the same SQLite integrity, backup, and migration-ledger rules as the rest of M2.9.2.

The precise physical DDL, column names, indexes, constraints, and migration number are a later M2.9.2 design amendment. This document does not pretend that these relations already exist or silently add fields to `installation_metadata`.

### 4.2 Required logical fields

The current disposition record must represent, at minimum:

- installation/database identity;
- disposition contract version;
- source disposition value;
- source inventory format version;
- deterministic source inventory digest;
- exact recognized source table set and source schema fingerprint;
- per-table source row counts (or a reference to an immutable manifest containing them);
- detection and last-validation timestamps;
- import contract/profile identifier and completion timestamp, present only for `LEGACY_IMPORT_COMPLETED`;
- the transition-history record that established the current disposition.

The append-only transition history must represent:

- transition identifier;
- prior disposition (absent only for initial classification);
- resulting disposition;
- source inventory digest before and after (when applicable);
- operation/forward-migration identity;
- import contract identifier (only for completion);
- UTC timestamp;
- deterministic evidence/manifest reference;
- outcome and stable reason identifier from an existing catalogue, where one exists.

No new global event type or ReasonCode is invented here. These are migration-state records, not Audit Event Catalogue entries. If the existing migration/audit design later requires event publication, it must use an already-defined event type or a separately designed catalogue amendment.

### 4.3 Source inventory identity

A source inventory is not just a table count. Its versioned manifest must bind:

- recognized legacy table names;
- exact source table schemas/column definitions;
- row counts;
- stable primary/business keys;
- deterministic per-row content digests over the exact stored source values/bytes;
- source database/installation identity and the inventory format version.

The manifest algorithm must be deterministic, byte-exact, and versioned before implementation. It must not normalize, parse/reserialize, trim, or rewrite source payloads. If the source cannot be inventoried completely or deterministically, classification is `MIGRATION_BLOCKED`, not `NO_LEGACY_SOURCE`.

The source snapshot is immutable after disposition is recorded. Any source change, table replacement, schema change, row-count change, key change, or digest mismatch invalidates the bound inventory and blocks admission. It must not silently reuse the old disposition.

## 5. State transition contract

Only these transitions are permitted:

| From | To | Preconditions | Atomic result |
|---|---|---|---|
| No disposition | `NO_LEGACY_SOURCE` | Complete inventory proves no recognized legacy source; schema baseline is valid | Persist disposition + transition evidence with the migration/preflight operation that establishes the baseline |
| No disposition | `LEGACY_IMPORT_DEFERRED` | Recognized source is fully inventoried and preserved; required provenance is absent/unproven | Preserve snapshots + persist immutable inventory identity + disposition + transition record as one atomic migration outcome |
| `LEGACY_IMPORT_DEFERRED` | `LEGACY_IMPORT_COMPLETED` | Separate approved import contract and forward migration; exact source inventory still matches; all source rows have deterministic eligible mappings; full reconciliation succeeds | Active graph + import provenance + new disposition + history record commit all-or-nothing |
| Any disposition | blocked admission | Startup mismatch, corruption, unknown version, incomplete inventory, or failed integrity/recovery checks | No repair or disposition rewrite; Host remains non-serving |

No transition from `LEGACY_IMPORT_DEFERRED` to `NO_LEGACY_SOURCE` is allowed merely because source tables were dropped, renamed incorrectly, or became unreadable. No partial import state is represented as `LEGACY_IMPORT_COMPLETED`.

If later source rows are not all mappable, the entire import remains deferred. Do not silently skip rows, quarantine selected rows, or create a mixed active/deferred graph under this design.

## 6. Migration-plan compatibility and immutable artifacts

The publication/application status of the existing M2.9.2 v1/v2/v5 migration artifacts is not established by the design documents alone. Therefore the safe default is **unknown/mixed compatibility population**.

Before any migration implementation is authorized, the supported database population must be inventoried and classified:

### Class A — verified pristine database

No legacy source exists, no partial legacy rename exists, and schema/migration state is internally consistent. It may follow the separately specified fresh-install path and establish `NO_LEGACY_SOURCE`. A verified empty import is not called `LEGACY_IMPORT_COMPLETED`.

### Class B — legacy source present, no target migration applied

Preserve the original source unchanged until a revised immutable migration plan is specified. The revised plan must atomically create the protected snapshots, baseline schema, source inventory evidence, and `LEGACY_IMPORT_DEFERRED` disposition. Host admission remains closed.

### Class C — v1 committed, v2 not committed

The Host must not continue automatically into the existing v2 import path. First verify the exact v1 artifact/checksum and actual snapshot inventory. A revised, forward-compatible plan must establish the deferred disposition and prevent the old v2 import semantics from running. If this cannot be done without mutating an applied artifact or guessing state, block and require a separately designed remediation path.

### Class D — v2/v5 or later already committed

Do not assume that the database is deferred. Verify exact migration names/checksums, active task/revision/conflict/event/projection graph, source snapshots, and row-level reconciliation. Treat it as completed only if the exact applied migration contract and retained evidence prove every required source row was imported under an authoritative mapping. Otherwise classify as `MIGRATION_BLOCKED`; do not relabel existing rows or delete/reimport automatically.

### Class E — unknown, partial, or mixed state

Any unsupported combination, missing ledger entry, checksum mismatch, partial table set, unexpected active row, unknown source schema, or unprovable publication status is `MIGRATION_BLOCKED`. No automatic downgrade, repair, migration continuation, or fresh-empty-database fallback is permitted.

Applied migration files/checksums remain immutable. If their semantics must change, use a new forward design/migration plan and explicit implementation authorization. Never redefine a committed v2 ledger row from “import completed” to “import deferred”.

## 7. Host startup and admission

The Host starts in `STARTING` and must complete the following preflight before exposing any application service, Repository, or RO-UoW:

1. Resolve the configured database path without creating or replacing a database on failure.
2. Validate SQLite version, database header, required connection PRAGMAs, and integrity/recovery preconditions.
3. Read the complete migration ledger; verify sequence, names, checksums, and immutable artifact compatibility.
4. Verify `PRAGMA user_version` equals the maximum committed ledger version.
5. Inventory the exact legacy source tables and any protected `legacy_*` snapshots, including schemas, counts, keys, and source digest manifest.
6. Read and validate the durable source-disposition record and transition history.
7. Reconcile disposition, source inventory, schema ledger, active task/revision/conflict graph, and event/projection graph.
8. Verify backup/recovery state and all required integrity checks.
9. Derive exactly one admission result and only then construct/expose service and UoW factories.

Admission matrix:

| Verified facts | Host mode | Permitted capabilities |
|---|---|---|
| Valid fresh/no-source baseline + `NO_LEGACY_SOURCE` + all integrity checks pass | `NORMAL_ACTIVE` | Normal services per existing capability boundaries |
| Valid preserved source + matching `LEGACY_IMPORT_DEFERRED` | `MAINTENANCE_DEFERRED` | Bounded non-mutating diagnostics only; no business reads/writes |
| Proven complete import + matching `LEGACY_IMPORT_COMPLETED` + full reconciliation | `NORMAL_ACTIVE` | Normal services per existing capability boundaries |
| Missing/unknown/partial/contradictory state or any preflight failure | `MIGRATION_BLOCKED` | No application service or UoW |
| Restore/recovery validation failure | `RECOVERY_BLOCKED` | No application service or UoW |

The selected policy is intentionally strict: while deferred, **all business writes are blocked**, including fresh task intake; all TaskRevision exact reads and predicate verification are blocked. A legacy snapshot reader is not part of `TaskReadRepository`, `TaskRevisionReadRepository`, or a predicate RO-UoW. No active-task view may be synthesized from legacy snapshots.

## 8. Host lifecycle, exclusivity and RO-UoW interaction

1. Admission mode is immutable for the lifetime of one admitted Host service generation.
2. Any migration, import, restore, or mode transition requires the Host to stop admitting new UoWs, drain all active UoWs, close all repository connections, and enter a quiescent maintenance boundary.
3. No migration/import/restore may run while any application UoW is active.
4. After a transition, the Host must restart or construct a new service generation and rerun full preflight before admission.
5. A pre-check on a separate SQLite connection is not proof that an operation's RO-UoW sees the same source/admission state. No mixed-mode attempt is allowed.
6. Cross-process access to one database must be serialized by an explicit supported deployment/locking contract. Until that contract and evidence exist, the design assumes one Host process owns the database; a second process must fail closed rather than concurrently migrate or serve it.
7. Snapshot establishment, transaction mode, close behavior, and adapter-level guarantees remain governed by AUTH-31.2.7 and the concrete SQLite adapter design; this document does not invent a lock primitive or claim adapter proof.

## 9. Backup, restart and recovery

- A backup must include the migration ledger, disposition current record, append-only transition history, protected legacy snapshots, and all active target tables in one SQLite-consistent backup image using the existing Online Backup API requirements.
- Verify the backup independently before any schema/source mutation, including the required integrity and digest checks.
- A raw copy of only the main database file is not a complete WAL-consistent backup.
- Restart always returns to `STARTING`; no prior in-memory `NORMAL_ACTIVE` or `MAINTENANCE_DEFERRED` status is trusted.
- Restore is a quiesced operation. Restore the database image, then rerun complete preflight and compare the restored disposition with actual source inventory.
- If backup/restore separates the disposition record from source snapshots or produces a mismatch, enter `RECOVERY_BLOCKED` or the existing recovery failure state. Do not repair by guessing.

## 10. Later import contract

A later import is not a retry of the old v2 migration and is not an edit to an applied migration.

It requires, before implementation:

1. An exact versioned import contract that proves source-to-target mapping and TaskRevision digest/version provenance without claiming unavailable historical metadata.
2. A complete immutable source inventory bound to the deferred disposition.
3. An explicit forward migration identity and checksum.
4. Deterministic mapping for every source task, conflict, and other migrated record covered by the contract.
5. Exact handling of legacy results: retain as unverified legacy reports unless a separately approved authoritative contract proves otherwise.
6. All-or-nothing transaction/reconciliation semantics. If any row is ambiguous or invalid, no active graph is committed and disposition remains deferred.
7. Duplicate/idempotency behavior keyed to the exact source inventory and import-contract version.
8. Verification of all active foreign keys, task/revision identities, digests, events, projections, source/target counts and per-row mapping.
9. Atomic commit of active rows, import provenance, `LEGACY_IMPORT_COMPLETED`, and the append-only transition record.
10. A restart after failure must classify the database as either the prior intact deferred state or the fully reconciled completed state, never an intermediate serving state.

No source row may be silently skipped. A new source inventory is a new fact and cannot inherit the previous inventory identity.

## 11. Acceptance criteria (design requirements; not executed)

Future implementation tests must cover:

- pristine no-source database establishes `NO_LEGACY_SOURCE`, distinct from import completion;
- legacy source with missing provenance remains snapshot-only and `LEGACY_IMPORT_DEFERRED`;
- no active task, revision, conflict, task.received event, or task projection is created for deferred rows;
- the existing deferred composite FK remains intact; no task anchor exists without its exact revision;
- disposition/history and snapshot preservation commit atomically and survive restart;
- migration ledger and `user_version` remain distinct and consistent;
- unknown/partial/mismatched inventory or state fails closed;
- a deferred database exposes no business service, no RO-UoW, no exact-read or predicate verifier, and no business write;
- no-source, deferred, completed, blocked, and recovery-blocked cases are distinguished;
- old applied migration checksums are never modified;
- import retry is deterministic/idempotent and all-or-nothing;
- fault injection before/after every commit boundary yields either intact deferred state or fully reconciled completed state;
- backup/restore preserves disposition, transition history, snapshots and inventory identity;
- no second Host process can bypass the declared single-owner database boundary;
- no migration, repair, import, or restore starts while an application UoW remains active.

No tests, migrations, database reads, restores, DDL, or runtime operations were performed for this design.

## 12. Remaining technical dependencies

1. Verify the actual publication/application inventory for M2.9.2 v1/v2/v5 before choosing a migration compatibility path. This fact cannot be inferred from design documents.
2. Specify the versioned source-inventory manifest byte algorithm and physical schema for the current/transition relations in the M2.9.2 amendment.
3. Reconcile the exact stable Host error identifiers for `MIGRATION_BLOCKED`, `RECOVERY_BLOCKED`, and maintenance admission rejection against the existing error catalogue; do not invent transport codes.
4. Complete the supported single-process database ownership/deployment contract or provide an explicit cross-process exclusivity design.
5. Reconcile the design with AUTH-31.2.7 RO-UoW snapshot lifecycle and TR-READ exact-read admission.
6. Update M2.9.2 §§4.2, 6.1–6.4, 8, 9.2 and 9.5 only after the design is reconciled as a whole.

These are technical design dependencies, not approval or independent-review gates.

## 13. Explicit non-authorization

This document is a project-owner technical design baseline only. It does not modify M2.9.2 DDL, migration files, runtime code, Host services, repositories, UoW adapters, or user databases. It does not run tests, migrations, backups or restores; does not authorize TaskRevision implementation; does not activate Executors or process execution; and does not merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 10. Superseding C1 source-disposition and Host-admission decision — 2026-12-16

The adopted project decision is `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`.

Path C1 is selected: unproven historical TaskStore rows remain immutable non-authoritative snapshots. They do not create active tasks, TaskRevisions, conflicts, task events or projections. A deferred database blocks all business writes, fresh intake, ordinary business UoWs, TaskRevision exact reads and predicate verification. `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED` and `LEGACY_IMPORT_COMPLETED` remain distinct source dispositions; Host admission remains a separately derived state.

Unknown/mixed/partial population is P7 and blocked. A later import requires a separate versioned all-or-nothing forward contract. These are adopted design decisions; the physical relations, DDL, adapter and admission tests remain unimplemented.
