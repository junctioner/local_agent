import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(new URL("../sidebar/conversation-navigation.js", import.meta.url), "utf8");
const sandbox = { globalThis: {} };
vm.runInNewContext(source, sandbox);
const buildDraft = sandbox.globalThis.CLEA_BUILD_CONVERSATION_NAVIGATION_DRAFT;

function record(role, text, capturedAt, conversationId = "conversation-1") {
  return {
    role,
    captured_at: capturedAt,
    conversation_id: conversationId,
    content: [{ type: "text", text }]
  };
}

test("navigation draft includes bounded context from the active conversation", () => {
  const draft = buildDraft([
    record("user", "实现底部按钮", "2026-12-24T01:00:00Z"),
    record("assistant", "复用草稿插入机制", "2026-12-24T01:01:00Z"),
    record("user", "继续", "2026-12-24T01:02:00Z")
  ], "next");
  assert.match(draft, /下一项具体工作/);
  assert.match(draft, /实现底部按钮/);
  assert.match(draft, /复用草稿插入机制/);
});

test("navigation draft never mixes different conversations", () => {
  const draft = buildDraft([
    record("user", "旧对话内容", "2026-12-24T01:00:00Z", "old"),
    record("user", "当前对话内容", "2026-12-24T01:01:00Z", "current")
  ], "continue");
  assert.match(draft, /当前对话内容/);
  assert.doesNotMatch(draft, /旧对话内容/);
});

test("navigation draft fails closed without a conversation identity or usable content", () => {
  assert.equal(buildDraft([record("user", "无会话 ID", "2026-12-24T01:00:00Z", null)], "next"), null);
  assert.equal(buildDraft([], "continue"), null);
  assert.equal(buildDraft([record("user", "文本", "2026-12-24T01:00:00Z")], "unknown"), null);
});

test("continue and next use distinct instructions", () => {
  const records = [record("user", "请继续处理", "2026-12-24T01:00:00Z")];
  assert.match(buildDraft(records, "continue"), /沿着以上当前对话正在进行的任务继续工作/);
  assert.match(buildDraft(records, "next"), /判断已经完成的事项和仍未完成的事项/);
});

test("navigation draft follows the active ChatGPT tab rather than the most recently captured tab", () => {
  const draft = buildDraft([
    record("user", "最近采集的其他标签页", "2026-12-24T01:02:00Z", "other"),
    record("user", "当前活动标签页", "2026-12-24T01:01:00Z", "active")
  ], "next", "active");
  assert.match(draft, /当前活动标签页/);
  assert.doesNotMatch(draft, /最近采集的其他标签页/);
});

test("sidebar navigation buttons exist before sidebar.js registers their click handlers", () => {
  const html = readFileSync(new URL("../sidebar/sidebar.html", import.meta.url), "utf8");
  assert.ok(html.indexOf('id="navigation-next"') < html.indexOf('src="sidebar.js"'));
  assert.ok(html.indexOf('id="navigation-continue"') < html.indexOf('src="sidebar.js"'));
});

test("navigation submits the exact button label through the shared composer route", () => {
  const sidebar = readFileSync(new URL("../sidebar/sidebar.js", import.meta.url), "utf8");
  const navigationHandler = sidebar.slice(sidebar.indexOf("async function runConversationNavigation"));
  assert.match(navigationHandler, /browser\\.runtime\\.sendMessage\\(messageContract\\.request\\(/);
  assert.match(navigationHandler, /mode === "next" \\? "下一步" : "继续"/);
  assert.match(navigationHandler, /append: false, submit: true/);
  assert.match(navigationHandler, /response\\.data\\?\\.sent !== true/);
  assert.doesNotMatch(navigationHandler, /CLEA_BUILD_CONVERSATION_NAVIGATION_DRAFT/);
});


test("composer insertion failures expose their concrete diagnostic code", () => {
  const content = readFileSync(new URL("../content/content.js", import.meta.url), "utf8");
  const sidebar = readFileSync(new URL("../sidebar/sidebar.js", import.meta.url), "utf8");
  assert.ok(content.includes('草稿未能写入输入框（${result.code}）；未发送消息'));
  assert.ok(sidebar.includes('草稿未能写入输入框（${code}）；未发送消息'));
});

test("background composer fill honors the originating tab id for navigation drafts", () => {
  const background = readFileSync(new URL("../extension/background.js", import.meta.url), "utf8");
  const handler = background.slice(
    background.indexOf('if (message.type === contract.TYPES.COMPOSER_FILL)'),
    background.indexOf('if (message.type === contract.TYPES.DRAFT_PREPARE)')
  );
  assert.match(handler, /message\.payload\?\.tab_id/);
  assert.match(handler, /browser\.tabs\.get\(requestedTabId\)/);
  assert.match(handler, /browser\.tabs\.sendMessage\(tab\.id/);
  assert.match(handler, /const append = message\\.payload\\?\\.append !== false/);
  assert.match(handler, /const submit = message\\.payload\\?\\.submit === true/);
});
