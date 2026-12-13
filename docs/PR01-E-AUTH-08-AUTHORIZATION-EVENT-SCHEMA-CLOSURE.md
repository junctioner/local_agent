# PR01-E-AUTH-08 — Authorization Event Schema Closure

**Status:** Approved design amendment (user decision recorded 2026-12-11)  
**Scope:** PR01-E design only. No runtime implementation.  
**Authority:** `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §5.2.1 is the sole field-level event contract; `docs/M2.9.5-AUTHORIZATION-CONFIRMATION-AND-CREDENTIAL-SERVICES-DESIGN.md` defines authorization workflow and UoW semantics; `docs/M2.7.2-HUMAN-AUTHORIZATION-DESIGN.md` defines human confirmation semantics; `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` defines event envelope and transaction metadata.

## 1. Purpose

Close three specification gaps found while preparing the 11 authorization event schemas:

1. Map `replay_type` values to applicable association identifiers.
2. Map event-level `cancel_stage` values to Challenge stages.
3. Resolve the contradictory snapshot/prompted Unit-of-Work checklist wording.

This document is a proposed normative clarification. It does not silently amend the authoritative catalog; acceptance should be reflected in the controlling design documents before implementation.

## 2. Existing authorization event catalog

The 11 event types remain unchanged:

- `authorization.requested`
- `authorization.prompted`
- `authorization.risk_acknowledged`
- `authorization.confirmed`
- `authorization.cancelled`
- `authorization.expired`
- `authorization.issued`
- `authorization.consumed`
- `authorization.revoked`
- `authorization.denied`
- `authorization.replay_rejected`

No event name, envelope association, existing required payload field, or event status is removed or renamed by this amendment.

## 3. replay_type association rules

### 3.1 Existing contract

The authoritative event catalog requires `authorization_request_id` for every `authorization.replay_rejected` event and allows `token_id` and/or `challenge_id` when applicable. The enum catalog defines exactly:

- `duplicate_consumption`
- `challenge_replay`
- `credential_replay`

Unknown values must be rejected.

### 3.2 Proposed conditional association matrix

| replay_type | Required association | Meaning |
|---|---|---|
| `duplicate_consumption` | `token_id` | A repeated attempt to consume the same capability token. |
| `challenge_replay` | `challenge_id` | Reuse of a one-time challenge submission, including submission against an already-consumed or invalidated challenge. |
| `credential_replay` | `token_id` | Presentation of an expired/revoked credential, or a consumed credential in a credential-validation context that is not a repeated consume operation. |

Rules:

- `authorization_request_id` is always required.
- The association required by the selected `replay_type` must be present and non-empty.
- Classification is based on the rejected operation, not merely the terminal token state. If the operation is a second consume attempt for the same token after a successful consume, classify it as `duplicate_consumption`. Use `credential_replay` for an expired/revoked credential or for a consumed credential presented to a credential-validation path other than the consume operation. This precedence prevents one observed operation from being classified as both types.
- `challenge_replay` identifies reuse of a one-time challenge and requires `challenge_id`; it must not be used for token-only replay.
- An unrelated association must not be fabricated merely to satisfy the schema.
- Additional association fields may be present only when the event's actual rejected operation identifies them and the envelope contract permits them.
- Unknown `replay_type` values fail closed.
- The schema validates presence and shape; Domain/Application validation must verify that the referenced token or challenge belongs to the same authorization request and that the replay classification matches the observed operation.
- A replay event is a rejection record. It must not mutate a token back to ISSUED, revive a challenge, or advance authorization state.

**Approval record:** This mapping was not fully enumerated in the original field-level catalog. It is an explicit design clarification derived from the event names and documented semantics, and was approved by the user on 2026-12-11. It is a normative amendment, not a claim that the original catalog already stated the full matrix.

## 4. cancel_stage to Challenge stage mapping

### 4.1 Distinct vocabularies

The event enum `cancel_stage` contains:

- `authorization_request`
- `risk_notice`
- `confirmation`

The Challenge model uses:

- `risk_notice`
- `single_confirmation`
- `final_confirmation`

These values represent different abstraction levels and must not be conflated.

### 4.2 Proposed mapping

| Event `cancel_stage` | Challenge stage / workflow point | Applicability |
|---|---|---|
| `authorization_request` | No active stage-specific Challenge is required | Request established but no stage-specific confirmation interaction is underway. |
| `risk_notice` | `risk_notice` | R3/R4 first-stage risk notice. |
| `confirmation` | `single_confirmation` or `final_confirmation` | R1/R2 single confirmation, or R3/R4 final confirmation. |

Rules:

- `authorization_request` is a request-level cancellation, not a synonym for a challenge ID.
- `risk_notice` is valid only for the R3/R4 first-stage flow.
- `confirmation` covers either confirmation Challenge stage; the specific Challenge is identified by the event's actual context and is not encoded by inventing a new enum value.
- Cancellation is permitted only before credential issuance.
- A user cancellation after issuance must be represented by `authorization.revoked` with the appropriate reason code; it must not be represented as `authorization.cancelled`.
- A cancellation event must not claim a Challenge stage that was never created or entered.
- The event-level `cancel_stage` remains limited to the three existing enum values. No new enum value is introduced here.

**Approval record:** The mapping is consistent with the documented Challenge lifecycle and was explicitly approved by the user on 2026-12-11 for use in the PR01-E schema catalog.

## 5. Snapshot persistence and prompted-event UoW

### 5.1 Normative ordering

The detailed transaction semantics in M2.9.5 §10.3, together with §§6.4, 8 and 9, establish this ordering:

1. Host renders and validates the immutable risk notice snapshot or confirmation view.
2. Host persists the snapshot/view before sending any display DTO to the Extension.
3. Host sends the display DTO to the Extension.
4. Extension returns a presentation report.
5. Host validates challenge, stage, digest, UI session, Host session, timing and presentation completeness.
6. Host commits `authorization.prompted` and the corresponding authorization state projection in the same UoW.

The snapshot persistence and `authorization.prompted` event **must not** be described as one UoW: the presentation report does not exist until after the snapshot has been persisted and sent to the Extension.

### 5.2 Failure behavior

If step 6 fails:

- The immutable snapshot/view remains as an unconfirmed-presentation orphan record.
- The Challenge is immediately invalidated.
- Authorization state does not advance.
- No `authorization.prompted` event is considered committed.
- No confirmation, credential issuance, or execution authorization may proceed from that failed presentation.
- Recovery must not fabricate a successful presentation event or reuse the invalidated Challenge.

### 5.3 Required checklist correction

Any checklist item stating that the snapshot and `authorization.prompted` must be committed in the same UoW is contradictory and must be replaced with:

> Snapshot/view persistence occurs before Extension presentation. After a validated presentation report is received, `authorization.prompted` and its authorization state projection are committed in one UoW. If that UoW fails, the snapshot remains an unconfirmed immutable orphan, the Challenge is invalidated, and authorization state does not advance.

This follows M2.9.5 §10.3 and does not change the event catalog.

## 6. Schema and Domain validation boundary

JSON Schema should enforce:

- Exact enum values for `replay_type` and `cancel_stage`.
- Required base association identifiers.
- Conditional association presence for `replay_type`.
- Prohibition of unknown payload properties.
- Field types, formats, lengths and timestamp representation as defined by the common event contract.

Domain/Application validation must additionally enforce:

- Referenced challenge/token ownership by the authorization request.
- Replay classification against the observed operation and persisted token/challenge state.
- Cancellation stage applicability to the current authorization flow and Challenge lifecycle.
- Pre-issuance-only cancellation.
- Post-issuance cancellation as revocation.
- No authorization state transition on failed UoW.
- No credential issuance from an orphan snapshot or invalidated Challenge.

Schema validation alone is not sufficient to prove event ordering, ownership, transaction atomicity, or state-machine legality.

## 7. Security invariants retained

- Unknown event types, versions, enum values, malformed associations, or inconsistent references fail closed.
- `authorization.prompted` records a validated presentation report; it does not prove the user read or understood the content.
- `authorization.risk_acknowledged` and `authorization.confirmed` remain separate user interactions for R3/R4.
- No event stores token secret, nonce plaintext, HMAC key, or full credential material.
- No challenge or credential is revived after replay, cancellation, expiry, revocation, or Host session loss.
- `execution_enabled=false`; all executors remain disabled.
- This design amendment does not implement or activate any execution path.

## 8. Acceptance checklist

- [x] User explicitly approved the `replay_type` → association mapping in §3.2 on 2026-12-11.
- [x] User explicitly approved the `cancel_stage` → Challenge stage mapping in §4.2 on 2026-12-11.
- [x] Correct the contradictory M2.9.5 §15.4 checklist wording to match §5.1–§5.3 (updated in this PR).
- [ ] Confirm M2.7.3 §5.2.1 remains the sole field-level event contract.
- [ ] Confirm the 11 authorization event names and existing field requirements remain unchanged.
- [ ] Add positive and negative schema/Domain test cases for each conditional branch during PR01-E implementation, including the `duplicate_consumption` versus `credential_replay` precedence cases.
- [ ] Keep WP00 E1 implementation gate closed until Windows 11 Python 3.12 local acceptance is complete.

## 9. Scope boundary and next step

This is a design-only amendment. It does not create JSON Schema files, a Registry, a Manifest, runtime validators, database changes, or Host/Extension behavior changes.

The M2.9.5 §15.4 checklist correction is included in this PR. Both proposed mappings were explicitly approved by the user on 2026-12-11. Treat the conditional association and lifecycle rules in §§3.2 and 4.2 as accepted design decisions for the PR01-E event schema catalog. This approval does not authorize PR merge or waive the WP00 E1 implementation gate.


## 10. Explicit approval record

On 2026-12-11, the user explicitly approved both authorization mapping proposals:

- `cancel_stage`: approved — `authorization_request` means request-level cancellation before any stage-specific Challenge exists; `risk_notice` maps to the R3/R4 `risk_notice` Challenge; `confirmation` maps to R1/R2 `single_confirmation` or R3/R4 `final_confirmation`. Cancellation is pre-issuance only; post-issuance cancellation is `authorization.revoked`.
- `replay_type`: approved — `duplicate_consumption` requires `token_id` for a repeated consume operation after successful consumption; `challenge_replay` requires `challenge_id` for reuse of a used/expired/invalidated/non-current Challenge; `credential_replay` requires `token_id` for a non-consume credential-validation operation rejected due to an expired/revoked/otherwise invalid credential, including a consumed credential outside the consume operation. Classification is based on the rejected operation, not terminal token state alone.

The approval is limited to these design mappings. It does not approve merging PR #102, authorize implementation ahead of WP00 E1, or enable any executor or production credential path.
