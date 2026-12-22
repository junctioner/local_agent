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
  assert.match(source, /for \(const card of powerShellCards\.reverse\(\)\) powershellHistoryNode\.append\(card\)/);
  assert.match(source, /Existing task cards \(including their review\/execute handlers\) are moved, not cloned/);
});

test("new command arrivals only auto-scroll when the reader was already at the bottom", () => {
  assert.match(source, /powerShellScrollWasAtBottom/);
  assert.match(source, /if \(powerShellScrollWasAtBottom\) powershellHistoryNode\.scrollTop = powershellHistoryNode\.scrollHeight/);
});

test("composer copies a draft and does not add a direct execution message path", () => {
  assert.match(source, /await copyText\(command\)/);
  assert.match(html, /复制草稿不会执行命令/);
  const composerStart = source.indexOf("powershellComposer?.addEventListener");
  const composerEnd = source.indexOf("const clearResponsesButton", composerStart);
  assert.ok(composerStart >= 0 && composerEnd > composerStart);
  assert.doesNotMatch(source.slice(composerStart, composerEnd), /TASK_EXECUTION_AUTHORIZE|TASK_REVIEW/);
});
