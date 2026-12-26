const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const source = fs.readFileSync(require("node:path").join(__dirname, "../content/content.js"), "utf8");

function createHarness(initialText = "", renderedText = initialText, options = {}) {
  const listeners = [];
  const events = [];
  let rangeCreated = false;
  let selectionApplied = false;
  let virtualNow = 0;
  const acceptedPrompts = [];
  const form = {
    querySelectorAll(selector) {
      if (options.roleSendButton && selector === '[data-testid="send-button"]') return [sendButton].filter(Boolean);
      if (options.currentComposerButton && selector === 'button[data-composer-primary-action]') return [sendButton].filter(Boolean);
      return options.scopedSubmitButton && selector === 'button[type="submit"]'
        ? [sendButton].filter(Boolean) : [];
    }
  };
  const composer = {
    id: "prompt-textarea", isContentEditable: true, disabled: false,
    textContent: initialText, innerText: renderedText,
    getClientRects: () => [{}], getAttribute: () => null, focus() {},
    closest(selector) { return selector === "form" && (options.scopedSubmitButton || options.currentComposerButton) ? form : null; },
    dispatchEvent(event) { events.push(event.type); }
  };
  const sendButton = options.sendButton === false ? null : {
    disabled: false, getClientRects: () => [{}], getAttribute: () => null,
    click() {
      events.push("submit");
      if (options.acceptedPromptOnSubmit) {
        acceptedPrompts.push({
          getAttribute: name => name === "data-accepted-prompt-id" ? "accepted-1" : null,
          innerText: options.acceptedPromptText || "下一步",
          textContent: options.acceptedPromptText || "下一步"
        });
      }
      if (options.confirmSubmission !== false) {
        composer.textContent = "";
        composer.innerText = "";
      }
    }
  };
  const contract = {
    TYPES: { CONTENT_PING: "PING", CONTENT_DRAFT_INSERT: "DRAFT" },
    isRequest: (message, type) => message?.type === type,
    success: (_message, data) => ({ ok: true, data }),
    failure: (_message, code, message) => ({ ok: false, error: { code, message } })
  };
  const sandbox = {
    console: { error() {} },
    Date: class FakeDate extends Date { static now() { return virtualNow; } },
    Element: class FakeElement {},
    MutationObserver: class { constructor() {} observe() {} },
    Event: class { constructor(type) { this.type = type; } },
    location: { origin: "https://chatgpt.com" },
    document: {
      querySelectorAll: selector => {
        if (selector === "[data-accepted-prompt-id]") return acceptedPrompts;
        if (options.roleSendButton && selector === '[data-testid="send-button"]') return [sendButton].filter(Boolean);
        if (options.currentComposerButton && selector === 'button[data-composer-primary-action]') return [sendButton].filter(Boolean);
        if (options.globalComposerButton && selector === 'button[data-composer-primary-action]') return [sendButton].filter(Boolean);
        if (selector === "#prompt-textarea, [contenteditable=true]" || selector === "#prompt-textarea" || selector === '[contenteditable="true"]') return [composer];
        if (selector.startsWith("button[") || selector.startsWith('[data-testid') || selector.startsWith('[data-composer-primary-action]') || selector.startsWith('[aria-label') || selector.startsWith('[role="button"]')) {
          return options.scopedSubmitButton ? [] : (sendButton ? [sendButton] : []);
        }
        return [];
      },
      documentElement: {},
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
      setTimeout(callback, delay = 0) {
        virtualNow += delay;
        if (typeof callback === "function") callback();
      },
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

test("submits immediately after successfully inserting when requested", async () => {
  const h = createHarness("");
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "下一步", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(h.composer.textContent, "");
  assert.equal(response.data.sent, true);
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("finds a submit control scoped to the active composer form", async () => {
  const h = createHarness("", "", { scopedSubmitButton: true });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "继续", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(response.data.sent, true);
  assert.equal(h.composer.textContent, "");
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("finds a ChatGPT send control exposed by data-testid without a native button tag", async () => {
  const h = createHarness("", "", { scopedSubmitButton: true, roleSendButton: true });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "下一步", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(response.data.sent, true);
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("finds the current ChatGPT data-composer-primary-action send button", async () => {
  const h = createHarness("", "", { currentComposerButton: true });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "下一步", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(response.data.sent, true);
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("finds the current ChatGPT send button through the global fallback", async () => {
  const h = createHarness("", "", { globalComposerButton: true });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "继续", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(response.data.sent, true);
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("does not claim submission when ChatGPT does not clear the composer after send", async () => {
  const h = createHarness("", "", { confirmSubmission: false });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "下一步", append: false, submit: true }
  });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, "SUBMISSION_NOT_CONFIRMED");
  assert.equal(h.composer.textContent, "下一步");
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("confirms submission when a new accepted ChatGPT user prompt appears even if composer text remains", async () => {
  const h = createHarness("", "", {
    confirmSubmission: false,
    acceptedPromptOnSubmit: true,
    acceptedPromptText: "下一步"
  });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "下一步", append: false, submit: true }
  });
  assert.equal(response.ok, true);
  assert.equal(response.data.sent, true);
  assert.equal(h.composer.textContent, "下一步");
  assert.deepEqual(h.events, ["input", "submit"]);
});

test("does not claim submission when the ChatGPT send button is unavailable", async () => {
  const h = createHarness("", "", { sendButton: false });
  const response = await h.listener({
    type: "DRAFT", payload: { draft: "继续", append: false, submit: true }
  });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, "SEND_BUTTON_NOT_FOUND");
  assert.equal(h.composer.textContent, "继续");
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
