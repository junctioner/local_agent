const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/protocol-parser.js"), "utf8");
const sandbox = { globalThis: {}, Set, JSON, Object, Array, Number, String, RegExp, TextEncoder };
vm.runInNewContext(source, sandbox);
const parseResponseInSandbox = sandbox.globalThis.CLEA_PROTOCOL_PARSE_RESPONSE;
// Normalize the VM-realm return value into the Node.js test realm.
function parseResponse(record) {
  return Array.from(parseResponseInSandbox(record));
}

function validTask(overrides = {}) {
  return {
    protocol: "CLEA", version: "1.0", task_id: "clea-parser-test-001",
    task_type: "git", title: "验证协议解析", executor: "git", action: "status",
    parameters: { working_directory: "D:\\workspace\\demo" },
    confirmation: "required", result_mode: "draft",
    ...overrides
  };
}
function envelope(task = validTask(), overrides = {}) {
  return { protocol: "CLEA-RESPONSE", version: "1.0", message_type: "task_proposal", task, ...overrides };
}
function response(content, role = "assistant", responseId = "assistant:parser-test") {
  const contentHash = "hash-for-" + responseId;
  return {
    role, response_id: responseId, status: "observed",
    completion_status: "confirmed", content_hash: contentHash,
    completion_evidence: {
      schema_version: 1, decision: "confirmed",
      response_id: responseId, content_hash: contentHash,
      rule_id: "test-positive-signal",
      signals: [{ type: "verified_target_response_signal" }],
      confirmed_at: "2026-12-19T00:00:00.000Z"
    },
    content
  };
}
function textResponse(text, role, responseId) {
  return response([{ type: "text", text }], role, responseId);
}

test("valid raw JSON Response Envelope produces exactly one validated candidate", () => {
  const raw = JSON.stringify(envelope(), null, 2);
  const result = parseResponse(textResponse(raw));
  assert.equal(result.length, 1);
  assert.equal(result[0].status, "validated");
  assert.equal(result[0].task_id, "clea-parser-test-001");
  assert.equal(result[0].task.task_id, "clea-parser-test-001");
  assert.equal(result[0].response_id, "assistant:parser-test");
  assert.equal(result[0].raw, raw);
});

test("one complete code segment is accepted without depending on its language label", () => {
  for (const language of [null, "json", "python", "text"]) {
    const item = { type: "code", text: JSON.stringify(envelope()) };
    if (language !== null) item.language = language;
    const result = parseResponse(response([item]));
    assert.equal(result.length, 1, String(language));
    assert.equal(result[0].status, "validated");
  }
});

test("user messages and records without a non-empty response_id are ignored", () => {
  const raw = JSON.stringify(envelope());
  assert.deepEqual(parseResponse(textResponse(raw, "user")), []);
  assert.deepEqual(parseResponse(textResponse(raw, "assistant", "")), []);
  assert.deepEqual(parseResponse({ role: "assistant", content: [{ type: "text", text: raw }] }), []);
});

test("ordinary prose, ordinary JSON, and bare Task Protocol objects do not trigger", () => {
  assert.deepEqual(parseResponse(textResponse("请检查仓库状态")), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify({ hello: "world" }))), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(validTask()))), []);
});

test("协议 JSON 可从说明文字、Markdown 围栏和尾随文字中提取", () => {
  const raw = JSON.stringify(envelope());
  const fence = String.fromCharCode(96).repeat(3);
  for (const text of [
    "任务如下：\\n" + raw,
    fence + "json\\n" + raw + "\\n" + fence,
    raw + "\\n完成。"
  ]) {
    const result = parseResponse(textResponse(text));
    assert.equal(result.length, 1);
    assert.equal(result[0].status, "validated");
  }
});

test("协议 JSON 可从多个混合内容段中唯一定位，其他段不会被拼接进协议", () => {
  const raw = JSON.stringify(envelope());
  const record = response([
    { type: "text", text: "以下是任务提案：" },
    { type: "table", rows: [["说明", "内容"]] },
    { type: "code", language: "json", text: raw },
    { type: "text", text: "提案结束。" }
  ]);
  const result = parseResponse(record);
  assert.equal(result.length, 1);
  assert.equal(result[0].task_id, "clea-parser-test-001");
});

test("多个协议封套存在歧义时拒绝自动选择", () => {
  const raw = JSON.stringify(envelope());
  const record = textResponse(raw + "\\n另一个提案：" + raw);
  assert.deepEqual(parseResponse(record), []);
  const sandbox = { globalThis: {}, Set, JSON, Object, Array, Number, String, RegExp, TextEncoder };
  vm.runInNewContext(source, sandbox);
  const result = sandbox.globalThis.CLEA_PROTOCOL_PARSE_RESPONSE_DETAILED(record);
  assert.equal(result.outcome, "rejected");
  assert.equal(result.code, "PROTOCOL_CANDIDATE_AMBIGUOUS");
});

test("普通非文本内容不影响从其他段提取唯一协议，但不会被当作协议正文", () => {
  const raw = JSON.stringify(envelope());
  for (const type of ["link", "image", "file", "table"]) {
    const result = parseResponse(response([{ type: "text", text: raw }, { type, label: "extra", rows: [] }]));
    assert.equal(result.length, 1, type);
  }
});

test("outer envelope requires exactly the four defined fields and exact constants", () => {
  const valid = envelope();
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(valid.task, { extra: true })))), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(valid.task, { protocol: "CLEA" })))), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(valid.task, { version: "2.0" })))), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(valid.task, { message_type: "execution_result" })))), []);
  assert.deepEqual(parseResponse(textResponse(JSON.stringify({ protocol: valid.protocol, version: valid.version, message_type: valid.message_type }))), []);
});

test("invalid inner Task Protocol objects do not create candidates", () => {
  const invalidTasks = [
    validTask({ protocol: "OTHER" }), validTask({ version: "2.0" }),
    validTask({ task_id: "bad id" }), validTask({ executor: "unknown" }),
    validTask({ task_type: "git", executor: "python" }), validTask({ parameters: [] }),
    validTask({ extra: true }), validTask({ confirmation: "approved" })
  ];
  for (const task of invalidTasks) assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(task)))), []);
});

test("extension preflight enforces Host dependency and JSON complexity limits", () => {
  const invalidTasks = [
    validTask({ depends_on: Array.from({ length: 101 }, (_, i) => "task-" + String(i).padStart(3, "0")) }),
    validTask({ depends_on: ["x".repeat(129)] }),
    validTask({ parameters: { values: Array.from({ length: 257 }, (_, i) => i) } }),
    validTask({ parameters: { value: "x".repeat(8193) } })
  ];
  let nested = true;
  for (let i = 0; i < 17; i++) nested = { child: nested };
  invalidTasks.push(validTask({ parameters: nested }));
  for (const task of invalidTasks) {
    assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(task)))), []);
  }
});

test("extension preflight rejects oversized task payloads", () => {
  const oversizedTask = validTask({ parameters: { payload: "x".repeat(60 * 1024) } });
  assert.deepEqual(parseResponse(textResponse(JSON.stringify(envelope(oversizedTask)))), []);
});
test("duplicate JSON object keys and malformed JSON are rejected", () => {
  const duplicate = '{"protocol":"CLEA-RESPONSE","protocol":"CLEA-RESPONSE","version":"1.0","message_type":"task_proposal","task":{}}';
  assert.deepEqual(parseResponse(textResponse(duplicate)), []);
  assert.deepEqual(parseResponse(textResponse('{"protocol": }')), []);
});

test("oversized response and unsupported content structures fail closed", () => {
  assert.deepEqual(parseResponse(textResponse("{" + " ".repeat(70 * 1024) + "}")), []);
  assert.deepEqual(parseResponse(response([{ type: "unknown", text: JSON.stringify(envelope()) }])), []);
  assert.deepEqual(parseResponse(response([])), []);
});

test("the parser returns only the inner Task DTO and preserves source response identity", () => {
  const record = response([{ type: "text", text: JSON.stringify(envelope()) }], "assistant", "assistant:stable-source-42");
  const [candidate] = parseResponse(record);
  assert.deepEqual(JSON.parse(JSON.stringify(candidate.task)), validTask());
  assert.equal(candidate.response_id, record.response_id);
  assert.equal(candidate.task_id, candidate.task.task_id);
});


test("unconfirmed protocol-shaped responses produce display-only observations, never candidates", () => {
  const raw = JSON.stringify(envelope());
  const unconfirmed = textResponse(raw);
  unconfirmed.completion_status = "unconfirmed";
  assert.deepEqual(parseResponse(unconfirmed), []);
  const sandbox = { globalThis: {}, Set, JSON, Object, Array, Number, String, RegExp, TextEncoder };
  vm.runInNewContext(source, sandbox);
  const detailed = sandbox.globalThis.CLEA_PROTOCOL_PARSE_RESPONSE_DETAILED;
  const pending = detailed(unconfirmed);
  assert.equal(pending.outcome, "pending_confirmation");
  assert.equal(pending.code, "COMPLETION_UNCONFIRMED");
  assert.equal(pending.observation.task_id, "clea-parser-test-001");
  assert.equal(pending.candidate, undefined);
  assert.equal(pending.observation.task, undefined);

  const streaming = textResponse(raw);
  streaming.status = "streaming";
  streaming.completion_status = "streaming";
  assert.deepEqual(parseResponse(streaming), []);
  assert.equal(detailed(streaming).observation, undefined);
  const malformed = textResponse("{not a protocol}");
  malformed.completion_status = "unconfirmed";
  assert.equal(detailed(malformed).outcome, "rejected");
});


test("detailed parser diagnostics explain completion and inner Task Protocol rejection", () => {
  const sandbox = { globalThis: {}, Set, JSON, Object, Array, Number, String, RegExp, TextEncoder };
  vm.runInNewContext(source, sandbox);
  const detailed = sandbox.globalThis.CLEA_PROTOCOL_PARSE_RESPONSE_DETAILED;
  const raw = JSON.stringify(envelope());
  const unconfirmed = textResponse(raw);
  unconfirmed.completion_status = "unconfirmed";
  const blocked = detailed(unconfirmed);
  assert.equal(blocked.outcome, "pending_confirmation");
  assert.equal(blocked.code, "COMPLETION_UNCONFIRMED");
  assert.equal(blocked.candidate, undefined);
  assert.equal(blocked.observation.task_id, "clea-parser-test-001");

  const invalidTask = validTask({ protocol: "CLEA-TASK" });
  const invalid = detailed(textResponse(JSON.stringify(envelope(invalidTask))));
  assert.equal(invalid.outcome, "rejected");
  assert.equal(invalid.code, "TASK_INVALID");
  assert.match(invalid.reason, /task.protocol 必须为 CLEA/);

  const accepted = detailed(textResponse(raw));
  assert.equal(accepted.outcome, "validated");
  assert.equal(accepted.code, "PROTOCOL_VALIDATED");
  assert.equal(accepted.candidate.task_id, "clea-parser-test-001");
});


test("a confirmed label without response-bound completion evidence is rejected", () => {
  const raw = JSON.stringify(envelope());
  const cases = [];
  const missing = textResponse(raw);
  delete missing.completion_evidence;
  cases.push(missing);
  const wrongResponse = textResponse(raw);
  wrongResponse.completion_evidence.response_id = "assistant:other";
  cases.push(wrongResponse);
  const wrongHash = textResponse(raw);
  wrongHash.completion_evidence.content_hash = "different-content";
  cases.push(wrongHash);
  const noSignals = textResponse(raw);
  noSignals.completion_evidence.signals = [];
  cases.push(noSignals);
  for (const record of cases) {
    assert.deepEqual(parseResponse(record), []);
  }
});
