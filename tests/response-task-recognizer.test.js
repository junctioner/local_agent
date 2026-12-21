const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../extension/response-task-recognizer.js"), "utf8");
const sandbox = { globalThis: {}, Array, String, RegExp };
vm.runInNewContext(source, sandbox);
const recognize = sandbox.globalThis.CLEA_EXTRACT_POWERSHELL_CANDIDATES;

function record(content, overrides = {}) {
  return {
    role: "assistant",
    status: "observed",
    response_id: "assistant:ps-recognizer-test-001",
    content,
    ...overrides
  };
}

test("普通 PowerShell 代码块生成待人工审核候选，不依赖 JSON 封套", () => {
  const script = "Get-Host | Select-Object Name, Version";
  const result = recognize(record([{ type: "code", language: "powershell", text: script }]));
  assert.equal(result.candidates.length, 1);
  const candidate = result.candidates[0];
  assert.equal(candidate.status, "pending_confirmation");
  assert.equal(candidate.source_kind, "powershell_code_block");
  assert.equal(candidate.task.executor, "powershell");
  assert.equal(candidate.task.action, "run_script");
  assert.equal(candidate.task.parameters.script, script);
  assert.equal(candidate.raw, script);
  assert.match(candidate.task_id, /^clea-ps-/);
});

test("pwsh 和 ps1 语言标签同样可识别", () => {
  for (const language of ["pwsh", "ps1"]) {
    const result = recognize(record([{ type: "code", language, text: "Get-Date" }]));
    assert.equal(result.candidates.length, 1, language);
  }
});

test("普通文本、其他语言和非代码段不会创建 PowerShell 候选", () => {
  const result = recognize(record([
    { type: "text", text: "Get-Host" },
    { type: "code", language: "javascript", text: "Get-Host" },
    { type: "table", rows: [] }
  ]));
  assert.equal(result.candidates.length, 0);
});

test("用户消息和未观察完成的响应不会创建候选", () => {
  const code = [{ type: "code", language: "powershell", text: "Get-Host" }];
  assert.equal(recognize(record(code, { role: "user" })).candidates.length, 0);
  assert.equal(recognize(record(code, { status: "streaming" })).candidates.length, 0);
});

test("同一响应和代码块生成稳定 task_id，不同代码块分别编号", () => {
  const code = [
    { type: "code", language: "powershell", text: "Get-Host" },
    { type: "code", language: "powershell", text: "Get-Date" }
  ];
  const first = recognize(record(code)).candidates;
  const second = recognize(record(code)).candidates;
  assert.equal(first[0].task_id, second[0].task_id);
  assert.notEqual(first[0].task_id, first[1].task_id);
});

test("空代码块和超长代码块被忽略", () => {
  const result = recognize(record([
    { type: "code", language: "powershell", text: "   " },
    { type: "code", language: "powershell", text: "x".repeat(64 * 1024 + 1) }
  ]));
  assert.equal(result.candidates.length, 0);
});


test("不同内容的同一代码块位置生成不同 task_id，相同内容保持稳定", () => {
  const first = recognize(record([{ type: "code", language: "powershell", text: "Get-Host" }])).candidates[0];
  const repeated = recognize(record([{ type: "code", language: "powershell", text: "Get-Host" }])).candidates[0];
  const revised = recognize(record([{ type: "code", language: "powershell", text: "Get-Date" }])).candidates[0];

  assert.equal(first.task_id, repeated.task_id);
  assert.notEqual(first.task_id, revised.task_id);
  assert.match(first.task_id, /-code-b0-[a-f0-9]{8}$/);
});


test("PowerShell script content preserves leading and trailing whitespace exactly", () => {
  const script = "\n  Get-Host | Select-Object Name, Version  \n";
  const result = recognize(record([{ type: "code", language: "powershell", text: script }]));
  assert.equal(result.candidates.length, 1);
  assert.equal(result.candidates[0].raw, script);
  assert.equal(result.candidates[0].task.parameters.script, script);
});


test("Sidebar-saved working directory is attached to each new candidate", () => {
  const workingDirectory = "E:\\projects\\sample";
  const result = recognize(
    record([{ type: "code", language: "powershell", text: "Get-Location" }]),
    { working_directory: workingDirectory }
  );
  assert.equal(result.candidates.length, 1);
  assert.equal(result.candidates[0].task.parameters.working_directory, workingDirectory);
});

test("missing working directory retains the established default", () => {
  const result = recognize(record([{ type: "code", language: "powershell", text: "Get-Location" }]));
  assert.equal(result.candidates[0].task.parameters.working_directory, "D:\\workspace.git\\local_agent");
});


test("同一响应中的 PowerShell 代码块共享任务组并保留独立代码块身份和顺序", () => {
  const code = [
    { type: "code", language: "powershell", text: "$sharedValue = 'first'" },
    { type: "code", language: "powershell", text: "$sharedValue + '-second'" },
    { type: "code", language: "javascript", text: "const ignored = true;" },
    { type: "code", language: "pwsh", text: "Get-Location" }
  ];
  const response = record(code);
  const first = recognize(response).candidates;
  const replay = recognize(response).candidates;

  assert.equal(first.length, 3);
  assert.equal(first[0].task_group_id, first[1].task_group_id);
  assert.equal(first[1].task_group_id, first[2].task_group_id);
  assert.notEqual(first[0].code_block_id, first[1].code_block_id);
  assert.notEqual(first[1].code_block_id, first[2].code_block_id);
  assert.equal(first.map(item => item.block_sequence).join(","), "0,1,2");
  assert.ok(first.every(item => item.task.metadata.task_group_id === first[0].task_group_id));
  assert.ok(first.every(item => item.task.metadata.code_block_id));
  assert.equal(first[0].task_group_id, replay[0].task_group_id);
  assert.equal(first[0].code_block_id, replay[0].code_block_id);
});

test("不同 ChatGPT 响应不会意外共享 PowerShell 任务组", () => {
  const code = [{ type: "code", language: "powershell", text: "Get-Date" }];
  const a = recognize(record(code, { response_id: "assistant:response-A" })).candidates[0];
  const b = recognize(record(code, { response_id: "assistant:response-B" })).candidates[0];
  assert.notEqual(a.task_group_id, b.task_group_id);
});
