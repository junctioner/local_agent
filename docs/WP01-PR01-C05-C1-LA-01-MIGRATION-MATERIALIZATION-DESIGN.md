# WP01 PR01 — C1 LA-01 Migration Materialization Design

- Status: **C1 LA-01 MIGRATION MATERIALIZATION DESIGN CLOSED; ARTIFACT / FINGERPRINT / RUNTIME EVIDENCE OPEN**
- Date: 2026-12-16
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Normative dependencies: F08/F20 C1 Lineage and Old-Runner Fence Decision; LA-01 Durable Process-Creation Observation Contract §§12–17; M2.9.2 SQLite Physical Schema and Migrations; M2.9.3 Host Layering and Interface Contracts.
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

## 1. Decision

LA-01 is the third ordered artifact in the independent C1 lineage. It depends on both metadata bootstrap and the complete new core application schema:

| C1 ordinal | Stable artifact ID | Purpose |
|---:|---|---|
| 1 | `c1_0001_lineage_bootstrap_v1` | Establish one C1 lineage, exact baseline binding, immutable source inventory, source disposition and initial per-lineage ledger atomically |
| 2 | `c1_0002_core_schema_baseline_v1` | Create the complete new 21-table STRICT active application schema, indexes/triggers and genesis metadata; no legacy import |
| 3 | `c1_0003_process_creation_observation_v1` | Add the durable ProcessCreationObservation physical schema and event-transaction sequence binding |

The identifiers above are stable design identities, not assertions that artifact files, SQL bytes, checksums or accepted baseline fingerprints already exist. The exact artifact filename, byte content, checksum and fixture-derived fingerprints are frozen only when materialization is performed. Never insert an ordinal gap or fabricate a checksum.

Ordinal 3 may run only after ordinals 1 and 2 are both committed and verified, with exact source disposition `NO_LEGACY_SOURCE`. A `LEGACY_IMPORT_DEFERRED` database remains on metadata-only ordinal-1 maintenance admission and must not advance to ordinal 2 or ordinal 3. Unknown/mixed/partial populations remain blocked. This avoids creating active business schema on a deferred legacy population.

## 2. Admission and predecessor predicates

Before C1 ordinal 3, the runner MUST prove all predicates in one quiesced migration session:

1. WP11 old-runner fence has been implemented and accepted: Firefox closed; every installed CLEA Host process identified by exact executable path and exited; all UoWs/connections drained; only the intended immutable Host release is addressable through the single HKCU Native Messaging Registry pointer; release manifest and file hashes verified.
2. A verified SQLite Online Backup exists and passes integrity, foreign-key, encoding, lineage, manifest, baseline and source-inventory checks. A copy of the active database main file alone is not a valid backup.
3. C1 lineage state identifies exactly one active lineage, exact manifest digest, accepted baseline ID/fingerprint and source disposition.
4. C1 ordinals 1 and 2 exist exactly once and contiguously, with exact manifest artifact IDs/checksums and exact predecessor binding; no later ordinal exists.
5. `PRAGMA user_version = 2`, equal to the maximum committed C1 ordinal.
6. Source disposition is exactly `NO_LEGACY_SOURCE`. `LEGACY_IMPORT_DEFERRED`, unknown, mixed, partial, contradictory or unverifiable source state denies this migration.
7. Database encoding is UTF-8; SQLite runtime is the explicitly accepted 3.37.0-compatible build; `PRAGMA foreign_keys=ON`; required journal/synchronous settings match M2.9.2.
8. Exact baseline fingerprint matches the ordinal-2 post-schema/pre-LA01 baseline entry in the C1 manifest. A human-readable label alone is insufficient.
9. Required parent tables and columns exist with exact definitions: `tasks`, `execution_attempts`, `audit_transactions`; their PK/unique/FK relationships match the manifest baseline.
10. No active transaction, open business connection, unresolved migration journal or recovery marker exists.

Any failed or unknown predicate returns a blocked state before DDL. No attempt is made to repair, infer, downgrade, reclassify or create a fresh database.

## 3. Artifact scope and exact object inventory

C1 ordinal 3 adds only the following objects/changes. No existing event payload, Evidence manifest, ReasonCode, projection, TaskRevision, policy or authorization schema is changed.

### 3.1 New table: `process_creation_observations`

Create the STRICT table exactly as specified in LA-01 §12.2, with the v1 hardening in LA-01 §16.5:

- Primary key `observation_id`; unique positive `observation_sequence`.
- `execution_attempt_id` UNIQUE; `task_id` and `execution_attempt_id` have RESTRICT foreign keys to their authoritative parent rows.
- Exact `api_family='WIN32_CREATE_PROCESS_W'`.
- `call_started_at_utc`, `call_returned_at_utc`, `api_returned_success`, adapter identity, canonical JSON, digest, outcome and recorded time are NOT NULL.
- `api_returned_success` is constrained to integer 0/1 at the relational boundary; the canonical envelope uses JSON boolean.
- Native error domain/code and process/thread IDs are nullable with the exact outcome-dependent CHECK predicates in LA-01.
- DWORD-bearing integer columns are constrained to 0..4294967295.
- `record_format_version='clea-process-creation-observation/1'`; canonical envelope and digest are validated by the application verifier.
- Every row has exactly one immutable adapter tuple and the exact 18-key canonical envelope defined by LA-01 §16.

The authoritative full column order, types, nullability, CHECK expressions and FK actions are LA-01 §12.2; this document does not define a second competing DDL transcription.

### 3.2 Sequence singleton

Create `process_creation_observation_state` as a STRICT singleton table with exactly one permitted row:

- Fixed singleton key `state_id=1`.
- `last_sequence` is a non-negative integer.
- Initial row is `(1, 0)`.
- Exactly one row must exist after migration; no other key is permitted.
- Sequence allocation and observation insertion occur in one independent `BEGIN IMMEDIATE` transaction. The writer increments `last_sequence`, inserts the row using that sequence, then commits.
- The canonical envelope excludes `observation_sequence`; sequence is relational commit-order metadata only.

### 3.3 Audit transaction binding

Add nullable `process_creation_observation_sequence` to the C1 `audit_transactions` table, with a foreign key to `process_creation_observations(observation_sequence)`. It is NULL for transaction groups that do not require LA-01 binding. For an eligible `execution.start_failed@1` transaction group it is NOT NULL and must identify the single observation whose task, attempt and session match the event semantics.

The FK proves referential existence only. The Application/domain verifier must still prove task/attempt/session identity and event-group eligibility. No observation ID or sequence is added to the event payload or Evidence manifest.

The column is nullable to preserve all existing transaction-group rows. Migration preflight must establish that the parent `audit_transactions` table is the exact C1 ordinal-2 baseline version. If SQLite 3.37.0 cannot apply the nullable FK addition with the required enforcement and validation semantics on the accepted baseline, ordinal 3 must use a separately frozen, tested table-rebuild artifact; do not silently omit the FK or disable enforcement. The chosen implementation path is fixed only after the actual fixture proves it.

### 3.4 Indexes and triggers

Create only the indexes required by LA-01 §12.2/§12.5 and the exact schema inventory. Required semantic properties:

- Unique sequence and unique attempt constraints are enforced by table constraints, not duplicated as redundant indexes.
- Lookup by attempt is supported by the UNIQUE constraint's index.
- Any additional lookup index must have a documented exact query consumer; no speculative index is added.
- BEFORE UPDATE and BEFORE DELETE triggers reject mutation of observation rows.
- Singleton state updates are restricted to the sequence allocator; direct application APIs cannot reset/decrease sequence.
- Trigger names, SQL text and order are part of the manifest fingerprint. Trigger body changes require a new migration artifact; applied artifacts are never edited.

The exact object names and SQL bytes are frozen in the materialized migration file and its checksum. This design does not pretend those bytes are already materialized.

## 4. C1 ordinal-3 manifest entry

The immutable C1 manifest entry MUST contain:

- `ordinal=3`;
- `artifact_id=c1_0003_process_creation_observation_v1`;
- exact relative artifact path;
- exact SHA-256 of raw artifact bytes;
- `required_predecessor_ordinal=2`;
- exact predecessor artifact ID and checksum;
- exact accepted pre-migration baseline ID and fingerprint algorithm/version;
- exact expected post-migration schema inventory and fingerprint algorithm/version;
- exact source disposition requirement `NO_LEGACY_SOURCE`;
- exact minimum/maximum supported SQLite runtime and Python sqlite binding facts;
- exact Host release compatibility range;
- exact postflight predicate-set version;
- exact rollback/recovery classification contract version.

Manifest serialization and digest follow F08/F20 §4: RFC 8785 JCS UTF-8, no BOM; digest is SHA-256 over `b"CLEA-MIGRATION-LINEAGE-MANIFEST\\x00v1\\x00" || canonical_manifest_utf8`; lowercase 64-character hex; manifest digest is stored outside the hashed object. The artifact checksum is over the exact raw migration artifact bytes, not normalized SQL or a reserialized representation.

Until the SQL artifact exists, artifact checksum and concrete baseline fingerprints are explicitly UNMATERIALIZED. No zero digest, placeholder hash, inferred checksum or fabricated fingerprint is allowed.

## 5. Baseline and post-migration fingerprints

Use the F08/F20 schema baseline fingerprint algorithm without narrowing its scope. Both pre- and post-fingerprints include:

- exact `sqlite_schema` inventory: object type, name, tbl_name and exact stored SQL;
- `table_xinfo`, `index_list`, `index_xinfo`, `foreign_key_list`, trigger inventory;
- original historical ledger, C1 lineage ledger, manifest digest, active lineage state and `PRAGMA user_version`;
- database encoding and supported SQLite runtime compatibility facts;
- source inventory digest and source-disposition record;
- row counts and required singleton values for the new observation table/state;
- exact expected audit_transactions column/FK metadata.

The post-migration fingerprint is computed only after all schema and data postconditions pass, and is bound into the committed C1 ordinal-3 ledger entry. The fingerprint descriptor is canonical JCS UTF-8 and hashed with `CLEA-SQLITE-SCHEMA-BASELINE\\x00v1\\x00` domain framing. The fingerprint is not embedded into the descriptor being hashed.

The pre-migration fingerprint must match one immutable manifest entry exactly. A post-migration fingerprint is accepted only if it matches the exact expected descriptor produced by the frozen artifact and its fixture. No fuzzy schema comparison, SQL whitespace normalization or “compatible enough” admission.

## 6. Atomic migration protocol

The runner owns the migration connection and performs these phases:

### Phase A — read-only admission

- Establish quiescence and old-runner fence evidence.
- Verify backup, C1 manifest, ordinal-1 and ordinal-2 ledger, lineage state, source disposition, baseline fingerprint, SQLite runtime and database encoding.
- Open the migration connection with foreign keys enabled and verify the setting.
- No schema mutation occurs in this phase.

### Phase B — one write transaction

Within a single `BEGIN IMMEDIATE` transaction:

1. Re-read and lock/verify the C1 active lineage state, source disposition, current ordinal and `user_version`; compare with Phase A.
2. Apply the exact ordinal-3 DDL artifact statements in declared order.
3. Insert singleton state `(1,0)`.
4. Validate all new table, column, CHECK, FK, STRICT, index and trigger definitions against the manifest inventory.
5. Run `PRAGMA foreign_key_check` and require zero rows.
6. Run `PRAGMA quick_check` and require exactly `ok`.
7. Verify no observation rows exist at migration time, singleton count/value is exact, and existing audit transaction rows have NULL observation sequence.
8. Verify the source inventory and `NO_LEGACY_SOURCE` disposition are unchanged.
9. Compute and compare the expected post-migration schema fingerprint from the frozen descriptor.
10. Insert C1 ordinal-3 ledger row with exact artifact identity/checksum, predecessor, applied timestamp, post-fingerprint and migration metadata.
11. Update `PRAGMA user_version=3` as the active-lineage ordinal mirror.
12. Re-read the ledger and `user_version`; require exact agreement before COMMIT.

The runner commits once. It does not split DDL, singleton, ledger or user_version across transactions. It does not call `executescript()`; it executes the frozen statement sequence through the controlled migration executor. No network, process creation, UI wait or external side effect occurs inside the transaction.

### Phase C — post-commit confirmation

After COMMIT, close the migration connection and reopen a fresh read-only connection. Re-run the full lineage/ledger/fingerprint/schema/integrity/source-disposition postflight. Only exact success permits Host startup to proceed to its normal STARTING admission logic. Migration success does not itself set NORMAL_ACTIVE; Host admission independently verifies every required predicate.

## 7. Failure, uncertain commit and recovery

| Observed state | Classification | Required action |
|---|---|---|
| Failure before BEGIN | `MIGRATION_BLOCKED` | No DDL; preserve prior state |
| Statement/constraint failure before COMMIT, rollback confirmed | `MIGRATION_BLOCKED` | Verify exact ordinal-2 baseline and backup; no automatic retry |
| Process crash before COMMIT | Reopen and classify | Only exact ordinal-2 baseline is prior state; otherwise `RECOVERY_BLOCKED` |
| COMMIT result uncertain | `RECOVERY_BLOCKED` | Drain all connections; fresh read-only reconciliation; never rerun blindly |
| Fresh read shows exact ordinal-3 ledger + user_version 3 + exact post-fingerprint and all postconditions | `CONFIRMED_COMMITTED` | Record diagnostic confirmation; Host still repeats full admission |
| Fresh read shows exact ordinal-2 state + user_version 2 + exact pre-fingerprint + no ordinal-3 objects | `CONFIRMED_NOT_COMMITTED` | Retain blocked state; retry only through a new explicit migration invocation after full preflight |
| Ledger/user_version/schema/fingerprint disagree, partial objects, unexpected rows or unknown lineage | `RECOVERY_BLOCKED` | No repair, no synthetic ledger row, no ordinal rewrite, no fresh DB fallback |

No automatic retry occurs after uncertain commit. A diagnostic `CONFIRMED_COMMITTED` does not authorize process execution or bypass Host admission. A `CONFIRMED_NOT_COMMITTED` result does not waive the backup/fence/preflight requirements.

## 8. Rollback and restore

- No down-migration exists. Do not drop LA-01 tables, remove the FK, decrement user_version or rewrite C1 ledger.
- Application rollback is allowed only to a Host release whose signed compatibility manifest explicitly supports C1 ordinal 3 and this schema fingerprint.
- An original-lineage Host or C1 ordinal-2-only Host cannot start against ordinal 3.
- Database rollback requires a separately authorized recovery operation using a verified pre-migration Online Backup, performed while all Hosts are quiesced. It is not an automatic consequence of application rollback.
- Restored database is isolated until complete lineage, source inventory, schema fingerprint, ledger, user_version, integrity and compatibility checks pass.
- If the backup's lineage or provenance is uncertain, remain `RECOVERY_BLOCKED`.

## 9. Required implementation acceptance matrix

Before enabling this migration, implementation tests must cover:

1. Exact precondition acceptance for clean C1 ordinal-2 / NO_LEGACY_SOURCE baseline.
2. Rejection of LEGACY_IMPORT_DEFERRED, unknown source disposition, unknown lineage, mismatched manifest, wrong checksum, wrong baseline and wrong user_version.
3. Rejection when WP11 fence, Firefox shutdown, process quiescence, connection drain or verified backup evidence is absent.
4. Exact STRICT table, CHECK, FK, index, trigger and column inventory on SQLite 3.37.0.
5. Nullable FK addition or table-rebuild path proven on actual fixture with foreign_keys enabled.
6. Singleton exactly-one-row invariant and sequence monotonicity/atomicity.
7. Append-only triggers and direct UPDATE/DELETE rejection.
8. Full JCS/digest validation and adapter tuple rejection at repository boundary.
9. Migration statement failure at every statement boundary with rollback to exact prior state.
10. Process termination before COMMIT, during COMMIT uncertainty, after COMMIT and before postflight.
11. Fresh-connection classification of exact prior, exact committed and contradictory/partial states.
12. Ledger/checksum/user_version/fingerprint mismatch and tampering.
13. Foreign-key and quick_check failure.
14. Backup/restore and Host rollback compatibility matrix.
15. Prove no active Task/TaskRevision/conflict/event/projection graph is created by C1 deferred populations; deferred populations cannot reach ordinal 3.
16. Full cross-document check against LA-01, M2.9.2, M2.9.3, F08/F20, WP02 runner and WP11 installer.

No item is considered passed until executed against the frozen artifact and supported SQLite runtime.

## 10. Design closure and remaining work

**C1 LA-01 migration ordering, admission predicates, object inventory, manifest fields, checksum/fingerprint treatment, transaction boundary, postflight, failure/recovery and rollback contract: CLOSED — DESIGN.**

Still open and deliberately not fabricated:

- materialized migration SQL bytes and exact statement list;
- artifact raw-byte SHA-256 and manifest digest;
- concrete C1 ordinal-2 and ordinal-3 fixture fingerprints;
- exact SQLite 3.37.0 DDL execution evidence, especially nullable FK alteration behavior;
- WP02 runner implementation and WP11 old-runner fence acceptance;
- crash/fault injection, backup/restore and rollback test evidence.

No DDL, migration artifact, runtime code, database, backup, installer or test was created or executed by this design document. This is not permission to migrate an existing database. Unknown external release/deployment populations remain P7/BLOCKED.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 10. C1 ordinal-3 sequence correction — 2026-12-16

The controlling ordinal-1 physical design is `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`. The metadata-only ordinal-1 bootstrap does not create the parent application schema required by LA-01. Therefore the previous two-artifact sequence is superseded: ordinal 1 `c1_0001_lineage_bootstrap_v1`; ordinal 2 `c1_0002_core_schema_baseline_v1`; ordinal 3 `c1_0003_process_creation_observation_v1`. All LA-01 requirements in this document remain unchanged and now apply to ordinal 3. Ordinal 2 must establish the exact `tasks`, `execution_attempts` and `audit_transactions` baseline and other C1 core schema objects required by its manifest, without importing legacy source rows. Until ordinal 2 is designed/materialized and accepted, LA-01 cannot run. No actual SQL/checksum/fingerprint/runtime evidence is claimed.



## 11. Ordinal-3 predecessor correction — 2026-12-16

The authoritative C1 ordinal-2 Core Schema Baseline is now specified in `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`. This addendum supersedes any earlier wording that treated ordinal 1 as the only predecessor.

LA-01 ordinal 3 requires **both** C1 ordinal 1 and ordinal 2 to be committed and verified. Its exact predecessor is `c1_0002_core_schema_baseline_v1`; its own artifact is `c1_0003_process_creation_observation_v1`. Before ordinal 3, the runner must verify `PRAGMA user_version=2`, the contiguous C1 ledger through ordinal 2, exact ordinal-2 manifest checksum and post-schema fingerprint, the full 21-table STRICT core schema, and source disposition exactly `NO_LEGACY_SOURCE`. `LEGACY_IMPORT_DEFERRED` cannot advance to ordinal 2 or ordinal 3 and remains on metadata-only maintenance admission.

Ordinal 3 adds only LA-01's observation table/state, audit transaction sequence FK and its exact indexes/triggers. It does not recreate or alter the ordinal-2 core objects except for the explicitly specified nullable FK addition. After successful ordinal 3, `PRAGMA user_version=3`. All LA-01 commit, recovery, semantic-binding and no-replay rules remain unchanged. Exact SQL/checksum/fingerprint/runtime evidence remains open; no migration is executed.
