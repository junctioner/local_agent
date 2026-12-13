# PR01-E AUTH-31.4.1 — Policy Evaluation Authority and Snapshot Binding Closure

- Workstream: WP01 / PR01-E
- Status: policy-evaluation semantic authority reconciled; Evidence admission, exact lookup/read contract and historical snapshot retention remain BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-28.2; AUTH-30.2; AUTH-30.4; AUTH-30.5; AUTH-30.6
- Scope: EvidenceType `policy`, task-evaluation-scoped use case only
- Change class: documentation-only authority and snapshot-binding closure
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and disposition

This record reconciles the existing Host Policy Evaluation design, policy event v2 contract, WP05 implementation design, and the approved policy Evidence semantic decisions. It closes the semantic identity/binding rules that are already defined by those contracts, while preserving the unresolved Evidence admission and read-side gates.

**Disposition:**

1. A policy-evaluation-scoped fact is identified by the Host-generated opaque `evaluation_id` and its exact Host-authored `policy.evaluated@2` event. The event's exact `task_id + request_revision` association binds the evaluation to one immutable Task Revision.
2. The evaluation record binds the exact `policy_version` and, when the policy snapshot is verifiable, `policy_digest`. A policy version label alone is not enough to identify the historical policy/catalog/settings snapshot.
3. The evaluation's recorded decision is a historical Host policy fact. Policy Evidence verification may verify reference integrity and selected consistency facts; it must not rerun policy evaluation or replace the historical outcome with a current result.
4. `policy.denied@2` and `policy.candidate_eligible@2` are decision references to the same evaluation, not independent evaluation snapshots. Their `evaluation_id`, `policy_id` and `reason_code` must agree with the corresponding `policy.evaluated@2` fact under the owning event contract.
5. The exact immutable catalog/settings snapshot bytes, Evidence-facing repository/API, evaluation lookup contract, retention/tombstone behavior and Event-to-Evidence mapping are not established as a complete read-side contract by these design documents.
6. No Policy Evidence source/producer pair or physical Evidence association is newly admitted. No Evidence manifest field, Profile ID, Check ID, Evidence format version, ReasonCode, API, Port or runtime behavior is created.

**Gate result:** semantic authority and binding rules are CLOSED at design level; Policy Evidence registration and verification remain BLOCKED.

## 2. Reviewed authority sources

The following documents were read from the PR #102 design branch:

| Source | Relevant facts | Boundary |
|---|---|---|
| `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` | Host-authored `policy.evaluated`, `policy.denied`, `policy.candidate_eligible`; exact task/revision association; event payload meanings | Event catalog authority; does not grant Evidence admission |
| `docs/M2.9.4-HOST-INDEPENDENT-POLICY-EVALUATION-DESIGN.md` | Host Policy Catalog, Settings Snapshot, pure evaluator, ResourceResolver, PolicyEvaluation identity, digest families, two-phase evaluation, atomic event/projection commit | Design authority; not proof that runtime implementation exists |
| `docs/M2.9.6.2-POLICY-EVALUATION-AUDIT-PAYLOAD-CONTRACT.md` | Strict v2 policy event payloads, conditional fields, v1 historical validator retention, privacy boundary | Payload contract; not an Evidence read API |
| `docs/M2.10.10-WP05-HOST-POLICY-ENGINE-RESOURCE-RESOLVER-DESIGN.md` | WP05 module/input/test design and fail-closed boundaries | Implementation design only; WP05 code implementation is not authorized or claimed complete |
| `docs/PR01-E-AUTH-28-2-POLICY-EVIDENCE-VERIFICATION-APPROVAL-PACKET.md` | Approved A28.2-01..08 semantic decisions | Approves semantic direction only, not source/association/profile/runtime |
| `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | Exact evaluation and snapshot authority; outstanding lookup, retention and association gaps | Confirms those gaps remain open |
| `docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md` | Digest taxonomy and actual-byte boundary | No inferred digest equivalence or byte-level claim |
| `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | PL-SEM-1..3 and missing/unavailable/ambiguous status semantics | Candidate predicates only; no executable Profile |

## 3. Exact policy evaluation identity

### 3.1 Evaluation identity

For task-evaluation-scoped Policy Evidence, the authority target is one exact Host evaluation:

- Host-generated opaque `evaluation_id`;
- exact Host-authored `policy.evaluated@2` event carrying that ID;
- event association `task_id + request_revision`;
- exact immutable Task Revision identified by that pair;
- exact policy identity/version and conditional snapshot digest recorded by the evaluation.

The `evaluation_id` is generated by Host. It is not supplied by Task, Extension, ChatGPT DOM, caller, imported data or Evidence metadata. A policy ID, policy version, policy digest, reason code, risk level, decision string or timestamp alone cannot uniquely identify an evaluation.

The `evaluation_id` is the identity of an evaluation fact, not a new universal Evidence association field. AUTH-28.2 A28.2-02 requires resolving one exact evaluation for a task-evaluation-scoped use case but deliberately leaves physical association representation to the owning contract.

### 3.2 Task revision binding

The evaluation's `task_id + request_revision` association must resolve to the exact immutable Host Task Revision. The associated `request_digest` must exactly equal the Host-recorded `task_revisions.task_digest` for that revision under M2.9.4.

The following are not acceptable substitutes:

- task_id without request_revision;
- request_revision without task_id;
- current-revision pointer when the historical revision is requested;
- caller-supplied task digest or revision label;
- matching policy digest, decision text, resource summary or reason code;
- a later Task Revision or a fresh evaluation of another revision.

A revision mismatch or cross-task association is a contradiction only where the exact owning association/evaluation contract defines that mismatch as definitive. Missing, unavailable, ambiguous or unsupported revision authority remains unverified.

### 3.3 Evaluation lifecycle and atomic event relationship

The existing design defines `policy.evaluated@2` as the complete evaluation snapshot. A decision event references it:

| Event | Role | Binding |
|---|---|---|
| `policy.evaluated@2` | Full immutable evaluation fact | Host-generated `evaluation_id`, `policy_id`, `reason_code`, `request_digest`, `policy_version`, `risk_level`, `decision`, `confirmation_level`, `execution_blockers`, plus applicable conditional digests/resource summary |
| `policy.denied@2` | Records the deny decision for that evaluation | Same `evaluation_id`, `policy_id`, `reason_code`, `risk_level`; `policy_binding_digest` only when available on the evaluation |
| `policy.candidate_eligible@2` | Records candidate eligibility, not authorization | Same `evaluation_id`, `policy_id`, `reason_code`, `risk_level`; `allow_candidate=true`, required `policy_binding_digest` and fixed execution blockers |

The three policy events, the resulting `task.state_changed`, and task projection are specified to commit in one UoW/SQLite transaction. This is a design-level atomicity contract; this document does not claim runtime integration evidence.

A verifier must not combine a policy evaluation from one transaction with a decision event from another evaluation, nor reconstruct a missing decision event from the task projection.

## 4. Policy and settings snapshot binding

### 4.1 Distinct version and identity concepts

| Concept | Meaning | Evidence interpretation |
|---|---|---|
| `catalog_schema_version` | Structural version of the Host Policy Catalog representation | Not a policy semantic version or Evidence Record version |
| `policy_version` | Semantic version of the policy rules | Must be read from the exact evaluation binding; label alone is insufficient |
| `policy_id` | Stable Host PolicyRuleId | Identifies a rule, not an evaluation or catalog snapshot |
| `policy_digest` | Host digest binding the policy Catalog and Settings Snapshot under the owning policy contract | Must be bound to the exact evaluation; not an Evidence digest |
| `evaluation_id` | Host-generated opaque identity for one evaluation | Identifies the evaluation fact; not a snapshot version |
| `policy_binding_digest` | Digest binding request, effective parameters, policy, resource, risk, confirmation and installation inputs | Evaluation/authorization-input binding; not the policy catalog digest |
| `request_digest` | Task Revision's Host-computed `task_digest` | Task request identity; not a policy or Evidence digest |
| `effective_parameters_digest` | Host-normalized effective parameters after default injection | Separate evaluation input digest |
| `resource_digest` | Host ResourceResolver identity/scope digest | Resource identity/scope; not raw path or Evidence content |

No equality or interchangeability is implied between any of these identifiers, versions or digests.

### 4.2 Exact snapshot requirement

A positive policy snapshot consistency claim requires the exact immutable Policy Catalog and Settings Snapshot that were used by the historical evaluation, with the exact identity/version/digest bound to that evaluation.

It is not sufficient to resolve:

- the currently installed catalog;
- the newest policy version;
- a catalog file with the same policy_id;
- a catalog whose version label matches but whose digest differs;
- current user settings;
- an Extension policy object;
- an imported or caller-supplied policy verdict/digest.

M2.9.4 defines `policy_digest` as binding the Host Catalog and Settings Snapshot. If the policy snapshot cannot be verified, the evaluation follows the built-in `host.system.policy_unavailable.v1` fail-closed rule: the unavailable `policy_digest` and `policy_binding_digest` are omitted, not replaced with empty strings, nulls or placeholder digests. The `policy_version` then represents the built-in fail-closed rule semantics as defined by the owning contract; it does not prove a usable catalog snapshot existed.

### 4.3 Snapshot availability is not established by a digest

A recorded digest is a binding claim within the Host-authored evaluation record. It is not proof that the original catalog/settings bytes remain available for independent byte-level re-verification.

The reviewed documents do not establish a complete Evidence-facing snapshot repository, exact immutable byte retrieval API, retention/tombstone policy, or proof that all historical package/settings assets remain available. Therefore:

- a metadata-level reference check may only compare authoritative values where the exact owning contract and read capability are approved;
- byte-level digest verification requires the exact historical bytes and Host recomputation under the exact approved representation;
- if those bytes are unavailable, the snapshot cannot be independently byte-verified; remain unverified for that check;
- never substitute a current catalog/settings snapshot or reconstruct old bytes from a digest.

No policy snapshot storage mechanism, persistence field, table, migration or retention period is introduced here.

## 5. Digest and representation boundaries

### 5.1 Digest taxonomy

The following digest families remain distinct:

- `request_digest`: Task Revision canonical request digest;
- `policy_digest`: exact Host Policy Catalog + Settings Snapshot digest;
- `effective_parameters_digest`: Host-normalized effective parameters;
- `resource_digest`: Host-resolved resource identity/scope;
- `policy_binding_digest`: aggregate evaluation binding digest;
- `authorization_task_digest`: later authorization object digest under M2.7.2/M2.9.5;
- Evidence `evidence_digest` and physical `content_digest`: Evidence-domain metadata/content digest concepts;
- Result `payload_digest` and `result_digest`: Result-domain raw and normalized representation digests.

Equal string values do not prove equal objects, bytes, canonicalization, normalization stage, algorithm, version or trust boundary.

### 5.2 Canonicalization

RFC 8785/JCS is not a universal Evidence digest rule. It applies only where the exact owning domain object contract defines the canonical JSON serialization, version and included-field boundary. The Host must compute from the authoritative object; caller-supplied canonical bytes or digest claims are not authoritative.

If the exact algorithm, canonicalization version, encoding, schema version, field set or normalization stage is unknown/unsupported, the comparison remains unverified. No fallback canonicalizer, implicit normalization or cross-domain digest comparison is permitted.

### 5.3 Privacy boundary

The existing policy event v2 contract restricts `resource_summary` to `root_id`, `resource_type`, `object_kind` and `resolver_version`. Policy events must not disclose display paths, absolute/relative paths, filenames, file contents, commands, raw effective parameters, environment variables, credentials or Extension/ChatGPT policy verdict content.

Digest fields do not authorize retention of their input objects. This record does not approve storing full task bodies, settings files, catalog copies, resource contents or other raw data as Evidence.

## 6. Historical policy event compatibility

M2.9.6.2 retains exact v1 validators for historical policy events while new writes use v2. A historical v1 payload must be interpreted only under its exact v1 schema and owning semantics. It must not be filled with missing v2 fields, upgraded in place or treated as if it carried v2 snapshot bindings.

| Historical condition | Classification | Permitted handling | Policy Evidence consequence |
|---|---|---|---|
| Exact v2 evaluation and its required authoritative references resolve | V2-INTERPRETABLE | Evaluate only approved reference/consistency predicates against the exact v2 contract | Candidate for future approved profile; no current admission |
| Exact v1 event validates under retained v1 validator | V1-HISTORICAL-ONLY | Preserve and interpret only the facts actually defined by v1 | Cannot satisfy v2-only digest/resource/snapshot predicates by inference; remains unverified for those predicates |
| Event version unknown or unsupported | VERSION-UNKNOWN | Do not select a nearby validator or current schema | Unverified |
| v2 conditional field omitted because the source fact was unavailable (for example policy snapshot unavailable) | CONDITIONALLY-INCOMPLETE | Preserve the exact omission semantics; do not fabricate placeholder values | Unverified for checks requiring the omitted input |
| Event/evaluation reference missing, unavailable, deleted or ambiguous | AUTHORITY-UNRESOLVED | Do not select latest/first or infer from projection | Unverified |
| Evaluation's task/revision/request digest contradicts the authoritative immutable Task Revision | AUTHORITATIVE-CONFLICT | Apply only an exact owner-defined contradiction predicate; preserve both records | May be definitive mismatch only if the owning contract defines it; otherwise unverified |
| Evaluation refers to a catalog/settings snapshot whose exact historical bytes cannot be retrieved | SNAPSHOT-BYTES-UNAVAILABLE | Do not use current snapshot or reconstruct from digest | No byte-level snapshot verification; unverified |
| Policy events disagree on evaluation_id, policy_id or reason_code | CROSS-EVENT-CONFLICT | Do not merge records or select one by recency | Unverified unless an exact event contract defines a definitive contradiction |
| Only task projection or current policy result is available | DERIVED/CURRENT-ONLY | Projection is not the authoritative evaluation event; current result is not historical result | Cannot pass |
| Only Extension, DOM, imported or caller claim is available | UNTRUSTED-CLAIM-ONLY | Do not treat it as Host evaluation | Cannot pass; admission remains rejected |

The v1/v2 event schema distinction is not an Evidence Record format version. This matrix adds no new historical decoder or compatibility identifier.

## 7. Candidate policy predicates — disposition only

AUTH-30.6's PL-SEM-1..3 remain candidate semantics, not an executable profile:

| Candidate | Required authority | Pass boundary | Missing/unavailable/ambiguous |
|---|---|---|---|
| PL-SEM-1 — evaluation identity resolution | One exact Host-authored evaluation under its owning identity/read contract | Exactly one evaluation resolves; no inference from policy_id/version/digest/decision text | Unverified |
| PL-SEM-2 — snapshot binding | Exact immutable policy/catalog/settings snapshot identity/version/digest bound to that evaluation | Evaluation binding and exact snapshot agree under the owning contract | Unverified; no current snapshot substitution |
| PL-SEM-3 — policy metadata consistency | Exact Host evaluation and its bound catalog snapshot; exact compared fields and representation | Only explicitly approved values are compared under exact contract versions | Unverified for missing fields or unknown representation |

Additional limits:

- no re-evaluation of current policy during historical verification;
- no inference that catalog membership proves an evaluation occurred;
- no inference that `allow_candidate` means authorization, token issuance or execution permission;
- no inference that `deny` or `allow_candidate` is an Evidence verifier's independent verdict;
- no `not_applicable` eligibility is granted;
- no status promotion occurs merely because an evaluation event resolves.

A future `verified` result would mean only that all checks in a separately approved Policy Evidence profile passed against the exact Host-authoritative inputs. It would not establish that the policy decision was correct in a general/legal sense, that the action was authorized, or that execution occurred.

## 8. Evidence admission and read-side gates

| Gate | Current disposition | What this record closes | What remains required |
|---|---|---|---|
| Evaluation identity semantics | DESIGN-SEMANTICALLY CLOSED | Host `evaluation_id` + exact `policy.evaluated@2` fact | Evidence-facing exact lookup API/Port and runtime proof |
| Task/revision binding | DESIGN-SEMANTICALLY CLOSED | Exact event `task_id + request_revision` and Host Task Revision binding | Same-snapshot reader integration proof |
| Policy snapshot identity/version binding | DESIGN-SEMANTICALLY CLOSED | Exact evaluation-bound `policy_version` and conditional `policy_digest` | Exact historical catalog/settings bytes, immutable retrieval and retention contract |
| Cross-event relationship | DESIGN-SEMANTICALLY CLOSED | Decision events reference the same evaluation and atomic transaction is required by design | Runtime event/UoW adapter evidence |
| Digest family separation | CLOSED | No implicit equality or cross-domain digest use | Exact per-check representation approval before implementation |
| Historical v1/v2 handling | SEMANTIC MATRIX CLOSED | Exact-version validation; no v1-to-v2 coercion | Any positive legacy predicate requires separate evidence-backed approval |
| Policy Evidence producer/source admission | BLOCKED | No source pair admitted by this review | Explicit owner-approved producer/source decision |
| Evidence-to-evaluation event mapping | BLOCKED | No new mapping inferred | Owning Evidence/Event contract approval |
| Physical Evidence association | BLOCKED | No `evaluation_id` or task/revision tuple added to Evidence | Separate approved association representation |
| Repository/read API and uniqueness | BLOCKED | Required semantics identified | Exact lookup capability, deterministic uniqueness/missing behavior, RO-UoW enlistment and adapter proof |
| Snapshot retention/tombstone | BLOCKED | No current-snapshot fallback | Owner-approved historical retention and unavailable/deleted behavior |
| Profile/Check IDs and versions | NONE ALLOCATED | No identifiers inferred | Separate allocation after all predicates, inputs, admission and fixtures close |

The existing Evidence contract remains metadata-only, with `storage_ref=NULL` and `evidence.registered@1` retaining exactly `evidence_type`, `source_type`, `evidence_digest`. This record does not extend that payload or admit a policy Evidence source.

## 9. Required future owner evidence

Before Policy Evidence admission or profile allocation can be reconsidered, the owning parties must provide:

1. Explicit permitted Policy Evidence producer/source pair(s), or an explicit no-admission decision.
2. Exact owning event-to-Evidence mapping, including whether and how the evaluation is referenced without inventing a manifest field.
3. Exact evaluation lookup key and repository/read capability, including missing, duplicate, conflict and deletion behavior.
4. Evidence that the lookup is enlisted in the approved single ReadOnlyUnitOfWork and stable snapshot; no out-of-band connection or projection fallback.
5. Exact immutable catalog/settings snapshot identity, historical byte retrieval mechanism, retention and tombstone behavior.
6. Exact policy snapshot digest input/serialization contract and evidence of Host recomputation from the historical bytes for any byte-level check.
7. Exact decision/reason/resource/parameter fields that a future profile is allowed to compare, with exact owning schema versions.
8. Positive, negative and boundary fixtures, including v1 historical, v2 complete, POLICY_UNAVAILABLE, unavailable snapshot bytes, conflicting events, wrong task revision, duplicate evaluation lookup and projection-only cases.
9. Separate approval of the Policy Evidence profile, Check IDs, immutable versions, append-only verification facts and status projection semantics.

No Owner response, implementation evidence or positive source permission is fabricated here.

## 10. Explicit non-authorization

This document does not:

- admit any Policy Evidence producer or `source_type`;
- approve catalog-level policy-definition Evidence;
- add `evaluation_id`, `policy_id`, `policy_version`, `policy_digest`, `request_revision` or any other field to Evidence metadata/manifest/physical schema;
- create an Evidence-to-policy-event association tuple or registration mapping;
- create a policy evaluation repository method, Port, API, SQL query, table, event, payload, schema, enum or ReasonCode;
- introduce a policy snapshot storage/retention mechanism or migration;
- allocate Evidence format, Profile, Check, verifier or compatibility identifiers/versions;
- re-run policy evaluation during verification or replace historical outcomes with current policy;
- authorize content ingestion, binary storage, file reads, network access or raw policy/task/settings retention as Evidence;
- authorize tests, runtime implementation, production side effects, Executor activation, PR readiness change or PR merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 11. Gate result and next dependency

- Policy evaluation identity and event authority: **DESIGN SEMANTICS CLOSED**.
- Exact Task Revision binding: **DESIGN SEMANTICS CLOSED**.
- Exact policy/catalog/settings snapshot binding: **DESIGN SEMANTICS CLOSED; HISTORICAL BYTES/RETENTION OPEN**.
- Policy v1/v2 historical event interpretation: **CONSERVATIVE MATRIX CLOSED; NO VERSION COERCION**.
- Policy Evidence source/producer admission: **BLOCKED**.
- Evidence association and lookup/read contract: **BLOCKED**.
- Snapshot retention/tombstone: **BLOCKED**.
- Profile/Check IDs and versions: **NONE ALLOCATED**.
- Policy Evidence verification implementation: **BLOCKED**.

The next dependency is owner-backed closure of Policy Evidence producer/source admission and the exact Evidence-to-evaluation read/association contract, followed by historical snapshot availability/retention evidence. These gates must not be bypassed by treating the existence of a Host policy event as Evidence registration permission.

---

Documentation-only authority and snapshot-binding reconciliation. No runtime or merge authorization is granted.
