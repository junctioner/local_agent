(() => {
  const MAX_MESSAGES = 12;
  const MAX_MESSAGE_CHARS = 4200;
  const MAX_CONTEXT_CHARS = 18000;

  function textFromRecord(record) {
    const parts = [];
    for (const item of Array.isArray(record?.content) ? record.content : []) {
      if (!item || typeof item !== "object") continue;
      if (["text", "code", "writing_block"].includes(item.type) && typeof item.text === "string") {
        parts.push(item.text);
      } else if (item.type === "table" && Array.isArray(item.rows)) {
        parts.push("[表格]\n" + item.rows.map(row =>
          Array.isArray(row) ? row.map(cell => String(cell ?? "")).join(" | ") : ""
        ).join("\n"));
      } else if (item.type === "link" && typeof item.url === "string") {
        parts.push("[链接] " + String(item.label || item.url) + "\n" + item.url);
      } else if (item.type === "image") {
        parts.push("[图片] " + String(item.alt || "图片内容未提取"));
      } else if (item.type === "file") {
        parts.push("[附件] " + String(item.name || "未命名附件"));
      }
    }
    return parts.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  }

  function buildConversationNavigationDraft(records, mode, activeConversationId = null) {
    if (!["next", "continue"].includes(mode) || !Array.isArray(records) || !records.length) return null;
    const ordered = records
      .filter(record => record && ["user", "assistant"].includes(record.role))
      .sort((a, b) => String(a.captured_at || "").localeCompare(String(b.captured_at || "")));
    const latest = ordered[ordered.length - 1];
    const conversationId = typeof activeConversationId === "string" && activeConversationId
      ? activeConversationId
      : latest?.conversation_id;
    if (typeof conversationId !== "string" || !conversationId) return null;

    const conversation = ordered.filter(record =>
      record.conversation_id === conversationId
    ).slice(-MAX_MESSAGES);
    const messages = conversation.map(record => ({
      role: record.role,
      text: textFromRecord(record).slice(-MAX_MESSAGE_CHARS),
      capturedAt: record.captured_at || ""
    })).filter(message => message.text);
    if (!messages.length) return null;

    let context = "";
    for (const message of messages) {
      const entry = (message.role === "user" ? "用户" : "ChatGPT") +
        (message.capturedAt ? "（" + message.capturedAt + "）" : "") +
        "：\n" + message.text;
      const remaining = MAX_CONTEXT_CHARS - context.length;
      if (remaining <= 0) break;
      context += (context ? "\n\n---\n\n" : "") + entry.slice(0, remaining);
    }
    if (!context.trim()) return null;

    const instruction = mode === "next"
      ? "请根据以上当前对话，判断已经完成的事项和仍未完成的事项，提出并直接推进最合理的下一项具体工作。不要重复已经完成的步骤；遵守用户明确提出的约束和决定。如果缺少推进所必需的信息，只提出一个最关键的问题。"
      : "请沿着以上当前对话正在进行的任务继续工作。保留用户明确确认的设计、约束和进度，不要重新规划路线，不要重复已经完成的内容，直接推进当前尚未完成的事项。若当前任务已经完成，再说明紧接着最合理的后续动作。";

    return [
      instruction,
      "",
      "以下是 CLEA 从当前 ChatGPT 对话中捕获的最近上下文，仅用于理解对话进度：",
      "",
      context,
      "",
      "请以当前对话中的用户目标和明确约束为准。"
    ].join("\n");
  }

  globalThis.CLEA_BUILD_CONVERSATION_NAVIGATION_DRAFT = buildConversationNavigationDraft;
})();
