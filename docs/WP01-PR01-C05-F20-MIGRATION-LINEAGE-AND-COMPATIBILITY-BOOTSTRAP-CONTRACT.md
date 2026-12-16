# WP01 PR01 — C05-F20 Migration Lineage and Compatibility Bootstrap Contract

- Status: PROJECT-OWNER TECHNICAL DESIGN PROPOSAL — DESIGN ONLY; NOT IMPLEMENTATION-READY
- Date: 2026-12-14
- Related: M2.9.2 §§4.2, 6.1–6.4, 8, 9; F12; F18; F19
- Runtime code, DDL, migration scripts, database access and tests: NOT AUTHORIZED / NOT PERFORMED

## 1. Purpose and conclusion

F19 identified a structural conflict: the M2.9.2 migration sequence is contiguous, while v2 imports legacy TaskStore rows into the active task graph and v5 creates task.received events/projections for imported tasks. Path C1 requires legacy-present data with unprovable TaskRevision provenance to remain snapshot-only and deferred.

**Recommended direction: define a separately versioned, lineage-scoped migration ledger and a one-time compatibility-bootstrap contract.** Preserve the original v1–v6 artifacts and their checksums as the original lineage. A C1-compatible lineage must have its own immutable manifest, ordered artifact identities, checksums, baseline declaration and application records. A database may enter that lineage only through a verified, atomic bootstrap from a recognized physical baseline.

This is a candidate future contract, not proof that the current runner supports multiple lineages. F12's repository-side inventory does not establish external publication history or deployed database population. Thus the actual artifact history and database populations remain unknown; no migration is authorized.

## 2. Vocabulary and independent state dimensions

- **Migration artifact:** immutable content identified by lineage, ordinal, stable ID and checksum.
- **Migration lineage:** a named, versioned, ordered sequence with an explicit schema-baseline contract.
- **Lineage manifest:** immutable declaration of the lineage, supported baseline and exact artifact set.
- **Lineage ledger:** durable per-database record of selected lineage and exact artifacts applied.
- **Compatibility bootstrap:** separately versioned, atomic operation verifying an existing physical state and establishing a new lineage baseline without claiming skipped artifacts ran.
- **Source disposition:** F18's independent state: NO_LEGACY_SOURCE, LEGACY_IMPORT_DEFERRED or LEGACY_IMPORT_COMPLETED.
- **Host admission:** derived runtime state based on migration lineage, source disposition, recovery and integrity checks.

Migration progress, source disposition and Host admission are separate dimensions. A database may be lineage-active while source disposition is deferred; F18 then requires maintenance-deferred admission with no business services, writes, TaskRevision exact reads or ordinary RO-UoWs.

## 3. Proposed lineage registry and ledger contract

### 3.1 Immutable lineage manifest

Each manifest must define:

| Field | Requirement |
|---|---|
| lineage_id | Exact immutable identifier |
| lineage_version | Version of the lineage contract |
| baseline_id | Exact accepted physical schema baseline |
| manifest_format_version | Exact manifest format selector |
| ordered_artifacts | Ordered ordinal, stable artifact ID and checksum for every artifact |
| predecessor_lineage | Optional exact predecessor and accepted terminal baseline |
| compatibility_bootstrap_id | Required when entering through a bootstrap |
| supported_database_contract | Explicit SQLite/runtime compatibility bounds |
| manifest_digest | Digest of canonical manifest bytes, with algorithm/framing specified separately |

No digest framing is invented in this document.

### 3.2 Per-database lineage state

The database must durably identify exactly one active lineage after bootstrap. State includes database/installation identity bound to the existing authoritative installation identity; selected lineage ID and manifest digest; baseline ID and fingerprint; status (BOOTSTRAPPING, ACTIVE, BLOCKED or RECOVERY_REQUIRED); bootstrap operation/evidence reference; last successfully applied artifact; and transition history.

A lineage marker alone does not make a database ACTIVE. Manifest, ledger, baseline, source inventory and physical-schema checks must all pass.

### 3.3 Per-artifact application ledger

Each successful application records lineage ID, exact artifact ordinal/stable ID/checksum, operation identity, timestamp and verified postcondition evidence. The unique identity is lineage plus artifact ordinal. The artifact ID and checksum must match the immutable manifest exactly.

A successful ledger record must commit atomically with the artifact's schema/data effects wherever SQLite transaction semantics permit. Any non-transactional effect requires a separately designed recovery protocol. A failed or interrupted migration must never leave a success record. Ambiguous partial states block admission.

### 3.4 Preserve the original ledger

The existing schema_migrations ledger and PRAGMA user_version retain their original meanings for databases using the original M2.9.2 contract.

- Never rewrite or delete existing ledger rows.
- Never alter checksums of applied artifacts.
- Never insert a synthetic v2 row.
- Never mark an artifact applied unless its exact semantics completed and postconditions were verified.
- Never reinterpret user_version as a lineage selector.
- Never assume a second ledger can coexist safely without explicit ownership, precedence and consistency rules.

The future runner contract must define whether the original ledger becomes frozen historical evidence after bootstrap and how all future migration selection is exclusively routed through the active lineage.

## 4. Compatibility-bootstrap contract

A bootstrap is not a skipped migration number. It is an independently versioned operation with its own immutable artifact and acceptance contract.

Before bootstrap, the runner must:

1. Quiesce the Host and prove all business UoWs are drained and closed.
2. Acquire the declared database ownership/exclusivity boundary.
3. Verify database identity and supported SQLite/runtime version.
4. Read and validate the complete legacy ledger, checksums and user_version.
5. Inspect actual schema objects and relevant data invariants; ledger numbers alone are insufficient.
6. Build and seal the F19 source inventory using a separately specified byte/digest algorithm.
7. Verify whether active task/revision/conflict/event/projection graphs are absent, complete or inconsistent.
8. Match the observed state to exactly one declared bootstrap precondition. Unknown, mixed or partial states fail closed.
9. Preserve and identify a verified backup before state-changing operations.
10. Apply the bootstrap atomically, recording the new lineage baseline and F18 source disposition without fabricating any legacy migration application.

If any required check cannot complete, retain the prior state and block Host admission.

## 5. Required database population classification

Classification must use both ledger evidence and actual physical/data state.

| Observed population | Safe disposition |
|---|---|
| Pristine database, no legacy source, no migration ledger | Candidate entry to fresh C1 lineage only after verifying the expected empty schema and recording explicit NO_LEGACY_SOURCE inventory. |
| Legacy source present, no target migration applied | Candidate C1 bootstrap to LEGACY_IMPORT_DEFERRED after inventory and snapshot preservation. No active task graph. |
| v1 applied, v2 not applied | Do not run v2 under Path C1. Candidate bootstrap only if exact v1 artifact/checksum and post-v1 physical baseline are verified and accepted by a C1 lineage. Until bootstrap and runner fencing exist: BLOCKED. |
| v2 applied | Do not relabel as deferred. Inspect actual imported graph and source snapshots. Preserve original lineage. Admit only if original v2+ dependent invariants pass; otherwise BLOCKED. Any conversion requires a separate forward-remediation design. |
| v5 applied | Do not delete events/projections or pretend import never happened. Verify v1–v5 chain and graph/event/projection consistency. Keep original lineage; Path C1 conversion requires separate evidence-preserving remediation. |
| v6 applied | Same as v5, additionally verify v6 result-binding constraints and all later invariants. No downgrade or deferred reclassification. |
| Ledger missing, checksum mismatch, unknown/non-contiguous migration, user_version mismatch or partial schema | MIGRATION_BLOCKED or RECOVERY_BLOCKED; no business service/UoW. Never repair by inventing ledger rows. |
| Ledger says v2/v5 applied but effects are absent, or effects exist without matching ledger evidence | Integrity contradiction; BLOCKED. Never synthesize the missing side. |
| Multiple lineage markers, conflicting manifests or mixed lineage artifacts | BLOCKED; require explicit recovery/remediation design. |

A v2-applied database is not a Path C1 deferred database merely because legacy snapshots remain present.

## 6. v1-only compatibility: critical safety condition

If v1 is applied and v2 is pending, the original linear runner would next execute v2, which conflicts with Path C1. A safe transition therefore requires all of the following:

- preserve the original v1 ledger row and checksum unchanged;
- verify the exact v1 artifact and physical post-v1 baseline;
- define a distinct C1 bootstrap artifact and immutable manifest;
- establish a new lineage ledger recording the accepted post-v1 baseline without inserting a fake v2 application;
- freeze the original lineage as historical for that database;
- define unambiguous future migration selection from the C1 lineage;
- prevent an older/unaware runner from executing pending v2 after bootstrap.

The final item is critical. A second ledger alone does not solve the problem if an older binary can still see v2 pending and execute it. A durable compatibility marker, binary/runner compatibility handshake, and rollback/recovery behavior must be specified. Until then, v1-only databases remain BLOCKED for C1 admission.

## 7. Path A versus Path B

**Path A — revise original v2/v5 before immutable publication.** This is permissible only if complete authoritative evidence proves those artifacts were never published, packaged, distributed or applied to any supported database. Repository-visible absence is insufficient. Current evidence does not prove this condition; Path A is NOT SELECTED.

**Path B — preserve immutable artifacts and establish a new lineage.** If any v2/v5 artifact may have been published or applied, preserve its exact bytes/checksum and use a new lineage/bootstrap contract. This is the recommended direction because it does not assume global non-publication. Path B is NOT IMPLEMENTATION-READY until runner ownership, lineage selection, binary compatibility fencing, bootstrap recovery and ledger coexistence are fully specified.

## 8. Security, recovery and operational invariants

- No Host business service/UoW before lineage, ledger, source disposition, inventory and recovery preflight pass.
- Bootstrap, migration, import and restore occur only while Host is quiesced and all UoWs are closed.
- Database ownership must prevent a second Host or older runner bypassing the active-lineage check.
- Failure leaves either the prior verified state or a clearly marked recovery-blocked state, never a partially active lineage.
- Backup/restore preserves snapshots, inventories, dispositions, transitions, lineage manifests, application ledger and original migration ledger.
- Restoring an older backup repeats full lineage/source-disposition preflight.
- Unknown lineage, manifest digest, artifact checksum, baseline fingerprint or disposition fails closed.
- No fallback to a default lineage and no automatic selection based only on one version integer.

## 9. Open technical decisions before M2.9.2 reconciliation

1. Canonical manifest bytes and digest framing.
2. Physical schema and transaction model for lineage registry, per-database state and application ledger.
3. Exact freezing/retention rules for schema_migrations and precedence between original and lineage ledgers.
4. Binary compatibility fence preventing old runners from executing pending v2 on a C1 database.
5. Bootstrap artifact identity, atomicity and recovery protocol.
6. Exact baseline fingerprints and schema/data predicates for v1-only, v2-, v5- and v6-applied databases.
7. Exact PRAGMA user_version policy per lineage.
8. Supported process topology and cross-process database exclusivity.
9. Reconciliation with F18, F19, AUTH-31.2.7 RO-UoW lifecycle, TR-READ admission and actual migration-runner contract.
10. Evidence of actual artifact publication/distribution and deployed database populations. These are external facts, not design inferences.

Do not amend M2.9.2 §§4.2, 6.1–6.4, 8 or 9.2/9.5 until these points are reconciled as one coherent architecture.

## 10. Design acceptance criteria (not executed)

- Original migration artifacts and checksums remain immutable.
- No skipped or fabricated migration ledger record is possible.
- Each database is bound to exactly one active lineage or remains blocked.
- Every lineage has an immutable manifest and exact baseline contract.
- Bootstrap verifies both ledger and actual physical/data state.
- A v1-only database cannot accidentally execute v2 after C1 bootstrap.
- v2/v5/v6-applied databases are never silently reclassified as deferred.
- Unknown, partial, mixed and contradictory states fail closed.
- Source disposition remains independent of migration progress and Host admission.
- Older/unaware runners cannot bypass active-lineage compatibility fencing.
- Backup/restore and crash recovery preserve evidence and deterministic admission.
- No Host business service/UoW is exposed before full preflight.

No SQL, DDL, migration, database access, backup, restore, test or runtime operation was performed.

## 11. Explicit non-authorization

This document is a technical design proposal only. It does not amend M2.9.2, alter existing migration artifacts, create or execute a migration, access user databases, perform backup/restore, modify runtime code or migration runners, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

execution_enabled=false; all Executors remain disabled; Production Credential Issuer remains disabled.

## 12. Addendum — F08 closure decomposition and bootstrap safety findings

Date: 2026-12-16

### 12.1 Reconciled design boundary

The F08 Path C1 disposition and F20 lineage proposal address different dimensions and must be applied together, not conflated:
- Path C1 defines the **source disposition** for legacy rows whose TaskRevision provenance cannot be proven: preserve the source snapshot, do not create active TaskRevision/conflict/event/projection records for those rows, and retain a durable deferred/maintenance state.
- F20's separate lineage-scoped contract defines **which migration sequence and baseline** a database is admitted under. A lineage becoming ACTIVE does not make deferred legacy rows imported or authoritative.
- Host admission is a third, derived dimension. A lineage-valid database with LEGACY_IMPORT_DEFERRED remains maintenance-deferred and exposes no business services, writes, TaskRevision exact reads or ordinary RO-UoWs, consistent with F18.

This three-dimensional model is retained. No single migration version, lineage marker or source table inventory may stand in for the other dimensions.

### 12.2 Critical compatibility-fence finding

A new lineage ledger by itself cannot prevent an older/unaware binary from executing the original pending v2 migration. Such a binary cannot be assumed to honor a marker or protocol that it does not implement.

Accordingly, the compatibility fence is a hard precondition, not a best-effort check:
1. Before bootstrap, the deployment/installation boundary must establish that no older or unaware runner can open the database for migration or business writes.
2. The approved fence must cover concurrent processes, stale background processes, rollback/reinstall paths and crash/restart behavior; a process-local mutex or the new lineage ledger alone is insufficient.
3. Bootstrap must not mark the new lineage ACTIVE until the fence is established and its evidence is bound to the bootstrap operation.
4. If the deployment cannot prove exclusion of older runners, the database remains BLOCKED. Do not attempt a bootstrap and hope that older binaries will self-police.

The exact Windows installation/deployment mechanism and recovery semantics remain an owner decision. This addendum does not prescribe an unreviewed OS lock, marker file, registry key, database column or table.

### 12.3 F08/F20 decision register — recommended dispositions, not approvals

| Decision area | Recommended disposition | Required owner(s) | Status |
|---|---|---|---|
| Path C1 source handling | Preserve legacy snapshot read-only; deferred rows have no active TaskRevision/conflict/event/projection graph | M2.9.2 + M2.9.3 + event/projection owner | Recommendation recorded; approval pending |
| Fresh writes while legacy import deferred | Block all business writes and ordinary business UoWs; allow only explicitly approved maintenance/recovery operations | M2.9.2 + Host contract owner | Recommendation recorded; approval pending |
| Legacy history reads | If exposed, separate read-only non-authoritative surface; never satisfy TaskRevision exact-read APIs | M2.9.2 + M2.9.3 | Recommendation recorded; approval pending |
| Later legacy import | Separate forward migration/operation after complete Path A evidence or separately approved Path B import contract; all-or-nothing | M2.9.2 + TR-DIGEST | OPEN |
| Original v1–v6 artifacts | Preserve exact bytes and checksums; no rewrite, synthetic ledger row or semantic relabeling | M2.9.2 | Required invariant; technical approval pending |
| New lineage manifest/ledger | Immutable manifest and exact artifact checksums; lineage-scoped application ledger; no default/implicit lineage selection | M2.9.2 | OPEN |
| Manifest canonical bytes/digest framing | Do not choose an algorithm or framing until the owner approves a versioned canonical manifest contract | M2.9.2/security design owner | OPEN |
| Bootstrap baseline predicates | Define exact schema/data fingerprints for pristine, legacy-only, v1-only, v2-, v5- and v6-applied populations; ledger and physical state must agree | M2.9.2 | OPEN |
| Original/new ledger precedence and user_version | Explicitly define immutable historical ledger treatment, active-lineage authority and per-lineage user_version meaning | M2.9.2 | OPEN |
| Older-runner exclusion | Mandatory deployment-level compatibility fence; if it cannot be proven, remain BLOCKED | Host deployment/installer + M2.9.2 | OPEN / CRITICAL |
| Bootstrap atomicity/recovery | Atomic state transition where SQLite permits; otherwise explicit recovery protocol; ambiguous partial state is RECOVERY_REQUIRED/BLOCKED | M2.9.2 | OPEN |
| External publication/deployment history | Obtain actual release/package/deployed-database evidence; repository absence is not proof of non-publication | Release/deployment owner | UNKNOWN / EVIDENCE REQUIRED |

### 12.4 Population handling is not an import shortcut

The existing F20 classification remains controlling:
- pristine/no legacy source is only a candidate for a verified fresh-lineage entry;
- legacy-present with no target migration may be a C1 deferred candidate only after exact source inventory and snapshot preservation;
- v1-only must not execute v2 under C1 and remains BLOCKED until an approved bootstrap and older-runner fence exist;
- v2-, v5- or v6-applied databases must not be relabeled as deferred or have their active graph/events/projections removed;
- missing, contradictory, mixed or partial ledger/schema/data state remains BLOCKED or RECOVERY_BLOCKED.

No database population has been inspected in this design-only work. These are admission rules, not claims about deployed installations.

### 12.5 Exit criteria before M2.9.2 reconciliation

F08/F20 is not ready for an M2.9.2 normative amendment until all of the following are supplied by the accountable owners:
1. explicit F08-01 through F08-10 dispositions with author/authority and evidence;
2. approved source-disposition state ownership and Host admission matrix;
3. approved lineage manifest format, canonical bytes and digest framing;
4. approved per-database lineage state and application-ledger ownership/precedence;
5. exact physical baseline predicates for every supported population;
6. proven older-runner exclusion and deployment rollback/recovery contract;
7. atomic bootstrap and crash-recovery contract;
8. backup/restore, restart and migration-retry consistency rules;
9. reconciliation against F18/F19, AUTH-31.2.7 RO-UoW lifecycle, TR-READ and the actual migration-runner contract;
10. verified external artifact publication/deployment history, or an explicit decision that the design must conservatively assume publication may have occurred.

Until these gates close, F20 remains a project-owner technical design proposal, not implementation-ready. Do not revise immutable v1–v6 artifacts, M2.9.2 normative migration sections, DDL or migration code.


## 14. Superseding project decision — lineage and compatibility fence (2026-12-16)

The normative decision is `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`. Historical owner-approval and independent-review gates are superseded by the single-developer workflow.

**F20 DESIGN DECISIONS CLOSED:** original v1–v6 artifacts remain immutable historical lineage; a separate C1 lineage is adopted; manifest canonicalization uses RFC 8785 JCS UTF-8 with SHA-256 domain separation; per-lineage ledger is authoritative for the active lineage; `PRAGMA user_version` mirrors the active lineage's maximum committed ordinal but is not a lineage selector; exact physical baseline predicates and source inventory bind bootstrap; unknown populations are P7/BLOCKED.

WP11's immutable per-user release directories and single HKCU Native Messaging Registry pointer define the supported compatibility-fence contract. Upgrade requires Firefox closed, all installed Host processes verified exited by exact executable path/release identity, backup verified, then atomic Registry switch. Rollback to an old Host is denied when its compatibility matrix excludes the current DB lineage. This is a design contract, not implemented evidence; same-user deliberate execution of retained binaries is outside this per-user operational threat boundary.

**Design closure does not mean implementation-ready.** Installer/process fence, concrete manifest/baseline vectors, migration runner, physical DDL, bootstrap crash recovery, backup/restore and exact SQLite tests remain pending. External artifact/deployment history is still unknown; all unclassified existing DBs remain blocked. No SQL, migration, installer, Registry, process or database operation is claimed.
