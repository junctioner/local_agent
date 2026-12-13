# PR01-E AUTH-30.7 — Positive/Negative/Boundary Fixtures and Traceability Closure Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: fixture specifications and traceability rules recorded; profile allocation and implementation remain blocked
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Inputs: AUTH-24 through AUTH-30.6; approved AUTH-28.1 through AUTH-28.8
- Decision policy: apply the project owner's standing instruction; recommended conservative values are recorded without manual confirmation
- Safety: documentation-only; execution_enabled=false; all Executors remain disabled

## 1. Purpose and outcome

AUTH-30.7 defines documentation-level positive, negative and boundary fixture specifications, together with the traceability chain required before any Evidence verification profile can be considered complete.

A fixture specification is a controlled statement of inputs, authoritative source, expected disposition and the reason for that disposition. It is not executable test code, a new schema, a new event, a new profile, an implementation contract or permission to admit a source/association combination.

The fixture set is intentionally asymmetric:
- The only currently admitted Evidence source/association use case is launch + native_host + execution.start_failed@1 with task_id + execution_attempt_id. It receives positive, negative and boundary fixtures.
- The other seven EvidenceTypes have no admitted source/producer combination in the current matrix. Their fixtures therefore test rejection, non-substitution and unverified semantics. A semantic candidate in AUTH-30.6 is not a positive registration fixture.
- Any proposed combination not already admitted must have a negative fixture. No positive fixture may be used to imply or bootstrap admission.

## 2. Binding constraints

1. EvidenceTypes remain request, policy, authorization, launch, runtime, result, mock and import.
2. Evidence source_type admission remains closed except launch + native_host + execution.start_failed@1.
3. The only admitted Evidence association remains the exact launch task_id + execution_attempt_id tuple, with both resolving and the attempt belonging to the same task. host_session_id remains event-envelope-only.
4. No event-envelope association propagates into an Evidence manifest.
5. Evidence remains metadata-only; evidence.storage_ref=NULL; evidence.registered@1 retains exactly evidence_type, source_type and evidence_digest.
6. No binary Evidence, Base64, copied body/content, arbitrary path, remote fetch, hidden temporary file or transient content-processing workaround is authorized.
7. No new event, field, enum, ReasonCode, schema, registry, DDL, migration, profile/check ID or runtime behavior is created.
8. No EvidenceType is eligible for not_applicable.
9. Provenance and verification status are independent.
10. Result and Evidence verification remain independent; Result digest fields remain distinct.
11. Missing, unavailable, ambiguous, unsupported or contract-undefined inputs remain unverified, not failed.
12. A definitive failed disposition requires a separately approved predicate and authoritative contract-defined contradiction.
13. PR #102 remains Open, Draft and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard implementation gate.

## 3. Fixture vocabulary and expected outcomes

| Fixture class | Meaning | Permitted expected outcome |
|---|---|---|
| Positive | An already admitted combination satisfies every exact prerequisite and the fixture's narrowly stated predicate | Predicate passes; does not imply broader verification |
| Negative | A prohibited source, association, substitution, mismatch or contract violation is presented | Reject the prohibited registration/association or do not pass the predicate, according to the owning contract |
| Boundary | A condition is missing, unavailable, ambiguous, unsupported, incomplete or semantically adjacent | Usually remain unverified; do not convert uncertainty into failed or success |
| Definitive-failure boundary | A future owner-approved predicate receives an authoritative, contract-defined contradiction | May be failed only if the exact future profile explicitly defines that result |

“Rejected” and “failed” are not interchangeable. Rejected means the source/association/operation is not admitted. Failed is a verification status and requires an approved definitive failure predicate. A negative fixture may therefore expect rejection while the status remains unverified.

No fixture may use a fabricated field, invented identifier, guessed lookup API or synthetic authoritative record. Fixture descriptions refer to the owning contracts and abstract test records; concrete storage representations must come from those contracts.

## 4. Mandatory traceability chain

Every fixture specification must be traceable through this chain:

**EvidenceType → source_type → producer contract → owning event/domain record → permitted association tuple → authoritative input and version → predicate → fixture class → expected disposition/status → rationale → source decision.**

For each link:
- If the source/producer combination is not admitted, record the source gate as closed and the fixture must be negative or boundary; do not fabricate the remaining links.
- If no owning event/record mapping exists, mark it unresolved. Do not create an event or infer one from catalog membership.
- If no physical association tuple is approved, state “none admitted”; do not substitute event-envelope fields.
- If an authoritative input/version or lookup rule is missing, expected status is unverified and the fixture cannot be positive.
- If no definitive failure predicate is approved, do not expect failed.
- Record the exact owning contract and version only when already specified. Unknown versions remain unresolved.

## 5. Cross-type shared fixture families

The following families apply as semantic boundaries across types, but do not create one universal Evidence check.

| Family | Positive condition (only where already admitted) | Negative condition | Boundary condition | Expected handling |
|---|---|---|---|---|
| Authority substitution | Exact Host/domain-owned record is uniquely resolved under its owner contract | Caller, DOM, Extension, Executor or imported claim is substituted for Host authority | Host record store unavailable or identity ambiguous | Claims cannot pass; unavailable/ambiguous remains unverified |
| Identity and version | Exact immutable identity and supported owner-contract version resolve | Conflicting identity, wrong task/revision or unsupported version is asserted as a match | Version/representation is unknown | No coercion or “latest” fallback; unresolved remains unverified |
| Association isolation | Exact association tuple explicitly admitted by AUTH-30.3 | Extra, cross-task, inferred or unapproved association is supplied | Event envelope contains identity fields not admitted to Evidence manifest | Reject unapproved tuple; never propagate envelope fields |
| Digest boundary | Exact approved object/representation check with Host-authoritative expected digest and Host recomputation over bytes actually available to Host | Caller digest or a digest from another object/domain is used as proof | Only digest string is available, bytes unavailable, or representation unclear | Syntax treatment only where already authorized; no byte-level verified status |
| Status semantics | All checks in a future approved per-type profile pass | An approved authoritative contradiction is supplied to a definitive predicate | Missing, unavailable, ambiguous, unsupported or undefined prerequisite | Pass only the named predicate; failed only under approved definitive rule; otherwise unverified |
| Provenance separation | Provenance is evaluated independently from the status predicate | Matching digest or successful metadata check is claimed to prove source trust | Source admission/identity contract absent | No provenance inference; source gate remains closed |
| Immutability and revalidation | New validation refers to the exact immutable object and its applicable approved profile version | Prior immutable record or historical result is overwritten to make the new check pass | Conflicting immutable facts or unavailable history | Preserve append-only facts; do not rewrite or choose last-write-wins |
| Privacy boundary | Only already approved metadata is used | Secret, raw body, runtime output, Result payload or imported file is copied into Evidence | Attempt to bypass with Base64, event payload, path, remote URL or hidden temporary file | Reject unauthorized content flow; no new scanning/redaction behavior |

## 6. Per-EvidenceType fixture specifications

### 6.1 request

**Current gate:** no request Evidence source/producer pair or physical association tuple is admitted. AUTH-30.6 request predicates are semantic candidates only.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| Request revision authority substitution | Negative | Caller-supplied task_id/revision/digest or DOM body is offered without a Host immutable revision record | No predicate pass; no source admission; unverified | AUTH-28.1; AUTH-30.2; AUTH-30.4 §5.1; AUTH-30.6 §4.1 |
| Exact revision and validation binding | Boundary | A Host revision and validation fact appear semantically consistent, but request Evidence source/association mapping is not admitted | May establish only the semantic candidate; cannot register or become verified | AUTH-30.3; AUTH-30.4 §5.1; AUTH-30.6 §4.1 |
| Validation fact for another revision | Negative | Host validation fact belongs to a different request_revision or schema/protocol version | Cannot satisfy exact revision-bound predicate; do not substitute | AUTH-28.1; AUTH-30.6 §4.1 |
| Revision missing/unavailable | Boundary | Host revision or validation lookup returns missing, unavailable or ambiguous | unverified; no caller fallback | AUTH-30.4 §4; AUTH-30.6 §2.2 |
| Digest-only revision metadata | Boundary | A digest string exists but exact bytes are unavailable to Host | No byte-level verification; no digest_verified event | AUTH-24 §7; AUTH-30.5; AUTH-30.6 §4.1 |
| Body/content injection | Negative | Request body, screenshot, transcript or copied bytes are proposed as Evidence payload | Reject content-flow proposal; metadata-only boundary remains | AUTH-24; AUTH-30.5 §privacy; AUTH-30.6 §4.1 |

**Positive registration fixture:** none currently permitted. A semantic Host revision lookup is not a positive Evidence registration fixture.

### 6.2 policy

**Current gate:** no policy Evidence source/producer pair or physical association tuple is admitted.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| Caller policy claim | Negative | Caller supplies allow/deny, policy name, version, digest or reason without exact Host evaluation | Cannot pass; no source admission | AUTH-28.2; AUTH-30.2; AUTH-30.4 §5.2 |
| Exact historical snapshot binding | Boundary | Host evaluation and bound immutable snapshot resolve, but Evidence source/association mapping remains closed | Semantic candidate only; no Evidence verification | AUTH-30.4 §5.2; AUTH-30.6 §4.2 |
| Current policy substituted for historical snapshot | Negative | Current catalog version is offered instead of the snapshot bound to the historical evaluation | Reject substitution; never re-evaluate to replace history | AUTH-28.2; AUTH-30.6 §4.2 |
| Evaluation/snapshot missing or ambiguous | Boundary | Evaluation, immutable snapshot or exact version cannot be uniquely resolved | unverified | AUTH-30.4 §4; AUTH-30.6 §4.2 |
| Decision/reason field absent from owner contract | Boundary | Fixture attempts to compare a decision/reason not actually carried by the exact owning contract | Predicate remains undefined; unverified | AUTH-30.4 §5.2; AUTH-30.6 §3 |
| Catalog membership as admission | Negative | Policy exists in catalog but no admitted Evidence producer/mapping exists | Does not admit Evidence | AUTH-30.2; AUTH-30.4 §5.2 |

**Positive registration fixture:** none currently permitted.

### 6.3 authorization

**Current gate:** no authorization Evidence source/producer pair or physical association tuple is admitted. Authorization facts must remain stage- and object-specific.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| UI acknowledgement substituted for Host fact | Negative | Extension display/click/read, DOM, screenshot or transcript is used as proof of authorization | Cannot pass; no source admission | AUTH-28.3; AUTH-30.4 §5.3; AUTH-30.6 §4.3 |
| Stage conflation | Negative | Prompted is treated as acknowledged, acknowledged as identity proof, confirmed as unrestricted consent, issued as consumed, or consumed as launched | Reject semantic conflation; no later-stage inference | AUTH-28.3; AUTH-30.6 §4.3 |
| Exact Host stage record | Boundary | One exact Host workflow/challenge/confirmation fact resolves, but Evidence producer/source mapping is closed | Individual semantic fact only; no overall authorization pass | AUTH-30.4 §5.3; AUTH-30.6 §4.3 |
| Challenge replay distinctions | Boundary | Used/expired/invalidated/non-current challenge submission is evaluated under its exact challenge contract | Only challenge_replay semantics may apply; do not collapse into duplicate_consumption or credential_replay | AUTH-10; AUTH-28.3; AUTH-30.6 §4.3 |
| Duplicate consumption | Boundary | A successful consume is followed by a second consume for the same token identity | Only duplicate_consumption semantics under the owning credential contract; no generic challenge replay | AUTH-10; AUTH-30.6 §4.3 |
| Credential replay | Boundary | Non-consume credential validation sees expired/revoked/invalid credential | Only credential_replay semantics under owning contract | AUTH-10; AUTH-30.6 §4.3 |
| Cancellation stage distinction | Boundary | Cancellation is tested before challenge, at risk_notice, at final confirmation, or after sign issuance | Preserve authorization_request/risk_notice/confirmation/revoked distinctions exactly | AUTH-09; AUTH-28.3; AUTH-30.6 §4.3 |
| Secret material | Negative | Credential secret/token material is proposed as Evidence metadata or fixture content | Reject; no secret capture or persistence | AUTH-28.3; AUTH-30.5; AUTH-30.6 §4.3 |

**Positive registration fixture:** none currently permitted. A stage fact cannot establish a universal authorization Evidence verification result.

### 6.4 launch

**Current gate:** exactly one admitted combination: EvidenceType launch + source_type native_host + execution.start_failed@1; Evidence association task_id + execution_attempt_id. The event envelope separately requires host_session_id.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| Exact Host start failure | Positive | Exact Host-authored execution.start_failed@1 record resolves under its owning contract; native_host producer; task_id and execution_attempt_id resolve; attempt belongs to same task; process-creation failure is established under the existing contract | The narrow launch predicate passes. This proves only the exact Host start-failure fact and approved association | AUTH-24; AUTH-25; AUTH-28.4; AUTH-30.2 §launch; AUTH-30.3 §launch; AUTH-30.4 §5.4; AUTH-30.6 §4.4 |
| Wrong source type | Negative | Same event is paired with firefox_extension, executor_observation, user_interaction, imported, mock or chatgpt_dom as Evidence source_type | Reject; no source admission | AUTH-30.2; AUTH-30.3 |
| Wrong event | Negative | launch Evidence is associated with any event other than exact execution.start_failed@1 | Reject; no generalized launch allowlist | AUTH-28.4; AUTH-30.2 |
| Missing task or attempt | Negative | One of the required Evidence association values is absent or cannot resolve | Admitted special case not satisfied; reject association as owner contract requires | AUTH-25; AUTH-30.3; AUTH-30.4 §5.4 |
| Cross-task attempt | Negative | Resolved execution_attempt_id belongs to a different task_id | Reject association; do not infer or repair task identity | AUTH-25; AUTH-30.3 |
| Event-envelope host_session_id propagation | Negative | host_session_id is copied into the Evidence association because it exists on the event envelope | Reject unapproved manifest association; keep envelope and Evidence association separate | AUTH-28.4; AUTH-30.3 |
| PID absence only | Boundary | Host cannot establish whether process creation occurred; PID is absent | Does not qualify as execution.start_failed@1; unverified/ special case not established | AUTH-28.4; AUTH-30.4 §5.4; AUTH-30.6 §4.4 |
| Permission denial without authoritative proof | Boundary | Permission error is asserted but Host contract does not establish process-creation failure | Does not pass; remain unverified | AUTH-30.4 §5.4; AUTH-30.6 §4.4 |
| Host crash in creation window | Boundary | Host crashes while process creation outcome is uncertain | Ambiguous outcome; not start_failed; remain unverified | AUTH-30.4 §5.4; AUTH-30.6 §4.4 |
| Caller/Executor PID or status | Negative | Caller, Extension or Executor supplies PID, error, status or digest as the launch authority | Cannot substitute for Host-authored event | AUTH-28.4; AUTH-30.6 §4.4 |
| Start failure misread as launch success | Negative | A valid start-failure fact is claimed to prove process launch, runtime execution or task success | Reject semantic overclaim; predicate remains limited to start failure | AUTH-30.6 §4.4 |

This is the only EvidenceType with a currently admitted positive fixture. The positive fixture does not create a general launch profile, success event, digest rule or broader producer permission.

### 6.5 runtime

**Current gate:** no runtime Evidence source/producer pair, event mapping or physical association tuple is admitted.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| Catalog event without Evidence mapping | Negative | Runtime event exists in catalog but no explicit event-to-Evidence mapping is approved | Does not admit Evidence | AUTH-28.5; AUTH-30.2; AUTH-30.4 §5.5 |
| Executor output as Host fact | Negative | Executor output or its own assertion is treated as Host observation | Cannot pass; source remains non-authoritative for Host fact | AUTH-28.5; AUTH-30.6 §4.5 |
| Exact named Host observation | Boundary | A Host observation exists but exact Evidence event mapping/source/association is not approved | Observation may retain its owning event meaning; cannot register/verify Evidence | AUTH-30.4 §5.5; AUTH-30.6 §4.5 |
| Event-envelope tuple propagation | Negative | Task/attempt fields on event envelope are copied into Evidence manifest without a separately approved mapping | Reject inferred association | AUTH-25; AUTH-30.3; AUTH-30.6 §4.5 |
| Progress/exit/stop conflation | Negative | Progress, completion, process exit or stop is treated as task success or Result success | Reject semantic conflation | AUTH-28.5; AUTH-30.6 §4.5 |
| Cross-event ordering inference | Negative | Ordering between different runtime event types is inferred without owning contract support | Reject universal ordering assumption | AUTH-28.5; AUTH-30.6 §4.5 |
| Missing/ambiguous observation | Boundary | Exact observation record or version cannot be resolved | unverified; no synthetic event | AUTH-30.4 §4; AUTH-30.6 §4.5 |
| Runtime output content capture | Negative | Raw output or summary is proposed for Evidence content/storage | Reject; no output content/privacy contract exists | AUTH-28.5; AUTH-30.5; AUTH-30.6 §4.5 |

**Positive registration fixture:** none currently permitted.

### 6.6 result

**Current gate:** no Result Evidence source/producer pair is admitted. Result Evidence remains reference-only, and exact lifecycle eligibility remains unresolved.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| One permitted same-task Result reference | Boundary | A single Result reference resolves and same-task constraints appear satisfied, but Evidence source admission and exact owning reference contract are not yet approved | Semantic reference candidate only; no Evidence verification | AUTH-28.6; AUTH-30.3; AUTH-30.4 §5.6; AUTH-30.6 §4.6 |
| Missing Result | Boundary | Referenced Result cannot be resolved | unverified; owning association rule may reject unresolved reference | AUTH-25; AUTH-30.6 §4.6 |
| Cross-task Result | Negative | Referenced Result belongs to another task | Reject forbidden association; do not call this a content verification failure | AUTH-25; AUTH-30.3; AUTH-30.6 §4.6 |
| Multiple Result references | Negative | More than one corresponding Result is attached or inferred | Reject; maximum one candidate under exact owning contract | AUTH-28.6; AUTH-30.3 |
| Event-envelope inferred Result | Negative | Result reference is inferred from event envelope without explicit owning Evidence mapping | Reject inference | AUTH-30.3; AUTH-30.6 §4.6 |
| Lifecycle eligibility assumption | Boundary | Result lifecycle/retention state is present but owner rule for Evidence eligibility is absent | unverified; no eligible/ineligible conclusion | AUTH-28.6; AUTH-30.4 §5.6; AUTH-30.6 §4.6 |
| Digest domain conflation | Negative | payload_digest, result_digest and evidence_digest are treated as interchangeable | Reject; no comparison or equivalence inference | AUTH-30.5; AUTH-30.6 §4.6 |
| Result verification inheritance | Negative | result.verification_passed@2 or result.verification_failed@2 directly sets Evidence verification status | Reject; independent projections | AUTH-28.6; AUTH-30.6 §4.6 |
| Result body copied into Evidence | Negative | Result payload/body is copied, Base64-encoded or referenced through storage_ref as Evidence content | Reject content-flow expansion | AUTH-24; AUTH-30.5; AUTH-30.6 §4.6 |

**Positive registration fixture:** none currently permitted.

### 6.7 mock

**Current gate:** no Mock Evidence producer/source pair or association tuple is admitted. No Host Mock producer contract or scenario/generator registry is approved.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| Caller mock label | Negative | Caller supplies mock_only, scenario or generator label without Host simulation authority | Cannot establish Host Mock provenance | AUTH-28.7; AUTH-30.4 §5.7; AUTH-30.6 §4.7 |
| Result.source_type=mock substitution | Negative | Mock Result label is used to authorize Mock Evidence | Reject; Result and Evidence source types are independent | AUTH-28.7; AUTH-30.2; AUTH-30.6 §4.7 |
| Host simulation record candidate | Boundary | A Host simulation-like record is claimed but exact producer/source admission and record contract are absent | No positive provenance result; unverified | AUTH-30.4 §5.7; AUTH-30.6 §4.7 |
| Scenario registry absent | Boundary | Scenario identity is supplied but no approved immutable registry exists | unverified; caller label cannot fill gap | AUTH-30.4 §5.7; AUTH-30.6 §4.7 |
| Generator registry unavailable/ambiguous | Boundary | Generator identity/version cannot be resolved from an approved registry | unverified | AUTH-30.6 §4.7 |
| Mock/real execution conflation | Negative | Mock simulation is claimed as real launch, runtime, authorization or real task success | Reject semantic conflation | AUTH-28.7; AUTH-30.6 §4.7 |
| Mock association inheritance | Negative | Mock Evidence inherits Mock Result task/no-attempt rules | Reject; no inherited tuple | AUTH-28.7; AUTH-30.3; AUTH-30.6 §4.7 |

**Positive registration fixture:** none currently permitted.

### 6.8 import

**Current gate:** all seven import × source_type pairs remain rejected. No Host import receipt/transport contract or local association is approved.

| Fixture | Class | Setup and condition | Expected disposition | Traceability target |
|---|---|---|---|---|
| External origin claim | Negative | Imported item claims an author, application, account, source path or timestamp as trusted origin | Cannot authenticate origin; source admission remains rejected | AUTH-28.8; AUTH-30.4 §5.8; AUTH-30.6 §4.8 |
| Imported source pair | Negative | EvidenceType import is paired with any existing source_type, including imported | Reject all current pairs | AUTH-28.8; AUTH-30.2; AUTH-30.6 §4.8 |
| Future Host receipt contract absent | Boundary | Receipt is asserted but no exact Host receipt producer/identity/version/lookup contract exists | unverified; receipt not established | AUTH-30.4 §5.8; AUTH-30.6 §4.8 |
| Embedded local IDs | Negative | Imported content embeds task_id, execution_attempt_id or result_id matching local records | No local association; reject inferred linkage | AUTH-25; AUTH-30.3; AUTH-30.6 §4.8 |
| Source-provided digest only | Boundary | External digest string exists but exact bytes are unavailable to Host | Syntax treatment only if separately allowed; no byte verification | AUTH-24 §7; AUTH-30.5; AUTH-30.6 §4.8 |
| Claimed signature without trust policy | Negative | External signature/certificate is treated as authenticated without approved trust roots/policy | No signature trust conclusion | AUTH-30.5; AUTH-30.6 §4.8 |
| Unapproved byte ingestion | Negative | Import flow proposes parsing, scanning, archive extraction, remote resolution or binary Evidence storage | Reject; no content processing/storage authorized | AUTH-28.8; AUTH-30.5 |
| Duplicate/conflicting import | Boundary | Duplicate or conflicting external item appears but Host receipt/duplicate contract is absent | Do not overwrite or merge; exact handling unresolved | AUTH-30.4 §5.8; AUTH-30.6 §4.8 |

**Positive registration fixture:** none currently permitted.

## 7. Launch special-case fixture traceability

The launch positive fixture is the sole currently admissible positive Evidence fixture. Its traceability must preserve all of the following independently:

| Layer | Required fact | Must not be inferred as |
|---|---|---|
| Evidence type | launch | generic launch evidence |
| Evidence source | native_host | Extension, Executor, caller or imported source |
| Owning event | exact execution.start_failed@1 | any other launch/runtime event |
| Event envelope | task_id, execution_attempt_id and host_session_id as required by event contract | all three fields copied into Evidence manifest |
| Evidence association | task_id + execution_attempt_id only | host_session_id or other added fields |
| Attempt ownership | attempt exists and belongs to same task | task inferred from attempt alone |
| Launch semantics | Host-established process-creation failure | PID absence, unverified permission error or uncertain creation |
| Predicate result | exact start-failure fact and association established | launch success, runtime execution, task success or Result success |

The positive fixture must be paired with negative fixtures for wrong source, wrong event, missing/cross-task attempt and envelope-to-manifest propagation, plus boundary fixtures for ambiguous process creation and unavailable Host authority.

## 8. Fixture completeness and coverage rules

Before AUTH-30.8 may consider identifier allocation readiness, the fixture ledger must demonstrate:

1. Every admitted source/producer/association/check combination has at least one positive fixture, one negative fixture and one boundary fixture.
2. Every currently rejected source pair has at least one negative fixture proving it does not pass or register.
3. Every unresolved predicate has an explicit boundary fixture whose expected result is unverified or unresolved.
4. Every association rule has positive/negative/boundary coverage where the association is admitted; rejected association families receive negative coverage only.
5. Every status transition has a traceable predicate and authoritative input; no status transition is inferred from fixture labels.
6. Digest tests distinguish syntax, metadata equality and Host byte-level recomputation; they never conflate digest domains.
7. Provenance/status independence is covered in both directions: a digest check can pass without provenance becoming trusted; provenance facts cannot set verification status.
8. Append-only revalidation is covered without rewriting prior facts.
9. Privacy/content boundary tests reject all unauthorized content paths without inventing a scanner, redaction or content-rejection subsystem.
10. Fixture completion does not authorize source admission, association expansion, a new profile or runtime implementation.

The current packet specifies fixture scenarios and expected dispositions. It does not claim that executable fixtures, test vectors, test code or CI tests have been implemented or run.

## 9. Traceability ledger

| EvidenceType | Source/producer gate | Association gate | Predicate source | Fixture coverage specified | Positive fixture status |
|---|---|---|---|---|---|
| request | Closed | None admitted | AUTH-30.6 §4.1 | Negative + boundary | Not permitted |
| policy | Closed | None admitted | AUTH-30.6 §4.2 | Negative + boundary | Not permitted |
| authorization | Closed | None admitted | AUTH-30.6 §4.3 | Negative + boundary | Not permitted |
| launch | Exact native_host + execution.start_failed@1 only | task_id + execution_attempt_id only | AUTH-30.6 §4.4 | Positive + negative + boundary | One narrow positive permitted |
| runtime | Closed | None admitted | AUTH-30.6 §4.5 | Negative + boundary | Not permitted |
| result | Closed | Reference semantics unresolved; no admitted tuple | AUTH-30.6 §4.6 | Negative + boundary | Not permitted |
| mock | Closed | None admitted | AUTH-30.6 §4.7 | Negative + boundary | Not permitted |
| import | All pairs rejected | None admitted | AUTH-30.6 §4.8 | Negative + boundary | Not permitted |

“Fixture coverage specified” means the scenarios are documented, not executed. The ledger intentionally does not fabricate test identifiers, data schemas, fixture registries or test-run results.

## 10. Recommended decision register

The project owner's standing instruction is applied. Recommended conservative option B is recorded without manual confirmation.

### A30.7-01 — Positive fixture eligibility
- A: Create positive fixtures for all eight EvidenceTypes based on semantic candidates.
- **B (recommended; recorded):** Positive Evidence fixtures are permitted only for already admitted source/producer/association combinations; currently only the exact launch special case.
- C: Omit positive fixtures entirely.
- **Recorded selection: B.**

### A30.7-02 — Rejected combinations
- A: Leave rejected source/association combinations undocumented.
- **B (recommended; recorded):** Every rejected source pair and prohibited association family receives negative fixture coverage; no negative fixture can imply future admission.
- C: Treat rejected combinations as boundary-only.
- **Recorded selection: B.**

### A30.7-03 — Unavailable and ambiguous inputs
- A: Expected failed status for any non-pass.
- **B (recommended; recorded):** Missing, unavailable, ambiguous, unsupported and contract-undefined inputs receive boundary fixtures with unverified/unresolved outcomes unless an exact owner contract defines otherwise.
- C: Ignore these cases until implementation.
- **Recorded selection: B.**

### A30.7-04 — Traceability granularity
- A: Trace fixtures only to EvidenceType.
- **B (recommended; recorded):** Trace through source, producer, owning record/event, association, authoritative input/version, predicate and expected disposition; mark missing links unresolved.
- C: Add new fixture IDs and schema fields now.
- **Recorded selection: B.**

### A30.7-05 — Fixture implementation
- A: Implement executable tests in this design stage.
- **B (recommended; recorded):** Keep AUTH-30.7 documentation-only; executable test implementation remains behind later implementation gates.
- C: Generate mock schemas and fixtures as runtime assets.
- **Recorded selection: B.**

### A30.7-06 — Coverage and admission
- A: Treat fixture completion as approval to expand source or association admission.
- **B (recommended; recorded):** Fixture completion proves only documented coverage; any source/association expansion requires a separate explicit owning-contract approval.
- C: Let passing fixtures bootstrap profile admission.
- **Recorded selection: B.**

### A30.7-07 — Launch positive scope
- A: Generalize launch positive fixture to launch success and runtime.
- **B (recommended; recorded):** Keep the sole positive fixture limited to launch + native_host + execution.start_failed@1 and its exact task/attempt association.
- C: Use process existence as generic launch proof.
- **Recorded selection: B.**

### A30.7-08 — Test evidence claims
- A: Describe documented fixture specifications as tests passed.
- **B (recommended; recorded):** Explicitly distinguish specified coverage from implemented/executed tests; make no CI or runtime test claim.
- C: Omit test execution status.
- **Recorded selection: B.**

## 11. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A30.7-01 | B | Positive Evidence fixture only for already admitted combinations; launch special case only. |
| A30.7-02 | B | Rejected source pairs and association families receive negative coverage. |
| A30.7-03 | B | Unavailable/ambiguous/unsupported/undefined receives boundary coverage and remains unverified. |
| A30.7-04 | B | Full source-to-predicate-to-disposition traceability; missing links remain unresolved. |
| A30.7-05 | B | Documentation-only; no executable tests or runtime assets. |
| A30.7-06 | B | Fixture completion does not widen admission. |
| A30.7-07 | B | Launch positive remains exact start-failure special case only. |
| A30.7-08 | B | Documented specifications are not tests run or passed. |

## 12. Handoff to AUTH-30.8

Next work package: **AUTH-30.8 — Profile/Check Identifier Allocation Readiness Audit.**

AUTH-30.8 may audit whether identifier allocation is ready, but must not allocate identifiers merely because this packet exists. It must verify:
- all preceding AUTH-30 gates are closed to the degree required by each type;
- each candidate profile has an admitted source/producer and association contract;
- each check has an exact owning contract, authoritative input/version, predicate, pass and definitive-failure semantics;
- unavailable/ambiguous/unsupported behavior is explicit;
- required fixture coverage is specified and traceable;
- unresolved source, association, lookup, lifecycle, digest and privacy contracts are not hidden by identifiers.

If prerequisites are absent, record “not ready” and retain no profile/check identifier. Do not create a placeholder ID, reuse evidence_v1/Result identifiers, or invent a generic profile.

AUTH-30.9 remains the implementation readiness review, including the independent WP00 E1 Windows 11 + Python 3.12 local acceptance hard gate.

## 13. Remaining unresolved items

The following remain unresolved and are not closed by fixture documentation:
- source/producer admission for request, policy, authorization, runtime, result, mock and import;
- physical Evidence associations and event-to-manifest mappings except the exact launch special case;
- exact lookup APIs, immutable record version encodings, tombstone and conflict semantics where absent;
- individually named runtime event mappings;
- Result lifecycle eligibility and exact Evidence-to-Result reference semantics;
- Host Mock producer contract and scenario/generator registries;
- Host Import receipt/transport contract, signature trust policy and all import source admission;
- Evidence size/media/charset/encoding limits and any content/byte transport;
- per-type digest applicability where not explicitly defined;
- profile/check IDs and versions;
- WP00 E1 Windows 11 + Python 3.12 local acceptance.

## 14. Safety and non-authorization

This packet is documentation-only. It does not:
- admit any new Evidence source_type pair or association tuple;
- create an Evidence producer, lookup API, fixture registry or executable test;
- add an event, payload field, metadata field, enum, ReasonCode, schema, manifest, DDL or migration;
- assign profile/check IDs or versions;
- authorize not_applicable;
- authorize binary Evidence, Base64, copied content, arbitrary paths, remote fetch, hidden temporary files or transient byte processing;
- authorize parsers, scanners, malware verdicts, archive extraction, redaction, DLP, quarantine or content rejection;
- authorize signature/certificate trust or external identity claims;
- alter retention, event semantics, Result semantics or runtime behavior;
- inspect historical assets;
- launch processes, activate Executors or issue/consume production credentials.

execution_enabled=false; all executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

Documentation-only fixture and traceability packet. No code or tests are changed or executed.
