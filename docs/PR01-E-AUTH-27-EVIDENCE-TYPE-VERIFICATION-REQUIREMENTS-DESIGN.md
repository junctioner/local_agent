# PR01-E AUTH-27 — EvidenceType Verification Requirements Design

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: recommended decisions approved; per-type contracts remain pending
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: candidate verification requirements for the eight existing EvidenceType values
- Implementation: not authorized; documentation only
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose

AUTH-27 translates the approved general direction in AUTH-26 into eight separately reviewable EvidenceType requirement proposals. It identifies candidate verification dimensions, authoritative inputs, non-inferences, status questions and fixture requirements. It does not assign profiles, approve checks, add source/association permissions, or authorize new runtime behavior.

The eight existing values remain exactly:

`request`, `policy`, `authorization`, `launch`, `runtime`, `result`, `mock`, `import`.

The rows below are proposals for owner review, not active contracts. A candidate check must not run or affect a status until its exact definition, inputs, profile/check version, failure semantics and fixtures are approved.

## 2. Binding decisions and constraints

AUTH-24, AUTH-25 and AUTH-26 remain binding:

1. A24-06: no universal `evidence_v1`; verification requirements are decided per EvidenceType.
2. A24-10/A24-11: metadata-only boundary remains; `evidence.storage_ref=NULL`; `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`.
3. A24-12: every subsequently approved combination needs positive, negative and boundary fixtures.
4. A25-01 through A25-07: unapproved source/association tuples fail closed; associations are governed by owning contracts; supplied attempt/result references must resolve and obey same-task constraints; no inferred propagation.
5. A26-01 through A26-08 (all approved B): status is a projection over append-only verification facts; initial status is `unverified` unless a per-type contract explicitly says otherwise; `verified` requires every approved check to pass on authoritative inputs; `failed` is reserved for definitive failure; `not_applicable` requires explicit per-type approval; re-verification is versioned and append-only; unavailable bytes cannot be called byte-verified; no global profile assignment.

Additional hard boundaries:

- A syntactically valid digest is not a verified digest. Host-computed digest verification requires the actual bytes to be available to the Host verifier.
- Digest consistency does not establish provenance, content safety, authorization, execution truth or task success.
- The existing seven-value Evidence `source_type` enum is separate from EvidenceType. No source allowlist is inferred here.
- The only currently explicit special tuple remains `evidence_type=launch`, `source_type=native_host` for the narrowly defined `execution.start_failed@1` case. It is not a general launch allowlist.
- Result verification profiles/checks in WP07 govern Result verification only. They are not copied or assigned to EvidenceType `result` or any other EvidenceType by this document.
- No new ReasonCode is created. In particular, the unresolved `evidence.source_untrusted@1` ReasonCode scope remains blocked pending separate approval.
- No Evidence binary store, temporary file, remote fetch, Base64 attachment, caller path or other byte-ingestion workaround is introduced.
- No historic asset search is performed.

## 3. Verification dimensions and evidence grades

The following dimensions are kept distinct. A per-type contract may select only the dimensions it explicitly requires.

| Dimension | Candidate question | Minimum authoritative input | Prohibited inference |
|---|---|---|---|
| Metadata/manifest syntax | Does the metadata conform to the already approved manifest shape and value constraints? | Host-parsed metadata plus the exact approved schema/version | Syntax success does not prove source or content truth |
| Byte/digest consistency | Do actual bytes match the expected digest? | Actual bytes available to Host; Host recomputes SHA-256 | A caller digest, digest string or length claim is insufficient |
| Provenance | What source fact did the Host actually observe, and is that source allowed by the owning contract? | Host-observed source context and an approved source/claim contract | A source label alone does not authenticate an external origin |
| Content/schema | Does accessible content satisfy a named, versioned content contract? | Actual content plus approved schema/check version | A profile name or another domain's schema does not define checks |
| Association | Do supplied task/attempt/result references exist and satisfy the owning contract? | Authoritative repositories and owning event/domain rules | Association validity does not establish content truth or source trust |
| Semantic/domain consistency | Are values consistent with authoritative domain facts? | The exact authoritative domain records and a defined comparison rule | Plausibility or self-consistency is not external truth |
| Execution observation | Does an independently authorized Host observation establish a particular launch/runtime fact? | Approved Host observation path and event contract | Executor/DOM/import claims do not establish execution |

Because the current WP07 boundary is metadata-only, content- and byte-dependent checks are not currently executable where the required bytes/content are unavailable. Such checks remain pending/unverified; no status may be upgraded on a digest string alone.

## 4. Per-EvidenceType candidate requirements

### 4.1 `request`

**Authority baseline:** M2.7.3 describes request evidence examples as the original task protocol and normalized task digest. Exact source allowlist, per-type association rules, media/size limits and verification profile remain unspecified.

**Candidate verification requirements (not approved):**

- Metadata syntax: validate only fields already admitted by the approved Evidence manifest/event contracts.
- Protocol/content: if and only if the exact request content is available in an authorized in-memory flow, validate it against the separately approved Task Protocol version and canonicalization contract. A digest alone cannot substitute for the request content.
- Digest: if actual request bytes are available to Host, recompute and compare the digest; otherwise retain unverified and emit no digest-verified fact.
- Association: validate any supplied task reference against the owning request/task contract; do not infer task identity from an external request label.
- Provenance: record only the source facts actually observed by Host; DOM or user-submitted claims are not Host-authoritative policy/authorization facts.

**Required inputs to approve:** exact request representation (raw bytes vs parsed protocol object), protocol/schema version, canonicalization version, authoritative task binding, source context and availability rules.

**Must not infer:** a valid CLEA task protocol is not policy approval, authorization, safe execution or proof that a request was performed.

**Fixture proposal:** valid approved protocol; malformed protocol; digest mismatch with bytes available; digest present but bytes unavailable; unknown protocol version; task-reference mismatch; untrusted source claim. Expected outcomes and event mapping require approval.

### 4.2 `policy`

**Authority baseline:** M2.7.3 describes policy evidence examples as policy version, decision, reason code and resource-scope summary. Exact source allowlist, association rules and profile remain unspecified.

**Candidate verification requirements (not approved):**

- Metadata/schema: validate a policy-decision record against a future explicitly approved policy-evidence contract, without expanding the existing event payload.
- Provenance: require a Host-observed policy evaluation record from an approved policy engine/version; a ChatGPT DOM or imported statement that “policy passed” is not authoritative.
- Semantic consistency: compare the recorded policy version/decision/reason/resource-scope summary with the authoritative policy evaluation record, if the owning contract makes that record available.
- Association: validate task linkage and any additional references only under the owning policy/event contract.
- Digest: verify only when actual bytes are available; do not treat a digest as proof that the policy engine produced the record.

**Required inputs to approve:** authoritative policy engine identity/version, immutable decision record source, policy version semantics, reason-code registry reference, resource-scope representation and task-binding rule.

**Must not infer:** a policy evidence record does not itself authorize a task, consume a token or prove that a later action was permitted.

**Fixture proposal:** Host-produced decision matching its authoritative record; decision/version mismatch; unknown policy version; unregistered reason code; scope mismatch; DOM/import claim of approval; unavailable authoritative policy record.

### 4.3 `authorization`

**Authority baseline:** M2.7.3 describes authorization workflow state, confirmation stage, `token_id` and `task_digest`. Credential secrets are prohibited from ordinary audit evidence. Exact source allowlist, association rules and profile remain unspecified.

**Candidate verification requirements (not approved):**

- Metadata/schema: validate only approved non-secret authorization evidence fields and their exact types/relationships.
- Provenance: require Host-owned authorization workflow facts; external statements or screenshots of approval are not authorization facts.
- Semantic consistency: compare stage/state/token identifier/task digest against the authoritative authorization records and lifecycle events, if a per-type contract explicitly selects these checks.
- Binding: compare the authorization task digest with the authoritative task digest; validate token/challenge identifiers and lifecycle only through their owning authorization contracts.
- Secret exclusion: reject or redact prohibited credential material under a separately approved handling rule; never store token secrets, HMAC keys or credentials in Evidence.

**Required inputs to approve:** authoritative authorization event/record set, task digest source, stage/challenge/token lifecycle contracts, allowed non-secret fields, secret-detection/rejection behavior and ReasonCode mapping.

**Must not infer:** a recorded confirmation does not prove legal identity; token metadata does not prove token consumption; authorization evidence does not prove process launch or execution.

**Fixture proposal:** valid Host authorization record; task-digest mismatch; stale/invalidated challenge; expired/revoked credential reference; DOM/import assertion of approval; secret-bearing input; missing authoritative event; cross-task token association. No test may consume a production token.

### 4.4 `launch`

**Authority baseline:** M2.7.3 §5.2.4 requires Host launch Evidence for the narrow `execution.start_failed@1` event, with `source_type=native_host`. This is the only explicit per-type source/association special case; other launch use cases remain unspecified.

**Candidate verification requirements (not approved):**

- Event binding: for the already specified `execution.start_failed@1` case only, check the Evidence reference against that event's required task, attempt and host-session context, and the exact `launch + native_host` tuple.
- Provenance: require a Host-generated observation from the owning launch path; do not accept an Executor, DOM or imported assertion as a Host launch fact.
- Semantic consistency: if the launch record is available, compare its attempt/task/session identifiers and recorded outcome with the owning event contract.
- Digest: byte-level digest verification remains conditional on actual bytes being available; metadata alone cannot establish launch trace integrity.

**Required inputs to approve:** exact Host launch observation record, event contract/version, task/attempt/session authorities, launch failure outcome vocabulary and whether any additional launch event/use case is in scope.

**Must not infer:** the special `execution.start_failed@1` tuple is not a blanket allowlist for launch Evidence; launch evidence does not prove successful process execution or task success.

**Fixture proposal:** exact approved start-failed tuple; wrong source type; missing/mismatched attempt; cross-task attempt; session mismatch; imported/DOM launch claim; success claim incorrectly represented as start-failed. Other launch scenarios remain out of scope pending authority.

### 4.5 `runtime`

**Authority baseline:** M2.7.3 examples include progress, exit status and controlled output summaries. Exact source allowlist, association rules, content/media constraints and profile remain unspecified. A future `executor_observation` source is not a present production writer.

**Candidate verification requirements (not approved):**

- Provenance: distinguish Host-observed runtime facts from Executor-reported observations and untrusted DOM/imported claims. A source label alone is not proof.
- Association: where an attempt is supplied, require authoritative existence and same-task binding under the owning contract.
- Semantic consistency: validate progress/exit-status fields only against a named runtime event/observation contract; preserve unknown or unavailable outcomes rather than inventing terminal states.
- Content: controlled output summaries require an explicit content schema and privacy/secret filtering contract before any validation or retention behavior is defined.
- Digest: only for actual bytes available to Host; digest success cannot upgrade runtime source trust.

**Required inputs to approve:** runtime observation producer, event vocabulary, task/attempt binding, timestamp/ordering rules, output-summary schema, redaction policy and verifier authority.

**Must not infer:** a runtime progress message or Executor self-report does not prove successful execution, correct output or task completion.

**Fixture proposal:** Host-observed allowed progress; wrong attempt/task; out-of-order or duplicate observation; unknown exit status; Executor self-report without Host observation; DOM/import claim; output containing prohibited secrets; unavailable output bytes.

### 4.6 `result`

**Authority baseline:** M2.7.3 describes result manifest, result digest and verification status. WP07 has a distinct Result v2 verification pipeline and named Result profiles/checks. Those profiles govern Result objects and do not automatically define EvidenceType `result`.

**Candidate verification requirements (not approved):**

- Reference integrity: validate that a supplied `result_id` resolves to the corresponding Result and does not cross task boundaries, under the owning Evidence association contract.
- Digest relationship: if Evidence is a manifest/reference to a Result already stored in `results.payload_json`, compare only the exact approved identifiers/digest relationships; do not duplicate Result body bytes in Evidence.
- Domain separation: define separately whether EvidenceType `result` verifies the existence/reference to a Result, a manifest about it, or actual result content. These are different possible contracts and must not be conflated.
- Content/schema: any content-level check requires an independently approved EvidenceType-specific schema/check set and actual content availability. Do not copy `schema_profile`, `digest_profile`, `normalization_profile`, `provenance_profile`, `attempt_binding_profile`, `evidence_profile` or `cross_event_profile` from WP07 as Evidence profiles.
- Execution truth: no result Evidence verification may set execution truth or task success as a side effect.

**Required inputs to approve:** precise meaning of EvidenceType `result`, authoritative Result repository contract, Result lifecycle/version, association rules, selected digest semantics, and whether the check is reference-only or content-bearing.

**Must not infer:** Result verification success is not Evidence verification approval; Result profile success does not prove source trust, execution verification or task success.

**Fixture proposal:** valid same-task Result reference; missing Result; cross-task Result; mismatched digest reference; Result lifecycle unavailable; duplicate body where reference-only is required; attempt to apply a WP07 Result profile directly to Evidence. Expected outcomes require approval.

### 4.7 `mock`

**Authority baseline:** M2.7.3 describes `mock_only` marker, simulated scenario and generator version. Mock provenance must remain explicit. AUTH-24 approved metadata retention of 30 days after the associated task reaches terminal state, then cleanup review eligibility; this is not automatic deletion.

**Candidate verification requirements (not approved):**

- Metadata/schema: validate the presence and shape of mock-identifying metadata only if an exact Mock Evidence contract is approved.
- Provenance: verify only that the approved Host Mock harness recorded a simulation; externally supplied `mock` labels do not authenticate the generator.
- Consistency: compare scenario/generator version against an authoritative registered fixture/generator record only if such a registry is approved and available.
- Isolation: enforce the already approved non-inference boundary: Mock Evidence cannot become real execution evidence, and Mock Result association behavior does not automatically grant Evidence association permission.
- Digest: byte-level verification only when actual bytes are available; digest success does not change mock provenance.

**Required inputs to approve:** Mock producer identity, scenario catalog, generator/version registry, immutable simulation record, allowed task association and explicit Mock-only invariants.

**Must not infer:** a passing Mock check is not a real execution observation, authorization, external fact or task success.

**Fixture proposal:** valid Host-generated mock record; unknown generator version; unregistered scenario; caller-forged mock marker; Mock item with forbidden attempt association; attempted conversion to real execution evidence; digest-only record without bytes.

### 4.8 `import`

**Authority baseline:** M2.7.3 describes file origin, import time and original digest. AUTH-24 states imported provenance remains imported/unverified; import metadata retention is 90 days after import, then cleanup review eligibility. Import does not authenticate claimed origin or authorize local task/attempt/result linkage.

**Candidate verification requirements (not approved):**

- Receipt metadata: validate Host-recorded import time and receipt metadata, without treating caller-supplied origin claims as authenticated.
- Digest: recompute only when imported bytes are actually available to Host; a supplied original digest without bytes remains syntax-only/unverified.
- Provenance: preserve imported status; any external signature/certificate verification would require a separately approved trust-root, revocation, timestamp and validation policy.
- Content/schema: validate only against an explicitly approved import format/version and only when actual content is available. Schema success cannot promote the source to Host-authored.
- Association: imported provenance must not implicitly authorize task/attempt/result links; each association requires its owning contract's explicit permission.

**Required inputs to approve:** import transport/receipt boundary, actual-byte availability, import format/version, any trusted-signature policy and trust roots (if ever authorized), source claim representation and association contract.

**Must not infer:** original filename/path, metadata, embedded claims or a correct digest prove who created the file or that its claims are true.

**Fixture proposal:** imported item with bytes and recomputed digest; digest-only/no bytes; digest mismatch; malformed/unsupported import format; forged origin claim; invalid/untrusted signature (if signature verification is later approved); unauthorized task/attempt/result linkage; valid imported record remaining unverified.

## 5. Cross-type status handling

The following are inherited from approved AUTH-26 direction, not new status-transition approvals:

| Status | AUTH-27 handling floor | Per-type detail still requiring approval |
|---|---|---|
| `unverified` | Default initial status; retain when required inputs/profile/checks are absent or unavailable | Whether any per-type contract may define a different initial value; partial-check recording |
| `verified` | Only after every required check in that type's approved, versioned profile passes on authoritative inputs | Exact checks, inputs, authority, completion predicate and provenance treatment |
| `failed` | Only for a definitive failure under an approved check; missing/unavailable prerequisites are not automatically definitive failures | Exact failed-check predicates and owning event/ReasonCode mapping |
| `not_applicable` | Reject unless the per-type owner contract explicitly approves the status and predicate | Eligibility, predicate, terminal/re-evaluation behavior |

No type is assigned `not_applicable` by this document. No complete transition graph is proposed as approved. Append-only facts and versioned re-verification remain mandatory; projection changes require separately approved transition rules.

## 6. Required approval packet for each type

Before any EvidenceType can receive a profile assignment, its owner decision packet must contain:

1. Exact EvidenceType and scope/use case (including owning event, if any).
2. Exact allowed source_type tuple(s), or an explicit statement that the matrix remains closed.
3. Exact association requirements (task/attempt/result required, optional or forbidden) from the owning contract.
4. Named profile identifier and immutable profile/check version.
5. Every check: normative purpose, deterministic predicate, input fields/bytes, authoritative producer, unavailable-input behavior and failure semantics.
6. Status eligibility and initial/transition rules, including explicit `not_applicable` decision.
7. Event and ReasonCode mapping using only currently authorized catalog entries; any missing ReasonCode is a separate approval.
8. Privacy, secret handling, media/size and storage constraints, without relaxing the metadata-only boundary.
9. Positive, negative and boundary fixtures with expected outcomes.
10. Explicit statement of what a passing profile does not prove.

No profile name should be assigned before this packet is approved. A profile identifier alone is not a verification contract.

## 7. Owner decisions requested

The following decisions remain open. Recommendations are proposals only.

### A27-01 — Approval granularity
- A: Approve one shared minimum profile for all eight types.
- B (recommended): Approve each EvidenceType independently; shared low-level checks may be referenced only by exact version and do not imply shared completion semantics.
- C: Defer all profile work until byte storage is designed.

### A27-02 — Metadata-only checks
- A: Permit metadata/schema/association checks to produce `verified` even when byte/content checks are impossible.
- B (recommended): A type may become `verified` only if its owner-approved profile explicitly defines a metadata-only completion predicate and states precisely what that status means; otherwise unavailable required bytes/content leave it `unverified`.
- C: Prohibit `verified` for every EvidenceType while `storage_ref=NULL`.

### A27-03 — EvidenceType `result` scope
- A: Define it as a reference-integrity check only.
- B (recommended): Keep the meaning open until the owner explicitly chooses reference-only, manifest verification or content verification; do not reuse WP07 Result profiles.
- C: Defer the type entirely.

### A27-04 — Provenance status
- A: Allow approved provenance observations to contribute to `verified` only where the per-type profile explicitly defines the authoritative source and predicate.
- B (recommended): Keep provenance independent from verification status; `verified` describes only the named checks, while trust remains a separate fact/dimension.
- C: Treat all non-Host sources as permanently ineligible for any future verified status.

### A27-05 — `not_applicable` eligibility
- A: Permit only for explicitly named types with exact predicates in their owner-approved contracts.
- B (recommended): Do not approve any type now; decide eligibility only inside each later per-type approval packet.
- C: Prohibit for all eight types.

### A27-06 — Profile naming/versioning
- A: Assign exact profile names/versions in AUTH-27 now.
- B (recommended): Approve requirements first; assign each profile name/version in a subsequent per-type decision after checks and fixtures are complete.
- C: Reuse `evidence_v1` for all eight types.

### A27-07 — Fixture acceptance
- A: Require positive, negative and boundary fixtures for every check and approved source/association combination before profile approval.
- B (recommended): Require the A24-12 minimum for every approved combination and add check-specific fixtures where needed to prove each check's semantics.
- C: Defer fixtures to implementation.

### A27-08 — Metadata-only boundary
- A: Keep current boundary; no binary Evidence bytes or storage reference are introduced by AUTH-27.
- B: Allow a separate future storage proposal to be considered, but not in this AUTH-27 approval.
- C: Introduce controlled byte storage as part of this workstream.

## 8. Recommended decision posture

Recommended: A27-01 B, A27-02 B, A27-03 B, A27-04 B, A27-05 B, A27-06 B, A27-07 B, A27-08 A.

These choices preserve per-type ownership, avoid silently equating metadata validity with byte/content verification, keep Result verification separate, and retain the approved metadata-only boundary. They do not assign profiles or authorize checks. The owner may choose differently; no recommendation is binding until explicitly approved.

## 9. Closure checklist and implementation gate

- [x] Reviewed AUTH-24, AUTH-25 and AUTH-26 authority and decisions.
- [x] Enumerated the eight existing EvidenceType values without changing the enum.
- [x] Kept verification dimensions separate and stated non-inferences.
- [x] Proposed per-type checks, inputs, boundaries and fixture cases.
- [x] Preserved metadata-only storage, event payload and ReasonCode constraints.
- [x] Owner approval of A27-01 through A27-08 (2026-12-11; all recommended values accepted).
- [ ] Owner approval of each per-type verification requirement packet.
- [ ] Exact profile/check identifiers and versions approved per type.
- [ ] Status eligibility and transition rules approved per type.
- [ ] Event/ReasonCode mapping approved where required.
- [ ] Required fixtures accepted for each approved combination.
- [ ] WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite to PR01-E implementation.

Documentation-only. No code, tests, enum, ReasonCode, payload, JSON Schema, manifest, Registry, SQLite DDL, migration, storage, verifier, export or runtime behavior is changed. No historical asset search is performed. No process is launched, no Executor is activated, and no production credential is issued or consumed. PR #102 must remain Draft, Open and unmerged.


## 10. Owner approval record — 2026-12-11

The owner approved the recommended value for every decision A27-01 through A27-08. The approved decisions are:

| Decision | Approved | Recorded meaning |
|---|---|---|
| A27-01 | B | Verification requirements remain independently owned per EvidenceType. Shared low-level checks may be referenced only by exact version and do not imply shared completion semantics. |
| A27-02 | B | A type may become `verified` on metadata-only checks only when its later owner-approved profile explicitly defines that completion predicate and its precise meaning. If required bytes/content are unavailable, the type remains `unverified` unless that approved predicate says otherwise. |
| A27-03 | B | The meaning of EvidenceType `result` remains open for a later explicit owner decision: reference-only, manifest verification or content verification. WP07 Result profiles are not reused or implicitly assigned. |
| A27-04 | B | Provenance remains independent from verification status. `verified` describes only the named approved checks; source trust remains a separate fact/dimension. |
| A27-05 | B | No EvidenceType is granted `not_applicable` eligibility now. Eligibility must be decided in each later per-type approval packet. |
| A27-06 | B | Requirements are approved before profile identifiers/versions are assigned. Exact names and versions require subsequent per-type approval after checks and fixtures are complete. |
| A27-07 | B | Every approved source/association combination must meet A24-12 positive, negative and boundary fixture requirements; additional check-specific fixtures are required where needed to demonstrate each check's semantics. |
| A27-08 | A | The current metadata-only boundary is retained. AUTH-27 introduces no binary Evidence bytes or storage reference. |

### Approval scope and remaining gates

This approval accepts the eight recommended governance decisions only. It does **not** approve any individual EvidenceType verification profile, concrete check predicate, source allowlist, association tuple, status eligibility/transition, event or ReasonCode mapping, or fixture expected outcome beyond the governing fixture requirements above.

The per-type approval packets in §6 remain required. Unknown or unapproved details remain fail-closed. The eight existing EvidenceType values, metadata-only storage boundary, `storage_ref=NULL`, exact `evidence.registered@1` payload, existing ReasonCode catalog and all executor-disabled safeguards remain unchanged.

No implementation, PR merge, PR readiness change, historical asset search, process launch, Executor activation, or production credential issuance/consumption is authorized by this approval.
