# CLEA SQLite 唯一目标 Schema 与 Migration 版本统一方案

- 工作包：WP02 E1 / B-02 B02-R09、B02-R10
- 状态：`PROPOSAL / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 本文性质：架构统一提案；不是已批准的 Schema 决议、Migration SQL、Manifest 或运行时实现
- 依据：M2.9.2、M2.9.6、M2.10.7、M2.10.8，以及当前分支 B-01 candidate DDL、Manifest、Runner 和 B-02 Schema Crosswalk

## 1. 目标

消除当前 B-01 candidate 与 WP02/WP03 设计之间的物理 Schema、Migration 版本、Fresh Init、Genesis 和 Hash Profile 分叉，建立一条唯一、可审计、fail-closed 的 SQLite 目标基线。

本方案要回答：

1. 哪套物理 Schema 是唯一目标；
2. B-01 candidate 的保留/退役边界；
3. 空库 Fresh Init 与 legacy TaskStore 的统一入口；
4. WP02 v1–v6 的唯一版本含义；
5. WP03 Audit Ledger、Genesis、Hash Profile 的权威归属；
6. B-01 独有领域对象的处置；
7. 何种证据允许解除实现阻断。

## 2. 当前事实与证据边界

### 2.1 当前分支已存在的 B-01 工件

当前分支可见：

- `docs/design/clea-v1/database/v0001.sql`：B-01 candidate DDL；
- `host/clea_host/infrastructure/migrations/manifest-v1.json`：baseline_id=`clea-v1`，仅含 version=1；
- `host/clea_host/infrastructure/migration_manifest.py`；
- `host/clea_host/infrastructure/sqlite_fresh_init_runner.py`；
- `host/clea_host/infrastructure/sqlite_migration_runner.py`。

该 Manifest 的唯一条目为 empty/v0 → clea/v1，目标 fingerprint 为：

`11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b`

B-01 DDL 定义单表 `events`、B-01 专属 Hash Profile 和固定列式 `installation_metadata`。这些是当前分支的 candidate 实现事实，不等于 WP02/WP03 的目标基线。

### 2.2 WP02/WP03 已有设计事实

M2.10.7 定义 WP02 v1–v6 的职责：

| 版本 | 已定义职责 |
|---|---|
| v1 | 规范基础 Schema、ledger、legacy schema 检测/重命名 |
| v2 | legacy tasks/conflicts 导入，legacy results 保留只读快照 |
| v3 | Authorization、Confirmation、Capability Token |
| v4 | Execution Attempt、Idempotency、Audit Transaction/Event |
| v5 | Task/Authorization/Attempt Projections、Recovery |
| v6 | Result/Attempt 条件绑定与 guard triggers |

M2.9.2 定义的事件持久化模型为 `audit_transactions + audit_events`，`installation_metadata` 为 key/value 模型。M2.10.8 / M2.9.6 将 WP03 Audit Ledger 定义为唯一权威事件事实，并规定独立 Genesis、canonicalization 与 hash profile 语义。

### 2.3 已确认的不兼容

- B-01 `events` 与 WP03 `audit_events` 不是同一物理契约。
- B-01 与 WP03 使用不同的 hash domain separator、Genesis 语义和 canonical input。
- B-01 固定列 metadata 与 WP02 key/value metadata 不等价。
- B-01 `tasks` 与 WP02 `tasks + task_revisions` 不等价。
- WP02 的五类 Projection 在 B-01 candidate 中没有同名独立表。
- 当前分支没有发现 WP02 v1–v6 的六份可执行 Migration SQL 和对应独立 Manifest。

以上结论来自当前分支文件和设计文档的静态审查；没有执行跨版本数据库迁移，也没有访问用户活动数据库。

## 3. 唯一目标模型提案

<badge color="success">推荐目标</badge>

**建议将 M2.9.2 WP02 物理 Schema + M2.9.6/M2.10.8 WP03 Audit Ledger 作为 CLEA Host SQLite 唯一目标模型。**

规范事件持久化只允许一套：

- `audit_transactions`：事务组边界、purpose、期望事件数和序号范围；
- `audit_events`：唯一权威追加式事件事实；
- WP03 定义的 Genesis、Event Schema Registry、Canonical Event 和 Hash Profile；
- WP02 定义的 `installation_metadata` key/value 元数据模型；
- WP02 定义的 Task Revision、Authorization、Attempt、Idempotency、Result、Evidence、Recovery 和五类 Projection 模型。

不得在最终数据库中并行维护 B-01 `events` 与 WP03 `audit_events` 两套权威账本。不得把 B-01 event hash、zero hash 或 SYSTEM_GENESIS 记录转换后冒充 WP03 原生历史。

选择依据：
1. WP03 已明确将 `audit_events` 作为唯一权威事件事实；
2. WP02 v4 已明确承担 Audit Transaction/Event 的 Schema 职责；
3. WP02 v5 已明确承担独立 Projection 与 Recovery Schema；
4. B-01 DDL 在当前基线中仍标注为 candidate，而非已发布 Migration；
5. 继续以 B-01 为目标将迫使 WP02/WP03 改写其权威契约，影响范围明显更大。

本节是推荐决策，不构成用户或项目的正式批准。

## 4. B-01 candidate 的处置提案

建议采用 **冻结并退役为非权威候选基线**，而不是把它重编号或直接改造成 WP02 v1。

具体规则：

1. 保留 B-01 DDL、Hash 实现、测试和历史 CI 证据，供审计和差异追踪；不得删除历史证据。
2. 在文档和代码入口显式标记 B-01 candidate 为 superseded / non-authoritative；不得再作为新安装数据库的默认 Fresh Init。
3. B-01 原 `clea-v1` Manifest、fingerprint、`events` DDL 与 WP02 v1 不得共用同一版本身份。
4. 不得把当前 B-01 Manifest 的 version=1 解释为 WP02 v1；也不得将 B-01 fingerprint 复用为 WP02 schema fingerprint。
5. 不在当前 B-01 数据模型上追加 `audit_events` 作为第二套账本。
6. 待 WP02 统一决议完成后，新的规范 Manifest 应有独立、明确的 baseline identity；baseline ID、目录和包版本命名在实施前统一确定。

### 4.1 B-01 真实数据库的边界

仓库状态不能证明用户机器上从未创建或使用过 B-01 数据库。因此本提案不声称“没有历史数据”。

推荐默认策略：
- 本项目新发布路径只支持空库 Fresh Init 和 WP02 明确支持的 legacy TaskStore；
- B-01 candidate 数据库不自动升级、不自动重建、不自动转换；识别到 B-01 特征时 fail closed；
- 若未来确认存在必须保留的 B-01 数据库，另立只读识别、备份、导出/转换方案；保留原库和原始摘要，不宣称 B-01 hash chain 与 WP03 hash chain 原生连续；
- 用户此前提出不把历史数据兼容作为当前收敛重点，因此不在本轮设计通用 B-01 历史迁移。但这不等于可以静默覆盖或删除可能存在的数据库。

## 5. 唯一 Migration 版本拓扑提案

建议 WP02 v1–v6 成为唯一规范 Migration 序列。B-01 candidate version 不参与该序列。

```
Fresh empty/v0 ─┐
                ├─> WP02 v1 -> v2 -> v3 -> v4 -> v5 -> v6
Known legacy ───┘

B-01 candidate DB ──> detect -> FAIL_CLOSED / maintenance-only
```

### 5.1 Fresh Init

空库初始化不再由独立 B-01 Fresh Init Runner 创建一套 clea/v1 后再尝试拼接 WP02。

推荐规则：
1. 受控 Host 初始化流程识别严格空库；
2. 以 `empty/v0` 为 source schema kind；
3. 按顺序应用 WP02 v1、v2、v3、v4、v5、v6；
4. 每个版本的 DDL/DML、Migration Ledger 和 `PRAGMA user_version` 在同一事务提交；
5. 每步校验 checksum、source/target fingerprint、约束和不变量；
6. WP03 Genesis 与初始 Audit Ledger 状态必须按 WP03 规范在明确的原子初始化边界中建立；不得使用 B-01 SYSTEM_GENESIS；
7. 在最终 v6 postflight 全部通过前，不开放业务写入。

是否将 Genesis 创建放在 v4（首次创建 audit ledger）或 Fresh Init 的 v4 阶段同一事务，必须由 WP02/WP03 联合接口契约确定；本提案不擅自指定事件内容或序号细节。

### 5.2 Legacy TaskStore

- 只支持 M2.10.7 已定义的精确 legacy TaskStore 识别路径；
- v1 识别、重命名和规范基础结构建立遵循 M2.10.7；
- v2 导入 tasks/conflicts，legacy results 保留只读快照；
- 未知、部分、结构漂移或无法识别的库一律 fail closed；
- 不将 B-01 candidate 数据库归类为 legacy TaskStore；
- 迁移前必须备份，迁移后核验行数、主键、摘要、ledger、fingerprint、外键和完整性。

### 5.3 版本权威

规范安装完成后的版本权威必须同时满足：
- Manifest 中版本连续；
- schema_migrations ledger 与 Manifest checksum 一致；
- `PRAGMA user_version` 与 ledger 最高版本一致；
- 当前 Schema Fingerprint 与该版本预期值一致；
- WP03 Genesis、hash profile metadata 和 audit chain head 与事件账本状态一致。

任何不一致均拒绝业务写入，不自动修复、不跳版本、不改写已应用 Migration。

## 6. Fresh Init、Genesis 与 Hash Profile 统一规则

### 6.1 唯一 Genesis

WP03 的 Genesis 规范是唯一目标。必须从 M2.9.6/M2.10.8 提取并固化：
- genesis version；
- 固定 genesis hash；
- 首个业务事件的 sequence 规则；
- canonicalization version；
- hash algorithm/version；
- hash profile ranges 的初始记录方式；
- 空账本 head 的计算与验证规则。

B-01 的 64 个零值前序摘要和 `SYSTEM_GENESIS` 事件只属于 B-01 candidate，不得沿用为 WP03 Genesis。

### 6.2 Hash Profile

- WP03 `CLEA-AUDIT-EVENT-HASH-V1\0` profile 是目标写入 profile（具体 profile 标识及版本以 WP03 原文和固定测试向量为准）。
- B-01 `CLEA-SQLITE-EVENT-HASH-V1\0` profile 不得被登记为 WP03 历史区间。
- 不允许通过修改 domain separator、previous hash 或 metadata 将旧 digest 伪装成新 profile digest。
- Event Schema Registry 与 Hash Profile Registry 分开版本化：event payload schema 版本不等于 hash profile 版本。
- Hash Profile 变更必须追加式记录生效区间，不得覆盖既有区间。

### 6.3 原子性

Audit transaction、transaction group 内全部 audit events、业务记录和受影响的 Projection 必须遵循 WP03 UoW 契约在同一 SQLite transaction 中提交。Genesis/Fresh Init 的原子边界也必须写入 WP02/WP03 联合测试矩阵。

## 7. Schema 范围差异与 B-01 独有表

B-01 candidate 独有表包括：

`authorization_decisions`、`ingress_receipts`、`confirmations`、`attempts`、`operation_idempotency`、`events`、`artifacts`、`deliveries`。

不能因为 WP02 目标表名不同，就静默丢弃这些功能；也不能仅因 B-01 已实现，就自动将它们加入规范 Schema。

建议处置：

| B-01 对象 | 目标处置建议 | 需要补齐的契约 |
|---|---|---|
| authorization_decisions | 由 WP02 authorization_requests / policy / authorization 模型取代；不按原表迁移 | 字段、状态、不可变快照及事件映射 |
| ingress_receipts | 暂列范围决议项；若仍需要协议块接收去重，定义独立领域实体/幂等边界 | CLEA protocol ingress、重复与冲突语义 |
| confirmations | 由 WP02 confirmation_views / 风险确认流程取代或重构 | 确认视图快照、challenge、prompt 证据 |
| attempts | 由 execution_attempts 取代 | 状态机、执行器绑定、事件与 projection |
| operation_idempotency | 由 idempotency_keys 取代 | scope、digest、占用/完成/冲突语义 |
| events | 退役，不与 audit_events 并行 | 历史 candidate 识别特征 |
| artifacts | 暂不默认并入 v1–v6；需明确是否与 WP02 evidence / storage artifact 同一概念 | 文件存储、生命周期、摘要、访问权限 |
| deliveries | 暂不默认并入 v1–v6；需明确是否属于当前产品范围及外部投递边界 | destination、重试、幂等、回执和副作用 |

本提案推荐将 `ingress_receipts`、`artifacts`、`deliveries` 作为三个明确的范围决议项。若确认纳入，优先定义领域契约并通过后续 Migration 加入，不挤入 v1–v6 或私自改变既有版本含义。若确认不纳入，须在功能范围记录中明确延期/取消，而不是静默删除。

## 8. Migration 工件与目录统一要求

WP02 E1 决议后，实施工件至少应包括：

```
host/clea_host/infrastructure/migrations/
  manifest.json
  v0001_baseline_schema.sql
  v0002_legacy_taskstore_import.sql
  v0003_authorization_schema.sql
  v0004_attempt_idempotency_audit_schema.sql
  v0005_projection_recovery_schema.sql
  v0006_result_attempt_binding_constraints.sql

docs/design/clea-v1/database/
  SQLITE-AUTHORITATIVE-BASELINE.md
  SCHEMA-CATALOG.md
  MIGRATION-MANIFEST-REFERENCE.md
  GENESIS-AND-HASH-PROFILE-BASELINE.md
```

说明：
- 上述为目标工件布局提案；具体文件扩展名、SQL/runner 资源加载方式需与 WP02 实际实现统一。
- Manifest 必须独立表达 `source_schema_kind`、source fingerprint、target fingerprint、artifact checksum、migration kind 和 SQLite 最低版本。
- SQL 文件一经发布不可修改；修复使用新 Migration。
- Manifest checksum 必须针对确切字节定义；禁止运行时对 SQL 文本做不透明重写。
- 每份 SQL 的完整 DDL、索引、触发器必须由机器化 Catalog 与测试矩阵覆盖。
- 不得将当前 B-01 `manifest-v1.json` 复制后只替换 artifact path 或 fingerprint。

## 9. 需要形成正式决议的事项

| 决议 ID | 事项 | 本提案建议 | 状态 |
|---|---|---|---|
| DB-DEC-01 | 唯一目标物理 Schema | M2.9.2 WP02 + M2.10.8 WP03 | 待项目决策 |
| DB-DEC-02 | B-01 candidate 处置 | 冻结并标记 non-authoritative / superseded | 待项目决策 |
| DB-DEC-03 | WP02 版本身份 | v1–v6 是唯一规范 Migration 序列；与 B-01 v1 完全隔离 | 待项目决策 |
| DB-DEC-04 | Fresh Init | 空库从 WP02 v1 连续应用至 v6；不经过 B-01 clea/v1 | 待项目决策 |
| DB-DEC-05 | Genesis / Hash | 仅使用 WP03 规范；B-01 profile 不进入新链 | 待项目决策 |
| DB-DEC-06 | B-01 既有数据库 | 不自动迁移；识别后 fail closed；若存在保留需求另立方案 | 待项目决策 |
| DB-DEC-07 | ingress_receipts | 明确保留、重构或延期 | 待产品/架构决策 |
| DB-DEC-08 | artifacts | 明确与 evidence 的边界及是否纳入 | 待产品/架构决策 |
| DB-DEC-09 | deliveries | 明确外部投递是否属于当前范围 | 待产品/架构决策 |
| DB-DEC-10 | 新 Manifest identity / 路径 | 新建独立 WP02 baseline identity，不复用 clea-v1 | 待实施前确定 |

在这些事项获得正式决议前，文档状态保持 `PROPOSAL / DECISION_REQUIRED`。不得通过代码提交、测试通过或文件命名将提案自动升级为批准决策。

## 10. WP02 E1 后续实施顺序

1. 记录 DB-DEC-01 至 DB-DEC-10 的正式选择；单人项目可由项目发起人集中作出，不要求虚构多人审批或独立责任人。
2. 依据 M2.9.2、M2.10.7、M2.10.8 生成逐表、逐列、逐约束、逐索引、逐触发器的唯一 Schema Catalog。
3. 生成 WP02 v1–v6 Migration SQL 和独立 Manifest；核对每版 source/target fingerprint。
4. 明确 Fresh Init 与 legacy TaskStore 两条路径的原子边界。
5. 明确 Genesis、初始 hash profile metadata、首个事件和 ledger 的初始化事务契约。
6. 为空库、精确 legacy、部分 legacy、B-01 candidate、未知 schema、checksum mismatch、ledger/user_version mismatch 建立 fixture。
7. 在临时数据库执行 Migration 与故障注入；检查 `integrity_check`、`foreign_key_check`、Catalog、Manifest 和哈希固定向量。
8. WP02 E1 通过后，才解除 WP02 实施门禁；WP00/WP01 前置门禁仍须满足。
9. WP02 Migration 与 WP03 接口通过后，再启动 PR03-A 至 PR03-G 运行时代码实现。

## 11. 当前实施门禁

在本提案正式裁决和 WP02 E1 证据完成前：

- 不修改 B-01 `v0001.sql`、`event_hash.py` 或现有 B-01 Manifest 来模拟兼容；
- 不创建第二套平行 `audit_events` 表；
- 不生成或发布 WP02 Migration SQL；
- 不更改现有数据库；
- 不连接用户活动数据库；
- 不运行数据转换；
- 不启动 Executor、Native Host 业务写入或外部副作用；
- 不将静态设计核对称为 SQLite 运行时验收。

当前全局安全基线保持：`execution_enabled=false`，所有 Executor disabled。

## 12. 本次交付范围

本文件仅完成唯一目标 Schema 与 Migration 版本统一提案。它没有关闭 DB-DEC-01 至 DB-DEC-10，没有生成 SQL/Manifest，没有修改运行时代码，也没有执行 SQLite 测试。

下一项可执行设计工作：在本提案决议后，生成机器可核验的 WP02 v1–v6 Schema Catalog / Migration Requirements Matrix，并以 M2.9.2 原始 DDL 和 WP03 契约逐项追溯。
