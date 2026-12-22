const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/task-execution-authorization-handler.js"), "utf8"
);

function harness(initialTasks = [], options = {}) {
  const reviewerId = "clea-reviewer-12345678-1234-1234-1234-123456789012";
  const state = { tasks: initialTasks, writes: 0, nativeCalls: 0, executionCalls: 0, closeCalls: [], queue: Promise.resolve() };
  const browser = { runtime: {}, storage: { local: {
    async get(key) {
      if (key === "clea.reviewerId") return { [key]: reviewerId };
      return { [key]: state.tasks };
    },
    async set(values) {
      state.writes += 1;
      if (options.failWrite) throw new Error("storage unavailable");
      state.tasks = values["clea.protocolTasks"];
    }
  } } };
  const contract = {
    success(message, data) { return { ok: true, data }; },
    failure(message, code, messageText) { return { ok: false, error: { code, message: messageText } }; }
  };
  const sandbox = { globalThis: null, Date, Promise, console };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox);
  const isExtensionPageSender = sender => Boolean(sender && sender.id === "clea@test" &&
    !sender.tab && sender.url === "moz-extension://clea/sidebar/sidebar.html");
  const nativeMessaging = {
    async executeDevelopmentPowerShell(runtime, build, receipt) {
      state.executionCalls += 1;
      assert.equal(receipt.execution_intent_id, "host-execution-intent-0001");
      assert.equal(state.tasks[0].execution_intent.execution_intent_id,
        "host-execution-intent-0001", "execution intent must be persisted before dispatch");
      if (options.executionTransportFailure) {
        return { executed: false, error: "NATIVE_DISCONNECTED" };
      }
      if (options.executionFailure || options.executionFailureOnCall === state.executionCalls) {
        return { executed: true, result: {
          task_id: receipt.task_id, attempt_id: "clea-dev-attempt-test",
          status: "failed", exit_code: 1, stdout: "", stderr: "SCRIPT_FAILED",
          duration_ms: 5, permit_kind: "development_temporary",
          execution_verified: true, execution_enabled: false
        } };
      }
      return { executed: true, result: {
        task_id: receipt.task_id, attempt_id: "clea-dev-attempt-test",
        status: "completed", exit_code: 0, stdout: "CLEA_POWERSHELL_EXECUTION_OK",
        stderr: "", duration_ms: 5, permit_kind: "development_temporary",
        execution_verified: true, execution_enabled: false
      } };
    },
    async closePowerShellGroupSession(runtime, build, groupId, reason) {
      state.closeCalls.push({ groupId, reason });
      if (options.closeFailure) return { closed: false, error: "HOST_CLOSE_FAILED" };
      return { closed: true, task_group_id: groupId, reason };
    },
    async recordExecutionIntent(runtime, build, task, reviewReceipt, actor, requestedAt) {
      state.nativeCalls += 1;
      if (options.nativeFailure) return { recorded: false, error: "HOST_UNAVAILABLE" };
      assert.match(task.task_id, /^[A-Za-z0-9._-]{8,128}$/);
      assert.equal(reviewReceipt.authorization_record_id, "host-review-record-001");
      assert.equal(actor, reviewerId);
      return { recorded: true, receipt: {
        recorded: true, execution_intent_id: "host-execution-intent-0001",
        task_id: task.task_id, request_revision: 1, task_digest: "a".repeat(64),
        script_sha256: "b".repeat(64),
        review_authorization_record_id: "host-review-record-001",
        requested_at_utc: requestedAt, host_recorded_at_utc: requestedAt,
        execution_authorized: false, execution_started: false, execution_enabled: false
      } };
    }
  };
  if (options.executorUnavailable) delete nativeMessaging.executeDevelopmentPowerShell;
  const handler = sandbox.CLEA_CREATE_TASK_EXECUTION_AUTHORIZATION_HANDLER({
    browser, contract, isExtensionPageSender, nativeMessaging, extensionBuild: "test",
    getWriteQueue: () => state.queue,
    setWriteQueue: queue => { state.queue = queue; }
  });
  return { state, handler };
}

const sender = { id: "clea@test", url: "moz-extension://clea/sidebar/sidebar.html" };
const validTask = (overrides = {}) => {
  const script = "Get-Host | Select-Object Name, Version";
  return {
    task_id: "clea-ps-test-task-001", status: "review_approved",
    source_kind: "powershell_code_block", language: "powershell",
    review_decision: "approve", execution_started: false,
    raw: script, host_review_receipt: { recorded: true, authorization_record_id: "host-review-record-001" },
    task: { executor: "powershell", action: "run_script", parameters: { script } },
    ...overrides
  };
};
const message = taskId => ({ payload: { task_id: taskId || "clea-ps-test-task-001" } });

test("rejects execution-intent requests from non-extension senders", async () => {
  const { handler, state } = harness([validTask()]);
  const result = await handler(message(), { id: "clea@test", tab: { id: 1 }, url: "https://chatgpt.com/" });
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "UNTRUSTED_EXTENSION_MESSAGE");
  assert.equal(state.writes, 0);
  assert.equal(state.nativeCalls, 0);
});

test("executes once after Host records the explicit development temporary permit", async () => {
  const { handler, state } = harness([validTask()]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "review_approved");
  assert.equal(result.data.execution_intent_id, "host-execution-intent-0001");
  assert.equal(result.data.execution_authorized, false);
  assert.equal(result.data.execution_started, true);
  assert.equal(result.data.execution_enabled, false);
  assert.equal(result.data.execution_permit_kind, "development_temporary");
  assert.equal(result.data.execution_result.stdout, "CLEA_POWERSHELL_EXECUTION_OK");
  assert.equal(state.tasks[0].execution_intent.execution_intent_id, "host-execution-intent-0001");
  assert.equal(state.tasks[0].execution_permit_kind, "development_temporary");
  assert.equal(state.tasks[0].host_execution_result.exit_code, 0);
  assert.equal(state.tasks[0].execution_authorization, undefined);
  assert.equal(state.nativeCalls, 1);
  assert.equal(state.executionCalls, 1);
});

test("execution remains bound to the exact block identity reviewed earlier", async () => {
  const identity = {
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1
  };
  const candidate = validTask({
    ...identity,
    reviewed_block_identity: { present: true, valid: true, ...identity },
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Host | Select-Object Name, Version" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([candidate]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.task_group_id, identity.task_group_id);
  assert.equal(result.data.code_block_id, identity.code_block_id);
  assert.equal(result.data.block_sequence, 1);
  assert.equal(state.executionCalls, 1);
});

test("closes the shared session only after the final block in the group succeeds", async () => {
  const identity = { task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678", block_sequence: 1 };
  const first = validTask({ task_id: "clea-ps-first-block-0001", raw: "Write-Output first",
    task_group_id: identity.task_group_id, code_block_id: "clea-ps-block-task-aaaaaaaa", block_sequence: 0,
    reviewed_block_identity: { present: true, valid: true, task_group_id: identity.task_group_id,
      code_block_id: "clea-ps-block-task-aaaaaaaa", block_sequence: 0 },
    task: { executor: "powershell", action: "run_script", parameters: { script: "Write-Output first" },
      metadata: { source_kind: "powershell_code_block", task_group_id: identity.task_group_id,
        code_block_id: "clea-ps-block-task-aaaaaaaa", block_sequence: 0 } } });
  const last = validTask({ ...identity, raw: "Write-Output last",
    reviewed_block_identity: { present: true, valid: true, ...identity },
    task: { executor: "powershell", action: "run_script", parameters: { script: "Write-Output last" },
      metadata: { source_kind: "powershell_code_block", ...identity } } });
  const { handler, state } = harness([first, last]);
  const firstResult = await handler(message(first.task_id), sender);
  assert.equal(firstResult.ok, true);
  assert.equal(state.closeCalls.length, 0);
  const lastResult = await handler(message(last.task_id), sender);
  assert.equal(lastResult.ok, true);
  assert.deepEqual(state.closeCalls, [{ groupId: identity.task_group_id, reason: "task_group_completed" }]);
  assert.equal(lastResult.data.session_cleanup.closed, true);
});


test("a failed non-final block keeps its group session alive for the next queued block", async () => {
  const groupId = "clea-ps-group-response-failure-1234";
  const first = validTask({
    task_id: "clea-ps-first-failed-0001",
    raw: "Write-Output first",
    task_group_id: groupId,
    code_block_id: "clea-ps-block-first-00000001",
    block_sequence: 0,
    reviewed_block_identity: { present: true, valid: true, task_group_id: groupId,
      code_block_id: "clea-ps-block-first-00000001", block_sequence: 0 },
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Write-Output first" },
      metadata: { source_kind: "powershell_code_block", task_group_id: groupId,
        code_block_id: "clea-ps-block-first-00000001", block_sequence: 0 } }
  });
  const second = validTask({
    task_id: "clea-ps-second-success-001",
    raw: "Write-Output second",
    task_group_id: groupId,
    code_block_id: "clea-ps-block-second-00001",
    block_sequence: 1,
    reviewed_block_identity: { present: true, valid: true, task_group_id: groupId,
      code_block_id: "clea-ps-block-second-00001", block_sequence: 1 },
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Write-Output second" },
      metadata: { source_kind: "powershell_code_block", task_group_id: groupId,
        code_block_id: "clea-ps-block-second-00001", block_sequence: 1 } }
  });
  const { handler, state } = harness([first, second], { executionFailureOnCall: 1 });

  const failed = await handler(message(first.task_id), sender);
  assert.equal(failed.ok, true);
  assert.equal(failed.data.execution_result.status, "failed");
  assert.equal(state.tasks[0].host_execution_result.status, "failed");
  assert.equal(state.closeCalls.length, 0);

  const succeeded = await handler(message(second.task_id), sender);
  assert.equal(succeeded.ok, true);
  assert.equal(succeeded.data.execution_result.status, "completed");
  assert.deepEqual(state.closeCalls, [{ groupId, reason: "task_group_completed" }]);
  assert.equal(state.executionCalls, 2);
});

test("records a failed execution outcome and closes the final task-group session", async () => {
  const identity = { task_group_id: "clea-ps-group-response-87654321",
    code_block_id: "clea-ps-block-task-12345678", block_sequence: 0 };
  const candidate = validTask({ ...identity, raw: "Write-Output test",
    reviewed_block_identity: { present: true, valid: true, ...identity },
    task: { executor: "powershell", action: "run_script", parameters: { script: "Write-Output test" },
      metadata: { source_kind: "powershell_code_block", ...identity } } });
  const { handler, state } = harness([candidate], { executionFailure: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.execution_result.status, "failed");
  assert.deepEqual(state.closeCalls, [{ groupId: identity.task_group_id, reason: "task_group_completed" }]);
});

test("rejects execution when block identity differs from the reviewed identity", async () => {
  const candidate = validTask({
    task_group_id: "clea-ps-group-response-87654321",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1,
    reviewed_block_identity: {
      present: true, valid: true,
      task_group_id: "clea-ps-group-response-12345678",
      code_block_id: "clea-ps-block-task-12345678",
      block_sequence: 1
    },
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Host | Select-Object Name, Version" },
      metadata: { source_kind: "powershell_code_block",
        task_group_id: "clea-ps-group-response-87654321",
        code_block_id: "clea-ps-block-task-12345678", block_sequence: 1 } }
  });
  const { handler, state } = harness([candidate]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_BLOCK_IDENTITY_REVIEW_MISMATCH");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.executionCalls, 0);
});

test("rejects tasks that have not passed manual review or were rejected", async () => {
  const { handler } = harness([validTask({ status: "pending_confirmation", review_decision: null })]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_NOT_EXECUTION_ELIGIBLE");
});

test("rejects attachments and non-PowerShell tasks", async () => {
  const attachment = validTask({ task_id: "clea-ps-attachment-task-001", source_kind: "powershell_file_attachment" });
  const nonPowerShell = validTask({ task_id: "clea-non-ps-task-0001", task: { executor: "git", action: "status", parameters: {} } });
  const { handler } = harness([attachment, nonPowerShell]);
  assert.equal((await handler(message(attachment.task_id), sender)).ok, false);
  assert.equal((await handler(message(nonPowerShell.task_id), sender)).ok, false);
});

test("rejects a changed script whose captured raw content no longer matches", async () => {
  const changed = validTask({ raw: "Get-Date" });
  const { handler } = harness([changed]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_NOT_EXECUTION_ELIGIBLE");
});

test("rejects duplicate local intent after the Host receipt is stored", async () => {
  const { handler, state } = harness([validTask()]);
  assert.equal((await handler(message(), sender)).ok, true);
  const second = await handler(message(), sender);
  assert.equal(second.ok, false);
  assert.equal(second.error.code, "TASK_NOT_EXECUTION_ELIGIBLE");
  assert.equal(state.writes, 2);
  assert.equal(state.nativeCalls, 1);
  assert.equal(state.executionCalls, 1);
});


test("executor preflight failure does not persist a one-shot Host execution intent", async () => {
  const { handler, state } = harness([validTask()], { executorUnavailable: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "NATIVE_EXECUTOR_UNAVAILABLE");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.executionCalls, 0);
  assert.equal(state.writes, 0);
  assert.equal(state.tasks[0].status, "review_approved");
  assert.equal(state.tasks[0].execution_intent, undefined);
  assert.equal(state.tasks[0].host_execution_result, undefined);
});

test("Host failure leaves the reviewed task unchanged", async () => {
  const { handler, state } = harness([validTask()], { nativeFailure: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "HOST_EXECUTION_INTENT_PERSIST_FAILED");
  assert.equal(state.writes, 0);
  assert.equal(state.tasks[0].status, "review_approved");
  assert.equal(state.nativeCalls, 1);
  assert.equal(state.executionCalls, 0);
});

test("local receipt persistence failure prevents PowerShell dispatch after Host intent commit", async () => {
  const { handler, state } = harness([validTask()], { failWrite: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_EXECUTION_AUTHORIZATION_FAILED");
  await state.queue;
  assert.equal(state.tasks[0].status, "review_approved");
  assert.equal(state.executionCalls, 0);
});


test("an unconfirmed Native Messaging outcome is persisted as unknown and is not treated as a command failure", async () => {
  const identity = { task_group_id: "clea-ps-group-response-uncertain1",
    code_block_id: "clea-ps-block-task-uncertain1", block_sequence: 0 };
  const candidate = validTask({ ...identity, raw: "Write-Output uncertain",
    reviewed_block_identity: { present: true, valid: true, ...identity },
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Write-Output uncertain" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([candidate], { executionTransportFailure: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.execution_result.status, "unknown");
  assert.equal(state.tasks[0].execution_intent.execution_intent_id, "host-execution-intent-0001");
  assert.equal(state.tasks[0].host_execution_result.status, "unknown");
  assert.equal(state.tasks[0].execution_outcome, "unknown");
  assert.equal(state.closeCalls.length, 0);
  assert.equal(state.executionCalls, 1);
});
