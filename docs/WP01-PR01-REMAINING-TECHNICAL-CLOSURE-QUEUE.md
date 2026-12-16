# WP01 PR01 — Remaining Technical Closure Queue

- Status: **DESIGN CLOSURE IN PROGRESS — NO IMPLEMENTATION AUTHORIZATION**
- Date: 2026-12-13
- PR: #102
- Decision baseline: project-owner adoption record at commit `165ab063252f96bfa1b74eeb6c349c4225a8b236`
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose

This queue tracks remaining technical design closure and later evidence obligations. The project uses a single project-owner decision model; separate role approvals, reviewer appointments, and formal sign-off are not prerequisites. Missing external facts and implementation evidence are not invented.

## 2. Ordered closure queue

### C-01 — TR-DIGEST byte-exact normative contract

**Design status: CLOSED — project design baseline recorded** (`WP01-PR01-TR-DIGEST-BYTE-EXACT-CANDIDATE-V1.md`). The exact four-member JCS envelope, UTF-8 byte construction, SHA-256 rule, digest profile, and three-part `schema_version` selector are specified. Golden vectors and cross-runtime proof remain later implementation-validation work.

**Design basis:** project-owner selected TR-DIGEST contract.

The normative design details are recorded in the linked contract; no separate role-authored approval is required.

1. Digest profile identifier and version, including its grammar and compatibility rules.
2. Exact Task Protocol schema-version value and exact canonicalization-profile value carried by the contract.
3. Complete envelope field set, types, nullability, and field order.
4. Exact serialization algorithm and its version.
5. Exact character encoding and treatment of invalid/unrepresentable input.
6. Exact framing of every field, including length width, byte order, and whether lengths count bytes or characters.
7. Exact domain-separation bytes, if any; otherwise an explicit statement that none are used.
8. Exact hash algorithm and the complete byte sequence supplied to it.
9. Exact digest output encoding, casing, and persisted representation.
10. Compatibility and rejection behavior for unknown schema/profile/digest versions.
11. Historical PR01-D payload-digest verification rule, kept distinct from the new TaskRevision digest.
12. At least one fully worked illustrative byte trace, to be converted into normative golden vectors only after approval.

**Non-negotiable consistency rules already adopted:** the TaskRevision digest binds both Task Protocol schema version and canonicalization profile/version; `rfc8785/1` remains the existing PR01-D profile identifier; `canonical-json/1` is not presumed to be its alias; Audit Event hash framing is not authority for this domain.

**Exit criterion:** met for design. DIG-04/05/06 are closed at the design level; byte vectors and implementation agreement remain pending separate implementation work.

### C-02 — TR-READ exact revision Protocol and outcome contract

**Design status: CLOSED — project design baseline recorded** (`WP01-PR01-TR-READ-EXACT-REVISION-PORT-CANDIDATE-V1.md`). The `TaskRevisionReadRepository.get_revision(task_id, request_revision)` signature, immutable seven-field return view, exact-key semantics, RO-UoW enlistment, valid-absence rule, and fail-closed error categories are specified.

**Design basis:** project-owner selected TR-READ contract, consistent with M2.9.3 §7.1 and AUTH-31.2.7.

The concrete interface and outcomes are recorded in the linked contract.

1. Exact Protocol name and method signature.
2. Exact request identity `(task_id, request_revision)`.
3. Immutable return type and required fields, including canonical payload, `task_digest`, and persisted `schema_version`.
4. Binding-fact relationship and resolution rules.
5. Explicit enlistment in the active RO-UoW snapshot/connection.
6. Exact outcome mapping for absent revision, identity contradiction, unsupported version, incomplete read, and invalidated/unavailable snapshot, using the repository's authoritative taxonomy.
7. Explicit prohibition on current-revision, projection, or newer-revision substitution.

**Exit criterion:** met for the interface design. Remaining technical work is limited to checking the exact stable error-code mapping against the existing catalogue and completing the binding read-set map where the predicate requires it.

### C-03 — M2.9.2 field-level schema alignment

**Design status: CLOSED — logical field alignment recorded** (`WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md`). Existing seven fields, composite key, digest/version mapping, content-idempotency semantics, exact-read row shape, and no-invention historical boundary are aligned.

**Design basis:** project-owner selected logical schema alignment. No DDL or migration change is implied.

The field-level reconciliation is recorded in the linked contract.

1. Confirm the exact persisted fields needed to reproduce and verify the approved TaskRevision digest.
2. Confirm `schema_version` grammar and its relationship to the canonicalization profile/version.
3. Confirm immutable composite identity `(task_id, request_revision)`.
4. Confirm legacy payload/result/conflict preservation and no silent digest reinterpretation.
5. Confirm migration backup, ledger, reconciliation, and fail-closed requirements.

**Exit criterion:** met for logical design. Physical DDL, migration behavior, and adapter evidence remain separate implementation work.

### C05-F06 — Historical task data and legacy digest migration

**Project-owner disposition:** preserve legacy facts and block any TaskRevision import that cannot populate authoritative digest/version fields. Do not relabel legacy `payload_sha256` as `task_digest`, infer historical profile metadata, re-canonicalize payloads, insert placeholders, skip rows, or promote unverified results.

Decision record: `docs/WP01-PR01-C05-F06-HISTORICAL-TASK-DATA-AND-LEGACY-DIGEST-MIGRATION-BOUNDARY-DECISION.md`.

The existing M2.9.2 v1/v2 plan creates revision 1 from each legacy task, but the legacy schema does not carry authoritative Task Protocol/canonicalization/digest profile metadata. C-03 forbids inferring these values. This is an unresolved contract conflict, not permission to invent a migration value. Safe default is Path C (defer TaskRevision import) until TR-DIGEST and M2.9.2 owners approve a proven legacy mapping, explicit legacy-import contract, or revised migration sequence. Any v2 failure remains whole-transaction rollback; legacy snapshots and verified backup remain preserved. No migration was run or authorized.


### C05-F05 — SQLite TEXT byte-round-trip evidence

**Project-owner disposition:** application-level byte-round-trip acceptance criteria adopted; actual TaskRevision adapter evidence remains OPEN / NOT AVAILABLE.

Decision record: `docs/WP01-PR01-C05-F05-SQLITE-TEXT-BYTE-ROUNDTRIP-EVIDENCE-DECISION.md`.

Required invariant: canonical UTF-8 bytes supplied to persistence must equal strict UTF-8 encoding of the exact text returned by the supported TaskRevision adapter. Require TEXT storage class; prohibit normalization, parse/reserialize, newline/BOM changes, trimming, pretty-printing, and lossy decoding. SQLite database encoding and raw BLOB casts are diagnostic only, not substitutes for the application-level UTF-8 comparison.

Current Host contains only the legacy TaskStore, not the TaskRevision adapter. No TaskRevision test has been run. Future authorized evidence must cover same-connection, close/reopen, read-only, and isolated backup/restore paths with reproducible vectors. M2.9.2 owner must state database-encoding policy and adapter behavior; TR-DIGEST must confirm the canonical byte source. No implementation/test authorization.


### C05-F04 — Read outcome and error taxonomy mapping

**Project-owner disposition:** semantic mapping adopted; remaining task is a technical crosswalk to existing Domain/Application error identifiers, without creating new transport codes.

Decision record: `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`.

Preserve valid absence, operation-level MISSING/INCOMPLETE/UNAVAILABLE/UNVERIFIABLE/INVALID_ASSOCIATION, and M2.9.6 FAIL versus UNVERIFIABLE. A persisted contradiction is FAIL only when positively established; inability to obtain or interpret required proof remains UNVERIFIABLE/UNAVAILABLE/INCOMPLETE. Do not reuse event-scoped ReasonCodes for infrastructure read failures or invent new identifiers.

**Remaining work:** map each semantic outcome to an existing Domain/Application error identifier; check M2.9.6 ledger and predicate mapping; define retry eligibility separately. If no suitable identifier exists, document the gap rather than inventing one.


### C05-F03 — TaskRevision binding read-set boundary

**Project-owner disposition:** NO-INVENTION BOUNDARY ADOPTED; exact predicate-to-authoritative-reader map remains a technical design task.

Decision record: `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md`.

Do not invent a generic BindingRepository, binding field/table/digest, or inferred relationship. Read the exact immutable TaskRevision by `(task_id, request_revision)`. Additional binding facts are required only when explicitly named by the approved predicate and an authoritative owning contract; each must be resolved through its owner-defined reader in the same RO-UoW snapshot. An undefined required relationship blocks the read as incomplete/unverifiable.

**Remaining work:** complete the predicate-to-reference/read-capability/association-check map using only existing authoritative contracts. C-02 interface design is closed; unresolved binding facts remain explicitly incomplete until their source contracts are available.

### C05-F02 — Digest uniqueness and revision semantics

**Project-owner disposition:** PROJECT DESIGN BASELINE ADOPTED.

Decision record: `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md`.

Retain `UNIQUE(task_id, task_digest)`. Identical canonical payload under the same complete ContractVersion resolves to the existing immutable revision as an idempotent duplicate; it does not allocate a new revision or mutate the existing row. Changed payload or changed approved ContractVersion may create a distinct revision. A matching digest with different payload/version facts is an integrity contradiction and fails closed.

**Remaining work:** preserve these semantics in implementation and test idempotency/integrity behavior when implementation is separately authorized.

### C05-F01 — Persisted digest-profile selector

**Project-owner disposition:** PROJECT DESIGN BASELINE ADOPTED.

Decision record: `docs/WP01-PR01-C05-F01-PERSISTED-DIGEST-PROFILE-MAPPING-DECISION.md`.

Recommended mapping uses the existing `schema_version` field as a three-component ContractVersion:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

The exact tuple binds Task Protocol schema, canonicalization profile, and TaskRevision digest profile. It requires a strict one-to-one registry, exact agreement with the three digest-envelope identifiers, and fail-closed behavior for unknown or legacy-unmapped values. No extra column is proposed.

**Remaining work:** verify the existing ContractVersion validator and registry can accept this exact opaque key. If not, resolve the compatibility issue at design level before implementation.

### C-05 — Author-side cross-document consistency audit

**Status:** COMPLETE WITH OPEN FINDINGS. This is a preparation-author audit only, not an independent review or technical-owner approval.

Audit record: `docs/WP01-PR01-C05-AUTHOR-SIDE-CROSS-DOCUMENT-CONSISTENCY-AUDIT.md`.

The audit identified:
1. C05-F01 and F02: project-owner design baseline adopted; implementation must preserve the exact version selector and idempotency semantics.
2. C05-F03: no-invention boundary adopted; exact predicate-to-binding reader map remains a technical dependency.
3. Error taxonomy crosswalk to existing identifiers remains to be completed.
4. SQLite TEXT byte-round-trip and RO-UoW snapshot behavior remain future adapter evidence obligations.
5. Path C/C1 source-disposition, Host admission, and later-import design is consolidated in F14.

**Exit criterion:** author-side consistency findings are dispositioned in the technical baseline; C-05 is not an approval or independent-review gate.

### C-04 — Independent review appointment and review

**Disposition: REMOVED AS A PROJECT GATE.** This item is retained only as historical process context. A separate reviewer appointment, independence evidence, or formal review report is not required to complete this single-owner technical design. Technical self-checks and cross-document consistency checks remain useful engineering work.

## 3. Execution order and dependencies

1. C-01, C-02 and logical C-03 design closure are recorded.
2. Complete remaining cross-document technical checks: ContractVersion validator compatibility, binding read-set mapping, and error-catalogue mapping.
3. Resolve the historical TaskRevision import representation (Path C) without fabricating provenance.
4. Complete remaining architecture design for RO-UoW snapshot lifecycle and adapter binding, using AUTH-31.2.7 as the controlling contract.
5. Once the technical design baseline is complete, report design completion separately from implementation readiness.
6. Runtime code, DDL, migrations, and adapter tests remain outside this design task unless separately authorized.

Independent review is optional engineering assurance, not a blocking project workflow.

## 4. Current technical design snapshot

| Gate | Status |
|---|---|
| Project-owner adoption of recommended CAN positions | RECORDED |
| Project-owner adoption of SCH positions | RECORDED; logical field alignment complete |
| Project-owner adoption of READ positions | RECORDED; exact-read interface design complete |
| Project-owner adoption of TR-DIGEST principles | RECORDED |
| DIG-04 / DIG-05 / DIG-06 byte-exact design contract | CLOSED — DESIGN BASELINE RECORDED |
| C-02 exact-read Protocol/outcome design | CLOSED — DESIGN BASELINE RECORDED |
| C-03 logical schema alignment | CLOSED — DESIGN BASELINE RECORDED |
| Path C/C1 deferred-import and Host admission design | RECORDED — F14 |
| Migration artifact/deployed database compatibility | REPOSITORY INVENTORY RECORDED; DEPLOYED POPULATION UNKNOWN |
| F14 source-inventory manifest physical format | OPEN TECHNICAL DETAIL |
| Error-catalogue crosswalk and SQLite adapter proof | OPEN TECHNICAL DEPENDENCIES |
| Independent reviewer appointment | NOT A PROJECT GATE |
| Independent review | OPTIONAL ENGINEERING ASSURANCE; NOT A PROJECT GATE |
| TaskRevision implementation authorization | NOT AUTHORIZED |

## 5. Explicit non-authorization

This queue is a technical design tracking record. It records the adopted digest formula and interface decisions but does not create implementation golden vectors, modify runtime source, physical schemas, migrations, APIs, Ports, Repositories, UoW adapters or storage, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


### C05-F07 — M2.9.2 historical migration Path C impact analysis

**Status:** TECHNICAL IMPACT ANALYSIS COMPLETE; DEFERRED-IMPORT DESIGN DECISION OPEN.

Decision/analysis record: `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`.

The analysis confirms that simply omitting TaskRevision rows while inserting active `tasks` anchors violates the existing deferred composite FK; target conflict rows and v5 task.received events/projections also depend on an active task/revision graph. A fresh verified empty import is not equivalent to a legacy-source-present deferred import. A snapshot-only Path C needs explicit durable deferred-state semantics and a Host startup/write gate.

**Remaining work:** complete the deferred-import state model, active task/conflict/event/projection behavior, Host operation policy, later import versioning/idempotency, and revised acceptance criteria. Do not infer source provenance or create partial active task graphs.


### C05-F08 — Path C technical decision closure package

**Status:** PROJECT-OWNER TECHNICAL DESIGN DECISION RECORDED — PATH C / C1 ADOPTED.

Decision package: `docs/WP01-PR01-C05-F08-PATH-C-TECHNICAL-DECISION-CLOSURE-PACKAGE.md`.

**Adopted project technical direction:** Path C / C1 snapshot-only deferral. Keep active TaskRevision invariants; do not create active task/revision/conflict/event/projection records for deferred legacy rows; persist deferred-import state distinctly from a verified empty import; enforce a fail-closed maintenance/write gate; permit later import only through a separately approved mapping/contract and forward migration.

**Remaining work:** implement no changes yet. The durable disposition, admission, migration-compatibility and later-import design is consolidated in F14. Reconcile it with M2.9.2 before any implementation phase.


### C05-F09 — Path C / TaskRevision exact-read cross-contract audit

**Status:** CORE EXACT-READ / DEFERRED-STATE BOUNDARY ADOPTED; TAXONOMY CROSSWALK REMAINS.

Audit: `docs/WP01-PR01-C05-F09-PATH-C-TASKREVISION-EXACT-READ-CROSS-CONTRACT-AUDIT.md`.

**Finding:** Under the recommended but unapproved C1 path, legacy snapshot rows must never be used as a TaskRevision exact-read fallback or fabricated as TaskRevisionReadRecord. During legacy-present/deferred state, normal TaskRevision-dependent operations should be blocked. A forced exact-read miss in that state is not valid `MISSING`; it is unavailable/incomplete/unverifiable under the eventual taxonomy. Valid exact-revision absence remains possible only in a normal fully migrated state after a complete authoritative lookup in a valid stable snapshot.

**Remaining work:** map the adopted blocked/maintenance outcomes to existing error identifiers; preserve the rule that deferred legacy rows never satisfy exact reads and never become valid MISSING results.


### C05-F10 — Host maintenance, migration and RO-UoW lifecycle audit

**Status:** HOST ADMISSION DESIGN RECORDED IN F14; ADAPTER / DEPLOYMENT EVIDENCE REMAINS.

Audit: `docs/WP01-PR01-C05-F10-HOST-MAINTENANCE-ROUOW-LIFECYCLE-AND-STATE-TRANSITION-AUDIT.md`.

**Finding:** Startup admission and RO-UoW lifecycle are specified separately, without a complete proof that services cannot become usable before durable migration state and legacy inventory are reconciled. A separate-connection check-then-act can race with state transition. Recommended boundary: no service/UoW admission before full preflight; migration/import/restore only while Host is quiesced and all UoWs are drained/closed; restart/restore repeats full validation; fail closed on mismatch. Deferred C1 rejects TaskRevision-dependent verification; safest default blocks all business writes.

**Remaining work:** reconcile F14 with M2.9.3 and AUTH-31.2.7; identify the concrete SQLite snapshot mechanism and conformance evidence; establish the supported process topology and cross-process exclusivity before implementation.


### C05-F11 — Migration-state persistence and transition semantics audit

**Status:** DURABLE SOURCE-DISPOSITION AND TRANSITION DESIGN RECORDED IN F14; MIGRATION-ARTIFACT COMPATIBILITY REMAINS.

Audit: `docs/WP01-PR01-C05-F11-MIGRATION-STATE-PERSISTENCE-AND-TRANSITION-SEMANTICS-AUDIT.md`.

**Finding:** Schema migration progress and legacy source import disposition are distinct. `schema_migrations` remains authoritative for schema migrations; `user_version` remains a mirror. Neither alone records no-source/deferred/completed import disposition. M2.9.2's current v1/v2/v5 semantics (snapshot rename, task/conflict import, task.received events/projections) conflict with C1 unless an approved migration-plan revision explicitly resolves them. A v2 ledger row cannot assert both completed import and deferred import.

**Remaining work:** use the repository artifact inventory (F12) and deployed-database inventory to classify each supported database; reconcile v1/v2/v5 behavior with F14 without mutating applied migrations.


### C05-F12 — Migration artifact release and historical database compatibility inventory

**Status:** REPOSITORY-SIDE INVENTORY COMPLETE; DEPLOYED DATABASE POPULATION UNKNOWN.

Audit: `docs/WP01-PR01-C05-F12-MIGRATION-ARTIFACT-RELEASE-AND-HISTORICAL-DATABASE-COMPATIBILITY-INVENTORY.md`.

Observed: no visible GitHub Releases; Actions artifact listing has zero current artifacts; inspected branch contains M2.9.2/M2.10.7 migration design documents but no WP02 Migration Runner, registry/manifest, v1–v6 implementation or SQLite migration tests. This is limited to inspected repository surfaces and does not prove no external package or database migration exists.

Required: Host/package distribution history, exact immutable migration artifact identities/checksums, and read-only per-database inventory. Each database must be classified P0–P7 or remain UNKNOWN. P0 cannot be inferred from absent tables/ledger. Historical TaskStore payload digests must not be relabeled as TaskRevision envelope digests.

**Planning disposition:** F11 Option 3 / unknown population is the conservative default because deployed database evidence is unavailable. Option 1 is not established. No database was accessed; no migration, test, build or release operation was performed.


### C05-F14 — Superseded working filename

The initial working draft was renamed to the canonical C05-F18 design document. No separate F14 artifact is maintained.


### C05-F13 — Database population / Host admission / capability matrix audit

**Status:** MATRIX DESIGN COMPLETE; DEPLOYED DATABASE EVIDENCE REMAINS UNKNOWN.

Audit: `docs/WP01-PR01-C05-F13-DATABASE-POPULATION-HOST-ADMISSION-CAPABILITY-MATRIX-AUDIT.md`.

The matrix maps P0–P7 to Host admission, diagnostics, optional historical read-only view, TaskRevision exact read, predicate RO-UoW, business writes, migration/import and recovery. Every process restart begins in non-serving `STARTING`; no Application Service/Repository/RO-UoW/business write is exposed before full schema/ledger/source/provenance/integrity classification and postchecks.

Recommended default: P1/P2 deferred populations deny TaskRevision exact reads, predicate verification, business writes and fresh task intake; P3/P4 require authoritative digest/profile/version and graph/event/projection provenance; P5 requires explicit HostVersion/schema compatibility; P6/P7 fail closed. No legacy fallback may satisfy exact reads.

No database was accessed and no tests/migrations/runtime operations were performed. This is a technical evidence limitation, not an approval gate.


### C05-F14 — Historical TaskRevision digest/event/projection trust audit

**Status:** TRUST AUDIT COMPLETE; HISTORICAL TRUST NOT ESTABLISHED.

Audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

F14 distinguishes four domains: legacy Host `payload_sha256`, PR01-D JCS payload digest, candidate version-bound TaskRevision `task_digest`, and M2.9.6 Audit Event `event_hash`. They are not interchangeable. The v5 migration-origin `task.received` event records migration time/request provenance, not original receipt time or original request identity. P4 requires complete same-snapshot event-prefix, transaction-group, hash-profile and head validation. Projections are derived, not authoritative; AUTH-31.2.8 excludes all five projections from the current Launch Event uniqueness read set.

P3/P4 exact reads, predicate verification and business writes remain blocked pending historical mapping, row-level evidence, and event/adapter evidence. These are evidence requirements, not approval or reviewer gates. No database was accessed and no digest recomputation/migration/test was performed.


### C05-F15 — C1 deferred-import M2.9.2 migration delta candidate

**Status:** DESIGN DELTA RECORDED; F18 DEFINES THE PROJECT-OWNER PATH C1 BASELINE.

Candidate: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

F15 establishes that C1 cannot merely skip v2 TaskRevision inserts while continuing to create active Task anchors, conflicts, v5 task.received events or projections. The candidate preserves legacy snapshots and defers the entire active graph; separates schema migration ledger from source disposition; requires positive distinction between fresh no-source and legacy-present deferred; and keeps Host non-serving for TaskRevision reads, predicate RO-UoW and business writes under the safest default.

No physical DDL/migration ID/SQL is selected. The logical source-disposition and Host admission design is specified in F18; physical schema reconciliation remains open. No implementation/migration/test was performed.


### C05-F16 — Technical approval and independent-review evidence intake

**Status:** HISTORICAL WORKFLOW RECORD; NOT A PROJECT COMPLETION GATE.

Package: `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`.

F16 consolidates exact clause decision IDs, role-holder response requirements, reviewer appointment/acceptance/conflict requirements and exact-revision review report requirements. It preserves the existing project-owner accepted role-evidence rule and authorship limitation. It does not claim a fresh direct response from `bjw`.

**Disposition:** retained only as historical evidence of the earlier multi-role workflow. Its approval, authority and reviewer requirements are not prerequisites under the current single-project-owner model. Technical gaps are tracked directly in the current design queue; no fictional approvals are asserted.


## 3. Historical approval / independent-review workflow records (non-gating)

The historical workflow status register is retained at
`docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`. It is not a current project gate.

F17 records the state of the former multi-role workflow at the time of its check. Its missing role approvals and reviewer appointment are historical facts only. They do not block the single-owner technical design. Missing source contracts, deployment facts, and adapter evidence remain genuine technical dependencies and must be handled without invention.

**Current disposition:** the F17 approval/review sequence is retired as a project gate. TaskRevision implementation remains a separate phase and is not authorized by this design work. Continue by resolving the technical dependencies listed under F18 and the design queue.



### C05-F18 — Path C1 deferred-import state and Host admission design

**Status:** PROJECT-OWNER TECHNICAL DESIGN BASELINE RECORDED.

Design: `docs/WP01-PR01-C05-F18-PATH-C1-DEFERRED-IMPORT-STATE-AND-HOST-ADMISSION-DESIGN.md`.

**Decision:** adopt Path C/C1 snapshot-only deferral. Keep deferred legacy rows outside active tasks/revisions/conflicts/events/projections; persist source disposition separately from the schema migration ledger; distinguish `NO_LEGACY_SOURCE`, `LEGACY_IMPORT_DEFERRED`, and `LEGACY_IMPORT_COMPLETED`; derive Host admission only after full startup preflight; block all business writes and TaskRevision-dependent reads while deferred; require a separate all-or-nothing forward import contract.

**Remaining technical work:** reconcile the logical state model with M2.9.2 physical schema and migration sequence; define the versioned byte-exact source-inventory manifest; map blocked/maintenance outcomes to existing error identifiers; establish actual deployed database population and supported Host process topology. No code, DDL, migration or database operation was performed.


### C05-F19 — Path C1 physical state schema and migration-chain compatibility

**Status:** PHYSICAL RELATION DESIGN PROPOSED; MIGRATION-CHAIN STRATEGY OPEN / BLOCKING.

Design: `docs/WP01-PR01-C05-F19-PATH-C1-PHYSICAL-STATE-SCHEMA-AND-MIGRATION-CHAIN-COMPATIBILITY.md`.

F19 specifies the logical SQLite relations for immutable source inventories, one current disposition per installation, and append-only disposition transitions. It defines constraints, transaction ordering, immutability, backup binding, and the installation identity FK issue.

**Critical finding:** the current contiguous migration chain requires v2, whose defined semantics import legacy tasks into the active graph. Path C1 requires those rows to remain deferred and inactive. A new v7 cannot bridge a missing v2. The design therefore separates a conditional pre-publication v2 revision (only if global non-publication is proven) from an immutable-artifact compatibility lineage (which still needs explicit design). F12 does not prove global non-publication or deployed database state.

**Next technical work:** define the migration lineage/compatibility bootstrap and its ledger rules, then reconcile v1–v6 behavior. Do not assign a migration number or modify M2.9.2 until that conflict is resolved. No code, DDL, migration, database access or tests were performed.

### C05-F17 — Live technical approval / independent-review status register (refreshed)

**Status:** HISTORICAL WORKFLOW SNAPSHOT; NON-GATING.

Register: `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`.

The live recheck captured PR #102's review metadata and comments at that time. Those facts are retained for traceability only and do not create a requirement to solicit approvals or reviewers.

**Current project status:** technical design is being closed by the project owner. Remaining dependencies are concrete design facts and evidence, not role appointments or independent-review signatures. Implementation remains a separate authorization boundary.

**Historical next action:** superseded. Follow the current technical closure queue and F18 design dependencies instead. No external contact, code, migration, test, PR merge or Draft-state transition was performed.


### C05-F20 — Migration lineage and compatibility-bootstrap contract

**Status:** LINEAGE DESIGN PROPOSAL RECORDED; MIGRATION STRATEGY NOT IMPLEMENTATION-READY.

Design: `docs/WP01-PR01-C05-F20-MIGRATION-LINEAGE-AND-COMPATIBILITY-BOOTSTRAP-CONTRACT.md`.

**Recommended direction:** preserve original v1–v6 migration artifacts and checksums as their existing lineage; define a separate immutable lineage manifest, per-database lineage state, per-artifact application ledger, and independently versioned compatibility bootstrap. Do not skip or fabricate v2. A v1-only database may enter a C1 lineage only after exact v1 baseline verification and a bootstrap contract that prevents older/unaware runners from executing pending v2.

**Population rules:** pristine/no-source may enter a fresh lineage after positive empty-state proof; legacy-present/no-target-migration may be bootstrapped to deferred after inventory; v1-only remains blocked until bootstrap and runner fencing exist; v2/v5/v6-applied databases retain their original lineage and cannot be silently reclassified as deferred; unknown, mixed, partial or contradictory states fail closed.

**Path recommendation:** Path A (revise v2/v5) is not selected because global non-publication is not proven. Path B (immutable artifacts plus a new lineage) is the recommended design direction but is not implementation-ready. The second ledger alone is insufficient: old-runner compatibility fencing, ledger precedence, baseline fingerprints, bootstrap recovery, and database ownership remain open.

**Next technical work:** define the exact runner compatibility handshake/fencing and bootstrap recovery contract; then reconcile the complete lineage design with M2.9.2 and the actual migration runner contract. External artifact-distribution history and deployed database populations remain unknown. No code, DDL, migration, database access, backup, restore or tests were performed.


## 6. Project-owner technical-design consolidation (2026-12-15)

The following candidate documents now exist on this branch and record the project's adopted technical design baseline. The original C-01/C-02/C-03 checklist above is historical; the current status is:

| Work item | Candidate baseline | Current technical status |
|---|---|---|
| C-01 / TR-DIGEST | `WP01-PR01-TR-DIGEST-BYTE-EXACT-CANDIDATE-V1.md` | **PROJECT-OWNER DESIGN BASELINE ADOPTED.** Four-member JCS envelope; exact UTF-8 bytes; no extra framing; SHA-256; exact three-part ContractVersion selector. |
| C-02 / TR-READ | `WP01-PR01-TR-READ-EXACT-REVISION-PORT-CANDIDATE-V1.md` | **PROJECT-OWNER DESIGN BASELINE ADOPTED.** Exact `(task_id, request_revision)` lookup; immutable seven-field record; `None` only for valid absence; one RO-UoW connection/snapshot. |
| C-03 / M2.9.2 alignment | `WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md` | **PROJECT-OWNER DESIGN BASELINE ADOPTED.** Retain seven fields, composite key, uniqueness and immutability; three-part `schema_version`; digest/payload verification at application boundary. |

### 6.1 Single-owner project workflow

The project owner's standing direction is that this is a single-owner project and the work should converge on complete technical design without unnecessary multi-person approval ceremony. For design completion:
- project-owner adoption is the governing design decision;
- do not leave C-01/C-02/C-03 marked OPEN merely because a second role signature or independent reviewer has not been collected;
- do not fabricate a personal approval by another person; record the project-owner decision as such;
- independent review may be retained as a quality/security recommendation for later release readiness, but it is not a prerequisite for completing the technical design documents;
- implementation remains a separate stage and must still obey the WP00→WP01→WP02→WP03 dependency order and the explicit safety boundary.

### 6.2 Remaining technical design closure (not governance intake)

The remaining design work is narrowed to:
1. **ContractVersion integration:** reconcile the exact three-part selector grammar with M2.10.6 and the existing shared value-object/type catalogue. The current Host implementation does not yet contain a ContractVersion value object/validator; do not claim runtime compatibility until implemented and tested.
2. **TR-READ outcome mapping:** map the candidate semantic outcomes to existing stable Host error identifiers. The current `domain/errors.py` exposes only generic `DomainError` and `CanonicalizationFailure(JCS_INPUT_INVALID)`; do not invent transport codes or collapse incomplete/unavailable into valid absence.
3. **C05-F04:** complete the exact distinction between valid absence, persisted contradiction, unsupported version, corrupt record, incomplete read, and invalidated snapshot using the authoritative Application/Host outcome taxonomy.
4. **C05-F05:** retain byte-round-trip as an implementation acceptance requirement; no adapter evidence exists until TaskRevision persistence is implemented.
5. **C05-F06/F07/F08/F09/F18/F19/F20:** complete the Path C1 deferred legacy-import physical state, migration lineage, Host admission/write gate, and exact-read behavior. Legacy rows must never be fabricated into active TaskRevision or used as an exact-read fallback.
6. **Cross-document integration:** update M2.9.2, M2.9.3, M2.10.6, the TaskRevision digest registry and WP02 migration boundary to the same adopted C-01/C-02/C-03 baseline.

### 6.3 Current gate status

- WP00 E1: **PASS / CLOSED**, per `docs/WP00-E1-FINAL-ENGINEERING-ACCEPTANCE.md`.
- WP01 E1: **NOT YET PASSED**; C-01/C-02/C-03 project-owner design baselines are adopted, but the technical closure items in §6.2 remain.
- WP02 E1: **PASS — fresh/empty profile only**, per the [WP02 E1 Fresh-Profile Exit Review](https://github.com/junctioner/local_agent/blob/design/clea-v1-b01-ddl/docs/design/clea-v1/B-02-WP02-E1-FRESH-PROFILE-EXIT-REVIEW.md) and exact SQLite 3.37.0 run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590).
- WP03 implementation: **BLOCKED until WP01 E1 passes**. Do not bypass the stage gate.

This addendum supersedes the earlier statement that C-01/C-02/C-03 have no candidate contract. It does not authorize runtime implementation, migrations, EventStore, TaskRevision persistence, Executor activation, or production credentials.

## 14. Governance reconciliation — authoritative review and approval gates

Date: 2026-12-16

### 14.1 Authority and supersession

This addendum resolves the earlier queue wording in §§1, 154–167 and summary table that described separate role approvals and independent review as non-prerequisites/optional.

The controlling project-owner governance records are:
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`, which expressly states that project-owner adoption is subject to independent review and records reviewer appointment/review as outstanding;
- `docs/WP01-PR01-GOVERNANCE-MODULE-OWNER-CLAUSE-APPROVAL-INDEPENDENT-REVIEW-DECISION.md`, which adopts module-owner appointment, clause-scoped approval and independent review, and requires a reviewer other than `bjw`, the author, or a person whose work is under review;
- `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`, which operationalizes clause-scoped approval, reviewer appointment/acceptance and exact-revision review before implementation authorization.

The queue is a tracking document and does not supersede those project-owner governance decisions. Where earlier queue wording conflicts, this addendum controls.

### 14.2 Corrected project workflow

1. Project-owner design adoption records a selected design baseline; it does not replace the accountable technical role's clause-scoped approval.
2. Each affected technical clause must receive attributable approval from its designated module owner/technical co-approver. Multi-domain changes require each applicable role disposition; one response must not be represented as multiple independent approvals.
3. Each affected contract decision must receive independent review by an eligible person other than `bjw`, the author, or any person whose work is reviewed. The reviewer must be explicitly appointed by the project owner, accept the appointment, and review exact frozen document revisions/commit.
4. Implementation authorization is a separate explicit project-owner decision after the required technical approvals and independent review close.
5. Documentation-only analysis, candidate drafting, source inspection and consistency reconciliation may continue while these implementation gates remain open, provided they do not alter normative runtime contracts, DDL, migrations, adapters, tests, credentials or Executor state.

### 14.3 Current gate status

| Gate | Corrected status |
|---|---|
| Project-owner design adoption | Recorded for selected project-level positions |
| Module-owner designation | `bjw` recorded for the four named roles; designation is not clause approval |
| Clause-scoped technical approvals | OPEN — no complete attributable clause decision set |
| Independent reviewer appointment and acceptance | NOT APPOINTED |
| Independent review against frozen revisions | NOT PERFORMED |
| Separate implementation authorization | NOT GRANTED |

### 14.4 Safety and limits

This addendum reconciles the queue with existing project-owner governance decisions; it does not create new technical requirements, appoint a reviewer, approve a technical clause, or grant implementation authority. No runtime code, DDL, migration, adapter, test, credential, or Executor state was changed.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 15. Superseding workflow — single-developer technical closure
Date: 2026-12-16

The project owner has directed a single-developer workflow and authorized the assistant to determine the recommended technical solutions. This section supersedes any earlier queue wording that makes role-holder approvals, independent review, or a separate implementation authorization prerequisites.

Execution rules:
1. Resolve each queue item by selecting a recommended engineering solution and recording its rationale, assumptions, alternatives, risks, downstream impact and acceptance criteria.
2. Do not wait for separate module-owner appointments, clause-scoped approvals, reviewer appointment or independent-review reports.
3. Keep unresolved product/business choices and unavailable external facts visible; do not invent evidence.
4. Maintain engineering assurance through automated tests, exact-version compatibility evidence, migration and rollback/recovery validation, data-integrity checks, and a final cross-document consistency audit.
5. When the technical design closure checklist is complete, proceed directly to modular implementation under this existing project-owner direction; no additional implementation authorization request is needed.

The prior F16/F17 IDs remain useful as traceability references only. Reclassify their outstanding entries as design decisions, evidence tasks, or genuine external blockers rather than approval requests.

This superseding workflow does not mean the design is already complete. C-02, C-03/F01, F02, F05, F08/F20 and other open technical items must still be resolved before implementation.

## 16. C-02 / C05-F04 — Application read-error taxonomy closure
Date: 2026-12-16

**Status: CLOSED — PROJECT DESIGN.**

The selected design is recorded in `docs/WP01-PR01-C05-F04-APPLICATION-READ-ERROR-CATALOGUE-AND-CONSUMER-SEMANTICS.md`. It defines seven stable Application identifiers for identity contradiction, unsupported persisted contract, corrupt payload, incomplete read, unavailable reader/connection, invalid snapshot and closed-UoW misuse.

The exact-key absence case is not an error: return `None` only after a complete successful read in a valid active snapshot. The Application layer maps typed internal failures through the existing ApplicationError envelope. Only incomplete, unavailable and invalid-snapshot categories carry a retryable hint; retry, if a consumer permits it, starts a new RO-UoW and repeats the complete read set.

The current Launch Evidence predicate remains unchanged and does not require TaskRevision/binding reads. Runtime exception mapping, safe-message tests, retryability tests and adapter evidence are implementation acceptance work, not unresolved design decisions.

This closes the C-02/C05-F04 design item. It does not close C-03/F01, F02, F05 or F08/F20.


## 17. C-03 / C05-F01 — ContractVersion registry and compatibility closure
Date: 2026-12-16

**Status: CLOSED — PROJECT DESIGN.** Normative decision: `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`.

The existing M2.9.2 seven-field TaskRevision row is retained. The exact v1 selector `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` is an opaque key resolved by an immutable Application-level registry. Its descriptor explicitly maps the three semantic identifiers. The shared ContractVersion Value Object performs lexical validation only. No separator parsing, alias, normalization, fallback, extra digest-profile column or historical rewrite is permitted. Two-part values and the illustrative `canonical-json/1` string remain unsupported.

C-03/F01 design is closed. Runtime implementation, registry integrity tests, golden vectors and adapter evidence are implementation acceptance work. This closure does not close F02, F05 or F08/F20.


## 18. C05-F02 — TaskRevision duplicate and atomic write closure
Date: 2026-12-16

**Status: CLOSED — PROJECT DESIGN.** Normative decision: `docs/WP01-PR01-C05-F02-TASKREVISION-DUPLICATE-AND-ATOMIC-REVISION-WRITE-CLOSURE.md`.

Retain the composite primary key, task-scoped digest uniqueness and append-only revision rows. Duplicate identity requires exact payload bytes and complete ContractVersion/descriptor agreement, not digest equality alone. Classify duplicates inside a `BEGIN IMMEDIATE` business UoW before writes; exact duplicate is a no-op with no revision/event/projection/TaskConflict mutation. New content or a different registered contract allocates the next revision atomically. A digest mismatch is an integrity failure; unrelated SQLite constraint errors are not duplicate success.

F02 design is closed. Concurrency, rollback, adapter and exact SQLite-version tests remain implementation acceptance evidence. F05 and F08/F20 remain open.


## 19. C05-F05 — UTF-8 database encoding and TEXT byte-roundtrip design closure
Date: 2026-12-16

**Status: POLICY/CONTRACT CLOSED — DESIGN; ADAPTER EVIDENCE OPEN.** Normative decision: `docs/WP01-PR01-C05-F05-UTF8-DATABASE-ENCODING-AND-TEXT-ROUNDTRIP-CLOSURE.md`.

New databases must be UTF-8, set before schema creation. Startup/migration/restore preflight blocks non-UTF-8 databases; no in-place conversion. Application-level strict UTF-8 byte equality remains mandatory; `CAST(... AS BLOB)` is diagnostic only. Close/reopen, read-only, rollback, backup/restore and exact SQLite 3.37.0 TaskRevision adapter tests remain unexecuted acceptance evidence. F08/F20 remain open.


## 20. C05-F08/F20 — Path C1 lineage and old-runner fence design closure
Date: 2026-12-16

**F08/F20 DESIGN DECISIONS: CLOSED. IMPLEMENTATION/DEPLOYMENT EVIDENCE: OPEN.** Normative decision: `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`.

Adopt Path C1 snapshot-only deferral and a separate C1 lineage. Original v1–v6 artifacts/checksums remain immutable. Manifest bytes use RFC 8785 JCS UTF-8 and SHA-256 domain separation. The per-lineage ledger controls active migration progress; `user_version` mirrors the active lineage ordinal but does not select the lineage. Unknown external release/deployment history and unclassified databases remain P7/BLOCKED.

WP11's immutable release directories and single HKCU Native Messaging Registry pointer define the supported old-runner fence contract: Firefox/Host quiescence, exact process-path verification, verified backup, atomic Registry switch and compatibility-gated rollback. This fence is not implemented or demonstrated. Concrete fingerprints, DDL, migration runner, installer, crash/recovery, backup/restore and exact-version tests remain open implementation acceptance work. F02/F05/F01/C-02 design closures are not reopened by this item.


## 21. Consolidated current design closure status — 2026-12-16

This section is the current status index and supersedes earlier queue rows that still show these design items as OPEN solely because historical owner signatures or independent-review records were absent.

| Item | Current design disposition | Remaining work |
|---|---|---|
| C-02 / F04 read error taxonomy | CLOSED — DESIGN | Runtime exception mapping, Application integration and tests |
| C-03 / F01 ContractVersion | CLOSED — DESIGN | Runtime value object/registry, golden vectors and compatibility tests |
| F02 duplicate/atomic revision write | CLOSED — DESIGN | SQLite transaction, concurrency, rollback and adapter tests |
| F05 UTF-8 database encoding / TEXT byte roundtrip | POLICY/CONTRACT CLOSED — DESIGN | Adapter, close/reopen, read-only, backup/restore and exact SQLite 3.37.0 tests |
| F08 Path C1 source disposition | CLOSED — DESIGN | Physical DDL, migration, Host admission and per-population evidence |
| F20 lineage/bootstrap/old-runner fence | CLOSED — DESIGN | Manifest/runner/installer implementation, process/Registry fence, concrete fingerprints, crash recovery and tests |
| F03 predicate-to-authoritative-reader map | OPEN — DESIGN | Complete exact predicate fact inventory, authoritative owner/reader, and same-RO-UoW snapshot mapping |
| F06 later historical import provenance | DEFERRED BY C1 | Requires a separate future Path A proof or versioned Path B contract; no legacy import is authorized |
| F12 external release/deployed database history | UNKNOWN FACT | Per-installation inventory; until then existing unknown populations remain P7/BLOCKED |
| F14 source inventory manifest | CLOSED — DESIGN CONTRACT | Concrete implementation vectors and exact runtime verification |

Governance disposition: the single-developer workflow and assistant-led technical decisions are authoritative. Clause-scoped external owner approvals, independent reviewer appointment and separate implementation authorization are not gates. Engineering evidence and explicit safety preconditions remain mandatory.

Design closure is not implementation completion. No DDL, migration, adapter, runtime, installer or tests are implied to exist or have passed.


## 22. C05-F03 — current Launch predicate read-set scope closure
Date: 2026-12-16

**Status: CLOSED — PROJECT DESIGN for the current admitted Launch predicate.** Normative decision: `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`.

AUTH-31.2.10 XCR-01/XCR-02 settle the conditional edges: TaskRevision, request_revision, current_revision, request_digest, revision-specific binding, Policy/Authorization binding and Projection cursor reads are excluded from Launch. Required readers are Evidence, Attempt, Task, authoritative event ledger, ledger head/hash metadata, transaction-group metadata/membership, and one same-snapshot RO-UoW. C-02's exact TaskRevision reader remains available for other use cases.

This supersedes §21's F03 OPEN status. LA-01, LV-01/LV-02, VS-01 and concrete adapter evidence remain blocked; F06 historical import remains deferred; F12 external deployment facts remain unknown/P7.
## 23. LA-01 — durable process-creation observation
Date: 2026-12-16

**Status: LOGICAL DESIGN CLOSED; PHYSICAL SCHEMA / IMPLEMENTATION / EVIDENCE OPEN.** Normative contract: `docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md`.

Selected design: capture the exact native process-creation API result at the adapter boundary; persist a dedicated append-only ProcessCreationObservation in its own committed transaction before the existing execution.start_failed business transaction; independently read it by exact execution_attempt_id; verify Task/Attempt/session association and result semantics inside the same Launch predicate RO-UoW snapshot. Existing Evidence metadata, event payload and ReasonCode contracts are not expanded. Existing M2.7.3 restrictions remain; permission-denied-only and ambiguous outcomes do not produce execution.start_failed.

F03 read-set documentation has been updated to include ProcessCreationObservation while retaining all prior exclusions. Remaining closure/evidence tasks: select C1-compatible physical representation and migration; define the exact supported Windows API failure eligibility matrix; implement adapter/repository/UoW/read-side; immutable adapter registry; golden vectors; positive/negative/boundary and crash/fault-injection tests; backup/restore and exact-runtime acceptance. No runtime implementation or tests are claimed. LA-01 and Launch verification remain BLOCKED pending implementation/evidence.
## 24. LA-01 Windows API mapping refinement
Date: 2026-12-16

The first Windows adapter baseline is CreateProcessW. The completed-call contract is nonzero=success, zero=failure, with immediate GetLastError capture on the same thread for FALSE. A TRUE return means process creation succeeded but does not prove application initialization. A crash before result capture remains INDETERMINATE. Source: Microsoft Learn CreateProcessW, https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw.

Still OPEN before implementation: exact mapping of permission/access/privilege-denial errors excluded by M2.7.3 and the supported error eligibility matrix. Preserve exact native error values; do not invent an allowlist or treat every nonzero error as eligible. Unknown classification means no execution.start_failed event.
## 25. LA-01 exact Windows error eligibility policy
Date: 2026-12-16

**Status: POLICY DESIGN CLOSED; IMPLEMENTATION / EVIDENCE OPEN.** Normative contract: M2.7.3 §5.2.5 and LA-01 §11.

For direct CreateProcessW FALSE plus immediate same-thread GetLastError capture, the exact v1 event allowlist is 2, 3, 193, 206 and 216. Explicit excluded permission/access/elevation/privilege/policy/signature/malware values are 5, 65, 740, 577, 786, 1259, 1260, 1275, 1277, 1278, 1314, 191, 192, 225 and 226. All other values are event-ineligible in v1. The native DWORD is authoritative; no localized message, HRESULT, exception class or guessed family mapping.

Remaining: C1-compatible physical schema/migration; concrete CreateProcessW adapter and immediate error capture; repository and RO-UoW integration; immutable adapter registry; golden vectors; tests for every allowlist/exclusion and unknown code; crash/fault injection at API-return, observation-persist and business-event boundaries; backup/restore and exact-runtime acceptance. No implementation or test run is claimed; execution_enabled=false.

## 26. LA-01 physical schema decision — closed; migration materialization remains open

LA-01 §12 now normatively selects the physical schema: `process_creation_observations` STRICT table; unique observation per attempt; task/attempt RESTRICT FKs; exact CreateProcessW typed return/error representation; JCS canonical envelope and domain-separated SHA-256; immutable triggers; independent observation write transaction; caller-owned same-snapshot read repository; and a durable sequence referenced by the LA-01 `audit_transactions` row to prove commit order without changing event payload/Evidence.

Remaining work is materialization and evidence, not another schema-choice loop: define the exact C1 migration artifact and checksum/fingerprint after C1 baseline artifacts/fixtures exist; implement the adapter/repositories and immutable adapter registry; generate canonical golden vectors; test all eligible/excluded/unknown DWORDs, duplicate attempts, digest corruption, FK/trigger behavior, commit uncertainty and crash boundaries; verify SQLite 3.37.0 runtime, backup/restore and old-runner fence. No DDL/runtime/test execution is claimed; execution_enabled=false.

## 27. LA-01 Repository/UoW and failure-consumption design — closed

LA-01 §14 now closes writer/reader contracts, transaction ownership, same-snapshot Launch read integration, internal error taxonomy, Application consumption, commit uncertainty and recovery non-replayability. Critical invariant: once CreateProcessW is invoked for an Attempt, no error path may invoke it again for that Attempt. The writer has no hidden retry/upsert; uncertain observation COMMIT prevents event emission. Recovery only classifies exact durable state and never synthesizes events or replays process creation.

Remaining work is implementation/evidence: concrete Protocol/SQLite adapter; C1 migration artifact and frozen checksum/fingerprint; immutable adapter registry; canonical golden vectors; exact-runtime acceptance; tests for all failures and transaction/crash boundaries; backup/restore and old-runner compatibility evidence. No implementation or test is claimed.


## 28. LA-01 Adapter Registry and canonical golden vectors — design closed

LA-01 §16–17 closes the immutable exact-tuple Adapter Registry, first CreateProcessW adapter identity/version, exact v1 canonical envelope, RFC 8785 JCS rules, domain-separated SHA-256 profile and two deterministic golden vectors. Unknown/partial tuples, malformed or noncanonical envelopes, type/range/time violations and digest mismatches fail closed. A persisted INDETERMINATE row requires a captured BOOL FALSE and return timestamp; unknown API return means no row.

**No further design choice is pending for this item.** Remaining work is implementation/evidence: registry and canonicalizer, independent golden-vector reproduction, positive/negative/boundary tests, C1 migration artifact/checksum/fingerprint, exact SQLite 3.37.0 acceptance, crash/fault injection, backup/restore and old-runner compatibility. No implementation, DDL, migration or tests are claimed; execution_enabled=false.


## 29. C1 LA-01 migration materialization design — closed

Normative document: `docs/WP01-PR01-C05-C1-LA-01-MIGRATION-MATERIALIZATION-DESIGN.md`.

LA-01 is C1 ordinal 3 (`c1_0003_process_creation_observation_v1`), after ordinal 1 metadata bootstrap and ordinal 2 core schema baseline. It is allowed only for an exact `NO_LEGACY_SOURCE` baseline; deferred legacy populations cannot advance. The LA-01 object inventory, manifest/checksum/fingerprint contract, admission predicates, single-transaction protocol, postflight, failure/recovery classification and rollback rules are closed as design.

Remaining work is materialization and engineering evidence: exact SQL artifact bytes and SHA-256; C1 manifest digest; ordinal-1/ordinal-2 fixture fingerprints; exact SQLite 3.37.0 validation of nullable FK addition or rebuild; WP02 runner and WP11 fence implementation/acceptance; crash/fault injection; backup/restore and compatibility tests. No code, DDL, migration or tests have been run. `execution_enabled=false`.


## 30. C1 ordinal-1 bootstrap closure and next dependency — 2026-12-16

**Closed design:** C1 ordinal-1 metadata-only bootstrap physical schema, source inventory, source disposition, lineage state, initial C1 ledger, atomic commit, postflight and recovery are specified in `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`.

**Sequence correction:** C1 ordinal 1 is `c1_0001_lineage_bootstrap_v1`; ordinal 2 is `c1_0002_core_schema_baseline_v1`; ordinal 3 is `c1_0003_process_creation_observation_v1` (LA-01). LA-01 cannot remain ordinal 2 because its required parent application schema is not created by metadata-only ordinal 1. This supersedes the earlier sequence in the LA-01 materialization design.

**Next design item:** close C1 ordinal-2 core schema baseline (all required active application tables/constraints/triggers, empty active graph for deferred legacy populations, source snapshots retained, no v2-style import). Only after that design and exact artifact are materialized can ordinal-3 LA-01 proceed. No DDL/runtime/test execution is claimed; `execution_enabled=false`.



## 31. C1 ordinal-2 Core Schema Baseline — design closed

Normative document: `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`.

**Closed:** exact 21-table active schema inventory, STRICT requirement, C1 amendments to TaskRevision/TaskConflict, EventStore genesis metadata, FK/dependency graph, indexes/triggers, empty-active-graph invariant, `NO_LEGACY_SOURCE` admission, one-transaction materialization, postflight and recovery classification.

**Open:** exact SQL bytes, raw-byte SHA-256, manifest digest, ordinal-1/2 fixture fingerprints, exact trigger SQL, supported SQLite 3.37.0 execution evidence, failure-injection tests, backup/restore evidence and WP11 runner evidence. None is guessed or represented by a placeholder.

**Next:** conduct one concentrated cross-document consistency and schema dependency audit, then close the exact ordinal-2 SQL artifact design boundary (not execute it). LA-01 remains ordinal 3 and cannot proceed until ordinal 2 is materialized and accepted. `LEGACY_IMPORT_DEFERRED` remains on metadata-only maintenance admission. `execution_enabled=false`.



## 32. C1 ordinal-2 cross-document consistency audit — complete

The C1 ordinal-2 Core Schema Baseline design is closed and the concentrated cross-document audit is complete. The audited documents agree on the ordinal-1/2/3 sequence, `NO_LEGACY_SOURCE` admission, deferred-lineage block, 21-table STRICT inventory, EventStore genesis metadata, TaskRevision ContractVersion/F02 rules, F03 Launch read set, MigrationRunner and LA-01 ordinal-3 predecessor. No stale LA-01 ordinal-2 identifier remains in the audited set.

**Next work:** freeze the exact ordinal-2 SQL statement inventory and DDL semantics as a materialization specification, then—only when the implementation phase is explicitly entered—generate the immutable SQL artifact, calculate raw-byte checksums/fingerprints, and run SQLite 3.37.0/Windows acceptance. Do not execute SQL or migration as part of the current design-only stage. `execution_enabled=false`.



## 33. C1 ordinal-2 statement-level materialization specification — closed

Normative document: `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`.

Closed design facts: exact statement order and inventory; 21 STRICT tables; 13 explicit indexes; 34 triggers; nine installation/genesis metadata seed rows; FK dependency map; no legacy source eligibility; empty active graph; atomic C1 ledger and `user_version=2` finalization; no `executescript()`.

Open engineering/materialization work: executable SQL bytes, raw-byte checksum, manifest digest, exact pre/post fixture fingerprints, SQLite 3.37.0 execution, trigger/constraint tests, crash/fault injection, backup/restore and Windows runner acceptance. These are not claimed complete. No SQL is executed in the design-only stage.


The statement catalog is frozen at exactly 79 mutating statements (S001–S079); only the immutable SQL bytes/checksum and engineering evidence remain open.


## 34. C1 ordinal-1 FK parent-key design correction — closed

`c1_lineage_state.lineage_id` is now explicitly UNIQUE, satisfying the SQLite parent-key requirement for the C1 ledger's lineage FK. Design correction is committed; exact SQLite 3.37.0 FK enforcement test remains part of materialization acceptance.


## 35. C1 ordinal-2 materialization acceptance contract — 2026-12-16

Normative document: `docs/WP01-PR01-C05-C1-ORDINAL-2-MATERIALIZATION-ACCEPTANCE-CONTRACT.md`.

**Design closed:** exact terminal outcomes; immutable ordinal-1 admission and `NO_LEGACY_SOURCE` checks; pre-transaction connection settings; one `BEGIN IMMEDIATE` transaction for S001–S079; exact in-transaction postconditions; positive-COMMIT plus fresh read-only postflight; failure injection before/during/after every mutating statement; uncertain-COMMIT reconciliation; isolated backup/restore and immutable evidence package.

**Still open:** executable SQL bytes, manifest/checksum/fingerprints, implementation, exact SQLite 3.37.0 execution, Windows runner acceptance, failure-injection results and verified backup/restore evidence. No SQL or migration has been generated or executed. `execution_enabled=false`.


## 36. C1 ordinal-2 fixture and semantic fingerprint contract — 2026-12-16

Normative document: `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`.

**Design closed:** raw file SHA-256 is distinct from semantic database fingerprint; canonical ordinal-1 fixture provenance; pre-fingerprint and post-fingerprint inventory scopes; exact SQLite storage-class preservation requirements; deterministic schema/source inventory; fingerprint exclusions; isolated Online Backup/restore comparison; and binding of fixture, artifact, Manifest, runtime and pre/post evidence.

**Open concrete artifacts/evidence:** exact canonical envelope and byte-framing constants, executable implementation and independently reproduced golden vectors, canonical fixture and raw checksum, actual pre/post fingerprints, exact SQLite 3.37.0 behavior, failure injection, backup/restore and Windows runner evidence. No SQL or migration was generated or executed. `execution_enabled=false`.


## 37. C1 ordinal-2 ledger self-reference correction — 2026-12-16

A dependency review identified a circularity risk if S078 embedded the SQL artifact's own checksum or Manifest digest as SQL literals, or if the post-fingerprint hashed its own ledger fingerprint fields. The design is corrected: S078 is a fixed prepared INSERT with eleven positional parameters; values are bound, never interpolated. The post-fingerprint includes the ledger's seven stable identity/predecessor fields and excludes exactly `pre_fingerprint_sha256`, `post_fingerprint_sha256`, `manifest_digest_sha256` and `applied_at_utc`; all four are independently validated. The SQL artifact checksum and Manifest digest are therefore computable without self-reference. No SQL was generated or executed.


## 38. C1 ordinal-2 semantic fingerprint v1 byte grammar — 2026-12-16

The exact design-level fingerprint profile is now frozen in `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`: profile/envelope identifiers, U64BE/FRAME/COUNTED framing, storage-class-aware SQLite value codec, RECORD/ROW codec, inventory composition and sorting, hierarchical SHA-256 domains, exact 15-key RFC 8785 envelope, ordinal scope predicates, and golden-vector obligations. The parent fixture contract binds this specification. Closed: design-level envelope schema and byte-framing constants. Still open: executable SQLite 3.37.0 PRAGMA mapping and implementation, reproduced golden vectors, canonical fixture/checksum, actual pre/post digests, failure injection, backup/restore and Windows evidence. No SQL or migration was generated or executed; `execution_enabled=false`.


## 39. Semantic fingerprint SQLite schema inventory precision — 2026-12-16

The fingerprint v1 contract now freezes the exact SQLite 3.37.0 result-column mappings for `table_xinfo`, `index_list`, `index_xinfo` and `foreign_key_list`. The `sqlite_schema` record uses `type, name, tbl_name, sql`; only physical `rootpage` is excluded. Application autoindexes remain included; unexpected internal `sqlite_%` objects (other than application autoindexes) are rejected rather than silently excluded. The parent fixture contract and fingerprint profile agree. No implementation or runtime evidence is claimed.


## 40. Semantic fingerprint descriptor and row-node closure — 2026-12-16

The fingerprint v1 profile now fixes the exact table/source/active descriptor RECORD field orders and uses a per-row domain-separated digest. Rows are sorted by complete canonical ROW bytes; the table-data digest consumes the corresponding raw row digests in that order, preserving duplicate multiplicity. This resolves the row-node/table-node composition rather than leaving the Row domain unused. The parent contract remains bound to this profile. Implementation and golden-vector reproduction remain open.


## 41. STRICT table metadata source fixed — 2026-12-16

The semantic fingerprint v1 inventory now includes SQLite 3.37.0 `PRAGMA table_list` with exact columns `schema, name, type, ncol, wr, strict`. The table descriptor's STRICT flag and column count are bound to the matching `table_list` row and cross-checked against `table_xinfo`; disagreement blocks acceptance. This removes ambiguity about how STRICT status is sourced. Parent fixture contract synchronized. No runtime call is claimed.


## 42. C1 control-state fingerprint scope closed — 2026-12-16

The semantic fingerprint v1 metadata digest covers five C1 control tables in ordinal-1 pre-state and six tables in ordinal-2 post-state, adding `installation_metadata` only after ordinal 2 creates it. All rows/columns are fingerprinted in canonical order; only the ordinal-2 ledger row uses its previously frozen seven-field projection, with four fields independently validated. The table_list scope is also restricted to paired main-schema application objects; pseudo-schema rows are omitted and unexpected temp/internal objects reject. Parent contract synchronized. No runtime evidence is claimed.


## 43. Inventory pair framing made explicit — 2026-12-16

The semantic fingerprint profile now defines source and active inventory payloads as COUNTED ordered descriptor/data-digest pairs. Every source object (including empty objects) appears once; the active inventory is zero pairs in ordinal-1 pre-state and exactly 20 table pairs in ordinal-2 post-state, including zero-row tables. Each pair frames the descriptor RECORD and appends the raw 32-byte table-data digest. This removes any ambiguity in the component digest child stream. Implementation remains open.


## 44. Semantic Fingerprint v1 implementation conformance contract — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CONFORMANCE-ACCEPTANCE-CONTRACT.md`. It freezes admission/runtime gates, primitive byte-codec tests, SQLite schema/introspection tests, row/inventory tests, C1 metadata/ledger projection tests, envelope tests, metamorphic invariance tests, ordinal scope matrices, failure classifications, independent golden-vector package and required execution evidence. A review against the ordinal-1 and ordinal-2 physical designs corrected the combined table scope: five STRICT C1 tables from ordinal 1 plus 21 STRICT tables created by ordinal 2 (26 total); ordinal-2's 13 explicit indexes and 34 triggers are additions, not totals for the combined database. The profile also binds each PRAGMA result group to its parent object and supports the exact four source-object types in the C1 source inventory. No implementation, fixture, SQL or runtime test was produced.


## 45. Fingerprint conformance matrix final synchronization — 2026-12-16

The conformance contract's final gate now explicitly covers all extended cases: schema S-001–S-025, data/source D-001–D-022 and metamorphic I-001–I-010. The fingerprint profile additionally freezes the seven-field ordinal-2 ledger projection's local ROW ordinals (0–6), distinct from underlying table_xinfo cids, and binds the full PRAGMA result groups to parent identities. These are design-level corrections; no tests were executed.


## 46. Semantic Fingerprint v1 primitive golden-vector baseline — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-PRIMITIVE-GOLDEN-VECTORS.md`. It freezes P-001–P-022: U64BE boundaries; FRAME and COUNTED empty/duplicate cases; all five SQLite storage-class VALUE encodings; complete RECORD and ROW bytes; and a Row-domain SHA-256 preimage/output. The vector layer is deliberately fixture-independent. Independent oracle reproduction, application implementation, canonical SQLite fixture, schema/data/ledger/Envelope vectors, and exact SQLite 3.37.0 evidence remain open. No runtime tests or database operations were executed.


## 47. Semantic Fingerprint v1 synthetic component vectors — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-COMPONENT-GOLDEN-VECTORS.md`. It freezes synthetic Table Descriptor, Active-table Descriptor, Source-object Descriptor, row/table-data digest, Table node, and source/active/metadata pair-framing examples. The vectors explicitly distinguish ROW bytes from raw Row-digest bytes in the table-data COUNTED stream and label one-pair examples as codec-only, not complete inventories. No actual fixture/schema/inventory/final fingerprint values are claimed; independent oracle and SQLite 3.37.0 evidence remain open. No runtime tests or database operations were executed.


## 48. Semantic Fingerprint v1 schema inventory golden vectors — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-SCHEMA-INVENTORY-GOLDEN-VECTORS.md`. The synthetic catalogue supplies two schema-object RECORDs and five parent-bound introspection groups, including an empty foreign-key group and an index_xinfo group bound to the exact index name. It records the nested `COUNTED([schema_object_stream, introspection_group_stream])` construction, complete digest preimage, and deterministic schema-inventory digest `970158c094331dad8565e37aed2bf3733b721c08242bb80b820288de658e5ba7`.

The examples are hand-authored codec inputs, not SQLite 3.37.0 output, not a complete C1 schema, and not fixture acceptance. Rootpage remains the sole excluded sqlite_schema field; autoindexes remain schema-inventory objects and are not promoted to manifest source objects. SI-001–SI-025 cover parent swaps, omitted empty groups, record/group ordering, autoindex classification, pseudo/internal objects and storage-class distinctions. No SQLite runtime, SQL, migration, database or test was executed; independent oracle and complete fixture evidence remain open.


## 49. Semantic Fingerprint v1 canonical-envelope golden vectors — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CANONICAL-ENVELOPE-GOLDEN-VECTORS.md`. It supplies two exact synthetic 15-key RFC 8785 envelope strings: ENV-001 for ORDINAL_1_PRE (876 canonical UTF-8 bytes; final SHA-256 `6f38dc06847f79159bd163d3346f2a299ce9abf843d93c34b3f598aed9170b64`) and ENV-002 for ORDINAL_2_POST (878 bytes; final SHA-256 `cbe4ed2b7a2dabf5fa462417184f49e8159d93477f51bc948767afdf21883717`). Both use the exact semantic-fingerprint domain, NUL separators, v1 tag and U64BE payload length. ENV-003–ENV-025 enumerate malformed-key/type/digest/decimal/JCS/scope/integrity/domain and component-binding rejection cases.

The lineage ID and component digests are explicitly synthetic; repeated hex strings are syntax sentinels, not real component outputs. The vectors prove deterministic serialization/hash preimages only, not accepted C1 state, fixture values, or independent oracle agreement. No implementation, SQLite runtime, SQL, migration, fixture or test execution is claimed; `execution_enabled=false`.


## 50. Data/inventory vectors and ordinal-scope cardinality correction — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-DATA-INVENTORY-GOLDEN-VECTORS.md`. It includes a five-storage-class three-row multiset with duplicate retention and canonical sorting, empty-table digest, exact 20-name ordinal-2 active inventory vector, four-type source inventory codec vector, five-pair pre-state/six-pair post-state metadata vectors, and full ordinal-1 / projected ordinal-2 ledger row vectors.

A cross-check against the physical ordinal-2 design exposed and corrected a scope inconsistency: the 20 active business tables and `installation_metadata` are created by ordinal 2 and cannot be present in ordinal-1 pre-state. The active inventory is therefore zero pairs pre-state and exactly 20 pairs post-state; metadata inventory is five C1 control tables pre-state and six tables post-state. The conformance matrix and byte grammar are synchronized. `ledger_projection_sha256` is explicitly bound to the scoped `c1_migration_ledger` Table Data digest, which is also its metadata-inventory child; no new digest domain is introduced.

All values remain synthetic codec vectors, not SQLite 3.37.0 output or canonical fixture evidence. No SQL, migration, database, implementation or tests were executed.


## 51. Composite envelope component-binding vectors — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-COMPOSITE-ENVELOPE-GOLDEN-VECTORS.md`. It composes the active, metadata, ledger, schema and source component digest fields into exact 15-key pre/post JCS envelopes, with canonical byte lengths, final SHA-256 digests and CENV-001–CENV-014 acceptance/rejection cases. The ledger digest is bound to the exact ledger Table Data child inside the metadata inventory. Both metadata aggregate hashes were reconstructed from their full synthetic five/six pair streams and reproduce the Data & Inventory catalogue values.

The schema digest is the small `main.demo` schema codec vector and the source digest is the four-object synthetic source codec vector. They are deliberately not admitted C1 pre/post fixture components, so the composed envelopes prove canonical composition only and MUST fail fixture/schema/source admission. No real C1 fingerprint is claimed. The canonical envelope document and conformance acceptance contract now require these composite vectors.

No SQL, migration, SQLite 3.37.0 runtime, fixture, implementation, test suite or independent production oracle was executed.


## 52. Independent oracle and canonical fixture reproduction contract — 2026-12-16

Added `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-INDEPENDENT-REPRODUCTION-AND-CANONICAL-FIXTURE-SPEC.md`. It closes the independent-oracle separation rules, machine-readable vector/run package, read-only exact-SQLite-3.37.0 reproduction sequence, canonical ordinal-1/ordinal-2 fixture admission, expected intermediate-output catalogue, ORA-001–ORA-024 mutation matrix and failure classifications.

The fixture boundary is now explicit: ordinal 1 is five STRICT C1 control tables, complete 11-column ledger row, `user_version=1`, and zero active-business-table pairs only after exact `NO_LEGACY_SOURCE` admission. Ordinal 2 adds 21 STRICT tables (26 C1 tables total), 13 explicit indexes, 34 triggers and nine installation/genesis metadata rows; the active business inventory remains exactly 20 empty tables, while `installation_metadata` is separately included in the six-table metadata/control inventory. Ordinal-2 ledger projection remains exactly seven stable fields.

The independent reproduction protocol is design-closed, but fixture-derived expected digests remain blocked: immutable ordinal-1/ordinal-2 SQL bytes, exact C1 manifest/checksums, an admitted ordinal-1 baseline fixture, and accepted ordinal-2 materialization do not yet exist. No SQL, fixture, database, oracle implementation, test, SQLite runtime, migration or backup/restore was created or executed.


## 53. Coding kickoff and frozen design baseline — 2026-12-16

Added `docs/WP01-PR01-CODING-KICKOFF-AND-FROZEN-BASELINE.md`. The current C1 schema/lineage/fingerprint and LA-01 physical design are frozen as implementation inputs; table redesign is no longer a coding prerequisite or recurring discussion. Remaining SQL/Manifest/checksum/fixture/oracle work is classified as bounded materialization and acceptance against the frozen design, not a new schema-design phase.

The execution sequence is fixed: WP01 PR01-A identifiers/value objects → PR01-B enums/states/reason codes → PR01-D production RFC 8785/JCS digest → PR01-C strict JSON/DTO/TaskRequestFactory; then WP02 C1 ordinal-1/2 SQL, Manifest, fixtures and independent fingerprint oracle on exact SQLite 3.37.0; then WP03 EventStore/UoW/Hash Chain/Projection; then WP04–WP11 in dependency order. WP00 E1-01–E1-13 have existing Ubuntu/Windows Server 2022 PASS evidence; E1-14 Windows 11 local smoke remains pending but does not block pure Domain/Transport slices and remains required before target-machine release acceptance.

Governance is simplified for this single-developer project: no independent reviewer, module-owner appointment, per-module implementation authorization or extra signature gate. Automated tests, cross-platform CI, SQLite/runtime acceptance, integrity/fault tests and security invariants remain mandatory. This does not enable production credentials, tokens, attempts, executors or process launch. No code/SQL/fixture/runtime/test execution is claimed by this documentation update.
