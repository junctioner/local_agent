# WP02 DDL Decision Source Traceability — WP03 Contract Reconciliation

- 工作包：WP02 E1 / B-02
- 状态：`SOURCE_TRACEABILITY_COMPLETE_FOR_REVIEW` / `DDL_BASELINE_NOT_YET_ACCEPTED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 本文目的：将 DDL-DEC-05 至 DDL-DEC-11 中依赖 WP03 / 授权 / Recovery 上位设计的语义，追溯到当前分支可读取的权威来源。
- 主要来源：
  - `docs/M2.7.2-HUMAN-AUTHORIZATION-DESIGN.md`
  - `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
  - `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
  - `docs/M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md`
  - `docs/M2.10.1-AUTHORITATIVE-CONTRACT-CLOSURE-DESIGN.md`
  - `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`

## 1. 关键结论

本轮查明：此前 DDL Decisions Closure Register 将 DDL-DEC-06、08、11 全部标记为等待 WP03 契约，表述过于保守。相关上位设计实际已经定义了 Recovery session 状态、Recovery trigger、分类结果、Capability Token 状态机、R3/R4 确认路径、Genesis 与 Hash Profile。WP02 不应再自行发明这些值。

但“上位语义已定义”不等于“WP02 SQL 已批准/实现/测试”。下列内容仍需做字段级映射、SQLite 3.37.0 测试和 WP02 设计基线接受。

## 2. DDL-DEC-06 — Recovery 状态字面值与字段组合

### 2.1 权威 Recovery Session 状态

来源：`M2.9.7 §3.1`

`recovery_sessions.status` 的允许值是：
- `CREATED`
- `SCANNING`
- `CLASSIFYING`
- `COMPLETED`
- `BLOCKED`
- `ABANDONED`

语义约束：
- COMPLETED 表示本次扫描范围内所有对象已可靠分类且 `unresolved_count=0`，不表示任务成功。
- 若仍存在 UNKNOWN / RECOVERY_REQUIRED 对象，不得标记 COMPLETED。
- BLOCKED 由数据库、审计、Schema、权限或关键证据问题导致；只能由新恢复会话处理。
- ABANDONED 必须是操作者明确结束核查，仍保留未决项；不得伪装 COMPLETED。
- ABANDONED 必须在同一 UoW 写入 `MANUAL_DECISION_RECORDED` observation、关联 Evidence，并追加 `execution.recovery_observation_recorded`；不得追加 `recovery_completed`。

### 2.2 Recovery trigger allowlist

来源：`M2.9.7 §3.2`，并明确与 `M2.9.6 v1 Enum Catalog` 对齐：
- `host_startup`
- `session_restart`
- `commit_uncertain`
- `integrity_check_failure`
- `manual_request`
- `unknown_attempt`

`DATABASE_RESTORE`、`LATE_EVIDENCE`、`MAINTENANCE` 不属于 trigger 枚举；分别通过观察类型/原因字段表达，不得加入 trigger allowlist。

### 2.3 Recovery classification 与边界

来源：`M2.9.7 §5.1–§5.3`；`M2.10.1 §3` 对两项关键分类进一步统一。

允许的分类值：
- `CONFIRMED_NO_ATTEMPT`
- `START_FAILURE_CONFIRMED`
- `PROCESS_RUNNING_CONFIRMED`
- `PROCESS_STOPPED_CONFIRMED`
- `COMPLETION_CONFIRMED`
- `FAILURE_CONFIRMED`
- `PARTIAL_EFFECTS_CONFIRMED`
- `RESULT_UNVERIFIED`
- `EVIDENCE_CONFLICT`
- `AUDIT_OR_DATABASE_BLOCKED`
- `INSUFFICIENT_EVIDENCE`

必须保持以下判定：
- `CONFIRMED_NO_ATTEMPT`：五事件消费事务确认未提交，且 attempt/idempotency 记录不存在；没有 attempt 可以结案。
- 五事件事务已提交但尚无 `execution.started` 或 `execution.start_failed`：仍为 UNKNOWN / RECOVERY_REQUIRED，不能推断未启动。
- `START_FAILURE_CONFIRMED`：存在有效 `execution.start_failed` 和 Host launch Evidence；attempt/task 已按事件投影为 FAILED，恢复只核验，不重写。
- PID NOT_FOUND、权限拒绝、进程枚举失败、Host 崩溃或没有结果文件均不能单独证明未启动或已停止。
- 不自动重试、不消费新 token、不恢复已消费 token。

### 2.4 字段组合决议映射

`M2.9.2` 只定义 `recovery_sessions` 的字段：
`recovery_session_id, host_session_id, trigger, status, started_at_utc, completed_at_utc, classification_digest`。

`M2.9.7 §3.3` 要求这些字段按上述状态与规范格式写入；`M2.9.7 §3.1` 明确：
- `COMPLETED` 才允许写入完成时间和分类摘要；
- 非 COMPLETED 状态不得被误写为已完成；
- `BLOCKED` / `ABANDONED` 不可冒充完成。

**WP02 推荐物理约束**：CHECK 固定 status/trigger allowlist；对 `completed_at_utc` 与 `classification_digest` 使用显式组合 CHECK，只有 COMPLETED 可具有两者；其他状态两者均 NULL。状态迁移边由 Trigger 或应用状态机强制，迁移边必须与 M2.9.7 状态表一致。若 M2.9.7 对 BLOCKED 记录最终摘要存在未定义之处，不得擅自放宽为 COMPLETED 语义，须补充上位设计澄清。

状态：`SOURCE_EXPLICIT`；字段组合 SQL 与合法边 Trigger 仍需 SQLite 3.37.0 测试。

## 3. DDL-DEC-08 — Capability Token 状态迁移

### 3.1 Token row 状态

来源：`M2.9.2 §4.5`：
- `ISSUED`
- `CONSUMED`
- `EXPIRED`
- `REVOKED`

并已定义 CHECK：
- CONSUMED 时 `consumed_at_utc IS NOT NULL`；
- 其他状态 `consumed_at_utc IS NULL`。

### 3.2 状态迁移权威来源

来源：`M2.7.2 §4.1–§4.2、§7.3`；`M2.9.6 §7.2`；`M2.10.1 §3`。

Token 自身状态机：
- `ISSUED → CONSUMED`
- `ISSUED → EXPIRED`
- `ISSUED → REVOKED`
- `CONSUMED`、`EXPIRED`、`REVOKED` 均为终态。
- 不允许终态回退、恢复、续期或二次消费。
- REVOKED 只允许从已签发且尚未消费的 token 进入。
- Host session restart 使未消费 token 失效，必须撤销并记录 `authorization.revoked`；不能恢复 token。
- 已消费 token 保持 CONSUMED，即使后续 start_failed 或 Recovery 也不能恢复。

### 3.3 原子消费契约

来源：`M2.7.2 §7.3`、`M2.9.6 §7.2`、`M2.10.8 §4.4 / §7`：
一个 SQLite UoW 必须原子完成：
1. token 状态检查与消费；
2. execution_attempt 创建；
3. idempotency key 唯一占用；
4. 五个事件按固定顺序写入：
   - `execution.attempt_created`
   - `execution.idempotency_key_assigned`
   - `execution.start_requested`
   - `authorization.consumed`
   - `task.state_changed`
5. 对应 Projection 更新与链头 metadata 更新。

全部提交或全部回滚；不确定提交保持 UNKNOWN，不盲目重放。

**WP02 推荐物理实现**：身份字段不可变；DELETE 禁止；仅 token_state/consumed_at_utc 可受状态机控制更新；状态迁移 Trigger 使用上述三条允许边；消费事务与 attempt/task/authorization 同一 task 绑定约束须结合复合 FK/Trigger 落地。

状态：`SOURCE_EXPLICIT`。之前登记表“等待 WP03 状态机”需更正为“上位契约已定义，等待 WP02 SQL 映射与 runtime 验证”。

## 4. DDL-DEC-07 — R3/R4 Confirmation 与风险快照

来源：`M2.7.2 §3、§4`；`M2.9.2 §4.4`；`M2.9.6 §事件目录 authorization.confirmed / authorization.risk_acknowledged`。

### 4.1 风险等级与确认级别

- 风险等级固定使用 R0、R1、R2、R3、R4、R5。
- R3/R4 必须先风险提示，再第二次独立人工确认。
- 授权凭证中的 `confirmation_level` 使用 `single` / `double`；R1/R2 对应 single，R3/R4 对应 double。
- R5 禁止，不进入确认路径、不签发 token。

### 4.2 授权状态路径

来源：`M2.7.2 §4.1–§4.2`：
- R1/R2：`ELIGIBLE → AWAITING_CONFIRMATION → CONFIRMED → TOKEN_ISSUED`。
- R3/R4：`ELIGIBLE → AWAITING_CONFIRMATION → RISK_ACKNOWLEDGED → AWAITING_FINAL_CONFIRMATION → CONFIRMED → TOKEN_ISSUED`。
- TOKEN_ISSUED 可进入 CONSUMED / EXPIRED / REVOKED；DENIED、CANCELLED、EXPIRED、REVOKED、CONSUMED 按各自终态规则处理。
- 两次确认必须是分离的用户操作，不可由一次点击或自动化交互替代。

### 4.3 同授权快照绑定

M2.9.2 已规定 R3/R4 最终 confirmation view 必须引用同一 authorization request 的 risk snapshot；M2.9.6 事件语义还要求同一 task/auth_request/challenge/ui_session 及同一不可变快照，且事件记录 snapshot/view ID 与 digest。

**WP02 推荐物理实现**：
- 在 risk_notice_snapshots 增加可引用的复合唯一父键 `(authorization_request_id, risk_notice_snapshot_id)`；
- confirmation_views 以 `(authorization_request_id, source_risk_snapshot_id)` 复合 FK 绑定同授权风险快照；
- source_risk_snapshot_id 可空仅对不需要 R3/R4 风险快照的确认视图合法；R3/R4 必须非空；
- challenge_id 同一性若无法通过复合键覆盖，应通过 INSERT guard 检查。
- 不能仅依赖两个独立单列 FK，因为那不能保证风险快照属于同一授权请求。

状态：`SOURCE_EXPLICIT`；SQL 复合键/NULL 组合仍需 WP02 定稿。

## 5. DDL-DEC-11 — Genesis / Hash Profile / Ledger Initialization

来源：`M2.9.6 §5.2–§5.3`；`M2.10.8 §1、§4、§5`；M2.10.8 设计退出审查。

### 5.1 固定 Genesis

- `genesis_version=clea-audit-genesis-v1`
- Genesis hash = SHA-256(UTF-8(`CLEA-AUDIT-GENESIS-V1`))
- 固定值：`6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`
- 空账本：`last_event_sequence=0`、`last_event_hash=genesis hash`
- 第一条事件 sequence_no=1，previous_event_hash=Genesis hash。
- Genesis 在同一安装账本生命周期内固定；普通 migration 不得重置/替换。
- 不得复用 B-01 的 zero hash、SYSTEM_GENESIS 或 B-01 domain separator。

### 5.2 Hash Profile 与哈希算法

- Canonicalization：RFC 8785 / JCS，版本 `clea-event-jcs-v1`。
- Hash profile：`clea-event-hash-v1`。
- 算法：SHA-256 + length framing。
- Domain separator UTF-8 `CLEA-AUDIT-EVENT-HASH-V1` 后附 0x00（25 bytes）。
- frame(x) = 8-byte unsigned big-endian length prefix || x。
- hash = SHA256(frame(domain_separator) || frame(canonical_event_utf8) || frame(previous_hash_bytes))。
- 固定事件向量：canonical_event UTF-8 894 bytes；event hash `529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5`。
- `hash_profile_ranges` 不新建表/列，以 `installation_metadata` 追加式 key/value 表示；key 前缀 `audit_hash_profile_range:` + 19 位零填充 start_sequence；value 仅含 start_sequence、canonicalization_version、hash_algorithm_version。
- profile range 只允许 INSERT；不得 UPDATE/DELETE。未来升级从 last_event_sequence+1 开始插入新 range；不得回写旧 profile。

### 5.3 初始化原子性

WP03 明确 ledger append、transaction group、metadata head 与 projection 更新必须在一个 UoW 中原子提交；Genesis/profile metadata 由受控初始化写入并与 Host 常量核对。WP02 Fresh Init 应在单一 migration/init transaction 内建立空账本元数据和初始 profile，失败整体 rollback，重复初始化拒绝，不得生成虚构历史业务事件。

状态：`SOURCE_EXPLICIT`。WP02 仍须将这些规则落实到 migration/init transaction 与固定向量测试。

## 6. 其它 DDL 决议的本轮状态

| 决议 | 来源核对结论 | 剩余工作 |
|---|---|---|
| DDL-DEC-01 | M2.9.2 定义表/引用；跨版本引用的真实可行性仍无运行时证据 | SQLite 3.37.0 运行时测试 |
| DDL-DEC-02 | M2.9.2 v1–v6 职责与 22 表目标清单可追溯 | 对照字段级规范冻结唯一版本归属 |
| DDL-DEC-03 | M2.9.2 明确 audit ledger append-only 与其他不可变要求；WP03 明确 API/Trigger 防护 | 完整 trigger inventory、稳定错误码需汇总 |
| DDL-DEC-04 | M2.9.2 提供基础 FK；WP03 要求关联记录同 task、基础记录先于事件 | 完整复合键矩阵与 NULL 组合 |
| DDL-DEC-05 | M2.9.6/WP03 明确 projection 为派生状态、event id/sequence checkpoint；不补造基础记录 | 将每个 projection 映射到可表达的复合 FK/guard |
| DDL-DEC-09 | M2.10.1 明确 results v6 条件 attempt guard | 确定单一 UPDATE trigger 与安装/替换事务测试 |
| DDL-DEC-10 | M2.9.2 要求索引由查询计划证明有用 | 真实 EXPLAIN QUERY PLAN |
| DDL-DEC-12 | M2.9.2 Migration checksum 字段明确；runtime fingerprint 算法需与 runner 核对 | 检查现有 runner 算法与固定向量 |

## 7. 对原 Closure Register 的更正

原 `B-02-WP02-DDL-DECISIONS-CLOSURE-REGISTER.md` 中：
- DDL-DEC-06 “BLOCKED_ON_WP03_CONTRACT”应改为“SOURCE_EXPLICIT；Recovery 字面值已定义，WP02 SQL 映射/测试待完成”；
- DDL-DEC-08 “BLOCKED_ON_WP03_CONTRACT”应改为“SOURCE_EXPLICIT；Token 状态机已定义，WP02 Trigger/事务测试待完成”；
- DDL-DEC-07 的 R3/R4 与 single/double 确认级别已定义，不再属于缺少上位业务语义；
- DDL-DEC-11 Genesis/Hash Profile 固定值已定义，不再等待 WP03 决定；仍需 WP02 Fresh Init 原子化实现和测试。
- 不将上述“来源明确”误报为 WP02 DDL 已批准、Migration 已实现或 SQLite 运行时已通过。

## 8. 本轮实施边界

本轮只完成权威来源追溯与 SQL 映射建议：
- 未生成/修改 v1–v6 Migration SQL 或 Manifest；
- 未修改 B-01 DDL、Manifest、Runner 或 runtime；
- 未运行 SQLite 3.37.0 runtime tests；
- 未连接用户数据库、未创建/消费 token/attempt、未启动 Executor；
- 不解除 WP02 E1 / B-02 实施门禁。

全局安全基线保持：`execution_enabled=false`，所有 Executor disabled。

## 9. 下一步

下一步不再重复抽象讨论状态机。应将本文件的权威枚举/边逐项映射到字段级 DDL：生成 Recovery、Token、Authorization、Confirmation 的精确 CHECK/Trigger 规格与测试矩阵；随后再处理复合 FK 与 NULL 组合矩阵。
