// 页面内容脚本：从 ChatGPT DOM 采集消息与生成状态证据，并将响应观察安全地交给后台。
(() => {
  if (globalThis.__CLEA_CAPTURE_STARTED__) return;
  globalThis.__CLEA_CAPTURE_STARTED__ = true;

  const contract = globalThis.CLEA_MESSAGE_CONTRACT;
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;

  // 只认可与当前 response_id 和 content_hash 绑定的完成证据；稳定窗口本身不算完成证据。
  function hasConfirmedCompletionEvidence(record) {
    const evidence = record?.completion_evidence;
    return record?.completion_status === "confirmed" &&
      typeof record.response_id === "string" && record.response_id.trim().length > 0 &&
      typeof record.content_hash === "string" && record.content_hash.trim().length > 0 &&
      evidence !== null && typeof evidence === "object" &&
      evidence.schema_version === 1 &&
      evidence.decision === "confirmed" &&
      evidence.response_id === record.response_id &&
      evidence.content_hash === record.content_hash &&
      typeof evidence.rule_id === "string" && evidence.rule_id.trim().length > 0 &&
      Array.isArray(evidence.signals) && evidence.signals.length > 0 &&
      evidence.signals.every(signal => signal && typeof signal.type === "string" && signal.type.trim().length > 0) &&
      typeof evidence.confirmed_at === "string" &&
      Number.isFinite(Date.parse(evidence.confirmed_at));
  }

  // 防止上游误标 confirmed：缺少有效证据时，将 assistant 响应降级为 unconfirmed。
  function normalizeObservationCompletion(record) {
    if (record?.role === "assistant" && record.completion_status === "confirmed" &&
        !hasConfirmedCompletionEvidence(record)) {
      return { ...record, completion_status: "unconfirmed", completion_evidence: null };
    }
    return record;
  }

  // 输出响应内容结构摘要；不记录正文，供跨阶段 response_id 对照。
  function traceContentShape(stage, record) {
    if (record?.role !== "assistant") return;
    console.info("[CLEA][Trace][" + stage + "]", {
      response_id: record.response_id,
      status: record.status,
      content_count: Array.isArray(record.content) ? record.content.length : null,
      segments: Array.isArray(record.content) ? record.content.map((item, index) => ({
        index, type: item?.type,
        text_length: typeof item?.text === "string" ? item.text.length : null,
        starts_with_json: typeof item?.text === "string" ? item.text.trimStart().startsWith("{") : false
      })) : []
    });
  }

  // A response is considered captured only after background acknowledges storage.
  const acknowledgedHashes = new Map();
  const inFlightResponses = new Set();
  const retryScheduled = new Set();
  const retryAttempts = new Map();
  const exhaustedHashes = new Map();
  const retryDelays = [500, 1500, 3000];
  const STABILITY_DELAY_MS = 500;
  const stabilityTimers = new Map();
  let scanQueued = false;

  // 统一读取输入框文本，兼容普通 input/textarea 与 contenteditable。
  function composerText(element) {
    return "value" in element && typeof element.value === "string"
      ? element.value
      : (typeof element.innerText === "string" ? element.innerText : (element.textContent || ""));
  }
  // 归一化空白字符，用于比较输入框内容而不受排版差异影响。
  function normalizedText(value) {
    return String(value).replace(/\r\n/g, "\n").replace(/\s+/g, " ").trim();
  }
  // 判断输入框是否已有真实内容；空编辑器的占位换行不应被当作用户输入。
  function composerHasContent(element) {
    if ("value" in element && typeof element.value === "string") {
      return element.value.length > 0;
    }
    if (element.isContentEditable) {
      // Empty contenteditables can report a layout-only newline in innerText.
      // textContent preserves real spaces and text-node newlines, but ignores
      // browser/editor placeholder structure such as an empty BR line.
      if (typeof element.textContent === "string" && element.textContent.length > 0) return true;
      return Boolean(element.querySelector?.("img, video, audio, input, [data-attachment-id], [data-testid*='attachment']"));
    }
    return composerText(element).length > 0;
  }
  // 写入 ChatGPT 输入框；默认要求空输入框，append 模式在现有内容末尾追加，绝不自动发送。
  function insertDraft(draft, append = false) {
    if (typeof draft !== "string" || !draft.trim() || draft.length > 48000) {
      return { inserted: false, code: "DRAFT_INVALID" };
    }
    const candidates = [...document.querySelectorAll(SELECTORS.composer || '#prompt-textarea, [contenteditable="true"]')]
      .filter(element => {
        const rects = element.getClientRects?.();
        return rects?.length > 0 && !element.disabled &&
          element.getAttribute?.("aria-disabled") !== "true" &&
          (element.isContentEditable || "value" in element);
      });
    if (!candidates.length) return { inserted: false, code: "COMPOSER_NOT_FOUND" };
    candidates.sort((a,b) => (a.id === "prompt-textarea" ? 2 : a.isContentEditable ? 1 : 0) -
      (b.id === "prompt-textarea" ? 2 : b.isContentEditable ? 1 : 0));
    const composer = candidates[candidates.length - 1];
    const hadContent = composerHasContent(composer);
    if (hadContent && !append) return { inserted: false, code: "COMPOSER_NOT_EMPTY" };
    const existing = hadContent ? composerText(composer) : "";
    const separator = existing
      ? (/\n$/.test(existing) ? "" : "\n\n")
      : "";
    const insertion = separator + draft;
    const expected = existing + insertion;
    if (expected.length > 48000) return { inserted: false, code: "COMPOSER_LIMIT_EXCEEDED" };

    composer.focus();
    if (composer.isContentEditable) {
      if (append || !hadContent) {
        // focus() alone does not move the caret into a contenteditable. An empty
        // composer can retain the selection from the sidebar, causing
        // execCommand("insertText") to fail or target the wrong document selection.
        // Establish an explicit insertion point for both append and empty-replace mode.
        const range = document.createRange();
        range.selectNodeContents(composer);
        range.collapse(false);
        const selection = window.getSelection();
        if (!selection) return { inserted: false, code: "SELECTION_UNAVAILABLE" };
        selection.removeAllRanges();
        selection.addRange(range);
      } else if (composerHasContent(composer)) {
        return { inserted: false, code: "COMPOSER_NOT_EMPTY" };
      }
      const ok = document.execCommand?.("insertText", false, insertion);
      if (ok !== true && normalizedText(composerText(composer)) !== normalizedText(expected)) {
        return { inserted: false, code: "INSERT_FAILED" };
      }
    } else {
      if (!append && composerHasContent(composer)) {
        return { inserted: false, code: "COMPOSER_NOT_EMPTY" };
      }
      const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(composer), "value")?.set;
      if (setter) setter.call(composer, expected); else composer.value = expected;
    }
    composer.dispatchEvent(new Event("input", { bubbles: true }));
    if (!composer.isContentEditable) composer.dispatchEvent(new Event("change", { bubbles: true }));
    if (normalizedText(composerText(composer)) !== normalizedText(expected)) {
      return { inserted: false, code: "INSERT_VERIFICATION_FAILED" };
    }
    return {
      inserted: true, appended: Boolean(append && existing),
      character_count: draft.length, total_character_count: expected.length, sent: false,
      composer
    };
  }

  // Submit only through ChatGPT's explicit send control after insertion was verified.
  // Never synthesize Enter, which can insert a newline or trigger unrelated shortcuts.
  // Resolve the send control from the exact composer first. ChatGPT has changed
  // its test ids and labels over time; the composer form is the safest stable scope.
  function findComposerSendButton(composer) {
    const scopedSelectors = [
      // Match by semantic identity rather than requiring a native BUTTON tag.
      // Some ChatGPT builds expose the send control as a role=button element.
      '[data-testid="send-button"]',
      '[data-testid="composer-submit-button"]',
      '[data-testid*="send"]',
      '[data-testid*="submit"]',
      'button[data-composer-primary-action]',
      '[data-composer-primary-action]',
      'button[aria-label="发送"]',
      '[aria-label="发送"]',
      'button[aria-label="Send prompt"]',
      'button[aria-label*="send" i]',
      'button[aria-label*="发送"]',
      'button[aria-label*="提交"]',
      'button[type="submit"]',
      '[role="button"][aria-label*="send" i]',
      '[role="button"][aria-label*="发送"]',
      '[role="button"][aria-label*="提交"]',
      '[role="button"][data-testid*="composer"]'
    ];
    const roots = [];
    const form = composer?.closest?.("form");
    if (form) roots.push(form);
    for (let node = composer?.parentElement, depth = 0; node && depth < 6; node = node.parentElement, depth++) {
      if (!roots.includes(node)) roots.push(node);
      if (node.matches?.('[data-testid*="composer"]')) break;
    }
    const usable = candidate => candidate &&
      candidate.getClientRects?.().length > 0 &&
      !candidate.disabled &&
      candidate.getAttribute?.("aria-disabled") !== "true" &&
      candidate.getAttribute?.("disabled") === null;
    for (const root of roots) {
      const candidates = scopedSelectors.flatMap(selector => [...(root.querySelectorAll?.(selector) || [])]);
      const button = candidates.find(usable);
      if (button) return button;
    }
    // Last-resort compatibility for older ChatGPT layouts, restricted to known
    // explicit send controls; never click an arbitrary page-level submit button.
    const legacy = [
      '[data-testid="send-button"]',
      '[data-testid="composer-submit-button"]',
      '[data-testid*="send"]',
      '[data-testid*="submit"]',
      'button[data-composer-primary-action]',
      '[data-composer-primary-action]',
      'button[aria-label="发送"]',
      '[aria-label="发送"]',
      'button[aria-label="Send prompt"]',
      'button[aria-label="发送提示"]',
      '[role="button"][aria-label*="send" i]',
      '[role="button"][aria-label*="发送"]'
    ].flatMap(selector => [...document.querySelectorAll(selector)]);
    return legacy.find(usable) || null;
  }

  // Snapshot accepted user prompts before clicking, so an older identical message
  // can never be mistaken for acceptance of this submission.
  function acceptedPromptSnapshot() {
    return new Set([...document.querySelectorAll("[data-accepted-prompt-id]")]
      .map(element => element.getAttribute("data-accepted-prompt-id"))
      .filter(value => typeof value === "string" && value.length > 0));
  }

  function hasNewAcceptedPrompt(draft, previousPromptIds) {
    const expected = normalizedText(draft);
    return [...document.querySelectorAll("[data-accepted-prompt-id]")].some(element => {
      const id = element.getAttribute("data-accepted-prompt-id");
      if (!id || previousPromptIds.has(id)) return false;
      return normalizedText(element.innerText || element.textContent || "") === expected;
    });
  }

  async function submitComposer(composer, draft) {
    const button = findComposerSendButton(composer);
    if (!button) return { sent: false, code: "SEND_BUTTON_NOT_FOUND" };

    // A click is only an attempt. Acceptance is confirmed by either the same
    // composer clearing or a newly-created ChatGPT user prompt matching this draft.
    // On timeout we leave the text untouched and never click again automatically.
    const previousPromptIds = acceptedPromptSnapshot();
    button.click();
    const confirmed = await waitForSubmissionAcceptance(composer, draft, previousPromptIds, 7000);
    return confirmed
      ? { sent: true }
      : { sent: false, code: "SUBMISSION_NOT_CONFIRMED" };
  }

  function waitForSubmissionAcceptance(composer, draft, previousPromptIds, timeoutMs) {
    const deadline = Date.now() + timeoutMs;
    return new Promise(resolve => {
      const check = () => {
        if (hasNewAcceptedPrompt(draft, previousPromptIds)) {
          resolve(true);
          return;
        }
        // React may replace the editor node during submit. Re-resolve only to
        // inspect whether the active composer is empty; never write or submit again.
        let activeComposer = composer?.isConnected === false ? null : composer;
        if (!activeComposer) {
          const candidates = [...document.querySelectorAll(SELECTORS.composer || '#prompt-textarea, [contenteditable="true"]')]
            .filter(element => element.getClientRects?.().length > 0);
          activeComposer = candidates.find(element => element.id === "prompt-textarea") ||
            candidates.find(element => element.isContentEditable) || candidates[0] || null;
        }
        if (activeComposer && !composerHasContent(activeComposer)) {
          resolve(true);
        } else if (Date.now() >= deadline) {
          resolve(false);
        } else {
          window.setTimeout(check, 100);
        }
      };
      check();
    });
  }

  browser.runtime.onMessage.addListener(message => {
    if (contract?.isRequest(message, contract.TYPES.CONTENT_PING)) {
      return Promise.resolve(contract.success(message, {
        ready: true, page_origin: location.origin, adapter: "chatgpt", capture_started: true,
        generation_diagnostic: globalThis.CLEA_DIAGNOSE_GENERATION_STATE?.() || null,
        composer_diagnostic: sampleComposerDiagnostics("content_ping"),
        generation_diagnostic_events: globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS?.snapshot() || null
      }));
    }
    if (contract?.isRequest(message, contract.TYPES.CONTENT_DRAFT_INSERT)) {
      const result = insertDraft(message.payload?.draft, message.payload?.append === true);
      if (!result.inserted) {
        return Promise.resolve(contract.failure(message, result.code,
          `草稿未能写入输入框（${result.code}）；未发送消息`));
      }
      // Keep the DOM node private to this content-script operation. DOM elements
      // cannot be structured-cloned into the runtime response payload.
      const composer = result.composer;
      delete result.composer;
      if (message.payload?.submit === true) {
        return submitComposer(composer, message.payload?.draft).then(submitted => {
          if (!submitted.sent) {
            const messageText = submitted.code === "SEND_BUTTON_NOT_FOUND"
              ? "文本已填入，但未能找到可用的 ChatGPT 发送按钮；未提交消息"
              : "已触发发送，但未观察到 ChatGPT 接受消息的确认信号；请检查输入框，避免重复提交";
            return contract.failure(message, submitted.code, messageText);
          }
          result.sent = true;
          return contract.success(message, result);
        });
      }
      return Promise.resolve(contract.success(message, result));
    }
    return undefined;
  });

  let diagnosticPublishTimer = null;

  // 合并短时间内的诊断变化，减少消息通信频率；快照仍然只是观察数据。
  function scheduleDiagnosticSnapshotPublish() {
    if (diagnosticPublishTimer !== null) return;
    diagnosticPublishTimer = window.setTimeout(async () => {
      diagnosticPublishTimer = null;
      const snapshot = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS?.snapshot?.();
      if (!snapshot) return;
      try {
        const response = await browser.runtime.sendMessage(
          contract.request(contract.TYPES.DIAGNOSTIC_SNAPSHOT_UPSERT, { snapshot })
        );
        if (!response?.ok) {
          console.warn("CLEA diagnostic snapshot was not stored", response?.error?.code || "UNKNOWN");
        }
      } catch (error) {
        console.warn("CLEA diagnostic snapshot publish failed", error?.message || String(error));
      }
    }, 200);
  }

  // 记录一条生成状态诊断事件，并安排异步同步到扩展后台。
  function recordDiagnosticEvent(input) {
    const event = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS?.record?.(input) || null;
    if (event) scheduleDiagnosticSnapshotPublish();
    return event;
  }

  const generationStateTracker = globalThis.CLEA_CHATGPT_GENERATION_STATE?.createTracker?.();

  // 采样 ChatGPT 页面级生成状态；这些 DOM 信号只作观察，不直接确认回复完成。
  function recordGenerationStateObservation(source = "mutation_observer") {
    if (!generationStateTracker) return;
    const observation = generationStateTracker.observe(document);
    if (!observation.first_observation && !observation.changed) return;
    recordDiagnosticEvent({
      response_id: null,
      conversation_id: null,
      content_hash: null,
      event_kind: observation.first_observation
        ? "chatgpt_generation_state_snapshot"
        : "chatgpt_generation_state_changed",
      source: observation.first_observation ? "initial_snapshot" : source,
      scope: { relation: "page", depth: 0, element: null },
      change: {
        previous_state: observation.previous_state,
        current_state: observation.current_state,
        stop_button_present: observation.evidence.stop_button_present,
        voice_button_present: observation.evidence.voice_button_present
      }
    });
  }

  // 在握手或诊断请求时读取输入框/生成状态摘要，便于定位页面适配问题。
  function sampleComposerDiagnostics(source = "content_ping") {
    const sample = globalThis.CLEA_CHATGPT_GENERATION_STATE?.inspect?.(document) || null;
    recordGenerationStateObservation(source);
    return sample?.composer_diagnostic || null;
  }

  recordGenerationStateObservation("initial_snapshot");

  const diagnosticHashes = new Map();
  const diagnosticControlSignatures = new Map();
  const detachedDiagnosticResponses = new Set();
  const diagnosticResponseIds = new WeakMap();
  const diagnosticAttributeNames = [
    "data-testid", "data-state", "data-status", "data-is-streaming", "data-dil-response", "data-dil-message-id",
    "aria-busy", "aria-live", "aria-label", "aria-disabled",
    "disabled", "role", "type", "data-composer-voice-start"
  ];

  // 只保留有限的 DOM 标签和属性摘要，避免把整段页面 DOM 写入诊断数据。
  function diagnosticElementSummary(element) {
    if (!(element instanceof Element)) return null;
    const attributes = {};
    for (const name of diagnosticAttributeNames) {
      const value = element.getAttribute?.(name) ?? null;
      if (value !== null) attributes[name] = value.slice(0, 160);
    }
    return { tag: element.tagName || "UNKNOWN", attributes };
  }

  // 在唯一归属的响应区域内查找按钮等控件，避免把相邻消息的控件误关联。
  function collectResponseControlInventory(message) {
    if (!(message instanceof Element)) return null;
    let nearestUniqueRegion = null;
    for (let region = message, depth = 0; region && depth <= 8; region = region.parentElement, depth++) {
      const assistantMessages = region === message
        ? [message]
        : [...(region.querySelectorAll?.(SELECTORS.assistantMessage) || [])];
      if (assistantMessages.length !== 1 || assistantMessages[0] !== message) continue;
      const controls = [...(region.querySelectorAll?.("button,[role='button']") || [])];
      if (!nearestUniqueRegion) nearestUniqueRegion = { region, depth, controls: [] };
      if (controls.length) return { region, depth, controls };
    }
    return nearestUniqueRegion;
  }

  // 保存响应附近控件的结构快照；签名未变化时跳过重复事件。
  function recordRelatedControlSnapshot(record, message, source = "rescan") {
    if (!record?.response_id || !record.content_hash || !(message instanceof Element)) return;
    const inventory = collectResponseControlInventory(message);
    if (!inventory) return;
    const controls = inventory.controls.slice(0, 20).map(element => {
      const summary = diagnosticElementSummary(element);
      if (summary) delete summary.attributes["aria-label"];
      return summary;
    }).filter(Boolean);
    const change = {
      control_count: inventory.controls.length,
      controls,
      controls_truncated: inventory.controls.length > controls.length
    };
    const scopeElement = diagnosticElementSummary(inventory.region);
    if (scopeElement) delete scopeElement.attributes["aria-label"];
    const signature = JSON.stringify({
      content_hash: record.content_hash,
      depth: inventory.depth,
      scopeElement,
      change
    });
    if (diagnosticControlSignatures.get(record.response_id) === signature) return;
    diagnosticControlSignatures.set(record.response_id, signature);
    while (diagnosticControlSignatures.size > 50) {
      diagnosticControlSignatures.delete(diagnosticControlSignatures.keys().next().value);
    }
    recordDiagnosticEvent({
      response_id: record.response_id,
      conversation_id: record.conversation_id || null,
      content_hash: record.content_hash,
      event_kind: "related_control_snapshot",
      source,
      scope: { relation: "response_action_region", depth: inventory.depth, element: scopeElement },
      change
    });
  }

  // 记录响应首次出现、内容指纹变化和重新挂载等生命周期观察。
  function recordDiagnosticSnapshot(record, element) {
    if (!record || record.role !== "assistant" || !record.response_id ||
        typeof record.content_hash !== "string") return;
    const previousHash = diagnosticHashes.get(record.response_id);
    diagnosticResponseIds.set(element, record.response_id);
    const eventStore = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS;
    if (!previousHash) {
      if (detachedDiagnosticResponses.has(record.response_id)) {
        recordDiagnosticEvent({
          response_id: record.response_id,
          conversation_id: record.conversation_id || null,
          content_hash: record.content_hash,
          event_kind: "response_reattached",
          source: "lifecycle",
          scope: { relation: "response", depth: 0, element: diagnosticElementSummary(element) }
        });
        detachedDiagnosticResponses.delete(record.response_id);
      }
      recordDiagnosticEvent({
        response_id: record.response_id,
        conversation_id: record.conversation_id || null,
        content_hash: record.content_hash,
        event_kind: "observer_attached",
        source: "lifecycle",
        scope: { relation: "response", depth: 0, element: diagnosticElementSummary(element) }
      });
      recordDiagnosticEvent({
        response_id: record.response_id,
        conversation_id: record.conversation_id || null,
        content_hash: record.content_hash,
        event_kind: "initial_snapshot",
        source: "initial_snapshot",
        scope: { relation: "response", depth: 0, element: diagnosticElementSummary(element) }
      });
    } else if (previousHash !== record.content_hash) {
      recordDiagnosticEvent({
        response_id: record.response_id,
        conversation_id: record.conversation_id || null,
        content_hash: record.content_hash,
        event_kind: "response_content_fingerprint_changed",
        source: "rescan",
        scope: { relation: "response", depth: 0, element: diagnosticElementSummary(element) },
        change: {}
      });
    }
    diagnosticHashes.set(record.response_id, record.content_hash);
    recordRelatedControlSnapshot(record, element, previousHash ? "rescan" : "initial_snapshot");
  }

  // 将 MutationObserver 变化归属到具体响应，并记录属性或子节点变化摘要。
  function recordDiagnosticMutation(mutation, message) {
    const eventStore = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS;
    if (!eventStore || !message) return;
    if (mutation.type !== "attributes" && mutation.type !== "childList") return;
    const target = mutation.target instanceof Element ? mutation.target : mutation.target?.parentElement;
    if (mutation.type === "attributes" && target &&
        (mutation.attributeName === "data-dil-message-id" || mutation.attributeName === "data-dil-response") &&
        target.matches?.("[data-dil-response]")) {
      const previousResponseId = diagnosticResponseIds.get(target);
      const currentMessageId = target.getAttribute("data-dil-message-id");
      if (previousResponseId && currentMessageId && previousResponseId !== "assistant:" + currentMessageId) {
        recordDiagnosticEvent({
          response_id: previousResponseId,
          content_hash: diagnosticHashes.get(previousResponseId) || null,
          event_kind: "response_identity_changed",
          source: "mutation_observer",
          scope: { relation: "response", depth: 0, element: diagnosticElementSummary(target) },
          change: {
            attribute_name: mutation.attributeName,
            old_value: mutation.oldValue,
            new_value: target.getAttribute(mutation.attributeName)
          }
        });
        diagnosticHashes.delete(previousResponseId);
        diagnosticControlSignatures.delete(previousResponseId);
      }
    }
    let depth = 0;
    for (let node = target; node && node !== message && depth <= 8; node = node.parentElement) depth++;
    if (depth > 8) return;
    const record = globalThis.CLEA_READ_MESSAGE(message);
    if (!record?.response_id) return;
    const change = mutation.type === "attributes" ? {
      attribute_name: mutation.attributeName,
      old_value: mutation.oldValue,
      new_value: mutation.attributeName ? target?.getAttribute(mutation.attributeName) : null
    } : {
      added_element_count: [...(mutation.addedNodes || [])].filter(node => node.nodeType === 1).length,
      removed_element_count: [...(mutation.removedNodes || [])].filter(node => node.nodeType === 1).length
    };
    recordDiagnosticEvent({
      response_id: record.response_id,
      conversation_id: record.conversation_id || null,
      content_hash: record.content_hash,
      event_kind: mutation.type === "attributes" ? "dom_attribute_changed" : "dom_child_list_changed",
      source: "mutation_observer",
      scope: {
        relation: "response",
        depth,
        element: diagnosticElementSummary(target)
      },
      change
    });
    recordRelatedControlSnapshot(record, message, "mutation_observer");
  }

  // 从变更节点向上查找唯一 assistant 响应；存在歧义时不猜测归属。
  function findUniqueAssistantResponseForTarget(target) {
    for (let region = target, depth = 0; region && depth <= 8; region = region.parentElement, depth++) {
      const candidates = [...(region.querySelectorAll?.(SELECTORS.assistantMessage) || [])];
      if (region.matches?.(SELECTORS.assistantMessage)) candidates.unshift(region);
      const unique = [...new Set(candidates)];
      if (unique.length === 1) return unique[0];
      if (unique.length > 1) return null;
    }
    return null;
  }

  // 响应节点从 DOM 移除时记录生命周期事件，并清理对应的临时指纹状态。
  function recordDetachedResponse(node) {
    if (!(node instanceof Element)) return;
    const messages = [];
    if (node.matches(SELECTORS.assistantMessage)) messages.push(node);
    node.querySelectorAll?.(SELECTORS.assistantMessage).forEach(message => messages.push(message));
    for (const message of messages) {
      const record = globalThis.CLEA_READ_MESSAGE(message);
      if (!record?.response_id) continue;
      recordDiagnosticEvent({
        response_id: record.response_id,
        conversation_id: record.conversation_id || null,
        content_hash: record.content_hash || null,
        event_kind: "response_detached",
        source: "lifecycle",
        scope: { relation: "response", depth: 0, element: diagnosticElementSummary(message) }
      });
      diagnosticHashes.delete(record.response_id);
      diagnosticControlSignatures.delete(record.response_id);
      detachedDiagnosticResponses.add(record.response_id);
    }
  }

  // 取消指定响应尚未到期的稳定计时器，避免旧快照继续发布。
  function clearStabilityTimer(responseId) {
    const pending = stabilityTimers.get(responseId);
    if (!pending) return;
    window.clearTimeout(pending.timerId);
    stabilityTimers.delete(responseId);
  }

  // 稳定窗口结束后发布响应观察；后台确认写入后才标记已确认收录。
  function publishStable(record, fingerprint) {
    if (!record || record.status !== "observed" ||
        !record.response_id || !record.content?.length || record.content_hash + ":observed" !== fingerprint ||
        acknowledgedHashes.get(record.response_id) === fingerprint ||
        exhaustedHashes.get(record.response_id) === fingerprint ||
        inFlightResponses.has(record.response_id) ||
        retryScheduled.has(record.response_id)) return;

    traceContentShape("publishStable:send", record);
    inFlightResponses.add(record.response_id);
    const retryKey = record.response_id + "\\u0000" + fingerprint;
    const request = contract.request(contract.TYPES.RESPONSE_UPSERT, { record });
    browser.runtime.sendMessage(request).then(response => {
      if (!response?.ok) {
        const error = response?.error || { code: "UNKNOWN", message: "后台未确认保存" };
        throw new Error(error.code + ": " + (error.message || "响应保存失败"));
      }
      acknowledgedHashes.set(record.response_id, fingerprint);
      retryAttempts.delete(retryKey);
      exhaustedHashes.delete(record.response_id);
    }).catch(error => {
      const attempts = retryAttempts.get(retryKey) || 0;
      if (attempts < retryDelays.length) {
        retryAttempts.set(retryKey, attempts + 1);
        retryScheduled.add(record.response_id);
        window.setTimeout(() => {
          retryScheduled.delete(record.response_id);
          scheduleScan();
        }, retryDelays[attempts]);
      } else {
        exhaustedHashes.set(record.response_id, fingerprint);
        console.error("CLEA response publish stopped after retries", {
          response_id: record.response_id,
          fingerprint,
          error: error?.message || String(error)
        });
      }
    }).finally(() => {
      inFlightResponses.delete(record.response_id);
      // If the message changed while the previous upsert was in flight,
      // scan again so the newest stable version is sent.
      scheduleScan();
    });
  }

  // 读取单条消息、记录诊断快照，并为内容稳定的响应安排发布。
  function publish(element) {
    if (!(element instanceof Element) || !element.matches(SELECTORS.message)) return;

    const record = normalizeObservationCompletion(globalThis.CLEA_READ_MESSAGE(element));
    if (!record?.response_id) return;
    traceContentShape("publish:read", record);
    recordDiagnosticSnapshot(record, element);

    // Never publish a partial/streaming response. A transition back to
    // streaming invalidates any pending stability window for this response.
    if (record.status !== "observed" ||
        !record.content?.length || typeof record.content_hash !== "string" || !record.content_hash) {
      clearStabilityTimer(record.response_id);
      return;
    }

    const fingerprint = record.content_hash + ":observed";
    if (acknowledgedHashes.get(record.response_id) === fingerprint ||
        exhaustedHashes.get(record.response_id) === fingerprint ||
        inFlightResponses.has(record.response_id) ||
        retryScheduled.has(record.response_id)) {
      clearStabilityTimer(record.response_id);
      return;
    }

    const pending = stabilityTimers.get(record.response_id);
    if (pending?.fingerprint === fingerprint) return;
    clearStabilityTimer(record.response_id);

    const timerId = window.setTimeout(() => {
      const current = stabilityTimers.get(record.response_id);
      if (!current || current.fingerprint !== fingerprint) return;
      stabilityTimers.delete(record.response_id);

      // Re-read at the end of the quiet window. The DOM may have changed
      // without a useful mutation callback, so the captured snapshot is
      // never trusted on its own.
      const latest = normalizeObservationCompletion(globalThis.CLEA_READ_MESSAGE(element));
      if (latest?.status !== "observed" ||
          latest.response_id !== record.response_id ||
          latest.content_hash !== record.content_hash ||
          !latest.content?.length) {
        scheduleScan();
        return;
      }
      publishStable(latest, fingerprint);
    }, STABILITY_DELAY_MS);
    stabilityTimers.set(record.response_id, { fingerprint, timerId });
  }

  // 扫描当前页面或指定 DOM 子树，发现并处理新增/更新的 ChatGPT 消息。
  function scan(root = document) {
    if (root.matches?.(SELECTORS.message)) publish(root);
    root.querySelectorAll?.(SELECTORS.message).forEach(publish);
  }

  // 合并 MutationObserver 等来源触发的扫描请求，避免重复扫描页面。
  function scheduleScan() {
    if (scanQueued) return;
    scanQueued = true;
    requestAnimationFrame(() => {
      scanQueued = false;
      scan();
    });
  }

  scan();

  const observer = new MutationObserver(mutations => {
    for (const mutation of mutations) {
      recordGenerationStateObservation("mutation_observer");
      const target = mutation.target instanceof Element
        ? mutation.target
        : mutation.target.parentElement;
      const message = target?.closest(SELECTORS.message);
      if (message) {
        recordDiagnosticMutation(mutation, message);
        publish(message);
      } else {
        // A response action toolbar may be a sibling of the response node.
        // Associate it only when a bounded ancestor contains exactly one
        // identifiable Assistant response; shared conversation regions fail closed.
        const associatedResponse = findUniqueAssistantResponseForTarget(target);
        if (associatedResponse) {
          const associatedRecord = globalThis.CLEA_READ_MESSAGE(associatedResponse);
          recordRelatedControlSnapshot(associatedRecord, associatedResponse, "mutation_observer");
        }
      }

      for (const node of mutation.removedNodes || []) recordDetachedResponse(node);
      for (const node of mutation.addedNodes) {
        if (node instanceof Element) scan(node);
      }
    }
    scheduleScan();
  });

  observer.observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeOldValue: true,
    attributeFilter: diagnosticAttributeNames
  });

  window.addEventListener?.("pagehide", () => {
    for (const [responseId, contentHash] of diagnosticHashes) {
      recordDiagnosticEvent({
        response_id: responseId,
        content_hash: contentHash,
        event_kind: "observer_disconnected",
        source: "lifecycle",
        scope: { relation: "response", depth: 0, element: { tag: "UNKNOWN", attributes: {} } }
      });
    }
  }, { once: true });
})();
