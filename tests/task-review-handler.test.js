const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/task-review-handler.js"), "utf8");

function harness(initialTasks = [], options = {}) {
  const state = { tasks: initialTasks, writes: 0, nativeCalls: 0, queue: Promise.resolve() };
  const browser = { storage: { local: {
    async get(key) { return { [key]: state.tasks }; },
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
  const handler = sandbox.CLEA_CREATE_TASK_REVIEW_HANDLER({
    browser, contract, transition: (task, status, details) => {
      if (task.status !== "pending_confirmation") return { ok: false, error: "invalid transition" };
      return { ok: true, task: { ...task, status,
        state_history: [...(task.state_history || []), { to: status, details }] } };
    },
    isExtensionPageSender,
    getWriteQueue: () => state.queue,
    setWriteQueue: queue => { state.queue = queue; }
  });
  return { state, handler };
}

const sender = { id: "clea@test", url: "moz-extension://clea/sidebar/sidebar.html" };
const task = (overrides = {}) => ({
  task_id: "clea-ps-test-task-001", status: "pending_confirmation",
  source_kind: "powershell_code_block", execution_started: false,
  task: { executor: "powershell", action: "run_script" }, ...overrides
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
  assert.equal(state.nativeCalls, 0);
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
});

test("rejects non-PowerShell tasks and invalid review decisions", async () => {
  const { handler, state } = harness([task({ source_kind: "protocol_task" })]);
  const notReviewable = await handler(message(), sender);
  assert.equal(notReviewable.error.code, "TASK_NOT_REVIEWABLE");
  const invalid = await handler(message("run"), sender);
  assert.equal(invalid.error.code, "TASK_REVIEW_DECISION_INVALID");
  assert.equal(state.writes, 0);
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
