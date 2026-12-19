# CLEA 基本响应处理流程验收

## 目标

先验证一条普通 ChatGPT 回复能否完整经过现有处理链，不扩展语言类型，不接入本地执行：

`ChatGPT DOM → message reader → response publisher → background → content-type router → handler registry → browser.storage.local → sidebar`

本阶段不验证任务生成、Native Host 执行、文件读写、自动发布或多语言语法验证。

## 自动化检查

仓库根目录执行：

```powershell
node --check content/content.js
node --check extension/background.js
node --check extension/content-type-router.js
node --check extension/content-handler-registry.js
node --test tests/message-reader.test.js
node --test tests/content-response-publisher.test.js
node --test tests/content-type-router.test.js
node --test tests/content-handler-registry.test.js
node --test tests/response-processing-pipeline.test.js
node scripts/build-extension.mjs
```

CI 还会运行完整 JavaScript / Native Host 测试，并验证 Firefox 扩展构建包。

## Firefox 手动验收

1. 在 `about:debugging#/runtime/this-firefox` 加载或重新加载 `dist/manifest.json`。
2. 刷新 ChatGPT 对话页面，再打开 CLEA 侧边栏。
3. 发送一条普通消息，等待助手回复结束。
4. 确认侧边栏出现对应的用户消息和助手回复。
5. 确认助手回复内容、代码块顺序与 ChatGPT 页面一致。
6. 确认每条记录显示内容格式和处理器名称。
7. 刷新 ChatGPT 页面并重新打开侧边栏，确认记录仍可恢复。
8. 继续发送第二条消息，确认旧记录保留、新记录正常出现。

## 存储检查

在 Firefox 扩展调试控制台查看：

```js
const data = await browser.storage.local.get("clea.responses");
console.table((data["clea.responses"] || []).map(item => ({
  response_id: item.response_id,
  role: item.role,
  status: item.status,
  formats: item.content_analysis?.formats?.join(", "),
  handlers: item.content_handler_results?.results?.map(x => x.handler).join(", ")
})));
```

检查：

- 用户和助手消息均能保存。
- 同一 `response_id` 更新原记录，不重复新增。
- `content_analysis.segments` 与 `content_handler_results.results` 保持原始片段顺序。
- 代码处理器只做静态分析，`execution_performed` 必须为 `false`。
- 普通 JSON 只作为普通 JSON 数据处理，不创建任务。
- 不调用 Native Host，不创建可执行任务，不执行代码。

## 验收结果

| 检查项 | 结果 |
|---|---|
| DOM 消息读取 | 待验收 |
| 响应稳定窗口发布 | 待验收 |
| 后台消息接收 | 待验收 |
| 内容格式识别 | 待验收 |
| 内容处理器分发 | 待验收 |
| 本地存储与去重 | 待验收 |
| 侧边栏展示 | 待验收 |
| 刷新后恢复 | 待验收 |
| 不创建任务、不执行代码 | 待验收 |

自动化测试通过不代表真实 Firefox/ChatGPT 手动验收通过。两者分别记录。
