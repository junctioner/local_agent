# WP04-PR03 — Isolate Legacy Result Read Compatibility

## Status

Implementation is committed to `impl/development-after-c1-abandonment`. Windows local acceptance and the matching GitHub Actions run are pending.

## Scope

This change separates the legacy result-query compatibility path from the legacy `TaskStore` implementation.

- `LegacyTaskResultReader` is a dedicated read-only adapter for the legacy `state.sqlite3` result table.
- The production `task_result_get` path uses this adapter when no explicit legacy `TaskStore` test seam is injected.
- The adapter opens SQLite in read-only mode, enables `PRAGMA query_only`, rejects a symbolic-link database path, and never creates a missing database or result table.
- Returned legacy JSON must be an object and must not exceed 48 KiB.
- Invalid, oversized, or unreadable reports fail closed with `TASK_RESULT_STORE_UNAVAILABLE`.
- Legacy reports remain explicitly `execution_verified=false` and `execution_enabled=false`.

## Compatibility boundary

The existing Native Messaging v1 request, response, and capability names are unchanged. Existing explicit `TaskStore` injection remains available to legacy unit tests. Production task submission and metadata query continue to use the current-schema `NativeHostTaskIntakeRuntime`.

This change does not import legacy task rows into the current database, create current-schema result records, append result audit events, or infer execution evidence from a legacy report. The new result/evidence tables and audit schemas remain the future authoritative path; the legacy reader is only a bounded compatibility view.

## Windows acceptance

Run:

```powershell
py -3.12 -m unittest tests.test_wp04_legacy_result_reader tests.test_native_host -v
py -3.12 -m unittest discover -s tests -p "test_*.py" -v *> .\artifacts\unittest-wp04-pr03.log
Get-Content .\artifacts\unittest-wp04-pr03.log -Tail 25
```

Acceptance requires the focused tests, full Windows suite, and matching GitHub Windows CI job to pass.
