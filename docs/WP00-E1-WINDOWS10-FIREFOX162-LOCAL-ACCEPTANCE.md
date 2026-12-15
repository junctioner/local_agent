# WP00 E1 Windows 10 / Firefox 162.0 本机验收记录

- 记录日期：2026-12-11
- 仓库：`junctioner/local_agent`
- 验收提交：`b637e2e656487081e7bc069b7d9317a85cc7efed`
- 分支：`main`
- 目标环境：Windows 10 Enterprise 22H2 x64，OS Build 19045（用户此前提供）
- Firefox：162.0（用户此前提供）
- 证据来源：用户在本对话提供的命令输出与明确验收反馈；未由远程工具独立执行本机检查。

## 1. 本机自动化回归结果

用户在验收提交 `b637e2e656487081e7bc069b7d9317a85cc7efed` 上报告：

| 检查 | 结果 |
|---|---|
| Git | 2.43.0.windows.1 |
| Node.js | v22.22.1 |
| Python | 3.10.1 |
| JavaScript syntax | 通过（用户报告执行命令） |
| JavaScript tests | 61 tests，61 pass，0 fail |
| Python compileall | 通过（用户报告执行命令） |
| Python unittest | 49 tests，OK |
| Extension build | 成功，生成 `dist` |

构建元数据：

- version：`0.1.0`
- branch：`main`
- commit：`b637e2e65648`
- builtAt：`2026-12-10T22:48:57.998Z`

测试和构建结果为用户提供的本机执行证据，不应描述为本文件创建时由 GitHub Actions 重新执行的结果。

## 2. Firefox 162.0 本机验收

用户明确报告以下检查全部通过：

| 检查项 | 结果 |
|---|---|
| 扩展临时加载 | PASS |
| Sidebar 打开 | PASS |
| 普通响应观察 | PASS |
| 完整响应显示 | PASS |
| 页面刷新后正常 | PASS |
| 未触发本机命令 | CONFIRMED |
| 未自动发送 | CONFIRMED |
| Executor 仍关闭 | CONFIRMED |

异常信息：用户未报告异常（留空）。

本次 Firefox 验收对应构建 Commit：`b637e2e65648`。

## 3. 验收结论

**Windows 10 Enterprise 22H2 / Firefox 162.0 本机扩展冒烟验收：PASS（基于用户报告证据）。**

**WP00 E1 总体状态：仍为 BLOCKED / NOT CLOSED。**

未完成项：
- 项目基线 Python 3.12 的本机验证。用户已选择暂时使用 Python 3.10 排查，不安装 Python 3.12；不得因此修改 `.python-version` 或 CI 基线。
- 若 WP00 E1 其他工程门禁仍有未完成证据，继续按既定退出条件处理。

Windows ESU / 操作系统安全维护覆盖状态继续作为生产启用前的独立安全门禁；其状态可保持 UNKNOWN，不阻止 WP00 E1 工程验收推进。

## 4. 安全边界

本次验收仅涉及扩展临时加载、页面响应观察、自动化测试与构建。用户确认未触发本机命令、未自动发送、Executor 仍关闭。

继续保持：
- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- 所有 Executor disabled
- Production Credential Issuer Disabled
- 不创建生产 Token / Attempt / Idempotency
- 不安装 Native Host 或 Git Runtime
- 不修改 Registry / ACL / DPAPI
- 不将本次验收解释为生产执行授权或正式发布批准

## 5. 记录限制

本记录忠实归档用户提供的执行结果。没有附加截图、Firefox 控制台日志或机器自动采集的证明文件；不将未提供的证据描述为已采集。Python 3.10 的通过结果不替代 Python 3.12 项目基线验证。

## 6. 2026-12-15 只读环境证据补充（部分输出）

用户于 2026-12-15 20:16:01 +08:00 执行 `scripts/collect_wp00_windows10_evidence.ps1` 并提供了以下输出：

| 字段 | 实测值 |
|---|---|
| ProductName | Windows 10 Enterprise |
| EditionID | Enterprise |
| DisplayVersion | 22H2 |
| InstallationType | Client |
| OS Version | 10.0.19045 |
| CurrentBuild / UBR | 19045 / 6456 |
| FullBuild | 19045.6456 |
| Architecture | 64-bit |
| Latest listed HotFix | KB5126256，Security Update，2026-09-12 |

该输出进一步确认目标环境为 Windows 10 Enterprise 22H2 x64 Client，Build 19045.6456。该证据不是 Windows 11 或 Windows Server 验收证据。

用户本次提供的输出在 HotFix 列表后结束；ESU licensing query、工具版本、Firefox 文件版本及仓库 HEAD/工作区状态未包含在本次可见证据中，因此均记为 NOT PROVIDED / NOT VERIFIED，不作推断。HotFix 列表本身不能证明 ESU enrollment，也不能证明 LTSC servicing channel。

本次只读环境采集不等于 Python 3.12 本机测试，不改变此前 Python 3.10.1 的历史记录，也不关闭 WP00 E1-14。WP00 E1 总体仍为 BLOCKED / NOT CLOSED，直到规定的本机基线和其他退出证据齐备。


## 7. 2026-12-15 只读环境证据补充（完整输出）

用户补充了同一次 `scripts/collect_wp00_windows10_evidence.ps1` 采集的 ESU、工具版本、Firefox 和仓库状态输出。以下内容均为用户提供的本机只读采集结果；远程未独立访问该 Windows 主机。

### 7.1 ESU 授权查询

采集输出列出的 Client ESU Year 1–6（KMSCLIENT / MAK）以及 Client-IoT-ESU-Year 1–6（KMSCLIENT / MAK）授权项，其 `LicenseStatus` 均为 `0 (Unlicensed)`，`GracePeriodRemaining` 均为 `0`。

结论仅限于本次查询列出的授权项：**未发现处于 Licensed 或 Grace 状态的 ESU add-on 项**。此查询结果不单独证明组织是否存在其他授权或服务安排，也不用于推断 Windows servicing channel。LTSC / General Availability 仍须依据已授权 Windows 版本/渠道文件或组织记录确认；不得仅由 Build 19045 推断。

### 7.2 工具与运行时版本

| 检查项 | 本机采集值 |
|---|---|
| Git | 2.43.0.windows.1 |
| Node.js | v22.22.1 |
| 默认 Python | 3.10.1，`C:\\Python310\\python.exe` |
| Python 3.12（py launcher） | 3.12.7，`D:\\Develop\\Python312\\python.exe` |
| Python 3.10（py launcher） | 3.10.1 |
| Python Launcher 其他安装 | 3.6、2.7、Astral/CPython 3.11.15 |
| Firefox ProductVersion / FileVersion | 162.0 / 162.0 |

因此，**Python 3.12.7 已安装并可由 `py -3.12` 定位**。这只是环境存在性证据，不代表已经运行项目 Python 3.12 编译、单元测试或 WP00 本机验收；这些测试仍须有实际执行输出。

### 7.3 仓库状态快照

| 字段 | 采集值 |
|---|---|
| HEAD | `bb82c7eca69165deff7ad23d67133ff009fba7be` |
| 未跟踪路径 | `artifacts/` |
| 未跟踪文件 | `docs/design/clea-v1/database/v0000.sql` |
| `.python-version` | `3.12` |
| `.node-version` | `22` |

上述是采集时的本机工作区快照，不是远程分支当前 HEAD 的独立证明。两个未跟踪路径未包含在该 HEAD 提交中；特别是 `v0000.sql` 不得视为已提交、已审查或已通过迁移验证的正式交付物。不得自动删除、覆盖或提交这些本机未跟踪内容。

### 7.4 WP00 状态更新

- Windows 10 Enterprise 22H2 x64 Client / Build 19045.6456：环境身份已确认。
- Git、Node、Python 3.12.7、Firefox 162.0：版本存在性已确认。
- ESU 查询列出的授权项：全部 Unlicensed；生产安全维护覆盖仍为独立风险/启用门禁，需结合正式授权与服务记录确认。
- LTSC / General Availability servicing channel：**NOT VERIFIED**。
- Python 3.12.7 本机项目测试：**NOT RUN / NOT VERIFIED**。
- 仓库未跟踪内容：已记录，未修改。
- WP00 E1 总体状态：**仍为 BLOCKED / NOT CLOSED**；本次采集不构成 Python 3.12 测试、完整 E1-14 证据或生产执行授权。

安全约束继续保持：`execution_enabled=false`；所有 Executors disabled；Production Credential Issuer disabled。


## 8. 2026-12-15 Python 3.12.7 本机测试结果（用户提供日志）

### 8.1 执行环境与构建

- Python：CPython 3.12.7（`py -3.12`）
- Git：2.43.0.windows.1
- Node.js：v22.22.1
- Firefox：162.0（沿用本次环境采集记录）
- 构建元数据：
  - version：`0.1.0`
  - branch：`design/clea-v1-b01-ddl`
  - commit：`bb82c7eca691`
  - builtAt：`2026-12-15T12:21:12.146Z`

用户提供的执行日志显示扩展构建成功，生成 `dist`。`node --check extension/background.js` 与 `py -3.12 -m compileall -q host tests` 未产生错误输出，且后续命令继续执行；原始粘贴未单独保留这两条命令的退出码，因此只记录为“无错误输出”，不扩大为独立验收证明。

### 8.2 测试汇总

| 检查 | 结果 |
|---|---|
| Python unittest | **FAIL** — 538 tests，9 failures，11 errors，1 skipped |
| Node.js tests | **PASS** — 62 tests，62 pass，0 fail |
| Extension build | **PASS** — `dist` 已生成 |
| JavaScript syntax check | 无错误输出；未单独提供退出码 |
| Python compileall | 无错误输出；未单独提供退出码 |

### 8.3 Python 失败分类

**A. SQLite runtime 与精确版本基线不符**

本机 Python 3.12.7 的 sqlite3 runtime 报告为 `3.45.3`，而以下三个测试要求精确的 `3.37.0`，因此失败：

- `test_wp02_evidence_recovery_fk_sqlite3370.WP02EvidenceRecoveryForeignKey3370Tests.test_runtime_is_exact_sqlite_3370`
- `test_wp02_v1_child_v4_parent_sqlite3370.AuditEventCompositeParentKeySQLite3370Tests.test_runtime_is_exact_sqlite_3370`
- `test_wp02_v1_child_v4_parent_sqlite3370.V1ChildV4ParentSQLite3370Tests.test_runtime_is_exact_sqlite_3370`

**B. Windows staging / publisher 测试遭到父目录 ACL 拒绝**

多项测试在 `C:\\Users\\thinkpad` 的父目录链检查处失败。拒绝信息指出该目录向 SID `S-1-5-21-4239325341-2686079218-537513558-1001` 授予 mask `0x001F01FF`、ACE flags `0x03`；当前实现未将该 SID 识别为受信主体，故 fail closed。由此导致 native staging 与 publisher 测试在 staging 创建阶段中止，不能视为原生重命名、发布竞争或崩溃边界行为已通过或已被完整测试。

受该 ACL 阻断的错误/失败涉及：
- `test_windows_native_staging.py` 中的 staging DACL、file rename no-replace、身份重验证、reparse substitution、Unicode destination 等测试；
- `test_windows_wp02_staged_publisher.py` 中的发布、目标竞争、sidecar 拒绝及 process crash boundary 测试。

当前证据只确认了拒绝路径与 SID/mask/flags；尚未独立确认该 SID 是否为当前进程用户、目录 owner 或其他账户，也未确认 ACL 的来源。不得通过放宽生产 ACL 检查来让测试通过。后续应先只读采集当前进程用户 SID、`C:\\Users\\thinkpad` owner/DACL 与临时目录路径，确认身份映射，再决定测试夹具应使用独立受保护目录还是修正身份识别逻辑。

**C. Fresh Init 并发测试屏障超时**

`test_fi_14_concurrent_fresh_init_allows_exactly_one_initializer` 出现 `threading.BrokenBarrierError`（10 秒 barrier timeout）。该失败需要单独定位；不能归入 SQLite 版本不匹配或 Windows native ACL 问题，也不能据此认定并发初始化实现正确或错误。

### 8.4 验收结论与边界

- Python 3.12.7 本机环境存在性：**CONFIRMED**。
- Python 3.12.7 全量单元测试：**FAIL**，不得标记为本机基线通过。
- Node.js 62 项测试：**PASS**。
- 扩展构建：**PASS**。
- Windows native staging / publisher 本机验收：**BLOCKED**，当前测试运行受父目录 ACL 检查阻断。
- 精确 SQLite 3.37.0 本机运行时：**NOT SATISFIED**；本机实际为 3.45.3。CI 上已验证的精确 SQLite 3.37.0 结果仍是独立证据，不能替代本机运行时。
- WP00 E1 总体状态：**BLOCKED / NOT CLOSED**。

本次仅归档用户提供的本机日志，不更改源代码、不放宽安全策略、不更改 `.python-version`、不安装/替换 SQLite，也不修改用户未跟踪文件。继续保持 `execution_enabled=false`、所有 Executors disabled、Production Credential Issuer disabled。
