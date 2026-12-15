# B-02 — EventStore、UoW、Hash Chain 与 Projection 工作包章程

- 工作包：B-02
- 状态：DESIGN_STARTED / IMPLEMENTATION_BLOCKED_BY_DEPENDENCIES
- 目标：建立 CLEA 的追加式审计事件事实层、原子事务边界、可验证哈希链和可重建派生投影
- 对应既有设计：M2.10.8 WP03
- 目标平台：Windows 原生 Python + SQLite；不引入 Docker/WSL2
- 安全基线：execution_enabled=false；所有 Executor disabled；不连接用户活动数据库；不签发/消费生产 token；不创建真实 execution attempt；不启动外部进程

## 1. 启动决议与边界

B-02 采用既有 M2.10.8 WP03 作为技术权威设计，不另起一套事件语义、哈希算法或 Projection 状态机。本章程将其转为可执行的工作包边界、依赖门禁、交付顺序和退出条件。

本次启动包括：
1. 正式建立 B-02 工作包及状态记录；
2. 复用并核对 WP03 的接口、数据模型、事件版本、哈希向量、事务顺序和安全约束；
3. 拆分可交付的实现批次 PR03-A 至 PR03-G；
4. 建立前置依赖与未决问题清单；
5. 在依赖门禁满足后进入运行时代码实现。

本次启动不代表：
- WP03 运行时代码已经开始或已经实现；
- WP00 E1、WP01 E1、WP02 E1 已通过；
- SQLite Migration v1–v6 已执行；
- B-01 的 OS crash、断电、存储缓存或介质故障验证已完成；
- 真实授权、token 消费、attempt 或 Executor 已启用。

## 2. 权威设计与依赖关系

### 2.1 权威输入

- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/M2.10.8-DESIGN-EXIT-REVIEW.md`
- `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md`
- `docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`
- `docs/M2.10.2-IMPLEMENTATION-WORK-PACKAGES-AND-DEPENDENCIES.md`
- `docs/design/clea-v1/database/SQLITE-AUTHORITATIVE-BASELINE.md`
- `docs/design/clea-v1/database/B-01.10.36-CONNECTION-LIFECYCLE-AND-PUBLICATION-OUTCOME-AUDIT.md`

### 2.2 必须满足的前置门禁

| 依赖 | B-02 所需能力 | 当前记录状态 | 进入代码实现的条件 |
|---|---|---|---|
| WP00 E1 | 工程基线、可重复 CI、目标 Python/Windows 环境 | **BLOCKED / NOT CLOSED**；E1-01–E1-13 CI 部分通过，E1-14 目标 Windows 10 本机验收未闭合 | E1-14 的 Python 3.12 本机验证、Windows 10 servicing/security 状态、工具精确版本和 smoke 证据齐全并复核通过 |
| WP01 E1 | ID/Value Objects、ReasonCode、状态、JCS、Schema Registry、事件契约 | **NOT_REACHED**；被 WP00 E1 阻断 | WP00 E1 CLOSED 后，77 个 event_type@version 注册项及固定契约验证通过 |
| WP02 E1 | SQLite Connection、Migration、UoW、v1–v6 schema、备份与约束 | **NOT_REACHED**；被 WP00/WP01 E1 顺序门禁阻断 | WP01 E1 CLOSED 后，v1–v6 在隔离数据库通过验收，UoW 接口稳定 |
| B-01 SQLite 基础设施证据 | 连接/初始化/迁移/备份基础实现及其边界 | B-01 仍 PARTIAL / BLOCKED；具体测试证据须按最新 CI 核验 | 只允许依赖已验证能力；不把未验证的持久性边界写成保证 |

WP00/WP01/WP02 的状态不得仅凭设计文档推定为通过。代码实现启动前必须引用实际实现提交、测试运行和退出记录。

### 2.3 B-01 与 B-02 的关系

B-01 解决 SQLite 基础生命周期与基础 DDL 的验证；B-02 解决建立在其上的审计事件语义和事务协调。B-01 尚未验证的 OS crash、突然断电、存储缓存丢失、文件系统/介质故障和 Windows 目录项持久性，继续保持 UNVERIFIED。

B-02 可以继续进行设计收敛、契约核对和隔离测试准备；不得通过 B-02 的测试结果宣称 B-01 的上述持久性边界已解决。


## 2.4 B02-00 前置门禁复核结果（2026-12-15）

已复核 M2.10.18、M2.10.19、M2.10.22 及 WP01/WP02 设计退出审查记录：

- **WP00 E1：BLOCKED / NOT CLOSED。** E1-01–E1-13 的 CI/工程基线证据有记录；E1-14 目标 Windows 10 本机验收仍未闭合。M2.10.22 明确要求补齐目标机 Python 3.12 本机验证、Windows OS Build、Firefox 精确版本和 smoke 记录。近期单项 Python 3.12 测试输出不能单独替代 E1-14 全部证据。
- **WP01 E1：NOT_REACHED。** WP01 设计退出审查通过，但这只是设计通过，不是 Schema Registry/JCS/共享类型代码验收。
- **WP02 E1：NOT_REACHED。** WP02 设计退出审查通过，但 Migration v1–v6 尚未执行，SQLite/UoW/Backup 的工作包 E1 未完成。
- **WP03：IMPLEMENTATION BLOCKED。** M2.10.8 设计退出审查通过，但不得据此启动 PR03-A/B 运行时代码。

因此，B02-00 已完成“依赖状态审计”，结论是**当前没有满足 WP03 代码实现准入条件**。不通过跳过 E1、拆分依赖或将测试替身冒充生产实现来绕行。

### B02-00 下一动作

先关闭 WP00 E1-14；然后依序完成 WP01 E1、WP02 E1。每一项都必须有可追溯的实现提交、测试运行和验收记录。全部通过后再启动 PR03-A/PR03-B。


### B02-00 实际代码接口核对补充

对当前分支的实际代码进一步核对后，发现 B-01 SQLite 基础实现与 M2.10 WP03 事件账本设计不能直接视为同一套 Schema/Hash Profile：

1. 当前 `host/clea_host/infrastructure/event_hash.py` 实现的是 CLEA SQLite v1 的 `events` 事件格式：字段为 `event_sequence/event_version/aggregate_type/previous_hash`，domain separator 为 `CLEA-SQLITE-EVENT-HASH-V1\0`，初始 previous hash 使用全零摘要。
2. M2.10.8 WP03 设计的是 `audit_transactions + audit_events` 事务组模型：字段包含 `sequence_no/event_schema_version/transaction_id/transaction_ordinal/previous_event_hash`，domain separator 为 `CLEA-AUDIT-EVENT-HASH-V1\0`，Genesis hash 使用固定值 `6d9cb4...`。
3. 两者的字段模型、Genesis 语义、哈希域分隔符和事务元数据输入不同。即使都使用 JCS、length framing 和 SHA-256，也不能把当前 `event_hash.py` 当作 WP03 Hash Chain 的现成实现，也不能把一个 profile 的事件摘要导入另一个 profile。
4. 当前分支已有 `jcs_canonicalizer.py` 和 `ports/canonicalizer.py`，可以作为 RFC 8785 实现候选；但必须先通过 WP01 E1 的固定向量与统一契约验收，再由 WP03 adapter 显式接入。不得因存在同名/相似实现就跳过 WP01。
5. B-01 Fresh Init DDL 的 `events`/Genesis 结构，与 M2.9.2/WP02 v1–v6 设计中 `audit_events`、`audit_transactions` 的目标结构，需要在 WP02 E1 之前完成正式 Schema crosswalk。不能在 B-02 中私自创建第二套并行事件表，也不能直接改写已提交的 B-01 DDL。

**裁定：** 新增阻断风险 B02-R09（Hash Profile 不兼容）与 B02-R10（事件表/Schema 模型映射缺口）。在 WP02 E1 中明确唯一权威物理 Schema、Migration 版本和历史事件兼容策略之前，PR03-C 及后续数据库写入集成保持 BLOCKED。PR03-A/B 同样受 WP00 E1、WP01 E1、WP02 E1 全部通过的 WP03 总门禁约束；门禁通过后，才可使用 WP03 Profile 的独立测试向量进入实现。


## 3. B-02 范围

### 3.1 包含

1. Event Envelope 与 Event Schema Registry Adapter；
2. Canonical Event、RFC 8785/JCS、Genesis 和 Hash Chain；
3. TransactionCoordinator 与 AuditEventRepository；
4. UnitOfWork 原子事务集成及 CommitOutcomeUnknown 核对接口；
5. 事务组、sequence、ordinal、causation 与 event-specific idempotency；
6. 五事件 token-consumption 事务的隔离夹具验证；
7. execution.start_failed 的合成 Evidence + Event + Projection 原子事务验证；
8. task、authorization、attempt、result、evidence 五类 Projection Reducer；
9. Projection Rebuild / 原子替换；
10. Integrity Checker 的 PASS / FAIL / UNVERIFIABLE 结果语义；
11. Audit Export、事务元数据完整性和脱敏；
12. 并发、回滚、提交结果不确定、损坏、重复事件、乱序和重建故障注入测试。

### 3.2 不包含

- SQLite Schema/Migration v1–v6 的重新设计或擅自变更；
- Host Transport、Session、Task Intake 的业务实现（属于 WP04）；
- Policy、Authorization UI 或生产凭证启用；
- 真实 token 签发/消费；
- 真实 attempt 创建和操作系统进程启动；
- Shell、PowerShell 或任意命令执行；
- 自动 retry、自动补写事件、自动修复账本或自动重建基础业务记录；
- 外部哈希锚定、远端审计服务或多设备同步；
- 对本机管理员可整体替换数据库的防篡改承诺。

## 4. 不可变技术决策

以下沿用 WP03/M2.9.6 权威设计，不在实现阶段临时更改：

1. audit_events 是唯一权威事件事实；Projection 是派生读模型。
2. AuditEventRepository.append() 是唯一事件写入入口；Application 不直接 INSERT audit_events/audit_transactions。
3. append() 与 UnitOfWork.commit() 分离；Repository 不自行 COMMIT/ROLLBACK。
4. 一个写 UoW 恰有一个非空事件批次；一个 transaction_id 对应一个 SQLite COMMIT。
5. 写事务使用 BEGIN IMMEDIATE；所有 Repository 共用同一 UoW connection。
6. 物理顺序为业务基础记录 → audit transaction/event → Projection → 单次 COMMIT。
7. sequence_no 严格递增；不得按 occurred_at_utc 排序。
8. 当前写入 Schema 集为 63@v1 + 7@v2；历史 7 个 v1 validator 只读；总计 77 个 event_type@version。
9. Event Hash 使用 RFC 8785/JCS、8-byte big-endian length framing、SHA-256 和固定 domain separator。
10. Genesis hash 固定为 `6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`。
11. 固定事件向量必须逐字节复现 894-byte canonical event 和 event hash `529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5`。
12. Projection 只能由合法事件 reducer 更新；不得反向补造事件或基础记录。
13. CommitOutcomeUnknown 必须核对，不得盲目重放。
14. UNVERIFIABLE 不能映射为 PASS；未知 schema、缺失事务元数据、哈希不匹配或检查范围不完整均 fail closed。
15. 哈希链不宣称抵御本机管理员直接修改或整体替换数据库；本阶段不引入外部锚定。

## 5. 交付拆分与实施顺序

| 批次 | 交付 | 关键验收 | 前置 |
|---|---|---|---|
| B02-00 | 依赖与契约冻结 | WP00/WP01/WP02 实际状态、接口和版本清单可追溯 | 现在可进行 |
| PR03-A | Event Envelope / Schema Registry Adapter | 严格验证、当前写入/历史只读版本边界 | B02-00 + WP01/WP02 E1 |
| PR03-B | Canonical Event / Hash Chain | Genesis、JCS、framing、SHA-256 固定向量逐字节通过 | PR03-A |
| PR03-C | EventStore / TransactionCoordinator | append/read_after、事务组、sequence/hash head、幂等 | PR03-A/B |
| PR03-D | UoW / 五事件 / start_failed | 单事务原子性、全量 rollback、CommitOutcomeUnknown 分类 | PR03-C |
| PR03-E | Projection Reducer / Rebuilder | 五类 Projection、重放、并发 head 变化、原子替换 | PR03-C/D |
| PR03-F | Integrity Checker / Audit Export | PASS/FAIL/UNVERIFIABLE、独立可验证导出、脱敏 | PR03-B/C/E |
| PR03-G | 故障注入 / CI / B-02 退出审查 | 并发、损坏、提交不确定、Windows CI、全量验收 | PR03-A 至 F |

PR03-A/B 可以在依赖门禁通过后并行；PR03-C 必须等待 A/B；D 依赖 C；E 依赖 C/D；F 依赖 B/C/E；G 最后执行。

## 6. 每批次统一交付要求

每个 PR 必须同时交付：
- 实现代码及最小必要接口；
- 单元/集成/故障注入测试；
- 明确的测试命令和实际 CI 运行链接/编号；
- 与权威设计的差异清单；
- 数据库兼容性与 Migration 影响说明（无影响也必须明确写明）；
- 失败语义、回滚和 CommitOutcomeUnknown 处理说明；
- 安全边界声明；
- 不将未执行测试写为通过。

不得为了让测试通过而弱化固定向量、跳过失败用例、自动修复不一致数据或更改权威事件语义。

## 7. B-02 验收标准

### 7.1 事件和哈希

- [ ] 77 个 event_type@version 注册项与权威清单一致；
- [ ] 当前写入集与历史只读集分离；
- [ ] 未知 event_type/version、未知字段、重复 key、超限 payload 被拒绝；
- [ ] Genesis、JCS、framing 和事件哈希固定向量逐字节通过；
- [ ] transaction purpose、expected_event_count、first/last sequence、ordinal、recorded_at 一致；
- [ ] 事件 UPDATE/DELETE 由 Repository 与数据库约束双层拒绝。

### 7.2 UoW 和事务协调

- [ ] append 仅在活动写 UoW 内执行；
- [ ] Repository 不自行 commit/rollback，不打开第二连接；
- [ ] 任何写入阶段失败，业务记录、事务组、事件、Projection 和 hash head 整体 rollback；
- [ ] 并发 writer 不产生 sequence/hash 分叉；
- [ ] event-specific idempotency 在 BEGIN IMMEDIATE 内完成；
- [ ] CommitOutcomeUnknown 四种核对结果正确分类，绝不自动重放。

### 7.3 Projection 与完整性

- [ ] 五类 Projection 只能由 reducer 合法转换；
- [ ] 重复消费不重复产生事实；
- [ ] Projection rebuild 不修改事件历史和基础业务记录；
- [ ] rebuild 失败保留旧 Projection；
- [ ] Integrity Checker 覆盖 schema、ledger、sequence、hash、事务组、关联和 Projection；
- [ ] 不完整或不可验证的检查结果绝不返回 PASS；
- [ ] Audit Export 包含完整事务元数据、Schema/Hash Profile 和脱敏信息。

### 7.4 安全

- [ ] 全部测试使用临时隔离数据库；
- [ ] 不连接用户活动数据库；
- [ ] 不创建生产 token/attempt；
- [ ] 不创建真实进程，不调用 Shell/PowerShell/Executor；
- [ ] execution_enabled=false，所有 executor enabled=false。

## 8. 当前未决项与风险登记

| ID | 问题 | 当前处理 | 解除条件 |
|---|---|---|---|
| B02-R01 | WP00 E1 是否已有最新可复核证据 | 不推定通过 | 核验实际 E1 记录与 CI |
| B02-R02 | WP01 E1 是否完整覆盖 77 个版本和 JCS 固定向量 | 作为硬门禁 | WP01 E1 通过 |
| B02-R03 | WP02 E1 是否已完成 v1–v6、UoW、Migration/备份验证 | 作为硬门禁 | WP02 E1 通过 |
| B02-R04 | WP03 与当前 B-01 SQLite 实现接口是否存在偏差 | B02-00 核对 | 形成逐项接口映射和差异决议 |
| B02-R05 | B-01 OS crash/断电/介质故障未验证 | 保持 UNVERIFIED，不阻止纯设计 | 可靠性要求另行验证或明确接受边界 |
| B02-R06 | Hash Chain 对整库替换不具备外部防篡改能力 | 明确限制 | 若产品要求外部锚定，另立工作包 |
| B02-R07 | CommitOutcomeUnknown 的平台故障注入覆盖 | PR03-D/G 实现 | 四种核对分类测试通过 |
| B02-R08 | Projection rebuild 并发写入与原子替换 | PR03-E/G 实现 | head 变化中止及失败保留旧投影测试通过 |
| B02-R09 | B-01 `events` hash profile 与 WP03 `audit_events` hash profile 不兼容 | 明确分离；禁止复用摘要/Genesis/profile | WP01/WP02 E1 统一契约后，WP03 独立固定向量通过 |
| B02-R10 | B-01 Fresh Init 事件表与 WP02 v1–v6 目标 Schema 的映射尚未闭合 | WP02 E1 前完成 Schema crosswalk，确定唯一权威物理模型 | DDL/Manifest/Migration/历史数据路径一致并有测试证据 |

## 9. 当前状态与下一步

当前状态：
- B-02 工作包定义：本文件建立；
- WP03 详细设计：既有 M2.10.8 设计退出审查已通过；
- WP00 E1：BLOCKED / NOT CLOSED（E1-14 本机验收未完成）；WP01/WP02 E1：NOT_REACHED；
- PR03-A 至 PR03-G：尚未启动代码实现；
- 生产数据库/凭证/Executor：均未触碰，保持禁用。

下一步固定执行顺序：
1. B02-00 依赖状态审计已完成；当前阻断点为 WP00 E1-14；
2. 关闭 WP00 E1-14，随后按顺序完成 WP01 E1、WP02 E1；
3. 在 E1 期间继续处理 B02-R09/R10：完成 B-01 DDL 与 M2.9.2/WP02 Schema 的逐项映射，确定唯一权威事件表及 Hash Profile；
4. 前置 E1 全部通过后，启动 PR03-A 与 PR03-B；
5. 其余批次按第 5 节依赖顺序推进。

**B-02 已启动设计与工作包管理；代码实现仍受 WP00/WP01/WP02 E1 门禁约束。**


## 2.5 B02-R09/R10 Schema Crosswalk（2026-12-15）

已新增并补充静态审查文件：

- `docs/design/clea-v1/B-02-SCHEMA-CROSSWALK-B01-WP02-WP03.md`
- 已核对 M2.9.2 原始 `audit_transactions` / `audit_events` DDL 与 key/value `installation_metadata` 定义，并补充 B-01/WP02 的物理列级差异。

审查结论：
- B-01 candidate `events` 与 WP03 `audit_events` 在表结构、事务组、Genesis、Hash Profile 和 canonical event 输入上均不兼容。
- WP03 设计明确以 `audit_events` 为唯一权威事件事实；WP02 v4 负责 Audit Transaction/Event 结构。
- B-01 `v0001.sql` 仍是未发布 candidate；不能将其等同于 WP02 v1，也不能将 B-01 event_hash/Genesis 导入 WP03 profile。
- M2.9.2 原始 DDL 已纳入静态 crosswalk；WP02 E1 仍须核验实际 Migration SQL、Manifest、索引、触发器与该原始设计逐项一致，并裁决唯一 Schema 版本图。

当前裁定：B02-R09/R10 **仍 OPEN**，crosswalk 为 PROPOSED / DECISION_REQUIRED。未修改 DDL、Hash 实现、Migration Manifest 或运行时代码；未创建第二套并行事件表。

下一步必须在 WP02 E1 中裁决唯一物理 Schema、Migration 版本图、Genesis/Hash Profile 初始化规则和历史数据兼容策略。WP00/WP01/WP02 E1 全部通过前，PR03-A 至 PR03-G 继续保持代码实现阻断。


### 本轮继续审查补充（2026-12-15）

B-02 Schema Crosswalk 已扩展到领域表字段、状态、FK 和保留/退役建议，覆盖：
- task/task_revision 与 B-01 单行 tasks；
- authorization request/decision、risk snapshot、confirmation view/decision；
- capability token、execution attempt、idempotency；
- task/authorization/attempt/result/evidence 五类 Projection；
- result、evidence/artifact、recovery session/observation；
- B-01 独有 ingress_receipts、artifacts、deliveries。

核心建议：以 WP02/M2.9.2 的 revision + event facts + rebuildable projections 为目标权威模型；对 B-01 主表中混合保存的事实、状态和运行观察字段进行拆分。B-01 独有 ingress receipt、artifact、delivery 不得静默删除，需按产品范围决定是否纳入目标 Schema。

当前状态仍是 **静态设计 crosswalk 完成到建议级，DDL/索引/触发器及 Migration 实现级核验未完成**。不声称 WP02 E1 通过；B02-R09/R10 保持 OPEN。没有修改 DDL、Migration、Hash 实现或运行时代码。


### WP02 实际 Migration 工件盘点（2026-12-15）

新增 crosswalk §4.10：当前分支仅发现 B-01 `manifest-v1.json` 的单一 migration entry（`empty/v0 -> clea/v1`），其 artifact 是 B-01 candidate `docs/design/clea-v1/database/v0001.sql`。未发现 WP02 v1–v6 对应的六个 Migration SQL 工件或独立 Manifest。

因此新增阻断项：
- WP02-ART-01：缺少可执行 WP02 v1–v6 Migration SQL/Manifest；
- WP02-ART-02：B-01 clea/v1 与 WP02 目标 schema 尚无版本/迁移关系决议；
- WP02-ART-03：Fresh Init 目标冲突（B-01 events + 固定列 metadata；WP02 audit_transactions/audit_events + key/value metadata）。

现有 B-01 Manifest 的 v1 不得解释为 WP02 v1；其 target fingerprint 也不得解释为 WP02 目标 schema fingerprint。WP02 E1 仍未通过，B02-R09/R10 继续 OPEN，PR03 运行时代码仍受依赖门禁阻断。

---

## 10. WP02 Fresh-Only evidence update (2026-12-15)

The later WP02 Fresh-Only decision supersedes all earlier B-02 references to a supported legacy TaskStore source or semantic import. WP02 now has one supported source profile, `empty/v0`; retired legacy SQL, reconciler code, and legacy-only tests have been removed from the active branch. The remaining legacy design notes are explicitly marked historical-only.

Verified evidence now available:

- Exact CPython 3.10.12 + SQLite 3.37.0 run [49525228310](https://github.com/junctioner/local_agent/actions/runs/49525228310): **301 B-01 tests and 92 WP02 tests passed**, with zero failures/errors/skips. This includes the fresh v1–v6 chain, whole-database one-UoW initialization, rollback at each migration boundary, Manifest checks, file-backed Fresh Init Runner, and v6 Results guards.
- Near-minimum runtime run [49525780206](https://github.com/junctioner/local_agent/actions/runs/49525780206): success after removal of legacy-only SQL/test artifacts; staged lifecycle (10 tests) and Fresh Init Runner (3 tests) passed.
- Windows Server 2022 x64 / NTFS native Publisher run [49518135463](https://github.com/junctioner/local_agent/actions/runs/49518135463): 34 Windows path/staging/publisher integration tests passed.
- The user's local machine reported Windows 10 Enterprise build 19045. The Windows 11 acceptance script correctly stopped at the OS gate before running tests. A separate Windows 10 exploratory runner is now available; it has not yet been executed.

Interpretation:

- WP02 Fresh-Only SQL/Manifest/Runner candidate behavior is now verified on exact SQLite 3.37.0 and the near-minimum runtime.
- This evidence does **not** close Windows 11 native Publisher acceptance, sudden-power-loss durability, WP00 E1-14, or the independent WP01/WP03 EventStore/UoW/HashChain/Projection implementation gates.
- Do not reuse the older `host/clea_host/infrastructure/event_hash.py` profile as WP03's `audit_events` hash implementation. The two event schemas/hash profiles remain distinct until their explicit adapter and fixed-vector implementation is delivered.

The next admissible action is to run the Windows 10 exploratory script on the currently available machine, while preserving the separate Windows 11 acceptance gate. WP03 runtime implementation remains subject to its dependency gates and must not be declared complete based only on schema CI.

### Exact SQLite CI follow-up — run 49526209219 (2026-12-15)

The exact-runtime workflow was rerun after making the staged Fresh Init lifecycle suite an explicit CI step.

- Workflow: [B-01 Exact Python SQLite 3.37.0 Runtime, run 49526209219](https://github.com/junctioner/local_agent/actions/runs/49526209219)
- Commit: `9bd88012e948fc29d1c86de95ffc3a1db6849249`
- Job: `Python 3.10.12 linked to SQLite 3.37.0` — completed successfully.
- The job explicitly verified the Python sqlite3 module is linked to exact SQLite 3.37.0, ran the complete B-01 suite, ran staged Fresh Init lifecycle unit tests, and completed the WP02 candidate validation steps; all listed steps completed successfully.

This closes the CI execution evidence for the staged lifecycle suite on the exact runtime. It does not close WP00 E1-14, WP01/WP02 E1, Windows 10 exploratory acceptance, Windows 11 client acceptance, or WP03 implementation prerequisites. In particular, passing schema/runtime CI does not resolve the outstanding WP03-to-WP02 schema/profile decision recorded in B02-R09/R10.
