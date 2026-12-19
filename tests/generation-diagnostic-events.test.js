const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../content/adapters/chatgpt/generation-diagnostic-events.js"),
  "utf8"
);

function createStore() {
  const sandbox = {};
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_GENERATION_DIAGNOSTIC_EVENTS;
}

function event(overrides = {}) {
  return {
    response_id: "assistant:r1",
    conversation_id: "conversation-1",
    content_hash: "hash-1",
    event_kind: "dom_attribute_changed",
    source: "mutation_observer",
    scope: {
      relation: "response",
      depth: 0,
      element: {
        tag: "BUTTON",
        attributes: {
          "data-testid": "stop-button",
          "aria-label": "Stop generating",
          "data-secret": "must-not-be-captured"
        }
      }
    },
    change: {
      attribute_name: "aria-label",
      old_value: "Stop generating",
      new_value: "Regenerate",
      added_element_count: 0,
      removed_element_count: 0,
      text_content: "PRIVATE RESPONSE BODY"
    },
    ...overrides
  };
}

test("event envelope binds each observation to response identity and content hash", () => {
  const store = createStore();
  const first = store.record(event());
  const second = store.record(event({ event_kind: "dom_child_list_changed", change: { added_element_count: 1 } }));
  assert.equal(first.schema_version, 1);
  assert.equal(first.response_id, "assistant:r1");
  assert.equal(first.content_hash, "hash-1");
  assert.equal(first.signal_assessment, "observation");
  assert.equal(first.completion_status, undefined);
  assert.equal(first.completion_evidence, undefined);
  assert.equal(second.sequence, first.sequence + 1);
  assert.notEqual(second.event_id, first.event_id);
  assert.equal(store.snapshot().event_count, 2);
});

test("events for separate responses never cross-associate", () => {
  const store = createStore();
  store.record(event({ response_id: "assistant:r1", content_hash: "hash-a" }));
  store.record(event({ response_id: "assistant:r2", content_hash: "hash-b" }));
  const snapshot = JSON.parse(JSON.stringify(store.snapshot()));
  assert.deepEqual(snapshot.events.map(item => item.response_id), ["assistant:r1", "assistant:r2"]);
  assert.deepEqual(snapshot.events.map(item => item.content_hash), ["hash-a", "hash-b"]);
});

test("diagnostic metadata is allowlisted and never captures response text or arbitrary attributes", () => {
  const store = createStore();
  const recorded = store.record(event());
  const serialized = JSON.stringify(recorded);
  assert.equal(serialized.includes("PRIVATE RESPONSE BODY"), false);
  assert.equal(serialized.includes("must-not-be-captured"), false);
  assert.equal(recorded.scope.element.attributes["data-testid"], "stop-button");
  assert.equal(recorded.change.text_content, undefined);
  assert.equal(recorded.signal_assessment, "observation");
});

test("snapshots are deduplicated and per-response history is bounded", () => {
  const store = createStore();
  const initial = event({ event_kind: "initial_snapshot", source: "initial_snapshot" });
  assert.ok(store.record(initial));
  assert.equal(store.record(initial), null);
  for (let index = 0; index < 45; index++) {
    store.record(event({
      event_kind: "dom_child_list_changed",
      change: { added_element_count: index + 1 }
    }));
  }
  const snapshot = JSON.parse(JSON.stringify(store.snapshot()));
  assert.equal(snapshot.events.filter(item => item.response_id === "assistant:r1").length, 40);
  assert.equal(snapshot.discarded_event_count, 6);
});

test("invalid event kinds, sources, scopes, and unapproved attribute names are rejected or omitted", () => {
  const store = createStore();
  assert.equal(store.record(event({ event_kind: "completion_confirmed" })), null);
  assert.equal(store.record(event({ source: "page_script" })), null);
  assert.equal(store.record(event({ scope: { relation: "unknown", depth: 0, element: { tag: "DIV" } } })), null);
  const recorded = store.record(event({
    change: { attribute_name: "value", old_value: "secret", new_value: "secret" }
  }));
  assert.equal(recorded.change.attribute_name, undefined);
  assert.equal(recorded.signal_assessment, "observation");
});

test("global ring buffer is bounded and reports discarded history", () => {
  const store = createStore();
  for (let index = 0; index < 205; index++) {
    store.record(event({
      response_id: "assistant:unique-" + index,
      event_kind: "dom_child_list_changed",
      change: { added_element_count: 1 }
    }));
  }
  const snapshot = JSON.parse(JSON.stringify(store.snapshot()));
  assert.equal(snapshot.event_count, 200);
  assert.equal(snapshot.discarded_event_count, 5);
  assert.deepEqual(snapshot.overflow, {
    event_kind: "diagnostic_overflow",
    discarded_event_count: 5
  });
});

test("page-level generation state events remain observations without response binding or completion promotion", () => {
  const store = createStore();
  const recorded = store.record({
    response_id: null,
    conversation_id: null,
    content_hash: null,
    event_kind: "chatgpt_generation_state_changed",
    source: "mutation_observer",
    scope: { relation: "page", depth: 0, element: null },
    change: {
      previous_state: "generating",
      current_state: "waiting_for_user",
      stop_button_present: false,
      voice_button_present: true,
      completion_status: "confirmed",
      response_text: "must-not-be-captured"
    }
  });
  assert.equal(recorded.response_id, null);
  assert.deepEqual(JSON.parse(JSON.stringify(recorded.change)), {
    previous_state: "generating",
    current_state: "waiting_for_user",
    stop_button_present: false,
    voice_button_present: true
  });
  assert.equal(recorded.signal_assessment, "observation");
  assert.equal(recorded.completion_status, undefined);
  assert.equal(JSON.stringify(recorded).includes("must-not-be-captured"), false);
});


test("accepts content_ping as a source for page-level observation events", () => {
  const store = createStore();
  const recorded = store.record({
    response_id: null, conversation_id: null, content_hash: null,
    event_kind: "chatgpt_generation_state_changed", source: "content_ping",
    scope: { relation: "page", depth: 0, element: null },
    change: {
      previous_state: "generating", current_state: "waiting_for_user",
      stop_button_present: false, voice_button_present: true
    }
  });
  assert.equal(recorded.source, "content_ping");
  assert.equal(recorded.response_id, null);
  assert.equal(recorded.signal_assessment, "observation");
});


test("unchanged attribute values are dropped and counted without consuming event capacity", () => {
  const store = createStore();
  const dropped = store.record(event({
    change: { attribute_name: "data-dil-message-id", old_value: "same", new_value: "same" }
  }));
  assert.equal(dropped, null);
  const snapshot = store.snapshot();
  assert.equal(snapshot.event_count, 0);
  assert.equal(snapshot.no_op_attribute_events_dropped, 1);
});

test("attribute changes with unavailable old and new values are retained", () => {
  const store = createStore();
  const recorded = store.record(event({
    change: { attribute_name: "aria-label", old_value: null, new_value: null }
  }));
  assert.ok(recorded);
  const snapshot = store.snapshot();
  assert.equal(snapshot.event_count, 1);
  assert.equal(snapshot.no_op_attribute_events_dropped, 0);
});

test("response activity timeline preserves content-change timestamps independently of event ring buffer", () => {
  const store = createStore();
  store.record(event({ event_kind: "observer_attached", change: {} }));
  store.record(event({ event_kind: "response_content_fingerprint_changed", content_hash: "hash-2", change: {} }));
  store.record(event({ event_kind: "response_content_fingerprint_changed", content_hash: "hash-3", change: {} }));
  for (let index = 0; index < 205; index++) {
    store.record(event({
      response_id: "assistant:r1",
      content_hash: "hash-noise-" + index,
      event_kind: "dom_child_list_changed",
      change: { added_element_count: 1 }
    }));
  }
  const snapshot = JSON.parse(JSON.stringify(store.snapshot()));
  const timeline = snapshot.response_activity_timeline.find(item => item.response_id === "assistant:r1");
  assert.ok(timeline);
  assert.equal(timeline.content_change_count, 2);
  assert.equal(timeline.content_change_timestamps.length, 2);
  assert.ok(timeline.first_seen_at);
  assert.ok(timeline.last_content_change_at);
});

test("page state correlation is explicitly temporal inference and never completion evidence", () => {
  const store = createStore();
  store.record(event({
    event_kind: "response_content_fingerprint_changed",
    content_hash: "hash-latest",
    change: {}
  }));
  store.record({
    response_id: null,
    conversation_id: null,
    content_hash: null,
    event_kind: "chatgpt_generation_state_changed",
    source: "mutation_observer",
    scope: { relation: "page", depth: 0, element: null },
    change: {
      previous_state: "generating",
      current_state: "waiting_for_user",
      stop_button_present: false,
      voice_button_present: true
    }
  });
  const snapshot = JSON.parse(JSON.stringify(store.snapshot()));
  assert.equal(snapshot.page_state_correlations.length, 1);
  const correlation = snapshot.page_state_correlations[0];
  assert.equal(correlation.response_id, "assistant:r1");
  assert.equal(correlation.correlation_type, "temporal_proximity_only");
  assert.equal(correlation.is_response_completion_evidence, false);
  assert.match(correlation.note, /not bound to a response/i);
  assert.equal(snapshot.events.find(item => item.scope.relation === "page").response_id, null);
});


test("response action-region snapshots retain only bounded allowlisted control metadata", () => {
  const store = createStore();
  const controls = Array.from({ length: 25 }, (_, index) => ({
    tag: "BUTTON",
    attributes: {
      "data-testid": "response-action-" + index,
      "aria-label": "private visible label",
      title: "private title",
      "data-secret": "must-not-be-captured"
    },
    text: "PRIVATE RESPONSE TEXT"
  }));
  const recorded = store.record({
    response_id: "assistant:controls-1",
    conversation_id: "conversation-1",
    content_hash: "hash-controls-1",
    event_kind: "related_control_snapshot",
    source: "initial_snapshot",
    scope: {
      relation: "response_action_region",
      depth: 2,
      element: { tag: "DIV", attributes: { "data-testid": "response-actions" } }
    },
    change: { control_count: 25, controls, controls_truncated: true }
  });
  assert.equal(recorded.scope.relation, "response_action_region");
  assert.equal(recorded.change.control_count, 25);
  assert.equal(recorded.change.controls.length, 20);
  assert.equal(recorded.change.controls_truncated, true);
  const serialized = JSON.stringify(recorded);
  assert.equal(serialized.includes("PRIVATE RESPONSE TEXT"), false);
  assert.equal(serialized.includes("private visible label"), false);
  assert.equal(serialized.includes("private title"), false);
  assert.equal(serialized.includes("must-not-be-captured"), false);
  assert.equal(recorded.change.controls[0].attributes["data-testid"], "response-action-0");
});

test("related control snapshots remain bound to their response and content hash", () => {
  const store = createStore();
  const make = (response_id, content_hash, testid) => store.record({
    response_id, conversation_id: "conversation-1", content_hash,
    event_kind: "related_control_snapshot", source: "rescan",
    scope: {
      relation: "response_action_region", depth: 1,
      element: { tag: "DIV", attributes: {} }
    },
    change: {
      control_count: 1,
      controls: [{ tag: "BUTTON", attributes: { "data-testid": testid } }],
      controls_truncated: false
    }
  });
  make("assistant:a", "hash-a1", "copy-a");
  make("assistant:b", "hash-b1", "copy-b");
  make("assistant:a", "hash-a2", "copy-a");
  // The store is evaluated in a VM context; normalize its snapshot into the
  // test realm before using strict deep equality on arrays.
  const events = JSON.parse(JSON.stringify(store.snapshot())).events;
  assert.deepEqual(events.map(item => item.response_id), ["assistant:a", "assistant:b", "assistant:a"]);
  assert.deepEqual(events.map(item => item.content_hash), ["hash-a1", "hash-b1", "hash-a2"]);
});

test("related control snapshots are not suppressed when controls change under the same response hash", () => {
  const store = createStore();
  const make = testid => store.record({
    response_id: "assistant:same", conversation_id: null, content_hash: "same-hash",
    event_kind: "related_control_snapshot", source: "mutation_observer",
    scope: { relation: "response_action_region", depth: 1, element: { tag: "DIV", attributes: {} } },
    change: { control_count: 1, controls: [{ tag: "BUTTON", attributes: { "data-testid": testid } }] }
  });
  assert.ok(make("copy"));
  assert.ok(make("regenerate"));
  assert.equal(store.snapshot().event_count, 2);
});


test("nested control metadata is cloned so callers cannot mutate retained event history", () => {
  const store = createStore();
  const recorded = store.record({
    response_id: "assistant:immutable",
    conversation_id: null,
    content_hash: "hash-immutable",
    event_kind: "related_control_snapshot",
    source: "initial_snapshot",
    scope: {
      relation: "response_action_region",
      depth: 1,
      element: { tag: "DIV", attributes: {} }
    },
    change: {
      control_count: 1,
      controls: [{ tag: "BUTTON", attributes: { "data-testid": "copy" } }]
    }
  });
  recorded.change.controls[0].attributes["data-testid"] = "caller-mutated";
  const snapshot = store.snapshot();
  assert.equal(snapshot.events[0].change.controls[0].attributes["data-testid"], "copy");
  snapshot.events[0].change.controls[0].attributes["data-testid"] = "snapshot-mutated";
  assert.equal(store.snapshot().events[0].change.controls[0].attributes["data-testid"], "copy");
});


test("empty response action-region inventories are retained as observations", () => {
  const store = createStore();
  const recorded = store.record({
    response_id: "assistant:no-controls",
    conversation_id: null,
    content_hash: "hash-no-controls",
    event_kind: "related_control_snapshot",
    source: "mutation_observer",
    scope: {
      relation: "response_action_region",
      depth: 1,
      element: { tag: "DIV", attributes: {} }
    },
    change: { control_count: 0, controls: [], controls_truncated: false }
  });
  assert.ok(recorded);
  assert.equal(recorded.change.control_count, 0);
  assert.deepEqual(JSON.parse(JSON.stringify(recorded.change.controls)), []);
  assert.equal(recorded.signal_assessment, "observation");
  assert.equal(recorded.completion_status, undefined);
});
