# Development route reset — 2026-12-17

- Repository: `junctioner/local_agent`
- Base: `main`
- Decision: stop all further work on the SQLite C1 migration chain.
- Scope: this is a development-direction change, not a deletion of repository history.

## 1. Frozen / abandoned work

Do not schedule or continue implementation, materialization, or acceptance work for:

- C1 ordinal migration chain and its migration runners;
- C1 independent database fingerprint Oracle;
- C1 canonical migration fixtures and fixture-specific expected outputs;
- C1 migration-chain acceptance and its dedicated workflow.

Existing C1 files, commits, tests, artifacts, and documents are retained as historical material. They are not a prerequisite or acceptance gate for subsequent CLEA development. Do not delete or rewrite them as part of this route change.

## 2. Persistence direction

SQLite may remain the local persistence engine, but the abandoned C1 migration chain is not to be revived.

For new runtime development, prefer a fresh-install bootstrap path that creates the current application schema directly in a new database. Do not implement legacy-database upgrade, ordinal migration, or C1 lineage compatibility as part of this path. The exact bootstrap DDL must be derived from the already-adopted current domain contracts; do not revive old table designs.

No production database is to be opened, upgraded, or migrated. Runtime execution remains disabled.

## 3. Development sequence

Proceed with implementation rather than reopening design discussions:

1. Finish WP01 shared contracts, especially the real package-local Event Schema Registry, manifest, schema resources, and Draft 2020-12 validation integration.
2. Implement the fresh-install SQLite connection/bootstrap and Unit of Work infrastructure needed by runtime code, without a migration chain.
3. Implement WP03 EventStore, TransactionCoordinator, event hash chain, integrity checking, and Projection reducers.
4. Integrate the Native Host task intake and the remaining no-execution business workflows.
5. Add end-to-end acceptance for the new runtime path. C1 migration acceptance is explicitly excluded.

## 4. Safety invariants

- `execution_enabled=false`;
- all Executor implementations remain disabled;
- Production Credential Issuer remains disabled;
- do not issue or consume production tokens;
- do not create real ExecutionAttempt records;
- do not start processes or invoke shells;
- do not access, upgrade, or migrate a user's real database.

## 5. Completion reporting

Report only tests run against the exact commit under discussion. Historical C1 green runs must not be represented as acceptance evidence for the new runtime path.
