# PR01-F.7.14 — Paragraph, Table-Row and Claim-Level Child Atomization (Batch 1)

- Workstream: PR01-F
- Status: **BATCH 1 INVENTORY COMPLETE; FULL CLAIM-LEVEL DENOMINATOR REMAINS UNKNOWN**
- Date: 2026-12-12
- PR: #102 — Open / Draft / Unmerged
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: PR01-F.7.13 — Required-Edge Atomization and Source-Anchor Inventory
- Scope: AUTH-30.2 source/producer and AUTH-30.3 association
- Method: exact pinned-blob line inventory; explicit matrix-cell expansion; exact trace-record ID matching
- Safety: documentation-only; no authority source, index, schema, fixture, test, CI or runtime file modified

## 1. Executive result

This first bounded child-atomization batch re-read the two controlling source documents and the current traceability index from the PR branch.

| Item | Result |
|---|---:|
| AUTH-30.2 source blob | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` |
| AUTH-30.3 source blob | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` |
| Index blob | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` |
| AUTH-30.2 non-matrix body anchors | 120 |
| AUTH-30.3 non-matrix body anchors | 117 |
| Source-pair cell atoms | 56 |
| Association matrix row atoms | 8 |
| General body child anchors assigned IDs | 237 |
| Existing index records | 117 |

The inventory separates three levels:
1. **Source-line child anchor:** one paragraph, list item or table row, with exact source line and blob SHA.
2. **Matrix cell/row atom:** one finite source-pair cell or one per-EvidenceType association row.
3. **Claim-level obligation atom:** one independently testable required/prohibited/conditional assertion. A source line may contain several claims, so line-level child anchors do not automatically close claim-level atomization.

All 56 source-pair cells and 8 association matrix rows have exact matching trace IDs. This establishes finite matrix-row/cell trace presence only; it does not establish all downstream claim edges.

## 2. Source-pair matrix: all 56 cells

Source authority: `docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md`, §3, matrix source line shown below. The trace record is matched by its exact stable trace_id and source anchor.

| EvidenceType | source_type | Source disposition | Source line | Exact trace_id | Index disposition | Index source_anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| request | native_host | Reject | L53 | TR-SOURCE-REQUEST-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: native_host |
| request | firefox_extension | Reject | L53 | TR-SOURCE-REQUEST-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: firefox_extension |
| request | user_interaction | Reject | L53 | TR-SOURCE-REQUEST-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: user_interaction |
| request | executor_observation | Reject | L53 | TR-SOURCE-REQUEST-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: executor_observation |
| request | imported | Reject | L53 | TR-SOURCE-REQUEST-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: imported |
| request | mock | Reject | L53 | TR-SOURCE-REQUEST-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: mock |
| request | chatgpt_dom | Reject | L53 | TR-SOURCE-REQUEST-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: request, column: chatgpt_dom |
| policy | native_host | Reject | L54 | TR-SOURCE-POLICY-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: native_host |
| policy | firefox_extension | Reject | L54 | TR-SOURCE-POLICY-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: firefox_extension |
| policy | user_interaction | Reject | L54 | TR-SOURCE-POLICY-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: user_interaction |
| policy | executor_observation | Reject | L54 | TR-SOURCE-POLICY-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: executor_observation |
| policy | imported | Reject | L54 | TR-SOURCE-POLICY-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: imported |
| policy | mock | Reject | L54 | TR-SOURCE-POLICY-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: mock |
| policy | chatgpt_dom | Reject | L54 | TR-SOURCE-POLICY-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: policy, column: chatgpt_dom |
| authorization | native_host | Reject | L55 | TR-SOURCE-AUTHORIZATION-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: native_host |
| authorization | firefox_extension | Reject | L55 | TR-SOURCE-AUTHORIZATION-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: firefox_extension |
| authorization | user_interaction | Reject | L55 | TR-SOURCE-AUTHORIZATION-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: user_interaction |
| authorization | executor_observation | Reject | L55 | TR-SOURCE-AUTHORIZATION-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: executor_observation |
| authorization | imported | Reject | L55 | TR-SOURCE-AUTHORIZATION-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: imported |
| authorization | mock | Reject | L55 | TR-SOURCE-AUTHORIZATION-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: mock |
| authorization | chatgpt_dom | Reject | L55 | TR-SOURCE-AUTHORIZATION-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: authorization, column: chatgpt_dom |
| launch | native_host | Allow only for execution.start_failed@1 | L56 | TR-SOURCE-LAUNCH-NATIVE_HOST | ADMITTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: native_host |
| launch | firefox_extension | Reject | L56 | TR-SOURCE-LAUNCH-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: firefox_extension |
| launch | user_interaction | Reject | L56 | TR-SOURCE-LAUNCH-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: user_interaction |
| launch | executor_observation | Reject | L56 | TR-SOURCE-LAUNCH-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: executor_observation |
| launch | imported | Reject | L56 | TR-SOURCE-LAUNCH-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: imported |
| launch | mock | Reject | L56 | TR-SOURCE-LAUNCH-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: mock |
| launch | chatgpt_dom | Reject | L56 | TR-SOURCE-LAUNCH-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: launch, column: chatgpt_dom |
| runtime | native_host | Reject | L57 | TR-SOURCE-RUNTIME-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: native_host |
| runtime | firefox_extension | Reject | L57 | TR-SOURCE-RUNTIME-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: firefox_extension |
| runtime | user_interaction | Reject | L57 | TR-SOURCE-RUNTIME-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: user_interaction |
| runtime | executor_observation | Reject | L57 | TR-SOURCE-RUNTIME-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: executor_observation |
| runtime | imported | Reject | L57 | TR-SOURCE-RUNTIME-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: imported |
| runtime | mock | Reject | L57 | TR-SOURCE-RUNTIME-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: mock |
| runtime | chatgpt_dom | Reject | L57 | TR-SOURCE-RUNTIME-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: runtime, column: chatgpt_dom |
| result | native_host | Reject | L58 | TR-SOURCE-RESULT-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: native_host |
| result | firefox_extension | Reject | L58 | TR-SOURCE-RESULT-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: firefox_extension |
| result | user_interaction | Reject | L58 | TR-SOURCE-RESULT-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: user_interaction |
| result | executor_observation | Reject | L58 | TR-SOURCE-RESULT-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: executor_observation |
| result | imported | Reject | L58 | TR-SOURCE-RESULT-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: imported |
| result | mock | Reject | L58 | TR-SOURCE-RESULT-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: mock |
| result | chatgpt_dom | Reject | L58 | TR-SOURCE-RESULT-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: result, column: chatgpt_dom |
| mock | native_host | Simulated generation | L37 | TR-SOURCE-MOCK-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: native_host |
| mock | firefox_extension | Does not prove real execution or authorize Mock Evidence by itself. | L37 | TR-SOURCE-MOCK-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: firefox_extension |
| mock | user_interaction |  | L37 | TR-SOURCE-MOCK-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: user_interaction |
| mock | executor_observation |  | L37 | TR-SOURCE-MOCK-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: executor_observation |
| mock | imported |  | L37 | TR-SOURCE-MOCK-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: imported |
| mock | mock |  | L37 | TR-SOURCE-MOCK-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: mock |
| mock | chatgpt_dom |  | L37 | TR-SOURCE-MOCK-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: mock, column: chatgpt_dom |
| import | native_host | Reject | L60 | TR-SOURCE-IMPORT-NATIVE_HOST | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: native_host |
| import | firefox_extension | Reject | L60 | TR-SOURCE-IMPORT-FIREFOX_EXTENSION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: firefox_extension |
| import | user_interaction | Reject | L60 | TR-SOURCE-IMPORT-USER_INTERACTION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: user_interaction |
| import | executor_observation | Reject | L60 | TR-SOURCE-IMPORT-EXECUTOR_OBSERVATION | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: executor_observation |
| import | imported | Reject | L60 | TR-SOURCE-IMPORT-IMPORTED | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: imported |
| import | mock | Reject | L60 | TR-SOURCE-IMPORT-MOCK | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: mock |
| import | chatgpt_dom | Reject | L60 | TR-SOURCE-IMPORT-CHATGPT_DOM | REJECTED | §3 Effective EvidenceType × source_type matrix / table row: import, column: chatgpt_dom |

### 2.1 Reconciliation

- Source matrix: 56 cells.
- Index exact trace records: 56/56.
- Source disposition counts: {"Reject":48,"Allow only for execution.start_failed@1":1,"Simulated generation":1,"Does not prove real execution or authorize Mock Evidence by itself.":1,"undefined":5}
- Index disposition counts: {"REJECTED":55,"ADMITTED":1}
- Exactly one source/index positive disposition: launch × native_host, narrow to `execution.start_failed@1`.
- The source matrix table does not itself carry the event trigger in its cell; the trigger is constrained by AUTH-30.2 §1 and §4.4 and must be retained as a separate conjunctive condition, not dropped during cell-level mapping.

### 2.2 Source-pair cell atom semantics

Each matrix cell represents a distinct pair identity: `(EvidenceType, Evidence.source_type)`.

For a rejected cell:
- the current approved EvidenceCatalog contract does not admit that pair;
- REJECTED is a traced negative decision, not a permanent prohibition;
- REJECTED is not authorized N/A;
- no positive registration/fixture claim may be inferred from an enum value or a matching label.

For the single conditional allowance:
- the pair is not a general allowlist;
- the owning event must be exactly `execution.start_failed@1`;
- source_type must be `native_host`;
- Evidence must be Host-authored;
- process creation must have failed under the exact M2.7.3 §5.2.4 semantics;
- the event/association and registration must obey the existing same-UoW contract;
- uncertain process creation, Host crash in the creation window, PID absence alone, or unsupported permission-denial inference do not satisfy the condition.

The index currently records the one allowed cell as ADMITTED, but the source's conditional trigger must remain part of the obligation edge. The ADMITTED enum is not a reason to generalize the permission.

## 3. AUTH-30.3 association matrix: eight per-type row atoms

Source authority: `docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md`, §3. Exact row text and index mapping follow.

| EvidenceType | Source line | Exact source row | Exact trace_id | Index disposition | Index source_anchor |
| :--- | :--- | :--- | :--- | :--- | :--- |
| request | L42 | \| request \| No per-type permission established \| No per-type permission established \| No per-type permission established \| A task-revision semantic binding may be checked only when the owning use case is task-revision-scoped; no manifest tuple is created by AUTH-28.1. \| | TR-ASSOCIATION-REQUEST | BLOCKED | §3 Effective association matrix / table row: request |
| policy | L43 | \| policy \| No per-type permission established \| No per-type permission established \| No per-type permission established \| Exact policy evaluation identity/task-revision semantics may be verified, but physical association remains owned by the event/domain contract. \| | TR-ASSOCIATION-POLICY | BLOCKED | §3 Effective association matrix / table row: policy |
| authorization | L44 | \| authorization \| No per-type permission established \| No per-type permission established \| No per-type permission established \| Host workflow references are not a generic task/attempt/Result tuple; exact owning authorization contract required. \| | TR-ASSOCIATION-AUTHORIZATION | BLOCKED | §3 Effective association matrix / table row: authorization |
| launch | L45 | \| launch \| Required only for execution.start_failed@1 \| Required only for execution.start_failed@1 \| No per-type permission established \| Exact special event case only; host_session_id is required at event level, not added to Evidence manifest by inference. \| | TR-ASSOCIATION-LAUNCH | ADMITTED | §3 Effective association matrix / table row: launch |
| runtime | L46 | \| runtime \| No per-type permission established \| No per-type permission established \| No per-type permission established \| Exact event-to-Evidence tuple required; event envelope does not propagate. \| | TR-ASSOCIATION-RUNTIME | BLOCKED | §3 Effective association matrix / table row: runtime |
| result | L47 | \| result \| No general per-type permission established \| Event/domain scoped only where owning contract permits \| May reference one corresponding Result only where the exact owning Result contract permits \| Supplied references must resolve and obey same-task constraints; no general cardinality or propagation rule. \| | TR-ASSOCIATION-RESULT | BLOCKED | §3 Effective association matrix / table row: result |
| mock | L48 | \| mock \| No per-type permission established for Evidence \| No per-type permission established \| No per-type permission established \| Mock Result task-scoped/no-attempt semantics are not inherited by Mock Evidence. \| | TR-ASSOCIATION-MOCK | BLOCKED | §3 Effective association matrix / table row: mock |
| import | L49 | \| import \| No per-type permission established \| No per-type permission established \| No per-type permission established \| Imported provenance does not imply local task/attempt/Result linkage. \| | TR-ASSOCIATION-IMPORT | BLOCKED | §3 Effective association matrix / table row: import |

### 3.1 Association matrix reconciliation

- Per-type rows: 8.
- Exact matching index records: 8/8.
- Index disposition counts: {"BLOCKED":7,"ADMITTED":1}
- Launch remains the sole ADMITTED association row and is limited to `task_id + execution_attempt_id` for the exact `execution.start_failed@1` use case.
- `host_session_id` is required in the event envelope, not thereby in the Evidence manifest.
- Result Evidence retains only one corresponding Result reference candidate where the exact owning Result contract permits it, with existence and same-task checks. This is not a broad association allowlist or automatic propagation rule.
- Other per-type rows remain BLOCKED in the current index; semantic lookup is not equivalent to a physical manifest tuple.

## 4. Event-envelope to manifest table-row atoms

The source §4 contains separate event rows. They are intentionally not treated as the same atom as the eight per-type association matrix rows.

| Event anchor | Source obligation atom | Current index mapping |
|---|---|---|
| Owning event | Event-level association / Evidence-manifest disposition | No exact event-row-specific trace_id in current index; no inference from per-type row. |
| evidence.registered@1 | evidence_id required / task_id, execution_attempt_id and result_id only when applicable under the owning domain contract; registration does not authorize every tuple. | No exact event-row-specific trace_id in current index; no inference from per-type row. |
| evidence.digest_verified@1 | evidence_id required / No additional task/attempt/Result association is established. | No exact event-row-specific trace_id in current index; no inference from per-type row. |
| evidence.source_untrusted@1 | evidence_id required / No additional task/attempt/Result association is established. | No exact event-row-specific trace_id in current index; no inference from per-type row. |
| evidence.conflict_detected@1 | evidence_id required; conflicting_evidence_ids identifies conflicting Evidence records / Task/attempt/Result applicability remains a Domain ownership check. | No exact event-row-specific trace_id in current index; no inference from per-type row. |
| execution.start_failed@1 | task_id, execution_attempt_id, host_session_id required / evidence_id must identify Host-generated launch Evidence with source_type=native_host; this is the only explicit type/source/event association case. | No exact event-row-specific trace_id in current index; no inference from per-type row. |

This event-row inventory distinguishes:
- `evidence.registered@1`: event `evidence_id` requirement vs manifest references only when owning domain contract permits;
- `evidence.digest_verified@1` and `evidence.source_untrusted@1`: no additional task/attempt/Result association established;
- `evidence.conflict_detected@1`: conflicting Evidence IDs are event semantics; task/attempt/Result applicability remains Domain-owned;
- `execution.start_failed@1`: event envelope requires task, attempt and Host session; its evidence_id points to Host-generated launch Evidence; the manifest tuple remains task + attempt only.

No event row automatically creates a manifest field or an Evidence registration permission.

## 5. General paragraph, list-item and table-row child-anchor inventory

The following inventory records every non-heading body line in AUTH-30.2 and AUTH-30.3 other than the two per-type matrices expanded above. The exact line is retained; each row receives an inventory-local F7.14 ID. The ID is not a domain identifier or a claim that a compound sentence has been fully atomized.

| F7.14 ID | Source | Line | Line kind | Containing section | Exact source line (Markdown) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| F714-001 | AUTH-30.2 | L15 | PARAGRAPH | ## 1. Purpose and outcome | AUTH-30.2 closes the current Evidence source/producer matrix disposition using existing source-backed authority. |
| F714-002 | AUTH-30.2 | L17 | PARAGRAPH | ## 1. Purpose and outcome | **Outcome:** retain the current AUTH-24 matrix exactly. No additional EvidenceType × source_type pair is admitted. The only current special allowance remains: |
| F714-003 | AUTH-30.2 | L19 | LIST_ITEM | ## 1. Purpose and outcome | - EvidenceType=launch |
| F714-004 | AUTH-30.2 | L20 | LIST_ITEM | ## 1. Purpose and outcome | - Evidence source_type=native_host |
| F714-005 | AUTH-30.2 | L21 | LIST_ITEM | ## 1. Purpose and outcome | - owning event=execution.start_failed@1 |
| F714-006 | AUTH-30.2 | L22 | LIST_ITEM | ## 1. Purpose and outcome | - exact M2.7.3 §5.2.4 process-creation failure semantics and Host-authored Evidence registration |
| F714-007 | AUTH-30.2 | L24 | PARAGRAPH | ## 1. Purpose and outcome | This is a current-contract disposition, not a permanent ban on future source pairs. Any future pair requires an exact source-backed producer contract, explicit owner-approved matrix revision and positive/negative/boundary fixtures. |
| F714-008 | AUTH-30.2 | L26 | PARAGRAPH | ## 1. Purpose and outcome | The seven source_type enum values describe provenance categories; they are not a blanket allowlist for each EvidenceType. Evidence source_type must not be confused with Event envelope source, actor_type or Result.source_type. |
| F714-009 | AUTH-30.2 | L30 | TABLE_ROW | ## 2. Normative source-type semantics | \| Evidence source_type \| Source-backed meaning \| Authority limit \| |
| F714-010 | AUTH-30.2 | L32 | TABLE_ROW | ## 2. Normative source-type semantics | \| native_host \| Host-generated observation \| Host origin alone does not prove the observation or conclusion correct; exact owning contract still controls. \| |
| F714-011 | AUTH-30.2 | L33 | TABLE_ROW | ## 2. Normative source-type semantics | \| firefox_extension \| Extension observation/interaction report \| Not Host authorization, policy evaluation or execution truth. \| |
| F714-012 | AUTH-30.2 | L34 | TABLE_ROW | ## 2. Normative source-type semantics | \| user_interaction \| A local interaction declaration was received \| Does not prove identity, understanding, legal consent or authorization. \| |
| F714-013 | AUTH-30.2 | L35 | TABLE_ROW | ## 2. Normative source-type semantics | \| executor_observation \| Executor-originated observation reserved for a future controlled Executor \| Requires independent Host verification; WP07 has no production writer. All Executors remain disabled. \| |
| F714-014 | AUTH-30.2 | L36 | TABLE_ROW | ## 2. Normative source-type semantics | \| imported \| Receipt of external material/bytes \| Does not authenticate claimed original creator, path, metadata, signature or content truth. \| |
| F714-015 | AUTH-30.2 | L37 | TABLE_ROW | ## 2. Normative source-type semantics | \| mock \| Simulated generation \| Does not prove real execution or authorize Mock Evidence by itself. \| |
| F714-016 | AUTH-30.2 | L38 | TABLE_ROW | ## 2. Normative source-type semantics | \| chatgpt_dom \| Untrusted web/DOM input \| Cannot create Host-authoritative policy, authorization or execution facts. \| |
| F714-017 | AUTH-30.2 | L40 | PARAGRAPH | ## 2. Normative source-type semantics | These values are not interchangeable with: |
| F714-018 | AUTH-30.2 | L41 | LIST_ITEM | ## 2. Normative source-type semantics | - Event envelope source values such as native_host, firefox_extension, executor_adapter, mock_adapter, importer, migration and system; |
| F714-019 | AUTH-30.2 | L42 | LIST_ITEM | ## 2. Normative source-type semantics | - envelope actor_type values; |
| F714-020 | AUTH-30.2 | L43 | LIST_ITEM | ## 2. Normative source-type semantics | - Result.source_type values such as host_internal, mock, executor_observation, imported and unknown. |
| F714-021 | AUTH-30.2 | L45 | PARAGRAPH | ## 2. Normative source-type semantics | A matching spelling across two domains does not create an implicit mapping or permission. |
| F714-022 | AUTH-30.2 | L49 | PARAGRAPH | ## 3. Effective EvidenceType × source_type matrix | The following matrix is retained without expansion: |
| F714-023 | AUTH-30.2 | L51 | TABLE_ROW | ## 3. Effective EvidenceType × source_type matrix | \| EvidenceType \| native_host \| firefox_extension \| user_interaction \| executor_observation \| imported \| mock \| chatgpt_dom \| |
| F714-024 | AUTH-30.2 | L62 | PARAGRAPH | ## 3. Effective EvidenceType × source_type matrix | “Reject” means the current approved EvidenceCatalog contract does not admit the pair. It is not a permanent prohibition. “Allow only” is restricted to the exact event and trigger stated above; it is not a general launch/native_host allowlist. |
| F714-025 | AUTH-30.2 | L68 | PARAGRAPH | ### 4.1 request | Candidate authority is the Host task revision, Host-computed revision digest and Host-authored validation facts for the exact revision. This semantic authority does not admit any request source_type pair. Caller-supplied task/revision labels, DOM content and imported claims do not become Host facts. |
| F714-026 | AUTH-30.2 | L70 | PARAGRAPH | ### 4.1 request | **Disposition:** all seven pairs remain rejected. |
| F714-027 | AUTH-30.2 | L74 | PARAGRAPH | ### 4.2 policy | Candidate authority is the exact Host policy evaluation record and immutable policy/catalog snapshot used for that evaluation. Evidence verification does not rerun policy. A source label or external claim of allow/deny is not a Host evaluation. |
| F714-028 | AUTH-30.2 | L76 | PARAGRAPH | ### 4.2 policy | **Disposition:** all seven pairs remain rejected. |
| F714-029 | AUTH-30.2 | L80 | PARAGRAPH | ### 4.3 authorization | Candidate authority is Host-owned authorization workflow state, challenge/confirmation facts and non-secret credential lifecycle records. Extension display/click/read claims, caller statements and DOM content do not establish Host authorization facts. Prompted, acknowledged, confirmed, identity and legal consent remain distinct. |
| F714-030 | AUTH-30.2 | L82 | PARAGRAPH | ### 4.3 authorization | **Disposition:** all seven pairs remain rejected. |
| F714-031 | AUTH-30.2 | L86 | PARAGRAPH | ### 4.4 launch | The only admitted source/event use case is the existing Host-authored launch Evidence for execution.start_failed@1: |
| F714-032 | AUTH-30.2 | L87 | LIST_ITEM | ### 4.4 launch | - source_type=native_host; |
| F714-033 | AUTH-30.2 | L88 | LIST_ITEM | ### 4.4 launch | - Host receives an explicit OS process-creation API failure; |
| F714-034 | AUTH-30.2 | L89 | LIST_ITEM | ### 4.4 launch | - Host can establish that the target process was not created; |
| F714-035 | AUTH-30.2 | L90 | LIST_ITEM | ### 4.4 launch | - the event's required task_id, execution_attempt_id and host_session_id resolve under the owning contract; |
| F714-036 | AUTH-30.2 | L91 | LIST_ITEM | ### 4.4 launch | - Evidence registration and the corresponding event/projections obey the existing same-UoW contract. |
| F714-037 | AUTH-30.2 | L93 | PARAGRAPH | ### 4.4 launch | Uncertain process creation, Host crash in the creation window, PID absence alone or permission denial without authoritative proof do not satisfy this trigger. The exception does not admit any other launch event or source pair. |
| F714-038 | AUTH-30.2 | L95 | PARAGRAPH | ### 4.4 launch | **Disposition:** preserve exactly one narrow special case; all other launch pairs remain rejected. |
| F714-039 | AUTH-30.2 | L99 | PARAGRAPH | ### 4.5 runtime | Runtime event catalog membership is not Evidence source admission. Candidate runtime facts must be mapped one by one to an exact Host-observation contract. Executor-originated content remains a separate non-authoritative source component until an independently approved Host validation path exists. DOM, Extension, screenshot, transcript and imported claims do not establish runtime truth. |
| F714-040 | AUTH-30.2 | L101 | PARAGRAPH | ### 4.5 runtime | **Disposition:** all seven pairs remain rejected. |
| F714-041 | AUTH-30.2 | L105 | PARAGRAPH | ### 4.6 result | Result.source_type is a distinct Result-domain enum. Its allowed values and Result verification rules do not authorize EvidenceType=result source pairs. Result/Evidence verification and provenance remain independent. |
| F714-042 | AUTH-30.2 | L107 | PARAGRAPH | ### 4.6 result | **Disposition:** all seven Evidence pairs remain rejected. |
| F714-043 | AUTH-30.2 | L111 | PARAGRAPH | ### 4.7 mock | M2.7.3 Mock Result semantics do not create Mock Evidence source permission. Result.source_type=mock is not Evidence.source_type=mock. A Host Mock harness, scenario label, generator version or mock_only marker requires an exact producer contract before it can support a Mock Evidence source pair. |
| F714-044 | AUTH-30.2 | L113 | PARAGRAPH | ### 4.7 mock | **Disposition:** all seven pairs remain rejected. |
| F714-045 | AUTH-30.2 | L117 | PARAGRAPH | ### 4.8 import | EvidenceType=import and Evidence source_type=imported are separate concepts. The imported source category describes external provenance but does not authorize import × imported registration. Host receipt, if later specified, must not be confused with authentication of original origin. |
| F714-046 | AUTH-30.2 | L119 | PARAGRAPH | ### 4.8 import | **Disposition:** all seven pairs remain rejected. |
| F714-047 | AUTH-30.2 | L123 | PARAGRAPH | ## 5. Non-inference rules | The following rules apply to every EvidenceType: |
| F714-048 | AUTH-30.2 | L124 | LIST_ITEM | ## 5. Non-inference rules | 1. An enum member's existence does not admit a source pair. |
| F714-049 | AUTH-30.2 | L125 | LIST_ITEM | ## 5. Non-inference rules | 2. A source label supplied by a caller is not producer authentication. |
| F714-050 | AUTH-30.2 | L126 | LIST_ITEM | ## 5. Non-inference rules | 3. Event envelope source or actor_type does not automatically map to Evidence source_type. |
| F714-051 | AUTH-30.2 | L127 | LIST_ITEM | ## 5. Non-inference rules | 4. Result.source_type does not map to Evidence source_type. |
| F714-052 | AUTH-30.2 | L128 | LIST_ITEM | ## 5. Non-inference rules | 5. A source-untrusted event does not independently authorize an otherwise rejected Evidence registration pair. |
| F714-053 | AUTH-30.2 | L129 | LIST_ITEM | ## 5. Non-inference rules | 6. An event catalog row does not grant Evidence registration or manifest association permission. |
| F714-054 | AUTH-30.2 | L130 | LIST_ITEM | ## 5. Non-inference rules | 7. A Host-generated record still requires the exact owning contract and a check predicate before a verification claim is made. |
| F714-055 | AUTH-30.2 | L131 | LIST_ITEM | ## 5. Non-inference rules | 8. A valid digest does not authenticate source or content truth. |
| F714-056 | AUTH-30.2 | L132 | LIST_ITEM | ## 5. Non-inference rules | 9. No source pair may be inferred from a UI, DOM, screenshot, transcript, filename, path or imported metadata claim. |
| F714-057 | AUTH-30.2 | L133 | LIST_ITEM | ## 5. Non-inference rules | 10. Any future expansion requires an explicit source-backed contract, owner-approved matrix revision and fixtures. |
| F714-058 | AUTH-30.2 | L137 | PARAGRAPH | ## 6. Recommended owner decisions recorded automatically | The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, the recommended B value is recorded for every EvidenceType row. |
| F714-059 | AUTH-30.2 | L141 | LIST_ITEM | ### A30.2-01 — request source admission | - A: Admit native_host because task revisions are Host-managed. |
| F714-060 | AUTH-30.2 | L142 | LIST_ITEM | ### A30.2-01 — request source admission | - **B (recommended; recorded):** Keep all request source pairs rejected until a separate source-backed producer contract and matrix revision are approved. |
| F714-061 | AUTH-30.2 | L143 | LIST_ITEM | ### A30.2-01 — request source admission | - C: Admit imported and chatgpt_dom as alternate request provenance. |
| F714-062 | AUTH-30.2 | L145 | PARAGRAPH | ### A30.2-01 — request source admission | **Recorded selection: B.** |
| F714-063 | AUTH-30.2 | L149 | LIST_ITEM | ### A30.2-02 — policy source admission | - A: Admit native_host and executor_observation because policy evaluations concern execution decisions. |
| F714-064 | AUTH-30.2 | L150 | LIST_ITEM | ### A30.2-02 — policy source admission | - **B (recommended; recorded):** Keep all policy source pairs rejected until the exact Host policy-evaluation producer contract and matrix revision are approved. |
| F714-065 | AUTH-30.2 | L151 | LIST_ITEM | ### A30.2-02 — policy source admission | - C: Admit Extension and DOM policy decision claims. |
| F714-066 | AUTH-30.2 | L153 | PARAGRAPH | ### A30.2-02 — policy source admission | **Recorded selection: B.** |
| F714-067 | AUTH-30.2 | L157 | LIST_ITEM | ### A30.2-03 — authorization source admission | - A: Admit firefox_extension and user_interaction for confirmation events. |
| F714-068 | AUTH-30.2 | L158 | LIST_ITEM | ### A30.2-03 — authorization source admission | - **B (recommended; recorded):** Keep all authorization source pairs rejected until exact Host workflow records and an owner-approved matrix revision define the producer mapping. |
| F714-069 | AUTH-30.2 | L159 | LIST_ITEM | ### A30.2-03 — authorization source admission | - C: Admit any source carrying a confirmation label. |
| F714-070 | AUTH-30.2 | L161 | PARAGRAPH | ### A30.2-03 — authorization source admission | **Recorded selection: B.** |
| F714-071 | AUTH-30.2 | L165 | LIST_ITEM | ### A30.2-04 — launch source admission | - A: Generalize native_host to every launch Evidence use case. |
| F714-072 | AUTH-30.2 | L166 | LIST_ITEM | ### A30.2-04 — launch source admission | - **B (recommended; recorded):** Preserve only launch + native_host + execution.start_failed@1; reject all other launch pairs. |
| F714-073 | AUTH-30.2 | L167 | LIST_ITEM | ### A30.2-04 — launch source admission | - C: Remove the existing narrow special case. |
| F714-074 | AUTH-30.2 | L169 | PARAGRAPH | ### A30.2-04 — launch source admission | **Recorded selection: B.** |
| F714-075 | AUTH-30.2 | L173 | LIST_ITEM | ### A30.2-05 — runtime source admission | - A: Admit executor_observation for all runtime Evidence because the event catalog contains execution observations. |
| F714-076 | AUTH-30.2 | L174 | LIST_ITEM | ### A30.2-05 — runtime source admission | - **B (recommended; recorded):** Keep all runtime source pairs rejected until exact event-to-Evidence mappings and Host producer validation contracts are approved. |
| F714-077 | AUTH-30.2 | L175 | LIST_ITEM | ### A30.2-05 — runtime source admission | - C: Admit native_host for every execution.* event. |
| F714-078 | AUTH-30.2 | L177 | PARAGRAPH | ### A30.2-05 — runtime source admission | **Recorded selection: B.** |
| F714-079 | AUTH-30.2 | L181 | LIST_ITEM | ### A30.2-06 — result source admission | - A: Copy the Result.source_type allowlist to EvidenceType=result. |
| F714-080 | AUTH-30.2 | L182 | LIST_ITEM | ### A30.2-06 — result source admission | - **B (recommended; recorded):** Keep all result Evidence source pairs rejected; Result.source_type and Evidence.source_type remain separate. |
| F714-081 | AUTH-30.2 | L183 | LIST_ITEM | ### A30.2-06 — result source admission | - C: Admit result × imported because imported Results exist. |
| F714-082 | AUTH-30.2 | L185 | PARAGRAPH | ### A30.2-06 — result source admission | **Recorded selection: B.** |
| F714-083 | AUTH-30.2 | L189 | LIST_ITEM | ### A30.2-07 — mock source admission | - A: Admit mock × mock and mock × native_host by default. |
| F714-084 | AUTH-30.2 | L190 | LIST_ITEM | ### A30.2-07 — mock source admission | - **B (recommended; recorded):** Keep all Mock Evidence source pairs rejected until the Host Mock producer contract and explicit matrix revision are approved. |
| F714-085 | AUTH-30.2 | L191 | LIST_ITEM | ### A30.2-07 — mock source admission | - C: Copy Mock Result's source semantics to Mock Evidence. |
| F714-086 | AUTH-30.2 | L193 | PARAGRAPH | ### A30.2-07 — mock source admission | **Recorded selection: B.** |
| F714-087 | AUTH-30.2 | L197 | LIST_ITEM | ### A30.2-08 — import source admission | - A: Admit import × imported because the enum names match. |
| F714-088 | AUTH-30.2 | L198 | LIST_ITEM | ### A30.2-08 — import source admission | - **B (recommended; recorded):** Keep all Import Evidence source pairs rejected until a Host import receipt/producer contract and explicit matrix revision are approved. |
| F714-089 | AUTH-30.2 | L199 | LIST_ITEM | ### A30.2-08 — import source admission | - C: Admit import × native_host because Host receives external bytes. |
| F714-090 | AUTH-30.2 | L201 | PARAGRAPH | ### A30.2-08 — import source admission | **Recorded selection: B.** |
| F714-091 | AUTH-30.2 | L205 | PARAGRAPH | ## 7. Approval record and limits | A30.2-01 through A30.2-08 are recorded as B under the owner's standing instruction to use recommended values without manual confirmation. |
| F714-092 | AUTH-30.2 | L207 | TABLE_ROW | ## 7. Approval record and limits | \| Decision \| Owner selection \| Binding disposition \| |
| F714-093 | AUTH-30.2 | L209 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-01 \| B \| All request Evidence source pairs remain rejected pending an exact source-backed producer contract and matrix revision. \| |
| F714-094 | AUTH-30.2 | L210 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-02 \| B \| All policy Evidence source pairs remain rejected pending the exact Host policy-evaluation producer contract and matrix revision. \| |
| F714-095 | AUTH-30.2 | L211 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-03 \| B \| All authorization Evidence source pairs remain rejected pending exact Host workflow producer mapping and matrix revision. \| |
| F714-096 | AUTH-30.2 | L212 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-04 \| B \| Preserve only launch + native_host + execution.start_failed@1; all other launch source pairs remain rejected. \| |
| F714-097 | AUTH-30.2 | L213 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-05 \| B \| All runtime Evidence source pairs remain rejected pending exact event-to-Evidence mappings and Host producer validation contracts. \| |
| F714-098 | AUTH-30.2 | L214 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-06 \| B \| All result Evidence source pairs remain rejected; Result.source_type does not authorize Evidence source_type. \| |
| F714-099 | AUTH-30.2 | L215 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-07 \| B \| All Mock Evidence source pairs remain rejected pending an approved Host Mock producer contract and matrix revision. \| |
| F714-100 | AUTH-30.2 | L216 | TABLE_ROW | ## 7. Approval record and limits | \| A30.2-08 \| B \| All Import Evidence source pairs remain rejected pending an approved Host import receipt/producer contract and matrix revision. \| |
| F714-101 | AUTH-30.2 | L218 | PARAGRAPH | ## 7. Approval record and limits | These decisions: |
| F714-102 | AUTH-30.2 | L220 | PARAGRAPH | ## 7. Approval record and limits | These decisions: |
| F714-103 | AUTH-30.2 | L221 | LIST_ITEM | ## 7. Approval record and limits | - confirm the current matrix disposition; |
| F714-104 | AUTH-30.2 | L222 | LIST_ITEM | ## 7. Approval record and limits | - preserve the exact launch special case; |
| F714-105 | AUTH-30.2 | L223 | LIST_ITEM | ## 7. Approval record and limits | - do not create a permanent ban on future source pairs; |
| F714-106 | AUTH-30.2 | L224 | LIST_ITEM | ## 7. Approval record and limits | - do not admit any new source pair; |
| F714-107 | AUTH-30.2 | L225 | LIST_ITEM | ## 7. Approval record and limits | - do not define producer schemas, event mappings, profile checks, ReasonCodes or runtime behavior. |
| F714-108 | AUTH-30.2 | L227 | PARAGRAPH | ## 7. Approval record and limits | A future source-pair proposal must include: |
| F714-109 | AUTH-30.2 | L228 | LIST_ITEM | ## 7. Approval record and limits | 1. exact producer identity and owning contract/version; |
| F714-110 | AUTH-30.2 | L229 | LIST_ITEM | ## 7. Approval record and limits | 2. exact Host-observed fact and event/record mapping; |
| F714-111 | AUTH-30.2 | L230 | LIST_ITEM | ## 7. Approval record and limits | 3. why that source is appropriate for the EvidenceType; |
| F714-112 | AUTH-30.2 | L231 | LIST_ITEM | ## 7. Approval record and limits | 4. prohibited inferences and trust limitations; |
| F714-113 | AUTH-30.2 | L232 | LIST_ITEM | ## 7. Approval record and limits | 5. exact association tuple, if any, under AUTH-30.3; |
| F714-114 | AUTH-30.2 | L233 | LIST_ITEM | ## 7. Approval record and limits | 6. positive, negative and boundary fixtures; |
| F714-115 | AUTH-30.2 | L234 | LIST_ITEM | ## 7. Approval record and limits | 7. explicit owner-approved EvidenceCatalog matrix revision. |
| F714-116 | AUTH-30.2 | L238 | PARAGRAPH | ## 8. Remaining work and next dependency | AUTH-30.2 closes the current source admission disposition but does not close the future producer contracts for the eight EvidenceTypes. |
| F714-117 | AUTH-30.2 | L240 | PARAGRAPH | ## 8. Remaining work and next dependency | Next: **AUTH-30.3 — Evidence association tuple and event-to-manifest mapping closure**. |
| F714-118 | AUTH-30.2 | L242 | PARAGRAPH | ## 8. Remaining work and next dependency | The source matrix remains fail-closed while AUTH-30.3 determines exact association tuples. No association permission may be inferred from a source pair or from an event envelope. |
| F714-119 | AUTH-30.2 | L246 | PARAGRAPH | ## 9. Safety and non-authorization | Documentation-only. No code, tests, source enum, EvidenceType enum, event catalog, payload, ReasonCode, Schema JSON, Manifest, Registry, SQLite DDL, migration, Evidence storage, verifier, producer adapter, Executor or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation. |
| F714-120 | AUTH-30.2 | L250 | PARAGRAPH | ## 9. Safety and non-authorization | AUTH-30.2 records the current fail-closed source matrix. It does not authorize new source pairs or replace the owning producer contracts. |
| F714-121 | AUTH-30.3 | L15 | PARAGRAPH | ## 1. Purpose and outcome | AUTH-30.3 consolidates the current Evidence association tuple disposition. |
| F714-122 | AUTH-30.3 | L17 | PARAGRAPH | ## 1. Purpose and outcome | **Outcome:** retain AUTH-25's fail-closed association rules. No new per-type task/attempt/Result tuple or event-to-manifest propagation rule is admitted by this packet. |
| F714-123 | AUTH-30.3 | L19 | PARAGRAPH | ## 1. Purpose and outcome | The only exact association case already supported by current authority remains the launch Evidence reference used by execution.start_failed@1. The event envelope requires task_id, execution_attempt_id and host_session_id; its evidence_id must identify Host-generated launch Evidence with source_type=native_host. AUTH-24 also records task_id and execution_attempt_id as required for this exact launch Evidence use case. host_session_id is an event-level association and is not thereby added to the Evidence manifest. |
| F714-124 | AUTH-30.3 | L21 | PARAGRAPH | ## 1. Purpose and outcome | Result Evidence retains only the narrowly approved semantic candidate to reference one corresponding Result where the owning Result contract permits it. This is not a general Result association allowlist and does not authorize multiple Results, cross-task links or automatic propagation. |
| F714-125 | AUTH-30.3 | L25 | LIST_ITEM | ## 2. Normative association rules | 1. M2.7.3 §8.2 and WP07 §2.3 describe task_id, execution_attempt_id and result_id as applicable Evidence-manifest references, not universally required fields. |
| F714-126 | AUTH-30.3 | L26 | LIST_ITEM | ## 2. Normative association rules | 2. AUTH-24/AUTH-25 require the owning event/domain contract to define required, optional and forbidden association semantics. |
| F714-127 | AUTH-30.3 | L27 | LIST_ITEM | ## 2. Normative association rules | 3. Any supplied execution_attempt_id must resolve to an existing attempt and belong to the same task_id. |
| F714-128 | AUTH-30.3 | L28 | LIST_ITEM | ## 2. Normative association rules | 4. Task identity must never be inferred from an attempt-only reference. |
| F714-129 | AUTH-30.3 | L29 | LIST_ITEM | ## 2. Normative association rules | 5. Any supplied result_id must resolve to the corresponding Result and must not cross task boundaries. |
| F714-130 | AUTH-30.3 | L30 | LIST_ITEM | ## 2. Normative association rules | 6. A Result reference may point to existing Result payload data; Evidence must not duplicate the Result body. |
| F714-131 | AUTH-30.3 | L31 | LIST_ITEM | ## 2. Normative association rules | 7. Event-envelope associations and Evidence-manifest associations are independent. Neither representation automatically populates or authorizes the other. |
| F714-132 | AUTH-30.3 | L32 | LIST_ITEM | ## 2. Normative association rules | 8. evidence.registered@1 requires evidence_id; task/attempt/Result references appear only when applicable under the owning domain contract. |
| F714-133 | AUTH-30.3 | L33 | LIST_ITEM | ## 2. Normative association rules | 9. evidence.digest_verified@1 and evidence.source_untrusted@1 add no task/attempt/Result association. |
| F714-134 | AUTH-30.3 | L34 | LIST_ITEM | ## 2. Normative association rules | 10. evidence.conflict_detected@1 requires evidence_id and identifies conflicting Evidence IDs; any task/attempt/Result applicability remains a Domain ownership check. |
| F714-135 | AUTH-30.3 | L35 | LIST_ITEM | ## 2. Normative association rules | 11. An unapproved tuple is rejected. No wildcard, taskless/global/session scope, cross-task sharing, multi-attempt or multi-Result permission is inferred. |
| F714-136 | AUTH-30.3 | L36 | LIST_ITEM | ## 2. Normative association rules | 12. Atomic persistence/single-UoW requirements do not broaden association scope. |
| F714-137 | AUTH-30.3 | L40 | TABLE_ROW | ## 3. Effective association matrix | \| EvidenceType \| task_id \| execution_attempt_id \| result_id \| Effective disposition \| |
| F714-138 | AUTH-30.3 | L51 | PARAGRAPH | ## 3. Effective association matrix | “Not established” means the current contract does not admit the tuple. It is not a wildcard and must not be implemented permissively. |
| F714-139 | AUTH-30.3 | L55 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| Owning event \| Event-level association \| Evidence-manifest disposition \| |
| F714-140 | AUTH-30.3 | L57 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| evidence.registered@1 \| evidence_id required \| task_id, execution_attempt_id and result_id only when applicable under the owning domain contract; registration does not authorize every tuple. \| |
| F714-141 | AUTH-30.3 | L58 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| evidence.digest_verified@1 \| evidence_id required \| No additional task/attempt/Result association is established. \| |
| F714-142 | AUTH-30.3 | L59 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| evidence.source_untrusted@1 \| evidence_id required \| No additional task/attempt/Result association is established. \| |
| F714-143 | AUTH-30.3 | L60 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| evidence.conflict_detected@1 \| evidence_id required; conflicting_evidence_ids identifies conflicting Evidence records \| Task/attempt/Result applicability remains a Domain ownership check. \| |
| F714-144 | AUTH-30.3 | L61 | TABLE_ROW | ## 4. Exact event-envelope versus manifest boundaries | \| execution.start_failed@1 \| task_id, execution_attempt_id, host_session_id required \| evidence_id must identify Host-generated launch Evidence with source_type=native_host; this is the only explicit type/source/event association case. \| |
| F714-145 | AUTH-30.3 | L63 | PARAGRAPH | ## 4. Exact event-envelope versus manifest boundaries | The event's host_session_id must not be copied into Evidence manifest because an event envelope carries it. Likewise, an Evidence manifest reference must not be copied into an event payload unless that event's exact schema requires it. |
| F714-146 | AUTH-30.3 | L69 | PARAGRAPH | ### 5.1 request | AUTH-28.1 approved semantic verification of the relationship to an immutable Host task revision when the Evidence use case is task-revision-scoped. It did not authorize a new manifest field or physical tuple. The exact task/revision lookup and owning Evidence association contract remain required. |
| F714-147 | AUTH-30.3 | L73 | PARAGRAPH | ### 5.2 policy | AUTH-28.2 approved resolution to one exact Host policy evaluation for task-evaluation-scoped Evidence. The physical association representation remains governed by the owning contract. Policy identity/version/digest alone does not authorize a new evaluation_id manifest field or tuple. |
| F714-148 | AUTH-30.3 | L77 | PARAGRAPH | ### 5.3 authorization | AUTH-28.3 permits verification only against exact Host-authored workflow facts and owning contract versions. It does not make authorization_request_id, challenge_id, token_id, task_id or any other workflow identifier a universal Evidence association field. Exact per-use-case owner mapping remains required. |
| F714-149 | AUTH-30.3 | L81 | PARAGRAPH | ### 5.4 launch | Preserve only the exact execution.start_failed@1 special case: |
| F714-150 | AUTH-30.3 | L82 | LIST_ITEM | ### 5.4 launch | - event envelope: task_id, execution_attempt_id and host_session_id required; |
| F714-151 | AUTH-30.3 | L83 | LIST_ITEM | ### 5.4 launch | - Evidence: Host-generated launch Evidence with source_type=native_host; |
| F714-152 | AUTH-30.3 | L84 | LIST_ITEM | ### 5.4 launch | - Evidence association: task_id and execution_attempt_id required for this exact case under AUTH-24; |
| F714-153 | AUTH-30.3 | L85 | LIST_ITEM | ### 5.4 launch | - supplied attempt must exist and belong to the same task; |
| F714-154 | AUTH-30.3 | L86 | LIST_ITEM | ### 5.4 launch | - no result_id permission is inferred; |
| F714-155 | AUTH-30.3 | L87 | LIST_ITEM | ### 5.4 launch | - no general launch association allowlist is created. |
| F714-156 | AUTH-30.3 | L91 | PARAGRAPH | ### 5.5 runtime | AUTH-28.5 requires per-event/per-type tuples explicitly authorized by the owning Evidence/domain contract. Runtime event catalog associations do not become Evidence manifest associations. Every event-to-Evidence mapping requires its own approval. |
| F714-157 | AUTH-30.3 | L95 | PARAGRAPH | ### 5.6 result | AUTH-28.6 approved one explicit Result reference candidate in a reference-only initial scope, but only under an exact owning tuple with existence and same-task checks. It did not authorize: |
| F714-158 | AUTH-30.3 | L96 | LIST_ITEM | ### 5.6 result | - arbitrary result_id association for every Result Evidence; |
| F714-159 | AUTH-30.3 | L97 | LIST_ITEM | ### 5.6 result | - multiple Results per Evidence; |
| F714-160 | AUTH-30.3 | L98 | LIST_ITEM | ### 5.6 result | - one Evidence shared across Results; |
| F714-161 | AUTH-30.3 | L99 | LIST_ITEM | ### 5.6 result | - copying Result body into Evidence; |
| F714-162 | AUTH-30.3 | L100 | LIST_ITEM | ### 5.6 result | - Result verification status inheritance; |
| F714-163 | AUTH-30.3 | L101 | LIST_ITEM | ### 5.6 result | - propagation from Result events to Evidence manifest. |
| F714-164 | AUTH-30.3 | L105 | PARAGRAPH | ### 5.7 mock | Mock Result task-scoped/no-attempt behavior is a Result-domain rule. It does not define Mock Evidence task_id, execution_attempt_id or result_id permissions. No tuple is admitted by inference. |
| F714-165 | AUTH-30.3 | L109 | PARAGRAPH | ### 5.8 import | Imported file metadata, embedded task IDs, external run IDs, filenames, paths and digests do not authorize local task/attempt/Result linkage. No tuple is admitted by inference. |
| F714-166 | AUTH-30.3 | L113 | PARAGRAPH | ## 6. Recommended owner decisions recorded automatically | The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, recommended B is recorded for each EvidenceType. |
| F714-167 | AUTH-30.3 | L117 | LIST_ITEM | ### A30.3-01 — request associations | - A: Require task_id + request_revision as a universal Evidence manifest tuple. |
| F714-168 | AUTH-30.3 | L118 | LIST_ITEM | ### A30.3-01 — request associations | - **B (recommended; recorded):** Preserve task-revision semantics only for task-revision-scoped use cases; no new physical tuple or field until the owning contract explicitly permits it. |
| F714-169 | AUTH-30.3 | L119 | LIST_ITEM | ### A30.3-01 — request associations | - C: Infer task/revision from digest or external labels. |
| F714-170 | AUTH-30.3 | L121 | PARAGRAPH | ### A30.3-01 — request associations | **Recorded selection: B.** |
| F714-171 | AUTH-30.3 | L125 | LIST_ITEM | ### A30.3-02 — policy associations | - A: Add evaluation_id and task_id as required Evidence manifest fields. |
| F714-172 | AUTH-30.3 | L126 | LIST_ITEM | ### A30.3-02 — policy associations | - **B (recommended; recorded):** Resolve the exact evaluation semantically for evaluation-scoped use cases; physical association remains owned by the event/domain contract. |
| F714-173 | AUTH-30.3 | L127 | LIST_ITEM | ### A30.3-02 — policy associations | - C: Infer evaluation from policy version/digest. |
| F714-174 | AUTH-30.3 | L129 | PARAGRAPH | ### A30.3-02 — policy associations | **Recorded selection: B.** |
| F714-175 | AUTH-30.3 | L133 | LIST_ITEM | ### A30.3-03 — authorization associations | - A: Copy all authorization workflow identifiers into Evidence manifest. |
| F714-176 | AUTH-30.3 | L134 | LIST_ITEM | ### A30.3-03 — authorization associations | - **B (recommended; recorded):** Keep workflow object references distinct; only exact owner-approved tuples may be used, with no generic identifier-to-manifest mapping. |
| F714-177 | AUTH-30.3 | L135 | LIST_ITEM | ### A30.3-03 — authorization associations | - C: Permit any matching token/challenge/task identifier as an association. |
| F714-178 | AUTH-30.3 | L137 | PARAGRAPH | ### A30.3-03 — authorization associations | **Recorded selection: B.** |
| F714-179 | AUTH-30.3 | L141 | LIST_ITEM | ### A30.3-04 — launch associations | - A: Generalize task/attempt/Host-session associations to every launch Evidence item. |
| F714-180 | AUTH-30.3 | L142 | LIST_ITEM | ### A30.3-04 — launch associations | - **B (recommended; recorded):** Preserve task_id + execution_attempt_id for the exact execution.start_failed@1 launch Evidence case; host_session_id remains event-level; no general launch tuple. |
| F714-181 | AUTH-30.3 | L143 | LIST_ITEM | ### A30.3-04 — launch associations | - C: Remove the exact existing special case. |
| F714-182 | AUTH-30.3 | L145 | PARAGRAPH | ### A30.3-04 — launch associations | **Recorded selection: B.** |
| F714-183 | AUTH-30.3 | L149 | LIST_ITEM | ### A30.3-05 — runtime associations | - A: Copy task_id and execution_attempt_id from every runtime event envelope into Evidence manifest. |
| F714-184 | AUTH-30.3 | L150 | LIST_ITEM | ### A30.3-05 — runtime associations | - **B (recommended; recorded):** Require an exact per-event/per-type owning mapping; no event-envelope propagation; unapproved tuples reject. |
| F714-185 | AUTH-30.3 | L151 | LIST_ITEM | ### A30.3-05 — runtime associations | - C: Allow task-only runtime Evidence as a universal tuple. |
| F714-186 | AUTH-30.3 | L153 | PARAGRAPH | ### A30.3-05 — runtime associations | **Recorded selection: B.** |
| F714-187 | AUTH-30.3 | L157 | LIST_ITEM | ### A30.3-06 — result associations | - A: Allow any Result Evidence to link to one or more Results. |
| F714-188 | AUTH-30.3 | L158 | LIST_ITEM | ### A30.3-06 — result associations | - **B (recommended; recorded):** Preserve one corresponding Result reference only where the exact owning Result contract permits it; require existence and same-task checks; no multi-Result or propagation inference. |
| F714-189 | AUTH-30.3 | L159 | LIST_ITEM | ### A30.3-06 — result associations | - C: Prohibit all result_id references, including the existing corresponding-Result reference candidate. |
| F714-190 | AUTH-30.3 | L161 | PARAGRAPH | ### A30.3-06 — result associations | **Recorded selection: B.** |
| F714-191 | AUTH-30.3 | L165 | LIST_ITEM | ### A30.3-07 — mock associations | - A: Copy Mock Result task-scoped/no-attempt semantics to Mock Evidence. |
| F714-192 | AUTH-30.3 | L166 | LIST_ITEM | ### A30.3-07 — mock associations | - **B (recommended; recorded):** Keep Mock Evidence associations independently governed; no task/attempt/Result tuple is inferred from Mock Result. |
| F714-193 | AUTH-30.3 | L167 | LIST_ITEM | ### A30.3-07 — mock associations | - C: Create a new universal task-only Mock Evidence tuple. |
| F714-194 | AUTH-30.3 | L169 | PARAGRAPH | ### A30.3-07 — mock associations | **Recorded selection: B.** |
| F714-195 | AUTH-30.3 | L173 | LIST_ITEM | ### A30.3-08 — import associations | - A: Allow local task/Result links when IDs or digests match. |
| F714-196 | AUTH-30.3 | L174 | LIST_ITEM | ### A30.3-08 — import associations | - **B (recommended; recorded):** Keep all Import Evidence local association tuples unapproved until an owning contract explicitly authorizes an exact tuple; imported provenance never creates local linkage. |
| F714-197 | AUTH-30.3 | L175 | LIST_ITEM | ### A30.3-08 — import associations | - C: Allow task_id only and universally forbid attempt/result references. |
| F714-198 | AUTH-30.3 | L177 | PARAGRAPH | ### A30.3-08 — import associations | **Recorded selection: B.** |
| F714-199 | AUTH-30.3 | L181 | TABLE_ROW | ## 7. Owner decision register | \| Decision \| Owner selection \| Binding disposition \| |
| F714-200 | AUTH-30.3 | L183 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-01 \| B \| Request task-revision semantics remain conditional; no new manifest tuple/field. \| |
| F714-201 | AUTH-30.3 | L184 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-02 \| B \| Policy evaluation identity is resolved semantically; physical tuple remains owning-contract-defined. \| |
| F714-202 | AUTH-30.3 | L185 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-03 \| B \| Authorization workflow identifiers do not become universal Evidence associations. \| |
| F714-203 | AUTH-30.3 | L186 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-04 \| B \| Preserve only the exact launch special case; host_session_id remains event-level. \| |
| F714-204 | AUTH-30.3 | L187 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-05 \| B \| Runtime event-to-manifest mapping is explicit per event; no propagation. \| |
| F714-205 | AUTH-30.3 | L188 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-06 \| B \| One corresponding Result reference candidate only under exact owning tuple; same-task checks; no broader cardinality. \| |
| F714-206 | AUTH-30.3 | L189 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-07 \| B \| Mock Evidence does not inherit Mock Result association semantics. \| |
| F714-207 | AUTH-30.3 | L190 | TABLE_ROW | ## 7. Owner decision register | \| A30.3-08 \| B \| Import Evidence receives no implicit local association. \| |
| F714-208 | AUTH-30.3 | L194 | PARAGRAPH | ## 8. Required fixtures after contract closure | Every subsequently admitted tuple requires positive, negative and boundary fixtures. Candidate coverage: |
| F714-209 | AUTH-30.3 | L195 | LIST_ITEM | ## 8. Required fixtures after contract closure | 1. Exact launch special case with valid task/attempt/Host session and Host launch Evidence. |
| F714-210 | AUTH-30.3 | L196 | LIST_ITEM | ## 8. Required fixtures after contract closure | 2. Launch wrong source, wrong type, missing task, missing attempt, nonexistent attempt and cross-task attempt. |
| F714-211 | AUTH-30.3 | L197 | LIST_ITEM | ## 8. Required fixtures after contract closure | 3. Request task-revision semantic reference resolving to the exact immutable revision; missing or cross-task revision. |
| F714-212 | AUTH-30.3 | L198 | LIST_ITEM | ## 8. Required fixtures after contract closure | 4. Policy evaluation reference resolving to one exact immutable evaluation; missing, ambiguous or cross-task evaluation. |
| F714-213 | AUTH-30.3 | L199 | LIST_ITEM | ## 8. Required fixtures after contract closure | 5. Authorization workflow identifier that resolves under its owner contract versus an identifier presented without an approved Evidence mapping. |
| F714-214 | AUTH-30.3 | L200 | LIST_ITEM | ## 8. Required fixtures after contract closure | 6. Runtime event envelope containing task/attempt while Evidence manifest tuple is unapproved. |
| F714-215 | AUTH-30.3 | L201 | LIST_ITEM | ## 8. Required fixtures after contract closure | 7. Result Evidence referencing one corresponding Result under an approved tuple; nonexistent Result, cross-task Result, unrelated Result, multiple Results and shared Evidence attempts. |
| F714-216 | AUTH-30.3 | L202 | LIST_ITEM | ## 8. Required fixtures after contract closure | 8. Mock Result task_id/no-attempt record with attempted association propagation into Mock Evidence. |
| F714-217 | AUTH-30.3 | L203 | LIST_ITEM | ## 8. Required fixtures after contract closure | 9. Imported file containing a matching local task_id/result_id/attempt_id; ensure no local linkage is inferred. |
| F714-218 | AUTH-30.3 | L204 | LIST_ITEM | ## 8. Required fixtures after contract closure | 10. Attempt-only association with no task identity. |
| F714-219 | AUTH-30.3 | L205 | LIST_ITEM | ## 8. Required fixtures after contract closure | 11. Event-envelope association present while manifest association absent, and the inverse. |
| F714-220 | AUTH-30.3 | L206 | LIST_ITEM | ## 8. Required fixtures after contract closure | 12. evidence.registered@1 with event-level evidence_id and unsupported task/attempt/Result tuple. |
| F714-221 | AUTH-30.3 | L207 | LIST_ITEM | ## 8. Required fixtures after contract closure | 13. evidence.digest_verified@1 and evidence.source_untrusted@1 carrying invented task/attempt/Result references. |
| F714-222 | AUTH-30.3 | L208 | LIST_ITEM | ## 8. Required fixtures after contract closure | 14. evidence.conflict_detected@1 with conflicting Evidence IDs but no authorized domain association. |
| F714-223 | AUTH-30.3 | L209 | LIST_ITEM | ## 8. Required fixtures after contract closure | 15. Taskless/global/session association attempts and cross-task/multi-attempt/multi-Result sharing attempts. |
| F714-224 | AUTH-30.3 | L210 | LIST_ITEM | ## 8. Required fixtures after contract closure | 16. Atomic persistence failure; ensure no partial Evidence/event/projection state and no association permission is inferred from UoW behavior. |
| F714-225 | AUTH-30.3 | L212 | PARAGRAPH | ## 8. Required fixtures after contract closure | Fixture IDs and expected event mappings are not assigned here. |
| F714-226 | AUTH-30.3 | L216 | PARAGRAPH | ## 9. Remaining gates and next dependency | AUTH-30.3 closes the current conservative disposition but does not create missing owning contracts or authorize new tuples. |
| F714-227 | AUTH-30.3 | L218 | PARAGRAPH | ## 9. Remaining gates and next dependency | Still required: |
| F714-228 | AUTH-30.3 | L219 | LIST_ITEM | ## 9. Remaining gates and next dependency | - exact per-type producer and owning event/domain contracts; |
| F714-229 | AUTH-30.3 | L220 | LIST_ITEM | ## 9. Remaining gates and next dependency | - exact request revision and policy evaluation lookup paths; |
| F714-230 | AUTH-30.3 | L221 | LIST_ITEM | ## 9. Remaining gates and next dependency | - authorization workflow object-to-Evidence mapping; |
| F714-231 | AUTH-30.3 | L222 | LIST_ITEM | ## 9. Remaining gates and next dependency | - exact runtime event-to-Evidence mappings; |
| F714-232 | AUTH-30.3 | L223 | LIST_ITEM | ## 9. Remaining gates and next dependency | - Result reference cardinality and lifecycle behavior; |
| F714-233 | AUTH-30.3 | L224 | LIST_ITEM | ## 9. Remaining gates and next dependency | - Host Mock simulation ownership and import receipt semantics; |
| F714-234 | AUTH-30.3 | L225 | LIST_ITEM | ## 9. Remaining gates and next dependency | - positive/negative/boundary fixtures for each future admitted tuple. |
| F714-235 | AUTH-30.3 | L227 | PARAGRAPH | ## 9. Remaining gates and next dependency | Next: **AUTH-30.4 — Per-type authoritative record and metadata contract closure**. |
| F714-236 | AUTH-30.3 | L231 | PARAGRAPH | ## 10. Safety and non-authorization | Documentation-only. No code, tests, manifest fields, event payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migration, Evidence storage, verifier, repository behavior or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation. |
| F714-237 | AUTH-30.3 | L235 | PARAGRAPH | ## 10. Safety and non-authorization | AUTH-30.3 records the current association disposition. It does not create new manifest tuples or authorize implicit event-to-manifest propagation. |

## 6. Explicit decision and fixture obligations extracted from the source anchors

### 6.1 AUTH-30.2

- Eight owner decisions A30.2-01 through A30.2-08 each record recommended B. Each decision is scoped to one EvidenceType and preserves its fail-closed source admission status.
- Ten global non-inference rules in §5 are separate prohibitions. They cover enum existence, caller labels, Event source/actor_type, Result.source_type, source-untrusted events, event catalog membership, Host-generated records without predicates, digest/source truth, UI/DOM/import metadata and future expansion controls.
- Seven future expansion prerequisites in §7 are separate required inputs: producer identity/version, Host-observed fact/event mapping, EvidenceType fit, prohibited inferences, association tuple, positive/negative/boundary fixtures, owner-approved EvidenceCatalog revision.
- Future source-pair change is conditional on an explicit source-backed contract and owner-approved matrix revision; current REJECTED cells do not become permanent bans.

### 6.2 AUTH-30.3

- Eight owner decisions A30.3-01 through A30.3-08 each preserve a distinct per-type association boundary.
- Sixteen fixture candidate list items in §8 are design obligations only; fixture IDs are not assigned and no tests are executed by this packet.
- Seven remaining dependency list items in §9 remain open: producer/owning contracts; request revision and policy evaluation lookup; authorization workflow mapping; runtime event mapping; Result cardinality/lifecycle; Mock/import semantics; future tuple fixtures.
- Association rules §2 independently require same-task attempt resolution, no attempt-only task inference, same-task Result resolution, no Result body duplication, separation of event and manifest associations, and rejection of unapproved/wildcard/global/session/cross-task/multi-attempt/multi-Result tuples.

## 7. Current index edge coverage and residuals

The exact matrix reconciliation above yields 64 exact trace IDs (56 source-pair cells + 8 association rows). This is a scoped count, not an overall index completeness percentage.

The remaining source-line atoms in §5 are not assigned a trace record merely because a broader section has one. The current index uses broad anchors such as matrix rows and per-type association rows; it does not yet provide separate child-level records for every:
- source-type definition and trust limitation;
- non-inference rule;
- per-type producer authority paragraph;
- launch special-case conjunct;
- association invariant;
- event-envelope row;
- per-type semantic/physical association distinction;
- owner decision option and binding selection;
- fixture candidate;
- future dependency and non-authorization statement.

Those atoms are **UNRESOLVED at child-edge level** unless an exact, scope-matching record exists. This is not a finding that the source claim is false; it is a traceability gap. No N/A or PASS is inferred.

## 8. Claim-level denominator and classification

| Dimension | Current state |
|---|---|
| AUTH-30.2 × source_type matrix cells | Finite 56; exact index mapping 56/56 |
| AUTH-30.3 per-type association matrix rows | Finite 8; exact index mapping 8/8 |
| AUTH-30.3 event-envelope rows | Enumerated in source; event-row-specific index mapping not established |
| Source-line child anchors | Enumerated in this batch; compound claim split not exhaustive |
| Owner-decision atoms | 16 decisions recorded; separate decision/option/selection edges not all indexed |
| Non-inference atoms | AUTH-30.2 §5 contains 10; AUTH-30.3 §2 and §5 include additional independent prohibitions |
| Fixture candidate atoms | AUTH-30.3 §8 contains 16 numbered candidates; not executable tests |
| Future dependency atoms | Enumerated; evidence/owner artifacts remain incomplete |
| Complete AUTH-30.2/30.3 claim-level denominator | **UNKNOWN** |
| Complete PR01-F claim-level denominator | **UNKNOWN** |

No coverage percentage is calculated. The 64 exact matrix edges do not imply all paragraph-level, event-level, decision-level or fixture-level obligations have trace records.

## 9. Recommended next step

Proceed with **PR01-F.7.15 — AUTH-30.2/30.3 Claim Atomization and Edge Gap Ledger**:

1. Split compound paragraphs into individually testable claims (especially launch special-case conjuncts and AUTH-30.3 §2 rules).
2. Split the eight owner decisions into option, selected value and binding consequence atoms, preserving B as the recorded choice.
3. Split the 16 fixture candidates into positive, negative and boundary subcases only where the source text supports those distinctions; do not invent fixture IDs.
4. Create a required-edge ledger linking each child claim to the source matrix/association atom, the applicable FDR and TV/F6 vector only where an exact authority mapping exists.
5. Retain UNRESOLVED for claims with no exact index record; do not backfill the index in this documentation-only stage.
6. Continue with AUTH-30.4 through AUTH-31.5 after this batch's independent review.

## 10. Non-authorization

This packet does not:
- modify AUTH-30.2, AUTH-30.3, F2 or the v1 traceability index;
- change any source-pair or association disposition;
- add a producer, EvidenceType, manifest field, tuple, event mapping or event-to-manifest propagation rule;
- allocate Profile/Check identifiers or versions;
- assign fixture IDs or claim that fixtures were executed;
- establish owner evidence, historical bytes, privacy/retention approval or read-side/RO-UoW proof;
- modify checker code, tests, CI, schema, registry, database or runtime behavior;
- activate an Executor or production side effect;
- merge PR #102 or change its Draft state.

**PR01-E Evidence verification exit remains NOT PASSED.** PR #102 remains Open / Draft / Unmerged.

---

**F7.14 Batch 1 result:** exact pinned source blobs for AUTH-30.2 and AUTH-30.3 plus index were read; 56/56 source-pair cells and 8/8 association rows have exact trace IDs; event-envelope, semantic, decision, fixture and claim-level residuals remain explicitly open.
