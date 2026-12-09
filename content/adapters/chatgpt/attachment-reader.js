(() => {
  const MAX_NAME_LENGTH = 260;
  const FILE_SELECTORS = [
    '[data-testid*="file-attachment" i]',
    '[data-testid*="attachment" i]',
    '[data-testid*="file-chip" i]',
    '[data-file-name]',
    '[data-attachment-id]',
    'a[download]'
  ].join(",");

  function textOf(node) {
    return (node?.innerText || node?.textContent || "").trim();
  }

  function safeUrl(value) {
    if (!value) return null;
    try {
      const url = new URL(value, location.href);
      return ["http:", "https:", "blob:"].includes(url.protocol) ? url.href : null;
    } catch {
      return null;
    }
  }

  function numberOf(value) {
    if (value == null || value === "") return null;
    const normalized = String(value).replace(/[,\s]/g, "");
    if (!/^\d+(?:\.\d+)?$/.test(normalized)) return null;
    const number = Number(normalized);
    return Number.isFinite(number) ? number : null;
  }

  function candidateName(node, link) {
    const raw = node.getAttribute("data-file-name") ||
      node.getAttribute("download") ||
      link?.getAttribute("download") ||
      node.getAttribute("aria-label") ||
      link?.getAttribute("aria-label") ||
      textOf(node);
    return (raw || "").replace(/\s+/g, " ").trim().slice(0, MAX_NAME_LENGTH);
  }

  function readAttachment(node) {
    const link = node.matches("a[href]") ? node : node.querySelector("a[href], a[download]");
    const url = safeUrl(link?.href || node.getAttribute("data-url") ||
      node.getAttribute("data-download-url"));
    const name = candidateName(node, link);
    if (!name && !url) return null;

    const mimeType = node.getAttribute("data-mime-type") ||
      node.getAttribute("data-content-type") ||
      node.getAttribute("type") ||
      link?.getAttribute("type") || null;
    const size = numberOf(node.getAttribute("data-file-size") ||
      node.getAttribute("data-size") || node.getAttribute("data-bytes"));

    return {
      type: "file",
      name: name || null,
      url,
      mime_type: mimeType,
      size_bytes: size,
      attachment_id: node.getAttribute("data-attachment-id") ||
        node.getAttribute("data-file-id") || null,
      acquisition_status: "metadata_only",
      acquisition_method: "dom"
    };
  }

  function collectAttachments(root) {
    const found = new Map();
    for (const node of root.querySelectorAll(FILE_SELECTORS)) {
      const item = readAttachment(node);
      if (!item) continue;
      const key = [item.attachment_id || "", item.url || "", item.name || ""].join("|");
      if (!found.has(key)) found.set(key, item);
    }
    return [...found.values()];
  }

  globalThis.CLEA_READ_ATTACHMENTS = collectAttachments;
})();
