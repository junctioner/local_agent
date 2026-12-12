# PR01-E AUTH-28.5 — Runtime Evidence Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28.5-01 through A28.5-08 approved as B; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- EvidenceType: `runtime`
- Scope: source authority, event scope, association, ordering, runtime semantics, output-summary boundary, status and digest/profile prerequisites
- Implementation: documentation only; implementation is not authorized
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose

AUTH-28.5 translates the approved general Evidence verification direction (AUTH-24 through AUTH-27) into a separately reviewable proposal for the existing EvidenceType `runtime`.

M2.7.3 §8.1 describes runtime Evidence examples as progress, exit status and controlled output summaries. It does not establish a complete runtime Evidence source allowlist, Evidence-manifest association matrix, output-summary content contract or runtime Evidence verification profile. AUTH-27 likewise leaves these requirements open.

This packet requests owner decisions on conservative boundaries. It does not assign a profile, approve a new source/association tuple, define a new event or payload, or authorize runtime behavior.

## 2. Binding decisions and constraints

The following remain binding:

1. **AUTH-24:** the EvidenceType enum remains the existing eight values; runtime Evidence metadata is retained at least as long as referencing audit events (a relative lifecycle rule, not a numeric duration); `evidence.storage_ref=NULL`; no binary Evidence store or ingestion; `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`.
2. **AUTH-25:** every unapproved EvidenceType × source_type × association combination fails closed. Required/optional/forbidden associations come only from the owning event/domain contract. A supplied attempt must exist and belong to the same task. Task identity is never inferred from an attempt alone. Event-envelope associations and Evidence-manifest associations are independent unless an owning contract explicitly maps them. The only currently explicit special tuple remains `launch + native_host + execution.start_failed@1`; it does not extend to runtime.
3. **AUTH-26:** initial verification status is `unverified` unless a per-type contract explicitly approves another value; `verified` requires every approved check to pass on authoritative inputs; `failed` requires a definitive failed check; missing, unavailable or ambiguous prerequisites remain `unverified`; `not_applicable` requires explicit per-type approval; re-verification is versioned and append-only.
4. **AUTH-27:** each EvidenceType requires its own exact requirements, inputs, status semantics and fixtures. No global `evidence_v1` assignment. A syntactically valid digest is not a verified digest. Actual bytes must be available to the Host verifier for byte-level digest verification.
5. **WP07:** metadata-only Evidence boundary remains in force. Result verification profiles/checks are Result-specific and cannot be copied to runtime Evidence.
6. No new ReasonCode, event, event payload field, source_type value, EvidenceType value, manifest field, schema, DDL, migration, binary storage, scanner, redactor, verifier or runtime behavior is authorized by this packet.

## 3. Source-backed runtime event baseline

M2.7.3 §5.2.1 is the normative event-contract registry. The following rows are relevant candidate runtime observations; their existence in the event catalog does **not** grant Evidence registration permission or define a runtime Evidence association tuple.

| Event | Catalog trigger / authority | Required event-level associations | Catalog outcome / payload facts |
|---|---|---|---|
| `execution.progress_observed` | Host receives and validates an attempt-bound progress observation; Host preserves the Executor's original source | `task_id`, `execution_attempt_id` | `progress_type`, `sequence`, `source_type`; `observed/unverified`; sequence deduplication, rate and length limits |
| `execution.interrupted` | Host confirms stop without a normal success/failure terminal outcome | `task_id`, `execution_attempt_id` | `stop_evidence_id`, `side_effect_status`; `verified`; one terminal event per attempt |
| `execution.timed_out` | Host confirms execution timeout terminal conditions | `task_id`, `execution_attempt_id` | `timeout_type`, `deadline_id`, `stop_evidence_id`; `verified`; unique by attempt and deadline |
| `execution.finished` | Host validates an execution-completion observation | `task_id`, `execution_attempt_id`, `result_id` | `exit_status`, `completion_evidence_id`; `verified/unverified`; deduplicated by result and attempt; summary conflicts recorded separately |
| `execution.state_unknown` | Host cannot confirm process/side-effect state | `task_id`, `execution_attempt_id` | `unknown_reason`, `last_verified_event_id`; `unverified`; deduplicated within the same unresolved interval |
| `execution.timeout_detected` | Host monotonic clock determines a phase deadline has elapsed | `task_id`, `execution_attempt_id` | `timeout_type`, `deadline_id`, `observed_at_utc`; `observed/verified`; deduplicated by attempt, deadline and type |
| `execution.cancel_signal_sent` | Host sends a stop signal to a controlled execution entity | `task_id`, `execution_attempt_id` | `signal_type`, `sent_at_utc`; `observed`; does not mean the process stopped |
| `execution.stop_confirmed` | Host obtains evidence that the target process/controlled process tree stopped | `task_id`, `execution_attempt_id` | `stop_evidence_id`, `process_identity`, `observed_at_utc`; `verified`; side effects are checked separately |
| `execution.stop_confirmation_failed` | Host cannot obtain reliable stop evidence | `task_id`, `execution_attempt_id` | `failure_reason`, `last_observation`; `unverified`; deduplicated within the same check window |
| `execution.recovery_observation_recorded` | Host recovery flow records a traceable observation | `recovery_session_id`; `task_id` / `execution_attempt_id` when applicable | `observation_type`, `evidence_id`; `observed/unverified`; unique observation ID |

The catalog also defines launch and attempt lifecycle events (including `execution.started`, `execution.start_failed` and `execution.attempt_created`). Their presence does not automatically make them runtime Evidence events. In particular, the narrow `launch + native_host + execution.start_failed@1` exception remains launch-only.

The table above reports event-envelope contracts, not Evidence-manifest association permissions. The latter remain governed by AUTH-25 and the owning Evidence/domain contract.

## 4. Authority distinctions

The following concepts must remain separate:

- **Host-authored event:** a Host-persisted event whose producer, trigger and required associations satisfy its owning event contract.
- **Executor-originated observation:** data reported by an Executor and potentially preserved by Host as an original source. Host receipt or persistence does not automatically make the Executor's claim independently true.
- **ChatGPT DOM, Extension, screenshot, transcript or imported claim:** not a Host-observed runtime fact and not authoritative execution evidence.
- **Runtime state:** a specific process/attempt observation; it is not automatically task state, Result verification or task success.
- **Result:** a separate object and verification domain. A runtime event's `result_id` does not make Result profile checks applicable to runtime Evidence.
- **Evidence verification status:** a conclusion about the approved Evidence checks only; it must not rewrite or infer execution/task outcomes.

The current EvidenceCatalog source admission matrix rejects all runtime × source_type pairs. No source tuple becomes admitted merely because an event is Host-authored or an event catalog row exists.

## 5. Candidate verification dimensions (not approved)

| Dimension | Candidate question | Required authority/input | Prohibited inference |
|---|---|---|---|
| Event authority and provenance | Was the referenced runtime fact produced by the Host under the exact event contract, with any Executor-originated component preserved as such? | Host-owned event record, producer path and exact event schema/contract version | Host receipt does not prove every Executor-supplied assertion |
| Task/attempt association | Do the supplied task and attempt references resolve and satisfy the owning contract? | Authoritative task and attempt repositories plus the owning Evidence/domain association rule | No task inference from attempt-only; no association propagation from event envelope |
| Ordering and deduplication | Does the observation comply with the exact event-specific sequence/idempotency rules? | Authoritative event sequence and event-specific ordering/deduplication contract | Arrival order alone does not establish occurrence order; no generic cross-event ordering rule is inferred |
| Runtime semantic consistency | Does the event describe only the state/outcome its owning event contract permits? | Exact event contract and authoritative runtime observations | Progress does not prove completion; stop does not prove side-effect absence; finished does not by itself mean success |
| Output-summary content | Does an output summary conform to an explicitly approved content/privacy contract? | Actual content plus separately approved schema, privacy and secret-handling rules | A “controlled summary” label does not define safe content or redaction |
| Byte/digest consistency | Do actual bytes match the expected digest? | Actual bytes available to Host; Host recomputes digest | A digest string or summary does not prove bytes, provenance or runtime truth |
| Verification status | Have all checks in a future approved runtime-specific profile passed? | Versioned runtime Evidence profile and all authoritative inputs | Event outcome, Result status or partial check success cannot independently set Evidence to verified |

## 6. Non-inferences and unresolved requirements

The following must not be inferred:

- A progress observation does not prove successful execution, correct output, task completion or user-visible progress.
- An Executor self-report, even when carried in a Host-authored event envelope, does not independently prove the reported runtime fact.
- `execution.finished` records a Host-validated completion observation and an `exit_status`; the catalog does not authorize treating every such event as successful execution or successful task completion.
- `execution.interrupted` indicates a stop without a normal success/failure terminal outcome; it does not establish that side effects are absent.
- `execution.timed_out` and `execution.timeout_detected` have different catalog semantics; they must not be collapsed into one generic timeout fact.
- `execution.cancel_signal_sent` does not mean stop confirmed.
- `execution.stop_confirmed` establishes process/controlled-tree stop evidence only; side effects remain separately checked.
- `execution.state_unknown` and failed stop confirmation must remain unresolved/unverified rather than being converted into a guessed terminal outcome.
- Result verification success does not upgrade runtime Evidence verification. Runtime Evidence verification does not set Result verification or task success.
- Event-envelope task/attempt/result identifiers do not automatically authorize the same associations on the Evidence manifest.

Still-unresolved owner-contract inputs include: approved runtime Evidence producer(s); exact source_type admission; event-to-Evidence mapping; manifest association tuples/cardinality; authoritative attempt and Host-session rules where relevant; ordering and clock semantics beyond each named event contract; output-summary representation/schema/privacy/secret policy; and the exact verifier authority.

## 7. Owner decisions requested

Each decision below is independent. Select A, B or C for each. Recommendations are conservative defaults, not effective contracts until approved.

### A28.5-01 — Runtime Evidence authority

- **A:** Treat any event persisted by Host as Host-authoritative runtime evidence, including Executor assertions.
- **B (recommended):** Treat only Host-established facts under the exact owning event contract as authoritative. Preserve Executor-originated content as a distinct, non-authoritative source component; DOM, Extension, screenshot, transcript and imported claims do not establish runtime truth.
- **C:** Treat only direct operating-system observations as authoritative and exclude all Executor-originated observations, even when Host validates their attempt binding.

### A28.5-02 — Candidate runtime event scope

- **A:** Treat every `execution.*` event as eligible to support runtime Evidence.
- **B (recommended):** Limit future consideration to explicitly named runtime-observation event contracts (the candidate rows in §3); decide each event-to-Evidence mapping separately. Event catalog membership alone grants no Evidence registration or source/association permission. Launch lifecycle events remain outside this runtime proposal.
- **C:** Limit runtime Evidence to `execution.progress_observed` and `execution.finished`; all other runtime observation events are excluded.

### A28.5-03 — Evidence-manifest task/attempt association

- **A:** Copy every task/attempt/result identifier from the event envelope into the Evidence manifest and accept the tuple.
- **B (recommended):** Accept only an exact per-event/per-type association tuple explicitly authorized by the owning Evidence/domain contract. Any supplied attempt must exist and belong to the same task; task identity is never inferred from attempt-only. Event-envelope associations do not propagate to the manifest. Until a tuple is approved, reject it.
- **C:** Permit runtime Evidence to be task-scoped without an attempt reference, even when the referenced event requires an attempt.

### A28.5-04 — Ordering, duplicate and conflicting observations

- **A:** Use Host receipt time as a universal ordering authority; later observations replace earlier ones.
- **B (recommended):** Apply only the exact sequence, idempotency and conflict rules already defined by the named event contract (for example, progress sequence deduplication). Do not invent a universal cross-event ordering rule, reorder events by receipt time, or overwrite append-only facts. Unspecified or ambiguous ordering remains unresolved.
- **C:** Treat every duplicate or out-of-order observation as a definitive verification failure.

### A28.5-05 — Runtime outcome semantics

- **A:** Treat `execution.finished` as successful execution and `execution.interrupted` / `execution.timed_out` as failed execution.
- **B (recommended):** Preserve each event's own catalog meaning and outcome. Unknown/unavailable process or side-effect state remains unknown; progress, completion observation, exit status, stop confirmation and task/Result success remain distinct. No Evidence check may infer successful execution or task completion without an independently approved contract.
- **C:** Collapse all runtime terminal events into one generic completed/failed state derived from the event name.

### A28.5-06 — Controlled output summaries and secret/privacy handling

- **A:** Accept and retain controlled output summaries as-is because M2.7.3 names them as an example.
- **B (recommended):** Do not define content validation, retention, redaction, secret scanning or rejection behavior until a separate authoritative output-summary schema and privacy/secret-handling contract is approved. The current metadata-only Evidence boundary remains unchanged; no raw output bytes/text are added to Evidence.
- **C:** Introduce a generic secret scanner and automatic redaction/rejection policy as part of runtime Evidence verification.

### A28.5-07 — Verification status under incomplete or unavailable observations

- **A:** Mark runtime Evidence `verified` when its referenced event is catalog-valid, even if some selected runtime observations or authoritative inputs are unavailable.
- **B (recommended):** Initial status remains `unverified`; `verified` requires every future approved runtime-specific check to pass on authoritative inputs; only a definitive check failure may yield `failed`; missing, unavailable, ambiguous or unapproved inputs remain `unverified`. Do not use `not_applicable` absent explicit runtime-specific approval.
- **C:** Mark any missing, unavailable, ambiguous or out-of-order observation `failed`.

### A28.5-08 — Digest and runtime profile assignment

- **A:** Assign the existing `evidence_v1` profile to runtime and accept a syntactically valid digest as sufficient.
- **B (recommended):** Assign no profile or check ID/version in this packet. Byte-level digest verification is possible only when actual bytes are available to Host and Host recomputes the digest; digest consistency does not establish provenance or execution truth. A runtime-specific profile requires a later approval naming exact checks, inputs, authority, unavailable-input behavior and fixtures.
- **C:** Reuse WP07 Result verification profiles/checks whenever runtime Evidence references a Result.

## 8. Recommended decision posture

Recommend **B for A28.5-01 through A28.5-08**. This preserves Host authority without laundering Executor assertions, prevents event-envelope associations from silently becoming manifest permissions, respects event-specific ordering/outcome semantics, and keeps output privacy and byte-level verification within their separately approved contracts.

These recommendations do not approve a source_type pair, an event-to-Evidence tuple, a manifest association, a content schema, a profile/check identifier, a ReasonCode, or any implementation.

## 9. Required fixtures after contract closure

Before any future implementation proposal, each subsequently approved source/event/association/profile combination requires positive, negative and boundary fixtures under AUTH-24 A24-12. Candidate coverage includes:

1. Host-authored, contract-valid progress observation with valid task/attempt binding.
2. Executor self-report without an independently established Host observation.
3. DOM/Extension/screenshot/transcript/imported claim presented as runtime truth.
4. Missing attempt; nonexistent attempt; attempt belonging to another task; attempt-only reference with no task identity.
5. Event envelope has task/attempt association but Evidence manifest tuple is not approved.
6. Valid progress sequence; duplicate sequence; conflicting duplicate; out-of-order sequence; sequence boundary and unavailable ordering input.
7. `execution.finished` with success-like, failure-like and unknown exit-status values, without inferring task success.
8. `execution.interrupted` with side effects unknown; `execution.timed_out` versus `execution.timeout_detected`; signal-sent without stop confirmation; stop-confirmation failure; process stop with side effects unresolved.
9. `execution.state_unknown` with missing or stale last verified event reference.
10. Output summary containing prohibited secret material, malformed summary, unavailable summary schema, and summary bytes/content unavailable. Expected handling remains undefined until the separate privacy/content contract is approved; no scanner behavior is presumed.
11. Digest match/mismatch when actual bytes are available; syntactically valid digest with bytes unavailable; caller-supplied digest/length claim.
12. Result verification passed while runtime Evidence remains unverified; runtime Evidence check passed without changing Result or task status.
13. Missing/unavailable/ambiguous verifier input versus a definitive mismatch, to distinguish `unverified` from `failed`.

Fixture IDs, expected status transitions and event mappings are not assigned here; they depend on owner-approved contracts.

## 10. Open gates

The following remain mandatory and unresolved after this packet, regardless of the selected options:

- Exact runtime Evidence source_type admission matrix and authoritative producer contract.
- Exact event-to-Evidence mapping and Evidence-manifest association tuples.
- Exact field predicates and authoritative inputs for every selected check.
- Event-specific ordering/clock semantics and treatment of conflict facts where the owning contract is silent.
- Output-summary schema, privacy classification, secret-handling policy and any separate approval for content processing.
- Runtime-specific profile/check identifiers and versions, status projection details and event/ReasonCode mapping.
- Positive, negative and boundary fixtures for every approved combination.
- Separate resolution of any required ReasonCode scope; no ReasonCode is invented here.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 11. Approval record

Owner decisions A28.5-01 through A28.5-08 were approved as option B on 2026-12-11 and are recorded in §§12–13. No per-type profile or checks are assigned. The open gates in §10 remain mandatory.

### 11.1 Approval limits

Approval of this packet's options settles only the corresponding design direction. It does not assign a runtime Evidence profile, authorize a source_type pair or association tuple, define new field predicates, create a new authoritative input, alter event catalog/schema/manifest/ReasonCode/DDL/migration, add binary Evidence storage, define output redaction/scanning/rejection behavior, or authorize a launch adapter, process, Executor, token or runtime behavior.

All gates in §10 remain in force until separately resolved. PR #102 must remain Draft, Open and unmerged.

## 12. Owner decision register

| Decision | Owner selection | Notes |
|---|---|---|
| A28.5-01 | **B** | Host-established facts under exact owning event contract; preserve Executor-originated content as distinct non-authoritative source; DOM/Extension/screenshot/transcript/imported claims do not establish runtime truth. |
| A28.5-02 | **B** | Only explicitly named runtime-observation event contracts may be considered, with each event-to-Evidence mapping decided separately; catalog membership grants no Evidence registration/source/association permission; launch lifecycle events excluded. |
| A28.5-03 | **B** | Only exact per-event/per-type tuples authorized by owning Evidence/domain contract; supplied attempt must exist and belong to same task; never infer task from attempt-only; event-envelope associations do not propagate to manifest; unapproved tuples rejected. |
| A28.5-04 | **B** | Apply only exact event-specific sequence/idempotency/conflict rules; no universal cross-event ordering, receipt-time reordering or overwrite of append-only facts; unspecified/ambiguous ordering remains unresolved. |
| A28.5-05 | **B** | Preserve each event's catalog meaning; unknown process/side-effect state remains unknown; progress/completion/exit status/stop confirmation/task or Result success remain distinct; no inference of successful execution/task completion. |
| A28.5-06 | **B** | No content validation, retention, redaction, secret scanning or rejection behavior until separate authoritative output-summary schema and privacy/secret contract; metadata-only Evidence remains; no raw output bytes/text added. |
| A28.5-07 | **B** | Initial unverified; verified only when every future approved runtime-specific check passes on authoritative inputs; failed only on definitive check failure; missing/unavailable/ambiguous/unapproved inputs remain unverified; not_applicable requires explicit runtime-specific approval. |
| A28.5-08 | **B** | No profile/check ID/version assigned; byte-level digest verification only when Host has actual bytes and recomputes digest; digest consistency does not establish provenance/runtime truth; future runtime profile requires separate approval of checks, inputs, authority, unavailable behavior and fixtures. |

---

Documentation-only approval packet. No code, tests, event catalog, payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migrations, Evidence storage, verifier, export behavior or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. `execution_enabled=false`; all executors remain disabled. PR #102 remains Draft, Open and unmerged.


## 13. Owner approval record — 2026-12-11

The owner approved the recommended option **B** for every decision A28.5-01 through A28.5-08, without additional requirements.

- **A28.5-01 — B:** Only Host-established facts under the exact owning event contract are authoritative. Executor-originated content remains separately identified and non-authoritative; DOM, Extension, screenshot, transcript and imported claims do not establish runtime truth.
- **A28.5-02 — B:** Only explicitly named runtime-observation event contracts may be considered, with each event-to-Evidence mapping decided separately. Event catalog membership does not grant Evidence registration, source or association permission. Launch lifecycle events remain outside this runtime proposal.
- **A28.5-03 — B:** Only exact per-event/per-type association tuples authorized by the owning Evidence/domain contract are acceptable. A supplied attempt must exist and belong to the same task; task identity is never inferred from attempt-only. Event-envelope associations do not propagate to Evidence manifests. Unapproved tuples are rejected.
- **A28.5-04 — B:** Apply only the exact sequence, idempotency and conflict rules defined by each named event contract. No universal cross-event ordering rule, receipt-time reordering or overwrite of append-only facts is introduced. Unspecified or ambiguous ordering remains unresolved.
- **A28.5-05 — B:** Preserve each event's catalog meaning. Unknown process/side-effect state remains unknown. Progress, completion observation, exit status, stop confirmation, task success and Result success remain distinct. No successful execution or task completion is inferred without an independently approved contract.
- **A28.5-06 — B:** No output-summary content validation, retention, redaction, secret scanning or rejection behavior is defined until a separate authoritative schema and privacy/secret-handling contract is approved. Metadata-only Evidence remains in force; no raw output bytes or text are added to Evidence.
- **A28.5-07 — B:** Initial status remains `unverified`. `verified` requires every future approved runtime-specific check to pass on authoritative inputs; `failed` requires a definitive check failure; missing, unavailable, ambiguous or unapproved inputs remain `unverified`. `not_applicable` requires explicit runtime-specific approval.
- **A28.5-08 — B:** No runtime profile or check ID/version is assigned. Byte-level digest verification requires actual bytes available to Host and Host recomputation; digest consistency does not establish provenance or runtime truth. A future runtime profile requires separate approval of exact checks, inputs, authority, unavailable-input behavior and fixtures.

### 13.1 Approval limits reaffirmed

This approval records the eight design directions only. It does not assign a runtime Evidence profile, authorize a source_type pair or association tuple, define field predicates or new authoritative inputs, alter the event catalog/schema/manifest/ReasonCode/DDL/migration, add binary Evidence storage, define output redaction/scanning/rejection behavior, or authorize launch, process, Executor, token or runtime behavior.

All open gates in §10 remain mandatory. PR #102 remains Draft, Open and unmerged.
