const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const source = fs.readFileSync(path.join(__dirname, "../sidebar/sidebar.js"), "utf8");

test("pending PowerShell candidates expose direct execute and decline actions", () => {
  assert.match(source, /executeButton\.textContent = executionResult \? "PowerShell 已执行" : "执行 PowerShell"/);
  assert.match(source, /declineButton\.textContent = "不执行"/);
  assert.doesNotMatch(source, /审核通过（不执行）/);
  assert.doesNotMatch(source, /拒绝候选/);
});

test("direct execution persists per-block Host review before requesting execution authorization", () => {
  const reviewIndex = source.indexOf('await sendTaskReview("approve")');
  const authorizeIndex = source.indexOf("messageContract.TYPES.TASK_EXECUTION_AUTHORIZE", reviewIndex);
  assert.ok(reviewIndex >= 0, "direct action must persist the Host review receipt");
  assert.ok(authorizeIndex > reviewIndex, "execution authorization must follow Host review persistence");
  assert.match(source, /await sendTaskReview\("reject"\)/);
});

test("unsupported PowerShell attachments cannot be executed from the sidebar", () => {
  assert.match(source, /文件附件暂不支持执行/);
  assert.match(source, /executeButton\.disabled = true/);
});
