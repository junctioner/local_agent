# C05-F32 SQLite Migration Runner 初始化、执行与恢复技术设计

- 文档性质：WP01 / PR01 补充技术设计；仅设计，不代表实现或迁移已执行
- 目标：为 SQLite 数据库首次初始化、版本迁移、并发保护、失败恢复提供可直接拆分实现的契约
- 适用平台：Windows Native Host；Python 标准库 `sqlite3`
- 规范基线：`docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`、`docs/M2.10.7-WP02-SQLITE-CONNECTION-MIGRATION-AND-V6-DESIGN.md`、C05-F30、C05-F31
- 安全基线：不触碰用户活动数据库；不启用 executor；不创建真实 attempt；不改变 PR #102 状态

## 1. 设计结论

本设计沿用 M2.9.2 / M2.10.7 已确立的 SQLite 迁移原则，不另造第二套迁移机制：

1. 唯一生产数据库路径为 `%LOCALAPPDATA%\\CLEA\\state.sqlite3`。路径由 Host 解析，不接受 Task、Extension 或网页传入的数据库路径。
2. 数据库创建只发生在显式首次安装初始化入口。对已存在文件只能以 `mode=rw` 打开；打开失败绝不回退到创建空库。
3. Migration 由静态、封闭的 Registry 提供；不从数据库内容动态 import、eval 或执行任意 migration 代码。
4. migration version 连续递增且不可变；已发布 migration 的内容变化必须以新 version 表达。
5. 每个 migration version 使用一个独立 `BEGIN IMMEDIATE` 事务，按顺序逐条执行 SQL；不得用 `executescript()`。
6. schema DDL、数据变换、`schema_migrations` ledger row 和 `PRAGMA user_version` 更新处于同一事务；postcondition 全部通过后才提交。
7. 迁移入口由显式 bootstrap / maintenance 流程调用；普通 query、health check、ReadOnlyUnitOfWork 不运行迁移，也不创建数据库。
8. 并发迁移由 SQLite 写锁作为数据库层最终互斥；Host 实例协调可使用进程级维护互斥，但不能以它替代 SQLite 锁。
9. 对 commit outcome 不确定的情况，先关闭旧连接并重新读取 ledger/schema；不得盲目重放 migration。
10. 迁移前备份必须使用 SQLite Online Backup API；不得把 WAL 活动数据库的主文件单独复制，也不得删除 WAL/SHM 作为恢复手段。
11. 未知 schema、损坏文件、ledger 不连续、checksum 不匹配、数据库版本高于 Host 支持版本，全部 fail closed。
12. 迁移器不自动 downgrade、不自动覆盖数据库、不自动修复损坏数据。

## 2. 范围与非目标

### 2.1 范围

- 数据库路径解析、目录和文件准入；
- fresh database 与已知 legacy database 识别；
- Migration Registry / manifest / checksum；
- Migration Runner 的事务与锁协议；
- ledger、user_version、schema fingerprint 一致性；
- 备份、恢复、完整性检查；
- Host bootstrap 集成点、错误分类和测试矩阵。

### 2.2 非目标

- 不重新定义 M2.9.2 的目标物理 Schema 或 v1–v6 migration 内容；
- 不修改既有 migration SQL 或 schema_migrations 字段；
- 不设计 TaskRevision payload 规范化算法（见 C05-F31）；
- 不实现 Host、Repository、UnitOfWork 或 SQLite 代码；
- 不执行数据库迁移，不创建/复制/恢复用户数据库；
- 不在此阶段开放业务写入、进程执行或 executor。

## 3. 规范来源与冲突处理

### 3.1 已确定且必须继承的约束

| 主题 | 继承决策 |
|---|---|
| 数据库位置 | `%LOCALAPPDATA%\\CLEA\\state.sqlite3` |
| SQLite 最低版本 | 3.37.0 |
| 日志模式 | WAL；不支持时 fail closed，不静默降级 |
| 持久性 | `synchronous=FULL` |
| 外键 | 每连接 `foreign_keys=ON` 并核验 |
| 锁等待 | `busy_timeout=5000`，有界等待 |
| 写事务 | `BEGIN IMMEDIATE` |
| 迁移事务 | 每个 migration version 单独原子事务 |
| SQL 执行 | 逐条执行，不用 `executescript()` |
| ledger | M2.9.2 §4.2 既定六字段 |
| 版本镜像 | `PRAGMA user_version` 与 ledger 同事务更新 |
| 备份 | `sqlite3.Connection.backup()` Online Backup API |
| 完整性 | `quick_check` / `integrity_check`、`foreign_key_check`、fingerprint |
| 恢复 | 先隔离路径恢复与验证，不直接覆盖活动库 |

### 3.2 schema_migrations 固定结构

必须保持 M2.9.2 已定义的结构，不增加本设计专属字段：

```sql
CREATE TABLE schema_migrations (
    version             INTEGER PRIMARY KEY CHECK (version > 0),
    name                TEXT NOT NULL UNIQUE,
    checksum_sha256     TEXT NOT NULL CHECK (length(checksum_sha256) = 64),
    applied_at_utc      TEXT NOT NULL,
    execution_ms        INTEGER NOT NULL CHECK (execution_ms >= 0),
    source_schema       TEXT NOT NULL
) STRICT;
```

Registry 的依赖、迁移类别、前后置指纹等信息保留在随 Host 发布的 manifest 中；运行期观测结果保留在独立诊断结果对象或 backup manifest 中，不扩展 ledger。

### 3.3 版本差异的处理

M2.9.2 定义每个 migration 单独 `BEGIN IMMEDIATE`，M2.10.7 将维护锁与同一事务内更新 ledger/user_version 进一步明确。本设计据此确定：**以 SQLite 的 `BEGIN IMMEDIATE` 写锁作为单数据库迁移互斥协议**。不改用 `BEGIN EXCLUSIVE`，避免与既定写事务模式产生不必要分歧。

进程级 named mutex 不是数据库正确性的前提；如 Host 启动层已有同一数据库实例的维护互斥，可作为减少竞争的前置协调，但必须在实现前核实其命名、作用域、生命周期与现有 Host 单实例策略。不得在本设计中假定已有某个未证实的 mutex 实现。

## 4. 组件与职责

| 组件 | 唯一职责 | 明确禁止 |
|---|---|---|
| HostBootstrap | 选择启动模式、调用路径解析与 readiness 流程 | 不包含 SQL / migration 细节 |
| DatabasePathResolver | 解析唯一生产路径并执行路径准入 | 不创建数据库，不自动换路径 |
| DatabaseFileInspector | 区分不存在、有效 SQLite、损坏/非 SQLite、未知文件 | 不修复或覆盖文件 |
| ConnectionFactory | 按模式创建 SQLite 连接并配置 PRAGMA | 不执行 migration |
| MigrationRegistry | 返回静态有序 migration 定义 | 不从 DB 动态加载代码 |
| MigrationRunner | 校验状态、加锁、执行版本迁移 | 不处理业务 Repository |
| MigrationLedgerReader | 只读解析 ledger / user_version | 不修补不一致 |
| SchemaVerifier | 检查 schema fingerprint、对象和约束 | 不自动 DDL 修复 |
| BackupService | Online Backup、校验、manifest 和发布 | 不删除活动 DB sidecars |
| RestoreVerifier | 在隔离目标校验备份可恢复性 | 不直接切换活动数据库 |
| ReadinessGate | 汇总数据库可用性及允许的 Host 能力 | 不把异常折叠成空库 |

所有组件通过明确结果类型传递状态；Repository 不得直接调用 MigrationRunner。

## 5. 数据库路径与文件准入

### 5.1 路径解析

DatabasePathResolver 只从 Host 进程环境读取 LOCALAPPDATA，并构造：

```text
<LOCALAPPDATA>\\CLEA\\state.sqlite3
```

准入规则：

- LOCALAPPDATA 缺失、为空、无法规范化或不可访问：返回 `DATABASE_PATH_UNAVAILABLE`；
- 解析后必须位于预期用户本地应用数据根目录下；
- 拒绝 UNC / 网络共享、设备路径、相对路径、路径穿越和不受支持的可移动介质；
- 对根目录及数据库文件检查 Windows reparse point / symlink；检测到重解析点时拒绝继续，除非后续专门安全设计定义了可验证的允许策略；
- 不接受外部输入覆盖数据库路径；
- 不因 ACL 或目录创建失败而回退到当前工作目录、临时目录或另一个文件名。

### 5.2 目录创建

仅 `FIRST_INSTALL_INITIALIZATION` 模式可创建缺失的 CLEA 数据目录。创建前确认父目录属于当前用户 LOCALAPPDATA 路径；创建后应用最小可用 ACL 并重新检查路径属性。

正常启动、只读查询、health check 和 migration 对缺失目录的行为是返回 `DATABASE_NOT_FOUND` 或 `DATABASE_PATH_UNAVAILABLE`，不能擅自创建另一个数据库。

### 5.3 文件存在性状态机

| 文件状态 | 允许动作 | 禁止动作 |
|---|---|---|
| 文件不存在 + 显式首次初始化 | CREATE_NEW 初始化流程 | 普通启动自动建库 |
| 文件存在 + 有效且支持的 SQLite | mode=rw / mode=ro 按启动模式打开 | CREATE_NEW |
| 文件存在 + 非 SQLite 内容 | 拒绝，`DATABASE_FILE_TYPE_UNKNOWN` | 删除后重建 |
| 文件存在 + SQLite header 有效但损坏 | 拒绝，`DATABASE_CORRUPT` | 当作空库 |
| 文件存在 + 权限拒绝 | 拒绝，`DATABASE_ACCESS_DENIED` | 换目录或复制出新库 |
| 文件存在 + schema 未知/部分迁移 | 维护隔离，`SCHEMA_UNRECOGNIZED` | 猜测性迁移 |
| 文件存在 + 版本高于 Host | `SCHEMA_VERSION_NEWER` | 降级或清空 |

### 5.4 防止数据库分叉

DatabasePathResolver 输出一个不可变 DatabaseIdentity，至少包含规范化绝对路径、文件身份信息（在平台支持时使用 volume/file ID）和预期数据库用途。连接打开后再次核对文件身份，防止路径在检查与打开之间被替换。

所有 Host 子系统只能使用同一 DatabaseIdentity 对应的 ConnectionFactory；不得在模块内部自行拼接路径或使用默认 sqlite3 相对路径。

## 6. Migration Registry 与 manifest

### 6.1 Migration 定义

每个 MigrationDefinition 至少包含：

| 字段 | 类型 | 规则 |
|---|---|---|
| version | positive integer | 从 1 连续递增 |
| name | stable identifier | 全局唯一、稳定 |
| checksum_sha256 | 64 lowercase hex | 对确切发布内容计算 |
| source_schema | enum/string | 与既有设计的来源分类一致 |
| depends_on | version list | 只允许依赖更低且已定义版本 |
| migration_kind | enum | schema_only / data_transform / constraints |
| statements | ordered statement sequence | 固定顺序、逐条执行 |
| precondition_id | stable identifier | 指向代码内静态前置校验 |
| postcondition_id | stable identifier | 指向代码内静态后置校验 |
| target_fingerprint | stable identifier | 预期 schema fingerprint |

Manifest 是随 Host 发布的受信任静态资源。checksum 的输入必须有唯一字节表示，建议对 migration 文件原始 UTF-8 bytes 计算 SHA-256；换行符、编码或文件内容变化均视为变化。禁止先做未经规范化定义的换行转换再算摘要。

### 6.2 Registry 自检

Host 启动时对完整 Registry 做静态校验：

- version 唯一、连续、从已定义起点开始；
- name 唯一且符合固定标识符规则；
- checksum 格式正确；
- 依赖存在、无环且严格向前；
- statements 非空且顺序稳定；
- manifest 的 target fingerprint 与代码中的静态验证器绑定；
- 不存在同 version 多定义或同 name 多 version；
- 当前 Host 支持的最高版本明确。

任一失败返回 `MIGRATION_REGISTRY_INVALID`，不打开业务写入能力。

### 6.3 Migration 不可变

migration 一旦发布或可能已应用，就视为不可变。修正方式只能是增加新 version。即使某 migration 尚未在某一台机器应用，也不得通过原地改写已发布版本造成不同安装实例对同一 version 产生不同 schema。

### 6.4 Ledger 精确比对

LedgerReader 读取所有 migration rows，并执行以下校验：

1. version 从 1 到最高已应用版本连续，无缺口；
2. 每一行 version/name/checksum/source_schema 与 Registry 逐项一致；
3. 不存在数据库已应用但当前 Registry 不认识的版本；
4. 不存在同一版本 name 或 checksum 不符；
5. `PRAGMA user_version` 等于 ledger 最高版本（空库按初始化约定为 0）；
6. installation_metadata 中的 `schema_format_version`（若该版本已创建该 metadata）与最高迁移版本一致；
7. 已应用版本不能依赖尚未应用的版本。

分类错误码至少包括：

- `MIGRATION_LEDGER_MISSING`
- `MIGRATION_LEDGER_GAP`
- `MIGRATION_CHECKSUM_MISMATCH`
- `MIGRATION_NAME_MISMATCH`
- `MIGRATION_UNKNOWN_APPLIED_VERSION`
- `SCHEMA_VERSION_NEWER`
- `SCHEMA_VERSION_MIRROR_MISMATCH`
- `SCHEMA_FINGERPRINT_MISMATCH`

不得把 ledger 不一致自动修复为 manifest 值。

## 7. 启动模式与迁移准入

### 7.1 启动模式

| 模式 | DB 不存在 | 是否可迁移 | 是否可写业务数据 |
|---|---|---|---|
| FIRST_INSTALL_INITIALIZATION | 显式创建 | 建立初始 schema | 仅初始化事务 |
| NORMAL_HOST_START | 报错 | 仅经显式维护准入后可进入 Runner | migration 完成并 readiness 通过后 |
| READ_ONLY_QUERY | 报错 | 否 | 否 |
| HEALTH_CHECK | 报错 | 否 | 否 |
| MAINTENANCE_MIGRATION | 报错 | 是 | 仅 schema/data migration |
| RESTORE_VALIDATION | 使用隔离副本 | 否 | 不开放业务写入 |
| TEST_TEMP | 测试专用临时库 | 测试显式决定 | 仅测试范围 |

### 7.2 迁移准入条件

MigrationRunner 仅在以下条件全部满足时启动：

- 调用来自 HostBootstrap 的明确维护/初始化路径；
- DatabaseIdentity 已通过路径与文件准入；
- SQLite runtime 版本至少 3.37.0；
- ConnectionFactory 配置成功并核验必需 PRAGMA；
- Registry 自检通过；
- 当前 Host 未开放新业务写入，已有业务 UoW 已关闭；
- 当前数据库类型可识别为受支持的 fresh/legacy/schema version；
- 需要迁移时，迁移前备份策略满足当前 schema 的要求；
- 无法取得锁或任一条件不满足时，业务 readiness 保持关闭。

### 7.3 不在普通请求路径迁移

Native Messaging 请求处理、task_get、health_check、ReadOnlyUnitOfWork 和普通 Application service 均不得调用 MigrationRunner。应用发现 schema 版本落后时，只能返回 `MIGRATION_REQUIRED` / maintenance readiness，不得在请求处理中隐式升级。

## 8. 并发与锁协议

### 8.1 锁层次

1. 可选的 Host 进程级 maintenance mutex：减少同一用户会话中多个 Host 实例同时进入维护的竞争。
2. SQLite `BEGIN IMMEDIATE`：数据库层最终写锁，保证同一数据库只有一个 migration writer。
3. Migration 内部禁止启动第二连接执行 migration SQL；一个 migration connection 从 preflight 到 commit 负责该版本全部操作。

若已有 Host 单实例锁，应复用并记录它的实际命名与作用域；否则先依赖 SQLite 锁协议，不虚构已有 OS mutex。

### 8.2 有界锁等待

- 连接 busy timeout 固定为既有 5000 ms；
- 不实现无界轮询或无限重试；
- SQLite busy/locked 在 timeout 后映射为 `MIGRATION_LOCK_TIMEOUT`；
- 锁超时不修改 ledger、不部分创建 schema、不自动换 DB；
- 调用方可在稍后由显式维护入口重新尝试，但必须重新完整读取状态。

### 8.3 锁获取时序

```text
validate path + file identity
  -> validate SQLite runtime + Registry
  -> open existing migration connection
  -> configure and verify connection PRAGMAs
  -> read-only preflight snapshot
  -> obtain BEGIN IMMEDIATE
  -> re-read ledger/schema under write lock
  -> backup if required by migration policy
  -> apply one migration transaction
  -> verify postconditions
  -> COMMIT
  -> close migration connection
  -> open fresh application connection
  -> readiness verification
```

锁前读取仅用于判断和准备；**取得写锁后必须重新读取 ledger、user_version 和 schema 状态**，不能使用锁前快照作为执行依据。

### 8.4 WAL 约束

- 已有数据库的普通启动只核验 `journal_mode=wal`，不随意切换；
- 首次初始化可在受控初始化流程中设置 WAL 并核验返回值；
- Migration 不以切换 DELETE/WAL 来规避锁；
- checkpoint 由维护策略显式执行；checkpoint busy/失败须保留诊断结果，不删除 sidecar；
- 不把 WAL checkpoint 作为每个 migration 提交成功的替代条件；
- 不在活动连接仍持有快照时强制清理 WAL。

## 9. 单版本 Migration 执行协议

### 9.1 阶段 A：只读 Preflight

在不写入数据库的连接状态下检查：

- SQLite runtime 版本；
- DB 文件身份和可读性；
- `PRAGMA quick_check`（按维护策略可使用完整 `integrity_check`）；
- `PRAGMA foreign_key_check`；
- `sqlite_master` 对象清单与识别 fingerprint；
- ledger / user_version；
- Registry 完整性；
- source schema 是否为明确支持的路径；
- 备份目标目录可用性。

Preflight 失败不执行 DDL。未知或部分 legacy schema 必须拒绝，不能用 `CREATE TABLE IF NOT EXISTS` 掩盖差异。

### 9.2 阶段 B：每版本原子执行

对待应用的每个 version：

1. `BEGIN IMMEDIATE`；
2. 在锁内重新读取 ledger、user_version、schema fingerprint；
3. 确认当前最高版本恰为目标 version - 1；
4. 执行该版本 precondition；
5. 按 Registry 顺序逐条执行 statements；
6. 执行该版本 postcondition；
7. 核对必需 table/index/trigger/column/constraint；
8. 计算/核对目标 schema fingerprint；
9. 插入该版本 `schema_migrations` row；
10. 设置 `PRAGMA user_version = N`；
11. 在同一事务内更新已存在且该版本规范要求维护的 `installation_metadata.schema_format_version`；
12. 再次读取 ledger 和 user_version，核验一致；
13. `COMMIT`。

任何步骤失败，执行 `ROLLBACK` 并返回明确失败结果。迁移器不能先提交 DDL 再补写 ledger，也不能先登记 ledger 再异步执行 DDL。

### 9.3 多版本升级

若数据库从 v2 升级到 v6，必须依次执行 v3、v4、v5、v6，每个版本单独提交。不得把多个版本拼成一个大事务；这样既保留既定迁移边界，也能在每个已提交版本后可靠重启。

每个版本提交后，重新打开/读取 schema 状态并验证下一个版本的前置条件。若 v4 失败，数据库应停留在完整 v3 状态，而不是出现 v3.5 部分结构。

### 9.4 SQL 执行边界

- Migration statements 是静态受信任 SQL；
- 使用单条 `Connection.execute(statement, parameters)`；
- 参数只用于值，不用于动态 SQL 标识符；
- 禁止 `executescript()`；
- 禁止从用户数据拼接 SQL；
- 禁止 migration 执行任意 Python callback 或 subprocess；
- 如需数据变换，使用明确、可测试、静态注册的 migration function，并且必须在同一 SQLite transaction/connection 中完成；
- migration callback 不得自行 commit、rollback 或打开第二个写连接。

SQLite PRAGMA 对事务有特殊限制。凡需修改 journal_mode 等不能在事务内完成的操作，只能作为明确初始化阶段单独处理，并在进入 migration transaction 前核验；不得把非事务 PRAGMA 假装成受 DDL rollback 保护。

### 9.5 Fresh 与 Legacy 初始化

- Fresh DB：仅首次安装入口使用 CREATE_NEW；建立基础 migration ledger 所需的最小结构后，按 Registry 顺序执行正式 migration。
- Legacy DB：必须完整匹配 M2.9.2 定义的旧 TaskStore fingerprint；按既定 v1 rename / v2 import 顺序执行；保留旧数据与迁移前备份。
- Partial/unknown DB：拒绝自动升级。
- Migration ledger 不存在但数据库非空：只有精确匹配已支持 legacy fingerprint 才可迁移；否则拒绝。
- 已存在 ledger 但缺失部分对象：判定为损坏/不一致，不当作 fresh DB。

## 10. 事务提交不确定性与恢复状态

### 10.1 失败分类

| 故障 | 处理 |
|---|---|
| preflight 失败 | 不开始事务，保持维护/只读 |
| BEGIN busy timeout | 返回锁超时，不执行 SQL |
| DDL / data transform 错误 | 当前版本 rollback |
| constraint / FK 失败 | rollback，报告脱敏对象标识 |
| disk full / IO error | 尝试 rollback/关闭；标记状态待重读 |
| process termination before commit | 重启后按 ledger + schema 重新判定 |
| process termination during commit | 视为 commit outcome unknown |
| COMMIT 返回异常 | 不假设 rollback 成功，也不立即重放 |
| checksum mismatch | fail closed，不修改 migration 内容或 ledger |
| integrity failure | 隔离，不自动修复 |

### 10.2 CommitOutcomeUnknown 处理

若 COMMIT 返回错误、进程在提交窗口终止或无法确认事务结果：

1. 不复用旧连接继续写入；
2. 尽力关闭旧连接；若进程已终止，由下次启动重新打开；
3. 以新连接读取 ledger、user_version 和 schema fingerprint；
4. 若目标 version 的 ledger row、checksum、user_version 和 postcondition 全部一致，判定该 migration 已完整提交；
5. 若目标 version row 不存在，且数据库完整匹配上一个版本 fingerprint，判定该版本未提交，可由显式维护流程重新尝试；
6. 若 ledger、user_version、DDL 状态互相矛盾，进入 `RECOVERY_REQUIRED`，不自动重放；
7. 若无法读取数据库或 integrity check 失败，保持隔离并要求从已验证备份恢复。

不得只依据 ledger row 单一证据判断提交成功；必须联合 schema fingerprint 与 user_version 核对。

### 10.3 SQLite 事务 DDL 边界

SQLite 大部分常规 DDL 支持事务回滚，但部分 PRAGMA、VACUUM、journal mode 操作具有独立事务限制。Migration Registry 必须标记并禁止在 migration transaction 中出现不允许的语句。所有 migration 的事务兼容性在静态校验和集成测试中验证。

### 10.4 Sidecar 安全

- 不手动删除 `-wal` 或 `-shm`；
- 不在数据库连接仍打开时复制/移动活动数据库文件；
- 不以主文件大小或 mtime 判断事务是否提交；
- 不把 WAL 文件缺失作为自动重建依据；
- 数据库关闭、checkpoint、备份与恢复遵循 SQLite API 的一致性边界。

## 11. 备份与恢复协议

### 11.1 迁移前备份

对有数据的现有数据库，在应用 migration 前创建一致性备份：

1. 由 BackupService 使用 SQLite Online Backup API 从源连接复制到独立临时目标；
2. 完成后关闭目标连接；
3. 对备份执行 `PRAGMA integrity_check`、`PRAGMA foreign_key_check`；
4. 核对备份的 ledger、user_version 和 schema fingerprint；
5. 计算备份文件 SHA-256；
6. 写出 backup manifest；
7. 通过同目录原子 rename 发布为正式备份文件；
8. 只有备份校验成功，MigrationRunner 才可继续。

对于空的全新数据库，不需要先备份空文件；初始化失败时保留明确的初始化错误，不通过覆盖或重建来掩盖。

### 11.2 Backup manifest

manifest 至少记录：

- backup_id；
- created_at_utc；
- source_database_identity（脱敏路径/文件身份摘要）；
- source_schema_version；
- source_schema_fingerprint；
- sqlite_version；
- page_count；
- backup_file_size；
- backup_sha256；
- integrity_check_result；
- foreign_key_check_result；
- audit_chain_verification_result（EventStore/HashChainVerifier 未实现时必须为 `not_available`）；
- backup_format_version。

Manifest 不保存 TaskRevision payload、token secret 或其他业务正文。

### 11.3 恢复验证

恢复只能先写入隔离目录：

1. 校验 manifest 格式和 backup SHA-256；
2. 以只读连接打开隔离副本；
3. 执行完整 `integrity_check` 与 `foreign_key_check`；
4. 核对 ledger / user_version / Registry checksum；
5. 核对 schema fingerprint；
6. 对已实现的 EventStore 执行 event hash chain、transaction group 和 projection consistency 核验；
7. 尚未实现的检查项标记 `not_available`，不得伪报 PASS；
8. 生成 RestoreValidationResult。

本设计不自动将隔离副本切换为活动数据库。切换必须是独立的、明确授权的维护动作，并保留原活动库及恢复副本。

### 11.4 备份保留

BackupService 只负责创建、验证与列举备份。保留期限、轮转和删除策略需由独立数据保留设计确定；本 Migration Runner 不自行删除历史备份。

## 12. Schema 健康检查与 Readiness

### 12.1 SchemaVerifier

只读验证以下项目：

- `PRAGMA integrity_check`（一般启动可用 quick_check，维护验收用完整 integrity_check）；
- `PRAGMA foreign_key_check`；
- ledger 连续性、name/checksum/source_schema；
- user_version 与 ledger 最高版本一致；
- 当前 Host 支持版本与 DB 版本关系；
- 必需表、列、索引、触发器存在；
- 对象 SQL 与预期 schema fingerprint 一致；
- `installation_metadata.schema_format_version` 与迁移状态一致（该 metadata 存在时）；
- EventStore 完成后纳入 hash chain / transaction group / projection 检查。

不得仅通过 `sqlite_master` 中对象名称存在就认为 schema 正确；至少核对对象定义或由 Registry 管理的 fingerprint。

### 12.2 Readiness 状态

建议返回以下稳定状态：

- `READY`：schema 与 Host 兼容，连接 PRAGMA 正确；
- `MIGRATION_REQUIRED`：已知旧版本，需显式维护迁移；
- `MAINTENANCE_REQUIRED`：锁超时、维护未完成或待恢复；
- `READ_ONLY_DEGRADED`：只允许安全只读诊断；
- `RECOVERY_REQUIRED`：提交结果或数据一致性无法确认；
- `BLOCKED`：路径、文件、Registry、版本或完整性不可信。

ReadinessGate 不得把以上状态转换成“空任务列表”或普通成功响应。业务写入只在 READY 且应用连接重新初始化成功后开放。

## 13. 错误模型与诊断信息

错误结果应包含：

- stable error_code；
- stage（path / open / registry / preflight / lock / apply / postflight / commit / backup / restore / readiness）；
- migration_version（如适用）；
- retryable（仅表示可由上层显式重试，不代表自动重试）；
- recovery_required；
- safe diagnostic context。

诊断不得包含 payload 正文、token、个人文件内容或 SQL 参数值。推荐错误码：

| 错误码 | 含义 | 默认动作 |
|---|---|---|
| DATABASE_PATH_UNAVAILABLE | 唯一路径无法解析/准入 | BLOCKED |
| DATABASE_NOT_FOUND | 非首次初始化模式下数据库不存在 | BLOCKED |
| DATABASE_FILE_TYPE_UNKNOWN | 文件不是受支持 SQLite | BLOCKED |
| DATABASE_CORRUPT | SQLite 完整性失败 | RECOVERY_REQUIRED |
| DATABASE_ACCESS_DENIED | 文件/目录访问拒绝 | BLOCKED |
| SQLITE_VERSION_UNSUPPORTED | SQLite 低于 3.37.0 | BLOCKED |
| MIGRATION_REGISTRY_INVALID | Registry 自检失败 | BLOCKED |
| MIGRATION_LOCK_TIMEOUT | 5 秒锁等待超时 | MAINTENANCE_REQUIRED |
| MIGRATION_CHECKSUM_MISMATCH | 已应用迁移摘要不一致 | BLOCKED |
| MIGRATION_LEDGER_GAP | ledger 版本缺口 | RECOVERY_REQUIRED |
| SCHEMA_UNRECOGNIZED | 非已知 fresh/legacy/schema | RECOVERY_REQUIRED |
| SCHEMA_VERSION_NEWER | DB 高于 Host 支持版本 | BLOCKED |
| SCHEMA_VERSION_MIRROR_MISMATCH | ledger/user_version 不一致 | RECOVERY_REQUIRED |
| MIGRATION_PRECONDITION_FAILED | 迁移前置条件不成立 | MAINTENANCE_REQUIRED |
| MIGRATION_POSTCONDITION_FAILED | DDL 后结构不符 | rollback / RECOVERY_REQUIRED |
| MIGRATION_COMMIT_UNKNOWN | 提交结果无法立即确定 | RECOVERY_REQUIRED |
| BACKUP_VALIDATION_FAILED | 备份不能证明可恢复 | BLOCKED |
| RESTORE_VALIDATION_FAILED | 隔离恢复副本验证失败 | RECOVERY_REQUIRED |

## 14. 测试设计矩阵

以下为测试设计，不代表测试已编写或执行。全部测试使用隔离临时数据库或专用 fixture，禁止连接用户 LOCALAPPDATA 生产数据库。

| ID | 场景 | 预期结果 |
|---|---|---|
| MIG-001 | 显式 fresh initialization | 建库并按顺序执行初始 migrations |
| MIG-002 | 普通启动时 DB 不存在 | DATABASE_NOT_FOUND，不创建文件 |
| MIG-003 | 只读查询时 DB 不存在 | 失败，不创建目录/数据库 |
| MIG-004 | 非 SQLite 文件占用目标路径 | FILE_TYPE_UNKNOWN，不覆盖 |
| MIG-005 | 损坏 SQLite 文件 | CORRUPT，不重建 |
| MIG-006 | LOCALAPPDATA 缺失/路径不可用 | PATH_UNAVAILABLE |
| MIG-007 | reparse point / symlink | 拒绝准入 |
| MIG-008 | 路径穿越或 UNC 路径注入 | 拒绝；外部路径不能覆盖默认路径 |
| MIG-009 | Registry version 重复/缺失/依赖环 | REGISTRY_INVALID |
| MIG-010 | migration bytes 改变导致 checksum mismatch | 拒绝启动写入 |
| MIG-011 | ledger 中间缺少 version | LEDGER_GAP |
| MIG-012 | ledger name/source_schema 与 Registry 不同 | 拒绝迁移 |
| MIG-013 | ledger 存在未知更高版本 | SCHEMA_VERSION_NEWER / UNKNOWN_APPLIED |
| MIG-014 | user_version 与 ledger 不一致 | MIRROR_MISMATCH |
| MIG-015 | 已知完整 legacy TaskStore | 走指定 legacy 路径，数据摘要一致 |
| MIG-016 | partial legacy / 未知 trigger | SCHEMA_UNRECOGNIZED |
| MIG-017 | 单 migration DDL 中途注入异常 | 当前 version DDL 与 ledger 全部 rollback |
| MIG-018 | vN 成功、vN+1 失败 | DB 停留在完整 vN |
| MIG-019 | 两个 Runner 同时进入 | 只有一个持有写锁；另一个有界等待或 timeout |
| MIG-020 | 锁持有超过 busy_timeout | MIGRATION_LOCK_TIMEOUT，无部分写入 |
| MIG-021 | 普通业务写事务竞争迁移 | 按 SQLite 锁协议串行化；不破坏事务 |
| MIG-022 | `executescript()` 被调用 | 静态/单元测试阻止 |
| MIG-023 | migration callback 尝试第二写连接 | 测试失败，违反单连接契约 |
| MIG-024 | disk full / SQLITE_FULL | 不报告成功；状态重读后确定是否恢复 |
| MIG-025 | SQLITE_IOERR | 不盲目重试；进入状态核对 |
| MIG-026 | commit 前终止进程 | 重启后仍为旧完整版本 |
| MIG-027 | commit 后终止进程 | 重启后识别新完整版本 |
| MIG-028 | commit 窗口结果未知 | 联合 ledger、user_version、fingerprint 判定；矛盾则隔离 |
| MIG-029 | WAL 活动期间 Online Backup | 备份一致且完整性通过 |
| MIG-030 | 仅复制主 DB 文件作为备份 | 测试/代码审查拒绝该路径 |
| MIG-031 | backup digest 被篡改 | RestoreVerifier 拒绝 |
| MIG-032 | restore 到隔离路径 | 验证通过但不自动切换活动 DB |
| MIG-033 | foreign key violation | pre/postflight 失败 |
| MIG-034 | trigger/index SQL 被篡改 | fingerprint mismatch |
| MIG-035 | WAL 不可用 | 不静默切换 journal mode |
| MIG-036 | checkpoint busy | 保留诊断，不删除 sidecars |
| MIG-037 | SQLite < 3.37.0 | 拒绝写入初始化/迁移 |
| MIG-038 | ReadOnlyUnitOfWork 尝试 DDL/DML | query_only 拒绝 |
| MIG-039 | schema_migrations 缺失但 DB 非空 | 仅精确 legacy fingerprint 可继续 |
| MIG-040 | schema 已知但 Host 版本落后/超前 | 落后走显式迁移；超前 fail closed |

### 14.1 测试断言

每个故障注入测试至少核对：

- 数据库文件未被意外替换；
- migration 前后 ledger 行数与 version；
- user_version；
- schema fingerprint；
- 目标 migration 的 DDL 是否完整存在或完全不存在；
- 外键检查；
- 不存在“ledger 已写但 DDL 未提交”或“DDL 已提交但 ledger 缺失”；
- 错误码与 Readiness 状态一致；
- 无业务 task/revision/result/event 被意外创建、覆盖或删除。

## 15. 实现模块映射与建议顺序

本节只给出实现拆分，不代表授权或启动实现。

| 顺序 | 模块 | 主要接口/产物 | 依赖 |
|---|---|---|---|
| 1 | database_path.py | DatabaseIdentity、resolve_and_validate() | HostBootstrap |
| 2 | database_file_inspector.py | inspect_existing_file() | path |
| 3 | connection_factory.py | create_new / open_rw_existing / open_ro / open_migration | path |
| 4 | migration_registry.py | MigrationDefinition、validate_registry() | static manifest |
| 5 | migration_ledger.py | read_ledger_state() | connection |
| 6 | schema_verifier.py | verify_preconditions/postconditions/fingerprint | registry + connection |
| 7 | backup_service.py | create_online_backup(), validate_backup() | connection |
| 8 | migration_runner.py | migrate_to(target_version) | 1–7 |
| 9 | readiness.py | ReadinessResult | verifier + bootstrap |
| 10 | tests/sqlite/* | fixtures / fault injection / concurrency | all |

推荐先实现路径准入、ConnectionFactory 和 Registry 的纯单元测试，再实现 Runner；备份与恢复必须在引入真实 legacy migration 前完成可验证测试。不要在 Runner 中直接塞入 Host 业务启动逻辑。

## 16. 与 C05-F30 / C05-F31 的接口关系

- C05-F30 定义 TaskRevision exact-read 与 ReadOnlyUnitOfWork；本设计保证只读 UoW 不运行迁移，迁移完成后由 HostBootstrap 创建新的应用连接。
- C05-F31 定义 TaskRecord / immutable TaskRevision 的持久化与 intake；本设计只负责提供已验证的 schema 和 migration readiness，不改变 TaskRevision 写入语义。
- migration 执行时不允许已有业务 UoW 跨越 schema 版本切换；所有应用连接在 migration 前关闭，migration 完成后重新创建。
- schema 版本未 READY 时，不得开放 TaskRevision intake 或 exact-read adapter 的正常服务路径；只允许受限诊断。

## 17. 设计完成条件

- [x] 明确复用 M2.9.2 / M2.10.7 的 SQLite 迁移约束；
- [x] 明确路径准入、首次建库和禁止静默分叉；
- [x] 明确静态 Registry、不可变 migration 和 ledger 校验；
- [x] 明确 `BEGIN IMMEDIATE`、每版本事务与逐条 SQL 执行；
- [x] 明确 ledger、user_version、DDL 同事务；
- [x] 明确 commit uncertainty 的重读判定；
- [x] 明确 WAL、Online Backup、隔离恢复和 sidecar 安全；
- [x] 明确 ReadOnly / health check 不触发迁移；
- [x] 提供错误模型、40 项测试设计和模块拆分；
- [ ] 代码实现；
- [ ] 自动化测试编写与执行；
- [ ] Windows CI / 故障注入验收；
- [ ] WP02 实施授权与后续阶段门禁。

## 18. 本文状态声明

本文是技术设计补充，不是 Migration Runner 实现报告。本文没有创建或修改任何数据库、migration SQL、运行时代码、CI 配置、用户数据或 PR #102。测试矩阵是待实现测试设计，不代表测试通过。所有 executor 继续保持 disabled，`execution_enabled=false`。
