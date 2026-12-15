# WP02 Recovery Session State Machine — Consolidated Proposal

- 工作包：WP02 E1 / B-02
- 状态：`CONSOLIDATED_DESIGN_PROPOSAL / SOURCE_TRACEABLE / READY_FOR_SCHEMA_MAPPING`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 目的：将 M2.9.7 Recovery session 生命周期、M2.9.6 Recovery Event Catalog 与 WP02 字段级 Schema/Gap Closure 合并为一套可实现、可测试的状态机提案。
- 本文作为后续 DDL 设计基线候选；不是 Migration SQL，不声称已安装 Trigger 或已运行 SQLite 测试。

## 1. 本轮核验来源与结论

核验来源：
- `docs/M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md` §3.1–3.4、§4.1–4.2、§11.1；
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` Recovery Event Catalog；
- `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` recovery_sessions 字段；
- `docs/design/clea-v1/B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md` §3.21、§5.6；
- `docs/design/clea-v1/B-02-WP02-RECOVERY-STATE-TRANSITION-EVIDENCE-REVIEW.md`。

核验结果：
1. M2.9.7 定义了六种状态、状态结束条件、ABANDONED 人工决策语义及 Recovery UoW。
2. M2.9.6 定义了三个 Recovery 事件：`execution.recovery_started`、`execution.recovery_observation_recorded`、`execution.recovery_completed`、`execution.recovery_blocked`；事件语义足以约束进入/结案事务，但未提供独立的完整状态边表。
3. M2.9.7 状态表的结束条件可以直接转成保守的状态边候选；本文件明确列出每条边和依据，避免将隐含推导伪装成原文逐字规定。
4. WP02 SG-DEC-06 已明确活跃态、COMPLETED、BLOCKED 字段组合，但遗漏 ABANDONED。本文件补齐候选组合并说明语义。
5. M2.10.1/WP03 的 task/attempt/token 状态机与 Recovery session 状态机相互独立，不得混用。

## 2. 状态定义

| 状态 | 含义 | 是否终态 | session 字段组合 |
|---|---|---:|---|
| CREATED | session 已创建，尚未开始只读扫描 | 否 | completed_at=NULL, digest=NULL |
| SCANNING | 正在只读核查和收集证据 | 否 | completed_at=NULL, digest=NULL |
| CLASSIFYING | 证据收集结束，正在计算分类与未决项 | 否 | completed_at=NULL, digest=NULL |
| COMPLETED | 本次范围所有对象可靠分类，unresolved_count=0 | 是 | completed_at NOT NULL, digest NOT NULL |
| BLOCKED | 数据库、审计、Schema、权限或关键证据问题阻断 | 是 | completed_at NOT NULL, digest NULL |
| ABANDONED | 操作者明确结束本次核查，仍保留未决项 | 是 | completed_at NOT NULL, digest NULL |

### 2.1 ABANDONED 字段组合决议建议

采用以下统一解释：
- `completed_at_utc` 是 Recovery session 的终止时间，不仅表示成功完成时间。
- 对 COMPLETED、BLOCKED、ABANDONED 均非空；对三个活动态均为空。
- `classification_digest` 仅在 COMPLETED 非空。BLOCKED/ABANDONED 不具有最终完整分类摘要。
- ABANDONED 不能因为 completed_at 非空而被解释成 COMPLETED；状态字段是主判据。
- ABANDONED 的未决数量保持真实值，不得置零；当前 schema 不存储 unresolved_count 列，数量属于事件/观察/计算结果。
- 不新增 abandoned_at_utc、blocked_at_utc 或 recovery_abandoned 事件；现有字段和事件足以表达结束事实。

理由：复用现有物理字段、不引入额外列；明确区分 session terminal timestamp 与 successful completion digest；符合 ABANDONED 保留未决项、不得 recovery_completed 的权威语义。

## 3. 完整状态迁移图（候选规范）

允许边：

| From | To | 条件 | 证据/事件要求 |
|---|---|---|---|
| CREATED | SCANNING | Host 已完成创建 session 并开始只读扫描 | session 创建与 recovery_started 已在同一 UoW 提交 |
| CREATED | BLOCKED | 在扫描开始前即发现数据库/审计/Schema/权限等阻断 | 仅在账本可信时追加 recovery_blocked；不可信时不伪造审计事件 |
| CREATED | ABANDONED | 操作者明确终止刚创建的 session | 人工声明 Evidence + MANUAL_DECISION_RECORDED observation + recovery_observation_recorded 同一 UoW |
| SCANNING | CLASSIFYING | 扫描目标的证据收集阶段结束，进入分类计算 | 不要求新增专用状态事件；状态变更与 Host 内部流程一致 |
| SCANNING | BLOCKED | 扫描过程中出现无法继续的阻断 | recovery_blocked 事件规则同上 |
| SCANNING | ABANDONED | 操作者明确停止扫描 | 人工决策 UoW；保留所有未决项 |
| CLASSIFYING | COMPLETED | 全部目标可靠分类且 unresolved_count=0 | classification_digest 生成；recovery_completed 与 session 终态更新同一 UoW |
| CLASSIFYING | BLOCKED | 分类阶段发现审计/数据库/权限/关键证据问题，无法继续 | recovery_blocked 事件规则同上 |
| CLASSIFYING | ABANDONED | 操作者明确停止分类流程 | 人工决策 UoW；不追加 recovery_completed，保留未决项 |

不允许边：
- 活动态之间倒退，例如 SCANNING → CREATED、CLASSIFYING → SCANNING；
- COMPLETED/BLOCKED/ABANDONED 任一终态回到活动态；
- 三种终态互相转换；
- 从任何状态直接转为 COMPLETED，必须经过 CLASSIFYING；
- 通过 Recovery session 状态变化修改 task、authorization、token 或 attempt 状态。

说明：上表是对 M2.9.7 §3.1 各状态“结束条件”与 §4.1 处理流程的保守工程化展开。特别是 CREATED/SCANNING/CLASSIFYING → ABANDONED 的入口边，是对用户可在流程中执行 ABANDON_RECOVERY_SESSION 的一致性推导；M2.9.7 没有逐条列出这些边。因此本文件将其作为统一候选状态机，而非声称上位文档已有逐边明文。

## 4. 状态与事件的绑定

### 4.1 创建与开始

- `execution.recovery_started` 在 session 创建 UoW 中追加。
- recovery_session_id 唯一。
- session 初始状态为 CREATED。
- 进入 SCANNING 表示只读扫描开始；不重复追加 recovery_started。
- 如果 Host 在首次扫描前发现阻断，允许 CREATED → BLOCKED；该 session 仍有唯一 recovery_started 事实。

### 4.2 完成

COMPLETED 必须同时满足：
- 已进入 CLASSIFYING；
- 本次范围内全部对象可靠分类；
- unresolved_count=0；
- classification_digest 已生成；
- session 更新、`execution.recovery_completed` 事件及所需 projection 在同一 UoW；
- recovery_completed 单 session 仅一次。

任一条件不满足，不得写 COMPLETED，也不得追加 recovery_completed。

### 4.3 阻断

BLOCKED 表示本次核查不能继续，原 session 不可恢复为活动态；后续只能创建新 Recovery session。
- 若审计账本可信，session 更新与 `execution.recovery_blocked` 在同一 UoW。
- 若审计账本不可信，不得向不可信账本追加 recovery_blocked；应使用 M2.9.7 规定的受限诊断路径。数据库本身无法安全写入时，不得声称已持久化 BLOCKED。
- BLOCKED 的 completed_at_utc 表示终止时间，不表示所有对象已可靠分类。
- classification_digest 必须为 NULL。

### 4.4 放弃

ABANDONED 必须满足：
- 操作者明确执行 ABANDON_RECOVERY_SESSION；
- 人工声明先登记为 Evidence，来源标记 user_statement/unverified；
- 同一 UoW 写入 MANUAL_DECISION_RECORDED observation、关联 evidence_id 和 `execution.recovery_observation_recorded`；
- 不追加 recovery_completed；
- unresolved 项保持原样，不清除、不重分类为已解决；
- completed_at_utc 写入终止时间，classification_digest 保持 NULL。

不创建 `execution.recovery_abandoned`，因为 M2.9.6 事件目录没有该事件，M2.9.7 明确规定用 observation + recovery_observation_recorded 表达。

## 5. SQL 约束映射

### 5.1 CHECK 候选

- status 精确枚举：六种状态。
- 活动态：completed_at_utc IS NULL AND classification_digest IS NULL。
- COMPLETED：completed_at_utc IS NOT NULL AND classification_digest IS NOT NULL。
- BLOCKED / ABANDONED：completed_at_utc IS NOT NULL AND classification_digest IS NULL。

此 CHECK 只约束状态/字段组合，不证明事件、Evidence、unresolved_count 或摘要计算正确。

### 5.2 Trigger 候选

可实现：
- recovery_session_id、host_session_id、trigger、started_at_utc 不可变；
- completed_at_utc 一旦从 NULL 变为非 NULL 后不可修改；
- 仅允许 §3 列出的迁移边；
- 终态禁止任何 UPDATE；
- Recovery session 禁止 DELETE；
- recovery_observations 禁止 UPDATE/DELETE。

跨表/事件语义仍需 UoW/Reducer：
- COMPLETED 必须核实 unresolved_count=0、digest 和 recovery_completed event 同事务；
- BLOCKED 事件仅在 ledger trusted 时追加；
- ABANDONED 必须验证 Evidence 与 MANUAL_DECISION_RECORDED observation 同 UoW；
- 状态改变不能直接改写 task/attempt/token；
- 若数据库无法识别受控 Host 写入者，不得宣称 Trigger 可以认证调用者。

### 5.3 错误处理

- 不使用 SQLite 当前时间判断 token/recovery 事实。
- Trigger 只阻止非法状态边和不可变字段变更。
- 错误标识应在统一 WP02 Trigger Catalog 中冻结；本文不发明已经存在的错误码。
- 任一 UoW 失败整体 rollback。

## 6. Runtime Test Matrix 增补

| Test ID | 场景 | 预期 |
|---|---|---|
| REC-SM-001 | 六个状态枚举 | 仅六个 allowlist 值通过 |
| REC-SM-002 | 三个活动态字段组合 | 两个终止字段均 NULL |
| REC-SM-003 | COMPLETED 字段组合 | 两字段均 NOT NULL |
| REC-SM-004 | BLOCKED 字段组合 | completed_at 非空、digest NULL |
| REC-SM-005 | ABANDONED 字段组合 | completed_at 非空、digest NULL |
| REC-SM-006 | 九条允许迁移边 | 每条在单独事务通过 |
| REC-SM-007 | 活动态非法跳转 | 拒绝 |
| REC-SM-008 | 终态回退/互转 | 拒绝 |
| REC-SM-009 | 直接活动态 → COMPLETED | 拒绝 |
| REC-SM-010 | identity/start 字段 UPDATE | 拒绝 |
| REC-SM-011 | completed_at 已写入后再修改 | 拒绝 |
| REC-SM-012 | 删除 Recovery session | 拒绝 |
| REC-SM-013 | COMPLETED 但 unresolved_count > 0 | UoW 拒绝且无事件残留 |
| REC-SM-014 | BLOCKED 且 ledger untrusted | 不追加 recovery_blocked |
| REC-SM-015 | ABANDONED 缺人工 Evidence | UoW 拒绝 |
| REC-SM-016 | ABANDONED 缺 MANUAL_DECISION_RECORDED observation | UoW 拒绝 |
| REC-SM-017 | ABANDONED 错误追加 recovery_completed | UoW 拒绝 |
| REC-SM-018 | 终态 UPDATE/DELETE recovery_observations | 拒绝 |
| REC-SM-019 | 状态边与事件同事务故障注入 | 整体 rollback |
| REC-SM-020 | 精确 SQLite 3.37.0 运行 | 记录 sqlite_version() 与 FK/integrity checks |

以上均为待运行测试，不代表当前已执行。

## 7. 需要同步回填的文档

在本提案被纳入统一设计基线后，需同步：
1. `B-02-WP02-RECOVERY-AUTHORIZATION-TOKEN-TRIGGER-SPEC.md`：修正 ABANDONED 字段组合与状态边标记。
2. `B-02-WP02-RECOVERY-STATE-TRANSITION-EVIDENCE-REVIEW.md`：将本文件作为工程化候选状态机的后续结论引用。
3. `B-02-WP02-WP03-AUTHORITATIVE-CONTRACT-TRACEABILITY.md`：增加 Recovery session 状态边与事件目录追溯。
4. `B-02-WP02-DDL-DECISIONS-CLOSURE-REGISTER.md`：更新 DDL-DEC-06 的 Recovery 状态机字段组合建议。

## 8. 实施状态与安全边界

本文件完成：
- Recovery session 六状态语义统一；
- ABANDONED 终态字段组合建议；
- 九条允许迁移边及禁止迁移规则；
- Recovery 事件与 UoW 绑定；
- SQL CHECK/Trigger 映射和 20 项测试矩阵。

本文件未完成：
- 未生成 Migration SQL；
- 未安装 Trigger；
- 未运行 SQLite 3.37.0 runtime tests；
- 未修改 B-01 SQL、Manifest 或 runtime；
- 未启用任何 Executor。

`execution_enabled=false`，所有 Executors disabled，保持原安全门禁。
