const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../content/adapters/chatgpt/target-block-extractor.js"), "utf8");

class Node {
  constructor(tagName, children = [], attributes = {}, text = "") {
    this.nodeType = tagName === "#text" ? 3 : 1;
    this.tagName = tagName === "#text" ? undefined : tagName.toUpperCase();
    this.nodeValue = tagName === "#text" ? text : null;
    this.childNodes = children;
    this.attributes = attributes;
    this.className = attributes.class || "";
    this.href = attributes.href || "";
    this.src = attributes.src || "";
    this.currentSrc = this.src;
    this.parentElement = null;
    for (const child of children) child.parentElement = this;
  }
  getAttribute(name) { return this.attributes[name] ?? null; }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  querySelectorAll(selector) {
    const result = [];
    const matches = node => selector === "code" ? node.tagName === "CODE" :
      selector === "a[href],a[download]" ? node.tagName === "A" && Boolean(node.href || node.getAttribute("download")) :
      selector === "tr" ? node.tagName === "TR" :
      selector === "th,td" ? node.tagName === "TH" || node.tagName === "TD" : false;
    const walk = node => {
      for (const child of node.childNodes || []) {
        if (child.nodeType === 1 && matches(child)) result.push(child);
        walk(child);
      }
    };
    walk(this);
    return result;
  }
}
const el = (tag, attrs, ...children) => new Node(tag, children, attrs || {});
const txt = value => new Node("#text", [], {}, value);
function extract(root) {
  const sandbox = {};
  vm.runInNewContext(source, sandbox);
  return JSON.parse(JSON.stringify(sandbox.CLEA_EXTRACT_TARGET_BLOCKS(root)));
}

test("extracts mixed text, code, WritingBlock, and trailing text in DOM order", () => {
  const code = 'print("你好")\n    print("indent")';
  const root = el("div", {},
    el("p", {}, txt("前置说明")),
    el("pre", {}, el("code", { class: "language-python" }, txt(code))),
    el("section", { "data-testid": "writing-block" },
      el("p", {}, txt("这是一段正文内容")),
      el("button", {}, txt("复制")),
      el("div", { "data-markdown-copy": "exclude" }, txt("工具栏"))),
    el("p", {}, txt("后续说明")));
  const result = extract(root);
  assert.equal(result.schema_version, 1);
  assert.deepEqual(result.blocks.map(block => block.type), ["text", "code", "writing_block", "text"]);
  assert.equal(result.blocks[1].language, "python");
  assert.equal(result.blocks[1].text, code);
  assert.equal(result.blocks[2].text, "这是一段正文内容");
  assert.equal(result.blocks[2].text.includes("复制"), false);
  assert.equal(result.blocks[2].text.includes("工具栏"), false);
  assert.equal(result.blocks[3].text, "后续说明");
});

test("extracts code blocks without language labels and preserves indentation", () => {
  const code = "line one\n    line two\n        line three";
  const result = extract(el("div", {}, el("pre", {}, el("code", {}, txt(code)))));
  assert.deepEqual(result.blocks.map(({ type, language, text }) => ({ type, language, text })), [
    { type: "code", language: null, text: code }
  ]);
});

test("extracts file metadata and parses comma-separated byte sizes", () => {
  const root = el("div", {},
    el("div", { "data-testid": "file-attachment", "data-file-size": "2,048" },
      el("a", { href: "https://example.com/report.pdf", download: "report.pdf" }, txt("report.pdf"))));
  const result = extract(root);
  assert.equal(result.blocks.length, 1);
  assert.equal(result.blocks[0].type, "file");
  assert.equal(result.blocks[0].name, "report.pdf");
  assert.equal(result.blocks[0].url, "https://example.com/report.pdf");
  assert.equal(result.blocks[0].size_bytes, 2048);
});

test("does not classify toolbar-like labels as WritingBlocks", () => {
  const result = extract(el("div", { "data-testid": "writing-toolbar" }, txt("Toolbar text")));
  assert.deepEqual(result.blocks.map(block => block.type), ["text"]);
  assert.equal(result.blocks[0].text, "Toolbar text");
});

test("message reader attaches target_blocks to the stored message record", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "integration-1" },
    el("p", {}, txt("Before")),
    el("pre", {}, el("code", { class: "language-python" }, txt("print(1)"))));
  root.matches = selector => selector === "[data-dil-response][data-dil-message-id]";
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: {
      userMessage: "[data-accepted-prompt-id]",
      assistantMessage: "[data-dil-response][data-dil-message-id]",
      generatingIndicators: []
    },
    document: { querySelectorAll: () => [root], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const readerSource = fs.readFileSync(path.join(__dirname, "../content/adapters/chatgpt/message-reader.js"), "utf8");
  vm.runInNewContext(readerSource, sandbox);
  const record = sandbox.CLEA_READ_MESSAGE(root);
  assert.equal(record.target_blocks_schema_version, 1);
  const targetBlocks = JSON.parse(JSON.stringify(record.target_blocks));
  assert.deepEqual(targetBlocks.map(block => block.type), ["text", "code"]);
  assert.equal(targetBlocks[1].text, "print(1)");
});
