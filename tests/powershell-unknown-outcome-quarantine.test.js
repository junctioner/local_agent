import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const sidebar = readFileSync(new URL("../sidebar/sidebar.js", import.meta.url), "utf8");
const html = readFileSync(new URL("../sidebar/sidebar.html", import.meta.url), "utf8");
const manager = readFileSync(new URL("../host/clea_host/application/powershell_session_manager.py", import.meta.url), "utf8");
const service = readFileSync(new URL("../host/clea_host/application/development_powershell_execution_service.py", import.meta.url), "utf8");

test("unknown-result quarantine is explicit, durable, and does not mutate task or attempt history", () => {
  assert.match(html, /quarantine-unknown-powershell-command/);
  assert.match(sidebar, /POWERSHELL_UNKNOWN_QUARANTINE_KEY = "clea\.powershellUnknownQuarantineTaskIds"/);
  assert.match(sidebar, /!quarantinedUnknownPowerShellTaskIds\.has\(task\.task_id\)/);
  assert.match(sidebar, /execution_result_recovery\?\.status !== "unknown"/);
  assert.match(sidebar, /window\.confirm\([\s\S]*?真实执行结果仍然未知[\s\S]*?绝不会重新执行/);
  assert.match(sidebar, /await browser\.storage\.local\.set\(\{ \[POWERSHELL_UNKNOWN_QUARANTINE_KEY\]: ids \}\)/);
  assert.match(sidebar, /未知任务已隔离；原始记录保留且不会重放/);
  const handler = sidebar.slice(
    sidebar.indexOf('document.getElementById("quarantine-unknown-powershell-command")?.addEventListener'),
    sidebar.indexOf('skipPowerShellCommandButton?.addEventListener("click"', sidebar.indexOf('document.getElementById("quarantine-unknown-powershell-command")?.addEventListener'))
  );
  assert.doesNotMatch(handler, /TASK_REVIEW|TASK_EXECUTION_AUTHORIZE|NATIVE_POWERSHELL_EXECUTION/);
});

test("post-dispatch execution exceptions remain unresolved instead of being written as failed", () => {
  assert.match(manager, /raise PowerShellSessionError\("POWERSHELL_EXECUTION_OUTCOME_UNKNOWN"\) from exc/);
  assert.match(service, /if exc\.code == "POWERSHELL_EXECUTION_OUTCOME_UNKNOWN":[\s\S]*?raise/);
  assert.doesNotMatch(service, /POWERSHELL_EXECUTION_OUTCOME_UNKNOWN[\s\S]{0,240}_finish\(attempt_id, "failed"/);
});
