# WP01 PR01 C-02 — M2.9.3 双 UoW 读取接口闭合候选 v1

- 状态：设计审计与候选契约；**未获采纳、未授权实现**
- 分支：`design/clea-v1-b01-ddl`
- 审计对象：M2.9.3、M2.9.4、M2.10.10 WP05、M2.10.11 WP06
- 关联：`WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v2.md`、`WP01-PR01-C02-TASKREVISION-CONSUMER-PREDICATE-AND-READSET-AUDIT-v1.md`
- 安全基线：fresh-only；不导入历史数据；`execution_enabled=false`；所有 Executor disabled。

## 1. 结论摘要

本次核对确认，WP05/WP06 所需的部分读取能力已经存在于 M2.9.3 写 UoW，不应重复设计：

- `UnitOfWork.tasks.get(task_id)` 可在写事务内读取 `TaskRecord`。
- `UnitOfWork.projections.get_task(task_id)` 可在写事务内读取 Task Projection。
- `TaskReadRepository.get(task_id)` 与 `ProjectionReadRepository.get_task(task_id)` 已在 RO-UoW 中提供对应读取。
- 因此，WP05 Phase B 与 WP06 admission 的 TaskRecord / Task Projection 复核不需要新增平行 Repository。

但以下缺口真实存在：

1. M2.9.3 没有 TaskRevision 精确读取 Port；RO-UoW 和 Write UoW 均没有 `(task_id, request_revision)` exact-read 能力。
2. WP05 Phase A 需要将 `TaskRecord.current_revision`、Task Projection 与精确 TaskRevision 绑定在同一只读 snapshot；现有接口无法完成。
3. WP05 Phase B 和 WP06 admission 必须在正在提交的同一个 Write UoW 内重新读取并验证 TaskRevision；现有接口无法完成。
4. WP05 要求写入必要的 evaluation snapshot projection，但 M2.9.3 的 ProjectionRepository 没有 PolicyEvaluation projection；M2.9.4/WP05 同时明确不新增 `policy_evaluations` 物理表。
5. WP06 要求读取权威 Host PolicyEvaluation，但当前 M2.9.3 没有 PolicyEvaluation reader；WP05 的权威持久事实是 policy events，而不是新增表。必须由 WP03/EventStore 明确按 task/revision/evaluation 的读取契约，不能臆造一个物理表或含糊的通用 Repository。

建议的最小方向是：增加一个**只读的 TaskRevisionReadRepository Port**，同一只读接口同时暴露在 RO-UoW 和 Write UoW；其在 Write UoW 上的只读性不影响同一 UoW 内其他 Repository 的写操作。PolicyEvaluation 的读取路径另由 WP03 EventStore/事件查询契约定义，本候选不擅自新增 PolicyEvaluation 表或 projection。

## 2. 逐项基线核对

### 2.1 M2.9.3 已有能力

M2.9.3 §7.1 已定义：

- 写接口 `TaskRepository.get(task_id) -> TaskRecord | None`；
- 写接口 `ProjectionRepository.get_task(task_id) -> TaskStateProjection | None`；
- 只读接口 `TaskReadRepository.get(task_id) -> TaskRecord | None`；
- 只读接口 `ProjectionReadRepository.get_task(task_id) -> TaskStateProjection | None`；
- `ReadOnlyUnitOfWork` 暴露 tasks/results/projections/legacy_results；
- `UnitOfWork` 暴露 tasks/projections 及其他写 Repository。

M2.9.3 §7.2 要求每个 UoW 只拥有一个 SQLite connection；所有 Repository 共用该连接；读事务使用只读连接和 query_only；写事务使用同一连接上的 `BEGIN IMMEDIATE`。因此，在 UoW 上增加一个只读 Repository surface 与既有事务所有权规则一致。

### 2.2 TaskRevision 精确读取能力缺失

M2.9.3 的 `TaskRevision` Domain 概念及 TaskRecord.current_revision 不等于 Repository 读取接口。现有 `TaskRepository.get` 只返回 TaskRecord，不返回 revision 正文、schema selector、digest 或其 TEXT storage-class 证据。

不能把下列操作视为等价替代：

- 仅检查 `TaskRecord.current_revision`：不能证明对应 TaskRevision 行存在且完整；
- 读取 Task Intake 的当前 TaskRequest 对象：不是持久化事实，也不适用于后续服务/重启；
- 通过 `task_get`：它是 task_id 级 TaskView，不接受 revision 参数；
- 使用 F02 TaskId-prefix duplicate scan：该扫描属于 Write UoW 内的幂等判定，不是通用精确读取 Port。

### 2.3 WP05 消费者要求

WP05 §9.2 Phase A：

- 只接受 RECEIVED 且 revision 当前有效的任务；
- 从 RO-UoW 读取 task_id、request_revision、request_digest；
- 关闭读连接后加载 Catalog/Settings、规范化参数、资源解析和纯策略计算。

WP05 §9.3 Phase B：

- 在一个写 UoW 内重新读取 task current revision、request_digest 和 Task Projection；
- 同时核对 Catalog/Settings revision/digest 与 ResourceIdentity；
- 只有全部一致才写 policy.evaluated、policy.denied 或 policy.candidate_eligible、task.state_changed、projection 和 hash-chain metadata；
- 全部写入同一事务。

因此，Phase A 与 Phase B 的 TaskRevision exact read 必须分别发生在各自 UoW 的 connection/snapshot 内。不得拿 Phase A 的已关闭连接或缓存对象冒充 Phase B 的事务内复核。

### 2.4 WP06 admission 要求

WP06 §5.1 要求在创建授权请求前验证：

- TaskRepository 的 task_id/current_revision；
- `task_revisions.task_digest` 与 request_digest 一致；
- Host PolicyEvaluation 仍为 allow_candidate；
- policy binding、policy/resource/settings facts 与当前 Host 重算结果一致；
- Task 为 ELIGIBLE 且满足其他授权条件。

WP06 §5.2 要求通过 BEGIN IMMEDIATE UoW 串行化创建请求，不能在事务外先查后插。因此 TaskRecord、TaskRevision、Task Projection、PolicyEvaluation 权威事件及写入的 authorization facts，必须在该 admission UoW 的一致性边界内验证。当前文档尚未把这些读取 Port 和读取顺序写成可执行契约。

## 3. 候选 Port 契约

以下为供接口设计采纳/修改的候选，不是已批准实现接口：

```python
class TaskRevisionReadRepository(Protocol):
    def get_exact(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionStoredRecord | None: ...


class ReadOnlyUnitOfWork(Protocol):
    tasks: TaskReadRepository
    task_revisions: TaskRevisionReadRepository
    results: ResultReadRepository
    projections: ProjectionReadRepository
    legacy_results: LegacyResultReader
    ...


class UnitOfWork(Protocol):
    tasks: TaskRepository
    task_revisions: TaskRevisionReadRepository  # read-only surface
    projections: ProjectionRepository
    ...
```

约束：

1. `TaskRevisionReadRepository` 仅提供读取方法，不提供 add/update/delete。
2. Write UoW 暴露该只读接口，不意味着写事务不可读取；它确保复核发生在正在提交的同一个 connection/transaction。
3. Repository 不创建/关闭连接，不开始/结束事务，不提交/回滚。
4. 返回类型必须是 typed immutable stored record，不得泄漏 sqlite3.Row、Cursor 或连接。
5. `None` 仅表示查询完整成功且有效 snapshot 中精确键零行；SQL/连接/snapshot/decode/storage-class/ContractVersion/digest 错误不得折叠成 None。
6. TaskRevision 的字段、严格 TEXT adapter 和 digest 验证仍按 C-01/C-02/F05 owning contract 执行；本 Port 不自行定义摘要公式。
7. 该精确读取不替代 F02 的 TaskId-prefix duplicate scan。F02 仍在 Write UoW 的 BEGIN IMMEDIATE 后完成完整扫描。

建议查询键及结果字段沿用 Exact Read Protocol Candidate v2：

```sql
SELECT
    task_id,
    request_revision,
    task_digest,
    canonical_payload_json,
    schema_version,
    typeof(canonical_payload_json) AS canonical_payload_storage_class
FROM task_revisions
WHERE task_id = ?
  AND request_revision = ?;
```

查询语义必须与同 UoW 的其他 Repository 共用相同 connection/snapshot。SQL 仅为候选，最终实现须服从已批准的 Schema/Adapter 契约。

## 4. WP05 两阶段读取序列候选

### Phase A：只读 snapshot

在一个 RO-UoW 内按顺序读取：

1. `TaskRecord`（task_id、current_revision）；
2. Task Projection；
3. 若 TaskRecord 存在，读取 `TaskRevision(task_id, current_revision)` exact row；
4. 验证 TaskRecord.current_revision 与 exact row 的 task_id/revision 一致；
5. 从 TaskRevision 得到 request_digest / schema selector，并执行 C-01/C-02/F05 规定的完整验证；
6. 确认 Task Projection 为 RECEIVED，形成不可变评估输入快照。

关闭 RO-UoW 后才执行 Catalog/Settings 加载、参数规范化、ResourceResolver 和纯 PolicyEvaluator。不得在资源解析期间持有 SQLite read transaction。

### Phase B：写入事务内复核

在同一个 Write UoW（BEGIN IMMEDIATE）内重新读取：

1. TaskRecord；
2. Task Projection；
3. 当前 revision 对应的 TaskRevision exact row；
4. 对照 Phase A 的 task_id、current_revision、request_digest、schema selector 和必要的 revision identity；
5. 同时复核 Catalog/Settings revision/digest、ResourceIdentity；
6. 全部一致才 append policy events、task.state_changed、更新 Task Projection 与必要的 evaluation snapshot projection，并一次提交。

若 TaskRecord 指向的 revision 行缺失，属于已证实的关联完整性矛盾，不得报告为普通 MISSING；事务读取失败或 snapshot 无法验证则是 UNAVAILABLE/UNVERIFIABLE。若合法事实发生变化，按 WP05 的 stale/re-evaluate 规则处理，不能提交旧 allow_candidate。

## 5. WP06 Admission 读取序列候选

在单个 BEGIN IMMEDIATE Write UoW 内：

1. 读取 TaskRecord，确认 task_id/current_revision；
2. 读取 Task Projection，确认 ELIGIBLE；
3. 对 current_revision 执行 TaskRevision exact read，核对 task_id/revision/task_digest；
4. 读取该 task/revision 的权威 PolicyEvaluation 事实，要求 decision=allow_candidate 且 evaluation 与 request_digest / policy binding / policy/resource/settings snapshot 关联一致；
5. 执行 WP06 要求的当前 Catalog/Settings/ResourceResolver 复核；不确定或 stale 则拒绝；
6. 核对 renderer/flow/schema/template/locale 与执行关闭门禁；
7. 只有全部 admission 条件成立，才在同一 UoW 内创建 authorization.requested、AuthorizationRequest 和对应 Task/Authorization projections。

步骤 4 的具体 EventStore 查询接口尚未定义，见第 6 节。不能先在事务外读出 allow_candidate，再仅在写事务里检查 Task Projection。

## 6. PolicyEvaluation 权威读取：明确缺口，不造表

已核对事实：

- M2.9.4 §1 明确策略结果写入 M2.7.3 权威事件目录，不新增 `policy_evaluations` 物理表。
- WP05 §9.3 写入 `policy.evaluated@2` 与 `policy.denied@2` / `policy.candidate_eligible@2`，并更新 Task Projection。
- WP05 §9.4 规定完整 PolicyEvaluation 快照在 `policy.evaluated@2`；candidate/denied 事件通过 evaluation_id 关联。
- M2.9.3 当前 ProjectionRepository 没有 PolicyEvaluation projection；AuditEventRepository 仅列 `append` 和 `read_after(sequence_no, limit)`，没有按 task/revision/evaluation_id 精确读取或 latest-authoritative 语义。

因此目前无法从现有 M2.9.3 Port 严格实现 WP06 的“PolicyEvaluation 仍为 allow_candidate”读取。

推荐方向（待 WP03/EventStore owner 定义）：

- PolicyEvaluation 的权威事实仍是 append-only audit events；
- 由 WP03 明确一个只读事件查询 Port/方法，按 task_id + request_revision 取得完整、可验证、按权威序列排序的策略事件事实，并能以 evaluation_id 关联 evaluated 与 candidate/denied；
- 查询在 admission Write UoW 的同一 connection/transaction 上执行，或由明确的 EventStore transaction-bound reader 提供；
- 事件链验证、schema 验证、evaluation_id 关联和最新有效评估选择规则必须在 Port/Service 契约中定义；
- 不创建 policy_evaluations 表，不把 Extension cache 当权威来源，不凭空增加一个与事件账本重复的 Projection。

在 WP03 尚未提供该契约前，WP06 admission 的 PolicyEvaluation read-set 标记为 BLOCKED/UNRESOLVED，不能以 Task Projection=ELIGIBLE 单独替代。

## 7. 错误与缺失语义

| 观察结果 | Repository / Application 语义 |
|---|---|
| 精确查询成功、snapshot 有效、零行 | Repository 返回 None；由 owning predicate 决定 MISSING 或完整性失败 |
| TaskRecord.current_revision 指向缺失 TaskRevision | 已证实关联完整性矛盾，FAIL closed |
| SQL/连接/锁/IO 错误 | UNAVAILABLE；不能返回 None |
| snapshot 建立/维持/有效性无法证明 | UNVERIFIABLE；不能返回 None |
| canonical payload 非 TEXT 或 adapter decode/strict UTF-8 roundtrip 失败 | Contract/read failure；不能返回 None |
| 未知/不完整/未映射 ContractVersion | fail closed；不能返回 None |
| digest mismatch 或 row identity contradiction | integrity failure；不能返回 None |
| PolicyEvaluation 事件不存在 | 只有完整成功的事件查询才可报告 MISSING；若 Task Projection=ELIGIBLE 但无对应有效 candidate evaluation，则是跨事实完整性矛盾 |
| PolicyEvaluation 事件读取/链验证失败 | UNAVAILABLE/UNVERIFIABLE；不得把 task 视为可授权 |

不定义自动重试。任何未来获批的读重试必须创建新 UoW/snapshot 并完整重做相关 read-set；不能在已失效或部分读取的 UoW 内续读。

## 8. 不应合并的读取语义

- **F02 duplicate scan**：Write UoW BEGIN IMMEDIATE 后按 TaskId 全量扫描，完成幂等判定；不得替代 exact revision lookup。
- **task_get**：TaskId 级公开 TaskView，不是 TaskRevision 查询，也不暴露 payload。
- **task_result_get**：Result/LegacyResult 查询，与 TaskRevision 无关。
- **WP08 Recovery**：跨实体完整性与恢复观察，不等同于 WP05/WP06 的单一 admission read-set。
- **PolicyEvaluation event lookup**：属于 WP03 EventStore 的事件查询能力，不是新增物理表的理由。

## 9. 决策请求与未收敛项

本候选建议采纳以下最小接口方向：

- D1：在 RO-UoW 和 Write UoW 上共同暴露只读 `TaskRevisionReadRepository`；
- D2：复用现有 TaskRepository/TaskReadRepository 与 ProjectionRepository/ProjectionReadRepository，不新增重复 Task 或 TaskProjection Repository；
- D3：PolicyEvaluation 继续以事件为权威来源；由 WP03 定义事务绑定的按 task/revision/evaluation 查询，不新增物理表；
- D4：WP05 Phase A/Phase B 与 WP06 admission 的读取顺序和 same-UoW 约束按第 4、5 节收敛；
- D5：F02 duplicate scan 保持独立，不合并进 exact-read Port。

仍须完成：

1. owner/接口契约采纳 D1–D5，或提供明确替代方案；
2. WP03 EventStore 定义 PolicyEvaluation event read/query Port、排序/关联/链验证语义；
3. C-01 digest envelope、C-02 error mapping、F05 SQLite TEXT adapter 完成独立闭合；
4. 将 TaskRecord.current_revision → TaskRevision 精确行存在性和 identity 关联写成可执行不变量；
5. 独立审查 WP05/WP06 完整 read-set、TOCTOU 和 UoW 事务边界；
6. 仅在 WP01 E1 等实现门禁满足后，另行授权 runtime/DDL/tests 实施。

## 10. 安全与实施边界

- 本文仅为接口审计和候选设计。
- 未修改 M2.9.3、WP05、WP06、DDL、migration、runtime code 或 tests。
- 未新增物理表、列、索引、Native Messaging 消息或 capability。
- 未运行测试；不声称实现或 CI 通过。
- 不改变 owner-adopted digest、F02、fresh-only 决策。
- `execution_enabled=false`；所有 Executor disabled；Production Credential Issuer disabled。
