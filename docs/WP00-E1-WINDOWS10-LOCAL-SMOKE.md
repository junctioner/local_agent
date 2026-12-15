# WP00 E1 Windows 10 Enterprise 22H2 本机冒烟验收

- 状态：ACTIVE ACCEPTANCE PROCEDURE
- Supersedes: `docs/WP00-E1-WINDOWS11-LOCAL-SMOKE.md`
- Authoritative platform decision: `docs/WINDOWS-PLATFORM-BASELINE-DECISION.md`
- Environment correction: `docs/WP00-E1-ENVIRONMENT-CORRECTION-AND-ACCEPTANCE-SCOPE.md`

本机验收目标为 Windows 10 Enterprise 22H2 x64（已报告 OS Build 19045）；不要求升级 Windows 11。Windows Server 2022 CI 保持不变。项目 Python 基线仍为 3.12；此前 Python 3.10 结果仅作为历史诊断证据。

## 1. 只读环境证据采集

在仓库根目录使用普通 PowerShell 执行：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\collect_wp00_windows10_evidence.ps1
```

脚本只读取系统、版本、更新和仓库元数据；不安装软件、不修改注册表/ACL/DPAPI、不访问 CLEA 数据库、不安装 Native Host、不启动任务或 Executor。

归档以下信息：
- Windows ProductName、EditionID、DisplayVersion、CurrentBuild、UBR、架构；
- Windows servicing channel（General Availability / LTSC）；
- 适用的 ESU/LTSC 生命周期与安全更新覆盖证据；
- 最近已安装 HotFix；
- Git、Node.js、Python Launcher 及 Python 3.12/3.10 精确版本；
- Firefox ProductVersion / FileVersion；
- 仓库 HEAD、工作区状态、`.python-version`、`.node-version`。

注意：
- Build 19045 不足以证明 ESU 已注册，也不足以证明设备属于 LTSC。
- 查询不到 ESU licensing product 不能单独证明未注册。
- 不要分享产品密钥、token、私钥、完整任务正文或无关个人路径。
- 当前已知的 Firefox 162.0、Git 2.43.0.windows.1、Node v22.22.1 和 Windows Build 19045 均为此前用户提供的历史证据；本次需要重新采集并记录当前值。

## 2. Python 3.12 门禁

项目 `.python-version` 保持 3.12，不降级基线。

先执行：

```powershell
py -0p
py -3.12 --version
```

如果 Python 3.12 尚不可用，停止本节并记录 BLOCKED；不得把 Python 3.10 的结果冒充 Python 3.12。此前用户选择暂时用 Python 3.10 做诊断，不安装 Python 3.12；本流程不擅自改变该选择，也不自动安装运行时。

在 Python 3.12 环境可用且用户决定执行基线验证后，从仓库根目录运行：

```powershell
node --version
git --version
py -3.12 --version
node --check extension/background.js
node --test tests/*.test.js
py -3.12 -m compileall -q host tests
py -3.12 -m unittest discover -s tests -p "test_*.py" -v
node scripts/build-extension.mjs
if (-not (Test-Path -Path "dist/manifest.json" -PathType Leaf)) { throw "dist/manifest.json missing" }
if (-not (Test-Path -Path "dist/extension/build-info.js" -PathType Leaf)) { throw "build-info.js missing" }
if (-not (Test-Path -Path "dist/content" -PathType Container)) { throw "dist/content missing" }
if (-not (Test-Path -Path "dist/sidebar" -PathType Container)) { throw "dist/sidebar missing" }
```

每条命令必须记录退出码和测试计数。任何失败均如实记录，不跳过测试、不弱化断言。若 PowerShell 的通配符参数传递导致 Node 测试发现异常，应按 CI 实际使用的等价方式执行并记录具体命令。

## 3. Firefox 临时加载检查

1. 打开 Firefox，访问 `about:debugging#/runtime/this-firefox`。
2. 选择“临时载入附加组件”。
3. 选择仓库 `dist/manifest.json`。
4. 打开一个 ChatGPT 对话，确认 CLEA Sidebar 正常打开。
5. 发送一条普通测试消息，确认响应观察正常。
6. 只观察，不发送 CLEA 执行任务，不点击任何可能代表真实执行的控件。

该检查不安装 Native Host、不修改 Native Messaging Registry/ACL/DPAPI，也不要求真实执行能力。

## 4. 安全边界

- `execution_enabled=false`；
- 所有 Executor disabled；
- Production Credential Issuer disabled；
- 不创建生产 Token / Attempt / Idempotency；
- 普通 ChatGPT 响应观察不触发本机命令；
- 不自动发送草稿。

若 UI 无法显示某项，不要推断其状态；记录“UI 无法验证”，并以代码/CI 证据佐证。

## 5. Windows 安全维护资格

本机 Windows 10 22H2 的常规支持生命周期已经结束。WP00 E1 的工程兼容性测试不等于生产安全批准。

必须记录并核实：
- EditionID 和实际 servicing channel；
- 若适用 LTSC，准确产品版本及对应生命周期；
- 若为普通 Windows 10 Enterprise 22H2，是否有有效 ESU 覆盖及最新安全更新证据。

不能确认适用安全维护覆盖时，开发与隔离测试可以继续；任何未来真实 Executor 或生产敏感部署仍保持 BLOCKED。

## 6. 归档格式

请归档：
- 环境采集脚本完整输出；
- 采集时间、仓库 HEAD、工作区状态；
- Python 3.12 每条测试命令、退出码、测试数；
- JS 测试数、扩展构建和产物检查；
- Firefox 精确版本、临时加载和响应观察；
- Windows servicing / ESU / LTSC / HotFix 证据；
- Windows Server 2022 CI run 链接与结论；
- 安全边界核对结果。

## 7. 退出标准

E1-14 全部完成且证据可追溯后，才可请求关闭 WP00 E1。单独的 CI 通过、Python 3.10 测试通过、或 Firefox 可加载均不足以关闭。

WP00 E1 关闭后，才允许启动 WP01 E1。关闭 WP00 E1 不自动启用 Executor 或生产凭证。

## 8. 2026-12-15 WP02 Windows 10 Publisher 探索性测试结果（用户报告）

用户在本机执行 `scripts/windows/run_wp02_windows10_exploratory.ps1`，并报告脚本运行的测试全部通过。可见输出确认：

| 项目 | 本机结果 |
|---|---|
| OS | Windows 10 Enterprise |
| Version / Build | 10.0.19045 / 19045 |
| ProductType | 1（Client） |
| 仓库卷 | D:，DriveType=3（本地固定卷），NTFS |
| Python | 3.12.7 |
| Python 链接 SQLite | 3.45.3 |
| 哈希固定依赖 | rfc8785 0.1.4，已满足 |
| Windows Native Path Guard 测试 | PASS（用户报告） |
| Windows Native Staging 测试 | PASS（用户报告） |
| WP02 Staged Publisher 测试 | PASS（用户报告） |

三组测试均由探索脚本逐组执行；用户明确报告“测试都通过”。本次粘贴的日志片段未包含 unittest 的逐项输出、精确测试计数、进程退出码、采集时间、仓库 HEAD 或 Transcript 文件，因此这些字段不作补写，也不将本次记录描述为远程独立复测。

SQLite 3.45.3 满足该探索脚本的最低版本门槛（>= 3.37.0）；它不是精确 SQLite 3.37.0 运行时证据。精确 3.37.0 的迁移/数据库测试仍以独立 GitHub Actions 工作流结果为准。

### 8.1 结论与限制

- Windows 10 Enterprise 22H2 x64 Client / Build 19045 / 本地 NTFS：**EXPLORATORY ENVIRONMENT CONFIRMED**。
- 三组 Windows 原生路径、暂存及发布器定向测试：**PASS（基于用户报告）**。
- 该结果补充 Windows Server 2022 CI 证据，但不替代 Windows 11 客户端验收；也不证明物理断电后的目录项持久性。
- 本次探索性测试不等于 WP00 E1-14 全部完成，不关闭 WP00 E1，也不改变生产安全资格门禁。
- 继续保持 `execution_enabled=false`、所有 Executor disabled、Production Credential Issuer disabled。

