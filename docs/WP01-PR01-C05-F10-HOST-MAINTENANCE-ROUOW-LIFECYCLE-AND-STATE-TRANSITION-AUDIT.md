# WP01 PR01 — C05-F10 Host Maintenance, RO-UoW Lifecycle and State-Transition Audit

- Status: **AUTHOR-SIDE LIFECYCLE AUDIT COMPLETE — OWNER CONTRACT / ADAPTER EVIDENCE OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Related: M2.9.2 §6; M2.9.3 §§7.1–7.2; AUTH-31.2.4; AUTH-31.2.7; C05-F06/F07/F08/F09
- Independent review: **NOT APPOINTED / NOT PERFORMED**
- Implementation, migration and runtime authorization: **NOT GRANTED**

## 1. Objective

Audit whether the recommended, not-yet-approved Path C/C1 snapshot-only deferral can coexist safely with:
- Host startup and maintenance admission;
- durable migration-state detection and recovery;
- the one-connection, one-snapshot ReadOnlyUnitOfWork (RO-UoW) lifecycle;
- exact TaskRevision reads and the C05-F09 no-legacy-fallback boundary;
- concurrent reads, writes, restart, backup/restore and migration transitions.

This is an author-side design audit. It does not approve C1, amend M2.9.2/M2.9.3/AUTH-31.2.7, select an unverified SQLite mechanism, or claim adapter evidence.

## 2. Existing controlling requirements

1. M2.9.2 §6 requires read-only startup preflight, integrity/schema/ledger/user_version checks, immutable migration checksums, migration serialization, atomic migration statements + ledger + user_version, and fail-closed behavior for inconsistent state.
2. M2.9.2 says normal query paths do not run migrations; migration is a deliberate Host startup initialization workflow.
3. M2.9.3 §7.2 assigns UoW lifecycle to the Application Service, one Infrastructure-owned connection per UoW, shared connection across enlisted repositories, no nested UoW, and no write capabilities on RO-UoW.
4. AUTH-31.2.4 and AUTH-31.2.7 require one verification attempt to use one active RO-UoW, one stable logical snapshot, snapshot-before-facts, no connection escape, complete read-set enlistment, bounded lifetime, and discard/restart after invalidation.
5. C05-F08 recommends (but does not technically approve) a durable distinction between `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED`, `LEGACY_IMPORT_COMPLETED` and `MIGRATION_BLOCKED`; legacy-present/deferred must not be treated as a successful empty import.
6. C05-F09 requires that deferred legacy snapshots never satisfy active TaskRevision exact reads; while deferred, normal TaskRevision-dependent operations are gated and a forced no-row exact lookup is not valid `MISSING`.

## 3. Primary finding — startup admission must precede all application UoWs

**Finding F10-01 (BLOCKER):** The current documents define migration preflight and RO-UoW behavior separately, but do not yet define a single Host lifecycle contract proving that no Application Service, RO-UoW factory, repository, or business-write path becomes usable before the durable migration state and source inventory have been classified and reconciled.

A connection-level `query_only` setting or a read-only repository interface is not a substitute for Host admission. Likewise, a successful schema-ledger check alone does not prove that legacy source inventory and deferred-import state agree.

Recommended admission order:

1. Host process enters a non-serving startup phase; no transport handler or application service is exposed.
2. Migration Manager performs the M2.9.2 read-only preflight on the fixed database path.
3. It validates SQLite/header/integrity, schema ledger continuity/checksums, user_version, required schema shape, and the complete legacy source inventory.
4. It reconciles the observed source inventory against the durable migration/operating state using the owner-approved representation.
5. It determines exactly one approved operating mode: normal active operation, legacy-present/deferred maintenance, or migration-blocked.
6. It completes any explicitly authorized startup migration and post-migration integrity checks; it never auto-runs an unapproved legacy import.
7. Only then may Host expose the services/capabilities allowed in that mode.

If any step is incomplete, contradictory, unsupported or fails, Host remains non-serving for business operations. No service may interpret an unopened/unclassified database as empty or as a normal installation.

This ordering is a recommended lifecycle contract, not an assertion that the current Host implements it.

## 4. Recommended Host operating-mode state machine

The following is a conceptual lifecycle model, not a new persisted enum or physical schema proposal.

| Conceptual state | Entry condition | Permitted behavior | Forbidden behavior |
|---|---|---|---|
| `STARTING` | Process launch / restart | Internal preflight and diagnostics only | Transport/business service admission; TaskRevision reads; business writes |
| `NORMAL_ACTIVE` | Valid schema/ledger/checksums and source inventory; approved state says no deferred legacy import or import completed; postchecks pass | Approved active read/write services; RO-UoW for complete predicate read sets | Runtime migration; legacy fallback; silent repair |
| `LEGACY_IMPORT_DEFERRED` | Legacy source positively detected and preserved, but no approved import mapping | Explicit maintenance status; only separately approved non-authoritative read-only history/diagnostics | Active TaskRevision verification; Launch predicate evaluation; business writes under the safest default |
| `MIGRATION_BLOCKED` | Missing/corrupt/contradictory state, unknown/partial legacy schema, ledger/checksum/version mismatch, failed integrity/postcheck, or failed migration | Fail-closed diagnostics and recovery procedure only | Normal service admission; treating state as empty; automatic downgrade or guessed repair |
| `STOPPED_FOR_TRANSITION` | Approved migration/import/recovery requires quiescence | Drain and close active UoWs; exclusive migration/recovery operation | New UoW admission; concurrent business writes |

`LEGACY_IMPORT_COMPLETED` is a durable migration outcome/source-history fact, not by itself permission to serve. Host reaches `NORMAL_ACTIVE` only after the complete schema, migration ledger, source/target reconciliation, foreign-key/integrity and owner-required postchecks succeed.

The exact persisted representation, state vocabulary, ownership and transition rules remain M2.9.2 owner decisions. Do not overload `schema_migrations` or `user_version` with an operating-state meaning they do not currently define.

## 5. State transition and concurrency boundary

**Finding F10-02 (BLOCKER):** A check-then-act sequence in which Host reads `LEGACY_IMPORT_DEFERRED` on one connection and later starts an RO-UoW on another connection is not sufficient by itself. A concurrent state transition could occur between the check and the read, or an active UoW could overlap a migration that changes the database's logical operating mode.

Recommended conservative transition rule:

- Migration, import, restore and state-reconciliation transitions occur only while the Host is not serving business operations.
- Before a transition, stop admitting new application operations and drain/close every active RO-UoW and writable UoW.
- Confirm no application-owned connection, cursor, repository or transaction remains active.
- Run the authorized migration/recovery as the sole database state-transition owner under the M2.9.2 migration serialization contract.
- Commit the schema changes, migration ledger, user_version and approved durable state facts atomically where they belong to the same migration transaction.
- Perform post-commit ledger/schema/integrity/source-target checks before changing the process admission mode.
- On success, reopen services only in the state proven by postchecks. On failure, remain stopped/blocked; never reopen based on a partial check.
- A failed import must leave either the prior deferred state or a fully reconciled completed state; no partially active graph may be exposed.

This recommendation deliberately prefers process quiescence over an invented generation token, lease field, state table, or cross-connection admission API. If the Host may have multiple processes or multiple independent instances, the M2.9.2/Host owners must additionally define and evidence a cross-process exclusivity mechanism. This audit does not assume a singleton process or select a lock primitive.

## 6. RO-UoW admission and lifetime under each mode

| Host mode | RO-UoW factory behavior | Verification behavior |
|---|---|---|
| `STARTING` | Reject / unavailable; no usable UoW returned | Not started |
| `NORMAL_ACTIVE` | May create a UoW only after Host admission is complete | One attempt = one UoW; establish snapshot before all authoritative reads |
| `LEGACY_IMPORT_DEFERRED` | Reject TaskRevision/predicate RO-UoW admission under the recommended C1 policy | Maintenance/unavailable disposition; never valid MISSING or legacy fallback |
| `MIGRATION_BLOCKED` | Reject normal application RO-UoWs | Fail closed; no negative verification |
| `STOPPED_FOR_TRANSITION` | Reject new UoWs; wait for active UoWs to close | No verification during transition |

Within `NORMAL_ACTIVE`, the RO-UoW still must establish one stable snapshot before reading any Task, TaskRevision, Evidence, Attempt, ledger head, event page, transaction metadata, profile metadata or predicate-required projection. The migration-state preflight performed before service admission is not a substitute for this per-attempt snapshot contract.

Recommended conservative invariant: the Host's admitted operating mode is immutable for the lifetime of an admitted service generation. A mode transition requires quiescing the Host and closing all UoWs before the next generation is admitted. The exact process-generation mechanism is owner-defined; this audit does not add an admission token or database field.

If the owner instead permits state transitions while the Host remains serving, it must specify how every verifier's operating-state fact is bound atomically to its RO-UoW snapshot and how a transition cannot race with the first read or subsequent exact lookup. A separate pre-check on another connection is insufficient.

## 7. Read/write policy while legacy import is deferred

Under the recommended C1 safest default:

- Do not expose active TaskRevision exact reads, Launch predicate verification, task state-changing APIs, or business writes.
- Do not accept fresh active tasks unless an independently approved design proves how those new active tasks coexist with deferred legacy history and how the state/foreign-key/exact-read invariants remain complete.
- Do not treat the legacy compatibility reader as an application TaskReadRepository or TaskRevision reader.
- A future legacy-history view, if separately approved, must be read-only, separately typed/routed, visibly marked historical/non-authoritative/unverified, and excluded from predicate RO-UoW read sets.
- Diagnostics must not mutate schema, source rows, projections, migration ledger or operating state.
- No automatic import, downgrade, repair, placeholder metadata, partial quarantine, or dual writer is permitted.

This preserves F08's safest default and does not decide the still-open question of whether a narrower maintenance-only read surface is required.

## 8. Restart, backup/restore and failure recovery

### 8.1 Restart

Every process restart returns to `STARTING`. Host must repeat preflight and source-inventory reconciliation; it must not trust an in-memory prior mode or a stale cached status. If persisted state and actual source inventory disagree, enter `MIGRATION_BLOCKED`.

### 8.2 Backup

Before a migration that may mutate schema/source state, retain the M2.9.2 Online Backup API requirement. Verify the backup independently (including integrity check and approved digest evidence) before proceeding. A raw copy of the active database main file is not a valid complete backup under the existing WAL design.

### 8.3 Restore

A restore is a state transition, not a normal read. Stop the Host, close all UoWs, restore only through an owner-approved procedure, then repeat the complete startup preflight against the restored database. Verify that the restored migration ledger, user_version, schema checksums, durable operating state and legacy source inventory are mutually consistent. Never carry forward an in-memory `NORMAL_ACTIVE` state from before restore.

### 8.4 Failure matrix

| Failure point | Required safe result |
|---|---|
| Startup preflight fails | Remain non-serving / `MIGRATION_BLOCKED` |
| Source inventory cannot be fully classified | `MIGRATION_BLOCKED`; not empty import |
| Migration lock/busy timeout | No concurrent migration; remain stopped/blocked with diagnostic |
| Migration fails before commit | Transaction rollback; preserve prior durable state and legacy source |
| Process crashes before migration commit | On restart, re-read ledger/schema; expect rollback or block on inconsistency |
| Process crashes after commit but before service admission | On restart, revalidate committed state and postchecks before admission |
| Postcheck fails after commit | Remain `MIGRATION_BLOCKED`; do not serve partially validated state |
| RO-UoW entry/snapshot establishment fails | Attempt unavailable/unverifiable; no empty result |
| RO-UoW invalidates or close fails | Discard all attempt facts; no successful verification |
| Restore produces state/source mismatch | `MIGRATION_BLOCKED`; no automatic repair or fallback |

## 9. Cross-contract consistency findings

| Area | Result | Required owner closure |
|---|---|---|
| Startup before service admission | BLOCKER | M2.9.2 + Host lifecycle owner defines exact ordering |
| Durable mode/source reconciliation | BLOCKER | M2.9.2 defines authoritative representation and mismatch rules |
| Transition vs active RO-UoW race | BLOCKER | Host/M2.9.3 defines quiescence/exclusivity and process-count assumptions |
| RO-UoW snapshot lifecycle | CONSISTENT IN PRINCIPLE | Adapter owner supplies concrete mechanism and evidence; no mechanism assumed here |
| Deferred mode exact-read behavior | CONSISTENT WITH F09 | Keep normal verifier gated; no MISSING or legacy fallback |
| Deferred-mode business writes | OPEN | M2.9.2 + Host owner approve safest-default block or a separately justified exception |
| Legacy history diagnostics | OPEN | Separate compatibility contract, if required |
| Restart/backup/restore | DESIGN REQUIREMENTS IDENTIFIED | M2.9.2/Host owner specifies durable state and recovery sequence |
| Cross-process exclusivity | OPEN | Owner must state supported process topology and prove serialization |
| Tests and adapter conformance | NOT AVAILABLE | Requires separate implementation authorization |

## 10. Required owner decisions

1. **M2.9.2 owner:** define durable operating-state representation, source-inventory classification, allowed transitions, atomicity with migration ledger/user_version, and mismatch handling.
2. **M2.9.3 / Host lifecycle owner:** define startup admission order, service exposure boundary, UoW factory gating, drain/close behavior, and process-generation lifecycle.
3. **SQLite adapter owner:** identify the concrete snapshot establishment mechanism, its failure/invalidation semantics, and evidence that every enlisted repository uses the same connection/snapshot. Do not infer this from `query_only` or connection creation.
4. **Migration owner:** define exclusive migration/import/restore operation and all-or-nothing recovery behavior, including crash-before/after-commit cases.
5. **Host deployment owner:** state whether multiple Host processes/instances may access the same database and specify the corresponding cross-process exclusivity proof.
6. **Outcome taxonomy owner:** map startup blocked, maintenance admission rejection, UoW unavailable, snapshot invalidation and cleanup failure to existing authoritative outcomes; do not invent global ReasonCodes or evidence statuses.
7. **Independent reviewer:** after owners close the above, review the combined startup + migration + RO-UoW lifecycle and race boundary.

## 11. Acceptance-test requirements (not executed)

After owner approval and separate implementation authorization, tests must demonstrate:

- No transport/application service or RO-UoW becomes usable before startup preflight and source/state reconciliation complete.
- Fresh database, no-legacy database, legacy-present/deferred database, completed-import database and inconsistent database are classified distinctly.
- Missing/corrupt/unknown/partial state or source inventory fails closed.
- Deferred state blocks TaskRevision-dependent operations and, under the safest default, all business writes.
- A deferred exact-read no-row result never maps to valid MISSING and never falls back to legacy rows.
- No migration/import/restore begins while any application UoW or repository remains active.
- No new UoW enters after transition shutdown begins.
- Concurrent attempts cannot observe mixed operating states or mixed database snapshots.
- Multiple Host processes, if supported, cannot bypass migration exclusivity.
- Migration transaction failure leaves the prior deferred state; post-commit crash is revalidated before service admission.
- Restart and restore re-run full preflight and reconcile durable state with source inventory.
- Backup verification is performed before schema mutation; WAL-consistent backup requirements are honored.
- Every normal verification attempt uses exactly one RO-UoW and one stable snapshot; all required readers are enlisted and no repository opens another connection.
- Snapshot invalidation, read failure and close failure discard all partial results and cannot become MISSING or success.
- No read-side operation performs migration, repair, projection rebuild, cleanup write or event append.
- Existing schema_migrations checksum and user_version invariants remain intact.

No tests, migrations, database reads, restores or runtime operations were performed.

## 12. Gate disposition

| Gate | Status |
|---|---|
| C05-F10 author-side Host / migration / RO-UoW lifecycle audit | COMPLETE |
| Startup admission ordering | OPEN — OWNER CONTRACT REQUIRED |
| Durable operating-state/source reconciliation | OPEN — M2.9.2 OWNER |
| Transition quiescence / active-UoW race prevention | OPEN — HOST/M2.9.3 OWNER |
| Concrete SQLite snapshot mechanism | NOT ESTABLISHED |
| Cross-process migration exclusivity | OPEN — TOPOLOGY/OWNER DECISION |
| Deferred-mode read/write policy | SAFEST DEFAULT RECOMMENDED; OWNER DECISION OPEN |
| Adapter conformance tests | NOT RUN / NOT AVAILABLE |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| Migration / implementation authorization | NOT GRANTED |

## 13. Non-authorization

This audit does not approve Path C/C1, amend M2.9.2/M2.9.3/AUTH-31.2.4/AUTH-31.2.7, define a new physical state table/column/enum/token/lease/generation field, select a SQLite pragma/isolation/lock/retry mechanism, change Host APIs or Protocol signatures, implement service admission or a migration lock, modify code/schema/DDL/migration/API/Ports/Repository/UoW/storage/runtime, run tests or migrations, access/restore/modify a database, appoint/contact an independent reviewer, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 10. C05-F13 — Host admission matrix integration

Audit: `docs/WP01-PR01-C05-F13-DATABASE-POPULATION-HOST-ADMISSION-CAPABILITY-MATRIX-AUDIT.md`.

F13 converts the P0–P7 evidence classes into Host capability gates. It reinforces F10's requirement that every restart begins in non-serving STARTING and no service/UoW is exposed before full preflight, source-state reconciliation and postchecks. P1/P2 deferred populations deny TaskRevision reads, predicate verification and all business writes under recommended C1; P3/P4 require digest/profile/version and event/projection provenance; P5 requires explicit HostVersion compatibility; P6/P7 remain blocked.

This is a design audit only. It adds no fields, runtime states, APIs, locks, migrations or error identifiers; no tests or runtime operations were performed.
