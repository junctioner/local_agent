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

test("PowerShell review approval requires a second explicit authorization before approved", () => {
  const reviewed = {
    task_id: "clea-ps-review-task-001",
    status: "review_approved",
    source_kind: "powershell_code_block",
    review_decision: "approve",
    task: { executor: "powershell", action: "run_script", parameters: { script: "Get-Date" } }
  };
  const authorized = manager.CLEA_TASK_TRANSITION(reviewed, "approved", {
    actor: "user", action: "explicit_execution_authorization", execution_started: false
  });
  assert.equal(authorized.ok, true);
  assert.equal(authorized.task.status, "approved");
  assert.equal(authorized.task.state_history.at(-1).details.execution_started, false);
});

test("PowerShell review rejection cannot transition to approved", () => {
  const rejected = { task_id: "clea-ps-rejected-task-001", status: "rejected" };
  const result = manager.CLEA_TASK_TRANSITION(rejected, "approved");
  assert.equal(result.ok, false);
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


test("one Assistant response can own independent code-block and saved-file tasks", () => {
  const response = record("assistant:multi-task-response");
  const code = {
    status: "pending_confirmation",
    task_id: "clea-ps-assistant-multi-task-response-code-b0-a1b2c3d4",
    title: "PowerShell 代码块",
    source_kind: "powershell_code_block",
    language: "powershell",
    block_index: 0,
    raw: "Get-Host",
    task: {
      task_type: "command", title: "PowerShell 代码块", executor: "powershell",
      action: "run_script", parameters: { script: "Get-Host" },
      confirmation: "required", result_mode: "draft",
      metadata: { source_kind: "powershell_code_block", response_id: response.response_id }
    }
  };
  const filePath = "C:/Users/test/Downloads/CLEA/scripts/setup.ps1";
  const file = {
    status: "pending_confirmation",
    task_id: "clea-ps-file-assistant-multi-task-response-a1-d4c3b2a1",
    title: "PowerShell 文件：setup.ps1",
    source_kind: "powershell_file_attachment",
    language: "powershell",
    source_file: { name: "setup.ps1", local_path: filePath, acquisition_status: "saved" },
    raw: filePath,
    task: {
      task_type: "command", title: "PowerShell 文件：setup.ps1", executor: "powershell",
      action: "run_script_file", parameters: { script_path: filePath },
      confirmation: "required", result_mode: "draft",
      metadata: { source_kind: "powershell_file_attachment", response_id: response.response_id }
    }
  };

  const result = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [code, file], response);
  assert.equal(result.tasks.length, 2);
  assert.equal(result.conflicts.length, 0);
  assert.notEqual(result.tasks[0].task_id, result.tasks[1].task_id);
  assert.equal(
    result.tasks.map(item => item.source_kind).sort().join(","),
    "powershell_code_block,powershell_file_attachment"
  );
  assert.ok(result.tasks.every(item => item.response_id === response.response_id));
  assert.ok(result.tasks.every(item => item.status === "pending_confirmation"));
});


test("PowerShell code blocks from one response persist independently and deduplicate on replay", () => {
  const response = record("assistant:ps-multi-block");
  const scripts = [
    "Get-Host | Select-Object Name, Version",
    "Get-Date"
  ];
  const candidates = scripts.map((script, blockIndex) => ({
    status: "pending_confirmation",
    task_id: "clea-ps-assistant-ps-multi-block-code-b" + blockIndex + "-fingerprint" + blockIndex,
    title: "PowerShell block " + (blockIndex + 1),
    source_kind: "powershell_code_block",
    language: "powershell",
    block_index: blockIndex,
    raw: script,
    task: {
      task_type: "command",
      title: "PowerShell block " + (blockIndex + 1),
      executor: "powershell",
      action: "run_script",
      parameters: { script },
      confirmation: "required",
      result_mode: "draft",
      metadata: { source_kind: "powershell_code_block", response_id: response.response_id, block_index: blockIndex }
    }
  }));

  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], candidates, response);
  assert.equal(first.tasks.length, 2);
  assert.equal(first.conflicts.length, 0);
  assert.deepEqual(first.tasks.map(item => item.block_index), [0, 1]);
  assert.deepEqual(first.tasks.map(item => item.task.parameters.script), scripts);
  assert.ok(first.tasks.every(item => item.status === "pending_confirmation"));
  assert.ok(first.tasks.every(item => item.source_kind === "powershell_code_block"));

  const replay = manager.CLEA_TASK_UPSERT_CANDIDATES(
    first.tasks, first.conflicts, candidates,
    record(response.response_id, "2026-12-09T10:01:00.000Z")
  );
  assert.equal(replay.tasks.length, 2);
  assert.equal(replay.conflicts.length, 0);
  assert.deepEqual(replay.tasks.map(item => item.seen_count), [1, 1]);
  assert.deepEqual(replay.tasks.map(item => item.task.parameters.script), scripts);
});

test("revised PowerShell code in the same response creates a distinct task without overwriting the prior candidate", () => {
  const response = record("assistant:ps-revised-block");
  const makeCandidate = script => ({
    status: "pending_confirmation",
    task_id: "clea-ps-assistant-ps-revised-block-code-b0-" + script.length + "-" + script.replace(/\\W/g, ""),
    title: "PowerShell script",
    source_kind: "powershell_code_block",
    language: "powershell",
    block_index: 0,
    raw: script,
    task: {
      task_type: "command", title: "PowerShell script", executor: "powershell",
      action: "run_script", parameters: { script }, confirmation: "required", result_mode: "draft"
    }
  });
  const firstCandidate = makeCandidate("Get-Host");
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], [firstCandidate], response);
  const revisedCandidate = makeCandidate("Get-Date");
  const second = manager.CLEA_TASK_UPSERT_CANDIDATES(
    first.tasks, first.conflicts, [revisedCandidate],
    record(response.response_id, "2026-12-09T10:01:00.000Z")
  );
  assert.equal(second.tasks.length, 2);
  assert.deepEqual(second.tasks.map(item => item.task.parameters.script).sort(), ["Get-Date", "Get-Host"]);
  assert.ok(second.tasks.every(item => item.status === "pending_confirmation"));
});


test("PowerShell manual review approval is terminal and does not advance to execution", () => {
  const script = "Get-Host | Select-Object Name, Version";
  const candidateRecord = {
    status: "pending_confirmation",
    task_id: "clea-ps-review-approval-001",
    title: "PowerShell candidate",
    source_kind: "powershell_code_block",
    language: "powershell",
    raw: script,
    task: {
      task_type: "command", title: "PowerShell candidate", executor: "powershell",
      action: "run_script", parameters: { script },
      confirmation: "required", result_mode: "draft"
    }
  };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidateRecord], record("assistant:review-approval")
  );
  const approved = manager.CLEA_TASK_TRANSITION(first.tasks[0], "review_approved", {
    actor: "user", action: "manual_review", decision: "approve", execution_started: false
  });
  assert.equal(approved.ok, true);
  assert.equal(approved.task.status, "review_approved");
  assert.equal(approved.task.state_history.at(-1).details.execution_started, false);
  assert.equal(manager.CLEA_TASK_TRANSITION(approved.task, "running").ok, false);
});

test("PowerShell manual rejection moves a pending candidate to rejected", () => {
  const candidateRecord = {
    status: "pending_confirmation",
    task_id: "clea-ps-review-rejection-001",
    title: "PowerShell candidate",
    source_kind: "powershell_code_block",
    task: {
      task_type: "command", title: "PowerShell candidate", executor: "powershell",
      action: "run_script", parameters: { script: "Get-Date" },
      confirmation: "required", result_mode: "draft"
    }
  };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidateRecord], record("assistant:review-rejection")
  );
  const rejected = manager.CLEA_TASK_TRANSITION(first.tasks[0], "rejected", {
    actor: "user", action: "manual_review", decision: "reject", execution_started: false
  });
  assert.equal(rejected.ok, true);
  assert.equal(rejected.task.status, "rejected");
  assert.equal(rejected.task.state_history.at(-1).details.execution_started, false);
});


test("repeated response ingestion does not undo a PowerShell review decision", () => {
  const candidateRecord = {
    status: "pending_confirmation",
    task_id: "clea-ps-review-replay-001",
    title: "PowerShell candidate",
    source_kind: "powershell_code_block",
    language: "powershell",
    raw: "Get-Date",
    task: {
      task_type: "command", title: "PowerShell candidate", executor: "powershell",
      action: "run_script", parameters: { script: "Get-Date" },
      confirmation: "required", result_mode: "draft"
    }
  };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidateRecord], record("assistant:review-replay")
  );
  const reviewed = manager.CLEA_TASK_TRANSITION(first.tasks[0], "review_approved", {
    actor: "user", action: "manual_review", decision: "approve", execution_started: false
  });
  const reviewedTask = { ...reviewed.task, review_decision: "approve", execution_started: false };
  const replay = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [reviewedTask], [], [candidateRecord],
    record("assistant:review-replay", "2026-12-09T10:01:00.000Z")
  );
  assert.equal(replay.tasks.length, 1);
  assert.equal(replay.tasks[0].status, "review_approved");
  assert.equal(replay.tasks[0].review_decision, "approve");
  assert.equal(replay.tasks[0].execution_started, false);
  assert.equal(replay.tasks[0].task.parameters.script, "Get-Date");
});


test("a saved PowerShell file attachment can be manually reviewed without execution", () => {
  const localPath = "C:/Users/test/Downloads/CLEA/scripts/setup.ps1";
  const candidateRecord = {
    status: "pending_confirmation",
    task_id: "clea-ps-file-review-approval-001",
    title: "PowerShell 文件：setup.ps1",
    source_kind: "powershell_file_attachment",
    language: "powershell",
    source_file: {
      name: "setup.ps1",
      local_path: localPath,
      acquisition_status: "saved"
    },
    raw: localPath,
    task: {
      task_type: "command", title: "PowerShell 文件：setup.ps1", executor: "powershell",
      action: "run_script_file", parameters: { script_path: localPath },
      confirmation: "required", result_mode: "draft"
    }
  };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidateRecord], record("assistant:file-review-approval")
  );
  const approved = manager.CLEA_TASK_TRANSITION(first.tasks[0], "review_approved", {
    actor: "user", action: "manual_review", decision: "approve", execution_started: false
  });
  assert.equal(approved.ok, true);
  assert.equal(approved.task.status, "review_approved");
  assert.equal(approved.task.source_file.local_path, localPath);
  assert.equal(approved.task.task.parameters.script_path, localPath);
  assert.equal(approved.task.state_history.at(-1).details.execution_started, false);
  assert.equal(manager.CLEA_TASK_TRANSITION(approved.task, "running").ok, false);
});


test("PowerShell task group and code-block identity survive task persistence", () => {
  const response = record("assistant:group-persistence");
  const scripts = ["$value = 7", "$value * 6"];
  const candidates = scripts.map((script, index) => ({
    status: "pending_confirmation",
    task_id: "clea-ps-group-persist-b" + index,
    task_group_id: "clea-ps-group-assistant-group-persistence-a1b2c3d4",
    code_block_id: "clea-ps-block-" + index,
    block_sequence: index,
    block_index: index,
    title: "PowerShell block " + index,
    source_kind: "powershell_code_block",
    raw: script,
    task: {
      task_type: "command", title: "PowerShell block " + index,
      executor: "powershell", action: "run_script",
      parameters: { script }, confirmation: "required", result_mode: "draft",
      metadata: {
        task_group_id: "clea-ps-group-assistant-group-persistence-a1b2c3d4",
        code_block_id: "clea-ps-block-" + index,
        block_sequence: index
      }
    }
  }));

  const result = manager.CLEA_TASK_UPSERT_CANDIDATES([], [], candidates, response);
  assert.equal(result.tasks.length, 2);
  assert.equal(result.tasks[0].task_group_id, result.tasks[1].task_group_id);
  assert.notEqual(result.tasks[0].code_block_id, result.tasks[1].code_block_id);
  assert.deepEqual(result.tasks.map(task => task.block_sequence), [0, 1]);
  assert.ok(result.tasks.every(task => task.status === "pending_confirmation"));
});


test("PowerShell queue skip moves a pending candidate to skipped, not rejected", () => {
  const candidateRecord = {
    status: "pending_confirmation", task_id: "clea-ps-queue-skip-001",
    title: "PowerShell candidate", source_kind: "powershell_code_block", raw: "Get-Date",
    task: { task_type: "command", title: "PowerShell candidate", executor: "powershell",
      action: "run_script", parameters: { script: "Get-Date" },
      confirmation: "required", result_mode: "draft" }
  };
  const first = manager.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidateRecord], record("assistant:queue-skip")
  );
  const skipped = manager.CLEA_TASK_TRANSITION(first.tasks[0], "skipped", {
    actor: "user", action: "manual_review", decision: "skip", execution_started: false
  });
  assert.equal(skipped.ok, true);
  assert.equal(skipped.task.status, "skipped");
  assert.equal(manager.CLEA_TASK_TRANSITION(skipped.task, "review_approved").ok, false);
});
