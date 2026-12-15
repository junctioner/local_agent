# B-02 WP02 EvidenceType 与 Recovery Observation 关联缺口登记

- 状态：契约审查完成；存在权威定义缺口，禁止据此生成最终 DDL
- 范围：WP02 SQLite Schema / Migration；仅审查 Evidence 与 Recovery Observation 的类型、关联与约束
- 分支：design/clea-v1-b01-ddl
- 安全基线：execution_enabled=false；不启用 Executor；不修改 B-01 SQL/Manifest/runtime
- 文档性质：事实核对与阻塞项登记，不新增业务规则、不代替上游契约批准

## 1. 结论

当前权威文档已经足以确定 Evidence 的基础类型枚举、来源枚举，以及 Recovery Observation 的类型枚举和 Evidence 强制关联；但不足以唯一确定以下 DDL 约束：

1. 每个 evidence_type 允许哪些 source_type；
2. 每个 evidence_type 是否允许 task_id、execution_attempt_id、result_id，以及这些关联的组合规则；
3. 每个 observation_type 是否要求 task_id、execution_attempt_id，及两者可否同时存在；
4. 每个 observation_type 的 observation_json 完整字段、类型、条件字段、长度/深度限制和跨字段校验。

因此不得把 WP07 中“初始类别可包括”的建议清单直接当作权威 EvidenceType 枚举，也不得自行猜测关联矩阵或 JSON Schema。

## 2. 已由权威文档确定的事实

### 2.1 EvidenceType

M2.9.6 v1 Enum Catalog 对 `evidence_type` 的规范值为：

- `request`
- `policy`
- `authorization`
- `launch`
- `runtime`
- `result`
- `mock`
- `import`

该枚举在 Event Schema 中使用。WP07 §7.2 提出的 `result_payload`、`result_manifest`、`schema_validation`、`digest_check`、`provenance_observation`、`imported_artifact`、`mock_fixture` 等名称仅是“可包括”的目录建议，不能取代上述权威枚举；若要新增或替换，必须先修订上游 Catalog 和相关 Schema。

### 2.2 Evidence source_type

M2.9.6 v1 Enum Catalog 对 `evidence.registered` / `evidence.source_untrusted` 使用的来源值为：

- `native_host`
- `firefox_extension`
- `user_interaction`
- `executor_observation`
- `imported`
- `mock`
- `chatgpt_dom`

该来源枚举仅用于 Evidence 事件，不得与 Result.source_type、Event envelope.source 或 actor_type 混用。来源枚举本身不构成可信度证明。

### 2.3 Evidence 关联字段

M2.7.3 §5.2.1 的事件目录规定：

- `evidence.registered` 的必需关联 ID 为 `evidence_id`；
- `task_id`、`execution_attempt_id`、`result_id` 是“适用时”关联；
- `evidence.digest_verified` 与 `evidence.source_untrusted` 必须关联 `evidence_id`；
- `evidence.conflict_detected` 必须关联 `evidence_id)，task/attempt/result 适用时关联。

M2.9.7 §3.3 与 M2.10.13 WP08 §8.2 进一步明确：每条持久化 Recovery Observation 必须引用一个已经登记的 Evidence；Evidence 可以是 unverified，不因被引用而提升可信度。由此，WP02 中 `recovery_observations.evidence_id` 对持久化行必须 NOT NULL。

### 2.4 Recovery Observation 类型

M2.9.7 §3.3 的固定枚举为：

- `DATABASE_OPENED`
- `SCHEMA_CHECKED`
- `AUDIT_CHECKED`
- `TRANSACTION_GROUP_CHECKED`
- `BASE_RECORDS_CHECKED`
- `PROJECTION_CHECKED`
- `PROCESS_IDENTITY_OBSERVED`
- `PROCESS_EXIT_OBSERVED`
- `RESULT_RECEIVED`
- `RESULT_VERIFIED`
- `EVIDENCE_VERIFIED`
- `EXTERNAL_STATEMENT_RECORDED`
- `BACKUP_VERIFIED`
- `RESTORE_DIFF_COMPUTED`
- `MANUAL_DECISION_RECORDED`

同一章节规定 task_id / execution_attempt_id 为“可空的精确关联”，但没有逐 observation_type 说明何种类型要求哪个 ID。

### 2.5 Observation JSON 的已知边界

M2.9.7 §3.3 要求 observation_json 按 observation_type 使用严格 Schema、拒绝未知字段、限制大小，且不得包含秘密和任意路径。M2.10.13 WP08 §8.3 对进程观察提出了进程身份字段边界，但这不是完整的逐 observation_type JSON Schema，也不能外推到其他类型。

## 3. 尚未闭合的权威矩阵

### 3.1 EvidenceType × source_type × object association

下列矩阵目前没有权威逐项定义。空白不是“全部允许”，也不是“全部禁止”。

| evidence_type | source_type allowlist | task_id | execution_attempt_id | result_id |
|---|---|---|---|---|
| request | 未定义 | 未定义 | 未定义 | 未定义 |
| policy | 未定义 | 未定义 | 未定义 | 未定义 |
| authorization | 未定义 | 未定义 | 未定义 | 未定义 |
| launch | 部分规则见下文 | 未定义 | 未定义 | 未定义 |
| runtime | 未定义 | 未定义 | 未定义 | 未定义 |
| result | 未定义 | 未定义 | 未定义 | 未定义 |
| mock | 未定义 | 未定义 | 未定义 | 未定义 |
| import | 未定义 | 未定义 | 未定义 | 未定义 |

已知的局部强制规则：

- M2.9.6 §4.4.4：用于 `execution.start_failed@1` 的 launch Evidence 必须为 `source_type=native_host`、`evidence_type=launch`，且事件必需引用该 evidence_id。
- 该局部规则只约束该特定事件场景；不能据此推断所有 launch Evidence 均只能 native_host，也不能推断 launch Evidence 的全部 task/attempt/result 可空性。
- M2.7.3 §8.4：Mock Result 的模拟语义必须保持 `mock_only=true`、`execution_verified=false`，不得创建真实 attempt；但这并未给出所有 `evidence_type=mock` 行的完整 source/association 矩阵。
- M2.10.12 WP07 §7.1 定义了 Evidence source_type allowlist；它没有给出每种 evidence_type 的允许来源交叉表。

### 3.2 ObservationType × task_id / execution_attempt_id

M2.9.7 仅给出这两个字段总体可空，未定义逐类型规则。当前不可安全推断：

- 数据库/Schema/Audit/Backup 类观察是否必须为 session-scoped；
- Process Identity/Exit 类观察是否必须同时绑定 task 与 attempt；
- Result/Evidence 类观察是否必须绑定 result/evidence 对象；
- External Statement / Manual Decision 是否允许仅 session-scoped，或必须绑定 task/attempt；
- task_id 与 execution_attempt_id 同时存在时，是否对所有类型都必须满足同 task 的组合约束，还是存在有意的不同作用域。

### 3.3 Observation JSON Schema

当前权威材料仅提供以下类型级语义标题/边界，没有完整 schema：

| observation_type | 已知内容 | 缺失内容 |
|---|---|---|
| DATABASE_OPENED | 数据库只读打开检查 | 完整字段/错误分类/路径隐私规则 |
| SCHEMA_CHECKED | Schema / migration / PRAGMA 检查 | 版本字段、检查结果结构 |
| AUDIT_CHECKED | Genesis / sequence / hash / registry 检查 | 检查范围、head、结果字段结构 |
| TRANSACTION_GROUP_CHECKED | 事务组完整性检查 | transaction identity、ordinal/count 结构 |
| BASE_RECORDS_CHECKED | 基础记录关联核查 | 对象计数/关联结果结构 |
| PROJECTION_CHECKED | Projection 与事件重建结果比较 | reducer/version/差异结构 |
| PROCESS_IDENTITY_OBSERVED | 进程身份观察 | 与 WP08 ProcessObservation Port 的字段映射及完整 schema |
| PROCESS_EXIT_OBSERVED | 进程退出观察 | 退出事实、来源、时间及身份绑定 schema |
| RESULT_RECEIVED | 结果到达观察 | result_id/source/digest 等字段的必需性 |
| RESULT_VERIFIED | 结果核验观察 | verification profile/outcome/digest 结构 |
| EVIDENCE_VERIFIED | Evidence 核验观察 | evidence_id、digest/source trust 等结果结构 |
| EXTERNAL_STATEMENT_RECORDED | 外部/人工声明 | 声明来源、内容最小化、digest、untrusted 标记 |
| BACKUP_VERIFIED | 备份验证 | manifest/schema/check 结果结构 |
| RESTORE_DIFF_COMPUTED | 恢复差异计算 | 差异计数、范围、兼容性结果结构 |
| MANUAL_DECISION_RECORDED | 人工决策 | decision enum、reason、evidence binding 结构 |

以上“缺失内容”是 Schema 工作所需字段，不是建议直接新增的字段；必须回到上游设计确认后才能固化。

## 4. 对 WP02 DDL 的直接影响

1. `evidence.evidence_type` 必须先采用当前权威枚举值，不能使用 WP07 建议目录名称代替。
2. `evidence.source_type` 必须采用 Evidence 专属来源 allowlist。
3. Evidence 的单列 FK 与复合 FK 可验证已知 ID 引用与 task 一致性；但不能代替缺失的 type/source/association 语义。
4. `recovery_observations.evidence_id` 必须 NOT NULL，并引用已登记 Evidence。
5. `recovery_observations.observation_type` 可使用已知固定枚举。
6. `recovery_observations.task_id` 与 `execution_attempt_id` 目前只能保持 nullable；不得在没有逐类型权威映射时增加伪精确 CHECK。
7. `observation_json` 目前只能做通用 JSON object / 大小限制等已有全局约束；不能声称完成了逐类型严格 Schema 校验。最终业务级严格验证应由已版本化 Schema Registry 承担；若要求 SQL 层逐类型校验，则必须先提供完整 Schema 及 SQLite 兼容策略。

## 5. 解除阻塞所需的最小上游补充

建议由后续契约修订一次性补齐以下三张表，不需要增加审批流程：

1. **Evidence Association Matrix**：八个 evidence_type × 七个 source_type；逐格标注允许/禁止/条件允许；对 task_id / execution_attempt_id / result_id 逐项标注 required/optional/forbidden，并给出跨字段一致性条件。
2. **Recovery Observation Association Matrix**：十五个 observation_type 对 task_id / execution_attempt_id 的 required/optional/forbidden；定义两者同时存在时的 task 一致性要求。
3. **Recovery Observation JSON Schema Registry**：十五个类型各自的严格 Schema、版本号、大小/深度限制、敏感字段拒绝规则和至少一个正/负测试向量。

若上游确认不需要 SQL 级 JSON 约束，应明确采用“SQLite 保存 JSON object + Host Schema Registry 逐类型验证”的分层；不能把单纯 `json_valid()` 宣称为严格 schema 校验。

## 6. 本次审查的禁止推断项

- 不把 Evidence 的 source_type 与 Result 的 source_type 视为同一枚举。
- 不把 evidence_type=mock 推断为 source_type=mock 的唯一组合，除非上游矩阵明确规定。
- 不把所有 chatgpt_dom、imported、user_interaction 的关联字段规则统一推断为相同。
- 不从 execution.start_failed 的 launch/native_host 局部要求扩展到全部 launch Evidence。
- 不从 WP08 ProcessObservation Port 字段推断所有 Observation JSON。
- 不因 recovery_observations.evidence_id NOT NULL 就推断 Evidence 必须 verified/trusted。
- 不在 DDL 中加入尚无权威依据的 per-observation task/attempt CHECK。

## 7. 验收与后续

- [x] 权威 EvidenceType 八项枚举提取。
- [x] Evidence source_type 七项枚举提取。
- [x] Recovery Observation 十五项枚举提取。
- [x] Recovery Observation 持久化必须引用已登记 Evidence，落实 evidence_id NOT NULL。
- [x] 已知 launch/native_host 局部约束隔离记录。
- [ ] EvidenceType × source_type × object association 矩阵由上游权威契约补齐。
- [ ] ObservationType × task/attempt nullable applicability 矩阵由上游权威契约补齐。
- [ ] 十五种 observation_json 严格 Schema 与版本/测试向量补齐。
- [ ] 矩阵补齐后同步 WP02 Field-Level DDL、Schema Catalog、Composite FK Closure 与 SQLite 3.37.0 测试。
- [ ] 所有 WP02 精确 SQLite 3.37.0 runtime checks 通过后，才进入最终 Migration SQL 生成。

本文件不批准 Migration SQL，不修改运行时代码，不改变 execution_enabled=false，不启用 Executor。
