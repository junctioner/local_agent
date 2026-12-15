# WP02 Authoritative Trigger Catalog and Installation Contract (Proposal)

- 工作包：WP02 E1 / B-02
- 状态：`PROPOSED / CATALOG-COMPLETE-FOR-KNOWN-OBJECTS / SQL-NOT-YET-FROZEN`
- 目标分支：`design/clea-v1-b01-ddl`
- 适用 Schema：WP02 Migration v1–v6
- 安全基线：`execution_enabled=false`；所有 Executors disabled。
- 本文建立 Trigger 的唯一候选登记表、Migration 归属、替换规则、能力边界和验收要求。本文不宣称这些 Trigger 已存在或已执行。

## 1. 规范目标与约束

Trigger 目录必须满足：
1. 每个 Trigger 有唯一稳定名称、唯一 Catalog ID、目标表、时机、Migration、规则、固定错误标识、测试 ID。
2. 同一表同一操作不得存在依赖 SQLite 同类 Trigger 执行顺序的规则组合。
3. v6 results UPDATE guard 必须是单一 Trigger，合并 binding validation 与 immutable rejection。
4. 不得把 capability_tokens、recovery_sessions 或 Projection 误设为全表 immutable。
5. 数据库 Trigger 不能认证调用者身份；受控 reducer / Host / Transaction Coordinator 的权限边界仍由应用层和 UoW 保证。
6. Trigger SQL、名称、时机、目标表、安装 Migration、规范化 SQL digest 必须纳入 Schema Fingerprint 与 Manifest。
7. 未知来源的错误码、错误文本、SQL 语义不得伪装成已批准契约。

## 2. 名称与错误标识规则

### 2.1 稳定名称

- 已有权威 SQL 名称保持原样：`audit_events_no_update`、`audit_events_no_delete`、`audit_transactions_no_update`、`audit_transactions_no_delete`。
- 已有 WP02/WP03 文档明确命名的 results v6 Trigger 保持原样：
  - `results_attempt_binding_insert_guard`
  - `results_attempt_binding_update_guard`
  - `results_no_delete`
- 其余新名称采用 `clea_<table>_<operation>_<purpose>` 候选格式。
- 名称一经进入最终 Manifest，不得在不升级 Schema/Migration fingerprint 的情况下改名。

### 2.2 错误标识

统一采用候选标识 `CLEA_DB_<DOMAIN>_<NNN>`。本文件只登记语义标识，不宣称数值码已经存在：
- `CLEA_DB_IMMUTABLE_001`：不可变事实 UPDATE；
- `CLEA_DB_IMMUTABLE_002`：不可变事实 DELETE；
- `CLEA_DB_TOKEN_001`：token 身份字段修改；
- `CLEA_DB_TOKEN_002`：非法 token 状态迁移；
- `CLEA_DB_TOKEN_003`：token DELETE；
- `CLEA_DB_TOKEN_004`：R5 authorization 禁止签发 token；
- `CLEA_DB_RECOVERY_001`：Recovery identity 修改；
- `CLEA_DB_RECOVERY_002`：非法 Recovery 状态迁移；
- `CLEA_DB_RECOVERY_003`：Recovery session DELETE；
- `CLEA_DB_PROJECTION_001`：Projection checkpoint / object binding 不一致；
- `CLEA_DB_RESULT_001`：result 与 attempt/task 绑定不合法；
- `CLEA_DB_RESULT_002`：result UPDATE 被禁止；
- `CLEA_DB_RESULT_003`：result DELETE 被禁止；
- `CLEA_DB_METADATA_001`：genesis/profile metadata UPDATE 被禁止；
- `CLEA_DB_METADATA_002`：genesis/profile metadata DELETE 被禁止。

四个 audit Trigger 的既有 SQL 错误文本按权威原文保留，不替换为上述候选标识。其他 Trigger 的最终错误文本/码需在 SQL freeze 前统一决议。

## 3. 唯一候选 Trigger Catalog

### 3.1 v1 — baseline core schema

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误标识 | 测试 |
|---|---|---|---|---|---|---|
| TRG-001 | `clea_task_revisions_no_update` | task_revisions | BEFORE UPDATE | revision 事实不可修改 | IMMUTABLE_001 | DDL-007 |
| TRG-002 | `clea_task_revisions_no_delete` | task_revisions | BEFORE DELETE | revision 事实不可删除 | IMMUTABLE_002 | DDL-007 |
| TRG-003 | `clea_task_conflicts_no_update` | task_conflicts | BEFORE UPDATE | conflict 事实不可修改 | IMMUTABLE_001 | DDL-007 |
| TRG-004 | `clea_task_conflicts_no_delete` | task_conflicts | BEFORE DELETE | conflict 事实不可删除 | IMMUTABLE_002 | DDL-007 |
| TRG-005 | `clea_results_no_update_v1` | results | BEFORE UPDATE | v1 基础阶段禁止 result UPDATE；v6 原子替换为最终 guard | IMMUTABLE_001 | DDL-007/012 |
| TRG-006 | `clea_results_no_delete_v1` | results | BEFORE DELETE | result 不可删除；v6 保留语义并使用最终稳定名称 | IMMUTABLE_002 | DDL-007/012 |
| TRG-007 | `clea_evidence_no_update` | evidence | BEFORE UPDATE | Evidence 事实不可修改 | IMMUTABLE_001 | DDL-007 |
| TRG-008 | `clea_evidence_no_delete` | evidence | BEFORE DELETE | Evidence 事实不可删除 | IMMUTABLE_002 | DDL-007 |
| TRG-031 | `clea_installation_metadata_profile_no_update` | installation_metadata | BEFORE UPDATE | genesis_version 与 audit_hash_profile_range:* 不可更新或改名 | METADATA_001 | DDL-011 |
| TRG-032 | `clea_installation_metadata_profile_no_delete` | installation_metadata | BEFORE DELETE | genesis_version 与 audit_hash_profile_range:* 不可删除 | METADATA_002 | DDL-011 |

### 3.2 v2 — legacy import snapshot

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误标识 | 测试 |
|---|---|---|---|---|---|---|
| TRG-009 | `clea_legacy_<table>_no_update` | 每张被识别的 legacy snapshot 表 | BEFORE UPDATE | 导入快照只读 | IMMUTABLE_001 | MIG-006 |
| TRG-010 | `clea_legacy_<table>_no_delete` | 每张被识别的 legacy snapshot 表 | BEFORE DELETE | 导入快照只读 | IMMUTABLE_002 | MIG-006 |

重要限制：legacy 表名必须来自 M2.10.7 / v2 import contract 的精确 source table catalog；不能在此处发明实际表名。Manifest 必须将每张 legacy 表展开为独立 Trigger 项，不能把占位符写入 SQL 或最终 fingerprint。

### 3.3 v3 — authorization / confirmation / token

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误标识 | 测试 |
|---|---|---|---|---|---|---|
| TRG-011 | `clea_risk_notice_snapshots_no_update` | risk_notice_snapshots | BEFORE UPDATE | 风险快照不可修改 | IMMUTABLE_001 | DDL-007 |
| TRG-012 | `clea_risk_notice_snapshots_no_delete` | risk_notice_snapshots | BEFORE DELETE | 风险快照不可删除 | IMMUTABLE_002 | DDL-007 |
| TRG-013 | `clea_confirmation_views_no_update` | confirmation_views | BEFORE UPDATE | 确认视图不可修改 | IMMUTABLE_001 | DDL-007 |
| TRG-014 | `clea_confirmation_views_no_delete` | confirmation_views | BEFORE DELETE | 确认视图不可删除 | IMMUTABLE_002 | DDL-007 |
| TRG-015 | `clea_capability_tokens_identity_immutable` | capability_tokens | BEFORE UPDATE | token_id、authorization_request_id、token_hash、task_digest、resource_digest、policy_version、issued_at_utc、expires_at_utc 不可修改 | TOKEN_001 | DDL-008 |
| TRG-016 | `clea_capability_tokens_state_transition` | capability_tokens | BEFORE UPDATE | 仅允许 ISSUED→CONSUMED/EXPIRED/REVOKED；终态不可回退/互转；REVOKED 仅可从未消费 ISSUED 进入 | TOKEN_002 | DDL-008 |
| TRG-017 | `clea_capability_tokens_no_delete` | capability_tokens | BEFORE DELETE | token 事实不可删除 | TOKEN_003 | DDL-008 |
| TRG-030 | `clea_confirmation_views_snapshot_binding_guard` | confirmation_views | BEFORE INSERT | R3/R4 必须有风险快照；非空 snapshot 必须与 authorization_request_id、challenge_id 一致；R5 禁止进入确认 | CONFIRMATION_001 | DDL-011 |
| TRG-033 | `clea_capability_tokens_r5_denied` | capability_tokens | BEFORE INSERT | R5 authorization 不得签发 token | TOKEN_004 | DDL-011 |

token_state 与 consumed_at_utc CHECK 必须同时保留：CONSUMED iff consumed_at_utc NOT NULL。状态 Trigger 不得自行引入 token 续期、重签发、恢复或二次消费路径。Token 更新与 attempt/idempotency/five-event/projection/head 必须由同一 UoW 保证；行 Trigger 不能证明完整事务组。

Confirmation same-authorization snapshot 绑定优先采用复合 UNIQUE/FK；若最终 DDL 证明 SQLite FK 无法表达某个必需条件，另登记精确 BEFORE INSERT guard，不允许同时保留重复/冲突实现。R3/R4 两次真实用户操作不能由 SQLite Trigger 证明。

### 3.4 v4 — audit ledger

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误文本 | 测试 |
|---|---|---|---|---|---|---|
| TRG-018 | `audit_events_no_update` | audit_events | BEFORE UPDATE | Audit Event append-only | `audit_events are append-only` | DDL-007 |
| TRG-019 | `audit_events_no_delete` | audit_events | BEFORE DELETE | Audit Event append-only | `audit_events are append-only` | DDL-007 |
| TRG-020 | `audit_transactions_no_update` | audit_transactions | BEFORE UPDATE | Audit Transaction immutable | `audit_transactions are immutable` | DDL-007 |
| TRG-021 | `audit_transactions_no_delete` | audit_transactions | BEFORE DELETE | Audit Transaction immutable | `audit_transactions are immutable` | DDL-007 |

以上四个 Trigger 的名称、时机和错误文本来自 M2.9.2 权威 SQL，不得改名或替换错误文本。

### 3.5 v5 — Projection / Recovery

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误标识 | 测试 |
|---|---|---|---|---|---|---|
| TRG-022 | `clea_recovery_sessions_identity_immutable` | recovery_sessions | BEFORE UPDATE | recovery_session_id、host_session_id、trigger、started_at_utc 不可修改 | RECOVERY_001 | DDL-009 / REC-SM-010 |
| TRG-023 | `clea_recovery_sessions_state_transition` | recovery_sessions | BEFORE UPDATE | 仅允许 Recovery proposal §3 的九条边；终态不可回退/互转；completed_at 一旦写入不可修改 | RECOVERY_002 | DDL-009 / REC-SM-006–011 |
| TRG-024 | `clea_recovery_sessions_no_delete` | recovery_sessions | BEFORE DELETE | Recovery session 不可删除 | RECOVERY_003 | DDL-009 / REC-SM-012 |
| TRG-025 | `clea_recovery_observations_no_update` | recovery_observations | BEFORE UPDATE | Observation append-only | IMMUTABLE_001 | DDL-007 / REC-SM-018 |
| TRG-026 | `clea_recovery_observations_no_delete` | recovery_observations | BEFORE DELETE | Observation append-only | IMMUTABLE_002 | DDL-007 / REC-SM-018 |

Recovery CHECK 负责六种状态及字段组合；状态 Trigger 负责迁移边与 identity/终态保护。跨表的 unresolved_count、Evidence、observation/event 同 UoW 和 ledger trust 条件由 Transaction Coordinator/Recovery service 验证，不能伪称由单行 Trigger 完成。

Projection 的五张表为可重建读模型，不可套用全表 immutable guard。每张 Projection 必须由 reducer 按单调 sequence 更新，checkpoint event 必须与 sequence 和业务对象匹配。数据库可表达的 FK/UNIQUE 优先落约束；剩余对象归属校验由受控 reducer/IntegrityChecker 执行。除非存在数据库可验证的写入授权机制，不登记“reducer-only caller authentication trigger”，避免声称 SQLite 能识别调用者身份。

### 3.6 v6 — results final guards

| Catalog ID | Trigger name | Table | Timing | 规则 | 错误标识 | 测试 |
|---|---|---|---|---|---|---|
| TRG-027 | `results_attempt_binding_insert_guard` | results | BEFORE INSERT | source_type、attempt NULLability、attempt 存在性及同 task 绑定校验 | RESULT_001 | DDL-012 |
| TRG-028 | `results_attempt_binding_update_guard` | results | BEFORE UPDATE | 先执行与 INSERT 相同的 binding 校验；合法绑定后固定拒绝任何 UPDATE（合并 immutable guard） | RESULT_001 / RESULT_002 | DDL-012 |
| TRG-029 | `results_no_delete` | results | BEFORE DELETE | result 不可删除 | RESULT_003 | DDL-012 |

v6 必须在一个 Migration transaction 内完成：
1. preflight 检查所有历史 results 绑定；
2. 任一非法记录即 fail closed，不修复、不补 attempt、不删除数据；
3. 删除/替换 v1 results UPDATE guard；
4. 安装单一 v6 UPDATE guard；
5. 确认 DELETE guard 唯一；
6. 更新 Migration ledger、user_version、fingerprint；
7. 任一步失败整体 rollback。

禁止同一时刻存在两个 results BEFORE UPDATE guards。不得依赖 SQLite 同类 Trigger 的执行顺序。

## 4. 明确不登记为 Trigger 的规则

| 规则 | 处理方式 | 原因 |
|---|---|---|
| Confirmation view 与同授权 risk snapshot | 复合 FK/UNIQUE 优先 | 可声明式表达，避免冗余 Trigger |
| 五类 Projection reducer 身份认证 | Host/UoW 权限边界 | SQLite Trigger 不能可靠识别调用者 |
| Recovery unresolved_count=0 与 completed event 同步 | Transaction Coordinator/UoW | 需要跨记录、事件组和业务范围判断 |
| recovery_blocked 仅在 ledger trusted 时追加 | Recovery service + Audit health check | 账本不可信时不得写入伪审计事件 |
| ABANDONED Evidence + Observation + event 原子性 | UoW + Recovery service | 必须验证完整同事务集合 |
| Token 五事件事务完整性与固定顺序 | EventStore/Transaction Coordinator | 单行 Trigger 无法验证完整 hash-chained event group |
| JCS、hash chain、Genesis、sequence 连续性 | WP03 EventStore/IntegrityChecker | 不是普通行约束 |
| 用户实际确认、R3/R4 两次独立操作 | UI/Host Authorization boundary | 数据库只能验证已持久化关联，不能证明人的真实交互 |

## 5. Migration 安装顺序和替换矩阵

| Migration | 安装对象 | 特殊顺序 |
|---|---|---|
| v1 | TRG-001–008 | 表创建后安装；results v1 guards 标记为临时版本 |
| v2 | TRG-009–010 展开项 | 只对已 fingerprint 识别的 legacy snapshot 表安装 |
| v3 | TRG-011–017 | immutable guards 与 token identity/state guards 同一 Migration transaction 安装 |
| v4 | TRG-018–021 | 只安装权威 SQL 定义的四个 audit guards；Genesis/head 初始化按 WP03 Fresh Init UoW |
| v5 | TRG-022–026 | Recovery status CHECK 与 Trigger 一起安装；Projection 约束不得误作全表 immutable |
| v6 | TRG-027–029 | preflight 后原子替换 results v1 UPDATE guard |

每个 Migration 完成后必须验证：
- `sqlite_master` 中 Trigger 名称集合精确匹配本版本 Manifest；
- 每个 Trigger 的 type/table/name/SQL fingerprint 完全一致；
- 无重复名称、无未知 Trigger、无漏装 Trigger；
- 旧版被替换 Trigger 不残留；
- schema_migrations、PRAGMA user_version、manifest version 与 fingerprint 一致。

## 6. Catalog 完整性审计

当前已能形成 33 个规范 Trigger 项（TRG-001–033），但不是所有最终实例都已完全确定：
- TRG-009/010 的实际数量依赖 legacy snapshot 表 catalog；
- TRG-001–017、TRG-022–026 的稳定错误文本与最终 SQL body 尚未全部冻结；
- Confirmation 绑定优先采用复合 FK，是否仍需额外 Trigger 由最终 DDL 复核；
- Projection 的完整数据库约束需要与五张 Projection 字段定义逐表核对；
- v6 results guard 的 SQL 顺序必须在 SQLite 3.37.0 验证。

因此“29 项”是当前非 legacy 候选登记行数，不是安装后数据库中必然恰好有 29 个 Trigger 的承诺。

## 7. 必须通过的测试

| Test ID | 检查 | 预期 |
|---|---|---|
| TRG-001 | 每个 Migration 安装后精确 Trigger 名称集合 | 与 Manifest 完全一致 |
| TRG-002 | Trigger 目标表和 timing | 与 Catalog 完全一致 |
| TRG-003 | SQL normalized fingerprint | 完全匹配 |
| TRG-004 | 不可变表 UPDATE/DELETE | 拒绝且原行不变 |
| TRG-005 | capability_tokens 每个 identity 字段修改 | 拒绝 |
| TRG-006 | Token 允许状态边 | 通过 |
| TRG-007 | Token 终态回退/互转/二次消费 | 拒绝 |
| TRG-008 | Recovery 九条允许边 | 通过 |
| TRG-009 | Recovery 非法边、终态回退、DELETE | 拒绝 |
| TRG-010 | Recovery 六状态字段组合 | CHECK 正负向结果符合状态机 |
| TRG-011 | Projection 跨对象 checkpoint | FK/Reducer/IntegrityChecker 拒绝不一致 |
| TRG-012 | v6 result INSERT source_type matrix | 正负向结果符合 WP03 |
| TRG-013 | v6 result UPDATE binding 校验 | 不合法绑定先被拒绝 |
| TRG-014 | v6 result 合法绑定后 UPDATE | 固定 immutable 拒绝 |
| TRG-015 | v6 result DELETE | 拒绝 |
| TRG-016 | v1→v6 results guard 替换故障注入 | 全部 rollback，无双 UPDATE guard |
| TRG-017 | Migration 任一 Trigger 安装中断 | DDL、ledger、user_version 一起 rollback |
| TRG-018 | 精确 SQLite 3.37.0 | 记录 sqlite_version()、foreign_keys、integrity_check |
| TRG-019 | Manifest 与 sqlite_master drift | fail closed |

全部为待执行验收，不代表已经运行。

## 8. SQL Freeze 前置条件

下列事项全部完成后才允许生成可交付 Migration SQL：
1. WP02 DDL-DEC-01–12 形成明确的技术决定状态；未接受项仍明确标记，不以文档存在代替批准。
2. Recovery 状态机提案纳入 WP02 统一设计基线。
3. legacy snapshot 表名及 fingerprint catalog 精确固定。
4. 五类 Projection 逐表 checkpoint FK/Trigger/Reducer 分工完成。
5. Confirmation same-auth snapshot 复合 FK 方案通过字段级 DDL 核验。
6. Trigger 错误码/错误文本和 SQL body 冻结。
7. Trigger catalog 与 Manifest schema fingerprint 的规范化字节规则冻结。
8. SQLite 3.37.0 测试运行器可重复执行。

## 9. 安全与实施状态

- 未生成 Migration v1–v6 SQL。
- 未修改 B-01 SQL/Manifest/runtime。
- 未安装任何 Trigger。
- 未运行 SQLite 3.37.0 runtime tests。
- 未连接用户活动数据库。
- 未创建真实 attempt、未签发或消费生产 token。
- `execution_enabled=false`，所有 Executors disabled。

本文仅为 Trigger 目录与安装契约提案，不能作为 SQL 已批准、已实现或已验收的证据。
