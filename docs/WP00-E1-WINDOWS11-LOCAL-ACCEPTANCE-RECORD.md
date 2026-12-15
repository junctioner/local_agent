# SUPERSEDED HISTORICAL RECORD — Windows 11 wording corrected

本文件保留 2026-12-10 的历史阶段性测试回报，但其 Windows 11 环境描述已被后续用户提供的系统信息更正。它不能作为当前 Windows 平台验收记录。

权威更正与当前验收范围：
- `docs/WINDOWS-PLATFORM-BASELINE-DECISION.md`
- `docs/WP00-E1-ENVIRONMENT-CORRECTION-AND-ACCEPTANCE-SCOPE.md`
- `docs/WP00-E1-WINDOWS10-LOCAL-SMOKE.md`

当前目标是 Windows 10 Enterprise 22H2 x64（用户报告 OS Build 19045）；不要求 Windows 11。历史 Python 3.10 测试、Firefox 观察和构建结果仍仅为历史阶段性证据，不替代 Python 3.12 本机验证、Windows 10 smoke 或 servicing/security 资格核验。

---

# WP00 E1 Windows 11 本机验收记录（阶段性）

- 验收日期：2026-12-10
- 仓库：`junctioner/local_agent`
- 验收基准提交：`8ff2639529107e5f3222598e9f5d2fe33d4d17f7`
- 目标环境：Windows 11 Enterprise x64（具体 Version / OS Build 未记录）
- 记录性质：用户回报的本机验收结果；不是完整基线关闭记录

## 1. 环境信息

| 项目 | 本次记录 |
|---|---|
| Windows | Windows 11 Enterprise；具体 Version / OS Build 未提供 |
| Git | 2.43.0.windows.1 |
| Node.js | v22.22.1 |
| Python | 3.10.1（通过 `py -3.10` 调用） |
| Firefox | 已安装；具体版本未记录 |
| 工作分支 | `main` |
| HEAD | `8ff2639529107e5f3222598e9f5d2fe33d4d17f7` |

## 2. 自动化检查结果

| 检查 | 命令 / 证据 | 结果 |
|---|---|---|
| JavaScript 语法检查 | `node --check extension/background.js` | PASS |
| JavaScript 测试 | `node --test tests/*.test.js` | PASS；61 tests，61 pass，0 fail |
| Python 编译检查 | `py -3.10 -m compileall -q host tests` | PASS；无错误输出 |
| Python 单元测试 | `py -3.10 -m unittest discover -s tests -p "test_*.py" -v` | PASS；49 tests，OK |
| SQLite 连接关闭回归 | `py -3.10 -m unittest discover -s tests -p "test_native_host.py" -k test_task_result_query_missing_result_does_not_create_result_table -v` | PASS；1 test，OK |
| 扩展构建 | `node scripts/build-extension.mjs` | PASS |
| 构建产物 | `dist/manifest.json`、`dist/extension/build-info.js`、`dist/content`、`dist/sidebar` | 全部存在 |

构建元数据：

- version：`0.1.0`
- branch：`main`
- commit：`8ff263952910`
- builtAt：`2026-12-10T13:51:00.152Z`

## 3. Firefox 临时加载与响应观察

用户反馈 Firefox 验收项目“都是预期的”。按本轮验收反馈记录：

- Firefox 临时加载：PASS（用户反馈）
- CLEA Sidebar：符合预期（用户反馈）
- ChatGPT 普通响应观察：符合预期（用户反馈）
- 本次未安装 Native Host，也未要求进行正式 Native Messaging 安装验收。

Firefox 精确版本、界面截图及独立诊断导出未归档；本节属于用户反馈记录，不应解释为自动化采集的机器证据。

## 4. 安全边界

用户反馈安全检查结果均符合预期。本轮没有授权或执行真实任务。保持既有安全基线：

- `execution_enabled=false`
- 真实 Executor 保持禁用
- 不创建生产 Token / Attempt / Idempotency
- 普通响应观察不触发本机命令
- 不自动发送草稿
- 不安装 Native Host，不修改 Registry / ACL / DPAPI

本记录不授予任何执行能力，也不改变默认拒绝策略。

## 5. 未完成的基线门禁

**Python 3.12 基线尚未验证。**

项目的 `.python-version` 与 WP00 E1 Windows 11 冒烟检查要求 Python 3.12。用户此前选择方案 B：当前阶段暂时使用 Python 3.10 排查和验证，不安装 Python 3.12，也不修改项目版本基线。

因此：

- Python 3.10 下的本机编译与 49 项单元测试通过；
- Python 3.12 下的本机编译与测试尚未执行；
- 不得将 Python 3.10 的结果等同于 Python 3.12 基线验收；
- Windows 11 功能冒烟结果可记录为通过，但 WP00 E1 整体正式门禁仍保持 **BLOCKED / NOT CLOSED**；
- 在 Python 3.12 基线验证完成前，不启动 WP01 E1。

尚未归档的环境元数据：Windows 11 的具体 Edition / Version / OS Build 输出、Firefox 精确版本。它们不改变本记录中已报告的测试结果，但应在最终完整验收记录中补齐。

## 6. 后续动作

1. 按用户选择的方案 B 暂不安装 Python 3.12，保留 `.python-version=3.12` 和 CI 版本基线不变。
2. 在用户准备好 Python 3.12 环境后，按现有 Windows 11 smoke 文档重新执行编译、完整 Python 测试及构建相关检查。
3. 只有 Python 3.12 门禁通过，且其他退出条件均满足后，才关闭 WP00 E1 并进入 WP01 E1。

---

本记录仅归档本次已报告的阶段性结果，不代表 WP00 E1 全部完成。
