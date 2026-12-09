const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/policy-rules.js"), "utf8");
const sandbox = { globalThis: {}, Object };
vm.runInNewContext(source, sandbox);
const rules = sandbox.globalThis.CLEA_POLICY_RULES;

test("policy catalog is deny-by-default and execution remains globally disabled", () => {
  assert.equal(rules.mode, "deny_by_default");
  assert.equal(rules.default_decision, "deny");
  assert.equal(rules.execution_enabled, false);
});

test("protocol confirmation fields cannot override local confirmation", () => {
  assert.equal(rules.confirmation.required_for_all_tasks, true);
  assert.equal(rules.confirmation.protocol_field_can_override, false);
});

test("only documented read-only Git and Data candidate actions are catalogued", () => {
  assert.deepEqual(Object.keys(rules.executors.git.candidate_actions).sort(),
    ["branch_list", "diff", "log", "status"]);
  assert.deepEqual(Object.keys(rules.executors.data.candidate_actions).sort(),
    ["csv_inspect", "json_validate"]);
  assert.equal(rules.executors.git.enabled, false);
  assert.equal(rules.executors.data.enabled, false);
});

test("write-capable and code-execution executors remain disabled", () => {
  for (const executor of ["file", "python", "powershell", "workflow"]) {
    assert.equal(rules.executors[executor].enabled, false);
    assert.deepEqual(Object.keys(rules.executors[executor].candidate_actions), []);
  }
});

test("filesystem access is denied until authorized roots are explicitly configured", () => {
  assert.equal(rules.filesystem.authorized_roots.length, 0);
  assert.equal(rules.filesystem.path_traversal, "deny");
  assert.equal(rules.filesystem.overwrite, "deny");
  assert.equal(rules.filesystem.delete, "deny");
});

test("resource and privilege limits are conservative", () => {
  assert.equal(rules.limits.max_timeout_seconds, 60);
  assert.equal(rules.limits.max_output_bytes, 1048576);
  assert.equal(rules.limits.max_concurrent_tasks, 1);
  assert.equal(rules.limits.allow_elevation, false);
  assert.equal(rules.limits.allow_shell_interpretation, false);
  assert.equal(rules.limits.allow_network_access, false);
});

test("policy catalog is immutable", () => {
  assert.equal(Object.isFrozen(rules), true);
  assert.equal(Object.isFrozen(rules.executors.git.candidate_actions.status.parameters), true);
});
