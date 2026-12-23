const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const read = file => fs.readFileSync(path.join(__dirname, "..", file), "utf8");

function createHarness() {
  const data = {};
  let listener;
  const calls = [];
  const browser = {
    runtime: {
      id: "clea-test-extension",
      getURL: value => "moz-extension://clea-test-extension/" + value,
      onMessage: { addListener(fn) { listener = fn; } }
    },
    storage: { local: {
      async get(keys) {
        if (typeof keys === "string") return { [keys]: data[keys] };
        if (Array.isArray(keys)) return Object.fromEntries(keys.map(key => [key, data[key]]));
        return { ...data };
      },
      async set(value) { Object.assign(data, value); }
    } },
    tabs: { query: async () => [] }
  };
  const sandbox = {
    browser, URL, TextEncoder, Date, Set, Map, WeakMap, Promise,
    console: { error() {}, warn() {}, info() {}, debug() {} }
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(read("extension/message-contract.js"), sandbox);
  vm.runInNewContext(read("extension/protocol-parser.js"), sandbox);
  sandbox.CLEA_TASK_UPSERT_CANDIDATES = (_tasks, _conflicts, candidates) => {
    calls.push(Array.from(candidates));
    return { tasks: Array.from(candidates), conflicts: [] };
  };
  sandbox.CLEA_POLICY_APPLY_TO_TASKS = tasks => tasks;
  vm.runInNewContext(read("extension/background.js"), sandbox);
  return { data, calls, contract: sandbox.CLEA_MESSAGE_CONTRACT,
    send: (message, sender) => listener(message, sender) };
}

function envelope() {
  return {
    protocol: "CLEA-RESPONSE", version: "1.0", message_type: "task_proposal",
    task: {
      protocol: "CLEA", version: "1.0", task_id: "clea-observation-test-001",
      task_type: "git", title: "检查仓库状态", executor: "git", action: "status",
      parameters: { working_directory: "D:\\workspace\\demo" },
      confirmation: "required", result_mode: "draft"
    }
  };
}
function makeRecord(completionStatus) {
  const responseId = "assistant:observation-test";
  const contentHash = "observation-hash-1";
  const record = {
    role: "assistant", response_id: responseId, status: "observed",
    completion_status: completionStatus, content_hash: contentHash,
    content: [{ type: "text", text: JSON.stringify(envelope()) }]
  };
  if (completionStatus === "confirmed") {
    record.completion_evidence = {
      schema_version: 1, decision: "confirmed", response_id: responseId,
      content_hash: contentHash, rule_id: "test-positive-signal",
      signals: [{ type: "verified_target_response_signal" }],
      confirmed_at: "2026-12-19T00:00:00.000Z"
    };
  } else {
    record.completion_evidence = null;
  }
  return record;
}
function sender() {
  return { id: "clea-test-extension", url: "https://chatgpt.com/c/test",
    tab: { id: 7, url: "https://chatgpt.com/c/test" } };
}

test("unconfirmed protocol-shaped response is stored only as a display observation", async () => {
  const h = createHarness();
  const record = makeRecord("unconfirmed");
  const message = h.contract.request(h.contract.TYPES.RESPONSE_UPSERT, { record });
  const result = await h.send(message, sender());
  assert.equal(result.ok, true);
  assert.equal(h.data["clea.protocolObservations"].length, 1);
  assert.equal(h.data["clea.protocolObservations"][0].outcome, "pending_confirmation");
  assert.equal(h.data["clea.protocolObservations"][0].title, "检查仓库状态");
  assert.equal(h.data["clea.responses"][0].protocol_diagnostic.outcome, "pending_confirmation");
  assert.deepEqual(h.calls[0], []);
  assert.deepEqual(h.data["clea.protocolTasks"], []);
});

test("later independently confirmed response removes its pending observation and creates a validated candidate", async () => {
  const h = createHarness();
  const unconfirmed = makeRecord("unconfirmed");
  await h.send(h.contract.request(h.contract.TYPES.RESPONSE_UPSERT, { record: unconfirmed }), sender());
  const confirmed = makeRecord("confirmed");
  const result = await h.send(h.contract.request(h.contract.TYPES.RESPONSE_UPSERT, { record: confirmed }), sender());
  assert.equal(result.ok, true);
  assert.equal(h.data["clea.protocolObservations"].length, 0);
  assert.equal(h.calls[1].length, 1);
  assert.equal(h.calls[1][0].task_id, "clea-observation-test-001");
  assert.equal(h.data["clea.protocolTasks"][0].task_id, "clea-observation-test-001");
});
