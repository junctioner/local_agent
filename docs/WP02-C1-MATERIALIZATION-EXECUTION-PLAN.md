# WP02 C1 Materialization — Implementation Execution Plan

- Date: 2026-12-16
- Branch: `impl/wp02-c1-migration-materialization`
- Base: `main` at `9252f00cb5d9bb77ea95d0299702a1388c52e205`
- Status: **IMPLEMENTATION BRANCH PREPARED; ARTIFACT MATERIALIZATION NOT YET STARTED**
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- Runtime target: Python 3.12; exact SQLite 3.37.0 acceptance required; native Windows; no Docker/WSL2.

## 1. Verified starting point

1. WP01 PR01-A identifiers/value objects/clock/ID generator, PR01-B enums/states/reason codes, PR01-D RFC 8785 canonicalization/digest, and PR01-C Strict JSON/DTO/TaskRequestFactory implementations and focused tests already exist on `main`.
2. Main commit `9252f00cb5d9bb77ea95d0299702a1388c52e205` has a completed successful CLEA CI run on Ubuntu and Windows Server 2022. Both jobs passed Python compilation, JavaScript tests, Native Host Python tests, extension build, and package verification.
3. This historical CI run is baseline evidence only. Every WP02 change must trigger and pass its own CI.
4. The legacy WP02 design `M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md` describes the original v1-v6 migration path. It is not the executable migration plan for the adopted C1 new lineage. C1 uses its own lineage ledger and ordinals 1, 2 and 3; do not implement the old v1-v6 migration runner as the C1 path.

## 2. Frozen C1 implementation sequence

1. **Ordinal 1 — `c1_0001_lineage_bootstrap_v1`**: metadata-only lineage bootstrap, complete immutable source inventory, source disposition, initial C1 ledger and `user_version=1`.
2. **Ordinal 2 — `c1_0002_core_schema_baseline_v1`**: exact 79-statement artifact S001–S079, 21 STRICT tables, 13 explicit indexes, 34 triggers, nine metadata seed statements, ordinal-2 ledger statement, and `user_version=2`.
3. **Ordinal 3 — `c1_0003_process_creation_observation_v1`**: LA-01 physical schema and audit transaction sequence binding. This is blocked until ordinal 2 is committed and accepted.
4. Implement the C1 MigrationRunner, exact artifact/manifest admission, explicit per-statement execution, single-transaction behavior, postflight, uncertain-COMMIT classification, and read-only reconciliation.
5. Materialize immutable pre/post fixtures and the independent Semantic Fingerprint v1 oracle; run exact SQLite 3.37.0 acceptance on isolated databases only.

## 3. Immediate work order

1. Materialize and validate ordinal-1 source/baseline inventory contract and immutable artifact bytes.
2. Produce the ordinal-1 manifest entry and raw-byte checksum without self-reference or placeholder values.
3. Build ordinal-1 pre/post fixtures and independently reproduce the exact fingerprints.
4. Only after ordinal 1 is reproducibly accepted, materialize ordinal-2 S001–S079 in the frozen order.
5. Produce ordinal-2 manifest/checksum, fixture pair and independent oracle outputs.
6. Implement and test runtime admission/execution only after the immutable artifacts and expected outputs are fixed.

## 4. Non-negotiable implementation rules

- No old-table compatibility or automatic legacy import. Recognized legacy data is preserved and follows the adopted deferred-import disposition; unknown, mixed, partial or contradictory source state blocks migration.
- Do not create active business rows during ordinal 1 or ordinal 2. Ordinal 2 creates the schema empty.
- Do not use `executescript()`, implicit transaction wrappers, dynamic SQL from database content, `CREATE TABLE IF NOT EXISTS` to hide schema drift, or runtime schema guessing.
- Execute each frozen statement individually in its declared order inside exactly one explicit `BEGIN IMMEDIATE` transaction per ordinal.
- Do not mutate an already materialized/applied artifact. Corrections require a new artifact identity/ordinal and synchronized manifest.
- A COMMIT exception or lost acknowledgement is not proof of rollback. Classify by read-only reconciliation; never automatically replay an uncertain migration.
- Exact schema/source inventory, JCS bytes, SHA-256 framing, ledger, `user_version`, STRICT/FK/trigger checks, `quick_check`, backup/restore and raw fixture immutability are acceptance requirements.
- No migration is run against a user database. Tests use disposable fixtures and isolated temporary database paths.
- No token issuance, real attempt creation, Executor activation, process creation, or production credential path is enabled.

## 5. Current blockers and honest status

- Ordinal-1 exact SQL bytes, complete accepted baseline/source inventory manifest, artifact checksum and fixture-derived fingerprints are not yet materialized.
- Ordinal-2 exact SQL bytes are not present; S001–S079 is a frozen statement catalogue, not an executable SQL file.
- No canonical C1 fixture pair, independent oracle run, or exact SQLite 3.37.0 migration acceptance is claimed.
- This plan records sequencing and guardrails only. It does not claim that SQL, manifests, fixtures, databases, runtime code or migration tests have been generated or executed.
