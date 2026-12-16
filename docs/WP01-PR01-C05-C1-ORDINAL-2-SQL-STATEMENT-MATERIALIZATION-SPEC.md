# WP01 PR01 — C1 Ordinal-2 SQL Statement Materialization Specification

- Status: **STATEMENT-LEVEL MATERIALIZATION SPEC CLOSED; SQL BYTES NOT GENERATED**
- Date: 2026-12-16
- Stable artifact: `c1_0002_core_schema_baseline_v1`
- Predecessor: `c1_0001_lineage_bootstrap_v1`
- Successor: `c1_0003_process_creation_observation_v1` (LA-01)
- Normative schema: `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`
- Execution state: design-only; no SQL/DDL file, database, migration or test generated or executed.

## 1. Purpose and hard boundary

This document freezes the statement inventory and execution order for later materialization of C1 ordinal 2. It is not executable SQL, a migration artifact, a checksum declaration or runtime implementation.

The artifact is eligible only for an exact C1 ordinal-1 predecessor and `NO_LEGACY_SOURCE`. A deferred, unknown, mixed, partial or contradictory source population is rejected before the first DDL statement. No original v1-v6 migration is executed. C1 uses `c1_migration_ledger`, not `schema_migrations`.

The artifact must be emitted as an immutable statement sequence and each statement executed individually by MigrationRunner. `executescript()`, implicit transaction wrappers, dynamic SQL derived from database contents, runtime schema guessing and SQL concatenation are prohibited.

## 2. Connection and transaction envelope

Before `BEGIN IMMEDIATE`, the runner must configure and verify the accepted SQLite runtime, UTF-8 database encoding, `foreign_keys=ON`, `trusted_schema=OFF`, `recursive_triggers=ON`, required WAL mode, `synchronous=FULL` and bounded busy timeout. A PRAGMA that cannot be verified blocks the migration.

One and only one ordinal-2 write transaction contains:
- all 21 table-creation statements;
- all 13 explicit index-creation statements;
- all 34 trigger-creation statements;
- the exact installation/genesis metadata seed rows;
- post-DDL structural and empty-active-graph checks;
- C1 ordinal-2 ledger insertion;
- `PRAGMA user_version=2`.

The immutable migration artifact contains exactly **79 mutating SQL/PRAGMA statements**: S001–S021 (21 tables), S022–S034 (13 indexes), S035–S068 (34 triggers), S069–S077 (nine separate metadata INSERTs), S078 (one C1 ordinal-2 ledger INSERT), and S079 (`PRAGMA user_version=2`). The statement ID is stable and the statement ordinal is the execution order. Read-only validation queries are a separately versioned MigrationRunner postcondition set; they are not hidden or interleaved artifact statements. The transaction is committed once. Fresh read-only postflight is performed after closing the migration connection. No external operation occurs inside the SQLite transaction.

## 3. Ordered statement catalog

Each item below is one independently executed statement. The later SQL artifact must freeze the exact bytes, statement order and statement count; this specification does not include SQL text.

### Group A — 21 STRICT table definitions

Create in this exact order. Statement IDs S001–S021 correspond one-to-one with this list:

1. `installation_metadata` — M2.9.2 §4.2; key/value/updated timestamp.
2. `tasks` — M2.9.2 §4.3; task identity/current revision/timestamps; deferred composite FK to TaskRevision.
3. `task_revisions` — M2.9.2 §4.3 amended by C-01/C-03/F01/F02; composite PK, task-scoped digest uniqueness, opaque ContractVersion selector, immutable payload envelope; deferred FK to Task.
4. `task_conflicts` — M2.9.2 §4.4 amended by C1 §4.3; new conflict identity, task/request association, existing/incoming digest, reason and detection time; no legacy conflict-key compatibility field.
5. `authorization_requests` — M2.9.2 §4.4; immutable authorization request identity and TaskRevision association.
6. `risk_notice_snapshots` — M2.9.2 §4.4; immutable Host-rendered risk snapshot and digest, unique per authorization/challenge.
7. `confirmation_views` — M2.9.2 §4.4; immutable Host-rendered confirmation view and digest, unique per authorization/challenge, optional source risk snapshot FK.
8. `capability_tokens` — M2.9.2 §4.5; unique token/hash/authorization association, state and consumed-time CHECK; no plaintext secret.
9. `execution_attempts` — M2.9.2 §4.5; unique attempt identity, TaskRevision/auth/token associations, previous-attempt self-reference and task attempt number uniqueness.
10. `idempotency_keys` — M2.9.2 §4.5; installation/key/scope digests and unique attempt association.
11. `audit_transactions` — M2.9.2 §4.6; transaction purpose, expected event count, first/last sequence and recorded time; **no LA-01 observation sequence column yet**.
12. `audit_events` — M2.9.2 §4.6 amended by C1 §4.4; unique event/sequence/transaction ordinal, typed event envelope, optional task/revision/auth/attempt associations, hash-chain fields, paired-null task/revision CHECK.
13. `results` — M2.9.2 §4.7; result source classification, task/optional attempt, canonical payload/digest and execution/mock CHECKs.
14. `evidence` — M2.9.2 §4.7; metadata-only evidence identity, optional task/attempt/result links, content digest, nullable storage reference.
15. `task_state_projection` — M2.9.2 §4.7; mutable task projection tied to exact revision and last event.
16. `authorization_state_projection` — M2.9.2 §4.7; mutable authorization/token projection tied to last event.
17. `attempt_state_projection` — M2.9.2 §4.7; mutable attempt projection tied to last event.
18. `result_state_projection` — M2.9.2 §4.7; mutable result verification projection tied to result and last event.
19. `evidence_state_projection` — M2.9.2 §4.7; mutable evidence verification projection tied to evidence and last event.
20. `recovery_sessions` — M2.9.2 §4.7; recovery-session identity, host session, trigger, lifecycle and classification digest.
21. `recovery_observations` — M2.9.2 §4.7; append-only observation associated with recovery session and optional task/attempt/evidence.

All 21 are STRICT. No table may be omitted, split into a later C1 migration or created with a weaker CHECK/FK/nullability contract. Exact column order and types follow the cited normative DDL, subject only to the explicit C1 amendments.

### Group B — 13 explicit indexes

Create in this exact order. Statement IDs S022–S034 correspond one-to-one with this list:
1. `idx_task_revisions_task_revision_desc` — `task_revisions(task_id, request_revision DESC)`.
2. `idx_authorization_requests_task_created` — `authorization_requests(task_id, created_at_utc)`.
3. `idx_capability_tokens_state_expiry` — `capability_tokens(token_state, expires_at_utc)`.
4. `idx_execution_attempts_task_no` — `execution_attempts(task_id, attempt_no)`.
5. `idx_execution_attempts_authorization` — `execution_attempts(authorization_request_id)`.
6. `idx_idempotency_keys_task_created` — `idempotency_keys(task_id, created_at_utc)`.
7. `idx_audit_events_task_sequence` — `audit_events(task_id, sequence_no)`.
8. `idx_audit_events_auth_sequence` — `audit_events(authorization_request_id, sequence_no)`.
9. `idx_audit_events_attempt_sequence` — `audit_events(execution_attempt_id, sequence_no)`.
10. `idx_audit_events_type_sequence` — `audit_events(event_type, sequence_no)`.
11. `idx_results_task_recorded` — `results(task_id, recorded_at_utc)`.
12. `idx_evidence_attempt_recorded` — `evidence(execution_attempt_id, recorded_at_utc)`.
13. `idx_recovery_observations_session_recorded` — `recovery_observations(recovery_session_id, recorded_at_utc)`.

Do not create a duplicate explicit index for a PK/UNIQUE constraint, especially `audit_events(sequence_no)`. SQLite autoindexes are included in the exact post-schema fingerprint but are not counted as these 13 explicit indexes.

### Group C — 34 trigger definitions

Create in this exact order, each as its own statement. Statement IDs S035–S068 correspond one-to-one with the numbered trigger list:

1–2. `tasks_identity_immutable`, `tasks_no_delete`.
3–4. `task_revisions_no_update`, `task_revisions_no_delete`.
5–6. `task_conflicts_no_update`, `task_conflicts_no_delete`.
7–8. `authorization_requests_no_update`, `authorization_requests_no_delete`.
9–10. `risk_notice_snapshots_no_update`, `risk_notice_snapshots_no_delete`.
11–12. `confirmation_views_no_update`, `confirmation_views_no_delete`.
13–15. `capability_tokens_identity_immutable`, `capability_tokens_transition_guard`, `capability_tokens_no_delete`.
16–17. `execution_attempts_no_update`, `execution_attempts_no_delete`.
18–19. `idempotency_keys_no_update`, `idempotency_keys_no_delete`.
20–21. `audit_events_no_update`, `audit_events_no_delete`.
22–23. `audit_transactions_no_update`, `audit_transactions_no_delete`.
24–25. `results_no_update`, `results_no_delete`.
26–27. `evidence_no_update`, `evidence_no_delete`.
28–29. `recovery_observations_no_update`, `recovery_observations_no_delete`.
30–31. `recovery_sessions_identity_immutable`, `recovery_sessions_no_delete`.
32–34. `installation_metadata_key_immutable`, `installation_metadata_no_delete`, `installation_metadata_hash_profile_no_update`.

Trigger semantics:
- immutable-record guards abort every UPDATE/DELETE;
- task identity guard prevents changes to `task_id` and `created_at_utc`; only current revision and updated timestamp may change through Task UoW;
- token identity guard prevents changes to all identity/issuance/digest facts; transition guard permits only `ISSUED → CONSUMED|EXPIRED|REVOKED` with exact `consumed_at_utc` consistency; no terminal transition/reuse;
- hash-profile guards apply only to `audit_hash_profile_range:%` metadata rows; profiles are insert-only;
- audit event/transaction append-only guards are the exact M2.9.2 behavior;
- projections remain mutable derived records; they are not made append-only by these guards.

The exact trigger SQL, WHEN predicates, RAISE behavior and names are frozen only in the eventual SQL artifact. Trigger count and SQL text are fingerprinted.

### Group D — installation/genesis metadata seed

Insert exactly these nine key/value records into `installation_metadata`, each with the same ordinal-2 UTC initialization timestamp. Each row is a separate INSERT statement, in the listed order, with statement IDs S069–S077; no multi-row INSERT is used:
1. `installation_id` — fresh cryptographically random installation identifier.
2. `database_created_at_utc` — exact initialization timestamp.
3. `last_event_sequence` — text value `0`.
4. `last_event_hash` — fixed M2.10.8 genesis hash `6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`.
5. `genesis_version` — `clea-audit-genesis-v1`.
6. `canonicalization_version` — `clea-event-jcs-v1`.
7. `hash_algorithm_version` — `clea-event-hash-v1`.
8. `audit_hash_profile_range:0000000000000000001` — exact JCS JSON profile for start_sequence 1 and the two versions above.
9. `schema_format_version` — exact ASCII value `c1/<lineage_id>/2`.

Do not seed `last_clean_shutdown_at_utc`; no clean shutdown has yet occurred. Do not seed a genesis event, audit transaction, task, TaskRevision, authorization, token, attempt, idempotency key, projection, result, evidence or recovery record. No other installation metadata key is permitted without a new design decision.

### Group E — in-transaction validation and ledger finalization

Execute individual read/check statements to verify:
- exact 21 STRICT tables, 13 explicit indexes, 34 triggers and expected SQLite autoindexes;
- all exact column, PK, UNIQUE, CHECK and FK inventories;
- zero active business rows across all 20 business tables (installation_metadata is the only seeded active table);
- exact nine metadata records and EventStore genesis/profile values;
- exact C1 ordinal-1 predecessor and unchanged `NO_LEGACY_SOURCE` source inventory;
- `PRAGMA foreign_key_check` returns zero rows;
- `PRAGMA quick_check` returns exactly `ok`;
- computed post-schema fingerprint matches the frozen manifest descriptor.

Only then execute S078 as one fixed prepared INSERT statement with exactly eleven positional parameters, bound in the C1 ledger column order:
1. `lineage_id`;
2. integer ordinal `2`;
3. artifact ID `c1_0002_core_schema_baseline_v1`;
4. exact raw-byte SQL artifact SHA-256;
5. integer predecessor ordinal `1`;
6. predecessor artifact ID `c1_0001_lineage_bootstrap_v1`;
7. exact ordinal-1 artifact SHA-256;
8. exact admitted ordinal-1 pre-fingerprint SHA-256;
9. exact expected ordinal-2 post-fingerprint SHA-256;
10. one canonical UTC application timestamp generated for this run;
11. exact source-controlled Manifest digest SHA-256.

The SQL artifact contains only fixed positional placeholders for these values; no checksum, fingerprint, timestamp, lineage identifier or Manifest digest is interpolated into SQL text. The statement text and placeholder order are immutable and included in the raw artifact checksum. The bound values are validated against the already admitted fixture, frozen artifact and Manifest before execution. Execute S079: set `PRAGMA user_version=2`. Read back both ledger and PRAGMA and require exact agreement before COMMIT.

**Self-reference/cycle rule:** the ordinal-2 post-fingerprint MUST include the ordinal-2 ledger's stable identity fields (lineage, ordinal, artifact ID/checksum and predecessor identity/checksum), but MUST exclude exactly its `pre_fingerprint_sha256`, `post_fingerprint_sha256`, `manifest_digest_sha256` and `applied_at_utc` fields from the hashed ledger projection. Those four fields are independently validated against the admitted pre-fingerprint, expected post-fingerprint, exact Manifest bytes/digest and run timestamp format/value. The SQL artifact checksum is computable because S078 contains placeholders, not its own checksum. The Manifest digest is computable because the post-fingerprint excludes the ledger's Manifest digest field. No other ledger field may be excluded.

## 4. Foreign-key dependency map

The eventual DDL must retain all M2.9.2 FK edges and the following key groups:
- `tasks(task_id,current_revision)` ↔ `task_revisions(task_id,request_revision)`: mutually deferred, composite, exact same-task relation.
- `task_conflicts.task_id` → `tasks`.
- `authorization_requests(task_id,request_revision)` → `task_revisions`.
- `risk_notice_snapshots.authorization_request_id` and `confirmation_views.authorization_request_id` → `authorization_requests`; confirmation source snapshot → risk snapshot.
- `capability_tokens.authorization_request_id` → authorization request.
- `execution_attempts` → TaskRevision, authorization request, capability token and optional previous attempt.
- `idempotency_keys` → task and unique execution attempt.
- `audit_events` → audit transaction, optional TaskRevision, authorization request and attempt.
- `results` → task and optional attempt; `evidence` → optional task/attempt/result.
- all five projections → their authoritative entity plus last audit event.
- `recovery_observations` → recovery session and optional task/attempt/evidence.

No ON DELETE CASCADE is allowed on authoritative records. All semantic same-task/session/event relationships beyond the declared FK edges remain enforced by the owning Application/Repository verifier as specified by the logical contracts.

## 5. Frozen statement and fingerprint requirements

The eventual artifact must include:
- exactly 79 mutating statements with contiguous ordinals and stable IDs S001–S079 as assigned above;
- raw-byte artifact SHA-256 (not normalized SQL);
- exact predecessor artifact/checksum and C1 ordinal;
- pre/post fingerprint descriptors and algorithm versions;
- expected table/index/trigger/autoindex/FK inventory;
- exact SQLite minimum/maximum and Python sqlite binding facts;
- postflight predicate-set and recovery contract versions.

The fingerprint includes exact `sqlite_schema` SQL, `table_xinfo`, `index_list`, `index_xinfo`, `foreign_key_list`, triggers, C1 ledger/manifest/user_version, metadata seed rows, source inventory/disposition, encoding and relevant singleton counts. It excludes only explicitly documented self-referential fields and nondeterministic ledger timestamps. No placeholder digest or inferred checksum is allowed.

## 6. Acceptance and stop conditions

Materialization acceptance must prove exact statement count/order, exact DDL inventory, 21 STRICT tables, 13 explicit indexes, 34 triggers, 9 metadata rows, zero business rows, FK and CHECK enforcement, EventStore golden vector compatibility, append-only trigger behavior, token transition guards, TaskRevision F02 duplicate semantics, SQLite 3.37.0 behavior, transaction rollback at every statement boundary, uncertain-COMMIT reconciliation, fresh read-only postflight and verified Online Backup/restore.

Any mismatch, unsupported SQLite behavior, unknown object, unexpected row, wrong predecessor, wrong checksum, source inventory drift, failed PRAGMA or uncertain commit blocks. No statement may be omitted to obtain a passing migration. No auto-repair, synthetic ledger, retry after uncertain commit, downgrade or fresh-database fallback.

This specification closes the statement-level design only. It does not generate executable SQL or authorize running the migration. `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 7. Acceptance-contract binding

The normative acceptance and evidence contract is `docs/WP01-PR01-C05-C1-ORDINAL-2-MATERIALIZATION-ACCEPTANCE-CONTRACT.md`. This statement specification supplies the immutable S001–S079 catalog and DDL/seed/ledger semantics; the acceptance contract supplies admission, connection setup, transaction execution, in-transaction postconditions, fresh read-only postflight, per-statement failure injection, uncertain-COMMIT reconciliation, backup/restore and evidence requirements. Neither document authorizes execution in the current design-only phase.
