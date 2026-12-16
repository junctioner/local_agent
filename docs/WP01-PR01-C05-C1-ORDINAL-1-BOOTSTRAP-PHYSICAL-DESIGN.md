# WP01 PR01 — C1 Ordinal-1 Bootstrap Physical Design

- Status: **ORDINAL-1 PHYSICAL DESIGN CLOSED; EXACT ARTIFACT / CHECKSUM / FIXTURE FINGERPRINTS OPEN**
- Date: 2026-12-16
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: C1 ordinal-1 bootstrap metadata, immutable source inventory, source disposition, initial ledger and crash-safe commit.
- Normative dependencies: F08/F20 C1 Lineage and Old-Runner Fence Decision; F18 deferred-import state; F19 physical-state compatibility; F20 bootstrap contract; M2.9.2; C1 LA-01 migration materialization design.
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- Execution: no DDL, SQL, migration, runtime code, database or tests generated or executed by this design.

## 1. Controlling decision and migration-sequence correction

C1 ordinal 1 is a metadata-only compatibility bootstrap. It establishes the immutable C1 lineage identity, exact pre-bootstrap baseline binding, complete source inventory, source disposition and initial C1 ledger record. It does **not** import source rows, create Task/TaskRevision/event/projection rows, or claim that any original v1-v6 artifact ran.

A dependency defect was found in the previously proposed two-artifact sequence: LA-01 ordinal 2 requires the authoritative `tasks`, `execution_attempts` and `audit_transactions` parent schema, while ordinal 1 is metadata-only and must not silently manufacture the application schema. The sequence is therefore corrected:

| C1 ordinal | Stable artifact ID | Responsibility |
|---:|---|---|
| 1 | `c1_0001_lineage_bootstrap_v1` | Metadata-only lineage/bootstrap and source disposition |
| 2 | `c1_0002_core_schema_baseline_v1` | Separate C1 core application-schema baseline; no legacy row import |
| 3 | `c1_0003_process_creation_observation_v1` | LA-01 physical schema and audit transaction sequence binding |

The prior LA-01 assignment to ordinal 2 is superseded. LA-01 is ordinal 3 and requires ordinal 2 to be committed. This is a sequencing correction, not a change to LA-01's observation semantics. The exact ordinal-2 core-schema scope and artifact are a separate design task; until it is closed and materialized, LA-01 cannot run.

## 2. Physical ownership and immutable authorities

The source-controlled C1 lineage manifest remains the immutable authority for:
- exact `lineage_id`, lineage contract and manifest format versions;
- ordered artifact IDs, ordinals, exact raw-byte SHA-256 checksums and predecessor identities;
- accepted physical baseline IDs and fingerprint algorithm/version;
- bootstrap contract and source-disposition contract versions;
- supported SQLite/runtime/Host compatibility facts;
- exact schema inventory for each artifact and recovery/postflight contract versions.

The canonical manifest is RFC 8785 JCS over UTF-8 without BOM. Its digest is SHA-256 over:
`b"CLEA-MIGRATION-LINEAGE-MANIFEST\\x00v1\\x00" || canonical_manifest_utf8`.
The digest field is external to the hashed object. The manifest is not duplicated as an editable database JSON document. The database stores exact manifest identity and digest; the deployed Host verifies the source-controlled manifest bytes against that binding.

Original `schema_migrations` and original v1-v6 artifacts remain immutable historical evidence. C1 tables are separately named and owned. C1 never appends rows to, renumbers, rewrites, or synthesizes original-lineage history.

## 3. Ordinal-1 exact object inventory

Ordinal 1 creates exactly these C1-owned STRICT tables and triggers. Names are reserved to C1 and do not overlap original M2.9.2 objects.

### 3.1 `c1_lineage_state`

Exactly one row per database, primary key constrained to `state_id=1`.

Required columns:
- `state_id INTEGER NOT NULL PRIMARY KEY CHECK(state_id=1)`;
- `lineage_id TEXT NOT NULL UNIQUE`;
- `lineage_contract_version TEXT NOT NULL`;
- `manifest_format_version TEXT NOT NULL`;
- `manifest_digest_sha256 TEXT NOT NULL CHECK(length(...)=64)`;
- `bootstrap_artifact_id TEXT NOT NULL`;
- `baseline_id TEXT NOT NULL`;
- `pre_bootstrap_fingerprint_sha256 TEXT NOT NULL CHECK(length(...)=64)`;
- `post_bootstrap_fingerprint_sha256 TEXT NOT NULL CHECK(length(...)=64)`;
- `status TEXT NOT NULL CHECK(status IN ('ACTIVE','BLOCKED','RECOVERY_REQUIRED'))`;
- `created_at_utc TEXT NOT NULL`.

The row is inserted as part of the same transaction as the ordinal-1 ledger and source disposition. A successful transaction writes `ACTIVE`; no intermediate `BOOTSTRAPPING` row is committed. A failed or uncertain transaction is resolved by exact read-only reconciliation; contradictory state is blocked. The lineage identity, manifest digest, baseline identity/fingerprints and creation time are immutable. Status may only move monotonically from ACTIVE to BLOCKED or RECOVERY_REQUIRED through the separately specified admission/recovery control; it can never be reset to ACTIVE by an ordinary migration.

### 3.2 `c1_migration_ledger`

STRICT, append-only, per-lineage ledger. Required columns:
- `lineage_id TEXT NOT NULL`;
- `ordinal INTEGER NOT NULL CHECK(ordinal > 0)`;
- `artifact_id TEXT NOT NULL`;
- `artifact_sha256 TEXT NOT NULL CHECK(length(artifact_sha256)=64)`;
- `predecessor_ordinal INTEGER`;
- `predecessor_artifact_id TEXT`;
- `predecessor_artifact_sha256 TEXT`;
- `pre_fingerprint_sha256 TEXT NOT NULL CHECK(length(pre_fingerprint_sha256)=64)`;
- `post_fingerprint_sha256 TEXT NOT NULL CHECK(length(post_fingerprint_sha256)=64)`;
- `applied_at_utc TEXT NOT NULL`;
- `manifest_digest_sha256 TEXT NOT NULL CHECK(length(manifest_digest_sha256)=64)`;
- primary key `(lineage_id, ordinal)`;
- unique `(lineage_id, artifact_id)`;
- foreign key `lineage_id` to `c1_lineage_state(lineage_id)` with RESTRICT semantics; `c1_lineage_state.lineage_id` is explicitly UNIQUE so the parent key is valid under SQLite foreign-key rules.

Ordinal 1 has NULL predecessor fields and exact manifest-declared bootstrap artifact identity/checksum. Ordinal N>1 must identify exactly ordinal N-1 and its exact artifact ID/checksum. No gaps, duplicate ordinals, unknown artifact IDs, or checksum substitutions are permitted. Insert-only trigger prevents UPDATE/DELETE. The source-controlled manifest is the authority; a database ledger row is evidence of a committed application, not permission to invent an artifact.

The ledger stores both pre- and post-fingerprint digests. Fingerprint descriptors include the exact migration identities/checksums and user_version mirror, but exclude non-deterministic ledger timestamps and the fingerprint field being computed, avoiding self-reference. The complete field inclusion/exclusion rules are versioned in the fingerprint descriptor contract.

### 3.3 `c1_source_inventory`

STRICT, immutable, one row for every source object in the manifest-recognized inventory, including recognized tables with zero rows.

Required columns:
- `inventory_id INTEGER PRIMARY KEY CHECK(inventory_id > 0)`;
- `source_object_name TEXT NOT NULL`;
- `source_object_type TEXT NOT NULL CHECK(source_object_type IN ('table','index','trigger','view'))`;
- `source_schema_sql_sha256 TEXT NOT NULL CHECK(length(...)=64)`;
- `row_count INTEGER` (NULL for non-table objects; non-negative for tables);
- `typed_content_digest_sha256 TEXT` (NULL only for non-table objects);
- `inventory_format_version TEXT NOT NULL`;
- `inventory_digest_sha256 TEXT NOT NULL CHECK(length(...)=64)`.

Unique key: `(source_object_type, source_object_name)`. The inventory is a digest/metadata index over source objects, not a copy of their row payloads. Original source rows remain in place as immutable snapshots. Source schema SQL is hashed exactly as stored; no whitespace normalization.

The source inventory envelope uses RFC 8785 JCS UTF-8 without BOM and domain separator:
`b"CLEA-LEGACY-SOURCE-INVENTORY\\x00v1\\x00" || canonical_inventory_utf8`.

Typed row encoding MUST preserve SQLite storage class and exact value:
- NULL: explicit null type marker;
- INTEGER: exact signed decimal integer;
- REAL: exact IEEE-754 binary64 bit pattern;
- TEXT: strict UTF-8 bytes, no Unicode normalization;
- BLOB: raw bytes.

Rows and columns use deterministic binary/canonical ordering. The inventory process never parses/re-serializes application JSON, infers provenance, or converts a legacy row into an active entity. Unsupported/invalid value encoding, incomplete scan, schema change during scan or digest mismatch aborts bootstrap.

### 3.4 `c1_source_disposition`

STRICT singleton, primary key `state_id=1`, with:
- `disposition TEXT NOT NULL CHECK(disposition IN ('NO_LEGACY_SOURCE','LEGACY_IMPORT_DEFERRED'))`;
- `inventory_digest_sha256 TEXT NOT NULL CHECK(length(...)=64)`;
- `baseline_id TEXT NOT NULL`;
- `classified_at_utc TEXT NOT NULL`;
- `contract_version TEXT NOT NULL`.

Ordinal 1 may establish only:
- `NO_LEGACY_SOURCE`: complete inventory proves that no manifest-recognized legacy source exists; or
- `LEGACY_IMPORT_DEFERRED`: at least one recognized legacy source exists and its rows cannot be promoted with proven TaskRevision provenance.

`LEGACY_IMPORT_COMPLETED` is deliberately not an ordinal-1 state. It can only be reached by a later, separately versioned, all-or-nothing import contract that reconciles every source row. No direct UPDATE, user edit or generic migration may set it.

### 3.5 `c1_source_disposition_history`

STRICT, append-only transition evidence:
- `transition_id TEXT NOT NULL PRIMARY KEY`;
- `from_disposition TEXT`;
- `to_disposition TEXT NOT NULL`;
- `inventory_digest_sha256 TEXT NOT NULL`;
- `contract_id TEXT NOT NULL`;
- `operation_id TEXT NOT NULL`;
- `occurred_at_utc TEXT NOT NULL`.

Ordinal 1 inserts one initial row with NULL `from_disposition`. Later transitions require a separately versioned contract and exact compare-and-swap from the currently persisted state. History UPDATE/DELETE is forbidden. No transition is performed by ordinal 1 after classification.

### 3.6 Trigger and constraint inventory

The exact trigger inventory is:
- `c1_migration_ledger_no_update`;
- `c1_migration_ledger_no_delete`;
- `c1_source_inventory_no_update`;
- `c1_source_inventory_no_delete`;
- `c1_source_disposition_history_no_update`;
- `c1_source_disposition_history_no_delete`;
- lineage-state immutable-field guards and monotonic-status guard;
- source-disposition guard rejecting any transition not bound to a recognized future contract.

Trigger SQL text, names, table bindings and order are part of the post-bootstrap schema fingerprint. Any change requires a new immutable C1 artifact; no applied artifact is edited.

## 4. Recognized source inventory and classification

The bootstrap does not use a broad “table name looks familiar” heuristic. The accepted source-object set and exact schema fingerprints are enumerated in the source-controlled C1 manifest baseline entry.

The current known legacy TaskStore source family includes `tasks`, `task_conflicts` and `task_results`; the original M2.9.2 migration path may rename these to `legacy_tasks`, `legacy_task_conflicts` and `legacy_task_results`. These names are recognized only when the complete table definitions, indexes, triggers, relationships, row encoding and baseline fingerprint match an explicit manifest entry. Presence of one name alone is never enough.

Classification:
- exact fresh/empty recognized baseline with no legacy source rows or objects: `NO_LEGACY_SOURCE`;
- exact supported legacy snapshot baseline with one or more recognized legacy source objects: `LEGACY_IMPORT_DEFERRED`;
- exact supported original v1-only baseline may be admitted only if its exact original ledger/checksum, schema fingerprint and source inventory match a manifest entry; source disposition is classified from the actual retained legacy source objects, never inferred from `user_version`;
- original v2/v5/v6 applied, unknown deployment history, partial/contradictory schema, unknown objects, unmatched checksum/fingerprint, invalid graph or incomplete inventory: bootstrap denied as `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED` under F08/F20.

No bootstrap path executes original v2 import semantics. No legacy source row is inserted into `tasks`, `task_revisions`, `task_conflicts`, `audit_events`, `audit_transactions` or projections. The original source tables and rows remain byte/value-preserved snapshots; only schema changes explicitly present in an accepted baseline manifest may be applied.

## 5. Ordinal-1 admission and atomic protocol

### Phase A — read-only admission

Before opening the write transaction:
1. Prove WP11 old-runner fence: Firefox closed; all Host processes identified by exact normalized executable path/release identity have exited; UoWs/connections drained; one supported HKCU Native Messaging Registry pointer resolves to the intended immutable release.
2. Verify signed/hashed Host release manifest and accepted SQLite runtime (minimum 3.37.0; exact linked runtime facts recorded).
3. Produce and verify SQLite Online Backup; check digest, quick_check, foreign_key_check, encoding and baseline.
4. Read-only inventory of all relevant schema objects, original ledger/checksums, user_version, storage classes, row counts, active graph and source objects.
5. Match exactly one source-controlled manifest baseline. No “closest” match or fallback.
6. Verify no contradictory task/revision/conflict/event/projection graph and no unresolved recovery marker.
7. Compute exact pre-bootstrap schema fingerprint and source-inventory envelope/digest.

Any failed/unknown predicate blocks before DDL.

### Phase B — one SQLite transaction

Using one controlled migration connection and a single `BEGIN IMMEDIATE`:
1. Re-read and revalidate the baseline identity, source object inventory, original ledger/checksums, user_version and source-inventory digest against Phase A.
2. Create exactly the five STRICT C1 tables in §3.
3. Create the exact trigger inventory in §3.6.
4. Insert immutable source inventory rows.
5. Insert exactly one `c1_lineage_state` row bound to manifest digest and baseline.
6. Insert exactly one `c1_source_disposition` row and its initial history row.
7. Insert C1 ledger ordinal 1 with exact manifest artifact ID/checksum, pre-fingerprint and post-fingerprint.
8. Set `PRAGMA user_version=1`, the C1 active-lineage committed ordinal mirror only; it is not the lineage ID and does not overwrite original `schema_migrations`.
9. Re-read and validate every C1 row, uniqueness/foreign keys, triggers, source inventory, source disposition, ledger and user_version.
10. Run `PRAGMA foreign_key_check` (zero rows) and `PRAGMA quick_check` (exactly `ok`).
11. Compute/compare the exact post-bootstrap fingerprint and commit once.

All five tables, triggers, source inventory, lineage state, disposition, history, ledger and user_version update are one atomic SQLite transaction. No `executescript()`; no DDL/data/ledger split. No network, process, installer, UI, Host switch or other external side effect inside the transaction.

### Phase C — fresh-connection postflight

Close the migration connection and open a fresh read-only connection. Require:
- exactly one lineage-state row and one source-disposition row;
- exactly one C1 ordinal-1 ledger row;
- manifest ID/digest and artifact checksum exact match;
- `user_version=1`;
- pre/post fingerprints match the manifest/ledger contract;
- source inventory digest and source object row counts unchanged;
- all source snapshots remain unchanged;
- no active graph rows were created by bootstrap;
- quick_check and foreign_key_check pass;
- all C1 tables are STRICT and exact trigger inventory matches.

Only after full postflight may the Host derive admission. `NO_LEGACY_SOURCE` may proceed to the next C1 artifact after its own admission checks. `LEGACY_IMPORT_DEFERRED` remains maintenance-only: no business services, business writes, ordinary business UoWs, TaskRevision exact reads or predicate verification.

## 6. Failure, uncertain commit and recovery

| Observation | Classification | Action |
|---|---|---|
| Any Phase A predicate fails | `MIGRATION_BLOCKED` | No DDL; preserve database and backup |
| Failure before BEGIN | `MIGRATION_BLOCKED` | No mutation |
| Transaction fails and rollback is confirmed | `MIGRATION_BLOCKED` | Reconcile exact prior baseline; no automatic retry |
| Process crash before COMMIT | Reopen read-only | Accept only exact prior baseline or exact complete ordinal-1 state |
| COMMIT outcome uncertain | `RECOVERY_BLOCKED` until classified | Drain connections; fresh read-only reconciliation |
| Exact complete ordinal-1 ledger/state/disposition/inventory/fingerprint/user_version | `CONFIRMED_COMMITTED` | Bootstrap committed; proceed only through normal admission |
| Exact prior baseline, no C1 objects/rows, original ledger and user_version unchanged | `CONFIRMED_NOT_COMMITTED` | No bootstrap committed; retry only as a new controlled operation after full preflight |
| Partial C1 objects, duplicate rows, checksum/fingerprint mismatch or contradictory state | `RECOVERY_BLOCKED` | Preserve evidence; no auto-repair, synthetic ledger, downgrade or fresh fallback |

A successful ordinal-1 ledger record is never synthesized during recovery. No database row is deleted or rewritten to make the observed state fit an expected outcome. Backup restore is a separate quiesced recovery operation into an isolated path and requires full verification before path switch.

## 7. `PRAGMA user_version` and original-ledger rules

- Original `schema_migrations` retains its exact M2.9.2 meaning and rows.
- C1 uses only `c1_migration_ledger`.
- `PRAGMA user_version` mirrors the maximum committed ordinal in the selected active lineage. After ordinal 1 it is 1; after ordinal 2 it is 2; after ordinal 3 it is 3.
- It is never a lineage identifier, source-disposition marker or Host compatibility selector.
- A mismatch between C1 ledger maximum and user_version blocks admission.
- Original lineage ledger and C1 lineage ledger must both match their own manifests and accepted baseline transition. No cross-ledger ordinal comparison is permitted.

## 8. Acceptance matrix (design requirements; not executed)

- Empty recognized database -> exact `NO_LEGACY_SOURCE`, one ordinal-1 ledger row, no source objects/active graph.
- Exact legacy snapshot baseline -> exact `LEGACY_IMPORT_DEFERRED`, source rows unchanged, no active graph creation.
- Exact original v1-only baseline -> only manifest-declared outcome; no v2 import; source disposition derived from retained source inventory.
- Original v2/v5/v6, unknown release history, mixed or partial schema -> blocked.
- Missing/extra source table, column, index, trigger, view or altered SQL -> blocked.
- Every SQLite storage class, including REAL bit patterns, BLOB, NULL and non-ASCII TEXT -> deterministic inventory digest.
- Empty source tables included in inventory.
- Source changes between read-only inventory and BEGIN IMMEDIATE revalidation -> abort.
- Wrong manifest/checksum/baseline/predecessor -> abort.
- Duplicate lineage/disposition singleton, ledger gap, duplicate artifact, wrong user_version -> blocked.
- Trigger update/delete attempts -> rejected.
- FK violation, quick_check failure, malformed timestamp, non-UTF-8 TEXT -> blocked.
- Crash before/after each DDL/insert/PRAGMA/COMMIT boundary -> prior exact baseline, exact committed bootstrap or RECOVERY_BLOCKED; never partially serving.
- Online Backup/restore/restart/Host fence and rollback compatibility tests -> required before deployment acceptance.
- No deferred source row creates an active Task, TaskRevision, conflict, event, transaction group or projection.

## 9. Cross-document binding and closure boundary

This document is authoritative for C1 ordinal-1 physical design. The following documents must reference it:
- F08/F20: ordinal-1 physical tables, transaction and recovery contract;
- C1 LA-01 migration materialization: LA-01 is ordinal 3, after ordinal-2 core schema baseline;
- M2.9.2: C1 ledger is separate from original `schema_migrations`;
- M2.10.7: MigrationRunner selects exact C1 manifest and dispatches ordinals 1, 2 and 3 without `executescript()`;
- F17 and remaining technical closure queue: design closed, artifact/fingerprint/runtime evidence open;
- C05 cross-document audit: no conflicting ordinal reference remains.

Design closure does not materialize the actual migration SQL, raw-byte checksum, fixture-derived fingerprint or Windows installer evidence. Those remain open and must not be represented by placeholders or guessed values. Ordinal 2 core-schema design/materialization is a separate prerequisite before ordinal 3 LA-01. No runtime code, DDL, migration or test execution is claimed.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
