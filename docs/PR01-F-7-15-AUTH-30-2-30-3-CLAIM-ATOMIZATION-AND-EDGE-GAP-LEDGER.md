# PR01-F.7.15 — AUTH-30.2/30.3 Claim Atomization and Edge Gap Ledger

- Workstream: PR01-F
- Status: **BOUNDED CLAIM ATOMIZATION COMPLETE; CHILD-EDGE COVERAGE PARTIAL; FULL DENOMINATOR UNKNOWN**
- Date: 2026-12-12
- PR: #102 — Open / Draft / Unmerged
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: AUTH-30.2 and AUTH-30.3 claim-level obligations, owner decisions, exact FDR/vector mapping, and traceability gaps
- Method: exact source line anchors from pinned blobs; independent obligation IDs; FDR/TV mapping only where the condition is directly represented
- Non-authorization: documentation-only; no authority source, index, schema, fixture, test, CI or runtime file modified

## 1. Source baseline and integrity

| Artifact | Blob SHA | Lines |
|---|---|---:|
| `docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md` | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | 251 |
| `docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md` | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` | 236 |
| `docs/pr01f-traceability-index.v1.json` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | 2048 |
| `docs/PR01-F-2-TRACEABILITY-INDEX-SCHEMA-AND-CONTRACT-DRIFT-RULE-CATALOG.md` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | 239 |
| `docs/PR01-F-5-TRACEABILITY-CONSISTENCY-CHECKER-SPECIFICATION-AND-TEST-VECTOR-DESIGN.md` | `c324c9723262463fd6fc95e3bdc41ed84e198802` | 327 |
| `docs/PR01-F-6-INDEPENDENT-REVIEW-OF-TRACEABILITY-CHECKER-SPECIFICATION-AND-VECTOR-COVERAGE.md` | `848c9824adac1a640d1f16c452f81558d887dc9d` | 226 |

The v1 index contains 117 records. It has 56 source-pair records and eight association-matrix records for the two source documents. Those records remain row/cell level; none is treated as proof that every adjacent claim has an individual child edge.

## 2. Atomization rules

A claim atom is an independently testable normative proposition, including:
- required positive condition;
- prohibited inference or mutation;
- conditional exception and each conjunct necessary for that exception;
- owner decision selection and its binding consequence;
- dependency/prerequisite;
- fixture obligation and its execution-evidence limitation.

A compound paragraph is split where separate facts could independently be true/false or where distinct failure modes have distinct FDR/vector behavior. Source line ranges are retained as provenance. Inventory-local IDs below are not domain identifiers and do not alter the source contract.

Status meanings:
- **TRACE_PRESENT** — exact current index record exists for the same scope; only that scope is covered.
- **UNRESOLVED** — no exact child-level index record is established, or a broad row record cannot prove the child claim.
- **BLOCKED** — source authority or dependent owner evidence is explicitly blocked.
- **NOT_APPLICABLE_AUTHORIZED** — not used in this packet; no N/A is inferred.

## 3. AUTH-30.2 — source/producer claim atoms

| Atom ID | Exact source anchor | Atomic obligation | Applicable FDR | Exact F5/F6 vector | Child-edge state | Gap / limitation |
|---|---|---|---|---|---|---|
| A302-C01 | §2 L32 | native_host origin alone is not proof of observation/conclusion correctness | FDR-002; FDR-017 | TV-036/037; F6-TV-010a-d | UNRESOLVED | No child-level trace record; source-pair matrix records do not prove producer authority. |
| A302-C02 | §2 L33 | firefox_extension observation is not Host authorization, policy evaluation or execution truth | FDR-002 | TV-012; TV-031; F6-TV-003 | UNRESOLVED | No per-claim trace record. |
| A302-C03 | §2 L34 | user_interaction does not prove identity, understanding, legal consent or authorization | FDR-002; FDR-017 | TV-036; F6-TV-010 | UNRESOLVED | No per-claim trace record. |
| A302-C04 | §2 L35 | executor_observation is future-reserved and requires independent Host verification; WP07 has no production writer and Executors remain disabled | FDR-002; FDR-017; FDR-014 | TV-012; TV-039; F6-TV-003; F6-TV-011 | UNRESOLVED | No per-claim trace record; no production writer evidence. |
| A302-C05 | §2 L36 | imported receipt does not authenticate original creator/path/metadata/signature/content truth | FDR-002 | TV-031; F6-TV-003 | UNRESOLVED | No child-level trace record. |
| A302-C06 | §2 L37 | mock simulation does not prove real execution or authorize Mock Evidence by itself | FDR-002 | TV-031; F6-TV-003 | UNRESOLVED | No child-level trace record. |
| A302-C07 | §2 L38 | chatgpt_dom cannot create Host-authoritative policy, authorization or execution facts | FDR-002 | TV-012; TV-031; F6-TV-003 | UNRESOLVED | No child-level trace record. |
| A302-C08 | §2 L40-L45 | Evidence.source_type is distinct from Event source, actor_type and Result.source_type; matching spelling creates no mapping | FDR-002; FDR-006; FDR-009 | TV-016; TV-021/022; F6-TV-003 | UNRESOLVED | Source-pair records only cover §3 matrix cells, not cross-domain non-equivalence. |
| A302-C09 | §3 L53-L60 | all 56 EvidenceType/source_type cells retain their exact current disposition | FDR-001; FDR-002 | TV-009/010/012; F6-TV-002/003 | TRACE_PRESENT | 56 exact source-pair records exist; does not cover adjacent conjunctive producer claims. |
| A302-C10 | §3 L62 | Reject is current contract non-admission, not permanent prohibition; Allow only is exact event/trigger, not general allowlist | FDR-001; FDR-003 | TV-009/011; F6-TV-002/004 | UNRESOLVED | Matrix records capture cell disposition, not semantic interpretation. |
| A302-C11 | §4.1 L68 | request authority is Host task revision/digest/validation facts; caller labels, DOM and imported claims are not Host facts | FDR-002; FDR-009 | TV-012/021/031; F6-TV-003 | UNRESOLVED | No per-type authority child edge. |
| A302-C12 | §4.2 L74 | policy authority is exact Host policy evaluation and immutable snapshot; verification does not rerun policy; external allow/deny claim is not Host evaluation | FDR-002; FDR-009; FDR-019 | TV-021/024; F6-TV-003 | UNRESOLVED | Authority source pair remains rejected; no exact claim record. |
| A302-C13 | §4.3 L80 | authorization authority is Host workflow/challenge/confirmation/non-secret credential lifecycle; prompted/acknowledged/confirmed/identity/legal consent remain distinct | FDR-002; FDR-017 | TV-036/037; F6-TV-010 | UNRESOLVED | No child-level trace record. |
| A302-C14 | §4.4 L86-L91 | only Host-authored launch Evidence for exact execution.start_failed@1 may use launch/native_host and only when all five stated conditions hold | FDR-003; FDR-005; FDR-006 | TV-011/014/015/016/032; F6-TV-004/005 | UNRESOLVED | TR-SOURCE-LAUNCH-NATIVE_HOST captures the matrix cell, not the five conjuncts. |
| A302-C15 | §4.4 L93 | uncertain creation, Host crash in creation window, PID absence alone and unproven permission denial do not satisfy trigger | FDR-003 | TV-011; F6-TV-004 | UNRESOLVED | No exact trigger-negative trace record. |
| A302-C16 | §4.5 L99 | runtime event catalog membership is not Evidence admission; each Host observation needs exact contract; Executor content remains non-authoritative pending Host validation | FDR-002; FDR-006; FDR-017 | TV-012/016/036; F6-TV-003/010 | UNRESOLVED | No event-to-Evidence child mapping. |
| A302-C17 | §4.6 L105 | Result.source_type is a distinct enum and does not authorize EvidenceType=result; verification/provenance independent | FDR-002; FDR-009 | TV-021/022/031; F6-TV-003 | UNRESOLVED | No per-claim trace record. |
| A302-C18 | §4.7 L111 | Mock Result semantics do not create Mock Evidence permission; Host Mock harness needs exact producer contract | FDR-002; FDR-017 | TV-031/036; F6-TV-003/010 | UNRESOLVED | No per-claim trace record. |
| A302-C19 | §4.8 L117 | EvidenceType=import and source_type=imported are separate; receipt is not original-origin authentication | FDR-002; FDR-017 | TV-031/036; F6-TV-003/010 | UNRESOLVED | No per-claim trace record. |
| A302-C20 | §5 L124-L133 | ten global non-inference rules remain individually binding | FDR-002; FDR-006; FDR-009; FDR-017; FDR-021 | TV-012/016/021/029/036; F6-TV-003/010 | UNRESOLVED | Ten child claims require independent edges; no record per numbered rule. |
| A302-C21 | §7 L205-L216 | eight A30.2 decisions B and binding dispositions remain exact | FDR-001; FDR-002; FDR-003 | TV-009/010/011; F6-TV-002/004 | UNRESOLVED | Matrix records reflect current dispositions, not decision-selection provenance. |
| A302-C22 | §7 L221-L225 | decisions confirm current matrix, preserve narrow exception, allow no new pair, and define no producer schemas/runtime behavior | FDR-001; FDR-002; FDR-003; FDR-023 | TV-009/011/041; F6-TV-002/004/013 | UNRESOLVED | No decision-consequence child edges. |
| A302-C23 | §7 L227-L234 | future expansion requires seven explicit producer, Host fact, fit, trust, tuple, fixture and owner revision inputs | FDR-001; FDR-002; FDR-017; FDR-022 | TV-031/036/037/040; F6-TV-003/010/012 | UNRESOLVED | Prerequisite bundle not represented as seven child records. |
| A302-C24 | §8 L238-L242 | source disposition closure does not close producer contracts; association cannot be inferred from source pair/event envelope | FDR-002; FDR-006; FDR-022 | TV-016/040; F6-TV-003/012 | UNRESOLVED | No child-level edge. |

### 3.1 Matrix cell records versus claim records

The 56 records `TR-SOURCE-{EVIDENCE_TYPE}-{SOURCE_TYPE}` provide exact trace presence for the §3 matrix cells. They do not individually trace:
- each source-type trust limitation in §2;
- the semantic interpretation of Reject versus Allow only in §3;
- producer authority and validation conditions in §4;
- the ten numbered non-inference rules in §5;
- each launch exception conjunct and each negative trigger condition;
- owner-decision selection and its consequences;
- the seven future expansion prerequisites.

Thus A302-C09 is TRACE_PRESENT at matrix-cell scope; the other atoms remain UNRESOLVED at child-edge scope even when a related FDR/vector exists.

### 3.2 Launch special-case conjunct ledger

The launch exception is conjunctive, not a single Boolean permission:

| Conjunct | Source anchor | Required fact | Failure / mutation mapping | Edge state |
|---|---|---|---|---|
| L-01 | AUTH-30.2 §4.4 L86-L87 | EvidenceType=launch and source_type=native_host | FDR-001/002; F6-TV-002/003 | UNRESOLVED child edge |
| L-02 | §4.4 L86-L88 | Exact event is execution.start_failed@1 | FDR-003; TV-011; F6-TV-004 | UNRESOLVED child edge |
| L-03 | §4.4 L88 | Host receives explicit OS process-creation API failure | FDR-003; TV-011; F6-TV-004 | UNRESOLVED child edge |
| L-04 | §4.4 L89 | Host establishes target process was not created | FDR-003; TV-011; F6-TV-004 | UNRESOLVED child edge |
| L-05 | §4.4 L90 | Event task_id, execution_attempt_id and host_session_id resolve under owner contract | FDR-005/006; TV-014/015/016; F6-TV-005a-d | UNRESOLVED child edge |
| L-06 | §4.4 L91 | Evidence registration and corresponding event/projections obey existing same-UoW contract | FDR-018; TV-034/035; F6-TV-007a-c | UNRESOLVED; concrete adapter proof absent |
| L-07 | §4.4 L93 | Uncertain creation, Host crash in creation window, PID absence alone, or unproven permission denial do not satisfy trigger | FDR-003; TV-011; F6-TV-004 | UNRESOLVED child edge |

A single matrix record for launch/native_host does not close L-02 through L-07. No trigger broadening is permitted.

## 4. AUTH-30.3 — association claim atoms

| Atom ID | Exact source anchor | Atomic obligation | Applicable FDR | Exact F5/F6 vector | Child-edge state | Gap / limitation |
|---|---|---|---|---|---|---|
| A303-C01 | §2 L25-L26 | task/attempt/result references are applicable, not universal; owning event/domain contract defines required/optional/forbidden | FDR-004; FDR-006 | TV-013/016; F6-TV-005 | UNRESOLVED | No per-rule trace record. |
| A303-C02 | §2 L27-L28 | supplied attempt must exist and belong to same task; task identity never inferred from attempt alone | FDR-004; FDR-005 | TV-014; F6-TV-005a/b | UNRESOLVED | No child-level association invariant record. |
| A303-C03 | §2 L29-L30 | supplied result resolves to corresponding Result, same-task only; reference does not duplicate Result body | FDR-020 | TV-017/025; F6-TV-005 | UNRESOLVED | No exact child edge; Result authority remains contract-dependent. |
| A303-C04 | §2 L31 | event-envelope and manifest associations are independent; no automatic population/authorization | FDR-006 | TV-015/016; F6-TV-005d | UNRESOLVED | Per-type matrix records do not represent event/manifest separation. |
| A303-C05 | §2 L32-L34 | registered/digest_verified/source_untrusted/conflict_detected event association rules remain distinct | FDR-006; FDR-007 | TV-016/018/019; F6-TV-005d | UNRESOLVED | No event-row-specific index record. |
| A303-C06 | §2 L35-L36 | unapproved tuple rejected; no wildcard/taskless/global/session/cross-task/multi-attempt/multi-Result inference; UoW atomicity does not broaden scope | FDR-004; FDR-005; FDR-020; FDR-018 | TV-013/017/034/035; F6-TV-005/007 | UNRESOLVED | No child-level edge; UoW conformance remains separate. |
| A303-C07 | §3 L42-L49 | eight EvidenceType rows define exact per-type association boundary | FDR-004; FDR-020 | TV-013/017; F6-TV-005 | TRACE_PRESENT | Eight exact TR-ASSOCIATION-* records; row-level only. |
| A303-C08 | §3 L51 | Not established means current contract does not admit tuple; it is not wildcard/permissive implementation | FDR-004; FDR-020 | TV-013/017; F6-TV-005 | UNRESOLVED | Eight row records do not separately trace definition semantics. |
| A303-C09 | §4 L57-L61 | five event-envelope rows define event-only requirements and single explicit launch type/source/event mapping | FDR-005; FDR-006; FDR-007 | TV-014/015/016/018/019; F6-TV-005 | UNRESOLVED | No event-row-specific trace IDs. |
| A303-C10 | §4 L63 | host_session_id remains event-level; event fields cannot be copied to manifest and vice versa absent exact schema | FDR-005; FDR-006 | TV-015/016; F6-TV-005d | UNRESOLVED | No event/manifest boundary child record. |
| A303-C11 | §5.1 L69 | request semantic task-revision binding only; no physical tuple/new manifest field; exact lookup and owning contract remain required | FDR-004; FDR-015 | TV-013/042; F6-TV-008 | UNRESOLVED | No exact lookup/anchor child edge. |
| A303-C12 | §5.2 L73 | policy semantic exact evaluation only; no evaluation_id field; identity/version/digest does not authorize tuple | FDR-004; FDR-009; FDR-015 | TV-013/021/042; F6-TV-008 | UNRESOLVED | No per-claim edge. |
| A303-C13 | §5.3 L77 | authorization workflow identifiers are not universal manifest fields; exact per-use-case owner mapping required | FDR-004; FDR-017 | TV-013/036; F6-TV-010 | UNRESOLVED | No per-claim edge. |
| A303-C14 | §5.4 L81-L87 | launch exception requires event envelope task/attempt/session; Host launch Evidence; manifest task+attempt; same-task attempt; no result_id; no general allowlist | FDR-003; FDR-005; FDR-006 | TV-011/014/015/016; F6-TV-004/005a-d | UNRESOLVED | TR-ASSOCIATION-LAUNCH is row-level only, not six conjuncts. |
| A303-C15 | §5.5 L91 | runtime tuples require per-event/per-type owner approval; no event propagation | FDR-004; FDR-006 | TV-013/016; F6-TV-005 | UNRESOLVED | No event-to-Evidence mapping edge. |
| A303-C16 | §5.6 L95-L101 | one corresponding Result reference candidate only under exact tuple; six listed non-authorized expansions remain prohibited | FDR-020 | TV-017/023/025; F6-TV-005 | UNRESOLVED | No cardinality/lifecycle child records. |
| A303-C17 | §5.7 L105 | Mock Result task/no-attempt semantics do not define Mock Evidence tuples | FDR-004; FDR-020 | TV-013/017; F6-TV-005 | UNRESOLVED | No per-claim edge. |
| A303-C18 | §5.8 L109 | imported metadata, embedded IDs, external IDs, filenames, paths and digests do not authorize local linkage | FDR-004; FDR-020 | TV-013/017; F6-TV-005 | UNRESOLVED | No per-claim edge. |
| A303-C19 | §6 L121-L177 | eight A30.3 decisions B and their binding consequences remain exact | FDR-004; FDR-005; FDR-006; FDR-020 | TV-013/014/015/016/017; F6-TV-005 | UNRESOLVED | TR-ASSOCIATION records do not encode decision option/selection provenance. |
| A303-C20 | §8 L194-L210 | 16 fixture candidate statements require positive/negative/boundary coverage after contract closure; no fixture IDs assigned | FDR-013; FDR-020 | TV-030/031/032; F6-TV-003/005 | UNRESOLVED | Specification candidates only; not executable evidence. |
| A303-C21 | §9 L216-L225 | seven remaining owning-contract/lookup/mapping/cardinality/mock/import/fixture dependencies remain open | FDR-015; FDR-016; FDR-017; FDR-022 | TV-036/037/040/042; F6-TV-008/009/010/012 | UNRESOLVED | No child-level dependency edge. |

### 4.1 Exact association boundary

The current index has eight `TR-ASSOCIATION-{EVIDENCE_TYPE}` records. These support only the eight §3 per-type matrix rows. They do not independently trace each §2 invariant, each §4 event row, or each §5 per-type semantic rule.

The exact launch case remains:
- Event envelope requires `task_id`, `execution_attempt_id`, `host_session_id`.
- Evidence is Host-generated launch Evidence with `source_type=native_host`.
- Evidence manifest association requires `task_id + execution_attempt_id` for this exact case.
- Supplied attempt must exist and belong to the same task.
- No `result_id` permission is inferred.
- No general launch association allowlist exists.

The event-only `host_session_id` must not become a manifest field by inference.

### 4.2 Result reference constraints

AUTH-30.3 §5.6 contains one reference-only candidate, not a universal Result association. The following are independent prohibited expansions:
1. arbitrary `result_id` for every Result Evidence;
2. multiple Results per Evidence;
3. one Evidence shared across Results;
4. copying Result body into Evidence;
5. inheriting Result verification status;
6. propagating Result events into Evidence manifest.

FDR-020 and TV-017/F6-TV-005 cover the broad result-association mutation family. Exact child-level index edges for each prohibited expansion remain UNRESOLVED.

## 5. Owner decision atomization

Each recorded B decision is split into (a) the decision identity, (b) selected option, and (c) binding consequence. This packet confirms the recorded selection from the pinned authority sources; it does not create a new approval.

### 5.1 AUTH-30.2 decisions

| Decision | Selection | Binding consequence | Related rule/vector |
|---|---|---|---|
| A30.2-01 | B | request source pairs remain rejected pending producer contract and matrix revision | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-02 | B | policy source pairs remain rejected pending exact Host evaluation producer contract | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-03 | B | authorization source pairs remain rejected pending Host workflow producer mapping | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-04 | B | preserve only launch + native_host + execution.start_failed@1 | FDR-003; F6-TV-002/004 as applicable |
| A30.2-05 | B | runtime source pairs remain rejected pending exact event mapping and Host validation | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-06 | B | result source pairs remain rejected; Result.source_type remains distinct | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-07 | B | Mock Evidence source pairs remain rejected pending Host Mock contract | FDR-001/002; F6-TV-002/004 as applicable |
| A30.2-08 | B | Import Evidence source pairs remain rejected pending Host import receipt contract | FDR-001/002; F6-TV-002/004 as applicable |

### 5.2 AUTH-30.3 decisions

| Decision | Selection | Binding consequence | Related rule |
|---|---|---|---|
| A30.3-01 | B | task-revision semantic only; no physical tuple | FDR-004 |
| A30.3-02 | B | exact policy evaluation semantic resolution; no evaluation_id field | FDR-004 |
| A30.3-03 | B | owner-approved authorization tuples only; no generic mapping | FDR-004/017 |
| A30.3-04 | B | task_id + execution_attempt_id only for exact start_failed; host_session_id event-level | FDR-003/005/006 |
| A30.3-05 | B | per-event/per-type owner mapping; no event propagation | FDR-004/006 |
| A30.3-06 | B | one corresponding Result only under exact owner contract; existence/same-task; no multi-Result | FDR-020 |
| A30.3-07 | B | no Mock Evidence tuple inferred from Mock Result | FDR-004 |
| A30.3-08 | B | no Import local tuple until exact owner contract approves | FDR-004/020 |

Decision records are not independent index child edges. The matrix records preserve current dispositions but do not prove why option B was selected or encode every consequence.

## 6. Fixture candidate decomposition and evidence status

AUTH-30.3 §8 L195-L210 lists 16 fixture candidate statements. The candidates are requirements for future fixture design after contract closure. They are not fixture IDs, runnable test cases, test results, or evidence that any test passed.

| Candidate | Source line | Main negative/positive boundary | Related FDR / vectors | Current state |
|---|---:|---|---|---|
| FX-C01 | 195 | exact launch positive control with valid task/attempt/session and Host Evidence | FDR-003/005; TV-032; F6-TV-004/005 | specification only |
| FX-C02 | 196 | wrong source/type, missing task/attempt, nonexistent or cross-task attempt | FDR-002/003/005; TV-011/014; F6-TV-004/005a-b | specification only |
| FX-C03 | 197 | exact immutable request revision vs missing/cross-task revision | FDR-004/015; TV-013/042; F6-TV-008 | specification only |
| FX-C04 | 198 | exact immutable policy evaluation vs missing/ambiguous/cross-task evaluation | FDR-004/015; TV-013/042; F6-TV-008 | specification only |
| FX-C05 | 199 | owner-resolved authorization workflow ID vs unapproved mapping | FDR-004/017; TV-036; F6-TV-010 | specification only |
| FX-C06 | 200 | runtime event contains task/attempt but manifest tuple remains unapproved | FDR-004/006; TV-013/016; F6-TV-005 | specification only |
| FX-C07 | 201 | one corresponding Result vs nonexistent/cross-task/unrelated/multiple/shared | FDR-020; TV-017; F6-TV-005 | specification only |
| FX-C08 | 202 | Mock Result task/no-attempt semantics not propagated to Mock Evidence | FDR-004; TV-013; F6-TV-005 | specification only |
| FX-C09 | 203 | imported matching local IDs do not create local linkage | FDR-004/020; TV-013/017; F6-TV-005 | specification only |
| FX-C10 | 204 | attempt-only association cannot infer task | FDR-005; TV-014; F6-TV-005b | specification only |
| FX-C11 | 205 | event association and manifest association remain independent in both directions | FDR-006; TV-016; F6-TV-005d | specification only |
| FX-C12 | 206 | registered event evidence_id does not authorize unsupported task/attempt/Result tuple | FDR-006/007; TV-016/019; F6-TV-005d | specification only |
| FX-C13 | 207 | digest_verified/source_untrusted do not gain invented task/attempt/Result references | FDR-006; TV-016; F6-TV-005d | specification only |
| FX-C14 | 208 | conflict event IDs do not authorize domain association | FDR-006; TV-016; F6-TV-005d | specification only |
| FX-C15 | 209 | taskless/global/session/cross-task/multi-attempt/multi-Result sharing rejected | FDR-004/005/020; TV-013/017; F6-TV-005 | specification only |
| FX-C16 | 210 | atomic persistence failure does not imply association permission; no partial state | FDR-018; TV-034/035; F6-TV-007 | specification only |

The 16 candidates are not subdivided into more fixture IDs here. A future test design may split a candidate into multiple executable cases only where the owning source contract and exact boundary support that split. FDR-013 prohibits calling these prose candidates executable or passed tests.

## 7. FDR and vector mapping discipline

### 7.1 Direct mappings used

- FDR-001: unauthorized change to any of 56 source-pair dispositions.
- FDR-002: positive fixture/registration path for one of 55 rejected source pairs.
- FDR-003: launch/native_host exception broadened beyond exact execution.start_failed@1.
- FDR-004: physical tuple introduced where AUTH-30.3 does not admit it.
- FDR-005: launch tuple missing task/attempt, adding result_id, or promoting host_session_id into manifest.
- FDR-006: event-envelope fields copied to manifest without exact owner authority.
- FDR-007: evidence.registered@1 field set differs from exactly evidence_type/source_type/evidence_digest.
- FDR-013: prose fixture misrepresented as runnable test/pass.
- FDR-018: generic RO-UoW wording claimed as concrete adapter conformance.
- FDR-020: Result candidate generalized to arbitrary/many-to-many/cross-task.
- FDR-022: missing traceability record is coverage information only.
- FDR-023: documentation consistency report misrepresented as runtime conformance.

### 7.2 Relevant vectors

- TV-009 and F6-TV-002: unchanged 56-pair baseline / independent disposition mutation.
- TV-010 and F6-TV-003: positive claims for each of 55 rejected pairs.
- TV-011 and F6-TV-004: launch exception scope.
- TV-013 through TV-017 and F6-TV-005a-d: association and event/manifest boundaries.
- TV-030 through TV-032: fixture classification and exact launch fixture boundary.
- TV-034/035 and F6-TV-007a-c: RO-UoW claims and read-side boundaries.
- TV-040/F6-TV-012: coverage omission and unknown denominator.

These are **specification vectors**, not executed tests. FDR/vector relevance does not create a trace edge for the source claim; it is a rule/vector mapping only.

## 8. Required-edge gap ledger

| Edge family | Required source atom → target | Current exact index support | Status |
|---|---|---|---|
| E-01 source pair | each of 56 matrix cells → source record | 56 exact records | TRACE_PRESENT at cell level |
| E-02 producer authority | each EvidenceType producer/authority claim → authority contract | broad matrix records only | UNRESOLVED |
| E-03 trust boundary | source-type semantics → producer verification/predicate | none at child level | UNRESOLVED |
| E-04 conditional exception | each launch conjunct and negative trigger → exact launch source/event contract | launch pair record only | UNRESOLVED |
| E-05 association | eight per-type rows → association record | 8 exact records | TRACE_PRESENT at row level |
| E-06 event/manifest | five event rows → exact event schema and manifest boundary | no event-specific record | UNRESOLVED |
| E-07 tuple invariants | same-task, no attempt-only inference, no cross-task, no duplication | no child-level record | UNRESOLVED |
| E-08 owner decision | decision → selected option → binding consequence | matrix disposition only | UNRESOLVED |
| E-09 fixture | each candidate → exact positive/negative/boundary test specification | no fixture record | UNRESOLVED |
| E-10 rule/vector | each claim → exact FDR and TV/F6 trigger | source docs and vectors only | UNRESOLVED as index edge |
| E-11 dependency | each missing owning contract/lookup/owner evidence → blocker/owner | broad blockers only | BLOCKED / UNRESOLVED |
| E-12 non-authorization | each explicit safety limit → relevant gate/authority | broad gate records only | UNRESOLVED |

## 9. Denominator and coverage conclusion

| Population | Count / state |
|---|---:|
| AUTH-30.2 source/producer claim atoms in this bounded ledger | 24 |
| AUTH-30.3 association claim atoms in this bounded ledger | 21 |
| Bounded claim atoms | 45 |
| Source matrix cell records | 56 |
| Association matrix row records | 8 |
| Owner decisions (both packets) | 16 |
| AUTH-30.3 fixture candidates | 16 |
| Claim atoms with a child-level exact trace record established in this ledger | 0 |
| Matrix cell/row atoms with exact records | 64 |
| Complete AUTH-30.2/30.3 claim-level denominator | **UNKNOWN** |
| Complete PR01-F claim-level denominator | **UNKNOWN** |

The zero above means no child-level claim atom is separately represented by an exact index record; it does not erase the 64 exact matrix cell/row records. Those are counted in their own scope. No aggregate percentage is calculated because the complete denominator is unknown and the atom populations have different granularity.

## 10. Next step

Proceed with **PR01-F.7.16 — AUTH-30.4/30.5 Authority, Metadata and Digest Claim Atomization**:
1. Pin and atomize per-type authoritative-record and metadata contracts (AUTH-30.4).
2. Atomize Evidence registration/storage/content/digest/privacy requirements in the next controlling sources.
3. Map each independent claim to exact FDR-007/008/009/017/019 and corresponding TV/F6 vectors only where direct.
4. Preserve BLOCKED/UNVERIFIED and owner evidence gaps; no invented Profile/Check IDs or owner attestations.
5. Keep complete PR01-F denominator UNKNOWN until all controlling source families are exhausted.

## 11. Non-authorization

This document does not:
- modify AUTH-30.2, AUTH-30.3, F2, F5, F6 or the v1 index;
- alter any source-pair or association disposition;
- admit a new Evidence source, tuple, event mapping or manifest field;
- define new producer contracts, Profile/Check identifiers, Evidence Record versions, or owner identities;
- assign fixture IDs, create runnable tests, or claim tests executed;
- establish historical bytes, privacy/retention approval, concrete RO-UoW adapter proof, or runtime conformance;
- modify checker code, tests, CI, schema, registry, database or runtime behavior;
- activate an Executor, enable production execution, or authorize side effects;
- merge PR #102 or change its Draft state.

**PR01-E Evidence verification exit remains NOT PASSED.** PR #102 remains Open / Draft / Unmerged.
