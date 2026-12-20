const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "../extension/task-manager.js"),
  "utf8"
);

test("a saved PS1 attachment candidate keeps its file provenance and remains pending confirmation", () => {
  const sandbox = { globalThis: null, Date, Set, Array, Object, String, Number, JSON };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(source, sandbox, { filename: "task-manager.js" });

  const sourceFile = {
    name: "setup.ps1",
    attachment_id: "file-001",
    download_id: 41,
    local_path: "C:/Users/test/Downloads/CLEA/scripts/assistant-response-setup.ps1",
    file_size: 128,
    saved_at: "2026-12-20T00:00:00.000Z",
    acquisition_status: "saved"
  };
  const candidate = {
    status: "pending_confirmation",
    task_id: "clea-ps-file-assistant-response-test-a0",
    title: "PowerShell 文件：setup.ps1",
    source_kind: "powershell_file_attachment",
    language: "powershell",
    source_file: sourceFile,
    task: {
      task_type: "command",
      title: "PowerShell 文件：setup.ps1",
      executor: "powershell",
      action: "run_script_file",
      parameters: { script_path: sourceFile.local_path },
      confirmation: "required",
      result_mode: "draft",
      metadata: { source_kind: "powershell_file_attachment" }
    }
  };

  const result = sandbox.CLEA_TASK_UPSERT_CANDIDATES(
    [], [], [candidate],
    { response_id: "assistant:response-test", role: "assistant" }
  );

  assert.equal(result.tasks.length, 1);
  assert.equal(result.tasks[0].status, "pending_confirmation");
  assert.equal(result.tasks[0].source_kind, "powershell_file_attachment");
  assert.equal(result.tasks[0].source_file.local_path, sourceFile.local_path);
  assert.equal(result.tasks[0].task.parameters.script_path, sourceFile.local_path);
  assert.equal(result.tasks[0].task.action, "run_script_file");
  assert.equal(result.tasks[0].task.confirmation, "required");
  assert.equal(result.tasks[0].policy_evaluation, undefined);
});
