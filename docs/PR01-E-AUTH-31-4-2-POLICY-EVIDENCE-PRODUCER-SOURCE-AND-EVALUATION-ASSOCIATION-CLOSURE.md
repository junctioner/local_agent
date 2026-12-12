# PR01-E AUTH-31.4.2 — Policy Evidence Producer/Source Admission and Evaluation Association Closure

- Workstream: WP01 / PR01-E
- Status: current source and association dispositions reconciled; no Policy Evidence source pair or physical association admitted
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-28.2; AUTH-30.2; AUTH-30.3; AUTH-30.4; AUTH-31.4.1
- Scope: EvidenceType `policy`; Host policy evaluation and decision events
- Change class: documentation-only source/producer and association disposition closure
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and decision

This record closes the current Policy Evidence source and association disposition by reconciling the approved source matrix, association matrix, policy Evidence semantic decisions, exact evaluation authority and event contracts.

**Decision: retain the existing fail-closed matrix. No Policy Evidence producer/source pair is admitted at this stage. No physical Evidence association tuple or event-to-manifest mapping is admitted.**

This is a positive closure of the current disposition, not a positive admission of a source. The Host Policy Engine is the authoritative producer of policy evaluation facts under M2.9.4, but that fact alone does not make it an admitted Evidence producer. The current source/producer contract does not yet establish the Evidence registration boundary, provenance observation, registration mapping and Evidence-to-evaluation linkage.

The following decisions are normative for the current design:

1. All seven existing Evidence `source_type` values remain rejected for EvidenceType `policy`.
2. Host-authored `policy.evaluated@2` is the canonical evaluation fact for any future task-evaluation-scoped Policy Evidence contract. It is not itself an Evidence registration event.
3. `policy.denied@2` and `policy.candidate_eligible@2` are same-evaluation decision references. They may support consistency review only through their exact shared `evaluation_id` and owning event contract; they do not independently create Evidence or a separate producer/source pair.
4. No `evaluation_id`, `task_id`, `request_revision`, `policy_id`, policy version, or digest field is added to the Evidence manifest or physical Evidence row.
5. No event-envelope association propagates to the Evidence manifest. Policy event `task_id + request_revision` remains event/task-domain binding, not an admitted Evidence association tuple.
6. Catalog-level policy-definition Evidence is out of scope. It requires a separate use-case definition and approval if ever proposed.
7. Existing Evidence registration contract remains unchanged: `evidence.registered@1` payload is exactly `evidence_type`, `source_type`, `evidence_digest`; Evidence remains metadata-only with `storage_ref=NULL`.

**Gate result:** current source and association disposition CLOSED AS REJECTED / NOT ADMITTED; positive Policy Evidence registration and verification remain BLOCKED.

## 2. Authority reviewed

| Source | Normative contribution | Limitation |
|---|---|---|
| `docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md` | Current EvidenceType × source_type matrix; all policy pairs rejected; A30.2-02 preserves rejection pending exact producer contract and matrix revision | Does not define a Policy Evidence producer or grant admission |
| `docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md` | Policy has no per-type task/attempt/result physical association; semantic evaluation resolution does not create a manifest tuple | Does not supply Evidence-to-evaluation mapping |
| `docs/PR01-E-AUTH-28-2-POLICY-EVIDENCE-VERIFICATION-APPROVAL-PACKET.md` | A28.2-01..08: exact immutable evaluation reference; no re-evaluation; exact task/revision binding where task-scoped; no invented tuple | Semantic requirements only; no source or association admission |
| `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | Host evaluation is candidate authority; Host-generated record/event does not automatically become an Evidence producer | Producer, lookup, retention and mapping unresolved |
| `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | Policy semantic predicates are candidates only; source/association/profile remain blocked | No executable check or status promotion |
| `docs/PR01-E-AUTH-31-4-1-POLICY-EVALUATION-AUTHORITY-AND-SNAPSHOT-BINDING-CLOSURE.md` | Exact Host evaluation, Task Revision and historical snapshot binding semantics | Does not admit Evidence source or association |
| `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` | Host-authored policy event producer, event associations and event semantics | Event catalog membership does not authorize Evidence registration |
| `docs/M2.9.4-HOST-INDEPENDENT-POLICY-EVALUATION-DESIGN.md` | Host PolicyEvaluator and immutable evaluation snapshot; Host-generated evaluation ID; atomic policy event transaction | Policy evaluation design is not an Evidence producer/registration contract |
| `docs/M2.9.6.2-POLICY-EVALUATION-AUDIT-PAYLOAD-CONTRACT.md` | Strict v2 policy event payloads and cross-event evaluation binding | Payload schema does not create Evidence mapping |

## 3. Source/producer disposition

### 3.1 Current source matrix

The seven Evidence `source_type` enum values remain distinct provenance categories. None is a blanket allowlist across EvidenceTypes.

| EvidenceType = policy | Current disposition | Reason |
|---|---|---|
| `native_host` | **REJECT / NOT ADMITTED** | Host policy event authority exists, but exact Evidence producer/registration boundary and provenance contract are not approved |
| `firefox_extension` | **REJECT** | Extension report cannot establish Host policy evaluation or decision |
| `user_interaction` | **REJECT** | User interaction is not a Host policy evaluation fact |
| `executor_observation` | **REJECT** | Executor observation is not the producer of the Host policy evaluation decision |
| `imported` | **REJECT** | Imported policy verdicts, records and digests do not establish Host origin or historical evaluation authority |
| `mock` | **REJECT** | No approved Host Mock policy-evaluation producer contract or registry exists |
| `chatgpt_dom` | **REJECT** | DOM content is untrusted input and cannot author Host policy facts |

This table preserves the AUTH-30.2 matrix exactly. In particular, `native_host` is not admitted merely because the policy evaluator is Host-owned. The launch special case `launch × native_host × execution.start_failed@1` is unrelated and must not be generalized to Policy Evidence.

### 3.2 Candidate producer boundary — not an admission

For future consideration only, the domain authority candidate is the Host PolicyEvaluator operating on Host-owned inputs and emitting the immutable evaluation record represented by `policy.evaluated@2`.

The producer would need to be established by an exact owner-backed contract identifying:

- the Host component/role that authors the evaluation;
- the exact event writer and authoritative record boundary;
- how the producer's identity is observed and persisted by Host rather than asserted by a caller;
- the exact transaction in which the evaluation event and associated policy decision event are committed;
- the Evidence registration trigger and exact linkage from that registration to the evaluation;
- duplicate, retry, failure, rollback and conflicting-record behavior;
- the immutable record lookup and historical retention/tombstone contract.

M2.9.4 describes the evaluator as a pure function over Host-owned inputs and specifies Host-generated evaluation identity. That supports the authority of the policy evaluation fact, but it does not supply the separate Evidence producer/registration contract listed above.

No individual or team owner identity is known from the reviewed artifacts. No owner declaration or capability attestation is fabricated.

### 3.3 Rejected producer inferences

The following do not qualify as a Policy Evidence producer contract:

- an event catalog row naming Host as the authoritative producer;
- an existing Host-generated `evaluation_id`;
- `policy.evaluated@2` being committed in an atomic UoW;
- `policy.denied@2` or `policy.candidate_eligible@2` existing;
- `source_type=native_host` supplied in Evidence metadata;
- a policy version, digest, decision, reason code or resource summary copied into metadata;
- an Extension, ChatGPT DOM, caller, Executor or imported statement that a policy evaluation occurred;
- a current policy evaluation used to reconstruct an earlier evaluation.

The Host event establishes the policy fact under its event contract. It does not independently establish that an Evidence item was registered, that a particular Evidence item refers to that event, or that the Evidence source pair is admitted.

## 4. Evaluation event mapping disposition

### 4.1 Canonical evaluation fact

For any future task-evaluation-scoped Policy Evidence use case, the authoritative target remains one exact Host-authored `policy.evaluated@2` fact identified by its Host-generated opaque `evaluation_id`.

Its event envelope binds `task_id + request_revision`. Its payload binds the exact policy identity, request digest, policy version, decision/risk/confirmation/blocker fields and applicable conditional digest/resource summary under the v2 contract.

This is a semantic target only. No Evidence-to-event mapping is approved.

### 4.2 Decision events

| Event | Existing event meaning | Policy Evidence disposition |
|---|---|---|
| `policy.evaluated@2` | Complete immutable evaluation snapshot/fact | Canonical evaluation authority candidate; not an Evidence registration event |
| `policy.denied@2` | Deny decision referencing the same evaluation | Supporting decision reference only; not a separate evaluation identity or Evidence source |
| `policy.candidate_eligible@2` | Candidate eligibility referencing the same evaluation; not authorization | Supporting decision reference only; not a separate evaluation identity or Evidence source |

For a future cross-event consistency check, all participating events must resolve to the same exact `evaluation_id`; their `policy_id` and `reason_code` must agree as required by the v2 owning contract. The candidate event's `allow_candidate=true`, `policy_binding_digest` and fixed execution blockers remain decision-event facts, not authorization or execution evidence.

The three policy events and `task.state_changed` / task projection are specified to commit in one UoW/SQLite transaction. This atomicity does not make the events Evidence records and does not grant an Evidence registration mapping.

### 4.3 Evidence registration mapping

No mapping is currently admitted between:

- `evidence.registered@1` and `policy.evaluated@2`;
- `evidence.registered@1` and `policy.denied@2`;
- `evidence.registered@1` and `policy.candidate_eligible@2`.

The existing `evidence.registered@1` payload has no `evaluation_id`, task/revision or policy fields. This review does not add them. It also does not assume that a separate event envelope, transaction membership or matching timestamp can supply an association that the owning Evidence contract has not authorized.

Therefore the exact Evidence-to-evaluation linkage is **UNRESOLVED / BLOCKED**.

## 5. Physical association disposition

### 5.1 Existing policy association matrix

| EvidenceType = policy | task_id | execution_attempt_id | result_id | evaluation_id |
|---|---|---|---|---|
| Current physical Evidence manifest | Not admitted | Not admitted | Not admitted | Not admitted |

The `evaluation_id` column is shown to make the decision explicit; it is not an existing universal Evidence association field.

AUTH-30.3's approved A30.3-02 decision remains binding: resolve the exact evaluation semantically for evaluation-scoped use cases; the physical association remains owned by the event/domain contract. It does not approve an `evaluation_id` or `task_id` manifest field.

### 5.2 Event envelope is not Evidence manifest

The following identities remain in their own domains:

- policy event envelope: `task_id + request_revision`;
- policy evaluation identity: `evaluation_id`;
- policy rule identity: `policy_id`;
- Evidence registration identity: `evidence_id`;
- Evidence metadata: `evidence_type + source_type + evidence_digest`;
- physical Evidence associations: only tuples explicitly admitted by AUTH-30.3 and the exact owning contract.

No identity is copied from one domain to another by naming similarity, event co-location, shared transaction, equal digest, timestamp proximity or policy decision semantics.

The exact Task Revision binding closed by AUTH-31.3.2 and AUTH-31.4.1 remains a property of the Host evaluation. It does not authorize a physical Evidence `task_id + request_revision` tuple.

### 5.3 Cardinality and lookup

Because no Evidence-to-evaluation mapping or physical association is admitted, this review does not define:

- one-to-one or one-to-many Evidence/evaluation cardinality;
- an Evidence registration event that names an evaluation;
- an evaluation lookup API or repository method;
- a unique index or lookup key for Evidence association;
- a fallback based on task/revision, policy digest, decision or time;
- a projection-based substitute for authoritative event lookup.

Any future lookup must resolve one exact immutable evaluation under its owning contract and approved ReadOnlyUnitOfWork. Missing, duplicate, ambiguous, unavailable, deleted or unsupported records must not be resolved by choosing latest/first or using a projection/current policy fallback.

## 6. Catalog-level policy Evidence

Catalog-level policy-definition Evidence is **OUT OF SCOPE** for this closure.

A policy definition/catalog snapshot is not a task evaluation. It has no implied `evaluation_id`, task/revision binding or decision event. It would require a separate use-case definition covering:

- exact object being represented (rule, full catalog, settings snapshot or combined package);
- Host producer and packaging authority;
- immutable identity/version and exact byte representation;
- policy/catalog/settings digest input and recomputation;
- privacy boundary and prohibited settings/secrets;
- retention, historical retrieval and tombstone behavior;
- Evidence source admission and registration mapping;
- physical association disposition (including an explicit taskless/global scope decision, if proposed);
- positive, negative and boundary fixtures.

No catalog-level Evidence source or taskless/global association is admitted here.

## 7. Required owner evidence before reconsideration

A future source/association admission request must provide all of the following:

1. **Producer declaration:** exact Host PolicyEvaluator producer/component and owner role, with evidence of the producer boundary.
2. **Host provenance:** how the Host itself records that the evaluation fact was authored by that producer; no caller/source-label assertion.
3. **Event contract:** exact `policy.evaluated@2` contract and, where relevant, matching decision-event contract/version.
4. **Registration boundary:** exact condition under which an Evidence record is created, including whether registration is automatic or separately triggered and how failures/rollback behave.
5. **Event-to-Evidence mapping:** exact mapping from Evidence identity to one evaluation fact, without changing `evidence.registered@1` payload unless a separately approved contract revision explicitly authorizes it.
6. **Association decision:** explicit physical tuple (or explicit no-tuple semantic lookup design), ownership, cardinality, same-task/revision rules and forbidden combinations.
7. **Read capability:** exact immutable evaluation lookup, deterministic uniqueness/missing/conflict behavior, and enlistment in the same approved read-only snapshot where required.
8. **Lifecycle:** retention/tombstone and historical snapshot availability for evaluation and policy/catalog/settings facts.
9. **Privacy:** proof that no raw paths, file contents, task parameters, settings secrets, credentials or prohibited resource data are copied into Evidence.
10. **Fixtures:** positive, negative and boundary fixtures for every proposed source/association combination, including duplicate evaluation, wrong task/revision, mismatched event IDs, missing registration mapping, rollback, unavailable snapshot and imported/DOM spoof cases.
11. **Matrix revision approval:** explicit owner decision updating AUTH-30.2 and AUTH-30.3; this document alone cannot revise those matrices.

No positive owner evidence, producer attestation, source permission or association mapping is claimed to exist.

## 8. Required negative and boundary fixture baseline

The following fixture expectations preserve the current rejection boundary. They are design expectations, not implemented tests.

| Fixture | Attempt / condition | Required disposition |
|---|---|---|
| POL-SRC-N01 | `policy × native_host` registration using only an existing `policy.evaluated@2` event | Reject source pair; event existence is not admission |
| POL-SRC-N02 | `policy × firefox_extension` with Extension-supplied `evaluation_id` | Reject |
| POL-SRC-N03 | `policy × user_interaction` claiming user approved a policy decision | Reject |
| POL-SRC-N04 | `policy × executor_observation` claiming policy allowed an action | Reject |
| POL-SRC-N05 | `policy × imported` with copied Host event JSON and matching digest string | Reject; imported content is not Host-authored |
| POL-SRC-N06 | `policy × mock` with `mock_only` marker or scenario label | Reject absent separate Host Mock producer contract |
| POL-SRC-N07 | `policy × chatgpt_dom` with visible `allow_candidate` or `deny` text | Reject |
| POL-MAP-N01 | `evidence.registered@1` exists but no owning mapping to a policy evaluation | No evaluation association; no verification pass |
| POL-MAP-N02 | Policy event exists but no Evidence registration record exists | No Evidence object is created by inference |
| POL-MAP-N03 | Decision event has a different `evaluation_id` from the evaluation record | Cross-event conflict; unverified |
| POL-MAP-N04 | `policy.denied@2` or `policy.candidate_eligible@2` presented without its matching `policy.evaluated@2` | No standalone evaluation authority; unverified |
| POL-ASSOC-N01 | Attempt to add `evaluation_id` to Evidence manifest | Reject as unapproved tuple/field |
| POL-ASSOC-N02 | Attempt to copy event `task_id + request_revision` into Evidence manifest | Reject as unapproved physical association |
| POL-ASSOC-N03 | Attempt to infer evaluation from `policy_id`, version, digest, reason code or decision | Reject; identity is ambiguous |
| POL-ASSOC-B01 | Exact evaluation exists but historical snapshot bytes are unavailable | Source/association remains unadmitted; no byte-level verification |
| POL-ASSOC-B02 | Multiple evaluations match a task/revision without an approved exact lookup key | Ambiguous; no first/latest selection |
| POL-ASSOC-B03 | Catalog-level policy definition is offered as task-scoped Policy Evidence | Out of scope; separate approval required |
| POL-ASSOC-B04 | Current policy evaluation differs from historical event | Preserve historical record; no re-evaluation substitution |

A24-12 fixture requirements remain mandatory for any future positive admission. The negative fixtures do not create or imply an allowlist.

## 9. Gate matrix

| Gate | Disposition | Closure statement |
|---|---|---|
| Existing Policy Evidence source matrix | CLOSED — ALL REJECTED | All seven source pairs remain rejected under AUTH-30.2 |
| Candidate Host producer identity | SEMANTIC CANDIDATE ONLY | Host PolicyEvaluator authors policy facts; Evidence producer/registration contract not established |
| `policy.evaluated@2` event authority | CLOSED AT EVENT-DOMAIN LEVEL | Exact Host evaluation fact is authoritative under its event contract |
| `policy.denied@2` / `policy.candidate_eligible@2` | CLOSED AT EVENT-DOMAIN LEVEL | Same-evaluation decision references; not Evidence producers |
| Evidence registration event mapping | BLOCKED | No admitted mapping from `evidence.registered@1` to policy events |
| Physical Evidence association | CLOSED — NONE ADMITTED | No task/attempt/result/evaluation tuple for Policy Evidence |
| Semantic evaluation resolution | SEMANTICS CLOSED; LOOKUP BLOCKED | Exact evaluation required for future task-scoped use; no Evidence link/read API |
| Catalog-level Policy Evidence | OUT OF SCOPE | Requires separate approval |
| Owner-backed producer attestation | NOT RECEIVED / NOT ESTABLISHED | No owner evidence fabricated |
| Positive source/association fixtures | NOT AUTHORIZED | Cannot be treated as admission evidence |
| Profile/Check IDs and versions | NONE ALLOCATED | Source and association gates must close first |
| Policy Evidence registration/verification implementation | BLOCKED | No runtime or implementation authorization |

## 10. Explicit non-authorization

This record does not:

- admit `policy × native_host` or any other Policy Evidence source pair;
- create a Policy Evidence producer, registration trigger or Host provenance attestation;
- add `evaluation_id`, `task_id`, `request_revision`, `policy_id`, `policy_version` or any digest to Evidence manifest/physical schema;
- create an Evidence-to-policy-event association tuple or event-to-manifest mapping;
- change `evidence.registered@1` payload or Evidence source/type enums;
- define a policy evaluation repository, lookup API, Port, SQL query, unique index or read-side implementation;
- create catalog-level policy-definition Evidence;
- allocate Evidence format, Profile, Check, verifier or compatibility identifiers/versions;
- authorize tests, runtime implementation, storage, file/network access, Executor activation, PR readiness change or PR merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 11. Next dependency

The current source and association disposition is closed conservatively: all Policy Evidence source pairs remain rejected and no physical association is admitted.

The next work item should not invent an Evidence source or tuple. It should obtain the exact owner-backed Policy Evidence producer/registration contract and historical evaluation read capability, then prepare a separate explicit AUTH-30.2/AUTH-30.3 matrix revision only if the evidence supports a positive admission. If no such producer/registration contract exists, record an explicit no-admission outcome and keep Policy Evidence blocked.

---

Documentation-only source/producer and association disposition closure. No runtime or merge authorization is granted.
