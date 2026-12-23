const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const read = file => fs.readFileSync(path.join(__dirname, "..", file), "utf8");

class FakeNode {
  constructor(tagName, children = [], attributes = {}, text = "") {
    this.nodeType = tagName === "#text" ? 3 : 1;
    this.tagName = tagName === "#text" ? undefined : tagName.toUpperCase();
    this.nodeValue = tagName === "#text" ? text : null;
    this.childNodes = children;
    this.attributes = attributes;
    this.className = attributes.class || "";
    this.innerText = text;
    this.textContent = text;
    this.parentElement = null;
    this.href = attributes.href || "";
    this.src = attributes.src || "";
    this.currentSrc = this.src;
    for (const child of children) child.parentElement = this;
  }
  getAttribute(name) { return this.attributes[name] ?? null; }
  matches(selector) { return selector === "[data-dil-response][data-dil-message-id]" && this.getAttribute("data-dil-response") !== null; }
  querySelector() { return null; }
  querySelectorAll() { return []; }
  cloneNode() {
    return { innerText: this.innerText, textContent: this.textContent, querySelectorAll: () => [] };
  }
}
const el = (tag, attrs, ...children) => new FakeNode(tag, children, attrs || {});
const txt = value => new FakeNode("#text", [], {}, value);

test("message reader attaches ordered target blocks from the dedicated extractor", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "target-block-001" },
    el("p", {}, txt("Before")),
    el("pre", {}, el("code", { class: "language-python" }, txt("print(1)"))),
    el("section", { "data-testid": "writing-block" }, el("p", {}, txt("Draft body"))),
    el("p", {}, txt("After")));
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: {
      userMessage: "[data-accepted-prompt-id]",
      assistantMessage: "[data-dil-response][data-dil-message-id]",
      generatingIndicators: []
    },
    document: { querySelectorAll: () => [root], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" },
    Date, JSON, Math, WeakMap
  };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(read("content/adapters/chatgpt/target-block-extractor.js"), sandbox);
  vm.runInNewContext(read("content/adapters/chatgpt/message-reader.js"), sandbox);
  const record = sandbox.CLEA_READ_MESSAGE(root);
  assert.equal(record.target_blocks_schema_version, 1);
  assert.deepEqual(Array.from(record.target_blocks, item => item.type),
    ["text", "code", "writing_block", "text"]);
  assert.equal(record.target_blocks[1].text, "print(1)");
  assert.equal(record.target_blocks[2].text, "Draft body");
});
