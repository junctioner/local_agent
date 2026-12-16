# C1 Ordinal-3 Semantic Fingerprint and Runner Contract

- Status: **NORMATIVE IMPLEMENTATION CONTRACT — ORDINAL-3 SCOPE FROZEN; CODE AND FIXTURE ACCEPTANCE OPEN**
- Date: 2026-12-16
- Branch: `impl/wp02-c1-migration-materialization`
- Predecessor scope: `ORDINAL_2_POST`
- Target scope: `ORDINAL_3_POST`
- Safety: disposable acceptance only; production migration remains disabled.

## 1. Purpose and compatibility boundary

This contract defines the deterministic post-state admission required before an Ordinal-3 runner may commit its transaction. It extends the existing C1 semantic fingerprint collector without changing Ordinal-1 or Ordinal-2 byte encodings, accepted fingerprints, immutable SQL artifacts, or runner behavior.

The Ordinal-3 SQL artifact remains exactly the nine-statement artifact at `migrations/c1/0003_process_creation_observation_v1.sql`. Its raw bytes are immutable. This contract does not authorize production execution.

## 2. Fingerprint profile and envelope

Ordinal 3 uses profile identifier `clea-sqlite-semantic-fingerprint/3`. It retains the existing 15-key JCS envelope shape and existing domain-separated semantic-envelope digest construction. The profile ID distinguishes the expanded scope; do not silently label this scope as profile /2.

The exact envelope values are:
- `scope`: `ORDINAL_3_POST`
- `ordinal_decimal`: `3`
- `user_version_decimal`: `3`
- `active_business_table_count_decimal`: `21`
- `source_disposition`: `NO_LEGACY_SOURCE`
- `lineage_id`: the admitted C1 lineage ID
- `database_encoding`: `UTF-8`
- `integrity_results`: exactly `{"foreign_key_check":"PASS","quick_check":"ok"}`

The remaining digest fields retain their existing meaning and encoding: active inventory, schema inventory, metadata inventory, source inventory and stable ledger projection. `ledger_projection_sha256` MUST equal the ordinal-3 ledger table-data digest in the metadata inventory. All envelope values remain strings or the exact existing nested integrity object; no JSON numeric values are introduced.

## 3. Exact schema scope

The Ordinal-3 post-state application schema is the exact union of the admitted Ordinal-2 schema and the nine-statement Ordinal-3 artifact effects.

Expected totals:
- 28 STRICT application tables: the 26 Ordinal-2 tables plus `process_creation_observation_state` and `process_creation_observations`.
- 14 explicit indexes: the 13 Ordinal-2 indexes plus `idx_process_creation_observations_task_attempt`.
- 47 triggers: the 45 combined Ordinal-1/Ordinal-2 triggers plus `process_creation_observations_no_update` and `process_creation_observations_no_delete`.
- No views and no unexpected user schema objects.
- The existing `audit_transactions` table has exactly one additional nullable INTEGER column named `process_creation_observation_sequence`, referencing `process_creation_observations(observation_sequence)` with `ON DELETE RESTRICT`.
- Both foreign keys on `process_creation_observations` reference the existing `tasks(task_id)` and `execution_attempts(execution_attempt_id)` parents with `ON DELETE RESTRICT`.
- The explicit observation index and both immutable triggers must match the frozen SQL artifact and exact introspection results.

All table-list, table-xinfo, index-list, index-xinfo and foreign-key-list PRAGMA groups are collected with the same byte grammar as the existing schema inventory. The additional column on `audit_transactions` is part of its full schema introspection record; do not omit or normalize it.

## 4. Active and metadata inventories

### 4.1 Active inventory

The exact active-table set is the existing 20 Ordinal-2 active business tables plus `process_creation_observations`, for 21 tables total. Every one must be empty immediately after the migration. The observation table is included even though it is expected to contain zero rows; absence from the inventory is not equivalent to an empty table.

The active inventory uses the existing descriptor, row and table-data digest byte grammar. Its table names are sorted by unsigned UTF-8 bytes. Each table contributes exactly one descriptor/data-digest pair. A non-empty active table is rejected.

### 4.2 Metadata inventory

The exact metadata-table set is the existing six Ordinal-2 metadata tables plus `process_creation_observation_state`, for seven tables:
- `c1_lineage_state`
- `c1_migration_ledger`
- `c1_source_inventory`
- `c1_source_disposition`
- `c1_source_disposition_history`
- `installation_metadata`
- `process_creation_observation_state`

Existing C1 control-row projections and the complete-row `installation_metadata` projection remain unchanged.

For `process_creation_observation_state`, project exactly the `singleton` field as the stable row projection. Independently require exactly one physical row `(singleton=1, last_sequence=0)`. The excluded `last_sequence` value is therefore not ignored: it is an exact postcondition and must be zero for the canonical post-migration fixture. A missing, duplicated, or nonzero sequence-state row is rejection.

The observation table itself is not a metadata table. It is part of the 21-table active inventory and must be empty in this migration baseline.

## 5. Ordinal-3 ledger and excluded-field predicates

The stable seven-field ledger projection contains exactly three contiguous rows, ordinals 1, 2 and 3. The ordinal-3 row must bind:
- lineage ID: the admitted lineage;
- ordinal: integer 3;
- artifact ID: `c1_0003_process_creation_observation_v1`;
- artifact SHA-256: SHA-256 of the exact raw Ordinal-3 SQL bytes;
- predecessor ordinal: integer 2;
- predecessor artifact ID: `c1_0002_core_schema_baseline_v1`;
- predecessor artifact SHA-256: the frozen Ordinal-2 raw artifact SHA-256.

The four excluded ledger fields for all rows remain independently validated: each pre-fingerprint equals its admitted predecessor state; each post-fingerprint equals the independently computed state fingerprint; each applied timestamp equals its exact operation timestamp; and each Manifest digest equals the digest of the exact canonical three-entry Manifest. No Manifest digest, timestamp or self-referential post-fingerprint is fed back into the stable ledger projection.

Ordinal 3 pre-fingerprint must equal the admitted Ordinal-2 post-fingerprint. Ordinal 3 post-fingerprint must be independently reproduced from the complete live post-state.

## 6. Runner transaction contract

The Ordinal-3 runner MUST:
1. Require explicit disposable-acceptance mode and reject production invocation.
2. Require exact SQLite 3.37.0, all three exact raw SQL artifacts, canonical three-entry Manifest bytes and a successful Ordinal-2 runner result for the same database path.
3. Verify the Manifest JCS bytes, exact three-artifact chain, all raw artifact hashes and predecessor links before mutation.
4. Open a fresh read-only connection and independently reproduce the Ordinal-2 pre-state fingerprint and all excluded operational predicates.
5. Enable and verify `PRAGMA foreign_keys=ON`, acquire one `BEGIN IMMEDIATE`, and repeat the pre-state admission under the write lock.
6. Execute S001–S009 individually and in order. S008 receives exactly eleven bound values; no SQL interpolation or `executescript()`.
7. Before S008, compute the Ordinal-3 Phase-A candidate using the live transaction connection, with the pending third ledger projection supplied explicitly. Require exact equality with the Manifest's Ordinal-3 post-fingerprint.
8. After S009, validate the complete 28-table/14-index/47-trigger schema, strictness, exact FK actions, nullable audit reference, empty active tables, singleton `(1,0)`, exact three-row ledger chain, user_version=3, UTF-8 encoding, application_id=0, foreign_keys=1, quick_check and foreign_key_check.
9. Commit once. Never replay after an ambiguous commit acknowledgement.
10. Open a new read-only connection and independently reproduce Phase B. Accept only if the complete canonical envelope bytes and semantic fingerprint match Phase A and the Manifest.

Any failure before commit rolls back the one transaction. A failure to prove commit outcome on a fresh read-only connection is an indeterminate result, not success.

## 7. Independent oracle requirements

The independent oracle must implement the Ordinal-3 profile independently of the production collector. It must not import production fingerprint functions. It must independently:
- inspect exact SQLite 3.37.0 schema objects and PRAGMA groups;
- verify all 28 tables, 14 indexes, 47 triggers and foreign-key actions;
- build the exact 21-table active inventory;
- build the seven-table metadata inventory and singleton projection;
- validate all three ledger rows and every excluded operational field;
- produce exact JCS envelope bytes and digest preimages;
- operate read-only and prove the database file hash is unchanged.

A production collector output compared against itself is not independent reproduction.

## 8. Acceptance sequence and non-claims

Required before declaring Ordinal 3 accepted:
1. Implement the Ordinal-3 collector and its exact pre/post API.
2. Extend the independent oracle separately and publish matching byte-level evidence.
3. Implement the Ordinal-3 parser/runner and exact bound S008 values.
4. Build a genuine Ordinal-1 → Ordinal-2 → Ordinal-3 migration-created fixture. A hand-created parent schema or synthetic scratch table set is not canonical fixture acceptance.
5. Calculate and freeze the final three-entry Manifest only after exact raw SQL hashes and all three post-fingerprints are independently reproduced.
6. Run positive, negative, rollback, commit-ambiguity and fresh read-only postflight tests on exact SQLite 3.37.0.
7. Keep production migration disabled until every gate is accepted.

The existing Ordinal-3 scratch SQL test proves only that the nine statements execute under its synthetic parent fixture on exact SQLite 3.37.0. It does not satisfy any complete-chain, final-Manifest, independent-oracle or production-authorization gate.
