# PR01-E AUTH-30.6 — Per-Type Check Predicates and Verification Status Semantics Closure Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: conservative predicate boundaries recorded; profile allocation and implementation remain blocked
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Inputs: AUTH-24 through AUTH-30.5; approved AUTH-28.1 through AUTH-28.8; AUTH-30.1 through AUTH-30.5
- Decision policy: apply the project owner's standing instruction; record recommended conservative values without manual confirmation; do not invent missing authority
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and outcome

AUTH-30.6 translates the approved per-type semantics into the narrowest deterministic check predicates supported by existing authoritative records and owning contracts. It distinguishes:
- a check that can be stated from an existing contract;
- a semantic candidate that still lacks source admission, association permission or a deterministic lookup contract;
- a check that cannot be defined because its authoritative input or owning contract is absent.

This packet does not create executable profiles, check identifiers, versions, events, fields, schemas, registries, APIs, migrations, tests or runtime behavior. It does not admit any Evidence source pair or association tuple. It does not authorize a status upgrade merely because metadata strings match.

**Overall disposition:** only the exact launch + native_host + execution.start_failed@1 case has a currently admitted Evidence source/association use case. Even there, the check is limited to the existing Host-authored event and approved association. For the other seven EvidenceTypes, this packet records semantic check boundaries, not permission to register Evidence or a completed profile. Where required inputs or mapping contracts are absent, the type cannot reach verified.

## 2. Binding status and authority rules

The following remain unchanged:
- EvidenceType: request, policy, authorization, launch, runtime, result, mock and import.
- Evidence source_type: native_host, firefox_extension, user_interaction, executor_observation, imported, mock and chatgpt_dom.
- Source admission remains closed except launch + native_host + execution.start_failed@1.
- Association admission remains closed except the exact launch case with task_id + execution_attempt_id. host_session_id remains event-envelope-only.
- Event-envelope associations do not propagate into Evidence manifest associations.
- evidence.storage_ref=NULL; Evidence remains metadata-only.
- evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- No binary Evidence, Base64, copied content, arbitrary path, remote fetch, hidden temporary file or transient content-processing workaround is authorized.
- No new enum, ReasonCode, event, payload field, schema, manifest field, DDL, migration or runtime behavior is created.
- No EvidenceType is eligible for not_applicable.
- Provenance and verification status are independent.
- PR #102 remains Open, Draft and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard implementation prerequisite.

### 2.1 Status vocabulary

- **unverified:** the initial state; one or more required checks have not been performed, cannot be performed, lack approved authority, or have unresolved inputs.
- **verified:** every check in a later separately approved per-type profile passes using the exact authoritative inputs and versions specified by that profile. It means only that those named checks passed; it is not a general claim of source trust, content safety, authorization, execution success or external truth.
- **failed:** at least one later-approved predicate establishes a definitive failure using authoritative inputs under its exact owning contract. Missing data, unavailable services, ambiguous identity, unsupported versions and absent contracts are not definitive failures.
- **not_applicable:** no EvidenceType is approved for this status. Do not emit or assign it.

### 2.2 Result semantics for each check

| Check outcome | Required meaning | Status consequence |
|---|---|---|
| Pass | Exact predicate evaluated; all required inputs are authoritative, uniquely resolved and contract/version compatible; comparison succeeds | The individual check passes. Overall status remains unverified until every approved check for that type passes. |
| Definitive mismatch | An approved predicate compares authoritative values and establishes a contract-defined contradiction | May support failed, but only if the owning profile says this mismatch is a definitive failure. |
| Missing record | Required authoritative record cannot be found | unverified; registration/association rejection may separately apply under its owning contract. |
| Unavailable source/store/service | Required authority cannot currently be queried | unverified; no caller/cache/DOM substitute. |
| Ambiguous identity or multiple matches | No unique authoritative record can be selected under an existing deterministic rule | unverified; never choose latest/first/closest by inference. |
| Unsupported or unknown version/representation | Owning contract does not define compatible interpretation | unverified; do not coerce or normalize by guess. |
| Missing owning contract or mapping | No approved predicate exists | no check is performed; unverified. |
| Caller/DOM/Extension/Executor/imported claim only | Input is not authoritative for the proposition | cannot pass; normally unverified, with source/association rejection where applicable. |

A check being unavailable is not equivalent to a check failing. A source/association rejection is a registration/admission disposition and must not be mislabeled as a verification failure.

## 3. Predicate construction rules

Every future check must specify, before implementation:
1. EvidenceType and exact admitted source/producer combination;
2. exact owning event/domain contract and version;
3. authoritative input owner and immutable identity/version;
4. lookup key and uniqueness rule already defined by that contract;
5. exact values compared and their representation;
6. pass condition;
7. definitive failure condition, if the owning contract defines one;
8. missing, unavailable, ambiguous and unsupported behavior;
9. the narrow meaning of the resulting verified claim.

No check may:
- pass on caller-supplied IDs, source labels, timestamps, digests, paths, filenames or verdicts;
- infer task identity from execution_attempt_id alone;
- infer Evidence associations from event-envelope fields;
- infer a Result or authorization lifecycle state from another stage;
- use current policy as a substitute for the historical policy snapshot;
- treat digest syntax or matching metadata strings as byte-level verification;
- infer content safety, provenance trust, authorization, launch success, runtime completion or task success from an unrelated check.

## 4. Per-EvidenceType check predicates and status semantics

### 4.1 request

**Authoritative candidates:** Host-owned immutable task revision; Host-computed revision digest; Host-authored receipt/revision facts; Host-authored schema/protocol validation fact bound to the exact revision; exact approved protocol/schema and canonicalization version.

**Candidate semantic predicates (not a profile and not source/association admission):**

| Predicate | Pass condition | Definitive failure boundary | Missing/unavailable/ambiguous |
|---|---|---|---|
| RQ-SEM-1 — revision identity resolution | The task-revision-scoped use case resolves exactly one immutable Host task revision for the exact task_id + request_revision identity under the owning task contract | No failure predicate is approved merely because a record is absent; any definitive invalid-revision state must be explicitly defined by the task contract | unverified; no substitute revision and no inferred manifest tuple |
| RQ-SEM-2 — validation-fact binding | An existing Host-authored validation fact resolves and is explicitly bound to that same immutable revision and its exact approved schema/protocol version | A Host-authoritative fact explicitly recording validation_failed for that exact revision/version may be a definitive failure only under its owning contract | unverified; validation for another revision/version cannot substitute |
| RQ-SEM-3 — revision digest metadata consistency | A Host-recorded revision digest is associated with the exact resolved revision under its owning contract | No Evidence failure predicate is approved from a metadata digest comparison alone | unverified if identity, representation or version is unknown; no byte-level claim |

**Not approved:** re-running a parser/validator; reading request body from DOM/transcript; copying request bytes; treating caller task_digest/request_id/revision labels as authority; claiming byte-level verification from a stored digest without exact Host-available bytes and Host recomputation.

**Overall status:** request remains unverified unless a future approved profile defines the exact admitted source/association, lookup contracts and required predicates. The semantic checks above do not themselves authorize registration. A validation_failed fact may describe the task revision's validation outcome, but whether it makes Evidence failed is unresolved and must be owner-defined rather than inferred.

### 4.2 policy

**Authoritative candidates:** one exact Host-authored policy evaluation and the immutable policy/catalog snapshot bound to that evaluation; policy identity/version/digest as recorded by the authoritative catalog; decision/reason only when carried by the exact owning contract.

| Predicate | Pass condition | Definitive failure boundary | Missing/unavailable/ambiguous |
|---|---|---|---|
| PL-SEM-1 — evaluation identity resolution | Exactly one Host policy evaluation resolves under its owning evaluation contract | No generic missing-evaluation failure; use only an explicit contract-defined invalid state | unverified |
| PL-SEM-2 — snapshot binding | The resolved evaluation record binds to one exact immutable policy/catalog snapshot and version | A contradictory Host-authored immutable binding may be a definitive mismatch only if the evaluation contract defines it as such | unverified; do not substitute current snapshot |
| PL-SEM-3 — policy metadata consistency | Any compared policy identity/version/digest is read from the exact Host snapshot bound to that evaluation and uses the exact contract-defined representation | No comparison is approved unless exact field and representation are defined | unverified for unknown representation or absent field |

**Not approved:** re-evaluating current policy; trusting caller policy name/version/digest/allow/deny/reason; inferring evaluation outcome from catalog membership; treating a snapshot digest as Evidence digest; inventing an evaluation_id manifest field.

**Overall status:** policy remains unverified absent a future approved producer/source and association contract plus deterministic evaluation/snapshot lookup. Passing snapshot binding alone does not verify policy correctness, authorization or the decision's legal/operational effect.

### 4.3 authorization

**Authoritative candidates:** Host-owned workflow state; challenge lifecycle; Host-authored risk-notice and confirmation facts; task revision/digest only where the owning authorization contract binds them; non-secret credential lifecycle facts; exact workflow/challenge/credential contract versions.

Authorization checks are **stage- and object-specific**. There is no single universal “authorization passed” predicate.

| Predicate family | Pass condition | Definitive failure boundary | Missing/unavailable/ambiguous |
|---|---|---|---|
| AZ-SEM-1 — workflow/stage fact | The exact Host-owned workflow object resolves and the queried stage fact is explicitly recorded under its owning contract | Only an explicit Host-owned terminal/invalid state defined by that contract can be a definitive failure for that stage | unverified |
| AZ-SEM-2 — challenge lifecycle | The exact challenge identity resolves and its current/used/expired/invalidated state is authoritative under the challenge contract | A submission that the contract definitively classifies as replay/expired/invalid may fail that specific challenge predicate | unverified if challenge identity/state unavailable |
| AZ-SEM-3 — risk notice/confirmation | The required Host-authored risk notice and/or confirmation facts exist in the exact sequence required by the owning contract | A definitive Host-recorded rejection/cancellation/invalidated state may fail only the exact stage predicate that defines it | unverified; UI prompt/click/acknowledgement is not a substitute |
| AZ-SEM-4 — non-secret credential lifecycle | The exact non-secret credential lifecycle fact resolves and the queried issued/consumed/revoked/expired/invalid state is explicitly recorded | Only a contract-defined invalid/revoked/expired/replay condition may fail the corresponding credential predicate | unverified; secret material is never an input |

**Required semantic separations:**
- prompted != acknowledged;
- acknowledged != identity proof;
- confirmed != unrestricted/legal consent;
- issued != consumed;
- consumed != launched;
- revoked != cancelled.
- AUTH-09 cancel_stage distinctions remain binding: authorization_request cancellation before stage challenge; risk_notice for R3/R4 risk notice challenge; confirmation for single/final confirmation; post-sign issuance cancellation is revoked, not cancelled.
- AUTH-10 replay_type distinctions remain binding: duplicate_consumption uses token_id after successful consume; challenge_replay concerns used/expired/invalidated/non-current challenge submission and challenge_id; credential_replay concerns non-consume credential validation with expired/revoked/invalid credential and token_id.

**Not approved:** treating Extension UI, DOM, screenshot, transcript, click/read/display state or caller assertion as proof; combining distinct stages into one predicate; using credential secrets; creating universal authorization Evidence IDs or associations.

**Overall status:** authorization remains unverified unless a future approved per-use-case source/association and Host record mapping supports a complete, exact stage-specific profile. A pass for one stage cannot promote another stage or overall authorization without an explicit owning contract. No authorization Evidence source pair is currently admitted.

### 4.4 launch

**Only admitted use case:** EvidenceType launch + source_type native_host + exact event execution.start_failed@1, with Evidence association task_id + execution_attempt_id. The event envelope's host_session_id remains separate.

**Candidate predicate LN-SEM-1 — exact Host start-failure record and association:**
- Pass only when the exact Host-authored execution.start_failed@1 record resolves under its existing contract; source is the admitted native_host producer; task_id and execution_attempt_id both resolve; the attempt belongs to that same task; and the event satisfies the owning process-creation-failure semantics.
- The event's process-creation failure must be established under the existing contract. PID absence alone, permission denial without authoritative proof, uncertain process creation, or Host crash during the creation window is not enough.
- A caller/Extension/Executor PID, path, error, status or checksum cannot establish the predicate.
- A missing event, missing attempt, cross-task attempt, ambiguous process-creation outcome or unavailable Host record means the admitted use case cannot be established. Missing/unavailable/ambiguous data is unverified; a supplied association that violates the exact admitted tuple is rejected under the association contract.
- A definitive failure is limited to an authoritative contradiction explicitly defined by the existing event/association contract. Do not convert absence into failed.

**Meaning of pass:** the exact Host-authored start-failure fact and approved association are established. It does not establish a successful launch, process execution, runtime observation, task success or Result success.

No broader launch event, source pair or association is admitted. No launch digest is defined or required.

### 4.5 runtime

**Authoritative candidates:** individually named Host runtime-observation records under exact owning event contracts. Event catalog membership alone is not Evidence admission. Executor-originated content remains non-authoritative absent a separate Host validation contract.

**Predicate disposition:**
- RT-SEM-1 — named observation identity: unresolved until a specific runtime event is explicitly mapped to Evidence and its immutable record identity/version and lookup rule are named.
- RT-SEM-2 — event-specific fact: unresolved until the owning event contract and exact fact semantics are supplied. A future predicate may verify only the fact that event contract defines.
- RT-SEM-3 — task/attempt association: may be checked only where the named event/domain contract itself supplies and authorizes the exact association; no blanket runtime tuple or event-envelope propagation.
- RT-SEM-4 — ordering: only the exact event contract's ordering rules may be applied. There is no universal cross-event ordering predicate.

**Pass/fail boundary:** no runtime Evidence predicate can currently be marked executable or profile-complete from generic runtime semantics. Missing/unavailable/ambiguous observations remain unverified. A definitive failure requires an exact event-specific authoritative contradiction and a separately approved predicate.

**Not approved:** output capture or summary schema; content digest; secret filtering/redaction; inference from progress/completion/exit/stop to task success; inference from Executor output; universal deduplication or event ordering.

**Overall status:** runtime remains unverified and profile-blocked until exact event-to-Evidence mappings, producer/source admission, associations and event-specific authoritative inputs are approved.

### 4.6 result

**Meaning:** Result Evidence remains reference-only. It may refer to at most one corresponding Result only where the exact owning Result contract permits that reference and tuple.

| Predicate | Pass condition | Definitive failure boundary | Missing/unavailable/ambiguous |
|---|---|---|---|
| RS-SEM-1 — Result identity/existence | One exact Host Result resolves under the owning Result identity contract | A contract-defined authoritative invalid identity may fail; mere absence does not establish a content failure | unverified; owning registration/association rule may reject unresolved reference |
| RS-SEM-2 — permitted association | The exact permitted reference/tuple is present; referenced Result exists and is same-task where required | Cross-task or otherwise forbidden tuple is rejected under association rules; do not reinterpret as content verification failure | unverified or reject tuple as the owning association contract requires |
| RS-SEM-3 — lifecycle eligibility | No predicate is currently defined; eligible Result lifecycle states and retention/reference rules remain unresolved | No Evidence failure state can be inferred from a Result lifecycle label | unverified |
| RS-SEM-4 — digest relationship | No comparison is approved. Result payload_digest, result_digest and Evidence digest remain distinct | No digest mismatch failure predicate until an exact field, representation and owning version are approved | unverified; do not compare by default |

**Not approved:** copying Result payload; multiple Result references; inferring Result link from event envelope; inheriting Result verification; treating Result verification_passed/failed as Evidence status; applying Result's 1 MiB payload limit to Evidence.

**Overall status:** result Evidence remains unverified/profile-blocked. Result and Evidence verification are independent. Result source_type does not authorize Evidence source_type.

### 4.7 mock

**Authoritative candidate:** exact Host-authored immutable Mock simulation record under a separately approved Host Mock producer contract. That producer/source contract is not currently admitted. Scenario and generator identity require a separately approved authoritative registry; no such registry is approved.

**Predicate disposition:**
- MK-SEM-1 — Host simulation identity: candidate only; cannot pass until the Host Mock producer contract, exact record identity/version and source admission exist.
- MK-SEM-2 — scenario identity: unresolved until a separately approved immutable scenario registry defines authority, identity, version and lookup.
- MK-SEM-3 — generator identity/version: unresolved until a separately approved immutable generator registry defines authority, identity, version and lookup.
- MK-SEM-4 — isolation: semantic invariant; Mock records must not be treated as real execution, authorization, launch or real task-success evidence. It is not a substitute for provenance verification.

**Pass/fail boundary:** caller mock_only flags, scenario/generator labels, matching digest strings and Result.source_type=mock cannot pass Host provenance. Missing Host simulation record or absent/unavailable/ambiguous registry remains unverified. No definitive failure predicate is approved absent the relevant registry/producer contract.

**Overall status:** mock remains unverified and source/profile-blocked. Mock Evidence does not inherit Mock Result task/no-attempt semantics and never establishes real execution.

### 4.8 import

**Current disposition:** all seven EvidenceType import × source_type pairs remain rejected. No local task_id, execution_attempt_id or result_id association is admitted. No exact Host import receipt producer/transport contract is approved.

**Predicate disposition:**
- IM-SEM-1 — Host receipt: unresolved until a future exact Host receipt contract defines receipt identity, authoritative record, producer, version and lookup semantics. External receipt claims cannot pass.
- IM-SEM-2 — external origin/signature: no predicate is approved. No trust roots, signer policy, certificate chain, revocation, timestamp or signature algorithm policy exists in this scope.
- IM-SEM-3 — external digest: a source-provided digest is an untrusted claim. Syntax checking, if performed under an existing contract, is not byte verification.
- IM-SEM-4 — byte consistency: not available under the current metadata-only/no-content-flow boundary. It would require a separately approved flow with exact Host-available bytes, expected-digest authority, algorithm and representation; none is authorized here.

**Pass/fail boundary:** no Import Evidence source pair can currently register or become verified. Missing/unavailable/ambiguous Host receipt remains unverified and does not establish receipt. External IDs, embedded task/attempt/Result IDs, filenames, paths, timestamps, origin labels and signatures do not establish local authority.

**Overall status:** import remains rejected/unverified; do not create a receipt event, parser, scanner, signature subsystem, content store or local association.

## 5. Cross-type verification projection and revalidation

1. Initial status is unverified.
2. A status projection may become verified only when every check in a separately approved per-type profile passes on authoritative inputs.
3. A type with no admitted source/association combination or no approved profile remains unverified; semantic candidate predicates do not bypass admission.
4. A definitive failed status requires an exact approved predicate whose authoritative inputs establish a contract-defined failure. A failed lookup, unavailable service, ambiguous record, unsupported version or absent contract is not such a predicate.
5. A check pass is scoped to the exact object, identity, version and representation it evaluated.
6. Provenance remains independent. A digest pass does not establish trusted source; a Host record's existence does not establish content safety or authorization.
7. Result verification and Evidence verification remain independent.
8. Revalidation must be versioned and append-only under AUTH-26. A new evaluation does not rewrite prior facts or silently reinterpret them under a different profile.
9. No universal cross-type check completion rule, profile, version or identifier is assigned here.
10. not_applicable remains unavailable for all eight EvidenceTypes.

No new verification event or payload is defined. Any future event persistence must use only an already approved event contract; otherwise it remains a separate design gate.

## 6. Per-type status summary

| EvidenceType | Candidate checks defined here | Current admission/profile disposition | Maximum current conclusion |
|---|---|---|---|
| request | Revision identity; exact validation-fact binding; metadata digest boundary | Source/association/profile not admitted | Semantic Host revision/validation facts may be referenced only under future approved contract |
| policy | Exact evaluation identity; immutable snapshot binding; metadata consistency boundary | Source/association/profile not admitted | Historical evaluation/snapshot binding only; no re-evaluation |
| authorization | Stage-specific workflow, challenge, confirmation and non-secret lifecycle predicates | Source/association/profile not admitted | Individual Host workflow facts only; no universal authorization pass |
| launch | Exact Host start-failure record plus approved task/attempt association | One narrow source/event/association use case admitted; no profile ID | Exact Host-authored start-failure fact |
| runtime | Named event identity/fact/association/order boundaries | Event mappings/source/association/profile unresolved | No generic runtime verification conclusion |
| result | Result identity/existence and permitted reference boundary | Source admission and lifecycle/profile unresolved | Reference existence only if exact owning contract permits |
| mock | Host simulation and separate scenario/generator registry requirements | Producer/source/registry/association unresolved | No Host Mock provenance pass currently |
| import | Future Host receipt and digest/trust boundary | All source pairs and local associations rejected | No import verification conclusion |

## 7. Recommended decision register

The project owner's standing instruction is applied. Recommended conservative option B is recorded without manual confirmation.

### A30.6-01 — Predicate granularity
- A: One shared predicate set for all EvidenceTypes.
- **B (recommended; recorded):** Define predicates per EvidenceType and per owning object/event; reuse only exact low-level comparisons where contracts are identical.
- C: Allow each implementation to choose checks ad hoc.
- **Recorded selection: B.**

### A30.6-02 — Authoritative inputs
- A: Accept caller/Extension/Executor/DOM/imported claims when Host records are unavailable.
- **B (recommended; recorded):** Every passing check must use the exact Host/domain-authoritative input named by its owning contract; otherwise remain unverified.
- C: Infer authority from source labels or matching identifiers.
- **Recorded selection: B.**

### A30.6-03 — Definitive failure
- A: Treat missing, unavailable, ambiguous or unsupported inputs as failed.
- **B (recommended; recorded):** Failed requires a definitive mismatch under an approved predicate; missing/unavailable/ambiguous/unsupported/undefined remains unverified.
- C: Treat every non-pass as failed.
- **Recorded selection: B.**

### A30.6-04 — Verified completion
- A: Any one successful check can set verified.
- **B (recommended; recorded):** Verified requires every check in the later-approved per-type profile to pass; no profile means no status upgrade.
- C: Digest match alone sets verified.
- **Recorded selection: B.**

### A30.6-05 — Stage and lifecycle semantics
- A: Collapse authorization stages and runtime/result lifecycle into one overall success predicate.
- **B (recommended; recorded):** Preserve per-stage/per-event/per-object meanings; no cross-stage inference or universal success predicate.
- C: Infer later states from earlier states.
- **Recorded selection: B.**

### A30.6-06 — not_applicable
- A: Permit not_applicable when a check seems irrelevant.
- **B (recommended; recorded):** No EvidenceType is eligible; retain the existing prohibition until explicit per-type owner approval.
- C: Introduce a generic not_applicable rule.
- **Recorded selection: B.**

### A30.6-07 — Digest semantics
- A: Any matching digest string can pass the Evidence digest check.
- **B (recommended; recorded):** Apply only exact approved object/representation checks; byte-level verification requires exact Host-available bytes and Host recomputation; digest domains remain distinct.
- C: Assign one common Evidence digest check.
- **Recorded selection: B.**

### A30.6-08 — Identifier/profile allocation
- A: Assign profile/check IDs now to simplify implementation.
- **B (recommended; recorded):** Defer all profile/check identifiers and versions to AUTH-30.8 after fixture and traceability closure.
- C: Reuse Result or evidence_v1 identifiers.
- **Recorded selection: B.**

## 8. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A30.6-01 | B | Per-type/per-owning-contract predicates; no universal set. |
| A30.6-02 | B | Passing checks require exact authoritative inputs. |
| A30.6-03 | B | Definitive approved mismatch only; unavailable/ambiguous remains unverified. |
| A30.6-04 | B | All checks in a later-approved per-type profile must pass. |
| A30.6-05 | B | Preserve stage/event/object lifecycle distinctions. |
| A30.6-06 | B | not_applicable remains unavailable for all EvidenceTypes. |
| A30.6-07 | B | Exact digest domain/representation; Host byte recomputation for byte checks. |
| A30.6-08 | B | Defer identifiers/versions until AUTH-30.8 readiness audit. |

## 9. AUTH-30.7 fixture and traceability handoff

AUTH-30.7 must not invent additional permissions. For every admitted source/event/association/check combination, create documentation-level traceability to:
EvidenceType → source_type → producer contract → owning event/record → association tuple → authoritative inputs → predicate → expected status/fact → positive fixture → negative fixture → boundary fixture.

Required fixture themes include:
- exact authoritative record resolves uniquely versus missing/unavailable/ambiguous;
- immutable identity/version mismatch versus unsupported/unknown version;
- caller/DOM/Extension/Executor/imported claim attempting to substitute for Host authority;
- request validation fact bound to a different revision or schema version;
- policy evaluation bound to a different/current snapshot;
- authorization stage conflation, stale/expired challenge, duplicate consumption and replay distinctions;
- launch start-failure event with valid same-task attempt versus absent/cross-task/ambiguous process-creation outcome;
- runtime event catalog membership without explicit mapping; event-envelope association not propagated; progress/exit/stop not treated as task success;
- Result absent, cross-task, multiple reference, lifecycle unresolved, and Result/Evidence digest distinction;
- Mock label without Host producer/registry authority and Mock/real execution isolation;
- Import external digest/origin/signature claim without Host receipt or approved byte flow;
- digest syntax-only versus exact Host byte recomputation; unavailable bytes remain unverified;
- provenance/status independence and append-only revalidation.

The only currently admitted launch special case must receive positive, negative and boundary fixtures. Rejected combinations must receive negative fixtures. Fixture completion does not widen source or association admission.

## 10. Remaining gates and handoff

Next work package: **AUTH-30.7 — Positive/Negative/Boundary Fixtures and Traceability Closure.**

Still unresolved and must remain unresolved:
- source/producer admission for request, policy, authorization, runtime, result, mock and import;
- physical Evidence associations and event-to-manifest mappings except the exact launch special case;
- exact lookup APIs, immutable record version encodings, tombstone and conflict semantics where not defined by owning contracts;
- individually named runtime event mappings;
- Result lifecycle eligibility and exact Evidence-to-Result reference semantics;
- Host Mock producer contract and scenario/generator registries;
- Host Import receipt/transport contract and all import source admission;
- any content/byte transport, media/size limits or signature trust policy;
- per-type profile/check IDs and versions.

## 11. Safety and non-authorization

This packet is documentation-only. It does not:
- admit a new Evidence source_type pair or association tuple;
- add a field, event, enum, ReasonCode, schema, manifest, registry, DDL or migration;
- assign any Evidence profile/check identifier or version;
- authorize not_applicable;
- authorize content parsing, scanning, malware verdicts, redaction, DLP, content rejection or binary storage;
- authorize remote fetch, arbitrary paths, Base64 or hidden temporary files;
- change retention, Result semantics, event semantics or runtime behavior;
- inspect historical assets;
- launch processes, activate Executors or issue/consume production credentials.

execution_enabled=false; all executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

Documentation-only decision packet. No code or tests are changed.
