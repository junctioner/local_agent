import test from "node:test";
import assert from "node:assert/strict";

function loadClient(mockBrowser) {
  globalThis.browser = mockBrowser;
  delete globalThis.CLEA_NATIVE_MESSAGING;
  // The production file is loaded by the test runner via dynamic import below.
}

test("Native Messaging check completes hello and ping without enabling execution", async () => {
  const sent = [];
  const listeners = new Set();
  const disconnectListeners = new Set();
  const port = {
    onMessage: { addListener: fn => listeners.add(fn), removeListener: fn => listeners.delete(fn) },
    onDisconnect: { addListener: fn => disconnectListeners.add(fn), removeListener: fn => disconnectListeners.delete(fn) },
    postMessage(message) {
      sent.push(message);
      const response = message.message_type === "hello"
        ? { protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
            payload: { selected_version: 1, host_version: "0.1.0", host_instance_id: "test", capabilities: ["health_check"], execution_enabled: false } }
        : { protocol: "CLEA-NM", version: 1, message_type: "pong", request_id: message.request_id,
            payload: { host_uptime_seconds: 2, execution_enabled: false } };
      queueMicrotask(() => [...listeners].forEach(fn => fn(response)));
    },
    disconnect() {}
  };
  const mockBrowser = { runtime: { connectNative: name => { assert.equal(name, "com.junctioner.clea"); return port; } } };
  loadClient(mockBrowser);
  await import("../extension/native-messaging.js");
  const result = await globalThis.CLEA_NATIVE_MESSAGING.check(mockBrowser.runtime, "test-build");
  assert.equal(result.connected, true);
  assert.equal(result.execution_enabled, false);
  assert.deepEqual(sent.map(item => item.message_type), ["hello", "ping"]);
  assert.equal(sent[0].payload.requested_capabilities[0], "health_check");
});

test("Native Messaging check rejects a host that reports execution enabled", async () => {
  const listeners = new Set();
  const port = {
    onMessage: { addListener: fn => listeners.add(fn), removeListener: fn => listeners.delete(fn) },
    onDisconnect: { addListener() {}, removeListener() {} },
    postMessage(message) {
      queueMicrotask(() => [...listeners].forEach(fn => fn({
        protocol: "CLEA-NM", version: 1, message_type: "hello_ack", request_id: message.request_id,
        payload: { selected_version: 1, host_version: "0.1.0", host_instance_id: "test", capabilities: ["health_check"], execution_enabled: true }
      })));
    },
    disconnect() {}
  };
  const mockBrowser = { runtime: { connectNative: () => port } };
  loadClient(mockBrowser);
  // Cache-bust the module so this test gets a fresh global export.
  await import("../extension/native-messaging.js?unsafe-host-test");
  const result = await globalThis.CLEA_NATIVE_MESSAGING.check(mockBrowser.runtime, "test-build");
  assert.equal(result.connected, false);
  assert.match(result.error, /NATIVE_HANDSHAKE_UNSAFE/);
});
