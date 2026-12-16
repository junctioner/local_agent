# WP01 / M2.10 编码启动与冻结基线

- 日期：2026-12-16
- 基线分支：`design/wp01-pr01-e-auth-08-authorization-schema-closure`
- 基线提交：`6ae0a7985b06ac95489bd6a28a7d31f18652b0e4`
- PR：#102（当前 Open / Draft / Unmerged）
- 决策状态：**DESIGN BASELINE FROZEN — CODING PREPARATION**
- 开发组织：单人开发；技术方案由项目技术负责人（本项目当前由 ChatGPT 协助确定）统一收敛
- 安全基线：`execution_enabled=false`；所有 Executor disabled；Production Credential Issuer disabled

## 1. 本次定稿决策

1. 当前已形成的领域契约、事件契约、C1 新数据库结构、迁移顺序、指纹字节语法及 LA-01 物理设计，统一作为编码输入冻结。
2. **不再以继续讨论表结构作为编码前置条件。** 不回到旧表结构，不做旧表兼容设计；采用 C1 新 lineage 和新表结构。
3. C1 ordinal 1、ordinal 2 和 LA-01 ordinal 3 的现有设计顺序固定。S001–S079 是 ordinal-2 的冻结语句目录，后续工作是按目录物化 SQL、Manifest、checksum、fixture 和验证器，不是重新设计表。
4. 只有发现可复现的阻断性矛盾（例如 FK 无法建立、SQLite 3.37.0 不支持、约束无法表达或验收向量不一致）才允许提出最小设计修订；不得因偏好或“还能优化”重开结构讨论。修订必须说明影响面并同步权威文档。
5. 单人开发，不设置独立审查员、模块负责人、逐模块实现授权或额外签字流程。以自动化测试、静态检查、跨文档一致性和可复现运行证据作为质量门禁。
6. 本决策只启动编码准备和无执行能力模块的实现；不代表开放真实 Executor、生产凭证、Token/Attempt 创建或进程启动。

## 2. 当前工程基线与剩余边界

| 项目 | 当前已知状态 | 对编码的影响 |
|---|---|---|
| Python | WP00 基线为 Python 3.12 | 作为 Host 开发与 CI 版本系列 |
| Node.js | WP00 基线为 Node 22 | Extension 测试与构建 |
| CI | WP00 E1-01–E1-13 已有 Ubuntu + Windows Server 2022 PASS 记录 | 可承载增量代码测试 |
| Windows 11 本机 smoke | E1-14 尚未取得目标机证据 | 不阻塞纯 Domain/Transport 单元开发；Windows 发布/安装验收前必须补齐 |
| SQLite | 目标运行时为精确 SQLite 3.37.0 | 所有 C1 DDL、PRAGMA、STRICT、Migration 与 fingerprint 验收必须用该版本 |
| 第三方依赖 | 当前基线以标准库为主 | 不为“工程化”而新增无必要依赖；新增依赖必须 pin 版本并锁定来源/哈希 |
| 开发环境 | Windows 原生工具链 | 不引入 Docker 或 WSL2 |

WP00 记录的 61 个 JS 测试、49 个 Python 测试及双平台 CI 通过属于既有基线证据；新分支仍须重新运行，不能把历史 PASS 当成本分支测试结果。

## 3. 编码顺序（确定执行）

### Stage 0 — 基线收口

- 将 PR #102 的设计文档作为当前设计输入；先解决该 PR 的合并冲突/基线同步，再从合并后的主线建立实现分支。
- 不再新增纯讨论型设计轮次；本文件及技术闭环队列作为开发交接入口。
- 将当前 C1 新结构作为唯一目标结构；旧 v1–v6 历史 lineage 不被改写，C1 采用独立 lineage。

### Stage 1 — WP01 共享契约（先做，不依赖新数据库）

按以下顺序实现，每个切片独立测试：

1. **PR01-A：Identifiers / Value Objects / Clock / IdGenerator**
   - 强类型 ID、Digest、UTC 时间、整数范围、deadline、Clock、SecureIdGenerator。
2. **PR01-B：Enums / States / ReasonCode Registry**
   - 枚举、状态转换、终态保护、ReasonCode 注册表与事件作用域校验。
3. **PR01-D：RFC 8785 Canonicalization / Digest**
   - 先实现生产 JCS 与 SHA-256 profile，固定向量；禁止将测试替身用于生产。
4. **PR01-C：Strict JSON / DTO / TaskRequestFactory**
   - 严格 JSON、重复键拒绝、不可变 DTO、Task Protocol 1.0 映射；注入已实现的生产 Canonicalizer。
5. 按现有 WP01 权威设计补齐剩余共享 Schema Registry、TaskRevision 精确读写及错误语义切片；不重新发明字段或错误码。

Stage 1 仅使用内存对象与临时测试资源，不依赖 C1 业务表，不修改现有 Host/Extension 生产路径，不产生执行副作用。

### Stage 2 — WP02 / C1 数据库工件物化（设计转实现，不重开结构）

依次交付：

1. ordinal-1 原始 SQL 文件、C1 Manifest、精确 checksum；
2. ordinal-2 原始 SQL 文件，按 S001–S079 固定顺序逐条物化，不使用 `executescript()`；
3. C1 lineage ledger、前置/后置谓词、user_version 镜像及失败/不确定 COMMIT 处理；
4. ordinal-1 pre / ordinal-2 post canonical fixture；
5. 独立 fingerprint oracle、依赖锁、全部中间字节流与 expected outputs；
6. 精确 SQLite 3.37.0 上执行 fresh DB、Migration、PRAGMA、STRICT、FK、trigger、quick_check、fingerprint 和故障路径验收。

这是一项受冻结设计约束的实现工件任务。任何 SQL 语句与冻结设计不一致时，先定位差异；只有确认设计本身不可执行才提交最小修订。

### Stage 3 — WP03 EventStore / UoW / Hash Chain / Projection

在 Stage 2 的 C1 ordinal-2 数据库验收通过后实现：

- EventStore append-only；
- Unit of Work 与事务协调；
- Hash Chain、事务组原子性、commit-uncertain reconciliation；
- Projection reducer 与重建/一致性检查；
- 与 LA-01 ordinal-3 observation sequence 的 FK/提交顺序契约。

### Stage 4 — Host 无执行能力业务闭环

按既有依赖顺序推进 WP04 → WP05 → WP06（只实现预览/状态/测试保护器，不启用生产 token）→ WP07 → WP08 → WP09 → WP10 → WP11。WP12 Executor 不在本次编码启动范围内。

## 4. 单人开发的质量门禁

每个切片完成时必须自动满足：

- 单元测试覆盖正常、边界、非法输入、故障分支；
- Contract/Schema 测试拒绝未知字段、未知版本和不匹配绑定；
- 数据库切片包含 fresh DB、迁移前后、FK、quick_check、精确 SQLite 版本；
- EventStore/UoW 切片包含并发、回滚、COMMIT 不确定及只读恢复分类；
- Windows 特定功能在 Windows runner 或目标机上验证；Linux PASS 不替代 Windows 证据；
- 日志不泄露 Token、密钥、任务正文、用户文件内容或敏感路径；
- 每个 PR 记录命令、退出码、测试数、提交 SHA 与未完成项；
- 不允许跳过、弱化或删除失败断言来获得绿色 CI。

不要求独立审查员或额外人工签字。自动化门禁失败时由开发者修复，不得将失败标记为通过。

## 5. 明确不在本轮开放的能力

- `execution_enabled=false`，所有 Executor `enabled=false`；
- Production Credential Issuer 保持 Disabled；
- 不签发或消费生产 Token，不创建真实 ExecutionAttempt；
- 不调用 CreateProcessW，不启动 Shell/PowerShell 或任意外部进程；
- 不自动发送 ChatGPT 草稿，不启用真实 git.status；
- 不访问或迁移用户真实数据库；所有迁移验收使用隔离 fixture / 临时数据库。

## 6. 编码启动结论

**可以开始 WP01 PR01-A 的代码实现准备；不再等待表结构继续讨论。** WP00 的 Windows 11 本机 smoke 是发布/目标机验收剩余项，不作为纯 Domain/Transport 单元切片的前置阻断。WP02 数据库写入实现必须按 Stage 2 物化冻结 C1 设计，并通过精确 SQLite 3.37.0 验收后才能被 WP03 及业务 Repository 使用。

本文件没有声称任何新代码、SQL、Manifest、fixture、数据库、测试或 SQLite 运行已经生成/执行；当前全局执行安全开关保持关闭。
