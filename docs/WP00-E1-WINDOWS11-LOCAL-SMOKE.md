# WP00 E1 Windows 11 Enterprise 本机冒烟验收

本检查用于补足 GitHub Actions 的 Windows Server runner 与用户目标 Windows 11 Enterprise 桌面环境之间的差异。它不安装 Native Host、不修改 Registry/ACL、不操作真实数据库，也不运行任何任务。

## 1. 前置条件

- Windows 11 Enterprise x64；
- Git 已安装；
- Node.js 22；
- Python 3.12；
- Firefox 已安装；
- 已从 GitHub 检出 CLEA 仓库并切换到包含 WP00 E1 的分支/提交。

在 PowerShell 仓库根目录执行：

```powershell
git status --short
git rev-parse --short HEAD
git --version
node --version
python --version
where.exe firefox
```

记录完整输出。Node 应为 v22.x，Python 应为 3.12.x。Firefox 可执行文件路径应存在；若 Firefox 不在 PATH，记录实际安装路径即可。

## 2. 自动化检查

```powershell
node --check extension/background.js
node --test tests/*.test.js
python -m compileall -q host tests
python -m unittest discover -s tests -p "test_*.py" -v
node scripts/build-extension.mjs
if (-not (Test-Path -Path "dist/manifest.json" -PathType Leaf)) { throw "dist/manifest.json missing" }
if (-not (Test-Path -Path "dist/extension/build-info.js" -PathType Leaf)) { throw "build-info.js missing" }
if (-not (Test-Path -Path "dist/content" -PathType Container)) { throw "dist/content missing" }
if (-not (Test-Path -Path "dist/sidebar" -PathType Container)) { throw "dist/sidebar missing" }
```

每条命令都必须退出成功。不要忽略失败或使用跳过测试的方式让检查通过。

## 3. Firefox 临时加载检查

1. 打开 Firefox，访问 `about:debugging#/runtime/this-firefox`。
2. 选择“临时载入附加组件”。
3. 选择仓库 `dist/manifest.json`。
4. 打开一个 ChatGPT 对话，确认 CLEA Sidebar 能正常打开。
5. 确认扩展版本/构建信息可见（若当前构建页面提供该信息）。
6. 发送一条普通测试消息，确认响应观察仍正常。
7. 只观察，不发送 CLEA 执行任务，不点击任何可能代表真实执行的控件。

该检查不要求重新安装 Native Host，不改变 Native Messaging Registry。

## 4. 安全边界检查

在 Sidebar/现有诊断信息中确认：
- execution_enabled=false；
- 没有真实 Executor 被启用；
- 没有生产 Token/Attempt/Idempotency 创建；
- 普通 ChatGPT 响应观察不会触发本机命令；
- 不自动发送草稿。

如果 UI 没有显示某项，不要推断其为 true；标记“无法从 UI 验证”，并保留 Host/代码侧证据。

## 5. 验收记录模板

请回传：
- Windows 版本（`winver` 中的 Edition/Version/OS Build）；
- Git/Node/Python 版本；
- Firefox 版本；
- JS 测试结果（tests/pass/fail）；
- Python 测试结果（Ran/OK）；
- Extension build/package 检查结果；
- Firefox 临时加载与 Sidebar 观察结果；
- execution_enabled 与 Executor 状态；
- 失败日志（先脱敏，不要粘贴 token、完整任务正文或用户文件路径）。

## 6. 退出标准

全部命令通过、Firefox 临时加载与响应观察通过、安全边界未变化，方可将 WP00 E1 Windows 11 本机冒烟项标记 PASS。

此检查不代表 Native Host 安装/Registry/ACL/DPAPI/正式发布验收；这些属于 WP11。也不代表任何真实 Executor 获准。
