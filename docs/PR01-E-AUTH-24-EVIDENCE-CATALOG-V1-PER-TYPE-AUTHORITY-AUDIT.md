# PR01-E AUTH-24 — EvidenceCatalog v1 Per-Type Authority Audit

- Workstream: PR01-E / AUTH contract closure
- Status: design-only authority audit; A24-01 through A24-12 owner decisions approved; per-type contract values and implementation remain incomplete
- Scope: the eight values in the existing `evidence_type` enum and their per-type EvidenceCatalog contract
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Normative sources reviewed:
  - `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §4.4.1 and evidence event contracts
  - `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §§5.1, 8.1–8.4
  - `docs/M2.10.12-WP07-RESULT-V2-EVIDENCE-PIPELINE-DESIGN.md` §§1, 2.3, 7.1–7.6, 8
  - `docs/PR01-E-AUTH-20-FIELD-TYPE-ENUM-BOUNDS-AND-PRIVACY-AUTHORITY-AUDIT.md`
  - `docs/PR01-E-AUTH-22-NESTED-OBJECT-AND-ARRAY-CONTRACT-CLOSURE-AUDIT.md`
  - `docs/PR01-E-AUTH-23-70-EVENT-FIELD-PRIVACY-EXPORT-LOGGING-AND-RETENTION-AUDIT.md`
- Safety gate: WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 1. Purpose and audit result

This audit closes the evidence-catalog question only to the extent supported by the current authority documents. It does **not** invent per-type source allowlists, association permissions, byte ceilings, media-type allowlists, verification-profile assignments, retention classes, or retention durations.

The existing authority establishes:
- one closed eight-value `evidence_type` enum in M2.9.6;
- a separate seven-value Evidence `source_type` enum;
- a generic EvidenceManifest metadata shape in M2.7.3 §8.2;
- one specifically constrained launch-evidence use case for `execution.start_failed@1`;
- event-level registration and digest-verification semantics;
- the separation of raw Evidence bytes from ordinary event payloads and the current WP07 decision not to introduce binary Evidence storage.

It does **not** establish a complete per-type catalog row for any of the eight values. Therefore the catalog is not ready for schema implementation. Unknown or unapproved evidence types must remain rejected; missing per-type attributes must not be guessed.

## 2. The eight existing EvidenceType enum values

M2.9.6 §4.4.1 defines the following closed enum:

| Existing enum value | Source-backed meaning / evidence family | Per-type closure |
|---|---|---|
| `request` | Request evidence; M2.7.3 §8.1 examples include the original task protocol and normalized task digest | Exact source allowlist, association rules, size, media and profile not specified; retention follows §8/§9.5 |
| `policy` | Policy evidence; M2.7.3 §8.1 describes policy version, decision, reason code and resource-scope summary | Exact source allowlist, association rules, size, media and profile not specified; retention follows §8/§9.5 |
| `authorization` | Authorization workflow state, confirmation stage, token_id and task_digest evidence | Exact source allowlist, association rules, size, media and profile not specified; retention follows §8/§9.5; credential secrets are prohibited |
| `launch` | Launch evidence; M2.7.3 §5.2.4 specifically requires Host launch Evidence for `execution.start_failed@1` | That one event requires `source_type=native_host`; other launch use cases and remaining non-retention attributes are not fully specified; retention follows §8/§9.5 |
| `runtime` | Runtime evidence; M2.7.3 §8.1 examples include progress, exit status and controlled output summaries | Exact source allowlist, association rules, size, media and profile not specified; retention follows §8/§9.5 |
| `result` | Result evidence; result manifest, result digest and verification status | Result/attempt association constraints exist at the Result layer, but a complete EvidenceType-specific association/source matrix is not specified; retention follows the associated Result lifecycle under §8/§9.5 |
| `mock` | Mock evidence; mock_only marker, simulated scenario and generator version | Mock provenance must remain explicit; exact Evidence source allowlist and remaining non-retention attributes not specified; retention is 30 days after task terminal state under §8/§9.5 |
| `import` | Imported evidence; file origin, import time and original digest | Imported evidence remains imported/unverified; exact source allowlist and remaining non-retention attributes not specified; retention is 90 days after import under §8/§9.5 |

These values are the existing enum authority. No ninth value is introduced here.

## 3. Taxonomy discrepancy requiring owner resolution

WP07 §7.2 separately says the initial catalog categories “may include”:

- `result_payload`
- `result_manifest`
- `schema_validation`
- `digest_check`
- `provenance_observation`
- `launch`
- `imported_artifact`
- `mock_fixture`

This is not the same set as the M2.9.6 enum:
- `request`, `policy`, `authorization`, `runtime`, and `result` have no direct same-name counterpart in the WP07 candidate list;
- `result_payload`, `result_manifest`, `schema_validation`, `digest_check`, and `provenance_observation` are not members of the existing enum;
- `import` versus `imported_artifact`, and `mock` versus `mock_fixture`, are not approved aliases;
- `launch` is the only exact name shared by both lists.

No implicit aliasing, remapping, enum expansion, or renaming is authorized by this audit. The owner must choose whether WP07's terms are subtypes/metadata under the eight existing enum values, non-normative examples, or a proposed replacement taxonomy requiring a separately approved event/schema version change. Until that decision, the M2.9.6 eight-value enum remains unchanged and WP07 candidate names are not accepted as new wire values.

## 4. Evidence SourceType is a separate enum

M2.9.6 defines the seven values for `evidence.registered` / `evidence.source_untrusted`:

- `native_host`
- `firefox_extension`
- `user_interaction`
- `executor_observation`
- `imported`
- `mock`
- `chatgpt_dom`

This is not the Event envelope `source`, Result `source_type`, or `actor_type`. The same source value must not be assumed valid for every EvidenceType.

The current documents establish these provenance constraints:
- `native_host` describes a Host-generated observation; it does not by itself prove the conclusion correct.
- `firefox_extension` is an extension observation/interaction report, not Host authorization.
- `user_interaction` proves only that an interaction declaration was received.
- `executor_observation` is reserved for a future controlled Executor and requires independent Host verification; no WP07 production writer exists.
- `imported` proves receipt of external bytes, not the claimed origin.
- `mock` proves only simulated generation.
- `chatgpt_dom` is untrusted web/DOM input and cannot create Host-authoritative policy, authorization or execution facts.

Only one EvidenceType-specific source constraint is explicit: M2.7.3 §5.2.4 requires `evidence_type=launch` and `source_type=native_host` for the narrowly defined `execution.start_failed@1` event. This must not be generalized to every launch Evidence use case.

A complete eight-by-seven allowed/denied source matrix is still an owner decision. No other cell is inferred as allowed merely because a source enum value exists.

## 5. Association scope

M2.7.3 §8.2 defines manifest references `task_id`, `execution_attempt_id`, and `result_id` as applicable fields. M2.7.3's event catalog separately defines the required associations for each event. WP07 §2.3 defines the Evidence object with those same optional association references and requires any supplied attempt to exist and belong to the same task.

The following constraints are explicit:
- Evidence has a Host-generated `evidence_id`; an external source cannot choose the authoritative ID.
- `execution.start_failed@1` requires `task_id`, `execution_attempt_id`, and `host_session_id` at event level; its `evidence_id` refers to Host-generated `launch` Evidence with `source_type=native_host`.
- Result Evidence may reference `result_id`; if the Result payload bytes already exist in `results.payload_json`, the Evidence manifest may reference that Result rather than duplicate its body.
- Any non-null attempt reference must exist and belong to the same task.
- Evidence/event/repository/projection changes are committed in one UoW; repository code does not independently commit.
- WP07's current SQLite plan does not add columns or tables and keeps `evidence.storage_ref` NULL.

Not specified as a complete per-type rule:
- whether each EvidenceType requires `task_id`, `execution_attempt_id`, or `result_id`;
- whether any type may be global/session-scoped without a task;
- whether multiple association IDs may coexist for each type;
- whether an EvidenceType may be associated with multiple Results or attempts;
- whether `request`, `policy`, `authorization`, `runtime`, `mock`, and `import` permit all or only a subset of the three references.

No association permission is broadened by this audit. The per-type association matrix remains open.

## 6. Size limits and media types

### 6.1 Established limits

- M2.10.12 §4.2 sets a **1 MiB** maximum for raw Result JSON UTF-8 payload bytes. This is a Result payload limit, not a general Evidence byte limit.
- M2.9.6 sets general event payload/string/array/depth/node constraints elsewhere; those limits do not establish Evidence binary-object limits.
- M2.7.3 §8.2 says evidence content must have size limits and path restrictions, but does not provide per-type numeric values.
- WP07 explicitly avoids binary Evidence storage; `evidence.storage_ref` remains NULL unless a future separately approved controlled-file-storage design is adopted.

### 6.2 Unresolved limits

No authoritative per-type maximum byte count is defined for any of the eight EvidenceType values. In particular:
- do not copy the Result JSON 1 MiB ceiling to arbitrary Evidence bytes;
- do not infer that the event payload limit is an Evidence attachment limit;
- do not treat `byte_length` as a limit merely because it appears in EvidenceManifest;
- do not permit Base64 binary content in event payloads or Result JSON to bypass storage boundaries.

No per-type media-type allowlist, required media type, charset rule, encoding rule, or binary/text classification is defined. `media_type` is a manifest metadata field only. The allowed values and validation behavior remain pending.

## 7. Verification profile and status

The existing `verification_profile` enum contains `result_v1`, `evidence_v1`, and `rollback_v1`. This proves that `evidence_v1` is a registered profile identifier; it does **not** assign that profile to every EvidenceType or define per-type verification steps.

Established evidence verification semantics:
- Host computes `content_digest` and `byte_length` from bytes actually received; caller-supplied digest/length are not trusted.
- `evidence.digest_verified@1` records `algorithm=sha256`, `expected_digest`, and `actual_digest`.
- If only a digest exists and the bytes are unavailable, only digest syntax may be checked; no `digest_verified` event or verified status is allowed.
- Digest verification proves byte/digest consistency only. It does not prove source identity, content safety, authorization, execution, or external state.
- Source trust is separate and may require `evidence.source_untrusted@1`; trust_reason must come from the existing ReasonCode registry.
- `verification_status` values in the EvidenceManifest are `verified`, `unverified`, `failed`, and `not_applicable`.

Still unresolved:
- per-type required profile and whether any type permits `not_applicable`;
- exact checks and required inputs for `evidence_v1`;
- whether a type requires digest verification, provenance verification, schema validation, association validation, or a combination;
- per-type transition rules among the four verification statuses;
- exact `trust_notes` ReasonCode mapping per type.

A passing digest check must never automatically upgrade provenance trust or execution verification.

## 8. Retention class and lifecycle

M2.7.3 §10.3 leaves final retention periods to owner decision. The owner approved the following AUTH-24 Evidence metadata retention strategy (RET-01 through RET-05). These decisions do not set the retention period for immutable audit events, Result payloads, diagnostics, exports, authorization snapshots or imported audit packages.

Approved per-type metadata retention:
- `request`, `policy`, `authorization`, `launch`, and `runtime`: retain at least as long as the audit event(s) that reference the Evidence metadata. This is a relative lifecycle constraint, not a numeric day count or permanent-retention rule.
- `result`: coordinate Evidence metadata retention with the associated Result lifecycle. The Result retention period itself remains separately unresolved.
- `mock`: 30 days after the associated task reaches a terminal state, then eligible for cleanup review.
- `import`: 90 days after import, then eligible for cleanup review.

Approved lifecycle constraints:
- Reaching a suggested expiry makes metadata a cleanup candidate only; it does not trigger automatic deletion.
- Before any cleanup, verify that no retained audit event, Result, or other live object still references the Evidence metadata. Retained references block deletion.
- Immutable audit history remains append-only. Do not rewrite or delete historical events to simulate retention.
- WP07 continues to keep `evidence.storage_ref` NULL; no binary Evidence is currently stored or eligible for file cleanup.
- Evidence metadata, Result payloads, audit events, diagnostics, export files, authorization snapshots and imported audit packages have separate lifecycle decisions.
- Backup, restore, legal hold, database reset and user-initiated clear semantics remain unapproved and must not be inferred.

Any future controlled Evidence file store requires a separate approved design for ACLs, backup, cleanup and recovery. Imported audit/evidence packages remain imported/unverified; importing does not make them authoritative.

## 9. Per-type closure matrix

| EvidenceType | Allowed source_type values | Required/allowed associations | Max bytes | media_type | verification_profile | retention rule |
|---|---|---|---|---|---|---|
| `request` | Pending | Pending | Pending | Pending | Pending | At least as long as referencing audit event(s); no numeric duration |
| `policy` | Pending | Pending | Pending | Pending | Pending | At least as long as referencing audit event(s); no numeric duration |
| `authorization` | Pending | Pending | Pending | Pending | Pending | At least as long as referencing audit event(s); no numeric duration |
| `launch` | `native_host` only for the specific `execution.start_failed@1` use case; otherwise pending | Event-specific association known for `execution.start_failed@1`; general per-type matrix pending | Pending | Pending | Pending | At least as long as referencing audit event(s); no numeric duration |
| `runtime` | Pending | Pending | Pending | Pending | Pending | At least as long as referencing audit event(s); no numeric duration |
| `result` | Pending per EvidenceType; Result source constraints remain separate | May reference `result_id`; task/attempt consistency required when present; full per-type rules pending | Pending; Result JSON's 1 MiB limit is not transferable | Pending | `evidence_v1` exists but assignment/semantics pending | Coordinate with associated Result lifecycle; Result duration unresolved |
| `mock` | Pending; mock provenance must remain explicit | Mock Result is task-scoped/no-attempt; this does not by itself define all Mock Evidence associations | Pending | Pending | Pending | 30 days after associated task terminal state; cleanup candidate only |
| `import` | `imported` is a provenance category for imported material; exact allowed cells pending | Import/task/result associations pending | Pending | Pending | Pending | 90 days after import; cleanup candidate only |

“Pending” means the reviewed authority documents do not establish the value. It is not a wildcard and must not be implemented as permissive acceptance.

### 9.1 EvidenceType × source_type effective admission matrix

Decision A24-02 applies as a strict current-contract admission rule. The seven EvidenceSourceType values are not blanket permissions for every EvidenceType. The following is the complete effective matrix disposition for the current design:

| EvidenceType | native_host | firefox_extension | user_interaction | executor_observation | imported | mock | chatgpt_dom |
|---|---|---|---|---|---|---|---|
| request | Reject — no pair approved | Reject | Reject | Reject | Reject | Reject | Reject |
| policy | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| authorization | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| launch | **Allow only for execution.start_failed@1** | Reject | Reject | Reject | Reject | Reject | Reject |
| runtime | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| result | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| mock | Reject | Reject | Reject | Reject | Reject | Reject | Reject |
| import | Reject | Reject | Reject | Reject | Reject | Reject | Reject |

“Reject” means not admitted by the currently approved EvidenceCatalog contract; it does not permanently prohibit a future pair. A future pair requires an explicit owner-approved matrix revision and source-backed contract. The one launch/native_host allowance is narrowly scoped to the event described in M2.7.3 §5.2.4; it does not authorize general launch evidence registration. WP07 §7.6 permits recording source-untrusted facts for certain provenance categories, but does not bind those categories to a specific EvidenceType; a source-untrusted event therefore does not independently authorize an otherwise unapproved EvidenceType × source_type registration pair. This matrix is deliberately not inferred from the separate Result source_type rules or from the mere existence of a source enum value.

### 9.2 Association matrix — source-backed partial closure

| EvidenceType | task_id | execution_attempt_id | result_id | Current disposition |
|---|---|---|---|---|
| request | Unspecified per type | Unspecified | Unspecified | No association accepted beyond an owning event contract |
| policy | Unspecified per type | Unspecified | Unspecified | No association accepted beyond an owning event contract |
| authorization | Unspecified per type | Unspecified | Unspecified | No association accepted beyond an owning event contract |
| launch | Required for execution.start_failed@1 | Required for execution.start_failed@1 | Not specified | Also requires host_session_id at event level |
| runtime | Unspecified per type | Unspecified | Unspecified | No association accepted beyond an owning event contract |
| result | Event/domain scoped | Event/domain scoped | May reference the corresponding result | If attempt is supplied, it must exist and belong to the same task; no cross-task reference |
| mock | Unspecified for Evidence | Unspecified for Evidence | Unspecified | M2.7.3 mock Result no-attempt rule is not generalized to Evidence |
| import | Unspecified per type | Unspecified | Unspecified | Imported provenance does not imply association permissions |

Global invariant: any supplied execution_attempt_id must resolve to a real attempt belonging to the same task. Result references must not cross task boundaries. No type receives a wildcard association permission. A task/session/global scope not expressly stated by the owning contract remains rejected.

### 9.2.1 Event-level association constraints — source-backed

The owning event catalog in M2.7.3 §5.2.1 defines event-level associations independently of the optional association references on an Evidence manifest. The following event rules are established; they must not be collapsed into a universal per-EvidenceType rule.

| Owning event | Required association | Additional Evidence association rule | Disposition |
|---|---|---|---|
| `evidence.registered@1` | `evidence_id` | `task_id`, `execution_attempt_id`, and `result_id` are included only when applicable under the owning domain contract; no blanket requirement or wildcard combination is established | Evidence registration does not itself authorize every association tuple |
| `evidence.digest_verified@1` | `evidence_id` | No task/attempt/result association is added by this event contract | Do not copy manifest associations into the event envelope by inference |
| `evidence.source_untrusted@1` | `evidence_id` | No task/attempt/result association is added by this event contract | Source trust classification does not broaden association scope |
| `evidence.conflict_detected@1` | `evidence_id` | `task_id`, `execution_attempt_id`, and `result_id` only when applicable; payload `conflicting_evidence_ids` identifies the conflicting evidence references | Applicability and same-object ownership remain Domain checks |
| `execution.start_failed@1` | `task_id`, `execution_attempt_id`, `host_session_id` | Payload `evidence_id` must identify Host-generated `launch` Evidence with `source_type=native_host`; this is the one explicit type/source/event association tuple | Closed for this exact case only |

Additional constraints from the owning sources:

- M2.7.3 §8.2 and WP07 §2.3 describe `task_id`, `execution_attempt_id`, and `result_id` as applicable Evidence-manifest references, not universally required fields.
- A supplied `execution_attempt_id` must resolve to an existing attempt and belong to the same `task_id`. A missing task binding must not be guessed from an attempt.
- A supplied `result_id` must identify the corresponding Result and must not cross task boundaries. The Result may be referenced rather than duplicating payload bytes already stored in `results.payload_json`.
- The generic statement that one Result may have multiple Evidence items does not establish that every EvidenceType may attach to every Result, nor that one Evidence item may be shared across multiple Results.
- M2.7.3's Mock Result rule (no attempt for `source_type=mock`) is a Result rule and is not transferred to Mock Evidence.
- Event-envelope association fields and Evidence-manifest association fields are separate representations. A reference on one side does not automatically require or authorize the same field on the other side.
- The WP07 single-UoW requirement governs atomic persistence of the applicable Evidence object, event and projections; it does not create new association permissions.

No additional per-type tuple, cardinality, cross-task sharing, taskless/global scope, or multi-result/multi-attempt association is approved. All unspecified combinations remain rejected pending an owning-contract amendment and owner approval.

### 9.3 Byte limits and media admission under the approved storage boundary

- Binary Evidence ingestion is not enabled in WP07; evidence.storage_ref remains NULL.
- Therefore the current EvidenceCatalog admits no Evidence attachment bytes for any of the eight types. This is a storage-boundary restriction, not a numeric per-type byte ceiling.
- The 1 MiB limit applies only to raw Result JSON UTF-8 payload bytes under WP07 §4.2. It is not inherited by Evidence or by a future Evidence file store.
- No Evidence media type, charset, encoding or text/binary class is currently admitted. A media_type manifest value does not itself authorize ingestion.
- Any future byte-bearing Evidence store requires a separate design/approval specifying per-type maximums, byte-counting point, media allowlist, path/storage controls and boundary fixtures before implementation.

### 9.4 Verification profile assignment and status semantics

No EvidenceType is assigned a `verification_profile` by the current authority. The registered enum identifiers `result_v1`, `evidence_v1` and `rollback_v1` do not imply assignment. In particular, WP07's Result verification profiles/checks (`schema_profile`, `digest_profile`, `normalization_profile`, `provenance_profile`, `attempt_binding_profile`, `evidence_profile`, and `cross_event_profile`) govern Result verification; they do not define an EvidenceType profile or authorize copying Result verification outcomes onto Evidence.

The source-backed Evidence verification contract is narrower:
- Host computes `content_digest` and `byte_length` from the actual bytes it receives; caller-supplied digest/length are not authoritative.
- `evidence.digest_verified@1` is a specific SHA-256 byte/digest consistency fact with `algorithm=sha256`, `expected_digest`, and `actual_digest`. The verifier must recompute from actual available bytes, not compare two caller-provided strings.
- If only a digest string exists and the bytes are unavailable (the current WP07 metadata-only boundary, with `evidence.storage_ref=NULL`), only digest syntax can be checked. No `evidence.digest_verified@1` event and no `verified` status may be produced.
- A matching digest establishes byte/digest consistency only. It does not establish source identity/trust, content safety, authorization, execution, or task success.
- A mismatch does not overwrite the original Evidence; preserve the original record and use only the separately authorized failure/conflict facts applicable to the observed condition.
- `verification_status` values remain `verified`, `unverified`, `failed`, and `not_applicable`; the per-type conditions, allowed transitions, and whether any type may use `not_applicable` are not defined.
- Source trust is an independent dimension. Where the owning contract calls for `evidence.source_untrusted@1`, its `trust_reason` must be an exact existing PR01-B ReasonCode valid for that event. Digest/schema success cannot upgrade imported, Mock, user-interaction, or chatgpt_dom provenance.

Still unresolved and fail-closed: per-type required profile; exact checks/inputs for any Evidence profile; whether a type requires digest, provenance, schema, or association verification; status transition rules; and exact trust ReasonCode mapping. No profile assignment or transition is inferred by this audit.

Per-type profile assignments, required checks and status-transition matrices remain unapproved.

### 9.5 Retention disposition

RET-01 through RET-05 are approved for Evidence metadata:
- `request`, `policy`, `authorization`, `launch`, and `runtime` metadata remain at least as long as referencing audit event(s); this is not a numeric duration.
- `result` metadata follows the associated Result lifecycle; the Result duration remains unresolved.
- `mock` metadata has a 30-day period after the associated task reaches terminal state.
- `import` metadata has a 90-day period after import.
- Expiry only creates a cleanup candidate, never automatic deletion. Reference checks are mandatory and retained references block cleanup.

These decisions do not set audit-event or Result durations and do not authorize binary Evidence storage, backup/restore, legal hold, database reset, or user-clear behavior. Current metadata-only storage remains in force.

### 9.6 Trust ReasonCode disposition

A24-09 approves reuse of the merged PR01-B ReasonCode registry only where the exact code is registered and allowed for the owning event. The authoritative PR01-B implementation record and merged `host/clea_host/domain/reason_codes.py` registry were inspected directly:
- PR01-B registers 44 explicitly named ReasonCodes.
- Each code has an explicit `allowed_event_types` set, enforced by `parse_reason_code(value, event_type)`.
- None of the 44 registered codes currently includes `evidence.source_untrusted` in its allowed event types. The current registry therefore supplies **no admissible value** for the `trust_reason` field of `evidence.source_untrusted@1`.
- The PR01-B implementation note explicitly says that `trust_reason` is one of the fixed-code slots for which the reviewed authority had not named a concrete code; it deliberately did not invent one.

Consequences under the current contract:
- Do not select an apparently similar policy, authorization, credential, resource or execution ReasonCode and reuse it outside its registered event scope.
- Do not use `UNKNOWN`, a free-form string, a WP07 `trust_notes` label, or a source_type value as a substitute.
- A source-untrusted condition may be represented only through an event/code combination admitted by the owning contract and registry. Because no code is currently scoped to `evidence.source_untrusted`, this event's trust_reason cannot presently pass the PR01-B scope validator; the mapping remains blocked/fail-closed.
- A future resolution must be an explicit owner-approved change: either approve an exact existing ReasonCode's addition to this event scope with semantic justification and update the authoritative registry/tests, or separately approve a new ReasonCode. Neither change is authorized by this audit.

No ReasonCode, event scope, enum, or runtime behavior is changed here. Per-EvidenceType trust_reason mapping remains open; this finding closes only the current registry inventory/scope fact.


## 10. Required owner decisions and closure register

| ID | Decision / gap | Approved decision | Status |
|---|---|---|---|
| A24-01 | M2.9.6 eight-value enum vs WP07 candidate names | B — retain M2.9.6 enum; WP07 names remain non-normative proposals | Decision approved; no taxonomy change |
| A24-02 | Eight-by-seven EvidenceType × source_type matrix | B — fail closed except explicitly authorized source/use-case pairs | Decision approved; exact matrix incomplete |
| A24-03 | Per-type association scope | B — owning event/domain contract governs associations | Decision approved; exact matrix incomplete |
| A24-04 | Per-type maximum bytes | B — no inferred generic Evidence byte limit | Decision approved; numeric values unapproved |
| A24-05 | Per-type media types | B — explicit per-type allowlists; no implicit MIME wildcard | Decision approved; lists unapproved |
| A24-06 | Verification profile assignment | B — per-type profile and checks, not universal evidence_v1 | Decision approved; assignments incomplete |
| A24-07 | Retention class | B — approve by EvidenceType | Decision approved; classes unassigned |
| A24-08 | Retention duration and deletion | B — per-type durations and lifecycle semantics | Decision approved; values unapproved |
| A24-09 | Trust ReasonCode mapping | B — reuse exact approved PR01-B ReasonCodes; separately approve any gap | Decision approved; mappings incomplete |
| A24-10 | Evidence storage boundary | A — metadata-only; evidence.storage_ref=NULL | Decision approved; current boundary retained |
| A24-11 | Manifest and event representation | A — exact three-field evidence.registered@1 payload | Decision approved; payload shape retained |
| A24-12 | Fixtures | B — positive, negative and boundary fixtures for every approved matrix cell | Decision approved; fixture creation follows value closure |

## 11. Required fixture coverage after owner approval

No fixture IDs or unapproved values are assigned in this design audit. Once the owner approves the matrices, tests must cover:
- every accepted and rejected EvidenceType × source_type pair;
- missing, forbidden, cross-task, cross-attempt and cross-result association combinations;
- exact maximum byte boundary, one byte over, invalid UTF-8 where relevant, and pre-parse size rejection;
- allowed media type, disallowed media type, malformed media metadata and charset handling;
- digest match/mismatch, unavailable bytes, malformed digest and caller-supplied digest/length spoofing;
- each assigned verification profile and every permitted/forbidden status transition;
- retention classification, expiry boundary, deletion and recovery behavior only after approved values exist;
- preservation of imported, Mock, chatgpt_dom, extension and executor provenance distinctions;
- no Evidence bytes, secrets, raw paths, commands or file content in ordinary event payloads/logs/exports.

## 12. Reconciliation with AUTH-20/21/22/23

- AUTH-20 F20-08 remains open but is partially closed: §9.1 closes the effective current 8×7 source-admission matrix under the approved fail-closed rule; §9.2–§9.4 and §9.6 record partial association/storage/verification/ReasonCode dispositions; §9.5 records approved Evidence metadata retention, while exact future values and fixtures remain open.
- AUTH-21 per-field rows for EvidenceType/source_type/verification metadata remain partial until the owner-approved per-type matrix and fixtures exist.
- AUTH-22's nested-array and Evidence ID constraints remain unchanged; this audit does not alter object shapes or cardinalities.
- AUTH-23 A23-05 remains open but is partially closed: current source admission and metadata-only storage boundaries are explicit; per-type Evidence metadata retention is approved in §8/§9.5; other missing per-type values remain unassigned.
- AUTH-23's prohibition on raw Evidence bytes in ordinary event payloads and its separate lifecycle boundaries remain in force.
- The exact `evidence.registered@1` payload remains `evidence_type`, `source_type`, `evidence_digest`; EvidenceManifest metadata is not implicitly added to that payload or to SQLite DDL.

## 13. Safety and implementation gate

Documentation-only. This audit records approved retention design decisions but does not implement retention/deletion behavior or change the event enum, ReasonCode registry, event payload schema, EvidenceManifest shape, SQLite DDL, Schema JSON, Manifest, Registry, storage implementation, verification behavior or export behavior.

No runtime code or tests are implemented. No binary Evidence is created or read. No process is launched, no Executor is activated, no production credential is issued or consumed, and no automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.


## 14. Owner decision record — 2026-12-11

The owner approved all twelve recommendations without additional requirements: A24-01 through A24-09 = **B**; A24-10 = **A**; A24-11 = **A**; A24-12 = **B**.

- **A24-01 — B:** Retain the authoritative eight-value M2.9.6 EvidenceType enum. WP07 candidate labels remain non-normative internal subtype/category proposals; no wire aliases, remapping or enum expansion.
- **A24-02 — B:** Default-deny every EvidenceType × source_type pair not explicitly authorized by an owning contract. Preserve only the explicit `launch + native_host` constraint for `execution.start_failed@1`; this is not a blanket launch allowlist.
- **A24-03 — B:** Determine required/optional/forbidden task, attempt and result associations from the owning event/domain contract. Any supplied attempt must exist and belong to the same task; no generic association wildcard.
- **A24-04 — B:** Do not apply the Result JSON 1 MiB limit to Evidence. No generic Evidence byte ceiling is approved; numeric per-type limits and counting rules require a separate owner decision before any future byte-bearing storage.
- **A24-05 — B:** Use per-type media allowlists only after explicit approval. Under the current metadata-only storage boundary, do not enable binary/text Evidence ingestion or infer a permissive MIME set.
- **A24-06 — B:** Assign verification profiles and checks per EvidenceType only through explicit contract decisions. `evidence_v1` is not a universal default; digest consistency does not establish provenance or execution verification.
- **A24-07 — B:** Retention class is a per-type decision; no universal class and no source-trust-derived automatic class.
- **A24-08 — B:** Retention duration, expiry triggers, deletion, backup, recovery and reset semantics require explicit per-type decisions. No duration or permanent-retention policy is approved here.
- **A24-09 — B:** Reuse only existing PR01-B ReasonCodes where an exact authoritative mapping exists. Any missing code requires separate approval; no free-text substitute or implicit ReasonCode expansion.
- **A24-10 — A:** Keep the current WP07 metadata-only boundary; `evidence.storage_ref=NULL`. A controlled binary/file store requires a separate design and approval.
- **A24-11 — A:** Keep `evidence.registered@1` payload exactly `evidence_type`, `source_type`, `evidence_digest`. Other EvidenceManifest metadata stays outside that event payload and is not implicitly added to SQLite.
- **A24-12 — B:** For every subsequently approved type/source/association/size/media/profile/retention combination, require positive, negative and boundary fixtures before implementation acceptance.

These approvals settle the decision direction, not missing numeric or enumerated values. The effective eight-by-seven source admission matrix is now explicit under the approved default-deny rule. The exact per-type association matrix remains partial; per-type byte ceilings and media allowlists are not activated under metadata-only storage; verification steps/status transitions, retention classes/durations/deletion behavior and exact ReasonCode mappings remain unpopulated wherever no authoritative value exists. Such gaps remain fail-closed and must not be implemented as permissive wildcards. Fixture policy is approved, but fixture IDs and concrete cases depend on those matrices. AUTH-20 F20-08 and AUTH-23 A23-05 therefore remain open for contract-value closure. No schema, enum, ReasonCode, manifest, storage or runtime behavior is changed by this approval.


## 15. RET-01..RET-05 owner approval — 2026-12-11

The owner approved all five proposed Evidence metadata retention decisions without modification:

- **RET-01:** `request`, `policy`, `authorization`, `launch`, and `runtime` metadata are retained at least as long as the audit event(s) that reference them. This is a relative relationship, not a numeric duration.
- **RET-02:** `result` Evidence metadata retention is coordinated with the associated Result lifecycle; the Result retention duration remains a separate open decision.
- **RET-03:** `mock` Evidence metadata is retained for 30 days after the associated task reaches a terminal state; `import` Evidence metadata is retained for 90 days after import. Expiry makes an item eligible for cleanup review only; no automatic deletion.
- **RET-04:** Cleanup requires reference checks. Any retained audit-event, Result or other live-object reference blocks deletion. Audit events remain append-only. Current metadata-only storage boundary remains unchanged; no binary Evidence cleanup is enabled.
- **RET-05:** Backup, restore, legal hold, database reset and user-initiated clear semantics remain unapproved and require separate review. Diagnostics, audit events, Result payloads, exports, snapshots and imported audit packages retain separate lifecycle decisions.

These are design decisions only. They do not authorize cleanup code, database mutation, file deletion, automatic expiry processing, or changes to Schema/Manifest/Registry. WP00 E1 remains a hard prerequisite to PR01-E implementation.


**Superseding retention clarification:** Any earlier statement in this audit that per-type Evidence retention classes/durations remain wholly unassigned is superseded by the owner-approved RET-01..RET-05 record in §15. Other lifecycle classes and unresolved EvidenceCatalog dimensions remain open as stated.
