# CLEA 1.0 协议规范

- 文档版本：1.1
- Task Protocol：CLEA 1.0
- Response Envelope：CLEA-RESPONSE 1.0
- 状态：当前实现基线

## 1. 目标与安全原则

CLEA 用于将助手明确提出的任务提案转换为本地可审查的候选任务，并在未来受控里程碑中交由 Host 独立验证。

1. 页面采集与任务识别分离：采集可见回复不代表其包含任务。
2. 只有完整符合本规范 Response Envelope 的助手回复才产生一个候选。
3. Envelope 和 Task DTO 都是不可信输入，不是签名、身份认证或授权凭证。
4. 扩展预检不替代 Host 独立验证。
5. 本地策略、用户确认和执行器状态优先于协议字段。
6. 当前执行能力保持关闭；解析不得调用 Native Messaging 或任何执行器。
7. 结果模式为 draft，不自动发送。

## 2. 助手回复识别：Response Envelope 1.0

ChatGPT 没有原生的 CLEA 任务标识。CLEA 定义自己的内容格式。ChatGPT DOM 中的消息标识只用于定位和关联回复，不代表任务意图或授权。

当助手提出任务时，**整条助手回复**必须符合以下两种形式之一：

- 原始 JSON 文本，首尾空白允许；
- 唯一一个完整 JSON 代码块，代码块外没有任何可见正文。

代码块语言标签可有可无，不依赖语言标签识别。代码块内容必须是完整 JSON 对象。

### 2.1 外层 Envelope

外层对象必须精确包含以下四个字段，不允许未知字段：

| 字段 | 固定值 / 类型 |
|---|---|
| protocol | `CLEA-RESPONSE` |
| version | `1.0` |
| message_type | `task_proposal` |
| task | 一个完整的 Task Protocol 1.0 对象 |

示例：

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

### 2.2 输入与拒绝规则

- `role` 必须严格为 `assistant`。
- `response_id` 必须为非空字符串，用于来源关联。
- `content` 必须恰好包含一个片段，片段类型只能是 `text` 或 `code`，且文本非空。
- 解析器只解析该片段的完整内容；仅移除首尾空白，不抽取子串、不拼接片段、不修复内容。
- 完整内容必须是一个 JSON object，禁止重复键、尾随内容、多个对象或截断内容。
- 多个 content 片段、多个代码块、解释文字、链接、图片、附件、表格或其他混合正文均不产生候选。
- 普通自然语言、普通 JSON、裸 Task DTO、代码示例、引用文本和用户消息均不产生候选。
- 不产生“已拒绝任务”记录；无效输入只是不产生 validated candidate。诊断信息不得成为任务输入。
- 每条助手回复最多产生一个候选。

### 2.3 稳定完成门禁

解析器只能接收完整且稳定的助手回复。采集记录必须同时满足 `status=observed` 与 `completion_status=confirmed`，并在内容稳定窗口后重新读取，核对 response_id、内容指纹和完成状态。`observed` 只表示内容已被采集，不代表生成已完成。当前适配器只能识别生成中的停止控件；控件消失时将 `completion_status` 设为 `unconfirmed`，而不是推断为 `confirmed`。因此，在实现并验证正向完成信号前，协议候选保持 fail closed。流式内容、未确认状态、空内容、指纹变化或完成状态丢失均不得产生候选。稳定窗口只是防抖措施，不可单独视为 ChatGPT 完成状态的权威来源。

## 3. Task Protocol 1.0（Envelope 内层 DTO）

Envelope 的 `task` 原样传递给现有 Task Manager / Host TaskRequestFactory。不得把外层 Envelope 传给 Host 作为任务 DTO。

### 必需字段

| 字段 | 类型 | 约束 |
|---|---|---|
| protocol | string | 固定 CLEA |
| version | string | 固定 1.0 |
| task_id | string | 8–128 字符，`[A-Za-z0-9._-]+` |
| task_type | string | command、file、code、git、data、workflow、python |
| title | string | 1–160 字符 |
| executor | string | powershell、git、python、file、data、workflow |
| action | string | 1–80 字符 |
| parameters | object | 动作参数对象 |

### 可选字段

| 字段 | 类型 | 约束 |
|---|---|---|
| description | string | 最多 2000 字符 |
| confirmation | string | required、recommended、none；仅为提案值 |
| result_mode | string | 仅 draft |
| timeout_seconds | integer | 1–600 |
| depends_on | string[] | 唯一字符串，最多 100 项，每项最多 128 字符 |
| metadata | object | 非执行性补充信息 |

### 3.1 预检资源限制

扩展预检与 Host 限制对齐；Host 是最终权威。当前边界包括：Task JSON UTF-8 总长不超过 64 KiB，最大深度 16，最大节点数 10,000，数组最多 256 项，单字符串 UTF-8 不超过 8 KiB。拒绝非有限数字、无效 Unicode、重复键和不符合字段/枚举约束的对象。

`git` task_type 必须使用 `git` executor；`python` task_type 必须使用 `python` executor。具体 action 和 parameters 仍须由 Host 对应动作 Schema 独立验证。

## 4. 任务类型与执行器基线

| task_type | executor | 初始动作范围 |
|---|---|---|
| command | powershell | 通用任意 Shell 默认关闭 |
| git | git | status、diff、log、branch_list |
| python | python | run_file，需路径与权限校验 |
| file | file | save_artifact、copy、move、unzip |
| data | data | json_validate、csv_inspect |
| workflow | workflow | 仅编排审核过的白名单子任务 |
| code | 由 Host 策略确定 | 不因类型声明自动开放 |

高风险动作（如推送、强制重置、删除、覆盖、安装软件和系统配置变更）不得默认开放。路径必须规范化并经过授权目录检查。

## 5. Task DTO 示例

以下是内层任务对象示例，不是可独立触发识别的助手回复。助手回复必须将其放入第 2 节定义的完整 Response Envelope。

```json
{
  "protocol": "CLEA",
  "version": "1.0",
  "task_id": "clea-task-20261218-001",
  "task_type": "git",
  "title": "检查仓库状态",
  "description": "读取指定仓库的工作区状态",
  "executor": "git",
  "action": "status",
  "parameters": {
    "working_directory": "D:\\workspace\\local_agent"
  },
  "confirmation": "required",
  "result_mode": "draft",
  "timeout_seconds": 60
}
```

## 6. 执行结果对象

```json
{
  "protocol": "CLEA",
  "version": "1.0",
  "message_type": "execution_result",
  "task_id": "clea-task-20261218-001",
  "status": "success",
  "executor": "git",
  "action": "status",
  "exit_code": 0,
  "started_at": "2026-12-18T08:01:00+08:00",
  "finished_at": "2026-12-18T08:01:02+08:00",
  "stdout": "On branch main",
  "stderr": "",
  "artifacts": [],
  "summary": "Git 仓库状态检查完成"
}
```

status 允许值：success、failed、timeout、cancelled、rejected、partial、interrupted。artifacts 建议包含 name、path、mime_type、size 和 sha256。不得未经用户同意将本地路径转换成网页可访问的 URL。

## 7. Extension 与 Native Host 消息信封

Native Messaging 传输层负责消息帧；应用层消息示例：

```json
{
  "message_type": "task_submit",
  "request_id": "req-001",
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
    }
  }
}
```

建议消息类型：hello / hello_ack、task_submit / task_ack、task_approve、task_cancel、task_status、execution_result、host_error、ping / pong。网页内容不得直接转发给本地 Shell。

## 8. 生命周期与幂等

Task Manager 生命周期独立于协议解析。解析成功最多创建 validated 候选，不表示后续状态已获准。

主要状态流：detected → validating → validated → pending_policy → pending_confirmation → approved → running → succeeded / failed / timed_out / partially_completed / interrupted → result_ready → draft_inserted / user_review。非法状态转换必须拒绝且不得修改任务。

- `task_id` 是任务逻辑身份；`response_id` 是来源消息身份，两者不可混用。
- 相同 task_id + 相同规范化 payload：保留一条任务记录，将新 response_id 加入来源集合。
- 相同 task_id + 不同 payload：保留原任务并记录冲突，不得替换。
- 重复 DOM 观察和响应重发不得重置生命周期状态或重复执行。

## 9. 本地安全策略优先级

允许执行（未来启用时）必须同时满足：协议有效、Host 独立校验通过、执行器已启用、动作在白名单、参数校验通过、本地权限允许、用户确认完成。任何模型字段均不能覆盖本地策略。

当前基线：
- 全局执行开关关闭；所有 executor disabled。
- 候选只读动作目录不代表已启用。
- 授权目录为空；路径逃逸、未受控符号链接、覆盖和删除拒绝。
- 网络访问、Shell 解释和管理员提权禁止。
- 所有任务要求本地确认。
- 资源上限：超时 60 秒、输出 1 MiB、并发 1。

## 10. 内层 Task JSON Schema 基线

以下 Schema 描述的是 `task` 字段，不是外层 Response Envelope。通过结构校验不代表策略允许或可以执行。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CLEA Task 1.0",
  "type": "object",
  "additionalProperties": false,
  "required": ["protocol", "version", "task_id", "task_type", "title", "executor", "action", "parameters"],
  "properties": {
    "protocol": { "const": "CLEA" },
    "version": { "const": "1.0" },
    "task_id": { "type": "string", "minLength": 8, "maxLength": 128, "pattern": "^[A-Za-z0-9._-]+$" },
    "task_type": { "enum": ["command", "file", "code", "git", "data", "workflow", "python"] },
    "title": { "type": "string", "minLength": 1, "maxLength": 160 },
    "description": { "type": "string", "maxLength": 2000 },
    "executor": { "enum": ["powershell", "git", "python", "file", "data", "workflow"] },
    "action": { "type": "string", "minLength": 1, "maxLength": 80 },
    "parameters": { "type": "object" },
    "confirmation": { "enum": ["required", "recommended", "none"] },
    "result_mode": { "const": "draft" },
    "timeout_seconds": { "type": "integer", "minimum": 1, "maximum": 600 },
    "depends_on": { "type": "array", "items": { "type": "string" }, "uniqueItems": true, "maxItems": 100 },
    "metadata": { "type": "object" }
  }
}
```

## 11. 验收条件

1. 普通聊天、普通 JSON、裸 Task DTO 不产生候选。
2. 只有完整合法 Response Envelope 产生且只产生一个 validated candidate。
3. 混合正文、多片段、多代码块、额外媒体内容和不完整回复 fail-closed。
4. 重复键、未知字段、错误版本、无效 task、超限输入均不产生候选。
5. 相同 task_id 不同 payload 被记录为冲突，不覆盖原任务。
6. 解析过程不调用 Native Messaging、Host 或 executor。
7. 用户确认和本地策略不能被协议字段绕过。
8. 执行结果如实记录，回填模式为 draft，不自动发送。
