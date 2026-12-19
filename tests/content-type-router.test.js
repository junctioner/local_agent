const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/content-type-router.js"), "utf8");
function analyze(content) {
  const sandbox = { globalThis: {}, Set, Array, Object, String, RegExp, JSON };
  vm.runInNewContext(source, sandbox);
  return JSON.parse(JSON.stringify(sandbox.globalThis.CLEA_ANALYZE_RESPONSE_CONTENT({
    response_id: "assistant:content-format-test",
    content
  })));
}

test("classifies ordinary prose and Markdown text separately", () => {
  const result = analyze([
    { type: "text", text: "This is an ordinary explanation." },
    { type: "text", text: "# Heading\n\n- first item\n- second item" }
  ]);
  assert.deepEqual(result.formats, ["plain_text", "markdown"]);
  assert.equal(result.segments[0].subtype, "prose");
  assert.equal(result.segments[1].subtype, "markdown_text");
});

test("classifies JSON, HTML, and XML text without treating them as a task protocol", () => {
  const result = analyze([
    { type: "text", text: '{"name":"CLEA","enabled":true}' },
    { type: "text", text: "<!doctype html><html><body>Hi</body></html>" },
    { type: "text", text: '<?xml version="1.0"?><root />' }
  ]);
  assert.deepEqual(result.formats, ["json", "html", "xml"]);
});

test("classifies code blocks by language and preserves the original language", () => {
  const result = analyze([
    { type: "code", language: "java", text: "class Main {}" },
    { type: "code", language: "ps", text: "Get-Location" },
    { type: "code", language: "py", text: "print('hi')" },
    { type: "code", text: "unlabelled code" }
  ]);
  assert.deepEqual(result.formats, ["code"]);
  assert.deepEqual(result.segments.map(item => item.language), ["java", "powershell", "python", null]);
  assert.equal(result.segments[3].subtype, "language_unspecified");
});

test("classifies mixed multimodal and structured segments independently in source order", () => {
  const result = analyze([
    { type: "text", text: "Summary" },
    { type: "table", rows: [["A", "B"]] },
    { type: "image", source: "https://example.test/image.png" },
    { type: "audio", source: "audio-ref" },
    { type: "video", source: "video-ref" },
    { type: "file", name: "report.pdf" },
    { type: "link", url: "https://example.test" }
  ]);
  assert.deepEqual(result.segments.map(item => item.format),
    ["plain_text", "table", "image", "audio", "video", "file", "link"]);
  assert.deepEqual(result.segments.map(item => item.index), [0, 1, 2, 3, 4, 5, 6]);
});

test("limits the number of analyzed segments and marks truncation", () => {
  const result = analyze(Array.from({ length: 260 }, () => ({ type: "text", text: "x" })));
  assert.equal(result.segment_count, 256);
  assert.equal(result.truncated, true);
});

test("does not infer execution intent from executable-looking code", () => {
  const result = analyze([{ type: "code", language: "powershell", text: "Remove-Item important.txt" }]);
  assert.equal(result.segments[0].format, "code");
  assert.equal(Object.hasOwn(result.segments[0], "execute"), false);
});
