# WP01 PR01 — C05-F12 Migration Artifact Release and Historical Database Compatibility Inventory

- Status: **REPOSITORY-SIDE INVENTORY COMPLETE — DEPLOYED DATABASE POPULATION UNKNOWN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch inspected: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Related: M2.9.2; M2.10.7 WP02; AUTH-17; C05-F06/F07/F08/F10/F11
- Scope: repository-visible release/build/migration artifacts and design of per-database compatibility classification
- Database access, migration execution and implementation: **NOT AUTHORIZED**

## 1. Objective and evidence boundary

C05-F11 requires establishing whether the existing M2.9.2 v1/v2/v5 migration semantics are still safely revisable before release, or whether immutable artifacts may already be published/applied.

This audit examines repository-visible evidence only:
- current PR branch tree and relevant design documents;
- GitHub repository Releases;
- GitHub Actions repository artifact listing;
- visible Host source and migration-related paths;
- current PR #102 metadata.

This audit does **not** inspect any deployed user's SQLite database, workstation, backup, package cache, external distribution, private artifact store, or unlisted Git ref. Repository absence is not proof of non-deployment. A GitHub Release list and Actions artifact list are not a complete deployment inventory.

## 2. Repository-visible inventory

Inspection results:

| Evidence surface | Observed result | What it establishes | What it does not establish |
|---|---|---|---|
| GitHub Releases | Empty list | No repository Release is currently visible through the inspected endpoint | No external package, private distribution, manual ZIP/APK/installer, or past deployment |
| GitHub Actions artifacts | `total_count=0` | No Actions artifact is currently listed | No expired artifact, downloaded artifact, locally built package, or external copy |
| Migration implementation paths | No Migration Runner, migration registry/manifest, v0001–v0006 scripts or SQLite migration tests found in inspected branch tree | Inspected branch contains no visible implementation of the planned WP02 migration stack | No local/untracked code, other branch, private fork, external build, or previously distributed binary |
| Host package | `host/clea_host` contains domain/application/ports and limited infrastructure modules; inspected tree includes JCS canonicalizer but no SQLite migration implementation | Current branch has some Host source but not the planned SQLite migration implementation | No executable/package assembled outside this tree |
| M2.9.2 | Physical schema and v1/v2/v5/v6 migration design is present | Normative migration design exists in documentation | It is not itself an applied migration artifact |
| M2.10.7 WP02 | Detailed implementation design describes planned `migration_runner.py`, registry, manifest, migration modules and tests | WP02 implementation is designed/documented | It explicitly does not establish that WP02 was implemented or run |
| PR #102 | Open / Draft / Unmerged at inspected HEAD | This PR has not been merged | Does not establish release or deployment state of other branches or artifacts |

The branch tree contains `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` and `docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`, but the inspected source tree does not contain the migration implementation paths described by the latter design. The M2.10.7 document itself states that it is a design and does not mean WP02 is implemented or Migration v6 executed.

### 2.1 Repository-side conclusion

**Finding F12-01:** The inspected repository surfaces support only a *design-document-present / migration-implementation-not-visible / no-visible-release-or-current-artifact* classification.

This is not equivalent to “not published anywhere” or “never applied to a database”. Git tags and non-GitHub distribution surfaces are outside the evidence established here; any missing/unsupported endpoint or incomplete ref inventory must remain unknown, not be interpreted as empty.

## 3. Migration artifact identity and release gates

Before any migration artifact can be called published or applied, the owner-approved inventory must identify the exact immutable artifact tuple:

- repository and source commit;
- migration identifier/version and fixed name;
- exact migration file bytes and SHA-256 checksum;
- manifest/registry version and checksum, if applicable;
- Host/package version and package digest;
- build workflow/run and artifact identity, if applicable;
- supported source/target schema and database preconditions;
- approval record and intended deployment population.

A document that describes migration SQL or Python module names is not an artifact. A branch containing a proposed migration file is not proof that a packaged Host shipped it. A package release is not proof that a particular database ran it. A database ledger row is not sufficient without verifying the exact migration name/checksum and resulting schema/data.

Do not infer a migration version from HostVersion alone. AUTH-17 explicitly distinguishes package release identity from compatibility with persisted schemas and requires explicit compatibility declarations.

## 4. Per-database evidence required

For every supported or potentially deployed database population, an authorized owner-controlled inventory must collect, without mutating the database:

1. **Database identity and provenance:** installation identity, known file location/owner, backup lineage and Host/package versions that accessed it. Avoid collecting secrets or unrelated user content.
2. **SQLite and integrity:** SQLite library version, database header/encoding, quick_check/integrity status and foreign_key_check result under an approved read-only procedure.
3. **Schema inventory:** exact user tables, columns, indexes, triggers, foreign keys, views and relevant schema SQL; classify partial/unknown same-name objects.
4. **Migration ledger:** every `schema_migrations` row, ordered version, exact name and checksum; compare against the exact immutable artifact registry. Never recompute/replace a ledger checksum to make it match.
5. **Version mirror:** `PRAGMA user_version`; compare with the ledger maximum, without using it as import-state metadata.
6. **Legacy source/snapshot inventory:** presence and exact structure of `tasks`, `task_conflicts`, `task_results`, or `legacy_tasks`, `legacy_task_conflicts`, `legacy_task_results`; row counts, key sets, constraints and source/target relationships.
7. **Active target graph:** task anchors, TaskRevision rows, conflicts, task.received events, state projections and all foreign-key relationships; determine whether any rows were created under the old v2/v5 semantics.
8. **Digest/version provenance:** distinguish legacy Host `payload_sha256` from any TaskRevision `task_digest`; require authoritative schema/profile/version metadata and source bytes. Never infer provenance from a digest value or a successful integrity check.
9. **Backup/restore evidence:** exact backup identity, digest, quick_check and consistency with the same schema/source-disposition snapshot. A backup is evidence only for the database state it actually contains.
10. **Operational history:** whether a Host binary or manual script could have opened/migrated the database; source of that evidence and its confidence.

If a database cannot be read safely, is unavailable, has unknown provenance, or the evidence is incomplete, classify it as **UNKNOWN / NOT CLASSIFIABLE**, not as fresh or empty.

## 5. Compatibility population matrix

The following are design classifications for owner-controlled preflight; they are not claims that any such database currently exists.

| Population | Evidence signature | Compatibility disposition | Prohibited shortcut |
|---|---|---|---|
| P0 — verified fresh database | No legacy source objects; no unexpected user data; schema/ledger state matches an approved fresh baseline | Eligible for a separately approved fresh-install path | Do not infer fresh solely because expected legacy table names are absent |
| P1 — legacy TaskStore, pre-migration | Complete old `tasks`, `task_conflicts`, `task_results`; no target ledger; structure and relationships match the exact supported legacy contract | Preserve/backup and classify under the approved legacy strategy; C1 would defer active import | Do not run current M2.9.2 v2 import before its semantics are resolved |
| P2 — v1 baseline committed, legacy snapshots preserved, v2 not committed | Ledger/checksum/user_version prove v1 only; `legacy_*` snapshots exist; target active task graph empty | Maintenance/deferred candidate only if the v1 artifact and source disposition are authoritative and consistent | Do not expose normal services or call this a successful empty import |
| P3 — v2 legacy import committed | Ledger/checksum/user_version prove v2; active tasks/revisions/conflicts and legacy snapshots exist | Requires full row-level audit of imported graph and exact digest/version provenance; do not relabel as C1 deferred | Do not delete/rewrite imported rows or pretend v2 was snapshot-only |
| P4 — v5 projections/events committed | Ledger proves v5; task.received events and projections exist for imported legacy tasks | Requires reconciliation of every event/projection to an authoritative revision and approved source mapping | Do not remove events/projections or reclassify their source without a separate remediation design |
| P5 — later v6+ or other schema version | Ledger has later versions/checksums; target constraints may have evolved | Requires exact per-version compatibility declaration and migration chain audit | Do not assume a newer schema implies correct legacy provenance |
| P6 — partial/contradictory/corrupt | Partial legacy tables, unknown schema, ledger gap, checksum mismatch, user_version mismatch, failed integrity, orphaned graph, missing disposition or source mismatch | MIGRATION_BLOCKED / recovery review; no business admission | No guessed repair, table rename, skip, downgrade, checksum rewrite or automatic retry |
| P7 — unknown/mixed provenance | Database or backup unavailable; no trustworthy ledger; unknown Host/migration artifact may have touched it | UNKNOWN / NOT CLASSIFIABLE; must be resolved before choosing a migration path | Do not classify as P0 based on absence of evidence |

## 6. Decision rule for F11 options

The F11 alternatives are selected by evidence, not preference:

### Option 1 — revise before publication/application

Permitted for planning only if the M2.9.2 owner proves that:
- no supported database has applied v1/v2/v5;
- no immutable migration package/manifest containing those semantics has been released or distributed to supported users;
- all supported Host/package channels and source branches have been inventoried;
- no external/manual migration artifact has been deployed;
- the revised migration plan is approved before its artifacts become immutable.

The current GitHub observation is consistent with a design-only repository state but does **not** prove all these conditions. Therefore Option 1 is **NOT ESTABLISHED**.

### Option 2 — immutable artifacts already published or applied

If any supported database has applied an artifact, preserve its exact identity, bytes and checksum. Do not edit the migration or retroactively redefine v2. The owner must design a forward-compatible import/defer/remediation plan that preserves actual rows, events, projections and historical provenance.

No current repository evidence establishes that Option 2 has occurred. It remains a required branch of the compatibility plan.

### Option 3 — mixed or unknown population

If any supported database, package channel or artifact history cannot be classified, use the mixed/unknown path. Do not select Option 1 by assuming non-deployment. No new Host package should run the unresolved v2 legacy import path against such a population.

**Current disposition: Option 3 for deployment compatibility planning, because deployed database population is unknown.** This is a conservative planning classification, not a finding that a mixed fleet definitely exists. Repository-side evidence alone is insufficient to choose Option 1.

## 7. Required compatibility manifest / inventory output

Before migration authorization, owners should produce a controlled inventory with one record per database population, including:

- inventory record ID and evidence date;
- database identity reference (not raw user secrets);
- Host/package version and artifact digest;
- SQLite version;
- schema migration ledger versions/names/checksums;
- user_version and consistency result;
- source table/snapshot inventory and counts;
- active TaskRevision/conflict/event/projection counts;
- digest/version provenance classification;
- backup/restore verification status;
- population classification P0–P7;
- supported reader/writer compatibility;
- required action and owner approval reference.

This is a proposed evidence format, not a new schema, manifest file, database table, or implementation artifact. Do not store the inventory in user databases until the owner defines its authority, retention, access controls and update semantics.

## 8. Required owner decisions

1. **M2.9.2 Schema/Migration owner:** confirm exact immutable migration artifact identifiers and whether any v1/v2/v5/v6 artifact was approved, packaged or applied.
2. **Host release/deployment owner:** provide the supported HostVersion/package inventory, distribution channels, CI build/run and external/manual deployment history.
3. **Database operations owner:** identify every supported database population and provide read-only preflight evidence using §4.
4. **TR-DIGEST owner:** review any TaskRevision digest/version claims in databases classified P3–P5; legacy payload digest cannot be promoted by inference.
5. **M2.9.3 / Host lifecycle owner:** define service admission and exact-read behavior for each population, including deferred and unknown cases.
6. **Migration owner:** produce a population-specific forward/remediation plan for P3–P6; preserve all-or-nothing behavior and immutable migration history.
7. **Independent reviewer:** independently review the inventory methodology, sample evidence and selected compatibility plan before implementation authorization.

## 9. Acceptance criteria (not executed)

- Repository inventory distinguishes documentation, source implementation, immutable migration artifact, package release, and database application evidence.
- Every supported database has an explicit P0–P7 classification or remains UNKNOWN.
- No database is classified P0 solely because a ledger/table is missing.
- Every applied migration ledger row is matched to exact artifact name and checksum.
- user_version equals the ledger maximum; it is not used for import status.
- P1/P2/P3/P4 populations are distinguished by source snapshots, active graph, ledger and event/projection evidence.
- Historical payload digests are not relabeled as TaskRevision envelope digests.
- No unsupported, corrupt or unknown population is silently upgraded, downgraded, repaired, skipped or re-imported.
- Option 1 is selected only after complete evidence proves no supported database/artifact has been published/applied.
- Option 2 preserves immutable migration artifacts and defines a reviewed forward plan.
- Option 3 blocks deployment of unresolved import behavior until each population has a safe compatibility disposition.
- Backup/restore evidence corresponds to the same database identity, schema and source inventory being classified.

No database was accessed. No migration, restore, test, package build, release or runtime operation was performed.

## 10. Gate disposition

| Gate | Status |
|---|---|
| Repository-visible Release inventory | COMPLETE — no visible releases |
| Repository-visible Actions artifact inventory | COMPLETE — zero current artifacts |
| Inspected branch migration implementation inventory | COMPLETE — design docs visible; WP02 migration implementation not found |
| Migration artifact publication outside inspected surfaces | UNKNOWN |
| Supported Host/package distribution inventory | NOT PROVIDED / UNKNOWN |
| Deployed SQLite database population inventory | NOT PROVIDED / UNKNOWN |
| P0–P7 database classification | NOT PERFORMED — no databases accessed |
| F11 Option 1 eligibility | NOT ESTABLISHED |
| F11 Option 2 evidence | UNKNOWN |
| Deployment planning default | OPTION 3 / UNKNOWN POPULATION |
| Technical owner approval | OPEN |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| Database/migration/implementation authorization | NOT GRANTED |

## 11. Non-authorization

This audit does not assert that no database has ever been migrated; does not assert that a migration artifact has or has not been externally distributed; does not approve Option 1, 2 or a production compatibility plan; does not access, enumerate, back up, inspect, modify or restore any user database; does not run SQL, migrations, tests or package builds; does not create migration code, schema, manifests, inventory tables or runtime gates; does not amend M2.9.2 or M2.10.7; does not authorize TaskRevision implementation, Executor activation, production credential issuance or process execution; does not merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 12. C05-F13 — Database population / Host admission / capability matrix

Audit: `docs/WP01-PR01-C05-F13-DATABASE-POPULATION-HOST-ADMISSION-CAPABILITY-MATRIX-AUDIT.md`.

F13 maps P0–P7 to Host process/service admission, diagnostics, optional history view, TaskRevision exact read, predicate RO-UoW, business writes, migration and recovery. Every restart begins non-serving in STARTING; no service/UoW/write is admitted before full classification and postchecks. P1/P2 deferred populations deny active reads and all business writes under recommended C1; P3/P4 require provenance and event/projection reconciliation; P5 requires explicit HostVersion compatibility; P6/P7 fail closed.

No database was accessed and no implementation/test/migration was performed. Owner approval and independent review remain outstanding.


## 13. C05-F14 — Historical TaskRevision trust audit

Audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

F14 distinguishes legacy Host `payload_sha256`, PR01-D JCS payload digest, candidate TaskRevision envelope `task_digest`, and Audit Event `event_hash`. It records that v5 `task.received` migration events establish migration provenance only, not original receipt/request history. P4 requires complete AUTH-31.2.6 ledger proof; projections remain derived and Launch Event uniqueness excludes all five projections under AUTH-31.2.8.

No historical database was accessed or classified. No digest was recomputed/backfilled; no migration, test, restore or implementation was performed. P3/P4 admission remains blocked pending owner-approved mapping and evidence.


## 14. C05-F15 — C1 migration delta / deployment compatibility

F15 candidate: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

Because deployed database population and external artifact history remain unknown, F15 does not assume the existing v1/v2/v5 artifacts are unpublished or unapplied. Unknown populations remain P7 for planning. Any migration artifact already published/applied must remain immutable; the compatible remediation path must be separately versioned and owner-approved. No database or external distribution was inspected by F15.


## 12. Project disposition of F12 evidence — 2026-12-16

The F12 observation remains narrowly scoped: the inspected repository surfaces showed no visible GitHub Release, no current Actions artifact, and no Migration Runner/v0001–v0006 implementation in the inspected branch. This is **not** evidence of non-publication or non-deployment outside those surfaces.

The project now explicitly adopts the conservative unknown-history rule in `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`: external artifact/deployment history and unclassified database populations remain UNKNOWN/P7 and are BLOCKED. Do not select a pre-publication rewrite path based on repository absence. Preserve original v1–v6 artifacts as immutable historical lineage and use the separate C1 lineage for new supported installations after its implementation gates pass.

The F08/F20 design choices are closed; the actual external publication/deployment fact remains unknown and is not claimed as resolved. Per-database forensic inventory and installer/runner acceptance evidence remain prerequisites before any existing database is admitted.
