# WP01 PR01 — C05-F15 C1 Deferred-Import M2.9.2 Migration Design Delta Candidate

- Status: **AUTHOR-SIDE DESIGN DELTA CANDIDATE — NOT AN OWNER-APPROVED M2.9.2 REVISION**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Related: M2.9.2 §§6–7; M2.9.3; M2.10.7 WP02; C05-F06–F14; TR-DIGEST; AUTH-31.2.4/.6/.7/.8
- Scope: specify the minimum M2.9.2 design consequences if the owners approve C1 snapshot-only legacy import deferral
- DDL, migration scripts, runtime changes, database access, tests and operational actions: **NOT AUTHORIZED**

## 1. Purpose and decision boundary

F06/F08 recommend C1 snapshot-only deferral as the safest interim treatment for legacy TaskStore rows whose historical TaskRevision digest/profile/schema provenance cannot be established. F07 identified that this is not a local change to one INSERT statement: M2.9.2 currently couples active Task anchors, non-null TaskRevision rows, conflict rows, v5 migration events and projections through foreign keys and transaction semantics.

F11 identified the need to separate schema migration progress from legacy source disposition. F12 found deployed database population and external artifact history unknown; deployment compatibility planning therefore remains conservative. F13 mapped P0–P7 to Host capability admission. F14 confirmed that a committed v2/v5 migration does not establish historical digest/event/projection trust.

This document turns those findings into a candidate design delta for the M2.9.2 owner to approve, revise or reject. It is not a schema amendment, a migration plan ready to execute, or approval to implement C1.

**Candidate recommendation:** preserve legacy source tables as immutable, non-authoritative snapshots; do not import unresolved legacy tasks into active `tasks`, `task_revisions`, `task_conflicts`, task event ledger or projections; record deferred source disposition through a separately owner-approved durable mechanism; keep Host non-serving for TaskRevision-dependent and business-write operations until an approved import contract or proven mapping exists.

## 2. Existing M2.9.2 assumptions that conflict with C1

| Existing design element | Existing behavior | C1 consequence |
|---|---|---|
| v1 | Renames complete legacy tables to `legacy_*`, creates target baseline schema and ledger | May remain as a snapshot-preservation step only if durable deferred disposition and restart semantics are defined |
| v2 | Imports every legacy task as revision 1; maps legacy conflicts into target conflicts | Must not run for rows without approved digest/profile/schema mapping |
| `tasks.current_revision` | Non-null and deferred composite FK to `task_revisions` | Cannot create active Task anchor without a valid authoritative revision |
| `task_revisions` | Requires non-null digest, canonical payload, schema version and source type | C1 cannot use placeholder, copied legacy digest or inferred version |
| `task_conflicts` | References active task; digest facts are required | Legacy conflicts cannot be copied into active target conflicts without active task/revision mapping |
| v5 | Creates `task.received` migration event and RECEIVED projection for each imported legacy task | Must not create active task event/projection for a task that was not imported as an authoritative TaskRevision |
| legacy results | Retained as read-only snapshots and not promoted | Preserve this rule; keep unverified status |
| fresh database v2 | Completes as verified empty import | Must distinguish a positively verified no-source installation from a legacy-present deferred installation |

Therefore, C1 is not achieved by merely skipping v2 inserts while continuing to create active task anchors, conflicts, events or projections. The whole active graph must remain referentially complete.

## 3. Candidate target outcomes and source-disposition semantics

The following are conceptual source-disposition outcomes, not proposed literal persisted enum values. Exact storage representation remains the M2.9.2 owner's decision.

| Concept | Required meaning | Not equivalent to |
|---|---|---|
| `NO_LEGACY_SOURCE` | Complete authoritative preflight positively establishes no supported legacy source exists for this installation/migration path | Missing table due to partial schema, failed read, unknown schema |
| `LEGACY_IMPORT_DEFERRED` | Supported legacy source positively detected and preserved; no authoritative TaskRevision import performed | Empty import, successful v2, active task graph |
| `LEGACY_IMPORT_COMPLETED` | All eligible source rows imported under an approved mapping/contract and complete source-target reconciliation passed | v1 snapshot preservation, partial import, ledger version alone |
| `MIGRATION_BLOCKED` | Host cannot safely proceed due to contradiction, unsupported/partial source, failed migration/postcheck or unresolved required state | Source disposition |
| `RECOVERY_BLOCKED` | Recovery/restore validation cannot establish a safe database state | Deferred import |

**Separation rule:** schema migration ledger and `PRAGMA user_version` continue to mean schema migration history/version only. They do not encode source disposition or Host serving permission. Host mode is derived only after schema ledger, source inventory, durable disposition and required integrity checks agree.

## 4. Candidate migration flow

This is a design flow only. It deliberately does not select physical columns/tables, exact state keys, new migration numbers or SQL.

### 4.1 Read-only preflight

1. Start Host in non-serving STARTING.
2. Open an existing database only in the approved existing-file mode; never fall back to CREATE_NEW after an open or validation failure.
3. Read SQLite identity/integrity, schema inventory, ledger/checksums, user_version and exact legacy source inventory.
4. Classify the source as positively verified fresh, exact supported legacy source, already-preserved legacy snapshot, known prior import state, or unknown/partial/contradictory.
5. Reconcile observed source inventory with any existing durable source-disposition fact.
6. If source inventory cannot be fully classified or contradicts durable disposition, stop in MIGRATION_BLOCKED.

### 4.2 Fresh database path

For a positively verified fresh database only:
- initialize the approved baseline schema through the explicitly controlled fresh-install path;
- run the schema migration sequence required for the supported Host version;
- establish the empty-source outcome only after the preflight has positively established no legacy source;
- verify ledger, user_version, schema fingerprint, integrity and required postchecks;
- only then allow Host to re-enter STARTING and complete NORMAL_ACTIVE admission.

Absence of expected legacy tables alone is insufficient to classify P0.

### 4.3 Legacy-present C1 path

For an exact supported legacy TaskStore:
- create and independently verify the M2.9.2 Online Backup API backup before mutation;
- preserve source tables exactly as read-only `legacy_*` snapshots using the approved v1 transaction, if the owner confirms that v1 snapshot preservation is compatible with the chosen durable source-disposition design;
- record the approved deferred disposition atomically with the relevant schema transition, or define a safe recoverable sequence with explicit crash-state reconciliation;
- do not import legacy tasks into active `tasks` or `task_revisions`;
- do not create active `task_conflicts` from legacy conflict rows;
- do not append task.received/task.schema_validated/task.revision_created events for deferred legacy tasks;
- do not create task-state projections for deferred legacy tasks;
- preserve legacy results and conflicts as historical source facts in the snapshot, without promoting them;
- run postchecks for snapshot identity, source inventory, ledger/user_version/schema, and read-only protections;
- admit only the owner-approved maintenance/diagnostic surface; business writes and TaskRevision/predicate RO-UoW remain denied under the C1 safest default.

### 4.4 Later approved import

A later import is not a retry of an unmodified old v2 script by default. It requires:
- approved Path A proven legacy profile mapping or Path B explicit versioned legacy-import contract;
- exact row eligibility and treatment of unmappable rows;
- a new reviewed migration design/artifact with immutable version and checksum, if the prior migration artifact has been published/applied;
- source snapshot and backup identity;
- all-or-nothing source/target reconciliation and deterministic retry/idempotency;
- explicit event semantics distinguishing migration provenance from original receipt history;
- projection construction only after authoritative source events exist and the reducer contract is approved;
- full postchecks and a fresh Host admission cycle.

No old migration artifact may be edited in place or silently repurposed.

## 5. Required graph invariants under C1

While source disposition is LEGACY_IMPORT_DEFERRED:

1. No active TaskRecord is created for a deferred legacy row unless it has a complete authoritative TaskRevision and satisfies the target composite foreign-key invariant.
2. No TaskRevision is created with a guessed, copied, placeholder or inferred digest/profile/schema version.
3. No active task conflict is created for a deferred legacy row when the target conflict's active task/revision relationship cannot be established.
4. No task.received event is synthesized to imply original receipt. No migration event is emitted for a task unless the approved import contract says an authoritative import occurred and defines the migration event semantics.
5. No RECEIVED task projection is created for a task that has no authoritative imported TaskRevision/event source.
6. Legacy result snapshots remain legacy/unverified and `execution_verified=false`; no normative result or result projection is created from them.
7. Exact TaskRevision readers never fall back to legacy snapshots.
8. The RO-UoW and predicate read path is not admitted in deferred mode; an unavailable read cannot be converted to valid MISSING.
9. Legacy snapshot compatibility, if later approved, is separately typed, read-only, non-authoritative and excluded from predicate proof.
10. No fresh active task intake is allowed in the same deferred database under the safest default. A mixed mode requires a separately approved isolation design.

## 6. Host operating mode and capability consequences

| Population / disposition | TaskRevision exact read | Predicate RO-UoW | Business writes / fresh intake | History diagnostics |
|---|---|---|---|---|
| Verified fresh, all gates pass | Allow after NORMAL_ACTIVE admission | Allow after admission | Allow after admission | Optional |
| Legacy present, C1 deferred | Deny | Deny | Deny | Restricted maintenance diagnostics; optional separate history view only by approval |
| Import completed under approved mapping | Conditional on row-level provenance and complete graph checks | Conditional on complete read-set/ledger checks | Conditional on all admission checks | Optional |
| Unknown/partial/contradictory | Deny | Deny | Deny | Restricted diagnostics only |
| Recovery/restore validation incomplete | Deny | Deny | Deny | Recovery diagnostics only |

A process may remain alive for controlled maintenance diagnostics, but it is not business-ready. No transport/application service that can mutate business state is exposed in deferred/blocked mode.

## 7. Crash, restart and transition requirements

The owner-approved contract must define the exact durable state and atomicity boundary. At minimum:

- If the v1 snapshot-preservation transaction does not commit, source tables remain in their original state and no completed/deferred state may be falsely claimed.
- If v1 commits but the durable deferred disposition does not, startup must detect the mismatch and block; it must not infer successful deferral from renamed tables alone.
- If the deferred disposition commits but source inventory or snapshot verification fails, Host remains blocked.
- Every restart returns to STARTING and repeats full source/ledger/schema reconciliation.
- A later import begins only after Host quiescence, all UoWs/connections closed, verified backup and exclusive migration ownership.
- Import failure must leave the prior deferred source disposition and snapshot intact, or a fully reconciled completed state; no partially active graph may be exposed.
- A process crash after commit but before service admission requires a complete restart preflight; no cached NORMAL_ACTIVE state is reused.
- Restore is a state transition: isolated restore, validation, explicit active-path approval, restart and complete preflight.

This candidate does not invent a lock primitive, generation token, lease, new persisted field or multi-process coordination mechanism. The owner must specify and prove cross-process exclusivity if multiple Host processes can access the same database.

## 8. Physical representation decision intentionally left open

Potential locations such as existing `installation_metadata`, a migration ledger extension, or a dedicated source-disposition record are not selected here. They have different atomicity, mutability, compatibility and recovery consequences.

The M2.9.2 owner must decide:
- authoritative storage location and exact key/value semantics;
- whether source disposition is installation-wide or per source inventory;
- how schema migration and source disposition commit/reconcile;
- how old Host versions behave when they encounter the deferred state;
- how backup/restore preserves the state and how source inventory is revalidated;
- how to distinguish fresh no-source from deferred legacy source after restart;
- whether an existing published migration sequence needs a new forward migration rather than an unpublished design edit.

No DDL, table, column, index, trigger, migration ID, enum or SQL is proposed by F15.

## 9. Deployment compatibility and artifact decision

F12 found no visible GitHub release or current Actions artifact in the inspected repository surfaces, but this does not prove no external artifact was distributed or no deployed database has applied v1/v2/v5.

Therefore:
- do not assume the existing v1/v2/v5 design is unpublished or unapplied;
- do not rewrite a migration file if any supported database may have applied it;
- classify unknown deployed population as P7 for planning until exact artifact and database evidence is available;
- if the migration is unpublished and no supported database applied it, the owners may approve a revised pre-release design before implementation;
- if published/applied or population remains unknown, define a separately versioned forward/remediation path preserving the immutable migration history;
- do not execute the candidate flow against a real database as part of this design audit.

## 10. Required owner decisions

1. **M2.9.2 Schema/Migration owner:** approve/revise the C1 source-disposition semantics and physical persistence/atomicity contract.
2. **M2.9.2 owner:** decide whether v1 snapshot preservation can remain as-is and how v2/v5 are revised or superseded.
3. **M2.9.3 Host owner:** approve STARTING/maintenance admission, no-RO-UoW/no-write behavior and restart/recovery reconciliation.
4. **TR-DIGEST owner:** define Path A or B prerequisites for any later TaskRevision import.
5. **M2.9.6 Event owner:** define migration event semantics; do not equate migration receipt with original receipt.
6. **Projection owner:** define projection creation only from approved authoritative events and source alignment.
7. **Host release/deployment owner:** establish artifact publication and deployed database population evidence; choose compatible forward path.
8. **Recovery owner:** approve backup/restore and crash-state recovery.
9. **Taxonomy owner:** map deferred/blocked/unavailable outcomes to existing dispositions without inventing ReasonCodes.
10. **Independent reviewer:** review the joined F06–F15 migration and trust package, independent of `bjw` and the material authors.

## 11. Acceptance criteria (design targets; not executed)

- Fresh no-source and legacy-present deferred states are positively distinguishable.
- Schema ledger/user_version are not overloaded as source-disposition or Host serving state.
- C1 creates no active Task/TaskRevision/conflict/event/projection for deferred legacy rows.
- All TaskRevision NOT NULL, uniqueness, immutability and FK invariants remain intact.
- Legacy source facts and results are preserved without relabeling or promotion.
- Startup/restart reconciles durable disposition with observed source inventory before exposing services.
- Deferred mode denies exact TaskRevision reads, predicate RO-UoW and all business writes under the safest default.
- Later import requires an approved mapping/contract, immutable migration artifact, verified backup and all-or-nothing reconciliation.
- Migration events are explicitly migration-origin and do not fabricate original request/receipt history.
- Projection is derived only from authoritative events; no projection substitutes for source or ledger proof.
- Failure/crash/restore cannot expose a partial active graph or stale serving mode.
- Published migration files/checksums are never modified in place.
- P0–P7 admission and P3/P4 trust requirements remain consistent with F13/F14.

No tests, database access, migration, restore, runtime operation or implementation were performed.

## 12. Gate disposition

| Gate | Status |
|---|---|
| C1 rationale and cross-contract impact | AUTHOR-SIDE ANALYSIS COMPLETE |
| M2.9.2 source-disposition semantics | OPEN — OWNER DECISION |
| Durable physical representation / atomicity | OPEN — OWNER DECISION |
| v1 snapshot-preservation compatibility | OPEN — OWNER DECISION + artifact population evidence |
| v2 import deferral/revision | REQUIRED — OWNER DECISION |
| v5 event/projection behavior | REQUIRED — M2.9.2/M2.9.6 owner decision |
| Host maintenance/read/write admission | CANDIDATE DEFINED; M2.9.3 OWNER APPROVAL OPEN |
| Later Path A/B import contract | OPEN — TR-DIGEST/M2.9.2 |
| Published/deployed artifact population | UNKNOWN — P7 planning default |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| DDL/migration/implementation/test authorization | NOT GRANTED |

## 13. Non-authorization

F15 does not amend M2.9.2/M2.9.3/M2.9.6/M2.10.7/M2.10.8, approve C1, select a physical persistence representation, add fields/tables/indexes/triggers/enums/ReasonCodes, define SQL or migration IDs, modify immutable migration artifacts, access or classify deployed databases, execute backups/restores/migrations/tests, generate digest vectors, backfill TaskRevision data, alter events/projections, enable fresh task intake during deferred mode, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.


## 14. C05-F16 — Approval evidence intake

F16 intake: `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`.

F16 does not change the C1 design candidate or claim it is approved. It defines the evidence needed for the M2.9.2, M2.9.3/TR-READ, TR-DIGEST, Canonicalization and applicable Event/Projection decisions, plus independent reviewer appointment and exact-revision review. No new approval, reviewer appointment or implementation authorization is recorded.
## 15. Superseding decision — F08/F20 C1 adoption and governance (2026-12-16)

F08/F20 have now adopted the C1 snapshot-only deferral design as the authoritative project decision. This supersedes F15's status as a merely proposed candidate and supersedes its statements that C1 itself awaits owner approval, multi-owner sign-off or independent review. F15 remains useful as historical design rationale and impact analysis; where it conflicts with the authoritative F08/F20 decision, F08/F20 govern.

The adopted disposition is:

- Legacy rows without provable TaskRevision provenance remain immutable, non-authoritative snapshots. They do not create active Task, TaskRevision, conflict, event or projection records.
- A positively verified legacy-present installation is classified LEGACY_IMPORT_DEFERRED and is maintenance-only: no business writes, ordinary business UoWs, TaskRevision exact reads or predicate verification.
- A positively verified fresh installation with no legacy source is NO_LEGACY_SOURCE; absence caused by partial/unknown schema or failed reads is not fresh.
- Unknown, mixed, partial, contradictory or unverified database state remains MIGRATION_BLOCKED; uncertain restore/recovery remains RECOVERY_BLOCKED. No automatic repair, downgrade, reclassification or fresh-database fallback.
- Any future import is a separately versioned, all-or-nothing forward operation under a new approved technical contract and immutable artifact. Original v1–v6 artifacts/checksums are immutable; C1 has a separate lineage, manifest, baseline predicates and per-lineage ledger.
- External release/deployment history remains unknown. Repository-visible absence is not proof that no artifact was distributed or no database applied a migration. Existing unknown populations remain P7/BLOCKED pending per-installation evidence.

The governance model is single-developer and assistant-led. The assistant selects the recommended technical decisions; no independent reviewer, separate owner sign-off or additional implementation-authorization gate is required after design closure. This supersedes F15 §§10 and 12 and all equivalent reviewer/owner approval requirements elsewhere in this candidate. It does not waive technical assurance, source/artifact inventory, exact runtime compatibility, migration/rollback/recovery design, data-integrity proof, cross-document consistency or tests.

F15's “physical representation decision intentionally left open” (§8) is also superseded to the extent that F08/F20 now define the C1 lineage manifest, baseline fingerprint, lineage ledger and user_version relationship. The exact implementation details remain governed by the authoritative F08/F20 contract; F15 must not be used to reopen those decisions or invent alternate persistence semantics.

F14's historical P3/P4 trust conclusion remains applicable: C1 adoption does not retroactively prove or reclassify any existing P3/P4 database. Per-installation evidence is still required, and recomputation under the newly closed TaskRevision digest contract cannot prove what a historical Host actually used.

This addendum changes design status and governance wording only. It does not create DDL, migration SQL, runtime code, tests, or operational authorization. No database was inspected or changed and no tests were run.
