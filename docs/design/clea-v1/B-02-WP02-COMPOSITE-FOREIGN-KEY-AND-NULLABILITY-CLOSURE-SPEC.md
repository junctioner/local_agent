# WP02 Composite Foreign Key and NULLability Closure Specification

- 工作包：WP02 E1 / B-02
- 状态：`PROPOSED / FIELD_CROSSWALKED / DECISION_REQUIRED / SQL_NOT_GENERATED`
- 日期：2026-12-15
- 适用分支：`design/clea-v1-b01-ddl`
- 目标：将现有字段级 DDL 中的跨表身份归属关系，收敛为可实现的 SQLite 父键、子键、NULL 规则、约束责任和负向测试。
- 本文是技术提案，不是 DDL-DEC-04/05/07 的批准记录。不得据此声称 Migration SQL 已生成或运行。

## 1. 设计规则

1. 每条复合 FK 的父列必须由同一顺序的 PRIMARY KEY 或 UNIQUE 覆盖。父表现有单列 UNIQUE 不自动满足不同列序的复合 FK。
2. 子列全部 NOT NULL 时，不需要额外的 NULL 配对 CHECK。
3. 子列允许 NULL 且语义为“全部空或全部非空”时，必须显式 CHECK；SQLite 复合 FK 在任一子列为 NULL 时不会要求父行匹配。
4. 不得把业务语义不允许的 NULL 组合擅自收紧为 NOT NULL；必须以字段级 DDL 和上位 Event/Recovery 契约为准。
5. 对同一实体的跨表关系优先用 FK；无法由现有物理列表达的 payload 归属、事件顺序和事务完整性由 Coordinator/Reducer/IntegrityChecker 验证。
6. 所有新 UNIQUE/FK/CHECK 都影响 schema fingerprint；纳入 DDL 前必须同步 Field-Level DDL、Schema Catalog、Migration Matrix、Trigger Catalog、测试和 migration checksum。
7. 对所有身份 FK，建议显式写出 `ON UPDATE RESTRICT ON DELETE RESTRICT`；不引入级联删除/更新。实际 SQLite 默认行为虽为 NO ACTION，但显式 RESTRICT 可让契约更清晰。
8. 本文不覆盖 Recovery 有争议的状态字段组合/迁移边；Recovery 关系只处理稳定的对象引用。

## 2. 约束方案总表

| ID | 子表 → 父表 | 子列 | 父列 | NULL 规则 | 机制 | 决议 |
|---|---|---|---|---|---|---|
| CFK-01 | authorization_requests → task_revisions | (task_id, request_revision, task_digest) | (task_id, request_revision, task_digest) | 全部 NOT NULL | 父 UNIQUE + FK | 推荐纳入 |
| CFK-02 | risk_notice_snapshots → authorization_requests | (authorization_request_id) | (authorization_request_id) | NOT NULL | 既有 FK | 保留 |
| CFK-03 | confirmation_views → risk_notice_snapshots | (source_risk_snapshot_id, authorization_request_id) | (risk_notice_snapshot_id, authorization_request_id) | snapshot 可 NULL；授权 ID NOT NULL | 复合 FK + R3/R4 CHECK/guard | 推荐纳入 |
| CFK-04 | capability_tokens → authorization_requests | (authorization_request_id) | (authorization_request_id) | NOT NULL | 既有 UNIQUE FK | 保留 |
| CFK-05 | execution_attempts → authorization_requests | (authorization_request_id, task_id, request_revision) | 同列 | 全部 NOT NULL | 父 UNIQUE + FK | 推荐纳入 |
| CFK-06 | execution_attempts → capability_tokens | (token_id, authorization_request_id) | 同列 | 全部 NOT NULL | 父 UNIQUE + FK | 推荐纳入 |
| CFK-07 | execution_attempts → execution_attempts | (previous_attempt_id, task_id) | (execution_attempt_id, task_id) | previous_attempt_id 可 NULL；task_id NOT NULL | 复合 FK + 自引用 CHECK | 推荐纳入 |
| CFK-08 | idempotency_keys → execution_attempts | (execution_attempt_id, task_id) | 同列 | 全部 NOT NULL | 父 UNIQUE + FK | 推荐纳入 |
| CFK-09 | results → execution_attempts | (execution_attempt_id, task_id) | 同列 | 两列允许组合取决于 source_type | 复合 FK + source CHECK | v6 推荐纳入 |
| CFK-10 | evidence → execution_attempts | (execution_attempt_id, task_id) | 同列 | 两列可空；需全空/全非空 | 复合 FK + CHECK | 推荐纳入 |
| CFK-11 | evidence → results | (result_id, task_id) | 同列 | result_id 可空；task_id 可空 | 父 UNIQUE + 条件关系 | 需单独确定合法组合 |
| CFK-12 | audit_events → task_revisions | (task_id, request_revision) | 同列 | 两列全空或全非空 | CHECK + 既有复合 FK | 必须纳入 |
| CFK-13 | task_state_projection → audit_events | (last_event_id,last_sequence_no,task_id,request_revision) | (event_id,sequence_no,task_id,request_revision) | 全部 NOT NULL | 父 UNIQUE + 复合 FK | 推荐纳入 |
| CFK-14 | authorization_state_projection → audit_events | (last_event_id,last_sequence_no,authorization_request_id) | 同列 | 全部 NOT NULL | 父 UNIQUE + 复合 FK | 推荐纳入 |
| CFK-15 | attempt_state_projection → audit_events | (last_event_id,last_sequence_no,execution_attempt_id) | 同列 | 全部 NOT NULL | 父 UNIQUE + 复合 FK | 推荐纳入 |
| CFK-16 | result/evidence projections → audit_events | event id + sequence | event id + sequence | 全部 NOT NULL | 复合 FK + Reducer payload validator | 不能仅靠 FK 验对象归属 |
| CFK-17 | recovery_observations → attempts/evidence | (execution_attempt_id,task_id)；(evidence_id,task_id) | 对应父键 | task_id/attempt 可空；evidence_id NOT NULL | 单列 FK + 条件复合 FK；Coordinator 验证 observation_type | 业务证据要求已由 M2.9.7/WP08 明确 |

## 3. 父表候选 UNIQUE 键

以下是为复合 FK 提供精确父键的候选约束。若某个键已经由 PRIMARY KEY/UNIQUE 精确覆盖，不得重复增加。

### 3.1 task_revisions

现有主键：
`PRIMARY KEY(task_id, request_revision)`

现有唯一键：
`UNIQUE(task_id, task_digest)`

建议新增：
`UNIQUE(task_id, request_revision, task_digest)`

理由：authorization_requests 同时持有 task、revision、digest；仅有 revision FK + digest 长度 CHECK 不能证明 digest 就是该 revision 的 digest。

### 3.2 authorization_requests

建议新增：
`UNIQUE(authorization_request_id, task_id, request_revision)`

用于 execution_attempts 的复合 FK，确保 attempt 的授权请求指向同一 task/revision。若需要同时在 FK 层绑定 task_digest，可新增四列唯一键，但当前 execution_attempts 无 task_digest 列，不应为了复合 FK 无理由增加冗余字段。

### 3.3 capability_tokens

建议新增：
`UNIQUE(token_id, authorization_request_id)`

现有 token_id 是 PK，authorization_request_id 是 UNIQUE；新增复合键用于 execution_attempts 双列引用，明确 token 与 authorization request 同属一行。

不建议把 token.task_digest 直接纳入 attempt FK：execution_attempts 当前没有 task_digest 列。Token digest 与 task revision digest 的一致性若上位授权契约要求，需由 token issuance Coordinator 验证并写入审计，不应伪造不存在的子列。

### 3.4 execution_attempts

建议新增：
- `UNIQUE(execution_attempt_id, task_id)`
- `UNIQUE(execution_attempt_id, task_id, request_revision)`
- `UNIQUE(execution_attempt_id, task_id, request_revision, authorization_request_id, token_id)` 仅当某个子表确实需要引用完整五列时才增加；当前不需要，不推荐。

其中前两项的前缀/重复性需 SQLite DDL 和查询计划评估；如果 UNIQUE(execution_attempt_id, task_id, request_revision) 可同时覆盖需要的父键，则不再增加较短的重复键，按具体 FK 列集合决定最小键集。

### 3.5 risk_notice_snapshots

建议新增：
`UNIQUE(risk_notice_snapshot_id, authorization_request_id)`

### 3.6 results

建议新增：
`UNIQUE(result_id, task_id)`

仅用于 evidence 对 result/task 同属关系的复合引用；是否有必要取决于 Evidence NULL 组合最终决议。

### 3.7 audit_events

建议新增候选父键：
- `UNIQUE(event_id, sequence_no, task_id, request_revision)`
- `UNIQUE(event_id, sequence_no, authorization_request_id)`
- `UNIQUE(event_id, sequence_no, execution_attempt_id)`
- `UNIQUE(event_id, sequence_no)`（仅 result/evidence projection checkpoint 或通用 FK 使用）

由于 event_id 已是 PK、sequence_no 已 UNIQUE，SQLite 复合 FK 是否接受由更宽 UNIQUE 约束作为父键，必须在 SQLite 3.37.0 上实测；不要凭理论省略该测试。若 SQLite 要求父键列组精确唯一，按上述完整列组声明 UNIQUE。对 NULL task/revision 的审计事件，复合父键仍允许 NULL 值存在，但子表 task projection 不会引用 NULL 组合。

## 4. 子表逐关系 DDL 候选

以下 SQL 片段只表达候选约束，不是完整 Migration 文件。字段名与现有 Field-Level DDL 对齐。

### 4.1 Authorization 与 revision digest（CFK-01）

父表：
`UNIQUE(task_id, request_revision, task_digest)`

子表：
`FOREIGN KEY(task_id, request_revision, task_digest) REFERENCES task_revisions(task_id, request_revision, task_digest) ON UPDATE RESTRICT ON DELETE RESTRICT`

authorization_requests 三列均 NOT NULL，无需 NULL CHECK。

验收：同 task/revision/digest 通过；同 task/revision 但 digest 不同拒绝；跨 task/revision 拒绝。

### 4.2 Confirmation view 与同授权 risk snapshot（CFK-03）

父表：
`UNIQUE(risk_notice_snapshot_id, authorization_request_id)`

子表：
`FOREIGN KEY(source_risk_snapshot_id, authorization_request_id) REFERENCES risk_notice_snapshots(risk_notice_snapshot_id, authorization_request_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

NULL 语义：
- source_risk_snapshot_id 非 NULL：必须匹配同一 authorization_request_id 的 snapshot。
- source_risk_snapshot_id NULL：复合 FK 不执行匹配；仅允许是否为 NULL 由 risk_level / confirmation_level 契约决定。
- R3/R4 必须非 NULL：使用字段级 CHECK（若风险等级字面值在本表可见且权威枚举已冻结）或 BEFORE INSERT guard；不能使用未核验的风险等级别名。
- 对 R0/R1/R2 等级是否允许 NULL，不由本文件推断；必须按授权契约的完整等级表确认。

推荐 CHECK 形态（只有当等级枚举已由权威契约冻结后才能写入）：
`CHECK(risk_level NOT IN (<权威 R3/R4 字面值>) OR source_risk_snapshot_id IS NOT NULL)`
当前不得直接把占位符替换为猜测值。

### 4.3 Attempt 与 Authorization（CFK-05）

父表：
`UNIQUE(authorization_request_id, task_id, request_revision)`

子表：
`FOREIGN KEY(authorization_request_id, task_id, request_revision) REFERENCES authorization_requests(authorization_request_id, task_id, request_revision) ON UPDATE RESTRICT ON DELETE RESTRICT`

三列均 NOT NULL，无 NULL CHECK。

### 4.4 Attempt 与 Capability Token（CFK-06）

父表：
`UNIQUE(token_id, authorization_request_id)`

子表：
`FOREIGN KEY(token_id, authorization_request_id) REFERENCES capability_tokens(token_id, authorization_request_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

两列均 NOT NULL，无 NULL CHECK。保留原 token_id UNIQUE/单列 FK 是否必要需复核；复合 FK 已证明 token 行存在并属于该 auth，不应无理由重复约束。

### 4.5 Previous attempt 同 task（CFK-07）

父表：
`UNIQUE(execution_attempt_id, task_id)`

子表：
`FOREIGN KEY(previous_attempt_id, task_id) REFERENCES execution_attempts(execution_attempt_id, task_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

子列 NULL 规则：
- task_id NOT NULL。
- previous_attempt_id 可 NULL，表示无 previous attempt。
- previous_attempt_id NULL 时复合 FK 不要求父行匹配，合法。
- previous_attempt_id 非 NULL 时必须同 task。
- 增加 `CHECK(previous_attempt_id IS NULL OR previous_attempt_id <> execution_attempt_id)` 禁止自引用。

此处不规定 attempt_no 连续、不规定 previous_attempt 必须为 attempt_no-1；这类业务规则必须服从 Attempt Lifecycle 契约。

### 4.6 Idempotency key 与 Attempt 同 task（CFK-08）

父表：
`UNIQUE(execution_attempt_id, task_id)`

子表：
`FOREIGN KEY(execution_attempt_id, task_id) REFERENCES execution_attempts(execution_attempt_id, task_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

两列均 NOT NULL，无 NULL CHECK。现有 execution_attempt_id UNIQUE 仍可保留作为“一次 attempt 至多绑定一条 idempotency key”的独立基数约束。

### 4.7 Results 与 Attempt 同 task（CFK-09）

现有字段级约束语义：
- `source_type='mock'` 要求 execution_attempt_id NULL。
- `source_type='executor_observation'` 要求 execution_attempt_id NOT NULL。
- task_id NOT NULL。

推荐父键：
`UNIQUE(execution_attempt_id, task_id)`

子 FK：
`FOREIGN KEY(execution_attempt_id, task_id) REFERENCES execution_attempts(execution_attempt_id, task_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

NULL 矩阵：
| source_type | execution_attempt_id | task_id | 结果 |
|---|---|---|---|
| mock | NULL | NOT NULL | 合法；复合 FK 跳过匹配 |
| mock | 非 NULL | NOT NULL | CHECK 拒绝 |
| executor_observation | NULL | NOT NULL | CHECK 拒绝 |
| executor_observation | 非 NULL | NOT NULL | 必须同 task，否则 FK 拒绝 |

保留 source_type CHECK。v6 INSERT/UPDATE guards 继续负责来源与绑定策略，不能因增加 FK 而删除其非 FK 语义；最终 UPDATE guard 仍必须只有一个。

### 4.8 Evidence 与 Attempt（CFK-10）

现有 evidence 的 task_id、execution_attempt_id、result_id 各自可 NULL；现有规范未定义所有组合的完整合法矩阵。故不能简单添加“task_id 与 attempt_id 全空或全非空”作为无条件规则，因为可能存在合法的 task-only 或 result-only evidence。

可先安全添加：
- 父表 `UNIQUE(execution_attempt_id, task_id)`。
- 若 evidence 同时有 task_id 与 execution_attempt_id，则复合 FK 保证同 task。
- 当 task_id 或 execution_attempt_id 任一为 NULL 时，SQLite 会跳过复合 FK；因此此方案不会误拒绝 task-only / attempt-only / evidence-only 现有组合。
- 单独验证 attempt-only 是否被上位契约允许；若 execution_attempt_id 非 NULL 而 task_id NULL，则复合 FK 跳过，不能证明 attempt 存在。推荐追加条件 CHECK：`execution_attempt_id IS NULL OR task_id IS NOT NULL`，但必须先确认字段语义，暂列待决。
- 禁止通过此复合 FK 推断 result_id 与 attempt/task 归属；需要 results 的复合父键和明确 NULL 组合。

Evidence 最终 NULL 矩阵应在生成 SQL 前由 Evidence Registry / M2.9.2 evidence 定义补齐。

### 4.9 Evidence 与 Result（CFK-11）

候选父键：
`UNIQUE(result_id, task_id)`

若确认 evidence 的 result_id 非 NULL 必须同时有 task_id，则增加：
`CHECK(result_id IS NULL OR task_id IS NOT NULL)`
并增加：
`FOREIGN KEY(result_id, task_id) REFERENCES results(result_id, task_id) ON UPDATE RESTRICT ON DELETE RESTRICT`

如果 result_id 可以单独出现而 task_id 为空，则此 FK 无法保证 result 存在；需改为单列 result_id FK + INSERT guard 验证 task 归属。当前 Field-Level DDL 允许独立 NULL，所以上述“result_id ⇒ task_id”不能直接视为已批准规则。状态：DECISION_REQUIRED。

### 4.10 Audit event task/revision 成对 NULL（CFK-12）

现有复合 FK：
`FOREIGN KEY(task_id, request_revision) REFERENCES task_revisions(task_id, request_revision)`

必须增加：
`CHECK((task_id IS NULL AND request_revision IS NULL) OR (task_id IS NOT NULL AND request_revision IS NOT NULL))`

不增加该 CHECK 时，(task_id='T', request_revision=NULL) 会使 SQLite 跳过复合 FK，产生半空关联。

authorization_request_id、execution_attempt_id 当前可各自 NULL；事件是否允许 attempt 非空而 auth 为空、或 auth 非空而 task/revision 为空，必须依据 Event Registry 的逐事件 payload/column mapping，不得做全局机械配对。可在逐事件 Event Registry 校验中拒绝非法组合。

## 5. Projection checkpoint 关系

### 5.1 通用 checkpoint

五类 Projection 均持有 NOT NULL 的 `last_event_id` 和 `last_sequence_no`。

建议在 audit_events 提供：
`UNIQUE(event_id, sequence_no)`

各 Projection 增加：
`FOREIGN KEY(last_event_id, last_sequence_no) REFERENCES audit_events(event_id, sequence_no) ON UPDATE RESTRICT ON DELETE RESTRICT`

这只证明 event 与 sequence 配对，不证明事件属于当前 Projection 对象。

### 5.2 对象归属复合 FK

建议 audit_events 增加父键并按 Projection 增加：
- task_state_projection：父键 `(event_id,sequence_no,task_id,request_revision)`；子键 `(last_event_id,last_sequence_no,task_id,request_revision)`。
- authorization_state_projection：父键 `(event_id,sequence_no,authorization_request_id)`；子键 `(last_event_id,last_sequence_no,authorization_request_id)`。
- attempt_state_projection：父键 `(event_id,sequence_no,execution_attempt_id)`；子键 `(last_event_id,last_sequence_no,execution_attempt_id)`。

由于 audit_events 的 task_id/request_revision/auth/attempt 可空，Projection 子键均 NOT NULL，FK 将拒绝投影到没有对应对象引用的事件。

result_state_projection 和 evidence_state_projection 的对象 ID 当前仅存在于 event payload JSON，而不是 audit_events 独立列。不得虚构 payload 内字段的关系 FK。必须由 Reducer、Registry Validator、IntegrityChecker 在同一受控写入路径校验 payload 对象 ID，并在重建时再次校验。

### 5.3 Projection 更新规则

- Projection 是可重建读模型，不安装全表 immutable Trigger。
- Coordinator/Reducer 只接受完整已提交事件组；不允许在事务组中间推进 checkpoint。
- last_sequence_no 必须严格大于旧值（除受控 rebuild 初始化）。
- Rebuild 使用临时/影子结果，验证完成后原子替换；失败保留旧 Projection。
- 如果只使用 FK 而不使用 Trigger，sequence 单调性与同对象事件语义由 Reducer/IntegrityChecker 验证。

## 6. Recovery observations：本轮不做臆断

Recovery observations 的引用语义已由 M2.9.7 §3.3 与 M2.10.13 WP08 §3.3 进一步明确：
- recovery_session_id NOT NULL，必须指向存在的 session。
- evidence_id 对每条正式持久化 Observation 必须 NOT NULL，且指向已登记 Evidence；Evidence 可以是 unverified，不因被引用而提升可信度。
- task_id 与 execution_attempt_id 仅在适用时填写；若同时非 NULL，Attempt 必须属于同一 Task。
- task_id 与 evidence_id 同时非 NULL 时，若 Evidence.task_id 非 NULL，则必须同 Task；若 Evidence.task_id 为 NULL，不能将其当作匹配成功。
- execution_attempt_id 与 evidence_id 同时非 NULL、但 task_id 为 NULL 时，不推断二者必须互相绑定；保留单列 FK 证明两个对象各自存在。
- M2.9.7 固定了 observation_type 枚举；各类型的严格 observation_json Schema 与 task/attempt 适用条件由 Coordinator/Registry 验证。
- recovery_observations append-only Trigger 继续保留。

因此，CFK-17 的 evidence_id NULL 组合现已关闭；ObservationType 的细粒度引用映射仍需逐项核验。

## 7. 不应新增的冗余约束

1. 不为已由 PK 精确覆盖的相同列序再建 UNIQUE。
2. 不为已由 UNIQUE(sequence_no) 单列覆盖的普通查询再加无用索引；复合 FK 父键要求需单独核实 SQLite 父键匹配规则。
3. 不给 Projection 增加全表 immutable Trigger。
4. 不把 event payload 中的 result_id/evidence_id 假装成 audit_events 的物理列。
5. 不把 capability_tokens.task_digest 与 task_revisions.task_digest 直接绑 FK，除非明确建立对应复合列关系并确认 issuance 语义。
6. 不给 evidence 增加全局“所有引用列必须全空或全非空”CHECK；只对有明确语义的字段组合建立局部约束。
7. 不新增 CASCADE DELETE/UPDATE。审计、授权、attempt、evidence、recovery 相关历史记录不能因父对象更新/删除而级联消失。

## 8. 最小 SQLite 3.37.0 运行测试矩阵

| ID | 关系 | 正向 | 负向 / NULL |
|---|---|---|---|
| CFK-T01 | authorization ↔ revision digest | 完全匹配成功 | digest 错配拒绝 |
| CFK-T02 | confirmation ↔ risk snapshot | 同 auth snapshot 成功 | 跨 auth 拒绝；R3/R4 NULL 拒绝；其他等级依契约 |
| CFK-T03 | attempt ↔ authorization | 同 task/revision 成功 | 跨 task、跨 revision 拒绝 |
| CFK-T04 | attempt ↔ token | token 与 auth 相同成功 | token 属于其他 auth 拒绝 |
| CFK-T05 | previous attempt | NULL 成功；同 task previous 成功 | 跨 task、自引用拒绝 |
| CFK-T06 | idempotency ↔ attempt | task/attempt 匹配成功 | task 错配拒绝 |
| CFK-T07 | results ↔ attempt | mock + NULL 成功；executor + 同 task 成功 | mock + attempt、executor + NULL、跨 task 拒绝 |
| CFK-T08 | evidence NULL matrix | 对每个已批准组合逐项成功 | 每个未批准组合拒绝；不得预设矩阵 |
| CFK-T09 | audit task/revision | 两者 NULL、两者匹配成功 | 仅 task 或仅 revision 非 NULL 拒绝 |
| CFK-T10 | Projection event/sequence | 正确 pair 成功 | event/sequence 不匹配拒绝 |
| CFK-T11 | Projection object identity | task/auth/attempt 同对象成功 | 其他对象事件拒绝 |
| CFK-T12 | result/evidence projection | Registry payload 对象一致成功 | payload 对象错配由 Reducer/IntegrityChecker 拒绝 |
| CFK-T13 | recovery observation | Registry 允许的引用组合成功 | 跨 task 引用拒绝；NULL 组合按规范 |
| CFK-T14 | ON DELETE/UPDATE | 无身份更新/删除 | 删除父行、更新父键均拒绝 |
| CFK-T15 | schema integrity | foreign_key_check 返回空 | 人为破坏 FK 后检测失败 |

所有测试必须用精确 SQLite 3.37.0 执行，记录 sqlite_version()、DDL、输入行、预期/实际结果和 PRAGMA 检查。当前无运行结果。

## 9. DDL-DEC 映射与关闭条件

| 决议 | 本文覆盖 | 尚需关闭 |
|---|---|---|
| DDL-DEC-04 | CFK-01 至 CFK-12、Evidence 条件同 Task、Recovery Observation evidence_id NOT NULL | EvidenceType 逐类引用矩阵、ObservationType 精细 Schema、SQLite 3.37.0 父键实测 |
| DDL-DEC-05 | CFK-13 至 CFK-16 | audit_events 复合父键可实现性、Projection 对象事件映射、Reducer 测试 |
| DDL-DEC-07 | CFK-03 | 风险等级字面值、R3/R4 CHECK/guard 的权威映射与测试 |
| DDL-DEC-01 | 间接相关 | v1 子表引用 v4 父表的真实 3.37.0 测试仍独立阻断 |
| DDL-DEC-06 | 不覆盖状态字段/边 | Recovery 规范冲突必须另行修订 |
| DDL-DEC-08 | 不改变 token 状态图 | WP03 状态迁移白名单仍需闭合 |

### SQL 生成前必须完成

- [ ] 逐项接受/拒绝 CFK-01 至 CFK-17。
- [ ] Evidence 的 task/attempt/result NULL 组合由 EvidenceType Catalog 逐类明确（全局禁止臆造配对 CHECK）。
- [x] Recovery Observation evidence_id NOT NULL 已由 M2.9.7 / M2.10.13 明确；task_id/attempt_id 适用条件仍需按 observation_type Schema 映射。
- [ ] R3/R4 等级字面值从授权权威文档核实。
- [ ] audit_events 复合父键在 SQLite 3.37.0 上验证可用于 FK。
- [ ] 复核新增 UNIQUE 的最小集合，避免重复唯一索引。
- [ ] 将接受的约束同步到 Field-Level DDL、Schema Catalog、Trigger Catalog、Migration Matrix 和 fingerprint fixture。
- [ ] 对 v1→v6 全路径运行正负向 FK/NULL 测试。

## 10. 本轮状态

已完成：
- 对 authorization/revision digest、confirmation/risk snapshot、attempt/auth/token、previous attempt、idempotency/attempt、results/attempt、audit task/revision 的字段级关系设计。
- 列出父 UNIQUE、子 FK、NULL 规则、ON UPDATE/DELETE 和正负向测试。
- Evidence 的全局 NULL 配对不作臆造；Recovery Observation 的 evidence_id 必填规则已按 M2.9.7 / M2.10.13 收敛。
- 将 Projection 的可物理 FK 与必须由 Reducer 校验的 payload 归属分开。
- 对 SQLite 3.37.0 复合父键行为保留真实测试要求。

未完成：
- 未生成/修改 Migration SQL。
- 未执行 SQLite 3.37.0 测试。
- 未关闭 DDL-DEC-04/05/07。
- 未解决 Recovery 字段组合/迁移边冲突。
- 未改变安全门禁。

**建议下一步：** 将已关闭的约束同步到 Field-Level DDL / Schema Catalog，并建立 SQLite 3.37.0 复合 FK 实验夹具；继续核对 EvidenceType 与 ObservationType 的逐类 JSON Schema。
