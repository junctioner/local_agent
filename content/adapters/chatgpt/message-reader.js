(() => {
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;

  function roleOf(element) {
    const role = element.getAttribute("data-message-author-role");
    return ["user", "assistant", "system"].includes(role) ? role : "unknown";
  }

  function textOf(element) {
    return (element.innerText || element.textContent || "").trim();
  }

  function collectContent(root) {
    const content = [];
    for (const pre of root.querySelectorAll("pre")) {
      const code = pre.querySelector("code");
      const language = (code?.className || "").match(/language-([\w+-]+)/)?.[1] || null;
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
      if (name) content.push({ type: "file", name: name.slice(0, 260), url: node.href || null, mime_type: null, acquisition_status: "metadata_only" });
    }

    for (const table of root.querySelectorAll("table")) {
      const rows = [...table.querySelectorAll("tr")].map((row) =>
        [...row.querySelectorAll("th,td")].map((cell) => textOf(cell))
      );
      if (rows.length) content.push({ type: "table", rows });
    }

    const clone = root.cloneNode(true);
    clone.querySelectorAll("pre, a, img, table, button, svg").forEach((node) => node.remove());
    const plainText = textOf(clone);
    if (plainText) content.unshift({ type: "text", text: plainText });
    return content;
  }

  function readMessage(element) {
    const role = roleOf(element);
    const content = collectContent(element);
    const serialized = JSON.stringify(content);
    let hash = 2166136261;
    for (let i = 0; i < serialized.length; i++) {
      hash ^= serialized.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }

    const explicitId = element.getAttribute("data-message-id") || element.id || null;
    const allMessages = [...document.querySelectorAll(SELECTORS.message)];
    const index = allMessages.indexOf(element);
    const fallbackId = location.pathname + ":" + role + ":" + index;
    const responseId = role + ":" + (explicitId || fallbackId);
    const lastAssistant = [...allMessages].reverse().find((item) => roleOf(item) === "assistant");
    const isGenerating = role === "assistant" &&
      element === lastAssistant &&
      SELECTORS.generatingIndicators.some((selector) => document.querySelector(selector));

    return {
      response_id: responseId,
      conversation_id: null,
      message_id: explicitId,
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
