# WP02 Fresh-Only SQL Migration Candidate Manifest

- Branch: `design/clea-v1-b01-ddl`
- Schema family: CLEA WP02
- Status: `FRESH_ONLY / CANDIDATE / NOT_RELEASED`
- Date: 2026-12-15
- Authoritative policy: [B-02 WP02 Fresh-Only Schema Decision](../B-02-WP02-FRESH-ONLY-SCHEMA-DECISION.md)
- Machine-readable manifest: [manifest-wp02-candidate-v2.json](../../../../host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json)
- Loader: [wp02_migration_manifest.py](../../../../host/clea_host/infrastructure/wp02_migration_manifest.py)

## 1. Supported source and runtime contract

WP02 creates a new database only. The runnable Manifest contains exactly one source profile:

- Profile: `wp02_fresh_empty_v0`
- Source kind: `empty/v0`
- Source fingerprint: `fbdbe53afdc5577e635bf2d0d308265e1ea252b0d5dba5bf31d228bb052cc14d`
- Minimum SQLite runtime: **3.37.0**
- FK validation begins at migration version 4.

The production initialization path refuses any existing target object. It does not detect, rename, import, reconcile, or preserve data from a previous application schema. The incremental MigrationRunner and whole-database Fresh Init Runner both consume the same strict fresh-only Manifest; the incremental runner contains no legacy import/reconciliation branch.

## 2. Ordered SQL artifacts

Checksums below are the exact `checksum_sha256` values in the machine-readable Manifest. The loader verifies artifact bytes, schema-kind continuity, source/target fingerprint continuity, and SQL parameter declarations.

| Version | Artifact | SHA-256 |
|---:|---|---|
| 1 | [v0001_baseline_core_schema.sql](./v0001_baseline_core_schema.sql) | `0b69123ab6a64d66a13e67ac4e0b87b5c2327aa7f3a13367a113774418b60dae` |
| 2 | [v0002_fresh_source_noop.sql](./v0002_fresh_source_noop.sql) | `6615ddb79db19d471b9b150276063e58180b34d5c7b4c1e20c2b7ab8cf89754d` |
| 3 | [v0003_authorization_and_confirmation_schema.sql](./v0003_authorization_and_confirmation_schema.sql) | `84ba06f77007023fb7d435e1b2d39cbad42d412c89e0e3f5c93d719672b1b0cf` |
| 4 | [v0004_attempt_idempotency_and_audit_schema.sql](./v0004_attempt_idempotency_and_audit_schema.sql) | `493976847241c7af55e7e6c742700b13983b8debe22892bcebd990438c930791` |
| 5 | [v0005_state_projection_and_recovery_schema.sql](./v0005_state_projection_and_recovery_schema.sql) | `a56235de99388feb2f7837afdd04aee265eba638a97994b3478bc51e59534858` |
| 6 | [v0006_results_final_guards.sql](./v0006_results_final_guards.sql) | `7c37096d4c158b06f413385ba5cef745523e35833962b1e82bdf2ec8b6b5c017` |

Version 2 is a fresh-path schema no-op retained as a numbered migration boundary. The Runner still records the version in the migration ledger and advances `PRAGMA user_version` and `schema_format_version`.

## 3. Final fresh schema fingerprint and inventory

- Final schema fingerprint: `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`
- Application tables: **22**
- Triggers: **29**
- STRICT-table policy: required.
- Genesis: metadata-only initial audit head; no synthetic genesis event.
- Fresh Init applies v1–v6, ledger entries, Genesis/hash-profile metadata, and postflight checks in one transaction.

The v1–v6 source/target fingerprint chain is recorded directly in the JSON Manifest. The JSON file is authoritative for the machine-consumed chain; this document is explanatory.

## 4. Test and CI evidence

- Near-minimum runtime workflow: run [49525228326](https://github.com/junctioner/local_agent/actions/runs/49525228326) — **success**. It includes the staged lifecycle and WP02 Fresh Init integration test step.
- Exact SQLite 3.37.0 workflow: run [49525228310](https://github.com/junctioner/local_agent/actions/runs/49525228310) — **success**. CPython 3.10.12 was built against SQLite 3.37.0 with JSON1, and the runtime assertion confirmed `sqlite3.sqlite_version == "3.37.0"`.
- B-01 suite: **301 passed**, 0 failures, 0 errors, 0 skipped.
- WP02 exact-runtime suites: **92 passed** across the composite-FK experiment (11), v1-child/v4-parent experiment (14), v1 SQL (9), Genesis/hash vectors (2), Manifest (14), file-backed MigrationRunner (7), file-backed Fresh Init Runner (3), v1–v5 schema integration (21), v6 Results guards (8), and fresh-only v1–v6 full-chain/rollback tests (3).
- Fresh-only full-chain tests cover actual v1–v6 SQL execution, all-six-version one-UoW Fresh Init, and full-database rollback when failure is injected at each migration boundary.
- File-backed production Runner tests cover Fresh Init, ledger/user_version consistency, and rollback behavior.

Historical test artifacts and design notes that describe a prior-schema import are retired. They are not part of the runnable Manifest, production initialization path, or current release acceptance workflow.

## 5. Remaining release gates

This candidate is not production-ready until all gates are evidenced:

1. Final authoritative schema catalog and SQL/Manifest remain byte-for-byte synchronized.
2. Exact SQLite 3.37.0 workflow completes successfully against the fresh-only test selection.
3. Windows 11 x64, local NTFS native Publisher acceptance passes on the target Windows 11 machine.
4. End-to-end EventStore/UoW/hash-chain/Projection behavior is verified against this final schema.
5. Publication crash-boundary tests and all existing-target refusal tests remain green.

Windows Server 2022 x64 / NTFS CI is useful platform evidence but is not a substitute for Windows 11 client acceptance. A Windows 10 test run is likewise not Windows 11 acceptance.
