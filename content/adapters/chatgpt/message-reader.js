(() => {
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;
  const fallbackIds = new WeakMap();
  let fallbackSequence = 0;
  const BLOCK_TAGS = new Set([
    "ADDRESS", "ARTICLE", "BLOCKQUOTE", "DD", "DIV", "DL", "DT", "FIELDSET",
    "FIGCAPTION", "FIGURE", "FOOTER", "FORM", "H1", "H2", "H3", "H4", "H5",
    "H6", "HEADER", "HR", "LI", "MAIN", "OL", "P", "SECTION", "UL"
  ]);
  const EXCLUDED_TAGS = new Set(["BUTTON", "SCRIPT", "STYLE", "SVG", "NOSCRIPT"]);

  function roleOf(element) {
    if (element.matches(SELECTORS.userMessage)) return "user";
    if (element.matches(SELECTORS.assistantMessage)) return "assistant";
    return "unknown";
  }
  function fallbackId(element, role) {
    if (!fallbackIds.has(element)) fallbackIds.set(element, "session-" + role + "-" + (++fallbackSequence));
    return fallbackIds.get(element);
  }
  function messageIdOf(element, role) {
    if (role === "user") {
      const acceptedId = element.getAttribute("data-accepted-prompt-id");
      const searchIds = element.getAttribute("data-chatgpt-search-message-ids");
      const unitKeyId = (element.getAttribute("data-chatgpt-search-unit-key") || "").split(":")[0];
      return acceptedId || searchIds || unitKeyId || fallbackId(element, role);
    }
    if (role === "assistant") return element.getAttribute("data-dil-message-id") || fallbackId(element, role);
    return fallbackId(element, role);
  }
  function attr(element, name) { return element?.getAttribute?.(name) || null; }
  function nodeText(node) {
    if (!node) return "";
    if (node.nodeType === 3) return node.nodeValue || "";
    return [...(node.childNodes || [])].map(nodeText).join("");
  }
  function visibleText(node) { return nodeText(node).replace(/[\t\f\v ]+/g, " ").trim(); }
  function languageOf(pre, code) {
    for (let node = code || pre; node; node = node.parentElement) {
      const declared = attr(node, "data-language");
      if (declared) return declared.trim().toLowerCase();
      const match = (node.className || "").match(/(?:^|\s)language-([A-Za-z0-9_+-]+)/);
      if (match) return match[1].toLowerCase();
    }
    return null;
  }
  function isExcluded(element) {
    const tag = element.tagName || "";
    return EXCLUDED_TAGS.has(tag) ||
      attr(element, "aria-hidden") === "true" ||
      attr(element, "data-markdown-copy") === "exclude" ||
      Boolean(element.closest?.('[data-markdown-copy="exclude"], [data-testid*="toolbar"]'));
  }
  function numberOf(value) {
    if (value == null || value === "") return null;
    const normalized = String(value).replace(/[,\s]/g, "");
    if (!/^\d+(?:\.\d+)?$/.test(normalized)) return null;
    const number = Number(normalized);
    return Number.isFinite(number) ? number : null;
  }
  function collectContent(root) {
    const content = [];
    let textBuffer = "";
    function flushText() {
      const text = textBuffer.replace(/\r\n?/g, "\n").trim();
      textBuffer = "";
      if (!text) return;
      const previous = content[content.length - 1];
      if (previous?.type === "text") previous.text += "\n" + text;
      else content.push({ type: "text", text });
    }
    function boundary() { if (textBuffer && !/\n$/.test(textBuffer)) textBuffer += "\n"; }
    function visit(node) {
      if (!node) return;
      if (node.nodeType === 3) { textBuffer += node.nodeValue || ""; return; }
      if (node.nodeType !== 1) {
        for (const child of node.childNodes || []) visit(child);
        return;
      }
      const tag = node.tagName || "";
      if (isExcluded(node)) return;

      const testId = (attr(node, "data-testid") || "").toLowerCase();
      const isAttachment = attr(node, "data-file-name") || attr(node, "data-attachment-id") ||
        attr(node, "data-file-id") || /attachment|file-chip/.test(testId) ||
        (tag === "A" && attr(node, "download") !== null);
      if (isAttachment) {
        flushText();
        const link = tag === "A" ? node : node.querySelector?.("a[href],a[download]");
        content.push({
          type: "file",
          name: attr(node, "data-file-name") || attr(node, "download") || attr(link, "download") || visibleText(node) || null,
          url: link?.href || attr(node, "data-url") || attr(node, "data-download-url") || null,
          mime_type: attr(node, "data-mime-type") || attr(node, "data-content-type") ||
            attr(node, "type") || attr(link, "type") || null,
          size_bytes: numberOf(attr(node, "data-file-size") || attr(node, "data-size") || attr(node, "data-bytes")),
          attachment_id: attr(node, "data-attachment-id") || attr(node, "data-file-id") || null,
          acquisition_status: "metadata_only",
          acquisition_method: "dom"
        });
        boundary();
        return;
      }
      if (tag === "PRE") {
        flushText();
        const code = node.querySelector?.("code") || node;
        const text = visibleText(code);
        if (text) content.push({ type: "code", language: languageOf(node, code), text });
        boundary();
        return;
      }
      if (tag === "TABLE") {
        flushText();
        const rows = [...(node.querySelectorAll?.("tr") || [])].map(row =>
          [...(row.querySelectorAll?.("th,td") || [])].map(cell => visibleText(cell))
        );
        if (rows.length) content.push({ type: "table", rows });
        boundary();
        return;
      }
      if (tag === "IMG") {
        flushText();
        content.push({ type: "image", alt: attr(node, "alt") || "", source: node.currentSrc || node.src || null });
        boundary();
        return;
      }
      if (tag === "A" && node.href && /^https?:/i.test(node.href)) {
        flushText();
        content.push({ type: "link", url: node.href, label: visibleText(node) || node.href });
        boundary();
        return;
      }
      if (BLOCK_TAGS.has(tag)) boundary();
      for (const child of node.childNodes || []) visit(child);
      if (BLOCK_TAGS.has(tag)) boundary();
    }
    for (const child of root.childNodes || []) visit(child);
    flushText();
    return content;
  }
  function readMessage(element) {
    const role = roleOf(element);
    if (role === "unknown") return null;
    const messageId = messageIdOf(element, role);
    const responseId = role + ":" + messageId;
    const content = collectContent(element);
    const serialized = JSON.stringify(content);
    let hash = 2166136261;
    for (let i = 0; i < serialized.length; i++) {
      hash ^= serialized.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    const lastAssistant = [...document.querySelectorAll(SELECTORS.assistantMessage)].at(-1);
    const isGenerating = role === "assistant" && element === lastAssistant &&
      SELECTORS.generatingIndicators.some(selector => document.querySelector(selector));
    const pathParts = location.pathname.split("/");
    const conversationIndex = pathParts.indexOf("c");
    const conversationId = conversationIndex >= 0 ? pathParts[conversationIndex + 1] || null : null;
    return {
      response_id: responseId, conversation_id: conversationId, message_id: messageId, role,
      status: isGenerating ? "streaming" : "observed",
      completion_status: role !== "assistant" ? "not_applicable" : isGenerating ? "streaming" : "unconfirmed",
      captured_at: new Date().toISOString(),
      content, content_hash: (hash >>> 0).toString(16), source_url: location.href
    };
  }
  globalThis.CLEA_READ_MESSAGE = readMessage;
})();