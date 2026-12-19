const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../content/adapters/chatgpt/generation-state-detector.js"),
  "utf8"
);

function createDetector() {
  const sandbox = {};
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_CHATGPT_GENERATION_STATE;
}

function fakeDocument({ stop = false, voice = false } = {}) {
  const stopElement = { tagName: "BUTTON", disabled: false, getAttribute: () => null, getClientRects: () => [{}] };
  const voiceElement = { tagName: "BUTTON", disabled: false, getAttribute: () => null, getClientRects: () => [{}] };
  return {
    readyState: "complete",
    defaultView: { getComputedStyle: () => ({ display: "block", visibility: "visible", opacity: "1" }) },
    querySelectorAll(selector) {
      if (selector.includes('aria-label="停止"') || selector.includes('aria-label="Stop"') ||
          selector.includes('data-testid="stop-button"')) return stop ? [stopElement] : [];
      if (selector === 'button[data-composer-voice-start="true"]') return voice ? [voiceElement] : [];
      if (selector === "iframe") return [];
      return [];
    }
  };
}

test("detects generating from the stop button and absence of voice-start", () => {
  const result = createDetector().detect(fakeDocument({ stop: true }));
  assert.equal(result.state, "generating");
  assert.deepEqual({ ...result.evidence }, {
    stop_button_present: true,
    voice_button_present: false
  });
});

test("detects waiting for user from voice-start and absence of stop button", () => {
  const result = createDetector().detect(fakeDocument({ voice: true }));
  assert.equal(result.state, "waiting_for_user");
});

test("returns unknown when neither control is present", () => {
  assert.equal(createDetector().detect(fakeDocument()).state, "unknown");
});

test("returns conflict when both controls are present", () => {
  assert.equal(createDetector().detect(fakeDocument({ stop: true, voice: true })).state, "conflict");
});

test("tracker emits a change only when the observed page state changes", () => {
  const tracker = createDetector().createTracker();
  const first = tracker.observe(fakeDocument({ stop: true }));
  const repeated = tracker.observe(fakeDocument({ stop: true }));
  const transition = tracker.observe(fakeDocument({ voice: true }));
  assert.equal(first.first_observation, true);
  assert.equal(first.changed, false);
  assert.equal(repeated.changed, false);
  assert.equal(transition.changed, true);
  assert.equal(transition.previous_state, "generating");
  assert.equal(transition.current_state, "waiting_for_user");
});

test("state tracker does not invent a response identity", () => {
  const tracker = createDetector().createTracker();
  tracker.observe(fakeDocument({ stop: true }));
  const transition = tracker.observe(fakeDocument({ voice: true }));
  assert.equal(transition.response_id, undefined);
});


test("inspect reports selector matches, visibility, and frame context without page text", () => {
  const result = createDetector().inspect(fakeDocument({ stop: true, voice: true }));
  assert.equal(result.state, "conflict");
  assert.equal(result.composer_diagnostic.stop_button.match_count, 1);
  assert.equal(result.composer_diagnostic.voice_start_button.match_count, 1);
  assert.equal(result.composer_diagnostic.stop_button.matches[0].visibility, "visible_or_layouted");
  assert.equal(result.composer_diagnostic.frame_context, "top_document");
  assert.equal(JSON.stringify(result).includes("PRIVATE"), false);
});

test("inspect tolerates documents without layout APIs", () => {
  const doc = { querySelectorAll: () => [], readyState: "loading" };
  const result = createDetector().inspect(doc);
  assert.equal(result.state, "unknown");
  assert.equal(result.composer_diagnostic.stop_button.match_count, 0);
  assert.equal(result.composer_diagnostic.voice_start_button.match_count, 0);
  assert.equal(result.composer_diagnostic.stop_button.matches.length, 0);
});
