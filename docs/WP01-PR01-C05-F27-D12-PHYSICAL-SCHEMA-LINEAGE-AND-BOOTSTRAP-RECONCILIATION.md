# WP01 PR01 — C05-F27 D12 Physical Schema, Lineage and Bootstrap Reconciliation

- Status: **D12 DESIGN FRAMEWORK CLOSED; PHYSICAL DDL / MIGRATION ORDER NOT FROZEN; IMPLEMENTATION READINESS BLOCKED BY D05 EVIDENCE**
- Date: 2026-12-14
- Working baseline: `design/wp01-pr01-readiness-closure`
- Related: M2.9.2 §§4.1–4.2, 6, 8–9; M2.10.7 WP02 §§6–7; C05-F18, F19, F20, F24, F25, F26; C05-F21 D05/D11/D12
- Scope: reconcile the physical-design responsibilities and safe transition order without inventing executable DDL, table names, migration ordinals or runner behavior.
- Runtime code, DDL, migration artifacts, database access, backup/restore execution and tests: **NOT AUTHORIZED / NOT PERFORMED**.

## 1. Decision

D12 is closed at the **design-framework** level only. The architecture now has a consistent separation of:

1. immutable migration artifacts and their lineage;
2. per-database migration application evidence;
3. legacy source inventory and source disposition;
4. derived Host admission mode; and
5. backup/recovery state.

This reconciliation does **not** freeze the physical implementation. D05 remains partial because the repository audit found no executable migration runner, original v1–v6 migration modules, manifest/registry implementation or SQLite migration tests on the audited ref. In particular, original-v2 transaction atomicity and its ability to bypass/remove a proposed C1 guard are unverified.

Consequently, exact DDL, physical object names, trigger definitions, ledger schema, migration numbering, artifact ordering, transaction boundaries and crash-recovery mechanics remain open until the actual runner/artifact contract can be inspected and tested. Do not treat this document as permission to implement or execute a migration.

## 2. Physical ownership model

The following are logical ownership boundaries, not proposed SQL object names.

| Information | Authoritative owner | Required invariant |
|---|---|---|
| Original M2.9.2 migration history | Original `schema_migrations` and its immutable artifacts | Existing rows/checksums are preserved; no fabricated v2 row and no rewritten applied artifact |
| Active C1 lineage identity | C1 lineage state/manifest contract | Exactly one active lineage, or admission remains blocked |
| C1 artifact application history | C1 lineage application record contract | An artifact is recorded as applied only with its exact manifest identity/checksum and successful postconditions |
| Physical schema version mirror | SQLite `user_version`, subject to the selected lineage contract | Consistency signal only; never the sole lineage selector |
| Legacy source inventory | Immutable source-inventory contract | Complete, deterministic inventory tied to the identified source population |
| Legacy source disposition | Separate disposition state and transition history | Only `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED`, or `LEGACY_IMPORT_COMPLETED`; never overloaded into migration version or Host mode |
| Host admission | Derived by F26 startup preflight | Never persisted or reused as proof that the underlying facts remain valid |
| Backup/recovery evidence | Recovery/backup contract | Must identify one consistent database state, including WAL-relevant contents and lineage/disposition evidence |

The physical design must preserve these boundaries even if implementation later chooses a different number of tables or combines compatible records. Combining storage does not permit combining semantics.

### 2.1 Original ledger and C1 lineage ledger

- The original `schema_migrations` ledger remains the historical record for the original lineage.
- C1 uses a separately identified lineage/application record contract as described by F20/F24.
- After a verified C1 bootstrap, the original ledger is frozen as historical evidence for that database; future artifact selection is exclusively from the active C1 manifest.
- No migration runner may infer that original v2 is pending and execute it after C1 activation.
- No synthetic original-v2 row is inserted to make the original ledger appear contiguous.
- The exact coexistence, schema ownership, read-only/freeze enforcement and consistency checks between these records are not physically specified here. They require inspection of the actual runner and migration artifacts.

### 2.2 Source inventory and disposition

- Inventory records must bind to the exact preserved source population and deterministic inventory algorithm.
- Current disposition and append-only transition history must be mutually reconcilable after restart and restore.
- `NO_LEGACY_SOURCE` requires positive evidence of a verified pristine/no-source population; it is not a default for missing data.
- `LEGACY_IMPORT_DEFERRED` means legacy facts remain snapshot-only and must not be represented as active Task, TaskRevision, Conflict, lifecycle Event or Projection records.
- `LEGACY_IMPORT_COMPLETED` requires a separately specified forward-import contract and complete row-level reconciliation. It cannot be inferred from the presence of active tables or a migration version.
- Inventory and disposition must remain distinct from the active migration ledger and derived Host admission mode.

Exact table names, columns, keys, trigger SQL and digest framing remain unfrozen. F19/F20's proposed relation model is the semantic source; this addendum does not silently promote a proposal into executable schema.

## 3. Compatibility fence and object ownership

F24 remains the adopted logical two-fence direction:

1. the C1-aware runner selects only the exact active lineage manifest; and
2. a durable database-level compatibility fence rejects original-v2 application and prevents deferred legacy source rows from being promoted into the active graph.

The fence must be owned by the C1 bootstrap contract and validated by the C1-aware runner before migration and Host admission. Its durable condition is the active C1 lineage/source disposition, not an in-memory Host flag.

The physical implementation must eventually define:
- exact protected ledger identity and the operation(s) that must be rejected;
- complete coverage of active Task/Revision/Conflict/Event/Projection creation paths;
- guard object identity, definition fingerprint and postcondition verification;
- permitted maintenance bookkeeping while deferred;
- behavior for completed forward import;
- interaction with foreign keys, table rebuilds, schema changes and migration transaction boundaries; and
- recovery behavior if any guard is absent, altered or contradictory.

**Limitation retained from F25:** SQLite triggers/guards are defense-in-depth, not a security boundary against a process with unrestricted schema-modification privileges. The actual original v2 runner/artifact is unavailable on the audited ref. Therefore the old-runner bypass/drop resistance and full rollback property are NOT PROVEN. Do not describe the database guard as a proven barrier until the exact original artifact and runner are available and adversarially tested.

## 4. Bootstrap and transition ordering

The design sequence below is normative as an ordering framework. It is not an executable migration plan and does not assign migration ordinals.

### Phase A — stop admission and establish ownership

1. Host enters F26 `STOPPED_FOR_TRANSITION`; no new application UoW is admitted.
2. Drain and close every active UoW/connection.
3. Acquire the supported exclusive database ownership boundary. The current design assumes one Host process per database; a second process must fail closed.
4. Identify the database file and SQLite/runtime compatibility. An expected database open failure must not fall back to an empty database.

### Phase B — preserve and classify the pre-state

5. Create a consistent backup using the M2.9.2-approved SQLite Online Backup API path. Do not copy only the active main database file while WAL may contain committed state.
6. Verify backup readability/integrity and bind it to the source database identity and observed pre-state. Backup completion is a prerequisite, not proof that the migration is safe.
7. Inspect the complete original migration ledger, exact artifact checksums where artifacts are available, `user_version`, actual schema objects and relevant data graph.
8. Build/verify the complete legacy source inventory and classify the population against the F20 P0–P7 rules.
9. Require exactly one supported precondition. Unknown, mixed, partial or contradictory state remains `MIGRATION_BLOCKED` or `RECOVERY_BLOCKED`; do not guess or repair by synthesizing ledger records.

### Phase C — apply the selected lineage transition

10. Select only the exact bootstrap contract declared for the positively identified baseline.
11. Preserve all original migration artifacts, checksums and existing ledger rows.
12. Establish the C1 lineage state, C1 application-history baseline, source inventory/disposition and compatibility fence as one atomic bootstrap operation **only if the concrete SQLite DDL/data operations and actual runner can prove that boundary**.
13. If any required effect cannot participate in the same atomic boundary, stop: define an explicit durable transition/recovery protocol before implementation. Do not imply atomicity merely because the design uses the word bootstrap.
14. Never insert a synthetic original-v2 application record; never execute original v2 on a C1 database; never relabel a v2/v5/v6-applied database as deferred.

### Phase D — postconditions and Host re-admission

15. Verify exact active lineage and manifest, original-ledger preservation, C1 application records, source inventory/disposition, guard definitions/fingerprints, physical schema, data-graph constraints and SQLite integrity.
16. Verify backup/recovery state and that no deferred source fact has been promoted into the active graph.
17. Release exclusive transition ownership only after all postconditions pass.
18. Restart/reinitialize Host through F26 `STARTING`; rerun the complete startup preflight. Do not directly flip an in-memory mode to `NORMAL_ACTIVE`.
19. Derive exactly one Host mode. Deferred disposition maps to `MAINTENANCE_DEFERRED`; unknown or contradictory state remains blocked.

A failure before commit must leave the prior verified state intact if the selected transaction contract promises that property. A failure after commit but before successful postchecks must remain non-serving and enter the defined recovery path. The exact durable phase markers and restart behavior are implementation decisions that cannot be frozen without the actual runner.

## 5. Population rules retained

| Observed population | D12 rule |
|---|---|
| Verified pristine/no legacy source | Candidate for fresh C1 initialization with explicit `NO_LEGACY_SOURCE`; not inferred from an empty-looking database |
| Legacy source present, no conflicting target migration | Candidate for C1 bootstrap and `LEGACY_IMPORT_DEFERRED` only after full inventory and snapshot preservation |
| Exact original v1 applied, v2 pending | Never run original v2 after C1 selection; bootstrap only from a verified accepted v1 baseline with a working compatibility fence |
| Original v2/v5/v6 applied | Preserve original lineage and active graph; never relabel as deferred; any conversion requires a separate evidence-preserving forward-remediation design |
| Missing/checksum-mismatched/non-contiguous ledger, inconsistent `user_version`, partial schema or unexpected active graph | Block; do not fabricate ledger rows or infer a safe baseline |
| Multiple/mixed lineage markers, absent/altered guards, unbound disposition/inventory, or uncertain restore state | Block; require explicit recovery/remediation |

The F25 external facts remain unresolved: artifact publication/distribution history and deployed database populations are unknown. This does not become known by completing a design document.

## 6. Exact physical decisions intentionally not frozen

The following must remain **OPEN** until D05 has actual source and test evidence:

- concrete names, columns, constraints, indexes and STRICT/WITHOUT ROWID choices for lineage, inventory and disposition storage;
- exact trigger/guard SQL, object names, fingerprints and full write-path coverage;
- canonical manifest bytes, digest framing, signature/trust model and baseline fingerprint encoding;
- exact ownership/precedence rules for the original ledger and C1 application ledger;
- exact bootstrap artifact identity, migration ordinals and artifact ordering;
- original-v2 transaction boundaries, rollback behavior and schema-change/bypass behavior;
- non-transactional side effects, if any, and their recovery protocol;
- crash-point state machine and idempotent restart behavior;
- exact SQLite Online Backup API implementation and restore validation;
- accepted physical/data fingerprints for each supported P0–P7 population;
- cross-process locking/ownership implementation and supported binary compatibility handshake.

Do not copy proposed names or illustrative DDL from F19/F20/F24 into production migrations as if they were already reconciled. Do not alter M2.9.2 v1–v6 artifacts or checksums.

## 7. D12 exit criteria

### Closed at design-framework level
- [x] Migration lineage, application history, source inventory/disposition, Host admission and recovery are separate authoritative concerns.
- [x] Original migration ledger/artifacts are preserved; no synthetic v2 row is permitted.
- [x] C1 runner selection and durable compatibility fence remain a two-layer design.
- [x] Deferred source facts cannot be partially promoted into the active graph.
- [x] v2/v5/v6-applied populations retain original lineage and are not silently reclassified.
- [x] Transition ordering is reconciled with F26 Host quiescence, UoW drain, exclusive transition and full restart preflight.
- [x] WAL-consistent backup and fail-closed recovery requirements are retained.

### Still open; blocks physical freeze and migration readiness
- [ ] Inspect and prove the exact original runner and immutable migration artifacts.
- [ ] Prove original-v2 transaction atomicity and test whether it can bypass/remove the proposed fence.
- [ ] Freeze concrete DDL, trigger coverage, ledger ownership and manifest/fingerprint formats.
- [ ] Implement and fault-injection test bootstrap, interruption, restart, backup and restore.
- [ ] Obtain authoritative external artifact-history and deployed-database population evidence.

## 8. Updated readiness interpretation

- D12: **DESIGN FRAMEWORK CLOSED; PHYSICAL DDL / MIGRATION SEQUENCE NOT FROZEN.**
- D05: **PARTIAL; remains the controlling blocker for C1 migration implementation readiness.**
- D11: design contract closed by F26; implementation and cross-process evidence remain open.
- C1 migration: **NOT IMPLEMENTATION-READY / NOT SAFE TO EXECUTE** on the evidence currently available.
- This does not block unrelated component design or separately authorized implementation work whose own prerequisites are satisfied.

## 9. Explicit non-authorization

This document does not modify M2.9.2 or M2.10.7, create DDL, assign migration numbers, modify migration artifacts, inspect a user database, create/restore a backup, run tests, change runtime code, enable an Executor, issue production credentials, execute a process, or merge/change PR #102.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
