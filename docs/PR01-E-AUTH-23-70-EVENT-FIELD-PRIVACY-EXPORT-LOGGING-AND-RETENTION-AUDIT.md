# PR01-E AUTH-23 — 70-Event Field Privacy, Export, Logging and Retention Audit

- Status: source-backed handling baseline; complete per-field closure remains open
- Date: 2026-12-11
- Scope: 70 current event types / 77 version entries; design-only
- Authorities: M2.7.3 §§5.2.1, 8.2, 10–11; M2.7.1 logging/privacy; M2.9.5 credential rules; M2.9.6 §§3–4; WP05 §9.4; WP07 §§4–7; AUTH-19–22
- Safety: `execution_enabled=false`; all executors disabled

## 1. Purpose and limits

This audit translates existing privacy requirements into a reviewable handling baseline. It distinguishes persisted event data, diagnostics, UI, export, and lifecycle ownership. It does not create a production privacy enum, retention duration, new RedactionProfile, export mode or event field.

The P0–P3 labels below are review-only shorthand, not Domain values or Schema enums:
- P0: structural/integrity metadata.
- P1: local identifiers, operational state or provenance metadata; linkable within an installation.
- P2: content-bearing, user-derived, path-derived, diagnostic or security-context metadata; minimize and redact.
- P3: credential/secret or prohibited raw material; never persist in ordinary event, log, diagnostic or export.

## 2. Normative source baseline

### 2.1 Prohibited content

M2.7.3 §10.1 prohibits ordinary audit events from containing capability tokens, HMAC keys, DPAPI plaintext secrets, API tokens, passwords, Cookies, SSH private keys or other credentials; complete file contents/datasets/unnecessary document bodies; unnecessary personal information; complete Shell commands/arbitrary scripts; and sensitive paths or account information that could enable access to local resources.

M2.7.3 §10.2 requires minimum necessary metadata; policy-defined resource IDs/root references or redacted display values instead of unrestricted paths; digest plus byte length rather than file copies when integrity is needed; bounded/escaped untrusted task title/description; and control-character filtering plus length limits for exception text.

External exports default to a redacted view. A raw view requires explicit user selection and clear notice. Export does not automatically upload or send data remotely (M2.7.3 §§10.2, 11).

M2.7.3 §10.3 explicitly sets no final retention days. Separate decisions are required for ordinary diagnostics, security audit events, result/evidence files and export files, as well as user clear/reset behavior.

### 2.2 Additional restrictions

- M2.7.1 prohibits file contents, tokens, keys and personal data in ordinary logs; potential secrets require masking and output size limits.
- M2.9.5 prohibits token secrets, DPAPI blobs, HMAC keys, full paths and file contents in reason codes.
- M2.9.6 requires strict event-specific payload schemas, rejects unknown fields, and requires Audit/Application to verify the fixed RedactionProfile applied to exports.
- WP05 restricts `resource_summary` to `root_id`, `resource_type`, `object_kind`, `resolver_version`; no paths, filenames, contents, commands, raw parameters or credentials.
- WP07 keeps raw Result/Evidence bytes outside ordinary event payloads. Host computes digest and byte length from actual bytes. `evidence.registered@1` remains exactly `evidence_type`, `source_type`, `evidence_digest`; EvidenceManifest metadata is not automatically event payload or SQLite schema.

## 3. Common 21-field envelope handling matrix

All 21 fields are persisted on every event. P0/P1 does not imply unrestricted disclosure; stable IDs can enable cross-event correlation.

| Field | Class | Persistence and diagnostic rule | Default export | Lifecycle / closure |
|---|---|---|---|---|
| event_id | P0 | Persist; safe stable event reference | Conditional | Event ledger; source-backed |
| event_type | P0 | Persist closed catalog value | Conditional | Event ledger; source-backed |
| event_schema_version | P0 | Persist exact supported version | Conditional | Event ledger; source-backed |
| occurred_at_utc | P1 | Persist observed time; never fabricate causal order | Conditional | Event ledger; source-backed |
| recorded_at_utc | P1 | Persist separately from occurrence time | Conditional | Event ledger; source-backed |
| host_session_id | P1 | Persist local correlation ID, not user identity | Redact/pseudonymize | Event ledger; export mapping open |
| sequence_no | P0 | Persist ordering/integrity metadata | Conditional | Event ledger; source-backed |
| transaction_id | P1 | Required; internal correlation | Redact/pseudonymize | Event ledger; export mapping open |
| transaction_ordinal | P0 | Required transaction ordering | Conditional | Event ledger; source-backed |
| task_id | P1 | Persist when applicable; local linkable ID | Redact/pseudonymize | Event ledger; export mapping open |
| request_revision | P1 | Persist when applicable; revision metadata | Conditional | Event ledger; source-backed |
| authorization_request_id | P1 | Opaque workflow ID, never a credential | Redact/pseudonymize | Event ledger; export mapping open |
| execution_attempt_id | P1 | Opaque local operational ID | Redact/pseudonymize | Event ledger; export mapping open |
| actor_type | P0 | Closed enum only | Conditional | Event ledger; source-backed |
| actor_id | P1/P2 | Bounded registered actor identifier; no account secret/personal identity | Redact/pseudonymize | Actor-specific mapping open |
| source | P0/P1 | Closed EventSource; distinct from Result/Evidence SourceType | Conditional | Event ledger; source-backed |
| outcome | P0 | Closed outcome enum | Conditional | Event ledger; source-backed |
| reason_code | P2 | Registered code only; no free text/raw exception | Safe message mapping | Event ledger; per-code mapping open |
| payload_json | P0–P3 by member | Strict event-specific minimization; reject prohibited raw material | Default redacted | Event ledger plus referenced object lifecycle; partial |
| previous_event_hash | P0 | Integrity metadata | Conditional | Event ledger; source-backed |
| event_hash | P0 | Integrity metadata | Conditional | Event ledger; source-backed |

Any export pseudonymization must preserve referential consistency within that export package where needed. The transformation and key lifecycle are not specified by current authority.

## 4. Payload field-family handling matrix

AUTH-21 remains the authoritative 70-event field-name inventory. The following maps its field families to privacy, export, logging and retention handling. The owning event/version clause remains authoritative where a field name has event-specific meaning.

| Field / family | Event scope | Class and handling | Default export | Logs / diagnostics | Retention authority / status |
|---|---|---|---|---|---|
| task title, description, raw task/request content | task | P2; untrusted input, bounded and escaped; no default full body | Redacted summary; raw only after explicit choice and notice | No full body by default | Event ledger; any separate content store needs owner decision; partial |
| field_path / SchemaFieldPath | validation events | P2; field location only; never echo rejected value | Redacted path/field identifier | Bounded and control-filtered | Event ledger; exact mapping open |
| request_digest, task_digest, payload_digest, result_digest, resource_digest, policy_digest, policy_binding_digest, evidence_digest, export_digest | task/policy/result/evidence/audit | P0 integrity metadata; must be computed/verified from authoritative source | Conditional | Digest only when necessary; never source bytes | Event ledger; per-use disclosure open |
| policy_id, policy_version, decision, risk_level, confirmation_level, execution_blockers | policy | P0/P1 closed decision metadata | Conditional | Structured values only | Event ledger; external disclosure open |
| resource_summary and its four members | policy v2 | P1/P2; exact four-key object; no path/name/content/command/raw parameter/credential | Redact root_id; other values conditional | No resolver input/path | Event ledger; shape closed, export open |
| executor, action, anchor_provider, provider metadata | execution/audit | P1/P2; exact Host allowlist only; no arbitrary command or provider secret | Conditional; installation-specific detail redacted | Allowlisted identifier only | Event ledger; allowlist/visibility partly open |
| token_id, challenge_id, authorization_request_id, snapshot/view IDs | authorization | P1 opaque references only; never token secret, nonce plaintext or HMAC material | Redact/pseudonymize | IDs only when operationally necessary | Event ledger; snapshot separate lifecycle; partial |
| expires_at, deadline, timestamps, clock_source | authorization/execution/host | P1 operational metadata | Conditional | Structured timestamp/type only | Event ledger; source-backed |
| reason_code, failed_check(s), unknown_reason, failure_reason, trust_reason | all relevant families | P2 registered ReasonCode or controlled enum only; no free-form diagnostic | Safe message mapping; internal detail omitted | Code only | Event ledger; event-scoped values partly open |
| replacement_interpretation | owning policy/authorization event | P2 bounded to 1024 UTF-8 bytes; safe interpretation only | Redact/omit until field policy approved | Never rejected input/secrets | Event ledger; content policy open |
| process_identity.pid | execution | P2 operational identifier | Redact by default | No path/command/environment | Event ledger; source shape closed |
| process_identity.creation_time_utc | execution | P1 operational timestamp | Conditional | Structured timestamp | Event ledger; source shape closed |
| process_identity image/file digests | execution | P0/P1 provenance/integrity metadata | Conditional | Digest only | Event ledger; source shape closed |
| process_identity_evidence session/handle/time | execution.started | P1 provenance binding | Redact session ID; other members conditional | No raw OS error | Event + evidence lifecycle; partial |
| last_observation members | execution.stop_confirmation_failed | P1/P2 bounded observation metadata; no arbitrary log text | Redact evidence ID; type/time conditional | No raw OS logs, exceptions or command output | Event + evidence lifecycle; enum/privacy open |
| event_range, range_start/end, sequence ranges | audit | P0 integrity scope | Conditional | Numeric ranges only | Event ledger; structure source-backed |
| export_id, export_digest, redaction_profile | audit.export_created | P0/P1 export metadata; selected profile must actually be applied | Export metadata may be included | Log ID/digest/profile, not contents | Event ledger; export artifact lifecycle open |
| correction_event_id, anchor_id, check_id, gap metadata | audit/host | P0/P1 correlation metadata | Conditional/pseudonymize | Structured IDs/status only | Event ledger; mapping open |
| evidence_id(s), conflicting_evidence_ids | result/evidence/execution | P1 references only; no bytes or URLs | Redact/pseudonymize by default | IDs only | Event + Evidence lifecycle; partial |
| evidence_type, source_type, verification_profile/status | result/evidence | P1 provenance/verification; preserve Mock/Imported/Unverified distinctions | Conditional | Closed enums only | Evidence lifecycle; per-type retention open |
| raw Result payload, binary Evidence, file contents | Result/Evidence storage, not event payload | P3 for ordinary event/log; controlled Evidence store only when catalog permits | Excluded by default | Never log bytes | EvidenceCatalog per-type retention; open |
| media_type, byte_length, source_version, created_at_utc, trust_notes, storage_ref | EvidenceManifest/domain only | P1/P2 metadata; controlled relative storage_ref; trust_notes fixed ReasonCode only | Conditional; storage_ref normally excluded | Metadata only | EvidenceCatalog per-type retention; open |
| conflict_type, evidence conflict pair | evidence.conflict_detected | P1/P2; preserve conflict, do not overwrite originals | Conditional with IDs pseudonymized | Type and safe IDs only | Event + Evidence lifecycle; partial |
| exit_status, side_effect_status, progress_type, signal_type, shutdown_reason, failure_type | execution/host | P1 operational enum/number; no process output | Conditional | Structured values only | Event ledger; event-specific allowlists partly open |
| installation_id, host_session_id, actor_id | host/envelope | P1 linkable local identifiers; not user identity claims | Redact/pseudonymize | Avoid external account/personal data | Event ledger; transform open |
| risk/confirmation snapshot IDs, versions, digests | authorization | P1 references only; snapshot body is separate controlled resource | Redact IDs; body excluded unless separate approved export contract | No snapshot body in ordinary logs | Snapshot lifecycle; export/disposal open |
| credential secrets, API tokens, passwords, cookies, private keys, HMAC/DPAPI secrets, nonce plaintext | all | P3 prohibited | Excluded | Excluded | Not retained; prohibition closed |

## 5. Export and redaction contract

M2.7.3 §§10.2 and 11 establish default-redacted external export, explicit selection and notice for raw view, no automatic upload/send, and imported audit packages remaining imported/unverified.

M2.9.6 requires `audit.export_created` to carry `export_digest`, `event_range`, `redaction_profile`; the fixed RedactionProfile catalog includes `default_v1` and `strict_v1`. Audit/Application must verify the profile was actually applied.

Still unresolved:
- exact event/version/field-to-profile mapping for every payload field;
- pseudonymization algorithm and key lifecycle;
- field-by-field UI/diagnostic/default-export/raw-export visibility;
- treatment of unknown future fields (safe default: reject or omit);
- raw-export confirmation wording and audit behavior;
- whether exports include Evidence bytes or only permitted references/manifest metadata.

AUTH-23 does not claim existing profiles fully close every field and does not propose a new profile.

## 6. Retention and deletion authority

M2.7.3 §10.3 leaves final retention periods to owner decision. The owner has approved AUTH-24 Evidence metadata retention decisions RET-01 through RET-05; other data classes retain separate open lifecycle decisions.

| Data class | Current authority | Approved / known relationship | Open owner decision |
|---|---|---|---|
| immutable audit events | EventStore / M2.7.3 | Append-only; corrections additive; Evidence metadata must not be deleted while referenced by retained events | Retention duration, clear/reset UX, backup/deletion |
| ordinary diagnostics | M2.7.3 §10.3 | Separate from security audit | Duration, rotation, size cap, deletion |
| Evidence metadata | WP07 EvidenceCatalog / AUTH-24 | Per-type rules approved: request/policy/authorization/launch/runtime at least as long as referencing audit events; result follows Result lifecycle; mock 30 days after task terminal state; import 90 days after import; expiry is cleanup-candidate only and reference checks are mandatory | Other EvidenceCatalog values remain open; backup/restore/legal hold/reset/user-clear semantics |
| Evidence bytes | WP07 | No binary Evidence storage; evidence.storage_ref remains NULL | Any future file store requires separate design and approval |
| authorization snapshots | M2.7.3 §5.2.1.1 | Immutable; retained at least as long as related audit events where specified | Disposal and export rules |
| Result payloads | WP07 | Original Result immutable; result Evidence metadata follows associated Result lifecycle | Result retention class/duration and deletion |
| export files | M2.7.3 §10.3 | Separate export artifact lifecycle | Expiration, cleanup, deletion and backup |
| imported audit packages | M2.7.3 §11 | Imported/unverified; not authoritative ledger | Local storage retention/cleanup |

Expiry of mock/import Evidence metadata creates a cleanup candidate only; it does not authorize automatic deletion. Before cleanup, references from retained audit events, Results or other live objects must be checked; any retained reference blocks deletion. Do not convert “at least as long as related audit events” into a number of days. Do not delete immutable history to simulate retention; reset/genesis behavior requires separate design and user-facing notice. Backup, restore, legal hold, database reset and user-initiated clear semantics remain unapproved.

## 7. Logging and diagnostics baseline

- Never log credentials, token secrets, HMAC keys, DPAPI plaintext, passwords, cookies, private keys, full file content or unnecessary personal data.
- Never log raw task content, complete commands/scripts, unrestricted paths, unredacted Evidence bytes, rejected payload values or raw exception strings.
- Log stable event IDs, bounded reason codes, safe mapped messages, controlled status enums and digests only when necessary.
- Filter control characters and bound exception text before rendering.
- Validation errors may identify a redacted field path but never echo rejected values.
- Imported, Mock and Unverified provenance remains explicit; digest/schema success alone never implies execution verification.
- Unresolved content-bearing fields default to no log emission.

Exact per-field log visibility and rotation remain open.

## 8. Closure register

| ID | Gap | Required action | Status |
|---|---|---|---|
| A23-01 | Per-event payload privacy mapping | Reconcile each AUTH-21 event/version field against owning clauses | Partial; families mapped |
| A23-02 | Redaction mapping | Map all fields to existing RedactionProfiles | Open |
| A23-03 | Identifier pseudonymization | Approve per-export transform and key lifecycle | Open |
| A23-04 | UI/diagnostic visibility | Field-level policy; unresolved fields omitted | Open |
| A23-05 | EvidenceCatalog retention | AUTH-24 §8/§9 per-type closure matrix; complete source/association/size/media/profile/retention decisions | Partial; RET-01..05 close Evidence metadata retention; other per-type matrices remain open |
| A23-06 | Event/Result/Evidence retention periods | Owner decisions under M2.7.3 §10.3 | Open; no duration inferred |
| A23-07 | Export artifact lifecycle | Expiration, cleanup, deletion, backup and notice | Open |
| A23-08 | Authorization snapshot export/disposal | Snapshot-specific policy | Open |
| A23-09 | Raw export controls | Selection, warning, scope and audit behavior | Open |
| A23-10 | Historical v1 privacy | Preserve historical payload; redact export without rewriting history | Open |
| A23-11 | Unknown/future field handling | Explicit reject/omit behavior | Open |
| A23-12 | Personal data inventory | Identify and minimize any personal data fields | Open |

## 9. Required privacy/export fixtures

No fixture IDs are assigned. Future tests must cover:
- secret/token/password/cookie/private-key/HMAC/DPAPI canaries across payloads and exception paths; assert absent from event/log/export;
- full path, command line, environment, raw file bytes, URL and raw task-body injection;
- control-character and oversized diagnostic filtering;
- validation errors contain field path only, never rejected value;
- default export redacts/omits P1/P2 fields; raw export requires explicit user selection and notice;
- both existing RedactionProfiles are applied and verified; unknown fields fail closed;
- export digest/range/head consistency and no remote upload;
- imported package remains imported/unverified;
- pseudonymization preserves internal export referential consistency;
- Evidence export contains only permitted metadata/references absent a separate approved binary export contract;
- no retention-duration tests until owner-approved values exist.

## 10. Reconciliation and acceptance

- AUTH-20 F20-11 remains open: AUTH-23 supplies a baseline, not full closure.
- AUTH-21 F21-13 remains open until each event/version/field has explicit export/log/retention disposition and fixtures.
- AUTH-22 structural prohibitions are incorporated; nested-object member privacy remains partly open.
- No event catalog, schema shape, enum, ReasonCode, EvidenceCatalog value or Registry decision is changed.

Checklist:
- [x] Transcribe M2.7.3 prohibitions, minimization and default-redacted export.
- [x] Record that M2.7.3 sets no final retention days.
- [x] Cover all 21 envelope fields and AUTH-21 payload field families across the 70-event catalog.
- [x] Separate EvidenceManifest metadata/raw bytes from event payload.
- [x] Distinguish event, diagnostic, Evidence, snapshot, Result and export lifecycles.
- [ ] Complete exact event/version/field RedactionProfile mapping.
- [x] Approve Evidence metadata retention relationships and mock/import periods under AUTH-24 RET-01..05; other EvidenceCatalog fields remain open.
- [ ] Approve diagnostic/UI visibility and identifier pseudonymization.
- [ ] Approve audit-event, Result, diagnostics, export, snapshot and imported-package lifecycle periods; backup/restore/legal-hold/reset/user-clear semantics remain open.
- [ ] Link every field to positive/negative privacy/export fixtures.
- [ ] Preserve historical v1 payload fixtures.
- [ ] WP00 E1 Windows 11 + Python 3.12 acceptance remains prerequisite to implementation.

## 11. Safety and implementation gate

Documentation-only. No runtime code, Schema JSON, Manifest, Registry, migration, logging configuration, export implementation, deletion behavior, privacy enum or RedactionProfile is changed. AUTH-24 RET-01..05 are approved design decisions only; no expiry processing or deletion behavior is implemented. No process execution, Executor activation, production credential issuance/consumption or automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 remains a hard prerequisite to PR01-E implementation.


## 12. AUTH-24 EvidenceCatalog follow-up

AUTH-24 (`docs/PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md`) now inventories the eight existing EvidenceType values, records the WP07 taxonomy discrepancy, and separates known launch/result/provenance constraints from missing per-type values. A23-05 remains partially open: AUTH-24 §9.1 closes the current fail-closed source admission matrix; §9.3 closes the metadata-only storage boundary; and RET-01..05 approve per-type Evidence metadata retention relationships and mock/import periods. Exact association, byte/media, verification-profile and trust ReasonCode expansions remain incomplete. Expiry is candidate-only and reference checks block deletion; no cleanup implementation or binary Evidence storage is authorized. AUTH-24 does not change privacy/export defaults.


## AUTH-24 owner decision reconciliation — 2026-12-11

The owner approved A24-01..A24-12 (A24-01..09 = B; A24-10..11 = A; A24-12 = B). The approved boundary retains metadata-only Evidence storage (`evidence.storage_ref=NULL`) and the exact three-field `evidence.registered@1` payload; per-type retention is a separately approved decision, not a universal class or duration. A23-05 remains open until exact per-type retention values and the other outstanding EvidenceCatalog matrices are completed. A23-02..04 and A23-06..12 are unaffected and remain open as previously recorded. No retention duration, export mapping, pseudonymization rule or deletion behavior is inferred.


## AUTH-24 RET-01..RET-05 owner decision reconciliation — 2026-12-11

The owner approved all five Evidence metadata retention recommendations without modification. AUTH-24 §8 and §9.5 are the detailed authority for these decisions. This closes the Evidence metadata retention sub-decision under A23-05, but does not close A23-05's remaining source/association/size/media/verification/ReasonCode matrices. It does not close A23-06's audit-event and Result retention periods or authorize automatic deletion, backup/restore, legal hold, database reset or user-clear behavior.
