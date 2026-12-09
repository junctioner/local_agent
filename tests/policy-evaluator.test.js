const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const sandbox = { globalThis: {}, Object, Array, Number, String, RegExp };
vm.runInNewContext(
  fs.readFileSync(path.join(__dirname, "../extension/policy-rules.js"), "utf8") +
  "\n" +
  fs.readFileSync(path.join(__dirname, "../extension/policy-evaluator.js"), "utf8"),
  sandbox
);
const evaluate = sandbox.globalThis.CLEA_POLICY_EVALUATE;
const normalizePath = sandbox.globalThis.CLEA_POLICY_NORMALIZE_PATH;

function task(overrides = {}) {
  return {
    protocol: "CLEA",
    version: "1.0",
    task_id: "policy-test-001",
    task_type: "git",
    title: "Policy test",
    executor: "git",
    action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required",
    ...overrides
  };
}

test("unknown executor and action are denied", () => {
  assert.equal(evaluate(task({ executor: "powershell" })).code, "EXECUTOR_NOT_ALLOWED");
  assert.equal(evaluate(task({ action: "reset" })).code, "ACTION_NOT_ALLOWED");
});

test("unknown and missing parameters are denied", () => {
  assert.equal(evaluate(task({ parameters: { working_directory: "D:\\repo", force: true } })).code, "UNKNOWN_PARAMETERS");
  assert.equal(evaluate(task({ parameters: {} })).code, "PARAMETER_REQUIRED");
});

test("integer parameters are range checked", () => {
  const bad = task({ action: "log", parameters: { working_directory: "D:\\repo", max_count: 1000 } });
  assert.equal(evaluate(bad).code, "PARAMETER_OUT_OF_RANGE");
});

test("relative, network and traversal paths are denied", () => {
  assert.equal(normalizePath("repo").code, "PATH_NOT_ABSOLUTE");
  assert.equal(normalizePath("\\\\server\\share").code, "NETWORK_PATH_DENIED");
  assert.equal(normalizePath("D:\\workspace\\..\\secret").code, "PATH_TRAVERSAL_DENIED");
});

test("all filesystem paths are denied while no authorized roots are configured", () => {
  assert.equal(evaluate(task()).code, "NO_AUTHORIZED_ROOTS");
});

test("protocol cannot waive local confirmation", () => {
  const result = evaluate(task({ confirmation: "none" }));
  assert.equal(result.code, "LOCAL_CONFIRMATION_REQUIRED");
});

test("excessive timeout and elevation are denied", () => {
  assert.equal(evaluate(task({ timeout_seconds: 61 })).code, "TIMEOUT_EXCEEDS_POLICY");
  assert.equal(evaluate(task({ parameters: { working_directory: "D:\\repo", elevation: true } })).code, "UNKNOWN_PARAMETERS");
});

test("evaluation never grants execution permission", () => {
  const result = evaluate(task());
  assert.equal(result.execution_allowed, false);
  assert.equal(result.requires_confirmation, true);
});

test("malformed task is denied by default", () => {
  assert.equal(evaluate(null).code, "TASK_INVALID");
});
