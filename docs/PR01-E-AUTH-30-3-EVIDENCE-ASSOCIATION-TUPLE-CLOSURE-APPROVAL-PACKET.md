# PR01-E AUTH-30.3 — Evidence Association Tuple Closure Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: current association disposition consolidated; no additional tuple admitted
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: task_id, execution_attempt_id and result_id associations for all eight EvidenceTypes; event-envelope to Evidence-manifest mapping
- Inputs: AUTH-24, AUTH-25, AUTH-28.1 through AUTH-28.8, AUTH-30.1 and AUTH-30.2
- Decision policy: project owner standing instruction applies; recommended B values are recorded without manual confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose and outcome

AUTH-30.3 consolidates the current Evidence association tuple disposition.

**Outcome:** retain AUTH-25's fail-closed association rules. No new per-type task/attempt/Result tuple or event-to-manifest propagation rule is admitted by this packet.

The only exact association case already supported by current authority remains the launch Evidence reference used by execution.start_failed@1. The event envelope requires task_id, execution_attempt_id and host_session_id; its evidence_id must identify Host-generated launch Evidence with source_type=native_host. AUTH-24 also records task_id and execution_attempt_id as required for this exact launch Evidence use case. host_session_id is an event-level association and is not thereby added to the Evidence manifest.

Result Evidence retains only the narrowly approved semantic candidate to reference one corresponding Result where the owning Result contract permits it. This is not a general Result association allowlist and does not authorize multiple Results, cross-task links or automatic propagation.

## 2. Normative association rules

1. M2.7.3 §8.2 and WP07 §2.3 describe task_id, execution_attempt_id and result_id as applicable Evidence-manifest references, not universally required fields.
2. AUTH-24/AUTH-25 require the owning event/domain contract to define required, optional and forbidden association semantics.
3. Any supplied execution_attempt_id must resolve to an existing attempt and belong to the same task_id.
4. Task identity must never be inferred from an attempt-only reference.
5. Any supplied result_id must resolve to the corresponding Result and must not cross task boundaries.
6. A Result reference may point to existing Result payload data; Evidence must not duplicate the Result body.
7. Event-envelope associations and Evidence-manifest associations are independent. Neither representation automatically populates or authorizes the other.
8. evidence.registered@1 requires evidence_id; task/attempt/Result references appear only when applicable under the owning domain contract.
9. evidence.digest_verified@1 and evidence.source_untrusted@1 add no task/attempt/Result association.
10. evidence.conflict_detected@1 requires evidence_id and identifies conflicting Evidence IDs; any task/attempt/Result applicability remains a Domain ownership check.
11. An unapproved tuple is rejected. No wildcard, taskless/global/session scope, cross-task sharing, multi-attempt or multi-Result permission is inferred.
12. Atomic persistence/single-UoW requirements do not broaden association scope.

## 3. Effective association matrix

| EvidenceType | task_id | execution_attempt_id | result_id | Effective disposition |
|---|---|---|---|---|
| request | No per-type permission established | No per-type permission established | No per-type permission established | A task-revision semantic binding may be checked only when the owning use case is task-revision-scoped; no manifest tuple is created by AUTH-28.1. |
| policy | No per-type permission established | No per-type permission established | No per-type permission established | Exact policy evaluation identity/task-revision semantics may be verified, but physical association remains owned by the event/domain contract. |
| authorization | No per-type permission established | No per-type permission established | No per-type permission established | Host workflow references are not a generic task/attempt/Result tuple; exact owning authorization contract required. |
| launch | Required only for execution.start_failed@1 | Required only for execution.start_failed@1 | No per-type permission established | Exact special event case only; host_session_id is required at event level, not added to Evidence manifest by inference. |
| runtime | No per-type permission established | No per-type permission established | No per-type permission established | Exact event-to-Evidence tuple required; event envelope does not propagate. |
| result | No general per-type permission established | Event/domain scoped only where owning contract permits | May reference one corresponding Result only where the exact owning Result contract permits | Supplied references must resolve and obey same-task constraints; no general cardinality or propagation rule. |
| mock | No per-type permission established for Evidence | No per-type permission established | No per-type permission established | Mock Result task-scoped/no-attempt semantics are not inherited by Mock Evidence. |
| import | No per-type permission established | No per-type permission established | No per-type permission established | Imported provenance does not imply local task/attempt/Result linkage. |

“Not established” means the current contract does not admit the tuple. It is not a wildcard and must not be implemented permissively.

## 4. Exact event-envelope versus manifest boundaries

| Owning event | Event-level association | Evidence-manifest disposition |
|---|---|---|
| evidence.registered@1 | evidence_id required | task_id, execution_attempt_id and result_id only when applicable under the owning domain contract; registration does not authorize every tuple. |
| evidence.digest_verified@1 | evidence_id required | No additional task/attempt/Result association is established. |
| evidence.source_untrusted@1 | evidence_id required | No additional task/attempt/Result association is established. |
| evidence.conflict_detected@1 | evidence_id required; conflicting_evidence_ids identifies conflicting Evidence records | Task/attempt/Result applicability remains a Domain ownership check. |
| execution.start_failed@1 | task_id, execution_attempt_id, host_session_id required | evidence_id must identify Host-generated launch Evidence with source_type=native_host; this is the only explicit type/source/event association case. |

The event's host_session_id must not be copied into Evidence manifest because an event envelope carries it. Likewise, an Evidence manifest reference must not be copied into an event payload unless that event's exact schema requires it.

## 5. Per-type association analysis

### 5.1 request

AUTH-28.1 approved semantic verification of the relationship to an immutable Host task revision when the Evidence use case is task-revision-scoped. It did not authorize a new manifest field or physical tuple. The exact task/revision lookup and owning Evidence association contract remain required.

### 5.2 policy

AUTH-28.2 approved resolution to one exact Host policy evaluation for task-evaluation-scoped Evidence. The physical association representation remains governed by the owning contract. Policy identity/version/digest alone does not authorize a new evaluation_id manifest field or tuple.

### 5.3 authorization

AUTH-28.3 permits verification only against exact Host-authored workflow facts and owning contract versions. It does not make authorization_request_id, challenge_id, token_id, task_id or any other workflow identifier a universal Evidence association field. Exact per-use-case owner mapping remains required.

### 5.4 launch

Preserve only the exact execution.start_failed@1 special case:
- event envelope: task_id, execution_attempt_id and host_session_id required;
- Evidence: Host-generated launch Evidence with source_type=native_host;
- Evidence association: task_id and execution_attempt_id required for this exact case under AUTH-24;
- supplied attempt must exist and belong to the same task;
- no result_id permission is inferred;
- no general launch association allowlist is created.

### 5.5 runtime

AUTH-28.5 requires per-event/per-type tuples explicitly authorized by the owning Evidence/domain contract. Runtime event catalog associations do not become Evidence manifest associations. Every event-to-Evidence mapping requires its own approval.

### 5.6 result

AUTH-28.6 approved one explicit Result reference candidate in a reference-only initial scope, but only under an exact owning tuple with existence and same-task checks. It did not authorize:
- arbitrary result_id association for every Result Evidence;
- multiple Results per Evidence;
- one Evidence shared across Results;
- copying Result body into Evidence;
- Result verification status inheritance;
- propagation from Result events to Evidence manifest.

### 5.7 mock

Mock Result task-scoped/no-attempt behavior is a Result-domain rule. It does not define Mock Evidence task_id, execution_attempt_id or result_id permissions. No tuple is admitted by inference.

### 5.8 import

Imported file metadata, embedded task IDs, external run IDs, filenames, paths and digests do not authorize local task/attempt/Result linkage. No tuple is admitted by inference.

## 6. Recommended owner decisions recorded automatically

The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, recommended B is recorded for each EvidenceType.

### A30.3-01 — request associations

- A: Require task_id + request_revision as a universal Evidence manifest tuple.
- **B (recommended; recorded):** Preserve task-revision semantics only for task-revision-scoped use cases; no new physical tuple or field until the owning contract explicitly permits it.
- C: Infer task/revision from digest or external labels.

**Recorded selection: B.**

### A30.3-02 — policy associations

- A: Add evaluation_id and task_id as required Evidence manifest fields.
- **B (recommended; recorded):** Resolve the exact evaluation semantically for evaluation-scoped use cases; physical association remains owned by the event/domain contract.
- C: Infer evaluation from policy version/digest.

**Recorded selection: B.**

### A30.3-03 — authorization associations

- A: Copy all authorization workflow identifiers into Evidence manifest.
- **B (recommended; recorded):** Keep workflow object references distinct; only exact owner-approved tuples may be used, with no generic identifier-to-manifest mapping.
- C: Permit any matching token/challenge/task identifier as an association.

**Recorded selection: B.**

### A30.3-04 — launch associations

- A: Generalize task/attempt/Host-session associations to every launch Evidence item.
- **B (recommended; recorded):** Preserve task_id + execution_attempt_id for the exact execution.start_failed@1 launch Evidence case; host_session_id remains event-level; no general launch tuple.
- C: Remove the exact existing special case.

**Recorded selection: B.**

### A30.3-05 — runtime associations

- A: Copy task_id and execution_attempt_id from every runtime event envelope into Evidence manifest.
- **B (recommended; recorded):** Require an exact per-event/per-type owning mapping; no event-envelope propagation; unapproved tuples reject.
- C: Allow task-only runtime Evidence as a universal tuple.

**Recorded selection: B.**

### A30.3-06 — result associations

- A: Allow any Result Evidence to link to one or more Results.
- **B (recommended; recorded):** Preserve one corresponding Result reference only where the exact owning Result contract permits it; require existence and same-task checks; no multi-Result or propagation inference.
- C: Prohibit all result_id references, including the existing corresponding-Result reference candidate.

**Recorded selection: B.**

### A30.3-07 — mock associations

- A: Copy Mock Result task-scoped/no-attempt semantics to Mock Evidence.
- **B (recommended; recorded):** Keep Mock Evidence associations independently governed; no task/attempt/Result tuple is inferred from Mock Result.
- C: Create a new universal task-only Mock Evidence tuple.

**Recorded selection: B.**

### A30.3-08 — import associations

- A: Allow local task/Result links when IDs or digests match.
- **B (recommended; recorded):** Keep all Import Evidence local association tuples unapproved until an owning contract explicitly authorizes an exact tuple; imported provenance never creates local linkage.
- C: Allow task_id only and universally forbid attempt/result references.

**Recorded selection: B.**

## 7. Owner decision register

| Decision | Owner selection | Binding disposition |
|---|---|---|
| A30.3-01 | B | Request task-revision semantics remain conditional; no new manifest tuple/field. |
| A30.3-02 | B | Policy evaluation identity is resolved semantically; physical tuple remains owning-contract-defined. |
| A30.3-03 | B | Authorization workflow identifiers do not become universal Evidence associations. |
| A30.3-04 | B | Preserve only the exact launch special case; host_session_id remains event-level. |
| A30.3-05 | B | Runtime event-to-manifest mapping is explicit per event; no propagation. |
| A30.3-06 | B | One corresponding Result reference candidate only under exact owning tuple; same-task checks; no broader cardinality. |
| A30.3-07 | B | Mock Evidence does not inherit Mock Result association semantics. |
| A30.3-08 | B | Import Evidence receives no implicit local association. |

## 8. Required fixtures after contract closure

Every subsequently admitted tuple requires positive, negative and boundary fixtures. Candidate coverage:
1. Exact launch special case with valid task/attempt/Host session and Host launch Evidence.
2. Launch wrong source, wrong type, missing task, missing attempt, nonexistent attempt and cross-task attempt.
3. Request task-revision semantic reference resolving to the exact immutable revision; missing or cross-task revision.
4. Policy evaluation reference resolving to one exact immutable evaluation; missing, ambiguous or cross-task evaluation.
5. Authorization workflow identifier that resolves under its owner contract versus an identifier presented without an approved Evidence mapping.
6. Runtime event envelope containing task/attempt while Evidence manifest tuple is unapproved.
7. Result Evidence referencing one corresponding Result under an approved tuple; nonexistent Result, cross-task Result, unrelated Result, multiple Results and shared Evidence attempts.
8. Mock Result task_id/no-attempt record with attempted association propagation into Mock Evidence.
9. Imported file containing a matching local task_id/result_id/attempt_id; ensure no local linkage is inferred.
10. Attempt-only association with no task identity.
11. Event-envelope association present while manifest association absent, and the inverse.
12. evidence.registered@1 with event-level evidence_id and unsupported task/attempt/Result tuple.
13. evidence.digest_verified@1 and evidence.source_untrusted@1 carrying invented task/attempt/Result references.
14. evidence.conflict_detected@1 with conflicting Evidence IDs but no authorized domain association.
15. Taskless/global/session association attempts and cross-task/multi-attempt/multi-Result sharing attempts.
16. Atomic persistence failure; ensure no partial Evidence/event/projection state and no association permission is inferred from UoW behavior.

Fixture IDs and expected event mappings are not assigned here.

## 9. Remaining gates and next dependency

AUTH-30.3 closes the current conservative disposition but does not create missing owning contracts or authorize new tuples.

Still required:
- exact per-type producer and owning event/domain contracts;
- exact request revision and policy evaluation lookup paths;
- authorization workflow object-to-Evidence mapping;
- exact runtime event-to-Evidence mappings;
- Result reference cardinality and lifecycle behavior;
- Host Mock simulation ownership and import receipt semantics;
- positive/negative/boundary fixtures for each future admitted tuple.

Next: **AUTH-30.4 — Per-type authoritative record and metadata contract closure**.

## 10. Safety and non-authorization

Documentation-only. No code, tests, manifest fields, event payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migration, Evidence storage, verifier, repository behavior or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

AUTH-30.3 records the current association disposition. It does not create new manifest tuples or authorize implicit event-to-manifest propagation.
