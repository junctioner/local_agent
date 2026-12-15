# WP02 Recovery / Authorization / Capability Token CHECK & Trigger Specification

- 工作包：WP02 E1 / B-02
- 状态：`DESIGN_SPEC / SOURCE_TRACEABLE / PROPOSED_SQL_MAPPING / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 目的：把已追溯的 Recovery、Authorization、Confirmation、Capability Token 权威语义映射到 SQLite CHECK、FK、Trigger 与运行时验收用例。
- 本文不生成 SQL Migration，不代表 DDL 已批准，也不代表 SQLite 3.37.0 已运行测试。

## 1. 来源与边界

权威来源：
- `docs/M2.7.2-HUMAN-AUTHORIZATION-DESIGN.md`
- `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- `docs/M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md`
- `docs/M2.10.1-AUTHORITATIVE-CONTRACT-CLOSURE-DESIGN.md`
- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/design/clea-v1/B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md`
- `docs/design/clea-v1/B-02-WP02-WP03-AUTHORITATIVE-CONTRACT-TRACEABILITY.md`

优先级：上位规范中的业务状态/事件语义优先；字段级 DDL 文档决定当前候选物理字段；本文只提出数据库表达方式。若物理表缺少某个状态字段，不得通过臆造列或将多个生命周期塞入同一列来“补齐”。

## 2. 生命周期分层（必须保持分离）

| 对象 | 权威身份/状态 | 物理承载 | 说明 |
|---|---|---|---|
| Recovery session | CREATED / SCANNING / CLASSIFYING / COMPLETED / BLOCKED / ABANDONED | recovery_sessions.status | 只描述一次核查会话 |
| Authorization request | ELIGIBLE、确认阶段、CONFIRMED、TOKEN_ISSUED、CANCELLED、DENIED、EXPIRED 等 | audit_events + authorization_state_projection.authorization_state | 不等同于 task_state 或 token_state |
| Capability token | ISSUED / CONSUMED / EXPIRED / REVOKED | capability_tokens.token_state | 单次能力票据生命周期 |
| Task | 例如 AUTHORIZED / EXECUTION_PENDING / AUTHORIZATION_REVOKED | task_state_projection.task_state | 由 WP03 reducer 根据事件派生 |
| Execution attempt | 独立 attempt 状态机 | attempt_state_projection.attempt_state | 不得复用 authorization/token 状态 |

**重要限制：** 当前 `authorization_requests` 表没有独立 authorization_state 字段。Authorization lifecycle 的权威状态必须由事件和 projection 表达；本规范不建议新增第二个可独立写入的状态列。数据库不能仅凭单条 projection UPDATE 证明其事件历史完整，相关一致性仍由 EventStore UoW、Reducer 和完整性检查器负责。

## 3. Recovery session 约束映射

物理字段（v5）：
`recovery_session_id`, `host_session_id`, `trigger`, `status`, `started_at_utc`, `completed_at_utc`, `classification_digest`。

### 3.1 CHECK 约束

R-CHK-01 — trigger allowlist（权威枚举）：
- `host_startup`
- `session_restart`
- `commit_uncertain`
- `integrity_check_failure`
- `manual_request`
- `unknown_attempt`

不得将 DATABASE_RESTORE、LATE_EVIDENCE、MAINTENANCE 加入 trigger 枚举；这些情况通过观察类型/原因字段表达。

R-CHK-02 — status allowlist：
- `CREATED`
- `SCANNING`
- `CLASSIFYING`
- `COMPLETED`
- `BLOCKED`
- `ABANDONED`

R-CHK-03 — 字段组合（建议直接 CHECK）：

| status | completed_at_utc | classification_digest |
|---|---|---|
| CREATED | NULL | NULL |
| SCANNING | NULL | NULL |
| CLASSIFYING | NULL | NULL |
| COMPLETED | NOT NULL | NOT NULL |
| BLOCKED | NOT NULL | NULL |
| ABANDONED | 待权威来源确认；本设计建议 NOT NULL | NULL |

ABANDONED 的时间字段应记录会话被明确结束的时间，但不能将其解释为成功完成时间。若上位规范未明确该字段精确定义，ABANDONED 组合保持 DECISION_REQUIRED，不得写入最终 DDL。对 COMPLETED，classification_digest 必须是该会话最终分类摘要；其摘要格式/算法沿用 Recovery 契约，不由本文重新定义。

### 3.2 Trigger 规则

R-TRG-01 — Recovery identity immutable：禁止更新 `recovery_session_id`, `host_session_id`, `trigger`, `started_at_utc`。

R-TRG-02 — 合法状态迁移建议：
- CREATED → SCANNING
- SCANNING → CLASSIFYING
- CLASSIFYING → COMPLETED / BLOCKED / ABANDONED

不允许跳过阶段、终态互转、终态回退。此迁移图须与 M2.9.7 的完整状态迁移表逐项复核；若来源存在额外边，以来源为准。本文不允许从状态名称推导额外迁移。

R-TRG-03 — 终态不可修改：一旦 status 进入 COMPLETED、BLOCKED 或 ABANDONED，禁止再更新 status、completed_at_utc、classification_digest。

R-TRG-04 — Recovery session 禁止 DELETE。

R-TRG-05 — recovery_observations 禁止 UPDATE / DELETE。新增 observation 必须引用存在的 recovery_session；task/attempt/evidence 同时出现时，必须由复合 FK 或 INSERT guard 验证归属一致，不能仅依赖各自单列 FK。

R-TRG-06 — COMPLETED 语义不能仅由 CHECK 实现：写入 COMPLETED 前必须由受控 UoW 证明 unresolved_count=0、所有对象可靠分类，并在同一事务写入对应 recovery_completed 事件及 projection。若 DB 层无法查询规范分类集合，Host/Reducer 验证是必需条件，不能伪称 Trigger 已独立证明。

R-TRG-07 — BLOCKED / ABANDONED 不得产生 recovery_completed。ABANDONED 必须在同一 UoW 写入 MANUAL_DECISION_RECORDED observation、关联 Evidence 和 `execution.recovery_observation_recorded` 事件。

## 4. Capability Token 约束映射

物理字段（v3）：
`token_id`, `authorization_request_id`, `token_hash`, `token_state`, `task_digest`, `resource_digest`, `policy_version`, `issued_at_utc`, `expires_at_utc`, `consumed_at_utc`。

### 4.1 CHECK 与 FK

T-CHK-01 — token_state 只允许 `ISSUED`, `CONSUMED`, `EXPIRED`, `REVOKED`。

T-CHK-02 — consumed_at 组合：
- token_state = CONSUMED ⇒ consumed_at_utc IS NOT NULL
- token_state IN (ISSUED, EXPIRED, REVOKED) ⇒ consumed_at_utc IS NULL

T-CHK-03 — 时间顺序：建议要求 expires_at_utc > issued_at_utc。时间戳字符串必须采用统一 UTC RFC3339 固定格式；若仅使用 TEXT 字典序比较，格式必须先由规范保证。否则由 Host 解析比较，不可把字符串比较误当作时间校验。

T-FK-01 — token 的 authorization_request_id 必须引用唯一授权请求；token.task_digest 必须与该授权请求绑定的 task revision digest 一致。优先通过候选复合 UNIQUE/FK 表达；若需要额外列或触发器，必须先更新字段级目录并记录 DECISION_REQUIRED。

### 4.2 身份不可变 Trigger

T-TRG-01 — 下列字段创建后不可变：
`token_id`, `authorization_request_id`, `token_hash`, `task_digest`, `resource_digest`, `policy_version`, `issued_at_utc`, `expires_at_utc`。

T-TRG-02 — token 行禁止 DELETE。

T-TRG-03 — 仅允许以下状态迁移：
- ISSUED → CONSUMED
- ISSUED → EXPIRED
- ISSUED → REVOKED

T-TRG-04 — CONSUMED、EXPIRED、REVOKED 均为终态；禁止任何终态回退、互转、恢复、续期和二次消费。

T-TRG-05 — token_state 与 consumed_at_utc 必须在同一 UPDATE 中按合法组合变化。状态迁移 Trigger 应拒绝仅改时间、不改状态或仅改状态但违反 CHECK 的操作。

T-TRG-06 — REVOKED 只允许从已签发且未消费的 token 进入；授权请求在签发前取消/拒绝/到期，不得创建伪造 token 行来表达撤销。

T-TRG-07 — EXPIRED 只能由 Host 的到期判定流程产生；Trigger 不读取系统时钟，不擅自以 SQLite 当前时间代替 Host 的可信时间规则。数据库负责阻止非法边，不负责证明当前时间可信。

T-TRG-08 — token 消费 UPDATE 不得脱离对应 attempt、幂等键、五个审计事件、task projection 和 ledger head 的同一 SQLite UoW。单表 Trigger 不能证明跨表事务已经完整，必须由 EventStore/Transaction Coordinator 在事务提交边界保证，并用故障注入测试验证。

## 5. Authorization 与 Confirmation 约束映射

### 5.1 Authorization 状态

授权流程状态（来自 M2.7.2 / WP03）：
- R1/R2：ELIGIBLE → AWAITING_CONFIRMATION → CONFIRMED → TOKEN_ISSUED
- R3/R4：ELIGIBLE → AWAITING_CONFIRMATION → RISK_ACKNOWLEDGED → AWAITING_FINAL_CONFIRMATION → CONFIRMED → TOKEN_ISSUED
- R5：永久拒绝，不签发 token
- 凭证签发前取消：CANCELLED
- 请求阶段到期：EXPIRED，事件 payload 必须含 `expiration_stage=request`
- 已签发凭证撤销：仅 TOKEN_ISSUED → REVOKED
- 已签发凭证到期：token_state=EXPIRED，事件 payload 必须含 `expiration_stage=credential`

这些状态由 authorization events + authorization_state_projection 表达。不能将授权状态直接写入 task_state，也不能将 token_state 扩展为包含确认阶段的混合枚举。

### 5.2 Authorization projection

A-TRG-01 — projection 的授权状态只能由受控 reducer 更新；普通业务写入口不得任意设置 authorization_state。

A-TRG-02 — reducer 只允许符合权威事件状态机的迁移；R3/R4 必须完整经历风险确认和独立最终确认阶段。

A-TRG-03 — projection checkpoint 必须绑定 `last_event_id` 与 `last_sequence_no`，并验证事件属于相同 authorization_request。建议复合 FK/Trigger；完整事件组未提交时不得推进 checkpoint。

A-TRG-04 — TOKEN_ISSUED projection 必须有同一 authorization_request 对应的 ISSUED token；token 终态事实不得被 projection 覆盖。

A-TRG-05 — authorization projection 的删除仅允许在受控 rebuild/原子替换流程中发生；不得作为普通业务操作。

注意：当前字段级表结构只列出 projection 的状态字段，并未给出 reducer 写入身份/连接机制。若数据库无法区分 reducer 与普通连接，必须依赖 Host 数据访问层和事务协调器；不得声称 SQLite trigger 已完成调用者身份认证。

### 5.3 Confirmation 与风险快照绑定

C-TRG-01 — risk_notice_snapshots 的 `(risk_notice_snapshot_id, authorization_request_id)` 必须唯一。

C-TRG-02 — confirmation_views 对 `(source_risk_snapshot_id, authorization_request_id)` 建立复合 FK，确保来源快照属于同一授权请求。

C-TRG-03 — R3/R4 的 confirmation_view 必须 source_risk_snapshot_id 非 NULL；R1/R2 单次确认也必须绑定 Host 生成的确认视图，但不强行要求风险说明快照，除非对应契约明确要求。

C-TRG-04 — confirmation_views、risk_notice_snapshots 均禁止 UPDATE / DELETE。

C-TRG-05 — R3/R4 两次用户操作必须是分离的可信 UI 交互，challenge、ui_session、snapshot ID/digest、最终 confirmation view ID/digest 均按 M2.7.3 事件契约绑定。SQLite FK 只能证明行关联，不能证明用户真实阅读、点击或 UI 可信。

## 6. Token 消费原子事务约束

消费事务必须在单一 SQLite transaction 中完成：
1. token 状态/到期/绑定验证；
2. token ISSUED → CONSUMED；
3. 创建 execution_attempt；
4. 唯一占用 idempotency key；
5. 按固定顺序追加五个 audit events：
   - execution.attempt_created
   - execution.idempotency_key_assigned
   - execution.start_requested
   - authorization.consumed
   - task.state_changed
6. 更新对应 projections；
7. 更新 audit ledger head / sequence metadata。

`task.state_changed.causing_event_id` 必须指向同事务的 `execution.start_requested.event_id`。事件、token、attempt、幂等键、projection、ledger head 任一写入失败，整个事务回滚。事务提交前不得启动外部进程或产生副作用。提交结果不确定时，按 Recovery 契约核查全部关联记录，不得盲目重放或恢复 token。

数据库级约束的能力边界：
- UNIQUE/FK/CHECK/Trigger 可防止重复消费、非法状态边、错误归属和字段组合。
- SQLite 单个行 Trigger 不能独立证明完整五事件组、hash chain 正确、事件 payload 符合 Registry、用户 UI 交互真实或进程尚未启动。
- 上述跨表/外部事实必须由 Transaction Coordinator、EventStore、Host 和 Recovery 共同保证，并以 runtime/fault-injection tests 验证。

## 7. 建议 Trigger Catalog（名称为提案）

以下名称是候选稳定名称，尚未登记为最终 authoritative catalog；错误文本/错误码未有来源的部分明确保持待决，不虚构既有契约。

| Candidate ID | 表 | 操作 | 目的 | Migration |
|---|---|---|---|---|
| WP02_TRG_RECOVERY_IDENTITY_IMMUTABLE | recovery_sessions | BEFORE UPDATE | identity/start fields 不可变 | v5 |
| WP02_TRG_RECOVERY_STATUS_TRANSITION | recovery_sessions | BEFORE UPDATE | 合法状态边与终态保护 | v5 |
| WP02_TRG_RECOVERY_DELETE_FORBIDDEN | recovery_sessions | BEFORE DELETE | 禁止删除 | v5 |
| WP02_TRG_RECOVERY_OBSERVATION_UPDATE_FORBIDDEN | recovery_observations | BEFORE UPDATE | observation 不可变 | v5 |
| WP02_TRG_RECOVERY_OBSERVATION_DELETE_FORBIDDEN | recovery_observations | BEFORE DELETE | observation 不可删除 | v5 |
| WP02_TRG_TOKEN_IDENTITY_IMMUTABLE | capability_tokens | BEFORE UPDATE | token 身份字段不可变 | v3 |
| WP02_TRG_TOKEN_STATE_TRANSITION | capability_tokens | BEFORE UPDATE | 只允许 ISSUED 出边 | v3 |
| WP02_TRG_TOKEN_DELETE_FORBIDDEN | capability_tokens | BEFORE DELETE | 禁止删除 | v3 |
| WP02_TRG_AUTH_PROJECTION_GUARD | authorization_state_projection | BEFORE INSERT/UPDATE | 受控状态/checkpoint 更新 | v5 |
| WP02_TRG_CONFIRMATION_SNAPSHOT_BINDING | confirmation_views | BEFORE INSERT | 同 auth snapshot 与风险级别要求 | v3 |

不建议为了减少 trigger 数量，把所有规则堆进一个难以审计的通用 Trigger。最终 Trigger 名称、安装版本、SQL digest、错误标识必须进入唯一 catalog 与 schema fingerprint。

## 8. Runtime Test Matrix（SQLite 3.37.0，尚未执行）

所有测试使用隔离临时 DB；不得连接用户活动 DB，不得启用 Executor、Dispatcher 或外部进程。每项记录 SQL、输入、预期结果、实际结果、sqlite_version()、foreign_keys 状态和事务回滚后数据库快照。

| Test ID | 正向/反向场景 | 预期 |
|---|---|---|
| RAT-001 | 精确 SQLite 版本检查 | runtime 必须为 3.37.0 |
| RAT-002 | Recovery 六种 status 值 | allowlist 全通过，未知值拒绝 |
| RAT-003 | Recovery 六种 trigger 值 | allowlist 全通过，额外值拒绝 |
| RAT-004 | Recovery active status + 两个 NULL | 通过 |
| RAT-005 | COMPLETED + completed_at/digest 非 NULL | CHECK 通过；无 completed 事件/ unresolved_count 非零时 UoW 拒绝 |
| RAT-006 | COMPLETED 缺时间或摘要 | 拒绝 |
| RAT-007 | BLOCKED/ABANDONED 伪装 COMPLETED 或写 digest | 拒绝 |
| RAT-008 | Recovery 合法状态迁移 | 按最终权威边通过 |
| RAT-009 | Recovery 非法跳转、终态回退/互转 | 拒绝 |
| RAT-010 | 修改 Recovery identity/start 字段 | 拒绝 |
| RAT-011 | 删除 Recovery session / observation | 拒绝 |
| RAT-012 | Recovery observation 跨 task attempt/evidence | 拒绝 |
| RAT-013 | Token 四种状态及 consumed_at 组合矩阵 | 仅合法组合通过 |
| RAT-014 | Token ISSUED→CONSUMED | 通过，且 consumed_at 同次更新非 NULL |
| RAT-015 | Token ISSUED→EXPIRED / REVOKED | 通过，consumed_at 保持 NULL |
| RAT-016 | Token 任意终态回退或互转 | 拒绝 |
| RAT-017 | 修改 token 任一身份字段 | 拒绝 |
| RAT-018 | 删除 token | 拒绝 |
| RAT-019 | Token authorization/task digest 错误绑定 | 拒绝 |
| RAT-020 | R3/R4 confirmation 缺 snapshot | 拒绝 |
| RAT-021 | confirmation 引用另一 authorization 的 snapshot | 复合 FK 拒绝 |
| RAT-022 | R1/R2 单确认视图绑定 | 通过；缺少确认视图由业务 UoW 拒绝 |
| RAT-023 | R3/R4 未完成两阶段却签发 token | Reducer/UoW 拒绝 |
| RAT-024 | R5 签发 token | Reducer/UoW 拒绝 |
| RAT-025 | 五事件顺序正确且所有写入同事务 | 全部提交 |
| RAT-026 | 五事件任一事件/Projection/head 写入失败 | 全部 rollback，无残留 token consumed/attempt/idempotency |
| RAT-027 | 并发双重消费同一 token | 恰好一个事务成功 |
| RAT-028 | commit outcome uncertain | Recovery 核查，不自动重放/恢复 token |
| RAT-029 | 外部进程启动发生在 DB commit 前 | Host 层测试必须证明不会发生 |
| RAT-030 | SQLite FK/integrity check | `foreign_key_check` 与 `integrity_check` 均通过 |

测试 RAT-005、023–030 不可只靠 SQL 单元测试；必须包含 Transaction Coordinator/Host 集成故障注入测试。RAT-001 必须记录实际 SQLite runtime 版本，不能用开发机默认 sqlite3 版本代替目标运行时。

## 9. 待决事项与建议收敛顺序

| Decision ID | 待决事项 | 推荐处理 |
|---|---|---|
| RAT-DEC-01 | Recovery ABANDONED 的 completed_at_utc 精确定义与 NULL 组合 | 回读 M2.9.7 全文状态表后冻结；不自行猜测 |
| RAT-DEC-02 | Recovery 状态迁移图是否严格为本文件 §3.2 所列边 | 对照 M2.9.7 状态迁移表逐边核验 |
| RAT-DEC-03 | Trigger 稳定错误码/错误文本 | 统一建立 WP02 错误标识目录；没有来源的标为 proposed |
| RAT-DEC-04 | Authorization projection 的 reducer 写入边界 | 由 WP03 UoW/Reducer 契约定义，禁止普通写路径 |
| RAT-DEC-05 | R3/R4 风险等级在 SQL 中的精确字面值 | 从权威风险等级枚举读取，不按自然语言猜值 |
| RAT-DEC-06 | 复合 FK 的列序、父级 UNIQUE 和 ON DELETE/UPDATE 行为 | 合并进 DDL-DEC-04/07 后统一核验 |
| RAT-DEC-07 | EXPIRED token 的唯一产生路径及到期时间判定 | Host trusted-time 规则负责；DB 只约束状态边 |
| RAT-DEC-08 | Token 消费五事件原子事务故障注入 | 纳入 WP03 Transaction Coordinator 集成验收 |

## 10. 实施状态

本文件完成 Recovery、Authorization、Confirmation、Capability Token 的语义到候选 SQL 约束映射和测试矩阵。

本轮没有：
- 创建或修改任何 Migration SQL；
- 修改 B-01 SQL、Manifest 或 runtime；
- 更改 `execution_enabled=false` 或任何 Executor disabled 安全状态；
- 执行 SQLite 3.37.0 runtime tests；
- 宣称 Trigger、CHECK 或复合 FK 已在数据库中安装；
- 将本文 proposed 项目视为已批准技术决定。

进入正式 DDL 前仍需完成：Recovery 迁移边/ABANDONED 组合最终核验、风险等级字面值核对、复合 FK 精确列与 NULL 组合、Trigger catalog/error identifier、SQLite 3.37.0 实测，以及项目技术基线接受。
