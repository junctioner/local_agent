# CLEA v1 SQLite 权威基线设计

- 状态：**DESIGN BASELINE / B-01.10.2**
- 适用分支：`design/clea-v1-b01-ddl`
- 当前 DDL：`docs/design/clea-v1/database/v0001.sql`
- 当前 DDL Git Blob：`2645ce0a2674f1d9318ddc414a21e7c522b69e4c`
- 依据：B-01.10.1 静态一致性核验；本文件是设计裁定，不是 Migration 发布批准
- SQLite 最低版本：3.37.0；候选 DDL 已在精确 3.37.0 上验证执行；生产 ConnectionFactory、Fresh Init Runner、MigrationRunner、DatabaseLifecycle、Backup/Restore 和 COMMIT 结果只读分类均已实现。生产实现基线 `ef432a0ff9a0b77d3e9b474593dcb7c7e0f2fb26` 未被后续测试专用提交修改；测试专用提交 `d1bb45a3ca865f6439e95df5a7f7dc9fb83fc662` 的 295 项完整套件已在 Python 3.12 / SQLite 3.46.1、Python 3.10.12 / SQLite 3.37.2、以及 Python 3.10.12 实际链接 SQLite 3.37.0 的完整运行时全部通过；Ubuntu、Windows 完整套件及精确 3.37.0 候选 DDL 验证均通过。精确运行时的 v0001 target fingerprint 匹配，`integrity_check=ok`，`foreign_key_check=empty`。详见 B-01.10.36。

## 1. 目的与权威性

本文统一 CLEA v1 的 SQLite 数据库初始化、Schema Fingerprint、Migration Ledger、连接 PRAGMA、版本演进和当前 15 张表的目录规则。

对于 CLEA v1 Fresh-only 数据库，本文与当前分支上的 `v0001.sql` 共同构成数据库设计基线。若本文与旧版 M2.9.2 / M2.10.7 中的 Legacy TaskStore 迁移路线冲突，以本文的 Fresh-only 裁定为准。本文不授权修改 PR #102，不授权生产数据库操作，也不表示 DDL 已发布。

## 2. 数据库生命周期策略

### 2.1 允许的数据库状态

1. **Fresh Empty**：目标文件不存在，或经安全检查确认是全新、无用户 Schema 对象的空数据库；允许执行一次受控 Fresh Init。
2. **Initialized CLEA v1**：Ledger、`PRAGMA user_version`、Schema Fingerprint、Migration checksum 与预期版本完全一致；允许正常启动。
3. **Known Upgrade**：已初始化的 CLEA 数据库，且存在从当前版本到目标版本的连续、受信任、checksum 匹配的 Migration 序列；允许逐版本升级。

### 2.2 必须拒绝的状态

- 非空数据库没有 CLEA v1 Migration Ledger。
- Ledger 缺失、重复、版本跳跃、checksum 不匹配或与 `user_version` 不一致。
- Schema Fingerprint 与已登记值不一致。
- 数据库损坏、无法完成完整性核验、版本来源不明。
- 发现不属于预期 CLEA Schema 的未知用户对象，且没有显式、版本化的兼容规则。

上述情况一律 fail closed：不猜测、不自动导入、不自动修复、不重建、不覆盖原文件。Legacy TaskStore 自动识别、rename/import、历史快照转换和双 Migration Lineage 不属于 CLEA v1。

## 3. Schema Fingerprint 规范

### 3.1 两个概念必须分离

- **Schema Fingerprint**：对某一时点数据库用户 Schema 结构的 SHA-256 摘要，固定为 64 位小写十六进制字符串。
- **Schema Kind**：描述来源类别的可读枚举，例如 `empty/v0`、`clea/v1`、`clea/v2`。它不是哈希，不得写入当前 DDL 中要求 64 位十六进制的 `schema_migrations.source_schema`。

因此，`schema_migrations.source_schema` 的唯一语义确定为：**本条 Migration 执行前的数据库 Schema Fingerprint**。它不是 Migration 文件自身 checksum，也不是来源类别标签。

### 3.2 Fingerprint 算法标识

算法标识：`clea-sqlite-schema-fingerprint/v1`。

计算输入限定为 SQLite `sqlite_schema` 中所有用户定义的 Schema 对象，满足：

- 读取 `type`、`name`、`tbl_name`、`sql`。
- 排除 SQLite 内部对象（名称以 `sqlite_` 开头）。
- 排除 `sql IS NULL` 的自动索引记录；表级 PRIMARY KEY / UNIQUE 约束已包含在所属表的 CREATE TABLE SQL 中。
- 包含用户表、显式索引、触发器和视图（如未来版本引入视图）。
- 不包含业务表行数据、Migration Ledger 行数据、WAL 文件内容、数据库文件物理页布局或运行时 PRAGMA 值。
- 对记录按 `type`、`name`、`tbl_name` 的二进制字节序升序排序。
- 字符串统一 UTF-8；仅将 CRLF/CR 换行归一为 LF；对 SQL 字段去除首尾空白，不做可能改变语义的内部空白折叠或 SQL 重写。
- 将算法标识与排序后的记录编码为 UTF-8 的确定性 JSON（RFC 8785 JCS），再计算 SHA-256。

概念输入结构：

```json
{
  "algorithm": "clea-sqlite-schema-fingerprint/v1",
  "objects": [
    {"type":"table","name":"...","tbl_name":"...","sql":"..."}
  ]
}
```

实现必须固定 JCS 实现和 UTF-8 处理，并提供跨测试向量。禁止用 `SELECT *` 的未排序结果直接 hash，禁止把 SQLite 数据库文件整体 hash 当作 Schema Fingerprint。

### 3.3 空库指纹与自引用问题

- Fresh Init 前的空 Schema Fingerprint 是按上述算法对空 `objects` 集合计算的 SHA-256；不得使用空字符串、全零值或人为常量代替。
- Fresh Init 的首条 Ledger 记录，其 `source_schema` 记录该空库指纹。
- 后续 Migration 的 `source_schema` 记录该 Migration 开始前的当前 Schema Fingerprint。
- Fingerprint 只读取 `sqlite_schema` 结构，不读取 `schema_migrations` 的数据行；因此 Ledger 写入 `source_schema` 不会形成递归自引用。
- 由于 `schema_migrations` 表本身是 Schema 对象，Fresh Init 执行完 DDL 后、写入 Ledger 前的 fingerprint 与空库 fingerprint 不同。Fresh Init 必须按定义记录**Migration 开始前**的空库指纹，不得误取 DDL 已执行后的中间结构指纹。

### 3.4 Schema Kind 的存放

Migration Manifest 必须提供独立字段 `source_schema_kind`，并与 `source_schema` fingerprint 同时存在。建议值：

- Fresh Init：`empty/v0`
- 后续升级：`clea/v1`、`clea/v2` 等

Manifest 字段不等于数据库表字段。当前 `schema_migrations` 表没有 `source_schema_kind` 列；不得擅自把它塞入 `source_schema`。如果未来运行时确实需要持久化 Schema Kind，必须通过新的 Migration 增加字段，不得原地改变既有列语义。

## 4. SQLite 连接与 PRAGMA 执行契约

### 4.1 ConnectionFactory：事务外执行

每个新连接按以下顺序配置并读取核验：

1. 打开连接并设置预期读写模式。
2. 设置 `PRAGMA foreign_keys=ON`。
3. 立即读取 `PRAGMA foreign_keys`，必须等于 `1`；否则关闭连接并失败。
4. 配置并读取核验适用的连接参数：`busy_timeout`、`trusted_schema`、`recursive_triggers` 等。
5. 仅在连接配置核验完成后，才允许开始事务。

连接级配置不得依赖在事务内执行 PRAGMA。只读连接必须以只读方式打开，不得通过启动流程隐式执行 DDL 或 Migration。

### 4.2 MigrationRunner：事务边界

1. 校验运行时 SQLite 版本 >= 3.37.0。
2. 确认连接已通过 ConnectionFactory 配置；再次断言 `foreign_keys=1`。
3. 计算 Migration 前 Schema Fingerprint。
4. 执行 `BEGIN IMMEDIATE`。
5. 逐条执行经过审核的 Migration SQL 语句。
6. 写入该 Migration 对应的 Ledger 行；`source_schema` 使用第 3 节定义的事务前 fingerprint。
7. 同一事务内设置对应的 `PRAGMA user_version`。
8. 在提交前执行该版本要求的结构、外键和数据不变量检查。
9. 全部通过后 COMMIT；任一步失败必须 ROLLBACK。

不得使用 Python `sqlite3.executescript()` 承载需要原子性的 Migration，因为其事务行为可能隐式提交。不得在 Migration SQL 中依赖 `PRAGMA foreign_keys=ON` 改变已开启事务的外键状态。

### 4.3 DDL 中 PRAGMA 的处置

当前候选 `v0001.sql` 不包含连接级 PRAGMA。外键启用及核验由 ConnectionFactory 在事务外负责；版本化 DDL 不承担连接初始化职责。不得通过 Runner 对 SQL 文本做不透明的动态剥离来掩盖连接配置问题。

### 4.4 其他连接参数

WAL、`synchronous=FULL`、`busy_timeout`、`trusted_schema=OFF`、`recursive_triggers=ON`、只读连接和 Online Backup 属于连接/运行时基础设施契约，不属于 Schema Fingerprint。各参数必须标明作用域（连接级或数据库持久级）、设置时机、读取核验方式及失败行为，并由独立测试验证；不得仅凭 DDL 执行成功宣称通过。

## 5. Fresh Init 与版本规则

### 5.1 Fresh Init（当前 v0001）

`v0001.sql` 是当前 Fresh-only Schema 的初始 DDL 候选文件，不是旧 M2.10.7 的 v1，也不是已发布 Migration。

Fresh Init 必须作为一个原子事务完成：

1. 事务前完成 SQLite 版本、连接 PRAGMA 和空库状态核验。
2. 记录事务前空库 Schema Fingerprint。
3. `BEGIN IMMEDIATE`。
4. 执行 v0001 DDL，创建全部 Schema 对象。
5. 按事件触发器约束写入唯一的 `SYSTEM_GENESIS` Event。
6. 写入 `installation_metadata`，其 checkpoint 与 Genesis Event 一致。
7. 写入 `schema_migrations` 首条记录（version=1、固定 migration name、DDL checksum、执行时间、空库 source fingerprint）。
8. 设置 `PRAGMA user_version=1`。
9. 核验表/索引/触发器、Ledger、Genesis、metadata checkpoint、外键和完整性不变量。
10. COMMIT。

Genesis、metadata、Ledger 或 user_version 任一步失败，必须整体回滚；不允许留下半初始化数据库。

### 5.2 后续 Migration

- 后续版本按整数连续递增：2、3、4……
- 每个 Migration 有唯一、不可变的文件名和 SHA-256 checksum。
- 一个 Migration 一个事务；DDL/DML、Ledger 记录和 `user_version` 同事务提交。
- 执行前核对前置版本、前置 Schema Fingerprint、Migration checksum。
- 已发布 Migration 不得原地修改；任何修复必须创建新版本。
- 不允许跳过版本、不允许重放已登记版本、不允许通过修改 Ledger 伪造升级完成。

### 5.3 版本权威来源

启动时必须交叉核对：

- Migration Ledger 中连续的已应用版本及 checksum；
- `PRAGMA user_version`；
- 当前 Schema Fingerprint；
- 当前版本预期 Schema Catalog。

任一不一致均拒绝写入并报告诊断信息。不得只信任 `user_version` 或只信任 Ledger。

## 6. 当前 v0001 Schema Catalog

以下目录从当前候选 SQL 的 CREATE TABLE 语句逐项提取。表职责是根据字段和关系归纳的设计分类，不替代上层领域事件/状态机契约。字段顺序与 DDL 保持一致；约束的完整细节以 SQL 原文为准。

| 表 | 字段（按 DDL 顺序） | 结构职责 |
|---|---|---|
| `installation_metadata` | `singleton_id`, `installation_id`, `database_id`, `created_at_utc`, `last_event_sequence`, `last_event_hash`, `baseline_id`, `metadata_version` | 单实例安装身份与事件链 checkpoint |
| `schema_migrations` | `version`, `name`, `checksum_sha256`, `applied_at_utc`, `execution_ms`, `source_schema` | 不可变 Migration Ledger |
| `tasks` | `task_id`, `request_id`, `payload_sha256`, `operation_id`, `status`, `priority`, `created_at_utc`, `updated_at_utc`, `authorized_at_utc`, `started_at_utc`, `completed_at_utc`, `last_event_sequence`, `failure_code` | 任务主记录与生命周期 |
| `authorization_decisions` | `authorization_id`, `task_id`, `decision`, `policy_id`, `policy_version`, `operation_id`, `resource_scope_json`, `request_digest`, `decided_at_utc`, `expires_at_utc`, `reason_code`, `created_at_utc` | 授权决策及其请求绑定 |
| `ingress_receipts` | `receipt_id`, `task_id`, `request_id`, `source_message_id`, `protocol_block_index`, `payload_sha256`, `received_at_utc`, `source_session_id`, `receipt_status` | 入站协议块接收与去重凭据 |
| `confirmations` | `confirmation_id`, `task_id`, `authorization_id`, `decision`, `operation_id`, `resource_scope_json`, `request_digest`, `policy_version`, `created_at_utc`, `expires_at_utc`, `decided_at_utc`, `confirmation_source`, `reason_code` | 人工/外部确认状态及授权绑定 |
| `attempts` | `attempt_id`, `task_id`, `attempt_number`, `authorization_id`, `status`, `executor_type`, `executor_instance_id`, `execution_nonce`, `input_digest`, `created_at_utc`, `prepared_at_utc`, `started_at_utc`, `heartbeat_at_utc`, `finished_at_utc`, `process_id`, `process_created_at_utc`, `exit_code`, `failure_code`, `last_event_sequence` | 任务执行尝试与执行器运行信息 |
| `capability_tokens` | `capability_token_id`, `task_id`, `attempt_id`, `authorization_id`, `token_sha256`, `executor_type`, `executor_instance_id`, `operation_id`, `resource_scope_json`, `parameter_digest`, `status`, `issued_at_utc`, `expires_at_utc`, `consumed_at_utc`, `revoked_at_utc` | 限定任务/尝试/授权的能力凭据摘要与生命周期 |
| `operation_idempotency` | `idempotency_id`, `attempt_id`, `operation_key`, `operation_id`, `parameter_digest`, `status`, `created_at_utc`, `updated_at_utc`, `completed_at_utc`, `result_digest`, `failure_code` | 执行操作幂等键与结果状态 |
| `events` | `event_sequence`, `event_id`, `event_type`, `event_version`, `aggregate_type`, `aggregate_id`, `task_id`, `attempt_id`, `correlation_id`, `causation_event_id`, `occurred_at_utc`, `recorded_at_utc`, `payload_json`, `payload_sha256`, `previous_hash`, `event_hash` | 追加式事件日志与哈希链 |
| `results` | `result_id`, `task_id`, `attempt_id`, `result_type`, `content_json`, `content_sha256`, `created_at_utc` | 执行结果记录 |
| `artifacts` | `artifact_id`, `result_id`, `artifact_type`, `display_name`, `storage_key`, `sha256`, `size_bytes`, `media_type`, `status`, `created_at_utc`, `published_at_utc`, `expires_at_utc`, `deleted_at_utc` | 结果关联的文件/制品元数据及生命周期 |
| `deliveries` | `delivery_id`, `result_id`, `destination_id`, `delivery_key`, `status`, `payload_sha256`, `attempt_count`, `created_at_utc`, `updated_at_utc`, `delivered_at_utc`, `last_error_code`, `receipt_json` | 结果向目标端投递的状态与回执 |
| `recovery_sessions` | `recovery_session_id`, `recovery_type`, `status`, `host_instance_id`, `started_at_utc`, `finished_at_utc`, `scope_json`, `observations_count`, `failure_code`, `last_event_sequence` | 恢复/核查会话及进度 |
| `recovery_observations` | `observation_id`, `recovery_session_id`, `subject_type`, `subject_id`, `observation_type`, `observed_at_utc`, `outcome`, `evidence_json`, `evidence_sha256`, `source` | 恢复会话中的观察证据 |

全部 15 张表均为 SQLite `STRICT` 表。字段级 CHECK、UNIQUE、PRIMARY KEY、FOREIGN KEY 和复合关系以 DDL 为精确来源；本目录不将其简化描述替代约束本身。

### 6.1 显式索引目录

当前 SQL 定义 25 个显式索引：

`ix_tasks_status_created`, `ix_tasks_updated`, `ix_receipts_task`, `ix_auth_task_created`, `ix_confirmations_task_expiry`, `ix_attempts_status_created`, `ix_attempts_executor_status`, `ix_capability_status_expiry`, `ix_events_task_sequence`, `ix_events_attempt_sequence`, `ix_events_aggregate_sequence`, `ix_artifacts_result_status`, `ix_deliveries_status_updated`, `ix_recovery_status_started`, `ix_observations_session_time`, `ix_auth_task_fk`, `ix_confirmations_auth_task_fk`, `ix_attempts_auth_task_fk`, `ix_capability_attempt_task_fk`, `ix_capability_auth_task_fk`, `ix_idempotency_attempt_fk`, `ix_events_causation_fk`, `ix_results_attempt_task_fk`, `ix_deliveries_result_fk`, `ix_observations_session_fk`。

索引列、顺序、排序方向和 partial predicate 以 DDL 原文为准；新增/删除索引属于 Schema 变更，必须通过新 Migration。

### 6.2 触发器目录

当前 SQL 定义 65 个触发器：

`trg_schema_migrations_no_update`, `trg_schema_migrations_no_delete`, `trg_schema_migrations_contiguous_insert`, `trg_events_no_update`, `trg_events_no_delete`, `trg_events_sequence_and_chain`, `trg_authorization_no_update`, `trg_authorization_no_delete`, `trg_confirmations_state_transition`, `trg_confirmations_identity_immutable`, `trg_confirmations_no_delete`, `trg_results_no_update`, `trg_results_no_delete`, `trg_recovery_observations_no_update`, `trg_recovery_observations_no_delete`, `trg_installation_identity_immutable`, `trg_installation_metadata_no_delete`, `trg_metadata_insert_requires_genesis`, `trg_events_no_second_genesis`, `trg_events_checkpoint_precondition`, `trg_events_update_checkpoints`, `trg_installation_checkpoint_valid`, `trg_task_checkpoint_valid`, `trg_attempt_checkpoint_valid`, `trg_recovery_checkpoint_valid`, `trg_tasks_initial_state`, `trg_attempts_initial_state`, `trg_confirmations_initial_state`, `trg_capabilities_initial_state`, `trg_artifacts_initial_state`, `trg_deliveries_initial_state`, `trg_recovery_sessions_initial_state`, `trg_idempotency_initial_state`, `trg_tasks_identity_immutable`, `trg_tasks_state_transition`, `trg_tasks_terminal_invariants`, `trg_attempts_identity_immutable`, `trg_attempts_state_transition`, `trg_attempts_start_requires_capability`, `trg_attempts_confirmation_gate`, `trg_attempts_timestamp_invariants`, `trg_capabilities_identity_immutable`, `trg_capabilities_state_transition`, `trg_capability_consume_requires_starting`, `trg_artifacts_identity_immutable`, `trg_artifacts_state_transition`, `trg_artifacts_lifecycle_timestamps`, `trg_deliveries_identity_immutable`, `trg_deliveries_attempt_count_monotonic`, `trg_deliveries_state_transition`, `trg_recovery_identity_immutable`, `trg_recovery_state_transition`, `trg_observations_only_during_recovery`, `trg_observations_increment_count`, `trg_recovery_observation_count_guard`, `trg_idempotency_identity_immutable`, `trg_idempotency_state_transition`, `trg_confirmation_matches_authorization`, `trg_confirmation_terminal_immutable`, `trg_capability_issue_binding`, `trg_attempt_start_capability_exact_binding`, `trg_task_timestamp_invariants`, `trg_delivery_sending_increments_attempt`, `trg_delivery_terminal_receipt`, `trg_idempotency_terminal_fields`。

触发器负责不可变性、合法状态转换、事件序列/哈希链 checkpoint、Genesis 唯一性、授权/确认/能力绑定、执行启动门禁、恢复观察计数和投递/幂等终态约束。每个触发器的精确 WHEN 条件、OLD/NEW 比较和错误文本必须以 SQL 定义为准；未来应将触发器行为纳入自动化正反向测试，不以名称清单代替测试。

## 7. DDL 工件差异与后续修订

以下两项此前提出的 DDL 修订已落实到当前候选工件：
- `v0001.sql` 不包含连接级 PRAGMA；外键配置由 ConnectionFactory 在事务外执行。
- SQL 头部引用本权威基线，并明确 `source_schema` 是 Migration 执行前的 Schema Fingerprint。

仍需持续维护的验证/设计事项：
1. 保持 Schema Fingerprint 固定测试向量覆盖空库、真实 Fresh DDL、显式索引/触发器变化和规范化边界；不能仅依赖一次 live fingerprint 计算。
2. Migration Manifest 必须独立定义 `source_schema_kind`，不得改变当前数据库列 `source_schema` 的 fingerprint 语义。
3. 将 15 表、25 索引、65 触发器清单与 DDL 的自动化对照作为防漂移检查；目录更新必须与 SQL 同步。

即使最低版本 DDL 执行验证已通过，`v0001.sql` 仍是 Fresh Init candidate，不得标记为 released。

## 8. 必须完成的验证

### 静态验证
- Catalog 中的表、字段、索引、触发器名称与 SQL 完全一致。
- 所有外键引用目标存在，复合外键列顺序一致。
- 所有状态字段允许值、状态转换触发器和终态约束相互一致。
- Manifest 的前置版本、source_schema_kind、source fingerprint、artifact checksum 彼此一致。

### 运行时验证
- 生产 ConnectionFactory、MigrationRunner、Fresh Init Runner 的最低版本完整运行时验证：Actions run `49435858300` 在 Python 3.10.12 实际链接 SQLite 3.37.0 的环境中运行扩展后的完整 B-01 套件（295 tests，0 failures/errors/skipped），并核验 v0001 target fingerprint；`integrity_check=ok`，`foreign_key_check=empty`。该运行对应测试专用提交 `d1bb45a`，生产实现仍为 `ef432a0`。Ubuntu、Windows、Near-Minimum Runtime 和精确 SQLite 3.37.0 候选 DDL 验证也全部通过（详见 B-01.10.36）。
- SQLite 当前支持版本回归。
- Fresh Init 单事务原子性和各步骤失败注入。
- Migration checksum、连续版本、Ledger、user_version、fingerprint 一致性。
- 外键 enforcement、WAL/同步级别、只读连接、busy timeout、trusted_schema、recursive_triggers。
- `integrity_check`、`foreign_key_check`。
- Online Backup/Restore 隔离验证。
- 65 个触发器对应的正向/反向状态机测试。

## 9. B-01.10.2 裁定

本文件完成以下设计收敛：

- `source_schema` 固定为 Migration 执行前 Schema Fingerprint；来源类别移至 Manifest 的 `source_schema_kind`。
- Schema Fingerprint 算法、输入对象集合、排序、规范化及空库处理规则已定义。
- ConnectionFactory 的事务外 PRAGMA 与 MigrationRunner 的事务内执行边界已定义。
- Fresh Init、后续 Migration 和版本权威来源已定义。
- 当前候选 DDL 的 15 表、25 索引、65 触发器目录已建立。

仍未完成：操作系统崩溃/断电条件下的 WAL 持久性证明、存储缓存/介质故障证明、Windows 目录项持久性，以及更广泛的生产运行运维验证。生产实现基线 `ef432a0` 对应的扩展测试提交 `d1bb45a` 的 295 项测试已在 Python 3.12 / SQLite 3.46.1、Python 3.10.12 / SQLite 3.37.2 和 Python 3.10.12 / 精确 SQLite 3.37.0 完整运行时通过；Ubuntu、Windows 和候选 DDL 验证也全部通过。新增覆盖 writer contention 下的 busy timeout，以及备份/恢复发布后目录 fsync 失败的结果分类。详见 B-01.10.36。OS crash、power loss 和介质/缓存失效的验证边界详见 B-01.10.37。

因此，**B-01.10.2 设计文档产出完成；B-01 整体仍为 PARTIAL / BLOCKED_FOR_ARTIFACT_UPDATE。不得关闭 B-01，不进入 B-02。**


## 10. B-01.10.32 durability/failure-model clarification

See [B-01.10.32-DURABILITY-AND-FAILURE-MODEL.md](B-01.10.32-DURABILITY-AND-FAILURE-MODEL.md) for the explicit evidence matrix.

The committed-WAL abrupt-process-exit test proves recovery after a child process exits without cleanup while the OS remains running. It does not simulate an OS crash, power loss, storage-controller cache loss, or media failure. `synchronous=FULL` is configured and verified, but lower storage layers must honor flush semantics for its durability contract to hold.

Online backup/restore flushes the temporary database file and atomically publishes it; POSIX additionally fsyncs the destination directory. The current Windows implementation skips directory fsync. No universal power-loss guarantee is claimed for backup publication.

Accordingly, B-01's remaining durability gate is explicitly **unverified** for OS crash, sudden power loss, storage cache loss, and filesystem/media failure. A process-exit test must not be used as a substitute for those failure models.


## 11. Current durability follow-up evidence

- [B-01.10.32-DURABILITY-AND-FAILURE-MODEL.md](B-01.10.32-DURABILITY-AND-FAILURE-MODEL.md) now records both committed-WAL recovery and uncommitted-WAL rollback after abrupt process exit. Both tests are process-termination tests with the operating system still running.
- [B-01.10.34-WINDOWS-DIRECTORY-FLUSH-BOUNDARY.md](B-01.10.34-WINDOWS-DIRECTORY-FLUSH-BOUNDARY.md) records why the current Windows path does not claim directory-entry durability: Microsoft documents opening directory handles with `FILE_FLAG_BACKUP_SEMANTICS`, but does not explicitly document `FlushFileBuffers` as a supported directory-handle flush operation. The implementation therefore continues to skip Windows directory fsync.
- Previously verified code commit: `43bb57c6f3757837ebf51e948792463001b49d3c` (289 tests passed on exact SQLite 3.37.0; Actions run `49432956813`; see B-01.10.35). Production implementation baseline: `ef432a0ff9a0b77d3e9b474593dcb7c7e0f2fb26`. Expanded test-only commit: `d1bb45a3ca865f6439e95df5a7f7dc9fb83fc662`. Database Tests run `49435858194`, Near-Minimum Runtime run `49435858136`, Exact SQLite 3.37.0 Runtime run `49435858300`, and SQLite Verification run `49435858134` all passed; each complete suite ran 295 tests with 0 failures/errors/skips. The exact-minimum job proved Python 3.10.12 uses SQLite 3.37.0, verified the target fingerprint, and reported clean integrity/foreign-key checks.
- B-01.10.36 code/test changes: `3930ad2d5a642914b4b3af72ed6a7505718b013c` (publication outcome classification), `cc2647cf58542984afd509fdd5f3fa840223bdcd` (backup/restore fault-injection tests), `846ecb29e8be163f62f328517a4d1c037fbad031` (busy-timeout contention test), and `ef432a0ff9a0b77d3e9b474593dcb7c7e0f2fb26` (Windows path normalization; final 292-test CI SHA). B-01.10.37 documents the OS crash/power-loss evidence boundary.

B-01 remains **PARTIAL / BLOCKED**. OS crash, power loss, storage cache loss, and filesystem/media failure remain unverified. Windows directory-entry durability remains unverified. Do not close B-01 or start B-02.
