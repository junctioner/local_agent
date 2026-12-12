# PR01-E AUTH-30.2 — Evidence Source/Producer Matrix Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: current source matrix disposition consolidated; no additional source pair admitted
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: eight EvidenceTypes × seven Evidence source_type values; producer authority and registration boundary
- Inputs: AUTH-20, AUTH-24, AUTH-28.1 through AUTH-28.8 and AUTH-30.1
- Decision policy: project owner standing instruction applies; recommended B values are recorded without manual confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose and outcome

AUTH-30.2 closes the current Evidence source/producer matrix disposition using existing source-backed authority.

**Outcome:** retain the current AUTH-24 matrix exactly. No additional EvidenceType × source_type pair is admitted. The only current special allowance remains:

- EvidenceType=launch
- Evidence source_type=native_host
- owning event=execution.start_failed@1
- exact M2.7.3 §5.2.4 process-creation failure semantics and Host-authored Evidence registration

This is a current-contract disposition, not a permanent ban on future source pairs. Any future pair requires an exact source-backed producer contract, explicit owner-approved matrix revision and positive/negative/boundary fixtures.

The seven source_type enum values describe provenance categories; they are not a blanket allowlist for each EvidenceType. Evidence source_type must not be confused with Event envelope source, actor_type or Result.source_type.

## 2. Normative source-type semantics

| Evidence source_type | Source-backed meaning | Authority limit |
|---|---|---|
| native_host | Host-generated observation | Host origin alone does not prove the observation or conclusion correct; exact owning contract still controls. |
| firefox_extension | Extension observation/interaction report | Not Host authorization, policy evaluation or execution truth. |
| user_interaction | A local interaction declaration was received | Does not prove identity, understanding, legal consent or authorization. |
| executor_observation | Executor-originated observation reserved for a future controlled Executor | Requires independent Host verification; WP07 has no production writer. All Executors remain disabled. |
| imported | Receipt of external material/bytes | Does not authenticate claimed original creator, path, metadata, signature or content truth. |
| mock | Simulated generation | Does not prove real execution or authorize Mock Evidence by itself. |
| chatgpt_dom | Untrusted web/DOM input | Cannot create Host-authoritative policy, authorization or execution facts. |

These values are not interchangeable with:
- Event envelope source values such as native_host, firefox_extension, executor_adapter, mock_adapter, importer, migration and system;
- envelope actor_type values;
- Result.source_type values such as host_internal, mock, executor_observation, imported and unknown.

A matching spelling across two domains does not create an implicit mapping or permission.

## 3. Effective EvidenceType × source_type matrix

The following matrix is retained without expansion:

| EvidenceType | native_host | firefox_extension | user_interaction | executor_observation | imported | mock | chatgpt_dom |
|---|---|---|---|---|---|---|---|
| request | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| policy | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| authorization | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| launch | Allow only for execution.start_failed@1 | Reject | Reject | Reject | Reject | Reject | Reject |
| runtime | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| result | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| mock | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| import | Reject | Reject | Reject | Reject | Reject | Reject | Reject |

“Reject” means the current approved EvidenceCatalog contract does not admit the pair. It is not a permanent prohibition. “Allow only” is restricted to the exact event and trigger stated above; it is not a general launch/native_host allowlist.

## 4. Producer and authority review by EvidenceType

### 4.1 request

Candidate authority is the Host task revision, Host-computed revision digest and Host-authored validation facts for the exact revision. This semantic authority does not admit any request source_type pair. Caller-supplied task/revision labels, DOM content and imported claims do not become Host facts.

**Disposition:** all seven pairs remain rejected.

### 4.2 policy

Candidate authority is the exact Host policy evaluation record and immutable policy/catalog snapshot used for that evaluation. Evidence verification does not rerun policy. A source label or external claim of allow/deny is not a Host evaluation.

**Disposition:** all seven pairs remain rejected.

### 4.3 authorization

Candidate authority is Host-owned authorization workflow state, challenge/confirmation facts and non-secret credential lifecycle records. Extension display/click/read claims, caller statements and DOM content do not establish Host authorization facts. Prompted, acknowledged, confirmed, identity and legal consent remain distinct.

**Disposition:** all seven pairs remain rejected.

### 4.4 launch

The only admitted source/event use case is the existing Host-authored launch Evidence for execution.start_failed@1:
- source_type=native_host;
- Host receives an explicit OS process-creation API failure;
- Host can establish that the target process was not created;
- the event's required task_id, execution_attempt_id and host_session_id resolve under the owning contract;
- Evidence registration and the corresponding event/projections obey the existing same-UoW contract.

Uncertain process creation, Host crash in the creation window, PID absence alone or permission denial without authoritative proof do not satisfy this trigger. The exception does not admit any other launch event or source pair.

**Disposition:** preserve exactly one narrow special case; all other launch pairs remain rejected.

### 4.5 runtime

Runtime event catalog membership is not Evidence source admission. Candidate runtime facts must be mapped one by one to an exact Host-observation contract. Executor-originated content remains a separate non-authoritative source component until an independently approved Host validation path exists. DOM, Extension, screenshot, transcript and imported claims do not establish runtime truth.

**Disposition:** all seven pairs remain rejected.

### 4.6 result

Result.source_type is a distinct Result-domain enum. Its allowed values and Result verification rules do not authorize EvidenceType=result source pairs. Result/Evidence verification and provenance remain independent.

**Disposition:** all seven Evidence pairs remain rejected.

### 4.7 mock

M2.7.3 Mock Result semantics do not create Mock Evidence source permission. Result.source_type=mock is not Evidence.source_type=mock. A Host Mock harness, scenario label, generator version or mock_only marker requires an exact producer contract before it can support a Mock Evidence source pair.

**Disposition:** all seven pairs remain rejected.

### 4.8 import

EvidenceType=import and Evidence source_type=imported are separate concepts. The imported source category describes external provenance but does not authorize import × imported registration. Host receipt, if later specified, must not be confused with authentication of original origin.

**Disposition:** all seven pairs remain rejected.

## 5. Non-inference rules

The following rules apply to every EvidenceType:
1. An enum member's existence does not admit a source pair.
2. A source label supplied by a caller is not producer authentication.
3. Event envelope source or actor_type does not automatically map to Evidence source_type.
4. Result.source_type does not map to Evidence source_type.
5. A source-untrusted event does not independently authorize an otherwise rejected Evidence registration pair.
6. An event catalog row does not grant Evidence registration or manifest association permission.
7. A Host-generated record still requires the exact owning contract and a check predicate before a verification claim is made.
8. A valid digest does not authenticate source or content truth.
9. No source pair may be inferred from a UI, DOM, screenshot, transcript, filename, path or imported metadata claim.
10. Any future expansion requires an explicit source-backed contract, owner-approved matrix revision and fixtures.

## 6. Recommended owner decisions recorded automatically

The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, the recommended B value is recorded for every EvidenceType row.

### A30.2-01 — request source admission

- A: Admit native_host because task revisions are Host-managed.
- **B (recommended; recorded):** Keep all request source pairs rejected until a separate source-backed producer contract and matrix revision are approved.
- C: Admit imported and chatgpt_dom as alternate request provenance.

**Recorded selection: B.**

### A30.2-02 — policy source admission

- A: Admit native_host and executor_observation because policy evaluations concern execution decisions.
- **B (recommended; recorded):** Keep all policy source pairs rejected until the exact Host policy-evaluation producer contract and matrix revision are approved.
- C: Admit Extension and DOM policy decision claims.

**Recorded selection: B.**

### A30.2-03 — authorization source admission

- A: Admit firefox_extension and user_interaction for confirmation events.
- **B (recommended; recorded):** Keep all authorization source pairs rejected until exact Host workflow records and an owner-approved matrix revision define the producer mapping.
- C: Admit any source carrying a confirmation label.

**Recorded selection: B.**

### A30.2-04 — launch source admission

- A: Generalize native_host to every launch Evidence use case.
- **B (recommended; recorded):** Preserve only launch + native_host + execution.start_failed@1; reject all other launch pairs.
- C: Remove the existing narrow special case.

**Recorded selection: B.**

### A30.2-05 — runtime source admission

- A: Admit executor_observation for all runtime Evidence because the event catalog contains execution observations.
- **B (recommended; recorded):** Keep all runtime source pairs rejected until exact event-to-Evidence mappings and Host producer validation contracts are approved.
- C: Admit native_host for every execution.* event.

**Recorded selection: B.**

### A30.2-06 — result source admission

- A: Copy the Result.source_type allowlist to EvidenceType=result.
- **B (recommended; recorded):** Keep all result Evidence source pairs rejected; Result.source_type and Evidence.source_type remain separate.
- C: Admit result × imported because imported Results exist.

**Recorded selection: B.**

### A30.2-07 — mock source admission

- A: Admit mock × mock and mock × native_host by default.
- **B (recommended; recorded):** Keep all Mock Evidence source pairs rejected until the Host Mock producer contract and explicit matrix revision are approved.
- C: Copy Mock Result's source semantics to Mock Evidence.

**Recorded selection: B.**

### A30.2-08 — import source admission

- A: Admit import × imported because the enum names match.
- **B (recommended; recorded):** Keep all Import Evidence source pairs rejected until a Host import receipt/producer contract and explicit matrix revision are approved.
- C: Admit import × native_host because Host receives external bytes.

**Recorded selection: B.**

## 7. Approval record and limits

A30.2-01 through A30.2-08 are recorded as B under the owner's standing instruction to use recommended values without manual confirmation.

| Decision | Owner selection | Binding disposition |
|---|---|---|
| A30.2-01 | B | All request Evidence source pairs remain rejected pending an exact source-backed producer contract and matrix revision. |
| A30.2-02 | B | All policy Evidence source pairs remain rejected pending the exact Host policy-evaluation producer contract and matrix revision. |
| A30.2-03 | B | All authorization Evidence source pairs remain rejected pending exact Host workflow producer mapping and matrix revision. |
| A30.2-04 | B | Preserve only launch + native_host + execution.start_failed@1; all other launch source pairs remain rejected. |
| A30.2-05 | B | All runtime Evidence source pairs remain rejected pending exact event-to-Evidence mappings and Host producer validation contracts. |
| A30.2-06 | B | All result Evidence source pairs remain rejected; Result.source_type does not authorize Evidence source_type. |
| A30.2-07 | B | All Mock Evidence source pairs remain rejected pending an approved Host Mock producer contract and matrix revision. |
| A30.2-08 | B | All Import Evidence source pairs remain rejected pending an approved Host import receipt/producer contract and matrix revision. |

These decisions:

These decisions:
- confirm the current matrix disposition;
- preserve the exact launch special case;
- do not create a permanent ban on future source pairs;
- do not admit any new source pair;
- do not define producer schemas, event mappings, profile checks, ReasonCodes or runtime behavior.

A future source-pair proposal must include:
1. exact producer identity and owning contract/version;
2. exact Host-observed fact and event/record mapping;
3. why that source is appropriate for the EvidenceType;
4. prohibited inferences and trust limitations;
5. exact association tuple, if any, under AUTH-30.3;
6. positive, negative and boundary fixtures;
7. explicit owner-approved EvidenceCatalog matrix revision.

## 8. Remaining work and next dependency

AUTH-30.2 closes the current source admission disposition but does not close the future producer contracts for the eight EvidenceTypes.

Next: **AUTH-30.3 — Evidence association tuple and event-to-manifest mapping closure**.

The source matrix remains fail-closed while AUTH-30.3 determines exact association tuples. No association permission may be inferred from a source pair or from an event envelope.

## 9. Safety and non-authorization

Documentation-only. No code, tests, source enum, EvidenceType enum, event catalog, payload, ReasonCode, Schema JSON, Manifest, Registry, SQLite DDL, migration, Evidence storage, verifier, producer adapter, Executor or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

AUTH-30.2 records the current fail-closed source matrix. It does not authorize new source pairs or replace the owning producer contracts.
