# WP02 v1–v6 Field-Level DDL Specification

- 工作包：WP02 E1 / B-02 B02-R09
- 状态：`DESIGN_SPEC / SOURCE_TRACEABLE / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 上位文档：
  - `B-02-WP02-V1-V6-SCHEMA-CATALOG-AND-MIGRATION-MATRIX.md`
  - `B-02-WP02-SCHEMA-GAP-01-09-CLOSURE-SPEC.md`
  - `B-02-SQLITE-UNIFIED-SCHEMA-AND-MIGRATION-STRATEGY.md`
- 权威来源：
  - `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` §3–§6
  - `M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md` §7–§8
  - `M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
  - `M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- 本文是字段级设计规范，不是可直接执行的 Migration SQL、已批准的最终 DDL 或 SQLite 运行时验收报告。

## 1. 规范范围和来源优先级

本文把 M2.9.2 的 22 张表逐字段固定为一个可追溯目录，并将 M2.9.2 原始 DDL 已明确的列、约束与 WP02 v1–v6 归属作为基线。随后列出必须补齐的数据库约束及其状态。

优先级：
1. M2.9.2 §4 的字段、SQLite 类型、PK、UNIQUE、CHECK、FK 和 STRICT 定义；
2. M2.9.2 §5 的索引、不可变性、外键和保留要求；
3. M2.9.2 §6.3–§6.4 的 migration 版本和 legacy 行为；
4. M2.10.7 §7–§8 的 Migration Runner 与 v6 guard 细节；
5. M2.10.8 / M2.9.6 的 EventStore、事务组、Hash Chain、Projection 和 Recovery 语义；
6. 本文中标记 PROPOSED 的约束增补，只有进入技术基线后才可成为正式 DDL。

如来源没有定义的状态值、错误码、默认值、ON UPDATE/DELETE 行为，本文不擅自补成 SOURCE-EXPLICIT。SQLite 表统一使用 `STRICT`；除显式声明外，不隐含 DEFAULT。

## 2. Migration 版本与对象归属

| Migration | 名称 | 新增规范表 | 其他动作 |
|---|---|---|---|
| v1 | baseline_core_schema | schema_migrations, installation_metadata, tasks, task_revisions, task_conflicts, results, evidence | legacy detection/rename；基线索引；结果/证据基础 FK 声明 |
| v2 | legacy_taskstore_import | 无 | 导入 legacy tasks/conflicts；旧 results 只读快照；legacy 表 UPDATE/DELETE guards |
| v3 | authorization_and_confirmation_schema | authorization_requests, risk_notice_snapshots, confirmation_views, capability_tokens | 快照不可变保护 |
| v4 | attempt_idempotency_and_audit_schema | execution_attempts, idempotency_keys, audit_transactions, audit_events | audit 索引和 append-only triggers |
| v5 | state_projection_and_recovery_schema | task_state_projection, authorization_state_projection, attempt_state_projection, result_state_projection, evidence_state_projection, recovery_sessions, recovery_observations | 辅助索引；Recovery Observation 不可变保护；legacy task.received 导入事件/Projection |
| v6 | result_attempt_binding_constraints | 无 | results preflight、INSERT/UPDATE guards、最终结果不可变 UPDATE guard、DELETE guard |

v1 中 `results.execution_attempt_id` 和 `evidence.execution_attempt_id` 指向 v4 才创建的 `execution_attempts`。保留该归属；不得把 results/evidence 擅自移至 v4。v1–v3 不开放规范 result/evidence 写入口；v4 后验证 FK，v6 再执行结果绑定最终 guard。该策略必须通过 SQLite 3.37.0 runtime 测试。

## 3. 字段级表规范

以下字段类型和约束以 M2.9.2 §4 为物理基线；如与后续 M2.9.7 / M2.10.13 的持久化不变量冲突，以后续明确业务不变量修订候选 DDL，并在来源列标注。每张表均为 STRICT。

### 3.1 v1 — schema_migrations

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| version | INTEGER | 否 | PRIMARY KEY；CHECK(version > 0) |
| name | TEXT | 否 | UNIQUE |
| checksum_sha256 | TEXT | 否 | CHECK(length(...) = 64) |
| applied_at_utc | TEXT | 否 | UTC RFC 3339，固定毫秒精度、Z 后缀 |
| execution_ms | INTEGER | 否 | CHECK(execution_ms >= 0) |
| source_schema | TEXT | 否 | 来源 schema 标识 |

额外规则：version 连续；checksum 对已发布 migration 不可变；ledger、DDL 和 PRAGMA user_version 在同一 migration transaction 中提交。

### 3.2 v1 — installation_metadata

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| key | TEXT | 否 | PRIMARY KEY |
| value | TEXT | 否 | metadata value |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

key/value 目录（Genesis、hash profile、sequence/head 等）由 WP03 规范定义；本文不自行增加键名、默认值或 genesis 值。事件 head 与代表的事件写入必须处于同一 UoW。

### 3.3 v1 — tasks

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| task_id | TEXT | 否 | PRIMARY KEY |
| current_revision | INTEGER | 否 | CHECK(current_revision > 0) |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

原始 FK：`(task_id,current_revision) → task_revisions(task_id,request_revision)`，`DEFERRABLE INITIALLY DEFERRED`。与 task_revisions 的循环引用必须在同一事务内建立并于 COMMIT 前满足。

### 3.4 v1 — task_revisions

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| task_id | TEXT | 否 | PRIMARY KEY 复合列；FK → tasks(task_id)，DEFERRABLE INITIALLY DEFERRED |
| request_revision | INTEGER | 否 | PRIMARY KEY 复合列；CHECK > 0 |
| task_digest | TEXT | 否 | CHECK(length = 64) |
| canonical_payload_json | TEXT | 否 | 规范 JSON 原文 |
| schema_version | TEXT | 否 | 请求 schema 版本 |
| source_type | TEXT | 否 | CHECK IN extension_request, host_import, legacy_migration |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |

复合 PK：`(task_id,request_revision)`；UNIQUE `(task_id,task_digest)`。该表 UPDATE/DELETE 均拒绝。

### 3.5 v1 — task_conflicts

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| conflict_id | TEXT | 否 | PRIMARY KEY |
| task_id | TEXT | 否 | FK → tasks(task_id) |
| request_id | TEXT | 是 | request identity |
| legacy_conflict_key | TEXT | 是 | UNIQUE |
| existing_digest | TEXT | 否 | CHECK(length = 64) |
| incoming_digest | TEXT | 否 | CHECK(length = 64) |
| detected_at_utc | TEXT | 否 | UTC RFC 3339 |
| reason_code | TEXT | 否 | 稳定原因码；枚举由契约定义 |

该表 UPDATE/DELETE 均拒绝。

### 3.6 v1 — results

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| result_id | TEXT | 否 | PRIMARY KEY |
| task_id | TEXT | 否 | FK → tasks(task_id) |
| execution_attempt_id | TEXT | 是 | FK → execution_attempts(execution_attempt_id)，父表 v4 创建 |
| source_type | TEXT | 否 | CHECK IN host_internal, mock, executor_observation, imported, unknown |
| result_kind | TEXT | 否 | 结果种类；枚举由契约定义 |
| payload_json | TEXT | 否 | 结果原始 JSON |
| payload_digest | TEXT | 否 | CHECK(length = 64) |
| execution_verified | INTEGER | 否 | CHECK IN (0,1) |
| mock_only | INTEGER | 否 | CHECK IN (0,1) |
| recorded_at_utc | TEXT | 否 | UTC RFC 3339 |

原始 CHECK：
- source_type 属于 mock/imported/host_internal/unknown 时 execution_verified=0；executor_observation 不由该 CHECK 单独证明真实性。
- source_type=mock iff mock_only=1；其他 source_type mock_only=0。
- executor_observation 要求 execution_attempt_id 非 NULL。
- mock 要求 execution_attempt_id 为 NULL。

原始索引：`idx_results_task_recorded(task_id,recorded_at_utc)`。v1 基础不可变 UPDATE/DELETE 保护；v6 用一个最终 UPDATE trigger 合并绑定检查与 RESULT_IMMUTABLE 拒绝，见 §6.4。父表不存在期间不得开放规范写入。

### 3.7 v1 — evidence

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| evidence_id | TEXT | 否 | PRIMARY KEY |
| task_id | TEXT | 是 | FK → tasks(task_id) |
| execution_attempt_id | TEXT | 是 | FK → execution_attempts(execution_attempt_id)，父表 v4 创建 |
| result_id | TEXT | 是 | FK → results(result_id) |
| evidence_type | TEXT | 否 | evidence 类型；枚举由契约定义 |
| source_type | TEXT | 否 | evidence 来源；枚举由契约定义 |
| content_digest | TEXT | 否 | CHECK(length = 64) |
| storage_ref | TEXT | 是 | 可空预留；不代表文件证据功能已实现 |
| recorded_at_utc | TEXT | 否 | UTC RFC 3339 |

原始 DDL 允许 task_id、execution_attempt_id、result_id 分别为空；三者的组合语义及同 task 绑定尚未由原始 FK 完整表达。UPDATE/DELETE 均拒绝。v1–v3 禁止规范 evidence 写入；v4 后需通过 FK 检查，复合归属约束另见 §5。

### 3.8 v3 — authorization_requests

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| authorization_request_id | TEXT | 否 | PRIMARY KEY |
| task_id | TEXT | 否 | 与 request_revision 复合 FK |
| request_revision | INTEGER | 否 | 与 task_id 复合 FK |
| task_digest | TEXT | 否 | CHECK(length = 64) |
| policy_version | TEXT | 否 | policy 版本 |
| risk_level | TEXT | 否 | CHECK IN R0/R1/R2/R3/R4/R5 |
| confirmation_level | TEXT | 否 | CHECK IN single/double；R1/R2→single，R3/R4→double |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |
| expires_at_utc | TEXT | 是 | UTC RFC 3339 |

candidate FK：`(task_id,request_revision,task_digest) → task_revisions(task_id,request_revision,task_digest)`，并以授权请求复合父键绑定 Attempt。R5 可记录为拒绝原因，但禁止进入 confirmation_views 或签发 capability_token。

### 3.9 v3 — risk_notice_snapshots

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| risk_notice_snapshot_id | TEXT | 否 | PRIMARY KEY |
| authorization_request_id | TEXT | 否 | FK → authorization_requests |
| challenge_id | TEXT | 否 | 与 authorization_request_id 组成 UNIQUE |
| schema_version | TEXT | 否 | snapshot schema |
| template_version | TEXT | 否 | template 版本 |
| locale | TEXT | 否 | locale |
| canonical_json | TEXT | 否 | 规范快照 JSON |
| digest_sha256 | TEXT | 否 | CHECK(length = 64) |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |

UNIQUE `(authorization_request_id,challenge_id)`。UPDATE/DELETE 均拒绝。

### 3.10 v3 — confirmation_views

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| confirmation_view_id | TEXT | 否 | PRIMARY KEY |
| authorization_request_id | TEXT | 否 | FK → authorization_requests |
| challenge_id | TEXT | 否 | 与 authorization_request_id 组成 UNIQUE |
| source_risk_snapshot_id | TEXT | 是 | FK → risk_notice_snapshots |
| schema_version | TEXT | 否 | view schema |
| template_version | TEXT | 否 | template 版本 |
| locale | TEXT | 否 | locale |
| canonical_json | TEXT | 否 | 规范确认视图 JSON |
| digest_sha256 | TEXT | 否 | CHECK(length = 64) |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |

UNIQUE `(authorization_request_id,challenge_id)`。source snapshot 以 `(source_risk_snapshot_id,authorization_request_id)` 复合 FK 绑定同授权风险快照；INSERT guard 校验 challenge_id 一致，且 R3/R4（risk_level）必须提供 source snapshot。confirmation_level 使用 `single`/`double`：R1/R2→single，R3/R4→double。UPDATE/DELETE 均拒绝。

### 3.11 v3 — capability_tokens

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| token_id | TEXT | 否 | PRIMARY KEY |
| authorization_request_id | TEXT | 否 | UNIQUE；FK → authorization_requests |
| token_hash | TEXT | 否 | UNIQUE；CHECK(length = 64) |
| token_state | TEXT | 否 | CHECK IN ISSUED, CONSUMED, EXPIRED, REVOKED |
| task_digest | TEXT | 否 | CHECK(length = 64) |
| resource_digest | TEXT | 否 | CHECK(length = 64) |
| policy_version | TEXT | 否 | policy 版本 |
| issued_at_utc | TEXT | 否 | UTC RFC 3339 |
| expires_at_utc | TEXT | 否 | UTC RFC 3339 |
| consumed_at_utc | TEXT | 是 | CONSUMED iff 非 NULL |

原始 CHECK：`token_state='CONSUMED' AND consumed_at_utc IS NOT NULL`，或 `token_state<>'CONSUMED' AND consumed_at_utc IS NULL`。身份字段不可变、禁止 DELETE；只允许受控更新 token_state/consumed_at_utc。权威状态边为 ISSUED→CONSUMED/EXPIRED/REVOKED；三种终态均不可回退、互转、恢复或二次消费。

### 3.12 v4 — execution_attempts

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| execution_attempt_id | TEXT | 否 | PRIMARY KEY |
| task_id | TEXT | 否 | 与 request_revision 复合 FK |
| request_revision | INTEGER | 否 | 与 task_id 复合 FK |
| authorization_request_id | TEXT | 否 | FK → authorization_requests |
| token_id | TEXT | 否 | UNIQUE；FK → capability_tokens |
| previous_attempt_id | TEXT | 是 | self-FK → execution_attempts |
| attempt_no | INTEGER | 否 | CHECK > 0；与 task_id 组成 UNIQUE |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |

UNIQUE `(task_id,attempt_no)`。原始单列 FK 未完整证明 authorization request、token 与 attempt 的 task/revision 完全一致；previous_attempt 是否同 task、是否自引用也需补强，见 §5.3。

### 3.13 v4 — idempotency_keys

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| idempotency_key_id | TEXT | 否 | PRIMARY KEY |
| installation_id | TEXT | 否 | installation identity |
| key_digest | TEXT | 否 | CHECK(length = 64) |
| scope_digest | TEXT | 否 | CHECK(length = 64) |
| task_id | TEXT | 否 | FK → tasks |
| execution_attempt_id | TEXT | 否 | UNIQUE；FK → execution_attempts |
| created_at_utc | TEXT | 否 | UTC RFC 3339 |

UNIQUE `(installation_id,key_digest)`；原始 DDL 未证明 execution_attempt_id 所属 task 与 task_id 相同，见 §5.3。

### 3.14 v4 — audit_transactions

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| transaction_id | TEXT | 否 | PRIMARY KEY |
| purpose | TEXT | 否 | 事务目的 |
| expected_event_count | INTEGER | 否 | CHECK > 0 |
| first_sequence | INTEGER | 否 | CHECK > 0 |
| last_sequence | INTEGER | 否 | CHECK >= first_sequence |
| recorded_at_utc | TEXT | 否 | UTC RFC 3339 |

原始 CHECK：`expected_event_count = last_sequence - first_sequence + 1`。UPDATE/DELETE 均拒绝。

### 3.15 v4 — audit_events

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| event_id | TEXT | 否 | PRIMARY KEY |
| event_type | TEXT | 否 | WP03 Event Registry |
| event_schema_version | INTEGER | 否 | CHECK > 0 |
| occurred_at_utc | TEXT | 否 | UTC RFC 3339 |
| recorded_at_utc | TEXT | 否 | UTC RFC 3339 |
| host_session_id | TEXT | 否 | Host session identity |
| sequence_no | INTEGER | 否 | UNIQUE；CHECK > 0 |
| transaction_id | TEXT | 否 | FK → audit_transactions |
| transaction_ordinal | INTEGER | 否 | CHECK > 0；与 transaction_id 组成 UNIQUE |
| task_id | TEXT | 是 | 与 request_revision 复合 FK |
| request_revision | INTEGER | 是 | 与 task_id 复合 FK |
| authorization_request_id | TEXT | 是 | FK → authorization_requests |
| execution_attempt_id | TEXT | 是 | FK → execution_attempts |
| actor_type | TEXT | 否 | actor 类型 |
| actor_id | TEXT | 否 | actor identity |
| source | TEXT | 否 | 事件来源 |
| outcome | TEXT | 否 | 事件结果 |
| reason_code | TEXT | 是 | 稳定原因码 |
| payload_json | TEXT | 否 | event payload；结构由 WP03 Registry 定义 |
| previous_event_hash | TEXT | 否 | CHECK(length = 64) |
| event_hash | TEXT | 否 | CHECK(length = 64) |

UNIQUE `(transaction_id,transaction_ordinal)`。原始 FK 包含 transaction、task/revision、authorization、attempt；事件 payload 的 result/evidence ID 由 WP03 Registry/Reducer 验证。UPDATE/DELETE 均拒绝。sequence 全局连续、transaction group 完整、hash 计算和 genesis/profile 规则均属于 WP03，不得从本表字段猜测。

### 3.16 v5 — task_state_projection

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| task_id | TEXT | 否 | PRIMARY KEY |
| request_revision | INTEGER | 否 | 与 task_id 复合 FK |
| task_state | TEXT | 否 | reducer 状态 |
| last_event_id | TEXT | 否 | FK → audit_events(event_id) |
| last_sequence_no | INTEGER | 否 | CHECK > 0 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

原始 DDL 未绑定 last_event_id 与 last_sequence_no，也未验证该事件属于该 task/revision。补充方案见 §5.5。

### 3.17 v5 — authorization_state_projection

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| authorization_request_id | TEXT | 否 | PRIMARY KEY；FK → authorization_requests |
| authorization_state | TEXT | 否 | reducer 状态 |
| token_state | TEXT | 是 | reducer token 状态 |
| last_event_id | TEXT | 否 | FK → audit_events(event_id) |
| last_sequence_no | INTEGER | 否 | CHECK > 0 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

last_event_id/sequence 和 auth 对象归属补强见 §5.5。

### 3.18 v5 — attempt_state_projection

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| execution_attempt_id | TEXT | 否 | PRIMARY KEY；FK → execution_attempts |
| attempt_state | TEXT | 否 | reducer 状态 |
| last_event_id | TEXT | 否 | FK → audit_events(event_id) |
| last_sequence_no | INTEGER | 否 | CHECK > 0 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

last_event_id/sequence 和 attempt 对象归属补强见 §5.5。

### 3.19 v5 — result_state_projection

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| result_id | TEXT | 否 | PRIMARY KEY；FK → results |
| verification_state | TEXT | 否 | CHECK IN unverified, verified, rejected |
| last_event_id | TEXT | 否 | FK → audit_events(event_id) |
| last_sequence_no | INTEGER | 否 | CHECK > 0 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

事件 payload 的 result_id 必须由 WP03 Registry/Reducer 验证；不要在没有独立物理列时宣称复合 FK 已保证 result 归属。

### 3.20 v5 — evidence_state_projection

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| evidence_id | TEXT | 否 | PRIMARY KEY；FK → evidence |
| verification_state | TEXT | 否 | CHECK IN unverified, verified, rejected |
| last_event_id | TEXT | 否 | FK → audit_events(event_id) |
| last_sequence_no | INTEGER | 否 | CHECK > 0 |
| updated_at_utc | TEXT | 否 | UTC RFC 3339 |

事件 payload 的 evidence_id 必须由 WP03 Registry/Reducer 验证；last_event_id/sequence 仍需复合绑定。

### 3.21 v5 — recovery_sessions

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| recovery_session_id | TEXT | 否 | PRIMARY KEY |
| host_session_id | TEXT | 否 | Host session identity |
| trigger | TEXT | 否 | CHECK IN host_startup/session_restart/commit_uncertain/integrity_check_failure/manual_request/unknown_attempt |
| status | TEXT | 否 | CHECK IN CREATED/SCANNING/CLASSIFYING/COMPLETED/BLOCKED/ABANDONED |
| started_at_utc | TEXT | 否 | UTC RFC 3339；identity immutable |
| completed_at_utc | TEXT | 是 | 终止时间；仅 COMPLETED/BLOCKED/ABANDONED 非 NULL |
| classification_digest | TEXT | 是 | 仅 COMPLETED 非 NULL；BLOCKED/ABANDONED 为 NULL |

权威状态边（M2.9.7 + Recovery Session proposal）：CREATED→SCANNING/BLOCKED/ABANDONED；SCANNING→CLASSIFYING/BLOCKED/ABANDONED；CLASSIFYING→COMPLETED/BLOCKED/ABANDONED。终态不可回退/互转；identity/start 字段不可变；completed_at 一旦写入不可修改；DELETE 拒绝。

### 3.22 v5 — recovery_observations

| 字段 | SQLite 类型 | NULL | 原始约束/语义 |
|---|---|---|---|
| observation_id | TEXT | 否 | PRIMARY KEY |
| recovery_session_id | TEXT | 否 | FK → recovery_sessions |
| task_id | TEXT | 是 | FK → tasks |
| execution_attempt_id | TEXT | 是 | FK → execution_attempts |
| evidence_id | TEXT | 否 | NOT NULL；FK → evidence；M2.9.7 §3.3 / M2.10.13 WP08 §3.3 要求每条持久化 Observation 必须关联已登记 Evidence |
| observation_type | TEXT | 否 | 观察类型；枚举由契约定义 |
| observation_json | TEXT | 否 | 观察内容 |
| recorded_at_utc | TEXT | 否 | UTC RFC 3339 |

task_id 与 execution_attempt_id 仅在适用时填写；若同时非 NULL，必须证明 Attempt 属于该 Task。evidence_id 对每条持久化 Observation 必须非 NULL 且引用已登记 Evidence（可为 unverified）。UPDATE/DELETE 均拒绝；关联增强见 §5.3。

## 4. 索引目录和 Migration 归属

### 4.1 来源明确索引

| 索引 | 表 | 列 | Migration |
|---|---|---|---|
| idx_results_task_recorded | results | task_id, recorded_at_utc | v1 |
| idx_audit_events_task_sequence | audit_events | task_id, sequence_no | v4 |
| idx_audit_events_auth_sequence | audit_events | authorization_request_id, sequence_no | v4 |
| idx_audit_events_attempt_sequence | audit_events | execution_attempt_id, sequence_no | v4 |
| idx_audit_events_type_sequence | audit_events | event_type, sequence_no | v4 |

### 4.2 来源要求评估的索引

| 表 | 候选列 | 处理 |
|---|---|---|
| task_revisions | task_id, request_revision DESC | 复合 PK 是否已覆盖须 EXPLAIN QUERY PLAN 验证，不默认重复创建 |
| authorization_requests | task_id, created_at_utc | 候选索引 |
| capability_tokens | token_state, expires_at_utc | 候选索引 |
| execution_attempts | task_id, attempt_no | UNIQUE(task_id,attempt_no) 已覆盖前缀，避免重复 |
| execution_attempts | authorization_request_id | 候选索引 |
| idempotency_keys | task_id, created_at_utc | 候选索引 |
| audit_events | sequence_no | UNIQUE(sequence_no) 已覆盖，不重复 |
| results | task_id, recorded_at_utc | 与 idx_results_task_recorded 相同，仅保留一个 |
| evidence | execution_attempt_id, recorded_at_utc | 候选索引 |
| recovery_observations | recovery_session_id, recorded_at_utc | 候选索引 |

候选索引必须通过目标查询、SQLite 3.37.0 EXPLAIN QUERY PLAN 和写入成本评估后决定。不得把候选列表当作已批准索引集。

## 5. 约束补强规范（待决议，不属于原始 DDL）

以下为 Schema Gap 01–09 Closure Spec 的推荐补强。每一项均须在技术基线接受后才可编码。

### 5.1 SG-DEC-01：跨版本外键

- results/evidence 在 v1 创建，引用 v4 创建的 execution_attempts。
- v1–v3 禁止规范 results/evidence 写入；旧 results 仅存 legacy snapshot。
- v4 创建父表后执行 FK schema inspection 和 `PRAGMA foreign_key_check`。
- SQLite 3.37.0 必须实测“先建子表、后建父表”的 CREATE、INSERT、FK 检查和 migration rollback 行为。
- 不允许关闭 foreign_keys 规避缺口。

### 5.2 SG-DEC-04：task/revision/auth/attempt 复合绑定

建议的候选复合键（必须核对现有唯一键，避免重复索引）：

| 父表 | 候选 UNIQUE |
|---|---|
| task_revisions | (task_id, request_revision) 已是 PK |
| authorization_requests | (authorization_request_id, task_id, request_revision, task_digest) |
| capability_tokens | (token_id, authorization_request_id, task_digest) 或仅 token_id/auth id 绑定，需确认 task_digest 与 auth digest 的来源语义 |
| execution_attempts | (execution_attempt_id, task_id, request_revision, authorization_request_id, token_id) |
| results | (result_id, task_id) |
| risk_notice_snapshots | (risk_notice_snapshot_id, authorization_request_id) |

候选子表约束：
- execution_attempts(task_id,request_revision,authorization_request_id) 必须证明授权请求指向同一 task/revision；
- execution_attempts(token_id,authorization_request_id) 必须证明 token 属于该 auth request；
- previous_attempt_id 与 task_id 复合绑定，且禁止自引用；
- idempotency_keys(execution_attempt_id,task_id) 复合绑定；
- results(execution_attempt_id,task_id) 复合绑定；
- evidence 中同时存在 task_id 与 attempt/result 时，复合绑定同一 task；
- recovery_observations.evidence_id 必须 NOT NULL 并引用已登记 Evidence；task_id 与 execution_attempt_id 同时非 NULL 时，复合绑定同一 task；若 task_id 与 evidence_id 同时非 NULL，则仅在 Evidence.task_id 可证明同 Task 时执行对应归属校验。

可空复合 FK 必须额外定义允许的 NULL 组合；不能误把 SQLite “任一子列为 NULL 时不要求匹配父行”的语义当作完整保护。

### 5.3 SG-DEC-04：授权/attempt 与观察归属

- authorization_requests.task_digest 应与所引用 task_revisions.task_digest 相同。可通过扩展复合唯一键/FK 或 INSERT guard 表达。
- execution_attempts 的 authorization_request_id 必须与 task_id/request_revision 一致。
- execution_attempts.token_id 所引用 capability_token 的 authorization_request_id 必须等于 attempt.authorization_request_id。
- previous_attempt_id 若非 NULL，必须属于同 task，且不得等于自身；attempt_no 的连续/前序语义由 attempt lifecycle 契约确定，不在本文新增规则。
- idempotency_keys.task_id 必须与 execution_attempts.task_id 一致。
- Evidence 的 task/attempt/result 关系按已填写的关联列进行可证明的同 Task 校验，不臆造全局 NULL 配对。
- recovery_observations.evidence_id NOT NULL；task_id / execution_attempt_id 仍可空；二者同时填写时必须同 Task。ObservationType 的细分 JSON/因果约束由 Coordinator/UoW 校验。
- 不得通过 JSON 字符串搜索替代 WP03 payload schema validation。

### 5.4 SG-DEC-07：confirmation_views 同授权风险快照

推荐：
- risk_notice_snapshots 增加 UNIQUE(risk_notice_snapshot_id,authorization_request_id)；
- confirmation_views 增加 FK(source_risk_snapshot_id,authorization_request_id) 指向该复合唯一键；
- 保留原始 authorization_request_id FK；
- R3/R4 判定值必须读取授权契约定义，不得硬编码未经核验的别名；
- R3/R4 的 source_risk_snapshot_id 必须非 NULL；
- 同 auth 正常、跨 auth、R3/R4 NULL、其他等级的 NULL 组合都需测试。

### 5.5 SG-DEC-05：Projection checkpoint

- audit_events 增加可复合引用的 UNIQUE(event_id,sequence_no)，若现有唯一键规则已满足父键要求则不重复创建。
- 五张 Projection 使用复合 FK `(last_event_id,last_sequence_no) → audit_events(event_id,sequence_no)`。
- task/auth/attempt projection 还必须证明 last event 属于相同业务对象；可用复合 FK 或 BEFORE INSERT/UPDATE trigger。
- result/evidence event ID 位于 WP03 payload 时，由 Registry/Reducer/IntegrityChecker 验证，不虚构不存在的物理列。
- 正常 reducer 只允许 sequence 单调前进；事件组未完整消费不得推进 checkpoint；rebuild 原子替换并保留旧投影直至验证完成。

### 5.6 SG-DEC-06：Recovery session 状态

推荐字段组合语义：
- 活跃态：completed_at_utc NULL，classification_digest NULL；
- 成功完成终态：completed_at_utc 非 NULL，classification_digest 非 NULL；对应 recovery_completed 且 unresolved_count=0；
- 阻断终态：completed_at_utc 非 NULL，classification_digest NULL；对应 recovery_blocked；
- identity/start fields 不可变；completed_at 一旦写入不可更改；终态不能回退/互转；DELETE 拒绝；
- recovery_observations UPDATE/DELETE 拒绝。

具体 status 字面值与合法迁移必须复用 WP03 Recovery 状态机；当前不添加猜测的 CHECK 值。

### 5.7 SG-DEC-08：Capability Token

身份字段不可变：token_id、authorization_request_id、token_hash、task_digest、resource_digest、policy_version、issued_at_utc、expires_at_utc。禁止 DELETE。

受控字段：token_state、consumed_at_utc。原始 CHECK 继续强制 CONSUMED iff consumed_at_utc 非 NULL。建议最小状态图 ISSUED→CONSUMED/EXPIRED/REVOKED，终态不可逆；该迁移图需与 M2.7.2/M2.7.3、WP03 Event Registry 和 token 消费事务核对。更新必须与关联事件/attempt/idempotency/projection 在同一 UoW 原子提交。

### 5.8 SG-DEC-03：不可变保护 Trigger

以下业务事实表需要 BEFORE UPDATE 与 BEFORE DELETE 拒绝保护：
- task_revisions (v1)
- task_conflicts (v1)
- results (v1 基础 guard；v6 合并 UPDATE guard)
- evidence (v1)
- risk_notice_snapshots (v3)
- confirmation_views (v3)
- audit_transactions (v4)
- audit_events (v4)
- recovery_observations (v5)
- v2 legacy snapshot tables（实际 legacy 表名逐一固定）

M2.9.2 已给出完整 SQL 的四个审计 trigger：
- audit_events_no_update：`RAISE(ABORT,'audit_events are append-only')`
- audit_events_no_delete：同上
- audit_transactions_no_update：`RAISE(ABORT,'audit_transactions are immutable')`
- audit_transactions_no_delete：同上

其余触发器的稳定错误文本、名称、SQL fingerprint 仍需统一。capability_tokens、recovery_sessions 和 projections 不是全表 immutable，不得误装 no-update trigger。

### 5.9 SG-DEC-09：results v6 最终 Trigger 集

v6 最终集合：
1. `results_attempt_binding_insert_guard` — BEFORE INSERT；
2. `results_attempt_binding_update_guard` — BEFORE UPDATE；
3. `results_no_delete` — BEFORE DELETE。

同一时刻只保留一个 results BEFORE UPDATE trigger，避免依赖 SQLite 同类 trigger 的执行顺序。UPDATE guard 顺序：
1. 检查 NEW.source_type 合法；
2. mock 必须 attempt NULL；
3. executor_observation 必须 attempt 非 NULL；
4. host_internal/imported/unknown 的 attempt 可空，非空时必须存在且同 task；
5. 绑定合法后仍以固定 `RESULT_IMMUTABLE` 拒绝任何 UPDATE。

v1 基础 results_no_update 在 v6 同一 Migration transaction 内被最终 UPDATE guard 原子替换；任一步失败整体 rollback。v6 先 preflight 扫描旧数据，发现非法行不修复、不补 attempt、不改 source_type、不删除结果，整体 fail closed。

## 6. Trigger / 不可变性安装清单

| 表 | UPDATE | DELETE | Migration | 说明 |
|---|---|---|---|---|
| task_revisions | 拒绝 | 拒绝 | v1 | 不可变请求版本 |
| task_conflicts | 拒绝 | 拒绝 | v1 | 冲突事实 |
| results | v1 基础拒绝；v6 统一绑定后拒绝 | 拒绝 | v1/v6 | v6 单一 UPDATE guard |
| evidence | 拒绝 | 拒绝 | v1 | 证据事实 |
| risk_notice_snapshots | 拒绝 | 拒绝 | v3 | 风险快照 |
| confirmation_views | 拒绝 | 拒绝 | v3 | 确认视图 |
| audit_transactions | 拒绝 | 拒绝 | v4 | 源 SQL 已明确 |
| audit_events | 拒绝 | 拒绝 | v4 | 源 SQL 已明确 |
| recovery_observations | 拒绝 | 拒绝 | v5 | 观察事实 |
| capability_tokens | identity 不可变；仅受控状态更新 | 拒绝 | v3 | 不可全表 no-update |
| recovery_sessions | identity/起始字段不可变；受控终态更新 | 拒绝（建议） | v5 | 状态规则待决 |
| 五类 Projection | 受控 reducer 更新 | 不作为业务删除入口；rebuild 原子替换 | v5 | 可重建读模型 |

Trigger 命名建议必须进入唯一 authoritative trigger catalog；名称和 SQL digest 进入 schema fingerprint/manifest。除四个 audit trigger 外，其他 trigger 的确切稳定错误文本尚未批准。

## 7. Migration Postflight 与 Schema Fingerprint

每个 Migration 必须在写 ledger/user_version 前完成自身 postflight，并在同一事务提交：

- v1：7 张表、声明 FK、STRICT、基线索引、legacy rename 状态符合目标；父表尚未创建的跨版本 FK 行为记录为已知待 runtime 验证，不得写业务数据。
- v2：legacy source/target row count、ID 集合、payload digest、conflict mapping、legacy result snapshot 完整性；legacy snapshots UPDATE/DELETE guards 安装。
- v3：4 张授权相关表、PK/UNIQUE/CHECK/FK、token secret 不落库；快照不可变 guards。
- v4：4 张 attempt/idempotency/audit 表、索引、四个 audit immutable triggers；ledger/head/genesis 初始化严格遵循 WP03。
- v5：5 张 Projection、2 张 Recovery 表、必要索引/trigger；Projection 初始状态只能来自合法事件/reducer。
- v6：preflight 无非法绑定；最终 3 个 results guards 的 SQL 与 fingerprint 一致；SAVEPOINT 正负向测试通过；无测试行残留。

Schema fingerprint 至少覆盖：
- 22 张规范表的 CREATE SQL（规范化规则须固定）；
- 所有 index 和 trigger 的名称、类型、目标表、SQL；
- FK、PK、UNIQUE、CHECK 和 STRICT；
- Migration manifest/checksum 与 user_version/ledger 对应关系。

不得将仅检查表名/列名等同于 fingerprint 通过。

## 8. SQLite 3.37.0 Runtime 验收要求

以下是待执行测试规范，不代表已经执行。

| ID | 测试 | 必须记录 |
|---|---|---|
| DDL-001 | SQLite 精确版本为 3.37.0 | sqlite_version()、sqlite3 runtime 信息 |
| DDL-002 | 22 张表逐版本创建 | 每次迁移前后 sqlite_master、user_version、ledger |
| DDL-003 | v1 先创建 results/evidence、v4 后创建 execution_attempts | CREATE、NULL/非 NULL FK insert、foreign_key_check 的实际行为 |
| DDL-004 | STRICT 类型拒绝非法存储类别 | SQL、输入、异常/返回值 |
| DDL-005 | 所有 PK/UNIQUE/CHECK 正负向 | 逐字段约束用例 |
| DDL-006 | 所有复合 FK 正负向及 NULL 组合 | 跨 task/revision/auth/attempt 的错误结果 |
| DDL-007 | 所有 immutable trigger UPDATE/DELETE | 原行保持不变、错误文本稳定 |
| DDL-008 | Token 合法/非法迁移 | 每个身份字段、状态边、consumed_at 组合 |
| DDL-009 | Recovery 状态字段组合与终态 | 状态值来源、时间/digest 组合、终态回退 |
| DDL-010 | Confirmation same-auth/risk snapshot | 同 auth 通过、跨 auth 失败、R3/R4 NULL 失败 |
| DDL-011 | Projection event_id/sequence/object identity | 同事件匹配、序号错配、对象错配 |
| DDL-012 | Results v6 INSERT/UPDATE/DELETE | 全 source_type 矩阵、同 task/跨 task、binding-before-immutable |
| DDL-013 | 每个 Migration 的事务故障注入 | DDL、trigger、ledger、user_version 一起 rollback |
| DDL-014 | FK 与数据库完整性 | PRAGMA foreign_key_check、integrity_check |
| DDL-015 | Schema fingerprint | 实际 sqlite_master 与 Manifest 逐项匹配 |

所有测试只使用隔离临时 DB。不得使用用户活动 DB；不得调用 Executor、Dispatcher 或启动外部进程。当前未运行以上测试。

## 9. 进入可执行 SQL 前的待决清单

| ID | 必须固定的事项 | 状态 |
|---|---|---|
| DDL-DEC-01 | SG-DEC-01 跨版本 FK 策略与 runtime 证据 | DECISION_REQUIRED / RUNTIME_REQUIRED |
| DDL-DEC-02 | 22 表 v1–v6 归属 | DECISION_REQUIRED |
| DDL-DEC-03 | 全部 immutable trigger 名称与稳定错误文本 | DECISION_REQUIRED |
| DDL-DEC-04 | 跨表复合 UNIQUE/FK 精确列清单、NULL 组合、ON DELETE/UPDATE | DECISION_REQUIRED |
| DDL-DEC-05 | Projection 复合 checkpoint 和对象归属检查 | DECISION_REQUIRED / WP03 |
| DDL-DEC-06 | Recovery 状态字面值、迁移图、字段组合 | WP03 STATE MACHINE REQUIRED |
| DDL-DEC-07 | Confirmation R3/R4 规范等级值与同 auth snapshot guard | DECISION_REQUIRED |
| DDL-DEC-08 | Capability Token 状态迁移白名单 | WP03 STATE MACHINE REQUIRED |
| DDL-DEC-09 | Results v6 单一 UPDATE guard 与 v1→v6 原子替换 | DECISION_REQUIRED / RUNTIME_REQUIRED |
| DDL-DEC-10 | 候选索引通过查询计划后纳入 Manifest | QUERY-PLAN REQUIRED |
| DDL-DEC-11 | WP03 Genesis/Hash Profile/ledger 初始化事务契约 | WP03 JOINT CONTRACT REQUIRED |
| DDL-DEC-12 | trigger/index/table SQL canonicalization 和 fingerprint 算法 | DECISION_REQUIRED |

只有以上项目进入技术基线、SQLite 3.37.0 测试脚本/日志完成、Migration manifest 固化后，才可生成最终可执行 v1–v6 SQL。不得把本文中的 PROPOSED 约束直接复制进生产 Migration。

## 10. 当前实施边界与交付结论

本文件完成了 22 张表的字段级目录、原始 SQL 约束说明、版本归属、索引目录、Trigger 保护范围、补强约束和 runtime 验收规范。

本轮没有：
- 创建/修改任何 SQL Migration；
- 修改 B-01 `v0001.sql`、Manifest 或 Runner；
- 修改 Host/Extension runtime；
- 执行 SQLite 3.37.0 runtime 测试；
- 关闭 DDL-DEC-01 至 DDL-DEC-12；
- 解除 WP02 E1 / B-02 实施门禁。

全局安全基线继续保持：`execution_enabled=false`，所有 Executor disabled；不连接用户活动数据库、不签发/消费生产 token、不创建 attempt、不启动外部进程。
