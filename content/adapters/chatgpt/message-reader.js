(() => {
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;
  const fallbackIds = new WeakMap();
  let fallbackSequence = 0;

  function roleOf(element) {
    if (element.matches(SELECTORS.userMessage)) return "user";
    if (element.matches(SELECTORS.assistantMessage)) return "assistant";
    return "unknown";
  }

  function textOf(element) {
    return (element.innerText || element.textContent || "").trim();
  }

  function fallbackId(element, role) {
    if (!fallbackIds.has(element)) {
      fallbackIds.set(element, "session-" + role + "-" + (++fallbackSequence));
    }
    return fallbackIds.get(element);
  }

  function messageIdOf(element, role) {
    if (role === "user") {
      const acceptedId = element.getAttribute("data-accepted-prompt-id");
      const searchIds = element.getAttribute("data-chatgpt-search-message-ids");
      const unitKeyId = (element.getAttribute("data-chatgpt-search-unit-key") || "").split(":")[0];
      return acceptedId || searchIds || unitKeyId || fallbackId(element, role);
    }
    if (role === "assistant") {
      return element.getAttribute("data-dil-message-id") || fallbackId(element, role);
    }
    return fallbackId(element, role);
  }

  function collectContent(root) {
    const content = [];

    for (const pre of root.querySelectorAll("pre")) {
      const code = pre.querySelector("code");
      const language = (code?.className || "").match(/language-([A-Za-z0-9_+-]+)/)?.[1] || null;
      const text = textOf(code || pre);
      if (text) content.push({ type: "code", language, text });
    }

    for (const anchor of root.querySelectorAll("a[href]")) {
      const url = anchor.href;
      if (url && /^https?:/i.test(url)) {
        content.push({ type: "link", url, label: textOf(anchor) || url });
      }
    }

    for (const img of root.querySelectorAll("img")) {
      content.push({ type: "image", alt: img.alt || "", source: img.currentSrc || img.src || null });
    }

    for (const node of root.querySelectorAll('[data-testid*="file"], a[download], [data-file-name]')) {
      const name = node.getAttribute("data-file-name") || node.getAttribute("download") || textOf(node);
      if (name) {
        content.push({
          type: "file",
          name: name.slice(0, 260),
          url: node.href || null,
          mime_type: null,
          acquisition_status: "metadata_only"
        });
      }
    }

    for (const table of root.querySelectorAll("table")) {
      const rows = [...table.querySelectorAll("tr")].map(row =>
        [...row.querySelectorAll("th,td")].map(cell => textOf(cell))
      );
      if (rows.length) content.push({ type: "table", rows });
    }

    const clone = root.cloneNode(true);
    clone.querySelectorAll('pre, a, img, table, button, svg, [aria-hidden="true"], h4.sr-only')
      .forEach(node => node.remove());
    const plainText = textOf(clone);
    if (plainText) content.unshift({ type: "text", text: plainText });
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
    const isGenerating = role === "assistant" &&
      element === lastAssistant &&
      SELECTORS.generatingIndicators.some(selector => document.querySelector(selector));
    const pathParts = location.pathname.split("/");
    const conversationIndex = pathParts.indexOf("c");
    const conversationId = conversationIndex >= 0 ? pathParts[conversationIndex + 1] || null : null;

    return {
      response_id: responseId,
      conversation_id: conversationId,
      message_id: messageId,
      role,
      status: isGenerating ? "streaming" : "observed",
      captured_at: new Date().toISOString(),
      content,
      content_hash: (hash >>> 0).toString(16),
      source_url: location.href
    };
  }

  globalThis.CLEA_READ_MESSAGE = readMessage;
})();
