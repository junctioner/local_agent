const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const source = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.js"), "utf8");

test("PowerShell execution is driven by the persistent editable command queue", () => {
  assert.match(source, /function renderPowerShellQueue\(tasks\)/);
  assert.match(source, /const current = powerShellQueueTasks\[0\] \|\| null/);
  assert.match(source, /powershellCommandDraft\.value = current\?\.task\?\.parameters\?\.script \|\| current\?\.raw \|\| ""/);
  assert.ok(source.includes('executePowerShellCommandButton.textContent = current ? "执行当前命令" : "执行命令"'));
  assert.match(source, /skipPowerShellCommandButton/);
});

test("edited draft is saved before Host review and execution authorization", () => {
  const updateIndex = source.indexOf("messageContract.TYPES.TASK_SCRIPT_UPDATE");
  const reviewIndex = source.indexOf('await sendPowerShellTaskMessage(messageContract.TYPES.TASK_REVIEW', updateIndex);
  const authorizeIndex = source.indexOf("messageContract.TYPES.TASK_EXECUTION_AUTHORIZE", reviewIndex);
  assert.ok(updateIndex >= 0, "edited draft must be persisted");
  assert.ok(reviewIndex > updateIndex, "Host review must follow the script update");
  assert.ok(authorizeIndex > reviewIndex, "execution authorization must follow Host review");
  assert.match(source, /task_id: task\.task_id, script/);
  assert.match(source, /decision: "approve"/);
});

test("skip advances the queue without using the reject decision", () => {
  const skipHandler = source.slice(source.indexOf('skipPowerShellCommandButton?.addEventListener'));
  assert.match(skipHandler, /decision: "skip"/);
  assert.match(skipHandler, /activePowerShellQueueTask = null/);
  assert.match(skipHandler, /await load\(\)/);
  assert.doesNotMatch(skipHandler, /decision: "reject"/);
});

test("pre-execution failures keep the current queue item pending for a safe retry", () => {
  assert.match(source, /队列已暂停，不会自动跳过/);
  assert.match(source, /当前脚本已锁定并通过审核/);
});


test("unknown results can leave the queue only after Host proves safe release and user acknowledges", () => {
  assert.match(source, /host_execution_result\?\.queue_release_safe === true/);
  const html = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.html"), "utf8");
  assert.match(html, /确认结果未知并继续/);
  assert.match(source, /queue_disposition: groupId\s*\?\s*"abandoned_unknown_session"/);
  assert.match(source, /queue_disposition: groupId\s*\?\s*"abandoned_unknown_session"/);
  assert.match(source, /不会修改执行记录，也不会重放命令/);
  assert.match(source, /task\.queue_disposition !== "abandoned_unknown_session"/);
  assert.match(source, /整个任务组已隔离/);
});

test("unsupported PowerShell attachments cannot be executed from the sidebar", () => {
  assert.match(source, /文件附件暂不支持执行/);
  assert.match(source, /executeButton\.disabled = true/);
});


test("PowerShell editor remains writable and executes standalone commands through Host-reviewed task flow", () => {
  const html = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.html"), "utf8");
  const handler = fs.readFileSync(
    path.join(__dirname, "../extension/task-execution-authorization-handler.js"), "utf8"
  );
  assert.match(html, /输入 PowerShell 命令；有捕获任务时显示队首命令/);
  assert.match(source, /powershellCommandDraft\.disabled = false/);
  assert.match(source, /if \(!task\) \{/);
  assert.match(source, /manual_terminal_session: true/);
  assert.match(source, /TASK_REVIEW/);
  assert.match(source, /TASK_EXECUTION_AUTHORIZE/);
  assert.match(handler, /task\.manual_terminal_session !== true/);
  assert.match(source, /clea\.powershellManualSession/);
});


test("cls and clear persist hidden PowerShell history IDs across sidebar reloads", () => {
  assert.ok(source.includes('const POWERSHELL_HIDDEN_HISTORY_KEY = "clea.powershellHiddenHistoryTaskIds"'));
  assert.ok(source.includes('[POWERSHELL_HIDDEN_HISTORY_KEY]: [...hiddenPowerShellHistoryTaskIds]'));
  assert.ok(source.includes('stored[POWERSHELL_HIDDEN_HISTORY_KEY]'));
  assert.ok(source.includes('hiddenPowerShellHistoryTaskIds.clear()'));
  assert.ok(source.includes('hiddenPowerShellHistoryTaskIds.has(card.dataset.taskId)'));
  assert.ok(source.includes('changes[POWERSHELL_HIDDEN_HISTORY_KEY]'));
});


test("interrupted PowerShell execution results are recovered before the queue advances", () => {
  assert.match(source, /NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY/);
  assert.match(source, /void recoverPowerShellExecutionResults\(tasks\)/);
  assert.match(source, /POWERSHELL_RESULT_RECOVERY_RETRY_MS/);
  assert.match(source, /执行结果未知；为防止重复执行，队列已暂停/);
  assert.match(source, /Host 尚未找到执行记录；不会自动重放/);
  assert.match(source, /!\["completed", "failed", "timed_out"\]\.includes\(task\.host_execution_result\?\.status\)/);
});

test("timed-out submitted execution exposes a result-query action without replay or unsafe skip", () => {
  assert.match(source, /current\.execution_intent\?\.execution_intent_id\s*\?\s*"查询执行结果"/);
  assert.match(source, /current\.status === "review_approved" && current\.execution_intent\?\.execution_intent_id/);
  const handlerStart = source.indexOf('executePowerShellCommandButton?.addEventListener("click"');
  const handlerEnd = source.indexOf('skipPowerShellCommandButton?.addEventListener("click"', handlerStart);
  const handler = source.slice(handlerStart, handlerEnd);
  assert.match(handler, /NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY/);
  assert.match(handler, /Host 已确认执行结果：/);
  assert.match(handler, /当前任务保留在队首/);
  assert.match(handler, /不会重新派发命令/);
  assert.ok(handler.indexOf("NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY") <
    handler.indexOf("TASK_EXECUTION_AUTHORIZE"));
  assert.match(source, /skipPowerShellCommandButton\.disabled = !current \|\|\s*current\.status !== "pending_confirmation"/);
});

test("PowerShell execution output can fill selected text or the full result into ChatGPT without sending", () => {
  assert.match(source, /className = "action-button powershell-fill-result"/);
  assert.match(source, /selection\.toString\(\)/);
  assert.match(source, /outputNode\.contains\(anchor\)/);
  assert.match(source, /selectedText\.length \? selectedText : displayedOutput/);
  assert.match(source, /messageContract\.TYPES\.COMPOSER_FILL/);
  assert.match(source, /未发送，请检查后手动发送/);
});
