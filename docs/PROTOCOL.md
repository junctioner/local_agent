# CLEA 1.0 协议规范

- 文档版本：1.0
- 协议标识：`CLEA`
- 状态：V1 协议基线

## 1. 目标与原则

CLEA（ChatGPT Local Execution Agent）协议用于描述 AI 响应中明确要求本地代理处理的任务，以及本地代理执行后的结果。

1. **全量采集、协议触发**：扩展可采集 ChatGPT 页面中可观察到的全部响应；只有通过 CLEA 协议验证的任务才进入执行流程。
2. **协议不授予权限**：协议中的确认字段只是 AI 的建议，不能覆盖本地安全策略。
3. **默认人工确认**：V1 所有有副作用的任务均须用户确认。
4. **可审计、可去重**：每个任务具有唯一 task_id。
5. **结构化通信**：扩展、本地代理和执行器之间使用 JSON。
6. **失败如实回传**：不得将失败、超时或部分完成伪装为成功。

## 2. 协议封装

AI 响应使用明确标记包裹 JSON：

```text
[[CLEA:BEGIN]]
{
  "protocol": "CLEA",
  "version": "1.0",
  "task_id": "task-20261209-001",
  "task_type": "git",
  "title": "检查仓库状态",
  "executor": "git",
  "action": "status",
  "parameters": {
    "working_directory": "D:\\workspace\\project"
  },
  "confirmation": "required",
  "result_mode": "draft"
}
[[CLEA:END]]
```

标记是 CLEA 定义的可见纯文本，不是 ChatGPT 内置元数据。标记内 JSON 必须完整且可解析。一个响应可包含零个或多个协议块；V1 建议每个协议块只包含一个可独立确认的任务。

协议解析器从助手消息的普通文本和代码块内容中读取标记。只有同时出现完整、精确的 BEGIN/END 标记且内部 JSON 校验通过，才形成 validated 候选。普通 JSON、没有完整边界的代码块，以及仅在说明文字中提及字段的内容均不得触发。HTML 注释边界已废弃。

## 3. 通用任务对象

### 必需字段

| 字段 | 类型 | 说明 |
|---|---|---|
| protocol | string | 固定为 CLEA |
| version | string | V1 固定为 1.0 |
| task_id | string | 唯一任务标识 |
| task_type | string | command、file、code、git、data、workflow、python |
| title | string | 用户可读任务标题 |
| executor | string | powershell、git、python、file、data、workflow |
| action | string | 执行器内动作 |
| parameters | object | 动作参数 |

### 可选字段

| 字段 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| description | string | 空 | 任务说明 |
| confirmation | string | required | AI 建议值，不授予权限 |
| result_mode | string | draft | V1 固定 draft |
| timeout_seconds | integer | 60 | 建议超时，仍受本地上限限制 |
| depends_on | string[] | [] | 前置任务 ID |
| metadata | object | {} | 非执行性补充信息 |

顶层未知字段应拒绝或产生兼容性告警，避免拼写错误被静默忽略。

## 4. V1 任务类型与执行器

| task_type | executor | 初始动作 |
|---|---|---|
| command | powershell | 受控模板动作；通用任意 Shell 默认关闭 |
| git | git | status、diff、log、branch_list |
| python | python | run_file（需路径、目录和权限校验） |
| file | file | save_artifact、copy、move、unzip |
| data | data | json_validate、csv_inspect |
| workflow | workflow | 仅编排已审核的白名单子任务 |

高风险动作如 git push、reset --hard、删除、覆盖、安装软件和系统配置变更不得默认开放。路径必须规范化并经过授权目录检查。

## 5. 协议任务示例

```json
{
  "protocol": "CLEA",
  "version": "1.0",
  "task_id": "task-20261209-001",
  "task_type": "git",
  "title": "检查仓库状态",
  "description": "读取指定仓库的工作区状态",
  "executor": "git",
  "action": "status",
  "parameters": {
    "working_directory": "D:\\workspace\\project"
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
  "task_id": "task-20261209-001",
  "status": "success",
  "executor": "git",
  "action": "status",
  "exit_code": 0,
  "started_at": "2026-12-09T08:01:00+08:00",
  "finished_at": "2026-12-09T08:01:02+08:00",
  "stdout": "On branch main",
  "stderr": "",
  "artifacts": [],
  "summary": "Git 仓库状态检查完成"
}
```

status 允许值：
- success
- failed
- timeout
- cancelled
- rejected
- partial
- interrupted

artifacts 为结果文件数组，建议每项包含 name、path、mime_type、size 和 sha256。路径只用于本地界面展示，不应未经用户同意转换成网页可访问的本地文件 URL。

## 7. 扩展与 Native Host 消息信封

请求示例：

```json
{
  "message_type": "task_submit",
  "request_id": "req-001",
  "task": {
    "protocol": "CLEA",
    "version": "1.0",
    "task_id": "task-20261209-001",
    "task_type": "git",
    "title": "检查仓库状态",
    "executor": "git",
    "action": "status",
    "parameters": {
      "working_directory": "D:\\workspace\\project"
    }
  }
}
```

响应示例：

```json
{
  "message_type": "task_ack",
  "request_id": "req-001",
  "task_id": "task-20261209-001",
  "accepted": true,
  "status": "pending_confirmation",
  "message": "任务已进入待确认队列"
}
```

建议消息类型：
- hello / hello_ack
- task_submit / task_ack
- task_approve
- task_cancel
- task_status
- execution_result
- host_error
- ping / pong

Native Messaging 传输层负责消息帧；CLEA 信封负责应用层语义。网页内容不得直接转发给本地 Shell。

## 8. 状态机

```text
DETECTED -> VALIDATING -> PENDING_CONFIRMATION
PENDING_CONFIRMATION -> APPROVED -> RUNNING
RUNNING -> SUCCESS | FAILED | TIMEOUT | PARTIAL
VALIDATING -> REJECTED
PENDING_CONFIRMATION -> CANCELLED
APPROVED -> CANCELLED（尚未启动时）
```

状态转换由本地 Task Manager 控制。页面刷新不得导致已执行任务重新执行。

## 9. 幂等与去重
- task_id 在本地任务库中建立唯一约束。
- 已存在的 task_id 再次提交时返回原状态，不重复执行。
- 同一消息 DOM 重复渲染不能生成重复任务。
- 如需再次执行，必须生成新的 task_id，并在界面明确显示为新任务。

## 10. 安全策略优先级

最终执行许可：

```text
允许执行 =
协议有效
AND 执行器已启用
AND 动作在白名单
AND 参数校验通过
AND 本地权限允许
AND 用户确认
```

以下策略不可由协议覆盖：
- 不自动提权。
- 不执行未经批准的任意命令。
- 不允许路径逃逸出授权目录。
- 删除、覆盖、上传、推送和系统配置变更需要明确确认。
- 设置本地超时、输出大小、并发数和文件大小上限。
- 敏感输出在回填前应进行检查或脱敏。

## 11. JSON Schema 基线

以下为通用任务外壳 Schema。实际实现还必须为每个 executor/action 定义独立参数 Schema；通过通用 Schema 不代表任务已获准执行。

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "CLEA Task 1.0",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "protocol", "version", "task_id", "task_type",
    "title", "executor", "action", "parameters"
  ],
  "properties": {
    "protocol": { "const": "CLEA" },
    "version": { "const": "1.0" },
    "task_id": {
      "type": "string",
      "minLength": 8,
      "maxLength": 128,
      "pattern": "^[A-Za-z0-9._-]+$"
    },
    "task_type": {
      "enum": ["command", "file", "code", "git", "data", "workflow", "python"]
    },
    "title": { "type": "string", "minLength": 1, "maxLength": 160 },
    "description": { "type": "string", "maxLength": 2000 },
    "executor": {
      "enum": ["powershell", "git", "python", "file", "data", "workflow"]
    },
    "action": { "type": "string", "minLength": 1, "maxLength": 80 },
    "parameters": { "type": "object" },
    "confirmation": { "enum": ["required", "recommended", "none"] },
    "result_mode": { "const": "draft" },
    "timeout_seconds": { "type": "integer", "minimum": 1, "maximum": 600 },
    "depends_on": {
      "type": "array",
      "items": { "type": "string" },
      "uniqueItems": true
    },
    "metadata": { "type": "object" }
  }
}
```

## 12. 版本兼容
- 不认识的主版本：拒绝执行，保留原始响应供诊断。
- 同主版本小版本：仅在向后兼容时接受。
- 扩展和 Native Host 均报告支持的协议版本。
- 协议升级提供迁移说明和测试样例。

## 13. V1 验收条件
1. 合法协议块可识别和解析。
2. 普通文本、普通 JSON 和代码块不会触发执行。
3. 缺字段、未知执行器和非法参数会被拒绝。
4. 相同 task_id 不会重复执行。
5. AI 声明无需确认不能绕过本地策略。
6. 执行结果具有统一结构和真实状态。
7. 结果回填模式为 draft，绝不自动发送。


## 14. M2.2.1 task lifecycle and deduplication baseline

The extension-side task manager maintains a lifecycle state separately from protocol parsing. In M2.2.1, ingestion may create only `validated` or `rejected` records. Later states are defined for controlled future milestones; defining a state does not enable the corresponding operation.

Allowed transitions:

| From | Allowed next states |
|---|---|
| detected | validating, rejected |
| validating | validated, rejected |
| validated | pending_policy, rejected, cancelled |
| pending_policy | pending_confirmation, rejected, cancelled |
| pending_confirmation | approved, rejected, cancelled |
| approved | running, cancelled |
| running | succeeded, failed, timed_out, partially_completed, interrupted |
| succeeded / failed / timed_out / partially_completed / interrupted | result_ready |
| result_ready | draft_inserted, user_review |
| draft_inserted | user_review |

Rejected, cancelled, and user_review are terminal in this baseline. Invalid transitions must be rejected and must not mutate the task. Every accepted transition appends a timestamped state-history entry.

### Idempotency rules

1. `task_id` is the global logical task identity, not a response-scoped identity.
2. Same `task_id` plus identical canonical task payload: retain one task record and add the new `response_id` to `source_response_ids`.
3. Same `task_id` plus different payload: retain the original task unchanged and append a conflict record to `clea.protocolTaskConflicts`. The conflicting payload is never substituted for the original.
4. Repeated observation must preserve the current lifecycle state; it must not reset a task to `validated`.
5. A rejected block without a usable task identity is stored with a response-and-block-scoped key.
6. Task identity conflicts are visible in the sidebar and explicitly marked as prohibited from execution.

Storage keys:
- `clea.protocolTasks`: canonical task records and response-scoped rejected records.
- `clea.protocolTaskConflicts`: task ID collision records.
- `source_response_ids`: all captured response IDs that supplied the same identical task.

These are extension-local bookkeeping rules only. M2.2.1 does not authorize, approve, execute, or dispatch tasks.


## 15. M2.3.1 本地执行策略基线

`extension/policy-rules.js` 定义只读策略目录，当前不执行策略判定：

- 默认拒绝；全局执行开关关闭。
- 候选只读动作：Git `status`、`diff`、`log`、`branch_list`；Data `json_validate`、`csv_inspect`。
- 所有 executor 仍为 disabled。File、Python、PowerShell、Workflow 和通用 command 暂不开放。
- 授权目录为空；路径逃逸、符号链接（在安全解析实现前）、覆盖、删除均拒绝。
- 网络访问、Shell 解释和管理员提权禁止。
- 所有任务要求本地确认，协议字段不能覆盖本地确认策略。
- 资源上限：超时 60 秒、输出 1 MiB、并发 1。

本节只定义策略基线，不代表任务已获准执行。M2.3.2 负责评估器，后续独立里程碑负责用户确认和执行通道。