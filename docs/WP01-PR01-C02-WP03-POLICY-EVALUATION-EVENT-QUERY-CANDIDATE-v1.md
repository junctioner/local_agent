# WP01 PR01 C-02 — WP03 PolicyEvaluation 事件查询契约候选 v1

- 状态：设计审计与候选契约；未获采纳、未授权实现
- 分支：`design/clea-v1-b01-ddl`
- 依据：M2.10.8 WP03、M2.9.6、M2.9.6.2、M2.9.2、M2.9.3、M2.10.10 WP05、M2.10.11 WP06
- 前置候选：`WP01-PR01-C02-M2-9-3-DUAL-UOW-READ-PORT-CLOSURE-CANDIDATE-v1.md`
- 安全基线：fresh-only；不导入历史数据；`execution_enabled=false`；所有 Executor disabled；Production Credential Issuer disabled。

## 1. 结论

WP03 当前只定义：

```python
class AuditEventRepository(Protocol):
    def append(self, events: tuple[PendingAuditEvent, ...]) -> tuple[AuditEvent, ...]: ...
    def read_after(self, sequence_no: int, limit: int) -> tuple[AuditEvent, ...]: ...
```

WP03 §3.2 明确要求该既有 Port 保持签名不变。其 `read_after` 是全局 sequence cursor 分页，不支持 TaskId/revision 精确查询，也没有定义查询结果如何关联策略评估事件。

M2.9.6 已定义 policy 事件按 `task_id + request_revision + evaluation_id + policy_version + policy digest` 做事件幂等。M2.9.6.2 定义：
- `policy.evaluated@2` 保存完整 PolicyEvaluation snapshot；
- `policy.denied@2` 或 `policy.candidate_eligible@2` 通过相同 evaluation_id 关联；
- 三项策略事件与 `task.state_changed`、Task Projection 在同一 UoW/SQLite transaction 中提交。

WP06 必须在 admission 的 BEGIN IMMEDIATE Write UoW 内验证当前权威 PolicyEvaluation 仍为 allow_candidate。Task Projection=ELIGIBLE 不能替代原始策略事件事实。

**最小候选方案：** 保持 AuditEventRepository 不变，另定义只读的 `AuditEventQueryRepository`，由 RO-UoW 与 Write UoW 暴露。WP06 使用 Write UoW 上的只读事件查询接口，确保 Task、TaskRevision、Projection、PolicyEvaluation 事件与 authorization 写入处于同一 connection/transaction。不得新增 `policy_evaluations` 物理表或专用 Projection。

## 2. 物理 Schema 已有查询基础

M2.9.2 `audit_events` 已包含：
- `event_type`、`event_schema_version`、`sequence_no`；
- `task_id`、`request_revision`；
- `transaction_id`、`transaction_ordinal`；
- `payload_json`、`previous_event_hash`、`event_hash`。

并已定义：
- `idx_audit_events_task_sequence(task_id, sequence_no)`；
- `idx_audit_events_type_sequence(event_type, sequence_no)`。

因此，按 task/revision 精确过滤并按 sequence 排序可利用既有 task 前缀索引；本候选不要求新增列、表或索引。revision 是过滤条件，现有索引不含 revision；是否需要复合索引必须由查询计划与容量测量证明，不能凭直觉添加。

事件必须与 `audit_transactions` 联查，不能只返回 event row 后宣称事务组完整或事件可验证。

## 3. 候选 Port

以下为候选接口，等待 WP03/WP01 契约采纳：

```python
class AuditEventQueryRepository(Protocol):
    def list_for_task_revision(
        self,
        *,
        task_id: TaskId,
        request_revision: int,
        event_types: tuple[EventType, ...] | None = None,
    ) -> tuple[AuditEventReadRecord, ...]: ...


class ReadOnlyUnitOfWork(Protocol):
    audit_event_queries: AuditEventQueryRepository
    ...


class UnitOfWork(Protocol):
    audit_event_queries: AuditEventQueryRepository  # read-only surface
    ...
```

规则：

1. Query Repository 只读；没有 append/update/delete/commit。
2. 它不创建连接、不管理事务、不打开独立 snapshot；只能复用所属 UoW 的单一 SQLite connection。
3. RO-UoW 中查询共享同一只读 snapshot；Write UoW 中查询共享当前 BEGIN IMMEDIATE transaction。
4. 返回 typed immutable records，不泄漏 sqlite3.Row/Cursor/connection。
5. `event_types` 只能是 Host 内部 EventType allowlist；不能接受 Extension/调用方传入的任意 SQL 名称。
6. 查询结果严格按 `sequence_no ASC`，绝不按 occurred_at_utc 或 recorded_at_utc 排序。
7. 完整成功、snapshot 有效且零行才表示空结果。SQL、连接、解码、Schema、事务元数据、hash 验证错误不得返回空 tuple。
8. 此接口只查询事件事实，不执行 Projection 更新、Migration、修复或写入。
9. 既有 AuditEventRepository.append/read_after 签名保持不变。

## 4. 候选 SQL 形状

以下仅说明过滤与关联关系，不构成批准的实现 SQL：

```sql
SELECT
    e.event_id,
    e.event_type,
    e.event_schema_version,
    e.occurred_at_utc,
    e.recorded_at_utc,
    e.host_session_id,
    e.sequence_no,
    e.transaction_id,
    e.transaction_ordinal,
    e.task_id,
    e.request_revision,
    e.actor_type,
    e.actor_id,
    e.source,
    e.outcome,
    e.reason_code,
    e.payload_json,
    e.previous_event_hash,
    e.event_hash,
    t.purpose AS transaction_purpose,
    t.expected_event_count,
    t.first_sequence,
    t.last_sequence,
    t.recorded_at_utc AS transaction_recorded_at_utc
FROM audit_events AS e
JOIN audit_transactions AS t
  ON t.transaction_id = e.transaction_id
WHERE e.task_id = ?
  AND e.request_revision = ?
ORDER BY e.sequence_no ASC;
```

- Query 返回所有事件类型时，Application 层可在已验证事件流上选择 policy 事件；也可传入固定 Host allowlist 的事件类型过滤条件。
- 不能通过只查 `policy.evaluated` 而丢弃同组 candidate/denied/task.state_changed 事件来判定完整性。
- 不能将 event payload 中的 evaluation_id 当作唯一过滤键，因为 evaluation_id 位于 JSON payload，不是 audit_events 的独立列；先按 task/revision 查取，再严格验证 payload。
- JOIN 找不到 transaction row 时必须报完整性失败/UNVERIFIABLE，不能把该事件静默丢弃。

## 5. PolicyEvaluation 完整事实关联规则

对给定 `(task_id, request_revision)` 的事件集合，读取层/应用层必须验证：

1. 每个事件的 envelope、event_type@version、payload、关联 ID 和 transaction metadata 都通过 WP01/WP03 既有验证器。
2. `policy.evaluated@2` 是该 evaluation_id 的完整不可变评估快照。
3. 同一 evaluation_id 必须有且仅有一个对应终结事件：`policy.denied@2` 或 `policy.candidate_eligible@2`；不能同时出现两者，也不能缺失。
4. 终结事件的 policy_id、reason_code、risk_level、policy_binding_digest 等按 M2.9.6.2 要求与 evaluated 快照一致；candidate 还必须 `allow_candidate=true` 且包含完整 execution_blockers。
5. 对应 `task.state_changed` 必须通过 causing_event_id 指向同一事务中的 policy.denied 或 policy.candidate_eligible 事件；其 task_id/revision 与事件组一致。
6. 三项 policy 事件与 task.state_changed 的 transaction_id、ordinal、expected_event_count、sequence range、recorded_at_utc 必须符合该事务组完整性规则。
7. 同一 task/revision 多次评估时，权威顺序按 `sequence_no`。绝不使用时间戳、SQLite rowid、JSON 排序或事件到达客户端的顺序。
8. 最新评估指该 task/revision 下最高 sequence 的完整、可验证 policy.evaluated 事实及其配对终结事件；若最高序列处存在不完整/冲突事实，必须失败关闭，不得回退到更早的 allow_candidate。
9. 相同 task/revision/evaluation_id 出现不一致重复事实，或同一评估同时有 allow/deny 终结事实，属于完整性矛盾。
10. 没有 policy 事件只有在查询完整成功且读取范围完整时才是 MISSING；如果 Task Projection=ELIGIBLE 却找不到可关联的最新 candidate evaluation，则是跨事实完整性矛盾，WP06 不得继续 admission。

WP03/M2.9.6 当前文字没有完整规定“最新评估”的撤销/替代状态语义，也没有明文规定 evaluation event 的 exact terminal cardinality。第 3–9 项中属于新增的严格关系约束必须经 owner/契约采纳，不能当作现有既定事实。

## 6. Hash Chain 与读取范围：不可跳过的证明问题

仅按 `task_id + request_revision` 查询出来的稀疏事件子集，不能独立证明其 `previous_event_hash` 与前一条全局事件连续，也不能证明不存在被删除/篡改的前序事件。

因此不能将“目标行 payload/schema 校验通过”直接等同于“该事件已通过全局哈希链验证”。

保守候选：

- 查询事件仍按 task/revision 过滤；
- 在同一 UoW snapshot/transaction 内，对最高目标 sequence 之前的完整全局账本前缀执行 WP03 EventStore/IntegrityVerifier 的连续 sequence、previous hash、event hash、transaction group、schema registry 和 metadata head 验证；
- 只有完整前缀验证 PASS，目标策略事件才可被标记为 authoritative/verified；
- 若只能验证目标行及其 transaction group，而不能证明全局前序链，则状态必须为 UNVERIFIABLE，不得供 WP06 admission 放行。

此方案可能产生 O(N) 读取成本。WP03 当前完整 IntegrityChecker 设计是显式维护/恢复操作，不要求每次普通查询全库扫描；因此不能未经性能分析就把全量链扫描塞进每次 admission。

待 WP03 明确可接受的替代机制：
1. 事务绑定、已验证的 chain checkpoint/certificate，能够证明 checkpoint 到目标 sequence 的完整链连续性；或
2. 以完整 prefix verification 为安全基线，性能测量后再决定优化，不降低 verified 语义。

现有设计没有定义可在普通 admission 查询中信任的持久化验证 checkpoint；不得假设存在。

## 7. WP06 Admission 的事务内消费

WP06 的 AuthorizationService 在单个 BEGIN IMMEDIATE Write UoW 内执行：

1. 读取 TaskRecord，确认 task_id/current_revision；
2. 读取 Task Projection，确认 ELIGIBLE；
3. 使用 TaskRevisionReadRepository exact read，确认 revision 和 request_digest；
4. 使用 AuditEventQueryRepository 读取该 task/revision 的策略事件；
5. 完成事件组、PolicyEvaluation 关联、latest-by-sequence 和所需链完整性验证；
6. 要求最新有效评估为 allow_candidate，且 request_digest、policy/resource/settings bindings、Catalog 与 ResourceResolver 复核结果一致；
7. 检查 WP06 renderer/flow/schema/template/locale 版本和 production-disabled gate；
8. 只有全部条件通过，才在同一 UoW 写 authorization.requested、AuthorizationRequest 和对应 projections；
9. 任一查询/验证不可用或不确定，整体拒绝 admission；不得回退到旧 candidate，不得在事务外先查后写。

资源文件身份复核是否允许在 BEGIN IMMEDIATE 期间执行、以及如何避免长时间持有 writer lock，仍应沿用 WP05/WP06 对 ResourceResolver 与事务边界的明确约束；本候选不擅自扩展其时间顺序。

## 8. F02、WP05 与其他读路径的边界

- F02 duplicate scan：写 UoW BEGIN IMMEDIATE 后的 TaskId-prefix 全量扫描，用于新任务幂等；不替代事件查询。
- WP05 Phase A/B：读取 Task/TaskRevision/Task Projection，并在 Phase B 同事务内复核；策略评估写事件仍通过 AuditEventRepository.append。
- WP06 admission：需要在写事务内读取已提交的 PolicyEvaluation 事件事实；这是本候选 Query Port 的主要消费者。
- task_get：TaskId 级 TaskView，不是审计事件查询。
- task_result_get：Result/LegacyResult 查询，不是 PolicyEvaluation。
- WP08 Recovery：跨实体 integrity/reconciliation，不是普通 admission 查询。
- Projection：派生读模型，可重建；不得取代权威事件事实。

## 9. 错误语义

| 条件 | 结果 |
|---|---|
| 查询成功、snapshot 有效、没有目标事件 | MISSING；由 WP06 owning predicate 决定完整性含义 |
| 事件存在但 transaction row 缺失/不匹配 | FAIL / UNVERIFIABLE；不丢弃事件 |
| 未知 event_type/version、payload schema 错误 | FAIL closed |
| evaluation_id 不匹配、终结事件缺失/重复/冲突 | integrity contradiction |
| policy.evaluated 与 candidate/denied 字段不一致 | integrity contradiction |
| task.state_changed 未指向正确终结事件 | integrity contradiction |
| sequence、transaction group 或 hash chain 无法验证 | UNVERIFIABLE/FAIL |
| SQL、连接、锁、IO、snapshot 错误 | UNAVAILABLE/UNVERIFIABLE；不返回空结果 |
| 查询分页不完整或跨页 transaction group 未闭合 | 不得推进/宣称 verified |
| 最新 evaluation 不是 allow_candidate | WP06 admission 拒绝 |
| 最新 evaluation 缺失或不可验证 | WP06 admission 拒绝，不回退旧候选 |

不定义自动重试。若未来批准重试，必须新建 UoW 并完整重做 Task/TaskRevision/Projection/PolicyEvaluation 的 read-set。

## 10. 需要采纳的设计决策

- Q1：是否新增独立只读 `AuditEventQueryRepository`，而保持 AuditEventRepository 原签名不变。
- Q2：是否将 Query Repository 同时暴露在 RO-UoW 和 Write UoW，以保证事务内复核。
- Q3：采纳 task/revision 查询结果的事务组闭合、evaluation_id 关联、terminal cardinality 和 latest-by-sequence 规则。
- Q4：定义链验证策略：完整全局前缀验证，或未来设计可证明的事务绑定 checkpoint；在 checkpoint 设计批准前不得降低 verified 语义。
- Q5：是否接受当前 `idx_audit_events_task_sequence` 作为初始索引；任何新增复合索引必须有 EXPLAIN QUERY PLAN/容量证据和 Schema 修订。
- Q6：WP03 明确该查询 Port 的实现归属、AuditEventReadRecord 类型、错误映射和 WP06 DI 装配。

## 11. 未闭合项与边界

1. 本候选不代表 Q1–Q6 已被采纳。
2. WP03 需补充按 task/revision 的只读查询 Port、事务元数据关联和链完整性保证。
3. WP01 需统一 ApplicationError/Repository error 映射，沿用 C-02 error taxonomy；不新造 ReasonCode。
4. WP01 C-01 digest envelope、C-02 exact read/error taxonomy、F05 TEXT adapter 仍未闭合。
5. WP06 需要独立审查 admission read-set 与 ResourceResolver 的事务/时间边界。
6. WP01 E1 未通过前，不启动 WP03 runtime 实施；本文件不授权实现。
7. 未修改 M2.9.2 DDL、M2.9.3、WP03、WP05、WP06 源文件；未新增物理表/列/索引。
8. 未运行测试；不声称实现或 CI 通过。
9. `execution_enabled=false`；所有 Executor disabled；Production Credential Issuer disabled。
