(() => {
  const STOP_BUTTON_SELECTOR = [
    'button[aria-label="停止"]',
    'button[aria-label="Stop"]',
    'button[data-testid="stop-button"]'
  ].join(", ");
  const VOICE_START_BUTTON_SELECTOR = 'button[data-composer-voice-start="true"]';

  function detect(doc = globalThis.document) {
    const stopButtonPresent = Boolean(doc?.querySelector?.(STOP_BUTTON_SELECTOR));
    const voiceButtonPresent = Boolean(doc?.querySelector?.(VOICE_START_BUTTON_SELECTOR));
    let state = "unknown";
    if (stopButtonPresent && !voiceButtonPresent) state = "generating";
    else if (!stopButtonPresent && voiceButtonPresent) state = "waiting_for_user";
    else if (stopButtonPresent && voiceButtonPresent) state = "conflict";
    return Object.freeze({
      state,
      evidence: Object.freeze({
        stop_button_present: stopButtonPresent,
        voice_button_present: voiceButtonPresent
      })
    });
  }

  function createTracker() {
    let previous = null;
    return Object.freeze({
      observe(doc = globalThis.document) {
        const current = detect(doc);
        const result = {
          previous_state: previous?.state ?? null,
          current_state: current.state,
          changed: previous !== null && previous.state !== current.state,
          first_observation: previous === null,
          evidence: current.evidence
        };
        previous = current;
        return Object.freeze(result);
      },
      snapshot() {
        return previous ? {
          state: previous.state,
          evidence: { ...previous.evidence }
        } : null;
      }
    });
  }

  globalThis.CLEA_CHATGPT_GENERATION_STATE = Object.freeze({ detect, createTracker });
})();
