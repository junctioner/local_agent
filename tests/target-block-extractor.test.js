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
  const code = 'print("hello")\n    print("indented")';
  const root = el("div", {},
    el("p", {}, txt("Intro")),
    el("pre", {}, el("code", { class: "language-python" }, txt(code))),
    el("section", { "data-testid": "writing-block" },
      el("p", {}, txt("Draft body")),
      el("button", {}, txt("Copy")),
      el("div", { "data-markdown-copy": "exclude" }, txt("Toolbar"))),
    el("p", {}, txt("After")));
  const result = extract(root);
  assert.equal(result.schema_version, 1);
  assert.deepEqual(result.blocks.map(block => block.type), ["text", "code", "writing_block", "text"]);
  assert.equal(result.blocks[1].language, "python");
  assert.equal(result.blocks[1].text, code);
  assert.equal(result.blocks[2].text, "Draft body");
  assert.equal(result.blocks[3].text, "After");
});

test("extracts file metadata without acquiring attachment contents", () => {
  const root = el("div", {},
    el("div", { "data-testid": "file-attachment", "data-file-size": "2,048" },
      el("a", { href: "https://example.com/report.pdf", download: "report.pdf" }, txt("report.pdf"))));
  const result = extract(root);
  assert.equal(result.blocks.length, 1);
  assert.equal(result.blocks[0].type, "file");
  assert.equal(result.blocks[0].name, "report.pdf");
  assert.equal(result.blocks[0].url, "https://example.com/report.pdf");
  assert.equal(result.blocks[0].size_bytes, 2048);
  assert.equal(result.blocks[0].acquisition_status, "metadata_only");
});

test("does not classify generic editor labels as WritingBlocks", () => {
  const result = extract(el("div", {},
    el("div", { "data-testid": "editor-toolbar" }, txt("Editor controls")),
    el("div", { "data-kind": "document" }, txt("Ordinary document label"))));
  assert.deepEqual(result.blocks.map(block => block.type), ["text"]);
});
