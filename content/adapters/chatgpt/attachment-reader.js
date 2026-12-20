(() => {
  const MAX_NAME_LENGTH = 260;
  const MAX_DIAGNOSTIC_ITEMS = 20;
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

  function parsedUrl(value) {
    if (!value) return null;
    try { return new URL(value, location.href); } catch { return null; }
  }

  function safeUrl(value) {
    const url = parsedUrl(value);
    return url && ["http:", "https:", "blob:"].includes(url.protocol) ? url.href : null;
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
    const found = [];
    const identities = new Set();
    for (const node of root.querySelectorAll(FILE_SELECTORS)) {
      const item = readAttachment(node);
      if (!item) continue;
      const keys = [
        item.attachment_id ? "id:" + item.attachment_id : null,
        item.url ? "url:" + item.url : null,
        item.name ? "name:" + item.name : null
      ].filter(Boolean);
      if (keys.some(key => identities.has(key))) continue;
      found.push(item);
      for (const key of keys) identities.add(key);
    }
    return found;
  }

  function fileNameHint(value) {
    const match = String(value || "").match(/[A-Za-z0-9 _.-]+\.ps1\b/i);
    return match ? match[0].trim().slice(0, MAX_NAME_LENGTH) : null;
  }

  function classifyDiscovery(root) {
    const anchors = [...(root.querySelectorAll("a[href],a[download]") || [])];
    const elements = [...(root.querySelectorAll("*") || [])];
    const explicitMarkers = elements.filter(node => {
      const testId = String(node.getAttribute("data-testid") || "").toLowerCase();
      return Boolean(node.getAttribute("data-file-name") ||
        node.getAttribute("data-attachment-id") ||
        node.getAttribute("data-file-id") ||
        /file-attachment|attachment|file-chip/.test(testId));
    });
    const entries = [];
    for (const anchor of anchors.slice(0, MAX_DIAGNOSTIC_ITEMS)) {
      const rawHref = anchor.getAttribute("href") || anchor.href || "";
      const parsed = parsedUrl(rawHref);
      const download = anchor.getAttribute("download");
      const name = fileNameHint(download) || fileNameHint(anchor.getAttribute("aria-label")) ||
        fileNameHint(textOf(anchor)) || fileNameHint(parsed?.pathname);
      let classification = "ordinary_link";
      if (download !== null) classification = "download_anchor";
      else if (parsed?.protocol === "sandbox:") classification = "sandbox_anchor";
      else if (name) classification = "filename_link_without_download_marker";
      entries.push({
        tag: anchor.tagName || "A",
        classification,
        scheme: parsed?.protocol || "unknown",
        host: parsed?.host || null,
        path: parsed ? parsed.pathname.slice(0, 240) : null,
        download_attribute: download !== null,
        filename_hint: name
      });
    }

    const filenameOnly = elements.filter(node => {
      if (node.tagName === "A" || node.tagName === "PRE" || node.tagName === "CODE") return false;
      return Boolean(fileNameHint(textOf(node))) && !node.querySelector?.("a[href],a[download]");
    });
    const codeFilenameRefs = elements.filter(node =>
      node.tagName === "PRE" && Boolean(fileNameHint(textOf(node)))
    );

    return {
      schema_version: 1,
      anchor_count: anchors.length,
      explicit_file_marker_count: explicitMarkers.length,
      download_anchor_count: anchors.filter(node => node.getAttribute("download") !== null).length,
      sandbox_anchor_count: anchors.filter(node => parsedUrl(node.getAttribute("href") || node.href)?.protocol === "sandbox:").length,
      ordinary_http_link_count: anchors.filter(node => /^https?:$/i.test(parsedUrl(node.getAttribute("href") || node.href)?.protocol || "")).length,
      filename_text_only_count: filenameOnly.length,
      code_block_filename_reference_count: codeFilenameRefs.length,
      truncated: anchors.length > MAX_DIAGNOSTIC_ITEMS,
      anchors: entries
    };
  }

  globalThis.CLEA_READ_ATTACHMENTS = collectAttachments;
  globalThis.CLEA_DIAGNOSE_ATTACHMENTS = classifyDiscovery;
})();
