(() => {
  if (globalThis.__CLEA_CAPTURE_STARTED__) return;
  globalThis.__CLEA_CAPTURE_STARTED__ = true;

  const contract = globalThis.CLEA_MESSAGE_CONTRACT;
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;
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

  // WP05 diagnostics are observation-only. They never influence response status,
  // protocol parsing, task creation, policy decisions, or execution authorization.
  const diagnosticStore = globalThis.CLEA_GENERATION_DIAGNOSTIC_EVENTS;
  const generationState = globalThis.CLEA_CHATGPT_GENERATION_STATE;
  const generationTracker = generationState?.createTracker?.();
  const MAX_DIAGNOSTIC_RESPONSE_TRACKING = 50;
  const diagnosticFingerprints = new Map();
  const diagnosticControlFingerprints = new Map();
  const diagnosticElementIdentities = new WeakMap();
  const diagnosticResponseCache = new Map();
  const detachedDiagnosticResponses = new Set();
  let diagnosticFlushTimer = null;

  function rememberDiagnosticValue(map, key, value) {
    map.delete(key);
    map.set(key, value);
    while (map.size > MAX_DIAGNOSTIC_RESPONSE_TRACKING) {
      map.delete(map.keys().next().value);
    }
  }

  function rememberDetachedResponse(responseId) {
    detachedDiagnosticResponses.delete(responseId);
    detachedDiagnosticResponses.add(responseId);
    while (detachedDiagnosticResponses.size > MAX_DIAGNOSTIC_RESPONSE_TRACKING) {
      detachedDiagnosticResponses.delete(detachedDiagnosticResponses.values().next().value);
    }
  }

  function flushDiagnosticSnapshot() {
    if (diagnosticFlushTimer !== null) {
      window.clearTimeout(diagnosticFlushTimer);
      diagnosticFlushTimer = null;
    }
    if (!diagnosticStore || !contract?.TYPES.GENERATION_DIAGNOSTICS_UPSERT) return;
    try {
      const snapshot = diagnosticStore.snapshot();
      browser.runtime.sendMessage(contract.request(
        contract.TYPES.GENERATION_DIAGNOSTICS_UPSERT, { snapshot }
      )).catch(error => console.debug?.("CLEA diagnostic persistence unavailable", error?.message || String(error)));
    } catch (error) {
      console.debug?.("CLEA diagnostic snapshot skipped", error?.message || String(error));
    }
  }

  function scheduleDiagnosticFlush() {
    if (diagnosticFlushTimer !== null) window.clearTimeout(diagnosticFlushTimer);
    diagnosticFlushTimer = window.setTimeout(flushDiagnosticSnapshot, 400);
  }

  function diagnosticElement(element) {
    if (!element) return null;
    const attributes = {};
    for (const name of ["data-testid", "data-dil-response", "data-dil-message-id", "role", "type", "aria-busy", "aria-live"]) {
      const value = element.getAttribute?.(name);
      if (value !== null && value !== undefined) attributes[name] = String(value).slice(0, 160);
    }
    return { tag: String(element.tagName || "UNKNOWN").slice(0, 24), attributes };
  }

  function recordDiagnostic(eventKind, source, response, scope, change = {}) {
    if (!diagnosticStore || typeof diagnosticStore.record !== "function") return;
    try {
      diagnosticStore.record({
        response_id: response?.response_id || null,
        conversation_id: response?.conversation_id || null,
        content_hash: response?.content_hash || null,
        event_kind: eventKind,
        source,
        scope,
        change
      });
      scheduleDiagnosticFlush();
    } catch (error) {
      // Diagnostics must never interrupt normal response capture.
      console.debug?.("CLEA diagnostic observation skipped", error?.message || String(error));
    }
  }

  function observeGenerationState(source = "mutation_observer") {
    if (!generationTracker) return;
    try {
      const observation = generationTracker.observe(document);
      const inspection = generationState.inspect(document);
      const change = {
        previous_state: observation.previous_state,
        current_state: observation.current_state,
        stop_button_present: observation.evidence.stop_button_present,
        voice_button_present: observation.evidence.voice_button_present,
        control_count: inspection.composer_diagnostic.stop_button.match_count +
          inspection.composer_diagnostic.voice_start_button.match_count
      };
      if (observation.first_observation) {
        recordDiagnostic("chatgpt_generation_state_snapshot", source, null,
          { relation: "page", depth: 0, element: null }, change);
      } else if (observation.changed) {
        recordDiagnostic("chatgpt_generation_state_changed", source, null,
          { relation: "page", depth: 0, element: null }, change);
      }
    } catch (error) {
      console.debug?.("CLEA generation-state observation skipped", error?.message || String(error));
    }
  }

  function observeResponse(element, source = "mutation_observer", mutation = null, mutationTarget = element) {
    if (!(element instanceof Element) || !element.matches(SELECTORS.assistantMessage)) return;
    try {
      const response = globalThis.CLEA_READ_MESSAGE(element);
      if (!response) return;
      const previousIdentity = diagnosticElementIdentities.get(element);
      if (previousIdentity && previousIdentity !== response.response_id) {
        recordDiagnostic("response_identity_changed", source, response, {
          relation: "response", depth: 0, element: diagnosticElement(element)
        }, {});
      }
      diagnosticElementIdentities.set(element, response.response_id);
      rememberDiagnosticValue(diagnosticResponseCache, response.response_id, response);
      if (detachedDiagnosticResponses.delete(response.response_id)) {
        recordDiagnostic("response_reattached", source, response, {
          relation: "response", depth: 0, element: diagnosticElement(element)
        }, {});
      }
      const scope = {
        relation: "response",
        depth: 0,
        element: diagnosticElement(element)
      };
      const previousHash = diagnosticFingerprints.get(response.response_id);
      if (previousHash === undefined) {
        recordDiagnostic("initial_snapshot", "initial_snapshot", response, scope, {});
      } else if (previousHash !== response.content_hash) {
        recordDiagnostic("response_content_fingerprint_changed", source, response, scope, {});
      }
      rememberDiagnosticValue(diagnosticFingerprints, response.response_id, response.content_hash);

      // Capture bounded button metadata only; never collect labels, visible text,
      // URLs, or response body content in this diagnostic event.
      const allControls = [...element.querySelectorAll("button")];
      const controlSnapshot = {
        control_count: allControls.length,
        controls: allControls.slice(0, 20).map(diagnosticControl).filter(Boolean),
        controls_truncated: allControls.length > 20
      };
      const controlFingerprint = JSON.stringify(controlSnapshot);
      if (diagnosticControlFingerprints.get(response.response_id) !== controlFingerprint) {
        rememberDiagnosticValue(diagnosticControlFingerprints, response.response_id, controlFingerprint);
        recordDiagnostic("related_control_snapshot", source, response, {
          relation: "response_action_region",
          depth: 1,
          element: { tag: "DIV", attributes: { "data-testid": "response-action-region" } }
        }, controlSnapshot);
      }
      if (mutation?.type === "childList") {
        recordDiagnostic("dom_child_list_changed", source, response, scope, {
          added_element_count: mutation.addedNodes?.length || 0,
          removed_element_count: mutation.removedNodes?.length || 0
        });
      } else if (mutation?.type === "attributes") {
        const name = mutation.attributeName;
        if (name) {
          recordDiagnostic("dom_attribute_changed", source, response, scope, {
            attribute_name: name,
            old_value: mutation.oldValue ?? null,
            new_value: mutationTarget?.getAttribute?.(name) ?? null
          });
        }
      }
    } catch (error) {
      console.debug?.("CLEA response diagnostic skipped", error?.message || String(error));
    }
  }

  function recordDetachedResponse(node) {
    if (!(node instanceof Element)) return;
    const candidates = [];
    if (node.matches(SELECTORS.assistantMessage)) candidates.push(node);
    node.querySelectorAll?.(SELECTORS.assistantMessage).forEach(element => candidates.push(element));
    for (const element of candidates) {
      const responseId = diagnosticElementIdentities.get(element);
      const response = responseId ? diagnosticResponseCache.get(responseId) : null;
      if (!response || detachedDiagnosticResponses.has(responseId)) continue;
      rememberDetachedResponse(responseId);
      recordDiagnostic("response_detached", "mutation_observer", response, {
        relation: "response", depth: 0, element: diagnosticElement(element)
      }, {});
    }
  }

  function diagnosticControl(element) {
    if (!element) return null;
    const attributes = {};
    for (const name of ["data-testid", "data-state", "data-status", "aria-disabled", "disabled", "role", "type"]) {
      const value = element.getAttribute?.(name);
      if (value !== null && value !== undefined) attributes[name] = String(value).slice(0, 160);
    }
    return { tag: String(element.tagName || "UNKNOWN").slice(0, 24), attributes };
  }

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
      flushDiagnosticSnapshot();
      return Promise.resolve(contract.success(message, {
        ready: true, page_origin: location.origin, adapter: "chatgpt", capture_started: true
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

  function clearStabilityTimer(responseId) {
    const pending = stabilityTimers.get(responseId);
    if (!pending) return;
    window.clearTimeout(pending.timerId);
    stabilityTimers.delete(responseId);
  }

  function publishStable(record, fingerprint) {
    if (!record || record.status !== "observed" ||
        !record.response_id || !record.content?.length ||
        record.content_hash + ":observed" !== fingerprint ||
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
      scheduleScan();
    });
  }

  function publish(element) {
    if (!(element instanceof Element) || !element.matches(SELECTORS.message)) return;

    const record = globalThis.CLEA_READ_MESSAGE(element);
    if (!record?.response_id) return;

    // The quiet window is only a capture/debounce mechanism. It is not
    // completion evidence and never changes the response completion state.
    if (record.status !== "observed" || !record.content?.length ||
        typeof record.content_hash !== "string" || !record.content_hash) {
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

      // Re-read after the quiet window; never publish a stale snapshot.
      const latest = globalThis.CLEA_READ_MESSAGE(element);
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
  recordDiagnostic("observer_attached", "lifecycle", null,
    { relation: "page", depth: 0, element: null }, {});
  observeGenerationState("initial_snapshot");
  document.querySelectorAll(SELECTORS.assistantMessage).forEach(element =>
    observeResponse(element, "initial_snapshot"));

  const observer = new MutationObserver(mutations => {
    for (const mutation of mutations) {
      const target = mutation.target instanceof Element
        ? mutation.target
        : mutation.target.parentElement;
      const message = target?.closest(SELECTORS.message);
      if (message) publish(message);
      const assistantResponse = target?.closest(SELECTORS.assistantMessage);
      if (assistantResponse) observeResponse(assistantResponse, "mutation_observer", mutation, target);

      for (const node of mutation.removedNodes) recordDetachedResponse(node);

      for (const node of mutation.addedNodes) {
        if (node instanceof Element) {
          scan(node);
          if (node.matches(SELECTORS.assistantMessage)) observeResponse(node);
          node.querySelectorAll?.(SELECTORS.assistantMessage).forEach(element => observeResponse(element));
        }
      }
    }
    observeGenerationState("mutation_observer");
    scheduleScan();
  });

  observer.observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeOldValue: true,
    attributeFilter: [
      "data-testid", "data-state", "data-status", "data-is-streaming",
      "data-dil-response", "data-dil-message-id", "aria-busy", "aria-live",
      "aria-label", "aria-disabled", "disabled", "role", "type"
    ]
  });
})();
