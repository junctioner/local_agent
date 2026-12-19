const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const routerSource = fs.readFileSync(path.join(__dirname, "../extension/content-type-router.js"), "utf8");
const analyzerSource = fs.readFileSync(path.join(__dirname, "../extension/language-code-analyzers.js"), "utf8");
const registrySource = fs.readFileSync(path.join(__dirname, "../extension/content-handler-registry.js"), "utf8");

function process(content) {
  const sandbox = { globalThis: {}, URL, Set, Array, Object, String, RegExp, JSON, Number, Math };
  vm.runInNewContext(routerSource, sandbox);
  vm.runInNewContext(analyzerSource, sandbox);
  vm.runInNewContext(registrySource, sandbox);
  const record = { response_id: "assistant:handler-test", content };
  const analysis = sandbox.globalThis.CLEA_ANALYZE_RESPONSE_CONTENT(record);
  return JSON.parse(JSON.stringify(sandbox.globalThis.CLEA_PROCESS_RESPONSE_CONTENT(record, analysis)));
}

test("dispatches mixed response fragments to independent format handlers in source order", () => {
  const result = process([
    { type: "text", text: "Hello CLEA" },
    { type: "text", text: "# Title\n\n- item\n[site](https://example.com)" },
    { type: "text", text: '{"ready":true}' },
    { type: "code", language: "python", text: "print('hello')" },
    { type: "table", rows: [["a", "b"], ["1", "2"]] }
  ]);
  assert.deepEqual(result.results.map(item => item.handler), ["plain_text", "markdown", "json", "code", "table"]);
  assert.deepEqual(result.results.map(item => item.index), [0, 1, 2, 3, 4]);
  assert.equal(result.results[2].result.valid, true);
  assert.equal(result.results[3].result.execution_performed, false);
  assert.equal(result.results[4].result.row_count, 2);
});

test("JSON handler reports invalid JSON without throwing or creating a task", () => {
  const result = process([{ type: "code", language: "json", text: '{"incomplete":' }]);
  assert.equal(result.results[0].handler, "json");
  assert.equal(result.results[0].result.valid, false);
  assert.equal(Object.hasOwn(result.results[0], "task"), false);
});

test("code handler never executes code", () => {
  const result = process([{ type: "code", language: "powershell", text: "Remove-Item important.txt" }]);
  assert.equal(result.results[0].result.execution_performed, false);
  assert.equal(Object.hasOwn(result.results[0].result, "execute"), false);
});

test("image, audio, video, file, and link handlers return metadata only", () => {
  const result = process([
    { type: "image", alt: "diagram", width: 640, height: 480 },
    { type: "audio", duration: 12 },
    { type: "video", duration: 30 },
    { type: "file", name: "notes.txt", mime_type: "text/plain", size_bytes: 100 },
    { type: "link", url: "https://example.com/path" }
  ]);
  assert.deepEqual(result.results.map(item => item.handler), ["image", "audio", "video", "file", "link"]);
  assert.equal(result.results[0].result.has_dimensions, true);
  assert.equal(result.results[1].result.payload_processed, false);
  assert.equal(result.results[2].result.payload_processed, false);
  assert.equal(result.results[3].result.file_bytes_read, false);
  assert.equal(result.results[4].result.valid_http_url, true);
});

test("unknown segment types are routed to the safe fallback handler", () => {
  const result = process([{ type: "custom-widget", payload: { secret: "not copied" } }]);
  assert.equal(result.results[0].handler, "other");
  assert.equal(result.results[0].result.supported, false);
  assert.equal(JSON.stringify(result).includes("not copied"), false);
});

test("uses language-specific static analyzers without claiming syntax validation", () => {
  const result = process([
    { type: "code", language: "java", text: "package demo;\nimport java.util.List;\npublic class Main { public static void main(String[] args) {} }" },
    { type: "code", language: "python", text: "import os\nclass Worker:\n    async def run(self):\n        return os.getcwd()" },
    { type: "code", language: "powershell", text: "function Get-Thing { param($Name) Get-Item $Name | Select-Object Name }" },
    { type: "code", language: "javascript", text: "import fs from 'node:fs';\nexport async function run() { await fs.promises.readFile('x'); }" },
    { type: "code", language: "typescript", text: "const value: string = 'ok';" }
  ]);
  const details = result.results.map(item => item.result);
  assert.deepEqual(details.map(item => item.analyzer), ["java", "python", "powershell", "javascript", "typescript"]);
  assert.equal(details[0].structure.type_declarations, 1);
  assert.equal(details[1].structure.functions, 1);
  assert.equal(details[2].structure.functions, 1);
  assert.equal(details[3].structure.imports, 1);
  assert.equal(details[4].structure.type_annotations_detected, true);
  assert.equal(details.every(item => item.syntax_validation_performed === false), true);
  assert.equal(details.every(item => item.execution_performed === false), true);
});
