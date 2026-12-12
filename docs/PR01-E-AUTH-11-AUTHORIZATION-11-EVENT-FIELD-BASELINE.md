# PR01-E-AUTH-11 — Authorization 11-Event Field-Level Schema Baseline

**Status:** Field-level baseline complete; both conditional association mappings approved 2026-12-11; shared type-registry clarifications remain  
**Scope:** Design baseline only. No JSON Schema files or runtime implementation.

## 1. Authority and method

- `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §5.2.1 is the sole authoritative field-level event catalog.
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §§4.4–4.5 defines shared field types, enum allowlists, envelope associations, and transaction metadata.
- `docs/M2.9.5-AUTHORIZATION-CONFIRMATION-AND-CREDENTIAL-SERVICES-DESIGN.md` defines authorization workflow, lifecycle, and UoW semantics.
- `docs/M2.7.2-HUMAN-AUTHORIZATION-DESIGN.md` defines Challenge and human-confirmation stages.

This document transcribes the existing event field requirements and the user-approved conditional association clarifications. It does not add event names or payload fields to the authoritative catalog.

## 2. Shared schema rules for all 11 events

1. Validate the event envelope separately from the event payload. Envelope association IDs are not silently copied into payload properties.
2. Reject unknown payload properties (`additionalProperties=false` or an equivalently strict approved construct).
3. Apply the common OpaqueId, digest, UTC timestamp, integer, and Domain Enum constraints from M2.9.6 §4.4.
4. Use the exact closed enum allowlists. In particular:
   - `risk_level`: R0–R5
   - `confirmation_level`: none, single, double
   - `prompt_stage`: risk_notice, confirmation
   - `cancel_stage`: authorization_request, risk_notice, confirmation
   - `expiration_stage`: request, credential
   - `replay_type`: duplicate_consumption, challenge_replay, credential_replay
5. Stable `reason_code` values come from the unified Domain allowlist; do not invent a local per-schema free-text reason list.
6. Cross-event ownership, event ordering, one-time use, state transitions, and UoW atomicity are Domain/Application invariants, not facts that JSON Schema alone can prove.
7. No payload may contain token secret, nonce plaintext, HMAC key, or full credential material.

## 3. Event-by-event field baseline

### 3.1 `authorization.requested`

- Envelope associations: `task_id`, `authorization_request_id`.
- Required payload: `risk_level`, `confirmation_level`, `task_digest`.
- Types: OpaqueId associations; risk/confirmation Domain Enums; task digest per shared digest type.
- Outcome: accepted.
- Invariants: authorization_request_id is unique; request and task/authorization projections commit in the same UoW.
- Schema conditionality: none identified in the field catalog.

### 3.2 `authorization.prompted`

- Envelope associations: `task_id`, `authorization_request_id`, `challenge_id`.
- Base required payload: `prompt_stage`, `ui_session_id`, `observed_at_utc`.
- If `prompt_stage=risk_notice`, require `risk_notice_snapshot_id`, `risk_notice_schema_version`, `template_version`, `locale`, `risk_notice_digest`.
- If `prompt_stage=confirmation`, require `confirmation_view_id`, `confirmation_view_schema_version`, `template_version`, `locale`, `confirmation_view_digest`.
- For R3/R4 final confirmation, additionally require `source_risk_notice_snapshot_id`, `source_risk_notice_digest`.
- Types: OpaqueId for IDs; UtcTimestamp for observed_at_utc; PrefixedDigest for risk_notice_digest/confirmation_view_digest; SchemaVersion (positive integer) for risk_notice_schema_version/confirmation_view_schema_version; template_version uses a controlled version value whose exact format must be resolved in the shared Version Value Object contract.
- Outcome: observed.
- Invariants: challenge+stage deduplication; snapshot/view IDs globally unique and non-reusable; event records validated presentation report, not proof the user read the content.
- Schema conditionality: stage branches must be mutually exclusive. The R3/R4 final-confirmation source-risk fields require Domain context (risk level + final Challenge stage); schema may express only the locally available discriminators.

### 3.3 `authorization.risk_acknowledged`

- Envelope associations: `task_id`, `authorization_request_id`, `challenge_id`.
- Required payload: `risk_level`, `task_digest`, `prompt_event_id`, `risk_notice_snapshot_id`, `risk_notice_schema_version`, `template_version`, `locale`, `risk_notice_digest`, `ui_session_id`, `challenge_result`.
- Types: risk_level Domain Enum; task_digest is HexDigest; risk_notice_digest is PrefixedDigest; IDs OpaqueId; risk_notice_schema_version is positive integer SchemaVersion; template_version is a controlled version value pending exact shared format; challenge_result fixed to `verified`.
- Outcome: verified.
- Invariants: R3/R4 only; R2 forbidden; challenge is single-use; must reference the same task, authorization request, challenge, UI session, risk_notice prompted event, and immutable snapshot; does not prove actual reading or understanding.
- Schema conditionality: fixed challenge_result; risk-level exclusion and same-record references require Domain validation.

### 3.4 `authorization.confirmed`

- Envelope associations: `task_id`, `authorization_request_id`, `challenge_id`.
- Required payload: `confirmation_level`, `task_digest`, `policy_version`, `prompt_event_id`, `confirmation_view_id`, `confirmation_view_schema_version`, `template_version`, `locale`, `confirmation_view_digest`, `ui_session_id`.
- R3/R4 additionally require `source_risk_notice_snapshot_id`, `source_risk_notice_digest`.
- Types: confirmation_level Domain Enum; task_digest is HexDigest; confirmation_view_digest and source_risk_notice_digest are PrefixedDigest; IDs OpaqueId; confirmation_view_schema_version is positive integer SchemaVersion; policy_version/template_version are controlled version values pending exact shared format; challenge_result is not a field in this event.
- Outcome: verified.
- Invariants: single-use challenge; must reference same task/request/challenge/UI session confirmation prompt and same immutable confirmation view; R3/R4 source risk snapshot must match; click report is input, not proof of reading.
- Schema conditionality: R3/R4 branch fields are required only in that branch; challenge/view ownership and prompt linkage require Domain validation.

### 3.5 `authorization.cancelled`

- Envelope associations: `task_id`, `authorization_request_id`.
- Required payload: `cancel_stage`, `reason_code`.
- Types: cancel_stage closed enum; reason_code stable Domain ReasonCode.
- Outcome: accepted.
- Invariants: pre-issuance only; authorization request terminal and idempotent. After issuance, cancellation is `authorization.revoked`, not this event.
- Schema conditionality: cancel_stage exact enum is schema-level. The approved mapping is authorization_request before any stage-specific Challenge exists, risk_notice for the R3/R4 risk_notice stage, and confirmation for R1/R2 single_confirmation or R3/R4 final_confirmation. Domain validation enforces active-stage legality and pre-issuance-only cancellation; post-issuance cancellation is revocation.

### 3.6 `authorization.expired`

- Base envelope associations: `task_id`, `authorization_request_id`.
- Credential-expiration branch additionally requires `token_id`.
- Required payload: `expiration_stage`, `expired_at_utc`, `deadline_utc`.
- Types: expiration_stage closed enum; timestamps UtcTimestamp; IDs OpaqueId.
- Outcome: verified.
- Invariants: request ID + stage or token_id unique; irreversible.
- Schema conditionality: `expiration_stage=request` must forbid token_id; `expiration_stage=credential` must require token_id. Request/credential deadline correspondence and actual expiry decision require Domain/Clock validation.

### 3.7 `authorization.issued`

- Envelope associations: `task_id`, `authorization_request_id`, `token_id`.
- Required payload: `task_digest`, `resource_digest`, `policy_version`, `expires_at_utc`, `max_uses`.
- Types: digests per shared digest registry; expires_at_utc UtcTimestamp; max_uses fixed integer 1.
- Outcome: verified.
- Invariants: token_id unique; event exists only after credential and token state successfully persist; never store token secret.
- Schema conditionality: `max_uses=1` is a constant constraint.

### 3.8 `authorization.consumed`

- Envelope associations: `task_id`, `authorization_request_id`, `token_id`, `execution_attempt_id`.
- Required payload: `idempotency_key_digest`, `attempt_created_event_id`, `idempotency_key_event_id`, `start_intent_event_id`, `task_state_changed_event_id`, `transaction_id`.
- Types: digest per shared digest registry; event IDs OpaqueId; transaction_id OpaqueId.
- Outcome: verified.
- Invariants: token single-use; event is visible only after the complete SQLite transaction commits; attempt, idempotency key, start intent, task state event, and projections commit in the same transaction.
- Schema conditionality: payload `transaction_id` must equal envelope `transaction_id`; schema shape can enforce OpaqueId, but equality and transaction membership require envelope-aware validation/Domain checks.

### 3.9 `authorization.revoked`

- Envelope associations: `task_id`, `authorization_request_id`, `token_id`.
- Required payload: `reason_code`, `revoked_at_utc`.
- Types: stable Domain ReasonCode; revoked_at_utc UtcTimestamp; IDs OpaqueId.
- Outcome: verified.
- Invariants: only an issued, unconsumed token may transition ISSUED→REVOKED; transition occurs once; event and authorization projection share a UoW.
- Schema conditionality: none identified in the field catalog; token state and prior consumption require Domain validation.

### 3.10 `authorization.denied`

- Envelope associations: `task_id`, `authorization_request_id`.
- Required payload: `reason_code`, `policy_version`.
- Types: stable Domain ReasonCode; policy_version common version representation.
- Outcome: rejected.
- Invariants: authorization request terminal and idempotent; event and authorization projection share a UoW.
- Schema conditionality: none identified in the field catalog.

### 3.11 `authorization.replay_rejected`

- Required envelope association: `authorization_request_id`.
- Conditional envelope associations: `token_id` and/or `challenge_id` only when applicable.
- Required payload: `replay_type`, `reason_code`.
- Types: replay_type closed enum; reason_code stable Domain ReasonCode; association IDs OpaqueId.
- Outcome: rejected.
- Invariants: request_id/nonce deduplication; replay rejection must not revive token/challenge or advance authorization state.
- Schema conditionality: the approved mapping is duplicate_consumption→required token_id, challenge_replay→required challenge_id, and credential_replay→required token_id. Classification is based on the rejected operation: a second consume after successful consumption is duplicate_consumption; a non-consume credential-validation operation using an expired/revoked/otherwise invalid credential is credential_replay. Domain validation checks ownership, persisted state, and operation classification.

## 4. Cross-event invariants and validation ownership

| Invariant | Schema layer | Domain/Application layer |
|---|---|---|
| Exact required keys, types, enum values, unknown-key rejection | Enforce | Recheck at trusted boundary as needed |
| Stage-dependent prompted fields | Enforce local conditional branches | Verify risk level, challenge stage, view/snapshot ownership |
| Risk acknowledgement R3/R4 only | Validate field shapes | Enforce risk-level and state-machine legality |
| Confirmation view/prompt binding | Validate IDs and digest shape | Verify exact record ownership and source snapshot |
| Cancel stage matches lifecycle | Validate enum and approved conditional meaning | Enforce current active stage and pre-issue restriction |
| Expiration branch token association | Enforce required/forbidden token_id | Verify authoritative deadline and token state |
| Issued max_uses=1 | Enforce constant | Verify token creation and persistence transaction |
| Duplicated envelope associations (task_id, request_revision, authorization_request_id, execution_attempt_id, transaction_id) | Shared envelope-aware validator enforces exact equality whenever repeated in payload | Verify complete transaction group, ownership and projections |
| Revocation only issued/unconsumed | Not provable from isolated payload | Enforce token state transition |
| Replay association mapping | Enforce approved conditional token_id/challenge_id branch | Verify operation classification, ownership, replay state |
| UoW atomicity and ordering | Not provable from JSON document | Enforce in TransactionCoordinator/Domain workflow |

## 5. Remaining type-registry and validation blockers

1. **Version-field representation:** `schema_version`, `risk_notice_schema_version`, and `confirmation_view_schema_version` are positive integer SchemaVersion values. The exact controlled format for `policy_version` and `template_version` must be defined by the shared Version Value Object; do not invent a local regex.
2. **ReasonCode registry:** use the complete versioned Domain allowlist. The examples in M2.9.5 are not a closed list.
3. **Envelope-aware validation:** M2.9.6 §4.5 requires exact equality for every duplicated `task_id`, `request_revision`, `authorization_request_id`, `execution_attempt_id`, and `transaction_id` between payload and envelope. A shared validator and positive/negative tests are required.
4. **Digest precision:** `task_digest` is HexDigest; `risk_notice_digest`, `confirmation_view_digest`, and `source_risk_notice_digest` are PrefixedDigest. Do not treat the latter as OpaqueId despite its placement in the M2.9.6 “other identifiers” row.
5. **Installation ID:** `installation_id` is an InstallationId/OpaqueId identity, not a version field; resolve the inconsistent M2.9.6 §4.4 grouping before Schema Registry freeze.

The `cancel_stage` and `replay_type` decisions are approved and are no longer blockers.

## 6. Baseline conclusion

The 11 authorization events have a complete transcription of their authoritative associations, payload fields, outcome labels, and documented invariants. Both previously proposed conditional association mappings were explicitly approved by the user on 2026-12-11 and are normative for PR01-E schema design.

The authorization field baseline is closed for field inventory and approved conditionality. Schema generation remains blocked on the shared type-registry clarifications and shared envelope-aware validation identified in AUTH-14; no implementation schema may guess unresolved version formats or ReasonCode values.

## 7. Scope and safety

This document creates no JSON Schema, manifest, registry, validator, database migration, Host behavior, Extension behavior, or execution path.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. `execution_enabled=false`; all executors remain disabled.
