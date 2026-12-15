# WP02 SQL Candidate Manifest

- Branch: `design/clea-v1-b01-ddl`
- Schema family: CLEA WP02 22-table schema
- Status: `PARTIAL_CANDIDATE / NOT_RELEASED / NOT_FOR_PRODUCTION`
- Date: 2026-12-15
- Governing boundary: `B-02-WP02-A-DESIGN-FREEZE-AND-SQL-GENERATION-BOUNDARY.md`

## 1. Candidate migration artifacts

| Version | Artifact | Git blob SHA-1 | Status | Scope |
|---|---|---|---|---|
| v1 | [v0001_baseline_core_schema.sql](./v0001_baseline_core_schema.sql) | `82f104698c826cd8c5444a7efffa55148bd347c5` | PARTIAL | 7 core tables, Results index, 10 guards (TRG-001–008 plus append-only Genesis/profile metadata guards), and atomic Genesis/hash-profile metadata initialization using Host-bound installation ID/timestamps. |
| v1 legacy path | [v0001_legacy_taskstore_source_prepare.sql](./v0001_legacy_taskstore_source_prepare.sql) | `d6ccf54b4a866107cd5d980a305c57831249f452` | FINGERPRINT-GATED | Renames the three exact supported legacy tables. Must run only after preflight confirms source fingerprint `a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`. |
| v2 fresh path | [v0002_fresh_source_noop.sql](./v0002_fresh_source_noop.sql) | `1cac7113a8aeb90b5085aa1a6abe47fca8041ec8` | CANDIDATE | Schema no-op for empty/v0 source. Runner must still record migration v2 and set user_version=2 atomically. |
| v2 legacy path | [v0002_legacy_taskstore_import.sql](./v0002_legacy_taskstore_import.sql) | `17ff2b1ae04ace9fd1dc9c511328ee9863921b00` | PARTIAL / FINGERPRINT-FROZEN | Imports tasks/revisions/conflicts, preserves legacy results only as read-only snapshot, installs six snapshot guards and rejects orphan/malformed digest rows. Runner-level digest recomputation and row/PK reconciliation remain gates. |
| v3 | [v0003_authorization_and_confirmation_schema.sql](./v0003_authorization_and_confirmation_schema.sql) | `35617dbf0110ddacea7a97bfee307bb933588280` | PARTIAL | 4 tables + 9 candidate guards. Includes same-authorization snapshot composite FK, R3/R4 required snapshot/challenge binding, R5 confirmation/token denial, risk/confirmation enum checks, and token identity/state/delete guards. |
| v4 | [v0004_attempt_idempotency_and_audit_schema.sql](./v0004_attempt_idempotency_and_audit_schema.sql) | `6177f70cb125916100b22b3ff213ded50d80567b` | PARTIAL | 4 attempt/idempotency/audit tables, composite identity keys/FKs, 4 authoritative audit immutable triggers, 4 explicit indexes. Genesis/hash initialization and transaction-group validation remain outside the SQL candidate. |
| v5 | [v0005_state_projection_and_recovery_schema.sql](./v0005_state_projection_and_recovery_schema.sql) | `6c12598643e946aa5aab596a9aabc71fd70a7f37` | PARTIAL | 5 Projection tables + 2 Recovery tables + 5 guards. Includes Recovery Session six-state CHECK, nine allowed transitions, identity/terminal/delete guards, Observation append-only guards, and composite Projection checkpoint bindings. |
| v6 | [v0006_results_final_guards.sql](./v0006_results_final_guards.sql) | `256ff21b118d128ebabb08b313fb03b08a06c677` | PARTIAL / CANDIDATE | Preflight and atomic replacement of the v1 Results guards with one binding-aware UPDATE guard, INSERT guard and DELETE guard. Error identifiers remain proposal-level. |

## 2. Exact legacy source contract

The supported legacy TaskStore v0 schema is exactly these three tables:

- `tasks(task_id,payload_json,payload_sha256,status,created_at,updated_at)`
- `task_conflicts(conflict_key,task_id,attempted_sha256,detected_at)`
- `task_results(task_id,result_id,result_json,result_sha256,recorded_at)`, with `task_results.task_id → tasks.task_id`.

The exact SQLite schema fingerprint is:

`a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`

This fingerprint applies only to this recovered TaskStore v0 schema. Unknown, partial, or different legacy schemas must fail closed. Legacy results are never imported into canonical `results`; they remain in `legacy_task_results` as a read-only snapshot.

## 3. Candidate object inventory

- Canonical tables: 22 across v1/v3/v4/v5.
- Candidate triggers on the fresh/empty path before v6: 28 (v1 10 + v3 9 + v4 4 + v5 5).
- Candidate triggers on the known legacy path before v6: 34 (fresh-path 28 + six v2 snapshot guards).
- Candidate triggers on the fresh/empty path after v6: 29 (v6 replaces two v1 Results guards with three final guards).
- Candidate triggers on the known legacy path after v6: 35.

The non-audit trigger bodies use proposed diagnostic identifiers. These identifiers are not yet an accepted stable application-facing error API. Trigger counts are candidate inventory counts, not a released production manifest.

## 4. Test artifacts

| Test | Current commit | Coverage |
|---|---|---|
| `tests/test_wp02_v1_sql_candidate_sqlite3370.py` | `866abc977167cbe4a737047b1db7d8467ffa62a6` | v1 7-table inventory, deferred task/revision FK, source/digest checks, Genesis/hash-profile metadata constants, append-only profile guards, forward FK metadata, Results index |
| `tests/test_wp02_v1_v5_sql_candidates_sqlite3370.py` | `35e4d779e68c848c2169c771f6f164e16b43e0a7` | exact 22-table inventory, STRICT flags, explicit indexes/28-trigger inventory, composite parent/child FK behavior, cross-task/cross-auth rejection, Recovery nine-edge state machine, R3/R4 same-auth/challenge snapshot guard, R5 confirmation/token denial, Genesis profile metadata initialization, transactional DDL rollback, Evidence requirement, immutable facts, Token lifecycle |
| `tests/test_wp02_legacy_taskstore_fingerprint_sqlite3370.py` | `4a26e4330f77d820d4f82149e1e7ec2b6e2bbdce` | exact legacy table/column/FK catalog and fixed source fingerprint |
| `tests/test_wp02_v2_legacy_taskstore_import_sqlite3370.py` | `899fe5d9fa90db17a659b9dfcb29f1b74d5d6a51` | exact-source precondition, legacy rename/import, tasks/revisions/conflicts mapping, result snapshot, six read-only guards, orphan preflight, replay rollback, fresh-source v2 no-op and ledger advancement |
| `tests/test_wp02_v6_results_guards_sqlite3370.py` | `109e960d25cbf47050f2585ee02f9d57a1859c51` | final three Results guards, valid/invalid insert matrix, UPDATE error precedence, DELETE rejection, valid existing row preflight, invalid historical row preflight rollback |

## 5. Exact SQLite 3.37.0 CI evidence

Run [49454678236](https://github.com/junctioner/local_agent/actions/runs/49454678236) passed on exact SQLite 3.37.0:
- B-01: 299 tests, 0 failures/errors/skips;
- existing WP02 FK experiments: 11 + 14 tests;
- v1 candidate: 7 tests;
- v1/v3/v4/v5 candidate integration: 16 tests, including composite identity and transactional DDL rollback.

Run [49455081233](https://github.com/junctioner/local_agent/actions/runs/49455081233) passed on exact SQLite 3.37.0:
- B-01: 299 tests;
- existing WP02 FK experiments: 11 + 14 tests;
- v1 candidate: 7 tests;
- v1/v3/v4/v5 integration: 16 tests;
- legacy source fingerprint: 1 test, fixed fingerprint matched;
- v2 legacy import: 4 tests.

Run [49455455597](https://github.com/junctioner/local_agent/actions/runs/49455455597) passed on exact SQLite 3.37.0 and added v6 Results guard tests: 7 tests. This run predates the latest fixed-fingerprint assertion, valid preexisting Results case, and fresh-source v2 no-op test. Run [49455968550](https://github.com/junctioner/local_agent/actions/runs/49455968550) passed the latest fixed-fingerprint, fresh-source v2 no-op and v6 preexisting-Results cases: B-01 299; WP02 tests 11 + 14 + 7 + 16 + 1 + 5 + 8 all passed on exact SQLite 3.37.0. Run [49456354244](https://github.com/junctioner/local_agent/actions/runs/49456354244) adds the full fresh v1→v6 sequence and per-version rollback harness; pending completion. Recovery Session, R3/R4, R5 denial and Genesis/profile metadata guards are included in the current exact-runtime validation run.

The protected B-01 v0001 fingerprint remains `11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b`; this is not the WP02 target fingerprint.

## 6. Candidate completeness and remaining release gates

All six migration-version candidate SQL paths now exist, including distinct v2 fresh and known-legacy paths. This is still not a complete released migration system.

Remaining gates:
1. Implement a real MigrationRunner path that selects the exact source kind/fingerprint and applies v1→v6 in version order.
2. Run the complete fresh/empty v1→v6 path and the exact legacy TaskStore v1→v6 path through that Runner, with migration ledger, user_version, checksums and fingerprints committed atomically.
3. Implement Runner-level SHA-256 recomputation, source/target row counts, primary-key set reconciliation and conflict reconciliation for v2.
4. Complete v5 legacy task.received event and RECEIVED Projection import under the now-verified WP03 Genesis/hash profile and authoritative EventStore contract.
5. Resolve Recovery Session status/field semantics and implement its CHECK/identity/state/delete guards.
6. Resolve R3/R4 mandatory risk snapshot semantics; same-auth snapshot ownership is already enforced by a candidate composite FK.
7. Freeze candidate diagnostic identifiers/error strings into the authoritative error catalog.
8. Implement EventStore runtime transaction-group ordering, hash-chain append/head updates, and failure atomicity from WP03; do not invent missing event payloads.
9. Compute exact artifact SHA-256 checksums from committed SQL bytes and the final WP02 runtime Schema Fingerprint; bind both into the released manifest.
10. Add failure injection at every migration version and verify full rollback, postflight `foreign_key_check`, `integrity_check`, `quick_check`, user_version, ledger and fingerprint consistency.

The new full-path candidate harness executes all fresh-source v1→v6 SQL in sequence, records ledger/checksum/user_version, and injects a failure into every migration version. It is still a test-only harness, not the production MigrationRunner, and the legacy v1→v6 path remains incomplete pending v5 legacy event/Projection import and WP03 Genesis/hash initialization.

## 7. Safety boundary

These candidate SQL files are not integrated into the protected B-01 production migration path. No user database was accessed. No Executor was enabled, no capability token was issued/consumed, no attempt was created, and no external process was launched. `execution_enabled=false` remains unchanged.
