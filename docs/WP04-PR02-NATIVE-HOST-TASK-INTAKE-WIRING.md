# WP04-PR02 — Native Host Task Intake Wiring

## Status

Accepted on 2026-12-17. Windows local full suite: `Ran 355 tests in 27.222s`, `OK (skipped=28)`. Matching GitHub Actions Run #1220: Windows-2022 job `success`.

## Scope

The production Native Messaging Host now routes:

- `task_submit` to `NativeHostTaskIntakeRuntime.submit()`, backed by `TaskIntakeService`.
- `task_get` to the runtime's metadata-only read path.

The Native Messaging v1 envelope and capability negotiation remain unchanged.

## Database isolation

The current-schema database uses the dedicated path:

- Windows: `%LOCALAPPDATA%\CLEA\state-v2.sqlite3`
- Other supported platforms: `$XDG_DATA_HOME/CLEA/state-v2.sqlite3`, or `~/.local/share/CLEA/state-v2.sqlite3`.

The legacy `state.sqlite3` path is not opened or migrated by this runtime. The new database is created lazily on the first task submission. Health checks and task queries do not create it.

Fresh-install bootstrap is used only when the dedicated file is absent. If a file already exists, the runtime verifies its `schema_format_version`; it does not overwrite, upgrade, or migrate an existing database. Symbolic-link database paths fail closed.

## Response behavior

- Accepted first submission: `task_ack`, `accepted=true`, `status=received`, revision and TaskRevision digest.
- Exact replay: `task_ack`, `duplicate=true`, without a new revision.
- Task ID conflict: `host_error` with the conflict reason code.
- Invalid task: `host_error` with the stable validation reason code.
- Query: `task_query_ack` returns metadata only; it never returns canonical task payload JSON.

The query result reports the projected lifecycle state and never exposes an execution capability.

## Compatibility boundary

The old `TaskStore` implementation remains in the module for legacy unit-test injection and the existing result-query compatibility path. The production `serve()` path without an injected store uses the current-schema runtime for task submission and task metadata queries. No production request invokes the legacy task submission implementation.

Result creation and task execution remain unavailable through Native Messaging. No authorization request, token, executor, shell, or runner is created.

## Windows acceptance

Run:

```powershell
py -3.12 -m unittest tests.test_wp04_native_host_task_intake_runtime tests.test_native_host -v
py -3.12 -m unittest discover -s tests -p "test_*.py" -v *> .\artifacts\unittest-wp04-pr02.log
Get-Content .\artifacts\unittest-wp04-pr02.log -Tail 25
```

Acceptance is not complete until the targeted tests, full Windows suite, and matching GitHub Windows CI job pass.
