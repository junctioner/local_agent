# Fresh-only SQLite Migration Manifest — Candidate v1

- Workstream: WP01 / PR01 / C05
- Status: **AUTHOR-SIDE CANDIDATE — NOT ADOPTED**
- Supersedes as the current proposal: `WP01-PR01-FRESH-ONLY-MIGRATION-AND-INITIALIZATION-STATE-MACHINE-CANDIDATE-v1.md` only where this document gives a more specific migration-lineage proposal
- Scope: logical migration sequence and dependency closure for a new installation
- Safety: no historical TaskStore import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled
- Implementation: no migration code, SQL file, runtime code, database, or test was changed or executed

## 1. Decision summary

The old M2.9.2/M2.10.7 v1–v6 sequence is a mixed lineage: v1/v2 include legacy table detection, rename, snapshot, and import; v3–v6 add the new authorization, attempt/audit, projection/recovery, and result-binding structures.

For a fresh-only target, retaining the old numbering would leave a gap or preserve an obsolete migration identity. This candidate therefore proposes a new, single-lineage **five-migration sequence**:

| Fresh-only version | Candidate immutable name | Reuses prior design responsibility | Kind |
|---:|---|---|---|
| 1 | `fresh_core_schema` | Core Task/TaskRevision/Conflict, Result/Evidence, ledger and installation metadata | schema_only |
| 2 | `authorization_confirmation_schema` | Authorization, risk notice, confirmation snapshots, capability token metadata | schema_only |
| 3 | `attempt_idempotency_audit_schema` | Attempts, idempotency, audit transaction/event tables, append-only protections | schema_only |
| 4 | `projection_recovery_schema` | Task/Auth/Attempt/Result/Evidence projections and recovery records | schema_only |
| 5 | `result_attempt_binding_constraints` | Result/attempt cross-row guards and final immutability protections | constraints |

This is a proposed new fresh-only lineage, not a claim that executable migration artifacts or their checksums already exist. The actual migration file names, SHA-256 checksums, exact DDL, and per-version schema fingerprints can only be fixed after the corresponding SQL/DDL is frozen.

## 2. Why five versions

The sequence retains the responsibility boundaries already described in M2.9.2 §6.3 and M2.10.7 §7, while removing the legacy-only migration step:

- Old v1 mixed the baseline DDL with legacy table detection and table renaming. Fresh-only v1 becomes a pure baseline creation on a database created through explicit CREATE_NEW.
- Old v2 exists only to import legacy tasks/conflicts and preserve legacy results. It is omitted entirely.
- Old v3 authorization/confirmation/token structures become fresh-only v2.
- Old v4 attempts/idempotency/audit structures become fresh-only v3.
- Old v5 projections/recovery structures become fresh-only v4. Its legacy-task event synthesis and projection backfill are removed.
- Old v6 result/attempt binding constraints become fresh-only v5.

No active migration entry may point to the old `v0002_legacy_taskstore_import` module. The old dual-path v1 is not reused as a fresh-only artifact unless it is first rewritten as an unapplied design artifact and assigned a new immutable identity. No already-applied migration file may be rewritten.

## 3. Candidate manifest

The following table defines logical predecessor/target identities. The exact serialized fingerprint values are deliberately pending the frozen DDL; a symbolic name is not a checksum or an acceptance proof.

| Version | Name | Module resource (proposed) | Source schema | Target schema | Expected user_version | Required postflight |
|---:|---|---|---|---|---:|---|
| 1 | `fresh_core_schema` | `migrations/v0001_fresh_core_schema.py` | `empty/fresh-v0` | `clea/fresh-v1` | 1 | `fresh-v1` fingerprint; core FK/CHECK/index/trigger inventory; no task/business rows |
| 2 | `authorization_confirmation_schema` | `migrations/v0002_authorization_confirmation_schema.py` | `clea/fresh-v1` | `clea/fresh-v2` | 2 | `fresh-v2` fingerprint; authorization/token constraints |
| 3 | `attempt_idempotency_audit_schema` | `migrations/v0003_attempt_idempotency_audit_schema.py` | `clea/fresh-v2` | `clea/fresh-v3` | 3 | `fresh-v3` fingerprint; audit append-only protections and transaction/event constraints |
| 4 | `projection_recovery_schema` | `migrations/v0004_projection_recovery_schema.py` | `clea/fresh-v3` | `clea/fresh-v4` | 4 | `fresh-v4` fingerprint; projection/recovery FK and index inventory |
| 5 | `result_attempt_binding_constraints` | `migrations/v0005_result_attempt_binding_constraints.py` | `clea/fresh-v4` | `clea/fresh-v5` | 5 | `fresh-v5` fingerprint; result/attempt guard triggers and negative/positive savepoint checks |

The `source_schema` values above are candidate fixed identifiers, not existing approved enum values. M2.10.7's manifest already requires source_schema, module resource, checksum, predecessor, expected user_version, migration kind, and postflight fingerprint. This proposal does not add fields to `schema_migrations`.

## 4. Migration responsibilities and exclusions

### 4.1 Version 1 — fresh_core_schema

Creates only the new baseline structures already listed in M2.9.2 §4, including:

- `schema_migrations`;
- `installation_metadata`;
- `tasks` and `task_revisions`;
- `task_conflicts`;
- base `results` and `evidence` tables and their baseline indexes/constraints.

It must include the adopted TaskRevision identity, FK, immutability, and uniqueness invariants, subject to the still-open F02/F05 exact digest and TEXT adapter contracts. It must not freeze unresolved digest bytes by assumption.

Fresh-only source allowlist proposed for `task_revisions.source_type`:

- `extension_request`;
- `host_import`.

`legacy_migration` is excluded. The `host_import` value is retained because M2.9.6 task.received source_type explicitly includes it as a non-legacy source. This does not authorize historical TaskStore import. A Host import adapter must still be explicitly defined and validated as a new ingress source; absent such an adapter, it cannot be invoked.

Initial `installation_metadata` values must follow M2.9.2 and M2.10.8, including installation identity, database creation time, schema format identity, and the adopted event-genesis cursor/hash values. The exact key/value contract must be reconciled against the final EventStore genesis artifact before v1 DDL freeze.

The migration must not insert tasks, task revisions, conflicts, results, evidence, authorizations, tokens, attempts, audit business events, or projections. Only the minimum installation metadata and migration ledger records required by the adopted initialization contract may be created.

### 4.2 Version 2 — authorization_confirmation_schema

Creates the existing M2.9.2 authorization-family structures:

- `authorization_requests`;
- `risk_notice_snapshots`;
- `confirmation_views`;
- capability token metadata.

No real token secret is generated or stored. No authorization request, risk snapshot, confirmation, or issued/consumed token record is fabricated during migration.

### 4.3 Version 3 — attempt_idempotency_audit_schema

Creates the existing M2.9.2 attempt/audit structures:

- `execution_attempts`;
- `idempotency_keys`;
- `audit_transactions`;
- `audit_events`;
- associated indexes, uniqueness/FK constraints, and append-only protection triggers.

It must preserve the M2.10.8 event schema/hash-chain contracts. It creates no real attempt, token consumption, process observation, or business audit event. Genesis metadata is initialization metadata, not a fabricated historical event.

### 4.4 Version 4 — projection_recovery_schema

Creates the existing projection and recovery structures:

- `task_state_projection`;
- `authorization_state_projection`;
- `attempt_state_projection`;
- `result_state_projection`;
- `evidence_state_projection`;
- `recovery_sessions`;
- `recovery_observations`;
- their indexes and constraints.

No projection is backfilled from historical rows. With a genuinely fresh database, there are no business events or source records to project. Any required initial system projection state must be specified as an explicit bootstrap invariant, not invented as a task or execution fact.

### 4.5 Version 5 — result_attempt_binding_constraints

Creates and validates the M2.10.7 result/attempt binding guards:

- mock results are task-scoped and have no attempt;
- executor observations require an attempt;
- any non-null attempt belongs to the same task;
- result immutability is enforced;
- existing result rows are scanned before trigger installation;
- trigger definitions are checked against the exact approved manifest;
- positive/negative savepoint probes leave no rows behind.

A new database should have zero result rows at this point. The preflight scan remains mandatory because it verifies the migration invariant and protects against unexpected writes or malformed predecessor state; it is not an invitation to import data.

## 5. Explicitly removed migration behavior

The active fresh-only manifest and registry must contain none of the following:

- `v0002_legacy_taskstore_import`;
- detection and classification of the historical three-table TaskStore as an import source;
- `tasks → legacy_tasks`, `task_conflicts → legacy_task_conflicts`, or `task_results → legacy_task_results` renames;
- legacy snapshots or legacy read adapters as a prerequisite for fresh initialization;
- task/conflict/result row copy, transformation, digest verification, reconciliation, or backfill;
- `source_type='legacy_migration'` TaskRevision creation;
- synthesized `task.received` events for historical rows;
- historical task-state projection backfill;
- a deferred legacy-import state or later automatic legacy import.

An existing database containing old TaskStore tables is rejected by the fresh-only initializer. The database is not renamed, imported, modified, or deleted.

## 6. Atomicity, checksums, and schema fingerprints

Each version is applied independently under the WP02 migration lock and a `BEGIN IMMEDIATE` transaction:

1. Re-read the ledger and `user_version` under the lock.
2. Verify the exact predecessor version and predecessor schema fingerprint.
3. Execute controlled migration statements; do not use `executescript()` as an implicit transaction boundary.
4. Run migration-specific preflight/postflight validations.
5. Insert exactly one `schema_migrations` row with the immutable migration checksum.
6. Set `PRAGMA user_version` to the same version.
7. Verify the migration's expected schema fingerprint.
8. Commit once.

A failure before commit rolls back the entire current migration, including DDL, ledger row, and `user_version`. An unknown commit outcome is reconciled through a new connection by checking the authoritative ledger and exact resulting schema; it is never blindly replayed.

The migration artifact checksum is SHA-256 over the exact immutable migration artifact bytes. The schema fingerprint is a separate deterministic digest of the resulting schema inventory. Neither digest may be represented by a placeholder or inferred from a filename.

Before a manifest becomes executable, every migration must have:
- exact source artifact bytes;
- exact SHA-256 checksum;
- exact predecessor/target schema identity;
- exact deterministic postflight fingerprint;
- complete DDL object inventory;
- independently reproducible positive and negative validation evidence.

## 7. Fresh-only database eligibility and READY gate

The state machine in the companion initialization candidate remains applicable, with the following concrete manifest rule:

- Absent path: explicit CREATE_NEW only, then v1→v5.
- Existing path: read-only preflight first; only an exact contiguous prefix of this manifest with matching checksums, user_version, and per-prefix fingerprints may resume.
- Existing legacy/unknown schema, arbitrary empty SQLite file without verifiable Host initialization provenance, or unrecognized migration lineage: refuse/recovery-required; no automatic reset.
- Business services become available only after final v5 fingerprint, `quick_check`, `foreign_key_check`, ledger continuity, checksum, and initialization metadata checks all pass.

No query, health check, extension request, module import, or ordinary write operation may create or migrate the database.

## 8. Compatibility and immutable-version decision

The current M2.9.2/M2.10.7 documents describe migrations v1–v6 but also explicitly state that no migration was executed and implementation has not started. M2.10.18 likewise records that SQLite Migration v1–v6 has not been executed.

On the evidence currently available in this design set, the five-version fresh-only sequence can be proposed as a new pre-implementation lineage, replacing the old dual-path design before any migration artifact is released/applied. This conclusion must be rechecked against the repository's actual implementation and supported-release inventory immediately before implementation. If any old migration artifact has been applied to a supported installation, its version/checksum must not be rewritten or reused; a separately designed forward-only lineage is then required.

The existing old v1/v2 files, if created later for archival traceability, must be labeled non-active/superseded and excluded from the static production registry. No dynamic selection based on legacy table discovery is allowed.

## 9. Acceptance matrix

| Case | Expected outcome |
|---|---|
| New absent database path | CREATE_NEW; apply versions 1–5 in order; final verification; READY |
| Valid fresh-only prefix at version 1–4 | Verify exact prefix and continue from next version |
| Existing old TaskStore schema | REFUSED; no rename/import/write |
| Existing old v1/v2 legacy lineage | REFUSED unless a separately approved compatibility policy exists; no silent reinterpretation as fresh-only |
| Unknown migration version or checksum mismatch | RECOVERY_REQUIRED; no business writes |
| Ledger gap or ledger/user_version mismatch | RECOVERY_REQUIRED; no repair by choosing one value |
| Prefix schema fingerprint mismatch | RECOVERY_REQUIRED; no automatic DDL repair |
| Failure inside migration k | Migration k rolled back; prior verified prefix preserved; no READY |
| Commit outcome unknown | Reopen and reconcile exact ledger/schema; no blind replay |
| Any unexpected business row during migration | Fail closed; no data deletion or implicit adoption |
| Two concurrent initializers | Single owner applies DDL; competing initializer cannot apply a second sequence |

## 10. Remaining closure items

1. Freeze exact v1–v5 DDL and object inventories from the current M2.9.2 table/trigger definitions.
2. Resolve F02 duplicate predicate and TaskRevision digest profile without changing the adopted PR01-D JCS digest.
3. Complete F05 SQLite TEXT adapter byte-roundtrip contract and supported driver/runtime evidence.
4. Confirm `host_import` adapter semantics and ensure its event/request contract is fully defined; otherwise remove it from the v1 source allowlist before DDL freeze.
5. Reconcile `installation_metadata` initial genesis values with the exact M2.10.8 genesis/profile artifacts.
6. Define deterministic schema fingerprint serialization and publish the five exact fingerprint vectors.
7. Map initialization refusal/recovery outcomes to existing stable error taxonomy.
8. Recheck that no v1–v6 migration artifact has been applied or released to any supported installation before replacing the old pre-implementation plan.

These are focused technical closure tasks. They do not require inventing a multi-person approval process and do not authorize code or database changes.

## 11. Safety and conclusion

The proposed fresh-only manifest is a five-version schema-only/constraints lineage. It retains the existing migration ledger, immutable checksums, per-version atomicity, SQLite verification, and fail-closed Host gate. It removes historical TaskStore migration entirely.

This candidate is not yet a frozen executable manifest: checksums and fingerprints cannot be truthfully supplied before exact DDL and migration artifacts exist, and F02/F05 remain open. WP01 E1 remains NOT PASSED; WP02 E1 remains NOT REACHED; WP03 remains blocked.

Global safety remains `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled. No SQL, runtime code, user database, or CI acceptance state is changed by this document.
