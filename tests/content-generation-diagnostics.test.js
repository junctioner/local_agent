const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const source = fs.readFileSync(
  path.join(__dirname, "../content/content.js"),
  "utf8"
);

test("content observer connects the bounded WP05 diagnostic store", () => {
  assert.match(source, /globalThis\.CLEA_GENERATION_DIAGNOSTIC_EVENTS/);
  assert.match(source, /globalThis\.CLEA_CHATGPT_GENERATION_STATE/);
  assert.match(source, /recordDiagnostic\("observer_attached"/);
  assert.match(source, /recordDiagnostic\("initial_snapshot"/);
  assert.match(source, /recordDiagnostic\("response_content_fingerprint_changed"/);
  assert.match(source, /recordDiagnostic\("dom_child_list_changed"/);
  assert.match(source, /recordDiagnostic\("dom_attribute_changed"/);
  assert.match(source, /related_control_snapshot/);
  assert.match(source, /diagnosticControlFingerprints/);
  assert.match(source, /allControls\.slice\(0, 20\)/);
  assert.match(source, /controls_truncated: allControls\.length > 20/);
});

test("page-level generation state remains separate from response identity", () => {
  assert.match(source, /relation: "page", depth: 0, element: null/);
  assert.match(source, /recordDiagnostic\("chatgpt_generation_state_snapshot"/);
  assert.match(source, /recordDiagnostic\("chatgpt_generation_state_changed"/);
  assert.match(source, /response\?\.response_id \|\| null/);
});

test("diagnostic collection is fail-open and does not alter response publishing", () => {
  assert.match(source, /Diagnostics must never interrupt normal response capture/);
  assert.match(source, /function publish\(element\)/);
  assert.match(source, /contract\.TYPES\.RESPONSE_UPSERT/);
  assert.match(source, /execution authorization/);
  assert.match(source, /observer\.observe\(document\.documentElement/);
});

test("mutation observation is bounded to an explicit attribute allowlist", () => {
  assert.match(source, /attributeFilter: \[/);
  assert.match(source, /"data-testid", "data-state", "data-status"/);
  assert.match(source, /"aria-label", "aria-disabled", "disabled", "role", "type"/);
});

test("response lifecycle records identity changes, detach, and reattach", () => {
  assert.match(source, /response_identity_changed/);
  assert.match(source, /response_detached/);
  assert.match(source, /response_reattached/);
  assert.match(source, /recordDetachedResponse\(node\)/);
  assert.match(source, /diagnosticElementIdentities = new WeakMap\(\)/);
});


test("response diagnostic caches and detached markers have a fixed memory bound", () => {
  assert.match(source, /MAX_DIAGNOSTIC_RESPONSE_TRACKING = 50/);
  assert.ok(source.includes("function rememberDiagnosticValue(map, key, value)"));
  assert.ok(source.includes("while (map.size > MAX_DIAGNOSTIC_RESPONSE_TRACKING)"));
  assert.ok(source.includes("function rememberDetachedResponse(responseId)"));
  assert.ok(source.includes("while (detachedDiagnosticResponses.size > MAX_DIAGNOSTIC_RESPONSE_TRACKING)"));
  assert.ok(source.includes("rememberDiagnosticValue(diagnosticFingerprints"));
  assert.ok(source.includes("rememberDiagnosticValue(diagnosticControlFingerprints"));
  assert.ok(source.includes("rememberDiagnosticValue(diagnosticResponseCache"));
});
