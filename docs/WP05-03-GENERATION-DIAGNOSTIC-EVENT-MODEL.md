# WP05-03.1 — Generation Diagnostic Event Model

Status: design contract; no completion rule is introduced by this document.

## 1. Purpose and safety boundary

CLEA needs a passive, response-scoped history of what the ChatGPT page exposed while an assistant response was being rendered. The history is diagnostic telemetry, not a completion detector.

The model MUST keep these concepts separate:

- `capture_status`: whether CLEA observed and recorded a response.
- `generation_state`: the best current lifecycle observation (`unknown`, `streaming`, `completion_candidate`, `completed`, `interrupted`, `failed`).
- `completion_status`: the existing publication/parser gate (`confirmed` or `unconfirmed`).
- `event_kind`: a fact observed by the diagnostic observer.
- `signal_assessment`: how a future rule engine classifies an observation (`observation`, `candidate`, `trusted`). WP05-03.1 emits only `observation`; no DOM signal is trusted yet.

No event, mutation count, elapsed quiet period, stop-control disappearance, missing control, or static snapshot may independently set `completion_status=confirmed`.

Until a separately reviewed trusted-rule implementation exists, assistant responses remain `unconfirmed`. Publisher and Parser fail-closed behavior remains unchanged.

## 2. Event envelope

Every event is an immutable, response-scoped record:

```json
{
  "schema_version": 1,
  "session_id": "page-session-id",
  "event_id": "page-session-id:42",
  "sequence": 42,
  "captured_at": "2026-12-19T00:00:00.000Z",
  "response_id": "assistant:stable-message-id",
  "conversation_id": "conversation-id-or-null",
  "content_hash": "hash-of-current-captured-content",
  "event_kind": "dom_attribute_changed",
  "source": "mutation_observer",
  "scope": {
    "relation": "response|response_ancestor|response_action_region|page",
    "depth": 1,
    "element": {
      "tag": "BUTTON",
      "attributes": {
        "data-testid": "stop-button",
        "aria-label": "Stop generating"
      }
    }
  },
  "change": {
    "attribute_name": "aria-label",
    "old_value": "Stop generating",
    "new_value": null,
    "added_element_count": 0,
    "removed_element_count": 1
  },
  "signal_assessment": "observation"
}
```

The example is illustrative. Values are bounded and must come from allowlisted metadata only. Missing values are `null`; do not infer them.

### Required fields

- `schema_version`: integer, initially `1`.
- `session_id`: random per page lifetime; not a user or account identifier.
- `event_id`: unique within the page session.
- `sequence`: strictly increasing integer within the page session.
- `captured_at`: ISO timestamp for diagnostics only; never used as completion proof.
- `response_id`: stable response identity. Events that cannot be associated with one response use `null` and are page-level context only.
- `conversation_id`: current conversation identifier when available.
- `content_hash`: hash of the corresponding captured response content at event time; nullable if no response snapshot exists.
- `event_kind`: one of the bounded kinds below.
- `source`: `mutation_observer`, `initial_snapshot`, `rescan`, or `lifecycle`.
- `scope`: relationship of the changed element to the response, with bounded depth and allowlisted metadata.
- `change`: bounded structural delta; fields not applicable to the event kind are omitted.
- `signal_assessment`: `observation` in this phase.

## 3. Event kinds

WP05-03.1 recognizes only observations, not completion conclusions:

| event_kind | Meaning |
|---|---|
| `observer_attached` | Observer began watching the response scope. |
| `initial_snapshot` | First bounded structural snapshot for this response. |
| `dom_child_list_changed` | Child nodes were added or removed in a response-related scope. |
| `dom_attribute_changed` | An allowlisted attribute changed. |
| `response_content_fingerprint_changed` | Reader produced a different content hash for the same response identity. |
| `response_identity_changed` | A response node was replaced or its stable identity changed; start a new response record rather than carrying evidence forward. |
| `related_control_snapshot` | A bounded snapshot of controls in the response action region or nearest relevant ancestor. |
| `response_detached` | Response node left the observed document. |
| `response_reattached` | Same response identity became observable again. |
| `observer_disconnected` | Observation stopped because the scope was removed or the page lifecycle ended. |
| `diagnostic_overflow` | Bounded event buffer discarded older entries. |

A global page control may be recorded as page-level context, but MUST NOT be attached to a response as a positive completion signal unless a later independently reviewed association rule proves the relationship. No such rule is defined here.

## 4. Scope and DOM metadata

The observer should inspect, in priority order:

1. The assistant response element itself.
2. A bounded chain of nearby ancestors, to discover response action regions.
3. Controls inside the nearest relevant action region.
4. Page-level indicators as context only.

Support varied DOM structures by recording the observed relationship and bounded metadata, rather than assuming a single container tag or fixed depth.

Allowed element metadata:

- tag name;
- a small allowlist of attributes: `data-testid`, `data-state`, `data-status`, `data-is-streaming`, `aria-busy`, `aria-live`, `aria-label`, `aria-disabled`, `disabled`, `role`, `type`;
- bounded class token summary only if needed (no arbitrary serialized class payload);
- relation and ancestor depth.

Attribute values must be truncated (maximum 160 characters) and normalized. Do not collect arbitrary attributes, element text, `innerText`, `textContent`, HTML, form values, URLs containing query data, or code contents.

For mutation events, record attribute name and bounded old/new values only for the allowlist. For child-list events, record counts and element summaries, never inserted/removed text.

## 5. Response identity and invalidation

- The key is `response_id`, not “last assistant message”.
- Each event is bound to the response identity and the content hash observed at that time.
- A changed content hash creates a new fingerprint observation and invalidates any future candidate evidence bound to the prior hash.
- A changed response identity starts a separate event stream. Never transfer events or a future completion decision between responses.
- If a response node is replaced but the stable response ID remains the same, record detach/reattach and resnapshot; do not assume continuity of completion state.
- Events with no stable response identity remain page-level diagnostics and cannot contribute to response completion.

## 6. Buffering, bounds, and privacy

Initial implementation defaults (constants, not product promises):

- maximum 200 events per page session;
- maximum 40 events per response in the retained ring buffer;
- maximum 30 summarized controls per snapshot;
- maximum 8 ancestor levels;
- maximum 160 characters per attribute value;
- deduplicate identical snapshots for the same response and content hash.

When the buffer evicts events, emit/update a `diagnostic_overflow` summary with the number discarded. Never silently imply that the retained history is complete.

The diagnostic export contains no response body, user prompt, code text, file content, raw HTML, account identifiers, or arbitrary page text. It may contain the response ID and conversation ID needed to correlate the diagnostic with the visible conversation; users explicitly copy the export.

## 7. State model

The observer records facts. A separate reducer may derive a diagnostic lifecycle:

- `unknown`: no meaningful observation yet.
- `streaming_observed`: a response-associated observation matches a known in-progress pattern, without asserting completion.
- `activity_changed`: relevant DOM changed; this is not equivalent to streaming or completion.
- `completion_candidate_observed`: a possible completion-related UI pattern was observed; it remains a candidate only.
- `detached`: response node is not currently attached.
- `observation_incomplete`: observer disconnected, buffer overflowed, or response identity could not be maintained.

This diagnostic lifecycle MUST NOT directly write `generation_state=completed` or `completion_status=confirmed`. A later trusted-rule engine must consume explicitly reviewed evidence and independently bind its result to `response_id` and `content_hash`.

## 8. Contract test matrix for implementation

The implementation must add tests for:

1. Events have required envelope fields, monotonically increasing sequence, unique event IDs.
2. Events from two assistant messages never cross-associate.
3. A response content-hash change is recorded and invalidates prior candidate evidence.
4. Replaced response nodes do not inherit completion evidence.
5. Multiple ancestor depths and multiple control-region structures are supported.
6. Global stop controls are page context unless response association is independently established.
7. Attribute allowlist is enforced; arbitrary attributes are excluded.
8. Mutation summaries never include text nodes, response text, code, HTML, or form values.
9. Ring-buffer limits and overflow accounting are deterministic.
10. Duplicate snapshots are coalesced without losing identity changes.
11. Observer disconnect/detach is explicit and cannot be interpreted as completion.
12. Static snapshots, quiet periods, stop-control disappearance, and missing controls never produce trusted evidence.
13. Export serialization is bounded and contains no private response content.
14. Diagnostic observations do not alter `completion_status`, Publisher gating, Parser gating, or task creation.

## 9. Delivery boundary

WP05-03.1 delivers this design contract only. It does not modify Reader, Publisher, Parser, Background, or the completion evidence validator. Implementation begins in WP05-03.2 after this contract is accepted by tests and reviewed against the existing capture architecture.
