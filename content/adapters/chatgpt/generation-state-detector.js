(() => {
  const STOP_BUTTON_SELECTORS = ['button[aria-label="停止"]', 'button[aria-label="Stop"]', 'button[data-testid="stop-button"]'];
  const VOICE_START_BUTTON_SELECTOR = 'button[data-composer-voice-start="true"]';
  function queryAll(doc, selector) {
    try { return Array.from(doc?.querySelectorAll?.(selector) || []); } catch (_) { return []; }
  }
  function visibility(element, view) {
    if (!element) return "not_found";
    try {
      const style = view?.getComputedStyle?.(element);
      const rects = element.getClientRects?.();
      if (style && (style.display === "none" || style.visibility === "hidden" || style.visibility === "collapse" || Number(style.opacity) === 0)) return "hidden";
      if (rects && rects.length === 0) return "no_layout";
      return style || rects ? "visible_or_layouted" : "unknown";
    } catch (_) { return "unknown"; }
  }
  function inspect(doc = globalThis.document) {
    const stopByElement = new Map();
    for (const selector of STOP_BUTTON_SELECTORS) {
      for (const element of queryAll(doc, selector)) {
        if (!stopByElement.has(element)) stopByElement.set(element, { selector, element });
      }
    }
    const stopMatches = [...stopByElement.values()];
    const voiceMatches = queryAll(doc, VOICE_START_BUTTON_SELECTOR).map(element => ({ selector: VOICE_START_BUTTON_SELECTOR, element }));
    const stop = stopMatches.length > 0, voice = voiceMatches.length > 0;
    const state = stop && !voice ? "generating" : !stop && voice ? "waiting_for_user" : stop && voice ? "conflict" : "unknown";
    const view = doc?.defaultView || globalThis;
    const summarize = match => ({
      selector: match.selector, tag: String(match.element?.tagName || "UNKNOWN").slice(0, 16),
      visibility: visibility(match.element, view), disabled: Boolean(match.element?.disabled),
      aria_disabled: match.element?.getAttribute?.("aria-disabled") === "true"
    });
    const frameContext = (() => { try { return view?.frameElement ? "iframe_document" : "top_document"; } catch (_) { return "frame_context_unavailable"; } })();
    return Object.freeze({
      state,
      evidence: Object.freeze({ stop_button_present: stop, voice_button_present: voice }),
      composer_diagnostic: Object.freeze({
        sampled_at: new Date().toISOString(), document_state: doc?.readyState || "unknown",
        frame_context: frameContext, iframe_count_in_document: queryAll(doc, "iframe").length,
        stop_button: Object.freeze({ selectors: STOP_BUTTON_SELECTORS.slice(), match_count: stopMatches.length, matches: Object.freeze(stopMatches.slice(0, 10).map(summarize)) }),
        voice_start_button: Object.freeze({ selector: VOICE_START_BUTTON_SELECTOR, match_count: voiceMatches.length, matches: Object.freeze(voiceMatches.slice(0, 10).map(summarize)) })
      })
    });
  }
  function detect(doc = globalThis.document) {
    const result = inspect(doc);
    return Object.freeze({ state: result.state, evidence: result.evidence });
  }
  function createTracker() {
    let previous = null;
    return Object.freeze({
      observe(doc = globalThis.document) {
        const current = detect(doc);
        const result = { previous_state: previous?.state ?? null, current_state: current.state,
          changed: previous !== null && previous.state !== current.state, first_observation: previous === null, evidence: current.evidence };
        previous = current;
        return Object.freeze(result);
      },
      snapshot() { return previous ? { state: previous.state, evidence: { ...previous.evidence } } : null; }
    });
  }
  globalThis.CLEA_CHATGPT_GENERATION_STATE = Object.freeze({ detect, inspect, createTracker });
})();