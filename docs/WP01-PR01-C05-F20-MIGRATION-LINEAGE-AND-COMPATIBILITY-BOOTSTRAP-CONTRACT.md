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
