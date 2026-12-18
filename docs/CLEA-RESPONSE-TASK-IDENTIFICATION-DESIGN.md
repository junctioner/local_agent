# CLEA 助手回复任务识别机制重设计

- 状态：Proposed implementation baseline
- 适用分支：impl/development-after-c1-abandonment
- 设计范围：ChatGPT 助手回复采集后的 CLEA 任务识别
- 不改变：Task Protocol 1.0、Native Messaging v1、Host Task Intake、Policy、Authorization、Execution、Result

## 1. 问题与结论

ChatGPT 助手回复的 DOM 元数据（例如 `data-dil-message-id`、`data-dil-response`）用于定位和关联一条助手回复。它们不是“可执行命令”标识，也不表达用户授权。

CLEA 不应再从自然语言正文中搜索自定义起止标记，也不应把任意 JSON、代码块或提到命令的文字识别为任务。

采用两层识别：

1. 消息层：只从 ChatGPT 页面捕获的 assistant response record 读取内容，以稳定的 `response_id` 关联完整回复。
2. 任务层：只有整条助手回复符合本文件定义的严格 CLEA Response Envelope，才提取其中唯一的 Task Protocol 1.0 对象，创建待验证候选。

助手回复标识只证明来源消息身份；Envelope 只证明内容符合任务提案格式。两者均不授予本机执行权限。

## 2. 新的助手回复格式

当助手需要向 CLEA 提供一个任务提案时，整条助手回复必须只包含一个 JSON 对象：

```json
{
  "protocol": "CLEA-RESPONSE",
  "version": "1.0",
  "message_type": "task_proposal",
  "task": {
    "protocol": "CLEA",
    "version": "1.0",
    "task_id": "clea-task-20261218-001",
    "task_type": "git",
    "title": "检查仓库状态",
    "executor": "git",
    "action": "status",
    "parameters": {
      "working_directory": "D:\\workspace\\local_agent"
    },
    "confirmation": "required",
    "result_mode": "draft"
  }
}
```

约束：

- 外层 `protocol` 固定为 `CLEA-RESPONSE`。
- 外层 `version` 固定为 `1.0`。
- 外层 `message_type` 固定为 `task_proposal`。
- `task` 必须是一个符合现有 Task Protocol 1.0 的完整对象。
- 外层对象只允许 `protocol`、`version`、`message_type`、`task` 四个字段。
- 一条回复最多包含一个任务提案；多任务应由多个独立助手回复逐项提出，或在未来单独设计批量任务 DTO。
- 面向用户的普通解释、分析、步骤说明，不得与该 JSON 混排在同一条任务提案回复中。
- 为避免渲染差异，首期规范要求原始 JSON 回复；不得依赖从任意 Markdown 文档中抽取 JSON。
- 若产品界面或模型只能输出一个完整 JSON fenced block，可在单独兼容决策后支持；首期不接受代码围栏、标题、引用块或其他 Markdown 包装。

## 3. 严格识别算法

输入必须是扩展已捕获的单条 response record。

1. `role` 必须严格等于 `assistant`。
2. `response_id` 必须是非空字符串。
3. `content` 必须是可识别的文本内容数组；只接受现有采集契约中明确支持的 text/code 文本片段。
4. 按原始顺序拼接文本片段。除首尾空白外，不得删除、修复或重写内容。
5. 拼接后的完整内容去除首尾空白后，必须是一个 JSON object。
6. JSON 必须完整解析；禁止重复 JSON key、尾随内容、多个 JSON 候选、前后解释文字、Markdown 包装和截断内容。
7. 外层字段集合必须精确匹配；未知字段一律拒绝。
8. 外层固定字段必须精确匹配；`task` 必须通过现有 Task Protocol 1.0 扩展端结构校验。
9. 只有以上全部通过，才返回一个 `validated` 候选。失败时不创建可登记任务；可按现有诊断模型记录拒绝原因，但不得将原始回复正文作为执行输入。
10. 候选继续走现有 Task Manager、本地策略和 Host 独立校验。解析成功绝不等于 policy allow、用户确认、授权或执行。

## 4. 不触发条件

以下内容全部不得产生 CLEA 任务候选：

- 普通自然语言中出现“运行命令”“执行脚本”等字样；
- 普通 JSON 或 Task Protocol 1.0 对象（缺少外层 Response Envelope）；
- JSON 代码示例、代码块、Markdown 文档、引用内容；
- 只包含部分 Envelope 字段或格式错误的对象；
- 一条回复包含 JSON 以外的解释文字；
- 用户消息、网页 DOM 中其他节点、系统消息或工具消息；
- 仅有助手 DOM message ID 而没有符合格式的回复内容。

旧的正文边界标记不再是识别协议的一部分；新解析器不得继续搜索或兼容旧标记。

## 5. 来源关联与去重

- 候选记录必须保存捕获到的 `response_id`，作为来源消息关联标识。
- `task_id` 继续作为任务逻辑身份；不得用 `response_id` 替代 `task_id`。
- 同一任务从多条助手回复重复出现时，沿用现有 Task Manager 的相同 task_id / 相同 payload 幂等规则。
- 同一 task_id 对应不同 payload 时，沿用现有冲突记录规则；不得覆盖原任务。
- DOM 节点重复观察、流式更新和最终完成状态重复发布，不得造成重复任务登记。只应对完整、稳定的助手回复版本执行最终候选识别；若当前捕获契约没有可靠的完成状态，则必须先补齐完成状态门禁。

## 6. 安全边界

- Response Envelope 是不可信输入格式，不是签名、认证或授权凭证。
- 外层 `task_proposal` 只表达“任务提案”，不表示已批准或允许执行。
- 忽略或拒绝任何由模型提供的 `approved`、`authorized`、`execution_allowed`、策略结论或权限声明；这些字段不属于 Envelope 或 Task DTO。
- 扩展只做结构预检和 UI 呈现；Host 必须独立验证 Task Protocol、Schema、来源和策略。
- 不因识别方式改变而启用 Native Host 执行能力；现有 `execution_enabled=false`、executor disabled 和用户确认约束保持不变。
- 普通助手回复始终只是内容；不得因为它来自 ChatGPT 或有 response_id 就将其交给 Shell、PowerShell、Git 或其他执行器。

## 7. 兼容与迁移

- Task Protocol 1.0 保持不变，仍作为 `task` 字段内部的任务 DTO。
- Native Messaging v1、Host TaskRequestFactory、Task Intake 和 Registry 的任务字段契约不因外层识别封装而改变。
- 扩展解析器改为识别 CLEA Response Envelope 1.0，并把内层 `task` 交给现有 Task Manager。
- 删除旧解析器对正文边界标记的依赖；旧格式不再触发候选。
- 更新 `docs/PROTOCOL.md`、M2 相关设计说明、解析器测试和协议测试计划，避免新旧规则并存。
- 不得将本设计误写成 ChatGPT 提供了原生的 CLEA 可执行标识。外层 Envelope 是 CLEA 定义的内容格式；ChatGPT DOM 元数据只负责定位回复。

## 8. 必须覆盖的测试

正向：
- 完整合法 Envelope 的纯 JSON 助手回复产生且只产生一个 validated 候选。
- Envelope 内嵌的 Task Protocol 1.0 字段保持原样传递。
- 多个 content text/code 片段拼接后恰好形成完整 JSON 时按采集契约验证。

负向：
- 普通文本、普通 JSON、裸 Task Protocol 对象不触发。
- 仅有 `response_id` 或 DOM metadata 不触发。
- 用户消息不触发。
- 前后带解释文字、Markdown 围栏、引用块、多个 JSON 对象、尾随字符不触发。
- 缺字段、未知字段、错误版本、错误 message_type、task 缺字段或类型错误均拒绝。
- 重复 JSON key、畸形 JSON、超长输入、深层嵌套、截断回复均拒绝。
- 旧协议格式不触发。
- 相同 task_id / 相同 payload 仍幂等；相同 task_id / 不同 payload 仍产生冲突。
- 解析成功仍不能直接调用 Native Host executor、跳过策略或跳过用户确认。

## 9. 实施顺序

1. 先实现新 Envelope 解析器及独立单元测试。
2. 更新响应采集到解析器之间的稳定完成状态门禁和来源关联。
3. 更新 Task Manager 输入适配，确保只传递内层 Task DTO。
4. 更新协议文档、测试计划和所有仍描述旧识别方式的设计文档。
5. 执行 JavaScript 专项测试与全量 Python/JavaScript 测试。
6. Windows + Firefox 验证：普通聊天不产生候选；合法 Envelope 产生一个待策略候选；不得执行任何本机动作。
