# CLEA 助手回复任务识别机制重设计

- 状态：Implemented baseline
- 适用分支：impl/development-after-c1-abandonment
- 范围：ChatGPT 助手回复采集完成后的 CLEA 任务识别
- 保持不变：Task Protocol 1.0、Native Messaging v1、Host Task Intake、Policy、Authorization、Execution、Result

## 1. 设计结论

ChatGPT DOM 元数据（例如 `data-dil-message-id`、`data-dil-response`）用于定位和关联助手回复，不是任务标识，也不表达用户授权。CLEA 不从自然语言中搜索自定义边界，也不把任意 JSON 或代码示例识别为任务。

识别分为两层：

1. 消息层：采集单条 assistant response record，保留稳定的 `response_id`、role、status 和有序 content。
2. 任务层：仅当整条回复符合 CLEA Response Envelope 1.0 时，提取唯一内层 Task Protocol 1.0 DTO。

`response_id` 是来源关联；`task_id` 是任务逻辑身份。两者不可互换。Envelope 只表示任务提案格式有效，不构成签名、认证或执行授权。

## 2. Response Envelope 1.0

任务提案回复只能是原始 JSON 文本，或唯一一个完整 JSON 代码块且没有其他可见正文。代码块语言标签可有可无，不参与判断。

外层对象精确包含四个字段：`protocol` 固定 `CLEA-RESPONSE`、`version` 固定 `1.0`、`message_type` 固定 `task_proposal`、`task` 为完整 Task Protocol 1.0 对象。未知外层字段拒绝。

每条回复最多一个提案。说明文字、多个代码块、多个 JSON 对象、链接、图片、附件、表格、引用或其他混合正文均 fail-closed。不得从多片段中拼接，不得从较长文档中提取 JSON 子串。

## 3. Parser 输入契约与算法

输入为已完成稳定性门禁的单条 response record：

1. role 必须严格等于 assistant。
2. response_id 必须为非空字符串。
3. content 必须恰好一个 item。
4. item type 仅允许 text 或 code，text 字段必须为非空字符串。
5. 只对该 item 完整文本 trim 首尾空白；不做拼接、抽取、修复或规范化。
6. 完整文本必须是一个 JSON object，JSON 不得包含重复键、尾随内容或截断。
7. 校验外层 exact keys 和固定常量。
8. 校验内层 Task DTO 字段、枚举、长度、UTF-8 字节数、深度、节点数、数组大小及 Host 对齐限制。
9. 全部通过才返回一个 validated candidate，并保留原 response_id。
10. 任一条件失败均不产生任务候选；诊断数据不能转成执行输入。

解析器不调用文件系统、网络、Native Messaging、Host 或执行器。

## 4. 稳定完成门禁

流式回复不能进入 parser。采集层在观察到完成状态后启动稳定窗口，并在窗口到期重新读取消息，核对 role、response_id、status、content_hash 和非空内容。内容变化、状态回退、节点替换导致身份不一致或无法确认完成时，必须取消发布并重新扫描。

稳定时间窗口仅用于避免 DOM 更新抖动；不能单独证明 ChatGPT 已完成生成。若页面完成状态信号缺失或不可靠，应 fail-closed，而不是仅凭静默时间推断完成。

## 5. DOM Reader 有序采集实现

`content/adapters/chatgpt/message-reader.js` 使用递归 DOM 子节点遍历，将可见内容按页面阅读顺序转换为 content fragments。当前支持：

- text：普通文本、段落、标题、列表、引用和内联内容；
- code：代码块，语言信息可从节点属性或语言 class 获取，但不要求存在；
- link：链接及其可见文字；
- image：图片元数据；
- table：按行和单元格顺序提取；
- file：附件元数据，明确标记 metadata_only，不假装已取得文件字节。

采集器排除按钮、脚本、样式、SVG、隐藏节点和工具栏等非正文控件。块级文本分隔以真实换行表达；文本与代码、链接、图片、表格和附件按 DOM 相对顺序保留。未知或无法可靠解释的内容类型不得被静默丢弃后再组合成任务输入。

Reader 的多 DOM fixture 测试覆盖普通文本、代码语言有无、文本与代码交错、多类型排序、工具栏排除、附件元数据和 user role。内容顺序测试确保不会先收集所有代码再把普通文本插到数组开头。

## 6. 来源关联、幂等和冲突

- 候选保存 `response_id`，用于追溯助手来源。
- `task_id` 保持任务逻辑身份。
- 相同 task_id + 相同 canonical payload：保留一个任务并追加来源 response_id。
- 相同 task_id + 不同 payload：保留原任务，追加冲突记录，不覆盖。
- 重复 DOM 观察、重复稳定发布或同一回复重试不得重复创建任务或重置生命周期。
- 不完整或无效回复不创建 validated task。

## 7. 安全边界与兼容

- Envelope 和内层 Task DTO 均为不可信输入。
- 模型提供的批准、授权、执行许可或策略结论一律不采信。
- Host TaskRequestFactory 继续独立验证 Task DTO；Host 是最终结构与策略权威。
- Native Messaging v1、Task Intake、Registry DTO 不因外层 Envelope 改变。
- 不因识别机制变更而开启 Native Host；全局执行开关和所有 executor 保持关闭。
- 结果模式保持 draft，禁止自动发送。

## 8. 测试要求

正向：
- 完整合法原始 JSON assistant response 产生一个 validated candidate。
- 唯一完整代码块产生一个 validated candidate，语言标签有无均可。
- 内层 Task DTO 原样传递，response_id 保留为来源。
- 相同 task_id / payload 幂等并累计来源。

负向：
- 普通文本、普通 JSON、裸 Task DTO、用户消息、缺失 response_id 不触发。
- 混合 text/code、多代码块、额外解释、多个对象、尾随内容不触发。
- link、image、file、table 等额外内容不触发。
- 重复键、畸形 JSON、未知外层字段、错误常量、超限 task 不触发。
- streaming、空内容、稳定窗口内变更、完成状态不确定不触发。
- 解析成功不能直接调用 Native Host 或 executor。

## 9. 当前实现范围与后续验收

Reader 有序采集、稳定内容发布门禁、严格 Envelope parser 和 Host 对齐预检已进入实现。仍需通过仓库测试和 Windows + Firefox 手工验收确认真实页面行为。云端 CI 通过不替代本机验收。

验收重点：
1. 普通 ChatGPT 对话永不生成候选。
2. 唯一合法 Envelope 产生一个 validated candidate。
3. 混合内容和多片段严格 fail-closed。
4. response_id 与 task_id 分离并正确去重。
5. Native Host 连接或执行能力不因识别成功而自动启用。


## 10. M3.1 content-block DOM discovery diagnostics

The read-only generation diagnostic now includes a bounded `content_blocks` section. It reports code-block containers discovered from `pre` elements, language metadata, code character counts (never code text), nearby toolbar controls, and bounded ancestor summaries. Control labels are taken only from control accessible labels, titles, or the control's own visible text; response-body text is never copied into diagnostics.

Writing-block discovery is intentionally evidence-based. The diagnostic reports semantically marked candidate containers (`data-testid`, `data-block-type`, `data-kind`, or `data-type` values containing writing/document/canvas/artifact/editor terms) and controls whose accessible labels or visible labels identify copy-writing-block or open-editor actions. A candidate includes its bounded ancestor chain so the copy/open-editor controls can be related to their likely container; it is not treated as a confirmed Writing Block until the real ChatGPT DOM sample establishes its container and content relationship.

Code toolbar action labels are classified only when their own accessible/visible labels identify copy-code or line-wrap actions. Unknown controls remain `unknown`; no class-name-only inference is used. All control summaries are bounded and exclude code and writing-block body text.

This milestone is diagnostic only. It does not click page controls, modify ChatGPT content, change completion-state semantics, parse tasks, or enable execution. The current sample fixtures cover PowerShell language metadata, copy-code, line-wrap, Java and Python code-block order and exact indentation preservation, semantic Writing Block candidates, copy-writing-block, and open-editor controls. Real Firefox DOM confirmation remains required before promoting selectors or content extraction behavior.
