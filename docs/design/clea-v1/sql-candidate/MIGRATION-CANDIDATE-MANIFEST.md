# WP02 SQL Candidate Manifest

- Branch: `design/clea-v1-b01-ddl`
- Schema family: CLEA WP02 22-table schema
- Status: `PARTIAL_CANDIDATE / NOT_RELEASED / NOT_FOR_PRODUCTION`
- Date: 2026-12-15
- Governing boundary: `B-02-WP02-A-DESIGN-FREEZE-AND-SQL-GENERATION-BOUNDARY.md`

## 1. Candidate artifacts

| Version | Artifact | Commit | Status | Scope |
|---|---|---|---|---|
| v1 | [v0001_baseline_core_schema.sql](./v0001_baseline_core_schema.sql) | `c6858ba59a416223e069476c67b502f5f8ce3980` | PARTIAL | 7 source-explicit v1 tables + explicit results index; immutable triggers intentionally absent pending stable trigger contract |
| v2 | [v0002_legacy_taskstore_import.sql](./v0002_legacy_taskstore_import.sql) | `29a54fa27df5a3f2b709c3a403b66615b352f9c7` | PARTIAL / FINGERPRINT-FROZEN | Supported source fingerprint: `a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`; imports tasks/revisions/conflicts, preserves legacy results as read-only snapshot, adds six guards and orphan/digest-shape preflight. Runner-level digest recomputation and row/PK reconciliation remain gates |
| v3 | [v0003_authorization_and_confirmation_schema.sql](./v0003_authorization_and_confirmation_schema.sql) | candidate trigger update `2da8b0b61cef5d6fdf309af9ddbf175e51d6012c` | PARTIAL | 4 tables + 7 candidate guards: risk/confirmation immutability, token identity immutability, terminal state transitions and no-delete; same-auth snapshot binding still unresolved |
| v4 | [v0004_attempt_idempotency_and_audit_schema.sql](./v0004_attempt_idempotency_and_audit_schema.sql) | `985aa777a1641a76b0c234adf54dd05c6fea0d16` | PARTIAL | 4 attempt/idempotency/audit tables, 4 source-explicit audit immutable triggers, 4 explicit indexes; cross-object composite guards and Genesis/profile initialization not included |
| v5 | [v0005_state_projection_and_recovery_schema.sql](./v0005_state_projection_and_recovery_schema.sql) | candidate composite update `8f11f3ad46f2525bff3c82faaab24fc0462c856b` | PARTIAL | 5 projections + 2 recovery tables + 2 observation append-only guards; Projection checkpoints bind event/sequence/object where physically expressible; Recovery Session state/identity guards remain withheld pending contract reconciliation |
| v6 | [v0006_results_final_guards.sql](./v0006_results_final_guards.sql) | `7764fa9965629d816b2f88da080c2c7fc64a438c` | PARTIAL / CANDIDATE | Preflight + atomic replacement of v1 Results guards with one binding-aware UPDATE guard, INSERT guard and DELETE guard; final error identifiers remain proposal-level |
| v6 | — | — | BLOCKED | Results preflight and final INSERT/UPDATE/DELETE guards withheld until final guard body, error precedence, and atomic v1→v6 replacement are frozen and runtime-tested |

## 2. Test artifacts

Candidate trigger inventory now includes 21 explicit triggers across v1/v3/v4/v5 (8 + 7 + 4 + 2). The 17 new non-audit trigger bodies use the proposed stable diagnostic identifiers from the Trigger Catalog; these remain candidate diagnostics pending final error-contract acceptance. The integration test asserts the exact candidate trigger-name set and exercises immutable facts and token lifecycle boundaries.

| Test | Commit | What it checks |
|---|---|---|
| `tests/test_wp02_v1_sql_candidate_sqlite3370.py` | `d57913f7ede8cf80e482ba67e27607008da98a74` | v1 7-table inventory, deferred task/revision FK, source/digest checks, forward FK metadata, results index |
| `tests/test_wp02_v1_v5_sql_candidates_sqlite3370.py` | `bfda3978a8a57c4ab731ecb255980f4f2b8f629b` | v1+v3+v4+v5 exact 22-table inventory, STRICT flags, explicit index/21-trigger inventory, composite parent-key and child-FK behavior, schema FK/integrity checks, cross-version FK fixture graph, observation Evidence requirement, immutable fact guards, token state lifecycle guards, cross-task binding rejection |

Exact SQLite 3.37.0 CI includes both tests in workflow commit `64d71e6bd20872cc83a37bcd0875aef012a5a125`. Last completed run [49452521103](https://github.com/junctioner/local_agent/actions/runs/49452521103) failed only in the v1-v5 fixture (recovery_observations placeholder count). Fix commit: `bfda3978a8a57c4ab731ecb255980f4f2b8f629b`. The fixture fix was subsequently verified by run [49453670187](https://github.com/junctioner/local_agent/actions/runs/49453670187): B-01 299, WP02 existing FK tests 11 + 14, v1 candidate 7, v1/v3/v4/v5 integration 11 all passed on exact SQLite 3.37.0. That run predates the later composite-key expansion; run [49454195762](https://github.com/junctioner/local_agent/actions/runs/49454195762) is validating the expanded candidate.

## 3. Candidate completeness

The v2 SQL candidate is based on the exact legacy TaskStore source code recovered from the prior Host implementation: `tasks(task_id,payload_json,payload_sha256,status,created_at,updated_at)`, `task_conflicts(conflict_key,task_id,attempted_sha256,detected_at)`, and `task_results(task_id,result_id,result_json,result_sha256,recorded_at)` with the declared task_results→tasks FK. Its expected SQLite schema fingerprint is emitted by the exact-runtime fixture test and must be frozen as a literal before the Runner enables legacy import.

The current SQL set is not a complete sequential migration:
- v2 is intentionally absent; an empty-database path may later use a formally specified empty-import implementation, but it must still record the v2 ledger row.
- v6 is intentionally absent; applying v1-v5 does not establish the final Results invariants.
- v1, v3, v4 and v5 are partial candidates. Source-explicit table DDL is present, but some explicit immutability requirements remain unimplemented where exact trigger contract is not frozen.
- The v1-v5 test harness is an isolated candidate integration test, not a full v1-v6 MigrationRunner test and not a production database test.

## 4. Known gates before release

1. Resolve exact SQLite 3.37.0 forward-FK and deferred circular-FK behavior using these actual candidate files.
2. Complete all source-explicit immutable trigger definitions and trigger inventory.
3. Freeze composite FK/UNIQUE/NULL behavior relation by relation; do not mechanically require all optional references to be present.
4. Reconcile Recovery session state and timestamp/digest semantics with the authoritative Recovery contract.
5. Freeze token state transition allowlist and confirmation R3/R4 snapshot requirements from authoritative upstream contracts.
6. Freeze Genesis/hash profile initialization and its migration transaction boundary.
7. Fix exact legacy schema fingerprints and v2 import/snapshot behavior.
8. Complete v6 preflight, guard replacement, and rollback tests.
9. Implement a MigrationRunner-level full v1-v6 test with failure injection at every version and postflight FK/integrity/quick checks.
10. Generate artifact SHA-256 checksums from exact committed file bytes and bind them into the final migration manifest; do not use these documentation commit IDs as migration checksums.

## 5. Safety boundary

These candidate SQL files are not integrated into the protected B-01 production migration path. No user database was accessed. No Executor was enabled, no capability token was issued/consumed, no attempt was created, and no external process was launched. `execution_enabled=false` remains unchanged.
