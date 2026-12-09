const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(require("node:path").join(__dirname, "../extension/draft-builder.js"), "utf8");
const sandbox = { globalThis: {} };
vm.runInNewContext(source, sandbox);
const build = sandbox.globalThis.CLEA_BUILD_RESULT_DRAFT;

function fixture() {
  return {
    task_id: "clea-draft-test-001", title: "受控测试任务",
    host_receipt: { status: "received" },
    host_result: {
      found: true, task_id: "clea-draft-test-001",
      execution_verified: false, execution_enabled: false,
      recorded_at: "2026-12-09T10:00:00Z", result_sha256: "a".repeat(64),
      result: {
        task_id: "clea-draft-test-001", result_id: "result-draft-001",
        outcome: "completed", summary: "测试结果摘要", output: "plain output",
        error: "", source: "host_internal", execution_verified: false
      }
    }
  };
}

test("builds a provenance-labelled unverified plain-text result draft", () => {
  const draft = build(fixture());
  assert.match(draft, /测试结果摘要/);
  assert.match(draft, /host_internal/);
  assert.match(draft, /execution_verified=false/);
  assert.match(draft, /不构成任务已真实执行的证明/);
});

test("rejects unregistered, missing, or unsafe-looking result snapshots", () => {
  assert.throws(() => build(null), /registered task/);
  const missingReceipt = fixture(); missingReceipt.host_receipt = null;
  assert.throws(() => build(missingReceipt), /registered task/);
  const markedVerified = fixture(); markedVerified.host_result.execution_verified = true;
  assert.throws(() => build(markedVerified), /registered task/);
  const wrongSource = fixture(); wrongSource.host_result.result.source = "page";
  assert.throws(() => build(wrongSource), /failed validation/);
});

test("rejects oversized result fields", () => {
  const oversized = fixture(); oversized.host_result.result.output = "x".repeat(32769);
  assert.throws(() => build(oversized), /failed validation/);
});
