# WP02-A Design Freeze and SQL Generation Boundary

- Work package: WP02 E1 / B-02 B02-R09
- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: `PARTIAL_DESIGN_FREEZE / CANDIDATE_SQL_AUTHORIZED / FINAL_SQL_BLOCKED_BY_EXPLICIT_GATES`
- Supersedes no prior source document. This is the execution boundary for turning the existing design set into migration artifacts.
- Scope: SQLite schema and migrations v1-v6 only. No B-01 schema/manifest/runner/runtime changes; no change to `execution_enabled=false`; Executors remain disabled.

## 1. Decision: stop treating every contract gap as a DDL blocker

The prior process mixed three distinct deliverables: (a) physical database schema, (b) application/Coordinator validation contracts, and (c) runtime acceptance evidence. They are now tracked separately.

A missing application payload schema does not prevent creation of its owning SQL table. A missing cross-object semantic rule does not authorize inventing a CHECK or FK. SQL generation may proceed for source-explicit structures and clearly labeled candidate constraints, while final release remains gated only by the database invariants and runtime behavior that truly affect correctness, security, migration atomicity, or data integrity.

This document is a design freeze of existing source-explicit facts and a work boundary; it does not silently approve previously marked PROPOSED constraints.

## 2. Frozen migration topology

The v1-v6 topology is fixed for candidate generation. No table is moved between versions to avoid solving a difficult FK or runtime question.

| Version | Name | Schema objects / work |
|---|---|---|
| v1 | `baseline_core_schema` | `schema_migrations`, `installation_metadata`, `tasks`, `task_revisions`, `task_conflicts`, `results`, `evidence`; exact empty/legacy recognition and baseline setup |
| v2 | `legacy_taskstore_import` | No new canonical domain tables; import supported legacy tasks/conflicts, retain legacy results snapshot read-only, verify source/target equivalence |
| v3 | `authorization_and_confirmation_schema` | `authorization_requests`, `risk_notice_snapshots`, `confirmation_views`, `capability_tokens` |
| v4 | `attempt_idempotency_and_audit_schema` | `execution_attempts`, `idempotency_keys`, `audit_transactions`, `audit_events` |
| v5 | `state_projection_and_recovery_schema` | `task_state_projection`, `authorization_state_projection`, `attempt_state_projection`, `result_state_projection`, `evidence_state_projection`, `recovery_sessions`, `recovery_observations`; legacy task.received events/projections where applicable |
| v6 | `result_attempt_binding_constraints` | No new tables; results preflight and final INSERT/UPDATE/DELETE guards |

The 22 canonical tables and their field order/types/primary keys/basic CHECKs are sourced from the Field-Level DDL Specification and Schema Catalog. v2 is a data migration, not an empty/no-op migration. v6 is a constraint migration, not a new table migration.

## 3. SQL generation classification

### 3.1 FROZEN_SQL — may be emitted directly into candidate migration files

1. The six-version order and version names in §2.
2. The 22-table ownership map and field-level table definitions explicitly specified in `B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md`.
3. Explicit PK, UNIQUE, basic CHECK, STRICT table declarations, and source-explicit single-column FK declarations from the field-level specification.
4. The five explicitly named indexes in the Schema Catalog / source DDL:
   - `idx_audit_events_task_sequence`
   - `idx_audit_events_auth_sequence`
   - `idx_audit_events_attempt_sequence`
   - `idx_audit_events_type_sequence`
   - `idx_results_task_recorded`
5. Source-explicit append-only protection for `audit_events`, `audit_transactions`, and the other explicitly immutable records, but only where the trigger name/body and allowed update surface are fully defined.
6. The explicit invariant `recovery_observations.evidence_id NOT NULL`; task_id and execution_attempt_id remain nullable unless an authoritative rule states otherwise.
7. `results` and `evidence` remain in v1 and retain their forward reference to the v4 `execution_attempts` parent. Do not relocate either table.
8. Every migration's schema DDL, `schema_migrations` row, and `PRAGMA user_version` update must commit atomically.

### 3.2 APP_LAYER — do not block table DDL; validate in application/Coordinator/Registry

These requirements remain mandatory but are not reasons to invent physical columns or database constraints:

- The EvidenceType × source_type × task/attempt/result applicability matrix.
- The Recovery ObservationType × task/attempt applicability matrix.
- Strict JSON Schema documents for the 15 Recovery Observation types.
- Event payload JSON schema and payload-to-result/evidence identity checks where audit_events has no physical result_id/evidence_id columns.
- Evidence trust/authenticity verification. A non-null evidence_id proves a registered reference, not that the Evidence is trusted.
- Reducer/Coordinator transaction-group completeness, fixed event order, hash-chain calculation, and projection rebuild semantics where the invariant depends on payload interpretation or process authority.
- External evidence source verification and semantic consistency that cannot be represented by existing physical columns.

Do not add task_id/attempt_id NOT NULL constraints to Evidence or Recovery Observation merely to simplify a validator. Do not add result_id/evidence_id columns to audit_events solely to simulate a payload foreign key.

### 3.3 UPSTREAM_GAP — current disposition

The previously listed Recovery, Token, risk-level, Genesis/hash-profile and supported legacy TaskStore source-contract gaps have been reconciled against authoritative WP03 documents and are implemented in candidate SQL/tests. They are no longer blockers to the fresh-path SQL candidate.

The remaining payload-to-Result/Evidence identity semantics are intentionally an application-layer boundary: audit_events has no physical result_id/evidence_id columns, so Reducer/Registry/Coordinator validation owns this relationship. Do not invent payload-derived FK columns to make it look like a SQL constraint.

No currently identified upstream contract gap blocks the fresh v1→v6 candidate path. The full legacy semantic import and production Runner remain separate release gates, not unresolved schema-design guesses.

### 3.4 RUNTIME_REQUIRED — current disposition

<badge color="success">Fresh candidate path verified</badge> Exact SQLite 3.37.0 + JSON1 / CPython 3.10.12 run [49459864369](https://github.com/junctioner/local_agent/actions/runs/49459864369) passed the following on the actual committed candidate SQL:

- v1 forward references to v4 `execution_attempts`, deferred circular task/revision FK, composite FK and nullable-child behavior;
- v6 Results preflight and atomic v1-guard replacement;
- fresh v1→v6 sequence, exact object/trigger inventory, per-version failure rollback, and whole Fresh Init rollback at each version;
- `foreign_key_check`, `integrity_check`, `quick_check`, Genesis/hash vectors and exact candidate checksums.

The exact legacy source fingerprint and v1/v2 rename/import path also pass. The full legacy v1→v6 semantic path (including `task.received` Audit Event and `RECEIVED` Projection) has not yet been implemented or claimed. Production Runner file-backed failure injection remains outstanding.

### 3.5 DECISION_REQUIRED — current disposition

The following candidate decisions are now concretely implemented and exact-runtime tested: composite FK parent/child keys; nullable-child behavior; Projection checkpoint FKs where physical columns exist; Recovery state machine and field combinations; R3/R4 snapshot binding and R5 denial; v6 Results guard precedence/replacement; schema fingerprint and artifact checksum profiles.

Still requiring release-level closure:
- Stable application-facing diagnostic identifiers/text for all non-audit candidate triggers.
- Final review of candidate trigger inventory against the authoritative catalog and production Runner integration.
- Query-plan evidence for any index beyond explicit source requirements.
- Final released manifest bound to production Runner behavior and its measured source/target fingerprints.

Do not reopen the already tested fresh-path constraints without a concrete failing invariant or authoritative contract change.

## 4. Cross-object constraint policy for candidate SQL

1. Prefer composite FK only when the parent has an exact PRIMARY KEY/UNIQUE key and the child columns are present.
2. SQLite composite FK with any NULL child component does not prove the remaining components match. Add a paired-null CHECK only where the authoritative contract requires all-or-none; do not apply a global pattern mechanically.
3. Do not infer that an optional task_id, attempt_id, or result_id implies the other references must be present.
4. Keep default delete/update behavior restrictive (NO ACTION/RESTRICT) for historical, audit, authorization, token, attempt, evidence, and result facts unless a source contract explicitly requires otherwise.
5. Do not use ON UPDATE CASCADE for immutable identity columns.
6. For event payload references, validate through the WP03 Registry/Coordinator. Do not invent denormalized physical FK columns.
7. Projection tables are rebuildable state and must not receive blanket immutable UPDATE/DELETE triggers.

## 5. Recovery conflict isolation

The Recovery session field-combination conflict is a real final-SQL blocker for the Recovery state-transition trigger/check portion only. It must not block v1-v4 schema generation or unrelated v5 projection DDL.

Until the authoritative Recovery contract is reconciled:
- Create the source-explicit `recovery_sessions` columns and primary key only.
- Preserve `recovery_observations.evidence_id NOT NULL` and its explicit FK.
- The Recovery state literals, nine allowed edges, terminal combinations and immutable identity rules are now sourced from the reconciled WP03 Recovery contract and implemented in v5 candidate SQL.
- The exact SQLite 3.37.0 candidate suite verifies allowed/forbidden transitions, terminal immutability, DELETE rejection and field CHECK combinations.
- Evidence association/trust semantics remain enforced by the Recovery/Coordinator application layer; `evidence_id NOT NULL` plus FK only proves a registered Evidence reference.

## 6. Migration implementation contract

Every version is one transaction with:
1. Preconditions and exact prior version check.
2. DDL/data changes for that version.
3. Version-specific postflight checks.
4. Insert exactly one `schema_migrations` row with the published checksum and measured execution duration.
5. Set `PRAGMA user_version` to that version.
6. Commit only after all checks pass; any error rolls back the entire version.

The runner must reject unknown, partial, unsupported, or fingerprint-mismatched databases. It must not guess legacy table names or overwrite unknown databases. v2 must verify source/target counts, primary-key sets, and content digests. v6 must preflight existing results before installing final guards.

This document does not authorize changes to B-01 Runner/runtime. Migration files may be authored as candidates and tested in an isolated WP02 harness; integrating them into the protected B-01 release path is a separate controlled step.

## 7. Candidate artifact plan

Generate candidate artifacts under:

`docs/design/clea-v1/sql-candidate/`

- `v0001_baseline_core_schema.sql`
- `v0002_legacy_taskstore_import.sql`
- `v0003_authorization_and_confirmation_schema.sql`
- `v0004_attempt_idempotency_and_audit_schema.sql`
- `v0005_state_projection_and_recovery_schema.sql`
- `v0006_results_final_guards.sql`
- `MIGRATION-CANDIDATE-MANIFEST.md`

The `sql-candidate` directory is explicitly non-production. Candidate files must include comments for unresolved gates and must never silently choose an unapproved constraint. Each file is to be executed by the isolated SQLite 3.37.0 harness; final promotion requires the runtime and upstream gates in §§3–6 to close.

## 8. Acceptance checklist

- [x] 22 tables appear exactly once in the ownership map and the candidate SQL table inventory is checked on exact SQLite 3.37.0.
- [x] Candidate fresh-path v1→v6 SQL executes on SQLite 3.37.0.
- [x] No unresolved enum/JSON/FK invention is used to force application-layer payload semantics into SQL.
- [x] Candidate triggers are checked against the authoritative catalog and exact inventory tests.
- [x] Fresh-path migration rollback and whole Fresh Init rollback are verified at every version.
- [x] Postflight `foreign_key_check`, `integrity_check`, and `quick_check` pass.
- [x] Candidate Manifest records exact SQL artifact checksums and per-version source/target fingerprints.
- [x] B-01 files/runtime/security gates remain unchanged.
- [ ] Complete legacy v1→v6 semantic import, including `task.received` Audit Event and `RECEIVED` Projection.
- [ ] Implement and test the production WP02 MigrationRunner on real database files.
- [ ] Freeze stable diagnostic identifiers/text and bind the released manifest to production Runner behavior.

## 9. Current conclusion

WP02-A design freeze and fresh-path SQL candidate generation are complete for the current 22-table schema family. Exact SQLite 3.37.0 CI [49459864369](https://github.com/junctioner/local_agent/actions/runs/49459864369) verifies the fresh v1→v6 candidate sequence, Genesis/hash vectors, all fresh-path rollback points, and schema integrity.

WP02 is not yet a released migration system. The remaining work is no longer broad schema design: it is (1) full legacy v1→v6 semantic import, (2) production MigrationRunner implementation and file-backed fault injection, and (3) final error-catalog/manifest release binding. Keep candidate SQL explicitly non-production until those gates pass.


## 10. Existing Library v0001.sql artifact reconciliation

A Library search on 2026-12-15 found two prior user-owned files named `v0001.sql` and `v0001(1).sql` (47,515 bytes and 26,314 bytes). They are not files in the current branch's WP02 SQL candidate directory and must not be treated as the current authoritative migration.

Both files are variants of the same older 15-table Fresh-only schema family. The 47,515-byte candidate has 25 indexes and 65 triggers, identifies itself as validated on SQLite 3.46.1, and contains additional B-01.9 hardening compared with the 26,314-byte earlier variant (15 indexes and 17 triggers). Their table family includes `authorization_decisions`, `ingress_receipts`, `confirmations`, `attempts`, `capability_tokens`, `operation_idempotency`, `events`, `artifacts`, `deliveries`, and a Recovery model with `recovery_type` / `observations_count`. The current WP02 field-level specification instead defines 22 tables, including `task_revisions`, `task_conflicts`, `authorization_requests`, `risk_notice_snapshots`, `confirmation_views`, `execution_attempts`, `idempotency_keys`, `audit_transactions`, `audit_events`, five projections, and `recovery_observations.evidence_id`.

These are two revisions of the same older schema family, but that family is materially different from the current WP02 22-table schema. The Library candidates also embed a different Genesis/event-chain convention and a different Recovery state model. Therefore:
- Do not copy, rename, upload, or patch either Library `v0001.sql` into the current branch as WP02 v1.
- Do not combine tables or triggers from that file with the 22-table WP02 schema.
- Preserve those Library files as historical candidate artifacts; this freeze does not mutate or delete them.
- Generate new SQL exclusively from the current 22-table Field-Level DDL Specification and its reconciled upstream contracts.
- The candidate manifest must record the schema family/version and explicitly reject the old table inventory as a fingerprint mismatch.

This discovery is a concrete source of prior non-convergence: the same `v0001.sql` label referred to a different schema family. The current branch now has an explicit canonical schema boundary.


## 11. WP02-B candidate generation started

The isolated candidate directory now contains:
- v1 source-explicit baseline tables and the explicit Results index;
- v3 authorization/confirmation/token tables;
- v4 attempt/idempotency/audit tables, the four source-explicit audit append-only triggers, and four source-explicit audit indexes;
- v5 five Projection tables and two Recovery tables, with Recovery status guards intentionally withheld.

The current candidate set has 22 canonical table definitions across v1/v3/v4/v5. v2 and v6 have no SQL file yet and are explicitly blocked in `sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md`. The set is therefore not a sequential v1-v6 migration and must not be promoted or installed.

Two isolated test modules now target the actual candidate SQL. The exact SQLite 3.37.0 workflow runs:
- v1 candidate unit checks;
- v1+v3+v4+v5 schema integration checks;
- existing WP02 isolated FK experiments;
- the existing B-01 baseline suite and protected fingerprint check.

The integration test does not claim coverage of the missing v2/v6 migration behavior, Recovery state transition guards, unresolved composite constraints, or the final MigrationRunner transaction/rollback path.


## 12. Candidate trigger implementation update

The isolated candidate SQL now implements 21 named triggers from the proposal catalog:
- v1: TRG-001–008 (immutable guards for task revisions, conflicts, Results v1, and Evidence);
- v3: TRG-011–017 (risk/confirmation snapshot immutability and Capability Token identity/state/delete guards);
- v4: TRG-018–021 (four authoritative Audit Event/Transaction append-only guards);
- v5: TRG-025–026 (Recovery Observation append-only guards).

The v1 Results UPDATE guard is explicitly temporary and must be atomically replaced by the single v6 binding/immutability UPDATE guard. The v1 Results DELETE guard remains a temporary-name candidate pending the final catalog decision.

The following trigger families remain deliberately absent:
- v2 legacy snapshot guards, because actual legacy table names depend on the exact legacy source catalog;
- v3 same-authorization confirmation snapshot binding, pending the final composite key/FK closure;
- v5 Recovery Session identity/state/delete guards, because the state/field contract remains unresolved;
- v5 Projection checkpoint/object ownership guards, because object-specific binding is not fully represented by the current physical columns;
- v6 Results final guards, pending preflight/error-precedence/atomic-replacement closure.

The non-audit candidate trigger bodies use the proposal catalog's diagnostic identifiers. Those identifiers and error text remain proposed, not an accepted stable application-facing error API. The 21-trigger inventory is therefore an implementation candidate, not a frozen production inventory.

The last exact SQLite 3.37.0 run before the recovery_observations fixture arity correction passed B-01 (299 tests), existing FK experiments (11 + 14), and the v1 candidate test (7), but failed the v1/v3/v4/v5 integration fixture at the 8-vs-9 placeholder mismatch. The fixture was corrected in commit `bfda3978a8a57c4ab731ecb255980f4f2b8f629b`; a fresh exact-runtime CI result is still required before reporting the integration suite as passed.


## 13. Candidate composite identity constraints

The candidate SQL was expanded to implement the database-expressible relationships catalogued in the WP02 composite-FK closure:
- task revision digest is part of the exact parent key referenced by authorization requests;
- authorization request is bound to the same task and revision in execution attempts;
- token and authorization request are bound as one parent row for attempts;
- previous attempts, idempotency keys, Results, and Evidence use attempt/task composite identity where the current fields and NULL semantics permit;
- audit event task/revision references are all-null or all-non-null;
- audit events expose composite parent keys for Projection checkpoint sequence and object identity;
- Recovery Observations use composite attempt/task and Evidence/task references while preserving nullable task/attempt behavior.

The exact SQLite 3.37.0 workflow is currently validating this expanded SQL candidate in run `49454195762`. The previous successful run `49453670187` validates the prior candidate generation (21 triggers and corrected Recovery Observation test fixture), not the newer composite-key changes.

These remain candidate constraints pending formal synchronization of Field-Level DDL / Schema Catalog / Migration Matrix and acceptance of the DDL decisions. The expanded test suite includes cross-task negative cases, cross-authorization snapshot rejection, digest mismatch rejection, and Projection event/object mismatch rejection.


## 14. v1–v6 candidate SQL paths now exist

The candidate directory now contains SQL artifacts for all six migration versions:
- v1 fresh baseline plus a separate fingerprint-gated three-table legacy rename path;
- v2 fresh-source no-op and separate known-legacy TaskStore import path;
- v3 authorization/confirmation/token schema;
- v4 attempt/idempotency/audit schema;
- v5 Projection/Recovery schema;
- v6 Results preflight and final guard replacement.

The supported legacy TaskStore v0 source fixture has exact SQLite schema fingerprint:
`a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`.
This fingerprint is restricted to the exact three-table source contract; unknown/partial schemas fail closed.

The v2 legacy candidate imports tasks, revision 1, and conflict facts; legacy task_results remain in the read-only `legacy_task_results` snapshot and are not copied into canonical Results. The v2 fresh path is a schema no-op but advances the migration ledger/user_version through the Runner.

The v6 candidate preflights historical Results, then atomically replaces the two temporary v1 Results guards with one binding-aware UPDATE guard, one INSERT guard and one DELETE guard. Its exact SQLite 3.37.0 test verifies valid and invalid binding behavior, update error precedence, delete rejection and rollback on failed preflight.

Exact SQLite 3.37.0 runs:
- `49455081233`: B-01 299; WP02 11+14 existing FK experiments; v1 7; v1-v5 integration 16; legacy fingerprint 1; v2 legacy import 4 — all passed.
- `49455455597`: same coverage plus v6 Results guard 7 — all passed.
- `49455968550`: verifies latest fixed fingerprint assertion, valid preexisting v6 Results path and fresh-source v2 no-op/ledger path; pending at the time of this update.

All six versions are candidate artifacts only. A real MigrationRunner full-path test, legacy event/projection import, Recovery Session guards, Genesis/hash initialization, final artifact checksums and WP02 runtime fingerprint remain release gates.


## 15. Recovery, R3/R4 and Genesis candidate implementation

The current SQL candidate now maps additional upstream WP03 contracts:
- v3 adds an INSERT guard requiring a risk snapshot for R3/R4 and validating same authorization + challenge identity; the same-authorization composite FK remains the relational enforcement.
- v5 adds the six Recovery Session status values, six trigger values, terminal field combinations, the nine allowed state edges, immutable identity/start fields, terminal timestamp/digest immutability and DELETE prohibition.
- v1 Fresh Init accepts Host-bound `installation_id`, `database_created_at_utc`, and `applied_at_utc` parameters, then initializes Genesis version/hash, empty ledger head, JCS/hash profile versions and the initial sequence-1 profile range in the same v1 transaction.
- v1 protects `genesis_version` and `audit_hash_profile_range:*` metadata rows against UPDATE/DELETE. `last_event_sequence`, `last_event_hash`, and `schema_format_version` remain updateable by their controlled UoWs.

The Genesis hash is recomputed from UTF-8 `CLEA-AUDIT-GENESIS-V1` and compared with the authoritative constant. The profile value is stored as the exact JCS object specified by WP03. No Genesis event or synthetic historical business event is inserted.

Run `49456942058` passed the Recovery Session and R3/R4 additions on exact SQLite 3.37.0, including the 20-test v1/v5 integration suite and fresh v1-v6 candidate harness. Run `49457726610` adds Host-bound Genesis/profile initialization and append-only metadata tests; pending completion.

Remaining WP03 gate: verify the full 894-byte canonical event/hash fixed vector and implement EventStore transaction-group/head updates; schema initialization alone does not prove runtime hash-chain correctness.


## 16. Exact SQLite 3.37.0 candidate acceptance result

Run `49459864369` passed:
- exact SQLite 3.37.0 + JSON1 and CPython 3.10.12 linked against that runtime;
- B-01 299 tests, 0 failures/errors;
- WP02 75 tests across composite FKs, Genesis/hash vectors, v1/v5 integration, exact legacy fingerprint, both v2 paths, v6 Results guards and full fresh v1→v6 candidate migration;
- Fresh Init applies v1–v6 and Genesis/profile metadata in one transaction; injected failure at each version rolls the entire database back to empty;
- per-version migration failure injection, ledger/user_version rollback and postflight `foreign_key_check`, `integrity_check`, `quick_check`;
- exact SHA-256 of all eight SQL artifacts.

Fresh candidate target Schema Fingerprint:
`be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`.

The exact SQL checksums and per-version source/target fingerprints are frozen in `sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md`.

This closes the fresh-path SQL candidate generation and exact-runtime verification stage. It does not close production MigrationRunner implementation, the full legacy v1→v6 import path (including `task.received` audit event + `RECEIVED` Projection), or EventStore five-event runtime atomicity. Candidate SQL remains separate from the protected B-01 production migration path.


The existing B-01 `SQLiteFreshInitRunner`, `SQLiteMigrationRunner` and `manifest-v1.json` are not compatible with WP02 as-is. Their baseline identity, metadata/event representation, bound-parameter handling and FK postflight timing differ. The separate [WP02 Runner/Manifest v2 Integration Spec](./B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md) records the exact adapter/new-runner contract. B-01 remains unchanged.


## 17. Manifest v2 and legacy source path expansion

The separate WP02 Manifest v2 loader and fresh profile manifest are now committed:
- `host/clea_host/infrastructure/wp02_migration_manifest.py`
- `host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json`
- `tests/test_wp02_migration_manifest.py`

The loader validates a distinct `clea-wp02-v1` baseline, exact source kind/fingerprint selection, contiguous schema-kind/fingerprint chain, canonical artifact checksums, named SQL parameter declarations, safe repository-relative paths and the v4 FK-check threshold. It does not alter the protected B-01 loader.

A combined legacy v1 artifact now exists at `sql-candidate/v0001_legacy_taskstore_baseline_bundle.sql`, so the rename and baseline can be one transaction and one checksum unit. A schema-only legacy v1→v6 test has also been added. The first exact-runtime run exposed a fixture fingerprint mismatch because the test duplicated the legacy DDL with different SQL text; the test now imports the canonical `LEGACY_DDL` tuple from the frozen source-fingerprint test. Exact-runtime rerun is pending. This schema-only test intentionally does not claim the required legacy `task.received` event and `RECEIVED` Projection import.


## 18. Superseding status — fresh candidate path verified (2026-12-15)

This section supersedes earlier progress snapshots in §§11–17 where they describe v2/v6 as absent, Recovery guards as unresolved, Genesis initialization as pending, or fresh v1→v6 execution as unverified. Those statements were historically accurate when written but are no longer current.

Authoritative current evidence:
- Exact SQLite 3.37.0 CI: [49459864369](https://github.com/junctioner/local_agent/actions/runs/49459864369), success.
- B-01 protected baseline: 299 tests passed.
- WP02 exact-runtime suite: 75 tests passed across FK experiments, v1, Genesis/hash vectors, v1-v5 integration, legacy fingerprint, v2 import, v6 Results guards, and fresh full-migration/Fresh-Init harness.
- All eight candidate SQL artifacts have exact SHA-256 checksums recorded in `sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md`.
- Fresh target Schema Fingerprint: `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`.

Remaining release gates are precisely those listed in the Candidate Manifest §6. In particular, the successful full fresh-path test harness is not the production MigrationRunner and does not prove the legacy event/Projection semantic import or WP03 EventStore runtime five-event atomicity. No production release claim is made.



## 19. WP02 production Runner candidates added

Two WP02-only implementation candidates now exist, leaving all protected B-01 migration code untouched:

- `WP02SQLiteMigrationRunner`: one-version-per-transaction upgrade path for an existing WP02 database, with Ledger/profile/fingerprint checks, lock-and-reread, deferred FK postflight threshold, schema_format_version update, and COMMIT outcome inspection.
- `WP02SQLiteFreshInitRunner`: whole-database v1→v6 Fresh Init in one transaction, Host-bound installation ID/timestamps, per-version fingerprint/integrity/quick/FK postflight, and COMMIT outcome inspection.

File-backed suites were added:
- `tests/test_wp02_sqlite_migration_runner.py`: 7 tests, including actual v1→v6 artifact upgrade, fail-closed state checks and injected DDL rollback.
- `tests/test_wp02_sqlite_fresh_init_runner.py`: 3 tests, including whole-database rollback after injected failure at each of six versions and refusal of non-empty databases.
- The 13-test WP02 Manifest v2 suite and the additional legacy schema-only v1→v6 test are also included in the exact-runtime workflow.

Exact-runtime CI runs triggered for these additions:
- [49463386143](https://github.com/junctioner/local_agent/actions/runs/49463386143): MigrationRunner + Manifest v2 suites.
- [49463413055](https://github.com/junctioner/local_agent/actions/runs/49463413055): adds Fresh Init Runner suite.

At the time of this update both exact SQLite 3.37.0 runs were still building their pinned runtime. Their outcomes must be checked before marking either Runner candidate verified. The previously passed run [49459864369](https://github.com/junctioner/local_agent/actions/runs/49459864369) remains the 75-test fresh SQL candidate baseline and does not include these new file-backed Runner tests.


The exact-runtime result for the first two Runner additions is now available:
- [49463386143](https://github.com/junctioner/local_agent/actions/runs/49463386143) passed: 299 B-01 tests and 96 WP02 tests, including the 13-test Manifest v2 suite and 7 file-backed WP02 upgrade Runner tests.
- The same run executed the schema-only legacy v1→v6 path and emitted the full legacy fingerprint chain. Its final schema-only fingerprint is `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`. The chain is recorded in the Candidate Manifest §2.1. This is not a runnable legacy profile because the required `task.received` Audit Event and `RECEIVED` Projection are intentionally absent.
- [49463413055](https://github.com/junctioner/local_agent/actions/runs/49463413055) exposed one test expectation error: the new Fresh Init test expected 28 final triggers; the exact runtime observed 29, consistent with the v6 two-to-three Results guard replacement. The test expectation has been corrected.
- [49463822063](https://github.com/junctioner/local_agent/actions/runs/49463822063) is the exact-runtime rerun with the corrected 29-trigger assertion and the complete three-test Fresh Init Runner suite; pending completion at this update.



The corrected Fresh Init suite has now passed. Exact SQLite 3.37.0 run [49463822063](https://github.com/junctioner/local_agent/actions/runs/49463822063) completed successfully with 299 B-01 tests and 99 WP02 tests. This includes:
- 13 Manifest v2 tests;
- 7 file-backed upgrade Runner tests;
- 3 file-backed whole-database Fresh Init Runner tests;
- 5 full candidate migration tests, including the legacy schema-only v1→v6 path;
- all prior FK, Genesis/hash, v1/v5, legacy fingerprint/import and v6 Results suites.

Fresh Init passed the exact final 22-table/29-trigger inventory and whole-database rollback after injected failure at each of the six migration versions. The earlier failure in run 49463413055 was solely the test expecting 28 triggers; the exact runtime correctly observed 29, and the assertion was fixed.

The upgrade Runner's failure-injection test has now been strengthened to test each upgrade version v2–v6, rather than only v3. Exact-runtime rerun [49464195873](https://github.com/junctioner/local_agent/actions/runs/49464195873) is pending. This is the remaining immediate verification gate before shifting effort to the legacy semantic import and EventStore integration.



The expanded upgrade rollback matrix has passed. Exact SQLite 3.37.0 run [49464195873](https://github.com/junctioner/local_agent/actions/runs/49464195873) passed 299 B-01 tests and 99 WP02 tests, including:
- all 13 Manifest v2 tests;
- all 7 file-backed upgrade Runner tests, now injecting a post-DDL failure at each version v2–v6 and proving schema, Ledger, user_version, schema_format_version and fingerprint return to the prior version;
- all 3 file-backed Fresh Init Runner tests, including whole-database rollback at each v1–v6 failure point;
- all candidate SQL, legacy schema-only path, Genesis/hash vectors, FK and integrity checks.

This closes the immediate fresh-path candidate and Runner rollback verification stage. It does not close the legacy semantic import. The remaining precise gap is that the legacy source has no original `request_id`, while `task.received` requires one; see [WP02 Legacy Semantic Import Contract Gap](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md). Do not publish the legacy Manifest profile until the Host-owned migration request identity rule and WP03 EventStore/Projection integration are implemented and tested.



## 20. Legacy RequestId rule resolved; latest exact-runtime verification

The Host migration request identity gap is now resolved by the authoritative M2.9.6 §3.2.1 addendum:
- Legacy TaskStore v0 has no original request_id.
- Host allocates a fresh typed `RequestId` through `IdGenerator.new_request_id()` for each imported task.
- The generated ID identifies the migration observation, not the historical transport request.
- The event remains explicitly tagged `source_type='legacy_migration'`; it is not derived from task_id, digest, conflict key or timestamp.
- The IdGenerator Port, SecureIdGenerator implementation, and two dedicated tests are committed.

Latest exact SQLite 3.37.0 run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126) passed:
- 301 B-01 tests, including both RequestId generation tests;
- 99 WP02 tests, including Manifest v2, file-backed upgrade Runner, whole-database Fresh Init Runner, full fresh v1→v6 and legacy schema-only v1→v6 tests;
- exact SQL checksums, target fingerprint, FK/integrity/quick checks and all per-version rollback assertions.

The only major remaining WP02 release blocker is no longer a RequestId design question. It is implementation of the WP03 EventStore/TransactionCoordinator path that appends one `task.received` migration-observation event per imported task and creates the matching `RECEIVED` Projection atomically in the v5 legacy migration UoW. The legacy Manifest profile remains withheld until this semantic path, source/target reconciliation and exact-runtime tests pass.


## 21. Legacy event payload conflict and WP03 stage gate

The RequestId mapping is resolved and exact-runtime verified, but the full legacy semantic path is not ready to implement. The current authoritative register is [B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md):
- LEG-01 remains open: M2.9.2 §6.4 requires the legacy created_at_utc to be retained in the task.received payload, while strict task.received@1 only declares request_id/task_digest/source_type. Resolve through a versioned event-schema amendment or an explicit authoritative correction; never insert an undeclared payload field.
- LEG-03 exact migration actor_id remains open; source=migration and actor type Host are known.
- LEG-05 per-task versus batch occurred_at capture remains open.
- LEG-07 task_state_projection.updated_at_utc source remains open.

WP03's stage gate remains binding: do not begin WP03 EventStore implementation until WP00 E1, WP01 E1 and WP02 E1 pass. The legacy Manifest profile remains excluded until these gaps and the EventStore/Reducer implementation are closed and exact-runtime tested.
