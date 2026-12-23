const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createHash, webcrypto } = require("node:crypto");

const ALL_CAPABILITIES = [
  "health_check", "task_submit", "task_query", "task_result_query",
  "extension_review_record", "execution_intent_record",
  "powershell_execution", "powershell_execution_result_query",
  "powershell_session_close"
];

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
        if (message.message_type === "hello" && response?.payload &&
            response.payload.execution_enabled === false) {
          response.payload.capabilities = message.payload.requested_capabilities.slice();
        }
        queueMicrotask(() => [...messageListeners].forEach(listener => listener(response)));
      });
    },
    disconnect() {
      [...disconnectListeners].forEach(listener => listener());
    }
  };
}


test("Native Messaging submits and persists an approved PowerShell review with Host revision data", async () => {
  const sent = [];
  const script = "Get-Process";
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-ps-review-0001",
    task_type: "command", title: "Get-Process", executor: "powershell",
    action: "run_script", parameters: { script }, confirmation: "required",
    result_mode: "draft", metadata: { source_kind: "powershell_code_block" }
  };
  const reviewedAt = "2026-12-21T01:02:03.004Z";
  const scriptHash = createHash("sha256").update(script, "utf8").digest("hex");
  const taskDigest = "a".repeat(64);
  const port = createPort((message, respond) => {
    sent.push(message);
    let response;
    if (message.message_type === "hello") {
      response = { message_type: "hello_ack", payload: {
        selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
        capabilities: ["task_submit", "extension_review_record"], execution_enabled: false
      }};
    } else if (message.message_type === "task_submit") {
      response = { message_type: "task_ack", payload: {
        accepted: true, duplicate: false, task_id: task.task_id, status: "received",
        request_revision: 1, task_digest: taskDigest, execution_enabled: false
      }};
    } else {
      response = { message_type: "extension_review_ack", payload: {
        recorded: true, authorization_record_id: "clea-auth-0001", task_id: task.task_id,
        request_revision: 1, task_digest: taskDigest, script_sha256: scriptHash,
        reviewed_at_utc: reviewedAt, execution_started: false, execution_enabled: false
      }};
    }
    respond({ protocol: "CLEA-NM", version: 1, request_id: message.request_id, ...response });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.recordExtensionReviewApproval(runtime, "test-build", task,
    "clea-reviewer-12345678-1234-4234-8234-123456789abc", reviewedAt);
  assert.equal(result.recorded, true);
  assert.equal(result.receipt.authorization_record_id, "clea-auth-0001");
  assert.deepEqual(sent.map(item => item.message_type),
    ["hello", "task_submit", "extension_review_approve"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
  assert.equal(sent[2].payload.request_revision, 1);
  assert.equal(sent[2].payload.task_digest, taskDigest);
  assert.equal(sent[2].payload.script_sha256, scriptHash);
  assert.equal(sent[2].payload.reviewed_at_utc, reviewedAt);
});

test("Native Messaging rejects a Host review acknowledgement that enables execution", async () => {
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-ps-review-0002",
    task_type: "command", title: "Get-Process", executor: "powershell",
    action: "run_script", parameters: { script: "Get-Process" },
    metadata: { source_kind: "powershell_code_block" }
  };
  const port = createPort((message, respond) => {
    const payload = message.message_type === "hello"
      ? { selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["task_submit", "extension_review_record"], execution_enabled: false }
      : message.message_type === "task_submit"
        ? { accepted: true, duplicate: false, task_id: task.task_id, status: "received",
            request_revision: 1, task_digest: "a".repeat(64), execution_enabled: false }
        : { recorded: true, authorization_record_id: "auth", task_id: task.task_id,
            request_revision: 1, task_digest: "a".repeat(64), script_sha256: createHash("sha256").update("Get-Process").digest("hex"),
            reviewed_at_utc: "2026-12-21T01:02:03.004Z", execution_started: false, execution_enabled: true };
    const type = message.message_type === "hello" ? "hello_ack" :
      message.message_type === "task_submit" ? "task_ack" : "extension_review_ack";
    respond({ protocol: "CLEA-NM", version: 1, message_type: type, request_id: message.request_id, payload });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.recordExtensionReviewApproval(runtime, "test-build", task,
    "reviewer", "2026-12-21T01:02:03.004Z");
  assert.equal(result.recorded, false);
  assert.match(result.error, /NATIVE_REVIEW_ACK_INVALID/);
});

test("Native Messaging records a Host execution-intent receipt without authorizing execution", async () => {
  const sent = [];
  const script = "Get-Host | Select-Object Name";
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-ps-intent-0001",
    task_type: "command", title: "Inspect Host", executor: "powershell",
    action: "run_script", parameters: { script },
    metadata: { source_kind: "powershell_code_block" }
  };
  const scriptHash = createHash("sha256").update(script, "utf8").digest("hex");
  const reviewReceipt = {
    recorded: true, authorization_record_id: "clea-review-record-0001",
    task_id: task.task_id, request_revision: 1,
    task_digest: "a".repeat(64), script_sha256: scriptHash
  };
  const port = createPort((message, respond) => {
    sent.push(message);
    const payload = message.message_type === "hello"
      ? { selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["execution_intent_record"], execution_enabled: false }
      : { recorded: true, execution_intent_id: "clea-intent-record-0001",
          task_id: task.task_id, request_revision: 1, task_digest: "a".repeat(64),
          script_sha256: scriptHash, review_authorization_record_id: reviewReceipt.authorization_record_id,
          requested_at_utc: "2026-12-21T01:02:03.004Z",
          host_recorded_at_utc: "2026-12-21T01:02:04.004Z",
          execution_authorized: false, execution_started: false, execution_enabled: false };
    respond({
      protocol: "CLEA-NM", version: 1,
      message_type: message.message_type === "hello" ? "hello_ack" : "execution_intent_ack",
      request_id: message.request_id, payload
    });
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.recordExecutionIntent(
    runtime, "test-build", task, reviewReceipt,
    "clea-reviewer-12345678-1234-1234-1234-123456789012",
    "2026-12-21T01:02:03.004Z"
  );
  assert.equal(result.recorded, true);
  assert.equal(result.receipt.execution_authorized, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "execution_intent_request"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
  assert.equal(sent[1].payload.review_authorization_record_id, reviewReceipt.authorization_record_id);
  assert.equal(sent[1].payload.script_sha256, scriptHash);
});

test("Native Messaging rejects execution-intent request when the script differs from Host review receipt", async () => {
  const task = {
    protocol: "CLEA", version: "1.0", task_id: "clea-ps-intent-0002",
    task_type: "command", title: "Inspect Host", executor: "powershell",
    action: "run_script", parameters: { script: "Get-Date" },
    metadata: { source_kind: "powershell_code_block" }
  };
  const port = createPort(() => { throw new Error("Native Host must not be contacted"); });
  const client = loadClient({ runtime: { connectNative: () => port } });
  const result = await client.recordExecutionIntent(
    { connectNative: () => port }, "test-build", task,
    { recorded: true, authorization_record_id: "clea-review-record-0001",
      task_id: task.task_id, request_revision: 1, task_digest: "a".repeat(64),
      script_sha256: "b".repeat(64) },
    "reviewer", "2026-12-21T01:02:03.004Z"
  );
  assert.equal(result.recorded, false);
  assert.match(result.error, /NATIVE_EXECUTION_INTENT_SCRIPT_HASH_MISMATCH/);
});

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

test("Native Messaging closes a task-group session through its dedicated Host capability", async () => {
  const sent = [];
  const port = createPort((message, respond) => {
    sent.push(message);
    if (message.message_type === "hello") {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: { selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["powershell_session_close"], execution_enabled: false } });
    } else {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "powershell_session_close_ack", request_id: message.request_id,
        payload: { task_group_id: "clea-ps-group-response-12345678", closed: true,
          reason: "task_group_completed", execution_enabled: false } });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.closePowerShellGroupSession(
    runtime, "test-build", "clea-ps-group-response-12345678"
  );
  assert.equal(result.closed, true);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "powershell_session_close"]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
  assert.equal(sent[1].payload.task_group_id, "clea-ps-group-response-12345678");
  assert.equal(sent[1].payload.reason, "task_group_completed");
  assert.deepEqual(Object.keys(sent[1].payload).sort(), ["reason", "task_group_id"]);
});

test("PowerShell blocks in one task group reuse one Native Messaging connection until group close", async () => {
  const sent = [];
  let connects = 0;
  let disconnects = 0;
  const group = "clea-ps-group-response-12345678";
  const makeResult = message => ({
    task_id: message.payload.task_id, attempt_id: "clea-attempt-" + message.payload.task_id,
    status: "completed", exit_code: 0, stdout: "shared", stderr: "", duration_ms: 1,
    permit_kind: "development_temporary", execution_verified: true, execution_enabled: false,
    session_context: message.payload.session_context
  });
  const port = createPort((message, respond) => {
    sent.push(message);
    let type, payload;
    if (message.message_type === "hello") {
      type = "hello_ack";
      payload = { selected_version: 1, host_version: "0.4.0", host_instance_id: "host",
        capabilities: ["powershell_execution", "powershell_session_close"], execution_enabled: false };
    } else if (message.message_type === "powershell_execution_request") {
      type = "powershell_execution_result";
      payload = makeResult(message);
    } else {
      type = "powershell_session_close_ack";
      payload = { task_group_id: message.payload.task_group_id, closed: true, reason: message.payload.reason, execution_enabled: false };
    }
    respond({ protocol: "CLEA-NM", version: 1, message_type: type, request_id: message.request_id, payload });
  });
  const originalDisconnect = port.disconnect;
  port.disconnect = () => { disconnects += 1; originalDisconnect(); };
  const runtime = { connectNative: () => { connects += 1; return port; } };
  const client = loadClient({ runtime });
  const receipt = taskId => ({ task_id: taskId, request_revision: 1,
    task_digest: "a".repeat(64), script_sha256: "b".repeat(64),
    review_authorization_record_id: "review-record-0001", execution_intent_id: "intent-record-0001" });
  const context = (groupId, sequence) => ({ task_group_id: groupId,
    code_block_id: "clea-ps-block-task-" + String(sequence).padStart(8, "0"),
    block_sequence: sequence });
  const otherGroup = "clea-ps-group-response-87654321";
  const first = await client.executeDevelopmentPowerShell(runtime, "test-build", receipt("clea-task-first-001"), context(group, 0));
  const second = await client.executeDevelopmentPowerShell(runtime, "test-build", receipt("clea-task-second-01"), context(otherGroup, 0));
  assert.equal(first.executed, true, first.error);
  assert.equal(second.executed, true, second.error);
  assert.equal(connects, 1);
  assert.equal(disconnects, 0);
  const closed = await client.closePowerShellGroupSession(runtime, "test-build", group);
  const otherClosed = await client.closePowerShellGroupSession(runtime, "test-build", otherGroup);
  assert.equal(closed.closed, true);
  assert.equal(otherClosed.closed, true);
  assert.equal(connects, 1);
  assert.equal(disconnects, 0);
  assert.deepEqual(sent.map(item => item.message_type), [
    "hello", "powershell_execution_request", "powershell_execution_request",
    "powershell_session_close", "powershell_session_close"
  ]);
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
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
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
  assert.match(result.error, /NATIVE_HANDSHAKE_UNSAFE/);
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
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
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
  assert.match(result.error, /NATIVE_HANDSHAKE_UNSAFE/);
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
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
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


function makePowerShellExecutionAttempt(overrides = {}) {
  return {
    task_id: "clea-ps-recovery-task-001",
    attempt_id: "clea-dev-attempt-0123456789abcdef",
    request_revision: 2,
    execution_intent_id: "clea-execution-intent-001",
    review_authorization_record_id: "clea-review-record-001",
    task_digest: "a".repeat(64),
    script_sha256: "b".repeat(64),
    status: "completed",
    outcome_unknown: false,
    queue_release_safe: false,
    exit_code: 0,
    stdout: "RECOVERED_OUTPUT",
    stderr: "",
    started_at_utc: "2026-12-22T01:00:00Z",
    finished_at_utc: "2026-12-22T01:00:01Z",
    duration_ms: 1000,
    permit_kind: "development_temporary",
    execution_verified: true,
    execution_enabled: false,
    ...overrides
  };
}

test("Native Messaging recovers a durable PowerShell execution result from Host", async () => {
  const sent = [];
  const resultPayload = makePowerShellExecutionAttempt();
  const port = createPort((message, respond) => {
    sent.push(message);
    if (message.message_type === "hello") {
      respond({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
          capabilities: ["powershell_execution_result_query"], execution_enabled: false
        }
      });
    } else {
      respond({
        protocol: "CLEA-NM", version: 1,
        message_type: "powershell_execution_result_query_ack", request_id: message.request_id,
        payload: {
          found: true, task_id: "clea-ps-recovery-task-001",
          result: resultPayload, execution_verified: true, execution_enabled: false
        }
      });
    }
  });
  const runtime = { connectNative: () => port };
  const client = loadClient({ runtime });
  const result = await client.queryPowerShellExecutionResult(
    runtime, "test-build", "clea-ps-recovery-task-001"
  );
  assert.equal(result.found, true);
  assert.equal(result.result.stdout, "RECOVERED_OUTPUT");
  assert.equal(result.result.execution_intent_id, "clea-execution-intent-001");
  assert.equal(result.result.queue_release_safe, false);
  assert.equal(result.execution_verified, true);
  assert.equal(result.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), [
    "hello", "powershell_execution_result_get"
  ]);
  assert.deepEqual(Array.from(sent[0].payload.requested_capabilities), ALL_CAPABILITIES);
});

test("Native Messaging preserves unknown PowerShell outcomes without treating them as completed", async () => {
  const resultPayload = makePowerShellExecutionAttempt({
    status: "unknown", outcome_unknown: true, queue_release_safe: true, exit_code: null,
    finished_at_utc: null, execution_verified: false
  });
  const port = createPort((message, respond) => {
    respond(message.message_type === "hello" ? {
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
        capabilities: ["powershell_execution_result_query"], execution_enabled: false
      }
    } : {
      protocol: "CLEA-NM", version: 1,
      message_type: "powershell_execution_result_query_ack", request_id: message.request_id,
      payload: {
        found: true, task_id: "clea-ps-recovery-task-001",
        result: resultPayload, execution_verified: false, execution_enabled: false
      }
    });
  });
  const runtime = { connectNative: () => port };
  const result = await loadClient({ runtime }).queryPowerShellExecutionResult(
    runtime, "test-build", "clea-ps-recovery-task-001"
  );
  assert.equal(result.found, true);
  assert.equal(result.result.status, "unknown");
  assert.equal(result.result.outcome_unknown, true);
  assert.equal(result.result.queue_release_safe, true);
  assert.equal(result.execution_verified, false);
});

test("Native Messaging rejects invalid queue-release evidence on a terminal PowerShell result", async () => {
  const resultPayload = makePowerShellExecutionAttempt({ queue_release_safe: true });
  const port = createPort((message, respond) => {
    respond(message.message_type === "hello" ? {
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
        capabilities: ["powershell_execution_result_query"], execution_enabled: false
      }
    } : {
      protocol: "CLEA-NM", version: 1,
      message_type: "powershell_execution_result_query_ack", request_id: message.request_id,
      payload: {
        found: true, task_id: "clea-ps-recovery-task-001",
        result: resultPayload, execution_verified: true, execution_enabled: false
      }
    });
  });
  const runtime = { connectNative: () => port };
  const result = await loadClient({ runtime }).queryPowerShellExecutionResult(
    runtime, "test-build", "clea-ps-recovery-task-001"
  );
  assert.equal(result.found, false);
  assert.match(result.error, /NATIVE_POWERSHELL_RESULT_QUERY_INVALID/);
});

test("Native Messaging rejects a PowerShell result with a mismatched task identity", async () => {
  const resultPayload = makePowerShellExecutionAttempt({
    task_id: "clea-ps-other-task-001"
  });
  const port = createPort((message, respond) => {
    respond(message.message_type === "hello" ? {
      protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
      payload: {
        selected_version: 1, host_version: "0.4.0", host_instance_id: "test",
        capabilities: ["powershell_execution_result_query"], execution_enabled: false
      }
    } : {
      protocol: "CLEA-NM", version: 1,
      message_type: "powershell_execution_result_query_ack", request_id: message.request_id,
      payload: {
        found: true, task_id: "clea-ps-recovery-task-001",
        result: resultPayload, execution_verified: true, execution_enabled: false
      }
    });
  });
  const runtime = { connectNative: () => port };
  const result = await loadClient({ runtime }).queryPowerShellExecutionResult(
    runtime, "test-build", "clea-ps-recovery-task-001"
  );
  assert.equal(result.found, false);
  assert.match(result.error, /NATIVE_POWERSHELL_RESULT_QUERY_INVALID/);
});


test("Global Native Messaging connection multiplexes out-of-order responses by request ID", async () => {
  const pending = [];
  let connects = 0;
  const port = createPort((message, respond) => {
    if (message.message_type === "hello") {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
        request_id: message.request_id, payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "shared-host",
          capabilities: ALL_CAPABILITIES, execution_enabled: false
        } });
      return;
    }
    if (message.message_type === "task_get") pending.push({ message, respond });
    if (pending.length === 2) {
      for (const item of pending.slice().reverse()) {
        item.respond({ protocol: "CLEA-NM", version: 1, message_type: "task_query_ack",
          request_id: item.message.request_id, payload: {
            found: true, task_id: item.message.payload.task_id, status: "received",
            created_at: "2026-12-22T00:00:00Z", updated_at: "2026-12-22T00:00:00Z",
            payload_sha256: "a".repeat(64), result: null, execution_enabled: false
          } });
      }
    }
  });
  const runtime = { connectNative: () => { connects += 1; return port; } };
  const client = loadClient({ runtime });
  const [a, b] = await Promise.all([
    client.queryTask(runtime, "test-build", "clea-query-task-0001"),
    client.queryTask(runtime, "test-build", "clea-query-task-0002")
  ]);
  assert.equal(connects, 1);
  assert.equal(a.found, true);
  assert.equal(b.found, true);
  assert.equal(a.task.task_id, "clea-query-task-0001");
  assert.equal(b.task.task_id, "clea-query-task-0002");
});

test("Global Native Messaging reconnects only after the shared Host disconnects", async () => {
  let connects = 0;
  const ports = [];
  const runtime = { connectNative: () => {
    connects += 1;
    const hostId = "shared-host-" + connects;
    const port = createPort((message, respond) => {
      respond(message.message_type === "hello" ? {
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
        request_id: message.request_id, payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: hostId,
          capabilities: ALL_CAPABILITIES, execution_enabled: false
        }
      } : {
        protocol: "CLEA-NM", version: 1, message_type: "pong",
        request_id: message.request_id,
        payload: { host_uptime_seconds: 1, execution_enabled: false }
      });
    });
    ports.push(port);
    return port;
  }};
  const client = loadClient({ runtime });
  const first = await client.check(runtime, "test-build");
  const second = await client.check(runtime, "test-build");
  assert.equal(first.host_instance_id, second.host_instance_id);
  assert.equal(connects, 1);
  ports[0].disconnect();
  const third = await client.check(runtime, "test-build");
  assert.equal(connects, 2);
  assert.equal(third.host_instance_id, "shared-host-2");
});


test("PowerShell Host restart reconnects with a new generation and never replays an uncertain command", async () => {
  const firstSent = [];
  const secondSent = [];
  let connects = 0;
  const group = "clea-ps-group-generation-12345678";
  let firstPort;
  firstPort = createPort((message, respond) => {
    firstSent.push(message);
    if (message.message_type === "hello") {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
        request_id: message.request_id, payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "host-generation-one",
          capabilities: message.payload.requested_capabilities, execution_enabled: false
        } });
    } else if (message.message_type === "powershell_execution_request") {
      // Simulate the Host disappearing after dispatch but before the result is received.
      firstPort.disconnect();
    }
  });
  const makeSecondPort = () => createPort((message, respond) => {
    secondSent.push(message);
    if (message.message_type === "hello") {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
        request_id: message.request_id, payload: {
          selected_version: 1, host_version: "0.4.0", host_instance_id: "host-generation-two",
          capabilities: message.payload.requested_capabilities, execution_enabled: false
        } });
    } else {
      respond({ protocol: "CLEA-NM", version: 1, message_type: "powershell_execution_result",
        request_id: message.request_id, payload: {
          task_id: message.payload.task_id, attempt_id: "clea-attempt-new-generation",
          status: "completed", exit_code: 0, stdout: "new host session", stderr: "",
          duration_ms: 1, permit_kind: "development_temporary",
          execution_verified: true, execution_enabled: false,
          session_context: message.payload.session_context
        } });
    }
  });
  const runtime = { connectNative: () => {
    connects += 1;
    return connects === 1 ? firstPort : makeSecondPort();
  }};
  const client = loadClient({ runtime });
  const receipt = taskId => ({
    task_id: taskId, request_revision: 1, task_digest: "a".repeat(64),
    script_sha256: "b".repeat(64), review_authorization_record_id: "review-record-0001",
    execution_intent_id: "intent-record-0001"
  });
  const context = sequence => ({
    task_group_id: group,
    code_block_id: "clea-ps-block-generation-" + String(sequence).padStart(8, "0"),
    block_sequence: sequence
  });

  const uncertain = await client.executeDevelopmentPowerShell(
    runtime, "test-build", receipt("clea-task-uncertain-01"), context(0), 1000
  );
  assert.equal(uncertain.executed, false);
  assert.match(uncertain.error, /NATIVE_HOST_DISCONNECTED/);
  assert.equal(firstSent.filter(item => item.message_type === "powershell_execution_request").length, 1);

  const afterRestart = await client.executeDevelopmentPowerShell(
    runtime, "test-build", receipt("clea-task-after-restart"), context(1), 1000
  );
  assert.equal(afterRestart.executed, true, afterRestart.error);
  assert.equal(afterRestart.result.stdout, "new host session");
  assert.equal(connects, 2);
  assert.deepEqual(firstSent.map(item => item.message_type),
    ["hello", "powershell_execution_request"]);
  assert.deepEqual(secondSent.map(item => item.message_type),
    ["hello", "powershell_execution_request"]);
  assert.equal(secondSent[0].payload.extension_build, "test-build");
  assert.equal(secondSent[1].payload.task_id, "clea-task-after-restart");
});


test("Host generation changes are published and invalidate the previous PowerShell context", async () => {
  let connects = 0;
  const ports = [];
  const runtime = { connectNative: () => {
    connects += 1;
    const hostId = connects === 1 ? "generation-host-one" : "generation-host-two";
    const port = createPort((message, respond) => {
      if (message.message_type === "hello") {
        respond({ protocol: "CLEA-NM", version: 1, message_type: "hello_ack",
          request_id: message.request_id, payload: {
            selected_version: 1, host_version: "0.4.0", host_instance_id: hostId,
            capabilities: ALL_CAPABILITIES, execution_enabled: false
          } });
      } else {
        respond({ protocol: "CLEA-NM", version: 1, message_type: "pong",
          request_id: message.request_id,
          payload: { host_uptime_seconds: 1, execution_enabled: false } });
      }
    });
    ports.push(port);
    return port;
  }};
  const client = loadClient({ runtime });
  const events = [];
  const unsubscribe = client.onHostSessionChanged(event => events.push(event));
  const first = await client.check(runtime, "test-build");
  assert.equal(first.connected, true);
  assert.equal(first.host_session.generation, 1);
  assert.equal(first.host_session.powershell_context_preserved, null);
  assert.equal(client.getHostSessionState().host_instance_id, "generation-host-one");

  ports[0].disconnect();
  assert.equal(client.getHostSessionState().connected, false);
  const second = await client.check(runtime, "test-build");
  assert.equal(second.connected, true);
  assert.equal(second.host_instance_id, "generation-host-two");
  assert.equal(second.host_session.generation, 2);
  assert.equal(second.host_session.powershell_context_preserved, false);
  assert.equal(client.getHostSessionState().connected, true);

  const changed = events.find(event => event.type === "host_generation_changed");
  assert.ok(changed);
  assert.equal(changed.previous_host_instance_id, "generation-host-one");
  assert.equal(changed.host_instance_id, "generation-host-two");
  assert.equal(changed.powershell_context_preserved, false);
  assert.equal(connects, 2);
  unsubscribe();
});


test("Host generation identity survives a background module restart", async () => {
  const storageData = {};
  const storage = {
    async get(keys) {
      const result = {};
      for (const key of keys) if (Object.prototype.hasOwnProperty.call(storageData, key)) result[key] = storageData[key];
      return result;
    },
    async set(values) { Object.assign(storageData, values); }
  };
  const makeRuntime = hostId => ({ connectNative: () => createPort((message, respond) => {
    const payload = message.message_type === "hello"
      ? { selected_version: 1, host_version: "0.4.0", host_instance_id: hostId,
          capabilities: message.payload.requested_capabilities, execution_enabled: false }
      : { host_uptime_seconds: 2, execution_enabled: false };
    respond({ protocol: "CLEA-NM", version: 1,
      message_type: message.message_type === "hello" ? "hello_ack" : "pong",
      request_id: message.request_id, payload });
  }) });

  const firstClient = loadClient({ runtime: makeRuntime("persistent-host-one"), storage: { local: storage } });
  const first = await firstClient.check(makeRuntime("persistent-host-one"), "test-build");
  assert.equal(first.connected, true);
  assert.equal(first.host_session.generation, 1);
  assert.equal(storageData["clea.hostSessionIdentity"].host_instance_id, "persistent-host-one");
  assert.equal(storageData["clea.hostSessionIdentity"].generation, 1);

  // Simulate Firefox restarting the background script while the Native Host stays alive.
  const restartedClient = loadClient({ runtime: makeRuntime("persistent-host-one"), storage: { local: storage } });
  const sameHost = await restartedClient.check(makeRuntime("persistent-host-one"), "test-build");
  assert.equal(sameHost.host_session.generation, 1);
  assert.equal(sameHost.host_session.powershell_context_preserved, true);

  // A real Host restart after the background restart must advance the durable generation.
  const newHostClient = loadClient({ runtime: makeRuntime("persistent-host-two"), storage: { local: storage } });
  const newHost = await newHostClient.check(makeRuntime("persistent-host-two"), "test-build");
  assert.equal(newHost.host_session.generation, 2);
  assert.equal(newHost.host_session.powershell_context_preserved, false);
  assert.equal(storageData["clea.hostSessionIdentity"].host_instance_id, "persistent-host-two");
  assert.equal(storageData["clea.hostSessionIdentity"].generation, 2);
});


test("Host identity hydration falls back to a valid sidebar snapshot when the primary record is malformed", async () => {
  const storageData = {
    "clea.hostSessionIdentity": { host_instance_id: "", generation: 0 },
    "clea.hostSessionState": {
      connected: false, host_instance_id: "legacy-valid-host", generation: 7,
      powershell_context_preserved: null
    }
  };
  const storage = {
    async get(keys) {
      return Object.fromEntries(keys.filter(key =>
        Object.prototype.hasOwnProperty.call(storageData, key)
      ).map(key => [key, storageData[key]]));
    },
    async set(values) { Object.assign(storageData, values); }
  };
  const runtime = { connectNative: () => createPort((message, respond) => {
    respond({ protocol: "CLEA-NM", version: 1,
      message_type: message.message_type === "hello" ? "hello_ack" : "pong",
      request_id: message.request_id,
      payload: message.message_type === "hello"
        ? { selected_version: 1, host_version: "0.4.0",
            host_instance_id: "legacy-valid-host",
            capabilities: message.payload.requested_capabilities,
            execution_enabled: false }
        : { host_uptime_seconds: 1, execution_enabled: false }
    });
  }) };
  const result = await loadClient({ runtime, storage: { local: storage } })
    .check(runtime, "test-build");
  assert.equal(result.connected, true);
  assert.equal(result.host_session.generation, 7);
  assert.equal(result.host_session.powershell_context_preserved, true);
  assert.equal(storageData["clea.hostSessionIdentity"].generation, 7);
});

test("Host identity storage failures do not block the authoritative Host handshake", async () => {
  const storage = {
    async get() { throw new Error("storage read unavailable"); },
    async set() { throw new Error("storage write unavailable"); }
  };
  const runtime = { connectNative: () => createPort((message, respond) => {
    respond({ protocol: "CLEA-NM", version: 1,
      message_type: message.message_type === "hello" ? "hello_ack" : "pong",
      request_id: message.request_id,
      payload: message.message_type === "hello"
        ? { selected_version: 1, host_version: "0.4.0",
            host_instance_id: "storage-unavailable-host",
            capabilities: message.payload.requested_capabilities,
            execution_enabled: false }
        : { host_uptime_seconds: 1, execution_enabled: false }
    });
  }) };
  const client = loadClient({ runtime, storage: { local: storage } });
  const result = await client.check(runtime, "test-build");
  assert.equal(result.connected, true);
  assert.equal(result.host_session.host_instance_id, "storage-unavailable-host");
  assert.equal(result.host_session.generation, 1);
  assert.equal(result.host_session.powershell_context_preserved, null);
});


test("Host identity hydration ignores invalid records and initializes a clean generation", async () => {
  const storageData = {
    "clea.hostSessionIdentity": { host_instance_id: "stale-host", generation: -3 },
    "clea.hostSessionState": { host_instance_id: "legacy-host", generation: 0 }
  };
  const storage = {
    async get(keys) {
      return Object.fromEntries(keys.filter(key =>
        Object.prototype.hasOwnProperty.call(storageData, key)
      ).map(key => [key, storageData[key]]));
    },
    async set(values) { Object.assign(storageData, values); }
  };
  const runtime = { connectNative: () => createPort((message, respond) => {
    respond({ protocol: "CLEA-NM", version: 1,
      message_type: message.message_type === "hello" ? "hello_ack" : "pong",
      request_id: message.request_id,
      payload: message.message_type === "hello"
        ? { selected_version: 1, host_version: "0.4.0",
            host_instance_id: "clean-host",
            capabilities: message.payload.requested_capabilities,
            execution_enabled: false }
        : { host_uptime_seconds: 1, execution_enabled: false }
    });
  }) };
  const result = await loadClient({ runtime, storage: { local: storage } })
    .check(runtime, "test-build");
  assert.equal(result.connected, true);
  assert.equal(result.host_session.host_instance_id, "clean-host");
  assert.equal(result.host_session.generation, 1);
  assert.equal(result.host_session.powershell_context_preserved, null);
});


test("Native Messaging rejects an empty or whitespace-only Host instance identity", async () => {
  for (const hostId of ["", "   ", "\t\n"]) {
    const storageData = {};
    const storage = {
      async get(keys) {
        return Object.fromEntries(keys.filter(key =>
          Object.prototype.hasOwnProperty.call(storageData, key)
        ).map(key => [key, storageData[key]]));
      },
      async set(values) { Object.assign(storageData, values); }
    };
    const runtime = { connectNative: () => createPort((message, respond) => {
      respond({ protocol: "CLEA-NM", version: 1,
        message_type: message.message_type === "hello" ? "hello_ack" : "pong",
        request_id: message.request_id,
        payload: message.message_type === "hello"
          ? { selected_version: 1, host_version: "0.4.0", host_instance_id: hostId,
              capabilities: message.payload.requested_capabilities,
              execution_enabled: false }
          : { host_uptime_seconds: 1, execution_enabled: false }
      });
    }) };
    const client = loadClient({ runtime, storage: { local: storage } });
    const result = await client.check(runtime, "test-build");
    assert.equal(result.connected, false, JSON.stringify({ hostId, result }));
    assert.match(result.error, /NATIVE_HANDSHAKE_UNSAFE/);
    assert.equal(client.getHostSessionState().host_instance_id, null);
    assert.equal(client.getHostSessionState().generation, 0);
    assert.equal(storageData["clea.hostSessionIdentity"], undefined);
  }
});
