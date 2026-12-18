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


test("extracts multiple Writing Blocks independently without swallowing surrounding text", () => {
  const root = el("div", {},
    el("p", {}, txt("Before first")),
    el("section", { "data-testid": "writing-block" }, el("h2", {}, txt("First")), el("p", {}, txt("First body"))),
    el("p", {}, txt("Between blocks")),
    el("article", { "data-type": "writing_block" }, el("p", {}, txt("Second body"))),
    el("p", {}, txt("After second")));
  const result = extract(root);
  assert.deepEqual(result.blocks.map(block => block.type), [
    "text", "writing_block", "text", "writing_block", "text"
  ]);
  assert.equal(result.blocks[1].text, "First\nFirst body");
  assert.equal(result.blocks[3].text, "Second body");
  assert.equal(result.blocks[0].text, "Before first");
  assert.equal(result.blocks[2].text, "Between blocks");
  assert.equal(result.blocks[4].text, "After second");
});

test("treats a nested semantic marker as part of its outer Writing Block, not a duplicate", () => {
  const root = el("div", {},
    el("section", { "data-testid": "writing-block" },
      el("div", { "data-block-type": "document-block" },
        el("p", {}, txt("Nested document content")))));
  const result = extract(root);
  assert.equal(result.blocks.length, 1);
  assert.equal(result.blocks[0].type, "writing_block");
  assert.equal(result.blocks[0].text, "Nested document content");
});

test("excludes controls, hidden content, and copy-toolbar text from Writing Block body", () => {
  const root = el("div", {},
    el("section", { "data-testid": "writing-block" },
      el("p", {}, txt("Visible body")),
      el("button", {}, txt("Copy writing block")),
      el("div", { "aria-hidden": "true" }, txt("Hidden duplicate")),
      el("div", { "data-markdown-copy": "exclude" }, txt("Toolbar copy text")),
      el("script", {}, txt("script payload"))));
  const result = extract(root);
  assert.equal(result.blocks.length, 1);
  assert.equal(result.blocks[0].text, "Visible body");
  assert.equal(result.blocks[0].text.includes("Copy writing block"), false);
  assert.equal(result.blocks[0].text.includes("Hidden duplicate"), false);
  assert.equal(result.blocks[0].text.includes("Toolbar copy text"), false);
  assert.equal(result.blocks[0].text.includes("script payload"), false);
});

test("does not promote generic editor and document labels to Writing Blocks", () => {
  const root = el("div", {},
    el("div", { "data-testid": "editor-toolbar" }, txt("Editor controls")),
    el("div", { "data-kind": "document" }, txt("Ordinary document label")),
    el("div", { "data-testid": "writing-toolbar" }, txt("Writing controls")));
  const result = extract(root);
  assert.deepEqual(result.blocks.map(block => block.type), ["text"]);
  assert.match(result.blocks[0].text, /Editor controls/);
  assert.match(result.blocks[0].text, /Ordinary document label/);
  assert.match(result.blocks[0].text, /Writing controls/);
});

test("preserves mixed code and Writing Block order and exact code whitespace", () => {
  const code = "function test() {\n    return 42;\n}";
  const root = el("div", {},
    el("p", {}, txt("Intro")),
    el("pre", {}, el("code", { class: "language-javascript" }, txt(code))),
    el("section", { "data-testid": "writing-block" }, el("p", {}, txt("Draft body"))),
    el("pre", {}, el("code", { class: "language-powershell" }, txt("$value = 1\nWrite-Output $value"))));
  const result = extract(root);
  assert.deepEqual(result.blocks.map(block => block.type), ["text", "code", "writing_block", "code"]);
  assert.equal(result.blocks[1].text, code);
  assert.equal(result.blocks[1].language, "javascript");
  assert.equal(result.blocks[2].text, "Draft body");
  assert.equal(result.blocks[3].language, "powershell");
  assert.equal(result.blocks[3].text, "$value = 1\nWrite-Output $value");
});
