# PR01-E-AUTH-20 — Field Type, Enum, Bounds, and Privacy Authority Audit

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Review branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Status: design audit; source-backed findings recorded, unresolved wire contracts explicitly remain open
- Date: 2026-12-11
- Scope: field-level authority traceability for the 70-event catalog and 77 event-version entries
- Non-goal: this document does not author JSON Schemas, choose unspecified enum values, create new ReasonCodes, or authorize implementation

## 1. Purpose and audit method

AUTH-19 indexed all 70 event types and grouped their field families. AUTH-20 audits the authority behind field types, closed enum values, numeric/string bounds, conditional applicability, and privacy handling before any event Schema is authored.

Source precedence used in this audit:

1. `M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §5.1, §5.2.1, §8.2 — normative event semantics, event-by-event required payload, evidence manifest and privacy intent.
2. `M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §4.1–§4.4.1 — persisted envelope, primitive types, shared limits, field-type registry, v1 Enum Catalog and nested object shapes.
3. Owning domain designs, including M2.7.1, M2.7.2, M2.9.5, M2.10.10 WP05, M2.10.11 WP06 and M2.10.12 WP07 — domain-specific semantics and event-specific conditions.
4. Merged PR01-A/B/C/D implementations and their accepted contracts — actual Value Objects, Enum and ReasonCode registry, strict JSON/DTO factory and JCS digest behavior.
5. AUTH-13 through AUTH-19 — derived traceability/audit records; these do not override the authoritative sources above.

A field is considered closed only when its JSON type, exact value domain or bound, applicability condition, and privacy handling can be traced to an authoritative source. A prose mention such as “fixed enum”, “bounded”, “if applicable”, or “safe summary” is not sufficient by itself.

## 2. Executive findings

- The common event envelope and shared primitive constraints are substantially specified in M2.9.6 §4.1–§4.4.1.
- The v1 Event Enum Catalog is explicit for the values enumerated in §4.4.1. Enum fields remain event-scoped; notably, `source_type` has distinct allowlists for task, execution progress, result and evidence events.
- The merged PR01-B implementation has 44 explicitly named ReasonCodes. Unknown codes, free text and event-scope mismatches fail closed. AUTH-20 does not add to that registry.
- M2.10.10 WP05 closes the policy v2 `execution_blockers` and `resource_summary` shapes and their event scope.
- M2.10.12 WP07 closes the five Result source types and their attempt-association rules, and specifies Evidence source types and an initial EvidenceType catalog. The catalog's per-type byte limits/media/retention metadata still need exact machine-readable closure.
- M2.9.6 provides global payload limits and several nested-object definitions. These global limits do not replace event-specific bounds or source-specific applicability.
- The reviewed sources still do not fully close every field. In particular, `validation_summary` has a shared shape, but its applicability and exact field-to-event use must be reconciled; `last_observation` and `process_identity_evidence` need full nested-object closure; `replacement_interpretation` has a byte bound but still needs event-specific privacy/retention rules; and ReasonCode slots such as `unknown_reason`, `failure_reason`, `trust_reason` and `failed_check` must not be populated with invented codes.
- Privacy intent is strong and explicit for secrets, raw task content, file contents, unrestricted paths and unredacted evidence. A complete per-field retention/logging/redaction matrix is not yet available for every event field.
- AUTH-16/17/18 decisions were approved by the owner on 2026-12-11 and are no longer pending. The approved SchemaVersion integer decision must still be synchronized into WP06's `RenderRequest.schema_version: str` annotation and related authoritative DTO/persistence text.

## 3. Shared envelope: authoritative field and privacy baseline

The persisted envelope is defined in M2.9.6 §4.1. The following is the field-level transcription and review disposition.

| Field | Authoritative type / constraint | Applicability / invariant | Privacy disposition |
|---|---|---|---|
| event_id | OpaqueId | Required; Host CSPRNG; globally unique; 1–128 ASCII printable bytes | Identifier metadata; never an authorization secret |
| event_type | EventType | Required; exact member of the 70-event catalog | Non-content metadata |
| event_schema_version | UInt32 | Required; exact supported event_type/version pair; positive supported value | Structural metadata |
| occurred_at_utc | UtcTimestamp | Required; RFC3339 UTC, exactly millisecond precision, terminal Z | Timing metadata |
| recorded_at_utc | UtcTimestamp | Required; Host write time, same strict format | Timing metadata |
| host_session_id | OpaqueId | Required; Host-generated current process/session ID | Local session identifier |
| sequence_no | UInt63 | Required; installation-wide strictly increasing, starts at 1 | Operational metadata |
| transaction_id | OpaqueId | Required; Host-generated unique SQLite transaction-group ID | Restricted correlation metadata |
| transaction_ordinal | PositiveInt | Required; starts at 1, contiguous and unique within transaction group | Operational metadata |
| task_id | TaskId | Optional only where event catalog permits absence; use exact Task Protocol grammar | Pseudonymous task identifier; never expose task body |
| request_revision | PositiveInt | Optional; must be present together with task_id | Structural metadata |
| authorization_request_id | OpaqueId | Optional; required only for event types whose catalog specifies it | Restricted correlation metadata; no credential material |
| execution_attempt_id | OpaqueId | Optional; required only for attempt-scoped events; canonical field name only | Restricted correlation metadata |
| actor_type | ActorType | Required; host/extension/user_interaction/executor/imported/system | Source category, not user identity |
| actor_id | BoundedString, 1–128 characters | Required; component/session/process identifier only | No user secret or personal identity |
| source | SourceId, 1–64 ASCII characters | Required; Host internal allowlist only | Component provenance metadata |
| outcome | EventOutcome | Required; accepted/rejected/observed/verified/unverified | Non-content metadata |
| reason_code | ReasonCode, 1–64 ASCII characters | Optional; must be registered and allowed for this event_type | Potentially sensitive classification; safe message mapping only |
| payload_json | CanonicalJsonObject | Required; strict event-specific schema; JSON object only | Content-bearing; event-specific minimization/redaction required |
| previous_event_hash | HexDigest, 64 lowercase hex chars | Required by persisted event contract | Integrity metadata |
| event_hash | HexDigest, 64 lowercase hex chars | Required by persisted event contract | Integrity metadata |

The persisted envelope is exactly 21 fields as reconciled by M2.9.6 §4.1 and AUTH-13 §2. The two transaction fields are required for every persisted event; task/request/authorization/attempt associations remain event-specific.

### 3.1 Shared primitive constraints

| Primitive | Authoritative rule | Schema-level treatment |
|---|---|---|
| OpaqueId | ASCII printable, 1–128 bytes, Host-generated unpredictable identifier; carries no permission | String length/character validation; identity ownership remains Domain |
| TaskId | Task Protocol 1.0 allowed characters and length; Host does not rewrite it | Reuse exact Task Protocol definition; do not substitute OpaqueId grammar |
| PositiveInt / UInt32 / UInt63 | JSON integer only; reject bool, float, negative and out-of-range | Integer bounds and strict parser; bool-as-int must fail |
| Int32 | Signed 32-bit integer | Exact integer range; no float coercion |
| UtcTimestamp | Strict RFC3339 UTC, exactly three fractional digits, terminal Z | String format validation plus Host clock semantics in Domain |
| HexDigest | 64 lowercase hexadecimal characters; SHA-256 raw digest hex | Exact pattern and length |
| PrefixedDigest | `sha256:` plus 64 lowercase hexadecimal characters | Exact prefix and pattern |
| ReasonCode | Fixed PR01-B registry code; no embedded paths, filenames, commands, stacks or user text | Exact registry and event-scope validation |
| SourceId | Host-maintained fixed source identifier; unknown values rejected | Closed allowlist |
| SchemaFieldPath | 1–256 ASCII bytes; restricted JSON Pointer fragment `#` or `#/...`; RFC 6901 escaping; only known Task Protocol field names or array indices | Syntax/length and field-name allowlist; never contains rejected value or filesystem path |
| CanonicalJsonObject | UTF-8 JCS JSON object; reject duplicate keys, NaN/Infinity, non-JSON types, excessive depth/size | Strict parser before schema validation |

## 4. Global limits and per-field bounds

M2.9.6 §4.3 establishes the following initial v1 resource limits:

| Scope | Limit | Enforcement |
|---|---:|---|
| payload_json | 64 KiB UTF-8 | Before canonicalization / persistence |
| complete canonical event | 128 KiB UTF-8 | Before persistence |
| ordinary string field | 4096 UTF-8 bytes | Per-field Schema |
| display summary / rationale text | Recommended <=1024 UTF-8 bytes | Event-specific Schema; not a universal override |
| array | <=256 items | Per-field Schema; narrower limits may apply |
| nesting depth | <=8 | Strict parser |
| total nodes | <=2048 | Strict parser |
| SchemaFieldPath | 1–256 ASCII bytes | Exact restricted pointer grammar |
| actor_id | 1–128 characters | Exact bounded string |
| SourceId | 1–64 ASCII characters | Host allowlist |
| reason_code | 1–64 ASCII characters | PR01-B registry |
| replacement_interpretation | <=1024 UTF-8 bytes | Must remain a bounded, non-secret correction explanation |
| failed_checks | <=64 items | Event-specific bounded array |
| execution_blockers | exactly 3 entries in policy v2 candidate/evaluated events | Closed ExecutionBlocker enum; deduplicated and ASCII-sorted |

These are ceilings, not permission to place arbitrary text or objects in a field. Where a field-specific source defines a narrower bound, the narrower bound controls. Any increase requires capacity evidence, schema versioning and compatibility review. Truncation followed by a verified/accepted event is forbidden.

## 5. Closed enum authority and event-scoped allowlists

### 5.1 Domain enum types established by merged PR01-B

PR01-B defines independent enum types, including:

- TaskState, AuthorizationState, TokenState, AttemptState;
- RecoveryClassification, HostRecoveryState;
- RiskLevel, ConfirmationLevel, PolicyDecision, EventOutcome;
- TaskRequestSourceType, ExecutionProgressSourceType, ResultSourceType, EvidenceSourceType, ActorType, EventSource;
- SideEffectStatus, EvidenceType, ExecutionBlocker;
- PromptStage, CancelStage, ExpirationStage, ReplayType, TimeoutType, ClockSource, ProgressType;
- RecoveryTrigger, ShutdownReason, FailureType, ConflictType, SignalType;
- VerificationProfile, RedactionProfile, HashAlgorithm, NewAttemptEligibility;
- ResourceType, ObjectKind, ChallengeResult.

This is the type inventory, not a license to use every enum in every event. M2.9.6 §4.4.1 supplies event-level value domains and explicitly scopes some values by event type.

### 5.2 Explicit v1 values transcribed from M2.9.6 §4.4.1

| Field / scope | Closed values |
|---|---|
| risk_level | R0, R1, R2, R3, R4, R5 |
| confirmation_level | none, single, double |
| decision | deny, allow_candidate |
| prompt_stage | risk_notice, confirmation |
| cancel_stage | authorization_request, risk_notice, confirmation |
| expiration_stage | request, credential |
| replay_type | duplicate_consumption, challenge_replay, credential_replay; authorization.replay_rejected only |
| timeout_type | authorization_request_timeout, credential_expiration, preflight_timeout, dispatch_start_timeout, execution_deadline, inactivity_timeout, cancellation_grace_timeout, shutdown_grace_timeout |
| clock_source | monotonic_ns |
| side_effect_status | not_started, none_observed, possible, partial, complete, unknown |
| progress_type | heartbeat, phase_started, phase_completed, item_completed, checkpoint, output_available |
| evidence_type | request, policy, authorization, launch, runtime, result, mock, import |
| trigger | host_startup, session_restart, commit_uncertain, integrity_check_failure, manual_request, unknown_attempt |
| shutdown_reason | normal, user_requested, host_error, system_shutdown, forced_termination, unknown |
| failure_type | hash_mismatch, sequence_gap, schema_invalid, transaction_incomplete, projection_mismatch, database_error, foreign_key_violation |
| conflict_type | task_digest_mismatch, idempotency_scope_mismatch, evidence_conflict, identity_mismatch, state_transition_conflict |
| signal_type | soft_interrupt, terminate, job_close |
| verification_profile | result_v1, evidence_v1, rollback_v1 |
| redaction_profile | default_v1, strict_v1 |
| algorithm | sha256 |
| new_attempt_eligibility | eligible, ineligible, manual_review_required |
| challenge_result | verified only, on the Host-verified challenge event |
| max_uses | integer exactly 1 |
| allow_candidate | boolean true only on policy.candidate_eligible |
| execution_blockers | GLOBAL_EXECUTION_DISABLED, EXECUTOR_DISABLED, EXECUTION_PHASE_NOT_APPROVED; exactly these three in policy.evaluated@2 and policy.candidate_eligible@2 |
| resource_summary.resource_type | git_repository, data_file_root |
| resource_summary.object_kind | directory, regular_file |
| digest_match | JSON boolean |

### 5.3 source_type is explicitly event-scoped

| Event field scope | Allowed values | Source |
|---|---|---|
| task.received | extension_request, host_import, legacy_migration | M2.9.6 §4.4.1 / Task Protocol lineage |
| execution.progress_observed | executor_observation | M2.9.6 §4.4.1 |
| result.received and related result v2 events | host_internal, mock, executor_observation, imported, unknown | M2.9.6 §4.4.1 and WP07 §2.2 |
| evidence.registered / evidence.source_untrusted | native_host, firefox_extension, user_interaction, executor_observation, imported, mock, chatgpt_dom | M2.9.6 §4.4.1 and WP07 §7.1 |
| envelope.actor_type | host, extension, user_interaction, executor, imported, system | M2.7.3 §5.1 |
| envelope.source | native_host, firefox_extension, executor_adapter, mock_adapter, importer, migration, system | M2.9.6 §4.4.1 |

The values are not interchangeable. `chatgpt_dom` is untrusted input and cannot produce Host-authoritative policy, authorization or execution facts. A source label alone does not establish trust.

### 5.4 ReasonCode closure

PR01-B records 44 explicitly named ReasonCodes with owning_domain, allowed_event_types, safe_message_key, retryable, sensitivity, introduced_schema_version and deprecation metadata. Runtime validation uses the event-scoped registry.

Rules:
- Reuse the merged PR01-B registry; do not maintain a parallel Schema enum.
- Unknown codes, free text and a registered code used outside its allowed event scope fail closed.
- ExecutionBlocker remains separate from ReasonCode.
- Fields called `unknown_reason`, `failure_reason`, `trust_reason`, `failed_check` and WP07 `trust_notes` are not automatically free-form strings and are not automatically aliases for ReasonCode. AUTH-22 §4 maps the first four to their owning event slots; `failed_checks` (plural) is separately a ReasonCode array. The current PR01-B registry admits no code for `evidence.source_untrusted`, `execution.state_unknown`, `execution.stop_confirmation_failed` or `result.verification_failed`; these slots remain blocked rather than receiving inferred codes. `execution.precheck_failed` has registered ReasonCodes in scope, but that does not close the singular `failed_check` controlled-value catalog.
- No additional ReasonCode is introduced by AUTH-20.

## 6. Structured field-shape authority

### 6.0.1 Singular failed_check: PR01-B scope inventory (not a value assignment)

The merged PR01-B registry was inspected directly. It declares 44 ReasonCodes and enforces each code's `allowed_event_types` through `parse_reason_code(value, event_type)`. For `execution.precheck_failed`, the registry currently scopes the following 11 ReasonCodes to the event:

- Policy/parameter domain: `EXECUTOR_NOT_ALLOWED`, `ACTION_NOT_ALLOWED`, `UNKNOWN_PARAMETERS`, `PARAMETER_TYPE_INVALID`, `PARAMETER_OUT_OF_RANGE`.
- Resource domain: `RESOURCE_SCOPE_MISSING`, `RESOURCE_SCOPE_INVALID`, `PATH_OUTSIDE_AUTHORIZED_ROOT`, `RESOURCE_REPARSE_POINT_DENIED`, `RESOURCE_IDENTITY_CHANGED`, `RESOURCE_UNAVAILABLE`.

This is the complete current registry subset whose `allowed_event_types` includes `execution.precheck_failed`. It establishes admissible values for a ReasonCode field on that event; it does **not** establish that these values are the value catalog for the separate singular `failed_check` field. M2.9.6 and AUTH-22 allow a stable ReasonCode or corresponding controlled enum but do not define the exact mapping, cardinality, or whether `failed_check` must mirror `reason_code`. Therefore no mapping is approved here. Keep `failed_check` as a separate unresolved controlled field; reject free text and do not copy the 11-code subset into its schema without owner/source closure.



| Field | Established shape / bound | Authority | Remaining closure |
|---|---|---|---|
| validation_summary | Object with only schema_version, checked_field_count, invalid_field_count, canonicalization_version; counts nonnegative integers; successful validation requires invalid_field_count=0 | M2.9.6 §4.4.1 nested object catalog | Exact event applicability and schema_version's approved integer serialization must be synchronized with WP06 |
| event_range | Object containing only range_start and range_end; UInt63; start > 0 and start <= end | M2.9.6 §4.4.1 | Confirm exact event field optionality against each audit event row |
| resource_summary | Object with root_id, resource_type, object_kind, resolver_version only | M2.10.10 WP05 §9.4 / M2.9.6 field registry | Required only for policy.evaluated@2 and related approved policy v2 branch when resource resolution succeeds; exact root_id and version contracts must be reused |
| execution_blockers | Exactly three distinct ExecutionBlocker values, ASCII sorted | M2.10.10 WP05 §9.4 | Only policy.evaluated@2 and policy.candidate_eligible@2; do not use as ReasonCode |
| failed_checks | Array, maximum 64 items | M2.9.6 §4.4 | Item type/value domain must be sourced per event; WP07 verification_failed references it but does not authorize arbitrary strings |
| process_identity | Event-specific structured object; not arbitrary dict | M2.9.6 §4.4.1 | Full nested field set, per-field bounds and privacy classification require owning process/evidence contract closure |
| process_identity_evidence | Event-specific structured evidence object; not arbitrary dict | M2.9.6 §4.4 | Full nested field set and source/retention rules remain open |
| last_observation | Event-specific bounded structured observation; not arbitrary dict | M2.9.6 §4.4 | Full nested schema, byte ceiling and redaction rules remain open |
| replacement_interpretation | Bounded string, <=1024 UTF-8 bytes | M2.9.6 §4.4 | Event-specific safe content/retention/logging rules still required |
| evidence_ids / conflicting_evidence_ids | Arrays of OpaqueId references; event-specific cardinality | M2.9.6 field registry and M2.10.12 WP07 | Exact per-event minimum/maximum and ordering/uniqueness conditions must be transcribed |
| resource_summary | Strict object, not arbitrary mapping | WP05 | No path, file content or unrestricted filesystem target may be embedded |
| policy_id | PolicyRuleId, ASCII 1–128 bytes, case-sensitive, no whitespace; exact Host Catalog or fail-closed rule match | M2.9.6 §4.4 | Registry membership and semantic ownership checked by Policy service |

## 7. Conditional field applicability: source-backed rules

| Event / field family | Condition | Structural Schema responsibility | Domain/Application responsibility |
|---|---|---|---|
| policy.evaluated@2 | policy snapshot verifiable | policy_digest present; omit only in documented POLICY_UNAVAILABLE case | Recompute and prove snapshot provenance |
| policy.evaluated@2 | parameter normalization succeeded | effective_parameters_digest present | Verify digest binds normalized parameters |
| policy.evaluated@2 | resource identity resolved | resource_digest and resource_summary appear together | Verify resolver result, root binding and current resource identity |
| policy.evaluated@2 | policy/resource/effective-parameter digests all available | policy_binding_digest present | Recompute binding and freshness |
| policy v2 candidate events | fixed global execution blockers apply | exactly three blocker values, sorted and unique | Verify global disabled state and candidate semantics |
| authorization.prompted | prompt_stage=risk_notice | risk snapshot fields required; confirmation-only fields forbidden | Verify challenge, task, request, UI session and immutable snapshot association |
| authorization.prompted | prompt_stage=confirmation | confirmation view fields required; risk-notice-only fields forbidden except R3/R4 source snapshot binding | Verify final confirmation and source risk snapshot lineage |
| authorization.prompted | R3/R4 final confirmation | source risk snapshot ID/digest required | Verify same request/challenge/task and correct stage sequence |
| authorization.risk_acknowledged | R3/R4 risk notice acknowledged | risk snapshot/template/schema/locale/digest and prompt reference required | Verify risk notice presentation report and challenge lifecycle |
| authorization.confirmed | R1/R2 | confirmation view binding required | Verify one-stage confirmation |
| authorization.confirmed | R3/R4 | confirmation view plus source risk snapshot binding required | Verify final stage and prior risk acknowledgement |
| authorization.expired | expiration_stage=request | token_id forbidden | Validate request expiry before credential issuance |
| authorization.expired | expiration_stage=credential | token_id required | Validate issued token expiry and token state |
| authorization.issued | issuance persisted | max_uses exactly 1 | Verify credential record and issuance transaction |
| authorization.replay_rejected | replay_type=duplicate_consumption or credential_replay | token_id required | Classify by rejected operation; duplicate consumption means second consume after successful consume |
| authorization.replay_rejected | replay_type=challenge_replay | challenge_id required | Verify challenge was used/expired/invalidated/non-current |
| result source=mock | mock result | execution_attempt_id forbidden; mock_only=true; execution_verified=false | Preserve task-scoped mock semantics |
| result source=executor_observation | executor observation | execution_attempt_id required | Verify same-task ownership; WP07 still fixes execution_verified=false |
| result source=host_internal/imported/unknown | task-scoped source | attempt ID optional | If present, verify attempt belongs to same task |
| four result events sharing result_id | same result identity | preserve task/source/attempt fields | Verify cross-event equality and digest recomputation |
| evidence.digest_verified | actual bytes available | algorithm/expected_digest/actual_digest shape | Recompute digest from actual bytes; strings alone are insufficient |
| evidence.source_untrusted | untrusted or unverifiable source | evidence source_type and fixed trust_reason shape | Verify source category and reason registry scope |
| evidence.conflict_detected | actual irreconcilable evidence conflict | conflicting IDs and conflict_type required | Verify both records exist and pair is canonically ordered |
| execution.start_failed | explicit OS process-creation API failure and proof no process was created | exact evidence references and side_effect_status shape | PID missing, permission denial, Host crash or uncertain create result are not sufficient |
| execution.recovery_completed | all in-scope objects classified and unresolved_count=0 | nonnegative counts and classification digest shape | Verify inventory completeness and count arithmetic |
| audit.anchor_created | future external anchor feature exists and verified receipt available | provider/digest/receipt shape | Verify actual receipt provenance; local digest alone is insufficient |

## 8. Privacy and retention authority

The sources establish the following prohibitions and handling rules. The categories below are audit descriptions, not new Domain enums.

### 8.1 Prohibited in ordinary event payloads, logs and validation errors

- Token secrets, full credential material, nonce plaintext, HMAC keys, DPAPI blobs and secret-bearing values.
- Full task content, file contents, command output, environment variables, HTML/DOM, screenshots or binary evidence payloads.
- Unrestricted filesystem paths and sensitive path values; field_path may only be a restricted Task Protocol Schema JSON Pointer.
- Raw exception messages, stack traces, arbitrary user text or rejected input values.
- Unredacted evidence payloads or secrets embedded in ReasonCode text.

### 8.2 Allowed only as constrained metadata or references

- Opaque IDs and digests, when needed for correlation/integrity and not treated as access credentials.
- Fixed ReasonCodes with safe_message_key mapping; sensitive/restricted ReasonCodes must not reveal internal Secret/Token state to untrusted UI.
- Bounded actor_id, SourceId, SchemaFieldPath, event_range, resource_summary and replacement_interpretation only under their exact source constraints.
- Evidence metadata and digest references; raw evidence bytes remain outside ordinary event payloads in controlled evidence storage.

### 8.3 Known privacy source rules

- M2.7.3 requires minimum necessary metadata, no default full task body, no credential secrets and explicit source/trust separation.
- M2.7.1 prohibits writing file contents, tokens, keys or personal data to ordinary logs and requires output size limits and masking of potential secrets.
- M2.9.5 prohibits token secrets, DPAPI blobs, HMAC keys, full paths and file contents in reason codes.
- M2.10.10 WP05 resource_summary is restricted to root_id, resource_type, object_kind and resolver_version; it is not a path-bearing object.
- M2.10.12 WP07 Evidence records digest/metadata and controlled storage_ref; Host recomputes digest/byte_length from actual bytes. A digest string alone is not verification.
- M2.9.6 export events identify a fixed RedactionProfile; export redaction must be verified by the Audit/Application layer.

### 8.4 Privacy closure still required

A field-by-field retention table remains incomplete for all 70 events. Before schema authoring, each event payload field must be linked to:
- whether the value is persisted in the immutable event, an external evidence object, or a derived projection;
- whether it may appear in diagnostics/export/UI;
- the applicable redaction profile and whether redaction occurs before export;
- retention relationship to the event/evidence/snapshot it references;
- whether the value is a local identifier, content-bearing string, path-derived value, or restricted credential-related metadata.

Do not infer a retention period or introduce a new sensitivity enum where the authoritative design has not specified one.

## 9. Per-family traceability disposition

| Event family | Count | Authority coverage | Remaining field-level work |
|---|---:|---|---|
| task | 6 | M2.7.3 event catalog; M2.9.6 primitive/field registry; Task Protocol lineage | TaskId grammar exact source; validation_summary applicability; field_path redaction; source_type task.received scope |
| policy | 3 | M2.10.10 WP05 §4, §9.4 and M2.9.6 v2 enum/object catalog | Complete policy v2 conditional schema and cross-check all digest conditions; policy_id allowlist linkage |
| authorization | 11 | M2.7.2, M2.9.5, M2.10.11 WP06, approved AUTH-08..11 mappings | Confirm every prompt/snapshot branch and reason-code event scope; no new fields beyond catalog |
| execution | 33 | M2.7.3, M2.9.6, M2.7.4/WP08 recovery and process evidence designs | Full process_identity, process_identity_evidence, last_observation; event-specific bounds and ReasonCode slots |
| result | 4 | M2.10.12 WP07 §2, §5–§6; current v2, historical v1 read-only | Exact failed_checks item type and per-event max; schema_version positive integer sync; preserve v1 payload snapshots |
| evidence | 4 | M2.7.3 §8.2; M2.10.12 WP07 §7; M2.9.6 enum catalog | EvidenceType per-item source/association/size/media/verification/retention table; trust_reason registry closure |
| host | 2 | M2.7.3 event catalog; M2.9.6 envelope and primitive types | shutdown_reason exact event scope; pending_attempt_count bound; installation_id is InstallationId/OpaqueId, not version or user identity |
| audit | 7 | M2.7.3 event catalog; M2.9.6 field/enum/nested object registry | FailureReason/failed_check slots; export redaction and event_range bounds; anchor_provider allowlist and receipt object shape |

## 10. Historical v1 preservation

The seven historical v1 validators (three policy and four result) are read-only. Their exact historical payload shapes must be recovered from the authoritative historical contract snapshots and preserved as immutable fixtures.

Forbidden approaches:
- reconstructing v1 by deleting fields from current v2;
- filling missing historical fields with defaults;
- converting old values to new enums or version grammars;
- rewriting historical event bytes, event hashes, sequence or transaction ordinals;
- using current readers as a fallback for an unknown historical version.

The 77-entry compatibility set remains 70 current read/write versions plus 7 historical read-only versions. No new v1 writes are authorized.

## 11. Approved version and registry decisions applied to this audit

Owner approval recorded 2026-12-11:
- AUTH-16 B: adopt typed version families, namespaced immutable identifiers, strict Host SemVer for stable production releases, integer-only SchemaVersion, exact manifest binding and no implicit compatibility/fallback; preserve `rfc8785/1`.
- AUTH-17 B: retain exact historical readers/assets while supported; otherwise feature unavailable; deny unsupported Host downgrade; no startup auto-migration; migrations require inventory, preflight, atomicity, verification and abort gates; no implicit semantic migration.
- AUTH-18 B: adopt the manifest envelope and JCS/raw-byte digest framing; manifest resource path is authoritative; Registry dependent writes wait for complete readiness while unrelated Host health/status diagnostics remain available; immutable process-lifetime Registry/no hot reload; one Draft 2020-12 validator; CI/build meta-schema validation and local startup integrity without remote fetch; explicit package resources and installed-distribution tests; stable Registry ContractError identifiers separate from Domain ReasonCodes by default; separate manifest format version and no implicit fallback.

Consequences for AUTH-20:
- `SchemaVersion` is a positive integer; reject bool, float, string, zero and negative values. The WP06 string annotation must be corrected in a separate authoritative design synchronization.
- Typed version grammar and manifest identity rules are approved, but exact dependency package/pin/hash remains for dependency review.
- These approvals do not approve any unspecified event enum, field shape, privacy class, retention duration or new ReasonCode.

## 12. Unresolved closure register

| ID | Gap | Required authoritative closure | Status |
|---|---|---|---|
| F20-01 | Verify the exact 21-field envelope against merged DTO/Domain implementation when implementation gate opens | M2.9.6 persisted envelope + AUTH-13 + merged DTO/Domain | Design transcription closed; implementation conformance check deferred |
| F20-02 | TaskId exact character/length grammar | Task Protocol 1.0 source and merged Value Object | Open |
| F20-03 | validation_summary event applicability | M2.7.3 event rows + M2.9.6 nested object catalog | Open |
| F20-04 | process_identity nested schema | owning process/launch evidence contract | Open |
| F20-05 | process_identity_evidence nested schema | owning execution/evidence contract | Open |
| F20-06 | last_observation nested schema and redaction | owning recovery/observation contract | Open |
| F20-07 | failed_checks item schema and per-event cardinality | WP07 verification contract and each event row | Open |
| F20-08 | EvidenceType metadata per type | AUTH-24 §§5, 9.1–9.6, 9.2.1, 15; M2.9.6 eight-value enum; M2.7.3 §5.2.1/§8.2; WP07 §§2.3, 7.3–7.6 | Partially closed: exact event-level association constraints and the single launch/native_host execution.start_failed@1 tuple are recorded; no EvidenceType has an assigned verification_profile; Result profile checks are not Evidence profile assignments; byte-backed SHA-256 consistency is distinct from source trust; per-type association/cardinality, status transitions, trust ReasonCode mapping, future byte/media policy and fixtures remain incomplete; approved retention and metadata-only boundary apply |
| F20-09 | trust_reason / unknown_reason / failure_reason / failed_check exact values | owning event-specific ReasonCode or closed enum authority; PR01-B scope; AUTH-22 §4 | Partially closed: PR01-B has 44 codes with enforced event scopes. None is allowed for evidence.source_untrusted, execution.state_unknown, execution.stop_confirmation_failed or result.verification_failed; those ReasonCode-backed slots therefore have no admissible current value under the registry and remain blocked. `execution.precheck_failed` has policy/resource codes in scope, but singular `failed_check` is separately controlled and its exact catalog is unresolved. Plural `failed_checks` is ReasonCode[] max 64, deduplicated/sorted; event-scope fixtures and admissible subset remain unresolved. No free-form substitute, inferred scope, new code or scope amendment authorized |
| F20-10 | Event-specific executor/action/anchor_provider allowlists | owning Host Catalog / audit provider contract | Open |
| F20-11 | Per-field privacy, export visibility and retention | M2.7.3 §§10–11; AUTH-23 §§3–9, §15; AUTH-24 §§8–9, §15 | Source-backed handling baseline recorded; RET-01..05 close only the specified Evidence metadata retention relationships and cleanup safeguards. Exact event/version/field RedactionProfile, UI/log/export visibility, non-Evidence lifecycle periods, deletion/reset semantics and fixtures remain open |
| F20-12 | Seven historical v1 exact payload snapshots | M2.9.6 historical baseline at `68186d70cf230a6669ec1a25606505e33647b6c0`; baseline file blob `dafe344b6141b0ca5b22b36ffe3eb80ad161b9e0`; M2.9.6 §§3.2, 4.4–4.5; M2.10.1 §2 | Partially source-mapped: exact source-backed v1 payload key sets recovered for all seven events; immutable byte-level fixtures and historical schema assets not found in inspected design baseline, so exact snapshot/validator closure remains OPEN |
| F20-13 | Full 70-event field-to-source-to-fixture matrix | M2.7.3 §5.2.1 + M2.9.6 §3.2 + owner designs | Open |
| F20-14 | WP06 RenderRequest.schema_version string annotation | approved AUTH-16/17 integer decision | Approved decision; authoritative text update pending |

## 13. Required next design actions

1. Build a machine-reviewable 70-event matrix with one row per event and one row per payload field: source clause, JSON type, enum source/version, bound, conditional predicate, privacy disposition, Schema/Domain ownership and fixture ID.
2. Close F20-01 against the actual merged PR01-A/B/C/D DTO/Value Objects rather than relying only on prose tables.
3. Resolve nested objects and arrays from their owning source documents; no generic dict, arbitrary string or guessed enum fallback.
4. Link every enum field to its exact Domain enum and event-scoped value set. Treat source_type fields independently.
5. Close EvidenceCatalog per-type metadata and all fixed ReasonCode slots without adding unapproved values.
6. Produce privacy/retention/export traceability for every payload field, preserving immutable event history and controlled Evidence storage.
7. Recover exact historical v1 fixtures from authoritative historical sources.
8. Update AUTH-19 and the authoritative WP06 version annotation to reflect owner-approved AUTH-16/17 decisions.
9. Re-run 70/77 catalog consistency checks and fixture traceability review before PR01-E implementation planning.

## 14. Acceptance checklist

- [x] Identified authoritative source precedence and field closure criteria.
- [x] Transcribed the shared envelope and common primitive rules for audit.
- [x] Recorded M2.9.6 global payload/string/array/depth/node bounds.
- [x] Transcribed explicit v1 enum values and event-scoped source_type allowlists.
- [x] Reused PR01-B ReasonCode registry boundary; no new ReasonCodes invented.
- [x] Recorded WP05 policy v2 field-shape rules and WP07 Result/Evidence source rules.
- [x] Separated Schema-local conditional checks from Domain/Application provenance and lifecycle invariants.
- [x] Recorded explicit privacy prohibitions and known metadata-only boundaries.
- [x] Applied approved AUTH-16/17/18 decisions without extending them to unspecified fields.
- [x] Reconcile the exact 21-field envelope and transaction metadata requiredness against M2.9.6 §4.1 and AUTH-13 §2; implementation conformance remains deferred.
- [ ] Complete the 70-event per-field matrix and all source-clause links.
- [ ] Close nested object and failed_checks item shapes.
- [ ] Close EvidenceCatalog per-type metadata and fixed ReasonCode slots.
- [ ] Complete per-field privacy/export/retention matrix.
- [ ] Preserve exact seven historical v1 schema payload fixtures.
- [ ] Synchronize WP06 SchemaVersion annotation and AUTH-19 decision register.
- [ ] Keep WP00 E1 Windows 11 + Python 3.12 acceptance gate closed before any code implementation.

## 15. Safety and implementation gate

Design-only. This audit creates no JSON Schema, manifest, Registry code, validator dependency, package metadata, database migration, Host/Extension behavior, Executor capability or credential operation.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. No process execution, Executor activation, production credential issuance/consumption or automatic migration is authorized. `execution_enabled=false`; all executors remain disabled.


## 14. AUTH-23 privacy/export/retention baseline

AUTH-23 records the common 21-field envelope handling baseline, payload field-family mapping across the 70-event catalog, default-redacted export, prohibited log content, and lifecycle relationships. It does not invent privacy enums or retention durations. F20-11 remains open until exact field/profile mappings, per-type EvidenceCatalog retention, deletion decisions and fixtures are approved.


## 14. AUTH-24 EvidenceCatalog reconciliation

AUTH-24 (`docs/PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md`) inventories the existing eight-value M2.9.6 EvidenceType enum and distinguishes it from the separate eight candidate labels listed in WP07 §7.2. F20-08 remains open: the per-type source matrix, association scope, maximum bytes, media types, profile assignment and retention class are not fully specified. The 1 MiB Result JSON limit is not an Evidence attachment limit. Only the `launch` + `native_host` pairing for the specific `execution.start_failed@1` use case is explicit. AUTH-24 owner decision directions are approved (A24-01..09 = B; A24-10..11 = A; A24-12 = B), but no new enum/ReasonCode, per-type profile assignment or concrete retention value is approved; F20-08 remains open for those missing values.


## AUTH-24 owner decision reconciliation — 2026-12-11

The owner approved A24-01..A24-12 (A24-01..09 = B; A24-10..11 = A; A24-12 = B). AUTH-24 now records the approved EvidenceType taxonomy boundary, fail-closed source/association handling, no inferred generic Evidence byte limit or MIME wildcard, per-type verification and retention decisions, reuse-only of approved ReasonCodes, metadata-only storage (`evidence.storage_ref=NULL`), the exact three-field `evidence.registered@1` payload, and mandatory positive/negative/boundary fixtures after matrices are specified. F20-08 remains open because concrete per-type source/association/size/media/profile/retention/ReasonCode values and fixtures are not all defined. No new enum, ReasonCode, schema or implementation behavior is approved by implication.


## 15. AUTH-24 approved Evidence retention reconciliation — 2026-12-11

Owner-approved RET-01..05 are authoritative for Evidence metadata retention and supersede any earlier statement in this audit that all per-type Evidence retention values remain wholly unassigned:

- `request`, `policy`, `authorization`, `launch` and `runtime` metadata: retain at least as long as the audit event(s) that reference the metadata. This is a relative minimum, not a numeric duration or permanent-retention rule.
- `result` Evidence metadata: coordinate with the associated Result lifecycle. The Result retention duration remains a separate unresolved decision.
- `mock` Evidence metadata: 30 days after the associated task reaches terminal state; expiry makes it a cleanup-review candidate only.
- `import` Evidence metadata: 90 days after import; expiry makes it a cleanup-review candidate only.
- Cleanup requires reference checks. Any retained audit event, Result or other live object reference blocks cleanup. Audit history remains append-only and is never rewritten or deleted to simulate retention.
- `evidence.storage_ref=NULL`; this remains metadata-only. No binary Evidence storage or binary cleanup is authorized.
- Backup, restore, legal hold, database reset and user-initiated clear semantics remain unapproved. Audit-event, Result payload, diagnostics, export, authorization snapshot and imported-package retention remain separate lifecycle decisions.

These approvals do not authorize automatic expiry processing, deletion, database mutation or implementation. F20-08 is only partially closed; F20-11 remains open for complete per-field privacy/export/logging/retention mapping and fixtures.


## 16. AUTH-24 Evidence association reconciliation — 2026-12-11

AUTH-24 §9.2.1 now separates owning event-envelope associations from Evidence-manifest references. The source-backed event constraints are: `evidence.registered@1` requires `evidence_id` and permits other association IDs only where the owning domain contract makes them applicable; `evidence.digest_verified@1` and `evidence.source_untrusted@1` require only `evidence_id`; `evidence.conflict_detected@1` requires `evidence_id` with task/attempt/result associations only when applicable; and `execution.start_failed@1` requires task, attempt and host-session associations while its `evidence_id` identifies Host-generated `launch` Evidence with `source_type=native_host`.

The general manifest fields `task_id`, `execution_attempt_id`, and `result_id` remain applicability-qualified, not universal. Any supplied attempt must exist and belong to the same task; any supplied Result reference must be the corresponding Result and must not cross task boundaries. Mock Result no-attempt rules are not generalized to Mock Evidence. Event-envelope associations are not automatically copied to or inferred from Evidence-manifest associations. No other EvidenceType tuple, cardinality, taskless/global scope, or multi-object sharing rule is approved. F20-08 remains partially closed; unspecified combinations remain fail-closed.


## 17. Singular `failed_check` semantic trace — WP12 precheck inventory (2026-12-11)

A targeted source trace was performed against `docs/M2.10.17-WP12-GIT-STATUS-EXECUTOR-SECURITY-DESIGN.md` §7.1. It defines ten ordered pre-consumption checks: (1) task state is AUTHORIZED and authorization request/credential are valid; (2) task revision/request digest/policy binding digest are unchanged; (3) token is ISSUED, unexpired and max_uses=1; (4) token claims bind the exact git/status action, task, revision, resource digest, R1 risk and installation; (5) current Settings/root identity is revalidated; (6) Git runtime signature/hash/version is revalidated; (7) ProcessSupervisor/Job Object capability is available; (8) global execution and git-status executor switches are enabled; (9) output/time/environment limits are complete; and (10) no duplicate attempt/idempotency exists in the task scope.

This is an authoritative procedural inventory for the WP12 Git Status launch path, not a normative value catalog for the singular `failed_check` field. WP12 assigns no stable machine identifier to each check, does not define whether `failed_check` mirrors the event `reason_code`, and does not define a general cross-executor check catalog. The ordered prose steps therefore must not be copied into a Schema enum or treated as stable identifiers. In particular, check 8 is documented as necessarily false under the current disabled execution baseline; this does not authorize a new `failed_check` value.

Disposition: F20-09 remains open. Preserve the field as a controlled, non-free-text value with no newly authorized values. The 11 PR01-B ReasonCodes scoped to `execution.precheck_failed` remain evidence only for the event-level `reason_code` slot, not an approved `failed_check` catalog. Closure requires an owner-approved decision defining the field's semantic relationship to `reason_code`, stable identifier grammar/catalog and scope (including whether WP12's executor-specific checks are exhaustive or illustrative), plus positive/negative/boundary fixtures. No runtime code, Schema, enum, or ReasonCode registry was changed.


## 18. Executor / Action / AnchorProvider authority trace — F20-10 (2026-12-11)

### 18.1 Task-protocol intake identifiers are not execution authorization

The current Host TaskRequestFactory and legacy Native Host intake validator define the protocol-level executor vocabulary as the closed set `powershell`, `git`, `python`, `file`, `data`, `workflow`. This is an intake/identifier allowlist only. It does not mean any listed executor is implemented, eligible, or enabled. The Host TaskRequestFactory accepts `action` as a non-empty string of at most 80 characters at intake; it does not establish a global action enum. Unknown or unsupported action semantics must be rejected later by the authoritative Host Policy Catalog, not treated as authorized because the task DTO accepted the string.

### 18.2 Host Policy Catalog candidate executor/action authority

WP05 §4.2 defines the exact Host v1 candidate matrix: `git/status`, `git/diff`, `git/log`, `git/branch_list`, `data/json_validate`, and `data/csv_inspect`. These six pairs are candidate-policy entries only; both `git` and `data` executors remain disabled and global `execution_enabled=false`. WP05 §12.2 explicitly rejects `git/show`, `data/summarize`, File, Python, PowerShell, Workflow, and unknown actions from this Host v1 candidate catalog. M2.7.1 contains broader planning matrices (including File read/list/stat and additional Git/Data actions), but planning entries are not Host v1 Catalog admission. WP12 §1 narrows its independent single-executor design to task executor `git`, action `status`, PolicyRuleId `host.git.status.r1.v1`, with implementation identifier `git_status_executor_v1`; that implementation identifier is not interchangeable with the task's `executor` field.

Disposition for event fields: use the owning event/domain contract and exact Host Catalog version as authority. The protocol executor vocabulary, Host candidate matrix, PolicyRuleId, and concrete executor implementation ID are distinct namespaces and must not be merged into one enum. For current WP05 candidate evaluation, the six pairs above are the only candidate pairs; they still do not enable execution. Other action strings may pass intake shape validation but must fail closed at policy evaluation unless an exact versioned Catalog rule admits them. No general action enum or identifier grammar beyond the source-backed intake constraints is approved by this audit.

### 18.3 `audit.anchor_created.anchor_provider`

M2.7.3 defines `audit.anchor_created` as a future event emitted only after Host verifies an external anchoring receipt; it identifies `anchor_provider`, `anchor_digest`, and `receipt_digest`, and expressly says no receipt means no event. The inspected authority documents define no provider names, provider registry, provider identifier grammar, protocol, trust roots, receipt schema, or versioned provider allowlist. Therefore there are currently zero approved provider values. Do not infer providers from cloud vendors, Git hosting services, or generic external storage names. The event remains unavailable unless a separately approved provider contract defines provider identity, verification trust, receipt shape, versioning, and fixtures.

### 18.4 Closure disposition

F20-10 is partially source-mapped but remains OPEN. Source-backed facts now include: protocol executor intake set; distinction between intake vocabulary and execution permission; six WP05 Host v1 candidate pairs; WP12's single `git/status` design and distinct implementation ID; and the absence of any approved anchor provider catalog. Exact event-specific schema bindings, namespace-specific identifier grammar/version authority, and all anchor provider/receipt semantics remain unresolved. No provider value, new executor/action, schema enum, runtime behavior, or execution capability is authorized. All executors remain disabled and `execution_enabled=false`.


## 19. F20-11 follow-up — field privacy, export, logging and retention authority (2026-12-11)

This follow-up reconciles M2.7.3 §§10–11, M2.9.6 §4.4.1, AUTH-21 F21-13, AUTH-22 §7, AUTH-23 §§3–9 and AUTH-24 §§9/15. It records source-backed handling rules without converting review labels into production values.

### 19.1 What is established

- AUTH-23 inventories all 21 persisted envelope fields and the payload field families mapped from the 70-event AUTH-21 catalog. Its P0–P3 labels are review-only shorthand, not a privacy enum, Schema value, or authorization to disclose.
- M2.7.3 §§10.1–10.2 establishes prohibited-content rules and minimum-necessary recording: no credentials/secrets, full file contents, unnecessary personal data, complete commands/scripts, or sensitive access-enabling paths/account information in ordinary audit events; use policy resource IDs/redacted values, digest plus byte length when integrity is needed, and bounded/escaped untrusted task text.
- Export baseline is established: external export defaults to a redacted view; raw view requires explicit user selection and clear notice; no automatic upload/send. Existing RedactionProfile values are `default_v1` and `strict_v1`, and Audit/Application must verify that the selected profile was actually applied. This does not establish a field-to-profile assignment matrix.
- Logging baseline prohibits credentials, raw task content, complete commands/scripts, unrestricted paths, file contents, unredacted Evidence bytes, rejected payload values and raw exception strings. Stable event IDs, bounded ReasonCodes, safe mapped messages, controlled status values and digests may be logged only as necessary. Unresolved content-bearing fields default to no log emission.
- Nested structural privacy prohibitions are source-backed: `process_identity` excludes command line/environment/full path; `last_observation` excludes arbitrary log text; `resource_summary` excludes paths, filenames, contents, commands, raw parameters and credentials; Evidence ID arrays do not carry bytes or URLs; reason-like fields do not carry raw exception messages.
- RET-01..RET-05 approve only the specified Evidence metadata lifecycle relationships and mock/import periods. They do not set audit-event, Result, diagnostics, export, snapshot or imported-package durations.

### 19.2 Lifecycle authority by data class

| Data class | Established authority | Still open |
|---|---|---|
| Immutable audit events | Append-only history; corrections are additive; referenced Evidence metadata cannot be cleaned while retained events reference it | Retention duration, clear/reset behavior, backup/deletion semantics |
| Ordinary diagnostics | Separate lifecycle from security audit events | Duration, rotation, size cap and deletion |
| Evidence metadata | RET-01..05: request/policy/authorization/launch/runtime at least as long as referencing events; result follows Result lifecycle; mock 30 days after task terminal state; import 90 days after import; expiry only creates cleanup candidate and references block cleanup | Remaining EvidenceCatalog dimensions and backup/restore/legal-hold/reset/user-clear semantics |
| Evidence bytes | No binary Evidence storage; `evidence.storage_ref=NULL` | Any future file store requires separate design and approval |
| Authorization snapshots | Immutable; retained at least as long as related audit events where specified | Disposal and export treatment |
| Result payloads | Original Result immutable; Result Evidence metadata follows associated Result lifecycle | Result retention class/duration and deletion |
| Export files | Separate artifact, not the audit ledger | Expiration, cleanup, deletion and backup |
| Imported audit packages | Imported/unverified; not authoritative ledger | Local storage retention and cleanup |

### 19.3 Exact closure boundary

F20-11 is **partially source-mapped and remains OPEN**. Prohibitions, minimization, default-redacted export, no-auto-upload, baseline log exclusions, structural nested-object prohibitions, append-only audit history and the approved Evidence metadata retention subset are established. The following are not established and must not be inferred:

1. A complete event_type@version@field_path privacy-class assignment (P0–P3 remain review labels only).
2. Exact field-by-field mapping to `default_v1` or `strict_v1`, including historical v1 export behavior and unknown/future fields.
3. Export pseudonymization algorithm, key lifecycle, referential transformation rules, raw-export confirmation/audit behavior, and Evidence export scope.
4. Per-field UI visibility and diagnostic/log visibility, including exact redaction and rotation behavior.
5. Numeric retention periods and deletion/reset semantics for audit events, Results, diagnostics, exports, snapshots and imported packages; plus backup, restore and legal-hold behavior.
6. Version-specific positive/negative privacy, export, logging and retention fixtures for all 77 event-version entries.

Do not infer that a field is externally safe merely because it is P0/P1, that a persisted field is automatically loggable, or that the existence of a RedactionProfile closes its field mapping. Do not infer a retention duration from append-only semantics, immutability, EvidenceType, or the approved relative Evidence metadata relationships.

No new privacy enum, RedactionProfile, export mode, retention period, ReasonCode, event field or runtime behavior is approved. F20-11 remains open pending explicit owner decisions and source-backed per-field mappings. Documentation-only; `execution_enabled=false`; all executors remain disabled.


## 20. F20-12 follow-up — historical v1 payload source recovery (2026-12-11)

### 20.1 Historical authority and method

The original M2.9.6 design baseline is explicitly identified by its own header as main commit `68186d70cf230a6669ec1a25606505e33647b6c0`. At that exact ref, `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` resolves to blob `dafe344b6141b0ca5b22b36ffe3eb80ad161b9e0`. Its §§3.2, 4.4 and 4.5 are the historical source inspected for the seven pre-upgrade event contracts. M2.10.1 §2 independently confirms the four Result event upgrade and explicitly requires historical v1 validators to retain their old semantics.

This audit separates envelope association columns from `payload_json`. The IDs in the M2.9.6 event table's association column are not silently copied into the payload key set. M2.9.6 §4.5 also explicitly says the old Policy `evaluation_id` was an Application Service internal idempotency key, not a payload field.

### 20.2 Recovered historical v1 payload key sets

The following are the source-backed historical v1 payload members recorded in the original M2.9.6 §3.2 event catalog. These are not inferred by subtracting v2 fields.

| Historical event | Envelope associations in original catalog | Historical v1 payload keys | Historical outcome |
|---|---|---|---|
| `policy.evaluated@1` | `task_id`, `request_revision` | `policy_version`, `risk_level`, `decision` | `accepted` / `rejected` |
| `policy.denied@1` | `task_id`, `request_revision` | `policy_id`, `reason_code`, `risk_level` | `rejected` |
| `policy.candidate_eligible@1` | `task_id`, `request_revision` | `policy_id`, `risk_level`, `allow_candidate` (fixed true) | `accepted` |
| `result.received@1` | `task_id`, `execution_attempt_id`, `result_id` | `source_type`, `payload_digest` | `observed` |
| `result.normalized@1` | `task_id`, `execution_attempt_id`, `result_id` | `schema_version`, `result_digest` | `verified` |
| `result.verification_passed@1` | `task_id`, `execution_attempt_id`, `result_id` | `verification_profile`, `evidence_ids` | `verified` |
| `result.verification_failed@1` | `task_id`, `execution_attempt_id`, `result_id` | `reason_code`, `failed_checks` | `rejected` / `unverified` |

Historical `result.received@1.source_type` uses the event-scoped M2.9.6 §4.4.1 values: `host_internal`, `mock`, `executor_observation`, `imported`, `unknown`. This scope is not generalized to any other event. The original common field registry and §4.4.1 also supply the applicable primitive families: digest fields are HexDigest; IDs are OpaqueId; `verification_profile` uses the then-current v1 enum; `evidence_ids` is a deduplicated, ASCII-sorted OpaqueId set with at most 256 entries; `failed_checks` is a deduplicated, stable-sorted ReasonCode array with at most 64 entries. These type/array rules are recorded as source-backed constraints, but they do not replace the need for the exact historical JSON Schema assets and byte fixtures.

### 20.3 Upgrade-boundary corroboration

- M2.9.6.2's policy upgrade explicitly changed the three current Policy writes to v2 and retained the corresponding v1 validators as read-only. Its change record shows v2 adds the evaluation snapshot/digest/conditional resource binding fields; it does not authorize rewriting old v1 events.
- M2.10.1 §2 explicitly upgraded the four Result events to v2 to support task-scoped Mock Result and attempt-scoped executor observations. It explicitly says historical v1 validators retain their original semantics. The original v1 Result event table has `execution_attempt_id` as an envelope association for each event; do not retrofit the v2 mock no-attempt rule into historical v1.
- The seven v1 entries remain historical read-only versions in the 77-entry compatibility set; no new v1 writes are authorized.

### 20.4 Remaining gap and disposition

F20-12 is **PARTIALLY SOURCE-MAPPED; exact historical snapshot closure remains OPEN**. This pass recovered the original event-level payload member sets and several event-scoped type/bound rules from the exact historical M2.9.6 baseline. The inspected baseline does not itself provide seven complete immutable JSON Schema files, nor representative canonical historical event bytes/fixtures with which to prove byte-for-byte acceptance behavior. The following remain required:

1. Recover the actual historical v1 Schema assets (or an authoritative, content-addressed equivalent) from repository history/package artifacts; do not synthesize them from prose or v2.
2. Recover immutable positive and negative v1 payload fixtures for all seven event versions, including omitted-versus-null behavior and exact additional-property rejection.
3. Verify historical enum catalogs, conditional requirements, envelope/payload duplication rules, and hash verification against the actual validator implementation/artifacts once found.
4. Preserve original event bytes, event hashes, sequence numbers, transaction ordinals and transaction metadata; do not rewrite or normalize historical records.
5. Add explicit fixture provenance (commit/ref, path, blob/content digest) and prove each historical validator is read-only and selected only by exact `event_type@version`.

No historical fixture, Schema file, field default, enum expansion or migration behavior is invented or approved by this audit. F20-12 remains open until the immutable historical assets and fixtures are recovered. Documentation-only; no Schema/Manifest/Registry implementation; `execution_enabled=false`; all executors remain disabled.


### 20.5 Second-round repository-history and package-asset trace (2026-12-11)

A second pass checked whether the historical v1 Schema assets or byte fixtures existed in Git history and were later removed.

**Tree/ref inspection.** Recursive Git trees were inspected at:
- Historical baseline `68186d70cf230a6669ec1a25606505e33647b6c0` (104 tree entries; not truncated).
- M2.9.6 design branch head `37c80ffaf85da04c1923a6d6cd0d7cd85b0ddd83` (104 entries; not truncated).
- M2.9.6.2 policy-upgrade branch head `28c687f7c07851035c08be7b99ffab15827b25d6` (105 entries; not truncated).
- PR01-E review branch head `e85ea574142df8e3d25397125a1b25811e308650` (220 entries; not truncated).
- Merged main head after PR01-D `ed73c4efcb8b5652ba4dd4de57c5b72bb85d006d` (204 entries; not truncated).

At the historical baseline and M2.9.6 branch refs, the matching tree entries include the M2.9.6 design document, SQLite schema design, Native Messaging contract, extension message-contract implementation and general DOM/message fixtures. They do not include a `host/clea_host/contracts/` package, event JSON Schema assets, a Schema Manifest, or the seven Policy/Result historical event payload fixtures. The policy-upgrade branch adds the M2.9.6.2 design document but no machine-readable event Schema assets. The current PR01-E tree contains the audit/design documents and unrelated existing extension/JCS fixtures; it still contains no event Schema JSON assets or historical Policy/Result payload fixture set.

**Commit-history trace.** GitHub commit search for `schema` surfaced the commits whose messages introduced machine-readable event-schema requirements. Inspection of the commit objects shows:
- `23a339ddbd2960cedb16c4e194482226a5697009` (“specify packaged machine-readable event schemas”) modifies only `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` (+11 lines), adding a design requirement and suggested package path; it creates no package asset.
- `721a05816d07a36170f7db1337a3e17075b7517a` (“add strict policy event v2 payload schemas”) modifies only that same design document (+41/-11), describing v2 payload rules; it creates no JSON Schema or fixture file.
- `16503323a8774bac7ee0e4c129c2d653b640f333` modifies only the M2.9.6 design document to clarify field mappings.
- `efe11b7d4a4ad515a5b71ad863bcc30166b007eb` modifies only the M2.9.6 design document to clarify manifest digest rules.
The repository's active branch listing includes the historical design branches, review branches and PR01-A through PR01-D implementation branches. The targeted branch-name search for `schema` returned only the M2.9.2 SQLite schema design branch and this PR01-E authorization/schema-closure branch; no separate historical event-Schema implementation branch was identified.

**Finding.** The available repository evidence supports a stronger conclusion than the first pass: the seven historical v1 event Schema files and their immutable payload fixtures were not found in the historical baseline tree, the M2.9.6 / M2.9.6.2 branch heads, the current PR01-E tree, or the inspected commits that introduced the machine-readable-schema requirements. Those commits were documentation-only. There is therefore no repository-history evidence that such event-Schema assets once existed and were later deleted. This is bounded to the repository refs/commit objects and branch metadata inspected; it does not prove that no untracked local copy or external CI/package artifact ever existed.

**Disposition and next evidence source.** F20-12 remains **PARTIALLY SOURCE-MAPPED; exact historical snapshot closure OPEN**. The prose contracts and key sets recovered in §§20.1–20.3 remain useful design authority but are not executable historical validators and cannot prove omitted/null/additional-property behavior. Do not reconstruct seven “historical” schemas from prose, infer them from v2, or relabel newly authored fixtures as historical. The only remaining legitimate recovery avenues are any independently retained, provenance-bearing release/build/package artifact or user-held historical export that can be tied to an exact commit/version and content digest. If none exists, the owner must explicitly decide how the seven read-only historical versions are to be supported or whether an approved migration/compatibility disposition is required; that decision is not made by this audit.

No Schema, Manifest, fixture, validator, runtime code, or migration was created or changed. Documentation-only; `execution_enabled=false`; all executors remain disabled.


### 20.6 Owner decision preparation — historical v1 compatibility disposition (2026-12-11)

This section prepares, but does not make, the owner decision required if no provenance-bearing historical Schema/fixture package can be recovered. It is constrained by AUTH-16/17/18 B, M2.10.1 §2, M2.10.6 §§1–2/15 and the F20-12 findings above.

**Non-negotiable constraints already established**
- The seven `event_type@1` entries are historical read-only versions; no new v1 writes.
- A historical v1 event must never be amended with v2 fields, default-filled, reinterpreted under v2, or rewritten to change its original bytes/hash/sequence/transaction metadata.
- No current-version fallback is allowed for an unknown or unsupported version.
- AUTH-17 B says retain exact historical readers/assets while supported; otherwise the affected feature is unavailable. Host downgrade is denied; startup auto-migration and implicit semantic migration are prohibited.
- Registry readiness gates dependent writes, while Host health/status diagnostics remain available.

**Decision boundary.** The missing historical assets affect the ability to validate/read historical v1 events exactly. They do not erase the source-backed prose descriptions recovered in §§20.1–20.3, but those descriptions are insufficient to implement a byte-exact historical validator. This audit cannot declare existing historical records valid or invalid without the original validator/fixtures.

**Owner choices for the next formal decision**

| Choice | Disposition | Benefits | Consequences / required gates |
|---|---|---|---|
| A — Pause historical compatibility closure | Keep F20-12 and PR01-E historical-reader portion blocked while an owner-designated search is made for provenance-bearing external package/build exports. | Avoids prematurely changing the compatibility promise; preserves the possibility of exact recovery. | No claim of complete 77-entry Registry readiness; no implementation or merge of PR01-E; define a bounded search scope and evidence deadline before reconsideration. |
| B — Feature unavailable without exact assets | If the bounded recovery search finds no exact historical assets, explicitly mark historical v1 validation/read/import unavailable. Keep the seven entries documented as historical compatibility obligations but do not register executable validators. | Aligns with AUTH-17 B's “otherwise feature unavailable” rule and avoids fabricating historical behavior. | Must define affected surfaces precisely (local ledger read, audit verification, import, export/replay, diagnostics); existing data must not be deleted or rewritten. Any dependent operation fails closed with a stable Registry-level unavailable condition, not an invented Domain ReasonCode. Requires owner approval and contract/acceptance updates before implementation. |
| C — Preserve data, defer interpretation | Keep historical bytes and metadata opaque and preserved, allow only non-semantic storage/backup/diagnostic handling, and block any operation requiring v1 semantic validation until exact assets are recovered. | Protects evidence without asserting semantic validity; can be used as a temporary containment posture. | Must specify whether startup can reach ready state, whether audit-chain verification can proceed, and which reads/exports are blocked. It cannot be represented as satisfying the seven-validator requirement or full 77-entry Registry acceptance. Requires owner approval and explicit readiness semantics. |

Choice B is the direct application of AUTH-17 B if the recovery search is formally closed with no exact assets. Choice C is a temporary preservation posture, not a substitute validator or a final satisfaction of PR01-E's 77-entry requirement. Choice A retains the current blocked state while further recovery is pursued. No choice is selected by this document.

**Required clarifications before approval.** If the owner selects B or C, the decision must explicitly state the effect on: (1) existing local ledger startup/readiness; (2) audit-chain integrity verification across historical events; (3) read-only inspection and export; (4) imported audit-package validation; (5) backup/restore; (6) new writes referencing historical records; and (7) user-visible diagnostics. It must also specify whether the decision is temporary or permanent and the exact condition for reconsideration. These are product/contract semantics, not fields or ReasonCodes to invent in AUTH-20.

**Current recommendation for approval.** Select A until a bounded external-artifact search is completed. If that search returns no provenance-bearing historical package, return with Choice B as the default AUTH-17-consistent disposition, accompanied by the seven surface-specific effects listed above. This is a recommendation only, not an owner decision.

No decision has been recorded as approved. No Schema/Manifest/fixture/validator, runtime code, migration or execution capability was created or changed. Documentation-only; `execution_enabled=false`; all executors remain disabled.
