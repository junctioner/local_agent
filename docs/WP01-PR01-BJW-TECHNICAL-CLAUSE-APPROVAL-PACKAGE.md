# WP01 PR01 — bjw Technical Clause Approval Package

- Status: **PREPARED FOR CLAUSE-SCOPED DECISIONS — NO TECHNICAL APPROVAL RECORDED**
- Repository: `junctioner/local_agent`
- PR: #102
- Prepared against branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Preparation date: 2026-12-13
- Assigned decision holder: `bjw` (per project-owner direction)
- Independent reviewer: **NOT APPOINTED**
- Implementation: **NOT AUTHORIZED**
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose and decision protocol

This package converts the existing design and reconciliation evidence into four bounded technical decision sheets. It supplies recommended dispositions and identifies unresolved choices; it does not make decisions on behalf of `bjw`.

For each decision item, `bjw` must record one of `APPROVE`, `REJECT`, or `NEEDS REVISION`, identify the exact clause and source revision, state the selected value or rule, and provide rationale. A general approval of this package is not sufficient where an exact byte sequence, schema rule, migration behavior, or read contract remains unspecified.

Because all four functional roles are assigned to `bjw`, each decision requires a separate independent review by a person other than `bjw` and other than the author of the decision material. No independent reviewer is currently appointed. A technical decision is not closed until its exact revision has been independently reviewed.

## 2. Controlling source baseline

| Source | Blob SHA | Relevant authority / limitation |
|---|---|---|
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | `31440375e405d1468b1ae852e7fb210ad26b4f09` | Target `task_revisions` composite key `(task_id, request_revision)`, immutable revision rule, version-bound `task_digest`, migration and historical preservation requirements. Design only. |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | `609df3545d13d8a7520f126a952f880d0e1c11e8` | TaskRevision aggregate and repository/UoW architecture; current read interface alone does not define exact immutable revision lookup. Design only. |
| `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` | `ef965a3053b50f062cbfd4bbd32dc37ca159f9c7` | RFC 8785/JCS required; `task-schema/1.0+canonical-json/1` is an example ContractVersion, not an approved alias mapping. |
| `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-CONTRACT-RECONCILIATION.md` | `672487d9c99d499503f52610b57d664db31f2560` | Version-binding requirement confirmed; exact envelope bytes, framing, domain separation and version mapping remain open. |
| `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-CONTRACT-RECONCILIATION.md` | `0e1fc17bea5e07cf4e434dd13882d65020f30774` | Exact revision and binding facts must be read in one stable RO-UoW snapshot; concrete Protocol and adapter evidence remain open. |
| `docs/WP01-PR01-D-TASKREVISION-DURABLE-PERSISTENCE-BOUNDARY-AUDIT.md` | `2f4f53df213031c4183516db9abe23eee0f59e97` | Current Host TaskStore is not durable immutable TaskRevision persistence; no exact-read adapter or migration runner is proven. |

## 3. Decision sheet A — WP01 Canonicalization Profile

**Decision owner role:** WP01 Canonicalization Profile co-approver (`bjw`).

### Established facts

- WP01 shared-contract design requires canonical JSON conforming to RFC 8785/JCS; `json.dumps(sort_keys=True)` is not an acceptable substitute.
- PR01-D implements JCS canonical payload bytes as UTF-8 and identifies its canonicalization version as `rfc8785/1`.
- M2.9.3 and M2.10.6 use `task-schema/1.0+canonical-json/1` as an illustrative composite ContractVersion. The reviewed sources do not establish that `canonical-json/1` is an alias for `rfc8785/1`.

### Recommended proposal (not yet approved)

1. Retain RFC 8785/JCS as the canonicalization algorithm for the Task Protocol payload domain.
2. Retain `rfc8785/1` as the explicit PR01-D canonicalization profile identifier for already implemented behavior.
3. Do not treat `canonical-json/1` as an alias unless the owner explicitly approves a normative mapping and compatibility rule.
4. Keep Task, Policy, Evidence, Result and Audit Event digest domains separate; do not copy the Audit Event hash profile into TaskRevision.
5. Require any future profile change to use a new explicit version and preserve historical verification under the original version.

### Required decisions

| ID | Question | Recommended disposition |
|---|---|---|
| CAN-01 | Is RFC 8785/JCS the normative canonicalization algorithm for Task Protocol payloads? | APPROVE |
| CAN-02 | Is `rfc8785/1` the canonicalization profile identifier for the existing PR01-D behavior? | APPROVE |
| CAN-03 | Is `canonical-json/1` formally mapped to `rfc8785/1`? | NEEDS EXPLICIT DECISION; default recommendation: do not assume alias |
| CAN-04 | Must historical values retain their original profile identity and verification semantics? | APPROVE |
| CAN-05 | Are TaskRevision, Policy, Evidence, Result and Audit Event digest domains kept distinct? | APPROVE |

Decision record: `bjw` must mark each CAN item and provide any exact mapping syntax and compatibility conditions. No version alias is approved by this package.

## 4. Decision sheet B — M2.9.2 Schema / Migration

**Decision owner role:** M2.9.2 Schema / Migration co-approver (`bjw`).

### Established facts

- The target `task_revisions` identity is composite `(task_id, request_revision)`.
- The target revision stores `task_digest`, `canonical_payload_json`, `schema_version`, `source_type` and `created_at_utc`.
- Revisions are immutable: changed content creates a new revision; existing revisions are not updated or deleted.
- The schema design requires the digest to bind the canonicalization version.
- Migration design requires preservation and reconciliation of legacy task, conflict and result facts; old unverified result reports must not be promoted to verified execution results.
- The current Host source audit did not find the target durable TaskRevision table, exact-read adapter, UoW adapter or migration runner.

### Recommended proposal (not yet approved)

1. Retain the M2.9.2 composite revision identity and immutability rules.
2. Treat `schema_version` as the persisted composite contract identifier, but do not finalize its canonicalization component until Decision Sheet A explicitly settles the profile/version mapping.
3. Preserve legacy rows and original digest meaning; do not reinterpret legacy `payload_sha256` as a version-bound TaskRevision digest.
4. Require migration pre-backup, row-count/content-digest reconciliation, migration ledger evidence, and fail-closed behavior on mismatch.
5. Do not create or implement migrations until the exact TaskRevision digest contract and historical transformation rules are approved.

### Required decisions

| ID | Question | Recommended disposition |
|---|---|---|
| SCH-01 | Approve `(task_id, request_revision)` as the immutable TaskRevision primary identity? | APPROVE |
| SCH-02 | Approve the M2.9.2 revision fields and no-update/no-delete invariant? | APPROVE, with digest/version fields finalized jointly with TR-DIGEST and Canonicalization |
| SCH-03 | Preserve legacy payloads, conflicts and result reports without promoting unverified results? | APPROVE |
| SCH-04 | Require migration backup, ledger, row/content reconciliation and fail-closed behavior? | APPROVE |
| SCH-05 | Is any historical digest rewrite/reinterpretation permitted? | REJECT by default; any exception requires a separately specified and approved migration |

Decision record: identify each approved DDL clause and migration rule by exact source path, commit SHA and section. Any deviation from M2.9.2 must be recorded explicitly.

## 5. Decision sheet C — TR-READ / M2.9.3 Exact Revision Read

**Decision owner role:** TR-READ / M2.9.3 owner (`bjw`).

### Established facts

- The authoritative revision identity is `(task_id, request_revision)`.
- The semantic read requirement prohibits inferring the requested revision from `TaskRecord.current_revision`, a projection, or a newer substitute.
- Exact TaskRevision and required binding facts must be resolved within one stable read-only Unit of Work snapshot.
- The current M2.9.3 read surface `TaskReadRepository.get(task_id) -> TaskRecord | None` is insufficient by itself.
- The exact Protocol name/signature, returned immutable representation, and missing/mismatch/incomplete-read outcome taxonomy remain open.

### Recommended proposal (not yet approved)

1. Add a read-only TaskRevision capability to the existing RO-UoW; do not create a separate connection or snapshot.
2. Address the requested revision by its exact existing identity `(task_id, request_revision)`.
3. Return the immutable revision identity together with its canonical payload, `task_digest`, and persisted `schema_version`; validate that returned identity equals the requested identity.
4. Resolve policy/binding facts through their existing authoritative relationships within the same RO-UoW snapshot; do not duplicate authority in projections.
5. Distinguish complete-snapshot absence, identity mismatch/contradiction, unsupported version, incomplete read, and unavailable/invalidated snapshot. Exact error names must follow the existing authoritative taxonomy rather than being invented here.

### Required decisions

| ID | Question | Recommended disposition |
|---|---|---|
| READ-01 | Is exact `(task_id, request_revision)` lookup mandatory? | APPROVE |
| READ-02 | Must the exact revision reader be enlisted in the active RO-UoW and use its snapshot/connection? | APPROVE |
| READ-03 | Must returned revision identity be checked against the requested identity? | APPROVE |
| READ-04 | Must current_revision/projection/newer-revision substitution be prohibited? | APPROVE |
| READ-05 | Must absence, mismatch, unsupported version, incomplete read and invalidated snapshot be distinct outcomes? | APPROVE; exact mapping to existing error taxonomy required |

Decision record: `bjw` must supply the concrete Protocol name/signature and exact return/outcome model in an owner-authored contract revision. This package intentionally does not invent those signatures.

## 6. Decision sheet D — TR-DIGEST TaskRevision Envelope

**Decision owner role:** TR-DIGEST / WP01 Canonicalization-Digest owner (`bjw`).

### Established facts

- Persisted `TaskRevision.task_digest` must bind the canonicalization version.
- The exact envelope profile name/version, field set, field order, framing, domain separator, encoding and bytes passed to SHA-256 are not specified by the reviewed controlling sources.
- PR01-D currently computes SHA-256 over JCS canonical payload bytes and carries `rfc8785/1` separately on an in-memory TaskRequest. It does not construct or persist a TaskRevision envelope.
- The Audit Event JCS/hash profile is a separate domain and must not be copied into TaskRevision.

### Recommended proposal (not yet approved)

1. Preserve the existing PR01-D JCS payload digest as a historically meaningful payload digest; do not silently redefine it.
2. Define a distinct, version-bound TaskRevision digest over an explicitly approved envelope that includes the Task Protocol schema version and canonicalization profile/version.
3. Specify exact field set, serialization, encoding, framing, domain separation (if any), hash input bytes and output representation in a normative contract before creating golden vectors.
4. Require the same logical payload under different canonicalization/contract versions to produce the version-sensitive result prescribed by the approved envelope.
5. Keep TaskRevision digest separate from Policy, Evidence, Result and Audit Event digests.

### Required decisions

| ID | Question | Recommended disposition |
|---|---|---|
| DIG-01 | Retain PR01-D digest as the existing JCS payload digest rather than silently reinterpret it? | APPROVE |
| DIG-02 | Define a distinct version-bound TaskRevision digest? | APPROVE |
| DIG-03 | Include both Task Protocol schema version and canonicalization profile/version in the normative envelope? | APPROVE |
| DIG-04 | Approve exact envelope field set and order? | OWNER MUST PROVIDE EXACT SPECIFICATION; OPEN |
| DIG-05 | Approve exact UTF-8/serialization/framing/domain-separation bytes? | OWNER MUST PROVIDE BYTE-EXACT SPECIFICATION; OPEN |
| DIG-06 | Approve exact digest profile identifier/version and compatibility mapping? | OWNER MUST PROVIDE; OPEN |
| DIG-07 | Define historical verification and any migration without rewriting old meaning? | APPROVE PRESERVATION; exact procedure OPEN |

**Hard stop:** no digest formula, prefix, delimiter, field order, framing, alias or golden vector is approved by this package. The owner must provide the exact bytes and version mapping before DIG-04 through DIG-06 can close.

## 6A. C05-F01 — Persisted digest-profile selector decision request

The project owner has adopted a recommended proposal, recorded at `docs/WP01-PR01-C05-F01-PERSISTED-DIGEST-PROFILE-MAPPING-DECISION.md`. This does not constitute `bjw` approval.

Proposed persisted `TaskRevision.schema_version` value:

```text
task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1
```

The three components are, in order:
1. Task Protocol schema version: `task-schema/1.0`;
2. canonicalization profile/version: `rfc8785/1`;
3. TaskRevision digest profile/version: `clea-task-revision-jcs-sha256-v1`.

The recommendation retains the existing `schema_version` column and does not add a separate digest-profile column. The persisted selector must resolve through a strict one-to-one registry and must exactly agree with all three corresponding envelope members. Unknown, partial, ambiguous, or legacy-unmapped values fail closed; no current-default fallback or inferred historical mapping is permitted.

**Requested technical-role disposition:**
- F01-A: approve/reject the three-component ContractVersion design.
- F01-B: approve/reject the exact v1 value above.
- F01-C: approve/reject the exact three-component grammar and strict registry rules.
- F01-D: approve/reject retaining the existing column without adding a digest-profile column.
- F01-E: approve/reject fail-closed treatment of legacy/two-component values absent a separately approved historical mapping.

A response must identify the exact approved grammar, tuple, registry mapping, and compatibility behavior. A general statement of agreement is insufficient. Until an attributable technical-role decision and independent review exist, DIG-06 and the persisted-profile selector remain technically open.

## 6B. C05-F02 — Digest uniqueness and revision semantics decision request

The project owner has adopted the recommended project-level semantics recorded at `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md`. This is not represented as `bjw` approval.

Proposed disposition:
- Retain M2.9.2 `UNIQUE(task_id, task_digest)`.
- Identical canonical payload under the same complete ContractVersion is an idempotent duplicate of the existing immutable revision; do not allocate a new revision or mutate the existing row.
- Changed payload or changed approved ContractVersion may create a distinct revision with a different digest.
- A matching digest with different payload bytes or contract facts is an integrity contradiction and must fail closed, not be treated as a normal duplicate.
- Uniqueness remains scoped to one task.

**Requested technical-role disposition:**
- F02-A: approve/reject retention of `UNIQUE(task_id, task_digest)`.
- F02-B: approve/reject same-content/same-contract duplicate semantics.
- F02-C: approve/reject returning the existing immutable revision without allocating a new revision or mutating it.
- F02-D: approve/reject fail-closed handling when digest matches but payload/version facts differ.
- F02-E: approve/reject treating a changed approved ContractVersion as digest-significant.

The M2.9.2 and M2.9.3 decision holders must explicitly disposition these items. The project-owner adoption is not a substitute for their clause approval or independent review.

## 6C. C05-F03 — TaskRevision binding read-set decision request

The project owner has adopted the no-invention boundary in `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md`. This is not represented as `bjw` approval.

Proposed disposition:
- Do not invent a generic BindingRepository, binding table/digest, TaskRevision field, or inferred relationship.
- Resolve exact TaskRevision only by `(task_id, request_revision)`.
- Require additional binding facts only when the approved Launch predicate and an authoritative owning Task/Policy/Authorization contract explicitly identify them.
- Resolve each required fact through its owner-defined authoritative read capability, enlisted in the same active RO-UoW snapshot.
- A predicate-required but undefined/unreadable relationship is incomplete/unverifiable and blocks the gate; no projection/current-revision/timestamp/sequence inference or optional-by-default treatment.

**Requested M2.9.3 technical-role disposition:**
- F03-A: approve/reject the no-invention boundary.
- F03-B: confirm the exact approved Launch predicate revision for this read case.
- F03-C: complete the clause-to-reference map, marking each conditional reference REQUIRED or EXCLUDED with source citation.
- F03-D: identify the authoritative immutable record/type, reader, association/cardinality check, and same-snapshot enlistment for each REQUIRED reference.
- F03-E: map unresolved, missing, corrupt, or mismatched binding facts to existing outcome/error identifiers and retry/terminal disposition.

The project-owner boundary does not close the owner-authored binding map or the C-02 contract. No binding schema, reader implementation, or runtime change is authorized.

## 6D. C05-F04 — Read outcome and error taxonomy decision request

The project owner adopted the semantic mapping in `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md`. This is not represented as `bjw` personal approval.

Requested technical-role disposition:
- F04-A: approve/revise the valid-absence boundary; only a complete authoritative lookup in a valid stable snapshot may return absence.
- F04-B: approve/revise FAIL versus UNVERIFIABLE distinction; FAIL requires a positively established persisted contradiction, while inability to complete proof remains UNVERIFIABLE/UNAVAILABLE/INCOMPLETE.
- F04-C: map TaskRevision and RO-UoW outcomes to existing Domain/Application error identifiers/types, without reusing event-scoped ReasonCodes for infrastructure read failures.
- F04-D: identify the layer responsible for translating internal read errors to AUTH-31.2.3 operation dispositions and predicate outcomes.
- F04-E: define retry eligibility separately from classification; any retry starts a new RO-UoW and repeats the complete read set.
- F04-F: preserve M2.9.6 ledger FAIL/UNVERIFIABLE classifications and obtain predicate/Evidence owner alignment.

The repository currently exposes no complete TaskRevision/RO-UoW read error identifier taxonomy. The existing ReasonCode registry is event-scoped; generic DomainError does not close this gap. No new error identifier, exception, status, retry policy, or implementation is authorized.


## 6F. C05-F06 — Historical TaskStore import and digest provenance

The project owner adopted the safety boundary in `docs/WP01-PR01-C05-F06-HISTORICAL-TASK-DATA-AND-LEGACY-DIGEST-MIGRATION-BOUNDARY-DECISION.md`. This is not represented as `bjw` personal approval.

Joint TR-DIGEST / M2.9.2 owner decision required:
- F06-A: reconcile the M2.9.2 requirement to create revision 1 with C-03's prohibition on relabeling legacy `payload_sha256` as new TaskRevision `task_digest`.
- F06-B: identify authoritative historical Task Protocol schema, canonicalization profile, digest profile and byte provenance, or state that such metadata cannot be proven.
- F06-C: choose and normatively specify Path A (proven historical profile mapping), Path B (explicit versioned legacy-import contract), or Path C (defer TaskRevision import and revise migration design).
- F06-D: specify row eligibility, handling of valid-but-unmappable rows, all-or-nothing v2 rollback, retry/idempotency and whether any isolated holding design is permitted.
- F06-E: confirm exact legacy task/conflict/result preservation, no result promotion, and source/target reconciliation.
- F06-F: confirm backup, migration ledger, schema checksum, post-migration integrity checks and business-write gate.

Recommended interim disposition is Path C: do not import TaskRevision rows until a complete approved mapping exists. Do not invent schema/profile metadata, reserialize payloads, use placeholder digests, skip rows or mutate historical digest meaning. No implementation or migration is authorized.


## 6E. C05-F05 — SQLite TEXT byte-round-trip decision request

The project owner adopted the acceptance criteria in `docs/WP01-PR01-C05-F05-SQLITE-TEXT-BYTE-ROUNDTRIP-EVIDENCE-DECISION.md`. This is not represented as `bjw` personal approval.

Requested M2.9.2 Schema/Migration disposition:
- F05-A: approve/revise exact application-level invariant: canonical UTF-8 bytes supplied to persistence equal strict UTF-8 encoding of text returned by the TaskRevision adapter.
- F05-B: state supported SQLite database encodings and SQLite/Python runtime matrix; clarify that raw `CAST(TEXT AS BLOB)` is database-encoding representation, not a universal UTF-8 comparison.
- F05-C: specify strict UTF-8 bind/read behavior, TEXT storage-class enforcement, and rejection of invalid/coerced values.
- F05-D: confirm no normalization, parse/reserialize, pretty-printing, newline/BOM transformation, trimming, or lossy decoding.
- F05-E: define migration and approved backup/restore preservation evidence.

Requested TR-DIGEST disposition:
- F05-F: confirm that digest verification consumes the exact canonical UTF-8 byte sequence established by the approved TaskRevision contract, not a repaired or independently reserialized payload.

Evidence boundary: the current Host contains only legacy TaskStore and no TaskRevision adapter. No TaskRevision round-trip test has been run. The owner must not treat legacy `payload_json` behavior or the SQL TEXT declaration as adapter proof. No implementation or test execution is authorized by this request.


## 7. Cross-domain closure checklist

Before the four decision sheets can be considered mutually consistent, confirm:

- Canonicalization profile/version mapping is identical wherever referenced.
- `TaskRevision.schema_version` carries the approved Task Protocol and canonicalization contract identity.
- The TaskRevision digest envelope binds the approved version identity exactly as specified.
- Schema persistence stores enough information to reproduce and verify the approved digest.
- Exact-read returns the immutable revision and its digest/version metadata in the same RO-UoW snapshot.
- Historical PR01-D payload digests retain their original interpretation.
- Audit Event, Policy, Evidence and Result digest domains remain separate.
- Independent review is completed against the exact commit and document revisions.

## 8. Response format for `bjw`

For every item, reply using this compact format:

```text
Decision ID: CAN-01
Disposition: APPROVE | REJECT | NEEDS REVISION
Approved value / exact rule:
Source document and section:
Rationale:
Compatibility / migration impact:
Evidence or test vector reference:
Date:
```

For DIG-04 through DIG-06, include the full byte-level specification; a statement such as “use SHA-256” is insufficient.

## 9. Gate status and non-authorization

| Gate | Status |
|---|---|
| Role allocation to `bjw` | RECORDED |
| Role acceptance record | RECORDED BY PROJECT-OWNER DIRECTION; comment author/source limitation documented separately |
| Canonicalization clause approval | OPEN |
| M2.9.2 Schema / Migration clause approval | OPEN |
| TR-READ clause approval | OPEN |
| TR-DIGEST clause approval | OPEN |
| Independent reviewer appointment | NOT APPOINTED |
| Independent review | NOT COMPLETED |
| TaskRevision implementation authorization | NOT AUTHORIZED |

This document is a decision package only. It does not approve any technical clause, modify source code/schema/migrations/API/Ports/Repository/UoW, create golden vectors, run tests/CI, request reviewers, contact external people, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

## 10. Source links

- [M2.9.2 SQLite Schema and Migrations](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md)
- [M2.9.3 Host Layering and Interface Contracts](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md)
- [M2.10.6 WP01 Shared Contracts](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md)
- [TaskRevision Digest Envelope Reconciliation](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-CONTRACT-RECONCILIATION.md)
- [TaskRevision Exact Read Reconciliation](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/WP01-PR01-D-TASKREVISION-EXACT-READ-CONTRACT-RECONCILIATION.md)
- [TaskRevision Durable Persistence Audit](https://github.com/junctioner/local_agent/blob/design/wp01-pr01-e-auth-08-authorization-schema-closure/docs/WP01-PR01-D-TASKREVISION-DURABLE-PERSISTENCE-BOUNDARY-AUDIT.md)


## 6F. C05-F07 — M2.9.2 Path C migration impact decision request

Impact analysis: `docs/WP01-PR01-C05-F07-M2-9-2-HISTORICAL-MIGRATION-PATH-C-IMPACT-ANALYSIS.md`.

Joint M2.9.2 Schema/Migration and TR-DIGEST owner disposition is required:
- F07-A: confirm whether Path C remains the safe disposition, or provide an evidence-backed alternative that does not invent historical provenance.
- F07-B: choose/define snapshot-only deferral, a separately versioned legacy-import contract, a proven historical profile mapping, or another fully specified alternative.
- F07-C: define the distinction between a fresh database's verified empty import and a legacy database whose import is deferred; specify durable ledger/state representation.
- F07-D: resolve active task/revision FK behavior, target conflict mapping, v5 task.received event and task_state_projection behavior when no TaskRevision is imported.
- F07-E: define Host startup/read/write behavior while legacy source data is preserved but not active; explicitly address fresh submissions and compatibility views.
- F07-F: specify later import versioning, source inventory, row eligibility, exact provenance, all-or-nothing rollback, retry/idempotency, reconciliation and acceptance tests.
- F07-G: preserve immutable migration/checksum governance; identify any required forward migration and obtain separate authorization before implementation.

The analysis does not amend M2.9.2 or select an option on behalf of the technical owner. Project-owner adoption of the F06 safety boundary is not represented as personal approval by `bjw`. No migration/test/implementation is authorized.


## 6G. C05-F08 — Path C technical decision closure request

Decision package: `docs/WP01-PR01-C05-F08-PATH-C-TECHNICAL-DECISION-CLOSURE-PACKAGE.md`.

Recommended interim direction for the designated M2.9.2 Schema/Migration and TR-DIGEST owners to approve, reject or revise jointly: **Path C / C1 snapshot-only deferral**. Preserve active task/revision FK and non-NULL invariants; do not materialize active task/conflict/event/projection rows for deferred legacy history; persist a deferred state distinct from a verified empty import; define a fail-closed Host maintenance/write gate; and require a separately approved forward import path.

Requested dispositions F08-01 through F08-10 cover path selection, active schema invariants, durable deferred state, conflicts, events/projections, Host operating mode, compatibility reads, later import, acceptance criteria, and migration version/checksum governance. The decision package includes an owner response template and alternatives A, B, C/C1.

No technical approval is presumed or attributed to `bjw`; the project-owner recommendation is not a substitute for the designated owners' own responses. M2.9.2 remains unamended. No tests, migrations or implementation are authorized.


## 6H. C05-F09 — Path C / TaskRevision exact-read cross-contract owner disposition

Audit record: `docs/WP01-PR01-C05-F09-PATH-C-TASKREVISION-EXACT-READ-CROSS-CONTRACT-AUDIT.md`.

Owner dispositions requested:
- F09-A (M2.9.2): define durable `LEGACY_IMPORT_DEFERRED` state, source inventory reconciliation and startup/maintenance gate.
- F09-B (M2.9.3): define exact-read admission behavior, exact composite-key reader contract, no-legacy-fallback rule and same-snapshot relationship to operating state.
- F09-C (authoritative outcome-taxonomy owner): map deferred maintenance, missing/corrupt state, read failure and incomplete read set to existing identifiers and retry/terminal dispositions; do not mint new identifiers by inference.
- F09-D (TR-DIGEST): preserve legacy digest semantics and define approved active TaskRevision digest/version verification.
- F09-E (Host contract owner): define read/write gate and any separately typed, read-only, non-authoritative legacy-history surface.

The audit's hard boundary is that a legacy snapshot is not a TaskRevision and cannot satisfy an exact-read request. During deferred import, a forced exact-read miss is not valid `MISSING`; the normal operation should be gated, and any exceptional invocation must map to the approved unavailable/incomplete/unverifiable taxonomy. A valid absence is possible only in a normal fully migrated state after a complete authoritative read.

No technical approval is attributed to `bjw`; no new error IDs or API signatures are proposed. Implementation remains unauthorized.


## 6I. C05-F10 — Host maintenance / RO-UoW lifecycle owner disposition

Audit record: `docs/WP01-PR01-C05-F10-HOST-MAINTENANCE-ROUOW-LIFECYCLE-AND-STATE-TRANSITION-AUDIT.md`.

Owner dispositions requested:
- F10-A (M2.9.2): define durable operating-state representation, source-inventory reconciliation, transition/ledger atomicity and mismatch handling.
- F10-B (M2.9.3 / Host lifecycle): define startup admission order, service exposure boundary, UoW factory gating, drain/close behavior and transition lifecycle.
- F10-C (SQLite adapter): identify the concrete snapshot establishment mechanism, invalidation semantics and evidence for same-connection enlistment; `query_only` alone is not proof.
- F10-D (Migration owner): define exclusive migration/import/restore and crash recovery boundaries.
- F10-E (Host deployment): state supported process topology and prove cross-process migration exclusivity where applicable.
- F10-F (Outcome taxonomy): map maintenance rejection, blocked startup, snapshot/read/cleanup failure to existing authoritative outcomes without inventing identifiers.

Recommended conservative boundary: no service or RO-UoW admission before preflight and state/source reconciliation; state transitions only while Host is quiesced and all UoWs are closed; revalidate after restart/restore. Under deferred C1, no TaskRevision predicate execution and safest default blocks all business writes.

No technical approval is attributed to `bjw`; no physical state field, token, lock primitive, SQLite mechanism or API signature is selected. Implementation remains unauthorized.


## 6J. C05-F11 — Migration-state persistence / ledger separation owner disposition

Audit: `docs/WP01-PR01-C05-F11-MIGRATION-STATE-PERSISTENCE-AND-TRANSITION-SEMANTICS-AUDIT.md`.

Required owner decisions:
- F11-A: keep schema migration ledger, user_version mirror, legacy source disposition, Host admission mode and recovery condition as distinct dimensions.
- F11-B: define exact durable source-disposition contract, state meanings, source inventory identity/reconciliation and transition history; `installation_metadata` is only a candidate pending approval.
- F11-C: establish whether v1/v2/v5 migration artifacts are unpublished, published or already applied across supported databases.
- F11-D: jointly reconcile C1 with v1 snapshot preservation, v2 import semantics, v5 event/projection behavior and fresh no-source empty import.
- F11-E: define atomicity for v1 deferred state, v2 empty import, later approved import, failure and retry.
- F11-F: define Host behavior after v1 commit but before v2/import resolution, including maintenance and RO-UoW gates.
- F11-G: define backup/restore preservation and revalidation of source disposition.

Critical blocker: v2 cannot truthfully mean both completed legacy import and deferred import. Applied migration artifacts/checksums must not be redefined. If publication/application status is unknown, treat the database population as mixed/unknown and require a compatibility/remediation plan before execution.

No technical approval is attributed to `bjw`; no state key/table, migration semantics, or implementation is approved here.


## 6K. C05-F12 — Artifact publication and deployed-database compatibility evidence

Audit: `docs/WP01-PR01-C05-F12-MIGRATION-ARTIFACT-RELEASE-AND-HISTORICAL-DATABASE-COMPATIBILITY-INVENTORY.md`.

Repository-side observation: no visible GitHub Releases; Actions artifact listing currently empty; inspected PR branch has migration design documents but no visible SQLite Migration Runner, registry/manifest, v1–v6 scripts or migration tests. This does not establish absence of external distribution or deployed databases.

Owner evidence still required:
- F12-A: exact migration artifact names, bytes, checksums and approval status;
- F12-B: Host/package release and all distribution-channel inventory;
- F12-C: read-only per-database inventory and P0–P7 classification;
- F12-D: active TaskRevision/conflict/event/projection and digest-provenance audit for any P3/P4 population;
- F12-E: population-specific forward/remediation compatibility plan;
- F12-F: independent review before implementation authorization.

Current planning default: F11 Option 3 / unknown population. Do not claim no deployment, do not select Option 1, and do not run unresolved v2 import behavior.


## 6L. C05-F13 — Host admission and capability matrix owner closure

Audit: `docs/WP01-PR01-C05-F13-DATABASE-POPULATION-HOST-ADMISSION-CAPABILITY-MATRIX-AUDIT.md`.

Required owner decisions:
- F13-A: approve the P0–P7 evidence-to-admission mapping and exact preflight order;
- F13-B: M2.9.3/Host owner approves no-service/no-RO-UoW admission before complete classification;
- F13-C: approve C1 deferred restrictions: no TaskRevision exact reads, predicate RO-UoW, business writes or fresh task intake absent a separately approved isolation contract;
- F13-D: TR-DIGEST/M2.9.2 owners define P3/P4 historical digest/profile/schema provenance acceptance and remediation;
- F13-E: Host release owner defines HostVersion/schema compatibility for P5 and newer-than-Host rejection;
- F13-F: migration/recovery owners define quiescence, cross-process exclusivity, backup, atomicity and restore gates;
- F13-G: taxonomy owner maps unavailable/blocked outcomes to existing dispositions;
- F13-H: independent reviewer reviews F11–F13 as one joined package.

No runtime mode, field, API, lock, ReasonCode or implementation is added by this audit.


## 6M. C05-F14 — Historical TaskRevision trust closure

Audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

Required owner closure:
- F14-A: TR-DIGEST owner approves exact TaskRevision envelope, canonical bytes, digest profile and historical mapping eligibility;
- F14-B: M2.9.2 owner reconciles v2 import with C-03/F06 Path C and defines source-to-target row eligibility/all-or-nothing semantics;
- F14-C: M2.9.2/M2.9.6 owners approve v5 migration-origin task.received semantics and task/revision/digest binding;
- F14-D: M2.9.6 owner supplies complete event ledger/hash/transaction/profile validation contract and evidence;
- F14-E: Projection owner preserves AUTH-31.2.8 authority/source-alignment boundary; Launch Event uniqueness remains projection-independent;
- F14-F: M2.9.3 owner supplies real SQLite adapter/RO-UoW same-snapshot and exact-read evidence;
- F14-G: independent reviewer reviews the joined historical trust package.

No P3/P4 admission, historical digest backfill, migration or implementation authorization is granted.


## 6N. C05-F15 — C1 deferred-import migration delta

Candidate: `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md`.

Required owner decisions:
- F15-A: M2.9.2 owner approves source-disposition meaning, authoritative persistence location and atomicity/reconciliation with schema migration ledger;
- F15-B: decide whether v1 snapshot preservation remains compatible and define crash-safe deferred disposition;
- F15-C: revise/defer v2 active Task/TaskRevision/conflict import; preserve all existing NOT NULL/unique/immutability/FK invariants;
- F15-D: revise v5 so no task.received event or task projection is created for a task not authoritatively imported;
- F15-E: M2.9.3 Host owner approves maintenance/no-RO-UoW/no-write admission and restart/recovery gates;
- F15-F: TR-DIGEST/M2.9.2 define Path A/B before any later import;
- F15-G: Host release/deployment owner establishes artifact publication and deployed population compatibility; unknown remains P7 for planning;
- F15-H: independent reviewer reviews F06–F15 joined package.

This candidate does not select DDL, storage representation, migration ID or SQL and does not authorize implementation.


## 6O. C05-F16 — Technical approval and independent-review evidence intake

Intake package: `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`.

F16 defines the exact response fields and decision register for TR-DIGEST, WP01 Canonicalization, M2.9.2, M2.9.3/TR-READ and applicable Event/Projection owners. It requires role-holder-attributed clause decisions tied to exact commit/document revisions; cross-domain approvals remain separate. It defines reviewer eligibility, appointment authority, competency evidence, conflict disclosure, explicit acceptance and exact-revision review report. It also preserves the distinct implementation-authorization gate.

No response was fabricated or attributed to `bjw`; no reviewer was appointed/contacted; no technical approval or implementation authorization was granted.
