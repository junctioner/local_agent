# Fresh-only Migration and Initialization State Machine — Candidate v1

- Workstream: WP01 / PR01 / C05
- Status: **AUTHOR-SIDE CANDIDATE — NOT ADOPTED**
- Scope: new-install SQLite initialization and Host startup gating
- Target: fresh-only schema; no historical TaskStore import or compatibility path
- Safety baseline: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled
- Implementation status: no SQL, runtime code, database, or tests changed by this document

## 1. Purpose and decision boundary

This candidate closes the design gap between the current TaskRevision contract and the older Migration plans that still describe importing historical TaskStore rows.

The project direction for this work is explicit:

1. The active v1 database is created from the new schema only.
2. Historical tables and historical rows are not imported, renamed, translated, backfilled, or used to create TaskRevision, TaskConflict, EventStore, or Projection records.
3. The new schema is the only supported active data model.
4. An existing database that is not demonstrably an eligible fresh database is rejected; it is never silently converted into a fresh database.
5. Business services remain unavailable until initialization, migration verification, schema fingerprint verification, and required integrity checks have all succeeded.

This document is a candidate amendment proposal. It does not itself amend M2.9.2, M2.10.7, the owner adoption record, or any implementation contract. It does not authorize implementation.

## 2. Controlling design conflicts found

The current branch contains these relevant contracts:

- M2.9.2 §6 defines a migration ledger, immutable migration checksums, per-migration transactions, and a v1/v2 path that renames and imports legacy TaskStore tables.
- M2.9.2 §6.4 and §6.5 describe `legacy_tasks`, `legacy_task_conflicts`, `legacy_task_results`, and `legacy_migration` provenance.
- M2.10.7 §6–§7 carries the same dual-path design: fresh/empty and legacy TaskStore.
- M2.9.3 §10 places database initialization and Migration Runner construction under the Host Bootstrap boundary and prohibits import-time database creation or migration.
- The owner adoption record adopts important migration safety properties (backup where applicable, ledger, reconciliation, fail-closed mismatch handling), while its historical TaskStore migration boundary and Path C analysis remain tied to the old-data problem.

For the fresh-only target, the legacy import path is not an alternate runtime mode. It must be marked superseded for the active fresh-only release and removed from the active migration registry/manifest before implementation. Historical documents may remain for traceability, but they must not be executable instructions for the new installation path.

## 3. Normative fresh-only invariants proposed

### 3.1 Database provenance

- A missing database path may be created only by the explicit Host startup initialization path using the existing create-new initialization capability.
- Ordinary health checks, queries, Native Messaging requests, imports, and module imports must never create a database or run DDL.
- An existing database is never overwritten, truncated, deleted, or reinitialized.
- A database with legacy application tables, unknown application tables, unexpected user data, an incompatible schema, or an unrecognized migration history is refused before business services are exposed.
- No legacy table is renamed to free a target table name.
- No legacy row is copied into any new table.
- No legacy digest is inferred, normalized, recomputed, or represented as a new TaskRevision digest.

### 3.2 Fresh database eligibility

A new installation is eligible only when all of the following hold:

1. The database path was absent before the explicit initialization attempt, or the initialization attempt can prove that it is resuming its own previously established fresh-only migration prefix.
2. SQLite header and database integrity preflight succeed.
3. The database contains no application schema or application data except objects created by the recognized fresh-only migration prefix.
4. `schema_migrations` is either absent before the first migration, or contains a contiguous, checksum-valid prefix of the exact fresh-only manifest.
5. `PRAGMA user_version` agrees with the ledger version.
6. Every present application object matches the expected schema state for that exact migration prefix; unexpected objects fail closed.
7. No legacy table names or other unrecognized application objects are present.

SQLite internal objects (for example, SQLite-managed catalog entries) are not application tables. The exact catalog allowlist and schema-fingerprint algorithm remain prerequisites to the final manifest and must be specified by the schema owner; they must not be guessed by the initializer.

An existing zero-table SQLite file with no verifiable initialization provenance is not automatically treated as a new installation. It is classified as an orphaned/ambiguous initialization artifact and refused for automatic reuse. This avoids mistaking an arbitrary existing file for a Host-created fresh database.

### 3.3 TaskRevision source provenance

- The fresh-only schema must not admit `legacy_migration` as a TaskRevision source.
- The final allowed source values must be derived from approved non-legacy ingress adapters, not inferred from the old migration plan.
- `extension_request` is the known active request-ingress source in the current design.
- Whether `host_import` remains a supported non-legacy source is unresolved and requires an explicit contract decision. It must not be retained merely to preserve an obsolete import path.
- Until that source enumeration is closed, the exact TaskRevision `source_type` CHECK is not ready for schema freeze.

## 4. Fresh-only migration manifest

### 4.1 Manifest requirements

The migration registry must describe one fresh-only lineage. Each entry must have the fields already required by M2.10.7 §6.1, including:

- positive, ordered version;
- immutable migration name;
- immutable file checksum;
- migration kind;
- source schema identity;
- target schema identity;
- deterministic migration-specific validation.

The existing `schema_migrations` ledger remains the authoritative applied-migration record. The ledger and `PRAGMA user_version` must be updated in the same migration transaction, consistent with M2.9.2 and M2.10.7.

The precise field set and STRICT DDL remain governed by M2.9.2 §4.2. This candidate does not add columns or tables to the ledger.

### 4.2 Fresh-only lineage rules

- The fresh-only manifest must not contain a legacy rename, legacy import, legacy snapshot, deferred legacy import, or legacy reconciliation migration.
- The active registry must not select migration modules based on discovery of legacy table names.
- No migration may create `legacy_tasks`, `legacy_task_conflicts`, or `legacy_task_results`.
- No migration may write TaskRevision rows with `source_type='legacy_migration'`.
- No migration may fabricate `task.received` events or TaskState projections for historical rows.
- Migration scripts already applied to a released/accepted database remain immutable. If the old v1/v2 files have not been released or applied to any supported installation, the design owner may replace the pre-release plan with a new fresh-only manifest. If they have been applied, a new forward-only versioning decision is required; this candidate does not authorize rewriting applied migration files.

### 4.3 Migration version numbering

The exact fresh-only migration version sequence is deliberately not assigned here. The existing v1/v2 sequence is coupled to legacy import semantics and cannot simply be assumed to be the correct fresh-only baseline.

Before schema freeze, the schema owner must publish:
- the exact ordered migration manifest;
- the baseline version and target `user_version`;
- each migration's source/target schema identity;
- the exact expected schema fingerprint after each migration;
- the checksum of every immutable migration artifact.

A version number must not be reused if it has already been applied in any supported release.

## 5. Initialization state machine

The following are logical Host initialization states. They are not proposed database columns or new persisted state values.

| State | Meaning | Business service availability |
|---|---|---|
| `UNINITIALIZED` | Database path is absent; no initialization attempt has begun | Closed |
| `CREATE_EXCLUSIVE` | Host has entered explicit create-new initialization and obtained exclusive ownership of the new database path | Closed |
| `PREFLIGHT_FRESH` | SQLite preflight and fresh-only eligibility checks succeeded | Closed |
| `MIGRATING(k)` | Migration prefix through version k is being applied/verified | Closed |
| `VERIFYING` | Full ledger, user_version, schema fingerprint, FK and integrity checks are running | Closed |
| `READY` | All required initialization and verification checks passed | Open, subject to ordinary policy gates |
| `REFUSED` | Input database is not an eligible fresh-only database or contains unsupported schema/history | Closed |
| `RECOVERY_REQUIRED` | Outcome is ambiguous or a partial/unrecognized state cannot be safely classified | Closed |
| `FAILED` | A deterministic initialization or migration failure occurred | Closed |

### 5.1 Allowed transitions

- `UNINITIALIZED → CREATE_EXCLUSIVE`: only explicit Host startup initialization may create the database.
- `CREATE_EXCLUSIVE → PREFLIGHT_FRESH`: database creation and SQLite open/configuration succeed, and exclusive initialization ownership is retained.
- `PREFLIGHT_FRESH → MIGRATING(0)`: eligibility checks prove an empty fresh database.
- `MIGRATING(k) → MIGRATING(k+1)`: migration k+1 passes preflight, executes in its own `BEGIN IMMEDIATE` transaction, validates its result, and atomically commits DDL, ledger row, and `user_version`.
- `MIGRATING(final) → VERIFYING`: all manifest entries are applied and individually verified.
- `VERIFYING → READY`: all final checks pass.
- Any state may transition to `REFUSED`, `RECOVERY_REQUIRED`, or `FAILED` as appropriate; none of these states may expose business services.

### 5.2 Restart and crash behavior

The migration runner must not infer success from process exit, file existence, or a partially created schema.

On restart:

1. Reopen the database using the controlled startup path, not an ordinary request path.
2. Run read-only SQLite/header/integrity preflight.
3. Read `schema_migrations` and `PRAGMA user_version`.
4. Verify that ledger versions form a contiguous prefix of the active fresh-only manifest.
5. Verify every applied checksum against the immutable manifest.
6. Verify that each applied prefix's schema objects match the expected migration result.
7. If and only if all checks prove a valid fresh-only prefix, resume at the next unapplied migration.
8. If the ledger, version, checksum, schema fingerprint, or provenance is ambiguous, stop in `RECOVERY_REQUIRED` or `REFUSED`; do not guess, skip, repair, downgrade, or import.

A migration transaction that fails before COMMIT must leave no ledger row or partial DDL for that migration. A commit outcome that cannot be determined must be resolved by reopening and checking the authoritative ledger plus exact schema state. It must not be blindly replayed.

If the process crashes after creating the database file but before the first durable migration ledger entry, and no durable evidence can distinguish a Host-created empty file from an arbitrary pre-existing empty file, automatic restart is refused. The file is preserved for diagnosis; the initializer does not delete or overwrite it. A separately specified recovery procedure may classify it, but no such procedure is adopted here.

### 5.3 Concurrent initialization

- Exactly one initializer may own the fresh database creation/initialization path.
- The existing exclusive create/maintenance-lock and SQLite writer-reservation mechanisms must be used as defined by WP02.
- A competing initializer must not independently create schema or race migration statements.
- A competing process may wait or return the existing stable busy/refused result defined by the authoritative error taxonomy.
- After obtaining the migration lock, the winner must re-read ledger, user_version, and schema state; it must not rely on an earlier preflight snapshot.
- No new error code is introduced by this candidate.

## 6. Host startup and write gate

Host Bootstrap remains the only production dependency assembly entry point.

Proposed startup order:

1. Load static configuration and migration manifest without opening the database.
2. Determine whether the database path is absent or already exists.
3. For an absent path, invoke the explicit create-new initialization path.
4. For an existing path, open read-only for preflight; do not create, truncate, or migrate during this step.
5. Validate SQLite header, integrity, ledger, user_version, manifest lineage, checksums, and schema fingerprint.
6. If the database is a verified fresh-only migration prefix, enter the controlled migration phase.
7. Apply only the approved fresh-only migrations.
8. Run final schema, foreign-key, integrity, metadata, and required invariant checks.
9. Construct/activate business repositories, application services, and Native Messaging request handlers only after state `READY`.
10. If any step fails, keep business write services closed and return the existing stable initialization error response.

The following paths must never initialize or migrate the database:
- module import;
- ordinary health check;
- task query;
- result query;
- read-only repository operation;
- extension-originated request;
- background timer or implicit periodic maintenance.

The gate must cover all business writes, not only task intake. A failed or incomplete initialization must not allow audit-event append, projection mutation, authorization, token issuance/consumption, attempt creation, result/evidence ingestion, or recovery mutation.

## 7. Final verification required before READY

The final verification stage must include, at minimum:

1. SQLite `quick_check` success.
2. `foreign_key_check` returns no violations.
3. `schema_migrations` contains exactly the contiguous fresh-only manifest prefix through the expected final version.
4. Every ledger checksum matches the exact immutable migration artifact.
5. `PRAGMA user_version` equals the final ledger version.
6. Exact schema fingerprint matches the approved final manifest.
7. No unrecognized application tables, indexes, views, triggers, or other schema objects exist.
8. No legacy table names or legacy import state exists.
9. Required immutable-table triggers and CHECK/FK constraints match the frozen DDL manifest.
10. Required installation metadata and EventStore genesis/profile invariants match their adopted contracts.
11. The database is still in the expected fresh state: no business task, revision, authorization, token, attempt, result, evidence, or audit facts have been created by initialization unless a separately approved bootstrap contract explicitly requires them.

The precise schema fingerprint input and serialization must be specified in the controlling schema design. It must be deterministic and independently testable; this candidate does not assume that a raw `sqlite_schema` query without a canonical ordering/normalization contract is sufficient.

## 8. Supersession map required in controlling documents

Before implementation, the following documents must be amended or explicitly superseded:

| Document | Required fresh-only amendment |
|---|---|
| M2.9.2 §6 and §6.4–§6.5 | Replace dual fresh/legacy path with the approved fresh-only manifest and initialization rules; remove active legacy rename/import steps |
| M2.9.2 TaskRevision DDL | Remove `legacy_migration` from active source CHECK; close the complete non-legacy source allowlist, including the unresolved `host_import` disposition |
| M2.10.7 §6–§7 | Replace v1/v2 dual-path migration plan and legacy migration module inventory with the fresh-only registry and restart rules |
| M2.9.3 §10 | Bind Bootstrap service activation to the `READY` gate; preserve prohibition on import-time and request-time migration |
| WP01 closure queue / C05 items | Close the legacy-data migration conflict as out of scope for fresh-only v1; retain unresolved digest/schema issues independently |
| Migration registry / manifest / tests | Ensure no active registry entry, test fixture, or acceptance path invokes legacy rename/import behavior |

Historical design documents may retain the old path as historical context, but must carry a clear superseded/not-active-for-fresh-only-v1 marker and must not be referenced as current implementation instructions.

## 9. Acceptance matrix (design target)

| Scenario | Expected result |
|---|---|
| Database path absent; explicit startup initialization | Create new DB, apply fresh-only manifest, verify, then READY |
| Existing DB with exact valid fresh-only applied prefix | Verify prefix, resume remaining approved migrations, then READY |
| Existing DB with legacy TaskStore tables | REFUSED; no rename, import, or writes |
| Existing DB with unknown application table/object | REFUSED |
| Existing DB with non-empty business data not created by the fresh-only manifest | REFUSED |
| Ledger gap, duplicate version, checksum mismatch, or user_version mismatch | RECOVERY_REQUIRED / REFUSED; no business writes |
| Schema fingerprint mismatch | RECOVERY_REQUIRED; no automatic repair |
| Migration statement failure before commit | Current migration fully rolled back; earlier verified prefix preserved; no READY |
| Crash after committed migration | Restart verifies committed prefix and continues |
| Crash with ambiguous commit outcome | Reopen and reconcile; never blind replay |
| Crash after file creation but before verifiable first ledger commit | RECOVERY_REQUIRED; preserve file; no automatic delete/recreate |
| Two initializers race | One owns initialization; the other cannot apply competing DDL |
| Health check/query against absent DB | No DB creation and no migration |
| Any initialization failure | All business write services remain closed |

## 10. Open decisions required before schema freeze

1. **Fresh-only migration baseline:** exact version sequence, migration file names, checksums, source/target schema identities, and per-version fingerprints.
2. **TaskRevision source allowlist:** confirm whether `host_import` is a valid non-legacy ingress source; `legacy_migration` is excluded from the fresh-only target.
3. **Database-file provenance after pre-ledger crash:** decide whether to add a separately specified durable initialization marker or retain the conservative manual-recovery refusal described here. No new metadata field is assumed.
4. **Schema fingerprint contract:** exact object inventory, deterministic serialization, and comparison rules.
5. **Stable error mapping:** map REFUSED/RECOVERY_REQUIRED/FAILED to existing authoritative error taxonomy without inventing ReasonCodes.
6. **Migration immutability boundary:** establish whether the current v1/v2 migration artifacts have ever been applied to any supported installation; choose a new lineage or forward-only amendment accordingly.
7. **Final empty-install invariant:** confirm which metadata/genesis/profile rows are created by schema initialization and which must remain absent until the first legitimate business transaction.

These are technical closure items, not a request for multi-person approval. They require one explicit project-owner/technical-contract disposition before the affected DDL and registry are frozen.

## 11. Non-goals and safety

This candidate does not:
- import, migrate, snapshot, reconcile, or preserve historical TaskStore rows as part of the new v1 installation;
- create a legacy compatibility layer;
- rewrite already-applied migration artifacts;
- modify user databases or local files;
- change PR01-D JCS/SHA-256 semantics or adopt a TaskRevision digest envelope;
- resolve the outstanding F02/F05 TaskRevision byte-identity contracts;
- authorize runtime implementation, schema mutation, CI acceptance, or production use.

Global safety remains:
- `execution_enabled=false`;
- every Executor remains disabled;
- Production Credential Issuer remains disabled;
- no production token is issued or consumed;
- no execution attempt or real process is created.

## 12. Candidate conclusion

The fresh-only target can retain the sound parts of the existing migration architecture—immutable manifest checksums, a contiguous ledger, atomic per-migration application, ledger/`user_version` agreement, preflight, schema verification, and fail-closed startup gating—without carrying forward the legacy import workflow.

The current M2.9.2 and M2.10.7 documents are not yet aligned with this target. The next design action is to close the seven decisions in §10 and then publish a single controlling fresh-only migration manifest. Until that happens, schema freeze and implementation remain blocked.
