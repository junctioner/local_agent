# WP01 PR01 — F08/F20 Path C1 Lineage and Old-Runner Fence Decision

- Date: 2026-12-16
- Status: **F08/F20 PROJECT DESIGN DECISION CLOSED; DEPLOYMENT/IMPLEMENTATION EVIDENCE OPEN**
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: legacy source disposition, migration lineage, bootstrap, Windows Host upgrade fence, rollback and population admission.
- Runtime/DDL/migration/installer/database/test execution: NOT PERFORMED.

## 1. Decision summary

Adopt **Path C1 snapshot-only deferral** and a **separate C1 migration lineage**. Preserve the original v1–v6 migration definitions, identities and checksums as the original lineage; never edit, skip, synthesize or semantically relabel an applied artifact. The C1 lineage is a distinct immutable sequence with its own manifest, baseline predicates and per-lineage application ledger.

The project makes the following decisions now; they do not depend on obtaining an external technical-owner signature under the single-developer workflow:

1. Legacy rows whose TaskRevision provenance cannot be proven remain immutable, non-authoritative snapshots. They are not promoted to active tasks, TaskRevisions, conflicts, events or projections.
2. A legacy-present C1 database is `LEGACY_IMPORT_DEFERRED`; it is maintenance-only and exposes no business services, business writes, ordinary business UoWs, TaskRevision exact reads or predicate verification. Fresh writes are also blocked.
3. A verified fresh database with no legacy source is `NO_LEGACY_SOURCE`, not a successful legacy import.
4. A later import is a separately versioned, all-or-nothing forward operation under a separately defined exact provenance contract. It is not a retry or rewrite of old v2.
5. External release/deployment history and deployed database populations are **unknown** unless proven per installation. Repository-visible absence is not proof of non-publication.
6. Every unclassified, mixed, partial, contradictory or unverified existing database is `MIGRATION_BLOCKED`; recovery uncertainty is `RECOVERY_BLOCKED`. No automatic upgrade, downgrade, repair, reclassification or fresh-database fallback.
7. The Windows installer/Host release boundary in WP11 is the supported compatibility-fence architecture. It must be implemented and acceptance-tested before any C1 bootstrap can be enabled. A new lineage ledger alone is never a fence.

This is a design closure, not an assertion that the fence exists or has been tested. **No existing installation is admitted merely because this document exists.**

## 2. Source disposition and active graph

The F18/F19 source-disposition model is adopted without weakening M2.9.2 active schema constraints.

| Source condition | Durable disposition | Host admission |
|---|---|---|
| Complete verified inventory proves no recognized legacy source | `NO_LEGACY_SOURCE` | `NORMAL_ACTIVE` only after all schema, lineage, integrity and recovery checks |
| Recognized legacy source exists but authoritative TaskRevision provenance is unavailable | `LEGACY_IMPORT_DEFERRED` | `MAINTENANCE_DEFERRED`; no business services/UoWs |
| Every source row is imported under one separately approved exact contract and fully reconciled | `LEGACY_IMPORT_COMPLETED` | `NORMAL_ACTIVE` only after full postflight |
| Inventory missing/incomplete, state contradictory, baseline unknown, ledger mismatch or recovery uncertain | No guessed disposition; blocked admission | `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED` |

Deferred source rows MUST NOT create active `tasks`, `task_revisions`, `task_conflicts`, `task.received` events or task-state projections. Legacy conflicts/results remain snapshots; legacy results remain unverified and `execution_verified=false`. The active task/revision composite FK, NOT NULL fields, append-only semantics and digest uniqueness remain unchanged.

Source disposition, migration lineage/progress, and Host admission are independent dimensions. `PRAGMA user_version` is not a source-disposition flag or lineage identifier.

## 3. Original lineage and C1 lineage

### 3.1 Original lineage

- Preserve the exact original v1–v6 migration artifact bytes, names, ordinals and checksums.
- Existing `schema_migrations` rows are immutable historical evidence.
- Never insert a synthetic v2 row, edit an applied migration, rewrite a checksum, or pretend an unapplied artifact ran.
- A database whose original v2/v5/v6 effects exist is not reclassified as C1-deferred. It requires row-level reconciliation under the exact original artifact identities; unresolved provenance or graph inconsistency blocks admission.

### 3.2 C1 lineage

Create a new, independently versioned lineage manifest and contiguous per-lineage application ledger. The C1 lineage is used for:
- clean new databases, which establish `NO_LEGACY_SOURCE`;
- supported pre-import legacy databases, which preserve source snapshots and establish `LEGACY_IMPORT_DEFERRED`;
- explicitly recognized prior physical baselines only when their exact fingerprints and migration evidence match one manifest entry.

The C1 lineage never runs the original v2 legacy import behavior. It has its own migration artifacts and postconditions. The first C1 migration establishes the selected baseline, source inventory and source disposition atomically, to the extent guaranteed by SQLite transaction semantics.

The lineage manifest is immutable and contains:
- `lineage_id`, `lineage_contract_version`, `manifest_format_version`;
- ordered artifact entries (ordinal, stable ID, exact SHA-256, required predecessor);
- exact accepted baseline IDs and their schema fingerprint algorithm/version;
- compatibility-bootstrap ID and pre/postconditions;
- supported SQLite/Python/Host release compatibility range;
- source-disposition contract version;
- explicit predecessor lineage and permitted transition, when applicable.

No default lineage selection is permitted. Each database has exactly one active lineage or remains blocked.

## 4. Canonical manifest and digest framing

To close the previously open manifest serialization decision, adopt RFC 8785 JCS over UTF-8:

- Manifest object is serialized as RFC 8785 JCS, UTF-8, no BOM.
- The digest is SHA-256 over the exact domain-separated byte sequence:
  `b"CLEA-MIGRATION-LINEAGE-MANIFEST\x00v1\x00" || canonical_manifest_utf8`.
- The manifest's `manifest_digest_sha256` field is excluded from the bytes being hashed (the digest is stored alongside the canonical manifest, not recursively inside it).
- Hex representation is exactly 64 lowercase ASCII hexadecimal characters.
- No Unicode normalization, whitespace normalization, key sorting outside JCS, reserialization of source payloads, or alternative digest alias is allowed.

The same JCS implementation/version is used for the versioned source-inventory and baseline-descriptor envelopes, but each has a distinct domain separator:
- `CLEA-LEGACY-SOURCE-INVENTORY\x00v1\x00`;
- `CLEA-SQLITE-SCHEMA-BASELINE\x00v1\x00`.

The source inventory must preserve SQLite value storage classes and exact values. Its typed row encoding distinguishes NULL, INTEGER, REAL, TEXT and BLOB; TEXT is strict UTF-8 bytes, BLOB is raw bytes, INTEGER is exact signed decimal, and REAL is the exact IEEE-754 binary64 bit pattern. Table/schema identifiers and rows are ordered by explicit binary/canonical key order. If a value cannot be represented and verified under this format, inventory fails and admission is blocked. The inventory is not permitted to parse/re-serialize application JSON or infer historical provenance.

## 5. Physical baseline fingerprint contract

A baseline fingerprint is a digest of a versioned canonical descriptor containing:
- exact SQLite `sqlite_schema` object inventory (type, name, tbl_name and exact stored SQL text bytes);
- `table_xinfo`, `index_list`, `index_xinfo`, `foreign_key_list` and trigger inventory for each relevant table;
- exact migration-ledger names/ordinals/checksums and `PRAGMA user_version`;
- relevant source/target table presence, storage classes, row counts and source-inventory digest;
- database encoding and supported SQLite runtime compatibility facts.

Object and column ordering is explicitly deterministic. The canonical descriptor is JCS UTF-8 and uses the domain separator in §4. Baseline IDs are immutable aliases to exact fingerprints plus their complete predicate sets; a label such as `v1-only` is never sufficient by itself.

Concrete fingerprint values are generated and frozen only when the corresponding migration artifacts and fixture databases exist. Until then, a named baseline is a design predicate, not an accepted runtime fingerprint. An unmaterialized or unmatched baseline is BLOCKED.

## 6. Per-database lineage and ledger authority

The final physical schema must preserve the original migration ledger as historical evidence and add a separate lineage-scoped state and application ledger through a C1 migration/bootstrap. Logical authority is:

1. Immutable source-controlled lineage manifest determines allowed artifacts and checksums.
2. Per-database lineage state binds exactly one active lineage, manifest digest and verified baseline.
3. Per-lineage application ledger proves which exact artifacts committed in that lineage.
4. Original `schema_migrations` remains historical evidence for the original lineage; it is never rewritten to imitate the C1 sequence.
5. `PRAGMA user_version` mirrors the maximum committed ordinal in the active lineage only. It does not identify the lineage; the manifest-bound lineage state does.
6. Source disposition is persisted independently and must reconcile with the exact source inventory.
7. Host admission is derived only after all of the above and recovery checks pass; it is not trusted from an in-memory or cached flag.

A database with multiple active lineage states, conflicting manifests, a ledger gap, an unknown artifact, an unmatched fingerprint or a `user_version` mismatch is blocked. Ledger success records commit atomically with migration effects wherever SQLite supports it. Any ambiguous partial/non-transactional outcome becomes `RECOVERY_BLOCKED`; no synthetic success row is written.

## 7. Windows old-runner compatibility fence

The supported deployment architecture is WP11's per-user immutable release directories and the single HKCU Native Messaging Registry pointer. The fence contract is:

### 7.1 Upgrade precondition

Before changing the active Host release or starting a schema-changing Host:
1. Validate the current Registry value resolves to a known signed/hashed release manifest.
2. Require Firefox to be closed so no new Native Messaging Host can be launched during the transition.
3. Verify that every process whose executable path belongs to any installed CLEA Host release has exited. The check is by exact normalized executable path and release identity, not by process name alone. If the process inventory is incomplete, inaccessible or any old Host remains, abort the upgrade; do not forcibly kill an active process.
4. Drain and close all Host UoWs and SQLite connections. A migration never runs concurrently with an old or new business Host.
5. Verify the pre-upgrade Online Backup and its digest/integrity checks.
6. Install the new immutable release directory and verify every file against the signed release manifest.
7. Atomically switch the single HKCU Native Messaging Registry value to the new release's manifest. The old release directory is not a registered Native Messaging entry point.
8. Only the new Host may perform full lineage/source preflight and, if separately enabled, the migration/bootstrap.

If any step cannot be proved, do not switch Registry and do not migrate. Keep the previous known-good release active only if its database compatibility remains valid; otherwise leave the installation non-serving.

### 7.2 Old release and rollback rules

- Old release directories may be retained for rollback evidence, but the active Registry pointer must never reference an old Host whose declared DB compatibility excludes the current lineage/schema.
- App rollback is allowed only when the target old release's compatibility manifest explicitly declares read/write compatibility with the current database lineage and schema.
- If the database has advanced to C1, rollback to an original-lineage/unaware Host is prohibited. Restore requires a separately verified pre-upgrade backup and an explicit recovery operation; no automatic DB downgrade.
- On crash/restart, the active Registry pointer is revalidated and the new Host starts in `STARTING`; full preflight is repeated. An incomplete/ambiguous bootstrap remains blocked.
- No old Host is permitted to be an alternate supported entry point. The supported Firefox Native Messaging launch path is the single active Registry manifest. Direct manual execution of retained old binaries is outside the supported installation contract and is not a security boundary against a local user with control of their account/data directory.

### 7.3 Scope and proof limitation

The installer/Registry/process-quiescence fence is an operational compatibility boundary, not protection against a malicious local user who can deliberately execute arbitrary retained binaries or alter their own files. If the product threat model requires protection against such same-user manual execution, the current per-user Host architecture cannot prove that property; a separately privileged broker/service and data ACL boundary would be required and is not introduced by this decision.

The fence is **not implemented or demonstrated**. WP11 and WP02 acceptance must prove process quiescence, registry switch atomicity, old-version launch exclusion through the supported entry point, crash/restart behavior and rollback compatibility before C1 bootstrap is enabled.

## 8. Bootstrap and transaction boundaries

A C1 bootstrap is a separately versioned operation, not a skipped migration ordinal.

Preconditions:
- known database identity and complete source inventory;
- exact match to one manifest-declared physical baseline;
- no active Host/UoW/connection;
- old-runner fence evidence from §7;
- verified Online Backup;
- supported SQLite/runtime and UTF-8 database encoding;
- no contradictory active task/revision/conflict/event/projection graph.

Atomic outcome:
- establish C1 lineage state and baseline binding;
- establish immutable source inventory;
- establish `NO_LEGACY_SOURCE` or `LEGACY_IMPORT_DEFERRED`;
- establish the C1 initial migration ledger record;
- update active-lineage `user_version` mirror;
- verify all postconditions before commit.

If the selected SQLite transaction cannot cover every required state effect, the operation must use an explicit recovery journal/protocol specified before implementation; until then it is not implementation-ready. A crash may leave only the fully prior state or a verifiably recoverable blocked state, never a serving partial state.

## 9. Population decision matrix

| Population | Required treatment |
|---|---|
| Verified clean new database, no legacy source | Initialize C1 lineage; record `NO_LEGACY_SOURCE`; admit only after full postflight |
| Supported pre-migration legacy TaskStore, exact baseline and inventory verified | C1 bootstrap; preserve snapshots; record `LEGACY_IMPORT_DEFERRED`; maintenance-only |
| Exact v1-only original-lineage database, v2 pending | Do not run original v2. Bootstrap only if exact v1 artifact/checksum, physical fingerprint, source inventory, backup and §7 fence all pass; otherwise BLOCKED |
| v2 applied | Never reclassify as deferred. Verify original v2 effects and provenance; any unresolved TaskRevision provenance or graph mismatch is BLOCKED |
| v5/v6 applied | Never delete/relabel events/projections or reclassify as deferred. Verify exact original lineage and all active graph invariants; any unknown provenance is BLOCKED |
| Unknown external artifact/deployment history or database population | Treat as P7/unknown; no automatic migration, bootstrap, business admission or fallback |
| Missing/corrupt/partial ledger, unmatched fingerprint, conflicting lineage, invalid recovery | `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED`; non-serving |

The F12 repository observation (no visible release/current Actions artifact and no visible migration implementation in the inspected branch) is retained only as repository-surface evidence. It does not downgrade the unknown external/deployed population to pristine.

## 10. Backup, restore, retry and restart

- Backup includes original ledger, C1 lineage manifest identity/state, per-lineage ledger, source inventory, disposition and transition history, snapshots and active graph in one SQLite-consistent Online Backup image.
- Raw copying only the main database file is insufficient where WAL is active.
- Backup verification checks SQLite integrity, foreign keys, database encoding, migration checksums, lineage manifest, baseline fingerprint, source inventory and source disposition.
- Restore is quiesced and never exposes services until complete preflight passes.
- Restart always begins at `STARTING`; no prior in-memory admission state is reused.
- Migration retry is permitted only after the database is reclassified against the exact prior baseline or a separately defined recovery state. Never rerun blindly after an ambiguous commit.
- A failed C1 import leaves the source disposition deferred and no partial active graph. Later import completion is one atomic transition from deferred to completed under a new import contract.

## 11. M2.9.2 / WP02 / WP11 reconciliation

- M2.9.2 original v1–v6 semantics and checksums remain immutable historical lineage artifacts.
- C1 uses its own manifest and contiguous lineage ledger; it does not skip original v2 or invent an original ledger row.
- WP02 MigrationRunner must select one exact lineage manifest before any migration; it must refuse unknown lineage and never infer C1 from `user_version` alone.
- WP11 installer never executes SQL. It provides signed release identity, immutable version directories, backup gate and atomic Registry switch; Host startup owns migration only after the §7 fence and full preflight.
- WP11 App rollback does not imply DB rollback; incompatible old Host startup is denied.
- F05 UTF-8-only database encoding and byte-roundtrip rules apply to every C1 database.
- F01 exact ContractVersion registry and C-02 exact-read semantics remain unchanged.
- F08/F20 does not authorize production credentials, Executors or process execution.

## 12. Implementation acceptance evidence (not executed)

Before any existing database can be bootstrapped or admitted:
1. Exact original v1–v6 artifacts and checksums are materialized and frozen.
2. C1 manifest canonical bytes and domain-separated digest have golden vectors.
3. Source inventory tests cover every SQLite storage class and exact row ordering.
4. Baseline fingerprint tests cover schema SQL, columns, indexes, triggers, FKs, ledger, user_version, encoding and source inventory.
5. Fresh, legacy-pre-v1, v1-only, v2-, v5-, v6-, partial and contradictory fixtures each match exactly one expected disposition or remain blocked.
6. No C1 deferred fixture creates an active task/revision/conflict/event/projection graph.
7. Installer tests prove Firefox shutdown, old Host process quiescence, single Registry pointer switch, release signature/hash checks and no old supported launch path.
8. Crash injection before/after every installer, bootstrap and SQLite commit boundary yields prior valid state or blocked recovery; never a partially serving state.
9. App rollback is denied when old Host compatibility excludes the current lineage.
10. Backup/restore/restart/retry preserve both lineage histories, source inventory, snapshots and disposition.
11. Exact supported SQLite minimum and actual linked runtime versions are recorded; F05 adapter evidence is tested independently.
12. No tests are described as passing until executed against the implemented installer, runner, adapter and fixture matrix.

## 13. Closure status

| Area | Design status | Evidence/implementation status |
|---|---|---|
| Path C1 source disposition | CLOSED | Persistence/adapter tests pending |
| Active graph invariants and deferred admission | CLOSED | Host gate implementation/tests pending |
| Original vs C1 lineage separation | CLOSED | Manifest/runner/DDL not implemented |
| Manifest canonicalization and digest framing | CLOSED | Golden vectors pending |
| Baseline fingerprint contract | CLOSED | Concrete fingerprints require artifacts/fixtures |
| Ledger authority and user_version semantics | CLOSED | Physical DDL/runner tests pending |
| WP11 supported old-runner fence contract | CLOSED | Installer/process/Registry evidence pending |
| Bootstrap, crash recovery, rollback and restore | CLOSED | Implementation/fault-injection tests pending |
| External publication/deployment history | UNKNOWN by evidence | Existing unknown populations remain BLOCKED |
| Existing database admission | NOT AUTHORIZED | Requires per-database evidence and implementation acceptance |

**F08/F20 design decisions are closed for the project's current design scope. F08/F20 are not implementation-ready and no existing installation is approved for migration.** The unresolved external-history fact is handled conservatively by the P7 block rule; it is not filled with an assumption.

No DDL, migration artifact, runtime code, installer, Registry, ACL, process, database, backup, restore or test was changed or executed. No CI evidence is claimed.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 14. C1 ordinal-2 LA-01 migration binding — 2026-12-16

The detailed materialization contract is now authoritative in `docs/WP01-PR01-C05-C1-LA-01-MIGRATION-MATERIALIZATION-DESIGN.md`.

C1 ordinal 1 is the metadata-only lineage/bootstrap/source-disposition operation. Ordinal 2 is the separate C1 core application-schema baseline (`c1_0002_core_schema_baseline_v1`). LA-01 is C1 ordinal 3, stable artifact ID `c1_0003_process_creation_observation_v1`, and may run only after ordinals 1 and 2 are committed and source disposition is exactly `NO_LEGACY_SOURCE`. `LEGACY_IMPORT_DEFERRED` remains maintenance-only and cannot advance to either business-schema artifact. Unknown or contradictory populations remain blocked.

The ordinal-3 artifact adds the STRICT `process_creation_observations` table, singleton sequence state, nullable `audit_transactions.process_creation_observation_sequence` FK, and the exact append-only indexes/triggers specified by LA-01. The metadata-only ordinal-1 design is authoritative in `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`; ordinal 2 must first establish all LA-01 parent tables without importing legacy rows. The migration manifest binds raw artifact checksum, predecessor, pre/post baseline fingerprints, runtime compatibility and postflight predicate-set version. Checksums and concrete fingerprints remain UNMATERIALIZED until exact SQL bytes and fixtures exist.

The migration is one controlled `BEGIN IMMEDIATE` transaction covering DDL, singleton, integrity/postconditions, per-lineage ledger row and `user_version=2`; post-commit fresh-connection reconciliation is mandatory. No down-migration or automatic retry after uncertain commit. WP11 old-runner fence, verified Online Backup and exact C1 baseline preflight are mandatory before execution.

This closes design only. No SQL artifact, checksum, fingerprint, runner, migration or test has been materialized or executed.


## 15. C1 ordinal-1 physical design binding — 2026-12-16

The authoritative physical contract is `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`. Ordinal 1 creates the five STRICT C1 metadata/source tables, exact append-only and lineage-state guards, complete typed source inventory, initial source disposition/history, lineage state and ordinal-1 C1 ledger in one `BEGIN IMMEDIATE` transaction. It leaves source rows in place and creates no active Task/TaskRevision/event/projection graph. The original `schema_migrations` ledger remains immutable; C1 uses `c1_migration_ledger`; `PRAGMA user_version` mirrors the active C1 ordinal only.

The previous sequence that placed LA-01 at ordinal 2 is superseded. Correct sequence: ordinal 1 `c1_0001_lineage_bootstrap_v1`; ordinal 2 `c1_0002_core_schema_baseline_v1`; ordinal 3 `c1_0003_process_creation_observation_v1`. This corrects the dependency because metadata-only ordinal 1 does not create the parent application schema required by LA-01. Ordinal-2 core schema design/materialization is a separate prerequisite. Exact SQL bytes/checksums/fingerprints and all runtime evidence remain open; no migration is executed.



## 16. C1 ordinal-2 Core Schema Baseline binding — 2026-12-16

The authoritative core-schema design is `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`. Ordinal 2 `c1_0002_core_schema_baseline_v1` creates the exact 21-table STRICT active application schema and its indexes/triggers only when ordinal-1 disposition is exactly `NO_LEGACY_SOURCE`. It creates empty business tables and the EventStore genesis/profile metadata; it creates no task, revision, conflict, authorization, attempt, event, transaction, projection, result, evidence or recovery rows. It does not create `schema_migrations` or modify the original v1-v6 lineage.

`LEGACY_IMPORT_DEFERRED` remains on the metadata-only C1 ordinal-1 lineage. Ordinal 2 is not eligible; no legacy source table is renamed, copied, normalized or mutated. The Host remains maintenance-only. Unknown or mixed baselines remain blocked.

LA-01 is ordinal 3 and requires exact ordinal-1 and ordinal-2 committed predecessors, `user_version=2`, and `NO_LEGACY_SOURCE`. The C1 sequence is therefore: ordinal 1 metadata/bootstrap; ordinal 2 new core schema; ordinal 3 LA-01 observation schema. Exact SQL/checksums/fingerprints/runtime evidence remain open. No DDL or migration is executed.
