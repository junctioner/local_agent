# WP01 PR01 — C05-F07 M2.9.2 Historical Migration Path C Impact Analysis

- Status: **AUTHOR-SIDE DESIGN IMPACT ANALYSIS COMPLETE — M2.9.2 OWNER DECISION REQUIRED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: M2.9.2 historical TaskStore migration design only
- Independent review: **NOT APPOINTED / NOT PERFORMED**
- Technical-owner approval: **OPEN**
- DDL, migration and implementation: **NOT AUTHORIZED**

## 1. Purpose and controlling boundary

C05-F06 adopted a project-owner safety boundary: do not relabel legacy `payload_sha256` as TaskRevision `task_digest`; do not infer historical Task Protocol, canonicalization, digest-profile or composite-version metadata; do not rewrite/re-canonicalize historical payloads, invent placeholder digests, skip unmappable rows, or promote legacy result reports. The interim recommendation is Path C: defer TaskRevision import until a proven mapping or explicit versioned import contract is approved.

This document analyzes the consequences of Path C against the current M2.9.2 design. It is not an amendment to M2.9.2, does not select a final physical design, and does not authorize schema or migration implementation.

## 2. Exact controlling M2.9.2 constraints

The current M2.9.2 design has the following coupled assumptions:

1. `tasks.current_revision` is NOT NULL and has a deferred composite FK to `task_revisions(task_id, request_revision)`.
2. `task_revisions` requires non-NULL `task_digest`, `canonical_payload_json`, `schema_version`, and `source_type`; source type includes `legacy_migration`.
3. `task_revisions` is keyed by `(task_id, request_revision)`, unique by `(task_id, task_digest)`, and immutable.
4. `task_conflicts.task_id` has an FK to active `tasks`; both digest fields are NOT NULL.
5. `task_state_projection` has a composite FK to `task_revisions` and an FK to the event that last changed it.
6. M2.9.2 §6.4 v2 currently imports each legacy task as revision 1; §6.3/v5 creates a `task.received` migration event and RECEIVED projection for each imported legacy task.
7. Legacy conflict rows are mapped to target `task_conflicts`; legacy results remain in `legacy_task_results` only, without normative result events or projections.
8. For a fresh database with no legacy source, v2 is currently a validated empty import.

These constraints mean that simply omitting revision rows while still inserting active `tasks` anchors is not a valid Path C implementation: the deferred FK from `tasks` to `task_revisions` would fail at commit. The conflict FK and v5 projection/event assumptions also require coordinated treatment.

## 3. Path C impact matrix

| M2.9.2 area | Existing assumption | Required Path C design disposition |
|---|---|---|
| v1 table rename and baseline creation | Legacy tables renamed; target tables created | Can remain a candidate only if legacy snapshots are preserved and active target tables are not populated with incomplete task anchors |
| `tasks` anchor | Every imported task has positive `current_revision` | Do not create a task anchor without its authoritative revision. Decide whether all legacy tasks remain only in legacy snapshots or a separately specified non-authoritative inventory is needed |
| `task_revisions` | One revision 1 per legacy task | No row until the required digest and version provenance is authoritative; do not fabricate a row |
| `source_type='legacy_migration'` | Labels imported revision | Must only label an actually imported revision under an approved mapping/contract; it cannot label an unimported snapshot |
| `task_conflicts` | Conflict maps to active task and requires two valid digests | Defer target conflict insertion if its task anchor/revision cannot be authoritatively represented; preserve original conflict rows in read-only legacy snapshot |
| v2 transaction | All tasks/conflicts imported or whole v2 rollback | Distinguish “no legacy source exists” from “legacy source exists but import is deliberately deferred”; do not report a successful full import when source rows were not imported |
| v5 task event | Each imported task gets `task.received` and RECEIVED projection | Emit neither event nor projection for a task that has no active TaskRevision/task anchor |
| task projection FK | Projection references exact revision and event | No projection without both; do not synthesize a revision merely to satisfy FK |
| legacy results | Retained only as unverified snapshots | Preserve existing boundary; no normative results/events/projections |
| legacy table protection | Legacy snapshots become read-only | Retain protection and reconciliation evidence regardless of whether active import is deferred |
| startup/write gate | Host writes after migrations and integrity checks | Define an explicit operational gate for a database containing deferred legacy source data; do not expose legacy-only tasks as normal active tasks |
| retry/idempotency | v2 ledger prevents repeat import | Define how an authorized later import/revised migration recognizes the preserved source, avoids duplicate active rows, and records exactly which source was imported |
| fresh database | v2 is a verified empty import | Keep distinct from deferred import: absence of legacy source is a valid empty import; present-but-unmapped source is not equivalent |

## 4. Design choices requiring M2.9.2 / TR-DIGEST owner disposition

The current material does not establish a complete normative Path C physical design. The owner must decide among the following bounded alternatives, or provide another fully specified design:

### Option C1 — Snapshot-only deferral

- v1 retains and protects the three legacy tables as immutable migration snapshots.
- No legacy task or conflict rows are inserted into active `tasks`, `task_revisions`, or `task_conflicts`.
- v5 creates no task.received events or task projections for deferred legacy tasks.
- Legacy results remain unchanged in `legacy_task_results`.
- The schema/migration ledger and installation metadata must unambiguously record that a legacy source was present and import was deferred, rather than treating it as a successful empty import.
- Host behavior must remain maintenance/read-only for legacy business data until a later approved import/compatibility design is applied. Whether unrelated fresh tasks may be accepted in the same installation is a separate owner decision; do not infer it.
- A future authorized migration must define source inventory, mapping, row eligibility, digest/version provenance, reconciliation, idempotency and rollback.

**Impact:** This is the narrowest way to avoid manufacturing active TaskRevision facts, but it requires a precise ledger/state representation and startup/write policy. Existing `schema_migrations` alone records applied version/checksum and does not, by itself, express per-source deferred-import status.

### Option C2 — Explicit versioned legacy-import contract

- The owner may define a separate, versioned import contract only if it preserves the legacy digest's original meaning and supplies a deterministic, auditable TaskRevision digest/version construction without claiming unavailable historical provenance.
- The contract must state whether the imported revision is a transformed representation or an exact historical representation; source/target bytes and both digest domains must be separately retained and verifiable.
- The contract must define how the source schema/version is represented, how canonical payload bytes are obtained without silent rewriting, and how exact reads distinguish imported legacy-contract revisions from ordinary Task Protocol revisions.
- This option is not equivalent to copying legacy `payload_sha256` into `task_digest`; it requires explicit owner-authored contract and review.

**Impact:** May permit active task anchors/revisions and subsequent projections, but expands the version registry, read verification, migration and compatibility surface. Not currently specified or approved.

### Option C3 — Proven historical profile mapping

- Import may proceed only if authoritative historical evidence proves the exact Task Protocol schema, canonicalization profile, digest profile, byte provenance, and source-to-target mapping for each eligible row.
- A mapping must be evidence-backed and deterministic; unknown, mixed, or ambiguous rows remain deferred and cannot be silently skipped under the existing all-or-nothing v2 rule.

**Impact:** Least schema expansion if evidence exists, but C05-F06 found that current legacy Host rows do not persist the required metadata. No such proof is currently established.

## 5. Required M2.9.2 revision checklist if Path C is selected

The M2.9.2 owner should author a separately reviewed forward design revision covering, at minimum:

1. **Migration state vocabulary:** define separate states for no legacy source / verified empty import / legacy source preserved but import deferred / import completed / import blocked. Specify where each state is durably recorded; do not overload a successful v2 ledger row without defining its exact meaning.
2. **v1 transaction:** confirm whether legacy rename + target baseline creation remains unchanged; specify recovery and startup behavior after v1 commits but v2 import is deferred.
3. **v2 transaction:** specify whether v2 becomes snapshot-preservation-only or remains pending; define ledger checksum/version behavior, repeat startup behavior, retry trigger and prohibition on claiming full import.
4. **Active task graph:** specify the exact rule preventing `tasks` anchors without matching `task_revisions`; retain the deferred composite FK and do not weaken NOT NULL/foreign-key constraints merely to accommodate missing provenance unless separately justified and reviewed.
5. **Conflict graph:** specify whether target conflicts are deferred with their tasks; preserve legacy conflict keys/digests verbatim in snapshots; do not invent normalized target conflict records.
6. **v5 events/projections:** define event and projection creation only for active, valid imported TaskRevision rows; no `task.received` event, RECEIVED projection, or synthetic request identity for a deferred snapshot.
7. **Source type semantics:** constrain `legacy_migration` to rows imported under the approved path and define its relationship to any new import contract/version.
8. **Legacy compatibility:** specify how users/Host can inspect legacy snapshots without presenting them as active TaskRevision records or execution evidence.
9. **Business-write gate:** define whether the Host is read-only/maintenance while legacy import is deferred; define behavior for fresh submissions and all affected repository/read APIs.
10. **Later import:** define source inventory, eligibility, deterministic mapping, duplicate handling, exact row-level provenance, all-or-nothing behavior, retry/idempotency, and whether the later import is a new forward migration rather than a mutation of an immutable migration.
11. **Backup and reconciliation:** retain Online Backup API, backup quick_check/hash, source snapshot immutability, row/key/content/digest reconciliation, foreign_key_check, quick_check and RECOVERY_BLOCKED behavior.
12. **Rollback and partial state:** specify v1-committed/v2-deferred restart, failure during later import, and guarantees that no partially imported active graph becomes visible.
13. **Acceptance criteria:** update §9.2 and §9.5 with the tests in §6 below.
14. **Version/checksum governance:** preserve immutable published migration files/checksums; any changed migration semantics must use a separately versioned forward design/migration plan and explicit authorization.

## 6. Required acceptance-test design (not executed)

After technical approval and separate implementation authorization, tests should cover:

- Fresh database with no legacy tables: verified empty import is distinct from deferred import.
- Complete legacy source with no authoritative digest/profile metadata: legacy snapshots preserved; no active task/revision/conflict rows; no task.received events/projections; no synthetic digest/schema_version.
- Every deferred task's absence from active `tasks` is consistent with the deferred FK and active read behavior.
- Legacy conflicts remain byte/value-identical in the snapshot and are not mapped to target conflicts without a valid active task.
- Legacy results remain unchanged, unverified and outside normative results/projections/events.
- Ledger/installation state explicitly identifies deferred import and survives close/reopen and restart.
- Host startup and write APIs enforce the approved maintenance/deferred-import policy.
- Later authorized import uses exact source inventory and mapping; repeated attempts are idempotent; no source row is duplicated or silently omitted.
- Invalid or ambiguous source rows fail closed according to the approved all-or-nothing rule.
- Fault injection at every later-import transaction boundary leaves either the prior deferred state or a fully reconciled committed state, never a partial active graph.
- Backup restore preserves both source snapshots and deferred-state metadata.
- `foreign_key_check`, `quick_check`, business consistency and event/projection checks pass for each permitted state.

No test, migration, database access or runtime change was performed for this analysis.

## 7. Cross-document updates required

If the owner selects Path C, the following must be reconciled together before any implementation-readiness assessment:

- M2.9.2 §§4.3, 4.4, 4.7, 6.3, 6.4, 8, 9.2 and 9.5;
- C-03 §8 and its historical-data disposition;
- C05-F06 decision and project-owner adoption record;
- TR-DIGEST envelope/version mapping and historical byte provenance;
- TR-READ exact-read behavior for active revisions versus legacy snapshots;
- migration ledger/checksum and host startup/write-gate contracts.

This document does not edit any of those controlling documents.

## 8. Owner decision request

The M2.9.2 Schema/Migration owner and TR-DIGEST owner must jointly decide:

- whether to retain Path C and select C1, C2, C3, or another fully specified alternative;
- whether v2 is a completed snapshot-only migration or a durably pending/deferred import;
- how the deferred state is represented without misusing the migration ledger;
- what Host operations are permitted while import is deferred;
- how later import is versioned, reconciled and authorized.

A project-owner recommendation is not a substitute for the technical-owner decision. No personal approval by `bjw` is inferred.

## 9. Gate disposition

| Gate | Status |
|---|---|
| M2.9.2 impact analysis | COMPLETE (author-side) |
| Path C physical design | OPEN — owner decision required |
| M2.9.2 amendment | NOT MADE |
| TR-DIGEST historical mapping/contract | OPEN |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| Migration tests/evidence | NOT EXECUTED |
| DDL/migration implementation | NOT AUTHORIZED |

## 10. Non-authorization

This record authorizes documentation-only impact analysis. It does not amend M2.9.2, alter DDL/schema/migration files, modify code/API/Ports/Repository/UoW/storage/runtime, execute tests or migrations, access or modify a user database, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
