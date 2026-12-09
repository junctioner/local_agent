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
  let scanQueued = false;

  browser.runtime.onMessage.addListener(message => {
    if (!contract?.isRequest(message, contract.TYPES.CONTENT_PING)) return undefined;
    return Promise.resolve(contract.success(message, {
      ready: true,
      page_origin: location.origin,
      adapter: "chatgpt",
      capture_started: true
    }));
  });

  function publish(element) {
    if (!(element instanceof Element) || !element.matches(SELECTORS.message)) return;

    const record = globalThis.CLEA_READ_MESSAGE(element);
    const fingerprint = record ? record.content_hash + ":" + record.status : null;
    if (!record || !record.content.length ||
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
      // scan again so the newest version is sent after this acknowledgement.
      scheduleScan();
    });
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
