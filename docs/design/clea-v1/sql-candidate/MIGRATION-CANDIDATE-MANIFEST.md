# WP02 SQL Candidate Manifest

- Branch: `design/clea-v1-b01-ddl`
- Schema family: CLEA WP02 22-table schema
- Status: `PARTIAL_CANDIDATE / NOT_RELEASED / NOT_FOR_PRODUCTION`
- Date: 2026-12-15
- Governing boundary: `B-02-WP02-A-DESIGN-FREEZE-AND-SQL-GENERATION-BOUNDARY.md`
- Exact runtime: SQLite 3.37.0 + CPython 3.10.12 + JSON1

## 1. Candidate migration artifacts

| Version/path | Artifact | Git blob SHA-1 | SHA-256 of exact bytes | Status |
|---|---|---|---|---|
| v1 fresh | [v0001_baseline_core_schema.sql](./v0001_baseline_core_schema.sql) | `4e9363d838c45ebcf23937ae349addfbaf2f48c8` | `0b69123ab6a64d66a13e67ac4e0b87b5c2327aa7f3a13367a113774418b60dae` | PARTIAL: 7 core tables, Results index, 10 guards; initializes Genesis/hash profile metadata with Host-bound installation ID/timestamps |
| v1 legacy | [v0001_legacy_taskstore_baseline_bundle.sql](./v0001_legacy_taskstore_baseline_bundle.sql) | `8b083435c0daa290ce616501a36095359b57358c` | `4510bac9d55a989c65ac1876cd4492aee18b4c00a5e0d92790e6947695be7e81` | FINGERPRINT-GATED: one ordered artifact contains legacy rename + shared v1 baseline; source-prepare component is not run separately |
| v2 fresh | [v0002_fresh_source_noop.sql](./v0002_fresh_source_noop.sql) | `1cac7113a8aeb90b5085aa1a6abe47fca8041ec8` | `6615ddb79db19d471b9b150276063e58180b34d5c7b4c1e20c2b7ab8cf89754d` | CANDIDATE: schema no-op; Runner still records v2 and updates user_version/schema_format_version |
| v2 legacy | [v0002_legacy_taskstore_import.sql](./v0002_legacy_taskstore_import.sql) | `17ff2b1ae04ace9fd1dc9c511328ee9863921b00` | `6609db0c7e63c36044f0d3d4de78231369266bbd848236f615dc09e54d56c95d` | PARTIAL: imports tasks/revisions/conflicts; preserves legacy results as read-only snapshot; SQL preflight rejects orphan/malformed digest rows |
| v3 | [v0003_authorization_and_confirmation_schema.sql](./v0003_authorization_and_confirmation_schema.sql) | `35617dbf0110ddacea7a97bfee307bb933588280` | `84ba06f77007023fb7d435e1b2d39cbad42d412c89e0e3f5c93d719672b1b0cf` | PARTIAL: 4 tables, 9 guards; composite snapshot ownership; R3/R4 required same-auth/challenge snapshot; R5 confirmation/token denial; token lifecycle |
| v4 | [v0004_attempt_idempotency_and_audit_schema.sql](./v0004_attempt_idempotency_and_audit_schema.sql) | `6177f70cb125916100b22b3ff213ded50d80567b` | `493976847241c7af55e7e6c742700b13983b8debe22892bcebd990438c930791` | PARTIAL: 4 tables, composite identity FKs, 4 audit immutable triggers, 4 indexes; EventStore transaction-group runtime remains outside SQL |
| v5 | [v0005_state_projection_and_recovery_schema.sql](./v0005_state_projection_and_recovery_schema.sql) | `6c12598643e946aa5aab596a9aabc71fd70a7f37` | `a56235de99388feb2f7837afdd04aee265eba638a97994b3478bc51e59534858` | PARTIAL: 5 Projection + 2 Recovery tables, 5 guards; Recovery six-state CHECK and nine edges; composite checkpoint bindings |
| v6 | [v0006_results_final_guards.sql](./v0006_results_final_guards.sql) | `256ff21b118d128ebabb08b313fb03b08a06c677` | `7c37096d4c158b06f413385ba5cef745523e35833962b1e82bdf2ec8b6b5c017` | PARTIAL: preflight + atomic replacement with final Results INSERT/UPDATE/DELETE guards; diagnostic strings remain proposal-level |

The SHA-256 values above were emitted from canonical migration bytes by `scripts/print_wp02_candidate_checksums.py` in exact-runtime CI. Git blob SHA-1 is included only as a repository content identity, not as a migration checksum. The combined legacy v1 bundle checksum is pending the rerun after making the checksum script standalone.

## 1.1 Machine-readable WP02 Manifest v2

- [`manifest-wp02-candidate-v2.json`](../../../../host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json): fresh/empty source profile with six ordered migration entries, exact checksums and source/target fingerprints.
- [`wp02_migration_manifest.py`](../../../../host/clea_host/infrastructure/wp02_migration_manifest.py): strict WP02-specific loader; validates source-profile uniqueness, schema-kind chain, artifact checksum, named SQL parameter contract and FK-check threshold.
- It is deliberately separate from the protected B-01 `migration_manifest.py` and `manifest-v1.json`. The committed JSON currently contains the fresh profile only; the legacy profile is not runnable until its complete v1→v6 fingerprint chain and legacy event/Projection import are closed.

## 2. Exact legacy source contract

The supported legacy TaskStore v0 schema is exactly these three tables:

- `tasks(task_id,payload_json,payload_sha256,status,created_at,updated_at)`
- `task_conflicts(conflict_key,task_id,attempted_sha256,detected_at)`
- `task_results(task_id,result_id,result_json,result_sha256,recorded_at)`, with `task_results.task_id → tasks.task_id`.

Exact source schema fingerprint:

`a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`

Unknown, partial or different legacy schemas must fail closed. Legacy results are never imported into canonical `results`; they remain in `legacy_task_results` as a read-only snapshot. Runner-level digest recomputation and row/PK reconciliation are still required.


## 2.1 Legacy schema-only fingerprint chain (not yet semantically complete)

The exact-runtime schema-only legacy v1→v6 test now executes the combined v1 bundle, v2 import, and v3–v6 DDL. It passes the table/trigger inventory, foreign-key, integrity and quick checks. Its fingerprint chain is:

| Version | Source fingerprint | Target fingerprint |
|---|---|---|
| v1 legacy bundle | `a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5` | `7fc8b3994a532b0776d586a7000e6c094984df7883094a45ea616e8dc1caaef6` |
| v2 legacy import | `7fc8b3994a532b0776d586a7000e6c094984df7883094a45ea616e8dc1caaef6` | `e9b1766a1db54e45071e0d3cd779ca06e4d4a09663b0ecc118f57132edf221cd` |
| v3 | `e9b1766a1db54e45071e0d3cd779ca06e4d4a09663b0ecc118f57132edf221cd` | `cd30b46d054ae70e3e84ea1d1c99f3df820c1f1100fa12d6bf572d0c6ef37fd0` |
| v4 | `cd30b46d054ae70e3e84ea1d1c99f3df820c1f1100fa12d6bf572d0c6ef37fd0` | `1dbbf6eb2882326d0e40a095b05d6c199a6a1911e344876c2ab1494e6321a106` |
| v5 | `1dbbf6eb2882326d0e40a095b05d6c199a6a1911e344876c2ab1494e6321a106` | `612c26cd0a67a4a64604c597c2973031e9687997ec4fcd58e5372a8bf5bf6282` |
| v6 | `612c26cd0a67a4a64604c597c2973031e9687997ec4fcd58e5372a8bf5bf6282` | `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585` |

Final legacy schema-only fingerprint: `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`.

This is not a complete legacy migration. The test deliberately observes that imported tasks do not yet have the required `task.received` audit events or `RECEIVED` Projection rows. Do not add this source profile to the runnable WP02 Manifest until that semantic import is implemented and tested.

## 3. Candidate schema inventory

- Canonical tables: 22 across v1/v3/v4/v5.
- Fresh path before v6: 28 triggers (v1 10 + v3 9 + v4 4 + v5 5).
- Known legacy path before v6: 34 triggers (fresh path + six v2 snapshot guards).
- Fresh path after v6: 29 triggers (v6 replaces two v1 Results guards with three final guards).
- Known legacy path after v6: 35 triggers.
- Trigger catalog contains 33 logical definitions; the legacy snapshot definitions expand to six physical instances.

Fresh v1→v6 candidate Schema Fingerprint:

`be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`

Per-version source→target fingerprints:

| Version | Source fingerprint | Target fingerprint |
|---|---|---|
| v1 | `fbdbe53afdc5577e635bf2d0d308265e1ea252b0d5dba5bf31d228bb052cc14d` | `4716b90b05ffb56dfd6998ad7f05877f4556253188f0dfd913217d085531de2e` |
| v2 fresh | `4716b90b05ffb56dfd6998ad7f05877f4556253188f0dfd913217d085531de2e` | unchanged |
| v3 | `4716b90b05ffb56dfd6998ad7f05877f4556253188f0dfd913217d085531de2e` | `59c2bcf28d083e42cf8fe729915d16ed06e22953671192b99d31a6d50a0856bb` |
| v4 | `59c2bcf28d083e42cf8fe729915d16ed06e22953671192b99d31a6d50a0856bb` | `589c66aa6d3c454e07899b04eb0da4f6ed8ee8f329187389f11b6e9eb84f789c` |
| v5 | `589c66aa6d3c454e07899b04eb0da4f6ed8ee8f329187389f11b6e9eb84f789c` | `96addbef344001f87a1f4e7feb9698d424820a824749dca9f85910d9e381b0b3` |
| v6 | `96addbef344001f87a1f4e7feb9698d424820a824749dca9f85910d9e381b0b3` | `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779` |

The v1 Fresh Init stores the Host-provided installation ID and UTC timestamps, Genesis version/hash, sequence-zero ledger head, JCS/hash profile versions and initial sequence-1 profile range. Genesis/profile metadata is protected against UPDATE/DELETE. The fixed Genesis SHA-256 and 894-byte RFC 8785 canonical event/hash vector both pass on the exact runtime.

## 4. Test artifacts

| Test | Git blob SHA-1 | Tests | Coverage |
|---|---|---:|---|
| `tests/test_wp02_v1_sql_candidate_sqlite3370.py` | `866abc977167cbe4a737047b1db7d8467ffa62a6` | 9 | v1 inventory, deferred circular FK, digest/source checks, Genesis/profile metadata, append-only profile guards, forward FKs |
| `tests/test_wp02_genesis_hash_profile_vector.py` | `25ffbfe94e491663639970a2059bae6212fc5f0b` | 2 | Genesis SHA-256, RFC 8785 894-byte event, domain separator, length framing, fixed event hash |
| `tests/test_wp02_v1_v5_sql_candidates_sqlite3370.py` | `35e4d779e68c848c2169c771f6f164e16b43e0a7` | 21 | exact 22-table/STRICT inventory, 28-trigger inventory, composite FK identities, Recovery nine-edge state machine, R3/R4 snapshot, R5 denial, Evidence, immutable facts, DDL rollback |
| `tests/test_wp02_legacy_taskstore_fingerprint_sqlite3370.py` | `4a26e4330f77d820d4f82149e1e7ec2b6e2bbdce` | 1 | exact legacy table/column/FK catalog and fixed source fingerprint |
| `tests/test_wp02_v2_legacy_taskstore_import_sqlite3370.py` | `899fe5d9fa90db17a659b9dfcb29f1b74d5d6a51` | 5 | legacy rename/import, task/revision/conflict mapping, result snapshot, six read-only guards, orphan preflight, replay rollback, fresh v2 no-op/ledger |
| `tests/test_wp02_v6_results_guards_sqlite3370.py` | `109e960d25cbf47050f2585ee02f9d57a1859c51` | 8 | v6 preflight, exact trigger replacement, insert binding, update precedence, delete rejection, valid/invalid historical row handling |
| `tests/test_wp02_full_candidate_migration_sqlite3370.py` | `30551924171918d1a18c330b6b6f6d62619af93c` | 5 | fresh v1→v6 sequence, per-version ledger/checksum/user_version, one-UoW Fresh Init, Genesis metadata, FK/integrity/quick checks, per-version and whole-database rollback |
| `scripts/print_wp02_candidate_checksums.py` | `87ad9124aa6076ac013eeb50eed6feb9eded645e` | — | prints canonical-byte SHA-256 checksums for the eight executable migration artifacts plus legacy source-preparation component |
| `host/clea_host/infrastructure/wp02_migration_manifest.py` | `b12c3bcebf029b9fcc5e6259f86ac5c9ad7b8d01` | — | strict WP02 Manifest v2 loader, independent of B-01 |
| `host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json` | `96808d369f8adbbe81d5dcf52aa1221e190530d7` | — | machine-readable fresh/empty six-version profile; legacy profile intentionally withheld |
| `tests/test_wp02_migration_manifest.py` | `f6673b0715a4267197d532f4183d24879be99b50` | 13 | strict WP02 Manifest v2 loading, fresh/legacy profile selection, path/checksum/schema-kind/parameter/FK-threshold validation |
| `host/clea_host/infrastructure/wp02_sqlite_migration_runner.py` | `c04decd1f86e0096402d577af02965bb6cba3dba` | — | isolated one-version-per-transaction WP02 runner; exact profile selection from Ledger source fingerprint; FK-check threshold; parameterized-upgrade refusal; ledger/user_version/schema_format_version/fingerprint postflight; COMMIT outcome classification |
| `tests/test_wp02_sqlite_migration_runner.py` | `0663ad8160248c08e3a1508fa03640faf3b7e883` | 7 | file-backed v1→v6 upgrade, idempotence, empty/unknown/tampered fail-closed behavior, injected DDL rollback at each upgrade version v2–v6 |
| `host/clea_host/infrastructure/wp02_sqlite_fresh_init_runner.py` | `5951c06d4b59d44246ffc211bee22b5f198fe8ab` | — | separate WP02 whole-database Fresh Init; one transaction across v1-v6; Host-bound installation metadata; per-version fingerprint/integrity/quick/FK postflight; COMMIT outcome inspection |
| `tests/test_wp02_sqlite_fresh_init_runner.py` | `952140188bf35a9a22923e34448796fe2ebadd18` | 3 | file-backed v1-v6 Fresh Init, final inventory/Genesis metadata, full rollback after injected failure at each version, non-empty database refusal |


## 5. Exact SQLite 3.37.0 CI result

<badge color="success">PASS</badge> Latest exact-runtime run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126)

- SQLite 3.37.0 + JSON1 built and verified; CPython 3.10.12 linked against that exact SQLite.
- B-01: **301 tests passed**, including the two new Host-owned RequestId generation tests; 0 failures, 0 errors.
- WP02: **99 tests passed**:
  - 11 + 14 composite-FK and v1-child/v4-parent experiments;
  - 9 v1 candidate tests;
  - 2 Genesis/canonical-event hash fixed-vector tests;
  - 13 Manifest v2 tests;
  - 7 file-backed WP02 upgrade Runner tests, including rollback injection at each v2–v6 upgrade;
  - 3 file-backed WP02 Fresh Init Runner tests, including whole-database rollback at each v1–v6 failure point;
  - 21 v1–v5 candidate integration tests;
  - 1 exact legacy source fingerprint test;
  - 5 v2 legacy import tests;
  - 8 v6 Results guard tests;
  - 5 full fresh/legacy schema-only migration tests.
- Fresh v1→v6 candidate path passed. Fresh Init commits all six versions and Genesis/profile metadata in one transaction.
- Fresh final inventory: 22 tables and 29 triggers. Legacy schema-only v1→v6 path passed; its fingerprint chain is recorded in §2.1.
- Per-version upgrade rollback, whole Fresh Init rollback, `foreign_key_check`, `integrity_check`, and `quick_check` passed.
- Host `IdGenerator.new_request_id()` and `SecureIdGenerator.new_request_id()` passed their dedicated tests in the 301-test B-01 suite.
- Protected B-01 v0001 fingerprint remained `11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b`; this is not the WP02 target fingerprint.

## 6. Remaining release gates

All six fresh/legacy candidate migration-version SQL paths exist. The fresh v1→v6 candidate path and both WP02 Runner candidates pass exact SQLite 3.37.0 file-backed verification. This is not yet a released migration system.

1. Implement the full legacy v1→v6 semantic path: Host-generated migration RequestId, `task.received` Audit Event and `RECEIVED` Projection through WP03 EventStore/TransactionCoordinator. The schema-only path passes, but the semantic event/projection path is not implemented.
2. Implement Runner-level legacy digest recomputation, source/target row-count reconciliation, primary-key-set reconciliation and conflict reconciliation.
3. Implement WP03 EventStore five-event transaction-group ordering, canonical hash-chain append/head updates and failure atomicity.
4. Freeze proposed non-audit diagnostic identifiers/error strings into the authoritative error catalog.
5. Add production COMMIT-outcome fault injection and file-backed inspection tests for committed/not-committed/unknown outcomes.
6. Bind the final released manifest and checksums to production Runner behavior and the selected source profile. Keep the legacy profile out of the runnable Manifest until its semantic import tests pass.

The WP02 upgrade and whole-database Fresh Init Runner candidates passed exact SQLite 3.37.0 CI in run 49465432126. The legacy schema-only fingerprint chain is evidence of DDL compatibility only; it is not a semantic legacy-import pass. The existing B-01 MigrationRunner/FreshInitRunner remain unchanged; see [WP02 Runner/Manifest v2 Integration Spec](../B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md).

## 7. Safety boundary

These candidate SQL files are not integrated into the protected B-01 production migration path. No user database was accessed. No Executor was enabled, no capability token was issued/consumed, no attempt was created, and no external process was launched. `execution_enabled=false` remains unchanged.


## 8. Legacy semantic import status

The schema-only legacy v1→v6 path passes exact SQLite 3.37.0, with its complete source/target fingerprint chain recorded in §2.1. It is not published as a runnable Manifest profile.

The missing request identity is resolved by the authoritative M2.9.6 §3.2.1 addendum: Host allocates a typed `RequestId` with `IdGenerator.new_request_id()`; it identifies the migration observation, not the historical request. The Port and secure generator passed dedicated tests in the 301-test B-01 suite in run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126). The remaining gaps are LEG-01 strict payload versioning, LEG-03 exact actor_id, LEG-05 event occurrence timestamp cardinality, and LEG-07 Projection updated_at_utc source, followed by WP03 EventStore/TransactionCoordinator append and `RECEIVED` Projection implementation in the same v5 migration UoW. No SQL-only bypass or fabricated historical event is allowed. See [WP02 Legacy task.received Event / Projection Contract Gap](../B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md).



### 8.1 Legacy receipt gap reconciliation

The prior seven-item gap register is superseded by the current disposition in [Legacy task.received Event / Projection Contract Gap](../B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md) §6:
- LEG-02 RequestId cardinality, LEG-04 one shared v5 `schema_migration` transaction group, and LEG-06 same active v5 UoW are resolved by M2.9.6 §3.2.1 and M2.10.8 §12.
- LEG-01 remains a direct conflict: M2.9.2 requires legacy created_at in the event payload, while strict task.received@1 currently has only request_id/task_digest/source_type. No unregistered payload field may be added.
- LEG-03 migration actor_id literal, LEG-05 batch-vs-per-task occurred timestamp capture, and LEG-07 Projection updated_at_utc source remain to be frozen.
- The legacy source profile remains excluded from the runnable Manifest until these contract issues and EventStore/Reducer implementation are closed.

Exact SQLite 3.37.0 run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126) completed successfully after the Host RequestId Port addition: 301 B-01 tests and 99 WP02 tests passed; exact SQLite 3.37.0 + JSON1 and CPython 3.10.12 linkage verified; all dedicated Manifest, file-backed MigrationRunner, Fresh Init Runner, v1-v5, legacy v2, v6 and full migration/rollback suites passed. Fresh WP02 final Schema Fingerprint: `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`. Protected B-01 fingerprint remains unchanged.


### 8.2 Legacy task.received contract design closed

M2.9.6 §3.2.2 and M2.10.8 §12.1 now define the legacy receipt contract completely. The former LEG-01/03/05/07 gaps are closed by the versioned `task.received@2` schema, fixed Host actor/source, one batch occurrence timestamp and deterministic Projection timestamp. Registry totals are now 70 event types / 78 event_type@version entries; current write set 62@v1 + 8@v2, historical read-only set 8 v1.

This is design closure only. The legacy source profile remains withheld from the runnable Manifest because the WP03 EventStore/Reducer implementation and end-to-end v5 semantic import are not yet implemented. WP03 remains stage-gated by WP00 E1, WP01 E1 and WP02 E1.



## 9. WP02 / WP03 stage-gate dependency

The fresh WP02 migration candidate is exact-runtime verified, but the legacy semantic path depends on WP03 EventStore/Reducer implementation while the current stage gate blocks WP03 implementation until WP02 E1 passes. The proposed non-circular phase split is documented in [WP02 / WP03 E1 Dependency Resolution Proposal](../B-02-WP02-WP03-E1-DEPENDENCY-RESOLUTION-PROPOSAL.md).

The proposal is not yet an accepted stage-gate change: WP02 E1 would certify fresh-profile migration readiness only, with the legacy profile explicitly withheld; legacy semantic import would be completed after WP03 E1. If legacy migration is mandatory before WP03, the stage gate must be explicitly revised instead. No gate is bypassed by this Manifest.


## 9. Exact SQLite 3.37.0 verification — legacy source reconciler

<badge color="success">PASS</badge> Run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590)

- SQLite 3.37.0 + JSON1 and CPython 3.10.12 linkage verified.
- B-01 suite: 301 tests passed.
- WP02 suites: 106 tests passed (11 composite-FK; 14 cross-version FK; 9 v1; 2 Genesis/hash vector; 13 Manifest; 7 file-backed MigrationRunner; 3 Fresh Init Runner; 21 v1-v5; 1 legacy source fingerprint; 5 legacy v2 import; 7 legacy reconciliation; 8 v6; 5 full migration/rollback).
- New `WP02LegacyTaskStoreReconciler` suite passed all 7 tests: raw UTF-8 payload/result digest recomputation, exact task/revision/conflict PK reconciliation, invalid timestamp rejection, rollback behavior, result snapshot retention and empty-source behavior.
- Legacy v2 import now normalizes second-precision UTC task/conflict timestamps to fixed millisecond precision.
- Exact legacy source fingerprint remains `a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`.
- Fresh WP02 v1→v6 fingerprint remains `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`.
- Legacy schema-only v1→v6 fingerprint remains `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`.

The reconciler is wired to the Runner's legacy v2 transaction but remains dormant because the legacy source profile is not published in the runnable Manifest. The schema-only legacy path is not a semantic EventStore/Projection migration.
