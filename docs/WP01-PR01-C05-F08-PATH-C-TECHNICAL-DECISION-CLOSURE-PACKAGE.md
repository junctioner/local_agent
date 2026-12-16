# WP01 PR01 — C05-F08 Path C Technical Decision Closure Package

- Status: **DECISION PACKAGE PREPARED — TECHNICAL OWNER DISPOSITION NOT RECEIVED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Scope: historical TaskStore migration / TaskRevision import boundary
- Related analysis: `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`
- Independent review: **NOT APPOINTED / NOT PERFORMED**
- Implementation / migration authorization: **NOT GRANTED**

## 1. Decision required

M2.9.2 currently requires every active task anchor to reference a TaskRevision, and the TaskRevision row requires non-NULL digest/version metadata. The legacy TaskStore does not establish authoritative historical Task Protocol, canonicalization-profile, digest-profile or immutable revision metadata. C-03 and C05-F06 prohibit inventing those facts or relabeling the legacy digest.

The M2.9.2 Schema/Migration owner and TR-DIGEST owner must jointly select a migration disposition and define the resulting normative contract. This package provides a recommended decision, alternatives, exact acceptance conditions, and an owner response template. It does not make the decision on their behalf.

## 2. Recommendation

<Recommended interim technical direction — pending owner approval>

**Select Path C with Option C1 (snapshot-only deferral) as the interim design direction.**

Rationale:
1. It preserves historical facts without asserting provenance the legacy source does not contain.
2. It preserves the current active TaskRevision invariants instead of weakening NOT NULL, uniqueness, immutability or foreign-key constraints to accommodate incomplete history.
3. It avoids creating synthetic task.received events, task-state projections, normalized conflicts or request identities for tasks that have no authoritative active TaskRevision.
4. It is the smallest semantic change to the active task model; legacy information remains inspectable only through an explicitly non-authoritative compatibility surface.
5. A later import can proceed only after Path A evidence or a separately approved Path B contract exists, using a separately versioned forward migration/design.

This recommendation has a strict consequence: **a database containing legacy rows whose import is deferred must remain in a durable migration-blocked/maintenance state for operations that require an active TaskRevision.** It must not be treated as an ordinary fully migrated writable installation. Whether unrelated fresh task submissions may be accepted in that state is deliberately not assumed; the owner must explicitly decide it. The safest default is to block all business writes until a separately approved operating mode is specified.

## 3. Option comparison

| Option | Required proof / contract | Compatibility impact | Main risk | Recommendation |
|---|---|---|---|---|
| Path A — proven historical profile mapping | Authoritative evidence per eligible row proving protocol schema, canonicalization profile, digest profile, exact byte provenance and deterministic mapping | Potentially smallest target-schema change; only proven rows eligible | Current legacy rows do not carry the required selectors; partial/mixed history can invalidate all-or-nothing import | Do not select without source evidence |
| Path B — explicit versioned legacy-import contract | New normative import representation, digest profile, byte/source provenance rules, exact-read interpretation and migration rules | Adds a distinct historical contract/version and read/verification branch | Can accidentally imply old rows originally carried metadata or conflate original and transformed digest domains | Viable future alternative only after complete contract and review |
| Path C / C1 — snapshot-only deferral | Preserve legacy tables read-only; no active task/revision/conflict/event/projection graph for deferred rows; durable deferred state and Host maintenance gate | Legacy data remains available only as non-authoritative history; active TaskRevision APIs cannot serve it | Operational lockout and deferred-state lifecycle must be designed explicitly | **Recommended interim direction** |
| Path C / C2 — hybrid non-authoritative inventory | A separately defined inventory object, with no TaskRevision semantics, plus compatibility/read and lifecycle contract | Adds a new persistence/read model and more schema/API surface | Risk of accidental promotion or dual semantics; not present in current M2.9.2 | Not recommended unless a concrete product requirement requires it |
| Path C / C3 — wait for proven mapping | No schema change until source evidence or contract is ready | Preserves current M2.9.2 unchanged but leaves migration unresolved | Migration cannot complete for legacy installations | Acceptable as temporary pre-design hold, not a complete migration plan |

C2/C3 labels in this package are local comparison labels only; they do not redefine F07's Path C1/C2/C3 terminology. The authoritative F07 option names are: C1 snapshot-only deferral, C2 explicit versioned legacy-import contract, C3 proven historical profile mapping.

## 4. Recommended C1 normative rules for owner approval

If the technical owners approve C1, the following rules should be made normative in a separately revised M2.9.2 design:

### 4.1 Source detection and state

- Distinguish at least: `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED`, `LEGACY_IMPORT_COMPLETED`, and `MIGRATION_BLOCKED`.
- `NO_LEGACY_SOURCE` may complete a verified empty import.
- `LEGACY_IMPORT_DEFERRED` means legacy source rows were positively detected and preserved, but not imported into the active TaskRevision graph. It must never be represented as a successful empty import.
- State must survive close/reopen, process restart, backup/restore and migration retry. Its exact physical representation and ownership must be specified by M2.9.2; this package does not prescribe an unreviewed column/table or overload existing ledger fields.
- The state transition and schema migration ledger must be atomic and idempotent under a documented transaction boundary.

### 4.2 Active task and revision invariants

- Do not insert a row into active `tasks` without its corresponding valid `task_revisions` row.
- Retain `tasks.current_revision NOT NULL`, the deferred composite FK, TaskRevision non-NULL digest/version requirements, immutability and approved uniqueness semantics.
- Do not create placeholder digests, guessed schema versions, guessed source types or synthetic revision ordinals.
- Deferred legacy tasks are not active tasks and are not returned by active TaskRevision exact-read APIs.

### 4.3 Conflicts, events and projections

- Do not map legacy conflicts into active `task_conflicts` if the referenced active task/revision graph is absent. Preserve original conflict rows and keys in the read-only legacy snapshot.
- Do not append `task.received` events or create `task_state_projection` rows for deferred legacy tasks.
- Do not create synthetic request IDs or migration events merely to satisfy projection constraints.
- Legacy result reports remain in the legacy snapshot, marked legacy/unverified/execution_verified=false; no normative results, result events or result projections.

### 4.4 Host operating mode

- A legacy-present/deferred database starts in an explicit maintenance/migration-blocked mode for all operations that require authoritative active TaskRevision state.
- The owner must decide whether any read-only legacy-history view is allowed and define clear labeling so it cannot be mistaken for active/verified data.
- Safest default: block all business writes until the import is completed under an approved path. Any exception for unrelated fresh submissions requires a separately specified isolation and API contract.
- Startup must fail closed if the persisted migration state is missing, contradictory, corrupt or inconsistent with the actual legacy snapshot inventory.
- The Host must not silently auto-retry an unapproved import or downgrade to the old schema.

### 4.5 Later import

- Later import requires a separate approved mapping/contract, exact source inventory, row eligibility, provenance, digest construction, byte-preservation rules and target reconciliation.
- Prefer a separately versioned forward migration or explicitly versioned import operation; do not mutate immutable migration files/checksums.
- Preserve whole-transaction atomicity for the active import graph; a failed attempt leaves the database in the prior deferred state.
- Define deterministic idempotency and retry behavior. Never silently skip, quarantine or partially activate rows absent a separate approved design.

## 5. Required owner decisions

The following are the exact decisions needed to close the design issue.

| ID | Decision question | Recommended disposition | Approval owner |
|---|---|---|---|
| F08-01 | Select historical migration path | Path C / C1 snapshot-only deferral | M2.9.2 + TR-DIGEST jointly |
| F08-02 | Preserve active schema invariants? | Yes; no active task without authoritative revision; keep non-NULL and FK constraints | M2.9.2 |
| F08-03 | Deferred state semantics | Distinguish no legacy source from present-but-deferred; durable and restart-safe | M2.9.2 |
| F08-04 | Legacy conflict mapping | Defer target conflict rows; preserve original legacy rows read-only | M2.9.2 |
| F08-05 | v5 event/projection behavior | No event/projection for deferred tasks | M2.9.2 + event/projection owner |
| F08-06 | Host operating mode | Maintenance/read-only; safest default blocks all business writes | M2.9.2 + Host contract owner |
| F08-07 | Legacy compatibility reads | Optional read-only view, clearly non-authoritative; no exact TaskRevision read substitution | M2.9.3 + M2.9.2 |
| F08-08 | Later import path | Separate forward migration/operation after A/B proof and approval; all-or-nothing | M2.9.2 + TR-DIGEST |
| F08-09 | Acceptance criteria | Add deferred-state, restart, write-gate, no-active-graph, retry and recovery tests | M2.9.2 |
| F08-10 | Version/checksum policy | Preserve immutable migration artifacts; any changed semantics require separately versioned forward design | M2.9.2 |

## 6. Required M2.9.2 document revision scope

If C1 is approved, the owner-authored revision should reconcile at least:
- §4.3 active tasks and TaskRevision FK invariant;
- §4.4 conflict mapping and conflict FK behavior;
- §4.7 or the applicable event/projection schema and invariants;
- §6.3 migration v5 event/projection backfill;
- §6.4 legacy migration v1/v2 transaction behavior;
- §8 compatibility and downgrade policy;
- §9.2 migration acceptance tests and §9.5 recovery/failure tests.

The revision must explicitly state which existing v1/v2/v5 migration semantics are retained, replaced, or deferred, and how immutable migration checksums are handled. Do not edit the original migration design or implementation files until the technical owner has approved a revision strategy.

## 7. Acceptance criteria to be added after approval (not executed)

At minimum:
1. Fresh database with no legacy tables reaches `NO_LEGACY_SOURCE` and verified-empty completion.
2. Legacy tables with rows but no approved mapping reach `LEGACY_IMPORT_DEFERRED`, not empty-import success.
3. Legacy source snapshots are preserved and protected against UPDATE/DELETE.
4. No active task, TaskRevision, target conflict, task.received event or task-state projection is created for deferred rows.
5. All active task/revision FKs remain valid; no constraint weakening is needed.
6. Host restart and backup/restore preserve deferred state and source inventory.
7. Active exact-read APIs never return legacy snapshots as TaskRevision records.
8. Business-write gate follows the approved maintenance policy and fails closed on inconsistent state.
9. Later approved import is all-or-nothing, deterministic and idempotent across retry.
10. Failure injection leaves either the prior deferred state or a fully reconciled active graph; no partial graph is exposed.
11. Legacy results remain unverified and outside normative result/event/projection tables.
12. quick_check, foreign_key_check, schema-ledger checks and business consistency checks pass in every permitted state.

These are acceptance-test requirements only. No tests were run and no implementation is authorized.

## 8. Owner response template

The technical owners should reply separately or jointly with exact attribution:

```text
Decision ID: F08-01
Disposition: APPROVE | REJECT | NEEDS REVISION
Approved path: Path A | Path B | Path C/C1 | Other
Exact normative rule:
Source document and section:
Rationale:
Schema / migration / Host impact:
Compatibility and recovery impact:
Evidence reference:
Approver identity and authority:
Date:
```

Repeat for F08-01 through F08-10. A project-owner recommendation, repository account, PR authorship or prior administrative action is not a substitute for the designated technical owner's own approval. Do not record a response as approved until its source and author/authority are verified.

## 9. Gate status

| Gate | Status |
|---|---|
| C05-F07 impact analysis | COMPLETE (author-side) |
| C05-F08 decision package | COMPLETE (author-side) |
| Project-owner recommendation | Path C/C1 recommended; not technical approval |
| M2.9.2 technical-owner decision | OPEN |
| TR-DIGEST technical-owner decision | OPEN |
| M2.9.2 amendment | NOT MADE |
| Independent reviewer appointment | NOT APPOINTED |
| Independent review | NOT PERFORMED |
| Migration tests/evidence | NOT EXECUTED |
| Schema / migration / implementation authorization | NOT GRANTED |

## 10. Non-authorization

This package is a decision request and recommendation only. It does not amend M2.9.2, approve a technical clause on behalf of `bjw`, appoint/contact a reviewer, modify code/schema/DDL/migration/API/Ports/Repository/UoW/storage/runtime, run tests or migrations, access or modify a database, create golden vectors, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 11. Addendum — F20 lineage and compatibility-bootstrap reconciliation

Date: 2026-12-16

### 11.1 Reconciliation with F20

F08 Path C1 and F20 Migration Lineage are complementary, not competing alternatives:
- F08 Path C1 determines that legacy source rows lacking provable TaskRevision provenance remain preserved as non-authoritative snapshots and are not promoted into the active task/revision/conflict/event/projection graph.
- F20 defines the migration lineage and verified physical baseline under which a database is admitted.
- Source disposition, migration progress and Host admission remain independent dimensions. A lineage-valid database with `LEGACY_IMPORT_DEFERRED` is still maintenance-deferred and must not expose TaskRevision exact reads, business writes, ordinary business UoWs or active business services.

The F20 addendum further establishes that a second lineage ledger cannot, by itself, prevent an older/unaware runner from executing the original pending v2 migration. Proven exclusion of older runners is a hard bootstrap precondition. If it cannot be demonstrated, the database remains BLOCKED.

### 11.2 Consolidated F08 disposition

| Area | Project-level recommendation | Current gate |
|---|---|---|
| Legacy source handling | Path C1 snapshot-only deferral; no synthetic active TaskRevision graph | Technical-owner approval OPEN |
| Deferred-state behavior | Durable state; safest default blocks all business writes and ordinary business UoWs | Technical-owner approval OPEN |
| Legacy compatibility reads | Optional isolated read-only, explicitly non-authoritative surface; never substitute for exact TaskRevision read | Technical-owner approval OPEN |
| Later import | Separate forward operation/migration after proven Path A mapping or approved Path B import contract; all-or-nothing | OPEN |
| Original migration artifacts | Preserve exact v1–v6 bytes/checksums; no rewrite or fabricated ledger rows | Required invariant; owner approval OPEN |
| New lineage/bootstrap | Separate immutable manifest and lineage-scoped ledger with exact baseline predicates | F20 design proposal; owner approval OPEN |
| Older-runner fence | Must prove exclusion of older/unaware runners before bootstrap; ledger marker alone is insufficient | OPEN / CRITICAL |
| Backup, restart and crash recovery | Preserve source snapshots, both lineage histories, dispositions and recovery evidence; ambiguous state blocks admission | OPEN |
| Technical-owner F08-01 through F08-10 | Require explicit attributed dispositions | NOT RECEIVED |
| M2.9.2 normative amendment | Only after all preceding decisions are reconciled and approved | NOT AUTHORIZED |

### 11.3 F08 exit determination

The author-side decision package and its cross-document reconciliation are complete for the currently available design evidence. F08 is **NOT technically closed and NOT implementation-ready** because the designated technical-owner dispositions, lineage/bootstrap physical contract, older-runner deployment fence, baseline fingerprints, recovery protocol and external artifact/deployment evidence remain unavailable.

No M2.9.2 normative text, DDL, migration artifact, migration runner, runtime code or test was modified or executed. No technical-owner approval or independent review is inferred. `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 12. Superseding project decision — F08 closed at design level (2026-12-16)

The former owner-approval, independent-review and separate implementation-authorization gates in this historical package are superseded by the project's single-developer workflow. The project-level Path C1 decision is now adopted. Normative controlling document: `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`.

**F08 DESIGN DECISIONS CLOSED:** Path C1 snapshot-only deferral; preserve all active TaskRevision invariants; no active task/revision/conflict/event/projection graph for deferred rows; all business writes and ordinary business UoWs blocked while deferred; later import only as a separate all-or-nothing forward contract; unknown populations remain blocked.

The old v1–v6 artifacts are preserved as original lineage. A separate C1 lineage is selected. WP11's per-user immutable release directories and single HKCU Native Messaging Registry pointer define the supported old-runner fence contract, with Firefox/Host quiescence, exact process-path verification, atomic Registry switch, and DB-compatible rollback only.

This closes the design decisions, **not** runtime implementation or external deployment facts. F12's repository-surface evidence does not prove non-publication. Unknown external histories and unclassified databases remain P7/BLOCKED. Installer fence, manifest, baseline fingerprints, bootstrap/recovery, adapter and migration tests remain unimplemented evidence. No M2.9.2 DDL/migration or runtime change is claimed.
