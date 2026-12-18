(() => {
  const EXCLUDED = new Set(["BUTTON", "SCRIPT", "STYLE", "SVG", "NOSCRIPT"]);
  const BLOCK_TAGS = new Set(["ADDRESS", "ARTICLE", "BLOCKQUOTE", "DD", "DIV", "DT", "FIGCAPTION", "H1", "H2", "H3", "H4", "H5", "H6", "LI", "P", "SECTION"]);
  const attr = (node, name) => node?.getAttribute?.(name) ?? null;
  const nodeText = node => {
    if (!node) return "";
    if (node.nodeType === 3) return node.nodeValue || "";
    if (node.nodeType !== 1 || EXCLUDED.has(node.tagName || "") ||
        attr(node, "aria-hidden") === "true" ||
        attr(node, "data-markdown-copy") === "exclude") return "";
    return [...(node.childNodes || [])].map(nodeText).join("");
  };
  const visibleText = node => nodeText(node).replace(/[\t\f\v ]+/g, " ").trim();
  const codeText = node => nodeText(node).replace(/\r\n?/g, "\n");
  function languageOf(pre, code) {
    for (let node = code || pre; node; node = node.parentElement) {
      const declared = attr(node, "data-language");
      if (declared) return declared.trim().toLowerCase();
      const match = (node.className || "").match(/(?:^|\s)language-([A-Za-z0-9_+-]+)/);
      if (match) return match[1].toLowerCase();
    }
    return null;
  }
  function writingMarker(node) {
    for (const name of ["data-block-type", "data-kind", "data-type", "data-testid"]) {
      const value = (attr(node, name) || "").toLowerCase().replace(/_/g, "-");
      if (/(^|[\s-])(writing-block|writingblock|document-block|documentblock)([\s-]|$)/.test(value)) {
        return { attribute: name, value };
      }
    }
    return null;
  }
  function writingBlockText(root) {
    let output = "";
    function visit(node) {
      if (!node) return;
      if (node.nodeType === 3) { output += node.nodeValue || ""; return; }
      if (node.nodeType !== 1 || EXCLUDED.has(node.tagName || "") ||
          attr(node, "aria-hidden") === "true" ||
          attr(node, "data-markdown-copy") === "exclude") return;
      const isBlock = BLOCK_TAGS.has(node.tagName || "");
      if (isBlock && output && !/\\n$/.test(output)) output += "\\n";
      for (const child of node.childNodes || []) visit(child);
      if (isBlock && output && !/\\n$/.test(output)) output += "\\n";
    }
    visit(root);
    return output.trim();
  }
  function extract(root) {
    const blocks = [];
    let textBuffer = "";
    const flushText = () => {
      const text = textBuffer.replace(/\r\n?/g, "\n").trim();
      textBuffer = "";
      if (text) blocks.push({
        block_id: "dom:" + blocks.length,
        type: "text",
        text,
        source: { tag_name: "TEXT", marker: null }
      });
    };
    const push = (type, data, node, marker = null) => {
      blocks.push({
        block_id: "dom:" + blocks.length,
        type,
        ...data,
        source: {
          tag_name: node?.tagName || "UNKNOWN",
          marker
        }
      });
    };
    function visit(node) {
      if (!node) return;
      if (node.nodeType === 3) { textBuffer += node.nodeValue || ""; return; }
      if (node.nodeType !== 1) {
        for (const child of node.childNodes || []) visit(child);
        return;
      }
      const tag = node.tagName || "";
      if (EXCLUDED.has(tag) || attr(node, "aria-hidden") === "true" ||
          attr(node, "data-markdown-copy") === "exclude") return;

      const marker = writingMarker(node);
      if (marker) {
        flushText();
        push("writing_block", { text: writingBlockText(node) }, node, marker);
        return;
      }
      if (tag === "PRE") {
        flushText();
        const code = node.querySelector?.("code") || node;
        const text = codeText(code);
        if (text.trim()) push("code", { language: languageOf(node, code), text }, node);
        return;
      }
      const testId = (attr(node, "data-testid") || "").toLowerCase();
      if (attr(node, "data-file-name") || attr(node, "data-attachment-id") ||
          attr(node, "data-file-id") || /attachment|file-chip/.test(testId) ||
          (tag === "A" && attr(node, "download") !== null)) {
        flushText();
        const link = tag === "A" ? node : node.querySelector?.("a[href],a[download]");
        const size = attr(node, "data-file-size") || attr(node, "data-size") || attr(node, "data-bytes");
        const normalized = size == null ? "" : String(size).replace(/[,\s]/g, "");
        push("file", {
          name: attr(node, "data-file-name") || attr(node, "download") || attr(link, "download") || visibleText(node) || null,
          url: link?.href || attr(node, "data-url") || attr(node, "data-download-url") || null,
          mime_type: attr(node, "data-mime-type") || attr(node, "data-content-type") || attr(node, "type") || attr(link, "type") || null,
          size_bytes: /^\d+(?:\.\d+)?$/.test(normalized) ? Number(normalized) : null,
          attachment_id: attr(node, "data-attachment-id") || attr(node, "data-file-id") || null,
          acquisition_status: "metadata_only"
        }, node);
        return;
      }
      if (tag === "TABLE") {
        flushText();
        const rows = [...(node.querySelectorAll?.("tr") || [])].map(row =>
          [...(row.querySelectorAll?.("th,td") || [])].map(cell => visibleText(cell))
        );
        if (rows.length) push("table", { rows }, node);
        return;
      }
      if (tag === "IMG") {
        flushText();
        push("image", { alt: attr(node, "alt") || "", source: node.currentSrc || node.src || null }, node);
        return;
      }
      if (tag === "A" && node.href && /^https?:/i.test(node.href)) {
        flushText();
        push("link", { url: node.href, label: visibleText(node) || node.href }, node);
        return;
      }
      if (BLOCK_TAGS.has(tag) && textBuffer && !/\n$/.test(textBuffer)) textBuffer += "\n";
      for (const child of node.childNodes || []) visit(child);
      if (BLOCK_TAGS.has(tag) && textBuffer && !/\n$/.test(textBuffer)) textBuffer += "\n";
    }
    for (const child of root?.childNodes || []) visit(child);
    flushText();
    return { schema_version: 1, blocks };
  }
  globalThis.CLEA_EXTRACT_TARGET_BLOCKS = extract;
})();
