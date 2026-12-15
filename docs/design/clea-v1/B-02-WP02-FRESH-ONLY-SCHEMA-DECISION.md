# WP02 Fresh-Only Schema Decision (Authoritative)

- Date: 2026-12-15
- Status: **AUTHORITATIVE DESIGN DECISION**
- Scope: CLEA WP02 database initialization and schema delivery
- Supersedes: every WP02 proposal, SQL candidate, test fixture, migration note, or implementation path that assumes an existing/legacy TaskStore schema must be detected, renamed, imported, reconciled, snapshotted, or preserved.

## 1. Decision

WP02 supports **fresh database creation only**.

The database is created from the new CLEA schema on an empty target. The new schema is the only schema design to be implemented and released.

The following are explicitly out of scope and must not be implemented, invoked, or represented as supported behavior:

- Detecting or fingerprinting any prior TaskStore schema.
- Renaming old tables or moving old data into new tables.
- Importing, transforming, reconciling, or preserving historical tasks, conflicts, or results.
- Creating `legacy_*` tables or read-only snapshots.
- Legacy source profiles in the runnable migration manifest.
- Legacy-specific preflight, digest reconciliation, row-count reconciliation, PK-set reconciliation, or conflict reconciliation.
- Compatibility branches, automatic migration, or fallback paths for an old database.

No legacy data compatibility requirement is implied by the existence of old design notes or test fixtures in repository history.

## 2. Fresh-init safety contract

1. The target path must not already contain a database or any other object.
2. An existing target is refused; it is never overwritten, renamed, deleted, imported, or repaired.
3. A new database is built in a protected same-volume staging location.
4. All new-schema DDL, migration ledger entries, Genesis/hash-profile initialization, and required postflight checks execute atomically according to the Fresh Init contract.
5. Only after commit outcome is known to be committed, all SQLite connections are closed, WAL is checkpointed, journal mode is finalized, and sidecars are absent may the publisher expose the staged database using the native no-replace publication operation.
6. Unknown or ambiguous commit/publication outcomes preserve staging evidence and fail closed.

## 3. Schema and migration manifest

- The fresh/empty source profile is the sole supported WP02 source profile.
- Migration artifacts must describe only the new CLEA schema.
- Migration versions exist to make the new schema reproducible and verifiable; they are not a mechanism for converting an older application schema.
- The current fresh candidate inventory (22 tables, final 29 triggers, schema format version 6) remains a candidate until the authoritative DDL catalog, SQL bytes, manifest checksums, and production Runner are synchronized and released.
- The existing exact SQLite 3.37.0 runtime gate remains mandatory.

## 4. Repository cleanup and test policy

The following old artifacts are **retired and non-authoritative** even if they remain temporarily in Git history or in the working tree:

- `v0001_legacy_taskstore_baseline_bundle.sql`
- `v0001_legacy_taskstore_source_prepare.sql`
- `v0002_legacy_taskstore_import.sql`
- Legacy TaskStore fingerprint/import/reconciliation modules and tests.
- Documents describing a supported legacy source contract or semantic import.

They must not be referenced by the runnable Manifest, production initialization path, release acceptance workflow, or current acceptance claims. Historical records may be retained for audit/history only; they do not define requirements.

The exact-runtime acceptance workflow must execute fresh-schema tests only. A test run that includes retired legacy fixtures is historical evidence about those fixtures, not acceptance of the current design.

## 5. Current implementation boundary

The fresh v1-v6 candidate path and WP02 Fresh Init Runner are still candidates, not a released production database system. The Windows staged publisher and Fresh Init lifecycle are separate implementation layers and remain subject to their stated CI and local Windows 11 acceptance gates.

This decision does not relax:
- SQLite 3.37.0 minimum and exact-runtime validation;
- STRICT table requirements;
- migration checksum immutability and ledger/user_version consistency;
- foreign-key, integrity, and quick checks;
- EventStore / UoW / hash-chain / Projection atomicity;
- no-overwrite publication, protected staging, or fail-closed ambiguity handling.

## 6. Acceptance criteria

WP02 fresh-only schema is ready for release only when all are true:

1. The authoritative new-schema table/column/constraint/trigger catalog is closed.
2. The fresh-only SQL migration chain exactly implements that catalog.
3. The manifest contains exactly one empty/fresh source profile and no legacy profile.
4. The production Fresh Init Runner executes the complete chain on exact SQLite 3.37.0.
5. Exact-runtime tests prove full success, rollback at every migration boundary, refusal of every pre-existing target object, and database integrity/FK postflight.
6. Windows 11 x64/local NTFS acceptance passes for the native publisher.
7. EventStore append, audit hash-chain head, and projections are committed in the same UoW where required.

Until these criteria pass, report the implementation as candidate/in-progress rather than production-ready.
