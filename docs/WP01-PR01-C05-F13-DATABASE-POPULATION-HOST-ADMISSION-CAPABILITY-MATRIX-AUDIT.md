# WP01 PR01 — C05-F13 Database Population / Host Admission / Capability Matrix Audit

- Status: **AUTHOR-SIDE ADMISSION MATRIX COMPLETE — OWNER CONTRACT AND EVIDENCE REQUIRED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Related: M2.9.2 §§6–7; M2.9.3 §7; M2.10.7 WP02 §§3, 6–9; C05-F08–F12; AUTH-31.2.4 / AUTH-31.2.7
- Scope: classify Host admission and permitted capabilities for P0–P7 database populations
- Database access, runtime operations, migration, implementation and tests: **NOT AUTHORIZED**

## 1. Objective and boundary

C05-F12 established P0–P7 as evidence classifications, not runtime states. C05-F10 established a conceptual Host lifecycle:
`STARTING`, `NORMAL_ACTIVE`, `LEGACY_IMPORT_DEFERRED`, `MIGRATION_BLOCKED`, and `STOPPED_FOR_TRANSITION`.

This audit maps each database population to:
- Host process/service admission;
- diagnostic access;
- TaskRevision exact reads and predicate RO-UoW;
- business writes and fresh task intake;
- migration/import;
- backup/restore/recovery;
- evidence required before leaving a restricted mode.

The matrix is a design recommendation for owner approval. It does not create new runtime states, error codes, APIs, database fields, policy rules or implementation behavior.

## 2. Core distinction — process start is not business admission

Every Host process launch/restart begins conceptually in `STARTING`. It may perform only controlled initialization and preflight. No transport handler, Application Service, business Repository, TaskRevision RO-UoW or business write capability is exposed until the full classification and postchecks complete.

A Host executable may be launched by the operating system while the application remains non-serving. A diagnostic endpoint, if separately approved, must not imply business readiness.

The following terms are deliberately separate:

| Term | Meaning |
|---|---|
| Process start | OS successfully launched the Host process |
| Initialization | Host performs fixed-path, read-only preflight and any explicitly authorized initialization/migration |
| Service admission | Host exposes the application capabilities allowed by the validated database state |
| TaskRevision verification admission | A complete authoritative RO-UoW can be created after Host service admission |
| Migration/recovery admission | Host is quiesced and an explicitly authorized state-transition operation may run |
| Business readiness | All schema, source, digest provenance, integrity, compatibility and required postchecks have passed |

Do not expose normal business readiness merely because the process is alive, the SQLite file opens, a ledger exists, or a migration command returned success.

## 3. Capability vocabulary

| Capability | Meaning |
|---|---|
| C0 — Process/preflight | Start process in non-serving mode; fixed-path read-only inspection; internal diagnostics |
| C1 — Maintenance diagnostics | Restricted read-only diagnostics of schema/source/ledger and approved maintenance status; no application-level Task/TaskRevision semantics |
| C2 — Historical snapshot view | Optional, separately approved read-only legacy-history surface; visibly historical, non-authoritative and unverified; never a TaskReadRepository/TaskRevision reader |
| C3 — Active TaskRevision exact read | Exact lookup by `(task_id, request_revision)` through an admitted RO-UoW and stable snapshot; no legacy fallback |
| C4 — Predicate verification | Launch/policy predicate read-set evaluation through one complete RO-UoW snapshot |
| C5 — Business writes | Active task creation/change and other normal application writes |
| C6 — Authorized migration/import | Explicitly approved schema migration or legacy import while Host is quiesced, backed up, exclusively controlled and postchecked |
| C7 — Authorized recovery/restore | Isolated backup verification/restore under an approved recovery procedure; no direct active-file overwrite |
| C8 — Readiness publication | Advertise business readiness only after all admission gates pass |

C2 is not implicitly included in C1. No history view is authorized merely because it would be useful. C6/C7 are maintenance operations, not normal serving capabilities.

## 4. P0–P7 admission matrix

The table below is the recommended default. A database remains restricted if any required evidence is absent.

| Population | Process / Host mode after preflight | C1 diagnostics | C2 history view | C3 exact read | C4 predicate RO-UoW | C5 business writes | C6 migration/import | C7 recovery |
|---|---|---|---|---|---|---|---|---|
| **P0 verified fresh** | May enter NORMAL_ACTIVE only after approved fresh initialization, complete schema/ledger checks and postchecks | Yes | Not applicable | Yes, after admission | Yes, after admission | Yes, after admission | Only explicitly authorized fresh-schema initialization; no runtime migration | Yes, only by approved recovery process |
| **P1 legacy pre-migration** | Remain non-serving maintenance; no business admission | Yes | Only if separately approved and read-only | No | No | No | Only approved v1 snapshot-preservation / revised migration path after F11/F12 owner closure; no unresolved v2 import | Yes, isolated backup/recovery only |
| **P2 v1 committed, v2 not committed** | LEGACY_IMPORT_DEFERRED or MIGRATION_BLOCKED depending on durable state/inventory consistency; never NORMAL_ACTIVE by default | Yes | Only if separately approved | No | No | No | Later import only after approved mapping/contract and forward migration; do not run current v2 blindly | Yes, approved isolated recovery |
| **P3 v2 import committed** | No automatic admission. Remain restricted until every imported row and graph passes authoritative provenance/reconciliation review | Yes | Legacy snapshot view only if separately approved | Only after TaskRevision digest/profile/version provenance and exact-read contract are proven | Only after all predicate facts/read-set and event/projection consistency are proven | Only after complete owner-approved compatibility and integrity gate | No re-import, rewrite or C1 reclassification; forward remediation only if separately approved | Yes, approved isolated recovery |
| **P4 v5 events/projections committed** | No automatic admission. Remain restricted until v2 source provenance plus v5 event/projection graph are fully reconciled | Yes | Only if separately approved | Only after exact TaskRevision and event/projection provenance checks pass | Only after full read-set and projection checks pass | Only after all active graph and compatibility gates pass | No replay/rebuild or deletion by default; forward remediation only under separate authorization | Yes, approved isolated recovery |
| **P5 later schema v6+ / other version** | NORMAL_ACTIVE only if exact Host compatibility declaration covers the database version and all migration/checksum/integrity/provenance checks pass; newer-than-Host remains blocked | Yes | Conditional | Conditional on full compatibility and exact-read contract | Conditional on full compatibility | Conditional on full compatibility | Only forward migration explicitly supported by this Host and separately authorized | Yes, approved isolated recovery |
| **P6 partial / contradictory / corrupt** | MIGRATION_BLOCKED or RECOVERY_BLOCKED; non-serving | Restricted diagnostics only | No, unless a separate forensic procedure explicitly authorizes a safe copy | No | No | No | No automatic migration/repair; only separately approved forensic remediation on isolated copy | Only controlled recovery/forensic workflow; no active replacement before validation |
| **P7 unknown / mixed provenance** | Non-serving; UNKNOWN is not a runtime success state; map to MIGRATION_BLOCKED pending classification | Restricted diagnostics only | No, unless separately approved on a verified copy | No | No | No | No migration until population and artifact identity are classified | Isolated backup verification may be performed under approval; no active restore without classification |

### 4.1 Important qualifications

- P0 is not “no ledger found”. It requires complete evidence of a fresh database or a controlled fresh initialization path, with no legacy source and no unexpected user data.
- P1 does not authorize the old v2 import. The C1 recommendation remains owner-unapproved.
- P2 is not a successful empty import. The presence of preserved legacy snapshots is a positive source fact.
- P3/P4 are not automatically safe merely because migration ledger versions are continuous. C-03/F06 require authoritative digest/profile/schema provenance; event and projection existence does not repair missing provenance.
- P5 is not automatically safe merely because it is newer. A database version above the current Host's supported maximum must be rejected for writes; no downgrade is implied.
- P6/P7 are never eligible for business admission by guessing, table creation, checksum rewrite, legacy fallback or partial row skipping.

## 5. Admission gates and order

Recommended sequence, consistent with F10 and M2.10.7:

1. **G0 — Non-serving start:** enter conceptual `STARTING`; do not expose transport/business services or any application UoW.
2. **G1 — Fixed-path and file gate:** verify configured application database path, file identity/type/ACL and SQLite runtime; an existing database open failure must not fall back to CREATE_NEW.
3. **G2 — Integrity and schema gate:** read-only SQLite/header/quick_check; inspect exact schema shape, tables/indexes/triggers/FKs; run required foreign-key/integrity checks under the approved procedure.
4. **G3 — Ledger gate:** verify contiguous `schema_migrations`, exact immutable migration names/checksums, and `PRAGMA user_version` equality with ledger maximum; reject a database version newer than Host support.
5. **G4 — Source disposition gate:** inventory legacy source/snapshot objects and reconcile them with the owner-approved durable source-disposition contract. `schema_migrations` and `user_version` do not substitute for this fact.
6. **G5 — Data graph/provenance gate:** where target data exists, reconcile Task anchors, TaskRevisions, digest/profile/schema versions, conflicts, events, projections, foreign keys and legacy source/target facts. Preserve unverified legacy results as unverified snapshots.
7. **G6 — Population classification:** assign exactly one supported P0–P7 classification from evidence. If multiple signatures conflict, classify P6 or P7, not the most permissive matching row.
8. **G7 — Explicit operation gate:** only run a separately authorized migration or recovery operation; Host remains quiesced, all UoWs closed, backup verified, migration owner exclusive, and artifact/checksum immutable.
9. **G8 — Postcheck gate:** verify resulting schema, ledger, user_version, integrity, source/target reconciliation and any required graph/projection checks. A successful transaction alone is not readiness.
10. **G9 — Capability admission:** expose only the capabilities listed for the proven population. Publish business readiness only if the population's complete admission criteria pass.

Any failure, missing evidence, unsupported schema or contradictory state keeps the Host non-serving for business operations.

## 6. RO-UoW and exact-read admission

- `STARTING`, `LEGACY_IMPORT_DEFERRED`, `MIGRATION_BLOCKED`, `RECOVERY_BLOCKED` and `STOPPED_FOR_TRANSITION` do not admit normal application RO-UoWs.
- Only `NORMAL_ACTIVE`, after G0–G8, may create a predicate RO-UoW.
- Each verification attempt still establishes one stable logical snapshot before reading any predicate facts; startup preflight is not a substitute.
- Every exact TaskRevision read is by exact `(task_id, request_revision)`. No fallback to legacy tables, payloads, timestamps, task status, projections or compatibility views.
- In deferred/blocked/unknown populations, a forced exact read cannot return a valid `MISSING`; it must remain unavailable/incomplete/unverifiable under the eventually approved outcome taxonomy.
- A valid exact-revision absence is possible only after a complete authoritative lookup in an admitted, fully reconciled database snapshot.
- RO-UoW failure, snapshot invalidation or close failure invalidates the attempt's read facts; no negative verification result may be inferred.

## 7. Write admission and fresh-task intake

Recommended C1 safest default:
- P1/P2 deferred or unknown: no business writes, including fresh task submissions.
- Do not create active Task anchors without authoritative TaskRevision rows satisfying all required non-null fields and deferred composite foreign keys.
- Do not create task.received events/projections for deferred snapshots.
- Do not accept fresh tasks into the same database while legacy import is deferred unless a separate owner-approved isolation contract proves that the new active graph remains complete and that the deferred source state cannot be mistaken for a fully migrated installation.
- P3/P4 write admission is conditional on provenance and graph reconciliation; a successful historical import alone is not sufficient.
- P5 writes require explicit HostVersion/schema compatibility.
- P6/P7 always deny writes.

This is a conservative project-owner recommendation already reflected in F08/F10; it is not an approved technical implementation contract.

## 8. Migration and recovery admission

### 8.1 Migration

C6 may be considered only when:
- exact immutable migration artifact and checksum are identified;
- source database population is classified;
- migration is explicitly authorized by the correct technical owner;
- a consistent Online Backup API backup is independently verified;
- Host has stopped admitting operations and all active UoWs/connections are drained/closed;
- cross-process exclusivity is defined if multiple Host processes may access the same database;
- migration preflight/apply/postflight is all-or-nothing under the approved transaction boundaries;
- no unsupported legacy row is silently skipped, quarantined, rewritten or assigned placeholder metadata;
- failed migration preserves the prior source and durable state;
- postchecks pass before any capability admission.

### 8.2 Recovery / restore

Recovery is not a shortcut around classification:
- restore only to an isolated path first;
- verify backup digest/manifest, SQLite integrity, ledger/checksums, user_version, schema fingerprint, source disposition, source inventory and supported Host compatibility;
- include WAL-consistent backup semantics; raw main-file copy is not assumed complete;
- compare restored state with required recovery boundaries and source/target graph;
- require explicit approval before active-path switch;
- retain original active database and isolated restore copy until approved postchecks pass;
- after restore, restart from `STARTING` and repeat all gates;
- any mismatch remains `RECOVERY_BLOCKED` / `MIGRATION_BLOCKED`; no in-memory prior NORMAL_ACTIVE status survives restore.

## 9. State transition matrix

| From | Trigger | To | Required condition | Forbidden shortcut |
|---|---|---|---|---|
| Process absent | Host launch | STARTING | Always | Reuse cached serving state |
| STARTING | Complete verified fresh initialization | NORMAL_ACTIVE | P0 evidence + approved fresh baseline + postchecks | Treat missing tables/ledger as proof of fresh |
| STARTING | Legacy source preserved and import deferred | LEGACY_IMPORT_DEFERRED | Positive source inventory + authoritative deferred disposition + consistent schema | Treat as empty import |
| STARTING | Unknown/partial/corrupt/contradictory state | MIGRATION_BLOCKED / RECOVERY_BLOCKED | Any required gate fails | Guess the nearest schema |
| LEGACY_IMPORT_DEFERRED | Approved later import begins | STOPPED_FOR_TRANSITION | Owner approval, exact mapping, backup, quiescence, exclusive transition | Import while serving |
| STOPPED_FOR_TRANSITION | Import fully commits and all postchecks pass | STARTING, then reclassify | Complete active graph and durable import outcome verified | Directly flip to NORMAL_ACTIVE without restart/preflight |
| STOPPED_FOR_TRANSITION | Migration fails / rollback | Prior verified disposition or MIGRATION_BLOCKED | Transaction outcome and prior source snapshot revalidated | Expose partial active graph |
| NORMAL_ACTIVE | Authorized migration/restore required | STOPPED_FOR_TRANSITION | Stop admission and drain all UoWs | Check-then-act on separate connection while serving |
| Any mode | Restore begins | STOPPED_FOR_TRANSITION | Host quiesced, isolated restore | Overwrite active database in place |
| STOPPED_FOR_TRANSITION | Restore/postcheck mismatch | RECOVERY_BLOCKED | Mismatch evidence retained | Reopen business services |
| Any process restart | Restart | STARTING | Repeat full preflight and classification | Persist in-memory NORMAL_ACTIVE |

The conceptual Host modes are not proposed persisted enum values. Exact durable source-disposition semantics remain an M2.9.2 owner decision.

## 10. Failure-to-capability mapping

| Failure / missing evidence | Required mode/disposition | C1 diagnostics | C3/C4/C5 |
|---|---|---|---|
| Database path missing where an existing DB is expected | Blocked; no CREATE_NEW fallback | Restricted | Deny |
| SQLite open/ACL/runtime failure | MIGRATION_BLOCKED | Only external/internal diagnostics | Deny |
| quick_check / integrity / foreign_key failure | MIGRATION_BLOCKED or RECOVERY_BLOCKED | Restricted | Deny |
| Ledger gap / checksum mismatch | MIGRATION_BLOCKED | Restricted | Deny |
| user_version != ledger maximum | MIGRATION_BLOCKED | Restricted | Deny |
| Schema version newer than Host | Unsupported-schema blocked | Restricted | Deny writes |
| Partial/unknown legacy schema | MIGRATION_BLOCKED | Restricted | Deny |
| Source exists but no disposition | MIGRATION_BLOCKED | Restricted | Deny |
| Deferred marker but source missing/changed | MIGRATION_BLOCKED | Restricted | Deny |
| Deferred marker with matching preserved source | LEGACY_IMPORT_DEFERRED | Yes | Deny |
| Imported TaskRevision has unknown digest profile/provenance | MIGRATION_BLOCKED pending owner review | Restricted | Deny |
| Event/projection orphan or mismatch | MIGRATION_BLOCKED | Restricted | Deny |
| Backup/restore digest or state mismatch | RECOVERY_BLOCKED | Recovery diagnostics only | Deny |
| RO-UoW snapshot cannot be established | Attempt unavailable/unverifiable | N/A | No predicate result |
| RO-UoW invalidated or close fails | Discard attempt facts | N/A | No predicate result |

No new ReasonCode or taxonomy identifier is introduced by this mapping. The final public error/outcome mapping remains with the owning taxonomy contract.

## 11. Owner decisions required

1. **M2.9.2 Schema/Migration owner:** approve the P0–P7 source/schema classification evidence and the durable source-disposition contract.
2. **M2.9.2 + TR-DIGEST owners:** define exact acceptance of P3/P4 historical TaskRevision digest/profile/schema provenance and any remediation path.
3. **M2.9.3 / Host lifecycle owner:** approve the Host admission sequence, capability matrix, RO-UoW gate, and exact-read semantics for every population.
4. **Host release owner:** define HostVersion-to-schema compatibility declarations and handling of unsupported newer schemas.
5. **Migration owner:** define exclusive migration/import/restore admission, backup, atomicity, crash recovery and cross-process behavior.
6. **Recovery owner:** approve isolated restore and active-path switch gates.
7. **Taxonomy owner:** map restricted Host/read outcomes to existing stable dispositions without inventing new ReasonCodes.
8. **Independent reviewer:** review F11/F12/F13 as one joined migration-state, deployment compatibility and Host admission package before any implementation authorization.

## 12. Acceptance criteria (not executed)

- Every startup begins non-serving in STARTING.
- No application service, repository or RO-UoW is exposed before complete preflight and source-state reconciliation.
- P0 requires positive fresh-baseline evidence, not mere absence of expected tables.
- P1/P2 cannot expose TaskRevision reads, predicate verification or business writes under C1.
- P3/P4 cannot be admitted solely from ledger version; digest/profile/version and graph/event/projection provenance must pass.
- P5 requires exact Host compatibility; newer-than-Host schema blocks writes.
- P6/P7 fail closed.
- No legacy snapshot fallback can satisfy an exact TaskRevision read.
- Every admitted predicate attempt uses one stable RO-UoW snapshot.
- Migration/import/restore requires Host quiescence and all UoWs closed.
- No migration runs in ordinary request/health-check paths.
- Backup/restore preserves and revalidates schema ledger, source disposition and source inventory.
- Postcheck failure prevents readiness.
- Restart repeats all gates and does not reuse cached serving state.
- All capability transitions are deterministic and auditable.
- Tests must cover every P0–P7 row, failure condition, transition and crash boundary after separate implementation authorization.

No tests, database access, migration, restore, runtime operation or implementation were performed.

## 13. Gate disposition

| Gate | Status |
|---|---|
| P0–P7 evidence classifications | Defined by F12; no deployed databases classified |
| Host capability vocabulary | Author-side proposal complete |
| P0–P7 Host admission matrix | Author-side audit complete |
| Startup ordering / no early service admission | Owner contract required |
| C1 deferred write/read restrictions | Recommended; technical approval pending |
| P3/P4 provenance and event/projection acceptance | OPEN — TR-DIGEST/M2.9.2 owners |
| P5 HostVersion/schema compatibility | OPEN — Host release owner |
| Cross-process exclusivity | OPEN — deployment topology unknown |
| Durable state representation | OPEN — M2.9.2 owner |
| Error/outcome taxonomy mapping | OPEN — taxonomy owner |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| Implementation, migration and test authorization | NOT GRANTED |

## 14. Non-authorization

This audit does not approve C1 or any P0–P7 database state, add persisted modes/fields/tables, alter M2.9.2/M2.9.3/M2.10.7, create APIs/ports/repositories/locks/generation tokens, define new ReasonCodes, access or classify a deployed database, perform a backup/restore, run SQL/migrations/tests, change Host startup code, accept fresh tasks during deferred mode, re-import historical tasks, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 5. C05-F14 — P3/P4 historical trust gate

F14 audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

F14 specifies that P3/P4 are not automatically trusted by virtue of committed migration versions. It distinguishes legacy payload, PR01-D JCS payload, version-bound TaskRevision envelope and Audit Event hash domains. It clarifies that v5 migration-origin `task.received` events attest migration provenance, not original receipt time/request identity. P4 additionally requires complete AUTH-31.2.6 ledger validation; projections remain derived and Launch Event uniqueness excludes all five projections per AUTH-31.2.8.

No P3/P4 exact-read, predicate or business-write admission is approved by F14. Historical source/profile evidence and technical owner approval remain required.
