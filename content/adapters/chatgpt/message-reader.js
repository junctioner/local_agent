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
    const codeNodes = [...root.querySelectorAll("pre")];
    const codeSet = new Set(codeNodes);
    for (const pre of codeNodes) {
      const code = pre.querySelector("code");
      const className = code?.className || "";
      const language = className.match(/language-([\w+-]+)/)?.[1] || null;
      const text = textOf(code || pre);
      if (text) content.push({ type: "code", language, text });
    }

    const anchors = [...root.querySelectorAll("a[href]")];
    for (const anchor of anchors) {
      const url = anchor.href;
      if (url && /^https?:/i.test(url)) {
        content.push({ type: "link", url, label: textOf(anchor) || url });
      }
    }

    const images = [...root.querySelectorAll("img")];
    for (const img of images) {
      content.push({ type: "image", alt: img.alt || "", source: img.currentSrc || img.src || null });
    }

    const fileNodes = [...root.querySelectorAll('[data-testid*="file"], a[download], [data-file-name]')];
    for (const node of fileNodes) {
      const name = node.getAttribute("data-file-name") || node.getAttribute("download") || textOf(node);
      if (name) content.push({ type: "file", name: name.slice(0, 260), url: node.href || null, mime_type: null, acquisition_status: "metadata_only" });
    }

    const tables = [...root.querySelectorAll("table")];
    for (const table of tables) {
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
    const stable = element.getAttribute("data-message-id") || element.id || "";
    const responseId = stable ? role + ":" + stable : role + ":" + (hash >>> 0).toString(16);
    const stopVisible = SELECTORS.generatingIndicators.some((selector) => document.querySelector(selector));
    return {
      response_id: responseId,
      conversation_id: null,
      message_id: stable || null,
      role,
      status: stopVisible && role === "assistant" ? "streaming" : "completed",
      captured_at: new Date().toISOString(),
      content,
      content_hash: (hash >>> 0).toString(16),
      source_url: location.href
    };
  }

  globalThis.CLEA_READ_MESSAGE = readMessage;
})();
