(() => {
  if (globalThis.__CLEA_CAPTURE_STARTED__) return;
  globalThis.__CLEA_CAPTURE_STARTED__ = true;

  const contract = globalThis.CLEA_MESSAGE_CONTRACT;
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;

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

  function normalizeObservationCompletion(record) {
    if (record?.role === "assistant" && record.completion_status === "confirmed" &&
        !hasConfirmedCompletionEvidence(record)) {
      return { ...record, completion_status: "unconfirmed", completion_evidence: null };
    }
    return record;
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

  function composerText(element) {
    return "value" in element && typeof element.value === "string"
      ? element.value
      : (typeof element.innerText === "string" ? element.innerText : (element.textContent || ""));
  }
  function normalizedText(value) {
    return String(value).replace(/\r\n/g, "\n").replace(/\s+/g, " ").trim();
  }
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
  function insertDraft(draft) {
    if (typeof draft !== "string" || !draft.trim() || draft.length > 48000) return { inserted: false, code: "DRAFT_INVALID" };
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
    if (composerHasContent(composer)) return { inserted: false, code: "COMPOSER_NOT_EMPTY" };
    composer.focus();
    if (composerHasContent(composer)) return { inserted: false, code: "COMPOSER_NOT_EMPTY" };
    if (composer.isContentEditable) {
      const ok = document.execCommand?.("insertText", false, draft);
      if (ok !== true && normalizedText(composerText(composer)) !== normalizedText(draft)) {
        return { inserted: false, code: "INSERT_FAILED" };
      }
    } else {
      const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(composer), "value")?.set;
      if (setter) setter.call(composer, draft); else composer.value = draft;
    }
    composer.dispatchEvent(new Event("input", { bubbles: true }));
    if (!composer.isContentEditable) composer.dispatchEvent(new Event("change", { bubbles: true }));
    if (normalizedText(composerText(composer)) !== normalizedText(draft)) {
      return { inserted: false, code: "INSERT_VERIFICATION_FAILED" };
    }
    return { inserted: true, character_count: draft.length, sent: false };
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
      const result = insertDraft(message.payload?.draft);
      return Promise.resolve(result.inserted
        ? contract.success(message, result)
        : contract.failure(message, result.code, "草稿未写入输入框；未覆盖现有内容，也未发送消息"));
    }
    return undefined;
  });

  let diagnosticPublishTimer = null;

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

  function recordDiagnosticEvent(input) {
    const event = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS?.record?.(input) || null;
    if (event) scheduleDiagnosticSnapshotPublish();
    return event;
  }

  const generationStateTracker = globalThis.CLEA_CHATGPT_GENERATION_STATE?.createTracker?.();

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

  function diagnosticElementSummary(element) {
    if (!(element instanceof Element)) return null;
    const attributes = {};
    for (const name of diagnosticAttributeNames) {
      const value = element.getAttribute?.(name) ?? null;
      if (value !== null) attributes[name] = value.slice(0, 160);
    }
    return { tag: element.tagName || "UNKNOWN", attributes };
  }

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

  function clearStabilityTimer(responseId) {
    const pending = stabilityTimers.get(responseId);
    if (!pending) return;
    window.clearTimeout(pending.timerId);
    stabilityTimers.delete(responseId);
  }

  function publishStable(record, fingerprint) {
    if (!record || record.status !== "observed" ||
        !record.response_id || !record.content?.length || record.content_hash + ":observed" !== fingerprint ||
        acknowledgedHashes.get(record.response_id) === fingerprint ||
        exhaustedHashes.get(record.response_id) === fingerprint ||
        inFlightResponses.has(record.response_id) ||
        retryScheduled.has(record.response_id)) return;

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

  function publish(element) {
    if (!(element instanceof Element) || !element.matches(SELECTORS.message)) return;

    const record = normalizeObservationCompletion(globalThis.CLEA_READ_MESSAGE(element));
    if (!record?.response_id) return;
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

  function scan(root = document) {
    if (root.matches?.(SELECTORS.message)) publish(root);
    root.querySelectorAll?.(SELECTORS.message).forEach(publish);
  }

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
