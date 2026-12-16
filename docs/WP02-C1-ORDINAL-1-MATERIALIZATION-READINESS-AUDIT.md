# WP02 Ordinal-1 Materialization Readiness Audit

> **Superseded for design decisions:** the normative decisions and exact ordinal-1 DDL/trigger catalogue are now frozen in [WP02-C1-DATABASE-BASELINE-AND-ORDINAL-1-CLOSURE-DECISION.md](WP02-C1-DATABASE-BASELINE-AND-ORDINAL-1-CLOSURE-DECISION.md). This audit remains as a historical record of the blockers found before that closure. Its former recommendation to reopen schema decisions is no longer active. Artifact checksums, fixture-derived fingerprints and exact SQLite 3.37.0 evidence remain verification tasks, not open architecture choices.

- Date: 2026-12-16
- Branch: `impl/wp02-c1-migration-materialization`
- Scope: determine whether the frozen C1 ordinal-1 physical design contains enough normative inputs to emit immutable SQL, Manifest and checksums.
- Result: **BLOCKED — DO NOT EMIT AN ORDINAL-1 SQL ARTIFACT YET**
- Safety: `execution_enabled=false`; no user database is opened or modified; all Executors and Production Credential Issuer remain disabled.

## 1. Verified normative decisions

The following are sufficiently closed to implement without reopening design:

1. C1 is a separate lineage; original v1–v6 artifacts and `schema_migrations` remain immutable.
2. Stable ordinal-1 artifact ID: `c1_0001_lineage_bootstrap_v1`.
3. Ordinal sequence is 1 metadata/bootstrap, 2 core schema, 3 LA-01.
4. Ordinal 1 creates exactly five STRICT tables:
   - `c1_lineage_state`
   - `c1_migration_ledger`
   - `c1_source_inventory`
   - `c1_source_disposition`
   - `c1_source_disposition_history`
5. Ordinal 1 performs no legacy import and creates no active business graph.
6. The transaction boundary is one explicit `BEGIN IMMEDIATE`; no `executescript()`; all DDL, inventory, lineage/disposition rows, ledger and `user_version=1` are atomic.
7. Manifest canonicalization is RFC 8785 JCS UTF-8 without BOM; manifest digest domain is `CLEA-MIGRATION-LINEAGE-MANIFEST\0v1\0`.
8. Source inventory uses a separate JCS envelope and domain `CLEA-LEGACY-SOURCE-INVENTORY\0v1\0`; SQLite storage classes must be preserved exactly.
9. Unknown, mixed, partial, contradictory or unverified baselines remain blocked. `LEGACY_IMPORT_DEFERRED` remains maintenance-only.
10. No existing database is authorized for bootstrap by this design package.

## 2. Blocking gaps in the actual artifact inputs

### B1. No concrete accepted baseline catalogue

The physical design requires the source-controlled Manifest to enumerate exact baseline IDs, full predicates and fingerprints. The available C1 design states the population classes (fresh/empty, legacy-only, v1-only, and blocked v2/v5/v6/unknown), but the repository does not provide concrete baseline entries with exact schema object inventory, original ledger rows/checksums, `user_version`, database encoding and fixture-derived fingerprints.

A label such as `fresh-empty` or `v1-only` is not an accepted baseline fingerprint. No baseline digest can be truthfully generated without a concrete fixture and exact runtime evidence.

### B2. Source inventory cannot be pre-populated from the design alone

`c1_source_inventory` requires one row per recognized source object, including schema SQL hash, row count and typed-content digest. The design does not contain a concrete admitted source-object set and corresponding observed values for each accepted baseline. The empty-source case can produce zero inventory rows only after an exact fresh-database fixture is created and inspected with the required SQLite runtime.

### B3. Trigger inventory is not executable SQL

The design names six exact append-only triggers, then describes additional lineage-state immutable-field guards, monotonic-status guard and source-disposition guard by behavior. It does not supply the exact complete trigger-name set, SQL bodies, trigger ordering or exact allowed future transition binding. The postflight requires an exact trigger inventory. Inventing trigger names/bodies now would create a new schema decision inside artifact materialization.

### B4. Manifest identity fields are not instantiated

The design fixes artifact ID but does not provide concrete `lineage_id`, lineage contract version, manifest format version, bootstrap contract version, source-disposition contract version, accepted baseline IDs, runtime compatibility declaration or exact manifest key schema. These are required immutable bytes, not safe placeholders.

### B5. Ordinal-1 pre/post fingerprints are not available

The pre-fingerprint depends on a real admitted baseline fixture. The post-fingerprint depends on executing the exact SQL artifact under the exact SQLite runtime and independently inventorying the resulting schema and data. No canonical ordinal-1 fixture, concrete source inventory, SQL artifact, or independently reproduced output exists. Synthetic vectors are not canonical fixture evidence.

### B6. Exact runtime evidence is absent

The development host previously reported SQLite 3.45.3. The required acceptance target is exact SQLite 3.37.0. No exact 3.37.0 fixture-generation and acceptance run is currently available on this branch. A passing newer SQLite run cannot be represented as exact 3.37.0 evidence.

## 3. Why emitting guessed SQL would be unsafe

The ordinal-1 artifact checksum is a permanent manifest authority. The ledger stores its exact checksum, and the semantic fingerprint includes schema, triggers, inventory, lineage metadata and ledger identity. Changing guessed trigger SQL, baseline identity or manifest fields after application would require a new artifact/ordinal; it cannot be repaired by editing the applied artifact.

Likewise, a made-up pre/post fingerprint or empty source inventory would falsely classify an unobserved database. The correct result for any unmatched baseline is BLOCKED, not an inferred fresh database.

## 4. Required closure actions — execution order

1. Freeze the exact five-table DDL and a complete named trigger catalogue with full SQL bodies. Keep all trigger semantics inside the already selected monotonic/append-only rules.
2. Freeze the Manifest JSON schema and exact lineage/contract identifiers. Use a stable lineage ID, not a per-database generated value.
3. Define the one supported fresh-empty baseline precisely: database encoding, zero user schema objects, no original migration ledger, `user_version=0`, and exact admission predicates. Do not imply that this admits any existing user database.
4. Create a disposable fresh-empty SQLite 3.37.0 fixture and capture its raw checksum and independently derived pre-fingerprint.
5. Materialize the ordinal-1 SQL with fixed positional bound values for runtime data; compute its raw SHA-256; then compute canonical Manifest bytes/digest without self-reference.
6. Execute only against disposable fixture copies using exact SQLite 3.37.0; compute in-transaction and fresh-connection post-fingerprints independently.
7. Reproduce source inventory, schema inventory, trigger inventory, ledger and fingerprint outputs with an independent oracle.
8. Add crash/fault-injection tests for every statement/commit boundary. No production DB or real installation is in scope.

## 5. Explicit non-claims

This audit did not generate or execute SQL, create a database/fixture, compute an artifact checksum, compute a baseline fingerprint, run a migration, test backup/restore, or perform exact SQLite 3.37.0 acceptance. No existing installation or database is admitted. The current status remains BLOCKED until B1–B6 are resolved with concrete artifacts and reproducible evidence.
