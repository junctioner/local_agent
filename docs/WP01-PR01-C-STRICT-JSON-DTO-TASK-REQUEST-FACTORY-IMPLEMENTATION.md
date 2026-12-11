# WP01 PR01-C：Strict JSON、Transport DTO 与 TaskRequestFactory

- 工作包：WP01 E1
- 子任务：PR01-C
- 基线：PR01-B 已合并后的 main
- 性质：纯解析、传输 DTO、Task Protocol 1.0 到 Domain TaskRequest 的不可变转换
- 安全状态：execution_enabled=false；所有 Executor disabled；Production Credential Issuer Disabled

## 1. 权威来源

1. M2.10.6 §1–§2：Transport DTO 与 Domain Entity 分离、严格 JSON、不可变 JSON 值。
2. M2.10.6 §6.1–§6.4：重复键、非有限数字、DTO、TaskRequestFactory、ImmutableJsonObject。
3. M2.10.6 §4.4：SchemaFieldPath 的 ASCII/长度/RFC 6901 约束。
4. M2.10.9 WP04 §4.2、§5.1–§5.3：NativeRequest 精确字段、request_id、请求消息白名单和错误码兼容。
5. M2.10.9 WP04 §8.1–§8.3：Task Protocol 1.0 精确 required/optional 字段、未知字段拒绝、校验层次。
6. M2.4.4：既有 Task Protocol 字段、字段范围和 64 KiB 任务限制。
7. 现有 host/clea_native_host.py validate_task：既有 task_type/executor 词汇、Git/Python 一致性、title/action/description、confirmation/result_mode、timeout、depends_on 和 metadata 范围。

## 2. Strict JSON Parser

StrictJsonParser 仅接受 UTF-8 bytes，按以下顺序执行：

1. 输入字节上限；
2. 严格 UTF-8 decode；
3. object_pairs_hook 检测重复 object key；
4. parse_constant 与 parse_float 拒绝 NaN/Infinity 和浮点溢出；
5. JSON 语法及递归错误处理；
6. 顶层类型验证；
7. 深度、节点、数组长度、字符串/对象键 UTF-8 字节数检查。

默认 Native Messaging parser limits：

| 限制 | 值 |
|---|---:|
| 输入 bytes | 256 KiB |
| 嵌套深度 | 16 |
| 节点数 | 10,000 |
| 单数组项数 | 256 |
| 单字符串/对象键 | 8 KiB UTF-8 |

超限、重复键、非法 UTF-8、非法 Unicode surrogate 和非有限数均 fail closed。错误对象只携带稳定 code 与固定安全消息，不回显输入内容。

TaskRequestFactory 独立执行 64 KiB 任务大小预算。其紧凑 UTF-8 表示仅用于容量测量，不作为 canonical JSON 或 digest。Task payload 与 Native Messaging frame 限制分开，不能因为 frame 上限更大而放宽任务限制。

## 3. Native Messaging DTO

### Request

NativeRequest 是 frozen DTO，精确包含 protocol、version、message_type、request_id、payload：

- protocol 固定 CLEA-NM；
- version 必须为整数 1，拒绝 bool；
- request_id 转换为 RequestId，沿用 1–128 可打印 ASCII；
- message_type 仅允许 hello、ping、task_submit、task_get、task_result_get；
- payload 必须是 JSON object，递归冻结为 ImmutableJsonObject；
- hello/ping/task_submit/task_get/task_result_get 分别使用专用 payload DTO；
- Extension 不得提供 session_id、host_instance_id、授权状态或 Host capability 声明。

Hello payload 固定 supported_versions、extension_build、requested_capabilities；版本和 capability 数组拒绝重复项，capability 必须命中 Host allowlist。Ping 只允许可选有限数值 client_timestamp。Task query 只允许 task_id。Task submit 只允许 task 对象。

### Response

建立 hello_ack、pong、task_ack、task_query_ack、task_result_query_ack、host_error 六种独立 frozen payload DTO。NativeResponseFactory 负责 request_id 关联和 response message_type 映射。

所有成功 DTO 固定 execution_enabled=false；TaskResultQueryAckPayload 固定 execution_verified=false。响应不得序列化 Domain Entity、SQLite Row 或异常对象。Task query 只暴露允许的任务元数据；不会暴露 canonical payload 或 parameters。

## 4. ImmutableJsonObject

- dict 递归转换为只读 Mapping；
- list 递归转换为 tuple；
- 标量只允许 JSON null/bool/int/finite float/string；
- 不接受 bytes、set、datetime、Decimal、自定义对象或非有限数字；
- 不保留调用方 dict/list 引用；
- to_dict() 返回新的深拷贝，不能泄露内部容器。

## 5. TaskRequestFactory

### 5.1 精确字段

Required：

protocol、version、task_id、task_type、title、executor、action、parameters。

Optional：

description、confirmation、result_mode、timeout_seconds、depends_on、metadata。

任何未知字段都拒绝，包括值为 false/null 的 policy_evaluation、risk_level、resource_scope、approved、authorized、execution_allowed、executor_enabled、token、attempt_id、shell_command、process 和 working_directory_override。

### 5.2 既有字段范围

- protocol/version：精确 CLEA/1.0，不做转换；
- task_id：TaskId 既有正则和长度约束；
- task_type：command、file、code、git、data、workflow、python；
- executor：powershell、git、python、file、data、workflow；
- 已明确的一致性约束：git task 必须使用 git executor；python task 必须使用 python executor；
- title：1–160 字符且非空白；
- action：1–80 字符且非空白；
- description：可选，最多 2000 字符；
- confirmation：required、recommended、none；
- result_mode：仅 draft；
- timeout_seconds：严格 JSON integer，1–600，bool 拒绝；
- depends_on：最多 100 个字符串，单项最多 128 字符，拒绝重复；
- parameters/metadata：必须为 JSON object。

递归 JSON 值限制：深度 16、节点 10,000、单数组 256 项、单字符串/键 8 KiB UTF-8。上述限制为 Host 现有递归限制的兼容扩展，并新增数组/字符串字节上限。

### 5.3 Domain Mapping

- TaskRequest 是 frozen Domain Entity；
- parameters、metadata、validated_payload 都是 ImmutableJsonObject；
- depends_on 转换为 tuple；字段未出现时保留 None，不填默认值；
- 不静默改写协议字段、不强制转换类型、不加入 Extension policy verdict；
- SchemaFieldPath 使用 RFC 6901 fragment 和 ASCII percent encoding，不包含用户字段值或本机路径；
- TaskValidationError 仅暴露稳定既有错误码、SchemaFieldPath 和固定安全消息。

TaskRequestFactory 要求注入 TaskPayloadCanonicalizer。当前 PR 提供接口契约和测试替身；生产 RFC 8785/JCS 实现由 PR01-D 提供。测试替身仅用于单元测试，绝不用于生产 digest。

## 6. 错误码兼容

保留 WP04 已有对外错误码类别，不在 PR01-C 中改写现有 Native Host handler 的响应行为：

TASK_INVALID、TASK_FIELDS_INVALID、TASK_VERSION_UNSUPPORTED、TASK_ID_INVALID、TASK_TYPE_INVALID、TASK_TITLE_INVALID、TASK_EXECUTOR_INVALID、TASK_EXECUTOR_MISMATCH、TASK_ACTION_INVALID、TASK_PARAMETERS_INVALID、TASK_DESCRIPTION_INVALID、TASK_CONFIRMATION_INVALID、TASK_RESULT_MODE_INVALID、TASK_TIMEOUT_INVALID、TASK_DEPENDENCIES_INVALID、TASK_METADATA_INVALID、TASK_COMPLEXITY_LIMIT、TASK_JSON_INVALID、TASK_TOO_LARGE。

Transport parser 的内部细分错误在 NativeRequestFactory 边界映射为既有 INVALID_JSON 或 MESSAGE_TOO_LARGE。

## 7. 非目标与安全边界

本 PR 只新增 DTO、Strict JSON、ImmutableJsonObject、SchemaFieldPath、TaskRequestFactory 和测试。

不修改现有 host/clea_native_host.py、Native Messaging handler、Extension、TaskStore、SQLite、EventStore、UoW、Registry、ACL、DPAPI 或本机设置。不创建 TaskRecord，不签发/消费 Token，不创建 ExecutionAttempt，不调用任何 Executor，不启动进程。

## 8. 验收

- [ ] Strict JSON 拒绝重复键、NaN/Infinity、非法 UTF-8/Unicode 和所有超限对象。
- [ ] NativeRequest 精确验证五字段 Envelope 和消息白名单。
- [ ] Request/Response DTO frozen，字段固定，response 与 request_id 关联。
- [ ] 所有成功 Response 保持 execution_enabled=false；结果响应保持 execution_verified=false。
- [ ] ImmutableJsonObject 递归冻结且与输入对象脱离引用。
- [ ] TaskRequestFactory 严格执行 Task Protocol 1.0 字段/类型/范围校验。
- [ ] 未知字段即使值为 false/null 仍拒绝。
- [ ] TaskValidationError 包含稳定错误码和脱敏 SchemaFieldPath。
- [ ] TaskRequestFactory 通过注入 Canonicalizer，不在本 PR 引入非 JCS digest。
- [ ] 所有测试只在内存对象上运行；不访问真实数据库、不启动进程。
- [ ] 现有 Host 业务行为和所有执行开关不变。
