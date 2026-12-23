const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/task-manager.js"), "utf8");
const sandbox = { globalThis: {}, Date, Set, JSON, Array, Object };
vm.runInNewContext(source, sandbox);
const manager = sandbox.globalThis;

function candidate(overrides = {}) {
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-test-task-001",
    task_type: "git", title: "检查仓库状态", executor: "git", action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required", result_mode: "draft"
  };
  return { status: "validated", task_id: task.task_id, title: task.title, task, raw: JSON.stringify(task), ...overrides };
}

function record(responseId, capturedAt = "2026-12-09T10:00:00.000Z") {
  return { response_id: responseId, conversation_id: "conversation-test", role: "assistant", captured_at: capturedAt };
}

test("same task_id and same payload across responses is merged", () => {
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [candidate()], record("response-1"));
  const second = manager.CLEA_TASK_UPSERT_CANDIDATES(first.tasks, first.conflicts, [candidate()], record("response-2", "2026-12-09T10:01:00.000Z"));
  assert.equal(second.tasks.length, 1);
  assert.equal(second.tasks[0].task_id, "clea-test-task-001");
  assert.equal(second.tasks[0].source_response_ids.length, 2);
  assert.equal(second.tasks[0].seen_count, 2);
  assert.equal(second.conflicts.length, 0);
});

test("same task_id with different payload creates conflict without replacing original", () => {
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [candidate()], record("response-1"));
  const changed = candidate();
  changed.task = { ...changed.task, title: "不同内容的任务" };
  changed.title = changed.task.title;
  const second = manager.CLEA_TASK_UPSERT_CANDIDATES(first.tasks, first.conflicts, [changed], record("response-2"));
  assert.equal(second.tasks.length, 1);
  assert.equal(second.tasks[0].title, "检查仓库状态");
  assert.equal(second.conflicts.length, 1);
  assert.equal(second.conflicts[0].status, "conflict");
});

test("duplicate observation does not reset an advanced task state", () => {
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [candidate()], record("response-1"));
  const moved = manager.CLEA_TASK_TRANSITION(first.tasks[0], "pending_policy");
  assert.equal(moved.ok, true);
  const second = manager.CLEA_TASK_UPSERT_CANDIDATES([moved.task], [], [candidate()], record("response-1", "2026-12-09T10:02:00.000Z"));
  assert.equal(second.tasks[0].status, "pending_policy");
});

test("illegal state transitions are rejected", () => {
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [candidate()], record("response-1"));
  const moved = manager.CLEA_TASK_TRANSITION(first.tasks[0], "running");
  assert.equal(moved.ok, false);
  assert.match(moved.error, /不允许的状态转换/);
});

test("rejected protocol blocks are retained as response-scoped records", () => {
  const rejected = { status: "rejected", task_id: "clea-bad-task-001", title: "无效协议", error: "缺少必需字段：executor", raw: "{ invalid" };
  const result = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [rejected], record("response-1"));
  assert.equal(result.tasks.length, 1);
  assert.equal(result.tasks[0].status, "rejected");
  assert.equal(result.tasks[0].task, null);
  assert.equal(result.tasks[0].task_key, "rejected:response-1:block:0");
});

test("M2.1 stored task records migrate without false ID conflicts", () => {
  const legacy = { task_key: "clea-test-task-001", response_id: "old-response", task_id: "clea-test-task-001", status: "validated", task: candidate().task, title: "检查仓库状态" };
  const result = manager.CLEA_TASK_UPSERT_CANDIDATES([legacy], [], [candidate()], record("new-response"));
  assert.equal(result.tasks.length, 1);
  assert.equal(result.conflicts.length, 0);
  assert.equal(result.tasks[0].source_response_ids.length, 2);
  assert.equal(result.tasks[0].status, "validated");
});

test("a completed streaming block replaces its temporary rejected placeholder", () => {
  const partial = { status: "rejected", title: "未完成协议块", error: "缺少结束标记", raw: "{..." };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [partial], record("stream-response"));
  const second = manager.CLEA_TASK_UPSERT_CANDIDATES(first.tasks, [], [candidate()], record("stream-response", "2026-12-09T10:00:01.000Z"));
  assert.equal(second.tasks.length, 1);
  assert.equal(second.tasks[0].status, "validated");
});

test("PowerShell response candidates remain pending manual confirmation", () => {
  const script = "Get-Host | Select-Object Name, Version";
  const powershellCandidate = {
    status: "pending_confirmation",
    task_id: "clea-ps-assistant-test-b0",
    title: "Get-Host | Select-Object Name, Version",
    source_kind: "powershell_code_block",
    language: "powershell",
    block_index: 0,
    raw: script,
    task: {
      task_type: "command",
      title: "Get-Host | Select-Object Name, Version",
      executor: "powershell",
      action: "run_script",
      parameters: { script },
      confirmation: "required",
      result_mode: "draft"
    }
  };
  const result = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [powershellCandidate], record("assistant:test"));
  assert.equal(result.tasks.length, 1);
  assert.equal(result.tasks[0].status, "pending_confirmation");
  assert.equal(result.tasks[0].source_kind, "powershell_code_block");
  assert.equal(result.tasks[0].task.parameters.script, script);
  assert.equal(result.tasks[0].policy_evaluation, undefined);
});
