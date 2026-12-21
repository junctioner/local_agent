const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const source = fs.readFileSync(
  require("node:path").join(__dirname, "../content/content.js"),
  "utf8"
);

function createHarness(initialStatus = "observed", sendMessage) {
  const timers = [];
  let sendCount = 0;
  let lastRequest = null;
  let mutationCallback;
  let record = {
    response_id: "assistant:stability-test-001",
    role: "assistant",
    status: initialStatus,
    completion_status: initialStatus === "observed" ? "confirmed" : initialStatus,
    content_hash: "hash-001",
    completion_evidence: initialStatus === "observed" ? {
      schema_version: 1, decision: "confirmed",
      response_id: "assistant:stability-test-001", content_hash: "hash-001",
      rule_id: "test-positive-signal",
      signals: [{ type: "verified_target_response_signal" }],
      confirmed_at: "2026-12-19T00:00:00.000Z"
    } : null,
    content: [{ type: "text", text: "hello" }]
  };

  class FakeElement {
    tagName = "DIV";
    parentElement = null;
    matches() { return true; }
    getAttribute() { return null; }
    querySelectorAll() { return []; }
  }
  const element = new FakeElement();
  class FakeMutationObserver {
    constructor(callback) { mutationCallback = callback; }
    observe() {}
  }
  const contract = {
    TYPES: { CONTENT_PING: "CLEA_CONTENT_PING", RESPONSE_UPSERT: "CLEA_RESPONSE_UPSERT" },
    isRequest: () => true,
    success: (_request, data) => ({ ok: true, data }),
    request: (type, payload) => ({ type, payload })
  };
  const sandbox = {
    console: { error() {}, info() {}, warn() {} },
    Element: FakeElement,
    MutationObserver: FakeMutationObserver,
    location: { origin: "https://chatgpt.com" },
    document: { querySelectorAll: () => [element], documentElement: {} },
    requestAnimationFrame: callback => queueMicrotask(callback),
    window: {
      setTimeout: (callback, delay) => {
        const timer = { callback, delay, cancelled: false, fired: false };
        timers.push(timer);
        return timer;
      },
      clearTimeout: timer => { if (timer) timer.cancelled = true; }
    },
    browser: {
      runtime: {
        onMessage: { addListener() {} },
        sendMessage: request => {
          sendCount += 1;
          lastRequest = request;
          return sendMessage ? sendMessage(request, sendCount) : Promise.resolve({ ok: true });
        }
      }
    },
    CLEA_MESSAGE_CONTRACT: contract,
    CLEA_CHATGPT_SELECTORS: { message: "[data-message]" },
    CLEA_READ_MESSAGE: () => ({ ...record, content: [...record.content] })
  };
  vm.runInNewContext(source, sandbox, { filename: "content.js" });
  return {
    timers, element,
    get sendCount() { return sendCount; },
    get lastRequest() { return lastRequest; },
    get record() { return record; },
    set record(value) { record = value; },
    mutate: callback => { callback(record); mutationCallback([]); },
    runTimer: timer => { if (!timer.cancelled && !timer.fired) { timer.fired = true; timer.callback(); } },
    flush: () => new Promise(resolve => setImmediate(resolve))
  };
}

test("streaming responses are not published; observed responses wait for the stability window", async () => {
  const h = createHarness("streaming");
  await h.flush();
  assert.equal(h.sendCount, 0);
  assert.equal(h.timers.length, 0);

  h.mutate(record => {
    record.status = "observed";
    record.completion_status = "confirmed";
    record.completion_evidence = {
      schema_version: 1, decision: "confirmed",
      response_id: record.response_id, content_hash: record.content_hash,
      rule_id: "test-positive-signal",
      signals: [{ type: "verified_target_response_signal" }],
      confirmed_at: "2026-12-19T00:00:00.000Z"
    };
  });
  await h.flush();
  assert.equal(h.sendCount, 0);
  assert.equal(h.timers.length, 1);
  assert.equal(h.timers[0].delay, 500);

  h.runTimer(h.timers[0]);
  await h.flush();
  assert.equal(h.sendCount, 1);
});

test("content changes during the stability window cancel the old snapshot", async () => {
  const h = createHarness();
  await h.flush();
  assert.equal(h.timers.length, 1);

  h.mutate(record => {
    record.content_hash = "hash-002";
    record.completion_evidence.content_hash = "hash-002";
    record.content = [{ type: "text", text: "updated" }];
  });
  await h.flush();
  assert.equal(h.timers.length, 2);
  assert.equal(h.timers[0].cancelled, true);

  h.runTimer(h.timers[0]);
  await h.flush();
  assert.equal(h.sendCount, 0, "cancelled timer must not publish the old snapshot");

  h.runTimer(h.timers[1]);
  await h.flush();
  assert.equal(h.sendCount, 1);
});

test("the response is re-read at timer expiry and a reverted streaming state blocks publication", async () => {
  const h = createHarness();
  await h.flush();
  h.record.status = "streaming";
  h.record.completion_status = "streaming";
  h.runTimer(h.timers[0]);
  await h.flush();
  assert.equal(h.sendCount, 0);
});

test("failed upsert retries after backoff and successful retry remains deduplicated", async () => {
  const h = createHarness("observed", (_request, count) =>
    count === 1 ? Promise.reject(new Error("temporary background failure")) : Promise.resolve({ ok: true })
  );
  await h.flush();
  assert.equal(h.sendCount, 0, "initial scan must wait for stability");
  h.runTimer(h.timers[0]);
  await h.flush();
  assert.equal(h.sendCount, 1);
  const retryTimer = h.timers.find(timer => timer.delay === 500 && !timer.cancelled && !timer.fired);
  assert.ok(retryTimer, "failed upsert should schedule the existing 500ms retry");

  h.runTimer(retryTimer);
  await h.flush();
  const retryStabilityTimer = h.timers.filter(timer => timer.delay === 500 && !timer.cancelled && !timer.fired).at(-1);
  assert.ok(retryStabilityTimer, "retry scan must pass through stability gate again");
  h.runTimer(retryStabilityTimer);
  await h.flush();
  assert.equal(h.sendCount, 2);

  h.mutate(() => {});
  await h.flush();
  assert.equal(h.sendCount, 2, "acknowledged fingerprint should not be sent again");
});


test("observed but unconfirmed responses are persisted as observations without completion evidence", async () => {
  const h = createHarness("streaming");
  h.mutate(record => {
    record.status = "observed";
    record.completion_status = "unconfirmed";
    record.completion_evidence = null;
  });
  await h.flush();
  assert.equal(h.timers.length, 1, "observed content should pass through the capture stability window");
  h.runTimer(h.timers[0]);
  await h.flush();
  assert.equal(h.sendCount, 1, "unconfirmed observation should be sent for storage");
  assert.equal(h.lastRequest.type, "CLEA_RESPONSE_UPSERT");
  assert.equal(h.lastRequest.payload.record.completion_status, "unconfirmed");
  assert.equal(h.lastRequest.payload.record.completion_evidence, null);
});

test("invalid completion evidence is downgraded but the response observation is still published", async () => {
  for (const mutateEvidence of [
    evidence => { evidence.response_id = "assistant:some-other-response"; },
    evidence => { evidence.content_hash = "hash-for-other-content"; },
    evidence => { evidence.signals = []; }
  ]) {
    const h = createHarness("streaming");
    h.mutate(record => {
      record.status = "observed";
      record.completion_status = "confirmed";
      record.completion_evidence = {
        schema_version: 1, decision: "confirmed",
        response_id: record.response_id, content_hash: record.content_hash,
        rule_id: "test-positive-signal",
        signals: [{ type: "verified_target_response_signal" }],
        confirmed_at: "2026-12-19T00:00:00.000Z"
      };
      mutateEvidence(record.completion_evidence);
    });
    await h.flush();
    assert.equal(h.timers.length, 1);
    h.runTimer(h.timers[0]);
    await h.flush();
    assert.equal(h.sendCount, 1);
    assert.equal(h.lastRequest.payload.record.completion_status, "unconfirmed");
    assert.equal(h.lastRequest.payload.record.completion_evidence, null);
  }
});
