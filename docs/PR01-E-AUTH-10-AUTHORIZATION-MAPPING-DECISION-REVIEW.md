# PR01-E-AUTH-10 — Authorization Mapping Decision Review

**Status:** Decision closed — both mappings explicitly approved by user on 2026-12-11  
**Scope:** PR01-E authorization event contract only. No implementation.

## 1. Review objective

Re-check the two proposed AUTH-08 mappings against the controlling authorization and audit documents. The purpose is to distinguish requirements already established by the sources from choices that still require an explicit design decision.

## 2. Source findings

### 2.1 Replay classification

- M2.7.3 §5.2.1 defines `authorization.replay_rejected` as rejection of duplicate consumption, expired challenge, or credential replay. It requires `authorization_request_id`, conditionally associates `token_id`/`challenge_id`, and carries `replay_type` plus `reason_code`.
- M2.9.6 §4.4.1 defines the closed enum: `duplicate_consumption`, `challenge_replay`, `credential_replay`.
- M2.9.5 §13 explicitly requires rejection plus `authorization.replay_rejected` for replay of consumed/expired/revoked challenges; it does not define the full token/challenge association matrix.
- M2.7.2 §4.2 and M2.9.5 §§8–9 establish one-time challenges and distinct `risk_notice`, `single_confirmation`, and `final_confirmation` stages.

### 2.2 Recommended replay mapping

| replay_type | Required association | Recommended operational meaning |
|---|---|---|
| `duplicate_consumption` | `token_id` | The Host receives a second consume operation for a token whose successful consumption is already committed. |
| `challenge_replay` | `challenge_id` | A previously used, expired, invalidated, or otherwise non-current one-time challenge is submitted again. |
| `credential_replay` | `token_id` | A credential is presented to a credential-validation/authorization path but is rejected because it is expired, revoked, or otherwise no longer valid; exclude the repeated-consume operation above. |

Classification rule: classify by the rejected operation, not by token terminal state alone. A second consume attempt after successful consumption is always `duplicate_consumption`; a non-consume credential-validation attempt using a consumed/expired/revoked credential is `credential_replay`. This makes the two types mutually exclusive at the operation level.

The schema can require the conditional identifier. Domain/Application logic must verify identifier ownership, current persisted state, and classification against the actual rejected operation. It must not fabricate an unrelated identifier.

**Assessment:** This is the most consistent deterministic mapping supported by the event names and workflow semantics, but the exact association matrix is not stated verbatim in the authoritative event catalog. It remains a proposed normative clarification until approved.

## 3. Cancellation stage mapping

The event enum is closed to `authorization_request`, `risk_notice`, and `confirmation` (M2.9.6 §4.4.1). The Challenge stage vocabulary is `risk_notice`, `single_confirmation`, and `final_confirmation` (M2.9.5 §7 and §8).

| cancel_stage | Recommended meaning | Constraint |
|---|---|---|
| `authorization_request` | Request-level cancellation before a stage-specific Challenge is active | Do not invent or require a challenge_id solely for this value. |
| `risk_notice` | Cancellation during the R3/R4 risk-notice stage | Challenge stage must be `risk_notice`. |
| `confirmation` | Cancellation during R1/R2 `single_confirmation` or R3/R4 `final_confirmation` | Actual active Challenge must identify which workflow stage occurred. |

Cancellation remains pre-issuance only. After issuance, user cancellation is a revocation, not `authorization.cancelled` (M2.7.2 §4.2; M2.9.5 §§11 and 13).

**Assessment:** The three-value mapping is consistent with the two vocabularies and state machine, but the request-level timing boundary should be explicitly ratified. In particular, `authorization_request` should mean no stage-specific challenge has yet been created; once any stage-specific challenge exists, the corresponding stage value should be used.

## 4. UoW checklist correction

M2.9.5 §10.3 is explicit:
1. Persist the immutable risk/confirmation snapshot before sending the UI DTO.
2. Receive and validate the Extension presentation report.
3. Commit `authorization.prompted` and the authorization state projection together.
4. If that UoW fails, retain the immutable snapshot as an unconfirmed orphan, invalidate the Challenge, do not advance authorization state, and do not issue a credential.

The contradictory M2.9.5 §15.4 checklist line has been corrected on the AUTH-08 branch to match §10.3. No ambiguity remains on this point.

## 5. Decision status

| Item | Review result | Status |
|---|---|---|
| Replay type → association mapping | Recommended operation-based mapping in §2 approved by user on 2026-12-11 | Approved |
| cancel_stage → Challenge stage mapping | Recommended lifecycle mapping in §3 approved by user on 2026-12-11 | Approved |
| Snapshot/prompted UoW ordering | Explicitly settled by M2.9.5 §10.3; §15.4 corrected | Closed |

## 6. Consequences for PR01-E

Following the user's explicit approval of both mappings on 2026-12-11:
- Add conditional association constraints to the 11-event authorization schema catalog.
- Add Domain-level tests for token/challenge ownership and replay classification precedence.
- Add cancellation-stage/state-machine tests.
- Preserve the M2.7.3 §5.2.1 event field catalog as the sole field-level source of truth.
- Do not add new event types, enum values, payload fields, or envelope associations without a separate design amendment.

No schema files, Registry, Manifest, validator, database, Host, or Extension implementation is created by this review.

## 7. Implementation gate and safety

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. This design work does not waive that gate.

`execution_enabled=false`; all executors remain disabled. No process execution, production credential issuance/consumption, or external side effect is introduced.


## 8. Explicit user decision

The user decision received on 2026-12-11 was: **`cancel_stage`: approved; `replay_type`: approved.** The approved rules are the complete mappings and boundary conditions stated in §§2–3 above. These decisions close the two design-review questions; they do not authorize PR merge or waive the WP00 E1 Windows 11 + Python 3.12 local acceptance prerequisite. Runtime execution and production credential paths remain disabled.
