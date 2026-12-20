const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../content/adapters/chatgpt/attachment-reader.js"), "utf8");

class Node {
  constructor(tagName, attributes = {}, children = [], text = "") {
    this.nodeType = 1;
    this.tagName = tagName.toUpperCase();
    this.attributes = attributes;
    this.childNodes = children;
    this.parentElement = null;
    this.href = attributes.href || "";
    this.innerText = text || children.map(child => child.textContent).join("");
    this.textContent = this.innerText;
    for (const child of children) child.parentElement = this;
  }
  getAttribute(name) { return Object.prototype.hasOwnProperty.call(this.attributes, name) ? this.attributes[name] : null; }
  matches(selector) {
    if (selector === "a[href]") return this.tagName === "A" && Boolean(this.getAttribute("href"));
    if (selector === "a[href], a[download]" || selector === "a[href],a[download]") {
      return this.tagName === "A" && (Boolean(this.getAttribute("href")) || this.getAttribute("download") !== null);
    }
    if (selector === "a[download]") return this.tagName === "A" && this.getAttribute("download") !== null;
    return false;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  querySelectorAll(selector) {
    const result = [];
    const fileSelector = selector.includes("data-testid") || selector.includes("data-file-name") ||
      selector.includes("data-attachment-id") || selector.includes("a[download]");
    const walk = node => {
      for (const child of node.childNodes || []) {
        const marker = child.getAttribute("data-testid") || "";
        const matches = selector === "*" ||
          ((selector === "a[href],a[download]" || selector === "a[href], a[download]") && child.matches("a[href],a[download]")) ||
          (fileSelector && (
            child.getAttribute("data-file-name") !== null ||
            child.getAttribute("data-attachment-id") !== null ||
            child.getAttribute("data-file-id") !== null ||
            /file-attachment|attachment|file-chip/i.test(marker) ||
            child.matches("a[download]")
          ));
        if (matches) result.push(child);
        walk(child);
      }
    };
    walk(this);
    return result;
  }
}

function harness() {
  const sandbox = { URL, location: { href: "https://chatgpt.com/c/test" }, globalThis: null };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox);
  return { read: sandbox.CLEA_READ_ATTACHMENTS, diagnose: sandbox.CLEA_DIAGNOSE_ATTACHMENTS };
}

test("discovers sandbox, ordinary, download, and filename-only evidence without promoting links", () => {
  const root = new Node("div", {}, [
    new Node("a", { href: "sandbox:/mnt/data/generated.ps1" }, [], "generated.ps1"),
    new Node("a", { href: "https://example.com/readme.ps1?token=SECRET_TOKEN" }, [], "Read docs"),
    new Node("a", { href: "https://files.example.com/setup.ps1", download: "setup.ps1" }, [], "Download"),
    new Node("p", {}, [], "clea-script.ps1"),
    new Node("pre", {}, [new Node("code", {}, [], "example.ps1")])
  ]);
  const h = harness();
  const diagnostic = h.diagnose(root);
  assert.equal(diagnostic.anchor_count, 3);
  assert.equal(diagnostic.sandbox_anchor_count, 1);
  assert.equal(diagnostic.download_anchor_count, 1);
  assert.equal(diagnostic.ordinary_http_link_count, 2);
  assert.ok(diagnostic.filename_text_only_count >= 1);
  assert.equal(diagnostic.code_block_filename_reference_count, 1);
  assert.equal(diagnostic.anchors[0].classification, "sandbox_anchor");
  assert.equal(diagnostic.anchors[1].classification, "filename_link_without_download_marker");
  assert.equal(JSON.stringify(diagnostic).includes("SECRET_TOKEN"), false);

  assert.deepEqual(JSON.parse(JSON.stringify(h.read(root))), [{
    type: "file", name: "setup.ps1", url: "https://files.example.com/setup.ps1",
    mime_type: null, size_bytes: null, attachment_id: null,
    acquisition_status: "metadata_only", acquisition_method: "dom"
  }]);
});

test("keeps explicit attachment markers and deduplicates the same file", () => {
  const link = new Node("a", { href: "https://files.example.com/job.ps1", download: "job.ps1" }, [], "job.ps1");
  const card = new Node("div", {
    "data-testid": "file-attachment", "data-file-name": "job.ps1", "data-attachment-id": "job-1"
  }, [link]);
  const root = new Node("div", {}, [card, link]);
  const items = harness().read(root);
  assert.equal(items.length, 1);
  assert.equal(items[0].name, "job.ps1");
  assert.equal(items[0].attachment_id, "job-1");
});
