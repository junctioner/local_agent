# WP05-05 — Response Capture Gate Separation

## Status
Design and implementation stage opened from `work/wp05-04.4-response-scoped-ui-signal-inventory`.
This work is isolated on `work/wp05-05-response-capture-gate-separation`; do not merge it into the baseline branch as part of this stage.

## Problem statement
The response list remains unchanged even though the content observer detects Assistant response IDs and content-hash changes. The current publication path couples persistence to a positive completion decision. As a result, messages whose completion is `unconfirmed` never reach the background storage handler. User messages are also at risk of being excluded by a completion-only publication condition despite having `not_applicable` completion status.

## Goals
1. Persist identifiable user and Assistant message snapshots independently of protocol eligibility.
2. Update an existing stored response when its content hash changes; do not create duplicate records for the same response ID.
3. Preserve status metadata (`streaming`, `observed`, `unconfirmed`, and applicable completion status) in stored records.
4. Keep protocol parsing as a separate, stricter gate. Only Assistant responses with the existing trusted, response-bound completion evidence may produce protocol candidates.
5. Make each capture stage observable: gate evaluation, send attempt, background acceptance/rejection, and storage result, correlated by response ID and content hash.
6. Keep existing response-control inventory observations non-authoritative.

## Non-goals and safety invariants
- Do not infer completion from missing Stop controls, elapsed time, DOM quietness, stable hashes, toolbar controls, page-level Composer state, detach/reattach, or temporal proximity.
- Do not weaken or replace `hasConfirmedCompletionEvidence` for protocol eligibility.
- Do not execute Native Host actions or submit tasks as a side effect of capture.
- Do not automatically send or insert content into ChatGPT.
- Do not store duplicate entries for each content mutation; update the existing response record.
- Do not change the existing protocol marker requirements or task policy gates.

## Intended data flow
1. Content reader identifies a message and computes its response ID, content, hash, and observed generation/completion state.
2. Capture gate checks only that the record is structurally valid and has a stable response ID, supported role, and capturable content snapshot. Completion is metadata, not a persistence prerequisite.
3. Publisher sends `RESPONSE_UPSERT` for a new response or changed content hash. Existing acknowledgement/in-flight/retry protections remain effective.
4. Background validates sender and record shape, then upserts by response ID and persists the snapshot.
5. Protocol parser runs independently and returns no candidate unless the existing trusted completion evidence and protocol validation rules are satisfied.
6. Diagnostics expose the outcome at each boundary without recording response body text.

## Required tests
- User message with `not_applicable` completion is persisted.
- Assistant message with `unconfirmed` completion is persisted but yields no protocol candidate.
- Assistant message marked `streaming` is persisted as a snapshot but yields no protocol candidate.
- Confirmed Assistant response follows the existing protocol gate unchanged.
- Same response ID + changed hash updates one record; same ID + same hash does not duplicate.
- Invalid sender, malformed response ID, unsupported role, or invalid record is rejected.
- Background storage failure is returned to the content sender and visible in diagnostics.
- Content-to-background acknowledgement and sidebar storage refresh are verified.
- No diagnostic event includes response body text.

## Acceptance criteria
- A local Firefox test shows the response count increasing for a user message and an Assistant response even when completion is `unconfirmed`.
- The stored Assistant record clearly retains `unconfirmed`; this is not presented as completed.
- Protocol candidates remain blocked for `unconfirmed` and `streaming` records.
- Existing focused Node tests and the full Python regression suite pass.
- Extension build and manifest validation pass.
- The user verifies the response list updates in Firefox before this stage is closed.

## Implementation order
1. Add regression tests reproducing the current capture gate failure.
2. Separate capture eligibility from protocol eligibility in the content publisher.
3. Verify background upsert validation and acknowledgement/error propagation.
4. Add bounded, privacy-safe capture pipeline diagnostics.
5. Run focused tests, full regression, build, manifest validation, and Firefox acceptance.
