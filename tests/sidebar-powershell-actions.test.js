const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const source = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.js"), "utf8");

test("PowerShell execution is driven by the persistent editable command queue", () => {
  assert.match(source, /function renderPowerShellQueue\(tasks\)/);
  assert.match(source, /const current = powerShellQueueTasks\[0\] \|\| null/);
  assert.match(source, /powershellCommandDraft\.value = current\?\.task\?\.parameters\?\.script \|\| current\?\.raw \|\| ""/);
  assert.match(source, /executePowerShellCommandButton\.textContent = "执行当前命令"/);
  assert.match(source, /skipPowerShellCommandButton/);
  assert.doesNotMatch(source, /executeButton\.textContent = executionResult/);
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

test("execution failures pause the current queue item", () => {
  assert.match(source, /队列已暂停，不会自动跳过/);
  assert.match(source, /当前脚本已锁定并通过审核/);
});

test("unsupported PowerShell attachments cannot be executed from the sidebar", () => {
  assert.match(source, /文件附件暂不支持执行/);
  assert.match(source, /executeButton\.disabled = true/);
});
