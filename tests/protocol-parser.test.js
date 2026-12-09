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
    protocol: "CLEA",
    version: "1.0",
    task_id: "clea-parser-test-001",
    task_type: "git",
    title: "验证协议解析",
    executor: "git",
    action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required",
    result_mode: "draft",
    timeout_seconds: 30
  };
}

function response(text) {
  return {
    role: "assistant",
    response_id: "assistant:parser-test",
    content: [{ type: "text", text }]
  };
}

test("parses a real block when explanatory prose mentions BEGIN first", () => {
  const task = validTask();
  const text = [
    "说明文字提到了 <!-- CLEA:BEGIN -->，但这不是协议块。",
    "<!-- CLEA:BEGIN -->",
    JSON.stringify(task, null, 2),
    "<!-- CLEA:END -->"
  ].join("\n");

  const result = parseResponse(response(text));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "validated");
  assert.equal(result[0].task.task_id, "clea-parser-test-001");
});

test("does not parse ordinary JSON without CLEA markers", () => {
  const result = parseResponse(response(JSON.stringify(validTask())));
  assert.equal(result.length, 0);
});

test("retains malformed marked blocks as rejected candidates", () => {
  const result = parseResponse(response(
    "<!-- CLEA:BEGIN -->\n{ invalid json }\n<!-- CLEA:END -->"
  ));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "rejected");
  assert.match(result[0].error, /JSON 解析失败/);
});
