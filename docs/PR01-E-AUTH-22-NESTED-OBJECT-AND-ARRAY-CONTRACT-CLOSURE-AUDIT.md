# PR01-E AUTH-22 — Nested Object and Array Contract Closure Audit

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: corrected authority audit; structural closure is partial and explicitly separated from semantic/privacy/fixture closure
- Date: 2026-12-11
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Authorities: M2.9.6 §§3–4.5; M2.7.3 §§5.2.1–8.2; M2.10.10 WP05 §9.4; M2.10.12 WP07 §§2.3, 4, 5, 7.1–7.6; AUTH-19/20/21
- Safety: design-only; `execution_enabled=false`; all executors remain disabled

## 1. Correction and method

The previous AUTH-22 draft marked several nested fields as having no known structure. That was too conservative and contradicted M2.9.6 §4.4.1, which already specifies exact shapes for `event_range`, `validation_summary`, `process_identity`, `process_identity_evidence`, `last_observation`, `failed_checks`, `evidence_ids` and `conflicting_evidence_ids`, as well as the policy v2 `resource_summary`.

This revision treats those source-defined shapes as structural authority. It does **not** claim full field closure: event applicability, cross-event/domain invariants, privacy/export/retention and version-specific fixtures remain separate gates. No new enum, ReasonCode, media type, retention duration, bound or fixture ID is invented.

## 2. Authoritative nested object shapes

### 2.1 `event_range`

**Structural status: CLOSED. Applicability/fixtures: OPEN.**

- Exact keys: `range_start`, `range_end`; no extra keys.
- Both are UInt63 JSON integers.
- `range_start > 0` and `range_start <= range_end`.
- Authority: M2.9.6 §4.4.1.
- Do not infer that audit export's `event_range` has a different tuple/object form. Confirm each event's requiredness and inclusive semantics against its owning event clause before fixture closure.

### 2.2 `validation_summary`

**Structural status: CLOSED. Event/version synchronization and fixtures: OPEN.**

- Exact keys: `schema_version`, `checked_field_count`, `invalid_field_count`, `canonicalization_version`.
- Counts are nonnegative JSON integers; successful validation requires `invalid_field_count=0`.
- `schema_version` is a positive JSON integer under the owner-approved AUTH-16 B decision; reject bool, float, zero, negative and implicit coercion.
- `canonicalization_version` must use the PR01-D canonicalization version authority, not an arbitrary free-form value.
- Authority: M2.9.6 §4.4.1; AUTH-16 B; merged PR01-D.
- Event mapping: M2.9.6 §3 names it on `task.schema_validated`. Do not extend its applicability to other events without authority.
- Remaining: synchronize stale WP06 `RenderRequest.schema_version: str` text; establish any narrower count bounds from the owning validator; add success/failure and primitive-type fixtures.

### 2.3 `process_identity`

**Structural status: CLOSED. Host-truth/privacy fixtures: OPEN.**

- Exact keys: `pid` (UInt32), `creation_time_utc` (UtcTimestamp), `image_digest` (HexDigest), `process_file_id_digest` (HexDigest).
- Prohibited: command line, environment variables and full path.
- Authority: M2.9.6 §4.4.1.
- Event mapping: `execution.stop_confirmed` names `process_identity`; `execution.started` embeds it through `process_identity_evidence`.
- Remaining: Host-side observation/provenance and process-liveness truth are Domain/Application concerns; add UInt32/digest/time and prohibited-content fixtures. No platform-specific fields may be added without a versioned authority decision.

### 2.4 `process_identity_evidence`

**Structural status: CLOSED. Provenance/privacy/fixtures: OPEN.**

- Exact members: `process_identity`, `host_session_id`, `handle_verified`, `observed_at_utc`.
- `process_identity` is the exact object in §2.3.
- `host_session_id` is OpaqueId; `handle_verified` is JSON boolean; `observed_at_utc` is UtcTimestamp.
- `handle_verified=false` cannot support a verified start/stop fact.
- Authority: M2.9.6 §4.4.1.
- Remaining: validate same-session/attempt association in Domain/Application; specify retention/export treatment; add false-handle and cross-session negative fixtures.

### 2.5 `last_observation`

**Structural status: CLOSED. Enum/applicability/privacy/fixtures: OPEN.**

- Exact keys: `observation_type`, `observed_at_utc`, and `evidence_id` when applicable.
- `observed_at_utc` is UtcTimestamp; `evidence_id` is OpaqueId when present.
- Arbitrary log text is forbidden.
- Authority: M2.9.6 §4.4.1.
- Event mapping: `execution.stop_confirmation_failed`.
- Remaining: the exact `observation_type` allowlist and the evidence_id applicability predicate must be sourced from the owning observation/evidence catalog. Omission is not interchangeable with JSON null. Add extra-key, free-text, enum and conditional-reference fixtures.

### 2.6 `resource_summary`

**Structural status: CLOSED. Resolver/version and cross-event fixture closure remains WP05-owned.**

- Exact keys: `root_id` (OpaqueId), `resource_type` (`git_repository` | `data_file_root`), `object_kind` (`directory` | `regular_file`), `resolver_version` (fixed version-format string).
- No display path, absolute/relative path, filename, file content, command, raw parameter or credential.
- Appears only after ResourceResolver succeeds and `resource_digest` is computable; the policy v2 event rules define its exact conditional use.
- Authority: M2.9.6 §§4.4.1–4.4.2 and M2.10.10 WP05 §9.4.
- Do not generalize it to other events or versions.

## 3. Array contract dispositions

### 3.1 `failed_checks`

**Item type and global bound: ESTABLISHED. Event-scope fixtures: OPEN.**

- Array of ReasonCode values; maximum 64 items.
- Deduplicate and normalize in stable dictionary order.
- Authority: M2.9.6 §§4.3–4.4.1; WP07 §5.2; PR01-B ReasonCode registry.
- Used by `result.verification_failed@2`; each code must be registered and allowed for this event scope.
- Empty-array validity must be determined by the owning verification-profile contract; maximum cardinality alone does not settle minimum cardinality.
- Required tests: 0/1/64/65 items, duplicates, unsorted input, unknown code and registered-but-out-of-scope code.

### 3.2 `evidence_ids` and `conflicting_evidence_ids`

**Shape/cardinality/order: ESTABLISHED IN M2.9.6; per-event applicability: OPEN.**

- Arrays of OpaqueId references; maximum 256 items.
- Set semantics: deduplicate and sort by ASCII ID order.
- No file content or URL.
- `conflicting_evidence_ids` represents an actual irreconcilable evidence conflict; WP07 §7.6 also requires canonical ASCII ordering and deduplication of the conflicting pair.
- Authority: M2.9.6 §4.4.1; WP07 §§5.2, 7.6.
- Remaining: event-specific minimum/cardinality and same-task/result ownership are Domain/Application rules; add fixtures for bounds, duplicates, order, malformed IDs and invalid associations.

### 3.3 `execution_blockers`

**CLOSED; retained here for cross-reference.**

- Exactly three distinct ExecutionBlocker values, ASCII sorted:
  `GLOBAL_EXECUTION_DISABLED`, `EXECUTOR_DISABLED`, `EXECUTION_PHASE_NOT_APPROVED`.
- Only `policy.evaluated@2` and `policy.candidate_eligible@2`.
- Not a ReasonCode array.
- Authority: M2.9.6 §§4.4.1–4.4.2 and AUTH-20 §5.2.

## 4. Singular reason-like fields remain distinct

| Field | Event | Authority and disposition |
|---|---|---|
| `failed_check` | `execution.precheck_failed@1` | M2.9.6 §3/§4.4: stable ReasonCode or corresponding controlled enum; exact allowed catalog still needs source closure. It is not the plural array. |
| `failed_checks` | `result.verification_failed@2` | ReasonCode array, max 64, deduplicated and sorted; PR01-B registry and event scope apply. |
| `trust_reason` | `evidence.source_untrusted@1` | WP07 §§7.4, 7.6: fixed PR01-B ReasonCode; no free text. |
| `unknown_reason` | `execution.state_unknown@1` | M2.9.6 §3/§4.4: stable ReasonCode or corresponding controlled enum; exact event-specific values remain open. |
| `failure_reason` | `execution.stop_confirmation_failed@1` | M2.9.6 §3/§4.4: stable ReasonCode or corresponding controlled enum; exact event-specific values remain open. |
| `trust_notes` | EvidenceManifest semantics | WP07 §7.3: fixed ReasonCode; not automatically an event payload field or a new SQLite column. |

The merged PR01-B registry remains the only ReasonCode authority. AUTH-22 adds no codes and does not convert arbitrary diagnostics into ReasonCodes.

## 5. EvidenceManifest and EvidenceCatalog boundary

WP07 distinguishes Evidence domain/manifest metadata from the `evidence.registered@1` event payload.

Evidence domain inventory includes `evidence_id`, optional task/attempt/result associations, `evidence_type`, `source_type`, `content_digest`, `storage_ref` and `recorded_at_utc`. Manifest semantics additionally name `source_version`, `created_at_utc`, `media_type`, `byte_length`, `verification_status` and `trust_notes` (WP07 §§2.3, 7.3).

These are not permission to add fields to `evidence.registered@1`: WP07 §7.4 fixes that payload to `evidence_type`, `source_type` and `evidence_digest`. Do not add DTO-only manifest fields to the M2.9.2 evidence table without an approved schema change.

WP07 §7.2 names the initial EvidenceType categories:
`result_payload`, `result_manifest`, `schema_validation`, `digest_check`, `provenance_observation`, `launch`, `imported_artifact`, `mock_fixture`.

For each EvidenceType the fixed read-only EvidenceCatalog must declare:
- allowed EvidenceSourceType values;
- task/attempt/result association permissions;
- maximum byte length;
- media type;
- verification profile;
- retention class.

The inspected authority does not supply all per-type values. Do not invent them. New categories require an authoritative catalog revision. Category membership alone does not imply trust or execution permission.

Additional WP07 invariants:
- Host recomputes content_digest and byte_length from actual bytes.
- A digest string without underlying bytes cannot produce `evidence.digest_verified` or a verified state.
- `storage_ref` is Host-generated and controlled; it remains NULL while WP07 creates no binary evidence files.
- Untrusted source, digest verification and execution truth are separate facts.
- Conflicts preserve original Evidence/Result; no last-write-wins.

## 6. Immutable authorization snapshots are separate resources

M2.7.3 §5.2.1.1 and §5.2.1.1.2 define versioned immutable R3/R4 risk-notice and final-confirmation snapshots. Ordinary authorization events carry snapshot/view IDs, versions and digests rather than copying the complete snapshot body. Snapshot schemas, canonical bytes, rendering and task/request/challenge/UI-session bindings must be audited against their owning definitions and fixtures. Do not infer a generic nested object from the semantic inventory.

## 7. Privacy, retention and export

Source-backed structural prohibitions include:
- no command line, environment variables or full paths in process identity;
- no arbitrary log text in last_observation;
- no file contents or URLs in evidence ID arrays;
- no paths, filenames, contents, commands, raw parameters or credentials in resource_summary;
- no raw exception messages in reason-like fields;
- no binary evidence payload duplicated into event JSON.

These prohibitions do not establish a complete per-field privacy class, export visibility, log policy or retention duration. Those remain open unless an owning authority explicitly defines them. Do not infer retention from EvidenceType or from the requirement to preserve immutable authorization snapshots.

## 8. Schema versus Domain ownership

| Concern | Schema / strict parser | Domain / Application / UoW |
|---|---|---|
| Exact object/array JSON type, keys, closed keys | Yes, once source shape exists | May recheck trusted boundary |
| Primitive type, local bounds, closed enum | Yes, from versioned authority | Verify lifecycle and producer authority |
| Event-local conditional presence | Yes, for source-defined local predicate | Verify persisted state/provenance |
| Same task/attempt/result ownership | No | Yes |
| Evidence digest recomputation from bytes | No | Yes |
| Evidence trust/source provenance | Enum syntax only | Yes |
| Snapshot ID/digest/context binding | Syntax only | Snapshot store and authorization service |
| Process identity truth/handle verification | Syntax only | Host observation/evidence verifier |
| Retention/export lifecycle | Cannot infer | Evidence lifecycle/export service |

## 9. Reconciled closure register

| ID | Item | Updated status | Next action |
|---|---|---|---|
| A22-01 | `process_identity` | Structural shape closed | Host provenance, privacy and fixtures |
| A22-02 | `process_identity_evidence` | Structural shape closed | Same-session/attempt binding, privacy and fixtures |
| A22-03 | `last_observation` | Structural shape closed | observation_type allowlist, evidence_id predicate, privacy and fixtures |
| A22-04 | `validation_summary` | Structural shape closed | WP06 SchemaVersion integer sync, count authority and fixtures |
| A22-05 | `failed_check` | Partially closed | Exact controlled values and fixtures |
| A22-06 | `failed_checks` | Item type/max/order closed | Empty semantics, event ReasonCode subset and fixtures |
| A22-07 | `execution_blockers` | Closed | Preserve policy v2-only scope |
| A22-08 | `resource_summary` | Shape/enum/conditionality closed | WP05 resolver-version and cross-event fixtures |
| A22-09 | `event_range` | Structure/bounds closed | Event mapping and fixtures |
| A22-10 | Evidence ID arrays | Shape/max/order closed | Event-specific cardinality and association fixtures |
| A22-11 | EvidenceCatalog metadata | Open | Complete per-type metadata from authority |
| A22-12 | Risk/confirmation snapshots | Separate-resource boundary established | Owning schemas and fixtures |
| A22-13 | Per-field privacy/export/retention | Open | Complete source-backed field matrix |

## 10. Required fixture inventory

No fixture IDs are assigned by this audit. Future fixtures must cover:
- exact-key success, additional-key rejection, missing-key and null-vs-omission cases for each object;
- bool/float/negative/zero/out-of-range rejection for integer members;
- malformed digest and timestamp formats;
- `handle_verified=false` and cross-session/attempt mismatch;
- arbitrary log text and unknown observation_type rejection;
- `failed_checks` cardinality, duplicate/order and ReasonCode event-scope cases;
- Evidence ID arrays cardinality, malformed ID, duplicate/order and association cases;
- every EvidenceType's source/association/size/media/profile/retention positive and negative cases;
- prohibited paths, command lines, environment values, log text, URLs, binary content and credentials.

## 11. Acceptance checklist

- [x] Corrected prior under-reporting of M2.9.6 §4.4.1 nested object definitions.
- [x] Distinguished structural closure from applicability, privacy and fixture closure.
- [x] Distinguished singular `failed_check` from plural `failed_checks`.
- [x] Preserved PR01-B as the only ReasonCode authority.
- [x] Kept EvidenceManifest metadata separate from event payload and SQLite columns.
- [x] Recorded EvidenceCatalog metadata dimensions without inventing per-type values.
- [ ] Synchronize AUTH-21 field ledger statuses and source references.
- [ ] Complete EvidenceCatalog v1 per-type metadata.
- [ ] Complete per-field privacy/export/logging/retention matrix.
- [ ] Recover exact historical v1 fixtures.
- [ ] Complete version-specific positive/negative/conditional fixtures.
- [ ] WP00 E1 Windows 11 + Python 3.12 acceptance remains prerequisite to implementation.

## 12. Safety and implementation gate

Documentation-only. No JSON Schema, Manifest, Registry code, validator dependency, package metadata, runtime code, database migration or Host/Extension behavior is changed. No process execution, Executor activation, production credential issuance/consumption or automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 remains a hard prerequisite to PR01-E implementation.
