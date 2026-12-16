# WP01 PR01 — Project Owner Technical Decision Adoption Record

- Status: **PROJECT-OWNER ADOPTION RECORDED; INDEPENDENT REVIEW PENDING**
- Repository: `junctioner/local_agent`
- PR: #102
- Decision date: 2026-12-13
- Decision authority recorded: Project Owner, by explicit instruction in the current project conversation
- Assigned module decision holder: `bjw`
- Independent reviewer: **NOT APPOINTED**
- TaskRevision implementation: **NOT AUTHORIZED**

## 1. Authority and attribution

The project owner instructed that the recommended options in `docs/WP01-PR01-BJW-TECHNICAL-CLAUSE-APPROVAL-PACKAGE.md` be adopted automatically. This record therefore records those recommended positions as **project-owner technical decisions**.

This record does **not** claim that `bjw` personally authored or submitted these decisions, nor that `bjw` independently approved them. The role allocation to `bjw` remains recorded separately. The earlier PR comment accepted as role-acceptance evidence was published by GitHub login `junctioner`; its source and attribution limitation remain documented.

The project-owner adoption is subject to independent review. It does not authorize implementation.

## 2. Adopted decision positions

### A. WP01 Canonicalization Profile

| ID | Adopted position | Status |
|---|---|---|
| CAN-01 | RFC 8785/JCS is the normative canonicalization algorithm for the Task Protocol payload domain. | ADOPTED |
| CAN-02 | Retain `rfc8785/1` as the explicit identifier for the existing PR01-D canonicalization behavior. | ADOPTED |
| CAN-03 | Do not assume `canonical-json/1` is an alias for `rfc8785/1`; no alias is established absent an explicit normative mapping. | ADOPTED |
| CAN-04 | Preserve historical profile identity and verification semantics; do not silently reinterpret historical digests. | ADOPTED |
| CAN-05 | Keep Task, Policy, Evidence, Result and Audit Event digest domains distinct. | ADOPTED |

### B. M2.9.2 Schema / Migration

| ID | Adopted position | Status |
|---|---|---|
| SCH-01 | Use composite identity `(task_id, request_revision)` for immutable TaskRevision records. | ADOPTED |
| SCH-02 | Retain the M2.9.2 TaskRevision field/invariant design; finalize digest/version fields consistently with the approved TR-DIGEST and canonicalization contract. | ADOPTED IN PRINCIPLE; FIELD-LEVEL REVIEW PENDING |
| SCH-03 | Preserve legacy payloads, conflicts and result reports; do not promote unverified result reports into verified execution results. | ADOPTED |
| SCH-04 | Require migration backup, migration ledger, row/content reconciliation and fail-closed behavior on mismatch. | ADOPTED |
| SCH-05 | Do not rewrite or reinterpret historical digests by default; any exception requires a separately specified and reviewed migration decision. | ADOPTED |

### C. TR-READ / M2.9.3 Exact Revision Read

| ID | Adopted position | Status |
|---|---|---|
| READ-01 | Exact lookup by `(task_id, request_revision)` is mandatory. | ADOPTED |
| READ-02 | The exact revision reader must participate in the active read-only UoW and use its consistent snapshot/connection. | ADOPTED |
| READ-03 | The returned revision identity must be checked against the requested identity. | ADOPTED |
| READ-04 | Substitution using `current_revision`, a projection, or a newer revision is prohibited. | ADOPTED |
| READ-05 | Absence, identity mismatch/contradiction, unsupported version, incomplete read and invalidated/unavailable snapshot must be distinguishable; exact error names must map to the existing authoritative taxonomy. | ADOPTED IN PRINCIPLE; TAXONOMY MAPPING PENDING |

The concrete Protocol name/signature, immutable return representation and exact outcome mapping remain to be specified in an owner-authored contract revision and independently reviewed.

### D. TR-DIGEST TaskRevision Envelope

| ID | Adopted position | Status |
|---|---|---|
| DIG-01 | Preserve the existing PR01-D JCS payload digest as a historically meaningful payload digest; do not silently redefine it as TaskRevision digest. | ADOPTED |
| DIG-02 | Define a distinct, version-bound TaskRevision digest. | ADOPTED |
| DIG-03 | The normative TaskRevision envelope must bind both Task Protocol schema version and canonicalization profile/version. | ADOPTED |
| DIG-04 | Exact envelope field set and order. | OPEN — exact normative specification required |
| DIG-05 | Exact serialization, UTF-8 bytes, framing, domain-separation bytes and hash-input construction. | OPEN — byte-exact normative specification required |
| DIG-06 | Exact digest profile identifier/version and compatibility mapping. | OPEN — must be consistent with CAN-03 and the final envelope specification |
| DIG-07 | Preserve historical digest meaning; define any historical verification/migration procedure without silently rewriting prior values. | PRESERVATION PRINCIPLE ADOPTED; PROCEDURE OPEN |

**Important:** DIG-04 through DIG-06 are not closed by adopting general recommendations. No formula, prefix, delimiter, field ordering, framing, alias, or golden vector is approved in this record. These must be authored as a complete byte-exact contract before the TaskRevision digest contract can be considered closed.

## 2E. C05-F01 — Persisted digest-profile selector

The project owner adopts the recommended disposition recorded in `docs/WP01-PR01-C05-F01-PERSISTED-DIGEST-PROFILE-MAPPING-DECISION.md`:

- Retain the existing M2.9.2 `schema_version` column; do not add a separate digest-profile column in the current proposal.
- Use a three-component composite ContractVersion containing Task Protocol schema, canonicalization profile/version, and TaskRevision digest profile/version.
- Proposed exact v1 value: `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.
- Require a strict, case-sensitive, one-to-one registry mapping; the persisted selector and all three envelope identifiers must agree exactly.
- Unknown, partial, ambiguous, legacy-unmapped, or unsupported values fail closed. No default fallback or inferred historical mapping is allowed.
- Preserve the original PR01-D payload-digest meaning and all historical values.

Attribution: this is a project-owner adoption of the recommended design position. It is **not** a claim that `bjw` personally approved the clause. F01-A through F01-E remain pending technical-owner clause approval and independent review. No schema or implementation work is authorized.

## 2F. C05-F02 — Digest uniqueness and revision semantics

The project owner adopts the recommended disposition recorded in `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md`:

- Retain M2.9.2 `UNIQUE(task_id, task_digest)`.
- Identical canonical payload under the same complete Task Protocol / canonicalization / digest ContractVersion is an idempotent duplicate of the existing immutable revision, not a new revision.
- A duplicate references the existing revision and does not allocate a new revision, update the immutable row, or advance the current-revision pointer.
- A changed payload under the same contract, or the same payload under a different approved complete ContractVersion, may create a new immutable revision with a different digest.
- If a matching digest is accompanied by different payload bytes or contract facts, fail closed as an integrity contradiction; do not classify it as an ordinary duplicate or overwrite either fact.
- The uniqueness constraint remains scoped to a single task; it does not create global content uniqueness.

Attribution: this is a project-owner adoption of the recommended design position, not a claim that `bjw` personally approved the clause. F02-A through F02-E remain pending M2.9.2/M2.9.3 technical-owner approval and independent review. No DDL or implementation is authorized.

## 2G. C05-F03 — TaskRevision binding read-set boundary

The project owner adopts the no-invention boundary recorded in `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md`:

- Do not invent a generic BindingRepository, binding table/digest, TaskRevision field, or inferred relationship.
- Resolve the exact immutable TaskRevision only by `(task_id, request_revision)`.
- Additional binding facts are required only when explicitly named by the approved predicate and an authoritative owning Task/Policy/Authorization contract.
- Each such fact must be read through its owner-defined authoritative reader in the same active RO-UoW snapshot.
- If a required relationship has no authoritative definition or reader, the read remains incomplete/unverifiable and the gate stays blocked; no inference, projection fallback, or optional-by-default treatment is allowed.
- The M2.9.3 owner must complete the predicate-to-reference/read-capability/association-check mapping and exact outcome taxonomy.

Attribution: project-owner design boundary only; not a claim that `bjw` personally approved the technical clause. The complete binding relationship list, C-02 owner contract, independent review, and implementation authorization remain open.

## 2H. C05-F04 — Read outcome and error taxonomy mapping

The project owner adopts the semantic disposition matrix in `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`:

- Valid absence is permitted only after a complete successful authoritative lookup in an active, valid, stable snapshot and only where the owning predicate defines absence as meaningful.
- Read failure, unsupported data, incomplete results, missing required readers, and snapshot invalidation never become `None`, empty results, MISSING, or negative verification.
- Preserve the existing operation-level dispositions from AUTH-31.2.3 and the M2.9.6 ledger distinction between FAIL (positively established persisted integrity contradiction) and UNVERIFIABLE (proof could not be completed).
- Do not reuse event-scoped ReasonCodes for infrastructure/read failures. The existing ReasonCode registry and generic DomainError classes do not establish a complete TaskRevision/RO-UoW read taxonomy.
- Exact Application error identifiers/typed exceptions, owner mapping, and retry eligibility remain open. Any approved retry must start a new RO-UoW and repeat the complete read set.

Attribution: project-owner semantic adoption only; not a claim that `bjw` personally approved the technical clause. No identifiers, exception types, ReasonCodes, statuses, retry policy, or implementation are authorized.


## 2J. C05-F06 — Historical TaskStore migration boundary

The project owner adopts the safety boundary in `docs/WP01-PR01-C05-F06-HISTORICAL-TASK-DATA-AND-LEGACY-DIGEST-MIGRATION-BOUNDARY-DECISION.md`:

- Preserve legacy task, conflict, and result facts in read-only legacy snapshots; do not relabel `payload_sha256` as the version-bound TaskRevision `task_digest`.
- Do not infer historical Task Protocol schema, canonicalization profile, digest profile, or composite `schema_version` when the source rows lack authoritative metadata.
- Do not silently re-canonicalize or rewrite historical payload text, use placeholder digests, skip unmappable rows, or promote legacy result reports into normative verified results.
- The current M2.9.2 v1/v2 plan to create revision 1 is blocked until TR-DIGEST and M2.9.2 owners resolve the non-NULL digest/version mapping conflict. Safe default recommended: defer TaskRevision import (Path C) until a proven legacy mapping or explicit legacy-import contract is approved.
- Keep migration preflight, verified Online Backup, atomic v1/v2 transactions, whole-v2 rollback on any invalid/unmappable row, ledger idempotency, source/target reconciliation, and post-migration integrity checks.

Attribution: project-owner safety boundary only. M2.9.2/TR-DIGEST technical approval, independent review, and migration implementation authorization remain outstanding. No migration was executed.

## 2I. C05-F05 — SQLite TEXT byte-round-trip acceptance criteria

The project owner adopts the acceptance criteria in `docs/WP01-PR01-C05-F05-SQLITE-TEXT-BYTE-ROUNDTRIP-EVIDENCE-DECISION.md`:

- The invariant is exact equality between canonical UTF-8 bytes supplied at the persistence boundary and strict UTF-8 encoding of the text returned by the supported TaskRevision adapter.
- SQLite `TEXT` declaration alone is not proof. SQLite's on-disk database encoding may be UTF-8 or UTF-16; raw `CAST(... AS BLOB)` bytes are not a universal substitute for the application-level UTF-8 comparison.
- Require TEXT storage class, strict UTF-8 boundary handling, and no Unicode normalization, parse/reserialize, pretty-printing, newline conversion, BOM changes, trimming, or lossy substitution.
- Future authorized evidence must cover same-connection read, close/reopen, read-only read, and approved isolated backup/restore paths, with vector-level byte captures and adapter/runtime/schema identification.
- The current Host contains only the legacy TaskStore, not a TaskRevision persistence adapter. No TaskRevision byte-round-trip test has been executed or evidenced.

Attribution: project-owner acceptance criteria only; not a claim that `bjw` personally approved. Database-encoding policy, owner approval, adapter implementation evidence, and independent review remain open. No implementation or test execution is authorized.


## 3. Cross-domain invariants adopted

1. Canonicalization profile/version identity must be consistent across TaskRevision schema, persisted metadata, digest construction and verification.
2. The TaskRevision digest must bind the approved Task Protocol schema version and canonicalization profile/version.
3. Persistence must retain sufficient immutable data to reproduce and verify the approved digest.
4. Exact revision lookup and associated binding facts must be resolved in one stable RO-UoW snapshot.
5. Historical PR01-D payload digests retain their original meaning.
6. Task, Policy, Evidence, Result and Audit Event digest domains remain separate.
7. No implementation may infer an unapproved alias or invent byte-level digest framing.

## 4. Required independent review

An independent reviewer must be appointed by the project owner. The reviewer must not be `bjw` and must not be the author of the decision material under review.

The reviewer must review the exact commit and document revisions, including:
- all adopted CAN, SCH and READ positions;
- the field-level Schema / Migration consequences;
- the exact-read Protocol and outcome taxonomy once authored;
- the complete byte-exact TR-DIGEST contract once authored;
- cross-domain version and historical compatibility consistency.

The reviewer must provide a reasoned `APPROVE`, `REJECT`, or `NEEDS REVISION` disposition and identify the exact revision reviewed.

## 5. Gate status

| Gate | Status |
|---|---|
| Project-owner adoption of recommended CAN positions | RECORDED |
| Project-owner adoption of recommended SCH positions | RECORDED; field-level review pending |
| Project-owner adoption of recommended READ positions | RECORDED; concrete Protocol/taxonomy pending |
| Project-owner adoption of TR-DIGEST principles | RECORDED |
| Byte-exact TR-DIGEST envelope (DIG-04–DIG-06) | OPEN |
| Independent reviewer appointment | NOT APPOINTED |
| Independent review | NOT COMPLETED |
| TaskRevision implementation authorization | NOT AUTHORIZED |

## 6. Explicit non-authorization

This record does not authorize implementation or modification of runtime code, schemas, migrations, APIs, Ports, Repositories, UoW adapters, or storage. It does not authorize golden-vector generation as an approved contract artifact, CI execution as an acceptance gate, Executor activation, production credential issuance, real process execution, PR merge, or changing PR #102 from Draft.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 7. Related records

- [bjw role acceptance and clause approval intake](WP01-PR01-BJW-ROLE-ACCEPTANCE-AND-CLAUSE-APPROVAL-INTAKE.md)
- [bjw technical clause approval package](WP01-PR01-BJW-TECHNICAL-CLAUSE-APPROVAL-PACKAGE.md)
- [Governance module owner, clause approval and independent review decision](WP01-PR01-GOVERNANCE-MODULE-OWNER-CLAUSE-APPROVAL-INDEPENDENT-REVIEW-DECISION.md)


## 2K. C05-F07 — M2.9.2 Path C migration impact analysis

The project owner records completion of the author-side impact analysis in `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`.

Key findings:
- M2.9.2 `tasks.current_revision` is NOT NULL and has a deferred FK to `task_revisions`; therefore Path C cannot insert active task anchors without corresponding authoritative revisions.
- Target `task_conflicts` also references active tasks, and M2.9.2 v5 creates task.received events and task-state projections for imported tasks. These structures must be treated consistently with any deferred task import.
- A fresh database with no legacy source (verified empty import) must be distinguished from an installation with legacy rows whose import is deliberately deferred.
- A snapshot-only Path C requires an explicit durable deferred-import state and Host startup/write policy; the existing migration ledger fields alone do not automatically define those semantics.

This is an impact record, not selection of C05-F07 options C1/C2/C3 and not an amendment to M2.9.2. The project-owner F06 safety boundary remains in force. M2.9.2/TR-DIGEST technical-owner decision, independent review, and implementation authorization remain open. No migration or test was executed.


## 2L. C05-F08 — Path C technical decision closure package

The project owner records preparation of `docs/WP01-PR01-C05-F08-PATH-C-TECHNICAL-DECISION-CLOSURE-PACKAGE.md` as a decision request following the F07 impact analysis.

**Recommended interim direction:** Path C / C1 snapshot-only deferral, pending joint M2.9.2 Schema/Migration and TR-DIGEST technical-owner approval. Preserve active TaskRevision invariants; do not create active task anchors, target conflicts, task.received events or task-state projections for deferred legacy rows; distinguish a verified fresh empty import from a legacy-present deferred import; require durable deferred state and an explicit Host maintenance/write gate. The safest interim operational default is to block business writes until an approved operating mode exists.

This is a project-owner recommendation, not a technical-owner decision or personal approval by `bjw`. No M2.9.2 amendment, test, migration or implementation is authorized. Independent review and implementation authorization remain open.


## 2M. C05-F09 — Path C / TaskRevision exact-read cross-contract audit

The project owner records completion of `docs/WP01-PR01-C05-F09-PATH-C-TASKREVISION-EXACT-READ-CROSS-CONTRACT-AUDIT.md`.

Key conditional finding: if Path C/C1 is approved, legacy snapshot rows must never be used as a fallback source for the active TaskRevision exact reader and must never be fabricated into TaskRevisionReadRecord. During `LEGACY_IMPORT_DEFERRED`, normal TaskRevision-dependent operations should be blocked by the Host gate. If an exact reader is nevertheless invoked, a no-row result cannot be interpreted as valid `MISSING`; it is an unavailable/incomplete/unverifiable condition under the eventual authoritative taxonomy. Valid exact-revision absence remains possible only in a normal fully migrated state after a complete authoritative lookup in a valid stable snapshot.

This is a conditional project-owner audit, not technical approval of C1 and not a new error taxonomy or API. M2.9.2 deferred-state semantics, M2.9.3 exact-read admission contract, taxonomy mapping and Host gate remain open. No implementation or test is authorized.


## 2N. C05-F10 — Host maintenance, migration and RO-UoW lifecycle audit

The project owner records completion of `docs/WP01-PR01-C05-F10-HOST-MAINTENANCE-ROUOW-LIFECYCLE-AND-STATE-TRANSITION-AUDIT.md`.

Key conditional finding: Host startup admission must not expose transport/application services or RO-UoW factories until M2.9.2 preflight, schema/ledger/checksum/user_version validation and legacy source-inventory/state reconciliation have completed. Migration, import and restore transitions should occur only after service admission is stopped and all active UoWs are drained/closed. Under the recommended but unapproved C1 path, deferred mode rejects TaskRevision-dependent verification and, as the safest default, all business writes. Restart and restore must re-run complete preflight; mismatches fail closed.

This is a project-owner audit recommendation, not technical-owner approval or adapter evidence. The durable state representation, Host lifecycle, cross-process exclusivity, SQLite snapshot mechanism and outcome mapping remain open. No implementation, migration or test is authorized.


## 2O. C05-F11 — Migration-state persistence and transition semantics audit

The project owner records completion of `docs/WP01-PR01-C05-F11-MIGRATION-STATE-PERSISTENCE-AND-TRANSITION-SEMANTICS-AUDIT.md`.

Key finding: schema migration progress and legacy-source import disposition are separate facts. `schema_migrations` remains authoritative only for committed schema migrations; `PRAGMA user_version` remains a mirror and cannot encode import status. The current M2.9.2 v1/v2/v5 sequence still describes legacy import and task.received projections, which conflicts with C1 snapshot-only deferral unless an owner-approved migration-plan revision resolves it. The v1-committed/v2-deferred interval and fresh no-source empty-import path require explicit durable semantics.

The exact state representation, migration artifact publication/application inventory, v1/v2/v5 revision strategy, transition atomicity and Host maintenance behavior remain open. This is not technical approval of C1 and authorizes no DDL, migration, test or implementation.


## 2P. C05-F12 — Migration artifact and historical database compatibility inventory

The project owner records completion of `docs/WP01-PR01-C05-F12-MIGRATION-ARTIFACT-RELEASE-AND-HISTORICAL-DATABASE-COMPATIBILITY-INVENTORY.md`.

Repository-visible evidence: no GitHub Releases were listed, the Actions artifact listing returned zero current artifacts, and the inspected branch tree contains M2.9.2/M2.10.7 migration design documents but no WP02 SQLite Migration Runner, migration registry/manifest, v1–v6 migration implementation or SQLite migration tests. The PR remains Open/Draft/Unmerged.

This is not proof that no migration was distributed or applied outside the inspected repository surfaces. Supported Host/package distribution history and deployed SQLite database populations remain unknown. Therefore the deployment-planning default is F11 Option 3 (mixed/unknown population), not an assertion that a mixed fleet exists. F11 Option 1 is not established.

No database was accessed, and no migration/test/build/release operation was performed. No technical approval or implementation authorization is granted.


## 2Q. C05-F13 — Database population / Host admission / capability matrix

The project owner records completion of `docs/WP01-PR01-C05-F13-DATABASE-POPULATION-HOST-ADMISSION-CAPABILITY-MATRIX-AUDIT.md`.

The audit maps P0–P7 to process/service admission, maintenance diagnostics, optional legacy history, TaskRevision exact reads, predicate RO-UoW, business writes, migration/import and recovery. Every Host restart begins in non-serving STARTING; no Application Service, Repository, TaskRevision RO-UoW or business write capability is exposed until complete schema/ledger/source/provenance/integrity preflight and postchecks pass.

Recommended C1 default remains: P1/P2 deferred legacy populations deny exact reads, predicate verification and all business writes, including fresh task intake; no legacy fallback. P3/P4 require digest/profile/version and active graph/event/projection provenance review before admission. P5 requires explicit HostVersion/schema compatibility. P6/P7 fail closed. These are owner-review recommendations, not technical approvals or implementation authorization.


## 2R. C05-F14 — Historical TaskRevision trust audit

The project-owner records completion of `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md` as an author-side audit only.

F14 distinguishes legacy Host `payload_sha256`, PR01-D JCS payload digest, candidate version-bound TaskRevision `task_digest`, and Audit Event `event_hash`. It concludes that P3/P4 migration status alone does not establish TaskRevision trust. The v5 migration-origin `task.received` event records migration provenance, not original receipt time/request identity. P4 additionally requires complete same-snapshot event-prefix, transaction-group, hash-profile and head validation. Projections remain derived; AUTH-31.2.8 excludes all five projections from the currently admitted Launch Event uniqueness read set.

Historical profile provenance, row-level reconciliation, event/adapter evidence, technical owner approvals and independent review remain open. P3/P4 normal business admission and TaskRevision implementation/migration authorization remain NOT APPROVED / NOT GRANTED.


## 2S. C05-F15 — C1 deferred-import M2.9.2 migration delta candidate

The project-owner records completion of `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md` as an author-side design candidate only.

F15 explains why C1 cannot be implemented by skipping v2 task inserts while retaining active Task anchors, conflicts, v5 events or projections: existing NOT NULL and deferred composite FK invariants require a complete authoritative TaskRevision graph. The candidate preserves legacy source snapshots and defers all active Task/TaskRevision/conflict/event/projection creation; separates schema migration ledger from source disposition; distinguishes verified fresh from legacy-present deferred; and requires non-serving Host admission until owner-approved import mapping/contract and postchecks.

No physical representation, DDL, migration number or SQL is selected. M2.9.2/M2.9.3/M2.9.6/Host release/recovery owner decisions and independent review remain open. No implementation or migration authorization is granted.


## 2T. C05-F16 — Technical approval and independent-review evidence intake

F16 intake package: `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`.

F16 consolidates the evidence required for clause-scoped approvals by the designated role holder, cross-domain co-approvals, independent reviewer appointment/acceptance/conflict disclosure, exact-revision review and separate implementation authorization. It preserves the existing role-acceptance evidence rule and its authorship limitation: the project owner accepted the identified PR comment as workflow evidence, while its author is `junctioner`, not `bjw`; F16 does not claim fresh direct bjw confirmation.

No new role-holder technical decision or independent review evidence was received. All technical clause approvals remain OPEN; reviewer remains NOT APPOINTED; TaskRevision implementation remains NOT AUTHORIZED.

## 6. Superseding project-owner direction — assistant-led technical decisions
Date: 2026-12-16

The project owner directs that this project use a single-developer workflow and that the assistant determine the recommended technical solutions. This supersedes the earlier workflow requirements for separate module-owner clause approvals, independent review and a separate implementation authorization.

The assistant is expected to:
1. choose and document a recommended solution for each technical issue;
2. record rationale, alternatives rejected, assumptions, risks and acceptance criteria;
3. maintain one internally consistent normative design;
4. identify genuine product/business decisions or missing external facts that cannot responsibly be inferred;
5. proceed to modular implementation once the design closure checklist is satisfied, without requesting a second implementation authorization.

This direction does not convert unresolved technical questions into approved facts. It authorizes the assistant to resolve engineering choices using the best-supported recommendation and to record any remaining blocker explicitly. Quality controls remain required, including automated tests, migration safety, rollback/recovery evidence, data integrity and cross-document consistency.

No runtime code or schema is changed by this governance addendum.
