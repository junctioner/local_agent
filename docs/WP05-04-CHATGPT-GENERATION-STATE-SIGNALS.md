# WP05-04 — ChatGPT generation-state signals

## Scope

Observe the ChatGPT page-level generation controls and record state changes in the existing diagnostic event history. This work is diagnostic-only.

## Signals

- Generating: a stop button is present (aria-label="停止", aria-label="Stop", or the existing data-testid="stop-button" fallback), while the voice-start button is absent.
- Waiting for user: the stop button is absent while button[data-composer-voice-start="true"] is present.
- Unknown: neither control is present.
- Conflict: both controls are present.

The detector deliberately treats missing controls as unknown rather than inferring completion from absence alone.

## Event model

The first observation is recorded as chatgpt_generation_state_snapshot. Subsequent changes are recorded as chatgpt_generation_state_changed with the previous/current state and two boolean evidence fields.

These are page-level events (scope.relation = page) and are not attached to an Assistant response ID. The controls belong to the shared composer, and the DOM evidence does not reliably identify which historical response they refer to.

## Safety boundary

- Every event remains signal_assessment: observation.
- No completion evidence or completion decision is created.
- No unconfirmed response is promoted.
- Existing response publication still requires the independent, response-bound completion evidence contract.
- Event payloads contain no response body or composer text.
- Repeated observations of the same state do not create duplicate transition events.

## Tests

tests/generation-state-detector.test.js covers all four state combinations and transition deduplication. tests/generation-diagnostic-events.test.js verifies page-level state observations are sanitized and cannot create completion decisions.