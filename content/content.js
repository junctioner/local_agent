(() => {
  if (globalThis.__CLEA_CAPTURE_STARTED__) return;
  globalThis.__CLEA_CAPTURE_STARTED__ = true;

  const SELECTOR = globalThis.CLEA_CHATGPT_SELECTORS.message;
  const lastHashes = new Map();
  let scanQueued = false;

  function publish(element) {
    if (!(element instanceof Element)) return;
    const record = globalThis.CLEA_READ_MESSAGE(element);
    if (!record.content.length || lastHashes.get(record.response_id) === record.content_hash) return;
    lastHashes.set(record.response_id, record.content_hash);
    browser.runtime.sendMessage({ type: "CLEA_RESPONSE_UPSERT", record }).catch(() => {});
  }

  function scan(root = document) {
    if (root.matches?.(SELECTOR)) publish(root);
    root.querySelectorAll?.(SELECTOR).forEach(publish);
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
  const observer = new MutationObserver((mutations) => {
    for (const mutation of mutations) {
      if (mutation.target instanceof Element) {
        const message = mutation.target.closest(SELECTOR);
        if (message) publish(message);
      }
      for (const node of mutation.addedNodes) {
        if (node instanceof Element) scan(node);
      }
    }
    scheduleScan();
  });
  observer.observe(document.documentElement, { childList: true, subtree: true, characterData: true });
})();
