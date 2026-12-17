const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/protocol-parser.js"), "utf8");
const sandbox = { globalThis: {}, Set, JSON, Object, Array, Number, String, RegExp };
vm.runInNewContext(source, sandbox);
const parseResponse = sandbox.globalThis.CLEA_PROTOCOL_PARSE_RESPONSE;

function validTask() {
  return {
    protocol: "CLEA", version: "1.0", task_id: "clea-parser-test-001",
    task_type: "git", title: "验证协议解析", executor: "git", action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required", result_mode: "draft", timeout_seconds: 30
  };
}

function response(content, role = "assistant") {
  return { role, response_id: "assistant:parser-test", content };
}

test("parses a visible-boundary block in assistant text", () => {
  const text = "说明文字 [[CLEA:BEGIN]] 只是提及。\n[[CLEA:BEGIN]]\n" + JSON.stringify(validTask(), null, 2) + "\n[[CLEA:END]]";
  const result = parseResponse(response([{ type: "text", text }]));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "validated");
  assert.equal(result[0].task.task_id, "clea-parser-test-001");
});

test("parses a visible-boundary block from a fenced code segment", () => {
  const result = parseResponse(response([{ type: "code", language: "text", text: "[[CLEA:BEGIN]]\n" + JSON.stringify(validTask()) + "\n[[CLEA:END]]" }]));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "validated");
});

test("parses a block whose boundaries and JSON span text/code segments", () => {
  const task = validTask();
  const result = parseResponse(response([
    { type: "text", text: "[[CLEA:BEGIN]]" },
    { type: "code", language: "json", text: JSON.stringify(task) },
    { type: "text", text: "[[CLEA:END]]" }
  ]));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "validated");
});

test("does not parse ordinary JSON or a code block without markers", () => {
  const result = parseResponse(response([{ type: "text", text: JSON.stringify(validTask()) }, { type: "code", language: "json", text: JSON.stringify(validTask()) }]));
  assert.equal(result.length, 0);
});

test("ignores legacy HTML-comment boundaries", () => {
  const text = "<!-- CLEA:BEGIN -->\n" + JSON.stringify(validTask()) + "\n<!-- CLEA:END -->";
  assert.equal(parseResponse(response([{ type: "text", text }])).length, 0);
});

test("rejects a visible block with malformed JSON", () => {
  const result = parseResponse(response([{ type: "text", text: "[[CLEA:BEGIN]]\n{ invalid json }\n[[CLEA:END]]" }]));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "rejected");
  assert.match(result[0].error, /JSON 解析失败/);
});

test("rejects a visible block missing its END marker", () => {
  const result = parseResponse(response([{ type: "text", text: "[[CLEA:BEGIN]]\n" + JSON.stringify(validTask()) }]));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "rejected");
  assert.match(result[0].error, /缺少结束标记/);
});

test("never parses protocol blocks from user messages", () => {
  const text = "[[CLEA:BEGIN]]\n" + JSON.stringify(validTask()) + "\n[[CLEA:END]]";
  assert.equal(parseResponse(response([{ type: "text", text }], "user")).length, 0);
});
