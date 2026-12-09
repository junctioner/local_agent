(() => {
  if (globalThis.__CLEA_CAPTURE_STARTED__) return;
  globalThis.__CLEA_CAPTURE_STARTED__ = true;

  const contract = globalThis.CLEA_MESSAGE_CONTRACT;
  const SELECTORS = globalThis.CLEA_CHATGPT_SELECTORS;
  const lastHashes = new Map();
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
        lastHashes.get(record.response_id) === fingerprint) return;

    lastHashes.set(record.response_id, fingerprint);
    const request = contract.request(contract.TYPES.RESPONSE_UPSERT, { record });
    browser.runtime.sendMessage(request).then(response => {
      if (!response?.ok) {
        console.error("CLEA response publish rejected", response?.error || response);
      }
    }).catch(error => {
      console.error("CLEA response publish failed", error);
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
