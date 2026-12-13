# PR01 阶段四真实责任人证据提交指南

- 文档状态：操作指南 / 证据收集规范；不是审批、任命、复核或实施授权
- 版本：1.0
- 适用仓库：`junctioner/local_agent`
- 适用 PR：[#102](https://github.com/junctioner/local_agent/pull/102)
- 目标分支：`design/wp01-pr01-e-auth-08-authorization-schema-closure`
- 编制基线：PR #102 当前 HEAD `c8dfddf8e5a15ffc3769dce0f47058fcff5ff337`
- 变更类型：仅文档
- 执行边界：不改变 PR 状态，不合并，不启动代码、Schema、SQL、迁移、测试或部署工作

## 1. 目的与适用范围

本指南规定 PR01 阶段四真实责任人应提交什么证据、如何填写、提交到 GitHub 的什么位置、如何验收，以及当前尚缺什么。目标是让每一项责任、决定和复核都能追溯到**真实人员、真实权限、明确范围和固定版本**。

本指南覆盖两个需要分开管理的证据工作流：

1. **TaskRevision / WP01 技术闭环**：TR-DIGEST、WP01 Canonicalization、M2.9.2 Schema/Migration、TR-READ / M2.9.3，以及适用时的 Event、Projection、Host、Recovery、Taxonomy、SQLite adapter 责任域。对应 F16/F17 登记。
2. **D27-01..D27-14 审批证据验证设计闭环**：Accountable decision holder（A）、Technical owner（T）、Independent reviewer（R）、Implementation authority（I）及 Evidence custodian（C）。对应 `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-CLOSURE-WORKSHEET.md` §35–45 和配套 addendum。

这两条工作流的编号、责任和证据不可混用。F16-TRD/SCH/READ/EVT/PRJ 编号不是 D27 编号；D27 的模拟表单也不是 TaskRevision 技术审批表。

## 2. 证据原则与状态定义

### 2.1 必须遵守的原则

- **本人提交**：决定由被任命的真实责任人本人通过其可归属的 GitHub 账号或组织认可的签署渠道提交。代写、代点、代签不能冒充本人证据。
- **授权可追溯**：账号名称不等于自然人身份；PR 评论不自动证明法定身份、组织授权或委托链。
- **范围精确**：每份决定必须列明决策 ID、职责、文件路径、条款、版本 SHA 和适用边界。
- **版本固定**：技术审批与独立复核必须绑定同一组冻结的 commit SHA、文件 blob SHA 和证据附件清单。被审文件变更后，受影响部分须重新审批/复核。
- **分权不替代**：项目负责人提名、技术负责人接受、A 的规范性批准、R 的独立复核、I 的实施授权是不同门槛。
- **缺失即未通过**：缺失、冲突、过期、无法归属或无法核验的材料标记为 `MISSING`、`PENDING` 或 `QUARANTINED`，不得标记为通过。
- **敏感材料最小披露**：身份证件、私人联系方式、雇佣合同、保密资料、密钥和凭据不得直接提交公开 PR。公开记录仅保留经批准的脱敏证明引用、核验人、核验日期及证据摘要；原件存放在组织批准的受限系统。

### 2.2 状态词汇

| 状态 | 含义 |
|---|---|
| `NOT_PROVIDED` | 尚未提交材料 |
| `PENDING_ATTRIBUTION` | 已提交，但提交人或签署归属未核实 |
| `PENDING_AUTHORITY` | 人员可归属，但任命/授权链未核实 |
| `PENDING_SCOPE` | 未绑定具体职责、决策 ID 或版本 |
| `PENDING_REVIEW` | 材料齐备，等待独立验收 |
| `ACCEPTED` | 满足本指南相应证据验收标准；仅表示该证据门槛完成 |
| `REJECTED` | 不满足要求，需重新提交 |
| `QUARANTINED` | 存在身份、权限、完整性、冲突或隐私疑点，暂停使用 |
| `NOT_APPLICABLE` | 经有权责任人说明并批准后确认不适用 |

`ACCEPTED` 不代表 PR 已批准合并，也不自动授权实施。

## 3. GitHub 提交位置与记录方式

### 3.1 首选位置

- **PR #102 Conversation**：用于提交短格式、可公开的本人声明、逐项决定、任命/接受声明、复核结论和证据索引。评论必须由对应责任人本人账号发布，并明确说明其代表的职责。
- **PR #102 Files changed / 本分支文档**：用于较长的决定记录、复核报告、逐项证据索引或脱敏附件说明。推荐新增文件目录：
  `docs/evidence/phase-four/`
- **受限证据保管位置**：用于身份原件、组织授权原件、冲突披露中不宜公开的细节、签名原件或保密技术材料。公开 PR 只引用受控记录编号、核验状态、核验人和必要摘要。

每一份文件型证据都应在 PR Conversation 留下一条索引评论，包含文件路径、提交 commit SHA、文件 blob SHA、证据记录 ID 和提交人的角色。每一条评论型证据也应引用其对应的文件版本和决策 ID。

### 3.2 建议文件命名

| 记录类型 | 建议路径/文件名 |
|---|---|
| A 身份与权限 | `docs/evidence/phase-four/A-01-accountable-authority.md` |
| 单项 D27 决定 | `docs/evidence/phase-four/A-02-D27-XX.md`（每项一份，共 14 份） |
| T 任命与接受 | `docs/evidence/phase-four/T-01-technical-owner.md` |
| R 任命、接受与利益冲突 | `docs/evidence/phase-four/R-01-independent-reviewer.md` |
| R 独立复核报告 | `docs/evidence/phase-four/R-02-independent-review-report.md` |
| 正式技术批准 | `docs/evidence/phase-four/TA-01-formal-technical-approval.md` |
| I 实施授权 | `docs/evidence/phase-four/IA-01-implementation-grant.md` |
| C 证据接收与保管 | `docs/evidence/phase-four/C-01-evidence-custody.md` |
| F16 模块责任人技术决定 | 可按 `F16-<domain>-<nn>.md` 分文件，或在 PR 评论中逐项提交 |

以上为**建议提交位置**，不表示这些文件已经存在或已经有人提交。文件必须通过 PR #102 当前目标分支提交；不要提交到 main，也不要另开 PR 替代本 PR 的证据入口。

### 3.3 GitHub 提交动作

1. 责任人先确认自己被正式分配的角色和范围。
2. 在 PR #102 Conversation 发布本人声明，或提交相应文件并在 Conversation 留下索引。
3. 记录提交时的 PR head SHA、目标文档 blob SHA；不要只写“最新版”。
4. 如后续文档改变，提交人标明原决定是否仍适用；不得默认为旧批准覆盖新版本。
5. 证据保管人登记收到时间、来源、摘要/哈希、访问限制和核验结果。
6. 独立验收人按第 10 节标准更新状态；不得由材料作者自行把自己的材料登记为独立验收通过。

## 4. 责任人清单、提交材料与当前缺失项

### 4.1 项目负责人 / Accountable authority（A）

**职责**：确认谁有权作出项目级规范性决定；正式任命责任人；对 D27 中属于 A 的政策/风险/信任边界决定作出明确处置；在前置门槛完成后另行考虑实施授权。

**必须提交**：
- 可核验的真实身份和 GitHub/签署身份映射；
- 其项目决策权限来源（项目治理文件、组织授权或明确委托链）；
- 授权范围、有效期、限制、撤销方式；
- 对每项 D27 决策的单独 disposition、理由、条件和生效时间；
- 对 T、R、I、C 等角色的正式任命记录（如由 A 任命）。

**填写示例（仅格式示例，不是实际任命或审批）**：

```text
Record ID: A-01
Decision holder: [真实姓名/可核验身份]
GitHub identity: [本人账号]
Authority source: [治理文件/授权记录编号及受控位置]
Delegation chain: [授权人 -> 被授权人；无委托则写 NONE]
Authority scope: [明确项目、决策类型和边界]
Effective from / until: [时间范围]
Restrictions / revocation: [限制及撤销程序]
Attribution verification: [核验人、方法、日期、受控证据引用]
Disposition: SUBMITTED FOR VERIFICATION
```

**D27 单项决定示例**：

```text
Record ID: A-02-D27-01
Finding: D27-01
Decision holder / role: [真实责任人] / A
Reviewed source: [原文文件路径、commit SHA、blob SHA、节号]
Disposition: APPROVE | REJECT | APPROVE WITH LIMITATIONS | NEEDS REVISION
Normative decision: [逐字写明采纳的规则或替代文本]
Conditions / exclusions: [条件、例外、排除范围；无则写 NONE]
Dependencies: [经核实的前置 ID；未建立则写 NOT ESTABLISHED]
Rationale: [风险、业务和政策依据]
Evidence references: [证据 ID、摘要、受控位置]
Effective time: [时间]
Supersedes: [旧记录 ID；无则 NONE]
本人确认：本人以 A 身份作出上述决定。
```

每个 D27 必须独立填写一份，不能用“D27 全部同意”替代。D27-08 特别注意：T 负责技术规范的编写/论证，A 负责规范性批准；两种职责不能合并成一个模糊签字。

**验收标准**：
- 身份与权限链均可核验；
- 责任范围覆盖所作决定；
- 每项决定明确引用原始问题、固定版本、处置、规范性文本、理由、限制和生效时间；
- 需要多角色共同决定时，分别取得各角色证据；
- 无越权、利益冲突或授权过期问题。

**当前缺失**：
- D27-01..D27-14 的真实、可归属、逐项 A 决定尚未形成；当前记录仍为 OPEN / PROPOSED。
- A-01 的身份/权限核验材料未见完成记录。
- D27 逐项依赖边和并发规则尚未由 A/T 共同明确；现有资料只支持 G1→G2→G3→G4→G5 的分组顺序，不支持擅自补写 item-level predecessor。

### 4.2 技术责任人 / Technical owner（T）

**职责**：提出并维护技术方案，提供源文档依据、精确实现语义、技术证据和依赖说明；接受正式任命。T 的技术论证不等于 A 的规范性批准。

**必须提交**：
- 正式任命和本人接受；
- 与任务相符的技术能力/经验摘要；
- 明确负责的模块、文件、决策 ID 和排除范围；
- 每项技术提案的原文依据、方案、反例、风险、兼容性和可验证证据；
- 对依赖边说明前置项、边类型、理由、产物、验收条件和是否允许并行。

**填写示例**：

```text
Record ID: T-01
Technical owner: [真实姓名 / GitHub 账号]
Appointing authority: [A 的任命记录 ID]
Appointment scope: [模块、决策 ID、文件路径]
Competence evidence: [相关项目/技术经验/可核验材料]
Acceptance: ACCEPT | DECLINE | ACCEPT WITH LIMITATIONS
Limitations / conflicts: [限制及冲突；无则 NONE]
Reviewed source revisions: [commit SHA + blob SHA]
Technical proposal: [精确规则、数据模型、字节/事务/状态语义]
Alternatives rejected: [方案及理由]
Evidence: [代码/文档/测试/适配器证据；未提供则 NOT AVAILABLE]
本人确认：本人接受上述技术责任范围。
```

**验收标准**：
- 任命人有权任命，T 本人明确接受；
- 能力与所承担领域匹配；
- 提案精确到条款和版本，能够复核；
- 证据与主张对应，未知项明确标为未知；
- 依赖边不凭推测补全；不得把技术提案登记成 A 的批准。

**当前缺失**：
- D27 工作流的正式 T-01 任命/接受及能力证据未见完成。
- F16 的 TR-DIGEST、WP01 Canonicalization、M2.9.2、TR-READ 技术条款审批仍未收到具名责任人的逐项决定。
- D27-08 的 T 技术起草责任与 A 批准责任必须分开记录。

### 4.3 F16 已分配的模块技术责任人（bjw）

项目负责人此前已将以下四个模块责任分配给 `bjw`：TR-READ / M2.9.3、TR-DIGEST、M2.9.2 Schema/Migration、WP01 Canonicalization。

用户已明确确认：`bjw` 与 GitHub 登录名 `junctioner` 指向同一人。因此，PR 评论 `issuecomment-7665516829` 的 GitHub 作者 `junctioner` 与被指定的 `bjw` 角色持有人按该身份映射视为同一人；此前“评论作者不是 bjw”的表述应理解为登录名字符串不同，而不是两名不同人员。
- 该评论继续按项目负责人此前采用的流程规则记作**角色接受的工作流证据**；不需要为满足该工作流门槛重复索取角色接受声明。
- 身份映射依据为用户/项目负责人明确声明；除非另有组织级核验记录，不得声称 GitHub 或第三方已独立验证自然人身份。
- 该角色接受记录绝不等于任何技术条款批准、独立复核或实施授权。

**bjw 仍需提交的实质材料**：针对 F16-TRD、F16-SCH、F16-READ 各 ID 的本人逐项技术决定，且引用精确文件版本。每项允许处置为 `APPROVE`、`REJECT`、`APPROVE WITH LIMITATIONS` 或 `NEEDS REVISION`。

```text
Decision ID: F16-TRD-01
Role: TR-DIGEST
Repository / branch:
Reviewed commit SHA:
Document path / section / blob SHA:
Disposition: APPROVE | REJECT | APPROVE WITH LIMITATIONS | NEEDS REVISION
Exact normative decision: [明确 envelope 成员、顺序、编码、framing 等规则]
Limitations:
Evidence reviewed: [精确材料；没有则 NOT AVAILABLE]
Rationale:
Supersedes:
Role-holder attribution: [本人账号及本人角色声明]
```

**决策覆盖清单**：

| ID | 责任域 | 需要明确的事项 |
|---|---|---|
| F16-TRD-01 | TR-DIGEST | TaskRevision digest envelope 成员、顺序、序列化与 framing |
| F16-TRD-02 | TR-DIGEST + Canonicalization | UTF-8/JCS、profile/version identity、兼容映射 |
| F16-TRD-03 | TR-DIGEST + M2.9.2 | 历史 digest 是否可导入及 Path A/B/C 或 C1 处理 |
| F16-TRD-04 | TR-DIGEST + M2.9.2 | schema_version/profile 持久化绑定及禁止别名规则 |
| F16-TRD-05 | TR-DIGEST + TR-READ | SQLite TEXT 字节级写入/读回契约及 adapter 证据 |
| F16-SCH-01 | M2.9.2 | TaskRevision 字段、复合键、唯一性与不可变约束 |
| F16-SCH-02 | M2.9.2 | 幂等重复、创建新 revision 与 current_revision 语义 |
| F16-SCH-03 | M2.9.2 + TR-DIGEST | C1 历史导入延期及未来 Path A/B 准入条件 |
| F16-SCH-04 | M2.9.2 | source disposition 持久化、物理表示、原子性与恢复 |
| F16-SCH-05 | M2.9.2 + M2.9.6 | v5 migration event/projection 行为 |
| F16-SCH-06 | M2.9.2 + Host release | 不可变迁移工件与部署兼容性 |
| F16-READ-01 | TR-READ / M2.9.3 | 精确 TaskRevision read、binding/read-set 责任 |
| F16-READ-02 | TR-READ + Taxonomy | absence、unavailable、incomplete、unverifiable、FAIL 的区分 |
| F16-READ-03 | M2.9.3 + SQLite adapter | 同一快照 RO-UoW 与 adapter 证据 |
| F16-READ-04 | M2.9.3 + Host | 启动准入、C1 maintenance、restart/restore 与写入禁止 |
| F16-EVT-01..02 | M2.9.6 Event | Event ledger/hash/transaction/profile 与 migration-origin event 语义 |
| F16-PRJ-01 | Projection | Projection 来源对齐和非权威边界 |

F16-EVT 和 F16-PRJ 不因 `bjw` 的四项既有分配而自动归属于 `bjw`。必须由项目负责人明确指定相应责任人。

**验收标准**：每个 ID 都有适用角色的独立回复；跨域决定必须收齐所有受影响角色；回复包含精确版本、处置、规范性文本、证据、理由和限制；不能用“同意整体方案”或“按推荐值”替代。

**当前缺失**：F16-TRD-01..05、F16-SCH-01..06、F16-READ-01..04、F16-EVT-01..02、F16-PRJ-01 的具名逐项技术决定仍为未提供/待确认状态。

### 4.4 未分配的领域责任人

以下领域不能从现有 `bjw` 四项任命中推定责任人：
- M2.9.6 Event owner；
- Projection owner；
- Host release/deployment owner；
- Recovery owner；
- Taxonomy owner；
- SQLite adapter owner。

**需要提交**：项目负责人对每一领域的具名任命、范围、权限和有效期；被任命人本人接受；能力证据；与现有责任人的边界和冲突声明。

**验收标准**：一领域一条可追溯任命记录；如一人兼任多个领域，必须逐项说明兼任理由、能力、利益冲突及独立复核补偿措施。任命不得由本指南自动产生。

**当前缺失**：上述领域的正式具名任命/接受未见完成。具体领域是否适用于某项 F16 决定，应由该决定的源条款和项目负责人确认。

### 4.5 独立复核人 / Independent reviewer（R）

**职责**：独立审查冻结版本，确认技术决定、证据和跨文档一致性；不能由作者自审，也不能由被审决定的责任人代替。

**资格与独立性要求**：
- 必须是可识别的真实自然人；
- 不得是 `bjw`（即同一身份映射下的 `junctioner`）；
- 不得是被复核材料的作者；
- 对被分配的领域具有可证明的专业能力；
- 披露与作者、项目负责人、供应商、实施人员等相关的关系和利益冲突；
- 由有权项目负责人正式任命，并由本人明确接受；
- 复核必须绑定精确 commit SHA、blob SHA 和证据包版本。

**任命/接受示例**：

```text
Record ID: R-01
Reviewer identity / GitHub account: [真实身份及账号]
Appointing authority / record: [项目负责人及任命证据]
Scope: [明确文件、决策 ID、领域]
Excluded scope: [不负责的内容]
Competence evidence: [可核验经历/资质/项目]
Relationship to bjw and material authors: [逐项披露]
Conflict disclosure: [完整披露；无则明确 NONE]
Disposition: ACCEPT | DECLINE | ACCEPT WITH LIMITATIONS
Independence statement: [本人说明不是 bjw、不是被审材料作者，且已披露冲突]
Target revisions: [commit SHA + blob SHA]
本人确认：本人接受上述独立复核任命及范围。
```

**复核报告示例**：

```text
Record ID: R-02
Reviewer:
Appointment record:
Review date:
Package / manifest ID and digest:
Reviewed commit SHA:
Reviewed document paths and blob SHAs:
Decision IDs:
Evidence independently inspected:
Findings: BLOCKER | MAJOR | MINOR | OBSERVATION
Per-finding rationale and source:
Disposition: APPROVE | REJECT | NEEDS REVISION
Required corrections:
Residual risks / unverified claims:
Conflict status:
Reviewer attribution:
```

**验收标准**：
- 任命、接受、能力、独立性和冲突披露全部可核验；
- 复核人不是作者且不与被审决定存在不允许的利益冲突；
- 报告覆盖明确范围内所有决策和证据；
- 每个发现有严重度、引用、理由和处置；
- 结论绑定冻结版本；版本变化后对受影响部分重新复核。

**当前缺失**：独立复核人尚未任命；任命接受、冲突披露、精确版本复核报告均未提供；独立复核尚未执行。

### 4.6 正式技术批准人（TA）

**职责**：在 A 的规范性决定、T 的技术方案和 R 的独立复核满足要求后，按项目治理规则对同一冻结证据包作正式技术批准。TA 不应把尚未解决的 D27 项目或 F16 条款“打包视为通过”。

**必须提交**：批准人身份/权限、批准依据、相同 manifest/package digest、覆盖决策清单、未解决事项、批准条件、明确 disposition 和本人归属。

**示例**：

```text
Record ID: TA-01
Approver / authority:
Authority evidence:
Frozen package manifest ID / digest:
Reviewed commit SHA:
Covered D27 / F16 IDs:
Independent review report ID:
Disposition: APPROVE | REJECT | APPROVE WITH LIMITATIONS | NEEDS REVISION
Conditions / exclusions:
Unresolved items:
Effective time:
Attribution:
```

**验收标准**：批准人权限有效；与 R-02 所审包完全一致；所有适用阻断项已处理；明确列出限制和未关闭事项；不存在以提交文件或项目负责人偏好代替批准的情况。

**当前缺失**：正式技术批准记录 TA-01 未提供；签署包尚未达到可冻结条件。

### 4.7 实施授权人 / Implementation authority（I）

**职责**：独立决定是否授权后续实施。技术批准、PR 评论、文档完成或用户要求“继续”均不自动等于实施授权。

**必须提交**：
- 授权人身份和权限链；
- 被授权执行人/团队；
- 精确允许的仓库、分支、目录、文件和操作；
- 允许的测试、依赖、数据库、迁移和部署范围；
- 明确禁止事项、环境、时间窗口、停止条件和撤销方式；
- 授权所依据的冻结包 digest、TA-01 和 R-02；
- 明确授权状态及本人签署归属。

**示例**：

```text
Record ID: IA-01
Grantor / authority evidence:
Authorized operator:
Frozen package ID / digest:
Permitted repositories / branches / paths:
Permitted actions:
Permitted tests / environments:
Database / migration scope:
Explicit exclusions:
Start / expiry:
Stop conditions:
Revocation procedure:
Disposition: GRANTED | DENIED | DEFERRED
Attribution:
```

**验收标准**：授权人有权批准；范围可执行且最小化；明确环境、文件、操作、测试和时间；前置审批与复核有效；无“全权实施”或隐含授权。

**当前缺失**：IA-01 未签发；TaskRevision 实施授权仍为 NOT GRANTED。当前 PR01 的代码、Schema、SQL、迁移、数据库操作、测试执行和运行时启用均未获本指南授权。

### 4.8 证据保管人 / Evidence custodian（C）

**职责**：登记证据收到、版本、来源、摘要、存储位置、访问权限、保管移交和撤销/替换情况。C 不负责替 A 决策、替 T 论证或替 R 复核。

**示例**：

```text
Record ID: C-01
Custodian:
Evidence record ID:
Submitted by / role:
Received at:
Source URL / PR comment / repository path:
Source commit SHA / blob SHA:
Evidence object digest and algorithm:
Restricted storage reference:
Redaction status:
Access classification:
Integrity / attribution verification:
Custody transfers:
Supersedes / revoked by:
Custodian acknowledgement:
```

**验收标准**：来源明确、摘要算法和对象字节定义明确、记录不可静默覆盖、受限原件位置可追溯、移交有记录。Git blob SHA-1 只用于识别 Git 文件版本，不能替代证据对象摘要、包摘要或签名认证。

**当前缺失**：完整证据包、C-01 收据、证据对象摘要、保管链和共同冻结 manifest/package digest 尚未形成。

## 5. D27-01..D27-14 的责任和提交范围

D27 的当前索引按现有工作表记录如下。下表只说明现有责任分类和提交要求，不替真实责任人作任命或批准。

| Finding | 严重度 | 当前记录的责任类别 | 需要提交的真实材料 |
|---|---|---|---|
| D27-01 | BLOCKER | A + T | A 的政策决定；T 的技术论证/证据 |
| D27-02 | BLOCKER | A | A 的独立逐项决定 |
| D27-03 | BLOCKER | A | A 的独立逐项决定 |
| D27-04 | BLOCKER | A + T | A 的政策决定；T 的技术论证/证据 |
| D27-05 | HIGH | A + T | A 决定；T 技术方案及验证依据 |
| D27-06 | HIGH | A + T | A 决定；T 技术方案及验证依据 |
| D27-07 | HIGH | A + T | A 决定；T 技术方案及验证依据 |
| D27-08 | HIGH | T（技术起草）+ A（规范性批准） | T 提交技术规范；A 单独批准 |
| D27-09 | HIGH | A + T | A 决定；T 技术方案及验证依据 |
| D27-10 | HIGH | A | A 决定 seal、manifest、revocation 等政策边界 |
| D27-11 | HIGH | A + T | A 决定外部获取政策；T 提交技术控制方案 |
| D27-12 | MEDIUM | T（技术路径）+ A（平台/威胁模型批准） | T 提交路径防护规范；A 批准策略 |
| D27-13 | MEDIUM | A + T | A 决定未知代码策略；T 提交版本/校验方案 |
| D27-14 | MEDIUM | A + T | A 决定风险/资源策略；T 提交字节、深度、数量限制方案 |

现有资料只确定分组顺序 G1（D27-01..04）→ G2（D27-05..09）→ G3（D27-10..11）→ G4（D27-12..14）→ G5（正式 Schema/一致性提案）。**逐项前置边、组内顺序及并行规则尚未建立**。任何人不得自行填造 predecessor ID 或声称 item-level DAG 已通过。

当前工作表 §44–45 的审计结论：14 项表单已建立，但 14 项均为 PARTIAL、需要逐字源文和依赖引用、当前 NOT SIGNABLE；签署包 NOT READY TO FREEZE。

## 6. F16 技术决定与 D27 决定的分流

### 6.1 F16 技术决定

F16 记录的决策 ID 是技术合同/模块责任人的条款决定索引。由适用责任人逐项提交；跨域 ID 必须分别取得各域同意。不要把 D27 的 A/T 表单当成 F16 技术批准。

F16 主要缺失：
- TR-DIGEST：F16-TRD-01..05；
- M2.9.2：F16-SCH-01..06；
- TR-READ / M2.9.3：F16-READ-01..04；
- M2.9.6 Event：F16-EVT-01..02；
- Projection：F16-PRJ-01。

每条技术决定需提供精确 normative text、限制、已审证据、理由、supersedes 和责任人本人归属。

### 6.2 D27 决定

D27 是审批证据验证器设计中的 14 项政策/技术发现。每项必须有单独的 A-02 记录；适用时另有 T 技术论证。当前模拟目录中的表单仅是空白模板，必须由真实责任人提交并通过归属、权限和证据核验后才可能成为正式材料。

## 7. 提交示例：可直接复制的 GitHub 评论

以下为**空白格式示例**。方括号内容必须由真实责任人填写，不能照抄为既成事实。

### 7.1 责任人任命/接受索引

```text
[PHASE-FOUR EVIDENCE SUBMISSION]
Record ID: [A-01 / T-01 / R-01 / ...]
Person: [真实姓名或可核验身份]
GitHub account: [账号]
Role: [角色]
Appointment source: [任命记录/授权来源]
Scope: [模块、决策 ID、文件路径]
Evidence file: [仓库路径；如无则 NONE]
Restricted evidence reference: [受控记录编号；如无则 NONE]
Target commit SHA: [完整 SHA]
Disposition: SUBMITTED — PENDING VERIFICATION
本人声明：以上材料由本人提交，且本人理解所列职责和范围。
```

### 7.2 单项技术决定

```text
[PHASE-FOUR TECHNICAL DECISION]
Decision ID: [F16-...]
Role exercised: [具体角色]
Reviewed commit SHA:
Document path / section / blob SHA:
Disposition: APPROVE | REJECT | APPROVE WITH LIMITATIONS | NEEDS REVISION
Exact normative decision:
Limitations / exclusions:
Evidence reviewed:
Rationale:
Supersedes:
Attribution: [本人账号 + 本人角色确认]
```

### 7.3 复核报告提交索引

```text
[PHASE-FOUR INDEPENDENT REVIEW]
Record ID: R-02
Reviewer: [真实身份]
Appointment record: [R-01]
Target package digest:
Reviewed commit SHA:
Reviewed blob SHAs:
Coverage:
Findings and severity:
Disposition:
Report path:
Reviewer attribution:
```

## 8. 证据验收矩阵

| 证据门槛 | 必须齐备的要素 | 验收责任 | 缺一项时 |
|---|---|---|---|
| A-01 身份/权限 | 身份归属、权限来源、委托链、范围、有效期、核验记录 | 独立授权核验人/项目治理方 | PENDING_AUTHORITY 或 QUARANTINED |
| A-02 每项 D27 | 原文与版本、单项处置、规范性文本、理由、条件、依赖、本人归属 | 权限核验 + 独立技术复核 | NOT_SIGNABLE |
| T-01 技术责任 | 任命、接受、能力、范围、冲突、技术提案和证据 | 任命方 + 独立验收 | PENDING |
| F16 决定 | 决策 ID、角色、条款、固定版本、四选一处置、规范性文本、证据、理由、归属 | 对应模块责任域 + 登记人 | OPEN |
| R-01 reviewer | 任命、接受、资格、独立性、冲突披露、审查范围 | 项目负责人 + 独立核验 | NOT APPOINTED |
| R-02 review | 固定版本、完整覆盖、发现级别、理由、结论、整改项 | 复核治理方 | NOT PERFORMED |
| TA-01 正式批准 | 权限、冻结包 digest、覆盖项、R-02、条件、本人归属 | 有权技术批准方 | NOT PROVIDED |
| C-01 保管 | 来源、对象摘要、版本、访问控制、移交链、核验状态 | 证据保管监督方 | NOT VERIFIED |
| IA-01 实施授权 | 授权人、操作者、路径/操作/环境/测试/时间/停止条件/撤销 | 有权实施授权人 | NOT GRANTED |

**通用拒收/隔离条件**：
- “同意”“批准 PR”“按推荐值”等未说明具体决策内容的笼统表态；
- 代他人提交或无法确认由本人确认的材料；
- 没有任命/委托链，或超出授权范围；
- 没有 commit/blob SHA，或引用的文件版本与实际内容不符；
- D27 多项合并为一个不可拆分的“全部批准”；
- 复核人是作者、被审决定责任人，或利益冲突未披露；
- 证据原件被公开泄露、凭据/个人敏感信息暴露；
- Git blob SHA 被误称为签名、证据对象摘要或包摘要；
- 以文档模板、模拟数据、AI 生成内容或自动提交记录冒充真实人员证据；
- 把技术批准、独立复核、实施授权互相推定。

## 9. 当前缺失项总表

| 项目 | 当前状态 | 关闭所需真实材料 |
|---|---|---|
| A 身份/权限链 | 未完成核验 | A-01 及受控核验记录 |
| D27-01..14 | OPEN / PROPOSED；14 项 PARTIAL / NOT SIGNABLE | 14 份 A-02 逐项决定；逐字源文和依赖引用 |
| D27 item-level dependencies | NOT ESTABLISHED | A/T 逐边决定：前置 ID、边类型、理由、产物、验收、并行性 |
| T 技术责任 | 未见正式任命/接受证据 | T-01 |
| F16 bjw 技术条款 | OPEN / PENDING EVIDENCE | F16-TRD、SCH、READ 逐项本人决定 |
| Event / Projection / Host / Recovery / Taxonomy / SQLite adapter | 具名任命/接受未见完成 | 项目负责人任命 + 对应人员接受 |
| 独立 reviewer | NOT APPOINTED | R-01 任命、接受、能力和冲突披露 |
| 独立复核 | NOT PERFORMED | R-02 精确版本报告 |
| 正式技术批准 | NOT PROVIDED | TA-01 绑定同一冻结包 |
| 证据保管与完整性 | NOT VERIFIED | C-01、对象摘要、受控原件位置、custody chain |
| 冻结签署包 | NOT READY TO FREEZE | 完整 manifest、规范化规则、package digest、相同版本绑定 |
| 实施授权 | NOT GRANTED | 单独 IA-01；不得从其他门槛推定 |

## 10. 推荐收集顺序与停止条件

1. **先确定权力链**：A-01 核验决策人身份和权限；项目负责人补齐未分配的模块责任人。
2. **再确定技术责任**：T-01 任命并接受；确认每项 F16/D27 的实际责任域。
3. **逐项形成决定**：A 对 D27 逐项决定；适用的 T 提供技术论证；F16 模块责任人独立提交各自条款决定。
4. **完成依赖和源文**：补齐 D27 逐字源文、每项依赖边和边理由；没有源依据的依赖继续标记 NOT ESTABLISHED。
5. **冻结证据包**：C 登记来源、版本、摘要和保管链；形成完整 manifest 和 package digest。Git blob SHA 不能代替 package digest。
6. **任命独立复核人**：项目负责人任命 R；R 接受并披露冲突。
7. **独立复核**：R 对同一冻结版本出具 R-02；修订后对受影响内容重新复核。
8. **正式技术批准**：有权批准人基于同一包和复核报告提交 TA-01。
9. **单独考虑实施授权**：I 只能在前述门槛完成后另行签发 IA-01；未签发前保持实施禁止。

任一步骤出现身份/权限不明、证据冲突、版本漂移、未披露利益冲突、源材料缺失或敏感资料泄露，应停止该证据的验收并标记 PENDING 或 QUARANTINED，不得推进下游门槛。

## 11. 当前项目状态与本指南的效力边界

根据现有 F16/F17、D27 工作表和 PR #102 记录：
- PR #102 仍为 Open / Draft / Unmerged；
- D27-01..D27-14 仍为 OPEN / PROPOSED；
- D27 逐项签署材料尚未达到可签署状态；
- F16 技术条款审批仍待具名责任人提交；
- Event/Projection 等未分配责任域仍需项目负责人指定；
- 独立 reviewer 未任命，独立复核未执行；
- 正式技术批准未提供；
- TaskRevision 实施授权未授予；
- `execution_enabled=false`，所有 Executor 和 Production Credential Issuer 保持禁用。

本指南只规定真实证据如何提交和验收。它本身：
- 不任命任何人，不验证任何人的真实身份；
- 不代表任何人接受角色或批准条款；
- 不关闭任何 D27/F16 项；
- 不任命或请求 reviewer，不生成独立复核结果；
- 不形成 package digest 或证据 seal；
- 不授予代码、Schema、SQL、迁移、测试、部署、执行或生产凭据权限；
- 不改变 PR 的 Draft、Open、Unmerged 状态。

## 12. 关联资料

- `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md`
- `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`
- `docs/WP01-PR01-BJW-ROLE-ACCEPTANCE-AND-CLAUSE-APPROVAL-INTAKE.md`
- `docs/WP01-PR01-BJW-TECHNICAL-CLAUSE-APPROVAL-PACKAGE.md`
- `docs/WP01-PR01-C04-INDEPENDENT-REVIEW-APPOINTMENT-AND-JOINT-REVIEW-PACKAGE.md`
- `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-CLOSURE-WORKSHEET.md`（尤其 §35–45；模拟/模板，不是实际审批证据）
- `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-DEPENDENCY-DECISION-ADDENDUM.md`
- `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-IMPLEMENTATION-AUTHORIZATION-REQUEST.md`

---

**最终验收结论：本文件完成后，只表示证据提交规则已形成。所有真实责任人证据仍须由相应人员提交、归属核验并独立验收；在此之前，相关门槛继续保持未通过。**
