# WP02 MigrationRunner / Manifest v2 Integration Specification

- Status: `RUNNER_CANDIDATES_EXACT_RUNTIME_VERIFIED / RELEASE_GATES_REMAIN`
- Branch: `design/clea-v1-b01-ddl`
- Scope: integrate the six-version WP02 candidate SQL without modifying the protected B-01 migration baseline.
- Candidate SQL and exact-runtime evidence: `sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md`

## 1. Decision

WP02 must use a distinct migration profile and Fresh Init path. Do not pass the WP02 candidate manifest or SQL to the existing B-01 `SQLiteFreshInitRunner` or the existing B-01 `manifest-v1.json`.

The existing B-01 runner remains protected and unchanged. A WP02 runner may reuse proven lower-level mechanics (connection factory, clock, checksum, ledger verification, commit-outcome classification) only after adapting the schema/version contract explicitly.

## 2. Concrete incompatibilities found in the repository

### 2.1 B-01 manifest and baseline identity

Current file: `host/clea_host/infrastructure/migrations/manifest-v1.json`

- `baseline_id = clea-v1`
- one migration artifact only (v1)
- source schema kind `empty/v0`
- target schema kind `clea/v1`
- target fingerprint `11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b`
- artifact is the protected B-01 15-table/25-index/65-trigger schema family.

WP02 is a distinct 22-table, six-version schema family. Its fresh v1→v6 candidate fingerprint is `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`. Reusing the B-01 baseline ID would make two different physical schemas claim the same identity.

### 2.2 Manifest loader restrictions

Current file: `host/clea_host/infrastructure/migration_manifest.py`

The loader currently hard-codes:
- `BASELINE_ID = clea-v1`;
- schema kinds restricted to `empty/v0` or `clea/vN`;
- one `artifact_path` per migration version;
- one contiguous source→target fingerprint chain;
- no source-profile or migration-branch selector;
- no bound SQL parameters or artifact bundle.

WP02 needs two source profiles:
- `empty/v0`: v1 baseline, v2 fresh no-op, v3, v4, v5, v6;
- `legacy_taskstore/v0`: v1 legacy table-rename + baseline bundle, v2 legacy import, then v3–v6.

The two paths have different v1/v2 artifacts and different schema fingerprints. The known legacy source fingerprint is `a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`.

### 2.3 MigrationRunner execution behavior

Current file: `host/clea_host/infrastructure/sqlite_migration_runner.py`

The existing runner has valuable behavior worth preserving:
- writer lock via `BEGIN IMMEDIATE`;
- re-read and compare state after acquiring the lock;
- checksum and source/target fingerprint verification;
- one transaction per migration version;
- ledger and `PRAGMA user_version` update in the same transaction;
- post-COMMIT read-only inspection to classify commit outcome.

But WP02 requires explicit adaptation:
1. `_execute_artifact` currently calls `connection.execute(statement)` with no bound parameters. WP02 v1 requires Host-bound `installation_id`, `database_created_at_utc`, and `applied_at_utc`.
2. `_read_current_state` runs `PRAGMA foreign_key_check` after every version. WP02 v1/v2/v3 intentionally declare child FKs to the v4-created `execution_attempts` parent. The WP02 exact-runtime tests defer FK postflight until v4, when all parents exist.
3. The runner updates `schema_migrations` and `user_version`, but does not update WP02 `installation_metadata.schema_format_version`.
4. It accepts only the B-01 baseline identity and schema-kind chain.
5. It assumes one selected artifact per version, so it cannot select fresh-v2 no-op versus legacy-v2 import or compose the legacy v1 rename+baseline bundle.

Do not weaken source/target fingerprint checks or commit-outcome classification to accommodate these differences.

### 2.4 Fresh Init Runner is B-01-specific

Current file: `host/clea_host/infrastructure/sqlite_fresh_init_runner.py`

The existing Fresh Init implementation targets the B-01 schema family:
- its artifact creates the old `events` table, not WP02 `audit_events`;
- it inserts the B-01 Genesis event using the B-01 event representation;
- it writes singleton-style metadata fields, not WP02 key/value `installation_metadata`;
- it initializes one v1 artifact, not the WP02 v1–v6 schema sequence.

WP03 explicitly defines a different WP02 Genesis/hash profile. The WP02 model initializes the ledger head at sequence 0 with the WP02 Genesis hash; the first real event is sequence 1 and chains from that hash. Do not reuse B-01 `SYSTEM_GENESIS`, B-01 event hash domain separation, B-01 `events` table, or B-01 metadata initializer.

## 3. Required WP02 components

### 3.1 WP02MigrationManifestV2

Introduce a distinct manifest format/profile, without changing `manifest-v1.json`.

Implemented candidate loader: `host/clea_host/infrastructure/wp02_migration_manifest.py`; fresh profile manifest: `host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json`. It is intentionally separate from the B-01 loader.

Required top-level fields:
- manifest format version;
- baseline/profile ID distinct from `clea-v1`;
- minimum SQLite version (3.37.0);
- schema fingerprint algorithm;
- artifact checksum profile;
- source profile identifier;
- ordered migration entries.

Each migration entry must include:
- version and stable migration name;
- ordered artifact list (normally one SQL file; v1 legacy uses prepare + baseline);
- exact checksum for the ordered artifact bundle;
- source schema kind + fingerprint;
- target schema kind + fingerprint;
- bound parameter contract (parameter names only; values supplied by Host at runtime);
- earliest version at which full `foreign_key_check` is valid.

Source profiles:
- `wp02_fresh_empty_v0`: source fingerprint is the empty-schema vector.
- `wp02_legacy_taskstore_v0`: source fingerprint is the exact three-table legacy fingerprint above.

Do not let a caller choose a source profile by a free-form string. Detect the actual database shape, compute its fingerprint, and select exactly one matching profile. Unknown/ambiguous shapes fail closed.

### 3.2 WP02FreshInitRunnerV2

Fresh Init is one atomic UoW across the entire latest schema:
1. open a new/empty database with SQLite 3.37.0+ and JSON1;
2. verify no user schema objects, user_version=0 and no ledger;
3. acquire `BEGIN IMMEDIATE` and recheck emptiness under lock;
4. apply v1–v6 fresh-path artifacts in order, using Host-bound v1 parameters;
5. insert one ledger row per version, update `user_version` and `schema_format_version` inside the same transaction;
6. verify all 22 tables, final trigger/index inventory, final Schema Fingerprint, `foreign_key_check`, `integrity_check`, and `quick_check`;
7. commit once.

Genesis/profile metadata is the WP02 key/value representation already covered by the v1 candidate SQL and exact hash-vector tests. It is not a B-01 Genesis event row. The first EventStore append starts at sequence 1 with previous hash equal to the WP02 Genesis hash.

Any failure before COMMIT rolls back the whole Fresh Init to an empty database. A COMMIT error requires read-only inspection and explicit committed/not-committed/unknown classification; never retry blindly.

### 3.3 WP02MigrationRunnerV2

For an already initialized WP02 database, preserve the current runner's one-version-per-transaction model:
- validate the exact current ledger tip and schema fingerprint;
- acquire `BEGIN IMMEDIATE`;
- revalidate under lock;
- execute one selected artifact bundle;
- insert ledger row, set user_version and schema_format_version;
- validate target fingerprint and integrity;
- run `foreign_key_check` only at/after the manifest-declared parent-complete version (currently v4);
- COMMIT with the existing outcome-inspection logic.

### 3.4 WP02LegacyTaskStoreImportRunnerV2

The legacy path is a distinct source profile:
- preflight exact source fingerprint before any rename;
- v1 executes the ordered legacy rename + baseline bundle in one transaction;
- v2 imports tasks/revisions/conflicts and keeps legacy Results as read-only snapshot;
- recompute source digests and reconcile source/target row counts and primary-key sets in Runner code;
- v3–v6 apply the WP02 schema migrations;
- v5 must additionally emit the authoritative legacy `task.received` audit facts and `RECEIVED` Projection under the WP03 EventStore contract.

The combined legacy v1 artifact and schema-only v1→v6 DDL path now execute in tests, but the required v5 `task.received` audit event and `RECEIVED` Projection data import remain incomplete. The exact upstream contract gaps are recorded in [Legacy task.received Event / Projection Gap](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md).

## 4. Required test matrix before production integration

1. Fresh Init one-transaction success across v1–v6, Genesis/profile metadata, ledger/user_version/schema_format_version and final fingerprint.
2. Fresh Init failure injection after each version: entire database returns to empty.
3. Existing WP02 upgrade from every supported version 1–5: one-version rollback and restart/resume.
4. Legacy source exact fingerprint detection; unknown/partial source fail-closed.
5. Legacy v1 bundle and v2 import success/failure; digest recomputation and row/PK reconciliation.
6. Legacy v1→v6 completion including task.received event and RECEIVED Projection.
7. Forward-FK behavior: v1–v3 must not run full FK postflight before v4; v4 onward must.
8. COMMIT outcome unknown/not-committed/committed classification.
9. Final schema fingerprint, SQL bundle checksum, ledger rows, user_version and schema_format_version cross-check.

## 5. Current verified state

The test-only candidate harness passed on exact SQLite 3.37.0 in run `49459864369`:
- full fresh v1→v6 SQL sequence;
- per-version migration rollback;
- one-transaction Fresh Init success with all six versions and Genesis/profile metadata;
- whole-database rollback to empty when failure is injected at each version;
- Genesis/hash fixed vectors;
- 22-table/29-trigger fresh final inventory;
- exact SQL artifact SHA-256 checksums.

This does not mean the production B-01 runner has been adapted. B-01 files and behavior remain unchanged. The current B-01 runner's exact incompatibilities are listed in §2 and must be resolved in a separate WP02 implementation.

## 6. Non-goals

- Do not rewrite or replace the protected B-01 `manifest-v1.json`.
- Do not modify B-01 `SQLiteFreshInitRunner` or `event_hash.py` to make them pretend to support WP02.
- Do not claim legacy import complete until task.received event/Projection and digest reconciliation are implemented.
- Do not enable Executors or change `execution_enabled=false`.


## 7. WP02 upgrade Runner candidate implementation

A separate module now exists at `host/clea_host/infrastructure/wp02_sqlite_migration_runner.py` as `WP02SQLiteMigrationRunner`. It does not import, subclass or modify the protected B-01 runner.

The candidate implements:
- automatic source-profile identification from the first trusted Ledger row's source fingerprint; callers cannot select a profile by free-form profile ID;
- exact contiguous Ledger/name/checksum/source fingerprint validation and target schema fingerprint verification;
- `user_version` and `installation_metadata.schema_format_version` cross-checks;
- `BEGIN IMMEDIATE`, state re-read under lock, one migration version per transaction, and transactional Ledger/version metadata updates;
- parameterized artifact refusal on the upgrade path (v1 parameterized initialization belongs to the dedicated Fresh/Legacy Init path);
- delayed `foreign_key_check` until the profile's declared parent-complete version, plus `integrity_check` and `quick_check`;
- COMMIT outcome classification through read-only post-error inspection.

File-backed tests are in `tests/test_wp02_sqlite_migration_runner.py` (7 tests): v1→v6 actual artifact application, idempotence, profile/version validation, fail-closed empty/unknown/tampered databases, and injected DDL rollback. The exact SQLite 3.37.0 workflow now includes this suite and the 13-test Manifest v2 suite. These new suites have not yet been observed passing on the exact runtime; do not mark this candidate production-ready.

Still not implemented:
- `WP02FreshInitRunnerV2` whole-database v1→v6 Fresh Init UoW with Host-bound initialization parameters and one COMMIT;
- full legacy semantic import through v6, including `task.received` Audit Event and `RECEIVED` Projection;
- production file-backed fault injection at every migration version and final release binding.

The successful test-only fresh migration harness remains independent evidence; it is not substituted for the production Fresh Init Runner.


## 8. WP02 whole-database Fresh Init candidate implementation

A separate `host/clea_host/infrastructure/wp02_sqlite_fresh_init_runner.py` now provides `WP02SQLiteFreshInitRunner`. It is independent of B-01 Fresh Init and only accepts exactly one Manifest profile whose source kind is `empty/v0`.

The candidate:
- opens the database with the configured connection factory and WAL, then verifies empty schema and `user_version=0` both before and after acquiring `BEGIN IMMEDIATE`;
- obtains `installation_id` from the Host IdGenerator and timestamps from the Host Clock;
- applies all six fresh-profile artifacts in order in one SQLite transaction;
- inserts one migration Ledger row per version and updates `user_version` plus `installation_metadata.schema_format_version` inside that same transaction;
- verifies each target schema fingerprint, `integrity_check`, `quick_check`, and delays `foreign_key_check` until the profile's v4 parent-complete threshold;
- commits once after v6; on COMMIT error, performs read-only inspection and distinguishes complete target state, empty/not-committed state, and unknown state.

File-backed tests are in `tests/test_wp02_sqlite_fresh_init_runner.py` (3 tests): full v1→v6 success with 22-table/29-trigger/Genesis checks, whole-database rollback after injected failure at each of six versions, and non-empty database refusal.

The exact SQLite 3.37.0 workflow now has dedicated test steps for:
- `tests/test_wp02_migration_manifest.py` (13 tests);
- `tests/test_wp02_sqlite_migration_runner.py` (7 tests);
- `tests/test_wp02_sqlite_fresh_init_runner.py` (3 tests).

Exact SQLite 3.37.0 run [49463822063](https://github.com/junctioner/local_agent/actions/runs/49463822063) passed 99 WP02 tests (plus 299 B-01 tests), including all three dedicated Runner/Manifest suites. The Fresh Init suite verified 22 tables, 29 final triggers, Genesis metadata and whole-database rollback after injected failure at every version.


## 9. Exact-runtime Runner verification and remaining gates

Run [49463822063](https://github.com/junctioner/local_agent/actions/runs/49463822063) completed successfully on SQLite 3.37.0 + JSON1 / CPython 3.10.12:
- 299 B-01 tests passed;
- 99 WP02 tests passed, including 13 Manifest v2 tests, 7 file-backed upgrade Runner tests, and 3 file-backed Fresh Init Runner tests;
- Fresh Init one-UoW v1→v6, final 22-table/29-trigger inventory, Genesis/profile metadata, integrity/FK/quick checks, and failure rollback at each of six versions passed.

The upgrade Runner's file-backed failure-injection test was expanded from one version to every upgrade version v2–v6. Exact-runtime run [49464195873](https://github.com/junctioner/local_agent/actions/runs/49464195873) passed the expanded suite.

Still open:
1. Full legacy semantic import: emit authoritative `task.received` facts with `source_type=legacy_migration` and build the `RECEIVED` task Projection; the schema-only legacy v1→v6 path is not a runnable profile.
2. Runner-level legacy digest recomputation, row-count and primary-key-set reconciliation.
3. WP03 EventStore five-event transaction-group ordering, canonical hash-chain append/head update and atomic failure semantics.
4. Final stable diagnostic identifiers/text and released manifest binding to the production runner.
5. Do not modify the protected B-01 runner/manifest or change `execution_enabled=false`.


The latest exact-runtime result [49464195873](https://github.com/junctioner/local_agent/actions/runs/49464195873) passed 99 WP02 tests plus 299 B-01 tests. The file-backed upgrade Runner now proves rollback at each v2–v6 version; Fresh Init proves whole-database rollback at each v1–v6 version. These are exact-runtime verified candidates, not a released migration package. The legacy semantic import gap is separately specified in [WP02 Legacy Semantic Import Contract Gap](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md).


## 10. Legacy RequestId mapping is now explicit

The missing original `request_id` in legacy TaskStore v0 is resolved by M2.9.6 §3.2.1: the Host allocates a new typed `RequestId` through `IdGenerator.new_request_id()` for each imported task. It identifies the migration observation, not the historical transport request. The event remains tagged `source_type='legacy_migration'`; it is not derived from task_id, digest or timestamps.

The Port and `SecureIdGenerator` implementation plus a two-test suite are committed and passed in exact SQLite 3.37.0 CI [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126), which passed 301 B-01 tests and 99 WP02 tests. The legacy profile remains withheld until WP03 EventStore/TransactionCoordinator appends the event and `RECEIVED` Projection atomically in the v5 migration UoW.


## 16. Legacy semantic import contract reconciliation

The earlier seven-item legacy receipt gap is now partially resolved by M2.10.8 §12 and M2.9.6 §3.2.1. The authoritative reconciliation is recorded in [Legacy task.received Event / Projection Contract Gap](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md) §6.

Resolved: one Host-generated RequestId per imported task; one shared `schema_migration` transaction group for all task.received events in a v5 migration; Host migration time for event occurrence; active v5 UoW for events, Projection, Audit Transaction, ledger head and migration Ledger; no synthetic historical events.

Still open:
- M2.9.2 §6.4 requires old legacy created_at_utc in the task.received payload, but strict task.received@1 currently allows only request_id/task_digest/source_type. This needs a versioned registry/schema decision or an explicit correction to the earlier requirement.
- `task_state_projection.updated_at_utc` has no authoritative source rule.
- Freeze the migration actor_id literal and whether event occurred_at_utc is captured once per batch or per task.

Therefore the legacy source profile remains intentionally absent from the runnable Manifest. The WP03 implementation stage gate also remains binding; no EventStore implementation is authorized until WP00 E1, WP01 E1 and WP02 E1 pass.


## 17. Legacy receipt contract is now design-closed

M2.9.6 §3.2.2 and M2.10.8 §12.1 now resolve the previous payload/timestamp ambiguities:
- `task.received@2` is the current write schema; v1 remains historical read-only.
- `legacy_created_at_utc` is required only for `source_type=legacy_migration`.
- actor/source are fixed to Host / `native_host` / `migration`; actual Host session ID is used.
- one batch migration occurrence timestamp; one Coordinator recorded timestamp for the transaction group.
- Projection `updated_at_utc` equals the causative event's `occurred_at_utc`.
- one shared `schema_migration` transaction group and one active v5 UoW; zero-task source produces no event batch.

The registry is now 70 event types / 78 event_type@version schemas: current writers 62@v1 + 8@v2, with 8 historical read-only v1 validators.

This closes the contract-design gap, not the implementation gate. The legacy profile remains absent from the runnable Manifest until the WP03 EventStore/Reducer path is implemented after WP00 E1, WP01 E1 and WP02 E1, then passes exact-runtime file-backed reconciliation tests.


## 18. Legacy v2 source reconciliation candidate

A dedicated `WP02LegacyTaskStoreReconciler` now runs inside the active v2 upgrade transaction for a trusted `legacy_taskstore/v0` profile. It independently recomputes payload/result digests over exact persisted UTF-8 JSON text, verifies source/target task and revision primary-key sets, verifies conflict mapping, checks legacy result snapshots and rejects any canonical Results promotion. The v2 SQL also normalizes second-precision UTC task/conflict timestamps to fixed milliseconds; the reconciler rejects unsupported timestamp forms.

Implementation and acceptance details are in [Legacy Source Reconciliation and Timestamp Normalization](./B-02-WP02-LEGACY-SOURCE-RECONCILIATION-AND-TIMESTAMP-NORMALIZATION.md). Exact SQLite 3.37.0 CI is pending; the legacy Manifest profile remains withheld.
