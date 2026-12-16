# WP01 PR01 — C05-F19 Path C1 Physical State Schema and Migration-Chain Compatibility

- Status: PROJECT-OWNER TECHNICAL DESIGN PROPOSAL — DESIGN ONLY
- Date: 2026-12-14
- Related: F18; M2.9.2 §§4.2, 6.1–6.4, 7; F12 repository/deployment inventory
- Runtime code, DDL execution, migration scripts, database access and tests: NOT AUTHORIZED / NOT PERFORMED

## 1. Purpose and conclusion

This document maps F18's source-disposition contract to a concrete logical SQLite structure and identifies a migration-chain incompatibility that must be resolved before the physical migration plan can be called implementation-ready.

The proposed durable model has three relations:

1. source inventory manifest — immutable evidence of exactly what was inspected/preserved;
2. current source disposition — one current state per installation/database;
3. append-only source disposition transitions — immutable history of state changes.

The model does not use schema_migrations or PRAGMA user_version for import state. It does not create active task rows for deferred legacy records.

**Critical finding:** M2.9.2 §6.1 requires a contiguous migration ledger; §6.3 defines v2 as legacy_taskstore_import; §6.4 requires v2 to create active tasks/revisions and v5 to create task.received events/projections. F18 requires that deferred legacy data create none of those active records. A simple new v7 migration cannot bridge a missing v2: the current migration sequence would still require v2 to run first.

Therefore the physical state relations can be specified now, but the migration execution path is NOT CLOSED. Do not implement a migration number, alter an applied migration, mark v2 as applied without executing its exact semantics, or silently skip a ledger version.

## 2. Proposed physical relations

The following is a logical DDL proposal, not an instruction to execute. Names and exact SQL may be refined after reconciliation with the repository's migration conventions and SQLite version constraints.

### 2.1 legacy_source_inventories

One immutable row per complete inventory snapshot.

Required logical columns:

| Column | Type / constraint | Meaning |
|---|---|---|
| inventory_id | TEXT PRIMARY KEY | Random immutable inventory identity |
| installation_id | TEXT NOT NULL | Bound installation identity |
| inventory_format_version | TEXT NOT NULL | Exact manifest format/algorithm selector |
| inventory_digest_sha256 | TEXT NOT NULL, 64 lowercase hex | Digest of exact manifest bytes under the selected format |
| source_schema_fingerprint | TEXT NOT NULL, 64 lowercase hex | Digest of recognized source table definitions |
| manifest_json | TEXT NOT NULL | Deterministic manifest representation |
| detected_at_utc | TEXT NOT NULL | UTC RFC3339 fixed-millisecond timestamp |
| source_table_count | INTEGER NOT NULL CHECK >= 0 | Number of recognized source tables |
| source_row_count | INTEGER NOT NULL CHECK >= 0 | Total recognized source rows |

Constraints and behavior:

- UNIQUE(installation_id, inventory_format_version, inventory_digest_sha256).
- The manifest must enumerate every recognized source table, exact schema definition, row count, stable key set or key digest, and per-row content digest reference.
- Empty inventory is represented explicitly with zero tables and zero rows; it is not equivalent to a missing inventory record.
- INSERT is allowed only through the migration/preflight authority. UPDATE and DELETE are rejected by triggers.
- Exact byte canonicalization and row-digest framing remain a separate algorithm specification; this document does not invent them.

A normalized child relation may be used if the manifest size or queryability requires it, but it must remain bound to inventory_id and immutable. No independent child row may be updated after the inventory is sealed.

### 2.2 legacy_source_disposition

Exactly one current row per installation/database identity.

Required logical columns:

| Column | Type / constraint | Meaning |
|---|---|---|
| installation_id | TEXT PRIMARY KEY | Installation/database identity |
| disposition_contract_version | TEXT NOT NULL | Exact disposition contract version |
| disposition | TEXT NOT NULL CHECK | NO_LEGACY_SOURCE / LEGACY_IMPORT_DEFERRED / LEGACY_IMPORT_COMPLETED |
| inventory_id | TEXT NOT NULL FK | Exact immutable inventory used for this state |
| import_contract_id | TEXT NULL | Required only for completed import |
| import_completed_at_utc | TEXT NULL | Required only for completed import |
| current_transition_id | TEXT NOT NULL | Transition that established current state |
| created_at_utc | TEXT NOT NULL | Initial disposition time |
| updated_at_utc | TEXT NOT NULL | Last transition time |

Required CHECK semantics:

- NO_LEGACY_SOURCE: inventory exists and proves zero recognized legacy tables and zero source rows; import_contract_id and import_completed_at_utc are NULL.
- LEGACY_IMPORT_DEFERRED: inventory proves one or more recognized legacy source objects/rows; import_contract_id and import_completed_at_utc are NULL.
- LEGACY_IMPORT_COMPLETED: inventory identity is retained; import_contract_id and import_completed_at_utc are both non-NULL and refer to the exact import contract and atomic completion.
- No other disposition value is accepted.
- The row is updated only by the migration-state transition service within the same transaction that appends the matching history row. Ordinary application repositories have no write access.
- UPDATE is permitted only for the current row; DELETE is always rejected. Every update must be accompanied by one append-only transition row in the same transaction.

### 2.3 legacy_source_disposition_transitions

Append-only history. One row per successful state transition.

Required logical columns:

| Column | Type / constraint | Meaning |
|---|---|---|
| transition_id | TEXT PRIMARY KEY | Unique transition identity |
| installation_id | TEXT NOT NULL | Installation/database identity |
| from_disposition | TEXT NULL | NULL only for initial classification |
| to_disposition | TEXT NOT NULL | Resulting disposition |
| inventory_id | TEXT NOT NULL FK | Inventory identity used |
| operation_id | TEXT NOT NULL | Exact migration/preflight/import operation identity |
| import_contract_id | TEXT NULL | Present only for completion |
| occurred_at_utc | TEXT NOT NULL | UTC RFC3339 fixed-millisecond timestamp |
| evidence_ref | TEXT NOT NULL | Stable reference to manifest/evidence |
| reason_identifier | TEXT NULL | Existing stable identifier only; no new ReasonCode is invented |

Required constraints:

- UNIQUE(installation_id, transition_id).
- A composite foreign key from current disposition (installation_id, current_transition_id) to this relation ensures the current pointer belongs to the same installation.
- A composite foreign key from transition (installation_id, inventory_id) to inventory identity should be used where the final inventory relation's uniqueness permits it.
- Initial transitions allow NULL -> NO_LEGACY_SOURCE or NULL -> LEGACY_IMPORT_DEFERRED only.
- The only normal subsequent transition is LEGACY_IMPORT_DEFERRED -> LEGACY_IMPORT_COMPLETED.
- No transition from LEGACY_IMPORT_DEFERRED to NO_LEGACY_SOURCE.
- No transition may claim completion without an import_contract_id.
- UPDATE and DELETE are rejected by triggers.
- Current disposition update, transition insert, and any import graph changes commit in one SQLite transaction.

### 2.4 Circular reference and transaction ordering

The current row points to its establishing transition, while the transition is the durable evidence for the current row. The physical schema must implement this using a deferred composite foreign key or an equivalent transaction-safe ordering supported by the selected SQLite version.

Within one transaction:

1. insert the transition row;
2. insert/update the current disposition row pointing to that transition;
3. run all state/inventory consistency checks;
4. commit.

The current row's foreign key is checked at COMMIT. A transaction that leaves the pointer unresolved must fail as a whole.

## 3. Installation identity and uniqueness

M2.9.2 currently stores installation_id in installation_metadata as a key/value row. The proposed relations must bind to that exact authoritative installation identity; they must not independently mint another installation ID.

Before final DDL, decide one of two consistent physical forms:

- retain key/value metadata and use a trigger/initialization invariant to prove every disposition installation_id equals installation_metadata.value for key installation_id; or
- add a normalized installation identity relation through a new forward migration and reference it with foreign keys.

Do not add an FK to installation_metadata(key) and pretend it validates the value: that would only prove the metadata key exists, not that the value matches.

## 4. Immutability and write boundary

- Inventory and transition relations are append-only and have UPDATE/DELETE rejection triggers.
- Current disposition is the only mutable row and is writable only by a dedicated migration-state component; no business Repository exposes it.
- All three relations are included in the same Online Backup API snapshot as schema_migrations, legacy snapshots, active target tables and installation metadata.
- No Audit Event Catalogue event is invented for these internal migration records.
- Migration-state writes are not exposed through TaskReadRepository, TaskRevisionReadRepository, application business services or ordinary RO-UoW interfaces.
- A failed state transition leaves both the current disposition and transition history unchanged.

## 5. Migration-chain incompatibility — unresolved, must not be hidden

The current M2.9.2 migration plan has a structural conflict with Path C1:

| Existing plan | Path C1 requirement | Conflict |
|---|---|---|
| v1 renames old tables to legacy_* and creates target schema | Preserve snapshots and establish a durable deferred disposition | Compatible in principle, but disposition relation is not currently part of v1 |
| v2 imports legacy tasks/conflicts into active graph | Do not create active tasks/revisions/conflicts for deferred legacy rows | Direct semantic conflict |
| v3/v4 create authorization/attempt/audit schema | May be created while active graph remains empty, subject to dependency review | Potentially compatible |
| v5 emits task.received events and projections for imported legacy tasks | No events/projections for deferred legacy rows | Must not run the legacy import branch |
| v6 adds result binding constraints | May run against an empty active graph if its preconditions are met | Requires migration-specific proof |

The migration ledger requires continuous versions. Consequently:

- Do not simply omit v2 and attempt v3.
- Do not insert a fake v2 ledger row.
- Do not mark v2 successful when its import did not happen.
- Do not execute v2 and then delete active rows/events to recreate deferred state.
- Do not assume that a later v7 migration can undo the historical semantic effects of v2 without a separately designed, evidence-preserving remediation.
- Do not rewrite a v2 migration if any supported database or distributed artifact may have applied that exact checksum.

### 5.1 Conditional path A — proven pre-publication revision

Only if a complete artifact/deployment inventory proves that the existing v2 semantics have never been published, packaged, distributed or applied to any supported database:

- revise the migration plan before immutable release;
- make v2 establish and persist LEGACY_IMPORT_DEFERRED for legacy-present databases without active import;
- make v2 establish NO_LEGACY_SOURCE for verified pristine databases;
- revise v5 so it does not synthesize task.received events for deferred legacy rows;
- preserve contiguous migration numbering and update all dependent tests/docs before the first release.

F12 does not currently establish this proof. Repository-visible absence of migration implementation and current GitHub release/artifact absence are not sufficient to claim global non-publication.

### 5.2 Conditional path B — immutable migration artifacts exist

If v2 has been published or applied anywhere:

- preserve its exact bytes and checksum;
- do not redefine its semantics;
- design a separately versioned migration lineage/compatibility bootstrap that can classify the existing database without running the conflicting import;
- specify how that lineage coexists with the existing contiguous schema_migrations ledger, how the Host identifies the applicable lineage, and how existing v1-only, v2-applied and v5-applied databases are reconciled;
- require exact per-database inventory before selecting a path.

The current M2.9.2 document does not define such a lineage/branch mechanism. It must be designed explicitly before any migration implementation. A new migration number alone is not an adequate solution.

### 5.3 Current compatibility conclusion

F12 establishes repository-side design documents but no visible migration implementation, no visible GitHub Releases and zero currently listed Actions artifacts. It does not establish external distribution history or deployed database population.

Therefore the current status is:

- physical logical relation design: PROPOSED;
- migration-chain strategy: OPEN / BLOCKING;
- global v2 non-publication: NOT PROVEN;
- deployed database population: UNKNOWN;
- migration implementation readiness: NOT READY.

## 6. Required reconciliation with M2.9.2

Before amending M2.9.2:

1. Decide and document the migration lineage strategy under §5; do not assume Path A.
2. Align v1 snapshot preservation and source inventory creation with a single atomic transaction boundary.
3. Ensure disposition creation and transition history are committed with the migration operation that establishes the baseline.
4. Revise v2/v5 semantics only under proven pre-publication conditions; otherwise define the compatibility bootstrap and its ledger rules.
5. Specify how v3/v4/v6 operate when the active task graph is empty.
6. Ensure fresh database initialization records NO_LEGACY_SOURCE, not LEGACY_IMPORT_COMPLETED.
7. Reconcile installation identity FK semantics.
8. Define manifest canonical byte framing and digest algorithm, including row ordering, NULL/type encoding, text encoding, BLOB treatment and schema SQL normalization policy.
9. Map blocked/maintenance outcomes to existing Host error identifiers without adding transport codes by assumption.
10. Reconcile the physical design with F18, AUTH-31.2.7, TR-READ and the actual migration runner contract.

## 7. Acceptance criteria (not executed)

- The three relations can represent all three dispositions without overloading schema_migrations or user_version.
- A fresh empty database is distinguishable from a deferred legacy database.
- A deferred legacy database has immutable inventory evidence and no active task/revision/conflict/event/projection rows for deferred source records.
- Current disposition and transition history cannot diverge after crash.
- No transition can silently convert deferred data to no-source.
- A completed import requires one exact import contract and complete row-level reconciliation.
- Inventory and transition rows cannot be updated or deleted through SQLite triggers.
- Backup/restore preserves the three relations and their binding to the same source snapshots.
- The migration manager never skips or fabricates a migration ledger version.
- Pre-publication and immutable-artifact compatibility paths are mutually explicit and testable.
- All migration commit/failure boundaries yield either the prior intact state or the fully committed new state.
- No Host business service or UoW is exposed before the disposition and migration lineage are reconciled.

No SQL, DDL, migration, database access, test, backup or restore was executed.

## 8. Explicit non-authorization

This proposal does not modify M2.9.2, migration files, runtime code, Host lifecycle, database contents, or PR merge state. It does not authorize migration implementation, TaskRevision implementation, executor activation or production credential issuance. All Executors remain disabled; execution_enabled=false.


## 5. Superseding F08/F20 project decision — 2026-12-16

The project decision is now recorded in `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`.

Adopt C1 snapshot-only deferral and a separate C1 lineage; preserve original v1–v6 artifacts and applied checksums as historical evidence. The C1 manifest uses RFC 8785 JCS UTF-8 and SHA-256 domain separation. Baseline fingerprints bind schema objects/PRAGMAs, migration history, source inventory and database encoding. The active lineage ledger is separate from the frozen original ledger; `user_version` mirrors the active lineage ordinal only and never selects a lineage.

The supported old-runner fence is WP11's immutable release directory + single HKCU Native Messaging Registry pointer, with Firefox/Host process quiescence, exact executable-path verification, verified backup and atomic Registry switch. This remains an implementation acceptance gate, not demonstrated evidence. Unknown external artifact/deployment history and any unclassified database remain P7/BLOCKED.

This supersedes the proposal/open-owner wording for design choices. Physical DDL, concrete fingerprints, runner/installer implementation, crash recovery and tests remain implementation work. No migration artifact or DDL is changed.
