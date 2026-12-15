# WP02 Recovery 状态迁移与终态字段证据核验

- 工作包：WP02 E1 / B-02
- 状态：`SOURCE_VERIFIED / PARTIALLY_RESOLVED / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 目的：依据 M2.9.7、M2.9.2 与 WP02 Gap Closure 现有文本，核实 Recovery session 状态语义、终态字段组合及可否定义 SQL 状态迁移 Trigger。
- 本文是证据核验和设计决议提案，不是 Migration SQL，不代表任何状态机或 DDL 已获批准。

## 1. 核验结论

本次回读已解决一个字段组合问题，另有两个问题必须继续保持未决：

1. **COMPLETED**：可确定 `completed_at_utc NOT NULL`、`classification_digest NOT NULL`，且必须满足 `unresolved_count=0` 并在同一 UoW 追加 `execution.recovery_completed`。
2. **BLOCKED**：WP02 Gap Closure §5.6 明确推荐 `completed_at_utc NOT NULL`、`classification_digest NULL`，并对应 `execution.recovery_blocked`。M2.9.7 规定账本本身不可信时不能向不可信链追加该事件。
3. **ABANDONED**：M2.9.7 明确其仍有未决项、不得伪装 COMPLETED，必须先登记人工声明 Evidence，再在同一 UoW 写入 MANUAL_DECISION_RECORDED observation 和 `execution.recovery_observation_recorded`，且不追加 `recovery_completed`。但 M2.9.7 未定义 `completed_at_utc` 与 `classification_digest` 的组合；WP02 SG-DEC-06 也未覆盖 ABANDONED。因此字段组合仍未决。
4. **状态迁移边**：M2.9.7 §3.1 给出状态含义与结束条件，但没有给出完整有向迁移表；当前权威材料不足以证明 CREATED/SCANNING/CLASSIFYING 到各终态的全部合法边。不得将先前文档中的建议边当成已核准状态机。

## 2. 一手来源逐项证据

### 2.1 M2.9.7 Recovery session 状态语义

来源：`docs/M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md`

§3.1 的状态定义：
- CREATED：恢复会话记录已创建，尚未开始扫描；结束条件为开始核查或阻断。
- SCANNING：正在执行只读核查和证据收集；结束条件为所有目标完成分类或发生阻断。
- CLASSIFYING：证据收集结束，正在计算分类结果；结束条件为分类摘要生成或阻断。
- COMPLETED：本次范围内所有对象均可靠分类，`unresolved_count=0`；不再修改该 session。
- BLOCKED：数据库、审计、Schema、权限或关键证据问题导致无法继续；仅通过新恢复会话处理。
- ABANDONED：操作者明确结束本次核查，仍有未决项；不得伪装 COMPLETED。

同节进一步规定：
- ABANDONED 必须在同一 UoW 中写入 MANUAL_DECISION_RECORDED observation、关联 evidence_id 并追加 `execution.recovery_observation_recorded`；
- unresolved_count 保持真实未决数量；
- 不得追加 `recovery_completed`。

§11 UoW 边界进一步规定：ABANDONED 决策必须先登记人工声明 Evidence，再在同一 UoW 追加 observation 和事件；不追加 `recovery_completed`。

### 2.2 M2.9.2 物理字段

来源：`docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` § recovery_sessions。

物理列只有：
- recovery_session_id TEXT PRIMARY KEY
- host_session_id TEXT NOT NULL
- trigger TEXT NOT NULL
- status TEXT NOT NULL
- started_at_utc TEXT NOT NULL
- completed_at_utc TEXT NULL
- classification_digest TEXT NULL

该表没有 `abandoned_at_utc`、`blocked_at_utc` 或 `unresolved_count` 列。不得在当前 SQL 映射中假设这些列已经存在。

### 2.3 WP02 Gap Closure 对终态字段的明确决议提案

来源：`docs/design/clea-v1/B-02-WP02-V1-V6-SCHEMA-GAP-01-09-CLOSURE-SPEC.md` §5.6（SG-DEC-06）。

该节推荐：
- 活跃态：completed_at_utc NULL，classification_digest NULL；
- 成功完成终态：completed_at_utc NOT NULL，classification_digest NOT NULL；对应 recovery_completed 且 unresolved_count=0；
- 阻断终态：completed_at_utc NOT NULL，classification_digest NULL；对应 recovery_blocked；
- identity/start fields 不可变；completed_at 一旦写入不可更改；终态不能回退/互转；DELETE 拒绝；
- Recovery Observation UPDATE/DELETE 拒绝。

同节明确说 status 字面值与合法迁移必须复用 WP03 Recovery 状态机；当前不得添加猜测的 CHECK 值。

注意：SG-DEC-06 对 BLOCKED 的字段组合有明确推荐，但其文字没有列出 ABANDONED。本文不把该遗漏解释成 ABANDONED 属于活跃态或阻断态。

## 3. 字段组合核验矩阵

| status | completed_at_utc | classification_digest | 证据结论 |
|---|---|---|---|
| CREATED | NULL | NULL | SG-DEC-06 活跃态规则 |
| SCANNING | NULL | NULL | SG-DEC-06 活跃态规则 |
| CLASSIFYING | NULL | NULL | SG-DEC-06 活跃态规则 |
| COMPLETED | NOT NULL | NOT NULL | SG-DEC-06 + M2.9.7 §3.1/§11 |
| BLOCKED | NOT NULL | NULL | SG-DEC-06 明确推荐 |
| ABANDONED | 未决 | 建议 NULL，待决 | M2.9.7 证明仍有未决项且不得 recovery_completed；但没有定义时间字段及部分分类摘要策略 |

### 3.1 ABANDONED 的建议决议

推荐方案 A（待接受，不是既有规范事实）：
- `completed_at_utc NOT NULL`，将该字段解释为 session 结束时间，而不是“成功完成时间”；
- `classification_digest NULL`，因为会话被人工放弃时仍有未决项，不满足 COMPLETED 的最终分类摘要语义；
- 同一 UoW 仍必须先登记 user_statement Evidence，再写 MANUAL_DECISION_RECORDED observation 与 recovery_observation_recorded；
- 不追加 recovery_completed；
- 不清除未决对象，且不得把 unresolved_count 置零。

采用方案 A 的代价是列名 `completed_at_utc` 对 ABANDONED 不够准确，但无需增加新列。若不接受该语义，应新增独立终止时间字段或修订 Schema；不能将 NULL 组合默默解释为活跃态，因为 ABANDONED 已是终止状态。

### 3.2 当前 SQL 设计禁止事项

在 ABANDONED 决议被接受前：
- 不得把 `completed_at_utc IS NULL` 当作所有非 COMPLETED 状态的充分条件；
- 不得用 `completed_at_utc IS NOT NULL` 单独推导 COMPLETED；
- 不得对 ABANDONED 生成会误拒绝或误接受的 CHECK；
- 不得把 ABANDONED 产生的 MANUAL_DECISION_RECORDED observation 当作分类摘要；
- 不得创建 M2.9.7 未定义的 `recovery_abandoned` 事件。

## 4. 状态迁移边核验

M2.9.7 §3.1 是状态定义表，不是完整 transition table。它提供的结束条件只支持下列有限事实：

| 当前状态 | 来源中明确描述的后续条件 | 可否据此写死 SQL 迁移边 |
|---|---|---|
| CREATED | 开始核查或阻断 | 否；“开始核查”目标状态未被明确列为边 |
| SCANNING | 所有目标完成分类或发生阻断 | 否；未明确是否必须先经过 CLASSIFYING |
| CLASSIFYING | 分类摘要生成或阻断 | 否；未逐字指定成功/阻断事件对应的状态更新次序 |
| ABANDONED | 操作者明确结束；保留未决项 | 可确认它是终止结果；触发时允许从哪些活动状态进入仍未定义 |
| BLOCKED | 仅通过新恢复会话处理 | 可确认不能在原 session 中恢复继续；进入 BLOCKED 的全部前置状态未列全 |
| COMPLETED | 不再修改该 session | 可确认终态不可修改；不代表其他状态迁移边已穷尽 |

当前可以冻结的禁止规则：
- COMPLETED、BLOCKED、ABANDONED 均不得回退或互转（与 WP02 SG-DEC-06 的“终态不能回退/互转”一致；ABANDONED 的终态性质来自 M2.9.7 §3.1）。
- 终态 session 不得 DELETE。
- COMPLETED 必须对应 recovery_completed，且 unresolved_count=0。
- BLOCKED 在账本可信时可记录 recovery_blocked；账本不可信时不得向不可信链追加。
- ABANDONED 必须按 M2.9.7 的人工决策 UoW 记录，不追加 recovery_completed。

当前不能冻结的规则：
- CREATED → SCANNING 是否为唯一开始边；
- CREATED → BLOCKED 是否允许及其条件；
- SCANNING → CLASSIFYING 是否强制；
- SCANNING → BLOCKED、CLASSIFYING → BLOCKED 是否为全部阻断边；
- ABANDONED 是否可从 CREATED、SCANNING、CLASSIFYING 任一活动态进入；
- 是否存在状态机未在 §3.1 表中列出的中间事件/边。

因此，不应在本阶段写出声称完整的 `BEFORE UPDATE` status transition Trigger。可先实现不依赖迁移边的身份不可变、DELETE 拒绝和终态不可修改规则；状态边 Trigger 必须等待权威状态机补充。

## 5. 本轮关闭与待决项

| Decision | 结果 | 状态 |
|---|---|---|
| RAT-DEC-01：ABANDONED completed_at_utc / classification_digest | 已确认 M2.9.7 未定义，SG-DEC-06 未覆盖；提出方案 A | DECISION_REQUIRED |
| RAT-DEC-02：Recovery 完整状态迁移图 | 来源只有状态定义与结束条件，没有完整边表 | SOURCE_GAP / DECISION_REQUIRED |
| RAT-DEC-03：Trigger 错误标识 | 不属于本次 Recovery 状态证据核验范围 | OPEN |
| RAT-DEC-04：Authorization projection reducer 边界 | 由 WP03 UoW/Reducer 契约继续处理 | OPEN |
| RAT-DEC-05：R3/R4 风险等级 SQL 字面值 | 由风险枚举来源继续核对 | OPEN |
| RAT-DEC-06：复合 FK 精确列与动作 | 由字段级 DDL/FK 矩阵继续核对 | OPEN |
| RAT-DEC-07：Token EXPIRED 产生路径 | 由 Host trusted-time 规则继续处理 | OPEN |
| RAT-DEC-08：Token 消费故障注入 | 纳入 WP03 集成验收 | OPEN |

## 6. 下一步实施建议

1. 接受或拒绝 §3.1 的 ABANDONED 字段组合方案 A；在明确接受前，不生成对应 CHECK SQL。
2. 回溯 WP03 Recovery State Machine / Event Registry 的完整状态转换定义。如果该权威材料本身也只有状态枚举而无边表，则需要补充一份小型规范修订，明确所有合法边、触发事件、UoW 条件和终态规则。
3. 在状态机收敛前，先将 Recovery Trigger 设计拆成两组：
   - 可确定规则：identity immutable、终态不可修改、DELETE 拒绝、Observation append-only；
   - 待状态机规则：status CHECK、活动态迁移边、ABANDONED 入口边。
4. 完成后再合并进入唯一 authoritative Trigger Catalog；不得让候选 Trigger 名称或错误文本先于规则冻结。

## 7. 实施与安全声明

本轮只完成文档证据核验与决议提案：
- 未生成或修改 Migration SQL；
- 未修改 B-01 SQL、Manifest 或 runtime；
- 未执行 SQLite 3.37.0 测试；
- 未将方案 A 或任何迁移边标记为已批准；
- `execution_enabled=false`，所有 Executors 继续 disabled。
