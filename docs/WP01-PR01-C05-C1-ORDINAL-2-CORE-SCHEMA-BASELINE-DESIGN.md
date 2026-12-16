# WP01 PR01 — C1 Ordinal-2 Core Schema Baseline Design

- Status: **CORE SCHEMA BASELINE DESIGN CLOSED; EXACT SQL / CHECKSUM / FINGERPRINT / RUNTIME EVIDENCE OPEN**
- Date: 2026-12-16
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Stable artifact ID: `c1_0002_core_schema_baseline_v1`
- Predecessor: C1 ordinal 1 `c1_0001_lineage_bootstrap_v1`
- Successor: C1 ordinal 3 `c1_0003_process_creation_observation_v1` (LA-01)
- Normative sources: M2.9.2 §§3–9; M2.9.3; M2.9.6; M2.10.8 WP03; M2.8.2; C05-F02/F03/F06/F08/F20; C1 ordinal-1 bootstrap physical design.
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
- Execution: no DDL, SQL, migration, runtime code, database, tests or CI executed by this design.

## 1. Decision and scope

Ordinal 2 creates the complete new C1 application schema required by the Host's Task, Authorization, Attempt, EventStore, Projection, Result, Evidence and Recovery contracts. It creates **empty active business tables only**. It does not import, normalize, reinterpret, hash-convert or promote any legacy row.

The C1 core schema is based on the target physical model in M2.9.2 §§4–5, with explicit C05/C1 amendments below. M2.9.2 remains the source for the full column-level definitions unless this document explicitly supersedes a field or object. This document fixes the C1 object inventory, dependency order, empty-database initialization, legacy snapshot handling, integrity invariants and ordinal boundary.

C1 is a new lineage. It does not create or append to the original `schema_migrations` table, does not run original migration v1–v6, and does not preserve obsolete active-table layouts. The only migration ledger is `c1_migration_ledger` established by ordinal 1. `PRAGMA user_version` mirrors the active C1 ordinal.

## 2. Admission and source disposition

Ordinal 2 requires:
1. exact C1 ordinal-1 committed state and manifest binding;
2. exact C1 ordinal-1 ledger/checksum and post-bootstrap fingerprint;
3. complete inventory proving the exact `NO_LEGACY_SOURCE` disposition;
4. no recognized legacy source object or legacy source row;
5. WP11 old-runner fence, verified SQLite Online Backup, SQLite 3.37.0 or later and all F08/F20 preflight predicates;
6. no unresolved recovery, contradictory lineage, active graph or unknown schema object.

Disposition behavior:

| Ordinal-1 disposition | Ordinal-2 schema action | Host admission |
|---|---|---|
| `NO_LEGACY_SOURCE` | Create all new active tables empty | May proceed only after full postflight and ordinal-3/Host admission gates |
| `LEGACY_IMPORT_DEFERRED` | Ordinal 2 is not eligible; preserve the source and remain on ordinal-1 metadata-only lineage | `MAINTENANCE_DEFERRED`; no business services/UoWs, TaskRevision exact reads, predicate verification or business writes |
| Missing/unknown/mixed/partial/contradictory | No migration | `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED` |

No legacy table is renamed, copied, rewritten or normalized by ordinal 2. A deferred population does not receive the new active business schema in this migration sequence. No source row may create an active `tasks`, `task_revisions`, `task_conflicts`, `authorization_requests`, `execution_attempts`, event, transaction, projection, result, evidence or recovery row. No default or fabricated installation business event is inserted.

Ordinal 3 LA-01 is also restricted to the exact `NO_LEGACY_SOURCE` admission defined by its contract. A deferred population cannot reach either business-schema artifact. Any future import or schema transition requires a separate, versioned, all-or-nothing forward design and explicit admission contract; this document does not define or authorize it.

## 3. Exact C1 ordinal-2 object inventory

### 3.1 C1-owned tables created by ordinal 1 (not recreated)

- `c1_lineage_state`
- `c1_migration_ledger`
- `c1_source_inventory`
- `c1_source_disposition`
- `c1_source_disposition_history`

These remain owned by the ordinal-1 design. Ordinal 2 only appends its own ledger row and advances the C1 user_version mirror in the same transaction as the core schema.

### 3.2 New active application tables created by ordinal 2

Exactly 21 tables:

1. `installation_metadata`
2. `tasks`
3. `task_revisions`
4. `task_conflicts`
5. `authorization_requests`
6. `risk_notice_snapshots`
7. `confirmation_views`
8. `capability_tokens`
9. `execution_attempts`
10. `idempotency_keys`
11. `audit_transactions`
12. `audit_events`
13. `task_state_projection`
14. `authorization_state_projection`
15. `attempt_state_projection`
16. `result_state_projection`
17. `evidence_state_projection`
18. `results`
19. `evidence`
20. `recovery_sessions`
21. `recovery_observations`

Every table is SQLite `STRICT`. Column definitions, primary/unique keys, CHECK constraints and foreign keys are the M2.9.2 target definitions in §§4.2–4.7, with the explicit amendments in §4 of this document. Ordinal 2 never creates `schema_migrations` or `legacy_*` tables. Any recognized legacy source remains untouched on the ordinal-1 metadata-only lineage and blocks ordinal 2.

### 3.3 Index inventory

Create exactly the target indexes from M2.9.2 §§4.6–4.7 and §5.1, omitting any index already supplied by a primary-key/unique constraint:
- `idx_task_revisions_task_revision_desc` on `task_revisions(task_id, request_revision DESC)`;
- `idx_authorization_requests_task_created` on `authorization_requests(task_id, created_at_utc)`;
- `idx_capability_tokens_state_expiry` on `capability_tokens(token_state, expires_at_utc)`;
- `idx_execution_attempts_task_no` on `execution_attempts(task_id, attempt_no)`;
- `idx_execution_attempts_authorization` on `execution_attempts(authorization_request_id)`;
- `idx_idempotency_keys_task_created` on `idempotency_keys(task_id, created_at_utc)`;
- `idx_audit_events_task_sequence` on `audit_events(task_id, sequence_no)`;
- `idx_audit_events_auth_sequence` on `audit_events(authorization_request_id, sequence_no)`;
- `idx_audit_events_attempt_sequence` on `audit_events(execution_attempt_id, sequence_no)`;
- `idx_audit_events_type_sequence` on `audit_events(event_type, sequence_no)`;
- `idx_results_task_recorded` on `results(task_id, recorded_at_utc)`;
- `idx_evidence_attempt_recorded` on `evidence(execution_attempt_id, recorded_at_utc)`;
- `idx_recovery_observations_session_recorded` on `recovery_observations(recovery_session_id, recorded_at_utc)`.

The unique `audit_events(sequence_no)`, transaction ordinal, revision digest, token hash, attempt token, task attempt number, idempotency scope and other unique constraints remain inline/constraint-backed; no redundant second index is created. No speculative index is allowed. Any change requires a new immutable artifact.

### 3.4 Trigger inventory

The exact ordinal-2 trigger inventory is:
- `tasks_identity_immutable`, `tasks_no_delete`;
- `task_revisions_no_update`, `task_revisions_no_delete`;
- `task_conflicts_no_update`, `task_conflicts_no_delete`;
- `authorization_requests_no_update`, `authorization_requests_no_delete`;
- `risk_notice_snapshots_no_update`, `risk_notice_snapshots_no_delete`;
- `confirmation_views_no_update`, `confirmation_views_no_delete`;
- `capability_tokens_identity_immutable`, `capability_tokens_transition_guard`, `capability_tokens_no_delete`;
- `execution_attempts_no_update`, `execution_attempts_no_delete`;
- `idempotency_keys_no_update`, `idempotency_keys_no_delete`;
- `audit_events_no_update`, `audit_events_no_delete`;
- `audit_transactions_no_update`, `audit_transactions_no_delete`;
- `results_no_update`, `results_no_delete`;
- `evidence_no_update`, `evidence_no_delete`;
- `recovery_observations_no_update`, `recovery_observations_no_delete`;
- `installation_metadata_hash_profile_no_update`, `installation_metadata_hash_profile_no_delete`.

Immutable records are append-only. Task rows may update only the current-revision pointer and update timestamp; task identity and creation time are immutable, and task deletion is forbidden. Authorization request identity and creation/expiry facts are immutable; lifecycle state remains event-derived. Capability-token updates are restricted to the allowed state/consumed-time transition; identity, hash, authorization, task/resource digest, policy and issued/expiry facts never change. Projection rows are mutable derived state and are not append-only. `tasks` may update only its current-revision pointer and update timestamp under the Task aggregate UoW; task identity and creation time are immutable. `recovery_sessions` may update only its controlled recovery lifecycle fields. Recovery-session identity/trigger/start-time facts are immutable; only controlled lifecycle fields may change. Installation metadata keys are immutable and no metadata row may be deleted. Installation metadata event-head values are updated only by EventStore within the same event UoW; hash-profile range keys are insert-only.

Trigger SQL text, names, table bindings and exact count are part of the post-schema fingerprint. UPDATE/DELETE protections do not imply protection against a local administrator who can replace the entire database; threat model remains unchanged.

## 4. C1-specific schema amendments to M2.9.2

### 4.1 TaskRevision ContractVersion

`task_revisions.schema_version` stores the exact opaque C-03/F01 registry key, not a decomposed or guessed version:
`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.

The key resolves only through exact immutable registry lookup. Unknown key fails closed. The persisted `task_digest` remains the C-01 four-member JCS envelope digest; the unique constraint is `UNIQUE(task_id, task_digest)`. F02 exact duplicate identity, immutable-row and single-`BEGIN IMMEDIATE` write algorithm apply unchanged. A duplicate exact match is a no-op and creates no new revision, conflict, event or projection.

### 4.2 Task and TaskRevision relationship

Retain the deferred composite relationship from `tasks(task_id, current_revision)` to `task_revisions(task_id, request_revision)`, and the deferred reverse FK from TaskRevision to Task. Both are deferred because each new aggregate is established within one UoW. The database may never commit a Task without its referenced revision or a revision without its Task. New Task and revision insertion, current_revision update, event append and task projection update are one business UoW.

### 4.3 TaskConflict

Use the new conflict identity and digest fields from M2.9.2. The obsolete `legacy_conflict_key` compatibility field is removed from the C1 active table: C1 does not import legacy conflict rows. A future separately approved import must preserve legacy conflict facts in source snapshots and may define a separate provenance mapping; it may not overload the active conflict identity.

### 4.4 Event envelope and Launch read-set

The `audit_events` and `audit_transactions` columns follow M2.9.2 §§4.6 and M2.10.8 WP03. Enforce the following additional row-shape invariant: `request_revision` is NULL exactly when `task_id` is NULL; when both are present, the composite FK must resolve. No event can carry a revision without a task.

The C1 ordinal-2 `audit_transactions` table does **not** contain `process_creation_observation_sequence`. That nullable FK is added only by LA-01 ordinal 3. The current Launch predicate read set remains F03: Evidence, Attempt, Task, authoritative event ledger, ledger head/hash metadata, transaction-group metadata and one same-snapshot RO-UoW. It does not gain TaskRevision, binding or Projection-cursor reads.

### 4.5 EventStore genesis and metadata seed

Ordinal 2 seeds `installation_metadata` with exactly the required initial records:
- `installation_id`: newly generated random installation ID;
- `database_created_at_utc`: ordinal-2 initialization time;
- `last_event_sequence`: `0`;
- `last_event_hash`: the fixed M2.10.8 genesis hash;
- `genesis_version`: `clea-audit-genesis-v1`;
- `canonicalization_version`: `clea-event-jcs-v1`;
- `hash_algorithm_version`: `clea-event-hash-v1`;
- `audit_hash_profile_range:0000000000000000001`: the exact JCS profile object for sequence 1 and the two versions above;
- `schema_format_version`: exact ASCII value `c1/<lineage_id>/2`.

Genesis hash is the M2.10.8 fixed value:
`6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`.

The profile key/value format and insert-only semantics are exactly M2.10.8 §5.4. No genesis event row is inserted. No event, task, authorization, attempt, result, evidence or projection row is seeded. The event sequence starts at 1 on the first real Host event.

## 5. Foreign-key and dependency graph

All foreign keys use RESTRICT/NO ACTION semantics; no `ON DELETE CASCADE` is permitted for authoritative records. Foreign keys are enabled and verified on every connection before transactions.

Creation order is dependency-aware, but all DDL is committed in one ordinal-2 transaction:
1. `installation_metadata`;
2. `tasks` and `task_revisions` (mutually deferred composite FK);
3. `task_conflicts`;
4. `authorization_requests`, `risk_notice_snapshots`, `confirmation_views`;
5. `capability_tokens`, `execution_attempts`, `idempotency_keys`;
6. `audit_transactions`, `audit_events`;
7. `results`, `evidence`;
8. `task_state_projection`, `authorization_state_projection`, `attempt_state_projection`, `result_state_projection`, `evidence_state_projection`;
9. `recovery_sessions`, `recovery_observations`;
10. indexes and triggers.

All parent tables exist before child references are validated. Empty active tables contain no business rows. `PRAGMA foreign_key_check` must return zero rows after creation and on fresh-connection postflight.

## 6. Legacy source boundary

Ordinal 2 accepts only `NO_LEGACY_SOURCE`. It does not rename or otherwise mutate legacy source tables because any recognized legacy source makes the database ineligible for this artifact. The C1 ordinal-1 inventory and source disposition remain unchanged. A database classified `LEGACY_IMPORT_DEFERRED` remains on the metadata-only lineage and cannot receive the active business schema through ordinal 2 or LA-01 ordinal 3.

This is intentional: the new C1 schema is not a legacy-table compatibility layer. A future separately versioned import/transition design must define its own source preservation, exact provenance and all-or-nothing admission contract. No such import is authorized here.

## 7. Ordinal-2 atomic materialization protocol

### Phase A — read-only preflight

1. Verify WP11 old-runner fence, exact Host release manifest and supported SQLite runtime.
2. Verify a complete Online Backup and its digest, quick_check and integrity metadata.
3. Verify exact C1 ordinal-1 manifest, lineage state, ordinal-1 ledger, `user_version=1`, baseline fingerprint and source disposition.
4. Recompute the full schema/source inventory and compare with ordinal-1 persisted inventory.
5. Confirm no active business graph rows exist and no unresolved recovery marker.
6. Resolve exact legacy source-to-snapshot rename map, if disposition is deferred.
7. Verify every source FK/trigger/index/view dependency affected by rename is explicitly covered by the manifest.

Any unknown or incomplete predicate blocks before DDL.

### Phase B — one controlled transaction

Using one migration connection with required PRAGMAs and a single `BEGIN IMMEDIATE`:
1. Re-read and revalidate ordinal-1 predecessor, manifest, source inventory, baseline fingerprint, source disposition and `user_version=1`.
2. Create the exact 21 STRICT active tables in §3.2 using the C1-amended M2.9.2 definitions in §4.
3. Create exactly the indexes and triggers in §§3.3–3.4.
4. Insert only the required `installation_metadata` seed records in §4.5.
5. Verify all table definitions, STRICT flags, columns, primary/unique keys, CHECKs, foreign keys, indexes and triggers.
6. Verify all active business tables are empty; verify no active graph row was imported or synthesized.
7. Verify C1 source disposition remains exactly `NO_LEGACY_SOURCE` and ordinal-1 source inventory remains empty and unchanged.
8. Run `PRAGMA foreign_key_check` (zero rows) and `PRAGMA quick_check` (exactly `ok`).
9. Compute the exact post-schema fingerprint, append C1 ordinal-2 ledger record with exact artifact/checksum/predecessor/pre/post fingerprints, set `PRAGMA user_version=2`, and verify both within the transaction.
10. COMMIT once.

No `executescript()`; no external process, filesystem side effect, network, Host pointer switch or UI operation inside the transaction. All DDL, renames, seed metadata, ledger row and user_version change are atomic.

### Phase C — fresh read-only postflight

Open a new read-only connection after closing the migration connection. Verify:
- C1 ordinals 1 and 2 are contiguous and exact;
- exact manifest/artifact/checksum/predecessor binding;
- `PRAGMA user_version=2` equals C1 ledger max ordinal;
- exactly 21 active application tables exist, all STRICT;
- exact index/trigger/FK/column/check inventory matches;
- all active business tables are empty;
- installation metadata contains exact genesis/profile records and no genesis event row;
- source disposition and source inventory remain exact;
- no legacy source object exists and the source inventory remains empty and unchanged;
- `foreign_key_check` and `quick_check` pass;
- post-schema fingerprint matches the ledger and manifest.

Only `NO_LEGACY_SOURCE` may be considered for ordinal 3 LA-01 and subsequent normal admission. `LEGACY_IMPORT_DEFERRED` remains maintenance-only.

## 8. Failure and recovery

| Condition | Classification | Required action |
|---|---|---|
| Preflight fails | `MIGRATION_BLOCKED` | No DDL; preserve source and backup |
| Failure before BEGIN | `MIGRATION_BLOCKED` | No mutation |
| Confirmed transaction rollback | `MIGRATION_BLOCKED` | Verify exact ordinal-1 state; no automatic retry |
| COMMIT outcome uncertain | `RECOVERY_BLOCKED` until reconciled | Fresh read-only reconciliation; no blind retry |
| Exact ordinal-2 ledger, schema fingerprint, metadata seed, source mapping and user_version | `CONFIRMED_COMMITTED` | Continue normal admission only if disposition permits |
| Exact ordinal-1 schema with no ordinal-2 objects/ledger and unchanged source | `CONFIRMED_NOT_COMMITTED` | New controlled attempt only after full preflight |
| Partial tables/indexes/triggers, mixed objects, missing metadata, source mutation, ledger/version mismatch | `RECOVERY_BLOCKED` | Preserve evidence; no auto-repair, synthetic ledger or downgrade |

A recovery operation never fabricates a ledger row, deletes an unexpected table, reconstructs a missing event, imports a source row or changes source disposition. Backup restore remains a separate quiesced operation with full validation and an explicit path switch.

## 9. Acceptance matrix (design requirements; not executed)

- Fresh recognized database after ordinal 1 + `NO_LEGACY_SOURCE`: 21 exact STRICT active tables, all empty, genesis metadata exact, ordinal 2 ledger and user_version=2.
- Exact `LEGACY_IMPORT_DEFERRED` baseline: ordinal 2 rejected before DDL; source tables and metadata-only lineage unchanged; Host remains maintenance-only.
- Any recognized legacy source table, including partial or already-renamed snapshot objects, blocks ordinal 2 before DDL.
- Unknown/partial/contradictory source baseline or unknown object: blocked before DDL.
- No `schema_migrations` or original v1–v6 migration applied or mutated.
- No active Task/TaskRevision/Conflict/Auth/Attempt/Event/Transaction/Projection/Result/Evidence/Recovery row synthesized.
- Task/TaskRevision mutual deferred FK, exact revision digest uniqueness and F02 no-op duplicate behavior.
- ContractVersion exact registry key accepted; aliases, parsing, unknown key and fallback rejected.
- Event hash genesis, profile metadata, event sequence/head initialization and M2.10.8 golden vector.
- Every audit event and transaction UPDATE/DELETE rejected.
- Immutable records reject UPDATE/DELETE; token state transitions accept only allowed state/time changes; projections remain rebuildable.
- All foreign keys, CHECKs, STRICT flags, indexes and trigger definitions exactly match manifest.
- SQLite 3.37.0, PRAGMA behavior, quick_check, foreign_key_check and online backup/restore tested.
- Crash/fault injection at each DDL, rename, seed, ledger, user_version and COMMIT boundary.
- Fresh-connection postflight catches missing/extra/altered objects, source drift and tampered metadata.

## 10. Cross-document binding and closure boundary

This document is authoritative for C1 ordinal-2 Core Schema Baseline design. It supersedes any suggestion that LA-01 itself is ordinal 2. The reconciled sequence is:
1. `c1_0001_lineage_bootstrap_v1`;
2. `c1_0002_core_schema_baseline_v1`;
3. `c1_0003_process_creation_observation_v1` (LA-01).

Required synchronization:
- F08/F20: ordinal-2 empty active schema and ordinal-2 `NO_LEGACY_SOURCE` admission and deferred-population block;
- M2.9.2: C1 new schema supersedes original v1-v6 migration path; C1 ledger remains separate;
- M2.10.7: exact C1 ordinal dispatch, no `executescript()`, fresh postflight;
- M2.10.8/M2.9.6: EventStore, genesis metadata, transaction and hash invariants;
- M2.9.3: UoW/repository ownership and F02 TaskRevision transaction behavior;
- LA-01 contract and materialization: ordinal 3 only; `audit_transactions.process_creation_observation_sequence` introduced by ordinal 3;
- F17, queue and C05 audit: same sequence and closure boundary.

Design closure does not materialize SQL bytes, checksums, manifest digest, pre/post fingerprints, exact trigger SQL, fixtures or Windows/SQLite runtime evidence. Those remain open engineering artifacts/evidence. No implementation authorization gate, independent reviewer or multi-role approval is introduced. Engineering acceptance gates remain mandatory.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.



## 11. Statement-level materialization binding — 2026-12-16

The ordered statement catalog is frozen in `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`. It fixes the order and count of 21 STRICT table definitions, 13 explicit indexes, 34 triggers, nine installation/genesis metadata seed rows, in-transaction validation and C1 ordinal-2 ledger/user_version finalization. It also fixes the FK dependency map and the no-legacy/no-business-row boundary.

The statement specification is not executable SQL and does not materialize artifact bytes or checksums. Exact DDL SQL, raw checksum, manifest digest, fixture fingerprints and SQLite 3.37.0 execution evidence remain open.


The linked statement specification now freezes exactly 79 mutating statements with stable IDs S001–S079: 21 table DDL, 13 index DDL, 34 trigger DDL, nine individual metadata INSERTs, one C1 ledger INSERT and one `PRAGMA user_version=2`. Read-only postcondition queries are a separately versioned runner contract.

## 12. Baseline fingerprint and fixture binding — 2026-12-16

The normative fingerprint and fixture contract is `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`. It defines the provenance of the ordinal-1 positive fixture, the pre-migration source/schema fingerprint, the ordinal-2 post-schema/data fingerprint, exact storage-class-aware source inventory, and the separation of raw file checksums from semantic fingerprints. The exact canonical byte profile, fixture/checksum, actual fingerprints, executable implementation and SQLite 3.37.0 evidence remain open. No generated or executed artifact is implied by this binding.


## 13. S078 parameterization and fingerprint self-reference correction — 2026-12-16

The exact ordinal-2 ledger insertion is a fixed prepared statement with eleven positional parameters in C1 ledger column order; the SQL artifact contains placeholders, never its own checksum, fingerprint or Manifest digest as interpolated literals. The ordinal-2 post-fingerprint hashes the ledger's stable identity fields only and excludes exactly pre_fingerprint_sha256, post_fingerprint_sha256, manifest_digest_sha256 and applied_at_utc. These excluded fields are independently verified, not ignored. This removes the checksum/Manifest/fingerprint circular dependency while preserving the exact ledger invariants. Normative detail is in the statement materialization specification, fingerprint contract and materialization acceptance contract.
