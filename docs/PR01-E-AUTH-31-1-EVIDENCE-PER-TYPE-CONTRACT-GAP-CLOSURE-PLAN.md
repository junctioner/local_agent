# PR01-E AUTH-31.1 — Evidence Per-Type Contract Gap Closure Plan

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: planning completed; no Evidence contract, source pair, association, profile, check ID or version newly admitted
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Inputs: AUTH-24 through AUTH-30.9; M2.7.3; M2.9.6; M2.10.12
- Decision policy: apply the project owner's standing instruction; use the recommended conservative value without manual confirmation
- Scope: sequence and dependency plan for closing the remaining authority contracts for the eight existing EvidenceTypes
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors and production credential issuance remain disabled

## 1. Purpose and determination

AUTH-30.9 concluded that PR01-E Evidence verification implementation remains BLOCKED. WP00 E1 is PASS / CLOSED; the remaining blockers are per-type authority and lifecycle gaps, not the local engineering baseline.

AUTH-31.1 converts the AUTH-30 findings into a dependency-ordered closure plan. It does not attempt to solve all eight EvidenceTypes in parallel and does not treat semantic candidates, event catalog rows, fixture specifications or existing enum members as implementation authority.

**Planning determination:**
1. Preserve the existing eight-value EvidenceType enum and seven-value Evidence source_type enum.
2. Preserve the sole admitted source/event use case: launch + native_host + execution.start_failed@1.
3. Preserve its exact Evidence association tuple: task_id + execution_attempt_id. The event envelope's host_session_id remains event-level and is not copied into the Evidence manifest.
4. No other source pair or association tuple is admitted.
5. No Profile ID, Check ID or version is allocated.
6. The first contract-closure work package should be a bounded launch start-failure vertical slice, because it is the only use case with an admitted producer/source/event and association. This is a design sequencing choice, not a finding that launch is implementation-ready.
7. All other EvidenceTypes remain blocked until their own source, association and authoritative-record gates are closed.

## 2. Binding baseline and authority hierarchy

The following documents remain the controlling design inputs within their stated scopes:

| Authority | What it controls | What it does not authorize |
|---|---|---|
| M2.7.3 §5.2 / §5.2.1 | Event names, semantics, producer, event-level required associations, payload/outcome and idempotency | General Evidence source admission or Evidence-manifest association propagation |
| M2.7.3 §8.1–§8.4 | Evidence family, manifest concepts, metadata/storage and lifecycle boundaries | A complete per-type producer, lookup, verification or profile contract |
| M2.9.6 | Field-level event schema and EventStore/UoW implementation constraints | A second event catalog or inferred Evidence profile |
| M2.10.12 WP07 | Result/Evidence pipeline design candidates and immutable/append-only boundaries | Expansion of the M2.9.6 EvidenceType enum or unapproved source/association pairs |
| AUTH-24 / AUTH-25 | Existing Evidence catalog authority and association audit | Missing per-type producer/lookup/lifecycle contracts |
| AUTH-30.2 / AUTH-30.3 | Current fail-closed source matrix and association disposition | Any new source pair or association tuple |
| AUTH-30.4 / AUTH-30.5 | Per-type authority candidates and metadata/privacy boundary | New lookup API, bytes ingestion, storage reference or content-processing behavior |
| AUTH-30.6 / AUTH-30.7 | Candidate predicate/status boundaries and fixture specifications | Executable profile, passed tests or implementation authorization |
| AUTH-30.8 / AUTH-30.9 | Identifier readiness and implementation readiness | Profile/check allocation, implementation, PR merge or Executor activation |

If two documents appear inconsistent, do not silently reconcile them by implementation. Identify the exact owner and revision that controls the disputed contract, then record a separately approved resolution. AUTH-31 work must not create a second normative event or Evidence catalog.

## 3. Cross-cutting closure gates

Every EvidenceType/use case must pass these gates in order. A gate can be marked closed only by citing an existing authoritative contract or by recording an explicit owner-approved contract revision.

| Gate | Required closure artifact | Fail-closed disposition while open |
|---|---|---|
| G1 — Use-case boundary | One exact EvidenceType and narrowly stated proposition/use case; explicit exclusions | Do not generalize from category names or examples |
| G2 — Source/producer authority | Exact source_type, producer identity, owning event/domain contract and Host-authoritative fact | Reject unadmitted source pair |
| G3 — Association | Exact manifest tuple and event-to-manifest mapping, including cardinality and same-task rules | Reject unapproved tuple; no event-field propagation |
| G4 — Authoritative record | Record owner, immutable identity, exact lookup key, uniqueness and version semantics | No caller/cache/DOM substitute; remain unverified or reject where admission requires |
| G5 — Lifecycle and conflict | Missing/deleted/unavailable/ambiguous/tombstone/conflict behavior and append-only handling | No last-write-wins, guessing or silent replacement |
| G6 — Digest and metadata | Exact representation, algorithm and whether actual bytes are available; metadata-only/privacy boundary | No byte-level claim from digest strings; no content ingestion |
| G7 — Predicate and status | Complete deterministic check set, pass and definitive-failure conditions, unavailable behavior, revalidation semantics | No verified/failed promotion by inference |
| G8 — Identifier/version lifecycle | Profile/Check ID ownership, uniqueness, version compatibility and historical behavior | Allocate no IDs or versions |
| G9 — Fixtures and traceability | Positive, negative and boundary fixture definitions tied to each approved contract | Specs are not executed tests; no implementation readiness |
| G10 — Scoped readiness | Evidence that all applicable gates are closed and explicit separate implementation authorization | Remain BLOCKED |

G1–G10 are a planning checklist, not new runtime states, schema fields or registry records.

## 4. Per-type gap register

### 4.1 request

- Current disposition: all request source pairs rejected; no physical manifest tuple admitted.
- Existing authority candidate: immutable Host task revision, Host-computed revision digest and Host-authored validation facts bound to that exact revision.
- Remaining closure:
  1. identify the owning task-revision contract and its authoritative immutable record;
  2. establish exact lookup key, revision identity/version, uniqueness and retention/tombstone behavior;
  3. determine whether an exact producer/source pair can be admitted without relying on caller/DOM/imported request content;
  4. only then decide whether a physical Evidence association is necessary and explicitly authorize it;
  5. close revision-specific validation predicate, digest representation and revalidation behavior.
- Prohibited inference: semantic task_id + request_revision identity does not create a manifest tuple; a caller-supplied digest or request body is not Host authority.
- Dependency: task revision and validation owning contracts must be located and reconciled before any source or association proposal.

### 4.2 policy

- Current disposition: all policy source pairs rejected; no physical manifest tuple admitted.
- Existing authority candidate: exact Host policy evaluation record and immutable policy/catalog snapshot bound to that evaluation.
- Remaining closure:
  1. identify the owning policy-evaluation record and immutable snapshot contract;
  2. establish exact evaluation identity, lookup, snapshot version and lifecycle;
  3. define how Evidence refers to the exact historical evaluation without re-running current policy;
  4. establish a source/producer pair and association only through explicit owner approval;
  5. close deterministic snapshot-binding and digest predicates.
- Prohibited inference: policy version, decision label, reason code or resource digest alone does not identify a unique evaluation or authorize a manifest field.
- Dependency: policy evaluation and snapshot authority must be established before any source/association proposal.

### 4.3 authorization

- Current disposition: all authorization source pairs rejected; no generic task/attempt/Result tuple admitted.
- Existing authority candidate: Host-owned authorization workflow, challenge, confirmation and non-secret credential lifecycle facts.
- Remaining closure:
  1. select one exact workflow stage/use case; do not combine prompted, acknowledged, confirmed, identity and credential-consumption stages;
  2. identify the authoritative Host record/event for that stage and its immutable identity/version;
  3. define exact stage-to-Evidence mapping, lookup and lifecycle;
  4. determine whether any physical association is required and separately authorize the exact tuple;
  5. define stage-specific predicates without exposing credential secrets or treating UI/Extension claims as Host facts.
- Prohibited inference: authorization_request_id, challenge_id, token_id or task_id is not a universal Evidence association; user interaction does not establish legal consent or Host authorization.
- Dependency: exact authorization workflow stage contract must be selected before source admission can be reconsidered.

### 4.4 launch

- Current disposition: the only admitted use case is launch + native_host + execution.start_failed@1.
- Existing authority: M2.7.3 §5.2.1 defines the event as Host-observed OS process-creation API failure with confirmation that no process was created. Required event associations are task_id, execution_attempt_id and host_session_id. The event's evidence_id refers to Host-generated launch Evidence. AUTH-30.3 requires the Evidence manifest association task_id + execution_attempt_id for this exact case.
- Remaining closure:
  1. resolve exact authoritative task and attempt lookup/version/lifecycle contracts and prove the attempt belongs to the task;
  2. resolve the Host-authored launch Evidence record identity and its relationship to the exact event/evidence_id without inventing a new field or propagation rule;
  3. close the exact launch Evidence metadata/digest representation and the relationship between evidence.registered@1 and execution.start_failed@1 within the existing UoW contract;
  4. define the complete deterministic launch check set, including what is actually verifiable from the authoritative records;
  5. define status/revalidation and conflict behavior;
  6. only after the above, consider Profile/Check identifier and version lifecycle.
- Explicit exclusions: no general launch/native_host allowlist; no launch success/runtime claims; no inference from missing PID, absent started event or uncertain process-creation window; host_session_id remains event-envelope-only.
- Dependency: this is the first recommended vertical-slice contract-closure work package. Its narrow admission does not mean it is ready for implementation.

### 4.5 runtime

- Current disposition: all runtime source pairs rejected; no per-event Evidence tuple admitted.
- Existing authority candidate: individual Host runtime observations, but event catalog membership alone is insufficient.
- Remaining closure:
  1. select one exact runtime event/use case rather than a generic runtime category;
  2. establish its producer, Host-observed fact and owning event contract;
  3. map its exact event identity and associations to Evidence only if the owning contract explicitly permits;
  4. define authoritative observation lookup, ordering/version and lifecycle;
  5. separate Host observation from raw Executor-originated content and define a Host validation predicate;
  6. close status and conflict semantics for that exact observation.
- Prohibited inference: no blanket native_host or executor_observation admission; no event-envelope association propagation; no progress, exit status or output-summary claim accepted merely because an event exists.
- Dependency: each runtime use case requires its own source-backed event-to-Evidence contract.

### 4.6 result

- Current disposition: all result Evidence source pairs rejected; Result Evidence remains reference-only as a semantic candidate, not a generally admitted path.
- Existing authority candidate: one corresponding immutable Result record, where the exact owning Result contract permits a reference.
- Remaining closure:
  1. identify exact Result lifecycle and immutable identity/version contract for the chosen Result use case;
  2. establish whether the Evidence reference is allowed for that use case and its exact cardinality;
  3. prove same-task consistency and any applicable attempt relationship from the owning Result contract;
  4. define Evidence metadata/digest semantics without copying Result body;
  5. keep Result verification and Evidence verification independent;
  6. close deletion/retention/conflict and revalidation semantics.
- Prohibited inference: no arbitrary result_id tuple, multiple Results, cross-task association, Result status inheritance or copying Result payload into Evidence.
- Dependency: Result lifecycle and source admission must be closed before a Result Evidence profile can be considered.

### 4.7 mock

- Current disposition: all Mock Evidence source pairs rejected.
- Existing authority candidate: a future exact Host Mock simulation record; Mock Result semantics are not Mock Evidence authority.
- Remaining closure:
  1. identify the Host Mock producer/harness contract and immutable scenario/generator record;
  2. define exact simulation provenance and version identity;
  3. decide whether a separate Mock Evidence source pair is justified and explicitly revise the matrix if approved;
  4. define task/attempt association independently of Mock Result rules;
  5. close mock-only lifecycle, retention, verification and conflict behavior.
- Prohibited inference: Result.source_type=mock does not authorize Evidence.source_type=mock; no real execution claim may arise from a simulated record.
- Dependency: Host Mock producer contract and explicit source/association decisions are prerequisites.

### 4.8 import

- Current disposition: all Import Evidence source pairs rejected; no local task/attempt/Result tuple admitted.
- Existing authority candidate: a future exact Host receipt record for external material, if an owning import contract is approved.
- Remaining closure:
  1. identify whether a Host import-receipt producer contract exists and which exact fact it records;
  2. distinguish receipt of bytes from authentication of original creator, path, metadata, signature or content truth;
  3. define immutable receipt identity/version, lookup and retention;
  4. explicitly approve any import source pair and local association, if justified;
  5. preserve metadata-only handling and define digest semantics only where actual bytes are legitimately available under an approved contract.
- Prohibited inference: EvidenceType=import does not authorize source_type=imported; embedded task_id/result_id claims do not create local associations.
- Dependency: Host receipt contract is a hard prerequisite; external provenance claims alone cannot close it.

## 5. Recommended closure sequence

The sequence is dependency-driven, not a priority ranking of product value.

| Order | Work package | Scope | Exit condition |
|---|---|---|---|
| 1 | AUTH-31.2 — Launch start-failure contract closure | Exact launch + native_host + execution.start_failed@1 use case only | Exact lookup/version/lifecycle, event-to-manifest relationship, predicates, status/revalidation and identifier prerequisites are either source-backed and closed or explicitly recorded as blocking gaps |
| 2 | AUTH-31.3 — Request revision authority closure | One task-revision-scoped request use case | Host revision lookup/version and validation-fact contract is exact; source/association remains closed unless separately approved |
| 3 | AUTH-31.4 — Policy evaluation authority closure | One exact Host policy evaluation/snapshot use case | Immutable evaluation/snapshot identity and historical lookup are exact |
| 4 | AUTH-31.5 — Authorization stage authority closure | One workflow stage only | Stage-specific Host record and lifecycle mapping is exact |
| 5 | AUTH-31.6 — Result reference lifecycle closure | One corresponding Result reference use case | Exact Result reference/cardinality/lifecycle and same-task checks are authoritative |
| 6 | AUTH-31.7 — Runtime event-to-Evidence mapping | One runtime event/use case per sub-review | Exact producer, Host observation, event mapping and association authority exist |
| 7 | AUTH-31.8 — Mock producer contract closure | Host Mock only | Mock producer/scenario/generator authority and isolation are exact |
| 8 | AUTH-31.9 — Import receipt contract closure | Host receipt only | Receipt semantics, identity, lifecycle and trust limitations are exact |
| 9 | AUTH-32 — Cross-type closure and identifier readiness re-audit | Only after the applicable per-type contracts close | No unresolved cross-type conflict; IDs/versions considered only with explicit approval |
| 10 | New scoped readiness review | Exact proposed implementation scope | All applicable gates closed and separate implementation authorization obtained |

This order may be revised only if repository evidence establishes a concrete prerequisite or a more fundamental owning contract dependency. It must not be changed merely to make an unready type appear implementable.

## 6. Source-of-truth discovery procedure for each next work package

Before drafting a per-type closure packet:

1. Fetch the current PR #102 branch version of every cited authority document.
2. Search the repository for the exact owning record/event/domain contract and all references to its identity and lifecycle.
3. Record exact file path, section and revision/commit for every normative claim.
4. Distinguish normative contract text from examples, candidate lists, implementation plans and historical notes.
5. Identify contradictory or superseded statements; do not resolve them by guessing.
6. If the required owner contract does not exist, record the gap and the decision owner needed. Do not invent a Host API, payload, field, enum, ReasonCode, registry entry, tuple or event.
7. Keep the source matrix and association matrix unchanged unless a separately scoped owner decision explicitly revises them.
8. Include positive, negative and boundary fixture specifications only after the exact contract is stable; do not call specifications executed tests.
9. Re-run a per-type readiness assessment before any implementation proposal.

## 7. Cross-cutting invariants

Every AUTH-31 work package must preserve:

- EvidenceType and Evidence source_type enum values unchanged.
- No implicit mapping between Evidence source_type, Event envelope source, actor_type or Result.source_type.
- Only launch + native_host + execution.start_failed@1 remains admitted.
- Launch Evidence tuple remains task_id + execution_attempt_id; host_session_id remains event-level.
- Any supplied attempt must exist and belong to the same task; task identity is never inferred from attempt alone.
- Event-envelope associations never propagate to Evidence manifest by inference.
- evidence.storage_ref remains NULL.
- evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- Evidence remains metadata-only; no binary storage, Base64, arbitrary paths, remote fetch, hidden temporary files or copied bodies.
- No parser, scanner, malware verdict, archive extraction, redaction, DLP or content-rejection behavior is introduced.
- No new event, payload field, enum, ReasonCode, DDL, migration, schema or runtime behavior is invented.
- Provenance and verification status remain independent.
- Missing, unavailable, ambiguous, unsupported or contract-undefined prerequisites remain unverified where an Evidence object is otherwise admissible; source/association rejection remains an admission disposition.
- No EvidenceType is assigned not_applicable.
- No Profile ID, Check ID or version is allocated before explicit closure and approval.
- All Executors remain disabled; execution_enabled=false; no production credentials are issued or consumed.
- No Native Host/Git Runtime installation, Registry/ACL/DPAPI change, automatic send or production deployment is authorized.
- PR #102 remains Open / Draft / unmerged.

## 8. Recommended owner decisions recorded automatically

Under the owner's standing instruction, the recommended conservative choices are recorded without asking for manual confirmation.

### A31.1-01 — Closure strategy

- A: Open all eight EvidenceType contracts in parallel.
- **B (recommended; recorded):** Use one exact EvidenceType/use case at a time, preserving dependency order and fail-closed boundaries.
- C: Begin implementation on semantic candidates while contracts are pending.

**Recorded selection: B.**

### A31.1-02 — First vertical slice

- A: Start with a currently rejected EvidenceType and infer the missing producer contract.
- **B (recommended; recorded):** Start AUTH-31.2 with the only currently admitted narrow use case: launch + native_host + execution.start_failed@1; treat it as contract closure only, not implementation readiness.
- C: Generalize launch/native_host to all launch events.

**Recorded selection: B.**

### A31.1-03 — Source and association changes

- A: Expand source pairs or tuples to enable per-type progress.
- **B (recommended; recorded):** Keep AUTH-30.2 and AUTH-30.3 dispositions unchanged; any future expansion requires a separate source-backed owner decision.
- C: Add generic task/attempt/result associations to every EvidenceType.

**Recorded selection: B.**

### A31.1-04 — Identifier allocation

- A: Allocate provisional shared IDs and versions now.
- **B (recommended; recorded):** Allocate no Profile ID, Check ID or version in AUTH-31.1; reconsider only after exact per-type contracts close.
- C: Reuse WP07 Result profile identifiers.

**Recorded selection: B.**

### A31.1-05 — Implementation and PR state

- A: Implement launch verification after planning.
- **B (recommended; recorded):** Keep this sequence documentation-only; no code, executable test implementation, merge, Draft-state change or Executor activation is authorized.
- C: Mark PR #102 Ready and merge the planning packet.

**Recorded selection: B.**

## 9. Owner decision register

| Decision | Recorded value | Binding disposition |
|---|---|---|
| A31.1-01 | B | One exact EvidenceType/use case at a time |
| A31.1-02 | B | AUTH-31.2 begins with the narrow launch start-failure use case as design-only contract closure |
| A31.1-03 | B | No source pair or association tuple expansion |
| A31.1-04 | B | No Profile/Check IDs or versions allocated |
| A31.1-05 | B | Documentation-only; no implementation or PR state change |

These decisions approve the planning sequence only. They do not approve any new producer, source pair, association, lookup API, predicate, profile, check, identifier, version, schema, test implementation, runtime behavior or merge.

## 10. Next step

AUTH-31.1 planning is complete when this document is committed and its presence on PR #102 is verified.

The next design work package is **AUTH-31.2 — Launch Start-Failure Evidence Contract Closure**. It must re-fetch the current authoritative M2.7.3, M2.9.6, AUTH-24 and AUTH-30 documents before drafting. Its task is to close or precisely identify the remaining lookup/version/lifecycle and verification contract gaps for the single admitted launch case. If existing authority is insufficient, the result must be an explicit unresolved owner-decision list, not invented contract semantics.

## 11. Safety and non-authorization

This packet is a design planning artifact only. It does not:
- implement or authorize Evidence registration, verification, status promotion, schema registry, manifest, API, migration, parser, scanner, transport or runtime behavior;
- admit any Evidence source pair beyond the exact existing launch special case;
- admit any Evidence association tuple beyond the exact existing launch tuple;
- allocate Profile IDs, Check IDs or versions;
- create or execute tests or claim fixture specifications passed;
- ingest or store Evidence content;
- enable an Executor, start a process, issue or consume production credentials, or change execution_enabled=false;
- authorize Native Host/Git Runtime installation, Registry/ACL/DPAPI changes or automatic send;
- approve production deployment or waive the independent OS security-maintenance gate;
- merge PR #102, change its Draft status, close it or delete its branch.

PR #102 remains Open / Draft / unmerged. All Executors remain disabled and production credential issuance remains disabled.

---

AUTH-31.1 records the dependency-ordered contract-closure plan. It does not change the AUTH-30.9 determination: PR01-E Evidence verification implementation remains BLOCKED.
