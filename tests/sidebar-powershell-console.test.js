const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const html = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.html"), "utf8");
const css = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.css"), "utf8");
const source = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.js"), "utf8");

test("Sidebar exposes the four requested persistent tabs", () => {
  for (const tab of ["version", "powershell", "diagnostics", "logs"]) {
    assert.match(html, new RegExp('data-tab="' + tab + '"'));
    assert.match(html, new RegExp('data-panel="' + tab + '"'));
  }
  assert.match(source, /initializeTabs\(\)/);
  assert.match(source, /panel\.hidden = panel\.dataset\.panel !== name/);
  const tabOrder = [...html.matchAll(/data-tab="([^"]+)"/g)].map(match => match[1]);
  assert.deepEqual(tabOrder, ["powershell", "diagnostics", "logs", "version"]);
  assert.match(html, /id="tab-button-powershell"[^>]*aria-selected="true"/);
  assert.match(source, /activate\("powershell"\)/);
});

test("PowerShell history scrolls independently above a fixed composer", () => {
  assert.match(html, /id="powershell-history"/);
  assert.match(html, /id="powershell-composer"/);
  assert.match(css, /\.powershell-panel\{display:flex;flex-direction:column/);
  assert.match(css, /\.powershell-history\{flex:1 1 auto;min-height:0;overflow-y:auto/);
  assert.match(css, /\.powershell-composer\{flex:0 0 auto/);
});

test("PowerShell cards are moved into the console in chronological order without cloning", () => {
  assert.match(source, /querySelectorAll\('\.protocol-task\[data-source-kind\^="powershell_"\]'\)/);
  assert.match(source, /for \(const card of visiblePowerShellCards\.reverse\(\)\) powershellHistoryNode\.append\(card\)/);
  assert.match(source, /Existing task cards \(including their review\/execute handlers\) are moved, not cloned/);
});

test("new command arrivals only auto-scroll when the reader was already at the bottom", () => {
  assert.match(source, /powerShellScrollWasAtBottom/);
  assert.match(source, /if \(powerShellScrollWasAtBottom\) powershellHistoryNode\.scrollTop = powershellHistoryNode\.scrollHeight/);
});

test("PowerShell composer edits the active queue item and uses the reviewed execution flow", () => {
  assert.match(html, /id="powershell-command-draft"/);
  assert.match(html, /id="execute-powershell-command"/);
  assert.match(source, /TASK_SCRIPT_UPDATE/);
  assert.match(source, /TASK_REVIEW/);
  assert.match(source, /TASK_EXECUTION_AUTHORIZE/);
  assert.match(source, /修改版本会单独保存并经过 Host 审核/);
});

test("PowerShell commands are persisted as an ordered queue and edited drafts use the Host review path", () => {
  const contract = fs.readFileSync(path.join(__dirname, "../extension/message-contract.js"), "utf8");
  const background = fs.readFileSync(path.join(__dirname, "../extension/background.js"), "utf8");
  assert.match(contract, /TASK_SCRIPT_UPDATE/);
  assert.match(background, /clea\.powershellCommandQueue/);
  assert.match(background, /TASK_SCRIPT_UPDATE/);
  assert.match(background, /original_script/);
  assert.match(source, /renderPowerShellQueue\(tasks\)/);
  assert.match(source, /TASK_SCRIPT_UPDATE/);
  assert.match(source, /TASK_REVIEW/);
  assert.match(source, /TASK_EXECUTION_AUTHORIZE/);
  assert.match(html, /id="execute-powershell-command"/);
  assert.match(html, /id="skip-powershell-command"/);
  assert.match(source, /执行成功；正在加载下一条命令/);
  assert.match(source, /执行失败（Host 已确认并记录）；正在加载下一条命令/);
});

test("queue skip does not cancel the entire PowerShell task-group session", () => {
  const review = fs.readFileSync(path.join(__dirname, "../extension/task-review-handler.js"), "utf8");
  assert.match(review, /\["approve", "reject", "skip"\]/);
  assert.match(review, /rejectCancelsGroup = decision === "reject"/);
  assert.match(review, /skippedFinalBlock = decision === "skip"/);
  assert.match(review, /rejectCancelsGroup \|\| skippedFinalBlock/);
  assert.match(source, /decision: "skip"/);
  assert.match(source, /队列跳过 · 未执行/);
});


test("PowerShell queue advances after both successful and failed execution outcomes", () => {
  const handler = fs.readFileSync(
    path.join(__dirname, "../extension/task-execution-authorization-handler.js"), "utf8"
  );
  assert.match(handler, /\["completed", "failed", "timed_out"\]\.includes\(execution\.result\.status\)/);
  assert.match(handler, /host_execution_result: executionResult/);
  assert.match(handler, /execution_outcome: executionResult\.status === "completed"/);
  assert.match(handler, /\["failed", "timed_out"\]\.includes\(executionResult\.status\)/);
  assert.match(handler, /Keep a task-group session alive after an individual command failure/);
  assert.match(source, /const executionResult = executionResponse\?\.execution_result/);
  assert.match(source, /executionResult\.status === "completed"/);
  assert.match(source, /执行失败（Host 已确认并记录）；正在加载下一条命令/);
});


test("PowerShell sidebar uses compact vertical spacing without removing editor room", () => {
  assert.match(css, /body\{padding:8px\}/);
  assert.match(css, /\.powershell-composer\{gap:5px;padding:7px 9px\}/);
  assert.match(css, /#powershell-command-draft\{min-height:76px;max-height:160px/);
  assert.match(css, /\.powershell-history\{padding:5px 9px;line-height:1\.35\}/);
});


test("PowerShell editor shows a path prompt and terminal-like collapsible command/result rows", () => {
  assert.match(html, /id="powershell-path-prompt">当前路径：&gt;/);
  assert.doesNotMatch(html, /当前命令草稿（可编辑）/);
  assert.match(source, /compactMiddlePath/);
  assert.match(source, /powershell-command-number/);
  assert.match(source, /powershell-command-details/);
  assert.match(source, /powershell-result-details/);
  assert.match(css, /text-overflow:ellipsis;white-space:nowrap/);
});

test("PowerShell console path falls back to the configured version-panel working directory", () => {
  assert.match(source, /let configuredPowerShellWorkingDirectory = DEFAULT_POWERSHELL_WORKING_DIRECTORY/);
  assert.match(source, /configuredPowerShellWorkingDirectory = isValidWindowsWorkingDirectory\(configured\)/);
  assert.match(source, /configuredPowerShellWorkingDirectory = value/);
  assert.match(source, /current\?\.workingDirectory \|\|\s*configuredPowerShellWorkingDirectory/);
});
