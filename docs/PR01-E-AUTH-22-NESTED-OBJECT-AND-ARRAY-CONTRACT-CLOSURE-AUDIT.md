# PR01-E AUTH-22 — Nested Object and Array Contract Closure Audit

- Workstream: WP01 / PR01-E
- Status: authority audit; **partial closure only**
- Date: 2026-12-11
- Related: AUTH-19, AUTH-20, AUTH-21
- Primary authorities: M2.7.3 §5.2.1–§8.2; M2.9.6 §§3–4; M2.10.12 WP07 §§2.3, 7.1–7.6
- Safety: design-only; `execution_enabled=false`; all executors remain disabled

## 1. Purpose

This audit reviews complex payload members that cannot safely be typed as generic JSON objects or arrays. It separates:
1. an explicit structure defined by an authoritative source;
2. a semantic inventory whose exact wire shape is not yet defined;
3. an application/Domain invariant that JSON Schema cannot prove;
4. an immutable evidence artifact that is stored outside the ordinary event payload.

No new field, enum, ReasonCode, media type, retention duration, or maximum byte count is introduced by this audit.

## 2. Field-by-field findings

| Field | Events / context | What the authority establishes | What remains open | Disposition |
|---|---|---|---|---|
| `process_identity` | `execution.stop_confirmed` | M2.7.3 §5.2.1 names it as process identity evidence context for a Host-confirmed stop | No exact object members, JSON type, identifier grammar, platform-specific shape, privacy classification or size bound located in reviewed source | Open; do not guess object shape |
| `process_identity_evidence` | `execution.started` | Event requires Host-verifiable launch fact and this evidence member; Host is authoritative producer | No exact nested schema or binding contract in reviewed sources; must distinguish raw OS observation from stable evidence reference | Open; no generic object |
| `last_observation` | `execution.stop_confirmation_failed` | It is a retained observation accompanying an unverified stop-confirmation failure | No exact structure, source attribution, timestamp/sequence requirements, redaction, size bound or retention rule located | Open; privacy-sensitive |
| `validation_summary` | `task.schema_validated` | Event records a successful validation summary | AUTH-19 §6.1/§8 explicitly says exact wire enum/field-level bounds and shape require authoritative resolution | Open; not assumed string or object |
| `failed_check` | `execution.precheck_failed` | One failed precheck is recorded with a stable ReasonCode and rejected outcome | No exact scalar/object shape, check identifier catalog or per-check metadata defined in reviewed authority | Open; distinguish from failed_checks |
| `failed_checks` | `result.verification_failed@2` | WP07 §5.2 says normalization failure records reason_code + failed_checks; M2.9.6 §4.3 caps the array at 64 items | Item shape, allowed check IDs, whether each item has path/expected/actual fields, redaction and ordering are not defined | Open; maxItems 64 only |
| `execution_blockers` | Policy v2 events | AUTH-20 records exactly three entries for policy v2 | Exact item type, closed three-value catalog, order/uniqueness and source enum not established by inspected clauses | Partially bounded; do not invent item values |
| `resource_summary` | `policy.evaluated@2` and `policy.candidate_eligible@2` | M2.7.3 §5.2.2: appears with `resource_digest` only after successful ResourceResolver identity resolution; both omitted otherwise; candidate eligibility requires resource snapshot fields | Exact nested wire shape, object-kind allowlist, path redaction, per-member bounds and privacy/export treatment remain open | Conditionality established; shape open |
| `event_range` | `audit.export_created` | Export event includes an event range; integrity-check events separately use range_start/range_end | Whether event_range is object, tuple or pair; inclusive/exclusive semantics, sequence vs event ID coordinates and ordering constraints not closed | Open; do not infer from similarly named fields |
| `evidence_ids` | `result.verification_passed@2` | WP07 §6 identifies it as associated evidence identifiers; Evidence is separate from Result | Exact array uniqueness/order/maximum and allowed EvidenceType/profile relation need explicit closure | Open shape; ownership check is Domain-level |
| `conflicting_evidence_ids` | `evidence.conflict_detected@1` | M2.10.12 WP07 §7.6 requires the conflicting evidence pair sorted by Evidence ID ASCII and deduplicated | Exact array min/max cardinality and wire ID grammar still need alignment with EvidenceId definition | Ordering/dedup semantics established; bounds open |

## 3. EvidenceManifest is not an event payload schema

M2.10.12 WP07 §2.3 and §§7.2–7.4 define a separate Evidence domain object / manifest concept.

### 3.1 Evidence domain inventory

The domain object inventory names:
- `evidence_id`;
- optional `task_id`, `execution_attempt_id`, and `result_id`;
- `evidence_type`, `source_type`;
- `content_digest`;
- `storage_ref`;
- `recorded_at_utc`.

WP07 §7.3 further lists manifest semantics:
- `source_version`, `created_at_utc`, `media_type`, `byte_length`,
  `verification_status`, and `trust_notes`.

These fields describe the Evidence domain/manifest model. They must not automatically be copied into `evidence.registered@1`: WP07 §7.4 explicitly limits that event payload to the authoritative Schema fields `evidence_type`, `source_type`, and `evidence_digest`. Additional metadata may be persisted only if an approved event Schema explicitly allows it, or exposed as a rebuildable application view. The M2.9.2 evidence table must not be assumed to contain DTO-only fields.

### 3.2 EvidenceType metadata requirements

WP07 §7.2 states EvidenceCatalog v1 is a fixed read-only allowlist. The initial named categories are:
`result_payload`, `result_manifest`, `schema_validation`, `digest_check`,
`provenance_observation`, `launch`, `imported_artifact`, and `mock_fixture`.

For every registered EvidenceType, the authority requires metadata for:
- allowed EvidenceSourceType values;
- whether task/attempt/result associations are allowed;
- maximum byte length;
- media type;
- verification profile;
- retention class.

The inspected source does not provide the completed per-type metadata values. AUTH-22 therefore does not invent them. New categories require an authoritative catalog revision; a category name alone does not imply trust or execution permission.

### 3.3 Evidence invariants (Domain/Application)

- Host generates evidence_id; external sources cannot choose a Host-authoritative ID.
- Host recomputes content_digest and byte_length from actual received bytes.
- task/attempt/result foreign keys and same-task relationships are validated by the application/domain layer.
- storage_ref is a Host-generated controlled relative reference; when WP07 does not write binary evidence, it must be NULL.
- A digest string without the underlying bytes cannot produce `evidence.digest_verified` or a verified state.
- `evidence.source_untrusted` uses a fixed ReasonCode, not free-form trust text.
- Conflicting Evidence is preserved; conflicts do not overwrite original Evidence or Result.

## 4. Structured immutable snapshots are separate resources

M2.7.3 §5.2.1.1 and §5.2.1.1.2 define extensive structured objects for the R3/R4 risk notice and final confirmation view. These are **versioned immutable snapshots**, not arbitrary nested objects embedded in ordinary authorization events.

The authority establishes, among other things:
- versioned schema/template/locale metadata;
- structured source facts and ordered `display_fields`;
- required field IDs and conditional not-applicable handling;
- deterministic Host rendering and JCS/SHA-256 digest;
- immutable snapshot IDs and persisted canonical bytes;
- task, authorization request, challenge and UI-session binding;
- event payload references to snapshot/view IDs, versions and digests rather than copying the full risk notice or confirmation body;
- fail-closed behavior when snapshots are missing, unreadable, inconsistent or digest-invalid.

The exact risk-notice/confirmation snapshot schemas must be audited against their owning schema definitions and fixtures before implementation. The presence of a long semantic inventory in §5.2.1.1 does not authorize a guessed JSON object or free-form `display_fields` entries.

## 5. Privacy and data-minimization constraints

- Do not place raw process output, command lines, unrestricted filesystem paths, raw task content, secrets, token material, nonce plaintext, HMAC keys, or unredacted evidence bytes into event payloads.
- `last_observation`, process identity evidence and failed-check diagnostics must not echo arbitrary OS errors or rejected input.
- Evidence bytes belong in controlled evidence storage, not duplicated in event payloads. Event records retain only approved identifiers, digests and metadata.
- Risk notice and confirmation snapshot bodies belong in Host-exclusive controlled evidence storage; ordinary audit events retain references and digest metadata.
- Exact per-field privacy class, export visibility, log policy and retention class remain open unless an owning source explicitly establishes them. Do not infer a retention duration from the statement that a snapshot must be retained at least as long as its related authorization audit events.

## 6. Schema vs Domain ownership

| Concern | Schema / strict parser | Domain / Application / UoW |
|---|---|---|
| Object/array JSON type, required keys, closed keys | Yes, once exact source shape exists | May recheck trusted boundary |
| String/array/nesting/byte bounds | Yes, when authoritative values exist | Resource budget enforcement |
| Fixed enum / EvidenceType allowlist | Yes, from versioned authoritative catalog | Verify producer authority and lifecycle |
| Event-local conditional presence | Yes, for local discriminator conditions | Verify persisted state and provenance |
| Same task/attempt/result ownership | No | Yes |
| Evidence digest recomputation from bytes | No | Yes |
| Evidence trust and source provenance | Local enum only | Yes |
| Immutable snapshot ID/digest/context binding | Syntax only | Snapshot store and authorization service |
| Stop/process identity truth | Syntax only | Host observation and evidence verifier |
| Retention and export policy | Cannot infer | Evidence lifecycle/export service |

## 7. Closure register

| ID | Item | Status | Required next action |
|---|---|---|---|
| A22-01 | process_identity | Open | Find/approve exact platform-neutral and platform-specific member contract; define redaction |
| A22-02 | process_identity_evidence | Open | Define whether payload is an evidence ID/reference or a structured observation; bind to attempt and Host evidence |
| A22-03 | last_observation | Open | Define bounded safe observation record, source/time metadata and redaction |
| A22-04 | validation_summary | Open | Resolve authoritative Task Schema validation result structure |
| A22-05 | failed_check | Open | Resolve precheck failure item contract and fixed check identifier catalog |
| A22-06 | failed_checks | Open | Resolve ResultValidator check item structure, maxItems=64 and privacy |
| A22-07 | execution_blockers | Partial | Resolve exact three-item registry, type, uniqueness and ordering |
| A22-08 | resource_summary | Partial | Resolve ResourceResolver summary shape and field-level privacy |
| A22-09 | event_range | Open | Resolve audit export range coordinates and inclusive/exclusive semantics |
| A22-10 | evidence_ids / conflicting_evidence_ids | Partial | Resolve EvidenceId grammar, cardinality and array uniqueness |
| A22-11 | EvidenceCatalog per-type metadata | Open | Complete allowed source/associations/max bytes/media/profile/retention for every EvidenceType |
| A22-12 | risk/confirmation snapshots | Partial | Locate owning versioned schemas and fixtures; preserve immutable snapshot separation |
| A22-13 | per-field privacy/export/retention | Open | Complete field-by-field policy without inferred retention periods |

## 8. Acceptance checklist

- [x] Separated event payloads from Evidence domain DTO/manifest metadata.
- [x] Recorded WP07 EvidenceSourceType and EvidenceType boundaries.
- [x] Recorded EvidenceCatalog required metadata dimensions without inventing values.
- [x] Identified immutable risk notice/confirmation snapshots as separate controlled resources.
- [x] Recorded the 64-item maximum for `failed_checks` without inventing its item shape.
- [x] Preserved WP07 conflict-pair sorting/deduplication semantics.
- [ ] Close exact nested wire schemas for all open fields in §7.
- [ ] Close EvidenceType per-type metadata and retention classes from authority.
- [ ] Close privacy/export/logging/retention per field.
- [ ] Link each closed shape to version-specific positive, negative and conditional fixtures.
- [ ] Reconcile AUTH-21 matrix and AUTH-20 closure ledger after authoritative decisions.

## 9. Safety and implementation gate

Design-only. No JSON Schema, Manifest, Registry code, validator dependency, package metadata, runtime code, database migration, Host/Extension behavior or executor capability is changed. No process execution, Executor activation, production credential issuance/consumption or automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.
