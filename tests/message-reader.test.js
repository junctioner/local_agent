const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname, "../content/adapters/chatgpt/message-reader.js"), "utf8");

class Node {
  constructor(tagName, children = [], attributes = {}, text = "") {
    this.nodeType = tagName === "#text" ? 3 : 1;
    this.tagName = tagName === "#text" ? undefined : tagName.toUpperCase();
    this.nodeValue = tagName === "#text" ? text : null;
    this.childNodes = children; this.attributes = attributes; this.className = attributes.class || "";
    this.href = attributes.href || ""; this.src = attributes.src || ""; this.currentSrc = this.src;
    this.parentElement = null;
    for (const child of children) child.parentElement = this;
  }
  getAttribute(name) { return this.attributes[name] ?? null; }
  matches(selector) {
    if (selector === "[data-accepted-prompt-id]") return Boolean(this.attributes["data-accepted-prompt-id"]);
    if (selector === "[data-dil-response][data-dil-message-id]") return "data-dil-response" in this.attributes && Boolean(this.attributes["data-dil-message-id"]);
    return false;
  }
  closest() { return null; }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  querySelectorAll(selector) {
    const result = [];
    const matches = n => selector === "*" ? true :
      selector === "pre" ? n.tagName === "PRE" :
      selector === "code" ? n.tagName === "CODE" :
      selector === "tr" ? n.tagName === "TR" :
      selector === "th,td" ? n.tagName === "TH" || n.tagName === "TD" :
      selector === "a[href],a[download]" ? n.tagName === "A" && Boolean(n.href) :
      selector === "button,[role=button]" ? n.tagName === "BUTTON" || n.getAttribute("role") === "button" : false;
    const walk = n => { for (const child of n.childNodes || []) { if (child.nodeType === 1 && matches(child)) result.push(child); walk(child); } };
    walk(this); return result;
  }
}
const el = (tag, attrs, ...children) => new Node(tag, children, attrs || {});
const txt = value => new Node("#text", [], {}, value);
function read(root, attachmentReader, attachmentDiagnoser) {
  const sandbox = {
    CLEA_READ_ATTACHMENTS: attachmentReader,
    CLEA_DIAGNOSE_ATTACHMENTS: attachmentDiagnoser,
    console: Object.create(console),
    CLEA_CHATGPT_SELECTORS: { userMessage: "[data-accepted-prompt-id]", assistantMessage: "[data-dil-response][data-dil-message-id]", generatingIndicators: ["[data-testid='stop-button']"] },
    document: { querySelectorAll: () => [root], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  return sandbox.CLEA_READ_MESSAGE(root);
}

test("captures text and code in original DOM order and excludes code-block toolbar", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a1" },
    el("p", {}, txt("Before")),
    el("div", { "data-code-block": "true", "data-language": "json" },
      el("div", { "data-markdown-copy": "exclude" }, txt("JSON toolbar")),
      el("pre", {}, el("code", {}, txt('{"protocol":"CLEA-RESPONSE"}')))),
    el("p", {}, txt("After")));
  assert.deepEqual(JSON.parse(JSON.stringify(read(root).content)), [
    { type: "text", text: "Before" },
    { type: "code", language: "json", text: '{"protocol":"CLEA-RESPONSE"}' },
    { type: "text", text: "After" }
  ]);
});

test("supports multiple code blocks with and without language labels", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a2" },
    el("pre", {}, el("code", { class: "language-json" }, txt('{"a":1}'))),
    el("pre", {}, el("code", {}, txt('{"b":2}'))));
  assert.deepEqual(JSON.parse(JSON.stringify(read(root).content)), [
    { type: "code", language: "json", text: '{"a":1}' },
    { type: "code", language: null, text: '{"b":2}' }
  ]);
});

test("preserves links, images, tables, and text in relative order", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a3" },
    el("p", {}, txt("Intro")), el("a", { href: "https://example.com" }, txt("Docs")),
    el("img", { src: "https://example.com/image.png", alt: "Preview" }),
    el("table", {}, el("tr", {}, el("th", {}, txt("Key")), el("td", {}, txt("Value")))),
    el("p", {}, txt("End")));
  assert.deepEqual(JSON.parse(JSON.stringify(read(root).content)), [
    { type: "text", text: "Intro" },
    { type: "link", url: "https://example.com", label: "Docs" },
    { type: "image", alt: "Preview", source: "https://example.com/image.png" },
    { type: "table", rows: [["Key", "Value"]] },
    { type: "text", text: "End" }
  ]);
});

test("excludes page controls and preserves inline text", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a4" },
    el("p", {}, txt("Use "), el("code", {}, txt("status")), txt(" now.")),
    el("div", { "data-markdown-copy": "exclude" }, txt("Copy code")),
    el("button", {}, txt("Run")));
  assert.deepEqual(JSON.parse(JSON.stringify(read(root).content)), [{ type: "text", text: "Use status now." }]);
});

test("captures attachment metadata in its DOM position", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a5" },
    el("p", {}, txt("Before")),
    el("div", { "data-testid": "file-chip", "data-file-name": "notes.txt" }, txt("notes.txt")),
    el("p", {}, txt("After")));
  const items = JSON.parse(JSON.stringify(read(root).content));
  assert.equal(items[1].type, "file");
  assert.equal(items[1].name, "notes.txt");
  assert.equal(items[2].text, "After");
});

test("captures generic attachment wrappers and download links as files", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a6" },
    el("div", { "data-testid": "file-attachment", "data-file-size": "2,048" },
      el("a", { href: "https://example.com/report.pdf", download: "report.pdf" }, txt("report.pdf"))));
  const items = JSON.parse(JSON.stringify(read(root).content));
  assert.equal(items.length, 1);
  assert.equal(items[0].type, "file");
  assert.equal(items[0].name, "report.pdf");
  assert.equal(items[0].url, "https://example.com/report.pdf");
  assert.equal(items[0].size_bytes, 2048);

  const directLink = el("div", { "data-dil-response": "", "data-dil-message-id": "a7" },
    el("a", { href: "https://example.com/direct.txt", download: "direct.txt" }, txt("direct.txt")));
  const directItems = JSON.parse(JSON.stringify(read(directLink).content));
  assert.equal(directItems[0].type, "file");
  assert.equal(directItems[0].url, "https://example.com/direct.txt");
});

test("captures user messages with the user role, never as assistant responses", () => {
  const root = el("div", { "data-accepted-prompt-id": "u1" }, el("p", {}, txt("hello")));
  const message = read(root);
  assert.equal(message.role, "user");
  assert.equal(message.response_id, "user:u1");
  assert.notEqual(message.role, "assistant");
});


test("assistant content without a positive completion signal remains unconfirmed", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a8" }, el("p", {}, txt("Finished-looking answer")));
  const message = read(root);
  assert.equal(message.status, "observed");
  assert.equal(message.completion_status, "unconfirmed");
});

test("a visible generation control marks the assistant response as streaming", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "a9" }, el("p", {}, txt("Still generating")));
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: { userMessage: "[data-accepted-prompt-id]", assistantMessage: "[data-dil-response][data-dil-message-id]", generatingIndicators: ["[data-testid='stop-button']"] },
    document: { querySelectorAll: () => [root], querySelector: () => ({}) },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const message = sandbox.CLEA_READ_MESSAGE(root);
  assert.equal(message.status, "streaming");
  assert.equal(message.completion_status, "streaming");
});

test("preserves separate Java and Python Hello World code blocks and indentation in order", () => {
  const javaCode = 'public class HelloWorld {\n    public static void main(String[] args) {\n        System.out.println("Hello, World!");\n    }\n}';
  const pythonCode = 'print("Hello, World!")';
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "hello-world-1" },
    el("h3", {}, txt("Java")),
    el("pre", {}, el("code", { class: "language-java" }, txt(javaCode))),
    el("h3", {}, txt("Python")),
    el("pre", {}, el("code", { class: "language-python" }, txt(pythonCode))));
  const content = JSON.parse(JSON.stringify(read(root).content));
  assert.deepEqual(content.filter(item => item.type === "code"), [
    { type: "code", language: "java", text: javaCode },
    { type: "code", language: "python", text: pythonCode }
  ]);
});

test("content block diagnostic identifies code languages and keeps toolbar controls separate", () => {
  const codeBlock = el("div", { "data-testid": "code-block" },
    el("div", { "data-testid": "code-toolbar" },
      el("span", { "data-language": "powershell" }, txt("powershell")),
      el("button", { "aria-label": "Toggle line wrap", "data-testid": "toggle-line-wrap" }, txt("")),
      el("button", { "aria-label": "Copy code", "data-testid": "copy-code" }, txt(""))),
    el("pre", {}, el("code", { class: "language-powershell" }, txt("Get-Location"))));
  const assistant = el("div", { "data-dil-response": "", "data-dil-message-id": "blocks-1" }, codeBlock);
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: { userMessage: "[data-accepted-prompt-id]", assistantMessage: "[data-dil-response][data-dil-message-id]", generatingIndicators: ["button[data-testid='stop-button']"] },
    document: { querySelectorAll: () => [assistant], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const diagnostic = JSON.parse(JSON.stringify(sandbox.CLEA_DIAGNOSE_GENERATION_STATE()));
  assert.equal(diagnostic.content_blocks.code_block_count, 1);
  assert.equal(diagnostic.content_blocks.code_blocks[0].language, "powershell");
  assert.equal(diagnostic.content_blocks.code_blocks[0].code_character_count, 12);
  const actions = diagnostic.content_blocks.code_blocks[0].toolbar_controls.map(item => item.action);
  assert.ok(actions.includes("toggle_line_wrap"));
  assert.ok(actions.includes("copy_code"));
  assert.equal(JSON.stringify(diagnostic).includes("Get-Location"), false);
});

test("writing block diagnostic reports semantic containers and recognized action controls", () => {
  const writingBlock = el("section", { "data-testid": "writing-block" },
    el("div", {}, txt("PRIVATE WRITING CONTENT")),
    el("button", { "aria-label": "Copy writing block" }, txt("")),
    el("button", { "aria-label": "Open editor" }, txt("")));
  const assistant = el("div", { "data-dil-response": "", "data-dil-message-id": "blocks-2" }, writingBlock);
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: { userMessage: "[data-accepted-prompt-id]", assistantMessage: "[data-dil-response][data-dil-message-id]", generatingIndicators: [] },
    document: { querySelectorAll: () => [assistant], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const diagnostic = JSON.parse(JSON.stringify(sandbox.CLEA_DIAGNOSE_GENERATION_STATE()));
  assert.equal(diagnostic.content_blocks.writing_block_candidate_count, 3);
  assert.ok(diagnostic.content_blocks.writing_block_candidates.some(item => item.action === "copy_writing_block"));
  assert.ok(diagnostic.content_blocks.writing_block_candidates.some(item => item.action === "open_editor"));
  const copyCandidate = diagnostic.content_blocks.writing_block_candidates.find(item => item.action === "copy_writing_block");
  assert.ok(copyCandidate.ancestor_chain.some(item => item.attributes["data-testid"] === "writing-block"));
  assert.equal(JSON.stringify(diagnostic).includes("PRIVATE WRITING CONTENT"), false);
});

test("generation diagnostic reports bounded DOM evidence without response text", () => {
  const assistant = el("div", { "data-dil-response": "", "data-dil-message-id": "diag-1", "aria-busy": "false" },
    el("p", {}, txt("PRIVATE RESPONSE BODY")));
  const container = el("section", { "data-testid": "conversation-turn" },
    assistant,
    el("button", { "data-testid": "regenerate-response", "aria-label": "Regenerate" }, txt("Regenerate")));
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: { userMessage: "[data-accepted-prompt-id]", assistantMessage: "[data-dil-response][data-dil-message-id]", generatingIndicators: ["button[data-testid='stop-button']"] },
    document: { querySelectorAll: () => [assistant], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const diagnostic = JSON.parse(JSON.stringify(sandbox.CLEA_DIAGNOSE_GENERATION_STATE()));
  assert.equal(diagnostic.assistant_message_count, 1);
  assert.equal(diagnostic.last_assistant_message_id, "diag-1");
  assert.equal(diagnostic.completion_status, "unconfirmed");
  assert.equal(diagnostic.nearby_controls[0].attributes["data-testid"], "regenerate-response");
  assert.equal(JSON.stringify(diagnostic).includes("PRIVATE RESPONSE BODY"), false);
});


test("generation diagnostic preserves empty marker attributes and searches surrounding controls", () => {
  const assistant = el("div", { "data-dil-response": "", "data-dil-message-id": "diag-context-1" },
    el("p", {}, txt("A complete-looking response")));
  const inner = el("div", {}, assistant);
  const middle = el("div", {}, inner);
  const turn = el("section", { "data-testid": "conversation-turn" },
    middle,
    el("button", { "data-testid": "regenerate-response", "aria-label": "Regenerate" }, txt("Regenerate")));
  const main = el("main", {}, turn);
  const sandbox = {
    CLEA_CHATGPT_SELECTORS: {
      userMessage: "[data-accepted-prompt-id]",
      assistantMessage: "[data-dil-response][data-dil-message-id]",
      generatingIndicators: ["button[data-testid='stop-button']"]
    },
    document: { querySelectorAll: () => [assistant], querySelector: () => null },
    location: { pathname: "/c/conversation-1", href: "https://chatgpt.com/c/conversation-1" }
  };
  vm.runInNewContext(source, sandbox);
  const diagnostic = JSON.parse(JSON.stringify(sandbox.CLEA_DIAGNOSE_GENERATION_STATE()));
  assert.equal(diagnostic.last_assistant.attributes["data-dil-response"], "");
  assert.equal(diagnostic.nearby_controls_scope_depth, 3);
  assert.equal(diagnostic.nearby_controls[0].attributes["data-testid"], "regenerate-response");
  assert.equal(diagnostic.completion_status, "unconfirmed");
});


test("merges explicit PS1 attachment-reader records into captured content", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "ps1-reader-1" },
    el("p", {}, txt("Script attached")));
  const attachment = {
    type: "file", name: "setup.ps1", url: "https://files.example.com/setup.ps1",
    attachment_id: "att-ps1-1", mime_type: "text/plain", size_bytes: 128
  };
  const message = read(root, candidateRoot => {
    assert.equal(candidateRoot, root);
    return [attachment];
  });
  assert.deepEqual(JSON.parse(JSON.stringify(message.content)), [
    { type: "text", text: "Script attached" },
    {
      type: "file", name: "setup.ps1", url: "https://files.example.com/setup.ps1",
      mime_type: "text/plain", size_bytes: 128, attachment_id: "att-ps1-1",
      acquisition_status: "metadata_only", acquisition_method: "attachment_reader"
    }
  ]);
});

test("does not duplicate a PS1 attachment already found by the message walker", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "ps1-reader-2" },
    el("div", { "data-testid": "file-chip", "data-file-name": "run.ps1", "data-attachment-id": "att-2" },
      el("a", { href: "https://files.example.com/run.ps1" }, txt("run.ps1"))));
  const message = read(root, () => [{
    type: "file", name: "run.ps1", url: "https://files.example.com/run.ps1",
    attachment_id: "att-2", acquisition_method: "attachment_reader"
  }]);
  assert.equal(message.content.filter(item => item.type === "file").length, 1);
});

test("does not promote ordinary links or non-PS1 files from attachment reader", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "ps1-reader-3" },
    el("a", { href: "https://example.com/readme.ps1" }, txt("Read documentation")));
  const message = read(root, () => [
    { type: "link", url: "https://example.com/readme.ps1", label: "Read documentation" },
    { type: "file", name: "notes.txt", url: "https://files.example.com/notes.txt" }
  ]);
  assert.equal(message.content.some(item => item.type === "file"), false);
  assert.equal(message.content[0].type, "link");
});

test("continues message capture when attachment reader is absent or throws", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "ps1-reader-4" },
    el("p", {}, txt("Keep this response")));
  assert.equal(read(root).content[0].text, "Keep this response");
  assert.equal(read(root, () => { throw new Error("reader failure"); }).content[0].text, "Keep this response");
});


test("includes bounded attachment discovery diagnostics on assistant records", () => {
  const root = el("div", { "data-dil-response": "", "data-dil-message-id": "attachment-diag-1" },
    el("a", { href: "https://example.com/script.ps1?token=hidden" }, txt("Script")),
    el("pre", {}, el("code", {}, txt("example.ps1"))));
  const diagnostic = {
    schema_version: 1,
    anchor_count: 1,
    explicit_file_marker_count: 0,
    download_anchor_count: 0,
    sandbox_anchor_count: 0,
    ordinary_http_link_count: 1,
    filename_text_only_count: 0,
    code_block_filename_reference_count: 1,
    truncated: false,
    anchors: [{ classification: "ordinary_link", scheme: "https:", host: "example.com", path: "/script.ps1", filename_hint: null }]
  };
  const message = read(root, undefined, candidateRoot => {
    assert.equal(candidateRoot, root);
    return diagnostic;
  });
  assert.deepEqual(JSON.parse(JSON.stringify(message.attachment_discovery)), diagnostic);
  assert.equal(JSON.stringify(message.attachment_discovery).includes("hidden"), false);
});
