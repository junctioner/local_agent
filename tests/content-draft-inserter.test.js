const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(require("node:path").join(__dirname, "../content/content.js"), "utf8");

function createHarness(initialText = "", renderedText = initialText) {
  const listeners = [];
  const events = [];
  let rangeCreated = false;
  let selectionApplied = false;
  const composer = {
    id: "prompt-textarea", isContentEditable: true, disabled: false,
    textContent: initialText, innerText: renderedText,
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
      createRange: () => {
        rangeCreated = true;
        return {
          selectNodeContents: node => assert.equal(node, composer),
          collapse: toStart => assert.equal(toStart, false)
        };
      },
      execCommand: (_command, _ui, value) => {
        assert.equal(selectionApplied, true, "caret must be placed in the composer before insertion");
        composer.textContent = value; composer.innerText = value; return true;
      }
    },
    requestAnimationFrame: callback => callback(),
    window: {
      setTimeout() {},
      getSelection: () => ({
        removeAllRanges() {},
        addRange(range) { assert.ok(range); selectionApplied = true; }
      })
    },
    browser: { runtime: {
      onMessage: { addListener: listener => listeners.push(listener) },
      sendMessage: () => Promise.resolve({ ok: true })
    }},
    CLEA_MESSAGE_CONTRACT: contract,
    CLEA_CHATGPT_SELECTORS: { message: "[data-message]", composer: "#prompt-textarea, [contenteditable=true]" },
    CLEA_READ_MESSAGE: () => null
  };
  vm.runInNewContext(source, sandbox);
  return { listener: listeners[0], composer, events, get rangeCreated() { return rangeCreated; }, get selectionApplied() { return selectionApplied; } };
}

test("inserts plain text into an empty composer without sending", async () => {
  const h = createHarness("");
  const draft = "CLEA result\\nexecution_verified=false";
  const response = await h.listener({ type: "DRAFT", payload: { draft, append: true } });
  assert.equal(response.ok, true);
  assert.equal(h.composer.textContent, draft);
  assert.equal(h.rangeCreated, true);
  assert.equal(h.selectionApplied, true);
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

test("treats an empty editor layout newline as empty", async () => {
  const h = createHarness("", "\n");
  const response = await h.listener({ type: "DRAFT", payload: { draft: "safe draft", append: true } });
  assert.equal(response.ok, true);
  assert.equal(h.composer.textContent, "safe draft");
  assert.equal(response.data.sent, false);
});

test("preserves whitespace-only user text instead of overwriting it", async () => {
  const h = createHarness(" ");
  const response = await h.listener({ type: "DRAFT", payload: { draft: "replacement" } });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, "COMPOSER_NOT_EMPTY");
  assert.equal(h.composer.textContent, " ");
});

test("preserves user-entered newline text instead of overwriting it", async () => {
  const h = createHarness("\n");
  const response = await h.listener({ type: "DRAFT", payload: { draft: "replacement" } });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, "COMPOSER_NOT_EMPTY");
  assert.equal(h.composer.textContent, "\n");
});
