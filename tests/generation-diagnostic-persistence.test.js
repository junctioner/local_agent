const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

function read(file) {
  return fs.readFileSync(path.join(__dirname, "..", file), "utf8");
}

test("generation diagnostic snapshots use a dedicated content-to-background message", () => {
  const contract = read("extension/message-contract.js");
  const content = read("content/content.js");
  const background = read("extension/background.js");
  assert.match(contract, /GENERATION_DIAGNOSTICS_UPSERT/);
  assert.match(content, /scheduleDiagnosticFlush/);
  assert.match(content, /diagnosticStore\.snapshot\(\)/);
  assert.match(background, /isChatGPTContentSender\(sender\)/);
  assert.match(background, /MAX_DIAGNOSTIC_SNAPSHOT_BYTES/);
  assert.match(background, /MAX_DIAGNOSTIC_TABS/);
  assert.match(background, /DIAGNOSTIC_SNAPSHOT_INVALID/);
});

test("diagnostic query is extension-page-only and does not touch task or execution flows", () => {
  const background = read("extension/background.js");
  const queryAt = background.indexOf("GENERATION_DIAGNOSTICS_QUERY");
  const extensionGuardAt = background.indexOf("if (!isExtensionPageSender(sender))");
  assert.ok(queryAt > extensionGuardAt);
  assert.match(background, /GENERATION_DIAGNOSTICS_KEY/);
  assert.doesNotMatch(background.slice(queryAt, queryAt + 1200), /NATIVE_TASK_SUBMIT|CLEA_NATIVE_MESSAGING|POLICY/);
});

test("sidebar renders bounded diagnostic metadata without response body content", () => {
  const html = read("sidebar/sidebar.html");
  const sidebar = read("sidebar/sidebar.js");
  assert.match(html, /generation-diagnostics-events/);
  assert.match(sidebar, /renderGenerationDiagnostics/);
  assert.match(sidebar, /events\.slice\(-80\)/);
  assert.match(sidebar, /event\.event_kind/);
  assert.doesNotMatch(sidebar, /event\.content|response_text/);
});
