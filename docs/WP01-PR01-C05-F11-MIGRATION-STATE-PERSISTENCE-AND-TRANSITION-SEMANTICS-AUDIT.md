# WP01 PR01 — C05-F11 Migration-State Persistence and Transition Semantics Audit

- Status: **AUTHOR-SIDE STATE / LEDGER AUDIT COMPLETE — NORMATIVE OWNER DECISION REQUIRED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Related: M2.9.2 §§4.2, 6.1–6.4, 7; C05-F06/F07/F08/F09/F10; AUTH-17 §11
- Independent review: **NOT APPOINTED / NOT PERFORMED**
- DDL, migration, database access and implementation: **NOT AUTHORIZED**

## 1. Audit objective

Determine how the recommended but unapproved Path C/C1 snapshot-only deferral can be represented durably without confusing:
- schema migration progress;
- legacy-source import disposition;
- Host operating/admission mode;
- recovery state.

The audit checks whether existing `schema_migrations`, `PRAGMA user_version` and `installation_metadata` can be treated as interchangeable authorities, and whether the current v1/v2/v5 migration sequence can express C1 without falsely recording a completed import or rewriting immutable migration semantics.

This is a design-only audit. It does not amend M2.9.2 or approve C1.

## 2. Existing authoritative facts

1. M2.9.2 §4.2 defines `schema_migrations` as the migration ledger with version, fixed name, checksum, applied time, execution time and source schema.
2. M2.9.2 §6.1 makes `schema_migrations` the authority for applied schema migrations. `PRAGMA user_version` is only a consistency mirror; startup requires equality with the ledger maximum and fails closed on mismatch.
3. M2.9.2 §6.1–6.2 requires each migration's statements, ledger insertion and `user_version` update to commit atomically; migration failure rolls back as a whole. Applied migration files/checksums are immutable.
4. M2.9.2 §4.2 defines generic key/value `installation_metadata`, but its listed required keys do not define legacy import disposition or Host operating mode.
5. M2.9.2 §6.3/§6.4 currently defines v1 as legacy-table rename + target baseline creation, v2 as legacy task/conflict import, and v5 as projection/recovery schema plus task.received events/projections for imported legacy tasks.
6. M2.9.2 §6.4 states that a fresh database with no legacy tables completes v2 as a verified empty import.
7. C05-F06 prohibits guessing legacy digest/schema/profile metadata and blocks the historical TaskRevision import until an approved mapping or revised migration contract exists.
8. C05-F07 identifies that C1 cannot create active task anchors without matching authoritative TaskRevision rows, target conflicts, or v5 task.received events/projections for deferred snapshots.
9. C05-F08 recommends, but does not technically approve, C1 and requires durable distinction between no legacy source, deferred import, completed import and blocked migration.
10. C05-F09/F10 require deferred history not to satisfy exact TaskRevision reads, and require Host admission to remain closed until startup preflight and source/state reconciliation complete.

## 3. Primary finding — schema migration state and source-import state are different dimensions

**Finding F11-01 (BLOCKER):** The current contract does not define a durable authoritative representation for legacy source import disposition. The schema migration ledger cannot, by itself, express whether a legacy source was absent, preserved but deferred, or successfully imported.

A committed `schema_migrations` row means that a particular schema migration artifact ran and committed. It does not automatically mean every legacy source row was imported into the active TaskRevision graph. Conversely, `PRAGMA user_version` only mirrors the schema ledger maximum; it cannot be repurposed as a legacy import status.

The design must keep at least these dimensions distinct:

| Dimension | Question answered | Existing authority |
|---|---|---|
| Schema migration progress | Which immutable schema migration versions committed? | `schema_migrations` |
| Schema version mirror | Does SQLite's quick version marker match the ledger maximum? | `PRAGMA user_version`, mirror only |
| Legacy source disposition | Was legacy source absent, deferred, or imported under an approved mapping? | **NOT DEFINED** |
| Host admission mode | May normal business services/UoWs be exposed now? | Derived only after validated startup classification; exact contract OPEN |
| Recovery condition | Is the database blocked pending restore/recovery? | Existing recovery design includes `RECOVERY_BLOCKED`; integration with migration state OPEN |

No one field or status should be overloaded to answer all five questions.

## 4. State vocabulary — meaning must be disambiguated

C05-F08/F07 materials use related but not yet fully normalized terms. The owner contract should distinguish the following *concepts*, not blindly persist every label as an independent state:

| Concept | Required meaning | Important distinction |
|---|---|---|
| `NO_LEGACY_SOURCE` | Complete authoritative preflight found no recognized legacy source inventory | Not the same as a legacy source that was found but deferred |
| `LEGACY_IMPORT_DEFERRED` | Legacy source was positively detected and preserved; no active TaskRevision import was performed | Must not be called an empty or completed import |
| `LEGACY_IMPORT_COMPLETED` | All eligible source rows were imported under the exact approved mapping and all reconciliation checks passed | Must not mean merely that a migration version committed |
| `MIGRATION_BLOCKED` | Required schema/source/state preflight or migration validation is incomplete, contradictory, corrupt or failed | Operational fail-closed condition, not a source disposition |
| `RECOVERY_BLOCKED` | Restore/recovery validation failed or recovery boundary remains unresolved | Keep distinct from ordinary deferred import |

Additional nuance:
- F07 says a fresh database with no legacy tables may complete a verified empty v2 import. That can be recorded as source disposition `NO_LEGACY_SOURCE` plus a schema ledger showing the empty-import migration completed, or as a separately named verified-empty outcome if owners require it.
- Do not force `LEGACY_IMPORT_COMPLETED` to represent an empty source; no source rows were imported.
- `MIGRATION_BLOCKED` and `RECOVERY_BLOCKED` are Host/operational gates. They should not erase the durable fact that legacy import was deferred or completed.
- If a deferred import is later completed, preserve the historical transition/audit evidence that it was deferred before completion; do not overwrite the only evidence of the prior disposition without an approved history model.

## 5. Candidate persistence boundary — not an approved schema decision

M2.9.2 already has a generic `installation_metadata(key,value,updated_at_utc)` table, but its current required-key list does not define a source-disposition contract. It is a possible design location for a small installation-level disposition only if the M2.9.2 owner explicitly approves:
- exact key names and lexical values;
- whether the value is authoritative or only a cache/summary;
- schema/contract version governing the value;
- how source inventory identity/count/digest is represented and verified;
- whether transitions are overwritten or append-only/audited;
- retention and backup/restore behavior;
- transaction coupling with the schema migration or import operation.

This audit does **not** decide to use `installation_metadata`, add a table/column/key, or store Host serving mode in the database.

Recommended conceptual separation:
1. Schema ledger remains authoritative only for schema migration commits.
2. A separately specified durable source-disposition fact records no-source / deferred / imported provenance.
3. Host admission mode is derived from validated schema ledger, source-disposition fact, actual source inventory, integrity/recovery checks and deployment lifecycle.
4. `user_version` remains only the schema-ledger mirror.
5. Host in-memory mode is never the sole durable source of migration/import truth.

A durable state must be checked against actual legacy snapshot inventory at startup. A state value without matching source evidence is not sufficient; a source table without matching disposition is not an empty database.

## 6. Critical interaction with current v1/v2/v5 migration sequence

**Finding F11-02 (BLOCKER):** C1 cannot simply be layered on top of the current M2.9.2 v1/v2/v5 behavior without an explicit migration-plan revision.

Current design says:
- v1 renames legacy tables to `legacy_*`, creates active baseline tables, and commits ledger/user_version=1;
- v2 imports each legacy task as revision 1, maps conflicts, reconciles source/target and commits ledger/user_version=2;
- v5 creates task.received events and RECEIVED projections for imported legacy tasks;
- a fresh database with no legacy source completes v2 as verified empty import.

C1 instead requires:
- legacy rows remain only in protected snapshots;
- no active task/revision/conflict graph for deferred rows;
- no task.received event or task-state projection for deferred rows;
- a durable deferred source disposition and Host maintenance gate.

Therefore an owner-approved revision must explicitly choose one coherent path before implementation:

### Option 1 — revise the not-yet-published migration plan before release

If the relevant migration artifacts have not been published/applied to any supported database, the M2.9.2 owner may approve a revised immutable migration plan:
- v1 can preserve/rename snapshots and atomically record the approved source disposition with its schema transaction, if the chosen representation and ownership are approved;
- v2 semantics must explicitly distinguish verified no-source from present-but-deferred; it cannot claim full import for deferred rows;
- v5 must create events/projections only for authoritative active imported revisions, never for deferred snapshots;
- migration numbering, names, checksums and fresh-database behavior must be re-baselined before artifacts become immutable.
This option is conditional on verified release/deployment inventory; this audit does not assert that the migrations are unpublished.

### Option 2 — existing immutable migrations are already published or applied

Do not edit/repoint an applied migration or its checksum. First inventory every supported database and determine which schema versions and source dispositions actually exist.

A forward migration may be considered only if it can safely preserve/reconcile the already committed state. It cannot retroactively make an already imported row's guessed digest/version authoritative, silently delete or relabel active revisions, or claim that v2 was deferred when it actually imported rows. If the existing migration sequence has already created invalid or semantically unapproved active rows, the owner must design a separately reviewed remediation/recovery plan; no automatic rollback/downgrade is implied.

### Option 3 — mixed fleet / unknown publication status

If publication/application status cannot be proven for every supported database, treat it as a mixed/unknown compatibility population. Do not assume Option 1 is safe, and do not ship a new Host that runs the old v2 import path. Require a versioned compatibility and remediation plan with explicit per-database preflight classification before any migration authorization.

**Important:** A ledger row for v2 cannot be both an assertion that `legacy_taskstore_import` completed and an assertion that source import was deferred. If v2 is redefined as a snapshot-only checkpoint, that is a change to migration semantics and must be versioned/approved before the migration artifact is immutable. If v2 is already immutable, its meaning cannot be silently redefined.

## 7. Atomicity and transition semantics

The owner contract must define source-disposition changes at the same atomic boundary as the operation they describe.

| Transition | Required atomicity / evidence |
|---|---|
| Initial preflight detects no legacy source | Record only after complete source inventory; tie result to exact database/installation and schema baseline under owner-defined contract |
| v1 preserves legacy tables and records deferred disposition | Snapshot rename, baseline schema/ledger/user_version, and approved deferred disposition must commit atomically if the disposition claims that v1 preservation succeeded |
| Fresh no-source v2 empty import | v2 ledger/user_version and verified-empty source disposition must not diverge; commit/rollback as one migration outcome |
| Later approved import | Active task/revision/conflict data, approved import disposition, import provenance and migration ledger must commit all-or-nothing under a defined transaction; source/target reconciliation must be in that boundary or in a separately safe staged protocol |
| Import failure | Leave prior deferred disposition and protected source snapshot intact; no partial active graph or false completion |
| Recovery/restore | Restore database contents and source disposition as one consistent backup image; then reconcile with source inventory before Host admission |
| State/inventory mismatch | Fail closed; do not repair state by guessing or silently changing the source disposition |

A migration can contain multiple transactions (as M2.9.2 v1/v2 does). The design must state what Host may do in the interval after v1 commits but before v2 is resolved. Under C1, that interval is a maintenance/deferred state, not a normal writable installation.

## 8. Startup classification and fail-closed rules

The startup classifier must evaluate at least:
- database file existence and fixed path;
- SQLite version/header/integrity;
- exact legacy table inventory and structure (including partial/unknown same-name objects);
- protected legacy snapshot inventory after v1;
- complete `schema_migrations` sequence, names and checksums;
- `PRAGMA user_version` equality with ledger maximum;
- durable source-disposition fact and its contract version;
- any source/target row/key/content reconciliation evidence required by the current state;
- recovery/restore status and installation identity.

Required outcomes:
- **No source + valid schema state:** only then may the no-source/verified-empty path be selected.
- **Source present + deferred marker:** maintenance/deferred mode; no TaskRevision-dependent service admission; safest default blocks all business writes.
- **Source present + completed marker:** require approved import provenance and full source/target reconciliation; a marker alone does not prove completion.
- **Source absent + deferred marker:** mismatch; `MIGRATION_BLOCKED`.
- **Source present + no disposition / unknown marker:** `MIGRATION_BLOCKED`.
- **Partial source tables, unknown columns, checksum mismatch, ledger gap, user_version mismatch or corrupt metadata:** `MIGRATION_BLOCKED`.
- **Restore inconsistency:** `RECOVERY_BLOCKED` or the existing owner-approved recovery outcome; do not conflate with successful deferred state.

No business service, exact TaskRevision read, predicate verifier or RO-UoW may be admitted before this classification is complete, consistent with F10.

## 9. Version/checksum and idempotency rules

1. Never modify an applied migration file or rewrite its checksum in the ledger.
2. Never use `user_version` to encode source import state; it must continue to mirror the maximum applied schema migration version.
3. Never infer import completion from the presence of a v2/v5 ledger row unless that migration's approved exact semantics prove the required source disposition.
4. Do not mark a deferred source as successfully imported merely to advance a contiguous migration ledger.
5. Do not skip v2 or create a ledger gap while later migrations assume contiguous versions; the approved revised plan must explicitly define how later schema-only migrations can proceed while source import remains deferred.
6. A repeated startup must produce the same classification for unchanged database contents and migration artifacts.
7. A later import retry must be deterministic and idempotent; the owner must define whether the same immutable source inventory is retried or a new source snapshot/version is created.
8. A source inventory change after deferral must not silently reuse the old deferred disposition. It requires a defined source identity/reconciliation rule and likely a blocked/review path.
9. Backup/restore must preserve both schema ledger and source-disposition evidence; restored state must be revalidated, not trusted from memory.

## 10. Cross-contract consistency matrix

| Contract area | Result | Required owner closure |
|---|---|---|
| schema_migrations vs user_version | CONSISTENT in current M2.9.2 | Preserve ledger authority / mirror-only rule |
| schema migration vs legacy import disposition | BLOCKER | Define separate durable source-disposition authority |
| installation_metadata use | CANDIDATE ONLY | M2.9.2 owner decides exact contract, key/version/authority |
| v1/v2/v5 vs C1 | BLOCKER | Explicitly revise unpublished plan or create compatible approved forward/remediation plan |
| no-source vs deferred vs completed | OPEN | Define exact semantics and source evidence |
| v1 commit / v2 deferred interval | BLOCKER | Define durable interim state and Host maintenance behavior |
| later import and all-or-nothing retry | OPEN | Define provenance, idempotency and atomicity |
| backup/restore | CONSISTENT IN PRINCIPLE | Ensure disposition and source inventory restore/reconcile together |
| startup/RO-UoW admission | CONSISTENT WITH F10 | Classification precedes all service/UoW admission |
| version/checksum immutability | BLOCKER IF REVISED SEMANTICS TOUCH PUBLISHED ARTIFACTS | Inventory publication/application status; no mutation of applied artifacts |

## 11. Required owner decisions

1. **M2.9.2 Schema/Migration owner:** approve the distinct source-disposition contract and decide whether `installation_metadata` is suitable or another separately reviewed representation is required.
2. **M2.9.2 owner:** specify exact states, values, transition table, source inventory identity, reconciliation rules, and whether a transition history is required.
3. **M2.9.2 owner:** determine publication/application status of v1/v2/v5 migration artifacts across supported databases; classify Option 1, 2 or 3 from evidence.
4. **M2.9.2 + TR-DIGEST owners:** jointly decide how C1 changes v2 import and v5 event/projection behavior without weakening TaskRevision constraints or fabricating provenance.
5. **Migration owner:** define atomicity for v1 preservation/deferred marker, fresh no-source empty import, later approved import, retry and failure.
6. **Host lifecycle owner:** define the interval after schema baseline/snapshot preservation but before any later import; confirm maintenance/write gate and RO-UoW rejection.
7. **Recovery owner:** define backup/restore consistency for source snapshots and disposition evidence.
8. **Independent reviewer:** after the owner contract and migration plan are revised, review state persistence and migration compatibility as one unit.

## 12. Acceptance-test requirements (not executed)

After owner approval and separate implementation authorization, tests must demonstrate:
- schema ledger and user_version remain consistent and never encode import disposition;
- no-source fresh database is distinct from source-present/deferred;
- source-present/deferred cannot be mistaken for verified empty import;
- missing, corrupt, unknown, contradictory or source-inventory-mismatched disposition fails closed;
- v1 commit followed by deferred v2 state survives restart without opening business services;
- v2 cannot be simultaneously recorded as completed import and deferred import;
- v5 creates no task.received event or projection for deferred snapshots;
- no active task anchor exists without its authoritative TaskRevision;
- migration artifacts/checksums remain immutable once applied;
- Option 1 is used only after proving no supported DB has applied/published the old semantics;
- Option 2/3 handle every deployed schema/source population without silent data rewrite or downgrade;
- later import failure leaves prior deferred state and source snapshots intact;
- later import success commits complete active graph, source disposition and reconciliation atomically;
- backup/restore preserves disposition and exact source inventory, and startup revalidates both;
- repeated startup/retry is deterministic and idempotent.

No tests, migrations, database access or runtime operations were performed.

## 13. Gate disposition

| Gate | Status |
|---|---|
| C05-F11 author-side persistence/state audit | COMPLETE |
| Separate schema-ledger and source-disposition authorities | REQUIRED |
| Exact durable state representation | OPEN — M2.9.2 OWNER |
| v1/v2/v5 C1 migration-plan compatibility | BLOCKER — OWNER DECISION |
| Migration artifact publication/application inventory | UNKNOWN — MUST BE ESTABLISHED |
| Atomic transition and retry semantics | OPEN |
| Startup/Host maintenance integration | OPEN — F10 OWNER WORK |
| Backup/restore disposition reconciliation | OPEN |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| DDL/migration/implementation authorization | NOT GRANTED |

## 14. Non-authorization

This audit does not approve Path C/C1, select `installation_metadata` as the physical store, add metadata keys/tables/columns/enums, redefine migration v1/v2/v5, alter immutable migration files/checksums, change `schema_migrations` or `user_version` semantics, authorize a forward migration or remediation, modify DDL/code/API/Ports/Repository/UoW/storage/runtime, access or modify a database, run tests/migrations/restore, appoint/contact an independent reviewer, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 15. C05-F12 — Migration artifact release and historical database compatibility inventory

Audit: `docs/WP01-PR01-C05-F12-MIGRATION-ARTIFACT-RELEASE-AND-HISTORICAL-DATABASE-COMPATIBILITY-INVENTORY.md`.

Repository-side evidence found no visible GitHub Releases and zero current Actions artifacts. The inspected branch contains migration design documents but no visible WP02 SQLite Migration Runner, migration registry/manifest, v1–v6 implementation or migration tests. This is not evidence that no external package or deployed database exists.

**Disposition:** Deployed database population and external Host/package distribution history remain UNKNOWN. Use F11 Option 3 / unknown-population planning; F11 Option 1 is not established. Per-database P0–P7 classification requires read-only evidence of schema ledger/checksums, user_version, source/snapshot inventory, active task/revision/conflict/event/projection graph, digest provenance and backup state.

No database was accessed; no migration, test, build or release was run. No implementation authorization is granted.


## 10. C05-F15 — Durable deferred source disposition candidate

F15 candidate: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

F15 proposes separating durable source disposition from schema migration history. It requires a positively verified `NO_LEGACY_SOURCE` outcome to differ from `LEGACY_IMPORT_DEFERRED`; `schema_migrations` and `PRAGMA user_version` remain schema-version facts only. The candidate does not select a physical representation, key, field or table. The M2.9.2 owner must define persistence, atomicity, crash recovery and backup/restore reconciliation.
