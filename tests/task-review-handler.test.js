const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/task-review-handler.js"), "utf8");

function harness(initialTasks = [], options = {}) {
  const state = { tasks: initialTasks, writes: 0, nativeCalls: 0, reviewerId: null, queue: Promise.resolve() };
  const browser = { storage: { local: {
    async get(key) { return key === "clea.protocolTasks" ? { [key]: state.tasks } : { [key]: state.reviewerId }; },
    async set(values) {
      if (values["clea.protocolTasks"]) {
        state.writes += 1;
        if (options.failWrite) throw new Error("storage unavailable");
        state.tasks = values["clea.protocolTasks"];
      }
      if (values["clea.reviewerId"]) state.reviewerId = values["clea.reviewerId"];
    }
  } } };
  const contract = {
    success(message, data) { return { ok: true, data }; },
    failure(message, code, messageText) { return { ok: false, error: { code, message: messageText } }; }
  };
  const sandbox = { globalThis: null, Date, Promise, console, crypto: { randomUUID: () => "12345678-1234-4234-8234-123456789abc" } };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox);
  const isExtensionPageSender = sender => Boolean(sender && sender.id === "clea@test" &&
    !sender.tab && sender.url === "moz-extension://clea/sidebar/sidebar.html");
  const handler = sandbox.CLEA_CREATE_TASK_REVIEW_HANDLER({
    browser, contract, transition: (task, status, details) => {
      if (task.status !== "pending_confirmation") return { ok: false, error: "invalid transition" };
      return { ok: true, task: { ...task, status,
        state_history: [...(task.state_history || []), { to: status, details }] } };
    },
    isExtensionPageSender,
    getWriteQueue: () => state.queue,
    setWriteQueue: queue => { state.queue = queue; },
    extensionBuild: "test-build",
    nativeMessaging: {
      async recordExtensionReviewApproval(runtime, build, hostTask, reviewerId, reviewedAt) {
        state.nativeCalls += 1;
        if (options.failNative) return { recorded: false, error: "NATIVE_HOST_UNAVAILABLE" };
        return { recorded: true, task_receipt: { request_revision: 1, task_digest: "a".repeat(64) },
          receipt: { authorization_record_id: "clea-auth-0001", task_id: hostTask.task_id,
            request_revision: 1, task_digest: "a".repeat(64), script_sha256: "b".repeat(64),
            reviewed_at_utc: reviewedAt, execution_started: false, execution_enabled: false } };
      },
      async closePowerShellGroupSession(runtime, build, groupId, reason) {
        state.closeCalls = (state.closeCalls || []);
        state.closeCalls.push({ groupId, reason });
        if (options.failClose) return { closed: false, error: "close failed" };
        return { closed: true, task_group_id: groupId, reason };
      }
    }
  });
  return { state, handler };
}

const sender = { id: "clea@test", url: "moz-extension://clea/sidebar/sidebar.html" };
const task = (overrides = {}) => ({
  task_id: "clea-ps-test-task-001", status: "pending_confirmation",
  source_kind: "powershell_code_block", execution_started: false,
  raw: "Get-Process", task: { executor: "powershell", action: "run_script", parameters: { script: "Get-Process" }, metadata: { source_kind: "powershell_code_block" } }, ...overrides
});
const message = (decision = "approve", taskId = "clea-ps-test-task-001") => ({
  payload: { task_id: taskId, decision }
});

test("rejects review messages not sent by an extension page", async () => {
  const { handler, state } = harness([task()]);
  const result = await handler(message(), { id: "clea@test", tab: { id: 7 }, url: "https://chatgpt.com/" });
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "UNTRUSTED_EXTENSION_MESSAGE");
  assert.equal(state.writes, 0);
});

test("approval persists review_approved without starting execution or calling Native Host", async () => {
  const { handler, state } = harness([task()]);
  const result = await handler(message(), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "review_approved");
  assert.equal(result.data.review_decision, "approve");
  assert.equal(result.data.execution_started, false);
  assert.equal(state.tasks[0].status, "review_approved");
  assert.equal(state.tasks[0].execution_started, false);
  assert.equal(state.writes, 1);
  assert.equal(state.nativeCalls, 1);
  assert.equal(state.tasks[0].host_review_receipt.authorization_record_id, "clea-auth-0001");
});

test("persists exact block identity with the independent Host review receipt", async () => {
  const identity = {
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1
  };
  const candidate = task({
    ...identity,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Process" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([candidate]);
  const result = await handler(message("approve"), sender);
  assert.equal(result.ok, true);
  assert.equal(state.tasks[0].reviewed_block_identity.present, true);
  assert.equal(state.tasks[0].reviewed_block_identity.valid, true);
  assert.equal(state.tasks[0].reviewed_block_identity.task_group_id, identity.task_group_id);
  assert.equal(state.tasks[0].reviewed_block_identity.code_block_id, identity.code_block_id);
  assert.equal(state.tasks[0].reviewed_block_identity.block_sequence, identity.block_sequence);
  assert.equal(state.tasks[0].host_review_receipt.task_id, candidate.task_id);
});

test("rejects mismatched top-level and task metadata block identity", async () => {
  const candidate = task({
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Process" },
      metadata: { source_kind: "powershell_code_block",
        task_group_id: "clea-ps-group-response-87654321",
        code_block_id: "clea-ps-block-task-12345678", block_sequence: 1 } }
  });
  const { handler, state } = harness([candidate]);
  const result = await handler(message("approve"), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_BLOCK_IDENTITY_INVALID");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.tasks[0].status, "pending_confirmation");
});

test("rejects stale or duplicate review requests after the first decision", async () => {
  const { handler, state } = harness([task()]);
  assert.equal((await handler(message("approve"), sender)).ok, true);
  const duplicate = await handler(message("reject"), sender);
  assert.equal(duplicate.ok, false);
  assert.equal(duplicate.error.code, "TASK_NOT_REVIEWABLE");
  assert.equal(state.tasks[0].status, "review_approved");
  assert.equal(state.tasks[0].review_decision, "approve");
  assert.equal(state.writes, 1);
  assert.equal(state.nativeCalls, 1);
});

test("rejects non-PowerShell tasks and invalid review decisions", async () => {
  const { handler, state } = harness([task({ source_kind: "protocol_task" })]);
  const notReviewable = await handler(message(), sender);
  assert.equal(notReviewable.error.code, "TASK_NOT_REVIEWABLE");
  const invalid = await handler(message("run"), sender);
  assert.equal(invalid.error.code, "TASK_REVIEW_DECISION_INVALID");
  assert.equal(state.writes, 0);
});


test("Host persistence failure leaves the task pending confirmation", async () => {
  const { handler, state } = harness([task()], { failNative: true });
  const result = await handler(message("approve"), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "HOST_REVIEW_PERSIST_FAILED");
  assert.equal(state.tasks[0].status, "pending_confirmation");
  assert.equal(state.writes, 0);
  assert.equal(state.nativeCalls, 1);
});

test("reject decisions remain local and do not call Host review persistence", async () => {
  const { handler, state } = harness([task()]);
  const result = await handler(message("reject"), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "rejected");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.closeCalls?.length || 0, 0);
});

test("rejecting a grouped PowerShell block closes its persistent task-group session", async () => {
  const identity = {
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1
  };
  const candidate = task({
    ...identity,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Process" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([candidate]);
  const result = await handler(message("reject"), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "rejected");
  assert.deepEqual(state.closeCalls, [{
    groupId: identity.task_group_id, reason: "task_group_cancelled"
  }]);
  assert.equal(state.tasks[0].status, "rejected");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.tasks[0].session_cleanup.status, "closed");
});

test("persists failed task-group session cleanup for rejected PowerShell blocks", async () => {
  const identity = {
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1
  };
  const candidate = task({
    ...identity,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Process" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([candidate], { failClose: true });
  const result = await handler(message("reject"), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "rejected");
  assert.equal(result.data.session_cleanup.closed, false);
  assert.equal(state.tasks[0].status, "rejected");
  assert.equal(state.tasks[0].session_cleanup.status, "failed");
  assert.equal(state.tasks[0].session_cleanup.reason, "task_group_cancelled");
  assert.equal(state.tasks[0].session_cleanup.error, "close failed");
  assert.equal(typeof state.tasks[0].session_cleanup.attempted_at, "string");
});

test("attachment approval is blocked until Host eligibility supports attachments", async () => {
  const { handler, state } = harness([task({ source_kind: "powershell_file_attachment" })]);
  const result = await handler(message("approve"), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_REVIEW_SOURCE_UNSUPPORTED");
  assert.equal(state.tasks[0].status, "pending_confirmation");
  assert.equal(state.nativeCalls, 0);
});

test("storage failure returns an error and does not poison the shared write queue", async () => {
  const { handler, state } = harness([task()], { failWrite: true });
  const result = await handler(message(), sender);
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "TASK_REVIEW_FAILED");
  await state.queue;
  assert.equal(state.queue instanceof Promise, true);
  assert.equal(state.tasks[0].status, "pending_confirmation");
});


test("skip records a distinct skipped state without invoking Host review or execution", async () => {
  const { handler, state } = harness([task()]);
  const result = await handler(message("skip"), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "skipped");
  assert.equal(result.data.review_decision, "skip");
  assert.equal(result.data.execution_started, false);
  assert.equal(state.tasks[0].status, "skipped");
  assert.equal(state.nativeCalls, 0);
  assert.equal(state.writes, 1);
});


test("skipping the final PowerShell block closes its task-group session", async () => {
  const identity = {
    task_group_id: "clea-ps-group-response-12345678",
    code_block_id: "clea-ps-block-task-12345678",
    block_sequence: 1
  };
  const firstBlock = task({
    task_id: "clea-ps-group-first-001",
    task_group_id: identity.task_group_id,
    code_block_id: "clea-ps-block-first-12345678",
    block_sequence: 0,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "$value = 1" },
      metadata: { source_kind: "powershell_code_block",
        task_group_id: identity.task_group_id,
        code_block_id: "clea-ps-block-first-12345678", block_sequence: 0 } }
  });
  const finalBlock = task({
    ...identity,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "Get-Date" },
      metadata: { source_kind: "powershell_code_block", ...identity } }
  });
  const { handler, state } = harness([firstBlock, finalBlock]);
  const result = await handler(message("skip", finalBlock.task_id), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "skipped");
  assert.deepEqual(state.closeCalls, [{
    groupId: identity.task_group_id, reason: "task_group_completed"
  }]);
});

test("skipping a non-final PowerShell block keeps its task-group session open", async () => {
  const groupId = "clea-ps-group-response-12345678";
  const firstIdentity = {
    task_group_id: groupId,
    code_block_id: "clea-ps-block-first-12345678",
    block_sequence: 0
  };
  const firstBlock = task({
    ...firstIdentity,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "$value = 1" },
      metadata: { source_kind: "powershell_code_block", ...firstIdentity } }
  });
  const finalBlock = task({
    task_id: "clea-ps-group-final-001",
    task_group_id: groupId,
    code_block_id: "clea-ps-block-final-12345678",
    block_sequence: 1,
    task: { executor: "powershell", action: "run_script",
      parameters: { script: "$value + 1" },
      metadata: { source_kind: "powershell_code_block",
        task_group_id: groupId,
        code_block_id: "clea-ps-block-final-12345678", block_sequence: 1 } }
  });
  const { handler, state } = harness([firstBlock, finalBlock]);
  const result = await handler(message("skip", firstBlock.task_id), sender);
  assert.equal(result.ok, true);
  assert.equal(result.data.status, "skipped");
  assert.equal(state.closeCalls?.length || 0, 0);
});
