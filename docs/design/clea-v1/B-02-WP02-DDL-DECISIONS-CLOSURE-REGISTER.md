# WP02 DDL Decisions Closure Register

- 工作包：WP02 E1 / B-02 B02-R09
- 状态：`DECISION_REGISTER / RECOMMENDATIONS_PROPOSED / DECISION_REQUIRED / IMPLEMENTATION_BLOCKED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 依据：`B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md`、`B-02-WP02-SCHEMA-GAP-01-09-CLOSURE-SPEC.md`、`B-02-WP02-V1-V6-SCHEMA-CATALOG-AND-MIGRATION-MATRIX.md`、`B-02-SQLITE-UNIFIED-SCHEMA-AND-MIGRATION-STRATEGY.md`
- 本文是决议登记与推荐方案，不是已批准技术基线；任何 `PROPOSED` 项须由项目发起人接受/修订后才能成为正式约束。

## 1. 使用规则

本项目按单人发起模式推进，不要求虚构多人审批或独立复核。登记状态仅允许：
- `SOURCE_EXPLICIT`：上位规范已有明确语义，可直接落实，不代表本登记表替用户作出新产品决策；
- `RECOMMENDED_PENDING_ACCEPTANCE`：有合理的数据库设计推荐，但仍需项目发起人接受；
- `BLOCKED_ON_WP03_CONTRACT`：必须先核对 WP03 权威契约，不能由 WP02 自行发明；
- `BLOCKED_ON_RUNTIME_EVIDENCE`：需要 SQLite 3.37.0 实测后才能定稿。

本轮只形成推荐与证据要求，不生成 Migration SQL，不修改运行时代码，不解除门禁。

## 2. 十二项 DDL 决议登记

### DDL-DEC-01 — v1 results/evidence 对 v4 execution_attempts 的跨版本 FK

**现状 / 来源事实**
- v1 创建 `results`、`evidence`，其 nullable `execution_attempt_id` 引用 v4 才创建的 `execution_attempts`。
- 现有字段级规范明确保留 v1 表归属，并要求 v1–v3 不开放规范 result/evidence 写入口；此安排尚未由 SQLite 3.37.0 runtime 证明。

**推荐**
- 保留 v1 中两条前向 FK，不移动表、不拆分第二张表。
- v1–v3 只允许 schema 初始化及迁移内部受控操作，不开放规范业务写入。
- v4 创建父表后执行 `PRAGMA foreign_key_check`；任何违规即失败关闭。
- v6 仍只负责结果与 attempt 的最终绑定 guard，不替代 FK。

**影响**：v1、v4、v6；`results`、`evidence`、`execution_attempts`。
**验收**：在 SQLite 3.37.0 上分别执行 v1 DDL、完整 v1–v6；检查建表成功、FK 元数据、v4 后 FK enforcement、非法引用拒绝、整条 migration 故障回滚。另测 `PRAGMA foreign_keys=ON` 连接前置条件。
**状态**：`BLOCKED_ON_RUNTIME_EVIDENCE`。不可仅凭 SQLite 版本经验认定可行。

### DDL-DEC-02 — 22 张表的 v1–v6 唯一归属

**现状 / 来源事实**
字段级规范和 Migration Matrix 已给出唯一候选分配：
- v1：schema_migrations、installation_metadata、tasks、task_revisions、task_conflicts、results、evidence；
- v2：legacy TaskStore 导入，不新增规范表；
- v3：authorization_requests、risk_notice_snapshots、confirmation_views、capability_tokens；
- v4：execution_attempts、idempotency_keys、audit_transactions、audit_events；
- v5：五类 state projection、recovery_sessions、recovery_observations；
- v6：不新增表，安装 results/attempt 最终 guard。

**推荐**
- 将以上表归属作为唯一 v1–v6 候选拓扑，不为规避前向 FK 问题而暗中重排。
- 版本职责变更必须修订版本矩阵和来源映射，不得只改 SQL 文件。
- v2 的导入/快照语义单独验收，不以“无新表”误判为无 migration 动作。

**影响**：全部 22 张表、Manifest、Migration checksum/fingerprint。
**验收**：机器化表清单逐版本比对；每张表恰好归属一个版本；空库顺序升级、精确 legacy 路径及中断恢复测试。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`。版本职责来自上位设计，是否将该矩阵冻结为项目基线仍待接受。

### DDL-DEC-03 — immutable 表 Trigger 名称与稳定错误语义

**现状 / 来源事实**
- 已明确 audit_events、audit_transactions append-only；task_revisions、task_conflicts、risk_notice_snapshots、confirmation_views、evidence、recovery_observations 等存在不可变要求。
- capability_tokens 是身份字段不可变、仅允许受控状态列更新；projection 属于可重建/可更新状态，不应误设为全表不可变。
- 完整 Trigger 名称及错误文本尚未全部固定。

**推荐**
- 建立单一 trigger inventory：每个不可变规则对应明确表、操作、触发时机和稳定错误标识。
- 错误语义优先采用机器可断言的稳定短码；如项目既有异常契约已有错误码，复用既有值，不另造平行错误体系。
- 不把 SQLite 自带 FK/CHECK 错误文本作为跨版本稳定接口。
- 对 token、results v6、legacy snapshot 等特殊表使用专用 trigger，不用宽泛的全表 immutable trigger 覆盖允许的受控列更新。

**影响**：v1、v2、v3、v4、v5、v6 triggers 与 trigger catalog。
**验收**：逐表 INSERT/UPDATE/DELETE 正反例；错误码/触发时机断言；确认合法列更新不会被 immutable trigger 误拒绝。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`。具体错误码若上位契约未定义，保持待决，不在本登记表伪造既有值。

### DDL-DEC-04 — 跨表复合 UNIQUE/FK、NULL 组合与 ON DELETE/UPDATE

**现状 / 来源事实**
原始单列 FK 无法完整保证 task/revision/authorization/attempt 同属一个业务对象。受影响关系包括：
- execution_attempts 与 task_revisions、authorization_requests、capability_tokens；
- idempotency_keys.task_id 与 execution_attempts 所属 task；
- evidence 的 task/attempt/result 组合；
- recovery_observations 的 task/attempt/evidence 组合；
- confirmation_views 与 risk_notice_snapshots 同属 authorization；
- audit_events 的 task/revision 及关联实体一致性。

**推荐**
- 对可以由物理列表达的归属关系，优先建立父表复合 UNIQUE 键与子表复合 FK；只有无法由现有列表达的语义才使用触发器或 WP03 reducer。
- 对可空复合键，明确采用“全空或全非空”的 CHECK，避免 SQLite 对含 NULL 的复合 FK 跳过匹配检查；逐个关系定义，不做全局机械套用。
- 删除/更新策略默认 RESTRICT/NO ACTION；审计事实、历史快照和 attempt 不级联删除。仅在上位生命周期明确要求时允许 CASCADE。
- 不允许通过 ON UPDATE CASCADE 改写身份标识；主键/身份字段应不可变。
- 每条关系必须登记列序、父 UNIQUE 列序、NULL 合法组合和 delete/update action。

**影响**：v1、v3、v4、v5；tasks/revisions/auth/token/attempt/results/evidence/recovery/audit。
**验收**：跨 task、跨 revision、跨 authorization、跨 attempt 的错配注入；NULL 矩阵（全空、全非空、部分空）；删除父行与更新身份列；`foreign_key_check`。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`。具体列清单须以完整字段矩阵逐关系展开后才能写 SQL。

### DDL-DEC-05 — Projection checkpoint 与对象归属

**现状 / 来源事实**
Projection 有 `last_event_id`、`last_sequence_no`，原始单列 FK 无法证明二者指向同一事件，也不能单独证明事件属于当前 projection 对象。

**推荐**
- 在 audit_events 建立可引用的唯一键 `(event_id, sequence_no)` 或使用已有唯一 sequence_no 构成可实现的复合 FK；选择前先检查 SQLite 父键唯一性和字段定义。
- 对 task/auth/attempt projection，额外绑定 event 的对应对象 ID；对 result/evidence projection，若 audit_events 没有独立 result/evidence 列，不伪造物理 FK，改由 WP03 Registry/Reducer 的事件 payload 规则验证。
- Projection 更新必须原子更新 event ID 与 sequence；checkpoint 只能前进，除非显式 rebuild 流程。
- 不可将 projection 当成权威事件事实。

**影响**：v4、v5；audit_events 与五类 projection。
**验收**：event ID 与 sequence 错配、跨 task/auth/attempt event、sequence 倒退、projection rebuild、payload 引用 result/evidence 错配。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`；result/evidence payload 归属部分 `BLOCKED_ON_WP03_CONTRACT`。

### DDL-DEC-06 — Recovery 状态值、迁移图与字段组合

**现状 / 来源事实**
`recovery_sessions.status` 字面值未由现有字段级 DDL 固定；`completed_at_utc`、`classification_digest` 的组合语义需与 WP03 Recovery 规范一致。

**推荐**
- 不在 WP02 独立发明 status enum、终态集合或恢复分类名称。
- 从 WP03 Recovery 状态机提取完整状态字面值、合法边、终态、重入规则和失败/阻断语义后，分别实现 CHECK（静态集合）与 trigger（迁移边）。
- 只有 WP03 明确“完成”语义后，才定义 completed_at 与 classification_digest 的 NULL/非 NULL 组合；不要把“非空 digest”自动等同成功。
- Recovery observations 保持 append-only；session 状态可按状态机受控更新。

**影响**：v5 recovery_sessions/recovery_observations，可能影响 WP03 reducer。
**验收**：每条合法边、每条非法边、终态再次更新、完成时间缺失/提前设置、digest 缺失/错误、并发恢复及重复观察。
**状态**：`BLOCKED_ON_WP03_CONTRACT`。当前登记表不提出虚构状态名称。

### DDL-DEC-07 — Confirmation R3/R4 等级值与同授权快照 guard

**现状 / 来源事实**
`confirmation_views.source_risk_snapshot_id` 可空且单列 FK 不能证明风险快照属于同一 authorization request。字段级规范要求 R3/R4 引用同一授权风险快照，但等级字面值由授权契约定义。

**推荐**
- 使用 `risk_notice_snapshots(authorization_request_id, risk_notice_snapshot_id)` 复合唯一父键；confirmation_views 增加对应授权列的复合 FK，或在现有列结构不允许时用 INSERT guard 验证同一授权归属。
- R3/R4 等级的确切值必须从授权/确认权威契约提取；不新增同义级别。
- 由契约明确哪些级别必须有快照、哪些级别可空；CHECK/trigger 对该矩阵强制执行。
- 对同一 challenge 的快照关系同时检查 challenge_id 一致性。

**影响**：v3 risk_notice_snapshots、confirmation_views。
**验收**：同 auth/跨 auth、同 challenge/跨 challenge、必需快照缺失、允许为空、快照 UPDATE/DELETE 拒绝。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`；等级枚举 `BLOCKED_ON_WP03/AUTHORIZATION CONTRACT`。

### DDL-DEC-08 — Capability Token 合法状态迁移

**现状 / 来源事实**
表级 CHECK 已限定 ISSUED、CONSUMED、EXPIRED、REVOKED，并约束 consumed_at 与 CONSUMED 对应；但合法状态边并未定义。

**推荐**
- 先从 WP03 token lifecycle / authorization contract 核对合法状态图。
- 数据库至少禁止身份字段变化和 DELETE；只允许状态机明确授权的状态列更新。
- 不应仅凭枚举集合推断所有状态可互相转换；不得默认允许复活、重复消费或终态回退。
- 消费 token 与绑定的 starting attempt 必须在同一事务中原子完成；失败时 token 状态、attempt、idempotency 与 audit group 一并 rollback。

**影响**：v3 capability_tokens，v4 execution_attempts/idempotency/audit ledger。
**验收**：状态机全边覆盖、重复消费、过期消费、撤销后消费、身份列篡改、attempt 绑定错误、事务故障注入 rollback。
**状态**：`BLOCKED_ON_WP03_CONTRACT`。CHECK 字面值已有来源；状态迁移白名单尚不能自行关闭。

### DDL-DEC-09 — Results v6 单一 UPDATE guard 与 v1→v6 原子替换

**现状 / 来源事实**
results v1 已有基础不可变 UPDATE/DELETE 保护；v6 要增加 attempt binding 检查，并要求最终结果不可变。字段级规范推荐单一 UPDATE trigger，避免多个 BEFORE UPDATE trigger 执行顺序不确定。

**推荐**
- v6 使用一个确定性的 UPDATE guard，按固定逻辑先检查绑定不变量，再拒绝不允许的结果 UPDATE；错误优先级写入测试契约。
- v1 基础 UPDATE guard 的删除与 v6 新 guard 的安装在同一 migration transaction 内完成，避免中间出现无保护窗口。
- DELETE guard 保持有效；不得因替换 UPDATE guard 顺带移除 DELETE 防护。
- 如结果记录存在唯一允许的系统修复/导入更新，必须由上位契约明确列白名单；当前不假设存在例外。

**影响**：v1 results triggers、v6 replacement/guard。
**验收**：绑定错误与 immutable 同时成立时验证错误优先级；v6 中断故障注入；确认 rollback 后 v1 guard 仍完整、commit 后 v6 guard 唯一存在；INSERT 来源矩阵与 DELETE 拒绝。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE` + `BLOCKED_ON_RUNTIME_EVIDENCE`。

### DDL-DEC-10 — 候选索引的纳入标准

**现状 / 来源事实**
已有来源明确索引与查询驱动候选索引两类；候选索引不应只因“可能有用”进入固定 Schema。

**推荐**
- 来源明确索引纳入基线；候选索引只有在对应真实查询、数据规模假设及 EXPLAIN QUERY PLAN 证据表明有收益时纳入。
- 同时记录写入放大、额外存储和重复/前缀索引检查。
- 索引一经 Migration 发布即不可原地删除或改定义；后续调整使用新 migration。
- Manifest fingerprint 覆盖全部正式索引。

**影响**：v1、v4、v5 索引与 Manifest。
**验收**：代表性查询计划、无索引/有索引对照、冗余索引检查、Schema inventory。
**状态**：`BLOCKED_ON_QUERY_PLAN_EVIDENCE`。当前不为候选索引虚构性能收益。

### DDL-DEC-11 — WP03 Genesis、Hash Profile 与 ledger 初始化事务

**现状 / 来源事实**
WP03 定义唯一 Audit Ledger、Genesis、canonicalization 和 Hash Profile；WP02 负责物理表与 Fresh Init/Migration。现有 WP02 设计要求这些对象的初始化与其 ledger 状态原子一致，但具体 Genesis 固定值和初始化事件内容必须来自 WP03。

**推荐**
- WP02 不复制 B-01 zero hash、SYSTEM_GENESIS 或 B-01 hash domain separator。
- 取得 WP03 规范后形成联合初始化契约，明确 genesis metadata、hash profile metadata、首个 sequence/head、初始 audit transaction/event 是否存在及其字节级 canonicalization。
- Genesis/metadata 与 audit ledger 初始化放在单一、可回滚的事务边界；失败不得留下半初始化数据库。
- 不允许 WP02 用空值、默认值或自行构造事件补齐 WP03 缺失信息。

**影响**：v1 installation_metadata、v4 audit_transactions/audit_events、Fresh Init Runner/Manifest。
**验收**：初始化成功固定向量、事务中断 rollback、重复初始化拒绝、metadata/ledger/head 一致、hash chain verification。
**状态**：`BLOCKED_ON_WP03_CONTRACT`。

### DDL-DEC-12 — SQL canonicalization 与 Schema Fingerprint 算法

**现状 / 来源事实**
Manifest 需要可重复验证目标 Schema，但表/索引/trigger SQL 的规范化字节规则尚未在当前字段级规范中完全固定。

**推荐**
- 区分 migration artifact checksum（对 SQL 文件确切字节计算）与 runtime schema fingerprint（对 SQLite 实际 schema 对象计算）；两者不可混为一谈。
- artifact checksum 不做换行、空白或 SQL 重写规范化，直接对发布文件确切字节计算。
- runtime fingerprint 必须定义纳入对象类型、名称排序、SQL 文本处理、SQLite 内部对象排除规则、编码、分隔符和 hash 算法，并提供固定测试向量。
- 不能仅对 `sqlite_master.sql` 拼接后哈希而不定义排序/分隔/NULL 处理。
- 若既有 WP02 Runner 已定义算法，优先核对并复用；不要创建第二种互不兼容 fingerprint。

**影响**：所有 migration、Manifest、Runner、Schema verification。
**验收**：相同 Schema 重复 fingerprint 一致；对象顺序扰动不改变结果；对象定义变化必然改变结果；SQLite 3.37.0 固定向量；跨平台字节一致。
**状态**：`RECOMMENDED_PENDING_ACCEPTANCE`；如现有 runner 有正式算法，应先做兼容性核对。

## 3. 依赖关系与关闭顺序

1. 先核对并取得 WP03 原文：DDL-DEC-06、08、11，以及 DDL-DEC-05/07 涉及的事件/授权关联契约。
2. 冻结字段关系矩阵：DDL-DEC-04；其结果决定 DDL-DEC-05、07 的可实现复合键。
3. 固定不可变规则和错误语义：DDL-DEC-03；同时固定 Results v6 guard：DDL-DEC-09。
4. 固定表归属：DDL-DEC-02；完成跨版本 FK 的 SQLite 3.37.0 运行时验证：DDL-DEC-01。
5. 查询计划评估：DDL-DEC-10。
6. 定义 checksum/fingerprint：DDL-DEC-12。
7. 联合固化 Genesis/Hash 初始化边界：DDL-DEC-11。
8. 全部接受后才生成最终 Migration SQL/Manifest；SQL 生成后运行完整 SQLite 3.37.0 测试矩阵。

## 4. 当前结论

**可由现有材料支持的推荐方向**：保留既定 v1–v6 表归属；复合归属优先用 FK；审计与快照 append-only；身份字段不可变；projection 非权威；token/recovery 状态机必须服从 WP03；结果 v6 guard 原子替换；artifact checksum 与 runtime fingerprint 分离。

**仍未关闭**：DDL-DEC-01 至 DDL-DEC-12 全部尚未成为正式项目决议。部分推荐虽有充分设计依据，仍需项目发起人接受；WP03 状态机、Genesis/Hash 契约及 SQLite 3.37.0 runtime 证据不能由文档推测替代。

本轮没有：
- 生成或修改 WP02 v1–v6 Migration SQL / Manifest；
- 修改 B-01 DDL、Manifest、Runner 或 runtime；
- 执行 SQLite 3.37.0 runtime tests 或查询计划测试；
- 连接或修改任何用户数据库；
- 创建/消费 token、attempt 或启动 Executor；
- 解除 WP02 E1 / B-02 实施门禁。

全局安全基线保持：`execution_enabled=false`，所有 Executor disabled。

## 5. 下一步

先定位并逐段核对 WP03 Recovery、Capability Token、Confirmation、Genesis/Hash Profile 的权威条款；将本登记表中所有 `BLOCKED_ON_WP03_CONTRACT` 项替换为精确来源引用，再把其余可裁决项整理成一页项目发起人决议摘要。

## 6. WP03 contract reconciliation addendum (2026-12-15)

The authoritative crosswalk `B-02-WP02-WP03-AUTHORITATIVE-CONTRACT-TRACEABILITY.md` establishes that the earlier "waiting for WP03" statuses were too conservative. The upstream contracts already define the Recovery Session state set, Token state graph, R3/R4 risk levels and confirmation levels, and Genesis/Hash Profile constants.

Status corrections:
- DDL-DEC-06: `SOURCE_EXPLICIT`. Recovery states are CREATED/SCANNING/CLASSIFYING/COMPLETED/BLOCKED/ABANDONED; six trigger values and nine candidate state edges are mapped in the consolidated Recovery Session proposal. Field CHECK and Trigger implementation/test remain WP02 work.
- DDL-DEC-08: `SOURCE_EXPLICIT`. Token transitions are ISSUED→CONSUMED/EXPIRED/REVOKED; all three are terminal. The candidate v3 SQL now enforces identity immutability, these transitions and no-delete.
- DDL-DEC-07: `SOURCE_EXPLICIT`. Risk levels are R0–R5; R3/R4 require `double` confirmation and a same-authorization risk snapshot; R1/R2 use `single`; R5 is denied. The candidate SQL uses a composite FK plus an INSERT guard for snapshot/challenge binding and R3/R4 required snapshot.
- DDL-DEC-11: `SOURCE_EXPLICIT`. Genesis version/hash, JCS version, hash profile, domain separator, framing and fixed vector are defined in the authoritative traceability document. Fresh Init must still implement and test them atomically; no B-01 hash values may be reused.

The current candidate SQL includes the database-expressible portions. It does not claim that SQLite alone proves two independent human confirmation actions, a trusted ledger, unresolved_count=0, Evidence trust, or complete five-event UoW atomicity. Those remain Host/Coordinator/EventStore responsibilities.

This addendum does not itself make any proposed trigger diagnostic string a released public error API. Candidate diagnostics remain subject to final catalog/fingerprint freeze.


## 7. WP02 SQL candidate implementation status (2026-12-15)

The source-explicit contracts above have now been mapped into candidate SQL:
- DDL-DEC-06: v5 Recovery Session CHECK/field combinations and nine-edge transition Trigger are implemented in the candidate and covered by SQLite 3.37.0 tests.
- DDL-DEC-07: v3 same-authorization composite FK plus R3/R4 required snapshot/same-challenge INSERT guard are implemented in the candidate and covered by negative/positive tests.
- DDL-DEC-08: v3 Token identity, allowed ISSUED→terminal transitions, terminal-state protection and no-delete guards are implemented and tested.
- DDL-DEC-11: v1 Fresh Init initializes Genesis version/hash, empty ledger head, canonicalization/hash profile pointers and initial sequence-1 profile range using Host-bound values; genesis/profile rows are protected against UPDATE/DELETE.

These are candidate SQL implementation statuses, not a production release. The fixed 894-byte event canonicalization/hash vector, EventStore five-event transaction group, runtime ledger-head advancement and full legacy Recovery import remain outside the current DDL test harness.


R5 denial is now also expressed in candidate SQL: authorization requests may record risk level R5, but confirmation-view INSERT and Capability Token INSERT are rejected. The v3 candidate CHECKs the R0–R5 and single/double domains and binds R1/R2 to single and R3/R4 to double. These guards are covered by an explicit R5 negative test.


## 8. Legacy TaskStore migration RequestId contract (2026-12-15)

- Status: `SOURCE_EXPLICIT / HOST_PORT_IMPLEMENTED_AND_EXACT_RUNTIME_VERIFIED`.
- Source: M2.9.6 §3.2.1 Legacy TaskStore Migration Request Identity Addendum.
- Decision: because the exact legacy TaskStore v0 source has no original request_id, Host allocates a new typed `RequestId` using `IdGenerator.new_request_id()` for each imported task. The value identifies the migration observation only; it is not claimed to be the historical transport request.
- Event payload remains `task.received` with `source_type='legacy_migration'`, the imported revision-1 task_digest, and accepted outcome.
- Original legacy created_at remains on task/revision. The migration observation uses Host migration time.
- The additive IdGenerator Port and SecureIdGenerator method are committed; both dedicated tests passed in exact-runtime B-01 CI run `49465432126` (301 B-01 tests total).
- This resolves the request_id mapping gap only. It does not make the legacy Manifest profile runnable; WP03 EventStore/TransactionCoordinator append and RECEIVED Projection integration remain required.
