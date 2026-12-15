# WP02 Schema Gap 01–09 Closure Specification

- 工作包：WP02 E1 / B-02 B02-R09、B02-R10 的 Schema 约束细化
- 状态：`DESIGN_PROPOSAL / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 上位文档：
  - `B-02-SQLITE-UNIFIED-SCHEMA-AND-MIGRATION-STRATEGY.md`
  - `B-02-WP02-V1-V6-SCHEMA-CATALOG-AND-MIGRATION-MATRIX.md`
- 权威输入：`M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`、`M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`、`M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`、`M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- 本文性质：设计闭合提案和验收规范；不是已批准 DDL、Migration SQL、SQLite 运行时测试报告或 WP02 E1 验收记录

## 1. 目的、边界与判定规则

本文关闭 Schema Catalog 中 SCHEMA-GAP-01 至 SCHEMA-GAP-09 的设计表达缺口。目标是让后续逐字段 DDL specification 可以直接落地，不需要在写 SQL 时重新猜测跨版本外键、触发器执行顺序或状态语义。

状态含义：

| 标记 | 含义 |
|---|---|
| SOURCE-EXPLICIT | 权威来源已经明确的结构或行为 |
| PROPOSED | 本文给出的推荐实现方向，尚未成为正式项目决定 |
| DECISION-REQUIRED | 需要项目基线明确接受或调整 |
| RUNTIME-REQUIRED | 必须在 SQLite 3.37.0 实际运行验证，静态审查不能替代 |
| IMPLEMENTATION-BLOCKED | 不得据此开始正式 Migration/运行时代码实现 |

本文不变更 22 张表的既有字段，不添加未经来源授权的业务字段、事件类型、状态枚举或错误码。需要新增复合唯一键、复合外键或触发器时，均作为目标 DDL 的约束补充提案，不代表仓库中已经存在。

## 2. GAP-01 — v1 子表引用 v4 才创建的 execution_attempts

### 2.1 已知事实

- `results` 和 `evidence` 在 M2.9.2 v1 基础 Schema 中创建。
- 两表的 `execution_attempt_id` 外键引用 `execution_attempts(execution_attempt_id)`。
- `execution_attempts` 直到 v4 才创建。
- v1/v2 阶段没有可供规范业务写入的完整 Audit Ledger/Attempt 消费路径；v2 的 legacy results 是只读快照，不得伪造规范 result/attempt。
- M2.10.7 要求 SQLite 外键启用，并要求 v6 前置扫描与结果绑定 guard；不能通过关闭 foreign_keys 绕过缺口。

### 2.2 推荐策略

**保留 M2.9.2 对象归属：v1 创建 results/evidence；v4 创建 execution_attempts；不为了解决建表先后而把 results/evidence 私自移版。**

DDL 应允许在 v1 创建引用尚不存在父表的子表定义；v4 创建父表后，后续连接继续启用 `PRAGMA foreign_keys=ON`。但“SQLite 允许创建该 DDL”不等于“父表缺失期间的所有 DML 都可用”，也不等于外键关系已经通过运行时验证。

运行时安全规则：

1. Fresh Init 必须按 v1→v6 连续完成，最终 v6 postflight 通过前不开放业务写服务。
2. v1–v3 不允许写入规范 `results` 或 `evidence`；legacy results 只能进入隔离的只读快照表，不得插入规范 results。
3. v4 创建 `execution_attempts` 后，执行结构核验和 `PRAGMA foreign_key_check`。
4. v4 之后的规范结果写入仍须遵守来源规则；v6 再增加跨表 same-task guard。
5. 任一版本在父表不存在时出现规范子表写入需求，视为版本/调用顺序错误并 fail closed，不允许临时关闭 FK。
6. 对 `evidence.execution_attempt_id` 同样适用上述限制。

### 2.3 SQLite 3.37.0 必测矩阵

必须在精确 SQLite 3.37.0 runtime、临时隔离数据库中执行以下用例，并保存 SQLite 版本、完整 SQL、结果、错误文本和数据库最终状态：

| ID | 场景 | 预期判定 |
|---|---|---|
| G01-T01 | `foreign_keys=ON`，先创建 results/evidence 子表，父表不存在 | CREATE TABLE 是否成功必须实测 |
| G01-T02 | 父表不存在时，对 attempt FK 为 NULL 的 mock result 插入 | 行为必须实测；产品路径仍禁止 v1–v3 规范 result 写入 |
| G01-T03 | 父表不存在时，对非 NULL attempt ID 插入 | 必须拒绝；记录 SQLite 实际错误 |
| G01-T04 | 创建 execution_attempts 父表后，插入合法 attempt，再插入引用它的 result/evidence | 必须成功 |
| G01-T05 | 父表创建后，插入不存在的 attempt ID | 必须被 FK 拒绝 |
| G01-T06 | v1→v4 后运行 `PRAGMA foreign_key_check` | 不得存在违规记录 |
| G01-T07 | v1–v3 禁止规范 result/evidence 写入的 Host 写入门禁 | 单元/集成测试拒绝所有写入入口 |
| G01-T08 | 子表先建、父表后建的完整迁移在事务中途失败 | rollback 后不得留下半迁移结构或 ledger 记录 |

不得以其他 SQLite 版本、Python bundled SQLite 版本或静态 SQL parser 的结果替代 3.37.0 验收。当前尚未执行以上测试。

**状态：** 版本归属推荐已明确；SQLite 3.37.0 运行时行为仍为 RUNTIME-REQUIRED。

## 3. GAP-02 — 固定 22 张表与 v1–v6 版本归属

### 3.1 目标表清单

以下 22 张表为当前 M2.9.2 目标物理 Schema Catalog，不包含 B-01 独有的 ingress_receipts/artifacts/deliveries 范围决议：

| Migration | 表名 | 归属说明 |
|---|---|---|
| v1 | schema_migrations | migration ledger |
| v1 | installation_metadata | key/value 安装与 audit head metadata |
| v1 | tasks | task 当前 revision 锚点 |
| v1 | task_revisions | 不可变请求版本 |
| v1 | task_conflicts | 冲突事实 |
| v1 | results | 不可变原始结果记录；attempt 父表在 v4 建立 |
| v1 | evidence | 不可变证据元数据；attempt 父表在 v4 建立 |
| v2 | 无新增规范领域表 | legacy TaskStore 导入、快照与只读保护 |
| v3 | authorization_requests | 授权请求基础记录 |
| v3 | risk_notice_snapshots | 风险说明快照 |
| v3 | confirmation_views | 确认视图快照 |
| v3 | capability_tokens | 一次性凭证基础记录 |
| v4 | execution_attempts | attempt identity |
| v4 | idempotency_keys | 幂等键 |
| v4 | audit_transactions | 事件事务组 |
| v4 | audit_events | 唯一权威审计事件 |
| v5 | task_state_projection | task 投影 |
| v5 | authorization_state_projection | authorization 投影 |
| v5 | attempt_state_projection | attempt 投影 |
| v5 | result_state_projection | result 投影 |
| v5 | evidence_state_projection | evidence 投影 |
| v5 | recovery_sessions | 恢复核查会话 |
| v5 | recovery_observations | 恢复观察记录 |
| v6 | 无新增表 | results attempt binding guards 与 postflight |

### 3.2 版本摘要冲突处理

M2.10.7 的 v3–v5 摘要没有逐表重列 v1 已创建的 results/evidence；该摘要不能解释为删除、重建或迁移这两张表。以 M2.9.2 §4 的完整 DDL 和 §6.3 的版本分配作为对象字段/归属基准，以 M2.10.7 §7 的版本职责作为 Migration 行为补充。

因此：
- v1 创建 results/evidence；
- v4 只创建 execution_attempts 等 v4 对象，不重复创建 results/evidence；
- v6 只增加结果绑定/不可变保护的最终 guard，不重新定义 results 表；
- v2 可以创建 legacy snapshot 表和保护触发器，但不增加 22 张规范表之一。

### 3.3 版本依赖与 Postflight

每个 Migration 必须声明前置版本和完成条件。至少：

- v1 postflight：7 张 v1 表存在；外键声明与 Catalog 相符；legacy 识别状态明确。
- v2 postflight：legacy 导入/快照核验报告完整；重复导入策略明确；legacy 快照只读。
- v3 postflight：4 张授权相关表存在；快照与 token 约束核验通过。
- v4 postflight：4 张 attempt/idempotency/audit 表存在；ledger/head/genesis metadata 初始化边界按 WP03 联合契约执行。
- v5 postflight：5 张 Projection 与 2 张 Recovery 表存在；projection 初始状态与事件来源规则一致。
- v6 postflight：结果 guard 集完整、trigger SQL fingerprint 匹配、正负向 SAVEPOINT 测试完成且无测试行残留。

**状态：** 推荐的 22 表归属与 v1–v6 职责已列明；仍须作为 WP02 Schema 基线决议接受，不能由本文件自动视为批准。

## 4. GAP-03 — 不可变表的完整 UPDATE/DELETE 保护

### 4.1 不可变对象目录

下列表按 M2.9.2 语义属于 append-only/immutable 记录。除 audit ledger 两表外，M2.9.2 要求在创建该类业务记录的 Migration 中安装 UPDATE/DELETE 拒绝触发器：

| 表 | 创建 Migration | 保护要求 | 触发器命名建议 |
|---|---|---|---|
| task_revisions | v1 | UPDATE、DELETE 均拒绝 | task_revisions_no_update / task_revisions_no_delete |
| task_conflicts | v1 | UPDATE、DELETE 均拒绝 | task_conflicts_no_update / task_conflicts_no_delete |
| results | v1；v6 统一最终 UPDATE guard | UPDATE、DELETE 均拒绝 | v1 暂定 results_no_update / results_no_delete；v6 按 GAP-09 替换 UPDATE guard |
| evidence | v1 | UPDATE、DELETE 均拒绝 | evidence_no_update / evidence_no_delete |
| risk_notice_snapshots | v3 | UPDATE、DELETE 均拒绝 | risk_notice_snapshots_no_update / risk_notice_snapshots_no_delete |
| confirmation_views | v3 | UPDATE、DELETE 均拒绝 | confirmation_views_no_update / confirmation_views_no_delete |
| audit_transactions | v4 | UPDATE、DELETE 均拒绝 | audit_transactions_no_update / audit_transactions_no_delete |
| audit_events | v4 | UPDATE、DELETE 均拒绝 | audit_events_no_update / audit_events_no_delete |
| recovery_observations | v5 | UPDATE、DELETE 均拒绝 | recovery_observations_no_update / recovery_observations_no_delete |
| legacy snapshot tables | v2 | UPDATE、DELETE 均拒绝 | 按实际 legacy 表名逐一命名 |

命名为 PROPOSED；最终名称、SQL 摘要、错误原因字符串必须进入 schema fingerprint/manifest。不可变保护不应只依赖 Repository API。

### 4.2 统一行为

- 采用 BEFORE UPDATE 与 BEFORE DELETE 触发器；任何列更新均拒绝，不提供“管理员例外”或隐藏绕过开关。
- 使用 `RAISE(ABORT, '<stable_reason>')`；错误字符串必须固定、可测试、不可依赖 SQLite 自动生成的文本。
- 不在 trigger 内修改原始记录、写 correction event 或执行自动修复。
- 业务更正通过追加新事实/规范事件完成；原记录保持不变。
- 触发器本身也必须纳入目标 fingerprint、Manifest 和 Migration checksum。
- 通过 SAVEPOINT 进行 UPDATE/DELETE 正负向测试，验证失败语句不会改变目标行，也不会影响同一事务中其他可回滚工作。

### 4.3 特别排除

- `capability_tokens` 不是完全不可变表：其 identity 字段不可变，但状态字段存在受控迁移，详见 GAP-08。
- `recovery_sessions` 需要受控状态更新，不得套用全表 no-update trigger；`recovery_observations` 才是 append-only。
- 五类 Projection 是可重建读模型，不适用业务事实表的永久不可变规则；其更新应由 reducer/受控写路径执行，并受 GAP-05 检查点约束。

**状态：** 不可变表范围来自来源；触发器命名和最终稳定错误码仍为 PROPOSED / DECISION_REQUIRED。

## 5. GAP-04 — 跨表同 Task / Revision / Authorization / Attempt 约束

### 5.1 总原则

单列外键只能证明“引用对象存在”，不能证明多个关联列指向同一个业务上下文。目标 Schema 应优先使用复合 UNIQUE + 复合 FOREIGN KEY 表达身份一致性；只有无法由现有列表达的事件 payload 关联才由明确的 reducer/trigger/application invariant 补足。

所有复合 FK 必须使用真实父表唯一键；SQLite 3.37.0 必须实测创建、插入、更新、删除行为。不能仅凭 ORM 或静态 DDL 检查判定约束有效。

### 5.2 关系约束提案

| 子表关系 | 必须成立的不变量 | 推荐数据库表达 | 状态 |
|---|---|---|---|
| tasks.current_revision → task_revisions | revision 必须属于同一 task | 保留现有复合 FK `(task_id,current_revision)` | SOURCE-EXPLICIT |
| task_revisions → tasks | revision 的 task 锚点存在 | 保留现有 FK；与 tasks/revision 的 deferred 建立事务相容 | SOURCE-EXPLICIT |
| authorization_requests → task_revisions | task_id + request_revision 属于同一 revision；task_digest 等于 revision digest | 复合 FK `(task_id,request_revision)`；为 digest 绑定增加三列 UNIQUE + 复合 FK，或在 INSERT guard 中核对 digest | PROPOSED |
| risk_notice_snapshots → authorization_requests | snapshot 属于所引用 authorization_request | 保留 authorization_request_id FK；UNIQUE(auth_id, challenge_id) | SOURCE-EXPLICIT |
| confirmation_views → risk_notice_snapshots | source snapshot 必须属于同一 authorization_request | 见 GAP-07 的复合 FK | PROPOSED |
| execution_attempts → task_revisions | attempt 绑定精确 task revision | 保留现有 `(task_id,request_revision)` 复合 FK | SOURCE-EXPLICIT |
| execution_attempts → authorization_requests | auth request 必须属于同 task + revision | 在 authorization_requests 建立 UNIQUE(auth_request_id,task_id,request_revision)，attempt 增加同三列复合 FK | PROPOSED |
| execution_attempts → capability_tokens | token 必须属于同一 authorization_request | capability_tokens 增加 UNIQUE(token_id,authorization_request_id)，attempt 增加复合 FK `(token_id,authorization_request_id)` | PROPOSED |
| execution_attempts.previous_attempt_id | previous attempt 必须属于同一 task；不得自引用 | execution_attempts 增加 UNIQUE(execution_attempt_id,task_id)，复合 FK `(previous_attempt_id,task_id)`；自引用 CHECK | PROPOSED |
| idempotency_keys → execution_attempts | task_id 与 attempt 的 task_id 一致 | execution_attempts UNIQUE(execution_attempt_id,task_id)，idempotency_keys 复合 FK | PROPOSED |
| results → execution_attempts | 非 NULL attempt 必须属于同一 task | execution_attempts UNIQUE(execution_attempt_id,task_id)；results 复合 FK `(execution_attempt_id,task_id)`，并由 GAP-09 trigger 校验来源规则 | PROPOSED |
| evidence → execution_attempts/results | 若 evidence 同时指定 task 与 attempt/result，必须同 task；attempt/result 关联不能串 task | 增加 results UNIQUE(result_id,task_id)，execution_attempts UNIQUE(execution_attempt_id,task_id)；复合 FK；可空列组合须按 SQLite NULL FK 语义设计并实测 | PROPOSED |
| audit_events → task/revision/auth/attempt | 事件关联对象必须属于同一 task/revision/auth/attempt 上下文 | 对有物理列的 identity 增加复合唯一键/FK；无法覆盖的因果语义由 WP03 Event Registry + TransactionCoordinator 验证 | PROPOSED |
| recovery_observations → task/attempt/evidence | 同时出现的 task/attempt/evidence 必须属于同一 task | 增加复合父键与复合 FK；对 evidence 无 task_id 的情形，由 evidence 关联检查明确允许/拒绝 | PROPOSED |

### 5.3 复合 FK 设计注意

1. 所有复合 FK 的列顺序必须与父表 UNIQUE/PK 顺序一致。
2. 子表中的可空列若任一 FK 分量为 NULL，SQLite 通常不要求匹配父行；因此“允许 NULL”的语义必须在 CHECK/trigger 中另行表达，不能误认为复合 FK 已覆盖所有组合。
3. 不允许把 task_id 省略后仅凭 attempt_id 做跨对象归属推断。
4. `authorization_requests.task_digest` 与 task revision digest 的一致性是数据身份不变量，不能只由应用层“正常情况下会相同”保证。
5. `audit_events` 的 result/evidence 关联主要位于事件 payload，而不是当前 M2.9.2 audit_events 的独立列。不得假设复合 FK 能直接读取 JSON payload；由 WP03 Registry/Reducer 严格验证 event_type 对应的 payload ID、对象归属和因果链。
6. 若新增复合 UNIQUE 会产生索引成本，应核对已有 PK/UNIQUE 前缀并使用 EXPLAIN QUERY PLAN，避免重复索引。

### 5.4 外键动作

当前设计未对所有关系统一规定 ON DELETE/ON UPDATE 行为。推荐所有权威基础记录默认禁止级联删除；最终 DDL 应显式声明 NO ACTION/RESTRICT 语义，不依赖 SQLite 默认值。对于允许删除的纯临时/Projection 辅助对象，必须单独论证，不得把 CASCADE 用作清理快捷方式。

**状态：** 关系不变量和数据库表达方向已形成；新增复合键的精确列清单、ON DELETE/UPDATE 与 SQLite 3.37.0 测试仍为 DECISION_REQUIRED / RUNTIME_REQUIRED。

## 6. GAP-05 — Projection last_event_id / last_sequence_no 归属

### 6.1 权威不变量

每条 Projection 必须同时满足：

1. `last_event_id` 指向真实存在的 `audit_events.event_id`。
2. `last_sequence_no` 必须等于该事件的 `sequence_no`，不能只要求大于零或小于等于当前 head。
3. 对应对象 ID 必须与该事件所表达的对象身份一致。
4. last sequence 只能单调前进；正常 reducer 更新不得回退或跳过未处理事件。
5. reducer 必须按 `sequence_no ASC` 消费；不按 occurred_at 排序。
6. 事件组分页若未读完整 transaction group，消费方不得推进 Projection checkpoint。
7. Projection rebuild 必须先验证 schema/ledger/genesis/hash/transaction groups；获取写锁后重新核对 hash head；失败时保留旧 Projection。
8. Projection 不得用来推断或补造缺失事件。

### 6.2 数据库约束建议

为 `audit_events` 增加可供复合引用的唯一键 `UNIQUE(event_id,sequence_no)`（若 PK/UNIQUE 已能满足 SQLite 父键规则，应以实际 DDL 核验后避免重复）。

五张 Projection 均使用复合外键：
- `(last_event_id,last_sequence_no) → audit_events(event_id,sequence_no)`

对事件表中具有独立 identity 列的 Projection，进一步要求同对象绑定：
- task projection：event.task_id 必须等于 projection.task_id；request_revision 必须与 projection.request_revision 一致；
- authorization projection：event.authorization_request_id 必须等于 projection.authorization_request_id；
- attempt projection：event.execution_attempt_id 必须等于 projection.execution_attempt_id。

可通过增加与事件身份列对应的复合 UNIQUE/FK，或由确定性 BEFORE INSERT/UPDATE trigger 检查；最终选择应兼顾 NULL 语义与 SQLite 父键规则。

### 6.3 result/evidence Projection 的特殊缺口

当前 `audit_events` DDL 没有独立的 `result_id` / `evidence_id` 列；这些对象 ID 通过 event payload 和 WP03 Event Schema Registry 关联。因此：
- 数据库复合 FK 可以保证 last_event_id 与 last_sequence_no 是同一真实事件；
- 单靠当前物理列不能证明该事件 payload 指向 projection 的 result_id/evidence_id；
- 不允许为了省事在 SQL 中依赖未确认启用的 JSON1 扩展或对 payload 文本做脆弱字符串搜索；
- 必须由 WP03 Registry/Reducer 验证 event_type、schema version、payload object ID、对象 digest/归属与允许的状态转移；
- IntegrityChecker 必须重新执行同一关联验证，不能只检查 Projection 的外键。

### 6.4 写入与重建保护

Projection 不是 immutable facts，但也不是任意可写表。推荐：
- 只允许受控 reducer/Projection Rebuilder 写入；
- 正常更新要求新 sequence 严格大于旧 sequence，且 event ID/sequence 匹配；
- rebuild 使用临时构建结果并原子替换，不允许先删除正式 Projection 再分批插入；
- rebuild 完成后进行只读复核；
- SQLite trigger 只能负责物理一致性检查，事件语义合法性仍由 WP03 reducer 和 IntegrityChecker 负责。

**状态：** last_event_id 与 last_sequence_no 一致性必须进入 DDL；对象归属在 task/auth/attempt 可加强数据库约束；result/evidence 归属需要 WP03 reducer 语义验证。

## 7. GAP-06 — recovery_sessions 状态及完成字段

### 7.1 来源明确的行为

WP03 事件目录定义了：
- `execution.recovery_started`：启动恢复核查会话；
- `execution.recovery_observation_recorded`：追加核查观察；
- `execution.recovery_completed`：本次范围可靠分类、无未决项，并携带 `unresolved_count=0`、`classification_digest`；
- `execution.recovery_blocked`：因证据/数据库/权限问题无法完成，携带 reason_code、unresolved_count。

M2.9.2 recovery_sessions 表只有 `status`、`started_at_utc`、`completed_at_utc`、`classification_digest`，未固定 status 枚举或字段组合 CHECK。

### 7.2 推荐字段语义

- `started_at_utc`：会话开始时间，创建后不可更改。
- `completed_at_utc`：会话进入终态（成功完成或 blocked）的时间；未进入终态时为 NULL。
- `classification_digest`：仅表示一次成功完成、分类结果完整且 unresolved_count=0 的最终分类摘要；不得把部分/不完整分类伪装成最终摘要。
- `trigger`、`host_session_id`、`recovery_session_id`：创建后不可更改。
- `status` 与完成字段只能由对应恢复事件驱动更新；RecoveryObservation 本身不自动触发执行重试或外部副作用。

### 7.3 状态枚举待决

建议状态模型为：
- 活跃态：会话正在核查；
- 成功终态：`execution.recovery_completed`；
- 阻断终态：`execution.recovery_blocked`。

为避免引入未经批准的枚举，实际 SQLite 字符串值必须复用 WP03 Event Registry / Recovery 状态机的规范值；不得在本文擅自固定 `RUNNING`、`COMPLETED`、`BLOCKED` 等数据库字面值。若现有权威状态机没有可复用值，需先补齐上位契约，再写 CHECK。

建议 CHECK 语义（逻辑表达，不是可直接执行 SQL）：
- 活跃态：`completed_at_utc IS NULL AND classification_digest IS NULL)；
- 成功终态：`completed_at_utc IS NOT NULL AND classification_digest IS NOT NULL)；
- 阻断终态：`completed_at_utc IS NOT NULL AND classification_digest IS NULL)。

成功终态还必须满足事件 payload 的 `unresolved_count=0`，并由 reducer 验证 digest 格式/内容。数据库无法单独证明分类摘要对应完整观察集合。

### 7.4 更新保护

Recovery Session 是受控生命周期记录，不是全表 immutable：
- identity/start fields 不可更新；
- status 只能按规范状态机前进；
- completed_at 一旦写入不可更改；
- classification_digest 一旦写入不可更改；
- 终态不得回到活跃态或在 COMPLETED/BLOCKED 之间互转；
- DELETE 一律拒绝；
- recovery_observations 继续使用 GAP-03 的 append-only UPDATE/DELETE 拒绝保护。

**状态：** 字段语义已收敛为建议；状态字面值、终态事件映射和错误码必须由 WP03 权威状态机确认。

## 8. GAP-07 — confirmation_views 风险快照必须同授权请求

### 8.1 问题

当前两个单列 FK 只能证明：
- confirmation_views.authorization_request_id 存在；
- source_risk_snapshot_id 对应的 risk_notice_snapshot 存在。

它们不能证明风险快照属于同一个 authorization_request。跨授权请求引用可能通过现有 DDL。

### 8.2 推荐复合 FK

为 `risk_notice_snapshots` 增加唯一键：

`UNIQUE(risk_notice_snapshot_id, authorization_request_id)`

在 `confirmation_views` 中增加复合 FK：

`FOREIGN KEY (source_risk_snapshot_id, authorization_request_id)`

引用上述 risk_notice_snapshots 复合唯一键。

这样 source_risk_snapshot_id 非 NULL 时，数据库将要求 snapshot 与 confirmation view 的 authorization_request_id 完全相同。保留现有单列 FK 是否冗余，应在最终 DDL 复核时决定；不得因新增复合 FK 而丢失原有独立关联语义。

### 8.3 R3/R4 必须绑定快照

M2.9.2 明确 R3/R4 最终确认视图必须引用同一授权请求的风险快照。由于 confirmation_views 本身没有 confirmation_level 字段，而 authorization_requests 有该字段，建议在 INSERT guard 中读取对应 authorization_requests：
- 若该授权请求的 confirmation_level 属于权威契约定义的 R3/R4，则 source_risk_snapshot_id 必须非 NULL；
- 若为其他等级，是否允许 NULL 由原授权契约决定，不在本文扩大要求；
- source_risk_snapshot_id 非 NULL 时复合 FK 必须通过；
- UPDATE/DELETE 仍由不可变保护拒绝。

不得在 trigger 中硬编码未经核对的风险等级别名或自创错误码。最终测试必须覆盖同 auth 正常引用、跨 auth 引用、R3/R4 NULL 引用、非 R3/R4 合法/非法 NULL 组合。

**状态：** 复合 FK 为推荐数据库方案；R3/R4 判定值应从共享契约读取，不能在本文重新定义。

## 9. GAP-08 — capability_tokens 身份不可变与状态迁移

### 9.1 字段分组

身份/凭证绑定字段必须不可变：
- token_id
- authorization_request_id
- token_hash
- task_digest
- resource_digest
- policy_version
- issued_at_utc
- expires_at_utc

受控生命周期字段：
- token_state
- consumed_at_utc

不得把 token secret 写入数据库；token_hash 仍是不可逆摘要标识，不允许更新以“轮换”同一 token 行。

### 9.2 状态迁移建议

M2.9.2 明确状态域为 ISSUED、CONSUMED、EXPIRED、REVOKED，并明确：
- `CONSUMED` iff `consumed_at_utc IS NOT NULL)；
- 其他状态的 consumed_at_utc 必须为 NULL。

来源没有完整列出所有合法迁移边，因此建议的最小单向迁移为：
- ISSUED → CONSUMED；
- ISSUED → EXPIRED；
- ISSUED → REVOKED；
- CONSUMED / EXPIRED / REVOKED 均为终态，不允许再次变化。

该迁移图标记为 PROPOSED，必须与 M2.7.2/M2.7.3 的授权状态机、WP03 Event Registry 和 token 消费事务核对后才能进入 DDL。不得仅凭 CHECK 中的枚举值推导出迁移许可。

### 9.3 Trigger 行为

建议建立：
- BEFORE UPDATE：若任一身份字段变化，拒绝；
- BEFORE UPDATE：若 token_state/consumed_at 组合不满足状态迁移白名单，拒绝；
- BEFORE DELETE：一律拒绝。

状态更新必须在同一 BEGIN IMMEDIATE UoW 中与对应 audit event、attempt/idempotency/projection 事实原子提交。五事件 token 消费事务仍按 WP03 固定顺序执行；trigger 不得自行创建事件或更新其他表。

错误原因字符串必须稳定并进入 manifest/fingerprint；本文不自创最终错误码。

### 9.4 必测用例

- 所有身份字段逐列 UPDATE 均失败；
- DELETE 失败；
- ISSUED→CONSUMED 且 consumed_at 非 NULL 成功；
- ISSUED→CONSUMED 且 consumed_at NULL 失败；
- 非 CONSUMED 状态写入非 NULL consumed_at 失败；
- ISSUED→EXPIRED/REVOKED 的行为按最终状态机决议验证；
- 任何终态再迁移失败；
- 五事件事务任一步失败，token 状态与相关记录/事件整体 rollback。

**状态：** 字段不可变范围与 CHECK 事实明确；状态迁移图仍需权威状态机决议。

## 10. GAP-09 — results v6 binding guard 与 immutable guard 的唯一执行策略

### 10.1 问题与规则

M2.10.7 §8.3 明确要求：
- INSERT guard 检查 source_type 与 execution_attempt_id 条件；
- UPDATE guard 重新验证 source_type、attempt 是否存在且属于同一 task，随后以 `RESULT_IMMUTABLE` 拒绝更新；
- DELETE guard 拒绝删除。

SQLite 不保证多个同一时机 trigger 的执行顺序。不能把 binding trigger 和 no-update trigger 分开后依赖它们的先后次序决定最终错误或校验行为。

### 10.2 推荐唯一策略

**同一张 results 表在同一时刻只保留一个 BEFORE UPDATE trigger。**

最终 v6 trigger 集：
1. `results_attempt_binding_insert_guard` — BEFORE INSERT；
2. `results_attempt_binding_update_guard` — BEFORE UPDATE；
3. `results_no_delete` — BEFORE DELETE。

UPDATE guard 的单一 trigger body 按以下顺序：
1. 检查 NEW.source_type 是否属于已定义来源域；
2. mock 必须 execution_attempt_id IS NULL；
3. executor_observation 必须 execution_attempt_id IS NOT NULL；
4. host_internal/imported/unknown 的 attempt 可空；非空时必须存在且 task_id 与 NEW.task_id 相同；
5. 绑定条件检查通过后，无论本次 UPDATE 修改哪一列，最终均以固定 `RESULT_IMMUTABLE` 原因 ABORT。

若绑定条件不满足，先以固定 binding reason ABORT；若绑定合法但试图 UPDATE，则以 `RESULT_IMMUTABLE` ABORT。binding reason 的最终字面值需进入 WP02 error catalog；本文不虚构。

### 10.3 v1 至 v6 的无保护窗口

为满足 M2.9.2“业务记录创建时即不可变”的原则，同时满足 M2.10.7 v6 的最终命名和验证顺序，建议：
- v1 创建 results 时即创建基础 `results_no_update` 与 `results_no_delete`；
- v6 在单一 Migration transaction 内，先核验现有 trigger 定义，再 DROP 旧 `results_no_update`，创建最终 `results_attempt_binding_update_guard`；`results_no_delete` 保留并核验，不重复创建；
- 由于整个替换处于同一 Migration transaction，外部连接不会观察到无 UPDATE guard 的已提交状态；
- 若 v6 任一步失败，旧 guard 和 Migration ledger 必须一并 rollback。

如果最终选择将结果不可变保护全部延迟到 v6，则必须证明 v1–v5 期间 Host 写服务始终不可开放且数据库没有任何外部写入口；这比 v1 立即保护风险更高，不作为推荐方案。

### 10.4 INSERT/UPDATE/DELETE 验收矩阵

| 操作 | 输入条件 | 预期 |
|---|---|---|
| INSERT mock | attempt NULL，mock_only=1，execution_verified=0 | 绑定 guard 通过；其余 CHECK 通过才可插入 |
| INSERT mock | attempt 非 NULL | 拒绝 |
| INSERT executor_observation | attempt NULL | 拒绝 |
| INSERT executor_observation | attempt 存在且 task_id 相同 | 绑定 guard 通过；可信执行真实性仍由应用层验证 |
| INSERT executor_observation | attempt 不存在 | 拒绝 |
| INSERT executor_observation | attempt 属于其他 task | 拒绝 |
| INSERT host_internal/imported/unknown | attempt NULL | 绑定 guard 通过 |
| INSERT host_internal/imported/unknown | attempt 非 NULL 且同 task | 绑定 guard 通过 |
| INSERT host_internal/imported/unknown | attempt 非 NULL 且跨 task | 拒绝 |
| UPDATE 任意列 | NEW binding 非法 | binding reason 拒绝 |
| UPDATE 任意列 | NEW binding 合法 | `RESULT_IMMUTABLE` 拒绝 |
| DELETE | 任意行 | `results_no_delete` 拒绝 |

注意：`execution_verified=1` 不能仅凭 SQLite row/check/trigger 证明其来源真实；仍必须由可信 Host 写入路径与 WP03 事件因果校验控制。

**状态：** 单一 UPDATE trigger 策略已推荐；v1→v6 trigger 替换属于 DECISION_REQUIRED，需纳入 Migration fingerprint 与 SAVEPOINT 测试。

## 11. 统一 SQLite 3.37.0 验收矩阵

以下测试全部使用临时隔离数据库，必须记录精确 runtime 版本；不得连接用户活动数据库或执行真实业务副作用。

| 类别 | 最低测试覆盖 |
|---|---|
| 建表顺序 | v1 子表先于 v4 父表创建；父表建立后 FK 可用 |
| FK 完整性 | 复合 FK 正反例、NULL 组合、跨 task/revision/auth/attempt 拒绝 |
| 不可变保护 | 每张 immutable 表 UPDATE/DELETE 正负向测试 |
| Projection | event_id/sequence 不匹配拒绝；对象归属不匹配拒绝；合法递增更新通过 |
| Recovery | 活跃/完成/阻断字段组合；终态回退拒绝；摘要只在完整完成时写入 |
| Confirmation | 同 auth 快照通过、跨 auth 快照失败、R3/R4 无快照失败 |
| Capability Token | identity 字段变更失败、合法/非法状态迁移、消费事务整体 rollback |
| Results v6 | INSERT 来源矩阵、same-task、UPDATE binding-before-immutable、DELETE 拒绝 |
| Migration 原子性 | 每个步骤故障注入，确认 DDL、trigger、ledger、user_version 一并 rollback |
| Schema fingerprint | 表、索引、trigger 定义逐字节/规范化摘要与 Manifest 一致 |
| 完整性 | `PRAGMA integrity_check`、`PRAGMA foreign_key_check`、required trigger inventory 全部通过 |

测试脚本应区分：
- 静态 DDL/catalog 一致性；
- SQLite 3.37.0 runtime behavior；
- Python Host integration behavior；
- WP03 event reducer/integrity behavior。

任何一层测试通过不得冒充其他层的验收。

## 12. 决议清单与实施门禁

| 决议 ID | 内容 | 本文推荐 | 状态 |
|---|---|---|---|
| SG-DEC-01 | v1 results/evidence 指向 v4 execution_attempts | 保留跨版本 FK；禁止 v1–v3 规范写入；v4 后验证 | 待接受 + runtime |
| SG-DEC-02 | 22 表 v1–v6 归属 | 按第 3 节固定 | 待接受 |
| SG-DEC-03 | immutable 表保护集 | 按第 4 节；token/recovery/projection 分别处理 | 待接受 |
| SG-DEC-04 | 跨表同 task/revision/auth/attempt | 复合键/FK 优先，payload 关联由 WP03 reducer 验证 | 待接受 + runtime |
| SG-DEC-05 | Projection checkpoint | last_event_id 与 last_sequence_no 复合绑定；对象归属分层校验 | 待接受 + runtime |
| SG-DEC-06 | Recovery 状态 | 终态字段语义固定，枚举复用权威状态机 | 待 WP03 状态机确认 |
| SG-DEC-07 | Confirmation 风险快照归属 | 复合 FK + R3/R4 INSERT guard | 待接受 + runtime |
| SG-DEC-08 | Capability Token 状态迁移 | identity 不可变，最小单向状态图待权威核对 | 待 WP03 状态机确认 |
| SG-DEC-09 | Results v6 trigger 顺序 | 单一 UPDATE trigger，v6 原子替换 v1 基础 guard | 待接受 + runtime |

解除 WP02 Schema 设计门禁前必须：
1. 项目基线接受/修订 SG-DEC-01 至 SG-DEC-09；
2. 逐字段 DDL spec 固化复合键、FK、trigger 名称和错误原因；
3. WP03 Registry/Reducer 对 recovery/token/result/confirmation 状态与事件关联完成核对；
4. 生成 WP02 v1–v6 Migration SQL/Manifest；
5. 在 SQLite 3.37.0 临时数据库执行第 11 节完整验收；
6. 保存可追溯测试日志、runtime 版本、fingerprint、foreign_key_check 与 integrity_check；
7. 只有上述证据通过后，才可讨论解除 WP02 E1 实施阻断。

全局安全基线继续保持：`execution_enabled=false`，所有 Executor disabled；不连接用户活动数据库，不创建生产 token/attempt，不启动外部进程。

## 13. 本轮交付结论

本文件将 SCHEMA-GAP-01 至 SCHEMA-GAP-09 转换为逐项设计方案、明确约束表达、Migration 归属建议和 SQLite 3.37.0 验收矩阵。

本轮没有：
- 修改 B-01 `v0001.sql`、Manifest、Runner 或 Hash 实现；
- 生成 WP02 Migration SQL；
- 修改运行时代码或用户数据库；
- 执行 SQLite 3.37.0 runtime 测试；
- 关闭 SG-DEC-01 至 SG-DEC-09；
- 宣称 WP02 E1 或 B-02 实现门禁通过。

下一步：基于本文件与 Schema Catalog 生成逐字段、逐约束、逐触发器的 WP02 DDL Specification；在正式 SQL 前先把所有 DECISION_REQUIRED 项并入项目技术基线。
