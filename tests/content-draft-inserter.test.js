const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(require("node:path").join(__dirname, "../content/content.js"), "utf8");

function createHarness(initialText = "") {
  const listeners = [];
  const events = [];
  const composer = {
    id: "prompt-textarea", isContentEditable: true, disabled: false,
    textContent: initialText, innerText: initialText,
    getClientRects: () => [{}], getAttribute: () => null, focus() {},
    dispatchEvent(event) { events.push(event.type); }
  };
  const contract = {
    TYPES: { CONTENT_PING: "PING", CONTENT_DRAFT_INSERT: "DRAFT" },
    isRequest: (message, type) => message?.type === type,
    success: (_message, data) => ({ ok: true, data }),
    failure: (_message, code, message) => ({ ok: false, error: { code, message } })
  };
  const sandbox = {
    console: { error() {} },
    Element: class FakeElement {},
    MutationObserver: class { constructor() {} observe() {} },
    Event: class { constructor(type) { this.type = type; } },
    location: { origin: "https://chatgpt.com" },
    document: {
      querySelectorAll: () => [composer], documentElement: {},
      execCommand: (_command, _ui, value) => {
        composer.textContent = value; composer.innerText = value; return true;
      }
    },
    requestAnimationFrame: callback => callback(),
    window: { setTimeout() {} },
    browser: { runtime: {
      onMessage: { addListener: listener => listeners.push(listener) },
      sendMessage: () => Promise.resolve({ ok: true })
    }},
    CLEA_MESSAGE_CONTRACT: contract,
    CLEA_CHATGPT_SELECTORS: { message: "[data-message]", composer: "#prompt-textarea, [contenteditable=true]" },
    CLEA_READ_MESSAGE: () => null
  };
  vm.runInNewContext(source, sandbox);
  return { listener: listeners[0], composer, events };
}

test("inserts plain text into an empty composer without sending", async () => {
  const h = createHarness("");
  const draft = "CLEA result\\nexecution_verified=false";
  const response = await h.listener({ type: "DRAFT", payload: { draft } });
  assert.equal(response.ok, true);
  assert.equal(h.composer.textContent, draft);
  assert.equal(response.data.sent, false);
  assert.deepEqual(h.events, ["input"]);
});

test("refuses to overwrite any existing composer content", async () => {
  const h = createHarness("user's unsent draft");
  const response = await h.listener({ type: "DRAFT", payload: { draft: "replacement" } });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, "COMPOSER_NOT_EMPTY");
  assert.equal(h.composer.textContent, "user's unsent draft");
});

test("rejects empty and oversized drafts", async () => {
  const h = createHarness("");
  const empty = await h.listener({ type: "DRAFT", payload: { draft: " " } });
  const large = await h.listener({ type: "DRAFT", payload: { draft: "x".repeat(48001) } });
  assert.equal(empty.error.code, "DRAFT_INVALID");
  assert.equal(large.error.code, "DRAFT_INVALID");
});
