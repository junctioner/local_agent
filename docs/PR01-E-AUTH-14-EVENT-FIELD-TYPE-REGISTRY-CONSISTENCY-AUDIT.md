# PR01-E-AUTH-14 — Event Field / Shared Type Registry Consistency Audit

**Status:** Design audit completed; implementation-facing clarifications recorded  
**Scope:** PR01-E design only. No JSON Schema, Registry, Manifest, validator, database, Host, Extension, or execution implementation.

## 1. Objective and authoritative sources

This audit compares the 70 unique event definitions in `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §5.2.1 with the shared field type registry and association rules in `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §§4.2–4.5, and the shared Value Objects / Enum / ReasonCode model in `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` §§3–5.

Additional cross-checks:
- `docs/M2.10.1-AUTHORITATIVE-CONTRACT-CLOSURE-DESIGN.md` §§2, 5–6 for result v2 and historical compatibility.
- `docs/M2.10.12-WP07-RESULT-V2-EVIDENCE-PIPELINE-DESIGN.md` §§2, 4–6, 7 for result/evidence source and attempt rules.
- `docs/PR01-E-AUTH-11-AUTHORIZATION-11-EVENT-FIELD-BASELINE.md` for the detailed authorization event field transcription.
- `docs/PR01-E-AUTH-08-AUTHORIZATION-EVENT-SCHEMA-CLOSURE.md` and AUTH-10 for the now-approved authorization conditional association mappings.

M2.7.3 §5.2.1 remains the sole field-level event catalog. This audit does not add or rename event types or payload fields.

## 2. Catalog and version-set integrity

The prior AUTH-12 catalog comparison established:
- 70 rows and 70 unique event_type values in M2.7.3 §5.2.1.
- 70 rows and 70 unique event_type values in the M2.9.6 normative mirror.
- No missing, extra, duplicate, or ordering-drifted event names.
- Group counts: task 6, policy 3, authorization 11, execution 33, result 4, evidence 4, host 2, audit 7.

Version policy:
- Current writable set: 63 event_type@v1 + 7 event_type@v2 = 70 current write versions.
- The seven current v2 events are three policy events and four result events.
- Historical read-only set: seven v1 validators (three policy + four result).
- Total registry/manifest entries: 77.
- Historical v1 payloads must not be backfilled, rewritten, or reinterpreted as current v2 payloads.

No discrepancy was found in the 70-event catalog count or version arithmetic.

## 3. Shared field-family crosswalk

The event catalog's field families map to the following shared types. A concrete event schema must still declare requiredness, bounds, enum applicability, and conditional branches; this table is not permission to use an unconstrained generic JSON value.

| Field family / representative fields | Shared type / rule | Schema or Domain responsibility |
|---|---|---|
| `task_id` | TaskId; preserve Task Protocol 1.0 format | Schema validates format; Host/Domain verifies task ownership |
| `request_id`, `authorization_request_id`, `challenge_id`, `token_id`, `execution_attempt_id`, `host_session_id`, `transaction_id`, `installation_id`, `result_id`, `evidence_id`, `event_id`, `root_id`, `prompt_event_id`, `attempt_created_event_id`, `idempotency_key_event_id`, `start_intent_event_id`, `task_state_changed_event_id`, and other registered object IDs | OpaqueId, except TaskId | Schema validates ASCII/length; Domain verifies existence, ownership, uniqueness, and relationship |
| `request_revision`, `previous_revision`, `attempt_no`, sequence/count fields | PositiveInt / UInt63 as specified per field; explicitly zero-capable counters remain nonnegative | Reject bool-as-int, floats, negative and out-of-range values |
| `occurred_at_utc`, `recorded_at_utc`, `observed_at_utc`, `expired_at_utc`, `expires_at_utc`, `deadline_utc`, `revoked_at_utc`, `started_at_utc`, `sent_at_utc` | UtcTimestamp: RFC 3339 UTC, exactly millisecond precision, trailing Z | Schema format validation plus Host Clock provenance |
| `task_digest`, `request_digest`, `policy_digest`, `resource_digest`, `payload_digest`, `result_digest`, `evidence_digest`, `idempotency_key_digest`, `policy_binding_digest`, `scope_digest`, `verification_digest`, etc. | HexDigest: 64 lowercase hex characters | Schema format; Domain binds digest to the declared canonical object |
| `risk_notice_digest`, `confirmation_view_digest`, `source_risk_notice_digest` | PrefixedDigest: `sha256:` + 64 lowercase hex characters | Schema format; Domain recomputes against immutable snapshot/view |
| `reason_code`, `unknown_reason`, `failure_reason`, `trust_reason`, `failed_check` | ReasonCode or the specific declared controlled enum | Schema binds to versioned Domain registry; never free text |
| `risk_level`, `confirmation_level`, `decision`, `prompt_stage`, `cancel_stage`, `expiration_stage`, `replay_type`, `source_type`, `verification_profile`, `side_effect_status`, state fields, and other enums | Event-specific Domain Enum allowlist | Never share a broad generic SourceType enum; validate per event and field |
| `actor_type`, envelope `source`, payload `source_type` | ActorType, EventSource/SourceId, and event-specific ResultSourceType/EvidenceSourceType respectively | These concepts are distinct and must not be conflated |
| `allow_candidate`, `digest_match`, `challenge_result`, `max_uses` | Boolean or fixed constant as specified; `challenge_result=verified`, `max_uses=1` | Exact type/constant in Schema; state semantics in Domain |
| `field_path` | SchemaFieldPath: 1–256 ASCII bytes, RFC 6901 JSON Pointer fragment | Schema validates syntax; redact and restrict to known Task Protocol fields |
| `process_identity_evidence`, `process_identity`, `last_observation`, `validation_summary`, `event_range`, `resource_summary` | Dedicated event-specific closed object schemas | No arbitrary dict; nested keys and value constraints are explicit |
| `evidence_ids`, `conflicting_evidence_ids`, `failed_checks`, `execution_blockers` | Bounded typed arrays; set-like collections are deduplicated and canonically sorted | Schema bounds and item types; Domain validates references and fixed policy rules |
| `replacement_interpretation` | Controlled text, maximum 1024 UTF-8 bytes | Must not contain commands, payloads, secrets, paths, or exception stacks |

### 3.1 Payload-wide limits

M2.9.6 §4.3 establishes the initial v1 limits, applicable to the event schemas unless a separately approved versioned contract says otherwise:
- payload JSON: maximum 64 KiB UTF-8;
- complete canonical event: maximum 128 KiB UTF-8;
- ordinary string: maximum 4096 UTF-8 bytes;
- array: maximum 256 items;
- object nesting depth: maximum 8;
- total nodes: maximum 2048;
- over-limit input is rejected, never silently truncated and marked valid.

The per-event schema must tighten limits where its semantics require it; it must not loosen these shared limits implicitly.

## 4. Confirmed consistency rules

### 4.1 Identifier and digest semantics

- `source_risk_notice_digest` is a PrefixedDigest, despite appearing in the M2.9.6 “other identifiers” row. The explicit PrefixedDigest exception controls; it is not an OpaqueId.
- `installation_id` is an installation-instance identifier in M2.7.3 §3.1 and M2.10.6 §3.1, not a version string. It must use the InstallationId/OpaqueId identity type.
- `task_digest` meaning is event-specific: task revision digest in task-receipt events; authorization task digest in authorization events. The field name alone does not determine its semantic object.
- Snapshot/view digests are recomputed from immutable snapshot/view content; shape validation alone is insufficient.
- Event IDs, transaction IDs, challenge IDs, token IDs, attempt IDs and other object IDs are identifiers, not secrets or authorization capabilities.

### 4.2 Envelope and payload association equality

M2.9.6 §4.5 requires every duplicated association value in a payload to equal the corresponding envelope column exactly:
- `task_id`;
- `request_revision`;
- `authorization_request_id`;
- `execution_attempt_id`;
- `transaction_id`.

This is a general event-store rule, not only an authorization-consumed special case. For `authorization.consumed`, payload `transaction_id` must equal envelope `transaction_id`; the same rule applies to any other event whose payload repeats one of the listed envelope fields.

A standalone payload JSON Schema cannot prove equality with the envelope. Implement one envelope-aware validation boundary and test each duplicated field. Do not create separate ad hoc equality implementations in event-specific validators.

### 4.3 Event-specific source types

The source registries are intentionally distinct:
- `task.received.source_type`: `extension_request`, `host_import`, `legacy_migration`;
- `result.*.source_type`: `host_internal`, `mock`, `executor_observation`, `imported`, `unknown`;
- `evidence.*.source_type`: `native_host`, `firefox_extension`, `user_interaction`, `executor_observation`, `imported`, `mock`, `chatgpt_dom`;
- envelope `source`: EventSource/SourceId allowlist;
- `actor_type`: ActorType allowlist.

A value valid for one event's source_type is not automatically valid for another event. `chatgpt_dom` remains untrusted and cannot produce Host-authoritative policy, authorization, or execution facts.

### 4.4 Result v2 and evidence binding

The result v2 cross-check found the following rules consistent across M2.7.3, M2.9.6, M2.10.1 and M2.10.12:
- `mock`: task-scoped; `execution_attempt_id` absent; `mock_only=true`; `execution_verified=false`.
- `executor_observation`: `execution_attempt_id` required and must identify a real attempt belonging to the same task.
- `host_internal`, `imported`, `unknown`: attempt association optional; if present, it must exist and belong to the same task.
- Across all four result events for one `result_id`, task/source/attempt association must remain consistent.
- `payload_digest` is the digest of received bytes; `result_digest` is the digest of normalized canonical result content.
- `result.verification_passed` means only that a named verification profile passed. It does not prove source trust, execution_verified, or task SUCCEEDED.
- EvidenceSourceType is separate from ResultSourceType and EventSource.

### 4.5 Historical version separation

The registry must expose current write versions and retained historical read validators as separate capabilities. Historical policy/result v1 validators are read-only. A current write validator must never silently accept a historical payload by adding defaults or inferred fields.

## 5. Findings and required clarifications

| ID | Finding | Severity | Required treatment |
|---|---|---|---|
| AUTH14-01 | M2.9.6 §4.4 incorrectly groups `installation_id` with version fields, although M2.10.6 §3.1 and merged PR01-A already define InstallationId(OpaqueId). | Documentation classification defect; type closed by AUTH-15 | Keep the existing InstallationId wrapper; move the field to the OpaqueId/identifier family in a controlled M2.9.6 documentation correction. |
| AUTH14-02 | M2.9.6 §4.4 combines “SchemaVersion is positive integer” with a broader statement that version fields use a controlled format. M2.10.6 §4.4 explicitly defines SchemaVersion as a positive integer and ContractVersion as a fixed-format string. The exact formats for `policy_version`, `template_version`, `host_version`, and `resolver_version` are not specified in the shared type contract. | Blocking type ambiguity | Treat `schema_version`, `risk_notice_schema_version`, and `confirmation_view_schema_version` as positive integer SchemaVersion. Do not invent patterns for policy/template/host/resolver versions; define or reference one canonical Version Value Object/format before their schemas are frozen. |
| AUTH14-03 | M2.9.6 §4.5 defines envelope/payload equality for five duplicated association fields, but AUTH-11 only called out the consumed-event transaction_id equality explicitly. | Blocking validation-ownership gap | Apply one shared envelope-aware validator to all duplicated fields and all applicable event types; add positive and mismatch tests for each duplicated field. |
| AUTH14-04 | Some source fields name fixed ReasonCodes without enumerating every possible future value; merged PR01-B currently registers exactly 44 explicitly named codes. | Binding closed by AUTH-15; unspecified codes remain unavailable | PR01-E consumes the single PR01-B ReasonCode enum/REASON_CODE_REGISTRY and parse_reason_code event-scope check. Do not invent codes or maintain duplicate Schema enums. |
| AUTH14-05 | AUTH-11 uses broad phrases such as “common version representation” and “digests per shared digest registry,” which are insufficiently precise for schema generation. | Documentation closure required | Replace broad phrases with the explicit field-family mapping in §3, especially PrefixedDigest exceptions, positive-integer SchemaVersion fields, and unresolved controlled version strings. |
| AUTH14-06 | AUTH-11 still states that both authorization mapping decisions are pending, despite the explicit user approvals recorded in AUTH-08/AUTH-10 on 2026-12-11. | Stale design record | Update AUTH-11 decision status and its cancellation/replay conditionality to reference the approved rules; no new approval is required. |

## 6. Authorization field-type precision (AUTH-11 cross-check)

The following exact type assignments are established by M2.9.6 §4.4 and M2.10.6 §§3–5:

| Authorization event field(s) | Type |
|---|---|
| Envelope IDs and object references: `authorization_request_id`, `challenge_id`, `token_id`, `ui_session_id`, snapshot/view IDs, `prompt_event_id`, event-reference IDs | OpaqueId |
| `task_digest`, `resource_digest`, `idempotency_key_digest` | HexDigest |
| `risk_notice_digest`, `confirmation_view_digest`, `source_risk_notice_digest` | PrefixedDigest |
| `risk_notice_schema_version`, `confirmation_view_schema_version` | Positive integer SchemaVersion |
| `policy_version`, `template_version` | Controlled version values; exact string format remains unresolved and must not be guessed |
| `observed_at_utc`, `expired_at_utc`, `deadline_utc`, `expires_at_utc`, `revoked_at_utc` | UtcTimestamp |
| `risk_level`, `confirmation_level`, `prompt_stage`, `cancel_stage`, `expiration_stage`, `replay_type` | Exact Domain Enum allowlists |
| `challenge_result` | Fixed constant `verified` |
| `max_uses` | Fixed integer constant `1` |
| `reason_code` | Versioned Domain ReasonCode registry |

Approved authorization conditionality:
- `cancel_stage=authorization_request`: request-level cancellation before any stage-specific Challenge exists.
- `cancel_stage=risk_notice`: R3/R4 risk_notice Challenge.
- `cancel_stage=confirmation`: R1/R2 single_confirmation or R3/R4 final_confirmation.
- Cancellation is pre-issuance only; after issuance use `authorization.revoked`.
- `duplicate_consumption` requires `token_id`; `challenge_replay` requires `challenge_id`; `credential_replay` requires `token_id`.
- Replay classification is based on the rejected operation: a repeated consume operation is duplicate_consumption; a non-consume credential-validation operation using an expired/revoked/otherwise invalid credential is credential_replay.

These two mapping decisions were explicitly approved by the user on 2026-12-11 and are no longer open decisions.

## 7. Decision register

| Decision | Result |
|---|---|
| 70-event catalog name/count/version consistency | Closed by AUTH-12 |
| 11 authorization event field transcription | Closed by AUTH-11, subject to AUTH14 type precision and stale-status correction |
| `cancel_stage` mapping | Approved by user 2026-12-11 |
| `replay_type` association mapping | Approved by user 2026-12-11 |
| `installation_id` canonical type | Clarification required in authoritative type registry |
| Version Value Object formats | Clarification required before schema freeze |
| Envelope/payload equality | Shared validator and tests required |
| Complete ReasonCode binding | Must bind to versioned Domain registry |

## 8. Acceptance checklist

- [x] Compared 70 unique event catalog rows with the M2.9.6 shared field type registry and association rules.
- [x] Reconciled current-write and historical-read version arithmetic (70 current write versions; 7 historical read-only validators; 77 total entries).
- [x] Cross-checked result v2 source/attempt rules against M2.10.1 and M2.10.12.
- [x] Recorded the two user-approved authorization mappings.
- [x] Identified type ambiguity for installation_id and version fields without inventing formats.
- [x] Identified the envelope-aware association equality requirement.
- [x] Verified InstallationId already exists as a dedicated OpaqueId wrapper; M2.9.6 table classification correction is tracked by AUTH-15.
- [x] Verified PR01-B's 44-entry ReasonCode registry and defined it as the sole PR01-E binding; unspecified codes remain fail-closed.
- [ ] Implement shared envelope-aware equality validation and positive/negative tests during PR01-E implementation.
- [x] Updated AUTH-11 stale approval status, approved conditionality, and field-type precision.

## 9. Implementation gate and safety

This is a design audit only. It creates no event Schema files, Registry, Manifest, validator, database migration, Host behavior, Extension behavior, or executor capability.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. This audit does not waive that gate. `execution_enabled=false`; all executors remain disabled. No process execution, production credential issuance/consumption, or external side effect is introduced.


## 10. AUTH-15 follow-up

AUTH-15 verified that InstallationId and the 44-entry ReasonCode registry already exist in merged PR01-A/B. These are not missing implementation types. The remaining InstallationId issue is a source-table classification correction; the ReasonCode issue is binding discipline, not an invitation to invent unnamed values. AUTH-15 also defines the proposed typed version taxonomy and pure envelope/payload validation boundary. Exact lexical grammar for string version families remains pending explicit decision.
