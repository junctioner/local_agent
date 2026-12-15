# WP02 v1–v6 Schema Catalog 与 Migration Requirements Matrix

- 工作包：WP02 E1 / B-02 B02-R09
- 状态：`DESIGN_DRAFT / TRACEABILITY_IN_PROGRESS / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 上位方案：`B-02-SQLITE-UNIFIED-SCHEMA-AND-MIGRATION-STRATEGY.md`
- 权威来源：M2.9.2 §4–§6、M2.10.7 §6–§8、M2.10.8 §4–§10
- 本文性质：设计追溯矩阵；不是正式 DDL、Migration SQL、已批准的版本决议或运行时验收报告

## 1. 目的与判定口径

本矩阵把目标 SQLite 物理对象映射到 WP02 v1–v6，标记原始设计中已经明确的字段/约束、仅有原则性要求的部分，以及生成可执行 SQL 前必须解决的缺口。

状态定义：

| 标记 | 含义 |
|---|---|
| DDL-EXPLICIT | M2.9.2 已给出对应 CREATE TABLE/INDEX/TRIGGER SQL |
| TEXT-REQUIREMENT | M2.9.2/M2.10.7 明确要求，但尚未完整给出可直接执行的 SQL |
| DERIVED-REQUIREMENT | 由外键、事务或业务契约推导出的必要约束；仍需在规范 DDL 中明确表达 |
| GAP | 来源文档存在缺项、歧义或互相需要协调的规则，不能自行补成已批准事实 |

本矩阵的对象字段清单以 M2.9.2 §4.2–§4.7 的 DDL 为准。Migration 分配以 M2.9.2 §6.3 和 M2.10.7 §7 为准；若两份文档对 v1/v2 细节表述不同，列为待统一事项，不擅自改写其语义。

## 2. Migration 版本对象总览

| Migration | 规范名称（M2.9.2） | 表/对象 | 核心目的 |
|---|---|---|---|
| v1 | `baseline_core_schema` | schema_migrations、installation_metadata、tasks、task_revisions、task_conflicts、results、evidence；legacy 识别/快照 | 基础 Schema 和 ledger；建立空库或识别受支持 legacy |
| v2 | `legacy_taskstore_import` | legacy 数据导入和保护对象 | 导入旧 tasks/conflicts；旧 results 保留只读快照 |
| v3 | `authorization_and_confirmation_schema` | authorization_requests、risk_notice_snapshots、confirmation_views、capability_tokens | 授权和不可变确认快照 |
| v4 | `attempt_idempotency_and_audit_schema` | execution_attempts、idempotency_keys、audit_transactions、audit_events、审计索引/触发器 | Attempt、幂等、唯一事件账本 |
| v5 | `state_projection_and_recovery_schema` | 五类 projections、recovery_sessions、recovery_observations、辅助索引、legacy task.received 导入事件 | 可重建状态和恢复观察 |
| v6 | `result_attempt_binding_constraints` | results INSERT/UPDATE guard triggers 及相关验证 | 为结果来源和 attempt 关联增加跨表约束 |

**重要分歧待统一：** M2.9.2 v1 规划把 `results`、`evidence` 基础表放入 v1；M2.10.7 的 v3–v5 摘要没有重新逐表列出这两张表。M2.10.7 §7.3 又把 v5 描述为 Projection/Recovery 表。建议保留 M2.9.2 v1 的基础表归属，并由本矩阵后续正式决议确认；不能仅凭摘要遗漏将对象移版。

## 3. 全量表级 Catalog（22 张）

### 3.1 v1 — Baseline Core

| 表 | 字段（按 DDL 顺序） | 主键/唯一 | 外键 | CHECK / 关键语义 | 来源状态 |
|---|---|---|---|---|---|
| schema_migrations | version, name, checksum_sha256, applied_at_utc, execution_ms, source_schema | PK version；UNIQUE name | — | version>0；checksum 长度 64；execution_ms>=0；STRICT | DDL-EXPLICIT |
| installation_metadata | key, value, updated_at_utc | PK key | — | key/value 元数据；head 与代表的数据/事件同事务更新 | DDL-EXPLICIT + TEXT-REQUIREMENT |
| tasks | task_id, current_revision, created_at_utc, updated_at_utc | PK task_id | (task_id,current_revision) → task_revisions | current_revision>0；复合 FK DEFERRABLE INITIALLY DEFERRED | DDL-EXPLICIT |
| task_revisions | task_id, request_revision, task_digest, canonical_payload_json, schema_version, source_type, created_at_utc | PK(task_id,request_revision)；UNIQUE(task_id,task_digest) | task_id → tasks | request_revision>0；digest 长度 64；source_type ∈ extension_request/host_import/legacy_migration；DEFERRABLE | DDL-EXPLICIT |
| task_conflicts | conflict_id, task_id, request_id, legacy_conflict_key, existing_digest, incoming_digest, detected_at_utc, reason_code | PK conflict_id；UNIQUE legacy_conflict_key | task_id → tasks | 两个 digest 长度 64 | DDL-EXPLICIT |
| results | result_id, task_id, execution_attempt_id, source_type, result_kind, payload_json, payload_digest, execution_verified, mock_only, recorded_at_utc | PK result_id | task_id → tasks；execution_attempt_id → execution_attempts（目标表在 v4） | source_type 枚举；布尔值 0/1；Mock/Executor Observation 条件；attempt 条件 | DDL-EXPLICIT；跨版本 FK 需核验 |
| evidence | evidence_id, task_id, execution_attempt_id, result_id, evidence_type, source_type, content_digest, storage_ref, recorded_at_utc | PK evidence_id | task_id → tasks；attempt → execution_attempts（v4）；result_id → results | digest 长度 64；storage_ref 可空 | DDL-EXPLICIT；跨版本 FK 需核验 |

v1 额外要求：
- Fresh empty/v0 与受支持 legacy_taskstore/v0 必须先精确识别，未知/部分 schema fail closed。
- 对旧三表执行 rename/snapshot 与目标 Schema 建立时必须保持原子性。
- M2.9.2 v1 将旧 `tasks`、`task_conflicts`、`task_results` 重命名为 legacy 快照；具体 legacy 表名、触发器保护和 fingerprint 必须在机器化 manifest/fixture 中固定。
- v1 对跨版本引用 v4 的表，需明确 SQLite DDL 创建顺序及 deferred FK 语法；若建表时目标父表尚未存在，必须用目标 SQLite 3.37.0 实测确认可行，不能仅凭静态文本推断。

### 3.2 v2 — Legacy TaskStore Import

v2 不新增规范领域表；它在既有 v1 目标结构中导入受支持 legacy 数据并建立可核对快照。

| 输入 | 目标/动作 | 不变量 | 状态 |
|---|---|---|---|
| legacy_tasks | 导入 tasks + task_revisions | 保留 task_id、payload JSON、payload SHA-256、时间语义；不覆盖已存在 revision | TEXT-REQUIREMENT |
| legacy_task_conflicts | 导入 task_conflicts | 保留 legacy_conflict_key；核验 attempted/existing digest | TEXT-REQUIREMENT |
| legacy_task_results | 保留只读快照 | 不导入规范 results；不伪造 attempt/source_type/execution_verified | TEXT-REQUIREMENT |
| legacy snapshot tables | UPDATE/DELETE 保护触发器 | 只读保留，迁移失败整体 rollback | TEXT-REQUIREMENT |

v2 必须记录导入前后 row count、主键集合、payload digest、conflict count；重复导入必须幂等或明确拒绝。报告只暴露脱敏 row identifier。

### 3.3 v3 — Authorization and Confirmation

| 表 | 字段（按 DDL 顺序） | 主键/唯一 | 外键 | CHECK / 关键语义 | 来源状态 |
|---|---|---|---|---|---|
| authorization_requests | authorization_request_id, task_id, request_revision, task_digest, policy_version, risk_level, confirmation_level, created_at_utc, expires_at_utc | PK authorization_request_id | (task_id,request_revision) → task_revisions | task_digest 长度 64 | DDL-EXPLICIT |
| risk_notice_snapshots | risk_notice_snapshot_id, authorization_request_id, challenge_id, schema_version, template_version, locale, canonical_json, digest_sha256, created_at_utc | PK id；UNIQUE(authorization_request_id,challenge_id) | authorization_request_id → authorization_requests | digest 长度 64；不可变 | DDL-EXPLICIT + TEXT-REQUIREMENT |
| confirmation_views | confirmation_view_id, authorization_request_id, challenge_id, source_risk_snapshot_id, schema_version, template_version, locale, canonical_json, digest_sha256, created_at_utc | PK id；UNIQUE(authorization_request_id,challenge_id) | authorization_request_id → authorization_requests；source_risk_snapshot_id → risk_notice_snapshots | digest 长度 64；R3/R4 最终确认需同一 auth 的风险快照 | DDL-EXPLICIT + DERIVED-REQUIREMENT |
| capability_tokens | token_id, authorization_request_id, token_hash, token_state, task_digest, resource_digest, policy_version, issued_at_utc, expires_at_utc, consumed_at_utc | PK token_id；UNIQUE authorization_request_id；UNIQUE token_hash | authorization_request_id → authorization_requests | token_state 枚举；digest 长度 64；CONSUMED iff consumed_at_utc 非空 | DDL-EXPLICIT |

v3 额外要求：
- 快照/视图不可 UPDATE/DELETE；重复 challenge 不覆盖原记录。
- R3/R4 视图需绑定同一授权请求的风险快照。
- token secret 不存入数据库；token 状态只在受控事务内变化。
- token 不允许删除；token 的身份、摘要、task/resource digest、policy version、issued/expiry 时间不可变。

### 3.4 v4 — Attempt, Idempotency and Audit Ledger

| 表 | 字段（按 DDL 顺序） | 主键/唯一 | 外键 | CHECK / 关键语义 | 来源状态 |
|---|---|---|---|---|---|
| execution_attempts | execution_attempt_id, task_id, request_revision, authorization_request_id, token_id, previous_attempt_id, attempt_no, created_at_utc | PK execution_attempt_id；UNIQUE token_id；UNIQUE(task_id,attempt_no) | (task_id,request_revision) → task_revisions；authorization_request_id → authorization_requests；token_id → capability_tokens；previous_attempt_id → execution_attempts | attempt_no>0；previous attempt self-FK | DDL-EXPLICIT |
| idempotency_keys | idempotency_key_id, installation_id, key_digest, scope_digest, task_id, execution_attempt_id, created_at_utc | PK id；UNIQUE(installation_id,key_digest)；UNIQUE execution_attempt_id | task_id → tasks；execution_attempt_id → execution_attempts | key/scope digest 长度 64 | DDL-EXPLICIT |
| audit_transactions | transaction_id, purpose, expected_event_count, first_sequence, last_sequence, recorded_at_utc | PK transaction_id | — | expected_event_count>0；first_sequence>0；last_sequence>=first_sequence；count=range length | DDL-EXPLICIT |
| audit_events | event_id, event_type, event_schema_version, occurred_at_utc, recorded_at_utc, host_session_id, sequence_no, transaction_id, transaction_ordinal, task_id, request_revision, authorization_request_id, execution_attempt_id, actor_type, actor_id, source, outcome, reason_code, payload_json, previous_event_hash, event_hash | PK event_id；UNIQUE sequence_no；UNIQUE(transaction_id,transaction_ordinal) | transaction_id → audit_transactions；(task_id,request_revision) → task_revisions；authorization_request_id → authorization_requests；execution_attempt_id → execution_attempts | schema_version>0；sequence_no>0；ordinal>0；hash 长度 64；append-only | DDL-EXPLICIT |
 
v4 显式索引：
- `idx_audit_events_task_sequence(task_id, sequence_no)`
- `idx_audit_events_auth_sequence(authorization_request_id, sequence_no)`
- `idx_audit_events_attempt_sequence(execution_attempt_id, sequence_no)`
- `idx_audit_events_type_sequence(event_type, sequence_no)`

v4 显式触发器：
- `audit_events_no_update`
- `audit_events_no_delete`
- `audit_transactions_no_update`
- `audit_transactions_no_delete`

v4 额外要求：
- 同一 transaction 的 expected count、ordinal、sequence range 必须完整且连续。
- sequence/head metadata 与事件插入在同一 UoW 事务中更新。
- 五事件消费事务的逻辑顺序固定，且与 token、attempt、idempotency、projection 原子提交。
- audit_transactions/audit_events 均不可 UPDATE/DELETE。
- 事件 payload 的 70 event_type / 77 schema version Registry 属 WP03 固定契约；不能从 DDL 自行推导出 payload JSON Schema。

### 3.5 v5 — Projection and Recovery

| 表 | 字段（按 DDL 顺序） | 主键/唯一 | 外键 | CHECK / 关键语义 | 来源状态 |
|---|---|---|---|---|---|
| task_state_projection | task_id, request_revision, task_state, last_event_id, last_sequence_no, updated_at_utc | PK task_id | (task_id,request_revision) → task_revisions；last_event_id → audit_events | last_sequence_no>0；可重建 | DDL-EXPLICIT |
| authorization_state_projection | authorization_request_id, authorization_state, token_state, last_event_id, last_sequence_no, updated_at_utc | PK authorization_request_id | authorization_request_id → authorization_requests；last_event_id → audit_events | last_sequence_no>0；可重建 | DDL-EXPLICIT |
| attempt_state_projection | execution_attempt_id, attempt_state, last_event_id, last_sequence_no, updated_at_utc | PK execution_attempt_id | execution_attempt_id → execution_attempts；last_event_id → audit_events | last_sequence_no>0；可重建 |
| result_state_projection | result_id, verification_state, last_event_id, last_sequence_no, updated_at_utc | PK result_id | result_id → results；last_event_id → audit_events | verification_state ∈ unverified/verified/rejected；last_sequence_no>0 |
| evidence_state_projection | evidence_id, verification_state, last_event_id, last_sequence_no, updated_at_utc | PK evidence_id | evidence_id → evidence；last_event_id → audit_events | verification_state ∈ unverified/verified/rejected；last_sequence_no>0 |
| recovery_sessions | recovery_session_id, host_session_id, trigger, status, started_at_utc, completed_at_utc, classification_digest | PK recovery_session_id | — | completed_at/classification_digest 的状态条件需进一步明确 |
| recovery_observations | observation_id, recovery_session_id, task_id, execution_attempt_id, evidence_id, observation_type, observation_json, recorded_at_utc | PK observation_id | recovery_session_id → recovery_sessions；task_id → tasks；attempt → execution_attempts；evidence → evidence | evidence_id NOT NULL（M2.9.7 / M2.10.13）；task_id/attempt 可空；Observation 追加记录 |

v5 额外要求：
- Projection 只从合法事件 reducer 更新；不可由 Application 任意赋值。
- Rebuild 只能重建五类 Projection，不得从事件重建 token secret 或基础记录。
- recovery_observations.evidence_id 必须 NOT NULL 且引用已登记 Evidence；task_id/attempt 可空（按适用场景）；不可 UPDATE/DELETE；具体 trigger SQL 尚未逐项给出。
- legacy tasks 在 v5 生成来源明确的 task.received 迁移事件并建立 RECEIVED projection；事件发生时间与旧任务创建时间不得混为一谈。

### 3.6 v6 — Result/Attempt Binding

v6 不新增表；对 v1 已创建的 `results` 增加跨表条件约束和 guard triggers。

| 对象 | 必需规则 | 状态 |
|---|---|---|
| results INSERT | mock 必须 attempt=NULL；executor_observation 必须 attempt 非空；非空 attempt 必须存在且 task_id 一致；host_internal/imported/unknown attempt 可选 | TEXT-REQUIREMENT |
| results UPDATE | 先执行来源/attempt 校验；普通 UPDATE 最终由不可变保护拒绝 | TEXT-REQUIREMENT |
| results DELETE | 拒绝删除 | TEXT-REQUIREMENT |
| mock_only | 仅 mock 可为 true；mock 必须 true | DDL-EXPLICIT + TEXT-REQUIREMENT |
| execution_verified | mock/imported/host_internal/unknown 必须 false；executor_observation 也需应用层可信路径校验 | DDL-EXPLICIT + DERIVED-REQUIREMENT |

预期 trigger 名称（M2.10.7）：
- `results_attempt_binding_insert_guard`
- `results_attempt_binding_update_guard`
- `results_no_delete`

注意：M2.10.7 §8.3 中 UPDATE guard 的执行顺序与 M2.9.2 “results 不可变”原则必须统一；推荐先校验绑定条件，再由独立不可变 guard 拒绝 UPDATE，避免同一 trigger 中的控制流表达不清。

## 4. 全量索引 Catalog

M2.9.2 明确列出的索引如下：

| 索引 | 表 | 列 | 依据 |
|---|---|---|---|
| idx_audit_events_task_sequence | audit_events | task_id, sequence_no | DDL-EXPLICIT |
| idx_audit_events_auth_sequence | audit_events | authorization_request_id, sequence_no | DDL-EXPLICIT |
| idx_audit_events_attempt_sequence | audit_events | execution_attempt_id, sequence_no | DDL-EXPLICIT |
| idx_audit_events_type_sequence | audit_events | event_type, sequence_no | DDL-EXPLICIT |
| idx_results_task_recorded | results | task_id, recorded_at_utc | DDL-EXPLICIT |

M2.9.2 §5.1 另列至少应建立/评估的索引：

| 表 | 列 | 处理意见 |
|---|---|---|
| task_revisions | task_id, request_revision DESC | 需核对复合 PK 是否已覆盖查询，不重复建索引 |
| authorization_requests | task_id, created_at_utc | 建议纳入候选索引 |
| capability_tokens | token_state, expires_at_utc | 建议纳入候选索引 |
| execution_attempts | task_id, attempt_no | UNIQUE(task_id,attempt_no) 已覆盖前缀，避免重复 |
| execution_attempts | authorization_request_id | 建议纳入候选索引 |
| idempotency_keys | task_id, created_at_utc | 建议纳入候选索引 |
| audit_events | sequence_no | UNIQUE(sequence_no) 已覆盖，不重复 |
| results | task_id, recorded_at_utc | 与显式 idx_results_task_recorded 重复，只保留一个 |
| evidence | execution_attempt_id, recorded_at_utc | 建议纳入候选索引 |
| recovery_observations | recovery_session_id, recorded_at_utc | 建议纳入候选索引 |

索引最终集需以实际查询计划、SQLite 3.37.0 EXPLAIN QUERY PLAN、写放大与测试结果确定。候选索引不是已批准 DDL。

## 5. 全量 Trigger / 不可变性 Catalog

| 触发器/保护对象 | 目标表 | 操作 | 依据 | 当前完整度 |
|---|---|---|---|---|
| audit_events_no_update | audit_events | BEFORE UPDATE | M2.9.2 §4.6 | DDL-EXPLICIT |
| audit_events_no_delete | audit_events | BEFORE DELETE | M2.9.2 §4.6 | DDL-EXPLICIT |
| audit_transactions_no_update | audit_transactions | BEFORE UPDATE | M2.9.2 §4.6 | DDL-EXPLICIT |
| audit_transactions_no_delete | audit_transactions | BEFORE DELETE | M2.9.2 §4.6 | DDL-EXPLICIT |
| task_revisions immutable guards | task_revisions | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| task_conflicts immutable guards | task_conflicts | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| risk_notice_snapshots immutable guards | risk_notice_snapshots | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| confirmation_views immutable guards | confirmation_views | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| results immutable guards | results | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| evidence immutable guards | evidence | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| recovery_observations immutable guards | recovery_observations | UPDATE/DELETE | M2.9.2 §4.6/§5.2 | TEXT-REQUIREMENT |
| capability_tokens controlled update | capability_tokens | 仅受控状态更新；禁止身份字段变化/DELETE | M2.9.2 §5.2 | TEXT-REQUIREMENT |
| legacy snapshots | legacy tables | UPDATE/DELETE | M2.10.7 §7.2 | TEXT-REQUIREMENT |
| results_attempt_binding_insert_guard | results | BEFORE INSERT | M2.10.7 §8.3 | TEXT-REQUIREMENT |
| results_attempt_binding_update_guard | results | BEFORE UPDATE | M2.10.7 §8.3 | TEXT-REQUIREMENT |
| results_no_delete | results | BEFORE DELETE | M2.10.7 §8.3 | TEXT-REQUIREMENT |

**关键缺口：** M2.9.2 原文要求多类表不可变，但只给出 audit_events/audit_transactions 四个 trigger 的完整 SQL。其余不可变 trigger 的名称、SQL、错误码、UPDATE 列白名单和迁移归属尚未全部规范化。不能仅凭“同类保护”推断实际触发器已完整存在。

## 6. 外键与关系不变量矩阵

| 关系 | 约束 | 额外语义核验 |
|---|---|---|
| tasks.current_revision | 复合 FK → task_revisions | Deferred FK；同一 task 的 current revision 必须存在 |
| task_revisions.task_id | FK → tasks | Deferred FK；task 锚点和 revision 在同一事务建立 |
| authorization_requests → task_revisions | 复合 FK | task_digest 必须与所引用 revision digest 一致（DDL 尚未表达） |
| risk_notice_snapshots → authorization_requests | FK | challenge 唯一；snapshot immutable |
| confirmation_views → authorization_requests/risk snapshot | FK | source snapshot 必须属于同一 authorization_request（跨表同父约束待补） |
| execution_attempts → task revision/auth/token/previous attempt | 多个 FK | task/auth/token 必须彼此绑定同一任务和 revision（部分关系仅单列 FK，需补跨表核验） |
| idempotency_keys → task/attempt | FK | attempt.task_id 必须等于 idempotency.task_id（DDL 未表达） |
| audit_events → transaction/task revision/auth/attempt | FK | 可空关联字段的组合完整性、task/auth/attempt 同任务关系需应用层/trigger 约束 |
| projections → base object + audit event | FK | last_event_id 必须确属该对象且 sequence 与 last_sequence_no 一致（DDL 未表达） |
| results → task/attempt | FK | attempt.task_id 必须与 result.task_id 一致；由 v6 guard 解决 |
| evidence → task/attempt/result | FK | attempt/result/task 三者同属一个 task（DDL 未完整表达） |
| recovery_observations → session/task/attempt/evidence | FK | evidence_id 必填；task/attempt 适用时做同 Task 归属校验，ObservationType 细分规则由 Coordinator/Registry 校验 |

## 7. Migration Requirements Matrix

| ID | Migration | 必需步骤 | 前置检查 | Postflight / 不变量 | 测试 |
|---|---|---|---|---|---|
| MIG-001 | v1 | 识别 empty/v0 或精确 legacy/v0 | sqlite_master、列、索引、trigger、fingerprint | 仅允许两类已知来源；未知拒绝 | empty/known legacy/partial/unknown |
| MIG-002 | v1 | 建立 schema_migrations、installation_metadata 和基础表 | DDL checksum、SQLite>=3.37 | 目标 fingerprint、STRICT、FK | schema catalog、foreign_key_check |
| MIG-003 | v1 | legacy 三表原子 rename/snapshot | 精确结构指纹、备份成功 | 原表数据保留、名称固定、无覆盖 | rename rollback、unknown trigger |
| MIG-004 | v1 | results/evidence 初始表和约束 | attempt 表尚未创建时的 FK 建表顺序已验证 | SQLite 3.37 实测创建/检查成功 | fresh init + deferred FK |
| MIG-005 | v2 | 导入 tasks/revisions/conflicts | v1 成功、legacy snapshot 一致 | row count、PK set、digest、冲突数一致 | 重复导入/异常行/中断回滚 |
| MIG-006 | v2 | legacy results 只读保护 | snapshot 完整 | 不进入规范 results，不伪造 attempt | UPDATE/DELETE 拒绝 |
| MIG-007 | v3 | 建授权/快照/token 表 | v1/v2 ledger 一致 | unique/FK/check/immutability | R2/R3/R4 绑定和重复 challenge |
| MIG-008 | v4 | 建 attempt/idempotency/audit tables | auth/token/task 关系可核验 | FK/unique/append-only/hash fields | attempt/token 单次绑定 |
| MIG-009 | v4 | 建 audit indexes/triggers | audit DDL 完整 | append-only guards 可执行 | UPDATE/DELETE 负测 |
| MIG-010 | v5 | 建五类 Projection 和 Recovery 表 | v4 audit_events 存在 | projection FK/sequence semantics | reducer/rebuild/invalid FK |
| MIG-011 | v5 | legacy task.received 导入事件和 RECEIVED projection | legacy 导入结果核验完成 | 一 task 一次迁移事件；迁移时间与原创建时间区分 | event count、projection rebuild |
| MIG-012 | v6 | 扫描既有 results | exclusive migration lock/BEGIN IMMEDIATE | 不合规行数必须为 0 | 各违规类型 fixture |
| MIG-013 | v6 | 建 result/attempt guard triggers | MIG-012 通过 | source_type、attempt、task_id 一致 | mock/host_internal/imported/unknown/executor_observation |
| MIG-014 | v6 | ledger/user_version/fingerprint 原子提交 | triggers 和固定 SQL 校验通过 | version=6、fingerprint 匹配 | 中途故障 rollback |
| MIG-015 | every version | 更新 schema_migrations + user_version | checksum/source version match | 连续版本、无 checksum drift | checksum tamper/version gap |
| MIG-016 | every version | quick_check + foreign_key_check + fingerprint | migration transaction 内 | 完整性通过才可开放业务写入 | corruption/FK failure |

## 8. 需要在生成 SQL 前关闭的设计缺口

| Gap ID | 缺口 | 风险 | 需要的处理 |
|---|---|---|---|
| SCHEMA-GAP-01 | v1 创建 results/evidence 时引用 v4 execution_attempts，创建顺序与 SQLite 3.37 行为未给出实际证明 | Fresh Init 失败或 FK 定义不兼容 | 固定建表顺序并在 SQLite 3.37.0 fixture 验证 |
| SCHEMA-GAP-02 | M2.9.2 与 M2.10.7 对 v1–v5 表归属粒度不同 | Manifest 和 migration 内容漂移 | 发布逐表版本归属表，以上述 22 表为唯一 catalog |
| SCHEMA-GAP-03 | 不可变 trigger 仅部分给出 SQL | 重要基础记录可能可被 UPDATE/DELETE | 为每表定义完整 trigger SQL 和允许更新列白名单 |
| SCHEMA-GAP-04 | 多个跨表同 task 关系只有应用层描述，没有 DB 约束 | 错绑授权、attempt、result、evidence、projection | 选择复合 FK 或 BEFORE trigger，并提供负向测试 |
| SCHEMA-GAP-05 | projection 的 last_event_id 与对象归属/sequence 对应关系不由现有 FK 保证 | Projection 可能指向其他对象事件 | 定义 reducer invariant 和数据库可表达的约束 |
| SCHEMA-GAP-06 | recovery_sessions status 与 completed_at/classification_digest 的条件约束不完整 | 恢复终态可出现矛盾 | 明确状态枚举和 CHECK/immutability 规则 |
| SCHEMA-GAP-07 | confirmation_views.source_risk_snapshot_id 只 FK 风险快照，未确保同 authorization_request | 跨授权请求快照串用 | 复合唯一键/FK 或 trigger |
| SCHEMA-GAP-08 | capability_tokens 允许受控状态更新，但具体 UPDATE 白名单和合法状态迁移未完整物化 | token 身份字段可能被改写 | 明确列级不可变 trigger + 状态迁移 guard |
| SCHEMA-GAP-09 | results v6 UPDATE guard 与不可变 UPDATE guard 的先后/触发器组合未定 | SQL 行为不确定 | 统一触发器顺序或使用单一确定性 trigger 设计 |
| SCHEMA-GAP-10 | index 候选与 UNIQUE/PK 自动索引存在重复可能 | 写放大和冗余 | SQLite 3.37 EXPLAIN QUERY PLAN 实测后冻结索引集 |
| SCHEMA-GAP-11 | schema_migrations ledger、Manifest 和 schema fingerprint 的精确字段/字节格式未在一个规范中统一 | 校验实现不一致 | 形成单一 machine-readable manifest schema 和 fingerprint profile |
| SCHEMA-GAP-12 | Genesis 与 audit_events v4 建立、metadata head 初值和 hash profile range 初值的同事务边界仍待 WP02/WP03 联合决议 | Fresh Init 可能形成不完整账本 | 固定 v4/Fresh Init 原子初始化契约和固定向量 |
| SCHEMA-GAP-13 | 22 张表以外的 ingress_receipts/artifacts/deliveries 范围决议未完成 | 产品能力可能丢失或越界 | 依据唯一目标方案 DB-DEC-07–09 关闭 |
| SCHEMA-GAP-14 | v2 legacy import 的具体时间转换、canonical JSON 与 source digest 细节需机器化 | 数据导入不可重复/不可验证 | 定义字段映射表和 deterministic transform profile |

## 9. SQL 生成前必须具备的工件

1. 经决议的唯一目标 Schema Catalog（本文件完成初版，仍有 GAP）。
2. 每张表的逐字段 DDL 规范：类型、NULL、DEFAULT、CHECK、PK、UNIQUE、FK、ON DELETE/UPDATE、STRICT。
3. 每个索引的名称、列序、排序、partial 条件和查询依据。
4. 每个 trigger 的名称、事件、WHEN 条件、执行体、固定错误码和覆盖测试。
5. 每版 Migration 的 source schema kind/fingerprint、target fingerprint、SQL checksum、minimum SQLite version、transaction boundary。
6. Genesis、Hash Profile、Event Schema Registry 和 v4 ledger 初始化接口契约。
7. v1/v2 legacy 输入 fingerprint、字段映射和导入核验报告格式。
8. SQLite 3.37.0 与当前受支持 runtime 的临时库实测记录。

## 10. 本次交付边界与下一步

本文件完成 22 张目标表的字段级清单、版本归属初稿、索引/触发器目录、外键关系矩阵、16 项 Migration requirements 和 14 项 SQL 前置缺口。

尚未完成：
- 所有 DDL 的最终机器可执行版本；
- 每个表所有列的精确 CHECK/DEFAULT/NULL 规则复核；
- 全量复合 FK/trigger 方案；
- index query-plan 证据；
- Migration SQL/Manifest；
- SQLite 3.37.0 运行时测试。

没有修改运行时代码、B-01 DDL 或用户数据库；没有执行 Migration 或 SQLite 测试。全局 `execution_enabled=false`，所有 Executor disabled。

**下一步建议：** 优先关闭 SCHEMA-GAP-01 至 SCHEMA-GAP-09，尤其是跨表关联、不可变保护和 Genesis 初始化原子边界；完成后再形成 v1–v6 的逐字段 DDL specification，避免直接写 SQL 后返工。
