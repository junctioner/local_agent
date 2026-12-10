# WP00 E1 本机环境信息更正与验收范围澄清

- 记录日期：2026-12-10
- 仓库：`junctioner/local_agent`
- 对应阶段：WP00 E1
- 对应原记录：`docs/WP00-E1-WINDOWS11-LOCAL-ACCEPTANCE-RECORD.md`
- 性质：基于用户于 2026-12-10 新提供的 PowerShell 输出，对原阶段性验收记录进行环境信息更正；不替代完整验收报告。

## 1. 更正原因

原阶段性记录将本机环境描述为 Windows 11 Enterprise，但用户随后提供的 `Get-ComputerInfo` 实际输出为 Windows 10 Enterprise。为避免把 Windows 10 的结果误记为 Windows 11 验收，本文件作为更正记录，与原记录一并阅读。

## 2. 最新用户提供的本机环境证据

| 项目 | PowerShell 输出 | 记录值 |
|---|---|---|
| WindowsProductName | Windows 10 Enterprise | Windows 10 Enterprise |
| WindowsVersion | 2009 | 2009（原样记录，不将其单独解释为 OS build） |
| OsBuildNumber | 19045 | 19045 |
| Firefox ProductVersion | 162.0 | 162.0 |
| Firefox FileVersion | 162.0 | 162.0 |
| Python Launcher | -3.10-64 | `C:\Python310\python.exe` |
| Python Launcher | -2.7-64 | `C:\Users\thinkpad\.windows-build-tools\python27\python.exe` |

用户执行的命令：

```powershell
Get-ComputerInfo | Select-Object WindowsProductName, WindowsVersion, OsBuildNumber

(Get-Item "C:\Program Files\Mozilla Firefox\firefox.exe").VersionInfo |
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
5. 因此，WP00 E1 继续为 **BLOCKED / NOT CLOSED**。当前既缺少 Python 3.12 本机验证，也缺少目标 Windows 11 环境的验收证据。
6. 不修改 `.python-version`、CI 版本或项目目标环境；此前用户选择暂时使用 Python 3.10 排查的方案 B 继续有效。

## 4. WP00 E1 后续退出条件

WP00 E1 关闭前至少需要：

- 在目标 Windows 11 Enterprise x64 环境记录 Windows Edition、Version、OS Build。
- 在该目标环境记录 Git、Node.js、Python、Firefox 的精确版本。
- 在 Python 3.12 环境执行 WP00 要求的 compileall、完整 Python 单元测试和相关构建/打包检查。
- 在目标 Windows 11 环境执行并归档本机 smoke 结果。
- 复核全局安全边界仍保持关闭状态。
- 将实际命令、退出码、测试计数和构建提交 SHA 归档到最终验收记录。

在以上条件满足前，不启动 WP01 E1。

## 5. 安全状态

本次只是记录更正，没有运行任何测试或本机命令，也没有改变任何项目设置。

- `execution_enabled=false`
- `git_status_executor_v1.enabled=false`
- 所有 Executor disabled
- Production Credential Issuer Disabled
- 不创建生产 Token / Attempt / Idempotency
- 不安装 Native Host 或 Git Runtime
- 不修改 Registry / ACL / DPAPI
- 不启动进程、不运行 Shell/PowerShell 任务、不自动发送

**最终状态：环境信息已更正；WP00 E1 仍 BLOCKED / NOT CLOSED。**
