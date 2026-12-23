const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/message-contract.js"),
  "utf8"
);
const sandbox = { globalThis: {}, Date, Math, Object, Set, TypeError };
vm.runInNewContext(source, sandbox);
const contract = sandbox.globalThis.CLEA_MESSAGE_CONTRACT;

test("message contract exposes only the documented message types", () => {
  assert.deepEqual(
    Object.values(contract.TYPES).sort(),
    [
      "CLEA_ACTIVE_TAB_PING",
      "CLEA_BACKGROUND_PING",
      "CLEA_CONTENT_PING",
      "CLEA_CONTENT_DRAFT_INSERT",
      "CLEA_COMPOSER_FILL",
      "CLEA_DRAFT_PREPARE",
      "CLEA_NATIVE_HOST_CHECK",
      "CLEA_NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY",
      "CLEA_NATIVE_TASK_QUERY",
      "CLEA_NATIVE_TASK_SUBMIT",
      "CLEA_NATIVE_TASK_RESULT_QUERY",
      "CLEA_RESPONSE_UPSERT",
      "CLEA_DIAGNOSTIC_SNAPSHOT_UPSERT",
      "CLEA_TASK_REVIEW",
      "CLEA_TASK_SCRIPT_UPDATE",
      "CLEA_TASK_EXECUTION_AUTHORIZE"
    ].sort()
  );
  assert.equal(Object.isFrozen(contract), true);
  assert.equal(Object.isFrozen(contract.TYPES), true);
});

test("requests use the current version and a unique request id", () => {
  const first = contract.request(contract.TYPES.BACKGROUND_PING);
  const second = contract.request(contract.TYPES.BACKGROUND_PING);
  assert.equal(first.version, 1);
  assert.equal(typeof first.request_id, "string");
  assert.ok(first.request_id.length >= 8);
  assert.notEqual(first.request_id, second.request_id);
  assert.equal(contract.isRequest(first), true);
});

test("unknown message types cannot be created", () => {
  assert.throws(() => contract.request("CLEA_RUN_ARBITRARY_CODE"), TypeError);
});

test("request validation rejects unknown, malformed, and wrong-version messages", () => {
  const valid = contract.request(contract.TYPES.CONTENT_PING);
  assert.equal(contract.isRequest(valid, contract.TYPES.CONTENT_PING), true);
  assert.equal(contract.isRequest(valid, contract.TYPES.BACKGROUND_PING), false);
  assert.equal(contract.isRequest({ ...valid, version: 2 }), false);
  assert.equal(contract.isRequest({ ...valid, type: "CLEA_UNKNOWN" }), false);
  assert.equal(contract.isRequest({ ...valid, request_id: "" }), false);
  assert.equal(contract.isRequest({ ...valid, payload: [] }), false);
  assert.equal(contract.isRequest(null), false);
});

test("success responses preserve request correlation and return data", () => {
  const request = contract.request(contract.TYPES.BACKGROUND_PING);
  const response = contract.success(request, { connected: true });
  assert.equal(response.type, "CLEA_MESSAGE_RESULT");
  assert.equal(response.request_id, request.request_id);
  assert.equal(response.request_type, request.type);
  assert.equal(response.ok, true);
  assert.deepEqual(response.data, { connected: true });
});

test("failure responses return structured error codes", () => {
  const request = contract.request(contract.TYPES.ACTIVE_TAB_PING);
  const response = contract.failure(request, "CONTENT_RECEIVER_UNAVAILABLE", "No receiver");
  assert.equal(response.ok, false);
  assert.equal(response.request_id, request.request_id);
  assert.equal(response.error.code, "CONTENT_RECEIVER_UNAVAILABLE");
  assert.equal(response.error.message, "No receiver");
});

test("PowerShell composer fill is an allowlisted correlated message", () => {
  const request = contract.request(contract.TYPES.COMPOSER_FILL, {
    draft: "selected output",
    append: true
  });
  assert.equal(request.type, "CLEA_COMPOSER_FILL");
  assert.equal(contract.isRequest(request, contract.TYPES.COMPOSER_FILL), true);
  assert.equal(request.payload.draft, "selected output");
  assert.equal(request.payload.append, true);
});
