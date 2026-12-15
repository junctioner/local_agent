# WP02 Legacy TaskStore Source Reconciliation and Timestamp Normalization

> **Retired historical note:** This document records an abandoned prior-schema import design. WP02 now supports fresh/empty database creation only. Nothing in this document is a current requirement, supported behavior, runnable migration, or release acceptance criterion. See `B-02-WP02-FRESH-ONLY-SCHEMA-DECISION.md`.

- Status: `RETIRED / HISTORICAL ONLY / NOT IMPLEMENTED`
- Scope: legacy TaskStore v0 v2 import, before v2 transaction commit
- Related:
  - `B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md`
  - `B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md`
  - `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` §6.4

## 1. Purpose

The v2 SQL import must not treat copied digest strings or matching row counts as proof that source data was imported faithfully. The WP02 Runner performs independent digest verification and source/target reconciliation while the v2 migration transaction is still open. Any mismatch raises a reconciliation error and rolls back the complete v2 UoW.

This module validates the data transform only. It does not create Audit Events, Projections, or authorize the legacy Manifest profile.

## 2. Payload digest rule

For each legacy task:
1. Read the exact persisted `legacy_tasks.payload_json` TEXT value.
2. Encode that string as UTF-8 without parsing, reserializing, trimming, or changing whitespace.
3. Compute SHA-256 over those exact bytes.
4. Require exact equality with the lowercase `payload_sha256` stored in the legacy source.
5. Require target `task_revisions.canonical_payload_json` to equal the source text exactly and target `task_digest` to equal the verified digest.

For each legacy result snapshot, recompute SHA-256 over exact UTF-8 bytes of `result_json` and compare with `result_sha256`. The result remains in `legacy_task_results`; it is not promoted to canonical `results`.

The source TaskStore's stored JSON text is the digest input. Do not parse and canonicalize it a second time during migration: doing so could change the byte sequence and break historical identity.

## 3. Timestamp normalization

The source TaskStore v0 timestamp columns are legacy UTC text:
- `tasks.created_at`;
- `tasks.updated_at`;
- `task_conflicts.detected_at`.

Accepted input forms are:
- second precision UTC: `YYYY-MM-DDTHH:MM:SSZ`;
- fixed millisecond UTC: `YYYY-MM-DDTHH:MM:SS.sssZ`.

Second-precision values are normalized by appending `.000` before `Z`. Millisecond values are preserved exactly. Invalid dates, offsets, missing timezone markers, variable fractional precision, or other formats fail closed in Runner reconciliation. No local-time or timezone inference is permitted.

The v2 SQL candidate applies this conversion when writing:
- `tasks.created_at_utc`;
- `tasks.updated_at_utc`;
- `task_revisions.created_at_utc`;
- `task_conflicts.detected_at_utc`.

The original source snapshots remain unchanged and read-only. Legacy result snapshot `recorded_at` is retained as source text and is not rewritten.

## 4. Row and primary-key reconciliation

After v2 SQL has copied data, but before the migration UoW commits, the Runner verifies:

| Source | Canonical target | Required equality |
|---|---|---|
| `legacy_tasks.task_id` | `tasks.task_id` | Exact primary-key set; exactly one anchor row per source task; `current_revision=1` |
| `legacy_tasks.task_id` | `task_revisions(task_id,request_revision)` | Exact key set; exactly revision 1 per imported task; no extra target revisions |
| `legacy_tasks` | `task_revisions` | Exact payload text and verified digest; `schema_version=legacy-taskstore-v0`; `source_type=legacy_migration`; normalized created time |
| `legacy_task_conflicts.conflict_key` | `task_conflicts.legacy_conflict_key` | Exact key set and exact mapping of task, existing/incoming digest, normalized detection time, null request_id and migration reason code |
| `legacy_task_results` | Read-only snapshot | Snapshot rows retain their original bytes; each result digest is recomputed; no canonical Results rows are created |

Source task/conflict/result counts are included in the returned reconciliation summary. Primary-key comparisons are set equality, not count-only checks. The reconciliation also rejects conflict rows referencing unknown tasks, result snapshots referencing unknown tasks, malformed digests, and non-empty canonical Results.

## 5. Transaction integration

`WP02SQLiteMigrationRunner` invokes `reconcile_legacy_taskstore_import(connection)` only when:
- the selected trusted source profile has `source_schema_kind=legacy_taskstore/v0`; and
- the current migration entry is v2.

Invocation occurs after the v2 artifact statements and before the v2 ledger row, version metadata update, postflight checks and COMMIT. The helper does not begin, commit, rollback, or open another connection. It uses the Runner's active connection.

The legacy source profile is not yet present in the runnable candidate Manifest. This hook is dormant until the semantic EventStore/Projection path is complete and the legacy profile is deliberately published.

## 6. Exact-runtime test coverage

`tests/test_wp02_legacy_taskstore_reconciler_sqlite3370.py` covers:
- valid import, exact row/key/digest reconciliation and second-to-millisecond timestamp conversion;
- source digest mismatch rejection and v2 rollback;
- unsupported timestamp format rejection and v2 rollback;
- extra target revision rejection;
- extra target conflict rejection;
- legacy result digest mismatch rejection and no promotion to canonical Results;
- empty legacy source with no synthetic rows.

Exact SQLite 3.37.0 + JSON1 / CPython 3.10.12 run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590) passed all 7 tests in this suite. The suite is exact-runtime verified; the overall legacy source profile nevertheless remains non-runnable until WP03 EventStore/Projection integration is complete.

## 7. Safety and scope

- No legacy source profile is added to the runnable Manifest.
- No Audit Event or Projection is inserted by this module.
- No result snapshot is promoted or interpreted as verified execution.
- The protected B-01 runner, manifest and migration artifacts remain unchanged.
- `execution_enabled=false`; no Executor, token consumption, attempt, process or external side effect is enabled.


## 8. Exact-runtime evidence

Run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590) passed:
- 301 protected B-01 tests;
- 106 WP02 tests, including all 7 reconciler tests;
- exact SQLite 3.37.0 + JSON1 and CPython 3.10.12 linkage.

Updated legacy v2 SQL artifact checksum:
`6609db0c7e63c36044f0d3d4de78231369266bbd848236f615dc09e54d56c95d`.

This verifies the v2 SQL transform and reconciliation helper. It does not verify legacy task.received@2 EventStore append or RECEIVED Projection creation.
