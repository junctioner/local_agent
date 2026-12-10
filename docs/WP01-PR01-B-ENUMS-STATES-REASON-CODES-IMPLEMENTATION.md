# WP01 PR01-B：枚举、状态机与 ReasonCode Registry

- 工作包：WP01 E1
- 子任务：PR01-B
- 基线：PR01-A 已合并后的 main
- 性质：共享 Domain 契约实现；不接入 Host 业务流程
- 安全状态：execution_enabled=false；所有 Executor disabled；Production Credential Issuer Disabled

## 1. 规范优先级与来源

本实现遵循以下权威来源，不创建第二套状态或错误码语义：

1. M2.10.6 §5.1–§5.3：WP01 Domain Enum、ReasonCode Registry 元数据和状态转换 API 要求。
2. M2.7.3 §4.2–§4.4、§5.1–§5.2.1：TaskState、AttemptState、事件触发条件及终态保护。
3. M2.7.2 §4.1–§4.3：AuthorizationState、凭证生命周期、R1/R2 单阶段与 R3/R4 双阶段确认路径。
4. M2.8.2 §1–§3：Task/Authorization/Token/Attempt 三层状态映射与五事件消费事务。
5. M2.7.4：超时、中断、幂等和恢复不变量。
6. M2.9.6 §4.4.1：v1 Enum Catalog、嵌套对象枚举及 Event Envelope 约束。
7. M2.9.4 §5.1.1、§9.5：Host Policy Catalog 内置 fail-closed 规则和策略原因码。
8. M2.9.5 §12.4、§13：凭证生命周期、Host Session Restart 和授权原因码。
9. M2.10.10 WP05 §9.5、§11：资源解析失败原因码及策略拒绝行为。
10. M2.10.11 WP06 §12：授权、确认、Challenge、Secret、Token 的稳定 ReasonCode 集合。
11. M2.10.12 WP07 §7.3–§7.6：Evidence source trust 使用固定 ReasonCode。
12. M2.10.13 WP08 §5–§7：恢复分类及 Host Session Restart 规则。

旧版 M2.7.4 恢复分类与后续 WP08 的统一分类存在差异。本实现采用 WP08 明确列出的 RecoveryClassification；旧版术语不混入同一枚举。

## 2. Domain Enum Catalog

本 PR 建立独立类型，不复用含义相近的 Enum：

- TaskState、AuthorizationState、TokenState、AttemptState；
- RecoveryClassification、HostRecoveryState；
- RiskLevel、ConfirmationLevel、PolicyDecision、EventOutcome；
- TaskRequestSourceType、ExecutionProgressSourceType、ResultSourceType、EvidenceSourceType、ActorType、EventSource；
- SideEffectStatus、EvidenceType、ExecutionBlocker；
- PromptStage、CancelStage、ExpirationStage、ReplayType、TimeoutType、ClockSource、ProgressType；
- RecoveryTrigger、ShutdownReason、FailureType、ConflictType、SignalType；
- VerificationProfile、RedactionProfile、HashAlgorithm、NewAttemptEligibility；
- ResourceType、ObjectKind、ChallengeResult。

VALIDATING 是 WP05 明确规定的 Application 内存工作阶段，不是持久化 TaskState；CANCEL_SIGNAL_SENT 与 STOP_CONFIRMED 是事件/观察事实，不是 TaskState 或 AttemptState。来源类型保持彼此独立。未知枚举值一律拒绝。

## 3. ReasonCode Registry

### 3.1 已明确命名的规范原因码

当前 Registry 收录 44 个在已审阅规范中明确命名的代码：

- M2.7.1：EXECUTOR_NOT_ALLOWED、ACTION_NOT_ALLOWED、UNKNOWN_PARAMETERS、PARAMETER_TYPE_INVALID、PARAMETER_OUT_OF_RANGE、RESOURCE_SCOPE_MISSING、RESOURCE_SCOPE_INVALID、PATH_OUTSIDE_AUTHORIZED_ROOT、RESOURCE_REPARSE_POINT_DENIED、RISK_LEVEL_NOT_ALLOWED、GLOBAL_EXECUTION_DISABLED、POLICY_UNAVAILABLE、POLICY_VERSION_UNSUPPORTED。
- M2.7.2 / M2.9.5：USER_CANCELLED_AFTER_ISSUANCE、HOST_SESSION_RESTARTED、AUTHORIZATION_SESSION_LOST。
- M2.7.3 / M2.9.6 / WP08：PROCESS_CREATE_FAILED。
- WP06（承接 M2.9.5）：AUTHORIZATION_NOT_ELIGIBLE、AUTHORIZATION_ALREADY_ACTIVE、AUTHORIZATION_TASK_STALE、AUTHORIZATION_POLICY_STALE、AUTHORIZATION_RESOURCE_STALE、CONFIRMATION_VIEW_INVALID、CONFIRMATION_VIEW_INCOMPLETE、CONFIRMATION_RENDERER_UNAVAILABLE、CHALLENGE_INVALID、CHALLENGE_EXPIRED、CHALLENGE_REPLAYED、UI_SESSION_MISMATCH、HOST_SESSION_MISMATCH、CONFIRMATION_STAGE_INVALID、CONFIRMATION_INTERACTION_INVALID、SECRET_UNAVAILABLE、SECRET_CORRUPT、SECRET_CONTEXT_MISMATCH、SECRET_VERSION_UNSUPPORTED、TOKEN_INVALID、TOKEN_EXPIRED、TOKEN_REVOKED、TOKEN_ALREADY_CONSUMED、TOKEN_BINDING_MISMATCH、EXECUTION_DISABLED。
- WP05：RESOURCE_IDENTITY_CHANGED、RESOURCE_UNAVAILABLE。

代码不携带路径、命令、堆栈、凭据或用户正文。safe_message_key 与机器码分离。所有当前 retryable 均为 false；该字段只是分类，绝不授权自动重试。Secret/Token 类原因码标记为 restricted，不能向不可信 UI 暴露内部凭证状态。

### 3.2 Event Scope

每项 ReasonCode 均带 owning_domain、allowed_event_types、safe_message_key、retryable、sensitivity、introduced_schema_version 和 deprecation metadata。事件适用范围在 parse_reason_code(value, event_type) 中强制验证。未知 code、自由文本、已注册但事件不匹配的 code 均 fail closed。

ExecutionBlocker 是单独的三值枚举，不得当作 ReasonCode；POLICY_UNAVAILABLE 等策略原因解释决策，GLOBAL_EXECUTION_DISABLED 等阻断项解释当前为何不能执行。两者语义不得合并。

## 4. 状态机约束

- Task 状态按 M2.7.3/M2.8.2 主要转换矩阵实现；不把授权子状态复制成 TaskState。
- AUTHORIZED → EXECUTION_PENDING 仅由 execution.start_requested 触发，表示完整 token/attempt/idempotency/五事件消费事务已提交，不代表进程已启动。
- EXECUTION_PENDING → FAILED 只允许 execution.start_failed，该事件要求 Host 明确观察进程创建 API 失败且确认进程未创建。
- EXECUTION_PENDING → RUNNING 只允许 execution.started。
- UNKNOWN 不等于失败或可重试；只有 task.recovered 可按恢复证据投影到已确认终态。
- RECOVERY_REQUIRED 只能由 task.recovered 按可信恢复证据解除。
- DENIED、SUCCEEDED、FAILED、CANCELLED、TIMED_OUT、INTERRUPTED、AUTHORIZATION_EXPIRED、CREDENTIAL_EXPIRED、AUTHORIZATION_REVOKED 不允许普通转换覆盖。
- Authorization R1/R2 只能单阶段确认；R3/R4 必须独立风险提示和最终确认；R5 无确认放行路径。
- Token 只允许 ISSUED → CONSUMED/EXPIRED/REVOKED；终态不可复活。
- Attempt 每次独立；START_REQUESTED → FAILED 必须由 execution.start_failed，且不得以 PID NOT_FOUND、权限拒绝或缺少启动回执推断。

## 5. 实现范围与非目标

本 PR 仅新增 Domain Enum、纯状态转换校验器、ReasonCode Registry、Domain errors、单元测试和本说明文档。

不修改：
- host/clea_native_host.py 或现有 Native Messaging handler；
- TaskStore、SQLite schema、Migration、EventStore 或 UoW；
- Firefox Extension、Native Messaging 协议、Settings/Policy 运行行为；
- Native Host 注册、Registry、ACL、DPAPI、用户目录或系统配置；
- 任何 Executor、Credential Issuer、Token 签发/消费或进程启动。

## 6. 验收

- [ ] Domain Enum 来自权威值域；未知值拒绝。
- [ ] Task/Authorization/Token/Attempt 转换仅接受显式合法边。
- [ ] R1/R2 与 R3/R4 确认路径不可混用；R5 不存在放行路径。
- [ ] 终态不可静默覆盖；恢复只通过指定恢复事件。
- [ ] ReasonCode Registry 覆盖本 PR 审阅来源中明确命名的 44 项代码。
- [ ] 未知 ReasonCode、自由文本和错误事件范围均拒绝。
- [ ] ReasonCode 与 ExecutionBlocker 分离。
- [ ] 所有测试只使用内存值；不启动进程、不访问真实数据库。
- [ ] 所有执行开关仍关闭。

## 7. 已知限制

部分权威字段只要求“固定 ReasonCode”，但没有列出具体值，例如部分 unknown_reason、failure_reason、trust_reason 和 WP07 trust_notes。本 PR 不为这些未命名槽位发明代码；在权威来源补充具体命名并经单独审查前，不能将未列出的代码写入 Registry。当前实现只接受已明确命名的 44 项代码，后续可通过受控 PR 扩充。
