# PR01-E AUTH-28.3 — EvidenceType authorization Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28.3-01 through A28.3-08 approved; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: existing EvidenceType `authorization` only
- Implementation: not authorized
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose and decision boundary

This packet translates the approved AUTH-27 per-EvidenceType governance direction into an owner-reviewable proposal for EvidenceType `authorization`. It defines candidate meanings, authoritative facts, verification boundaries, unavailable-input behavior, association questions and fixture requirements.

This packet does not approve or create a verification profile/check identifier or version, schema, manifest field, enum, ReasonCode, event payload, source allowlist, association tuple, storage mechanism, lifecycle transition, or runtime behavior. Candidate checks remain inactive until their exact predicates, authoritative inputs, failure semantics, profile/check version and fixtures are separately approved.

## 2. Binding constraints

The following approved decisions remain binding and are not reopened:

1. AUTH-24: Evidence remains metadata-only; `evidence.storage_ref=NULL`; `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`. No binary Evidence ingestion or storage is introduced.
2. AUTH-24: verification requirements are per EvidenceType; no universal profile is inferred. Every subsequently approved source/association combination requires positive, negative and boundary fixtures.
3. AUTH-25: unapproved association tuples fail closed. Required/optional/forbidden associations come only from owning event/domain contracts. Event-envelope and Evidence-manifest associations remain independent absent explicit mapping.
4. AUTH-25: supplied attempt and Result references must resolve and satisfy same-task constraints; task identity is never inferred from an attempt-only reference. Imported provenance does not authorize local linkage.
5. AUTH-26: initial status is `unverified` unless a per-type owner-approved contract explicitly says otherwise. `verified` requires all checks in the approved per-type profile to pass on authoritative inputs. `failed` is reserved for definitive failures. `not_applicable` requires explicit per-type approval. Re-verification is append-only and versioned.
6. AUTH-27: provenance and verification status are separate dimensions. Metadata-only completion can mean only what a future per-type profile precisely defines. No EvidenceType currently has approved `not_applicable` eligibility.
7. AUTH-28.1 and AUTH-28.2: Request and Policy Evidence approvals do not define Authorization Evidence semantics and must not be mechanically copied.
8. No new ReasonCode is created or inferred. Existing authorization-domain event/reason contracts remain owned by their respective specifications.

## 3. Scope and object boundaries

The existing EvidenceType value remains exactly `authorization`. This packet treats it as a metadata Evidence record that may describe or reference approved Host-authored authorization workflow facts. It does not assume that every item below is itself an Evidence object or that every lifecycle stage must be represented.

Keep these conceptual objects distinct:

| Concept | Meaning for this design | Verification boundary |
|---|---|---|
| Authorization request / workflow instance | Host-owned workflow context associated with a task and applicable revision | Existence and exact identity only if an owning contract exposes an authoritative record |
| Challenge and stage | A specific Host-issued challenge and its workflow stage/currentness | Check only against the authoritative challenge/workflow state; caller claims are not authority |
| Risk notice / acknowledgement | A stage-specific interaction fact, where defined by the owning workflow | A recorded acknowledgement does not prove the user read or understood the notice |
| Confirmation | Host-recorded result of the defined confirmation interaction and validation path | Does not prove legal identity, legal capacity, informed consent or legal agreement |
| Credential/token issuance | Host-authored issuance fact and non-secret identifier/lifecycle metadata | Issued does not mean consumed, valid now, or permission to launch |
| Credential/token consumption | Host-authored consumption fact under the owning single-use/lifecycle contract | Consumed does not prove process launch or execution |
| Revocation / expiry / invalidation | Authoritative lifecycle facts defined by the credential/challenge owner | Must not be inferred from local timestamps or caller assertions |
| Evidence registration | Metadata-only EvidenceCatalog registration | Does not create or mutate authorization workflow state |

The per-type owner must decide which of these concepts may be referenced by Authorization Evidence. This packet does not declare them all mandatory, optional, or representable.

## 4. Candidate verification dimensions

All rows are proposals, not active checks.

| Dimension | Candidate question | Required authority | Unavailable or ambiguous input |
|---|---|---|---|
| Metadata syntax | Does the registered metadata conform to the already approved Evidence contract? | Host-parsed metadata and exact approved schema/version | Remain unverified or reject according to the owning registration contract |
| Workflow identity | Does a referenced workflow/request resolve to one exact Host-owned authorization workflow? | Authoritative Host workflow record and stable identity rules | Unverified; never resolve by fuzzy task/title/time matching |
| Task/revision binding | Does the workflow's task digest/revision match the authoritative task revision it governs? | Host task revision and digest authority plus owning authorization binding contract | Unverified; caller-supplied digest is not authoritative |
| Stage/challenge consistency | Do claimed stage/challenge facts match the Host's authoritative challenge lifecycle and current workflow state? | Host challenge/workflow records and owning stage contract | Unverified if currentness or lifecycle cannot be established |
| Confirmation fact | Is the confirmation fact present and consistent with the authoritative Host record? | Host-authored confirmation fact and its owning interaction-validation contract | Do not infer confirmation from UI display, click, DOM or screenshot |
| Credential lifecycle | Do non-secret identifier and lifecycle claims match Host issuance/consumption/revocation facts? | Authoritative Host credential lifecycle records/events | Unverified; do not infer state from possession or caller assertion |
| Provenance | Which source facts did Host actually observe for the Evidence/workflow record? | Host-observed source context and approved source contract | Record no inferred trust; provenance is not a verification verdict |
| Secret exclusion | Does supplied metadata avoid prohibited credential material? | Explicitly approved input boundary and secret-handling contract | No new scanner, rejection behavior or ReasonCode is authorized here |
| Association | Are all supplied references admitted by the owning contract and bound to the same authorized scope? | Evidence association contract plus authoritative workflow/task records | Reject unapproved tuples; do not infer association propagation |

## 5. Authority model and prohibited inputs

### 5.1 Candidate authoritative sources

Subject to confirmation by the owning contracts, candidate authority may include:

- Host-owned authorization workflow state and immutable workflow identity;
- Host-authored challenge creation, invalidation, expiry and consumption facts;
- Host-authored risk-notice and confirmation facts;
- Host task revision and Host-computed task digest;
- Host-authored credential issuance, consumption and revocation facts;
- exact event/domain contract versions governing the above facts;
- Host-observed Evidence registration source context.

These are authority categories, not permission to add or alter event fields. The exact record/event identifiers and fields must be resolved from the owning contracts before any profile/check is assigned.

### 5.2 Non-authoritative claims

The following must not independently establish authorization facts:

- ChatGPT/extension DOM text, screenshots, transcripts, UI labels or caller-supplied approval statements;
- caller-supplied workflow, task, challenge or token identifiers without authoritative resolution;
- caller-supplied task digests or policy/authorization verdicts;
- a displayed prompt or risk notice as proof that it was read or understood;
- a button click or client-side event as proof of Host-validated confirmation;
- possession of a token/credential as proof of validity or consumption;
- imported provenance or source labels as proof of trusted origin;
- timestamps or lifecycle claims not confirmed by the authoritative Host owner.

A matching identifier or digest string is not, by itself, proof of provenance, user identity, confirmation, or credential validity.

## 6. Lifecycle semantics that must remain separate

The verification design must preserve these distinctions:

1. **Prompted is not acknowledged.** A notice being shown does not prove it was read or understood.
2. **Acknowledged is not identity proof.** A Host-recorded interaction fact does not establish the legal identity of the person interacting.
3. **Confirmed is not unrestricted consent.** `authorization.confirmed` (where defined by the owning event contract) records only the Host-validated fact specified by that contract. It does not prove legal capacity, informed consent, or a legally binding agreement.
4. **Issued is not consumed.** Credential issuance is a separate lifecycle fact from successful consumption.
5. **Consumed is not launched.** Consumption does not prove that a process was started.
6. **Launched is not executed successfully.** Launch observation does not prove correct runtime behavior, output correctness, or task completion.
7. **Revoked is not cancelled.** Preserve the approved AUTH-09 distinction: post-sign issuance cancellation is represented as revoked, not as a pre-issuance cancellation stage.
8. **Rejected operation determines replay category.** Preserve AUTH-10's approved distinction between duplicate consumption, challenge replay, and credential replay; do not collapse them into a generic replay inference.

No lifecycle fact may be synthesized from a later or adjacent stage.

## 7. Existing AUTH-09 / AUTH-10 decisions preserved

The following approved semantics are relevant constraints, not new Authorization Evidence permissions.

### 7.1 `cancel_stage`

- `authorization_request`: request-level cancellation before a stage challenge.
- `risk_notice`: R3/R4 risk-notice challenge stage.
- `confirmation`: single/final confirmation stage.
- Post-sign issuance cancellation is revoked, not cancelled.

### 7.2 `replay_type`

- `duplicate_consumption`: a successful consume followed by a second consume; identity is `token_id`.
- `challenge_replay`: submission of a used, expired, invalidated or non-current challenge; identity is `challenge_id`.
- `credential_replay`: non-consume credential-validation path with expired, revoked or invalid credential; identity is `token_id`.
- Categorize by the rejected operation, not merely by the credential/challenge label.

These semantics do not authorize new Evidence associations, payload fields or status transitions. Any reference to these facts must be grounded in the exact owning event/workflow contract.

## 8. Credential-secret and sensitive-material boundary

The existing design direction excludes credential secrets from ordinary audit Evidence. Candidate Authorization Evidence should remain limited to non-secret metadata and references.

The following must not be stored in Evidence or copied into an audit payload by this packet:

- raw token/credential values;
- signing secrets, HMAC keys or private keys;
- bearer credentials or reusable authentication material;
- challenge secrets or other one-time secret material;
- secret-bearing request/response bodies.

This packet does not define a secret scanner, redaction algorithm, rejection event, new ReasonCode, retention exception or temporary byte store. The exact handling behavior for secret-bearing input is an unresolved owner decision and must be specified by the owning input/security contract before implementation.

## 9. Association and lookup boundary

AUTH-25 remains binding. The current effective disposition for EvidenceType `authorization` is that no per-type task, attempt or Result tuple has been approved merely because authorization is task-related.

Candidate questions for the owner:

- Must an Authorization Evidence record bind to a single task revision, or can the owning workflow contract define a narrower/different scope?
- If a task reference is admitted, must it bind to the exact task revision/digest authorized by the workflow?
- May it reference a workflow/request/challenge/token identifier, and which owning contract authorizes each reference?
- Are any event-envelope associations explicitly mapped to Evidence-manifest associations?
- Are multiple challenges or credentials permitted for one Evidence record, or must each record resolve to one exact fact?

Until the owning contract explicitly admits a tuple, it remains rejected. No task, revision, workflow, challenge, token, attempt, Result, session or event association is inferred from another identifier. No new association field or tuple is proposed as approved.

## 10. Candidate fixtures

No fixture IDs or executable tests are created here. If the owner later approves a source/association/check combination, its profile package must include positive, negative and boundary fixtures at minimum:

| Fixture class | Scenario | Expected design outcome |
|---|---|---|
| Positive | Evidence reference resolves to the exact Host workflow fact and all approved bindings match | Eligible for verified only if every approved check passes |
| Negative | Workflow identifier does not resolve or resolves ambiguously | Not verified; deterministic mismatch only if the owning predicate defines it |
| Negative | Task digest/revision differs from Host-authoritative task revision | Definitive mismatch under an approved binding check |
| Boundary | Task digest is supplied but authoritative revision/digest input is unavailable | Unverified; no digest-only verification |
| Negative | Challenge is used, expired, invalidated or not current under the authoritative lifecycle | Compare only under the owning challenge contract; do not infer another replay category |
| Negative | Confirmation is claimed only by DOM, screenshot, click or imported text | No Host confirmation fact established |
| Boundary | Host records confirmation but identity/legal-consent facts are not part of the contract | Verify only the narrow recorded fact; no identity/legal inference |
| Boundary | Credential was issued but no authoritative consumption fact exists | Issued only; never infer consumed |
| Negative | Credential lifecycle claim conflicts with Host issuance/consumption/revocation facts | Definitive mismatch only under an approved lifecycle check |
| Boundary | Credential is consumed but no Host launch observation exists | No launch/execution inference |
| Negative | Secret-bearing credential material is presented as Evidence metadata | Handling awaits an explicit owning security/input contract; do not invent a ReasonCode |
| Negative | Cross-task, unapproved workflow/challenge/token or other association tuple is supplied | Reject/fail closed under AUTH-25 |
| Boundary | Provenance is known but trust/verification predicates are not approved | Preserve provenance separately; status remains unverified |

## 11. Owner decisions requested

The recommendations below are conservative proposals. No option is approved by this packet. The owner should select one option per item; any unresolved item remains open and cannot be implemented by inference.

### A28.3-01 — Meaning of Authorization Evidence

- **A:** Treat it as a generic record of any authorization-related activity, including user interaction and credential lifecycle.
- **B (recommended):** Treat it as metadata describing/referencing only explicitly identified Host-authored authorization workflow facts; do not assume every workflow stage or lifecycle object is an Evidence object.
- **C:** Restrict it to confirmation facts only.

### A28.3-02 — Authoritative verification basis

- **A:** Accept caller/extension-provided authorization claims if identifiers and digests are syntactically valid.
- **B (recommended):** Require exact resolution to Host-authoritative workflow/event records and owning contract versions; caller/DOM/import claims are not authority.
- **C:** Require a new independent authorization Evidence payload containing a complete copied workflow snapshot.

### A28.3-03 — Task and revision binding

- **A:** A task ID alone is sufficient for all authorization verification.
- **B (recommended):** Where the owning authorization contract binds authorization to a task revision, verify against that exact Host-authoritative revision/digest; do not generalize the binding to other workflows or invent an Evidence association tuple.
- **C:** Permit taskless/global authorization Evidence by default.

### A28.3-04 — Challenge and confirmation semantics

- **A:** UI prompt display/click may establish acknowledgement or confirmation.
- **B (recommended):** Only the exact Host-authored, contract-defined stage/challenge/confirmation fact may be verified; display, click, read, understanding, identity and legal consent are not inferred.
- **C:** Do not verify any challenge/confirmation-related facts within Authorization Evidence.

### A28.3-05 — Credential lifecycle scope

- **A:** Treat issuance as sufficient evidence of an active/consumed credential.
- **B (recommended):** Keep issuance, consumption, expiry, invalidation and revocation distinct; compare only non-secret lifecycle facts against their authoritative owner records.
- **C:** Exclude all credential lifecycle references from Authorization Evidence.

### A28.3-06 — Secret-bearing input handling

- **A:** Silently redact detected secrets and continue verification.
- **B (recommended):** Do not define scanner/redaction/rejection behavior here; require a separately approved owning input/security contract before such behavior is implemented, and never persist secret material in Evidence.
- **C:** Reject all Authorization Evidence registration whenever any secret-like pattern is detected, using an already approved owning rejection contract only if one exists.

### A28.3-07 — Association and multiplicity

- **A:** Allow task/workflow/challenge/token references and multiple lifecycle references by default.
- **B (recommended):** Admit only exact tuples explicitly authorized by owning contracts; preserve AUTH-25 fail-closed behavior and require fixtures for every approved combination.
- **C:** Prohibit all Authorization Evidence associations, including any currently defined by an owning contract.

### A28.3-08 — Verification status and unavailable facts

- **A:** Mark verified when any one authoritative authorization event is found.
- **B (recommended):** Mark verified only when every check in a future approved Authorization Evidence profile passes; missing/unavailable/ambiguous prerequisites remain unverified, and failed is reserved for definitive mismatch.
- **C:** Keep Authorization Evidence permanently unverified.

## 12. Recommended decision posture

Recommended choices are **B for A28.3-01 through A28.3-08**. They preserve the Host authority boundary, distinguish workflow facts from user identity and legal conclusions, keep credential lifecycle stages separate, prevent secret leakage, and avoid granting unsupported association permissions.

The recommendations do not assign a profile/check ID or authorize any runtime behavior. Even after owner decisions, the exact authoritative record set, predicates, field-level inputs, unavailable-input behavior, event mapping and positive/negative/boundary fixtures must be closed before profile approval.

## 13. Unresolved gates before any profile approval

The following remain mandatory open gates:

- [ ] Exact Host-authoritative authorization workflow records/events and their immutable identity/version rules.
- [ ] Exact task/revision/digest binding source and comparison semantics.
- [ ] Exact challenge stage/currentness/expiry/invalidation authority.
- [ ] Exact Host confirmation fact and the narrow meaning it records.
- [ ] Exact credential issuance/consumption/expiry/revocation authority and non-secret identifiers.
- [ ] Exact secret exclusion and secret-bearing input handling contract.
- [ ] Exact per-type source and association tuples, including event-to-manifest mapping where applicable.
- [ ] Exact predicates, required inputs, deterministic failure conditions and unavailable-input behavior.
- [ ] Positive, negative and boundary fixtures for every approved source/association/check combination.
- [ ] Only after the above: exact profile/check identifiers, immutable versions and status projection rules.

## 14. Closure and safety gate

- [x] Preserve the existing EvidenceType value `authorization`.
- [x] Preserve metadata-only Evidence and the fixed `evidence.registered@1` payload.
- [x] Separate workflow, challenge, acknowledgement, confirmation, credential issuance, consumption, revocation, launch and execution facts.
- [x] Preserve AUTH-09 `cancel_stage` and AUTH-10 `replay_type` approved semantics without extending them.
- [x] Preserve AUTH-25 fail-closed association rules.
- [x] Preserve AUTH-26/AUTH-27 status, provenance and per-type approval boundaries.
- [ ] Owner decisions A28.3-01 through A28.3-08.
- [ ] Exact owning-contract records, predicates, fields and fixtures.
- [ ] Authorization Evidence profile/check identifier and immutable version approval.
- [ ] Any implementation authorization (separate gate; not requested here).

Documentation-only. No runtime code, tests, schema, manifest, EvidenceType enum, status enum, ReasonCode, event payload, association permission, SQLite DDL, migration, secret scanner, redaction behavior, token behavior or process behavior is changed. No historic asset search is performed. No process is launched; no Executor is activated; no production credential is issued or consumed. `execution_enabled=false`; all executors remain disabled. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.


## 15. Owner approval record — AUTH-28.3

Owner approval received: 2026-12-11.

The owner approved the recommended option **B** for every decision in this packet:

| Decision | Approved option | Approved disposition |
|---|---|---|
| A28.3-01 | B | Authorization Evidence describes/references only explicitly identified Host-authored authorization workflow facts; it does not assume every workflow stage or lifecycle object is itself an Evidence object. |
| A28.3-02 | B | Verification requires exact resolution to Host-authoritative workflow/event records and owning contract versions; caller, DOM and imported claims are not authority. |
| A28.3-03 | B | Where the owning authorization contract binds authorization to a task revision, verification uses that exact Host-authoritative revision/digest. No Evidence association tuple is created or inferred. |
| A28.3-04 | B | Only exact Host-authored, contract-defined stage/challenge/confirmation facts may be verified. Display, click, read, understanding, identity and legal consent are not inferred. |
| A28.3-05 | B | Issuance, consumption, expiry, invalidation and revocation remain distinct; only non-secret lifecycle facts may be compared with authoritative owner records. |
| A28.3-06 | B | This packet does not define scanning, redaction or rejection behavior. A separate owning input/security contract is required before such behavior is implemented; secret material must not be persisted in Evidence. |
| A28.3-07 | B | Only exact association tuples explicitly authorized by owning contracts may be admitted. AUTH-25 fail-closed behavior remains binding; every approved combination requires fixtures. |
| A28.3-08 | B | A future approved Authorization Evidence profile may mark Evidence verified only when every approved check passes. Missing, unavailable or ambiguous prerequisites remain unverified; failed is reserved for definitive mismatch. |

### Approval scope and remaining gates

This approval accepts the semantic direction and boundaries above. It does **not** approve exact profile/check identifiers or immutable versions, exact predicates or field-level inputs, new Evidence fields, source allowlists, association tuples, event-to-manifest mappings, status transition implementations, ReasonCodes, schema/manifest changes, DDL, migrations, secret scanning/redaction/rejection behavior, token behavior or runtime behavior.

All unresolved gates in §13 remain mandatory before any Authorization Evidence verification profile can be approved. Positive, negative and boundary fixtures remain required for each subsequently approved source/association/check combination.

No implementation is authorized. PR #102 remains Draft and unmerged. No process is launched; no Executor is activated; no production credential is issued or consumed. `execution_enabled=false`; all executors remain disabled.
