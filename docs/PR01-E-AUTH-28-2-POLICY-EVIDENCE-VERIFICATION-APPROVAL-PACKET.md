# PR01-E AUTH-28.2 — EvidenceType policy Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28.2-01 through A28.2-08 approved; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: existing EvidenceType `policy` only
- Implementation: not authorized
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose and decision boundary

This packet defines owner-review questions for verification of EvidenceType `policy`. It separates the identity and integrity of a Host policy-evaluation fact from the policy decision recorded by that fact, and separates both from authorization and execution.

This packet does not approve or create a profile identifier/version, check identifier, manifest field, Evidence association tuple, source allowlist, event payload, schema, enum, ReasonCode, DDL, migration, storage mechanism or runtime behavior. Candidate checks below are not active and must not affect a live verification status.

## 2. Binding authority

The following approved decisions remain binding:

1. AUTH-24-06: verification requirements are per EvidenceType; there is no universal `evidence_v1`.
2. AUTH-24-10/-11: Evidence remains metadata-only; `evidence.storage_ref=NULL`; `evidence.registered@1` retains exactly `evidence_type`, `source_type`, `evidence_digest`.
3. AUTH-24-12: each subsequently approved source/association combination requires positive, negative and boundary fixtures.
4. AUTH-25-01 through AUTH-25-07: unapproved association tuples fail closed; association semantics come from owning contracts; no inferred propagation.
5. AUTH-26-01 through AUTH-26-08: status is a projection over append-only verification facts; default is `unverified`; `verified` requires all checks in an approved per-type profile to pass on authoritative inputs; `failed` requires definitive failure; `not_applicable` requires explicit per-type approval; re-verification is versioned and append-only.
6. AUTH-27-01 through AUTH-27-08: per-type requirements remain independent; metadata-only completion is possible only if a later approved profile precisely defines it; provenance is separate from verification status; no current EvidenceType has `not_applicable` eligibility; profile assignment follows requirements approval; fixtures are mandatory; no binary Evidence storage.
7. AUTH-28.1 decisions apply only to EvidenceType `request`; they do not automatically define policy verification.

Relevant existing authority:
- M2.7.3 lists Host-authored `policy.evaluated`, `policy.denied` and `policy.candidate_eligible` facts. `policy.evaluated` freezes an evaluation snapshot and is associated with `task_id` and `request_revision`; its described payload includes `evaluation_id`, `policy_id`, `reason_code`, `request_digest`, `policy_version`, `risk_level`, `decision`, `confirmation_level`, `execution_blockers`, and conditionally available digests/resource summary.
- M2.10.10 WP05 describes a Host Policy Catalog as packaged, read-only, versioned and immutable; PolicyEvaluator as a pure function over Host-owned inputs; and Host policy evaluation as distinct from Extension-provided policy claims. It states that `allow_candidate` is only eligibility for a future authorization flow and `execution_allowed` remains false.
- M2.7.3 event contracts are authority, not permission for this packet to expand or alter their payloads.
- WP07 Result verification profiles/checks are Result-specific and are not reusable as policy Evidence profiles.

## 3. Proposed semantic scope of policy Evidence

**Recommendation:** treat policy Evidence as metadata that identifies and describes a particular Host-authored policy evaluation fact or immutable evaluation snapshot. Verification may establish the integrity of the reference and consistency with authoritative Host policy-evaluation records, but must not independently turn the Evidence record into a new policy decision.

Keep these concepts separate:

1. **Policy definition/catalog:** the Host-packaged policy rules and their immutable version/digest.
2. **Policy evaluation snapshot/fact:** one Host evaluation for a specific task revision, using the applicable policy/catalog and other authoritative inputs.
3. **Policy Evidence registration:** metadata-only Evidence that references or describes the evaluation; it is not the evaluation itself.
4. **Authorization decision/workflow:** a separate process with its own challenge, confirmation, credential and lifecycle contracts.
5. **Execution observation:** a later, separately controlled event; a policy candidate decision does not prove launch or execution.

The owner must decide whether policy Evidence is intended to verify:
- reference integrity to a Host evaluation fact only;
- reference integrity plus consistency of selected decision metadata against that fact;
- policy catalog/version/digest binding as part of the same contract; or
- a broader re-evaluation of the policy decision.

The last option is not recommended for this packet: re-evaluation is a separate operation with potentially changed inputs and must not be conflated with verification of a historical immutable evaluation.

## 4. Candidate verification checks and authoritative inputs

All checks are proposals, not approved checks.

| Candidate | Candidate predicate | Required authoritative input | If input is absent/unavailable |
|---|---|---|---|
| E28-PL-01 Metadata shape | Evidence metadata conforms to the already approved Evidence contract | Host-parsed metadata and exact approved Evidence schema/version | No status upgrade; malformed input handled only by its owning boundary |
| E28-PL-02 Evaluation reference | Referenced evaluation resolves to one immutable Host-authored evaluation fact/snapshot | Authoritative policy evaluation repository/event record | Remain unverified; missing/ambiguous reference is not silently inferred |
| E28-PL-03 Task revision binding | Evaluation belongs to the exact task revision claimed by the Evidence, if such association is permitted | Owning Evidence association contract plus authoritative evaluation/task revision records | No verification if tuple or lookup contract is not approved |
| E28-PL-04 Decision consistency | Any decision metadata represented by Evidence matches the authoritative evaluation fact | Host-authored evaluation record and exact owning contract for compared values | Missing fields or unavailable authority do not pass |
| E28-PL-05 Policy identity/version | Policy identifier and version correspond to the catalog/rules actually used for that evaluation | Host policy catalog registry/snapshot and authoritative evaluation binding | Unknown or unavailable catalog version remains unverified; no fallback |
| E28-PL-06 Policy digest binding | Recorded digest matches the authoritative digest for the exact immutable policy snapshot | Host-verified catalog/snapshot digest record and approved digest semantics | Caller-supplied digest is insufficient; no byte-level claim without Host access to actual bytes |
| E28-PL-07 Evaluation-input binding | Request/task digest and any resource/parameter/binding digests match the exact evaluation snapshot where those facts are present and contractually required | Host task revision, policy evaluation snapshot, resource resolver and normalized-parameter records | Do not reconstruct missing inputs or infer a successful binding |
| E28-PL-08 Provenance observation | Record whether the source fact was actually observed from the Host policy engine | Host-observed producer/context and approved source contract | Source labels and external claims do not establish Host provenance |

No check is approved by appearing in this table. Exact predicates, input repositories, version semantics, identifiers and failure outcomes must be separately closed before any profile can be assigned.

## 5. Authority and non-inference

### 5.1 Potentially authoritative

Subject to the owning contracts, candidate authority sources are:
- Host-authored policy evaluation event/record for the exact evaluation;
- immutable Host task revision and its authoritative request digest;
- Host-packaged Policy Catalog and the exact catalog/policy version used;
- Host-generated normalized effective-parameter snapshot/digest, when available;
- Host ResourceResolver identity facts and resource digest/summary, when available;
- Host session/installation context only where an existing owning contract explicitly binds it.

The following are not authoritative by themselves:
- Extension/ChatGPT DOM claims such as `allow_candidate`, `deny`, `policy_version`, `policy_digest`, risk, resource scope or `execution_allowed`;
- imported or caller-supplied policy verdicts, reason codes, version labels or digests;
- a digest string without the authoritative snapshot and approved digest semantics;
- a policy catalog file that was not the exact catalog snapshot used for the evaluation;
- a fresh policy evaluation performed later with different task, settings, resource or parameter inputs.

### 5.2 Prohibited inferences

A policy Evidence status, including `verified`, must not imply:
- that the recorded policy decision was correct in a general or legal sense;
- user acknowledgement, confirmation or authorization;
- token issuance, validity or consumption;
- permission to start or enable an Executor;
- process launch, runtime observation, result correctness or task completion;
- trustworthiness of a caller, Extension, imported source or external author;
- that a historical evaluation can be replaced by a later re-evaluation.

In particular, `allow_candidate` means only eligibility to enter a future authorization process under the existing policy contract. It is not authorization and is not execution permission. A `deny` or `allow_candidate` value is a recorded decision fact, not an Evidence verifier's newly generated verdict.

## 6. Association and identity boundaries

M2.7.3 establishes `policy.evaluated` with `task_id` and `request_revision`, plus an `evaluation_id`. That event description does not by itself approve a new Evidence-to-evaluation association tuple or new Evidence manifest field.

**Recommendation:** for task-revision-scoped policy Evidence, require the owning contract to resolve one exact Host evaluation and confirm its task/revision binding. Do not infer identity from `policy_id`, policy version, digest, reason code, resource summary or decision text.

Open association questions:
- Is every policy Evidence item required to reference one `evaluation_id`, or can an owning event reference it without a direct Evidence field?
- Is `task_id + request_revision` required on the Evidence item, or is the association supplied solely by an owning event contract?
- Can a policy Evidence item exist without a task evaluation (for example, a catalog-level policy definition)? If so, is that a distinct use case requiring a separate approval packet?
- Which existing Evidence `source_type` values, if any, are permitted for policy Evidence?
- Are `policy.denied` and `policy.candidate_eligible` references eligible as evaluation evidence only through their corresponding `evaluation_id` and owning event contracts?

Until the owning association contract answers these questions, every unapproved tuple remains rejected. This packet does not add fields or broaden the existing source allowlist.

## 7. Status semantics proposal

| Status | Policy-specific candidate meaning |
|---|---|
| `unverified` | Default; the authoritative evaluation, exact revision, catalog binding, approved profile or required input is absent/unavailable |
| `verified` | Only if a later owner-approved policy profile defines a precise reference/consistency predicate and every required check passes against the exact Host-authoritative evaluation snapshot |
| `failed` | Only when an approved deterministic check proves a definitive mismatch, such as a resolved immutable evaluation disagreeing with a compared Evidence claim; missing authority or unavailable inputs alone are not definitive failure |
| `not_applicable` | Not proposed or granted; requires a separate explicit owner decision |

A policy Evidence verifier should not rerun policy evaluation and compare the new outcome as if it were the historical outcome. If re-evaluation is ever required, it must be separately specified with exact snapshot inputs and must preserve the original evaluation as immutable.

Provenance remains separate from verification status. A record can be internally consistent while its source trust remains unknown; a Host-observed producer fact must not be inferred from an untrusted source label.

## 8. Candidate fixtures

Expected status/event outcomes must be finalized only after predicates, association rules and event mapping are approved.

| Fixture | Input condition | Purpose |
|---|---|---|
| PL-P01 | Evidence resolves to one Host-authored evaluation; exact task revision and all selected authoritative references match | Positive evaluation-reference case |
| PL-P02 | Evidence decision/version summary matches the authoritative immutable evaluation record | Positive semantic-consistency case |
| PL-N01 | Evaluation reference does not resolve | Missing authoritative evaluation |
| PL-N02 | Evaluation reference resolves to a different task or request revision | Cross-task/revision binding rejection |
| PL-N03 | Evidence decision or reason-code claim conflicts with the Host evaluation | Deterministic semantic mismatch |
| PL-N04 | Evidence policy version identifies a different catalog snapshot than the one used | Wrong policy-version binding |
| PL-N05 | Evidence digest conflicts with the authoritative digest for the exact policy snapshot | Digest relationship mismatch |
| PL-B01 | Catalog/evaluation record exists but actual bytes are unavailable | No byte-level verification claim |
| PL-B02 | Catalog version is unknown or its authoritative snapshot cannot be resolved | No implicit fallback |
| PL-B03 | Resource or effective-parameter digest is absent because the corresponding resolution/normalization did not succeed | No reconstruction or inferred binding |
| PL-B04 | Only an Extension/DOM/imported claim says `allow_candidate` or `deny` | Untrusted verdict claim |
| PL-B05 | A later policy re-evaluation produces a different outcome from the historical evaluation | Preserve historical snapshot; do not overwrite |
| PL-B06 | Policy Evidence references `policy.denied` or `policy.candidate_eligible` without an approved Evidence association mapping | Unapproved association fails closed |
| PL-B07 | Catalog-level policy definition is presented without a task evaluation | Boundary for separate catalog-evidence use case |

A24-12 requires positive, negative and boundary fixtures for every subsequently approved source/association combination. The fixture list is a baseline proposal, not a complete approved matrix.

## 9. Owner decisions requested

Choose one option for each item. Recommendations are proposals only.

### A28.2-01 — Semantic scope of policy Evidence
- A: Verify only Evidence metadata syntax.
- B (recommended): Verify reference integrity to an immutable Host policy evaluation and selected authoritative consistency facts; do not re-evaluate the policy.
- C: Re-run policy evaluation during Evidence verification and require the new decision to match.

### A28.2-02 — Evaluation identity
- A: Require a direct `evaluation_id` association for every policy Evidence item.
- B (recommended): Require resolution to one exact evaluation for task-evaluation-scoped Evidence, while leaving the physical association representation to the owning contract.
- C: Permit policy version/digest alone to identify an evaluation.

### A28.2-03 — Task/revision binding
- A: Require `task_id + request_revision` directly on every policy Evidence item.
- B (recommended): Require exact task/revision binding when the owning use case is task-scoped; do not invent a new Evidence field or tuple here.
- C: Infer task/revision from policy digest or decision metadata.

### A28.2-04 — Catalog/policy version and digest
- A: Verify only the version label.
- B (recommended): Compare policy identity/version and digest against the exact Host-authoritative immutable catalog snapshot used by the evaluation; byte-level verification still requires Host recomputation from actual bytes.
- C: Treat a matching caller-supplied digest string as sufficient.

### A28.2-05 — Decision and reason-code consistency
- A: Verify only that decision/reason-code fields are syntactically valid.
- B (recommended): Where the approved Evidence contract carries these claims, compare them with the exact Host evaluation record and its owning reason-code contract; do not create or infer ReasonCodes.
- C: Let the Evidence verifier independently decide whether the policy outcome was correct.

### A28.2-06 — Provenance
- A (recommended): Keep provenance separate from verification status; record only Host-observed producer/source facts and do not infer trust.
- B: Require a trusted provenance classification as a universal condition for `verified`.
- C: Treat any record labeled Host policy output as Host-authored.

### A28.2-07 — `not_applicable`
- A: Prohibit `not_applicable` for policy Evidence.
- B (recommended): Do not grant eligibility now; revisit only through a separate policy-specific owner approval.
- C: Permit it when no task evaluation is associated.

### A28.2-08 — Profile and fixture gate
- A (recommended): Approve semantic requirements first; assign exact profile/check IDs and immutable versions only after predicates, input authority, association tuples and positive/negative/boundary fixtures are finalized.
- B: Assign a named profile/version now and defer predicates/fixtures.
- C: Reuse WP07 Result profiles or a global Evidence profile.

## 10. Recommended decision posture

Recommended: **A28.2-01 B, A28.2-02 B, A28.2-03 B, A28.2-04 B, A28.2-05 B, A28.2-06 A, A28.2-07 B, A28.2-08 A.**

Rationale:
- The immutable Host evaluation is the natural authority for what policy decision was actually recorded.
- Evaluation identity and task/revision association must be precise without inventing manifest fields or bypassing the owning association contract.
- Policy version and digest checks must bind to the exact catalog snapshot used, not merely a label or caller claim.
- Comparing recorded decision metadata with the authoritative evaluation is verification of consistency, not a second policy judgment.
- Provenance must not be collapsed into verification status.
- Profile IDs and executable predicates should follow owner approval and complete fixtures, not precede them.

## 11. Unresolved gates before profile approval

The following remain mandatory and unresolved:
1. Owning Evidence-to-policy-evaluation association contract and exact lookup path.
2. Whether catalog-level policy-definition Evidence is in scope or requires a separate packet.
3. Exact immutable policy/catalog snapshot identity and version authority.
4. Digest framing/version and authoritative byte availability for any byte-level claim.
5. Exact selected decision/reason/resource/parameter fields that may be compared, without changing existing event payloads.
6. Exact resource and effective-parameter snapshot authority where those values are required.
7. Deterministic predicates and missing/unavailable-input behavior for each check.
8. Source/association combinations and positive/negative/boundary fixture expected outcomes.
9. Append-only verification-fact representation and permitted status projection semantics under AUTH-26.
10. Exact existing event/ReasonCode mapping, if any; no new ReasonCode is presumed.

No profile identifier/version, check ID, source allowlist, association tuple, manifest field, event payload, schema, DDL, migration or runtime behavior is approved by this packet.

## 12. Explicit non-authorization

This packet does not:
- authorize PR #102 merge or conversion from Draft to Ready;
- authorize implementation or schema/runtime changes;
- authorize any Executor, process launch, file access, token issuance/consumption or production credential use;
- change `execution_enabled=false` or the disabled state of all Executors;
- authorize historical asset searches or compatibility inventory.

**Requested owner response:** provide A28.2-01 through A28.2-08 selections. Any unselected item remains undecided; recommendations are not approvals.


## 13. Owner approval record

**Owner decision:** A28.2-01 through A28.2-08 are approved using the recommended options in §10.

| Decision | Approved value | Recorded meaning |
|---|---|---|
| A28.2-01 | B | Policy Evidence may verify reference integrity to an immutable Host policy evaluation and selected authoritative consistency facts; it must not re-evaluate the policy. |
| A28.2-02 | B | Task-evaluation-scoped policy Evidence must resolve to one exact evaluation; the physical association representation remains governed by the owning contract. |
| A28.2-03 | B | Exact task/revision binding is required when the owning use case is task-scoped; no Evidence field or association tuple is created by this approval. |
| A28.2-04 | B | Policy identity/version and digest are compared with the exact Host-authoritative immutable catalog snapshot used by the evaluation; byte-level verification still requires Host recomputation from actual bytes. |
| A28.2-05 | B | Where the approved Evidence contract carries decision/reason-code claims, compare them with the exact Host evaluation record and owning reason-code contract; do not create or infer ReasonCodes. |
| A28.2-06 | A | Provenance remains separate from verification status; record only Host-observed producer/source facts and do not infer trust. |
| A28.2-07 | B | No `not_applicable` eligibility is granted now; reconsideration requires a separate policy-specific owner approval. |
| A28.2-08 | A | Approve semantic requirements first; exact profile/check IDs and immutable versions wait until predicates, input authority, association tuples and positive/negative/boundary fixtures are finalized. |

### 13.1 Approval limitations

This approval authorizes the semantic direction recorded above only. It does **not** approve:
- an exact profile identifier/version or check identifier;
- exact Evidence manifest fields or a new task/evaluation association field or tuple;
- any source allowlist or additional source/association combination;
- a complete status transition graph or append-only verification event representation;
- any event payload, ReasonCode, schema, DDL, migration, manifest or runtime change;
- policy re-evaluation as part of Evidence verification;
- catalog-level policy-definition Evidence as an in-scope use case absent separate definition and approval.

The unresolved gates in §11 remain mandatory before profile approval. Existing owning contracts remain authoritative. Unapproved association tuples continue to fail closed. All Executors remain disabled and `execution_enabled=false`.

**Approval scope:** design requirements only; no implementation, merge, PR readiness change, process launch, token operation or production credential use is authorized.
