# WP01 PR01 — Remaining Technical Closure Queue

- Status: **DESIGN CLOSURE IN PROGRESS — NO IMPLEMENTATION AUTHORIZATION**
- Date: 2026-12-13
- PR: #102
- Decision baseline: project-owner adoption record at commit `165ab063252f96bfa1b74eeb6c349c4225a8b236`
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose

This queue converts the adopted project-owner positions and the controlling design evidence into the remaining ordered closure work. It deliberately does not invent the missing TaskRevision digest bytes, Protocol signatures, taxonomy identifiers, or named reviewer.

## 2. Ordered closure queue

### C-01 — TR-DIGEST byte-exact normative contract

**Status: CLOSED at project-owner decision/specification level; formal independent review remains pending.**

Normative contract: `docs/WP01-PR01-TASKREVISION-DIGEST-NORMATIVE-CONTRACT-v1.md`.

Arithmetic / consistency audit: `docs/WP01-PR01-TASKREVISION-DIGEST-V2-INDEPENDENT-ARITHMETIC-CONSISTENCY-AUDIT.md`.

Project-owner adoption: `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`, §2N.

DIG-04, DIG-05 and DIG-06 are adopted. The normative envelope binds the complete three-component ContractVersion, validated TaskId.value, positive request_revision, and exact JCS payload bytes using the adopted domain constant and U64BE/LP64 framing. The golden vector V1-001 is normative.

**Correction:** Candidate v2's printed SHA-256 vector was wrong and only 59 hexadecimal characters. The corrected 147-byte vector was independently recomputed with Python hashlib and cross-checked with OpenSSL. The formula itself passed the byte-length and framing arithmetic review.

**Remaining C-01 work:** formal independent review by a reviewer appointed by the project owner, who must not be the author of the decision material. This review remains part of the overall WP01 E1 gate; it does not reopen the owner-adopted byte formula absent a review finding.

C-02 — TR-READ exact revision Protocol and outcome contract

**Owner role:** M2.9.3 / TR-READ (assigned to `bjw` by project-owner direction).

Required owner-authored contract content:

1. Exact Protocol name and method signature.
2. Exact request identity `(task_id, request_revision)`.
3. Immutable return type and required fields, including canonical payload, `task_digest`, and persisted `schema_version`.
4. Binding-fact relationship and resolution rules.
5. Explicit enlistment in the active RO-UoW snapshot/connection.
6. Exact outcome mapping for absent revision, identity contradiction, unsupported version, incomplete read, and invalidated/unavailable snapshot, using the repository's authoritative taxonomy.
7. Explicit prohibition on current-revision, projection, or newer-revision substitution.

**Exit criterion:** owner-authored exact-read contract plus traceable mapping to existing authoritative outcome definitions.

### C-02 — TR-READ exact revision Protocol and outcome contract

**Status: OPEN — author-side candidate v3 drafted; technical-owner adoption and remaining outcome/binding obligations pending.**

Current candidate: `docs/WP01-PR01-C02-TASKREVISION-EXACT-READ-PORT-UOW-CONTRACT-CANDIDATE-v3.md`.

The v3 candidate resolves the prior interface-shape ambiguity at proposal level by defining the same read-only `TaskRevisionReadRepository.get_exact(task_id, request_revision)` surface on both RO-UoW and Write UoW. Both use the owning UoW's one connection; the Write UoW does not open a nested RO connection. It specifies the immutable storage record, exact composite-key query, zero-row semantics, WP05 Phase A/Phase B sequence, WP06 admission read sequence, and retrieval/ContractVersion/byte/digest verification stages.

The v3 candidate does **not** close C-02. Remaining:
1. M2.9.3 technical-owner adoption or revision of the Protocol, immutable record and dual-UoW exposure.
2. Owner-authored Application error representation and exact mapping; no error identifiers or ReasonCodes are invented.
3. WP05/WP06 predicate-to-reference/read-capability/association-check map, including authoritative PolicyEvaluation read source.
4. F05 adapter byte-round-trip evidence.
5. C-03 M2.9.2 schema alignment and formal independent review.

No implementation, DDL, migration, or tests are authorized or claimed.

**C-02 error/consumer candidate update (2026-12-15):** consolidated proposal: `docs/WP01-PR01-C02-TASKREVISION-ERROR-TAXONOMY-AND-CONSUMER-CLOSURE-CANDIDATE-v3.md`. It proposes a closed Application error set (separate from event ReasonCodes and M2.9.6 PASS/FAIL/UNVERIFIABLE), safe-message/redaction rules, retry=false, and explicit WP05 Phase A/Phase B, WP06 admission, WP04 F02, and WP08 recovery boundaries. It does not close C-02: M2.9.3 technical-owner adoption is pending; WP06's authoritative PolicyEvaluation reader and the full predicate-to-reference/read-capability/association matrix remain blocking; F05 and C-03 remain open. No tests or implementation are authorized.

### C-03 — M2.9.2 field-level schema alignment

**Owner role:** M2.9.2 Schema / Migration (assigned to `bjw` by project-owner direction).

Required reconciliation:

1. Confirm the exact persisted fields needed to reproduce and verify the approved TaskRevision digest.
2. Confirm `schema_version` grammar and its relationship to the canonicalization profile/version.
3. Confirm immutable composite identity `(task_id, request_revision)`.
4. Confirm legacy payload/result/conflict preservation and no silent digest reinterpretation.
5. Confirm migration backup, ledger, reconciliation, and fail-closed requirements.

**Exit criterion:** a clause-level mapping from the approved TR-DIGEST and TR-READ contracts to M2.9.2 schema and migration clauses. No DDL or migration implementation is authorized by this queue.

**C-03 consolidation update (2026-12-15):** current author-side candidate is `docs/WP01-PR01-C03-TASKREVISION-SCHEMA-AND-MIGRATION-ALIGNMENT-CANDIDATE-v2.md`. It reconciles all seven persisted TaskRevision fields, composite identity, uniqueness, deferred FK/immutability, C-01 three-part ContractVersion and C-02 seven-field read record. It also records the C1 migration-chain conflict: contiguous ledger v2 imports active task/revision/conflict rows and v5 emits events/projections, while C1 requires deferral without an active graph. A new lineage/bootstrap or proven pre-publication path remains unresolved. C-03 remains OPEN pending M2.9.2 owner clauses, validator compatibility, F05 evidence and Path C1 physical migration closure. No DDL/migration implementation is authorized.

**F01/F02/F05/F08 consolidation update (2026-12-15):** decision packet: `docs/WP01-PR01-F01-F02-F05-F08-CONSOLIDATED-TECHNICAL-DECISION-PACKET-v1.md`. F01/F02 project-owner positions remain adopted; technical-owner clause approval is pending. F05 proposes UTF-8-only new database encoding while retaining the mandatory adapter-level strict UTF-8 byte-round-trip proof; owner policy disposition and evidence remain pending. The project-owner adoption record §2O now explicitly adopts fresh-only new-schema deployment with no historical TaskStore import and the old database outside the active path. C-03 candidate v2 has been aligned to this boundary. New baseline/manifest identity and anti-fallback fencing remain M2.9.2/Host owner work. No DDL/migration/runtime implementation is authorized.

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

**Project-owner disposition:** semantic mapping adopted; exact Application error identifiers and owner-authored mapping remain OPEN.

Decision record: `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`.

Preserve valid absence, operation-level MISSING/INCOMPLETE/UNAVAILABLE/UNVERIFIABLE/INVALID_ASSOCIATION, and M2.9.6 FAIL versus UNVERIFIABLE. A persisted contradiction is FAIL only when positively established; inability to obtain or interpret required proof remains UNVERIFIABLE/UNAVAILABLE/INCOMPLETE. Do not reuse event-scoped ReasonCodes for infrastructure read failures or invent new identifiers.

**Remaining work:** M2.9.3 owner maps outcomes to existing Domain/Application errors (or submits a separately approved owner-scoped contract); M2.9.6 confirms ledger mapping; Predicate/Evidence owner confirms predicate mapping; retry eligibility is defined separately. No implementation authorized.


### C05-F03 — TaskRevision binding read-set boundary

**Project-owner disposition:** NO-INVENTION BOUNDARY ADOPTED; complete owner-defined binding map remains OPEN.

Decision record: `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md`.

Do not invent a generic BindingRepository, binding field/table/digest, or inferred relationship. Read the exact immutable TaskRevision by `(task_id, request_revision)`. Additional binding facts are required only when explicitly named by the approved predicate and an authoritative owning contract; each must be resolved through its owner-defined reader in the same RO-UoW snapshot. An undefined required relationship blocks the read as incomplete/unverifiable.

**Remaining work:** M2.9.3 owner to complete the predicate-to-reference/read-capability/association-check map and error taxonomy. C-02 remains open; no implementation authorized.

### C05-F02 — Digest uniqueness and revision semantics

**Project-owner disposition:** RECOMMENDED SEMANTICS ADOPTED; M2.9.2/M2.9.3 technical-owner clause approval and independent review pending.

Decision record: `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md`.

Retain `UNIQUE(task_id, task_digest)`. Identical canonical payload under the same complete ContractVersion resolves to the existing immutable revision as an idempotent duplicate; it does not allocate a new revision or mutate the existing row. Changed payload or changed approved ContractVersion may create a distinct revision. A matching digest with different payload/version facts is an integrity contradiction and fails closed.

**Remaining work:** technical-role approval of F02-A through F02-E; then update C-03 candidate and obtain independent review. No DDL or runtime behavior is authorized.

### C05-F01 — Persisted digest-profile selector

**Project-owner disposition:** RECOMMENDED MAPPING ADOPTED; technical-owner clause approval and independent review pending.

Decision record: `docs/WP01-PR01-C05-F01-PERSISTED-DIGEST-PROFILE-MAPPING-DECISION.md`.

Recommended mapping uses the existing `schema_version` field as a three-component ContractVersion:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

The exact tuple binds Task Protocol schema, canonicalization profile, and TaskRevision digest profile. It requires a strict one-to-one registry, exact agreement with the three digest-envelope identifiers, and fail-closed behavior for unknown or legacy-unmapped values. No extra column is proposed.

**Remaining work:** `bjw` technical-role clause approval for F01-A through F01-E; then revise C-01/C-03 candidate revisions and obtain independent review. This is not represented as personal approval by `bjw`, and no schema/implementation change is authorized.

### C-05 — Author-side cross-document consistency audit

**Status:** COMPLETE WITH OPEN FINDINGS. This is a preparation-author audit only, not an independent review or technical-owner approval.

Audit record: `docs/WP01-PR01-C05-AUTHOR-SIDE-CROSS-DOCUMENT-CONSISTENCY-AUDIT.md`.

The audit identified:
1. C05-F01: the project owner has adopted a three-component persisted ContractVersion recommendation; technical-owner approval and independent review remain pending.
2. Owner confirmation required for content-based digest uniqueness versus repeated revision semantics.
3. C05-F03: no-invention boundary adopted by project owner; exact predicate-to-binding reader map still required from M2.9.3 owner.
4. Exact outcome/error taxonomy mapping still required from the M2.9.3 owner.
5. Byte-exact SQLite text round-trip remains a future adapter evidence obligation.
6. Core identity, no-substitution, RO-UoW snapshot, and legacy-digest separation principles are internally consistent at candidate level.

**Exit criterion:** findings are explicitly dispositioned by the relevant technical decision holders; any revised candidate is re-audited by exact blob SHA. C-05 does not close C-01/C-02/C-03 or C-04.

### C-04 — Independent reviewer appointment and review

**Appointing authority:** Project Owner.

The reviewer must be a named person other than `bjw` and other than the author of the material being reviewed. Repository contribution, PR participation, admin status, or account naming alone is not sufficient evidence of independence or appointment.

Required review scope:
- adopted CAN/SCH/READ positions;
- complete TR-DIGEST byte-level contract;
- exact TR-READ Protocol and outcome taxonomy;
- schema/migration alignment and historical compatibility;
- cross-domain digest separation.

**Exit criterion:** reviewer appointment is recorded with source/authority; reviewer issues a reasoned `APPROVE`, `REJECT`, or `NEEDS REVISION` against exact commit and document revisions.

## 2A. Current ordered execution batch — 2026-12-15

The project owner has directed the following ordered route to implementation readiness:
1. C-02 error classification and consumer scenarios;
2. C-03 Schema finalization;
3. F01/F02/F05/F08 technical decisions;
4. one cross-document consistency audit;
5. explicit implementation authorization, then modular code generation.

Author-side deliverables now published on this branch:
- C-02 exact-read dual-UoW candidate v3: `docs/WP01-PR01-C02-TASKREVISION-EXACT-READ-PORT-UOW-CONTRACT-CANDIDATE-v3.md`.
- C-02 error/consumer closure candidate v3: `docs/WP01-PR01-C02-TASKREVISION-ERROR-TAXONOMY-AND-CONSUMER-CLOSURE-CANDIDATE-v3.md`.
- C-03 schema/migration alignment candidate v2: `docs/WP01-PR01-C03-TASKREVISION-SCHEMA-AND-MIGRATION-ALIGNMENT-CANDIDATE-v2.md`.
- F01/F02/F05/F08 consolidated decision packet v1: `docs/WP01-PR01-F01-F02-F05-F08-CONSOLIDATED-TECHNICAL-DECISION-PACKET-v1.md`.
- Cross-document consistency audit v2: `docs/WP01-PR01-CROSS-DOCUMENT-CONSISTENCY-AUDIT-v2.md`.

Corrections made during this batch:
- C-02 immutable stored record now contains all seven M2.9.2 TaskRevision fields, including source_type and created_at_utc; these two metadata fields are not C-01 digest inputs.
- C-02 WP06 text now correctly records that AUTH-31.4.1–4.3 do not define a PolicyEvaluation read Repository/Port, exact query, lookup index or physical uniqueness proof. WP06 admission remains blocked until the owner defines the read capability and same-Write-UoW enlistment.
- The project-owner adoption record §2O now explicitly establishes fresh-only new-schema deployment: no historical TaskStore import, old database outside the active path, and no legacy fallback.
- C-03 and the F01/F02/F05/F08 packet are aligned to that fresh-only boundary.

Audit v2 is an author-side consistency review, not an independent review. It records the remaining owner gates: M2.9.3 C-02 error/read/binding contract; WP06 PolicyEvaluation read capability; M2.9.2 new-baseline identity/manifest/no-fallback contract; F05 encoding policy and byte-round-trip evidence; F01/F02 technical clause approval; and formal independent review.

**Current state:** author-side preparation for all five ordered stages is materially advanced, but C-02 and C-03 remain OPEN; F01/F02 technical approvals and F05/F08 owner details remain pending; WP01 E1 is NOT PASSED; implementation authorization is NOT GRANTED. No code/DDL/migration/tests were authorized or generated.

## 3. Execution order and dependencies

1. C-01 owner decision/specification is closed; include its normative contract and corrected vector in the WP01 E1 evidence package.
2. Complete C-02 owner-authored exact-read contract.
3. Complete C-03 schema alignment against the adopted C-01 and completed C-02 contracts.
4. Appoint the independent reviewer and conduct C-04 review against the exact resulting revisions.
4. Resolve every review finding and repeat review as needed.
5. Only after all contract and review gates close may a separate implementation-readiness assessment be prepared.
6. TaskRevision implementation still requires a distinct, explicit implementation authorization.

The independent reviewer may be appointed while C-01 through C-03 are in progress; review cannot be completed until the relevant exact revisions exist.

## 4. Current gate snapshot

| Gate | Status |
|---|---|
| Project-owner adoption of recommended CAN positions | RECORDED |
| Project-owner adoption of recommended SCH positions | RECORDED; field-level alignment pending |
| Project-owner adoption of recommended READ positions | RECORDED; exact Protocol/taxonomy pending |
| Project-owner adoption of TR-DIGEST principles | RECORDED |
| C-01 / DIG-04 / DIG-05 / DIG-06 byte-exact contract | CLOSED — OWNER ADOPTED; INDEPENDENT REVIEW PENDING |
| C-02 exact-read Protocol/outcome contract | OPEN |
| C-03 schema alignment | OPEN |
| Independent reviewer appointment | NOT APPOINTED |
| Independent review | NOT COMPLETED |
| TaskRevision implementation authorization | NOT AUTHORIZED |

## 5. Explicit non-authorization

This queue is a planning and governance record only. It does not approve a digest formula, create golden vectors, modify source code, schemas, migrations, APIs, Ports, Repositories, UoW adapters or storage, run CI as an acceptance gate, request reviewers, contact external people, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


### C05-F07 — M2.9.2 historical migration Path C impact analysis

**Status:** AUTHOR-SIDE IMPACT ANALYSIS COMPLETE; M2.9.2/TR-DIGEST OWNER DECISION OPEN.

Decision/analysis record: `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`.

The analysis confirms that simply omitting TaskRevision rows while inserting active `tasks` anchors violates the existing deferred composite FK; target conflict rows and v5 task.received events/projections also depend on an active task/revision graph. A fresh verified empty import is not equivalent to a legacy-source-present deferred import. A snapshot-only Path C needs explicit durable deferred-state semantics and a Host startup/write gate.

**Remaining work:** M2.9.2 Schema/Migration and TR-DIGEST owners must jointly decide the Path C variant or an evidence-backed alternative, ledger/deferred-state representation, active task/conflict/event/projection behavior, Host operation policy, later import versioning/idempotency, and revised acceptance criteria. M2.9.2 itself has not been amended. No migration, test, or implementation is authorized.


### C05-F08 — Path C technical decision closure package

**Status:** DECISION PACKAGE COMPLETE; TECHNICAL OWNER DECISIONS OPEN.

Decision package: `docs/WP01-PR01-C05-F08-PATH-C-TECHNICAL-DECISION-CLOSURE-PACKAGE.md`.

**Project-owner recommended interim direction:** Path C / C1 snapshot-only deferral. Keep active TaskRevision invariants; do not create active task/revision/conflict/event/projection records for deferred legacy rows; persist deferred-import state distinctly from a verified empty import; enforce a fail-closed maintenance/write gate; permit later import only through a separately approved mapping/contract and forward migration.

**Remaining work:** M2.9.2 Schema/Migration and TR-DIGEST owners must provide attributable dispositions for F08-01 through F08-10. The package compares Path A, Path B, Path C/C1 and related design options, and defines required M2.9.2 revision scope and future acceptance criteria. This recommendation is not technical approval; M2.9.2 is not amended. Independent review and implementation authorization remain outstanding.


### C05-F09 — Path C / TaskRevision exact-read cross-contract audit

**Status:** AUTHOR-SIDE AUDIT COMPLETE; OWNER CONTRACTS OPEN.

Audit: `docs/WP01-PR01-C05-F09-PATH-C-TASKREVISION-EXACT-READ-CROSS-CONTRACT-AUDIT.md`.

**Finding:** Under the recommended but unapproved C1 path, legacy snapshot rows must never be used as a TaskRevision exact-read fallback or fabricated as TaskRevisionReadRecord. During legacy-present/deferred state, normal TaskRevision-dependent operations should be blocked. A forced exact-read miss in that state is not valid `MISSING`; it is unavailable/incomplete/unverifiable under the eventual taxonomy. Valid exact-revision absence remains possible only in a normal fully migrated state after a complete authoritative lookup in a valid stable snapshot.

**Remaining work:** M2.9.2 must define durable deferred state/startup gate; M2.9.3 must define exact-read admission and same-snapshot semantics; taxonomy owner must map outcomes to existing identifiers; TR-DIGEST must define active revision verification; Host owner must define read/write and compatibility boundaries. No error identifiers, API signatures, or implementation are added here.
