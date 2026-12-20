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
  function attr(element, name) {
    const value = element?.getAttribute?.(name);
    return value == null ? null : value;
  }
  function nodeText(node) {
    if (!node) return "";
    if (node.nodeType === 3) return node.nodeValue || "";
    return [...(node.childNodes || [])].map(nodeText).join("");
  }
  function visibleText(node) { return nodeText(node).replace(/[\t\f\v ]+/g, " ").trim(); }
  function codeText(node) { return nodeText(node).replace(/\r\n?/g, "\n"); }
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
        const text = codeText(code);
        if (text.trim()) content.push({ type: "code", language: languageOf(node, code), text });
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

    // The dedicated attachment reader may recognize ChatGPT file cards that
    // are not represented by the generic content walker. Only merge explicit
    // .ps1 file records; ordinary links are never promoted to attachments.
    const attachmentReader = globalThis.CLEA_READ_ATTACHMENTS;
    if (typeof attachmentReader === "function") {
      try {
        const attachments = attachmentReader(root);
        if (Array.isArray(attachments)) {
          const identity = item => item.attachment_id
            ? "id:" + item.attachment_id
            : "url:" + (item.url || "") + "|name:" + (item.name || "");
          const known = new Set(content.filter(item => item?.type === "file").map(identity));
          for (const item of attachments) {
            if (item?.type !== "file" || !/\.ps1$/i.test(String(item.name || ""))) continue;
            if (!item.url && !item.attachment_id) continue;
            const key = identity(item);
            if (known.has(key)) continue;
            content.push({
              type: "file",
              name: item.name || null,
              url: item.url || null,
              mime_type: item.mime_type || null,
              size_bytes: Number.isFinite(item.size_bytes) ? item.size_bytes : null,
              attachment_id: item.attachment_id || null,
              acquisition_status: "metadata_only",
              acquisition_method: item.acquisition_method || "attachment_reader"
            });
            known.add(key);
          }
        }
      } catch (error) {
        console.warn?.("[CLEA][AttachmentReader] failed", {
          message: String(error?.message || error).slice(0, 240)
        });
      }
    }
    return content;
  }
  function diagnoseGenerationState() {
    const assistants = [...document.querySelectorAll(SELECTORS.assistantMessage)];
    const last = assistants[assistants.length - 1] || null;
    const attributeNames = ["data-testid", "data-state", "data-dil-response", "data-dil-message-id", "data-language", "data-block-type", "data-kind", "data-type", "data-status", "data-is-streaming", "aria-label", "aria-busy", "aria-live", "aria-expanded", "aria-haspopup", "aria-disabled", "data-tooltip-content", "role", "title", "type"];
    function summarize(element) {
      if (!element) return null;
      const attributes = {};
      for (const name of attributeNames) {
        const value = attr(element, name);
        if (value !== null) attributes[name] = value.slice(0, 160);
      }
      const className = typeof element.className === "string" ? element.className.slice(0, 240) : "";
      return { tag: element.tagName || "UNKNOWN", class_name: className, attributes, disabled: Boolean(element.disabled || attr(element, "disabled") !== null) };
    }
    const ancestors = [];
    let scope = last;
    for (let depth = 0; scope && depth < 8; depth++, scope = scope.parentElement) ancestors.push(summarize(scope));
    let controlScope = last;
    let controlScopeDepth = 0;
    let controls = [];
    for (let depth = 0; controlScope && depth < 8; depth++, controlScope = controlScope.parentElement) {
      const found = [...(controlScope.querySelectorAll?.("button,[role=button]") || [])].slice(0, 30);
      if (found.length) {
        controlScopeDepth = depth;
        controls = found.map(summarize);
        break;
      }
    }
    const indicators = (SELECTORS.generatingIndicators || []).map(selector => ({ selector, present: Boolean(document.querySelector(selector)) }));

    function controlInfo(control) {
      const label = (attr(control, "aria-label") || attr(control, "title") ||
        visibleText(control) || "").slice(0, 120);
      const normalized = label.toLowerCase();
      let action = "unknown";
      if (/copy.*writing|writing.*copy|复制.*写作块|写作块.*复制/i.test(normalized)) action = "copy_writing_block";
      else if (/open.*editor|editor.*open|打开编辑器/i.test(normalized)) action = "open_editor";
      else if (/copy.*code|code.*copy|复制代码/i.test(normalized)) action = "copy_code";
      else if (/wrap.*line|line.*wrap|自动换行|换行/i.test(normalized)) action = "toggle_line_wrap";
      return { ...summarize(control), label, action };
    }
    function chainToMessage(element, maxDepth = 5) {
      const chain = [];
      for (let node = element, depth = 0; node && node !== last && depth < maxDepth; node = node.parentElement, depth++) {
        chain.push(summarize(node));
      }
      return chain;
    }
    function controlsIn(scope, limit = 12) {
      return [...(scope?.querySelectorAll?.("button,[role=button]") || [])]
        .slice(0, limit).map(controlInfo);
    }
    const codeBlocks = [...(last?.querySelectorAll?.("pre") || [])].slice(0, 30).map((pre, index) => {
      const code = pre.querySelector?.("code") || pre;
      let toolbarScope = pre;
      let toolbarControls = [];
      for (let depth = 0; toolbarScope && depth < 5; depth++, toolbarScope = toolbarScope.parentElement) {
        toolbarControls = controlsIn(toolbarScope);
        if (toolbarControls.length) break;
      }
      return {
        block_index: index,
        language: languageOf(pre, code),
        code_character_count: codeText(code).length,
        pre: summarize(pre),
        code: code === pre ? null : summarize(code),
        ancestor_chain: chainToMessage(pre),
        toolbar_controls: toolbarControls
      };
    });
    const allControlElements = [...(last?.querySelectorAll?.("button,[role=button]") || [])].slice(0, 60);
    const allControls = allControlElements.map(controlInfo);
    const semanticCandidates = [...(last?.querySelectorAll?.("*") || [])].slice(0, 500)
      .filter(element => {
        const marker = [
          attr(element, "data-testid"), attr(element, "data-block-type"),
          attr(element, "data-kind"), attr(element, "data-type")
        ].filter(Boolean).join(" ").toLowerCase();
        return /writing|document|canvas|artifact|editor/.test(marker);
      })
      .slice(0, 30)
      .map(element => ({
        evidence: "semantic_attribute",
        element: summarize(element),
        ancestor_chain: chainToMessage(element),
        controls: controlsIn(element)
      }));
    const writingActions = allControlElements.map((element, index) => ({
      element,
      control: allControls[index]
    })).filter(item =>
      item.control.action === "copy_writing_block" || item.control.action === "open_editor"
    );
    const writingCandidates = [
      ...semanticCandidates,
      ...writingActions.map(item => ({
        evidence: "writing_block_action_control",
        action: item.control.action,
        control: item.control,
        region: item.element.parentElement ? summarize(item.element.parentElement) : null,
        ancestor_chain: chainToMessage(item.element)
      }))
    ];
    const contentBlocks = {
      diagnostic_version: 1,
      code_block_count: codeBlocks.length,
      code_blocks: codeBlocks,
      writing_block_candidate_count: writingCandidates.length,
      writing_block_candidates: writingCandidates,
      control_count: allControls.length,
      controls: allControls
    };
    return {
      diagnostic_version: 1,
      captured_at: new Date().toISOString(),
      assistant_message_count: assistants.length,
      last_assistant_message_id: last ? attr(last, "data-dil-message-id") : null,
      completion_status: last ? (indicators.some(item => item.present) ? "streaming" : "unconfirmed") : "no_assistant_message",
      generating_indicators: indicators,
      last_assistant: summarize(last),
      ancestor_chain: ancestors,
      nearby_controls: controls,
      nearby_controls_scope_depth: controls.length ? controlScopeDepth : null,
      content_blocks: contentBlocks
    };
  }

  globalThis.CLEA_DIAGNOSE_GENERATION_STATE = diagnoseGenerationState;

  function readMessage(element) {
    const role = roleOf(element);
    if (role === "unknown") return null;
    const messageId = messageIdOf(element, role);
    const responseId = role + ":" + messageId;
    const content = collectContent(element);
    let attachmentDiscovery = null;
    if (role === "assistant" && typeof globalThis.CLEA_DIAGNOSE_ATTACHMENTS === "function") {
      try {
        attachmentDiscovery = globalThis.CLEA_DIAGNOSE_ATTACHMENTS(element);
      } catch (error) {
        console.warn?.("[CLEA][AttachmentDiscovery] failed", {
          message: String(error?.message || error).slice(0, 240)
        });
      }
    }
    // 仅记录内容结构摘要，不输出响应正文，便于追踪 DOM 提取阶段的数据形态。
    if (role === "assistant") console.info("[CLEA][Trace][message-reader]", {
      response_id: responseId,
      content_count: content.length,
      segments: content.map((item, index) => ({
        index, type: item?.type,
        text_length: typeof item?.text === "string" ? item.text.length : null,
        starts_with_json: typeof item?.text === "string" ? item.text.trimStart().startsWith("{") : false
      }))
    });
    const targetBlockResult = globalThis.CLEA_EXTRACT_TARGET_BLOCKS?.(element) || {
      schema_version: 1,
      blocks: []
    };
    const targetBlocks = targetBlockResult.blocks;
    const serialized = JSON.stringify({ content, target_blocks: targetBlocks });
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
      content,
      attachment_discovery: attachmentDiscovery,
      target_blocks_schema_version: targetBlockResult.schema_version,
      target_blocks: targetBlocks,
      content_hash: (hash >>> 0).toString(16),
      source_url: location.href
    };
  }
  globalThis.CLEA_READ_MESSAGE = readMessage;
})();