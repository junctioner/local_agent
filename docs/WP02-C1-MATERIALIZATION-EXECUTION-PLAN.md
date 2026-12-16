# WP02 C1 Materialization — Implementation Execution Plan

- Date: 2026-12-16
- Branch: `impl/wp02-c1-migration-materialization`
- Base: `main` at `9252f00cb5d9bb77ea95d0299702a1388c52e205`
- Status: **ORDINAL 1/2 ARTIFACTS MATERIALIZED; ORDINAL 2 FINGERPRINT ACCEPTANCE IMPLEMENTED; RUNNER/ORACLE/ORDINAL 3 OPEN**
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- Runtime target: Python 3.12; exact SQLite 3.37.0 acceptance required; native Windows; no Docker/WSL2.

## 1. Verified starting point

1. WP01 PR01-A identifiers/value objects/clock/ID generator, PR01-B enums/states/reason codes, PR01-D RFC 8785 canonicalization/digest, and PR01-C Strict JSON/DTO/TaskRequestFactory implementations and focused tests already exist on `main`.
2. Main commit `9252f00cb5d9bb77ea95d0299702a1388c52e205` has a completed successful CLEA CI run on Ubuntu and Windows Server 2022. Both jobs passed Python compilation, JavaScript tests, Native Host Python tests, extension build, and package verification.
3. This historical CI run is baseline evidence only. Every WP02 change must trigger and pass its own CI.
4. The legacy WP02 design `M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md` describes the original v1-v6 migration path. It is not the executable migration plan for the adopted C1 new lineage. C1 uses its own lineage ledger and ordinals 1, 2 and 3; do not implement the old v1-v6 migration runner as the C1 path.

## 2. Frozen C1 implementation sequence

1. **Ordinal 1 — `c1_0001_lineage_bootstrap_v1`**: immutable SQL artifact and disposable bootstrap runner exist; final Manifest/replay acceptance remains blocked.
2. **Ordinal 2 — `c1_0002_core_schema_baseline_v1`**: immutable 79-statement SQL artifact exists; Phase A candidate and Phase B committed read-only semantic fingerprint collectors are implemented and covered by exact SQLite 3.37.0 tests.
3. **Ordinal 3 — `c1_0003_process_creation_observation_v1`**: LA-01 physical schema and audit transaction sequence binding remain unmaterialized.
4. Remaining implementation: independent database oracle and canonical fixtures, ordinal-3 artifact, final three-artifact Manifest, then complete Ordinal-2 migration runner and end-to-end reconciliation.
5. Production initialization, token issuance, Executors and Production Credential Issuer remain disabled.

## 3. Immediate work order

1. Complete an independently authored database oracle and freeze immutable ordinal-1-pre / ordinal-2-post fixture evidence.
2. Materialize ordinal 3 from its frozen LA-01 contract and add byte-level/parser/inventory/failure-injection tests.
3. Produce the final three-artifact Manifest with exact artifact checksums, predecessor links and independently reproduced fingerprints.
4. Implement the Ordinal-2 runner against the final admitted Manifest: exact runtime/PRAGMAs, explicit S001–S079 execution, one transaction, pre-COMMIT postconditions, uncertain-COMMIT classification and fresh read-only Phase B.
5. Run end-to-end disposable acceptance from a clean baseline; preserve fixture hashes, runtime source ID, logs and intermediate oracle streams.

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

- A pre-acceptance contradiction was resolved by versioning the Ordinal-2 fingerprint profile to v2: physical installation ID and database-creation time remain random/actual, but are independently validated and represented by fixed sentinels in the semantic fingerprint. See `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V2-RUNTIME-METADATA-NORMALIZATION.md`.

- Ordinal-1 SQL artifact and runner are present; a final accepted three-artifact Manifest and clean-fixture replay are not yet established.
- Ordinal-2 SQL artifact is materialized at SHA-256 `26c09f7377a4a45c214ccc9a16af6e865e24b87149adcf35c12af47b3c17fd8a`; its Phase A/B fingerprint collectors and exact SQLite 3.37.0 contract tests pass.
- Ordinal-3 SQL artifact, final C1 Manifest, independently authored database oracle and immutable canonical fixture pair remain open.
- No complete Ordinal-2 runtime runner or end-to-end migration acceptance is claimed. Production execution remains disabled.
