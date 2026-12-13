# PR01-E-AUTH-13 — Common Event Envelope and Primitive Types Baseline

**Status:** Baseline consolidated; one legacy version note and package-level enum binding require implementation-time confirmation  
**Scope:** Documentation only. No runtime or schema resources created.

## 1. Authority

- M2.7.3 §5.1 defines the semantic common event structure and privacy intent.
- M2.9.6 §§4.1–4.4 defines the persisted Event Envelope, primitive types, payload bounds, and field-family registry.
- M2.10.6 §§3–5 and §8 defines shared Value Objects, strict serialization, and Schema Registry requirements.
- M2.10.1 governs the current v2 result event association conditions.

M2.7.3 remains authoritative for event meaning and event-specific associations/payload. M2.9.6 is the detailed persistence/envelope contract. M2.10.6 defines shared code-level Value Objects. This document reconciles these layers; it does not create a competing field catalog.

## 2. Common Event Envelope

The persisted envelope has the following field baseline:

| Field | Type / constraint | Requiredness and rule |
|---|---|---|
| `event_id` | OpaqueId | Required; Host CSPRNG; globally unique |
| `event_type` | EventType | Required; exactly one of the 70 registered names |
| `event_schema_version` | UInt32 | Required; positive supported version for that event_type |
| `occurred_at_utc` | UtcTimestamp | Required; event occurrence time |
| `recorded_at_utc` | UtcTimestamp | Required; Host persistence time |
| `host_session_id` | OpaqueId | Required; Host-generated current process/session ID |
| `sequence_no` | UInt63 | Required; installation-wide strictly increasing, starts at 1 |
| `transaction_id` | OpaqueId | Required; Host-generated unique SQLite transaction-group ID |
| `transaction_ordinal` | PositiveInt | Required; starts at 1, contiguous and unique within transaction group |
| `task_id` | TaskId | Optional only for event types whose catalog permits absence |
| `request_revision` | PositiveInt | Optional; must be present together with task_id |
| `authorization_request_id` | OpaqueId | Optional; only for applicable authorization events |
| `execution_attempt_id` | OpaqueId | Optional; canonical field name; never persist alias attempt_id |
| `actor_type` | ActorType enum | Required; host, extension, user_interaction, executor, imported, system |
| `actor_id` | BoundedString | Required; 1–128 characters; component/session/process identifier only |
| `source` | SourceId | Required; 1–64 ASCII characters; Host-internal allowlist |
| `outcome` | Outcome enum | Required; accepted, rejected, observed, verified, unverified |
| `reason_code` | ReasonCode | Optional; 1–64 ASCII characters; stable registered code |
| `payload_json` | CanonicalJsonObject | Required; JSON object, canonical JCS UTF-8 representation |
| `previous_event_hash` | HexDigest | Required according to the event-chain contract |
| `event_hash` | HexDigest | Required; SHA-256 event-chain digest |

Event-specific optional associations are not globally optional merely because the envelope type permits omission: each event schema must require exactly the associations in M2.7.3 §5.2.1. Cross-event conditions such as result source/attempt binding remain Domain validation.

### 2.1 M2.7.3 / M2.9.6 envelope reconciliation

M2.7.3 §5.1 lists the semantic common fields, while M2.9.6 §4.1 expands the persisted transaction metadata with `transaction_id` and `transaction_ordinal`, and explicitly types `request_revision`. The implementation envelope must use the detailed M2.9.6 persisted form; it must not omit transaction metadata merely because the earlier semantic summary table did not enumerate it.

M2.9.6 §4.1 contains the phrase “current各 event_type 的 v1 为 1”. This is a legacy default statement, not a universal version constraint: seven event types currently write v2. Registry lookup is by the exact `event_type + event_schema_version` pair; current v2 values must remain 2, and historical v1 values remain separately readable. Do not hard-code every event schema version to 1.

## 3. Primitive Value Object constraints

| Type | Normative constraint |
|---|---|
| OpaqueId | ASCII printable characters, 1–128 bytes; no whitespace/control characters, NUL, or non-ASCII; carries no authority or secret |
| TaskId | Exact CLEA Task Protocol 1.0 character and length constraints; validate external value, never silently replace it |
| PositiveInt | JSON integer greater than zero |
| UInt32 | JSON integer in 0..2^32−1 |
| UInt63 | JSON integer in 0..2^63−1 |
| Int32 | Signed 32-bit JSON integer |
| UtcTimestamp | Strict RFC 3339 UTC, exactly three fractional millisecond digits, terminal Z; no local/naive timestamps |
| HexDigest | Exactly 64 lowercase hexadecimal characters |
| PrefixedDigest | Exactly `sha256:` plus 64 lowercase hexadecimal characters |
| ReasonCode | 1–64 ASCII characters, uppercase snake case, fixed registry; never raw exception text |
| SourceId | 1–64 ASCII characters from Host-internal allowlist |
| PolicyRuleId | 1–128 ASCII characters, case-sensitive, no whitespace; exact Host Policy Catalog or built-in fail-closed rule match |
| SchemaFieldPath | 1–256 ASCII bytes; JSON Pointer fragment (# or #/...), RFC 6901 escaping; only known Task Protocol field names or array indices; no field values, user text, or filesystem paths |
| SchemaVersion | Positive integer |
| Locale | BCP-47 validated/allowlisted locale |
| MonotonicDeadline | UInt63 nanoseconds bound to host_session_id; incomparable across Host sessions or system restarts |

All integer validators must explicitly reject booleans, floating-point values, NaN, and infinities, even where the host language treats bool as an integer subtype. Enforce numeric bounds before constructing Domain Value Objects.

OpaqueId fields have distinct wrapper types even when their serialized form is a string. Do not pass TaskId, AuthorizationRequestId, TokenId, EventId, or other ID wrappers interchangeably.

## 4. Digest and canonical JSON rules

1. `HexDigest` is lowercase SHA-256 hex with no prefix, spaces, uppercase characters, or truncation.
2. `PrefixedDigest` is reserved for the risk-notice and confirmation-view snapshot digests and uses the exact `sha256:` prefix.
3. Digest comparison uses a constant-time comparison function where secret-adjacent integrity checks require it; a digest itself is not an authorization secret.
4. Event payload objects are strict JSON objects canonicalized using the PR01-D RFC 8785/JCS implementation and UTF-8.
5. Reject duplicate object keys during JSON parsing before conversion to a normal dictionary; reject non-JSON types, NaN/Infinity, excessive nesting, and over-limit content.
6. Schema and event digest construction must reuse the PR01-D canonicalizer and SHA-256 provider; no parallel serializer or canonicalizer may be introduced.
7. Digest fields must bind the exact semantic object identified by the field contract. Do not interchange task, policy, resource, result, evidence, payload, or event-chain digest meanings.

## 5. Payload size and complexity limits

Initial v1 limits from M2.9.6 §4.3:

| Limit | Maximum |
|---|---:|
| One `payload_json` | 64 KiB UTF-8 |
| Complete canonical event | 128 KiB UTF-8 |
| Ordinary string field | 4096 UTF-8 bytes |
| Display summary/reason text (recommended) | 1024 UTF-8 bytes |
| Array length | 256 items |
| Object nesting depth | 8 |
| Total JSON nodes | 2048 |

Oversize input is rejected; never silently truncate and then record it as verified. Large object inventories, file contents, command output, environment variables, HTML/DOM, screenshots, and binary data do not belong in event payloads. Store controlled Evidence metadata and digest references instead. Any limit change requires capacity tests, schema versioning, and compatibility review.

## 6. Controlled enum and source domains

The following are separate concepts and must not share one generic enum:

- `ActorType`: who claims or observes the fact — host, extension, user_interaction, executor, imported, system.
- `ResultSourceType`: result source — host_internal, mock, executor_observation, imported, unknown.
- `EvidenceSourceType`: evidence source — native_host, firefox_extension, user_interaction, executor_observation, imported, mock, chatgpt_dom.
- `EventSource` / `SourceId`: Host internal component that creates the event — native_host, firefox_extension, executor_adapter, mock_adapter, importer, migration, system.

The persisted `source` field is EventSource/SourceId, not ResultSourceType or EvidenceSourceType. Event-specific `source_type` payload fields use the corresponding Domain enum. Unknown source values fail closed.

Outcome is a closed enum: accepted, rejected, observed, verified, unverified. ReasonCode is a stable registered machine code; it must not carry raw exception messages, paths, filenames, commands, stack traces, or user text.

## 7. Envelope and payload validation boundary

### Schema/serialization layer

- Exact envelope keys and primitive types.
- EventType and event_schema_version pair lookup.
- Closed enum and allowlist values.
- Event-specific required/optional/conditional fields.
- Unknown properties rejected (`additionalProperties=false`).
- Duplicate JSON keys rejected during parse.
- Payload and complete-event byte/node/depth limits.
- Strict digest, timestamp, identifier, and SchemaFieldPath formats.
- No silent truncation or coercion.

### Envelope-aware / Domain / Application layer

- `request_revision` is present iff task_id is present.
- Event-specific association IDs resolve to the same task/request/attempt/result where required.
- Result v2 source_type and execution_attempt_id conditions from M2.10.1.
- Consumed payload transaction_id equals envelope transaction_id.
- Cross-event ordering, deduplication, idempotency, state-machine transitions, one-time challenges/tokens, and transaction membership.
- Host clock/deadline validity and monotonic-clock session binding.
- Event provenance and trusted Host ownership.

JSON Schema alone cannot establish database state, transaction atomicity, cross-event identity, or that an actor actually performed the described action.

## 8. Privacy and evidence constraints

- actor_id may contain only local component/session/process identifiers, never user secrets.
- reason_code and trust/failure fields contain stable codes, not raw exception messages.
- field_path contains only a safe schema path, not the invalid value or user-provided text.
- Event payloads contain minimum structured facts and references, not full documents, commands, environment variables, DOM, HTML, screenshots, or binary content.
- Token secrets, nonce plaintext, HMAC keys, and full credential material are never persisted in envelope or payload.
- Snapshot/view full content belongs in controlled immutable evidence storage; ordinary events retain only IDs, versions, and digests.
- Diagnostics must not echo raw payloads or sensitive values in ContractError messages.

## 9. Findings and items requiring implementation-time verification

1. **Legacy version wording:** M2.9.6 §4.1's v1-default phrase must not override the explicit 63@v1 + 7@v2 current write set and 7 historical v1 set in M2.10.6 §8.1 / M2.9.6 §17.3.
2. **Source allowlist binding:** implementation must bind SourceId to the EventSource enum values from M2.10.6; it must not accidentally reuse ResultSourceType or EvidenceSourceType.
3. **ReasonCode registry completeness:** schemas must use the single unified Domain ReasonCode registry; examples from individual design docs are not a complete allowlist.
4. **TaskId exact grammar:** use the existing Task Protocol 1.0 validator as the source of truth; do not invent a second regex in the event package.
5. **Hash-chain genesis semantics:** use the already-authoritative event hash-chain contract and fixtures; this baseline does not invent a special first-event previous hash value.
6. **Payload byte accounting:** enforce UTF-8 byte length on canonical serialized bytes, not character count or Python string length.
7. **Version and resource packaging:** confirm the exact package resource import path and wheel inclusion once the WP00 E1 gate opens.

## 10. Implementation acceptance tests

- Envelope accepts all valid 70 current event types at their current versions and 7 retained historical versions for read only.
- Reject missing/extra envelope keys, unknown event_type/version pairs, duplicate JSON keys, invalid actor/source/outcome values.
- Reject bool-as-int, floats, NaN/Infinity, negative/out-of-range integers.
- Reject OpaqueId non-ASCII, whitespace/control, NUL, empty, and overlength values.
- Reject invalid timestamp timezone, missing Z, wrong millisecond precision, invalid calendar date.
- Reject uppercase/short/long/malformed digest and incorrect prefix.
- Reject unsafe SchemaFieldPath and unknown ReasonCode/SourceId/PolicyRuleId.
- Enforce request_revision/task_id pairing and event-specific association requirements.
- Enforce payload and canonical event byte limits, array/depth/node limits, without truncation.
- Verify EventSource, ResultSourceType, EvidenceSourceType, and ActorType are distinct enums.
- Verify all digest/canonical JSON operations use the PR01-D JCS implementation.
- Verify no raw user payload, secrets, command output, or exception stack appears in ContractError.

## 11. Scope and safety gate

This is a design-only baseline. No schemas, manifest, registry, validator, package metadata, database, Host, Extension, or Executor code has been changed.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. `execution_enabled=false`; all executors remain disabled. No process execution, production credential issuance/consumption, or external side effect is introduced.
