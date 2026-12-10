# WP00 E1 本机环境信息更正与验收范围澄清

- 记录日期：2026-12-10
- 仓库：`junctioner/local_agent`
- 对应阶段：WP00 E1
- 对应原记录：`docs/WP00-E1-WINDOWS11-LOCAL-ACCEPTANCE-RECORD.md`
- 关联基线修订：`docs/WINDOWS-PLATFORM-BASELINE-DECISION.md`
- 性质：基于用户于 2026-12-10 提供的 PowerShell 输出更正本机环境事实；并按用户随后明确批准的平台决策更新验收范围。

## 1. 更正原因与平台决策

原阶段性记录将本机环境描述为 Windows 11 Enterprise。用户随后提供的系统输出实际为 Windows 10 Enterprise，OS Build 19045。用户明确表示没有升级电脑的计划，并批准将 CLEA 本机目标平台调整为 Windows 10 Enterprise 22H2。

因此：
- 本机开发与验收目标改为 Windows 10 Enterprise 22H2 x64（当前已报告 Build 19045）。
- 不再要求为 WP00 E1 升级或更换电脑，也不再要求 Windows 11 本机验收。
- Windows Server 2022 CI 保持不变。
- 本决策是 CLEA 工程兼容性基线，不代表 Windows 10 22H2 仍处于 Microsoft 常规支持期，也不代表生产部署安全批准。详细生命周期约束见平台基线决策文件。

## 2. 最新用户提供的本机环境证据

| 项目 | PowerShell 输出 | 记录值 |
|---|---|---|
| WindowsProductName | Windows 10 Enterprise | Windows 10 Enterprise |
| WindowsVersion | 2009 | 2009（原样记录，不将其单独解释为 OS build） |
| OsBuildNumber | 19045 | 19045（Windows 10 22H2 build family） |
| Firefox ProductVersion | 162.0 | 162.0 |
| Firefox FileVersion | 162.0 | 162.0 |
| Python Launcher | -3.10-64 | `C:\\Python310\\python.exe` |
| Python Launcher | -2.7-64 | `C:\\Users\\thinkpad\\.windows-build-tools\\python27\\python.exe` |

用户执行的命令：

```powershell
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber

(Get-Item "C:\\Program Files\\Mozilla Firefox\\firefox.exe").VersionInfo |
  Select-Object ProductVersion, FileVersion

py -0p
```

Python Launcher 输出没有列出 Python 3.12。该输出只能证明当前 Launcher 列出的安装项，不应推断系统中不存在任何其他未被该 Launcher 发现的 Python 安装。

此前已报告的 Git 2.43.0.windows.1、Node.js v22.22.1、Python 3.10.1 与测试结果继续保留为先前用户报告；本次没有重新执行这些测试。

## 3. 验收结论更正

1. 原记录中“Windows 11 Enterprise 本机验收”的环境描述更正为：**Windows 10 Enterprise，WindowsVersion 2009，OS Build 19045**。
2. 此前报告的 61 项 JavaScript 测试、49 项 Python 3.10 单元测试、Python compileall、扩展构建和 Firefox 临时加载/响应观察结果，保留为用户报告的阶段性结果；不得将其解释为 Windows 11 上的验收证据。
3. Firefox 精确版本现已补充为 162.0。
4. 当前 Python Launcher 输出列出 Python 3.10 与 Python 2.7，没有列出 Python 3.12。项目 `.python-version` 仍为 3.12；Python 3.12 本机基线验证仍未完成。
5. **WP00 E1 继续为 BLOCKED / NOT CLOSED**，原因是 Python 3.12 本机验证和按新基线完成的 Windows 10 验收证据尚未齐备；不再把 Windows 11 验收列为退出条件。
6. 不修改 `.python-version`、Node.js 基线或 CI 版本；此前用户选择暂时使用 Python 3.10 排查的方案 B 继续有效。

## 4. WP00 E1 后续退出条件

WP00 E1 关闭前至少需要：

- 在目标 Windows 10 Enterprise 22H2 x64 环境记录 Windows Edition、Version 和 OS Build；ESU/LTSC 安全维护覆盖状态由独立生产安全门禁跟踪，不作为 WP00 E1 工程关闭条件。
- 记录 Git、Node.js、Python、Firefox 的精确版本。
- 在 Python 3.12 环境执行 WP00 要求的 compileall、完整 Python 单元测试和相关构建/打包检查。
- 在 Windows 10 目标环境执行并归档本机 smoke 结果。
- 确认 Windows Server 2022 CI 的必要检查通过。
- 复核全局安全边界仍保持关闭状态。
- 将实际命令、退出码、测试计数和构建提交 SHA 归档到最终验收记录。

在以上条件满足前，不启动 WP01 E1。

## 5. 安全状态

本次只是文档更正，没有运行本机测试或命令，也没有改变任何运行时设置。

- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- 所有 Executor disabled
- Production Credential Issuer Disabled
- 不创建生产 Token / Attempt / Idempotency
- 不安装 Native Host 或 Git Runtime
- 不修改 Registry / ACL / DPAPI
- 不启动进程、不运行 Shell/PowerShell 任务、不自动发送

**最终状态：本机环境信息已更正，目标平台决策已记录；WP00 E1 仍 BLOCKED / NOT CLOSED。**

## 6. 2026-12-11 验收范围澄清：ESU 与工程验收分离

根据用户于 2026-12-11 的明确决定，ESU/操作系统安全维护覆盖核验不再作为 WP00 E1 工程验收关闭条件。第 4 节中要求在 WP00 E1 关闭前记录 ESU/LTSC 状态的条目，由独立的生产安全门禁取代。

WP00 E1 仍须完成 Windows 10 目标环境、Python 3.12、测试、构建、Firefox smoke、Windows Server 2022 CI 和全局安全不变量等工程验收证据。ESU 状态可保持 `UNKNOWN`，不阻止这些工程验收工作继续推进。

此澄清不代表 Windows 10 22H2 获得常规支持，也不代表系统已获得 ESU。任何未来真实 Executor 的生产启用，仍须在独立安全审查中证明设备处于有效且适用的安全维护覆盖之下；覆盖无法证明时，生产执行保持禁止。

**优先级：** 本节是 2026-12-11 的后续验收范围决定；与第 4 节 ESU 记录要求冲突时，以本节为准。
