# M2 Response Envelope 1.0 测试计划

## 1. 自动化与静态检查

- [ ] Manifest 加载顺序正确：协议解析器先于 background。
- [ ] Parser 不含执行、文件系统、下载、Native Messaging 或网络调用。
- [ ] 仅 assistant response record 可进入识别流程。
- [ ] `response_id` 缺失、为空或非字符串时不产生候选。
- [ ] 内容必须恰好一个非空 text/code 片段。
- [ ] 仅完整原始 JSON 或唯一完整 JSON 代码块可产生候选。
- [ ] 外层字段必须恰好为 protocol、version、message_type、task。
- [ ] 外层常量必须分别符合 CLEA-RESPONSE、1.0、task_proposal。
- [ ] 内层 task 通过扩展预检，并与 Host 限制保持一致。
- [ ] 一个合法 Envelope 产生且只产生一个 validated candidate。
- [ ] 无效输入不创建 rejected task candidate。
- [ ] 同一 task_id + 同一 payload 幂等；同一 task_id + 不同 payload 形成冲突。
- [ ] 解析不触发 Native Messaging、策略授权、用户确认或执行。
- [ ] 候选与原始响应存储分离。

## 2. 正向用例

1. 纯文本片段包含完整合法 Envelope。
2. 唯一代码片段包含完整合法 Envelope，语言标签缺失。
3. 唯一代码片段包含完整合法 Envelope，语言标签存在但不是 JSON。
4. JSON 前后只有空白字符。
5. 合法 Envelope 的内层 task DTO 原样传递给 Task Manager。
6. 同一逻辑任务从不同 response_id 重复到达时只保留一个任务记录，并追加来源关联。

## 3. 负向用例

### 消息来源与完成状态
- user role、未知 role 不触发。
- 缺失或空 response_id 不触发。
- streaming 状态不触发。
- `status=observed` 但 `completion_status=unconfirmed` 不触发。
- 缺失 `completion_status` 不触发；只有显式 `completion_status=confirmed` 才允许进入 Envelope 解析。
- 停止生成控件消失只能得到 unconfirmed，不能升级为 confirmed。
- 稳定窗口内内容指纹变化时取消旧计时。
- 稳定窗口到期重新读取后，response_id、内容指纹或完成状态任一变化均不发布。
- 空内容和无法确认完成的记录不触发。

### 内容形态
- 普通说明文字、普通 JSON、裸 Task DTO 不触发。
- JSON 前后有解释文字不触发。
- 一个 text 片段加一个 code 片段不触发。
- 多个 code 片段不触发。
- 多个 JSON 对象、尾随字符、Markdown 文档、引用内容不触发。
- 链接、图片、附件、表格等额外 content item 不触发。
- 多个 content item 即使拼接后形成合法 JSON 也不触发。

### Envelope 与 JSON
- 缺少任一必需外层字段、出现未知外层字段均不触发。
- protocol、version、message_type 任一值错误均不触发。
- task 不是 object 不触发。
- JSON 语法错误、重复键、截断、超长输入不触发。
- 内层 task 缺字段、未知字段、类型错误、枚举错误均不触发。

### Host 对齐边界
- task 总字节数超过 64 KiB。
- 深度超过 16、节点超过 10,000、数组超过 256 项。
- 字符串 UTF-8 字节数超过 8 KiB。
- depends_on 超过 100 项、单项超过 128 字符或出现重复。
- 无效 Unicode、非有限数字和超出 timeout_seconds 边界。
- task_id、title、action 长度或格式越界。

## 4. Firefox 手工验收

1. 在 `about:debugging` 重新加载 CLEA 扩展。
2. 打开 ChatGPT，发送普通问题，确认没有协议候选。
3. 让助手仅输出符合 `docs/PROTOCOL.md` 的完整 Response Envelope（不要附加说明）。
4. 确认侧边栏只显示一个 validated candidate，展示 task_id、标题和来源 response_id。
5. 让助手输出前后带说明的 Envelope，确认不产生候选。
6. 让助手输出多个代码块或混合内容，确认不产生候选。
7. 测试流式回复，确认完成且稳定之前不产生候选。
8. 当前适配器没有正向完成证据时，确认助手回复即使稳定且停止生成控件已消失，也保持 unconfirmed，不产生候选；只有后续经验证的正向完成信号才能放行。
8. 刷新扩展，确认候选去重和来源关联正确。
9. 确认所有 executor 仍关闭，没有 Native Host 执行或本机副作用。

## 5. 安全边界

本测试计划只覆盖内容识别、结构预检、来源关联和去重。validated 仅表示输入通过当前结构检查，不代表 policy allow、授权、用户确认或执行许可。Host 必须继续独立验证。任何失败输入都不得通过提取 JSON 子串、忽略额外内容或拼接片段来“修复”为任务。
