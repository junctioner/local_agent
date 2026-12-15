# WP02 Final Constraint Crosswalk and SQL Readiness Review

- 工作包：WP02 E1 / B-02
- 状态：`PROPOSED / SOURCE_RECONCILED / SQL_NOT_READY / DECISION_REQUIRED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 目的：把 22 张目标表、v1–v6 migration、FK/UNIQUE/CHECK、Trigger 安装及 WP03 事务/Projection 契约放入一份交叉核验清单，确定生成可执行 SQL 前的真实阻塞项。
- 本文不是批准记录，不替代任何上位规范，不生成或修改 Migration SQL、Manifest、Runner 或 runtime。

## 1. 核验基线与结论

本轮对照以下当前分支文件及权威设计：
- `B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md`
- `B-02-WP02-V1-V6-SCHEMA-CATALOG-AND-MIGRATION-MATRIX.md`
- `B-02-WP02-AUTHORITATIVE-TRIGGER-CATALOG-AND-INSTALLATION-CONTRACT.md`
- `B-02-WP02-DDL-DECISIONS-CLOSURE-REGISTER.md`
- `B-02-WP02-RECOVERY-SESSION-STATE-MACHINE-PROPOSAL.md`
- `B-02-WP02-WP03-AUTHORITATIVE-CONTRACT-TRACEABILITY.md`
- `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
- `M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- `M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`
- `M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`

结论：
1. 22 张表及 v1–v6 归属目录已经形成；但它不是可直接执行 SQL。跨版本 FK、复合归属、Projection checkpoint 关联和 Recovery 字段组合仍有未闭合项。
2. Trigger Catalog 的 29 个非-Legacy 项是候选安装清单，不等于所有业务不变量都能由 SQLite Trigger 保证；Transaction Coordinator / Reducer 负责的事务级不变量不得伪装成 Trigger 约束。
3. `results` v1→v6 的 UPDATE guard 必须按替换契约安装，不能累加两个互相竞争的 UPDATE Trigger。
4. Recovery 状态字段定义存在文档冲突：权威追溯文件对非 COMPLETED 状态的字段组合，与后续工程化状态机提案对 BLOCKED/ABANDONED 的终止时间表达不一致。此项必须先修订统一基线。
5. Genesis/hash profile 初始化必须先于任何需要写入审计事件的迁移步骤；Migration ledger、`user_version`、Genesis/profile metadata 和迁移事件的原子边界需要写成逐迁移执行顺序。
6. 精确 SQLite 3.37.0 runtime 结果目前没有证据。本审查没有运行 SQLite，也没有把设计测试矩阵当作测试通过。

## 2. 22 表 × Migration × Constraint 总览

下表是 SQL 生成前的对象核对表。标记含义：
- **源明确**：上位 DDL 已定义基础列/约束或语义。
- **候选补强**：需要新增复合键、CHECK、Trigger 或验证步骤，仍待统一基线接受。
- **应用/UoW**：不能仅凭当前物理列和 SQLite Trigger 完整证明，必须由同一 UoW / Coordinator / Reducer 校验。
- **待决**：缺少足够权威定义或文件间冲突。

| Migration | 表 | 已明确的核心约束 | 尚需 SQL 交叉核验 |
|---|---|---|---|
| v1 | schema_migrations | version PK、正数、name UNIQUE、checksum 长度、execution_ms 非负、STRICT | 连续版本、checksum 不可变、ledger 与 user_version 同事务 |
| v1 | installation_metadata | key PK、value/updated time NOT NULL | Genesis/profile key allowlist、append-only profile range、head 更新与事件同 UoW |
| v1 | tasks | task_id PK、current_revision 正数；延迟复合 FK 到 revisions | 循环 FK 的创建/插入顺序及 COMMIT 前完整性 |
| v1 | task_revisions | 复合 PK、task/digest UNIQUE、source_type CHECK、FK tasks | UPDATE/DELETE 拒绝；tasks.current_revision 与 revision 双向闭合 |
| v1 | task_conflicts | PK、legacy_conflict_key UNIQUE、task FK | UPDATE/DELETE 拒绝；原因码由契约限定 |
| v1 | results | PK、task FK、attempt FK（父表 v4）、source/mock/verified CHECK | v1→v6 UPDATE guard 替换；attempt 与 result 同 task；v1–v3 不开放规范写入口 |
| v1 | evidence | PK、task/attempt/result FK（attempt 父表 v4） | task/attempt/result 三者组合及同 task 归属；UPDATE/DELETE 拒绝 |
| v3 | authorization_requests | PK、task/revision 复合 FK、digest 长度 | task_digest 必须等于所引用 revision 的 digest |
| v3 | risk_notice_snapshots | PK、authorization FK、(authorization, challenge) UNIQUE、digest 长度 | 增加供同授权复合 FK 使用的父键；不可变保护 |
| v3 | confirmation_views | PK、authorization FK、(authorization, challenge) UNIQUE、snapshot FK | source snapshot 必须属于同一 authorization；R3/R4 必须非 NULL；不可变保护 |
| v3 | capability_tokens | PK、authorization UNIQUE/FK、token_hash UNIQUE、状态/consumed_at CHECK | 身份字段不可变、禁止 DELETE、仅允许 ISSUED→终态；token 与 authorization/task 关联 |
| v4 | execution_attempts | PK、task/revision 复合 FK、authorization/token FK、token UNIQUE、(task,attempt_no) UNIQUE、自引用 FK | authorization/token 必须与 attempt 同 task/revision；previous_attempt 同 task 且不得自引用 |
| v4 | idempotency_keys | PK、(installation,key_digest) UNIQUE、attempt UNIQUE/FK、task FK | idempotency task_id 必须等于 attempt.task_id |
| v4 | audit_transactions | PK、expected_event_count/sequence 范围 CHECK | event 数量、ordinal 连续、first/last sequence 与实际事件一致由 Coordinator 验证 |
| v4 | audit_events | PK、sequence UNIQUE、(transaction,ordinal) UNIQUE、事务/task/revision/auth/attempt FK、hash 长度 | task/revision 必须成对 NULL/非 NULL；关联对象跨表归属；事务组与链完整性由 Coordinator 验证 |
| v5 | task_state_projection | task PK、task/revision FK、last_event FK、sequence 正数 | last_event 必须属于该 task/revision 且 sequence 匹配 |
| v5 | authorization_state_projection | authorization PK/FK、last_event FK、sequence 正数 | last_event 必须属于该 authorization 且 sequence 匹配 |
| v5 | attempt_state_projection | attempt PK/FK、last_event FK、sequence 正数 | last_event 必须属于该 attempt 且 sequence 匹配 |
| v5 | result_state_projection | result PK/FK、verification state CHECK、last_event FK | last_event 必须是该 result 的有效状态事件且 sequence 匹配 |
| v5 | evidence_state_projection | evidence PK/FK、verification state CHECK、last_event FK | last_event 必须是该 evidence 的有效状态事件且 sequence 匹配 |
| v5 | recovery_sessions | PK、字段 NOT NULL/NULL 基础定义 | 六状态、六 trigger、字段组合和合法迁移边；与权威定义冲突待解决 |
| v5 | recovery_observations | PK、session/task/attempt/evidence FK | observation 字段组合及跨对象归属；append-only |

注意：表格列举的是约束核验结果，不是声称每个候选约束已写入 SQL。Projection 是可重建读模型，不应对 Projection 全表安装 immutable UPDATE/DELETE Trigger；其正确性来自 Reducer、checkpoint 规则和事务一致性。

## 3. 跨表复合关系矩阵

### 3.1 必须优先补强的关系

| 关系 | 当前基础关系 | 建议的物理/事务补强 | 失败语义 |
|---|---|---|---|
| tasks.current_revision ↔ task_revisions | 延迟复合 FK；task_revisions.task_id FK tasks | 保留双向复合关系；在一个事务内插入 task 锚点与首 revision；提交前 FK 检查 | 整个事务 rollback |
| authorization_requests ↔ task_revisions | task/revision FK；另有 task_digest | 增加可引用的父唯一键或 INSERT guard，校验 digest 等于 revision.task_digest | 拒绝授权请求写入 |
| confirmation_views ↔ risk_notice_snapshots | 两条独立单列 FK + 各自授权/challenge UNIQUE | 复合 FK 将 authorization_request_id 与 source_risk_snapshot_id 绑定到同一父行；R3/R4 source 非空；challenge 同一性另行验证 | 拒绝错绑快照 |
| execution_attempts ↔ authorization_requests/token | 单列 auth FK、token FK；task/revision FK | 增加父复合唯一键并使用复合 FK，或由受控 INSERT guard 校验 auth、token 与 attempt 的 task/revision/digest 一致 | 拒绝 Attempt 创建 |
| execution_attempts.previous_attempt_id | 自引用 FK | 用复合父键绑定 task_id；CHECK 禁止 previous_attempt_id=execution_attempt_id；如需顺序约束由服务校验 | 拒绝跨 task/自引用 |
| idempotency_keys ↔ execution_attempts | attempt_id FK + 独立 task_id FK | 复合 FK 绑定 (task_id, execution_attempt_id) 到 attempt 的复合唯一键 | 拒绝幂等键错绑 |
| results ↔ execution_attempts | attempt_id FK；task_id FK；v6 guard 检查 attempt.task_id=result.task_id | 保留 v6 INSERT/UPDATE guards；新库基线和升级库 v6 结果一致 | 不匹配则拒绝；v6 preflight 失败整体 rollback |
| evidence ↔ task/attempt/result | 三条独立 nullable FK | 明确合法 NULL 组合；如多个引用同时存在，校验 attempt/result/task 归属一致；不要未经来源确认就要求三者全部非空 | 拒绝非法组合 |
| audit_events task/revision | 复合 FK，但两个列均 nullable | 增加 `(task_id IS NULL) = (request_revision IS NULL)` 等价 CHECK；关联 auth/attempt 的对象归属仍需复合约束或 Coordinator 校验 | 拒绝半空引用/跨任务事件 |
| recovery_observations ↔ session/task/attempt/evidence | 独立 FK | 校验 attempt/evidence/task 同属一个 task；observation 是否允许仅有 session 或必须至少有一个对象引用，依事件/Observation 契约确定 | 非法引用整体 rollback |

### 3.2 复合键设计注意事项

1. SQLite 复合 FK 的父键必须由 PRIMARY KEY 或 UNIQUE 精确覆盖；仅仅存在单列 UNIQUE 不足以表达复合父键。
2. 子表复合 FK 若允许部分 NULL，SQLite 的 MATCH SIMPLE 行为会在任一子键列为 NULL 时跳过该 FK 检查。因此必须用 CHECK 明确要求“全部 NULL”或“全部非 NULL”，不能假定复合 FK 自动强制成对填写。
3. 给父表增加 UNIQUE 约束会影响 DDL fingerprint 和 migration checksum；必须同步字段级规范、Migration Catalog、Trigger Catalog 和测试向量。
4. 不应为了“全部由 FK 解决”而在 audit_events 增加不存在的 result_id/evidence_id 物理列。事件 payload 的因果引用由 WP03 Event Registry / Coordinator 验证。

## 4. Projection checkpoint 约束

WP03 要求每个 Projection 的 `last_event_id` 指向真实存在且与该业务对象关联的最后状态事件，并且 `last_sequence_no` 与该事件序号一致。当前五张 Projection 表只有独立的 last_event_id FK 与 sequence 数值，不能单独证明这两个字段匹配，也不能证明事件属于当前投影对象。

逐表处理：
- task：验证事件 task_id + request_revision 与 projection 的 task_id + request_revision 一致。
- authorization：验证事件 authorization_request_id 与 projection 主键一致。
- attempt：验证事件 execution_attempt_id 与 projection 主键一致。
- result/evidence：根据对应 Event Registry payload 的 result_id/evidence_id 验证；不能在没有物理列的情况下声称 FK 已保证 payload 归属。

推荐实现分层：
1. 保留 last_event_id FK，避免引用不存在事件。
2. 若不扩展 Projection 表字段，使用同一 UoW 的 Coordinator/Reducer 在写入前验证 event object identity 和 sequence。
3. IntegrityChecker 与 Projection Rebuilder 对全部五类 Projection 重做同样验证。
4. 不将 Projection 标记为不可变；允许受控更新和原子重建。
5. 若决定增加 last_sequence_no 与 audit_events.sequence_no 的复合 FK，必须先证明父键 UNIQUE 可表达且与其他对象归属约束一致，再更新 Schema Catalog。

## 5. Trigger 与业务不变量责任分界

### 5.1 可由 SQLite 直接防护的类别

- 基础行不可变：task_revisions、task_conflicts、results、evidence、risk_notice_snapshots、confirmation_views、audit_transactions、audit_events、recovery_observations。
- Capability Token：身份列不可变、禁止 DELETE、只允许 ISSUED 到 CONSUMED/EXPIRED/REVOKED 的状态更新；consumed_at CHECK 与状态迁移 Trigger 共同工作。
- Recovery：session identity 不可变、终态不可修改、禁止 DELETE、状态迁移仅在权威边表明确后安装。
- Results v6：INSERT/UPDATE attempt binding guard 与 DELETE guard；UPDATE 仅有一个最终 guard。
- Legacy snapshot：仅对精确识别出的 legacy 表安装 UPDATE/DELETE 拒绝 Trigger，表名必须由受支持的 legacy fingerprint/contract 精确决定。

### 5.2 必须由 Coordinator / UoW / Reducer 保证的类别

- transaction expected_event_count、ordinal 连续、sequence 连续、hash chain、metadata head 一致。
- 五事件 token 消费事务的原子性与固定事件顺序。
- Event Registry payload 与基础行之间的因果引用完整性。
- Genesis/hash profile 固定向量、事件规范化与哈希计算。
- Projection 对象归属、last_event/sequence 匹配和原子 rebuild。
- COMPLETED recovery 的 unresolved_count=0、classification digest 计算、事件同事务。
- BLOCKED 时 ledger 不可信则不向不可信链追加事件。
- ABANDONED 的人工 Evidence + MANUAL_DECISION_RECORDED observation + recovery_observation_recorded 同 UoW。

SQLite Trigger 不能认证“当前写入者确实是受控 Host/Reducer”，不能把应用身份验证职责伪装为数据库 Trigger 能力。

### 5.3 Trigger 安装清单一致性检查

当前 Trigger Catalog 声明 29 个非-Legacy 候选项；最终 SQL 生成前必须自动验证：
- 每项都有唯一稳定名称、目标表、安装 migration、操作事件（INSERT/UPDATE/DELETE）、拒绝条件和稳定错误文本/码。
- Catalog 中每项恰好映射到一段 SQL 定义；SQL 不得出现未登记 Trigger。
- 同一表/同一操作不得存在相互冲突的重复拒绝 Trigger，尤其 Results UPDATE。
- v2 Legacy Trigger 需从实际导入合同展开具体表名；不能把“Legacy snapshot”当作一个不存在的抽象表。
- Projection 表不应误加入全表 immutable Trigger。
- 29 项数量不包含 Legacy 展开项；不能将其宣称为最终数据库全部 Trigger 总数。

## 6. Migration 顺序与事务边界

| 版本 | 必须先做 | 同一事务内必须完成 | 提交后核验 |
|---|---|---|---|
| v1 | 只读识别 empty/v0 或精确 legacy fingerprint；必要时先备份 | legacy rename（如适用）、22 表中的 v1 基础表、索引、基础 Trigger、ledger row、user_version=1 | FK/schema/integrity 检查；不能创建空库覆盖已有未知文件 |
| v2 | v1 已成功；确认 legacy 表集合精确 | 导入 tasks/revisions/conflicts、核对 legacy results 快照、安装 Legacy 只读保护、ledger、user_version=2 | 源/目标行数、主键集合、摘要和快照一致 |
| v3 | v2 已成功 | Authorization/Confirmation/Token 表、约束与 Trigger、ledger、user_version=3 | FK/约束/Trigger inventory |
| v4 | v3 已成功；基础父记录先于 audit_events | Attempts/idempotency/audit 表；Genesis 与初始 hash profile 必须已初始化；Ledger/head metadata 和 ledger row/user_version=4 | Genesis/hash 固定向量、FK、空账本 head、Trigger inventory |
| v5 | v4 audit ledger 可用且完整性可信 | 五类 Projection、Recovery 表、Legacy task.received 导入事件与 Projection（仅 legacy path）、ledger、user_version=5 | 事件事务组、sequence/hash head、Projection checkpoint、Recovery constraints |
| v6 | v5 已成功；BEGIN IMMEDIATE；先 preflight 现存 results | 扫描既有 results、安装最终 INSERT guard、替换单一 UPDATE guard、安装 DELETE guard、ledger、user_version=6 | 旧 guard 不残留；不合法数据时整个 v6 rollback |

关键顺序规则：
1. v1 的 `results`/`evidence` 引用 v4 才创建的 `execution_attempts`。SQLite 是否允许此跨版本父表缺席、何时执行 FK 检查、3.37.0 下的 migration 与 DML 行为，必须由真实运行测试确认；不得仅以“SQLite 通常允许”作为验收。
2. Fresh Init 与 Legacy Import 必须共用 v1–v6 版本序列。v2 空导入也必须写 ledger。
3. Legacy task.received 事件在 v5 写入，因此 v4 必须已完成 Genesis/hash profile 初始化；若 v4 尚未完成初始化，不允许 v5 产生任何审计事件。
4. 若 Genesis/profile metadata 的初始化被实现为独立 init transaction，必须证明它与 migration failure 的恢复语义一致；优先在 v4 migration transaction 中原子写入并记录初始化状态。
5. 每次 migration 的 SQL、`schema_migrations`、`PRAGMA user_version` 必须同一事务提交。失败不得留下部分 DDL/metadata/ledger。
6. v6 UPDATE guard 必须是最终单一实现；安装时删除/替换旧版受控 guard 的动作与新 Trigger 安装处于同一 migration transaction。

## 7. Recovery 规范冲突：SQL 阻断项

现有材料存在以下不一致，必须明确解决，不能靠 SQL 选择一个版本静默覆盖：

| 主题 | 权威追溯/Schema 映射 | 后续 Recovery 状态机提案 | 当前处理 |
|---|---|---|---|
| COMPLETED | completed_at 与 classification_digest 均有值；unresolved_count=0 | 同左 | 可进入候选 SQL，仍需完整基线接受 |
| BLOCKED | 权威追溯文件称非 COMPLETED 不得冒充完成；推荐字段组合曾要求两个字段均 NULL，需核对 M2.9.7 原文 | completed_at 非 NULL（终止时间），digest NULL | 冲突待修订 |
| ABANDONED | 权威来源要求保留未决项、人工 Evidence/Observation/Event；字段组合未形成统一结论 | completed_at 非 NULL（终止时间），digest NULL | 冲突待修订 |
| 状态迁移边 | 上位来源定义状态语义和终止条件，但并未逐条给出完整有向边 | 提案列出九条允许边 | 九条边仍属工程化提案，不得直接当作权威 Trigger |
| unresolved_count | 完成判定语义要求 unresolved_count=0，但 recovery_sessions 物理表无该字段 | UoW 层校验 | 保持 UoW 校验，不擅自增加字段 |

建议处理：
1. 将 Recovery 字段组合和完整迁移边形成一份短小、明确的规范修订；列出每个状态的 timestamp/digest 组合、每条允许边及每条拒绝边。
2. 修订须同时回填 Recovery Evidence Review、State Machine Proposal、Field-Level DDL Specification、Trigger Catalog、Closure Register 和测试矩阵。
3. 在该修订合并前，只实现不依赖争议状态边的 session identity immutable、终态不可修改（仅限终态定义已一致的部分）、DELETE 拒绝和 observation append-only；不要安装争议状态迁移 Trigger。
4. 不得把 BLOCKED/ABANDONED 的终止时间命名解释成“完成时间”而不修改字段语义；如继续复用 completed_at_utc，规范必须明确其实际含义及与旧定义的关系。

## 8. SQLite 3.37.0 必须执行的最小真实验证

当前以下均是测试要求，不是已通过结果：

| ID | 验证 | 必须记录的证据 |
|---|---|---|
| SQL-337-01 | `sqlite_version()` 精确等于 3.37.0 | 完整运行日志与运行时版本 |
| SQL-337-02 | 从空库完整执行 v1–v6 | 每版 ledger、user_version、schema object inventory |
| SQL-337-03 | v1 建立指向未来 execution_attempts 的 FK | v1 DDL 成功；v4 建父表后合法/非法 DML 行为 |
| SQL-337-04 | tasks/revisions 延迟循环 FK | 合法同事务提交、非法提交失败 |
| SQL-337-05 | 所有复合 FK + 部分 NULL 组合 | 成对 NULL/成对非 NULL/半空组合逐项验证 |
| SQL-337-06 | Results v6 升级 | v1–v5 数据 preflight、最终 UPDATE guard 唯一、旧 guard 无残留 |
| SQL-337-07 | Recovery CHECK/Trigger | 仅在字段组合与边表正式统一后运行 |
| SQL-337-08 | Token 状态迁移 | ISSUED 三种终态、终态回退、二次消费、时间戳组合 |
| SQL-337-09 | Confirmation 快照复合归属 | 同授权通过、跨授权拒绝、R3/R4 NULL 拒绝 |
| SQL-337-10 | Projection checkpoint | event id 存在但对象不匹配、sequence 不匹配均拒绝 |
| SQL-337-11 | Audit transaction group | expected count、ordinal、sequence、transaction range 故障注入 |
| SQL-337-12 | Genesis/profile | Genesis hash、空账本 head、894-byte event vector、profile range append-only |
| SQL-337-13 | Migration rollback | 每一版本在 DDL/数据/ledger/user_version 任一点故障均整体回滚 |
| SQL-337-14 | Foreign key/integrity | 每阶段执行 foreign_key_check、integrity_check、quick_check |
| SQL-337-15 | Legacy 两路径 | 精确 legacy DB 与 empty DB 全序列；partial/unknown schema fail closed |

必须使用实际 SQLite 3.37.0 二进制/运行时，不得用系统当前 SQLite 版本代替。输出至少包括 sqlite_version()、migration 日志、测试断言、foreign_key_check、integrity_check、quick_check 与最终 schema inventory。

## 9. SQL 生成前关闭清单

### 阻断 SQL 生成
- [ ] Recovery BLOCKED/ABANDONED 字段组合与完整状态迁移边统一。
- [ ] 所有复合关系确定父键、子键、NULL 组合和对应 FK/Trigger/UoW 责任。
- [ ] Projection last_event_id/last_sequence_no 与对象归属的检查策略明确。
- [ ] v2 Legacy 表精确名称与 fingerprint 来源明确。
- [ ] v1 跨版本 FK 的 SQLite 3.37.0 行为完成实测。
- [ ] Results v1/v6 UPDATE guard 安装、替换、无重复的规则冻结。
- [ ] Fresh Init Genesis/profile 初始化与 v4/v5 迁移事件顺序冻结。
- [ ] 所有 Trigger 错误文本/码和 29 项目录与 SQL 名称一一对应。

### 可并行准备但不得标记为已批准
- [ ] 复合 FK 父键/子键候选 DDL。
- [ ] Projection Coordinator/IntegrityChecker 验证伪代码与测试夹具。
- [ ] Legacy fingerprint 检测测试样本。
- [ ] SQLite 3.37.0 可重复运行环境和 CI job。
- [ ] EXPLAIN QUERY PLAN 驱动的索引必要性验证。

## 10. 状态与下一步

本轮完成：
- 22 表与 v1–v6 的约束交叉核对；
- 复合 FK / NULL 语义缺口登记；
- Projection checkpoint 的物理约束与 UoW 责任分层；
- Trigger 与 Coordinator/Reducer 的职责边界；
- Migration 顺序、Genesis 初始化和 Results v6 替换边界；
- Recovery 规范冲突明确登记；
- 精确 SQLite 3.37.0 最小验证矩阵。

本轮未完成：
- 未生成 Migration SQL 或 Manifest；
- 未修改 B-01 SQL、Manifest、Runner 或 runtime；
- 未运行 SQLite 3.37.0；
- 未批准任何 DDL 决议；
- 未解除 `execution_enabled=false` 或 Executor disabled 安全门禁。

**建议的下一项工作：** 建立一份“复合外键与 NULL 组合逐字段闭合规范”，逐一给出父表 UNIQUE 键、子表 FK 列、NULL 配对 CHECK、Trigger fallback 和测试用例；Recovery 争议单独保持阻断，不与无争议关系混合。
