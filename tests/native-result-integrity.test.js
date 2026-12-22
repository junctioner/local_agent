const test = require("node:test");
const assert = require("node:assert/strict");
const { createHash, webcrypto } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/native-messaging.js"),
  "utf8"
);

function stableJson(value) {
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return "[" + value.map(stableJson).join(",") + "]";
  return "{" + Object.keys(value).sort().map(key =>
    JSON.stringify(key) + ":" + stableJson(value[key])
  ).join(",") + "}";
}

function createPort(onRequest) {
  const messages = new Set();
  const disconnects = new Set();
  return {
    onMessage: {
      addListener: listener => messages.add(listener),
      removeListener: listener => messages.delete(listener)
    },
    onDisconnect: {
      addListener: listener => disconnects.add(listener),
      removeListener: listener => disconnects.delete(listener)
    },
    postMessage(request) {
      onRequest(request, response => queueMicrotask(() => {
        for (const listener of [...messages]) listener(response);
      }));
    },
    disconnect() {
      for (const listener of [...disconnects]) listener();
    }
  };
}

function loadClient(runtime) {
  const sandbox = {
    browser: { runtime },
    crypto: webcrypto,
    TextEncoder,
    Uint8Array,
    setTimeout,
    clearTimeout,
    Date,
    Number,
    Object,
    Array,
    Error,
    queueMicrotask
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_NATIVE_MESSAGING;
}

function makeResult() {
  return {
    task_id: "clea-mock-m26-20261210-01",
    result_id: "clea-mock-result-0123456789abcdef",
    outcome: "completed",
    summary: "[MOCK ONLY] Synthetic completion.",
    output: "No command was executed.",
    error: "",
    result_kind: "mock",
    source: "host_internal",
    execution_verified: false
  };
}

function makeHash(result) {
  return createHash("sha256").update(stableJson(result), "utf8").digest("hex");
}

async function queryWithResult(result, suppliedHash) {
  const taskId = result.task_id;
  const port = createPort((request, respond) => {
    if (request.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
        request_id: request.request_id,
        payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: request.payload.requested_capabilities, execution_enabled: false
        }
      });
      return;
    }
    respond({
      protocol: "CLEA-NM", version: 1, message_type: "task_result_query_ack",
      request_id: request.request_id,
      payload: {
        found: true, task_id: taskId, result,
        result_sha256: suppliedHash,
        recorded_at: "2026-12-10T00:00:00Z",
        execution_verified: false, execution_enabled: false
      }
    });
  });
  const runtime = { connectNative: () => port };
  return loadClient(runtime).queryTaskResult(runtime, "test-build", taskId);
}

test("Native Messaging verifies a valid canonical SHA256 result digest", async () => {
  const result = makeResult();
  const queried = await queryWithResult(result, makeHash(result));
  assert.equal(queried.found, true);
  assert.equal(queried.result.result_kind, "mock");
  assert.equal(queried.execution_verified, false);
  assert.equal(queried.execution_enabled, false);
});

test("Native Messaging rejects a result whose SHA256 does not match its content", async () => {
  const result = makeResult();
  const queried = await queryWithResult(result, "0".repeat(64));
  assert.equal(queried.found, false);
  assert.match(queried.error, /NATIVE_TASK_RESULT_HASH_MISMATCH/);
});

test("Native Messaging rejects a result with unknown fields before accepting its digest", async () => {
  const result = { ...makeResult(), command: "must-not-be-present" };
  const queried = await queryWithResult(result, makeHash(result));
  assert.equal(queried.found, false);
  assert.match(queried.error, /NATIVE_TASK_RESULT_QUERY_INVALID/);
});
