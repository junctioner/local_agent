const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../sidebar/generation-diagnostic-export.js"),
  "utf8"
);

function createBuilder() {
  const sandbox = {};
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_GENERATION_DIAGNOSTIC_EXPORT;
}

test("empty page and event diagnostics produce no export", () => {
  const builder = createBuilder();
  assert.equal(builder.build({}), null);
  assert.equal(builder.build({ eventSnapshot: { events: [] } }), null);
});

test("events are grouped by response identity and retain their original event data", () => {
  const builder = createBuilder();
  const events = [
    { response_id: "assistant:a", content_hash: "hash-a", event_kind: "observer_attached", signal_assessment: "observation" },
    { response_id: "assistant:b", content_hash: "hash-b", event_kind: "dom_child_list_changed", signal_assessment: "observation" },
    { response_id: "assistant:a", content_hash: "hash-a2", event_kind: "response_content_fingerprint_changed", signal_assessment: "observation" },
    { response_id: null, event_kind: "related_control_snapshot" }
  ];
  const result = JSON.parse(JSON.stringify(builder.build({
    pageState: { completion_status: "unconfirmed" },
    eventSnapshot: { diagnostic_version: 1, session_id: "session-1", events, discarded_event_count: 2,
      overflow: { event_kind: "diagnostic_overflow", discarded_event_count: 2 } }
  })));
  assert.deepEqual(result.event_history.responses.map(item => item.response_id), ["assistant:a", "assistant:b"]);
  assert.equal(result.event_history.responses[0].events.length, 2);
  assert.deepEqual(result.event_history.responses[0].content_hashes, ["hash-a", "hash-a2"]);
  assert.equal(result.event_history.page_events.length, 1);
  assert.equal(result.event_history.discarded_event_count, 2);
  assert.equal(result.policy.completion_decisions_created, false);
  assert.equal(result.policy.unconfirmed_must_not_be_promoted, true);
});

test("protocol candidate and rejection outcomes are correlated to matching response only", () => {
  const builder = createBuilder();
  const result = JSON.parse(JSON.stringify(builder.build({
    eventSnapshot: { events: [{ response_id: "assistant:a", event_kind: "initial_snapshot" }] },
    protocolLogs: [
      { response_id: "assistant:a", outcome: "rejected", code: "COMPLETION_UNCONFIRMED", reason: "no trusted evidence", task_id: null },
      { response_id: "assistant:other", outcome: "accepted", code: "OK", reason: "not related", task_id: "task-2" }
    ]
  })));
  assert.equal(result.protocol_results.length, 1);
  assert.equal(result.protocol_results[0].outcome, "rejected");
  assert.equal(result.protocol_results[0].reason, "no trusted evidence");
  assert.equal(JSON.stringify(result).includes("not related"), false);
});

test("export does not copy unapproved protocol log fields", () => {
  const builder = createBuilder();
  const result = JSON.parse(JSON.stringify(builder.build({
    eventSnapshot: { events: [{ response_id: "assistant:a" }] },
    protocolLogs: [{ response_id: "assistant:a", outcome: "rejected", private_payload: "must-not-export" }]
  })));
  assert.equal(JSON.stringify(result).includes("must-not-export"), false);
});


test("exports Composer selector diagnostics as a separate page-level snapshot", () => {
  const composerDiagnostic = {
    sampled_at: "2026-12-19T00:00:00.000Z",
    frame_context: "top_document",
    stop_button: { match_count: 0, matches: [] },
    voice_start_button: { match_count: 1, matches: [{ visibility: "visible_or_layouted" }] }
  };
  const result = globalThis.CLEA_GENERATION_DIAGNOSTIC_EXPORT.build({
    pageState: { completion_status: "unconfirmed" },
    composerDiagnostic,
    eventSnapshot: { diagnostic_version: 1, events: [] },
    protocolLogs: []
  });
  assert.deepEqual(result.composer_diagnostic, composerDiagnostic);
  assert.equal(result.page_state.completion_status, "unconfirmed");
});
