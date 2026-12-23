const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const background = fs.readFileSync(
  path.join(__dirname, "../extension/background.js"), "utf8"
);
const nativeMessaging = fs.readFileSync(
  path.join(__dirname, "../extension/native-messaging.js"), "utf8"
);
const host = fs.readFileSync(
  path.join(__dirname, "../host/clea_native_host.py"), "utf8"
);
const hostStore = fs.readFileSync(
  path.join(__dirname, "../host/clea_host/native_host_task_intake.py"), "utf8"
);
const executionHandler = fs.readFileSync(
  path.join(__dirname, "../extension/task-execution-authorization-handler.js"), "utf8"
);

test("extension exposes the Host's durable PowerShell attempt query", () => {
  assert.match(nativeMessaging, /queryPowerShellExecutionResult/);
  assert.match(nativeMessaging, /powershell_execution_result_query/);
  assert.match(nativeMessaging, /powershell_execution_result_get/);
  assert.match(host, /if message_type == "powershell_execution_result_get"/);
  assert.match(hostStore, /def get_development_powershell_execution_result/);
});

test("recovery binds the returned attempt to the original execution and review receipts", () => {
  assert.match(background, /NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY/);
  assert.match(background, /result\.execution_intent_id !== intent\.execution_intent_id/);
  assert.match(background, /result\.request_revision !== intent\.request_revision/);
  assert.match(background, /result\.task_digest !== intent\.task_digest/);
  assert.match(background, /result\.script_sha256 !== intent\.script_sha256/);
  assert.match(background, /result\.review_authorization_record_id !== task\.host_review_receipt\.authorization_record_id/);
  assert.match(background, /host_execution_result: queried\.result/);
  assert.match(background, /Never let an older/);
  assert.match(background, /latestTask\.host_execution_result\?\.status/);
});

test("missing or unknown execution outcomes are never automatically replayed", () => {
  const recoveryStart = background.indexOf(
    'if (message.type === contract.TYPES.NATIVE_POWERSHELL_EXECUTION_RESULT_QUERY)'
  );
  const recoveryEnd = background.indexOf(
    'if (message.type === contract.TYPES.NATIVE_TASK_RESULT_QUERY)', recoveryStart
  );
  assert.ok(recoveryStart >= 0 && recoveryEnd > recoveryStart);
  const recoveryHandler = background.slice(recoveryStart, recoveryEnd);
  assert.match(recoveryHandler, /"not_found"/);
  assert.doesNotMatch(recoveryHandler, /executeDevelopmentPowerShell\s*\(/);
  assert.match(hostStore, /outcome_unknown/);
  assert.match(hostStore, /"unknown" if outcome_unknown else row\["status"\]/);
});



test("unknown attempts expose queue-release evidence without claiming execution completion", () => {
  assert.match(hostStore, /queue_release_safe/);
  assert.match(hostStore, /safe_to_advance/);
  assert.match(hostStore, /"unknown" if outcome_unknown else row\["status"\]/);
  assert.match(hostStore, /os\.name == "nt"/);
});

test("execution intent is durable before PowerShell is dispatched", () => {
  const intentPersist = executionHandler.indexOf('await browser.storage.local.set({ "clea.protocolTasks": tasks });');
  const dispatch = executionHandler.indexOf("nativeMessaging.executeDevelopmentPowerShell(");
  assert.ok(intentPersist >= 0 && dispatch > intentPersist);
  assert.match(executionHandler, /execution_intent: persisted\.receipt/);
  assert.match(executionHandler, /status: "unknown"/);
  assert.match(executionHandler, /Only a Host-confirmed terminal result advances this queue item/);
});

test("recovered terminal outcomes release the final non-manual task group", () => {
  assert.match(background, /closePowerShellGroupSession\(/);
  assert.match(background, /\["completed", "failed", "timed_out"\]\.includes\(queried\.result\.status\)/);
  assert.match(background, /task\.manual_terminal_session !== true/);
});
