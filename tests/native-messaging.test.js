const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createHash, webcrypto } = require("node:crypto");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/native-messaging.js"),
  "utf8"
);

function loadClient(mockBrowser) {
  const sandbox = {
    browser: mockBrowser,
    crypto: webcrypto,
    TextEncoder,
    Uint8Array,
    setTimeout,
    clearTimeout,
    Date,
    Number,
    Object,
    Set,
    Error,
    queueMicrotask
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_NATIVE_MESSAGING;
}

function createPort(onRequest) {
  const messageListeners = new Set();
  const disconnectListeners = new Set();
  return {
    onMessage: {
      addListener: listener => messageListeners.add(listener),
      removeListener: listener => messageListeners.delete(listener)
    },
    onDisconnect: {
      addListener: listener => disconnectListeners.add(listener),
      removeListener: listener => disconnectListeners.delete(listener)
    },
    postMessage(message) {
      onRequest(message, response => {
        queueMicrotask(() => [...messageListeners].forEach(listener => listener(response)));
      });
    },
    disconnect() {
      [...disconnectListeners].forEach(listener => listener());
    }
  };
}

test("Native Messaging check completes hello and ping without enabling execution", async () => {
  const sent = [];
  const port = createPort((message, respond) => {
    sent.push(message);
    const response = message.message_type === "hello"
      ? {
          protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
          payload: {
            selected_version: 1, host_version: "0.1.0", host_instance_id: "test",
            capabilities: ["health_check"], execution_enabled: false
          }
        }
      : {
          protocol: "CLEA-NM", version: 1, message_type: "pong", request_id: message.request_id,
          payload: { host_uptime_seconds: 2, execution_enabled: false }
        };
    respond(response);
  });
  const runtime = { connectNative: name => {
    assert.equal(name, "com.junctioner.clea");
    return port;
  }};
  const client = loadClient({ runtime });
  const result = await client.check(runtime, "test-build");
  assert.equal(result.connected, true);
  assert.equal(result.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "ping"]);
  assert.equal(sent[0].payload.requested_capabilities[0], "health_check");
});

test("Native Messaging check rejects a host that reports execution enabled", async () => {
  const port = createPort((message, respond) => {
    respond({
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.1.0", host_instance_id: "test",
        capabilities: ["health_check"], execution_enabled: true
      }
    });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.check(runtime, "test-build");
  assert.equal(result.connected, false);
  assert.match(result.error, /NATIVE_HANDSHAKE_UNSAFE/);
});


test("Native Messaging submits a task only after negotiating receive-only capability", async () => {
  const sent = [];
  const task = {
    protocol: "CLEA",
    version: "1.0",
    task_id: "clea-task-0001",
    task_type: "git",
    title: "Inspect repository",
    executor: "git",
    action: "status",
    parameters: { working_directory: "D:\\\\workspace\\\\repo" },
    confirmation: "required",
    result_mode: "draft"
  };
  const port = createPort((message, respond) => {
    sent.push(message);
    if (message.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: {
          selected_version: 1, host_version: "0.2.0", host_instance_id: "test",
          capabilities: ["health_check", "task_submit"], execution_enabled: false
        }
      });
    } else {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "task_ack", request_id: message.request_id,
        payload: {
          accepted: true, duplicate: false, task_id: task.task_id,
          status: "received", created_at: "2026-12-09T00:00:00Z", execution_enabled: false
        }
      });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.submitTask(runtime, "test-build", task);
  assert.equal(result.accepted, true);
  assert.equal(result.receipt.status, "received");
  assert.equal(result.receipt.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "task_submit"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ["health_check", "task_submit"]);
  assert.equal(JSON.stringify(sent[1].payload), JSON.stringify({ task }));
});

test("Native Messaging task submit rejects a host that reports execution enabled", async () => {
  const task = { task_id: "clea-task-0002" };
  const port = createPort((message, respond) => {
    respond({
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.2.0", host_instance_id: "test",
        capabilities: ["health_check", "task_submit"], execution_enabled: true
      }
    });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.submitTask(runtime, "test-build", task);
  assert.equal(result.accepted, false);
  assert.match(result.error, /NATIVE_TASK_HANDSHAKE_UNSAFE/);
});


test("Native Messaging queries task status with the read-only task_query capability", async () => {
  const sent = [];
  const port = createPort((message, respond) => {
    sent.push(message);
    if (message.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: {
          selected_version: 1, host_version: "0.3.0", host_instance_id: "test",
          capabilities: ["task_query"], execution_enabled: false
        }
      });
    } else {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "task_query_ack", request_id: message.request_id,
        payload: {
          found: true, task_id: "clea-task-0001", status: "received",
          payload_sha256: "a".repeat(64), created_at: "2026-12-09T00:00:00Z",
          updated_at: "2026-12-09T00:00:00Z", result: null, execution_enabled: false
        }
      });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.queryTask(runtime, "test-build", "clea-task-0001");
  assert.equal(result.found, true);
  assert.equal(result.task.status, "received");
  assert.equal(result.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "task_get"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ["task_query"]);
  assert.equal(JSON.stringify(sent[1].payload), JSON.stringify({ task_id: "clea-task-0001" }));
});

test("Native Messaging task query rejects unsafe execution flags and malformed receipts", async () => {
  const port = createPort((message, respond) => {
    respond({
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.3.0", host_instance_id: "test",
        capabilities: ["task_query"], execution_enabled: true
      }
    });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.queryTask(runtime, "test-build", "clea-task-0001");
  assert.equal(result.found, false);
  assert.match(result.error, /NATIVE_QUERY_HANDSHAKE_UNSAFE/);
});


test("Native Messaging queries a bounded task result using a separate read-only capability", async () => {
  const sent = [];
  const resultPayload = {
    task_id: "clea-task-0001", result_id: "clea-result-0001",
    outcome: "completed", summary: "Synthetic result",
    output: "No command executed.", error: "",
    result_kind: "report", source: "host_internal", execution_verified: false
  };
  const canonical = JSON.stringify(Object.fromEntries(
    Object.keys(resultPayload).sort().map(key => [key, resultPayload[key]])
  ));
  const resultHash = createHash("sha256").update(canonical, "utf8").digest("hex");
  const port = createPort((message, respond) => {
    sent.push(message);
    if (message.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["task_result_query"], execution_enabled: false
        }
      });
    } else {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "task_result_query_ack", request_id: message.request_id,
        payload: {
          found: true, task_id: "clea-task-0001",
          result: resultPayload,
          result_sha256: resultHash, recorded_at: "2026-12-09T00:00:00Z",
          execution_verified: false, execution_enabled: false
        }
      });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.queryTaskResult(runtime, "test-build", "clea-task-0001");
  assert.equal(result.found, true);
  assert.equal(result.result.outcome, "completed");
  assert.equal(result.execution_verified, false);
  assert.equal(result.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "task_result_get"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ["task_result_query"]);
});

test("Native Messaging task result query rejects a result that claims verified execution", async () => {
  const port = createPort((message, respond) => {
    if (message.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["task_result_query"], execution_enabled: false
        }
      });
    } else {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "task_result_query_ack", request_id: message.request_id,
        payload: {
          found: true, task_id: "clea-task-0001",
          result: {
            task_id: "clea-task-0001", result_id: "clea-result-0001",
            outcome: "completed", summary: "Synthetic", output: "", error: "",
            source: "host_internal", execution_verified: true
          },
          result_sha256: "c".repeat(64), recorded_at: "2026-12-09T00:00:00Z",
          execution_verified: true, execution_enabled: false
        }
      });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.queryTaskResult(runtime, "test-build", "clea-task-0001");
  assert.equal(result.found, false);
  assert.match(result.error, /NATIVE_TASK_RESULT_QUERY_INVALID/);
});
