# PR01-E AUTH-30.4 — Per-Type Authoritative Record and Metadata Contract Closure Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: conservative design decisions recorded; source admission, associations, profile allocation and implementation remain closed
- Date: 2026-12-11
- Target: PR #102 draft branch
- Inputs: AUTH-24 through AUTH-29; AUTH-28.1 through AUTH-28.8; AUTH-30.1 through AUTH-30.3
- Decision policy: the project owner's standing instruction applies; recommended conservative values are recorded without manual confirmation; missing authority remains unresolved and fail-closed
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose and outcome

AUTH-30.4 closes the per-EvidenceType design question: which existing Host-authoritative domain record or event may be consulted to describe an Evidence item, what identity/version is authoritative, and what can safely be concluded when that record cannot be resolved.

This packet does not create an Evidence producer, source admission, association tuple, lookup API, event mapping, metadata field, verification check or profile. It distinguishes a semantic authority candidate from permission to register or associate Evidence. AUTH-30.2 remains the source-admission gate; AUTH-30.3 remains the physical association and event-to-manifest gate.

The outcome is deliberately bounded:

1. Each of the eight existing EvidenceTypes has a type-specific authoritative-record candidate and explicit non-authoritative claims.
2. Exact lookup keys and versions are named only where an existing contract supplies them. Otherwise the lookup contract remains unresolved.
3. Missing, deleted, unavailable or ambiguous authority cannot be converted into a successful verification result.
4. Conflicting immutable records cannot be resolved by last-write-wins or by caller preference.
5. No new event, payload field, manifest field, enum, ReasonCode, schema, DDL, migration or runtime behavior is introduced.

## 2. Binding constraints

The following remain normative for this packet:

- EvidenceType remains request, policy, authorization, launch, runtime, result, mock and import.
- Evidence source_type remains native_host, firefox_extension, user_interaction, executor_observation, imported, mock and chatgpt_dom.
- AUTH-24/AUTH-30.2 source admission remains closed except the exact launch + native_host + execution.start_failed@1 case.
- AUTH-25/AUTH-30.3 association admission remains closed except the exact launch Evidence case requiring task_id + execution_attempt_id. host_session_id remains event-envelope-only.
- Request task-revision semantics and policy evaluation identity may be resolved semantically only within their task/evaluation-scoped use cases; they do not create manifest fields or physical tuples.
- Authorization workflow identifiers are not universal Evidence associations.
- Runtime event catalog membership does not itself admit Evidence.
- Result Evidence remains reference-only and Result/Evidence verification remains independent.
- Mock Evidence does not inherit Mock Result association or lifecycle rules.
- Import Evidence does not authenticate external origin and has no admitted source pair or local association tuple.
- Evidence remains metadata-only; evidence.storage_ref=NULL; evidence.registered@1 retains exactly evidence_type, source_type and evidence_digest.
- Initial verification status remains unverified. Verified requires every later-approved per-type check to pass on authoritative inputs; failed requires a definitive approved failure; unavailable/ambiguous prerequisites remain unverified; not_applicable remains unavailable absent explicit per-type approval.
- Provenance and verification status are independent dimensions.
- Existing immutable records and append-only audit facts are not rewritten to resolve a conflict.

## 3. Authority vocabulary

For this packet:

- **Authoritative record** means a record owned by the Host/domain contract whose identity, lifecycle and semantics are defined by that contract. It does not mean that every EvidenceType may currently register or reference it.
- **Host-observed fact** means a fact the Host itself records under an exact existing event/domain contract.
- **External/caller claim** means an identifier, digest, source label, timestamp, filename, path, status or narrative supplied by a caller, Extension, DOM, Executor, imported object or other non-authoritative source.
- **Semantic lookup** means resolving a domain concept (for example, the immutable request revision or exact policy evaluation) without creating a new Evidence manifest association field.
- **Physical association** means a persisted Evidence-manifest tuple. It remains governed exclusively by AUTH-30.3 and the owning contract.
- **Unresolved** means there is not enough existing contract authority to define a deterministic lookup, identity, version or lifecycle predicate. Unresolved is not an invitation to infer or implement.

A Host-generated record is not automatically an admitted Evidence producer. An existing event is not automatically an Evidence registration event. A record's existence does not itself establish source trust, association permission, verification status or content correctness.

## 4. Cross-type record-resolution behavior

The following default behavior applies unless an exact existing owning contract specifies a stricter outcome:

| Resolution condition | Design disposition |
|---|---|
| Exact authoritative record resolves uniquely and its owning contract/version is known | Candidate input only; use is still limited by source, association and later check approval. |
| Record does not exist | No successful check; remain unverified. Registration/association rejection applies where the owning contract requires existence. |
| Record was deleted or is no longer retained | Treat as unavailable unless the owning lifecycle contract defines an authoritative tombstone/reference rule. Do not infer that deletion means invalidity or success. |
| Record store/service is unavailable | Remain unverified; do not substitute caller data, cache claims or a different record. |
| More than one record matches or identity is ambiguous | Remain unverified; do not choose the newest, first, closest or caller-preferred record unless an existing owning contract defines that exact resolution rule. |
| Record identity resolves but its required version/representation is unknown | Remain unverified; do not compare across guessed versions. |
| Immutable identity is presented with conflicting contents or metadata | Preserve the original immutable fact; use only an existing conflict contract. No overwrite, merge or last-write-wins. |
| Caller/DOM/imported metadata disagrees with the Host record | Host record remains the candidate authority; disagreement is not automatically a definitive failure unless a later approved predicate defines the comparison and its failure semantics. |

The phrase “remain unverified” describes the verification disposition only. It does not override a source-registration or association rule that requires rejection.

## 5. Per-type authoritative record and metadata contract

### 5.1 request

**Meaning.** Request Evidence is metadata describing or referencing a particular immutable request revision. It is not assumed to contain the request body.

**Authoritative candidates already identified by AUTH-28.1 and AUTH-30.2:**
- Host-owned immutable task revision;
- Host-computed digest for that exact revision;
- Host-authored task receipt and revision facts;
- Host-authored schema/protocol validation fact tied to the same task revision;
- exact approved protocol/schema and canonicalization version applicable to that revision.

The task domain distinguishes task.received, task.schema_validated, task.validation_failed and task.revision_created. A validation fact for another revision or unsupported schema version is not interchangeable.

**Identity and version.** The semantic revision identity is task_id + request_revision when the use case is task-revision-scoped. The revision must resolve to one immutable revision in the authoritative task repository. The exact storage lookup/API, immutable record version encoding and retention/tombstone behavior are not defined by this packet. AUTH-30.3 does not authorize a universal task_id/request_revision Evidence manifest tuple.

**Metadata boundary.** Only metadata already authorized by the existing Evidence contract may be represented. A caller-supplied task_digest, request_id, revision label, source label, DOM body, screenshot, transcript or imported claim is not authoritative. A Host-recorded revision digest is a metadata fact; it is not byte-level verification unless Host has the exact bytes and recomputes under the approved representation and algorithm.

**Unavailable/conflict behavior.** Missing, deleted, unavailable or ambiguous revision/validation facts remain unverified. A validation event for a different revision cannot be substituted. Conflicting immutable revision facts are not overwritten. Exact failure predicates remain for AUTH-30.5/30.6.

**Still unresolved.** Exact request Evidence producer/source pair, registration event mapping, physical association representation, repository lookup contract, record retention/tombstone semantics and profile/check identifiers.

### 5.2 policy

**Meaning.** Policy Evidence describes or references one exact Host policy evaluation and the immutable policy/catalog snapshot used by that evaluation. Verification must not re-run policy evaluation.

**Authoritative candidates already identified by AUTH-28.2 and AUTH-30.2:**
- Host-authored policy evaluation fact;
- exact immutable policy/catalog snapshot used by that evaluation;
- policy identity/version/digest as recorded by the authoritative catalog;
- decision/reason information only where the exact owning contract actually records those fields.

**Identity and version.** An evaluation-scoped use case must resolve to one exact Host policy evaluation. The snapshot identity/version must be the exact immutable snapshot bound to that evaluation. The physical Evidence association and evaluation lookup key are owned by the relevant domain/event contract; AUTH-30.3 does not authorize a new evaluation_id manifest field or tuple. The exact repository/API, evaluation identity format and snapshot retention/tombstone behavior remain unresolved unless already specified by the owning contract.

**Metadata boundary.** Caller-supplied allow/deny, policy name, version, digest, reason or “evaluated” label is not a Host policy decision. Catalog membership alone does not admit Evidence registration. A policy identity/digest is not proof that the evaluation used that snapshot unless the Host evaluation record binds them.

**Unavailable/conflict behavior.** Missing, deleted, unavailable or ambiguous evaluation/snapshot remains unverified. Do not select another evaluation or current catalog version as a substitute for the exact historical snapshot. Conflicting immutable snapshot identity/content is not resolved by last-write-wins.

**Still unresolved.** Policy Evidence producer/source admission, exact evaluation record lookup contract, event-to-Evidence mapping, physical association representation, snapshot retention/tombstone semantics and profile/check identifiers.

### 5.3 authorization

**Meaning.** Authorization Evidence describes or references Host-owned authorization workflow facts. It does not collapse prompting, acknowledgement, confirmation, identity proof, legal consent, credential issuance, consumption, launch, revocation, expiry or invalidation into one state.

**Authoritative candidates already identified by AUTH-28.3 and AUTH-30.2:**
- Host-owned authorization workflow state;
- Host-owned challenge lifecycle facts;
- Host-authored risk-notice and confirmation facts;
- Host-owned task revision/digest facts where the exact authorization contract binds them;
- non-secret credential lifecycle facts under the exact owning credential contract;
- exact versions of the workflow/challenge/credential contracts.

**Identity and version.** The relevant identity is the exact workflow object and stage/challenge/credential object named by the owning authorization contract. authorization_request_id, challenge_id, token_id and other workflow identifiers are not universal Evidence association fields. No generic mapping from any such identifier to task_id, execution_attempt_id or result_id is authorized. Secret credential material is outside the metadata contract and must not be copied into Evidence.

**Metadata boundary.** Extension display/click/read state, DOM text, screenshots, transcripts, caller assertions, imported workflow histories and UI state do not prove Host authorization facts. Prompted != acknowledged; acknowledged != identity proof; confirmed != unrestricted/legal consent; issued != consumed; consumed != launched; revoked != cancelled.

**Lifecycle distinctions.** AUTH-09 cancel_stage and AUTH-10 replay_type decisions remain as previously approved. A post-sign issuance cancellation is represented as revoked rather than cancelled. Duplicate consumption, challenge replay and credential replay remain distinct conditions. This packet does not create new workflow stages or reinterpret those decisions.

**Unavailable/conflict behavior.** Missing, deleted, unavailable, stale or ambiguous workflow/challenge/credential facts remain unverified unless the exact owning contract defines a definitive invalid state. Do not infer a later stage from an earlier stage or from UI activity. Conflicting immutable workflow facts require the existing owner-defined conflict behavior; no synthetic state is created.

**Still unresolved.** Exact authorization Evidence producer/source admission, per-use-case record/event mapping, lookup and lifecycle contract versions, non-secret metadata representation, physical association tuple and profile/check identifiers.

### 5.4 launch

**Meaning.** Launch Evidence is narrowly limited to the existing Host-authored launch Evidence associated with execution.start_failed@1.

**Authoritative record.** The exact Host record is the record/fact governed by the existing execution.start_failed@1 contract and M2.7.3 §5.2.4 process-creation failure semantics. The Host must establish the process-creation failure condition under that contract. PID absence alone, permission denial without authoritative proof, uncertain process creation or a Host crash in the creation window is not sufficient.

**Identity and version.** The event contract is execution.start_failed@1. The exact Evidence source is native_host. The Evidence association for this one use case requires task_id + execution_attempt_id, with both resolving under the owning contract. host_session_id is required at the event-envelope level but is not thereby added to the Evidence manifest.

**Metadata boundary.** Do not generalize this exception to other launch events, launch success, process existence, runtime observations or other source types. A process identifier or launch result supplied by a caller/Extension/Executor is not a substitute for the Host-authored failure record.

**Unavailable/conflict behavior.** If the exact event/record or required same-task attempt cannot be resolved, the use case does not satisfy the admitted special case. Ambiguous process-creation outcome does not qualify as start_failed. Conflicts follow the existing event/identity contract; no new launch conflict event or ReasonCode is introduced.

**Still unresolved.** Any broader launch Evidence contract, additional launch event mapping, or any source/association expansion beyond this exact special case. No broader mapping is proposed here.

### 5.5 runtime

**Meaning.** Runtime Evidence may describe only individually named Host-established runtime observations under exact owning event contracts. It is not a generic container for process output, Executor assertions or execution success.

**Authoritative candidates already identified by AUTH-28.5 and AUTH-30.2:**
- individually named Host runtime-observation event records;
- the exact event contract/version and Host-established facts carried by that record;
- any task/attempt identity only where the event/domain contract itself supplies and authorizes it.

Runtime event catalog membership alone does not admit Evidence. Each event-to-Evidence mapping and source producer contract must be approved individually. Executor-originated content remains a separate non-authoritative source component unless a distinct Host validation contract is approved.

**Identity and version.** The authoritative identity is the exact Host observation record under its named event contract/version. There is no universal runtime event, universal ordering rule or blanket task/attempt association. Event-envelope associations do not propagate into Evidence manifest associations. The lookup path and immutable record version must be taken from each owning event contract; no common runtime record schema is invented.

**Metadata boundary.** A Host observation can establish only the fact defined by its event contract. Progress, completion, process exit, stop, task success and Result success remain distinct. Unknown process or side-effect state remains unknown. Runtime output summaries, content, privacy and secret-handling contracts are not created by this packet.

**Unavailable/conflict behavior.** Missing/unavailable/ambiguous observation records remain unverified. Do not infer event ordering across different event types or synthesize a missing observation. Duplicate/conflicting records are handled only by their owning event contract; no universal deduplication rule is introduced.

**Still unresolved.** Exact individually named runtime event allowlist for Evidence mapping, producer/source admission, per-event identity/lookup/version, event-to-manifest mapping, output-summary schema/privacy contract and profile/check identifiers.

### 5.6 result

**Meaning.** Result Evidence is reference-only in its initial approved scope: metadata referencing one existing Result. It does not copy Result content or become a Result verification record.

**Authoritative candidates already identified by AUTH-28.6:**
- immutable Host Result identity/record;
- Result task/attempt association records where an exact owning tuple permits checking;
- Result lifecycle facts and retention/reference rules only where the owning Result contract defines them;
- Result digest fields only when a future Evidence-specific contract names the exact field and representation.

WP07 defines the Result lifecycle as distinct receipt, normalization and verification stages, including result.received@2, result.normalized@2, result.verification_passed@2 and result.verification_failed@2. These Result facts remain distinct from Evidence verification. Result payload_digest, result_digest and Evidence digest are not interchangeable.

**Identity and version.** At most one corresponding Result reference candidate is allowed, and only where the exact owning Result contract permits it. The referenced Result must exist and satisfy same-task constraints. No multi-Result reference, event-envelope propagation or cross-task reference is authorized. Exact Result lifecycle eligibility remains unresolved until an owning lifecycle rule defines eligible states, retention and reference behavior.

**Metadata boundary.** Result.source_type and Evidence.source_type are independent. A Result's verification projection cannot set Evidence verification status. A Result digest may be read as an authoritative Result metadata fact only if a future Evidence contract explicitly names the field and meaning; this does not independently verify Result bytes. No Result body, payload copy, binary Evidence, Base64 or storage_ref is authorized.

**Unavailable/conflict behavior.** Missing or ambiguous Result identity remains unverified and fails any owning rule requiring a resolvable Result. A deleted/expired/cleanup-candidate Result cannot be declared eligible or ineligible without the owning lifecycle rule. Conflicting immutable Result/Evidence identity does not overwrite the original; only existing conflict events/ReasonCodes may be used.

**Still unresolved.** Evidence source admission, exact Result reference field/lookup contract, lifecycle eligibility and retention behavior, digest relationship, and Evidence-specific profile/check identifiers.

### 5.7 mock

**Meaning.** Mock Evidence is metadata describing a simulation recorded by an approved Host Mock harness. It is distinct from Mock Result and never represents real execution.

**Authoritative candidates already identified by AUTH-28.7 and AUTH-30.2:**
- Host-authored immutable simulation record;
- exact approved Host Mock producer contract and event/record mapping;
- scenario catalog and generator/version registry only if a separate authoritative registry contract is approved and available.

No scenario catalog or generator/version registry is approved by this packet. A free-form scenario/generator label, mock_only marker or Result.source_type=mock is not proof of Host Mock provenance.

**Identity and version.** The simulation identity and producer/version must come from the exact Host Mock contract. Scenario and generator identities can be checked only against a separately approved immutable registry with defined ownership, versioning and lifecycle. The exact simulation record key, lookup API, immutable version and retention/tombstone behavior remain unresolved. No fixture registry, generator registry or schema is created here.

**Metadata boundary.** Mock simulation recorded != real execution launched. Mock Evidence or Mock Result cannot create a real execution attempt, execution verification, authorization state or real task-success fact. Mock Result task/no-attempt semantics do not transfer to Mock Evidence.

**Unavailable/conflict behavior.** Missing Host simulation record, absent/unapproved registry, unavailable registry or ambiguous scenario/generator identity remains unverified. A caller label cannot fill the gap. Conflicting immutable simulation records cannot overwrite the original or silently change scenario, generator, source, digest or association.

**Still unresolved.** Host Mock producer/source admission, exact simulation record/event mapping, scenario/generator registry contracts, record identity/lifecycle, association tuple and profile/check identifiers.

### 5.8 import

**Meaning.** Import Evidence describes external material and Host-observed receipt metadata. It does not authenticate external origin, author, path, source application, account, timestamp, embedded history, signature or factual content.

**Authoritative candidate.** A future import contract may identify a Host receipt fact as authoritative for the limited proposition that the Host import boundary received/accepted an item under that contract. No such exact transport/receipt producer contract or registration mapping is approved yet. The exact Host receipt identity, immutable record, receipt time source, event mapping and lookup path remain unresolved.

**Identity and version.** External IDs, filenames, paths, timestamps and embedded task/attempt/Result identifiers are untrusted claims. The receipt identity must be Host-owned and defined by a future owning contract; this packet does not add a receipt timestamp, receipt ID, payload field or manifest field. Imported item identity, duplicate handling and receipt retry semantics remain unresolved.

**Metadata boundary.** A source-provided digest is distinct from a Host-recomputed digest. If exact bytes are unavailable to Host, a supplied digest can receive syntax treatment only and cannot establish byte-level verification. If a future approved import flow makes exact bytes available, a separately approved algorithm, representation and expected-digest authority are required before recomputation can support a check. A Host-computed digest establishes byte consistency only, not origin or truth. No external signature/certificate trust policy is approved. No parser, content scanner, archive extraction, remote resource resolution, binary Evidence storage or copied content is authorized.

**Source and association boundary.** All seven current Evidence source_type pairs for EvidenceType import remain rejected, including import × imported. No local task_id, execution_attempt_id or result_id association is admitted. Imported metadata cannot create local linkage even if embedded IDs happen to match local records.

**Unavailable/conflict behavior.** Missing/unavailable/ambiguous Host receipt facts remain unverified; they do not establish accepted receipt. Duplicate or conflicting imports must not overwrite prior immutable Evidence or rewrite provenance. Exact conflict behavior remains unresolved until an owning contract exists.

**Retention.** AUTH-24's Import Evidence metadata retention remains 90 days after import, followed by cleanup review eligibility rather than automatic deletion. The exact Host-owned clock source remains tied to the future import contract. Audit, Result and live references may block cleanup. This does not authorize binary retention.

**Still unresolved.** Import transport/receipt boundary and identity, producer/source admission, registration mapping, metadata representation, local association, format/schema, digest contract, signature trust policy, duplicate/conflict behavior and profile/check identifiers.

## 6. Metadata and identity field boundary

This packet does not define a new metadata schema. The following distinctions are binding:

| Concept | Authority rule |
|---|---|
| EvidenceType and Evidence source_type | Existing catalog values only; source_type admission remains governed by AUTH-30.2. |
| evidence_digest | Existing Evidence metadata only; its representation and verification meaning remain subject to AUTH-30.5. |
| task_id / execution_attempt_id / result_id | Physical Evidence associations only where AUTH-30.3 and the owning contract explicitly permit the exact tuple. |
| request_revision | Immutable task-revision semantic identity for scoped request use cases; no new manifest field is authorized. |
| policy evaluation/snapshot identity | Resolved through the exact owning policy contract; no new evaluation_id manifest field is authorized. |
| authorization workflow/challenge/credential IDs | Distinct domain identifiers; no universal Evidence association mapping. |
| runtime event identity | Exact named event contract/version; no generic runtime identity field or mapping. |
| Result identity | One corresponding Result reference only where the exact owning contract permits it. |
| Mock simulation/scenario/generator identity | Host Mock record and separately approved registries only; no registry is created here. |
| Import receipt identity/time | Host-owned only if a future receipt contract defines it; no new field or event is created here. |
| Caller/DOM/imported/Executor labels and IDs | Claims, not Host authority. They cannot create identity or resolve an ambiguous Host record. |

## 7. Cross-type conflict, duplicate and immutability rules

1. Do not overwrite an existing immutable task revision, policy snapshot/evaluation, authorization workflow fact, launch event, runtime observation, Result or Mock simulation record to make Evidence agree.
2. Do not merge two records because their labels, digests or caller-supplied identifiers match.
3. Do not choose a “latest” record unless the owning contract explicitly defines that exact selection rule and the use case calls for it.
4. Do not infer event ordering across unrelated event types.
5. Do not turn a missing record into a negative fact. Missing/unavailable/ambiguous normally means unverified, not failed.
6. A definitive mismatch may become failed only after AUTH-30.5/30.6 approves the exact compared values, authoritative source, version and failure predicate.
7. Use only existing conflict events and admitted ReasonCodes where their owning contract applies. This packet creates no conflict event or ReasonCode.
8. Audit history remains append-only. Revalidation must not rewrite prior verification facts.

## 8. Decision register — recommended values recorded

The project owner's standing instruction is applied. The recommended conservative option B is recorded for every decision below; unresolved contracts remain unresolved.

### A30.4-01 — Request authoritative identity
- A: Treat caller task/revision/digest claims as sufficient identity.
- **B (recommended; recorded):** Use the Host immutable task revision and Host-authored receipt/validation facts; task_id + request_revision is semantic identity only for task-revision-scoped use cases; do not create a manifest tuple.
- C: Add a new request Evidence revision field and lookup event now.
- **Recorded selection: B.**

### A30.4-02 — Policy evaluation authority
- A: Re-run current policy and compare its current decision.
- **B (recommended; recorded):** Resolve one exact Host policy evaluation and the immutable snapshot bound to it; never re-evaluate as a substitute for historical authority.
- C: Trust caller policy/version/digest labels.
- **Recorded selection: B.**

### A30.4-03 — Authorization lifecycle authority
- A: Treat UI acknowledgement/confirmation as authorization proof.
- **B (recommended; recorded):** Use exact Host-owned workflow, challenge, confirmation and non-secret credential lifecycle facts; preserve stage distinctions and exclude secrets.
- C: Create a universal authorization Evidence ID/association schema.
- **Recorded selection: B.**

### A30.4-04 — Launch authority
- A: Generalize launch Evidence to all launch outcomes.
- **B (recommended; recorded):** Preserve only the exact Host-authored execution.start_failed@1 special case and its approved association; do not broaden event or source admission.
- C: Use Extension/Executor process claims as launch authority.
- **Recorded selection: B.**

### A30.4-05 — Runtime authority
- A: Treat all runtime catalog events and Executor output as Evidence authority.
- **B (recommended; recorded):** Require individually named Host-observation contracts and explicit event-to-Evidence mapping; catalog membership and Executor content alone do not qualify.
- C: Introduce one generic runtime record contract.
- **Recorded selection: B.**

### A30.4-06 — Result authority
- A: Copy Result content into Evidence and inherit Result verification.
- **B (recommended; recorded):** Keep Result Evidence reference-only, at most one corresponding Result under an exact owning tuple; Result lifecycle eligibility remains unresolved until its owner contract defines it; Result and Evidence verification remain independent.
- C: Permit multiple Result references inferred from event envelopes.
- **Recorded selection: B.**

### A30.4-07 — Mock authority
- A: Trust mock labels and caller-supplied scenario/generator names.
- **B (recommended; recorded):** Require an exact Host Mock simulation record and separately approved registries for scenario/generator checks; keep Mock isolated from real execution; absent registry authority remains unresolved.
- C: Create scenario and generator registries in this packet.
- **Recorded selection: B.**

### A30.4-08 — Import authority and receipt
- A: Treat external origin/signature claims as authoritative.
- **B (recommended; recorded):** Treat only a future exact Host receipt fact as authoritative for receipt; keep external claims untrusted, preserve current rejection of all import source pairs and local associations, and do not create a receipt event/schema here.
- C: Admit import × imported and add receipt metadata fields now.
- **Recorded selection: B.**

## 9. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A30.4-01 | B | Host immutable task revision; semantic scoped identity only; no manifest tuple. |
| A30.4-02 | B | Exact Host policy evaluation and immutable bound snapshot; no re-evaluation. |
| A30.4-03 | B | Host-owned workflow/challenge/confirmation/non-secret lifecycle facts; preserve distinctions. |
| A30.4-04 | B | Preserve only launch + native_host + execution.start_failed@1. |
| A30.4-05 | B | Individually named Host runtime observation contracts; no generic runtime authority. |
| A30.4-06 | B | Reference-only Result Evidence; independent verification and unresolved lifecycle eligibility. |
| A30.4-07 | B | Host Mock simulation record; registry checks only if separately approved; real-execution isolation. |
| A30.4-08 | B | Host receipt fact only under future contract; external claims untrusted; import source/association gates stay closed. |

## 10. Remaining gates and handoff

AUTH-30.4 closes the conservative authority-selection direction but does not supply missing owning contracts. The following remain open:

- AUTH-30.5: exact digest field/object, algorithm, representation, Host byte availability and privacy/content boundary.
- AUTH-30.6: exact per-type check predicates, authoritative input versions, definitive failure and unavailable semantics.
- AUTH-30.7: positive/negative/boundary fixtures and full traceability for each admitted combination.
- AUTH-30.8: per-type profile/check identifier allocation readiness; no identifier may be assigned before preceding gates close.
- AUTH-30.9: implementation readiness review, including independent WP00 E1 Windows 11 + Python 3.12 local acceptance evidence.
- Exact source/producer admission and association contracts remain closed as recorded by AUTH-30.2 and AUTH-30.3.
- Exact lookup APIs, tombstone semantics, retention eligibility and conflict mappings remain unresolved wherever this packet identifies them as such.

**Next planned work package: AUTH-30.5 — Digest, Content Availability and Privacy Boundary Closure.**

## 11. Safety and non-authorization

This packet is documentation-only. It does not:
- admit any new Evidence source_type pair;
- create or widen an association tuple;
- add an event, payload field, metadata field, enum, ReasonCode, Schema, Manifest, Registry, DDL or migration;
- define a lookup API, producer, receipt mechanism, parser, scanner, signature subsystem or storage system;
- assign an Evidence verification profile/check ID/version;
- authorize not_applicable;
- authorize binary Evidence, Base64, arbitrary paths, remote fetch, copied Result content or persistent imported content;
- alter event semantics, retention rules or runtime behavior;
- inspect historical assets;
- launch a process, activate an Executor or issue/consume a production credential.

execution_enabled=false; all executors remain disabled. PR #102 must remain Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

Documentation-only decision packet. No code or tests are changed.
