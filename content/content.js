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
        generation_diagnostic: globalThis.CLEA_DIAGNOSE_GENERATION_STATE?.() || null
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
    if (!record || record.status !== "observed" || !hasConfirmedCompletionEvidence(record) ||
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

    const record = globalThis.CLEA_READ_MESSAGE(element);
    if (!record?.response_id) return;

    // Never publish a partial/streaming response. A transition back to
    // streaming invalidates any pending stability window for this response.
    if (record.status !== "observed" || !hasConfirmedCompletionEvidence(record) ||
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
      const latest = globalThis.CLEA_READ_MESSAGE(element);
      if (latest?.status !== "observed" || !hasConfirmedCompletionEvidence(latest) ||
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
      const target = mutation.target instanceof Element
        ? mutation.target
        : mutation.target.parentElement;
      const message = target?.closest(SELECTORS.message);
      if (message) publish(message);

      for (const node of mutation.addedNodes) {
        if (node instanceof Element) scan(node);
      }
    }
    scheduleScan();
  });

  observer.observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true
  });
})();
