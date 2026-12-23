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
    completion_status: "unconfirmed",
    completion_evidence: null,
    content_hash: "hash-001",
    content: [{ type: "text", text: "hello" }]
  };
  let nextTimerId = 1;

  class FakeElement {
    matches() { return true; }
    querySelectorAll() { return []; }
    getAttribute() { return null; }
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
    console: { error() {}, debug() {} },
    Element: FakeElement,
    MutationObserver: FakeMutationObserver,
    location: { origin: "https://chatgpt.com", pathname: "/c/test", href: "https://chatgpt.com/c/test" },
    document: { querySelectorAll: () => [element], documentElement: {} },
    requestAnimationFrame: callback => queueMicrotask(callback),
    window: {
      setTimeout: (callback, delay) => {
        const item = { id: nextTimerId++, callback, delay };
        timers.push(item);
        return item.id;
      },
      clearTimeout: id => {
        const index = timers.findIndex(item => item.id === id);
        if (index >= 0) timers.splice(index, 1);
      }
    },
    browser: {
      runtime: {
        onMessage: { addListener() {} },
        sendMessage: request => {
          sendCount++;
          lastRequest = request;
          return sendMessage ? sendMessage(request, sendCount) : Promise.resolve({ ok: true });
        }
      }
    },
    CLEA_MESSAGE_CONTRACT: contract,
    CLEA_CHATGPT_SELECTORS: {
      message: "[data-message]",
      assistantMessage: "[data-assistant-message]",
      generatingIndicators: []
    },
    CLEA_READ_MESSAGE: () => record
  };
  vm.runInNewContext(source, sandbox, { filename: "content.js" });
  return {
    timers, element,
    get sendCount() { return sendCount; },
    get lastRequest() { return lastRequest; },
    get record() { return record; },
    set record(value) { record = value; },
    mutate: callback => { callback(record); mutationCallback([]); },
    flush: () => new Promise(resolve => setImmediate(resolve)),
    runTimer: async index => {
      const [timer] = timers.splice(index, 1);
      timer.callback();
      await new Promise(resolve => setImmediate(resolve));
    }
  };
}

test("observed unconfirmed response is persisted only after the quiet window", async () => {
  const h = createHarness("observed");
  await h.flush();
  assert.equal(h.sendCount, 0);
  assert.equal(h.timers.length, 1);
  assert.equal(h.timers[0].delay, 500);
  await h.runTimer(0);
  assert.equal(h.sendCount, 1);
  assert.equal(h.lastRequest.type, "CLEA_RESPONSE_UPSERT");
  assert.equal(h.lastRequest.payload.record.completion_status, "unconfirmed");
  assert.equal(h.lastRequest.payload.record.completion_evidence, null);
});

test("streaming responses are not published; transition to observed starts the quiet window", async () => {
  const h = createHarness("streaming");
  await h.flush();
  assert.equal(h.sendCount, 0);
  assert.equal(h.timers.length, 0);
  h.mutate(record => { record.status = "observed"; });
  await h.flush();
  assert.equal(h.sendCount, 0);
  assert.equal(h.timers.length, 1);
  await h.runTimer(0);
  assert.equal(h.sendCount, 1);
});

test("failed upsert retries after backoff and deduplicates after successful retry", async () => {
  const h = createHarness("observed", (_request, count) =>
    count === 1 ? Promise.reject(new Error("temporary background failure")) : Promise.resolve({ ok: true }));
  await h.flush();
  await h.runTimer(0);
  assert.equal(h.sendCount, 1);
  assert.equal(h.timers.length, 1);
  assert.equal(h.timers[0].delay, 500);
  await h.runTimer(0);
  assert.equal(h.timers.length, 1, "retry should return through the stability window");
  assert.equal(h.timers[0].delay, 500);
  await h.runTimer(0);
  assert.equal(h.sendCount, 2);
  assert.equal(h.timers.length, 0);
  h.mutate(() => {});
  await h.flush();
  assert.equal(h.sendCount, 2);
});
