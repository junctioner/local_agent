# Fresh Core Schema v1 — Table and Constraint Alignment Candidate v1

- Workstream: WP01 / PR01 / C05
- Status: **AUTHOR-SIDE CANDIDATE — NOT ADOPTED; DDL FREEZE BLOCKED**
- Parent proposal: `WP01-PR01-FRESH-ONLY-MIGRATION-MANIFEST-CANDIDATE-v1.md`
- Controlling physical-schema source reviewed: `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
- Safety: fresh-only; no legacy import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled
- Changes made: design document only; no SQL, migration, runtime code, database, or test modified/executed

## 1. Result

This review identifies the exact logical table set for fresh-only Migration v1 and separates:
- structures that belong in the v1 core;
- legacy-only columns/behaviors that must not enter the new schema;
- adopted constraints that must be preserved;
- F02/F05-dependent details that cannot yet be frozen;
- cross-version foreign keys whose parent tables are created by later migrations.

**Fresh Core v1 logical table set:**

1. `schema_migrations`
2. `installation_metadata`
3. `tasks`
4. `task_revisions`
5. `task_conflicts`
6. `results`
7. `evidence`

This is the baseline table inventory from M2.9.2 §4, with all legacy snapshot tables and import-only structures excluded. It is not yet an executable DDL package: the blockers in §8 prevent a truthful final SQL/checksum/fingerprint.

## 2. Corrections to the five-migration manifest candidate

The prior manifest candidate §4.1 retained `host_import` in the proposed TaskRevision source allowlist because M2.9.6's event catalog lists it. That inference was too strong.

The C-03 alignment delta explicitly proposes `extension_request` only unless a separately approved non-legacy source is defined. The event catalog's vocabulary does not, by itself, establish a supported TaskRevision ingress adapter.

Therefore the corrected v1 position is:

- `legacy_migration`: excluded.
- `host_import`: unresolved; not admitted to the fresh-v1 CHECK unless and until its non-legacy adapter, request contract, and event mapping are explicitly defined.
- `extension_request`: the only currently evidenced active TaskRevision ingress source; candidate v1 CHECK may restrict to this value.
- If a valid Host-originated non-legacy ingress is later adopted, add it through a versioned schema/contract decision, not by leaving an undocumented permissive value in v1.

This correction supersedes the source-allowlist wording in the parent manifest candidate.

## 3. Table-by-table disposition

| Table | Fresh v1 | Disposition |
|---|---:|---|
| `schema_migrations` | Yes | Retain exact M2.9.2 ledger shape; no new columns proposed |
| `installation_metadata` | Yes | Retain; exact genesis/bootstrap values must align with M2.10.8 |
| `tasks` | Yes | Retain task anchor and deferred composite current-revision FK |
| `task_revisions` | Yes | Retain composite PK, immutable payload, full ContractVersion selector, adopted per-task digest uniqueness; apply F02/F05 conditions |
| `task_conflicts` | Yes | Retain conflict facts; remove legacy-only `legacy_conflict_key` |
| `results` | Yes | Retain source-aware immutable result record; attempt FK points to a parent created in later v3 |
| `evidence` | Yes | Retain immutable evidence metadata; optional FKs to result and attempt |
| `legacy_tasks` | No | Never create in fresh-only v1 |
| `legacy_task_conflicts` | No | Never create in fresh-only v1 |
| `legacy_task_results` | No | Never create in fresh-only v1 |
| Authorization/token/attempt/audit/projection/recovery tables | No | Later fresh-only migration versions, not v1 |

No legacy compatibility view, adapter, import marker, or historical row snapshot is part of the fresh schema.

## 4. Candidate table contracts

The following are the proposed v1 contracts at the logical/DDL level. They preserve existing adopted decisions and call out what remains conditional.

### 4.1 schema_migrations

Retain M2.9.2 §4.2:

- `version INTEGER PRIMARY KEY CHECK(version > 0)`
- `name TEXT NOT NULL UNIQUE`
- `checksum_sha256 TEXT NOT NULL CHECK(length(checksum_sha256)=64)`
- `applied_at_utc TEXT NOT NULL`
- `execution_ms INTEGER NOT NULL CHECK(execution_ms >= 0)`
- `source_schema TEXT NOT NULL`
- `STRICT`

The migration runner must validate lowercase hexadecimal checksum syntax in its manifest and ledger comparison; if a DDL-level lowercase-hex CHECK is added, it must be consistent across all schema versions and is a small DDL amendment, not a change to checksum semantics.

### 4.2 installation_metadata

Retain M2.9.2 §4.2:

- `key TEXT PRIMARY KEY`
- `value TEXT NOT NULL`
- `updated_at_utc TEXT NOT NULL`
- `STRICT`

Required keys currently named by M2.9.2: `installation_id`, `database_created_at_utc`, `last_event_sequence`, `last_event_hash`, `schema_format_version`, and `last_clean_shutdown_at_utc`.

The precise initialization value for event sequence/hash and the genesis profile must be sourced from the controlling M2.10.8 event-genesis contract. Do not synthesize a `host.session_started` event or any business fact merely to initialize metadata. Metadata key/value updates must obey the existing single-UoW rules.

### 4.3 tasks

Retain the M2.9.2 baseline shape:

- `task_id TEXT PRIMARY KEY`
- `current_revision INTEGER NOT NULL CHECK(current_revision > 0)`
- `created_at_utc TEXT NOT NULL`
- `updated_at_utc TEXT NOT NULL`
- deferred composite FK `(task_id,current_revision)` → `task_revisions(task_id,request_revision)`
- `STRICT`

The reciprocal deferred FK from `task_revisions.task_id` to `tasks.task_id` remains. The pair intentionally permits the first task anchor and its first revision to be inserted in one transaction; it does not permit either to commit without the other.

The schema does not add a task status column. Task state is represented by the later projection table and event stream.

### 4.4 task_revisions

Retain the owner-adopted and C-03 aligned shape:

- `task_id TEXT NOT NULL`
- `request_revision INTEGER NOT NULL CHECK(request_revision > 0)`
- `task_digest TEXT NOT NULL`
- `canonical_payload_json TEXT NOT NULL`
- `schema_version TEXT NOT NULL`
- `source_type TEXT NOT NULL`
- `created_at_utc TEXT NOT NULL`
- `PRIMARY KEY(task_id, request_revision)`
- `UNIQUE(task_id, task_digest)` — **owner-adopted; retain**
- deferred FK `task_id → tasks(task_id)`
- `STRICT`

Candidate checks and open conditions:

1. `task_digest` should be exactly 64 lowercase ASCII hex characters once the digest storage contract is frozen. This validates representation only; it does not decide the digest envelope.
2. `schema_version` is the complete case-sensitive ContractVersion selector. Do not add a separate digest-profile column. Unknown/partial/unmapped selectors fail closed in the application registry. A SQL CHECK over a finite selector set is deferred until registry evolution is specified.
3. `source_type` candidate CHECK is `extension_request` only, subject to explicit source contract closure. Do not include `legacy_migration` or an unimplemented `host_import`.
4. `canonical_payload_json` remains SQLite TEXT. The supported adapter must enforce the F05 exact byte round-trip invariant; a TEXT declaration alone is insufficient.
5. Do not add a digest profile column, persisted duplicate key, payload-derived index, or new TaskRevision field as a workaround for unresolved F02/F05.
6. Preserve immutable UPDATE/DELETE semantics with explicit trigger DDL in the final manifest.

The adopted `UNIQUE(task_id, task_digest)` is not the F02 duplicate detector. F02's candidate duplicate predicate remains pre-allocation exact tuple matching over TaskId, complete ContractVersion, and exact canonical payload bytes within the existing Write UoW. The digest uniqueness constraint remains a separate integrity defense.

### 4.5 task_conflicts

Retain the fresh conflict fact fields from M2.9.2:

- `conflict_id TEXT PRIMARY KEY`
- `task_id TEXT NOT NULL`
- `request_id TEXT`
- `existing_digest TEXT NOT NULL`
- `incoming_digest TEXT NOT NULL`
- `detected_at_utc TEXT NOT NULL`
- `reason_code TEXT NOT NULL`
- FK `task_id → tasks(task_id)`
- `STRICT`

Remove `legacy_conflict_key TEXT UNIQUE`. It exists solely to retain the old TaskStore conflict key during import and has no fresh-only semantic purpose. No replacement legacy identifier column is proposed.

Both digest fields should have the common lowercase 64-character SHA-256 storage-format CHECK once the relevant digest contract is frozen. This is representation validation, not a statement that conflict digests and TaskRevision digests share the same semantic profile.

### 4.6 results

Retain the M2.9.2 v1 baseline result structure and source safety checks:

- `result_id TEXT PRIMARY KEY`
- `task_id TEXT NOT NULL`
- nullable `execution_attempt_id TEXT`
- `source_type` allowlist: `host_internal`, `mock`, `executor_observation`, `imported`, `unknown`
- `result_kind TEXT NOT NULL`
- `payload_json TEXT NOT NULL`
- `payload_digest TEXT NOT NULL`
- `execution_verified INTEGER NOT NULL CHECK IN (0,1)`
- `mock_only INTEGER NOT NULL CHECK IN (0,1)`
- `recorded_at_utc TEXT NOT NULL`
- FK task → `tasks`
- FK attempt → `execution_attempts` (parent table created in later v3)
- CHECK: non-executor sources cannot set `execution_verified=1`
- CHECK: mock requires `mock_only=1`; non-mock requires `mock_only=0`
- CHECK: executor_observation requires non-null attempt
- CHECK: mock requires null attempt
- `STRICT`
- index `idx_results_task_recorded(task_id, recorded_at_utc)`

The later v5 guard must also verify that a non-null attempt belongs to the same task. The FK to a table created in v3 is an intentional cross-migration forward reference; no result writes are permitted until the entire migration chain reaches READY.

### 4.7 evidence

Retain M2.9.2 baseline shape:

- `evidence_id TEXT PRIMARY KEY`
- nullable `task_id`, `execution_attempt_id`, `result_id`
- `evidence_type TEXT NOT NULL`
- `source_type TEXT NOT NULL`
- `content_digest TEXT NOT NULL`
- nullable `storage_ref TEXT`
- `recorded_at_utc TEXT NOT NULL`
- FKs to `tasks`, `execution_attempts` (later v3), and `results`
- `STRICT`

The allowed `evidence_type` and `source_type` values must come from the authoritative event/evidence contract, not free-form SQL strings. If that contract has a finite closed allowlist, add exact CHECK constraints before DDL freeze. Evidence metadata is immutable; verification status belongs in the later evidence projection, not in the evidence row.

## 5. Index and FK dependency findings

### 5.1 TaskRevision index

The primary key `(task_id, request_revision)` already supports the F02 TaskId-prefix scan and exact revision read. M2.9.2's additional descending index over the same columns duplicates the leading key.

Candidate disposition:
- do not create `idx_task_revisions(task_id, request_revision DESC)` in v1;
- retain the composite primary key;
- add a separate history-list index only if a distinct list query contract and EXPLAIN QUERY PLAN evidence prove it useful;
- measure the F02 per-TaskId scan at a declared/observed maximum revision population before accepting the unbounded scan cost.

No maximum per-task revision count is currently established; do not invent one.

### 5.2 Cross-version FK references

The v1 `results.execution_attempt_id` and `evidence.execution_attempt_id` foreign keys refer to `execution_attempts`, which is created by fresh-only v3. This is intentional only if:

- SQLite 3.37.0 behavior is tested with the exact DDL and parent created later;
- no v1–v2 application service can write result/evidence rows before READY;
- the final migration-chain `foreign_key_check` succeeds;
- v3 creates the exact parent table and matching key before the Host write gate opens.

If the runtime test proves that this forward-reference approach creates unacceptable behavior, move the relevant FK/guard installation into v3/v5 without changing the logical contract. Do not weaken the FK.

### 5.3 Circular Task/TaskRevision FK

The deferred reciprocal relationship is retained. The first task and first revision must be inserted in one Write UoW and committed together. Tests must prove:
- valid task+revision pair commits;
- task without revision fails at commit;
- revision without task fails at commit;
- current_revision pointing to another task's revision fails;
- a duplicate F02 request does not insert another revision or advance current_revision.

## 6. Immutability trigger inventory required in v1

M2.9.2 prose requires immutable records but does not provide a complete executable trigger catalog for every v1 table. The final v1 manifest must explicitly define and inventory:

| Table | UPDATE | DELETE | Notes |
|---|---|---|---|
| `task_revisions` | Reject | Reject | Revision content immutable |
| `task_conflicts` | Reject | Reject | Conflict observation immutable |
| `results` | Reject | Reject | Verification status lives in projection |
| `evidence` | Reject | Reject | Verification status lives in projection |
| `schema_migrations` | Reject | Reject | Applied migration history immutable; exact migration-runner handling must not mutate rows |
| `installation_metadata` | Controlled | Controlled/Reject | Not a blanket immutable table: event cursor/genesis/installation fields have controlled transaction-specific updates; final per-key update policy must be specified |

For immutable tables, use exact named BEFORE UPDATE and BEFORE DELETE triggers that abort. Trigger names, SQL text, and expected catalog inventory must be version-controlled and asserted exactly by tests. Do not claim the triggers exist merely because the prose says they are required.

`tasks` is a mutable anchor only for the controlled `current_revision` pointer and timestamps under the Write UoW. Its allowed update columns and transaction invariants must be specified; it must not be exposed as an unrestricted generic update surface.

## 7. Fresh v1 creation order and empty-state invariants

Proposed order within one v1 `BEGIN IMMEDIATE` migration transaction:

1. Create `schema_migrations`.
2. Create `installation_metadata`.
3. Create `tasks` and `task_revisions` with their deferred reciprocal FKs.
4. Create `task_conflicts`.
5. Create `results` and `evidence` with the approved cross-version FK declarations.
6. Create required v1 indexes.
7. Create exact v1 immutability/guard triggers.
8. Insert only approved installation bootstrap metadata.
9. Insert the v1 ledger record and set `PRAGMA user_version=1`.
10. Validate exact schema inventory, constraints/triggers, `quick_check`, and `foreign_key_check` before commit or in the same controlled migration verification boundary.
11. Commit once.

At v1 completion:
- `tasks`, `task_revisions`, `task_conflicts`, `results`, and `evidence` contain zero business rows.
- No TaskRevision digest is fabricated.
- No TaskStore legacy tables or legacy snapshots exist.
- No audit business event, authorization, token, attempt, result, evidence, or projection row is synthesized.
- Only the approved migration ledger and installation metadata exist.

The precise ledger row insertion point must follow the migration transaction contract; the ledger itself is created by the v1 DDL and the v1 record is inserted in that same transaction.

## 8. Blocking issues before normative DDL freeze

| ID | Blocker | Why v1 cannot yet freeze |
|---|---|---|
| CORE-01 | F02 exact duplicate tuple and revision allocation | Need adopted duplicate semantics and final error mapping; digest uniqueness is separate |
| CORE-02 | TaskRevision digest profile/envelope | Storage format can be specified, but exact digest computation and selector registry remain open |
| CORE-03 | F05 TEXT adapter and supported SQLite/driver encoding policy | TEXT column alone cannot prove canonical UTF-8 bytes round-trip |
| CORE-04 | TaskRevision source allowlist | `extension_request` only is evidenced; `host_import` requires a real non-legacy adapter contract |
| CORE-05 | `schema_version` finite selector enforcement | Complete case-sensitive ContractVersion mapping and evolution rules must be closed |
| CORE-06 | Exact immutable trigger SQL/catalog | M2.9.2 prose is not a complete executable trigger manifest |
| CORE-07 | Evidence source/type allowlists | Must match the authoritative event/evidence vocabulary |
| CORE-08 | Cross-version FK behavior | Must be proven against SQLite 3.37.0 exact runtime and complete migration chain |
| CORE-09 | Installation genesis metadata | Must match M2.10.8's adopted genesis profile and startup lifecycle |
| CORE-10 | F02 scan bound/performance | No per-task revision ceiling exists; measure or adopt an explicit policy |

These are technical design closure items. No multi-person approval workflow is introduced. The project owner can adopt the design choices directly; no DDL freeze or implementation is implied by this candidate.

## 9. Explicit correction to parent manifest

Until CORE-04 is closed, the parent manifest's proposed `host_import` inclusion is superseded by this document's narrower position. The candidate source CHECK for fresh v1 is `extension_request` only. If a Host import adapter is later approved, it must be added through an explicit contract and schema-version decision.

The parent manifest's five logical migration responsibilities remain unchanged. This document only details the v1 core and corrects its source vocabulary and table-level constraints.

## 10. Conclusion

The v1 core table inventory is now explicit: seven tables, no legacy snapshots, no legacy import columns, and no fabricated business rows. The adopted TaskRevision digest uniqueness constraint is retained; the redundant descending TaskRevision index is excluded pending contrary query-plan evidence. The TaskRevision duplicate detector remains a pre-allocation exact tuple comparison, not a digest-only lookup.

However, this is not yet a frozen SQL deliverable. F02/F05, source vocabulary, schema selector enforcement, exact trigger inventory, genesis metadata, and runtime proof remain open. WP01 E1 remains NOT PASSED; WP03 remains blocked.

Safety remains unchanged: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled. No SQL, code, database, CI acceptance, or production behavior changed.
