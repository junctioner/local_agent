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
