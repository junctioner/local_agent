const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/response-receive-tracker.js"),
  "utf8"
);
const sandbox = { globalThis: {}, Number, Object };
vm.runInNewContext(source, sandbox);
const track = sandbox.globalThis.CLEA_TRACK_RESPONSE_RECEIVE;

test("首次接收记录 count=1 且不标记重复", () => {
  const result = track(null, "assistant:response-1", "2026-12-20T05:00:00.000Z");
  assert.equal(result.receive_count, 1);
  assert.equal(result.first_received_at, "2026-12-20T05:00:00.000Z");
  assert.equal(result.last_received_at, "2026-12-20T05:00:00.000Z");
  assert.equal(result.duplicate_detected, false);
  assert.equal(result.duplicate_reason, null);
});

test("同一 response_id 再次接收时计数递增并标记重复", () => {
  const first = track(null, "assistant:response-1", "2026-12-20T05:00:00.000Z");
  const second = track(first, "assistant:response-1", "2026-12-20T05:00:02.000Z");
  assert.equal(second.receive_count, 2);
  assert.equal(second.first_received_at, "2026-12-20T05:00:00.000Z");
  assert.equal(second.last_received_at, "2026-12-20T05:00:02.000Z");
  assert.equal(second.duplicate_detected, true);
  assert.equal(second.duplicate_reason, "SAME_RESPONSE_ID_RECEIVED_AGAIN");
});

test("不同 response_id 不继承之前的计数", () => {
  const first = track(null, "assistant:response-1", "2026-12-20T05:00:00.000Z");
  const other = track(first, "assistant:response-2", "2026-12-20T05:00:03.000Z");
  assert.equal(other.receive_count, 1);
  assert.equal(other.first_received_at, "2026-12-20T05:00:03.000Z");
  assert.equal(other.duplicate_detected, false);
});
