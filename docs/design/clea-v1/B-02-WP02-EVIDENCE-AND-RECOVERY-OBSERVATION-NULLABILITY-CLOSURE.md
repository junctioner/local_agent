# WP02 Evidence and Recovery Observation NULLability Closure

- 工作包：WP02 E1 / B-02
- 状态：PROPOSED / SOURCE_RECONCILED / PARTIALLY_CLOSED / REGISTRY_MAPPING_REQUIRED
- 日期：2026-12-15
- 适用分支：design/clea-v1-b01-ddl
- 本文只关闭现有权威材料能够证明的关系；不把推断提升为规范，不生成 Migration SQL。

## 1. 核验来源与证据范围

本次逐段核对：
1. docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md，尤其是结果、Evidence、Recovery Session/Observation 的目标 DDL、外键/保留约束。
2. docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md，尤其是五事件消费事务、execution.start_failed UoW、Result v2、Projection Reducer。
3. 当前分支的 WP02 Composite Foreign Key and NULLability Closure Specification。

M2.9.7 Recovery 专项源文件本轮未能通过仓库路径定位；不能据此声称已经完成 Recovery Observation Registry 的逐事件核验。M2.10.8 是本轮可核验的 WP03 事件/UoW 来源，但它没有提供完整的 Evidence/Recovery Observation 事件字段矩阵。

## 2. 权威物理字段事实

### 2.1 results

M2.9.2 定义：
- task_id NOT NULL；
- execution_attempt_id NULL；
- source_type 限定为 host_internal、mock、executor_observation、imported、unknown；
- executor_observation 必须有 execution_attempt_id；
- mock 不得有 execution_attempt_id；
- mock_only 与 source_type 有对应 CHECK；
- 非 executor_observation 来源不得标记 execution_verified=1。

WP03 Result v2 进一步明确：
- mock 是 task-scoped，execution_attempt_id 为空；
- executor_observation 必须有真实 attempt ID；
- host_internal/imported/unknown 可选 attempt；若提供，必须属于同一 task。

结论：Results 的 attempt NULL 组合已有明确规则，可由 CHECK + 同 task FK/Trigger 表达。不得把这套 Result 规则套用到 Evidence。

### 2.2 evidence

M2.9.2 物理定义：
- evidence_id 是主键；
- task_id、execution_attempt_id、result_id 均可 NULL；
- 三列各自具有独立单列 FK；
- evidence_type、source_type、content_digest、storage_ref、recorded_at_utc 按其字段定义保存；
- Evidence 是追加/不可变记录，禁止 UPDATE/DELETE。

M2.9.2 没有规定三个引用列必须全空、全非空或按固定配对填写，也没有给出完整的 8 种 NULL/非 NULL 组合真值表。

WP03 对特定 execution.start_failed UoW 明确要求测试 Evidence 是 Host 结构化合成观察，且事件引用 task_id、execution_attempt_id、evidence_id；这证明该事件场景需要三者关联，但不能推出所有 Evidence 行都必须同时具有 task、attempt、result。

结论：
- 保留三个独立 nullable 字段和单列 FK。
- 不增加全局三列 all-null/all-not-null CHECK。
- 不增加 execution_attempt_id IS NOT NULL => task_id IS NOT NULL 的全局 CHECK，除非上位 Evidence Contract 明文规定。
- 不增加 result_id IS NOT NULL => task_id IS NOT NULL 的全局 CHECK，除非上位 Evidence Contract 明文规定。
- 对同一行同时填写 task_id 与 execution_attempt_id 的情况，可安全要求两者所指向的 Attempt 属于同一 Task；这是已填写双引用的归属一致性，不改变单列各自可空语义。
- 对同一行同时填写 task_id 与 result_id 的情况，可安全要求 Result.task_id 等于 Evidence.task_id；不要求 result_id 单独出现时 task_id 必须非空。
- Evidence 与 Result 的 attempt 是否必须相同，现有来源没有全局定义；不增加该约束。

### 2.3 recovery_observations

M2.9.2 物理定义：
- recovery_session_id NOT NULL；
- task_id、execution_attempt_id、evidence_id 在物理 DDL 初稿中声明为 nullable；
- 三个对象引用各自有独立单列 FK；
- observation_type、observation_json、recorded_at_utc NOT NULL；
- Recovery Observation 是追加/不可变记录，禁止 UPDATE/DELETE。

M2.9.7 §3.3 明确：每条通过 execution.recovery_observation_recorded 事件持久化的 Observation 必须关联一个已登记 Evidence。M2.10.13 WP08 §3.3 再次明确每条持久化 Observation 必须关联已登记 Evidence。因此，虽然 M2.9.2 初稿把 evidence_id 声明为 nullable，最终业务持久化不变量要求 evidence_id NOT NULL。推荐在 WP02 DDL 中直接改为 NOT NULL；不可只依赖调用方自律。

结论：
- recovery_session_id NOT NULL，并保留 FK。
- task_id、execution_attempt_id 继续可空，代表精确关联仅在适用时填写。
- evidence_id 对每条正式持久化 Observation 必须非 NULL，且必须引用已登记 Evidence；该 Evidence 可以 unverified，存在引用不提升可信度。
- 不增加 task_id 与 execution_attempt_id 的全空/全非空 CHECK；仅当二者同时非 NULL 时验证 Attempt 属于该 Task。
- observation_type 固定枚举由 M2.9.7 §3.3 定义；事件级 JSON Schema 和因果约束由 Coordinator/UoW 执行。
- 未提交的内存对象不属于数据库持久化行，不构成 evidence_id 为空的例外。

## 3. 可纳入 SQL 的约束建议

### 3.1 Evidence

继续保留现有单列 FK：
- evidence.task_id -> tasks.task_id
- evidence.execution_attempt_id -> execution_attempts.execution_attempt_id
- evidence.result_id -> results.result_id

建议增加父表候选 UNIQUE：
- execution_attempts(execution_attempt_id, task_id)
- results(result_id, task_id)

建议增加条件归属验证（复合 FK 或等价 BEFORE INSERT/UPDATE guard，按实际 NULL 语义选择）：
1. 当 Evidence.task_id 和 Evidence.execution_attempt_id 均非 NULL，Attempt 必须属于该 task。
2. 当 Evidence.task_id 和 Evidence.result_id 均非 NULL，Result 必须属于该 task。
3. 不因 Evidence.task_id 为 NULL 而跳过已有的单列 attempt/result FK。
4. 不限制 Evidence.task_id、execution_attempt_id、result_id 的其他 NULL 组合，除非 Evidence Registry 给出明确规则。
5. 所有 Evidence 行仍由 append-only Trigger 禁止 UPDATE/DELETE。

若采用复合 FK：
- FOREIGN KEY(execution_attempt_id, task_id) REFERENCES execution_attempts(execution_attempt_id, task_id)
- FOREIGN KEY(result_id, task_id) REFERENCES results(result_id, task_id)

SQLite 对任一子键列为 NULL 的复合 FK 不执行父行匹配。因此复合 FK 只校验两个值都存在时的同 Task 关系；原有单列 FK 必须保留，确保单独填写 attempt_id/result_id 时仍验证对象存在。

### 3.2 Recovery Observation

继续保留现有单列 FK：
- recovery_observations.recovery_session_id -> recovery_sessions.recovery_session_id
- recovery_observations.task_id -> tasks.task_id
- recovery_observations.execution_attempt_id -> execution_attempts.execution_attempt_id
- recovery_observations.evidence_id -> evidence.evidence_id

建议增加父表候选 UNIQUE：
- execution_attempts(execution_attempt_id, task_id)
- evidence(evidence_id, task_id)

并将 recovery_observations.evidence_id 从 M2.9.2 初稿 nullable 修订为 NOT NULL，以落实 M2.9.7 / M2.10.13 已有的持久化不变量。

条件归属规则：
1. task_id 与 execution_attempt_id 均非 NULL 时，Attempt 必须属于该 task。
2. task_id 与 evidence_id 均非 NULL 时，Evidence.task_id 必须非 NULL 且等于该 task；若 Evidence.task_id 为 NULL，则该组合无法证明同 Task，按保守策略拒绝将其用于需要 task 归属的 Observation。
3. execution_attempt_id 与 evidence_id 同时非 NULL，但 task_id 为 NULL 时，不增加 attempt/evidence 等价关系；现有来源未证明 Evidence 必须绑定其观察到的 Attempt。
4. Recovery Session 必须存在；不额外要求 observation.host_session_id，因为当前物理表没有该字段。
5. Observation 的对象引用组合由 observation_type/Event Registry 决定；全局 Trigger 只校验可证明的跨表一致性。

### 3.3 Trigger 形式与可选性

对于上面条件归属：
- 可用复合 FK，但需为父表增加精确匹配的 UNIQUE 父键；
- 若复合 FK 与现有列序/NULL 语义冲突，可使用 BEFORE INSERT 和 BEFORE UPDATE guard；
- Evidence / recovery_observations 本身不可变，通常只需 INSERT guard；UPDATE 仍由 immutable Trigger 拒绝；
- 不得同时安装互相重复且错误文本不一致的多套 INSERT guard；
- Trigger 只能校验数据库可见的关系，不能代替 Event Registry 的 payload/schema 验证。

## 4. 逐项 NULL 矩阵

### 4.1 Evidence

| task_id | execution_attempt_id | result_id | 当前权威允许性 | SQL 处理 |
|---|---|---|---|---|
| NULL | NULL | NULL | 未被禁止；是否可用于某 evidence_type 待 Registry | 保留，不加全局 CHECK |
| 非 NULL | NULL | NULL | 未被禁止 | task 单列 FK |
| NULL | 非 NULL | NULL | 未被禁止 | attempt 单列 FK；不强制 task_id |
| NULL | NULL | 非 NULL | 未被禁止 | result 单列 FK；不强制 task_id |
| 非 NULL | 非 NULL | NULL | 关系可验证 | 单列 FK + 同 Task 条件关系 |
| 非 NULL | NULL | 非 NULL | 关系可验证 | 单列 FK + Result 同 Task 条件关系 |
| NULL | 非 NULL | 非 NULL | 两对象分别存在；相互关系未定义 | 保留，不增加 attempt/result 等价约束 |
| 非 NULL | 非 NULL | 非 NULL | task/attempt/result 分别存在；同 task 可核验 | 同 Task 条件关系；不推断 result.attempt 必须等于 evidence.attempt |

“未被禁止”不等于每种组合都已由业务 Registry 证明合法。它表示当前权威物理 Schema 没有授权我们增加拒绝它的全局 CHECK；事件类型级限制仍待 Registry 核验。

### 4.2 Recovery Observation

| task_id | execution_attempt_id | evidence_id | 正式持久化允许性 | SQL 处理 |
|---|---|---|---|---|
| NULL | NULL | NULL | **禁止**：每条持久化 Observation 必须关联 Evidence | evidence_id NOT NULL |
| 非 NULL | NULL | NULL | **禁止** | evidence_id NOT NULL |
| NULL | 非 NULL | NULL | **禁止** | evidence_id NOT NULL |
| NULL | NULL | 非 NULL | 允许；session-scoped observation | Evidence 单列 FK |
| 非 NULL | 非 NULL | NULL | **禁止** | evidence_id NOT NULL；若 task/attempt 均有值则同 Task |
| 非 NULL | NULL | 非 NULL | 允许；Evidence 的 task 归属按可证明关系核验 | 单列 FK + 条件同 Task 校验 |
| NULL | 非 NULL | 非 NULL | 允许；不推断 Evidence 必须绑定该 Attempt | 各自单列 FK；不强制 Attempt/Evidence 等价 |
| 非 NULL | 非 NULL | 非 NULL | 允许；Task/Attempt 必须同 Task；Evidence 归属另行核验 | 单列 FK + 条件同 Task 校验 |

## 5. Event Registry 与 UoW 特定约束

WP03 已明确的相关规则：
- execution.start_failed UoW 包含 evidence.registered、execution.start_failed、task.state_changed 和 Projection 更新，全部同一 UoW。
- 测试 Evidence 是 Host 结构化合成观察；start_failed 事件包含 task_id、execution_attempt_id、evidence_id、host_session_id 等因果字段。
- Result v2 的来源/attempt 规则如第 2.1 节所述。
- Reducer 必须验证 event_type@schema_version、状态迁移、缺失关联对象、因果引用；遇到错误停止。
- Projection rebuild 必须重新验证 task/auth/attempt/result/evidence 引用，不补造基础 Evidence 或 Observation。

因此，以下是 UoW/Registry 校验而非全局列 CHECK：
1. execution.start_failed 的 evidence_id 必须存在，且 Evidence 必须与该事件 task/attempt 对应。
2. evidence.registered 事件的 payload schema、evidence_type/source_type/digest 必须按对应版本验证。
3. recovery_observation_recorded 的 payload 必须引用正确的 recovery_session_id、observation_id；ABANDONED 人工决策场景还须满足 M2.9.7 规定的 Evidence/Observation 组合。
4. observation_type 枚举已由 M2.9.7 §3.3 固定；每种类型的 task_id / execution_attempt_id 适用性、严格 observation_json Schema 和 EvidenceType 组合仍须逐项映射。
5. 上述记录、事件、Projection 和 Ledger Head 的原子性按对应 UoW 规则执行。

## 6. 待补充的 Registry 规范

本轮已定位 M2.9.7 Recovery 规范、M2.10.13 WP08 与 M2.10.12 WP07；固定枚举和通用必填规则已可确认，但逐类型 JSON Schema 与 EvidenceType 交叉矩阵仍有以下缺口：
- evidence_type 全部枚举及其 task/attempt/result 引用要求；
- Evidence source_type allowlist 已由 WP07 §7.1 明确为 native_host、firefox_extension、user_interaction、executor_observation、imported、mock、chatgpt_dom；仍需按 evidence_type 确定允许来源组合；
- 各 evidence.registered / evidence.digest_verified / execution.start_failed 事件版本的 payload schema；
- M2.9.7 §3.3 已冻结 observation_type 枚举：DATABASE_OPENED、SCHEMA_CHECKED、AUDIT_CHECKED、TRANSACTION_GROUP_CHECKED、BASE_RECORDS_CHECKED、PROJECTION_CHECKED、PROCESS_IDENTITY_OBSERVED、PROCESS_EXIT_OBSERVED、RESULT_RECEIVED、RESULT_VERIFIED、EVIDENCE_VERIFIED、EXTERNAL_STATEMENT_RECORDED、BACKUP_VERIFIED、RESTORE_DIFF_COMPUTED、MANUAL_DECISION_RECORDED；
- 每种 observation_type 对 task_id / execution_attempt_id 的精细适用条件及 observation_json 严格 Schema 尚需逐项映射；evidence_id 对所有持久化 Observation 已确定必填；
- ABANDONED 的 MANUAL_DECISION_RECORDED Observation 必须先登记 Evidence；M2.10.13 WP08 §9.3 明确先登记 user_interaction Evidence；M2.9.7 §10.1 的 ABANDON_RECOVERY_SESSION 是人工处置类别，MANUAL_DECISION_RECORDED 是 Observation 类型。当前读取的权威段落没有指定该 Evidence 的 evidence_type，也没有给出完整 task_id/attempt_id 组合规则，不得猜定；
- observation 与 session.host_session_id 的关联是否需要由 payload 或额外物理列保证。

不得以本表格中的“当前未被禁止”替代上述 Registry 的正式允许矩阵。

## 7. DDL 决议映射

| 决议 | 本轮结论 | 关闭状态 |
|---|---|---|
| DDL-DEC-04 Evidence 关系 | 不增加全局 NULL 配对 CHECK；加入可证明的条件同 Task 约束；保留单列 FK | 部分关闭 |
| DDL-DEC-04 Recovery Observation 关系 | session_id NOT NULL；三个可选引用独立 nullable；仅加入可证明的条件同 Task 约束 | 部分关闭 |
| DDL-DEC-05 Projection | 本轮不改变 Projection checkpoint 方案 | 未改变 |
| DDL-DEC-06 Recovery | 不改变状态字段/状态迁移争议 | 仍阻断 |
| DDL-DEC-07 Confirmation | 不改变风险快照关系方案 | 未改变 |

## 8. SQLite 3.37.0 测试矩阵

| ID | 对象 | 测试 |
|---|---|---|
| EN-01 | Evidence 独立 FK | 三个引用列分别单独填写有效/无效 ID |
| EN-02 | Evidence NULL 矩阵 | 八种组合均验证基础 DDL 不因臆造 CHECK 拒绝；Registry 禁止组合另做业务测试 |
| EN-03 | Evidence task/attempt | 同 Task 通过，跨 Task 拒绝，attempt 单独非 NULL 仍验证存在 |
| EN-04 | Evidence task/result | 同 Task 通过，跨 Task 拒绝，result 单独非 NULL 仍验证存在 |
| EN-05 | Evidence attempt/result | 不施加未经规范定义的等价约束 |
| EN-06 | Recovery Observation session | session_id 必填且父 session 必须存在 |
| EN-07 | Recovery Observation task/attempt | 同 Task 通过，跨 Task 拒绝，attempt 单独非 NULL 仍验证存在 |
| EN-08 | Recovery Observation task/evidence | Evidence.task_id 匹配通过；Evidence.task_id NULL 时按需归属场景拒绝 |
| EN-09 | Recovery Observation NULL 矩阵 | evidence_id=NULL 必须拒绝；task_id/attempt_id 的四种 NULL 组合按适用性测试 |
| EN-10 | Append-only | Evidence 与 Observation 的 UPDATE/DELETE 全部拒绝 |
| EN-11 | UoW | start_failed 的 Evidence、事件、Projection 原子提交/回滚 |
| EN-12 | IntegrityChecker | 人为制造跨 Task 关系后检查器报告不一致 |

必须在精确 SQLite 3.37.0 执行并记录 sqlite_version()、输入行、预期/实际结果和 PRAGMA 检查；当前尚无运行结果。

## 9. SQLite 3.37.0 最小实验夹具

已新增独立测试文件：
- `tests/test_wp02_evidence_recovery_fk_sqlite3370.py`

测试使用独立内存数据库和最小 STRICT 表结构，不读取/修改 B-01 `v0001.sql`，也不冒充 WP02 正式 Migration。验证范围：
- 精确运行时断言 sqlite3.sqlite_version_info == (3, 37, 0)；
- SQLite 3.37.0 复合父键 UNIQUE + 复合 FK 的可用性；
- Evidence 的三个可空引用独立性、单列 FK 仍有效、task/attempt/result 同 Task 条件；
- Recovery Observation 的 evidence_id NOT NULL、session FK、task/attempt 可空和条件同 Task；
- Evidence.task_id 为 NULL 时，不允许把它作为与非空 Observation.task_id 的同 Task 证明；
- PRAGMA foreign_keys 与 foreign_key_check。

已把该测试接入现有精确 SQLite 3.37.0 GitHub Actions 工作流：
`.github/workflows/b01-exact-sqlite-3370-python.yml`
在原 B-01 全套测试之后独立执行，不加入 B-01 的显式 TEST_MODULES 清单。

截至本文件更新时，GitHub Actions run `49448468238` 已启动，正在构建 SQLite 3.37.0；Python 3.10.12 构建、精确版本断言、B-01 suite 和 WP02 实验均尚未报告结果。不得把 in_progress 记为测试通过。

## 10. 本轮结论

已能确定：
- Results 有明确的 source_type/attempt NULL 规则。
- Evidence 三个关联列和 Recovery Observation 三个关联列在物理层独立 nullable，现有上位 Schema 没有全局配对 CHECK。
- 所有单列 FK 必须保留；跨 Task 的可证明关系可由复合 FK/条件 Trigger 加固。
- Event-specific 的强约束属于 Registry/Coordinator/UoW，不应错误推广为所有行的全局 CHECK。
- Evidence / Observation 继续 append-only。

仍不能确定：
- Evidence 各 evidence_type/source_type 的完整 NULL 允许矩阵；WP07 说明每种 EvidenceType 必须声明允许来源和 task/attempt/result 关联，但本轮尚未找到可逐类冻结的完整 Catalog 表。
- Recovery Observation 各 observation_type 对 task_id / execution_attempt_id 的精细适用矩阵及严格 JSON Schema。
- ABANDONED 的 Evidence 已确定 source_type=user_interaction，但 evidence_type 与其 task/attempt 列组合仍未明确。
- 复合 FK 父键在 SQLite 3.37.0 的实际运行验收。

未完成：
- 未生成 Migration SQL。
- 未修改 Field-Level DDL 或 Migration Catalog。
- 未执行 SQLite 3.37.0。
- 未解除任何安全门禁。

**下一步建议：** 将本轮已关闭的 evidence_id NOT NULL 规则同步到 Field-Level DDL；再建立 SQLite 3.37.0 最小复合 FK 实验夹具，并单独跟进 EvidenceType/ObservationType 的逐类 Schema 矩阵。