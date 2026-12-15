# B-02 Schema Crosswalk：B-01 Fresh DDL、WP02 Migration 与 WP03 Audit Ledger

- 工作包：B-02 / B02-R09 / B02-R10
- 状态：`PROPOSED / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 本文性质：只读设计审查与迁移决策建议；不是已批准的 Schema 变更，也不是 Migration 工件

## 1. 结论摘要

当前存在两套不能直接互换的事件持久化模型：

1. B-01 候选 Fresh Init DDL（`docs/design/clea-v1/database/v0001.sql`）定义单表 `events`，并由 `installation_metadata` 保存事件链 checkpoint。
2. M2.10.7 WP02 / M2.10.8 WP03 定义 `audit_transactions + audit_events` 事务组模型；事件哈希还绑定事务元数据及独立 Genesis / Hash Profile。

这两套模型在物理表、字段、Genesis、哈希域分隔符、canonical event 输入和事务原子性表达上均有差异。**不得将 B-01 的 `events.event_hash` 当作 WP03 的 `audit_events.event_hash`，不得把 B-01 Genesis/zero hash 转换或复用为 WP03 Genesis，也不得在同一数据库中未经裁决并行维护两套权威事件账本。**

当前 B-01 `v0001.sql` 标注为 candidate DDL、未发布 Migration；WP02 文档仍将 v1–v6 作为目标迁移链，WP03 明确以 `audit_events` 为唯一权威事件事实。现阶段应冻结写入实现，先在 WP02 E1 形成唯一物理 Schema、Migration 链和历史数据策略的正式决议。

## 2. 审查输入与证据边界

本审查直接核对以下分支文件：

- `docs/design/clea-v1/database/v0001.sql`（B-01 候选 DDL）
- `host/clea_host/infrastructure/event_hash.py`（B-01 SQLite v1 Hash 实现）
- `docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`（WP02 v1–v6 设计）
- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`（WP03 权威设计）
- `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`（WP02 原始物理 DDL，§4.2/§4.3/§4.6）
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`（Genesis、Hash Profile 与 EventStore 语义）
- `docs/design/clea-v1/database/SQLITE-AUTHORITATIVE-BASELINE.md`（B-01 Schema Catalog 与 Fresh Init 规则）

证据限制：
- 已取得并核对 M2.9.2 §4.6 的完整 `audit_transactions` / `audit_events` DDL，以及 §4.2 的 key/value `installation_metadata` 定义。WP02 E1 仍须将其与实际 Migration SQL、Manifest、索引和触发器逐项复核，避免设计文档与实现工件漂移。
- 本文不声称已运行 SQLite 比对、迁移演练或历史数据转换测试。
- 不以表名相似、字段语义近似或同样使用 SHA-256 作为兼容证据。

## 3. 事件账本模型对照

| 比较项 | B-01 候选 `events` | WP03 目标 `audit_transactions + audit_events` | 结论 |
|---|---|---|---|
| 权威事件表 | 单表 `events` | `audit_events` | 不同 |
| 事务组 | 无独立事务组表/事务组字段集合 | `audit_transactions` 保存 purpose、expected count、first/last sequence、recorded_at | 结构性差异 |
| 顺序字段 | `event_sequence` | `sequence_no` | 不能仅按列重命名认定兼容 |
| 版本字段 | `event_version` | `event_schema_version` | 语义需映射并由 Registry 验证 |
| 事务内序号 | 无对应列 | `transaction_ordinal` | B-01 无法直接表达 |
| 事务关联 | 无 `transaction_id` | `transaction_id` | B-01 无法直接表达 |
| 事务目的 | 无 | `audit_transactions.purpose` | B-01 无法直接表达 |
| 事务期望事件数 | 无 | `expected_event_count` | B-01 无法直接表达 |
| 事务序号范围 | 无 | `first_sequence / last_sequence` | B-01 无法直接表达 |
| 事件记录时间 | `recorded_at_utc` | 事件和事务均有记录时间约束；同组事件时间须与事务一致 | 需定义映射/校验 |
| 事件 envelope | aggregate/correlation/causation 模型 | host_session、actor、source、outcome、reason、request_revision、authorization_request、execution_attempt 等字段 | 模型差异，非字段简单重命名 |
| 哈希前序字段 | `previous_hash` | `previous_event_hash` | 名称相近但 profile 不同 |
| Genesis | `ZERO_EVENT_HASH = 64 个 0` 作为首事件前序摘要；另写入 `SYSTEM_GENESIS` 事件 | 独立 Genesis version/hash；空账本 head 为固定 Genesis 摘要 | 不兼容 |
| 哈希域 | `CLEA-SQLITE-EVENT-HASH-V1\0` | `CLEA-AUDIT-EVENT-HASH-V1\0` | 不兼容 |
| canonical 输入 | B-01 固定 SQLite v1 envelope | WP03 canonical_event 包含 canonicalization/hash version 和关联事务元数据 | 不兼容 |
| framing | JCS + 8-byte length framing + SHA-256 | JCS + 8-byte length framing + SHA-256 | 基础技术相似不构成兼容 |
| append-only | B-01 `trg_events_no_update/no_delete` 等 | WP03 Repository 与数据库触发器双层保护 | 目标相同，物理约束需分别验证 |

## 4. B-01 现有相关结构

### 4.1 `events`

B-01 候选 DDL 定义的主要字段为：

- `event_sequence`、`event_id`、`event_type`、`event_version`
- `aggregate_type`、`aggregate_id`、`task_id`、`attempt_id`
- `correlation_id`、`causation_event_id`
- `occurred_at_utc`、`recorded_at_utc`
- `payload_json`、`payload_sha256`
- `previous_hash`、`event_hash`

该表通过外键连接 tasks/attempts/causation event；DDL 还定义事件追加与 checkpoint 相关触发器。

### 4.2 `installation_metadata`

B-01 元数据表含：
- installation_id / database_id；
- last_event_sequence / last_event_hash；
- baseline_id / metadata_version。

WP03 设计要求的 genesis_version、canonicalization_version、hash_algorithm_version、hash_profile_ranges 等 metadata 语义尚未与该候选表完成键值/版本化存储契约映射。不得通过随意复用 `baseline_id` 或 `metadata_version` 解决。

### 4.3 领域基础表

B-01 的 `tasks`、`authorization_decisions`、`attempts`、`capability_tokens`、`operation_idempotency` 等表与 WP02 v3–v6 的授权、执行尝试、幂等、结果和 Projection 目标域存在重叠，但字段名、状态枚举、关联键和约束不能仅凭概念相近视为相同。必须逐表、逐列、逐约束核对。

## 5. WP02 v1–v6 目标迁移职责

根据 M2.10.7 §7，WP02 目标迁移职责如下：

| Migration | WP02 设计职责 | 对本次冲突的影响 |
|---|---|---|
| v1 | 规范基础 Schema、ledger、legacy 检测/重命名 | 必须明确 B-01 Fresh DDL 是否属于 v1 的目标 schema |
| v2 | legacy tasks/conflicts 导入；legacy results 保留只读快照 | 不应将 B-01 的候选事件模型误当作旧版 TaskStore |
| v3 | Authorization、Confirmation、Capability Token | 与 B-01 对应表有重叠，需逐列对照 |
| v4 | Execution Attempt、Idempotency、Audit Transaction/Event | 事件账本冲突的核心迁移点 |
| v5 | Task/Authorization/Attempt Projections、Recovery | 必须明确 B-01 已有状态字段与 WP03 派生 Projection 的权威边界 |
| v6 | Result/Attempt 条件绑定及 guard triggers | 需与 B-01 results/attempts 约束逐项核验 |

WP02 设计规定 Migration 文件不可变、版本连续、Ledger 与 `PRAGMA user_version` 同事务更新；未知/部分 Schema 必须 fail closed。不得通过修改 ledger 或重写已应用 migration 来伪造迁移成功。

## 6. 必须关闭的映射清单

下列事项在 WP02 E1 前应逐项形成证据和决议：

| ID | 对象 | 必须回答的问题 | 关闭证据 |
|---|---|---|---|
| XW-01 | Schema 版本 | B-01 candidate v0001 与 WP02 v1–v6 的版本关系是什么？B-01 v0001 是否退役、重构为 v1，或作为独立候选基线？ | 唯一版本图、Manifest、source_schema_kind |
| XW-02 | 事件表 | 最终唯一权威表是 `events` 还是 `audit_events`？是否由 WP03 设计统一为 audit_events？ | 权威 DDL + Catalog + Migration |
| XW-03 | 事务组 | `audit_transactions` 的列、唯一约束、外键、触发器、事务组闭合规则 | M2.9.2 原始 DDL 与测试矩阵 |
| XW-04 | Event Envelope | B-01 envelope 字段与 WP03 actor/source/outcome/reason/request/authorization/attempt 字段的映射或废弃策略 | 逐字段映射表；不适用项明确标记 |
| XW-05 | Genesis | 是否保留 B-01 SYSTEM_GENESIS 语义；如何与 WP03 固定 Genesis 摘要及首事件 sequence=1 对齐 | Genesis 规范、固定向量、Fresh Init 原子性测试 |
| XW-06 | Hash Profile | B-01 SQLite v1 profile 是否只保留为未发布候选，或需要历史只读验证器？WP03 profile 从哪个 sequence 开始？ | profile registry、hash vectors、历史验证策略 |
| XW-07 | Metadata | last_event_sequence/hash、genesis/profile range、schema version 的权威存储键/列 | Metadata DDL、Manifest、读写一致性测试 |
| XW-08 | 基础业务表 | tasks/auth/attempt/token/idempotency/results 字段、状态枚举、FK、唯一约束差异 | 逐表差异矩阵与迁移前后不变量测试 |
| XW-09 | Projection | B-01 表内 status/last_event_sequence 是权威状态还是 Projection checkpoint？WP03 五类 Projection 是否新增专用表？ | 状态权威矩阵、Reducer/Rebuilder 测试 |
| XW-10 | 历史数据 | 若数据库曾写入 B-01 profile，如何只读验证/迁移/保留原始摘要？ | 明确的兼容路径、不可迁移条件、隔离演练 |
| XW-11 | 备份恢复 | WP02 Backup manifest 中如何记录旧/新 Schema 与 Hash Profile；WP03 未完成时如何标记 not_available | 备份/恢复跨版本测试 |
| XW-12 | 版本和发布 | 哪个 Migration 首次创建 audit_transactions/audit_events；以后如何追加 schema/hash profile | 不可变 Migration Manifest 与 checksum |

## 7. 推荐收敛方案（待正式裁决）

### 7.1 推荐原则

1. **WP03 的 `audit_events` + `audit_transactions` 作为目标事件模型。** 这是当前 WP03 权威设计明确规定的唯一事实账本。
2. **B-01 `events`/Hash Profile 不直接并入 WP03。** 现有 B-01 DDL 仍是未发布 candidate；其事件格式与 WP03 不兼容。
3. **WP02 E1 负责唯一物理 Schema 裁决。** 将 WP02 v1–v6 与 B-01 candidate 做逐表/逐约束对照，形成唯一 Migration Manifest；不在 B-02 另建第二套事件表。
4. **在无已发布 B-01 数据的前提下，优先考虑在发布前统一候选 DDL，而非设计一条生产历史数据转换路径。** 但“无已发布数据”必须由实际部署/数据证据确认，不能仅从仓库状态推断。
5. 若确有使用 B-01 profile 的数据库，必须单独定义只读验证器与受控转换策略；禁止把旧 hash 值重新计算后伪装为原始 WP03 历史事实。任何重新编码都必须保留原始摘要、来源 profile 和转换证据，且不能声称旧链与新链原生连续。
6. B-01 的 Fresh Init 事务、Schema Fingerprint、Ledger、user_version 规则继续保留为基础设施设计约束；具体 DDL 必须与最终 WP02 Manifest 同步。
7. 所有设计裁决完成前，不修改 `v0001.sql`、`event_hash.py`，不增加并行 `audit_events` 表，不创建转换脚本。

### 7.2 建议的目标迁移拓扑（仅供决策）

```
WP00 E1
  -> WP01 E1
    -> WP02 E1: 唯一 Schema / Migration Manifest 决议
      -> WP02 v1-v6 实施与隔离验收
        -> WP03 PR03-A/B/C...
```

在 WP02 E1 中应明确：
- Fresh empty DB 的唯一初始 schema；
- legacy TaskStore 的唯一识别与导入路径；
- B-01 candidate 的状态（合并、重构或退役）；
- 首次创建 audit_transactions/audit_events 的 migration 版本；
- Genesis 和 hash_profile_ranges 的初始化顺序；
- Schema Fingerprint、Migration checksum、Ledger、user_version 的一致性规则。

## 8. 不允许的处理

- 不允许把 B-01 `events` 与 WP03 `audit_events` 同时宣布为权威事件表。
- 不允许复制 B-01 event_hash 到 audit_events 并称其通过 WP03 Hash Chain。
- 不允许将全零 previous hash 替换为 WP03 Genesis hash 后仍保留原 event_hash。
- 不允许将 WP03 Genesis hash 替换为 B-01 zero hash。
- 不允许只改列名或 SQL 表名而不重算并重新验证 canonical event、transaction metadata 和 hash profile。
- 不允许修改已发布 Migration 或 schema ledger 来消除版本冲突。
- 不允许自动迁移未知、部分或不一致 Schema。
- 不允许在 WP00/WP01/WP02 E1 未通过时启动 PR03 运行时代码。
- 不允许将测试夹具、设计审查或静态比对描述为生产运行时验收。

## 9. 当前裁定与后续动作

当前可确认：
- B-01 `events` 与 WP03 `audit_events` 不是同一物理/哈希契约。
- WP03 明确要求 `audit_events` 是唯一权威事件事实。
- WP02 v4 的职责包含 Audit Transaction/Event；WP02 v5 包含 Projections。
- B-01 `v0001.sql` 是未发布 candidate，不是已发布 Migration。
- WP02 的列级原始 DDL 仍需在 WP02 E1 中以 M2.9.2 原件核验。

因此本 crosswalk 的状态为 **PROPOSED / DECISION_REQUIRED**，B02-R09/R10 尚未关闭。

下一动作：
1. 将本文件纳入 B-02 设计审查记录；
2. 在 WP02 E1 中确认唯一物理 Schema、Migration 版本图和历史数据策略；
3. 决议后再更新 B-01 Catalog/DDL、WP02 Manifest 和 WP03 适配设计；
4. 依赖门禁全部通过前，PR03-A 至 PR03-G 保持代码实现阻断。

## 10. 安全与实施边界

本文仅为静态文档审查。未连接用户活动数据库，未执行 Migration，未运行真实数据转换，未创建 token/attempt，未启动 Executor 或外部进程。全局 `execution_enabled=false`，所有 Executor 保持 disabled。


## 4.4 M2.9.2 原始物理 DDL 的列级核验补充

本次补充取得 `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`，核对到以下原始定义：

### WP02 `audit_transactions`

- `transaction_id` PRIMARY KEY
- `purpose`
- `expected_event_count`，必须大于 0
- `first_sequence`，必须大于 0
- `last_sequence`，必须不小于 first_sequence
- `recorded_at_utc`
- CHECK：`expected_event_count = last_sequence - first_sequence + 1`

### WP02 `audit_events`

- 标识与类型：`event_id`、`event_type`、`event_schema_version`
- 时间与会话：`occurred_at_utc`、`recorded_at_utc`、`host_session_id`
- 序号与事务：`sequence_no`、`transaction_id`、`transaction_ordinal`
- 业务关联：`task_id`、`request_revision`、`authorization_request_id`、`execution_attempt_id`
- 责任与结果：`actor_type`、`actor_id`、`source`、`outcome`、`reason_code`
- 内容与哈希：`payload_json`、`previous_event_hash`、`event_hash`
- UNIQUE：`sequence_no`、`(transaction_id, transaction_ordinal)`
- FOREIGN KEY：transaction_id → audit_transactions；(task_id, request_revision) → task_revisions；authorization_request_id → authorization_requests；execution_attempt_id → execution_attempts。

### WP02 `installation_metadata`

M2.9.2 §4.2 定义为 key/value 结构：`key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at_utc TEXT NOT NULL`。所需 metadata key 包含 installation_id、database_created_at_utc、last_event_sequence、last_event_hash、schema_format_version、last_clean_shutdown_at_utc。M2.9.6 进一步规定 genesis_version、canonicalization_version、hash_algorithm_version 和追加式 hash_profile_ranges 的键值语义。

### 与 B-01 的进一步物理差异

1. B-01 `installation_metadata` 使用固定列（singleton_id、installation_id、database_id、last_event_sequence、last_event_hash、baseline_id、metadata_version）；WP02/M2.9.2 使用 key/value 行模型。二者不能在不定义 key migration、唯一性和不可变策略的情况下混用。
2. B-01 `tasks` 将 request_id、payload_sha256、operation_id、status 和时间等放在单行；M2.9.2 采用 `tasks` + `task_revisions`，task 的当前 revision 通过复合外键绑定。B-01 `events` 没有 WP02 `request_revision` 关联列。
3. B-01 `events` 通过 aggregate_type/aggregate_id、correlation_id、causation_event_id 描述事件；WP02 `audit_events` 通过 host_session、actor/source/outcome/reason 和 revision/authorization/attempt 关联表达。payload 不能代替数据库级外键和字段约束。
4. B-01 的 `attempts`、`authorization_decisions`、`capability_tokens`、`operation_idempotency` 与 M2.9.2/WP02 对应领域对象的命名、状态、外键目标和 Projection 分离方式需另做逐表映射；不能把“都有 attempt/token/idempotency”视为 schema 等价。
5. M2.9.2 原始 DDL 定义了 `audit_transactions` / `audit_events`；M2.10.7 WP02 明确 v4 的职责是建立 Execution Attempt、Idempotency、Audit Transaction/Event。因此 v4 的具体 SQL/Manifest 必须以该原始 schema 为基准核验，而不能从 B-01 `events` 反推。

这次补充把“缺少 M2.9.2 原始 DDL”的证据限制解除为“原始设计 DDL 已核对；实际 Migration SQL/Manifest 的实现级核验仍待 WP02 E1”。B02-R09/R10 仍未关闭，因为唯一 Schema 版本图、B-01 candidate 的处置、Fresh Init 与 legacy 路径尚未形成正式决议。


## 4.5 全量物理表清单比对（静态提取）

从 M2.9.2 原始设计文档 SQL 片段与 B-01 `v0001.sql` 的 `CREATE TABLE` 声明提取到：

- M2.9.2：22 张表；
- B-01 candidate v0001：15 张表；
- 同名表：7 张；
- 仅 M2.9.2 出现：15 张；
- 仅 B-01 candidate 出现：8 张。

### M2.9.2 独有表

`task_revisions`、`task_conflicts`、`authorization_requests`、`risk_notice_snapshots`、`confirmation_views`、`execution_attempts`、`idempotency_keys`、`audit_transactions`、`audit_events`、`task_state_projection`、`authorization_state_projection`、`attempt_state_projection`、`result_state_projection`、`evidence_state_projection`、`evidence`，以及其余被列为 M2.9.2 独有的表项以本节清单为准。

### B-01 candidate 独有表

`authorization_decisions`、`ingress_receipts`、`confirmations`、`attempts`、`operation_idempotency`、`events`、`artifacts`、`deliveries`。

### 同名但不能推定等价的表

`schema_migrations`、`installation_metadata`、`tasks`、`capability_tokens`、`results`、`recovery_sessions`、`recovery_observations`。

特别注意：
- 同名 `tasks` 不是相同 schema：M2.9.2 通过 `task_revisions` 保存不可变 revision，并由 tasks.current_revision 复合外键绑定；B-01 tasks 将 request_id/payload digest/operation/status 等放在主表。
- 同名 `installation_metadata` 不是相同 schema：M2.9.2 为 key/value 表，B-01 为固定列 singleton 表。
- 同名 `capability_tokens`、`results`、`recovery_sessions`、`recovery_observations` 仍需比较列、状态、约束、外键和触发器；名称相同不等于可直接迁移。
- M2.9.2 明确的五类 Projection 表在 B-01 candidate 中没有同名独立表；B-01 的 tasks/auth/attempt 等主表状态字段不能自动替代 WP03 的派生 Projection。
- B-01 的 artifacts/deliveries 在 M2.9.2 当前表清单中没有同名表；需确认其功能是否保留、归属何种事实/Projection，以及是否属于本阶段范围。

### 清单完整性限制

以上数量是对两个当前文档中可见 `CREATE TABLE` 语句的静态提取结果，不是数据库运行时 `sqlite_schema` 检查，也不代表两套 SQL 已在同一 SQLite 版本上成功执行。M2.9.2 文件中如存在被引用但未内嵌的迁移 SQL/外部工件，仍需由 WP02 E1 的 Manifest 和实际 Migration 文件补齐核验。

这一全量清单进一步证明：当前问题是整个物理 Schema 代际分叉，而非仅把 `events` 重命名为 `audit_events`。WP02 E1 必须先选定唯一目标表集，再逐项定义 B-01 candidate 的合并、替代或退役。
