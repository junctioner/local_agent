const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.join(__dirname, "../extension");
const sandbox = { globalThis: {}, Date, Set, JSON, Array, Object, Number, String, RegExp };
for (const file of ["task-manager.js", "policy-rules.js", "policy-evaluator.js", "policy-task-bridge.js"]) {
  vm.runInNewContext(fs.readFileSync(path.join(root, file), "utf8"), sandbox);
}
const api = sandbox.globalThis;

function makeTask() {
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-policy-bridge-001",
    task_type: "git", title: "检查仓库状态", executor: "git", action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required", result_mode: "draft"
  };
  return {
    task_key: task.task_id, task_id: task.task_id, title: task.title, task,
    status: "validated", error: null, source_response_ids: ["response-1"],
    state_history: [{ from: null, to: "validated", at: "2026-12-09T10:00:00.000Z", details: { source: "protocol_parser" } }]
  };
}

test("deny policy result transitions validated task to rejected and persists reason", () => {
  const result = api.CLEA_POLICY_APPLY_TO_TASKS([makeTask()]);
  assert.equal(result[0].status, "rejected");
  assert.equal(result[0].policy_evaluation.code, "NO_AUTHORIZED_ROOTS");
  assert.equal(result[0].policy_evaluation.execution_allowed, false);
  assert.equal(result[0].policy_evaluation.requires_confirmation, true);
  assert.match(result[0].error, /授权目录/);
  assert.equal(result[0].state_history.at(-1).from, "validated");
  assert.equal(result[0].state_history.at(-1).to, "rejected");
});

test("allow_candidate transitions to pending_policy but never grants execution", () => {
  api.CLEA_POLICY_EVALUATE = () => ({ decision: "allow_candidate", code: "CANDIDATE_POLICY_MATCH", message: "候选规则匹配", execution_allowed: true, requires_confirmation: false });
  const result = api.CLEA_POLICY_APPLY_TO_TASKS([makeTask()]);
  assert.equal(result[0].status, "pending_policy");
  assert.equal(result[0].policy_evaluation.decision, "allow_candidate");
  assert.equal(result[0].policy_evaluation.execution_allowed, false);
  assert.equal(result[0].policy_evaluation.requires_confirmation, true);
});

test("repeated observation does not re-evaluate or regress a policy-rejected task", () => {
  api.CLEA_POLICY_EVALUATE = () => ({ decision: "deny", code: "NO_AUTHORIZED_ROOTS", message: "no roots" });
  const first = api.CLEA_POLICY_APPLY_TO_TASKS([makeTask()]);
  const calls = { count: 0 };
  api.CLEA_POLICY_EVALUATE = () => { calls.count += 1; throw new Error("must not run again"); };
  const merged = api.CLEA_TASK_UPSERT_CANDIDATES(first, [], [{ status: "validated", task_id: makeTask().task_id, title: makeTask().title, task: makeTask().task }], { response_id: "response-2", role: "assistant", captured_at: "2026-12-09T10:01:00.000Z" });
  const second = api.CLEA_POLICY_APPLY_TO_TASKS(merged.tasks);
  assert.equal(second.length, 1);
  assert.equal(second[0].status, "rejected");
  assert.equal(second[0].source_response_ids.length, 2);
  assert.equal(second[0].policy_evaluation.code, "NO_AUTHORIZED_ROOTS");
  assert.equal(calls.count, 0);
});

test("missing or throwing evaluator fails closed", () => {
  api.CLEA_POLICY_EVALUATE = () => { throw new Error("evaluator crash"); };
  const result = api.CLEA_POLICY_APPLY_TO_TASKS([makeTask()]);
  assert.equal(result[0].status, "rejected");
  assert.equal(result[0].policy_evaluation.code, "POLICY_EVALUATION_UNAVAILABLE");
  assert.equal(result[0].policy_evaluation.execution_allowed, false);
});

test("non-validated records are left untouched", () => {
  const advanced = { ...makeTask(), status: "pending_confirmation" };
  const result = api.CLEA_POLICY_APPLY_TO_TASKS([advanced]);
  assert.equal(result[0].status, "pending_confirmation");
  assert.equal(result[0].policy_evaluation, undefined);
});


test("PowerShell code-block candidates bypass validated-task policy transition and remain review-only", () => {
  const script = "\nGet-Host | Select-Object Name, Version\n";
  const candidate = {
    task_key: "clea-ps-review-only-001",
    task_id: "clea-ps-review-only-001",
    title: "PowerShell code block",
    status: "pending_confirmation",
    source_kind: "powershell_code_block",
    language: "powershell",
    block_index: 0,
    raw: script,
    task: {
      task_type: "command",
      title: "PowerShell code block",
      executor: "powershell",
      action: "run_script",
      parameters: { script },
      confirmation: "required",
      result_mode: "draft"
    }
  };
  api.CLEA_POLICY_EVALUATE = () => {
    throw new Error("PowerShell review-only candidate must not enter validated policy evaluation");
  };

  const result = api.CLEA_POLICY_APPLY_TO_TASKS([candidate]);
  assert.equal(result[0].status, "pending_confirmation");
  assert.equal(result[0].source_kind, "powershell_code_block");
  assert.equal(result[0].task.parameters.script, script);
  assert.equal(result[0].policy_evaluation, undefined);
  assert.equal(result[0].task.confirmation, "required");
});


test("manually review-approved PowerShell candidates remain outside policy and execution paths", () => {
  const reviewed = {
    ...makeTask(),
    task_id: "clea-ps-reviewed-policy-001",
    status: "review_approved",
    source_kind: "powershell_code_block",
    review_decision: "approve",
    execution_started: false,
    task: {
      task_type: "command", title: "PowerShell candidate", executor: "powershell",
      action: "run_script", parameters: { script: "Get-Host" },
      confirmation: "required", result_mode: "draft"
    }
  };
  api.CLEA_POLICY_EVALUATE = () => {
    throw new Error("review_approved candidate must not enter policy evaluation");
  };
  const result = api.CLEA_POLICY_APPLY_TO_TASKS([reviewed]);
  assert.equal(result[0].status, "review_approved");
  assert.equal(result[0].review_decision, "approve");
  assert.equal(result[0].execution_started, false);
  assert.equal(result[0].policy_evaluation, undefined);
});
