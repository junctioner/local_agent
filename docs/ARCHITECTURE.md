# CLEA V1 技术架构

- 文档版本：1.0
- 目标平台：Firefox + Windows 10/11
- 本地代理：Python 3
- 扩展与本地代理通信：Firefox Native Messaging

## 1. 架构目标与边界

构建可维护、可扩展、可审计的 AI 网页响应采集与本地任务执行系统。

- Firefox 扩展：网页采集、协议识别、用户交互、草稿回填；只观察浏览器下载事件，不主动发起下载。
- Native Host：本地通信入口、权限验证、任务持久化和执行调度。
- Executor：受控执行具体动作。
- 协议解析不等于授权；最终执行许可由本地策略和用户确认决定。
- 响应采集链路与附件获取链路分离。

## 2. 总体组件图

```text
Firefox / ChatGPT 页面
  DOM 消息、代码块、图片、附件元数据、链接
                 |
                 v
Content Script
  Observer -> ChatGPT Adapter -> Response Parser
                 |
       browser.runtime messaging
                 |
                 v
Extension Background
  Response Store / Protocol Parser / Task UI Bridge
  Native Bridge / Draft Inserter
                 |
          Native Messaging
                 |
                 v
Windows Native Host
  Message Handler -> Validator -> Permission Manager
  Task Store -> Task Dispatcher -> Result Manager
                 |
                 v
Executor Plugins
  File / Git / Python / PowerShell / Data / Workflow
```

## 3. Firefox 扩展模块

### 3.1 Content Script
职责：
- 识别 ChatGPT 页面消息容器及消息角色。
- 监听 DOM 新增和变化，并采集生成状态证据；不得仅凭未发现生成中控件推断回复已完成。
- 无明确、可验证的完成信号时，状态保持 `completion_status=unconfirmed`，协议识别必须 fail closed。
- 提取文本、代码块、链接、图片和附件元数据。附件由独立 attachment-reader 负责，只读取页面已暴露的元数据，不主动下载。
- 为消息生成页面侧标识并将增量变化发送给 Background。

不负责执行本地命令、任意路径写入或长期任务状态管理。

### 3.2 ChatGPT Adapter
将网站特定 DOM 结构隔离在独立适配器中，例如：

```text
content/adapters/chatgpt/
  selectors.js
  message-reader.js
  attachment-reader.js
  generation-state.js
```

页面选择器集中管理。业务逻辑不得散落大量 CSS 选择器。页面变化时优先修改适配器并运行回归测试。

### 3.3 Response Parser
将一条消息转换为统一 ResponseRecord：

```json
{
  "response_id": "resp-local-id",
  "conversation_id": null,
  "message_id": null,
  "role": "assistant",
  "status": "observed",
  "completion_status": "unconfirmed",
  "captured_at": "ISO-8601",
  "content": [
    { "type": "text", "text": "..." },
    { "type": "code", "language": "powershell", "text": "..." },
    { "type": "link", "url": "https://example.com", "label": "..." },
    { "type": "image", "source": "page-visible-reference" },
    { "type": "file", "name": "artifact.zip", "mime_type": "application/zip" }
  ]
}
```

字段不可获取时使用 null 或省略，不伪造 conversation_id 或 message_id。对不可访问附件只记录可见元数据和获取状态。

### 3.4 Background
职责：
- 响应记录索引、去重和持久化。
- 仅当 `status=observed` 且 `completion_status=confirmed` 时执行 CLEA-RESPONSE 1.0 Envelope 解析及 Task Protocol 1.0 预检。
- `status=observed` 仅表示内容已采集；停止生成控件消失时只能标记 `completion_status=unconfirmed`，不得推断为已完成。
- 不从普通正文中提取 JSON 子串，不拼接多个 content 片段；只接受整条回复为原始 JSON 或唯一完整 JSON 代码块的情况。
- Native Host 连接和重连。
- 任务状态同步。
- 侧边栏数据服务。
- 将执行结果发送给 Content Script 回填草稿。
- 维护扩展重启后的可恢复状态。

浏览器消息使用版本化信封，不直接传递任意可执行代码。

### 3.5 Draft Inserter
回填规则：
1. 确认当前标签页仍是目标 ChatGPT 对话。
2. 检查输入框是否存在。
3. 输入框为空时插入结果草稿。
4. 输入框已有用户内容时默认不覆盖；结果留在侧边栏。
5. 插入后验证可见文本。
6. 不触发发送按钮、不模拟 Enter、不自动提交。
7. 适配失败时保留结果，不影响任务完成状态。

## 4. Native Messaging Host

### 4.1 进程模型
Firefox 启动 Native Host 子进程。Host 从标准输入读取 Native Messaging 帧，从标准输出写回帧。标准输出只能用于协议帧；诊断日志写入标准错误或日志文件。

### 4.2 Host 模块

| 模块 | 职责 |
|---|---|
| host.py | Native Messaging 入口和生命周期 |
| message_handler.py | 消息解析、路由和版本协商 |
| task_validator.py | 协议及参数验证 |
| permission_manager.py | 执行器、目录和动作授权 |
| task_store.py | SQLite 持久化和幂等 |
| task_dispatcher.py | 队列、调度、取消和超时 |
| result_manager.py | 结果标准化和回传 |
| audit_logger.py | 审计事件 |

### 4.3 通信规则
- 使用 Native Messaging 标准输入输出及长度前缀帧。
- 限制单条消息大小；大文件不通过消息帧传输。
- 大文件先写入受控暂存目录，再传递本地路径、大小和哈希等元数据。
- 消息包含 message_type、request_id 和版本。
- 未知消息类型返回结构化错误，不导致 Host 崩溃。

### 4.4 Host 安装与注册
Windows 安装程序负责安装 Host、依赖或打包运行时，写入 Native Messaging Host manifest，配置允许连接的扩展 ID，提供诊断和卸载清理。开发阶段可使用脚本；发布阶段建议打包为稳定可执行程序，减少用户配置 Python 环境的负担。

## 5. 任务执行架构

### 5.1 执行器接口

```python
class BaseExecutor:
    executor_id: str

    def validate(self, task, policy):
        """验证动作、参数和本地权限。"""

    def execute(self, task, context):
        """执行受控动作并返回标准化结果。"""

    def cancel(self, task_id):
        """尽可能终止尚在运行的任务。"""
```

每个执行器必须自行校验参数，不能只依赖扩展端验证。

### 5.2 V1 执行器规划

| 执行器 | 初始动作 |
|---|---|
| File | 保存到授权目录、受控复制 |
| Git | status、diff、log、branch list |
| Python | 在授权目录运行经确认的脚本 |
| PowerShell | 受控模板；通用任意脚本默认关闭 |
| Data | JSON 校验、CSV 概览 |
| Workflow | 串联已批准的白名单动作，初期限制能力 |

### 5.3 进程控制
- 使用参数数组启动进程，避免 Shell 字符串拼接。
- 默认以当前普通用户权限运行。
- 不自动提权。
- 设置超时、最大输出、最大并发数。
- 记录退出码、stdout、stderr 和持续时间。
- 任务取消时尽可能终止进程树。
- 未提供强隔离的执行器必须明确标注风险。

## 6. 数据持久化

建议使用 SQLite 保存任务与响应索引，配置单独存放。

### responses
response_id（主键）、conversation_id、message_id、role、status、captured_at、content_json、content_hash。

### tasks
task_id（主键）、response_id、task_type、executor、action、parameters_json、status、created_at、updated_at、approved_at、started_at、finished_at。

### artifacts
artifact_id、task_id、name、path、mime_type、size、sha256、status。

### audit_events
event_id、task_id、event_type、timestamp、details_json。

默认只保留实现功能所需的数据。用户可配置保留期限、清理响应正文和导出审计记录。

## 7. 附件处理

附件链路独立于响应采集：

```text
Response Parser
 -> Attachment Metadata
 -> Attachment Resolver
 -> User/Policy Approval
 -> Download / Browser Download Observation
 -> Local Staging
 -> Hash + Type Check
 -> Destination Manager
```

注意：
- 不假设所有附件都能从 DOM 直接下载。
- 不绕过 ChatGPT 访问控制。
- 临时 URL 可能过期。
- MIME 和扩展名不能单独作为安全判断。
- 下载文件先进入暂存目录。
- 解压时防止 Zip Slip 路径穿越。
- 自动下载默认关闭，按任务协议和本地策略处理。

## 8. 安全架构

采用多层防线：
1. 来源层：只从受支持的 ChatGPT 页面适配器采集。
2. 完成状态层：只有明确、可验证的完成证据才允许进入协议识别；缺少证据时 fail closed。停止生成控件缺失或短暂 DOM 静默本身不是完成证据。
3. 协议层：完整 CLEA-RESPONSE 1.0 Envelope、JSON、Task DTO Schema 和版本全部校验。
3. 动作层：executor/action 白名单。
4. 参数层：路径、URL、文件类型和参数范围验证。
5. 授权层：用户确认与本地策略共同决定。
6. 执行层：普通用户权限、超时和输出限制。
7. 结果层：敏感信息检查，用户审阅后回填。
8. 审计层：记录批准、执行、失败和取消事件。

禁止：
- 从网页内容直接执行任意代码。
- 让协议字段关闭本地确认。
- 自动以管理员身份执行。
- 未经确认删除、覆盖、上传或推送。
- 将本地文件路径转换为网页可访问链接。
- 将 Native Host 暴露为无认证的通用 HTTP 命令服务。

## 9. 错误处理与恢复
- Native Host 断开：扩展提示并尝试重连。
- Host 重启：从 SQLite 恢复任务状态。
- 浏览器刷新：任务由 Host 持久化，不依赖页面存活。
- 重复提交：task_id 唯一约束去重。
- Host 在任务运行中崩溃：标记 interrupted，不自动重跑非幂等动作。
- 草稿回填失败：结果仍保存在任务记录中。
- 附件获取失败：记录原因和是否可重试。

## 10. 测试策略

### 单元测试
- DOM Parser 静态 HTML fixtures。
- 响应去重和生成状态证据判断；覆盖 streaming、明确完成、信号缺失和信号变化。
- 无可靠完成证据时不得将回复标记为已完成，也不得送入协议解析器。
- CLEA-RESPONSE 1.0 完整 Envelope 解析与 Task Protocol Schema 验证。
- Executor 参数验证。
- 路径穿越、命令注入和权限策略。
- 状态机与幂等。

### 集成测试
- Firefox 扩展与 Native Host 通信。
- Host 重启与任务恢复。
- 文件保存和哈希校验。
- Git 只读动作。
- 结果回填且不发送。

### 回归测试
维护脱敏的 ChatGPT 页面结构样本，覆盖普通回答、流式回答、代码块、附件、图片、表格和多消息响应。页面结构变化时更新适配器。

## 11. 推荐实现顺序
1. 建立协议和测试 fixtures。
2. 实现只读 DOM 采集与侧边栏。
3. 实现协议解析，但暂不执行。
4. 建立 Native Host hello/ping 通信。
5. 建立 SQLite 任务存储与确认状态机。
6. 先实现 File、Git 只读执行器。
7. 实现结果回填草稿。
8. 再逐步开放 Python 和受控 PowerShell。
9. 最后处理附件下载和发布安装程序。

## 12. V1 架构验收
- Firefox 可稳定连接 Native Host。
- 可观察响应进入本地响应记录。
- 普通文本和普通代码不触发执行。
- 合法协议进入待确认任务。
- 未确认任务不能执行。
- 重复任务不重复执行。
- 至少 File 与 Git 只读执行器可用。
- 执行结果可持久化并回填为草稿。
- 草稿不会自动发送。
- Host 重启后可恢复任务记录。
- 安全测试覆盖路径穿越、命令注入、越权和文件覆盖。


## 12. M2.1 protocol detection boundary

The extension background loads `extension/protocol-parser.js` before its message/storage service. Protocol recognition accepts only a complete CLEA-RESPONSE 1.0 envelope occupying the entire assistant response: raw JSON text or one complete JSON code block with no surrounding visible content. The response record must have role `assistant`, a non-empty `response_id`, and exactly one non-empty `text` or `code` content item. Multiple segments, extra prose, links, images, files, tables, multiple blocks, ordinary JSON, and bare Task DTOs fail closed. The parser does not extract JSON substrings or concatenate content segments.

Before parsing, the capture pipeline must establish a reliable completed-response state and re-read the same response after the stability window. A quiet DOM or absence of a stop-generation control is not sufficient completion evidence. If the current ChatGPT DOM adapter cannot positively establish completion, the response remains in an unconfirmed state and is not passed to the protocol parser.

A valid envelope contains the inner Task Protocol 1.0 DTO. `response_id` is source provenance; `task_id` is logical task identity. Validated candidates are stored separately under `clea.protocolTasks`. Invalid input creates no rejected task candidate. This is structural validation only: it does not validate executor-specific parameters against local policy, grant permissions, request approval, invoke Native Messaging, or execute tasks.

## 13. M2.2.1 extension-side task lifecycle and deduplication

`extension/task-manager.js` owns the extension-side lifecycle transition table and idempotent upsert rules. The background service calls it after parsing each assistant response.

- A valid task is keyed globally by `task_id`, not by `response_id`.
- Identical task payloads with the same ID merge source response IDs into one record.
- A different payload reusing an existing ID is recorded in `clea.protocolTaskConflicts`; the original task is not overwritten.
- Repeated response updates preserve an existing task's lifecycle state.
- Invalid response content does not create a rejected task record; parser diagnostics, if any, remain separate from task lifecycle data.
- Accepted state transitions append a timestamped history entry; invalid transitions return an error without changing the task.

M2.2.1 does not add execution, Native Messaging, approval controls, or local policy evaluation. Only `validated` and `rejected` records are currently created from parser output. Later lifecycle states are reserved for subsequent milestones.


## 14. M2.3.1 本地策略规则目录

扩展加载 `extension/policy-rules.js`，导出不可变的 `CLEA_POLICY_RULES`。该模块只提供声明式规则，不做策略决策，不改变任务状态，也不调用执行器。

- 默认决策为 deny，全局执行开关关闭。
- 候选只读动作仅包括 Git `status`、`diff`、`log`、`branch_list` 和 Data `json_validate`、`csv_inspect`。
- 所有 executor 当前均 disabled；候选动作不代表已获准执行。
- 授权目录默认为空；路径逃逸、覆盖、删除、Shell 解释、网络访问和提权默认禁止。
- 所有任务必须经过本地确认，协议中的 confirmation 字段不能覆盖策略。
- 超时上限 60 秒、输出上限 1 MiB、并发上限 1。

M2.3.2 将在此目录基础上实现策略评估器；策略允许仍不等于用户批准或实际执行。

## 15. M2.3.2 策略评估器

`extension/policy-evaluator.js` 在策略目录之后加载，导出纯函数 `CLEA_POLICY_EVALUATE(task)`。评估器检查 executor/action 白名单、参数白名单、必填值、类型与范围、绝对路径、路径穿越、UNC/网络路径、授权根目录、超时和本地确认要求。

评估结果只有 `deny` 或 `allow_candidate`。后者仅表示候选规则匹配，始终返回 `execution_allowed: false`、`requires_confirmation: true`。当前授权根目录为空，因此所有涉及文件系统路径的任务均以 `NO_AUTHORIZED_ROOTS` 拒绝。路径检查仅为词法检查；Native Host 将来必须独立进行真实路径与符号链接校验。

评估器不写存储、不改变任务状态、不调用 Native Host，也不执行命令。
## 16. M2.3.3 策略评估与任务状态机接入

`extension/policy-task-bridge.js` 在协议候选 upsert 后运行。它只处理 `validated` 且具有规范 task payload 的任务：

- `deny`：通过状态机转换为 `rejected`，并持久化 `policy_evaluation`、拒绝原因和状态历史。
- `allow_candidate`：转换为 `pending_policy`；这不是用户批准，更不是执行授权。
- 评估器缺失、异常或返回无效结果时 fail closed，拒绝任务。
- 非 validated 状态不重复评估；重复响应仅合并来源 ID，不回退状态。
- 策略拒绝的规范任务仍保留 task payload，以保证相同 task_id 去重、不同 payload 冲突检测。

所有策略评估记录强制 `execution_allowed: false`、`requires_confirmation: true`。当前授权目录为空，涉及路径的 Git/Data 任务会被拒绝。此流程不连接 Native Host、不调用执行器、不执行命令。

## 17. M2.3.4 扩展内部消息通信接口

`extension/message-contract.js` 定义版本化消息信封：`version`、`type`、`request_id` 和 `payload`。响应统一使用 `CLEA_MESSAGE_RESULT`，包含 `ok`、请求关联 ID，以及结构化错误码。

当前仅开放以下消息：
- `CLEA_RESPONSE_UPSERT`：仅允许来自受支持 ChatGPT 页面 content script 的响应记录；后台校验来源和记录结构，串行保存并返回确认。
- `CLEA_BACKGROUND_PING`：扩展页面检查后台是否可响应。
- `CLEA_ACTIVE_TAB_PING`：由后台探测当前活动标签页，不接受调用方指定任意 tab ID。
- `CLEA_CONTENT_PING`：仅由后台发往活动标签页的 content script，确认 CLEA 页面接收器已加载。

安全边界：
- 后台不提供通用消息转发、脚本执行、任意标签页注入或 Native Host 调用。
- content script 只响应白名单 ping，不执行来自消息体的代码。
- 响应采集消息必须来自 `chatgpt.com` 或 `chat.openai.com` 页面。
- 后台写入失败通过结构化错误返回，同时恢复写入队列，避免一次失败阻断后续记录。
- `CONTENT_RECEIVER_UNAVAILABLE` 表示当前活动标签页没有接收器；常见原因是当前不是 ChatGPT 页面，或扩展重载后页面尚未刷新。

Firefox 验收步骤见 `docs/M2.3.4-INTERNAL-MESSAGING.md`。本阶段不改变任务策略和执行权限。


## 18. M2.4.1 Native Messaging 通信协议与安全边界

M2.4.1 的完整应用层契约见 `docs/M2.4.1-NATIVE-MESSAGING-CONTRACT.md`。本阶段只定义设计，不实现 Host 或任务派发。

- 仅 Firefox Extension Background 可连接 Native Host；Content Script 和 Sidebar 不直接连接。
- 使用 Firefox Native Messaging 长度前缀帧，payload 为 UTF-8 JSON；CLEA 单帧上限 256 KiB。
- 应用层信封包含 `protocol`、`version`、`message_type`、`request_id` 和 `payload`。
- M2.4.1 允许的消息仅为 `hello`、`hello_ack`、`ping`、`pong` 和 `host_error`。握手成功只开放 health_check。
- Native Host manifest 必须配置精确的 `allowed_extensions`；扩展 ID 以最终开发/发布配置为准，不使用通配符。
- stdout 仅用于 Native Messaging 帧，日志写入 stderr 或日志文件。
- 未知消息、版本不兼容、畸形帧、超限和异常均 fail closed；重连只重新握手，不重放任务。
- 本阶段不实现 `task_submit`、审批、Executor、文件操作或任何本地命令。全局执行开关保持关闭。


## 19. M2.4.2 Windows Native Host 最小程序

M2.4.2 新增 `host/clea_native_host.py`，提供仅支持握手与健康检查的 Python Native Messaging Host 骨架。

- 使用标准输入/输出二进制流处理 4 字节 little-endian 长度前缀和 UTF-8 JSON。
- CLEA 单帧上限 256 KiB；校验部分帧、EOF、UTF-8、JSON、重复 JSON key 和信封字段。
- 仅支持 `hello` / `hello_ack` 与握手后的 `ping` / `pong`。
- 每个会话的 request_id 不可重复；未知消息返回结构化错误。
- stdout 只写 Native Messaging 帧；诊断只写 stderr。
- Host 回复始终声明 `execution_enabled: false`，能力最多为 `health_check`。
- 不含 task_submit、Executor、Shell、文件操作、网络监听或提权逻辑。

自动化测试位于 `tests/test_native_host.py`，通过 Python 标准库运行：`python -m unittest discover -s tests -p "test_native_host.py" -v`。GitHub Actions 已加入 Python 3.12 测试步骤。

此阶段尚未注册 Native Messaging Host manifest，扩展也尚未调用 `runtime.connectNative`；真实 Firefox 连接属于 M2.4.3。


## 20. M3.1 content-block discovery diagnostics

The ChatGPT adapter's read-only DOM diagnostic reports bounded code-block structure (language metadata, code length, ancestor chain, and associated toolbar controls) and Writing Block candidates based on semantic attributes or explicitly labeled copy/open-editor controls. Unknown controls remain unclassified. Diagnostics do not include code or Writing Block body text and do not interact with page controls. Candidate metadata is not proof of a confirmed container until validated against real Firefox DOM evidence. No completion gate or execution permission changes are part of M3.1.
