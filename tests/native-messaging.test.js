const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/native-messaging.js"),
  "utf8"
);

function loadClient(mockBrowser) {
  const sandbox = {
    browser: mockBrowser,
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
