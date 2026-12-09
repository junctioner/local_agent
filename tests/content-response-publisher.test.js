const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const source = fs.readFileSync(
  require("node:path").join(__dirname, "../content/content.js"),
  "utf8"
);

test("response upsert retries after a failed acknowledgement and deduplicates after success", async () => {
  const timers = [];
  let sendCount = 0;
  let mutationCallback;
  const record = {
    response_id: "assistant:e2e-retry-001",
    role: "assistant",
    status: "observed",
    content_hash: "hash-001",
    content: [{ type: "text", text: "hello" }]
  };

  class FakeElement {
    matches() { return true; }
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
    console: { error() {} },
    Element: FakeElement,
    MutationObserver: FakeMutationObserver,
    location: { origin: "https://chatgpt.com" },
    document: {
      querySelectorAll: () => [element],
      documentElement: {}
    },
    requestAnimationFrame: callback => queueMicrotask(callback),
    window: {
      setTimeout: (callback, delay) => {
        timers.push({ callback, delay });
        return timers.length;
      }
    },
    browser: {
      runtime: {
        onMessage: { addListener() {} },
        sendMessage: () => {
          sendCount += 1;
          if (sendCount === 1) return Promise.reject(new Error("temporary background failure"));
          return Promise.resolve({ ok: true });
        }
      }
    },
    CLEA_MESSAGE_CONTRACT: contract,
    CLEA_CHATGPT_SELECTORS: { message: "[data-message]" },
    CLEA_READ_MESSAGE: () => record
  };

  vm.runInNewContext(source, sandbox, { filename: "content.js" });
  await new Promise(resolve => setImmediate(resolve));

  assert.equal(sendCount, 1, "initial response upsert should be attempted once");
  assert.equal(timers.length, 1, "failed upsert should schedule one retry");
  assert.equal(timers[0].delay, 500, "first retry should use the initial backoff delay");

  timers[0].callback();
  await new Promise(resolve => setImmediate(resolve));

  assert.equal(sendCount, 2, "failed upsert should be retried");
  assert.equal(timers.length, 1, "successful retry should not schedule another retry");

  mutationCallback([]);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(sendCount, 2, "acknowledged fingerprint should not be sent again");
});
