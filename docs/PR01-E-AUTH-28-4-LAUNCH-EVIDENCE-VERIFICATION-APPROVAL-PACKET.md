# PR01-E AUTH-28.4 — EvidenceType launch Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28.4-01 through A28.4-08 approved; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: existing EvidenceType `launch` only
- Implementation: not authorized
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose and decision boundary

This packet defines candidate verification requirements for the existing EvidenceType `launch`. The source-backed baseline is deliberately narrow: M2.7.3 §5.2.4 defines Host-generated launch Evidence for `execution.start_failed@1`, with `source_type=native_host`. AUTH-25 confirms this is the only currently explicit Evidence source/event association tuple.

The packet does not create or approve a verification profile/check identifier or version, new source allowlist, new association tuple, event/payload/schema/manifest field, EvidenceType value, ReasonCode, byte store, process observation mechanism, status transition, or runtime behavior. Candidate checks remain inactive until exact predicates, inputs, failure semantics, profile/check version and fixtures are separately approved.

## 2. Binding decisions and source-backed constraints

1. AUTH-24: Evidence remains metadata-only; `evidence.storage_ref=NULL`; `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`. No binary Evidence ingestion or storage is introduced.
2. AUTH-24/AUTH-27: verification is per EvidenceType; no universal profile is inferred. Every subsequently approved source/association/check combination requires positive, negative and boundary fixtures.
3. AUTH-25: unapproved association tuples fail closed. Event-envelope and Evidence-manifest associations are independent absent explicit owning-contract mapping.
4. AUTH-25: supplied attempt references must resolve and belong to the same task. Task identity is never inferred from an attempt-only reference.
5. AUTH-26: initial status is `unverified` unless an approved per-type contract explicitly defines otherwise. `verified` requires all approved checks to pass on authoritative inputs; `failed` is reserved for definitive failure; `not_applicable` requires explicit per-type approval.
6. AUTH-27: the only explicit launch special case is `EvidenceType=launch`, `source_type=native_host`, associated with `execution.start_failed@1`. It is not a general launch source allowlist or a profile assignment.
7. AUTH-27: WP07 metadata-only boundaries prohibit claiming byte/digest verification when actual bytes are unavailable to the Host verifier. A digest string alone is insufficient.
8. No new ReasonCode or event payload is created or inferred. Existing `PROCESS_CREATE_FAILED` remains the reason code specified by the owning `execution.start_failed@1` event contract.

## 3. Meaning and scope of Launch Evidence

For the currently documented special case, Launch Evidence is Host-generated metadata associated with the Host's explicit observation that the operating-system process-creation API returned a definite failure and the target process was not created.

This is a narrowly scoped failed-start observation. It is not:

- a general record of every launch attempt;
- proof that a process started;
- proof of runtime behavior, output, correctness or task completion;
- proof that a task was authorized (authorization is a separate workflow);
- proof that a credential was consumed except where the separate authoritative consumption contract establishes that fact;
- a substitute for an attempt, task-state or audit event record;
- permission to add launch Evidence for successful starts, uncertain starts, recovery, retries, cancellation, timeout or other launch/runtime situations.

Other launch Evidence use cases remain unspecified and out of scope unless their owning contracts and source/association combinations are separately approved.

## 4. Normative special-case event contract

M2.7.3 §5.2.4 specifies `execution.start_failed` only when Host obtains an explicit operating-system process-creation API failure and can establish that the target process was not created.

The event contract currently specifies:

- Required event associations: `task_id`, `execution_attempt_id`, `host_session_id`.
- Required payload: `evidence_id`, `reason_code=PROCESS_CREATE_FAILED`, `side_effect_status=not_started`, `observed_at_utc`.
- Outcome: `verified`.
- Evidence: Host-registered, `source_type=native_host`, `evidence_type=launch`.
- State effect: only `START_REQUESTED → FAILED`.
- Atomicity: `execution.start_failed`, `evidence.registered`, `task.state_changed` (`EXECUTION_PENDING → FAILED`) and attempt/task projection commit in the same Unit of Work (UoW).

The contract expressly prohibits this event where process creation outcome is uncertain, Host crashes during the creation window, only PID NOT_FOUND is observed, or the result is merely permission denied. Such cases remain `UNKNOWN` / `RECOVERY_REQUIRED` as applicable; they must not be re-labelled as a definite start failure.

This packet does not amend that event contract. In particular, it does not broaden the trigger predicate or add a new failure reason.

## 5. Candidate verification dimensions

All rows are proposals, not active checks.

| Dimension | Candidate question | Required authority | Unavailable or ambiguous input |
|---|---|---|---|
| Metadata syntax | Does the Evidence registration conform to the already approved Evidence manifest contract? | Host-parsed metadata and exact approved schema/version | Remain unverified or reject only under the owning registration contract |
| Type/source/event tuple | Does the referenced event identify the exact existing `launch + native_host + execution.start_failed@1` special case? | Host event ledger and Evidence registration record | Reject any unapproved tuple; do not infer a broader launch source allowlist |
| Event identity | Does the referenced `evidence_id` resolve to exactly one Host-registered Evidence record of the required type/source? | Host EvidenceCatalog and authoritative event record | Unverified or reject on deterministic missing/ambiguous identity according to approved predicate |
| Task/attempt binding | Does the event's attempt exist and belong to the same task as the Evidence association? | Host task and execution-attempt records plus AUTH-25 invariants | Unverified if authority unavailable; reject cross-task or nonexistent supplied attempt |
| Session binding | Does the event's `host_session_id` match the Host-observed session for the same launch observation? | Host session/launch observation authority | Unverified if session authority is unavailable; mismatch is definitive only under an approved predicate |
| Failure semantics | Does the Host record establish explicit process-creation API failure and non-creation, with the event's required reason/outcome? | Host launch adapter observation and M2.7.3 event contract | Uncertain outcomes must not become start_failed; preserve UNKNOWN/RECOVERY_REQUIRED semantics |
| Atomic persistence | Were Evidence registration, start_failed event, task-state event and attempt/task projections committed atomically? | Authoritative transaction/UoW persistence facts, if exposed by an approved contract | Do not infer atomicity from the presence of separate records or matching timestamps |
| Provenance | Was the observation produced by the Host-owned launch path? | Host-observed producer/source context | Executor, Extension, DOM and imported assertions are not Host launch authority |
| Digest | Do actual Evidence bytes match the registered digest? | Actual bytes available to Host and Host-recomputed digest | Under metadata-only boundary, unavailable bytes mean no byte-level digest verification |
| Semantic non-inference | Does the record avoid implying successful process creation or execution? | Exact event semantics and owning state contract | No success/runtime/task-completion inference from this failed-start Evidence |

## 6. Authority model and prohibited inputs

### 6.1 Candidate authoritative facts

Subject to exact owning-contract confirmation, candidate authorities are:

- Host EvidenceCatalog registration record;
- Host-authored `execution.start_failed@1` event;
- Host task record and exact task identity;
- Host execution-attempt record and its task ownership;
- Host session record for the observed launch path;
- Host launch adapter's explicit process-creation API result and non-creation observation;
- Host transaction/UoW commit outcome for the coupled Evidence/event/projection write;
- exact M2.7.3 event/schema contract version.

These are authority categories, not permission to add fields or expose new internal records. The exact field-level predicates and whether a durable transaction fact is queryable remain open.

### 6.2 Non-authoritative claims

The following must not independently establish Launch Evidence truth:

- Extension or ChatGPT DOM text, screenshots, transcripts or UI status labels;
- caller-supplied process-start/failure statements or source labels;
- Executor self-report or imported launch logs presented as Host observations;
- PID NOT_FOUND without the owning explicit process-creation failure observation;
- permission denied, timeout, Host crash or an uncertain API result;
- matching timestamps, task IDs or digest strings without authoritative resolution;
- absence of an `execution.started` event by itself;
- an `execution.start_failed` label supplied outside the Host event ledger.

A source label of `native_host` is not by itself proof of the observation. The Host-authored event and its owning producer/transaction contract remain authoritative.

## 7. Event, Evidence and state boundaries

The following representations remain distinct:

1. **Evidence registration:** `evidence.registered@1` continues to carry exactly `evidence_type`, `source_type`, `evidence_digest`; it does not inherit task/attempt/session fields by implication.
2. **Event envelope:** `execution.start_failed@1` carries its own required task, attempt and session associations and its existing payload.
3. **Evidence association:** the special `launch + native_host + execution.start_failed@1` relationship is already admitted by AUTH-25. It does not grant additional Evidence manifest fields or associations.
4. **Attempt/task state:** `START_REQUESTED → FAILED` is a state projection supported only by the defined authoritative failure condition and atomic UoW. Evidence verification must not independently mutate that state.
5. **Execution observation:** a failed process-creation attempt establishes non-creation for that operation; it does not establish any successful process start or runtime outcome.

No automatic copying of event-envelope associations into the Evidence manifest, or vice versa, is authorized.

## 8. Metadata-only and digest consequences

- `storage_ref` remains NULL; this packet does not create a binary launch trace store.
- The fixed `evidence.registered@1` payload is unchanged.
- A digest string or caller-provided length is not proof that Host observed or retained launch bytes.
- If actual bytes are unavailable to Host, no byte-level digest verification can be claimed and no digest-only status upgrade is allowed.
- The source-backed launch special case can be evaluated only to the exact extent that the approved Host event, registration and association facts are available. Any broader process trace/content verification requires a separate approved design.
- No temporary-file, caller-path, remote-fetch, Base64 or alternate byte-ingestion path is introduced.

## 9. Candidate fixtures

No fixture IDs or executable tests are created here. If the owner later approves a check/source/association combination, the profile package must include positive, negative and boundary fixtures. Candidate cases include:

| Fixture class | Scenario | Expected design outcome |
|---|---|---|
| Positive | Host-authored start_failed event references one Host-registered `launch + native_host` Evidence record; task/attempt/session match | Eligible for verified only if every check in the future approved profile passes |
| Negative | Evidence type is not `launch` or source is not `native_host` for this special event | Reject as violation of the exact admitted tuple |
| Negative | Event references missing or wrong Evidence ID | Definitive mismatch only under an approved reference predicate |
| Negative | Supplied attempt does not exist | Reject under owning association contract |
| Negative | Attempt belongs to a different task | Reject; cross-task binding is forbidden |
| Negative | Host session does not match the authoritative launch observation | Definitive mismatch only under an approved session predicate |
| Negative | Caller/Extension/Executor/import claims a start failure without Host-authored event | No authoritative Host start_failed fact established |
| Boundary | Process creation API result is uncertain | Must not produce start_failed; preserve UNKNOWN/RECOVERY_REQUIRED |
| Boundary | Host crashes during process-creation window | Must not produce start_failed solely from crash or missing later event |
| Boundary | Only PID NOT_FOUND is observed | Insufficient to establish explicit creation failure |
| Boundary | Permission denied is observed | Does not satisfy the specified PROCESS_CREATE_FAILED trigger |
| Negative | A success claim is attached to start_failed Evidence | Reject semantic contradiction; do not infer successful start |
| Boundary | Evidence digest exists but actual bytes are unavailable | No byte-level digest verification; remain unverified for that check |
| Boundary | Separate records exist but atomic UoW fact is unavailable | Do not infer atomic persistence from timestamps or record co-presence |
| Boundary | Valid failed-start evidence is presented as proof of runtime/task success | Explicitly prohibit such inference |

## 10. Owner decisions requested

The recommendations below are conservative proposals. No option is approved by this packet. Unresolved items remain open and cannot be implemented by inference.

### A28.4-01 — Meaning and scope of Launch Evidence

- **A:** Treat `launch` as a general record of any launch request, success, failure, retry or process observation.
- **B (recommended):** For now, limit the approved semantic scope to Host-generated metadata for the already defined `execution.start_failed@1` case; all other launch use cases require separate owner/contract approval.
- **C:** Define Launch Evidence only as successful process-start proof.

### A28.4-02 — Authority for the special case

- **A:** Accept any source that claims to represent a native-host launch failure if it supplies matching identifiers.
- **B (recommended):** Require exact resolution to the Host-authored `execution.start_failed@1` event and Host EvidenceCatalog registration; caller, Extension, Executor and imported claims are not authority.
- **C:** Require a new independent launch Evidence payload duplicating the complete event record.

### A28.4-03 — Failure trigger semantics

- **A:** Treat any launch error, permission denial, timeout, missing PID or Host crash as start_failed.
- **B (recommended):** Preserve M2.7.3's narrow trigger: explicit OS process-creation API failure plus authoritative confirmation that the target process was not created; uncertain cases remain UNKNOWN/RECOVERY_REQUIRED.
- **C:** Do not verify the failure trigger; accept the event label as sufficient.

### A28.4-04 — Source and association scope

- **A:** Extend `native_host` to all launch Evidence and permit additional task/attempt/session combinations by default.
- **B (recommended):** Preserve only the exact existing `launch + native_host + execution.start_failed@1` special tuple; all other source/event/association combinations remain fail closed until separately approved.
- **C:** Remove the current special case and prohibit launch Evidence association.

### A28.4-05 — Task, attempt and session binding

- **A:** Task ID alone is sufficient; attempt/session may be inferred from timestamps or neighboring events.
- **B (recommended):** Verify the event's required task/attempt/session against exact Host-authoritative records; supplied attempt must exist and belong to the same task; never infer missing associations.
- **C:** Treat all three identifiers as informational metadata without authoritative resolution.

### A28.4-06 — Atomic persistence requirement

- **A:** Matching Evidence/event/projection records are sufficient even if persisted separately.
- **B (recommended):** Preserve the M2.7.3 same-UoW requirement for Evidence registration, start_failed event, task.state_changed and attempt/task projection; do not claim atomicity unless authoritative commit facts can establish it.
- **C:** Remove atomic persistence from Launch Evidence verification scope.

### A28.4-07 — Digest and launch bytes

- **A:** A registered digest string is sufficient to mark launch Evidence byte-verified.
- **B (recommended):** Preserve metadata-only boundaries; byte-level digest verification requires actual bytes and Host recomputation. No bytes means no byte-verification claim.
- **C:** Add a binary launch trace store and byte ingestion in this phase.

### A28.4-08 — Verification status and semantic limits

- **A:** Any matching start_failed event permits `verified`, including when other required inputs are unavailable.
- **B (recommended):** A future approved per-type profile may mark verified only when all its approved checks pass; missing/unavailable/ambiguous inputs remain unverified, definitive mismatch alone may fail, and `verified` never means successful process execution or task completion.
- **C:** Keep Launch Evidence permanently unverified.

## 11. Recommended decision posture

Recommended choices are **B for A28.4-01 through A28.4-08**. These preserve the narrow existing special case, Host authority, exact attempt/task/session binding, the existing atomic UoW requirement, metadata-only storage and AUTH-26 status semantics.

These recommendations do not assign a profile/check ID, grant any new source or association permission, or authorize runtime behavior. The precise verification predicates and the availability of authoritative transaction/launch-adapter facts must still be resolved before profile approval.

## 12. Unresolved gates before any profile approval

- [ ] Exact Host EvidenceCatalog and `execution.start_failed@1` record identity/resolution contract.
- [ ] Exact authoritative task, attempt and Host session lookup contracts.
- [ ] Exact Host launch adapter observation that establishes explicit API failure and process non-creation.
- [ ] Exact field-level mapping between the event, Evidence registration and owning UoW.
- [ ] Exact authoritative means of verifying same-UoW commit, if such a verification check is selected.
- [ ] Exact source/provenance predicate beyond the `native_host` label.
- [ ] Exact metadata predicates, required inputs and deterministic failure conditions.
- [ ] Explicit unavailable/ambiguous-input behavior for every check.
- [ ] Positive, negative and boundary fixtures for the exact approved tuple/checks.
- [ ] Only after the above: exact profile/check identifiers, immutable versions and status projection rules.

## 13. Closure and safety gate

- [x] Preserve the existing EvidenceType value `launch`.
- [x] Preserve the exact existing `launch + native_host + execution.start_failed@1` special case and do not broaden it.
- [x] Preserve the M2.7.3 explicit process-creation failure and non-creation trigger.
- [x] Preserve the same-UoW persistence requirement as defined by the owning event contract.
- [x] Preserve AUTH-25 task/attempt same-task and fail-closed association invariants.
- [x] Preserve AUTH-24/AUTH-27 metadata-only and byte-verification boundaries.
- [x] Preserve AUTH-26 verification status and per-type approval boundaries.
- [ ] Owner decisions A28.4-01 through A28.4-08.
- [ ] Exact authoritative records, predicates and fixtures.
- [ ] Launch Evidence profile/check identifier and immutable version approval.
- [ ] Any implementation authorization (separate gate; not requested here).

Documentation-only. No runtime code, tests, schema, manifest, EvidenceType enum, status enum, ReasonCode, event payload, association permission, SQLite DDL, migration, binary Evidence store, launch adapter or process behavior is changed. No historic asset search is performed. No process is launched; no Executor is activated; no production credential is issued or consumed. `execution_enabled=false`; all executors remain disabled. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 14. Owner approval — A28.4-01 through A28.4-08

**Approval date:** 2026-12-11  
**Owner decision:** The owner approved the recommended value **B for all eight decisions A28.4-01 through A28.4-08**.  
**Decision status:** Approved; design requirements only. No implementation authorization is implied.

| ID | Approved choice | Binding disposition |
|---|---|---|
| A28.4-01 | **B** | Launch Evidence is limited for now to Host-generated metadata for the already defined `execution.start_failed@1` case. Other launch use cases require separate owner/owning-contract approval. |
| A28.4-02 | **B** | Verification must resolve the exact Host-authored `execution.start_failed@1` event and Host EvidenceCatalog registration; caller, Extension, Executor and imported claims are not authoritative. |
| A28.4-03 | **B** | Preserve the narrow trigger: explicit OS process-creation API failure plus authoritative confirmation that the target process was not created. Uncertain cases remain UNKNOWN/RECOVERY_REQUIRED as applicable. |
| A28.4-04 | **B** | Preserve only the exact existing `launch + native_host + execution.start_failed@1` special tuple. All other source/event/association combinations remain fail closed pending separate approval. |
| A28.4-05 | **B** | Verify task, attempt and Host session against exact Host-authoritative records. A supplied attempt must exist and belong to the same task; missing associations are never inferred. |
| A28.4-06 | **B** | Preserve the owning contract's same-UoW requirement for Evidence registration, start_failed event, task.state_changed and attempt/task projection. Atomicity must not be inferred without authoritative commit facts. |
| A28.4-07 | **B** | Preserve metadata-only boundaries. Byte-level digest verification requires actual bytes and Host recomputation; unavailable bytes cannot support a byte-verification claim. |
| A28.4-08 | **B** | A future approved per-type profile may mark Evidence verified only when every approved check passes. Missing/unavailable/ambiguous inputs remain unverified; only definitive mismatch may fail. Verified never means successful process execution or task completion. |

### 14.1 Approval limits retained

This approval does not assign an Evidence verification profile/check identifier or version; define exact field-level predicates or new authoritative inputs; grant any additional source or association tuple; add an event, payload field, schema, manifest field, enum, ReasonCode, DDL or migration; create a binary Evidence store; or authorize launch adapter, process, Executor, token or runtime behavior.

All unresolved gates in §12 remain mandatory. Exact owner-contract references, predicates, unavailable-input behavior and positive/negative/boundary fixtures must be resolved before any profile approval or implementation proposal. The PR remains Draft and unmerged.

