# PR01-E-AUTH-15 — Shared Type Registry Authoritative Revision Design

**Status:** Design proposal completed; version identifier grammar requires explicit decision  
**Scope:** Documentation only. No implementation, schema resources, or authoritative main-branch contract changed.

## 1. Purpose

AUTH-15 resolves the actionable items from AUTH-14 by checking the actual merged PR01-A/B Domain types and registry implementation, then defining the remaining design boundary for version identifiers and envelope/payload consistency.

Authority order:
1. M2.7.3 §5.2.1 for event meaning and per-event fields/associations.
2. M2.9.6 §§4.1–4.5 for persisted envelope, payload type families, bounds, and duplicate association equality.
3. M2.10.6 §§3–5 and §8 for shared Domain Value Objects, ReasonCode metadata, and Schema Registry.
4. M2.10.10 WP05 for Policy Catalog semantic version vs catalog structure version.
5. M2.10.11 WP06 for renderer/template/schema version binding.
6. M2.10.12 WP07 for Result/Evidence version and source semantics.
7. Merged PR01-A/B implementation and their implementation documents for the already-established runtime type/registry definitions.

This document is a proposal and reconciliation record. It does not silently amend the normative main-branch designs.

## 2. AUTH14-01 — InstallationId classification

### 2.1 Verified current contract

M2.10.6 §3.1 already declares InstallationId as a distinct Host-owned, persistent installation-instance identifier. It does not represent a user identity.

The merged host/clea_host/domain/identifiers.py already defines:
- InstallationId(OpaqueId);
- inherited OpaqueId constraints: visible printable ASCII, 1–128 bytes, no whitespace/control characters, NUL, or non-ASCII;
- a dedicated wrapper type, so it cannot be substituted for another ID wrapper merely because the serialized representation is a string.

M2.9.5 §2.1 identifies installation_id as installation metadata and explicitly rejects interpreting it as user identity, account ID, or hardware fingerprint.

### 2.2 Resolution

**No new identifier type or wire-format prefix is required.** Use the existing InstallationId wrapper and OpaqueId serialization constraints.

The M2.9.6 §4.4 “版本/来源” row incorrectly groups installation_id with version fields. This is a documentation classification defect, not a missing runtime Value Object.

Proposed correction to M2.9.6 §4.4:
- remove installation_id from “版本/来源”;
- list it under “其他标识” / OpaqueId;
- retain the dedicated InstallationId wrapper in M2.10.6 §3.1 and PR01-A.

**Disposition:** Type definition closed; source-document wording correction remains to be applied to the authoritative design in a controlled documentation update.

## 3. AUTH14-04 — ReasonCode Registry binding

### 3.1 Verified implementation

Merged PR01-B defines ReasonCode, ReasonCodeSpec, REASON_CODE_REGISTRY, parse_reason_code(value, event_type), and get_reason_code_spec(value) in host/clea_host/domain/reason_codes.py.

The implementation currently contains exactly 44 explicitly named codes. Each registry entry has:
- code;
- owning_domain;
- allowed_event_types;
- safe_message_key;
- retryable;
- sensitivity;
- introduced_schema_version;
- deprecated;
- replacement.

The registry rejects unknown codes and rejects a registered code used with an event type outside its declared allowed_event_types. All current retryable values are false. Restricted credential/secret codes are marked restricted.

### 3.2 Closed binding rule

PR01-E must consume the single Domain registry; it must not copy an independently maintained ReasonCode list into every JSON Schema or create a second registry.

Required flow:
1. Schema validates the field as a bounded ReasonCode-shaped string.
2. Domain/application validation calls parse_reason_code(value, event_type).
3. The registry entry's event scope is enforced.
4. Unknown codes, free text, and known-but-disallowed-for-event codes fail closed.
5. UI text is resolved only through safe_message_key; raw exceptions and payload values never become reason codes.

For generated schema enums, derive values from the exact package's ReasonCode enum during the build/test generation process, or use a single checked-in generated artifact with a test proving exact equality to the Domain enum. Do not hand-maintain both lists.

### 3.3 Important completeness boundary

PR01-B's implementation document states that the 44 entries are all codes explicitly named in the reviewed authoritative sources. Some source fields such as unknown_reason, failure_reason, trust_reason, and WP07 trust_notes refer to fixed ReasonCodes without naming all possible values.

Therefore:
- the accepted runtime set is the 44 registered values, not an invented expansion;
- unknown/unlisted values remain rejected;
- do not invent additional codes to fill unspecified slots;
- any future addition requires a reviewed Domain registry change, event scope, safe message key, sensitivity classification, and schema compatibility decision.

The current 44-entry registry is the only accepted source for PR01-E. A separate registry version field is not currently defined by PR01-B; schema/event compatibility remains governed by event schema versions and the registry's per-entry introduced_schema_version / deprecation metadata. If a registry-wide version is needed later, it must be added explicitly rather than inferred.

**Disposition:** Binding source and fail-closed behavior closed by existing PR01-B implementation; unspecified code names remain intentionally unavailable.

## 4. Version identifiers — field taxonomy and unresolved grammar

### 4.1 Distinct concepts that must not be collapsed

| Field | Meaning | Type decision |
|---|---|---|
| event_schema_version | Persisted Event Envelope's event schema version | UInt32, positive supported value; exact pair lookup with event_type |
| schema_version | Version of a schema/template-specific payload object where defined | SchemaVersion, positive integer |
| risk_notice_schema_version | Risk notice snapshot schema version | SchemaVersion, positive integer |
| confirmation_view_schema_version | Confirmation view schema version | SchemaVersion, positive integer |
| catalog_schema_version | Policy Catalog file/structure schema version | SchemaVersion, positive integer |
| policy_version | Semantic version of policy rules and decisions | PolicyVersion, controlled version identifier; not catalog_schema_version |
| template_version | Immutable version of a named renderer template | TemplateVersion, controlled version identifier |
| resolver_version | Resource resolver behavior/contract version | ResolverVersion, controlled version identifier |
| host_version | Host software release version | HostVersion, controlled software version identifier |
| authorization_flow_version | Authorization workflow semantics version | AuthorizationFlowVersion, controlled version identifier |
| canonicalization_version | Canonicalization algorithm profile identifier (e.g. RFC 8785 profile) | CanonicalizationVersion, controlled identifier; not a JSON Schema integer |

M2.10.10 WP05 explicitly separates policy_version (rule semantics) from catalog_schema_version (catalog file structure). M2.10.11 WP06 separately binds policy, authorization flow, renderer, schema, template and locale versions. These fields are not interchangeable.

### 4.2 What is already normative

- SchemaVersion is a positive JSON integer in M2.10.6 §4.4.
- Event Envelope event_schema_version is UInt32 and is resolved with event_type, as recorded in AUTH-13.
- PR01-D has the canonicalization identifier rfc8785/1.
- M2.10.10 defines the semantic meaning of policy_version and catalog_schema_version separately.
- M2.10.11 requires template/renderer/schema/locale versions to be bound into immutable snapshots.

### 4.3 Missing information

The reviewed authoritative sources do not define a single exact lexical grammar, comparison rule, or compatibility policy for policy_version, template_version, resolver_version, host_version, and authorization_flow_version.

M2.10.6's ContractVersion example (task-schema/1.0+canonical-json/1) is illustrative and is not a normative grammar for all these fields. AUTH-15 must not turn that example into a universal regex without approval.

### 4.4 Recommended design

Introduce separate immutable wrappers:
- PolicyVersion;
- TemplateVersion;
- ResolverVersion;
- HostVersion;
- AuthorizationFlowVersion;
- CanonicalizationVersion.

Do not make these aliases of SchemaVersion or OpaqueId. Their serialized values may be strings, but their semantics and comparison policies are distinct.

Until a grammar is approved:
- each version is an exact identifier resolved against a local, version-controlled catalog/allowlist;
- no lexical ordering or numeric comparison is permitted;
- unknown values fail closed;
- the version string must not be parsed as an assumed SemVer unless the owning catalog explicitly declares SemVer;
- snapshots persist the exact identifier used at creation, and later renderer/policy updates do not rewrite old snapshots.

### 4.5 Decision required before schema freeze

A follow-up decision must choose the lexical grammar and comparison policy for each string version family. Candidate approaches:
- **A. Namespaced immutable IDs:** stable, exact-match strings such as policy/1, template/risk-notice/1, resolver/1, host/1.2.3; each owner publishes an allowlist. No implicit ordering except an explicitly defined owner policy.
- **B. SemVer 2.0.0:** use strict SemVer for software/behavior releases, with explicit mapping of prerelease/build metadata and compatibility rules. This may be unsuitable for renderer templates or catalog semantic snapshots unless their lifecycle is deliberately SemVer-based.
- **C. Mixed typed policy:** HostVersion uses SemVer; PolicyVersion and ResolverVersion use namespaced immutable IDs; TemplateVersion and AuthorizationFlowVersion use owner-scoped immutable IDs. Each type gets its own parser and allowlist.

**Recommendation:** C, because these identifiers describe different lifecycles and the sources do not establish one universal version ordering. Exact grammar strings and owner catalog rules still require approval; no schema regex is frozen by this document.

## 5. Envelope / Payload consistency validation boundary

### 5.1 Separate structural validation from semantic association validation

M2.10.6 §8.3 and AUTH-13 establish that JSON Schema validates structure and primitive constraints, while cross-field, cross-event, state, transaction and identity rules require custom logic.

M2.9.6 §4.5 requires exact equality whenever any of the following appear in both the persisted envelope and event payload:
- task_id;
- request_revision;
- authorization_request_id;
- execution_attempt_id;
- transaction_id.

### 5.2 Recommended pure validation API

Place the pure consistency function in Domain (no SQLite, file system, Transport, or Infrastructure imports):

~~~python
def validate_envelope_payload_consistency(
    envelope: EventEnvelope,
    payload: ImmutableJsonObject,
) -> None:
    ...
~~~

Rules:
1. Compare a field only when it is present in both envelope and payload.
2. Equality is exact after each side has been parsed into the same strongly typed value object; no coercion, trimming, case folding, or default insertion.
3. If one side is absent, do not infer or synthesize it. Event-specific Schema requiredness remains responsible for whether it should have been present.
4. A mismatch raises one stable Domain contract error, with the field represented only by a safe SchemaFieldPath; never include either value in the error.
5. This check is pure and deterministic, so it can run before any repository/UoW write.

### 5.3 Layer ownership and call sequence

1. Strict JSON parser rejects duplicate keys and malformed JSON.
2. Envelope DTO and event-specific payload Schema validate primitive types, field allowlists, requiredness and conditional branches.
3. DTO-to-Domain mapping constructs typed EventEnvelope and immutable payload.
4. Domain consistency validator checks the five duplicated association fields.
5. Application-level association validator checks record existence, same-task/same-attempt binding, authorization ownership, challenge/token state, and event ordering against repositories within the caller's Unit of Work.
6. EventStore persists only after all applicable validations succeed.

The pure equality validator must not query the database. Database-backed association validation must not be duplicated inside JSON Schema custom formats.

### 5.4 Required tests

- For each of the five fields, equal envelope/payload values pass.
- For each field, mismatched values fail.
- For each field, wrong wrapper types fail before comparison; no string coercion.
- Optional absence is preserved; the validator never fills a missing value.
- A schema-required field missing from payload fails Schema validation, not the consistency function.
- Errors reveal only a safe field path and stable code, never the compared values.
- The validator is deterministic and has no I/O.
- Application-level same-task/attempt checks are tested separately with an in-memory repository/UoW.

## 6. Proposed decision matrix

| Topic | Proposed resolution | Status |
|---|---|---|
| InstallationId | Existing dedicated InstallationId(OpaqueId) wrapper; move M2.9.6 table classification from version family to identifier family | Type closed; doc correction pending |
| ReasonCode source | Existing PR01-B ReasonCode enum/REASON_CODE_REGISTRY with exactly 44 explicitly named entries; no parallel list; unknown/unlisted values fail closed | Closed |
| SchemaVersion family | Positive integer SchemaVersion; Event Envelope event_schema_version remains UInt32 | Closed |
| Policy/catalog versions | policy_version and catalog_schema_version are separate concepts | Meaning closed; string grammar pending |
| Template/renderer versions | Immutable owner-scoped identifiers bound to snapshots | Meaning closed; string grammar pending |
| Resolver version | ResourceResolver behavior identifier, exact local allowlist | Meaning closed; string grammar pending |
| Host version | Software release identifier; recommend SemVer only if project release policy confirms it | Grammar pending |
| Envelope/payload equality | Pure Domain validator for five duplicate associations; Application checks DB-backed relationships | Design proposed |

## 7. Acceptance checklist

- [x] Verified InstallationId exists as a distinct OpaqueId wrapper in merged PR01-A.
- [x] Confirmed M2.9.6 table placement is a documentation classification defect, not a missing type.
- [x] Verified the actual merged PR01-B ReasonCode enum and 44-entry registry.
- [x] Established one registry binding and fail-closed behavior; no schema-side independent registry.
- [x] Distinguished SchemaVersion, Event Envelope version, PolicyVersion, TemplateVersion, ResolverVersion, HostVersion, AuthorizationFlowVersion, and CanonicalizationVersion.
- [x] Confirmed policy_version and catalog_schema_version have different semantics.
- [x] Designed pure envelope/payload equality validation and separate application association validation.
- [x] Defined required positive, negative, type-confusion, no-coercion, no-leakage and I/O-free tests.
- [ ] Approve exact lexical grammar and compatibility rules for string version families.
- [ ] Apply the M2.9.6 §4.4 table classification correction in the authoritative design document.
- [ ] Implement the Domain validator and Application association validator only after WP00 E1 gate passes.

## 8. Safety and implementation gate

This document is design-only. It does not modify Domain code, Schema JSON, Registry/Manifest, EventStore, UoW, Host handlers, Extension behavior, Policy Catalog, Renderer, Resolver, or credentials.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. execution_enabled=false; all executors remain disabled. No production credential issuance/consumption, process creation, or external side effect is authorized.
