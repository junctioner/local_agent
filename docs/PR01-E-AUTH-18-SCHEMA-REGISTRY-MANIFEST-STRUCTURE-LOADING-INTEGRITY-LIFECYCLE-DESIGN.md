# PR01-E AUTH-18 — Schema Registry and Manifest Structure, Loading, Integrity, and Lifecycle Design

- Status: design proposal completed; unresolved policy/format choices require owner approval
- Scope: design-only; no Schema JSON, manifest JSON, Registry implementation, dependency lock, package metadata, or runtime behavior changed
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Depends on: M2.10.6 §8; M2.9.6 §§3–4; AUTH-12/13/15/16/17; PR01-D

## 1. Purpose

Define one deterministic, package-local Schema Registry for versioned event schemas. The Registry must make the exact read/write allowlist, schema bytes, manifest integrity, package-resource loading, and startup readiness verifiable.

The design preserves:
- 70 unique event types;
- 70 current write versions (63@v1 + 7@v2);
- 7 additional historical read-only validators;
- 77 unique event_type@version entries total;
- exact-version historical validation without rewriting old events;
- one shared PR01-D RFC 8785/JCS + SHA-256 implementation;
- fail-closed behavior when any registry input is unknown, missing, duplicated, malformed, or corrupt.

This document does not approve AUTH-16's proposed version-identifier grammar. Event schema version values remain the already-established positive UInt32 version numbers and exact event_type/version pairs.

## 2. Authority and existing constraints

1. M2.10.6 §8 defines the Registry responsibilities and package/layer boundary.
2. M2.9.6 defines the persisted event envelope, event schema version behavior, and event validation requirements.
3. AUTH-12 verifies the catalog and exact 70/7/77 version arithmetic.
4. AUTH-13 requires strict primitive validation, duplicate-key rejection, and reuse of PR01-D canonicalization/digest behavior.
5. AUTH-17 defines historical immutability and explicit compatibility semantics.
6. PR01-D provides the established JCS profile `rfc8785/1` and SHA-256 provider.

Where this document proposes additional manifest metadata or startup sequencing, it is a proposal until approved. It must not weaken a requirement above.

## 3. Package and layer boundary

### 3.1 Canonical source layout

Follow M2.10.6's package/layer separation:

```text
host/clea_host/
  contracts/
    events/
      <event_type>.v<version>.schema.json
    manifest.json
  infrastructure/
    schema/
      __init__.py
      registry.py
      manifest.py
      schema_validator.py
```

The exact on-disk event schema naming convention is illustrative. The manifest is authoritative for resource identifiers; callers must not construct filenames from untrusted event_type/version input.

- Schema documents and the manifest are installed package resources under `clea_host.contracts`.
- Registry, manifest parser, and validator adapter are Python implementation modules under `clea_host.infrastructure.schema`.
- Do not create a second schema tree under the older illustrative M2.9.6 path.
- Do not load schema resources from the process working directory, arbitrary filesystem paths, user-writable folders, Extension data, task parameters, or network.
- Do not change the existing Native Messaging Host entry point or Extension behavior as part of this design.

### 3.2 Packaging observation

The current repository tree contains the `host/clea_host` Python package and its `__init__.py`, but the inspected main-branch tree did not show an established Python build/package configuration such as `pyproject.toml`, `setup.py`, `setup.cfg`, or `MANIFEST.in`. Therefore package-resource inclusion cannot be assumed.

Before implementation, the package build mechanism must explicitly include `contracts/**/*.json` in both source and installed distributions, and tests must verify the resources from the installed package. Do not solve this by falling back to the source checkout path or current working directory.

## 4. Registry data model

### 4.1 Registry identity

A registry key is the exact pair:

`(event_type, event_schema_version)`

- `event_type` must be an exact member of the authoritative 70-event catalog.
- `event_schema_version` must be a positive UInt32 and exact version member for that event type.
- No case folding, whitespace trimming, numeric-string coercion, default-to-v1, wildcard, or latest-version fallback.
- The key is unique across all 77 manifest entries.

### 4.2 Minimum manifest entry fields

Preserve the fields required by M2.10.6 and AUTH-12:

| Field | Type | Meaning | Validation |
|---|---|---|---|
| event_type | string | Exact catalog event identifier | Exact 70-event allowlist |
| schema_version | integer | Event schema version | Positive UInt32; reject bool/float/string |
| schema_resource_path | string | Package-relative resource identifier | Safe normalized POSIX relative path; no traversal |
| schema_sha256 | string | SHA-256 of exact schema resource bytes | Exactly 64 lowercase hex |
| read_allowed | boolean | Whether exact version may be read/validated | Strict boolean |
| write_allowed | boolean | Whether exact version may be used for new writes | Strict boolean |

The manifest may add explicit metadata such as `lifecycle`, `introduced_by`, or a stable schema identifier only through an approved contract revision. Avoid redundant fields whose values can disagree with `read_allowed` / `write_allowed`.

### 4.3 Manifest top-level structure — proposal

Proposed logical shape:

```json
{
  "manifest_format_version": 1,
  "canonicalization_version": "rfc8785/1",
  "entries": [
    {
      "event_type": "task.received",
      "schema_version": 1,
      "schema_resource_path": "events/task.received.v1.schema.json",
      "schema_sha256": "<64-lowercase-hex>",
      "read_allowed": true,
      "write_allowed": true
    }
  ],
  "manifest_sha256": "<64-lowercase-hex>"
}
```

This is a structural illustration, not a frozen JSON contract or actual manifest. No schema file is created by AUTH-18.

### 4.4 Manifest digest framing

Avoid self-referential digest construction.

Proposed calculation:
1. Strictly parse the raw manifest bytes, rejecting duplicate keys and invalid JSON.
2. Extract the manifest object and remove only the top-level `manifest_sha256` field.
3. Canonicalize the remaining object using the already-pinned PR01-D `rfc8785/1` canonicalizer.
4. Compute SHA-256 over the resulting canonical UTF-8 bytes.
5. Compare the lowercase hex digest with `manifest_sha256` using the established digest comparison helper.

No second canonicalizer, custom JSON serializer, whitespace-dependent hash, or alternate digest profile is permitted.

The schema digest is different: `schema_sha256` is computed over the exact packaged schema resource bytes, not over a parsed/re-serialized JSON object. This detects byte-level resource substitution and avoids ambiguous reserialization.

The exact field exclusion, encoding, and digest envelope must be frozen in the implementation contract and fixtures before implementation.

## 5. Registry-wide invariants

Registry construction succeeds only if all conditions hold:

1. Exactly 77 entries exist.
2. Exactly 70 distinct event_type values exist.
3. Exactly 77 distinct (event_type, schema_version) keys exist.
4. Exactly 70 entries have `write_allowed=true`.
5. Exactly 77 entries have `read_allowed=true`.
6. Exactly 7 historical entries are read-only (`read_allowed=true`, `write_allowed=false`).
7. Every event_type has exactly one writable version.
8. The writable version for each event_type matches the authoritative current version set: 63@v1 + 7@v2.
9. The seven historical read-only entries are exactly the v1 validators for the seven current-v2 event types.
10. No unknown event type, unsupported version, duplicate pair, duplicate resource path, missing resource, or unreferenced extra entry exists.
11. No resource path escapes the package resource root.
12. Every resource's exact bytes match its declared SHA-256.
13. Every schema parses and is valid under the single selected JSON Schema dialect/validator.
14. All referenced schemas are available before Registry readiness is published.
15. The manifest and schema resources are immutable for the lifetime of a constructed Registry instance.

The current v2 set remains:
- policy.evaluated
- policy.denied
- policy.candidate_eligible
- result.received
- result.normalized
- result.verification_passed
- result.verification_failed

The remaining 63 current write versions are v1. The seven corresponding v1 schemas are read-only historical validators.

## 6. Strict manifest parsing

Manifest parsing is a bootstrap trust boundary. It must not use a permissive JSON parser that silently accepts ambiguous input.

Required behavior:
- UTF-8 only; reject BOM if not explicitly allowed by the frozen byte contract.
- Reject duplicate object keys at every nesting level.
- Reject NaN, Infinity, -Infinity, invalid UTF-8, trailing non-whitespace data, and non-JSON values.
- Reject top-level arrays/scalars; require one object.
- Reject unknown top-level fields and unknown entry fields unless a future manifest format explicitly defines an extension mechanism.
- Reject missing required fields, wrong primitive types, bool-as-int, floats for integer versions, empty strings, and oversized values.
- Enforce byte, nesting, node, entry-count and string bounds before allocating unbounded structures.
- Reject duplicate resource paths and duplicate event_type/version pairs.
- Never include raw manifest contents, schema contents, filesystem paths, or arbitrary parser exception text in public error messages.

The manifest format version is distinct from event schema versions. A future manifest format upgrade must not change the meaning of event_schema_version.

## 7. Package resource loading

### 7.1 Loading API

Use Python package-resource APIs (recommended: `importlib.resources`) rooted at the installed `clea_host.contracts` package.

The implementation should:
- resolve only manifest-declared resource identifiers;
- read exact bytes from the package resource Traversable;
- reject absolute paths, drive prefixes, backslashes if the resource contract is POSIX, empty path segments, `.`, `..`, NUL, and path normalization collisions;
- reject symlink/reparse escape if the selected packaging/runtime mechanism can expose such resources;
- avoid converting resource identifiers into arbitrary OS paths;
- support package resources from the actual installed distribution, not only a source checkout.

### 7.2 No fallback behavior

Forbidden fallback sources:
- current working directory;
- repository root or relative filesystem path;
- user profile or temporary directory;
- Extension-supplied schema;
- task parameters or payload-provided schema;
- environment-variable-selected schema directory;
- network, URL, package download at runtime;
- alternate “legacy” schema directory.

If a package resource is unavailable, Registry initialization fails. It must not search another location.

## 8. Startup integrity and readiness lifecycle

### 8.1 Proposed startup sequence

1. Import the fixed Registry package/module; do not perform network or user-controlled path discovery.
2. Read the package-local manifest bytes.
3. Strictly parse the manifest and enforce format/size/primitive constraints.
4. Verify the manifest digest using PR01-D JCS/SHA-256 framing.
5. Validate global registry invariants against the compiled authoritative catalog/version expectations.
6. Resolve every manifest-declared schema resource from package resources.
7. Verify exact resource bytes against each declared schema_sha256.
8. Parse each schema strictly; reject duplicate keys and invalid JSON.
9. Validate each schema document against the selected meta-schema/dialect.
10. Compile/create validator instances using the one pinned validator implementation.
11. Run internal registry consistency checks and required known-answer fixtures.
12. Freeze the completed maps and validator references into an immutable Registry snapshot.
13. Publish Registry readiness atomically only after every preceding step succeeds.

Do not publish a partially populated Registry. Do not enable audit, authorization, task-state, result or evidence writes before readiness.

### 8.2 Failure behavior

Any failure in steps 2–11:
- prevents Registry readiness;
- prevents dependent contract writes and reads that require the Registry;
- emits a stable, redacted internal diagnostic code and safe context (for example, manifest digest mismatch or schema resource unavailable);
- does not expose raw payload/schema/manifest contents or secrets;
- does not fall back to a prior cached registry, older manifest, network resource, or alternate schema tree.

Whether unrelated Host health/status endpoints may remain available is a Host-level policy decision; AUTH-18 does not authorize partial audit/authorization operation.

### 8.3 Runtime reload

No hot reload is proposed for PR01-E.

- Registry snapshot is immutable for the process lifetime.
- Schema/manifest updates arrive only as a new reviewed package release.
- No watcher, filesystem polling, network refresh, admin endpoint, or Extension message may mutate the Registry.
- A new package release repeats the complete startup integrity sequence.

This avoids time-of-check/time-of-use ambiguity between validation and later persistence.

## 9. Read and write resolution API

The Registry should expose a narrow interface, not its internal dictionaries or arbitrary resource loader.

Conceptual operations:

| Operation | Input | Output | Rule |
|---|---|---|---|
| resolve_for_read | event_type, event_schema_version | exact compiled validator or stable ContractError | Only exact read_allowed pair |
| resolve_for_write | event_type | exact current writable version + validator or stable ContractError | Exactly one write_allowed entry |
| list_supported_versions | event_type | immutable supported version metadata | No mutable internal objects |
| registry_identity | — | immutable manifest digest/profile and registry build identity | No raw schema content |

Constraints:
- A read request must specify both event_type and event_schema_version. No implicit current version.
- A write request may select the unique current write version for a known event_type; caller cannot override it with a historical version.
- A caller cannot pass a schema path, schema document, validator class, or custom format checker.
- The Registry performs structural/schema validation only. Domain state transitions, cross-event relationships, transaction ordering, authorization and policy decisions remain outside the Registry.
- Validation errors map to stable ContractError codes and safe SchemaFieldPath values; never echo rejected values.

## 10. Validator dialect and dependency selection

M2.10.6 requires JSON Schema Draft 2020-12 or an approved equivalent strict implementation and one validator implementation shared by all modules.

AUTH-18 recommends:
- select one implementation supporting Draft 2020-12;
- pin the exact direct and transitive dependency artifacts with hashes in the PR01-E dependency lock;
- validate every schema against the Draft 2020-12 meta-schema at Registry startup or in the build/CI gate plus startup integrity gate, as explicitly decided;
- register custom format checks for the approved primitive types using existing Domain Value Objects where practical;
- avoid remote `$ref`, remote meta-schema retrieval, dynamic code execution, and arbitrary custom vocabulary;
- set explicit validator format policy; do not assume that declaring `format` automatically performs validation;
- do not create separate validators in EventStore, Authorization, Result, or Evidence modules.

The exact package/version and hash lock are intentionally not selected here. They require a separate dependency/security review and CI compatibility check when implementation is permitted. Do not guess a pin or add a new dependency in this design-only step.

## 11. Schema validation and Domain boundary

Schema validation should enforce:
- object shape and required fields;
- exact field names and allowed additionalProperties policy;
- primitive JSON types and numeric bounds;
- array/string/byte/nesting bounds;
- enumerated wire values where fixed;
- stable identifier/digest/timestamp formats;
- event-specific required/optional payload field structure.

Domain/Application validation remains responsible for:
- state-machine legality and allowed transitions;
- equality of duplicated envelope/payload associations;
- ownership and existence of referenced Task/Request/Attempt/Challenge/Token objects;
- transaction group membership and ordinal ordering;
- cross-event temporal and causality constraints;
- policy authorization and resource identity revalidation;
- whether an event is factually justified by trusted evidence.

A schema-valid event is structurally valid only; it is not proof that the event occurred or that an operation was authorized.

## 12. Deterministic ordering and identity

- Manifest entries have a deterministic order by event_type bytewise ASCII order, then numeric schema_version ascending.
- Registry lookup must not depend on manifest entry order.
- Manifest digest is computed over the exact canonicalized manifest body defined in §4.4.
- Registry identity should include the manifest digest and canonicalization profile, not an unstable process address or Python hash().
- Schema resource digest is over exact packaged bytes.
- No schema resource path may be reused for two distinct event_type/version keys.
- Once a released manifest binds a version key to schema bytes, those bytes are immutable. A semantic or structural change requires a new version key and updated allowlist; it must not repoint an existing key.

## 13. Error model and observability

Recommended stable error categories:
- MANIFEST_UNAVAILABLE
- MANIFEST_INVALID_ENCODING
- MANIFEST_INVALID_JSON
- MANIFEST_DUPLICATE_KEY
- MANIFEST_FORMAT_UNSUPPORTED
- MANIFEST_DIGEST_MISMATCH
- MANIFEST_ENTRY_INVALID
- MANIFEST_DUPLICATE_VERSION
- MANIFEST_CATALOG_MISMATCH
- SCHEMA_RESOURCE_UNAVAILABLE
- SCHEMA_RESOURCE_PATH_INVALID
- SCHEMA_DIGEST_MISMATCH
- SCHEMA_INVALID_JSON
- SCHEMA_META_VALIDATION_FAILED
- SCHEMA_VALIDATOR_UNAVAILABLE
- SCHEMA_VERSION_NOT_READABLE
- SCHEMA_VERSION_NOT_WRITABLE
- REGISTRY_NOT_READY

These are proposed Registry error identifiers, not additions to the merged Domain ReasonCode registry. Do not add them as ReasonCodes without a separate approved catalog/type change.

Diagnostics may include stable event_type/version identifiers and a safe resource key. They must not include payload values, raw schema text, full host filesystem paths, credentials, or arbitrary exception messages.

## 14. Test and verification matrix

### Manifest parsing
- duplicate key at top-level and nested entry rejected;
- invalid UTF-8, BOM policy, trailing data, NaN/Infinity rejected;
- wrong root type, unknown field, missing field, bool-as-int, float/string version rejected;
- entry/resource path size and count bounds enforced;
- duplicate key pair and duplicate resource path rejected;
- unsupported manifest format rejected.

### Registry arithmetic and catalog
- exactly 70 unique event types and 77 unique pairs;
- exactly 70 write_allowed entries and 77 read_allowed entries;
- exactly one write version per event_type;
- exactly 63 current v1 + 7 current v2;
- exactly 7 additional historical read-only v1 validators;
- exact 7 current-v2 names match authoritative catalog;
- unknown event_type/version and any extra/missing catalog entry rejected.

### Integrity and loading
- altered manifest byte/body/digest rejected;
- altered schema bytes/digest rejected;
- missing package resource rejected;
- resource path traversal, absolute path, drive prefix, backslash and normalization collision rejected;
- no CWD, environment, network, Extension, task-parameter or legacy-path fallback;
- package resource loading succeeds from installed distribution in a different working directory;
- manifest and schemas are immutable within a Registry instance.

### Validator
- every schema parses and validates against chosen Draft 2020-12 meta-schema;
- custom formats reject malformed IDs, digests, timestamps and schema field paths;
- schema validation errors map to stable redacted ContractError;
- schema validation does not execute remote references or arbitrary code;
- all Host modules use the same validator adapter and dependency pin.

### Lifecycle and fail-closed behavior
- inject failure at every startup phase and assert Registry never becomes ready;
- assert no dependent write can occur before readiness;
- assert partial validator map is never published;
- assert no hot reload or fallback occurs;
- assert a new package release constructs a fresh Registry and re-verifies every digest.

### API behavior
- read requires exact pair;
- historical read-only version is rejected for writes;
- write selects only unique current version;
- caller cannot inject custom schema or validator;
- unknown version returns stable error without echoing payload.

## 15. Open decisions and recommendations

| ID | Decision | Recommendation | Status |
|---|---|---|---|
| D18-01 | Freeze manifest top-level field names and format version | Adopt the illustrative envelope after the AUTH-16/17 decisions approved on 2026-12-11 and the schema contract review | Approved by owner (2026-12-11) |
| D18-02 | Manifest digest framing | JCS `rfc8785/1` over manifest object excluding only `manifest_sha256`; raw schema bytes SHA-256 | Approved by owner (2026-12-11) |
| D18-03 | Exact schema resource filename convention | Manifest path authoritative; deterministic filename convention optional | Approved by owner (2026-12-11) |
| D18-04 | Registry startup readiness scope | All dependent audit/authorization/task/result/evidence writes blocked until complete Registry ready; unrelated Host health/status diagnostics may remain available | Approved by owner (2026-12-11) |
| D18-05 | Runtime reload | No hot reload; immutable process-lifetime snapshot | Approved by owner (2026-12-11) |
| D18-06 | Validator package and exact pin | One Draft 2020-12 implementation; exact pin + hashes selected in implementation dependency review | Approved principle; exact package/pin/hash deferred to dependency review |
| D18-07 | Meta-schema validation timing | CI/build validation plus startup integrity; startup must not fetch meta-schema remotely | Approved by owner (2026-12-11) |
| D18-08 | Resource packaging | Explicit package-data inclusion and installed-distribution test; use `importlib.resources`; no CWD fallback | Approved requirement; packaging mechanism/details remain for implementation review |
| D18-09 | Error identifiers | Stable Registry ContractError identifiers; not Domain ReasonCodes by default | Approved by owner (2026-12-11) |
| D18-10 | Manifest compatibility/upgrade policy | Manifest format version separate from event schema versions; no implicit fallback | Approved by owner (2026-12-11) |

## 16. Acceptance checklist

- [x] Preserved exact event registry arithmetic and current-vs-historical write policy.
- [x] Defined package/layer boundary and one canonical schema resource tree.
- [x] Identified missing/uncertain package-data configuration as an implementation risk.
- [x] Defined minimum manifest fields and proposed top-level envelope.
- [x] Defined non-self-referential manifest digest and exact-byte schema digest.
- [x] Defined duplicate-key, primitive, path, size and format validation.
- [x] Defined package-only resource loading and forbidden fallbacks.
- [x] Defined startup integrity sequence, atomic readiness and fail-closed behavior.
- [x] Defined immutable Registry lifecycle and no hot reload.
- [x] Defined exact read and current-write resolution semantics.
- [x] Defined one validator implementation and deferred exact dependency pin.
- [x] Defined Schema vs Domain/Application validation boundary.
- [x] Defined stable errors, redaction and comprehensive tests.
- [x] Obtain owner approval for manifest envelope/digest framing and lifecycle recommendations (2026-12-11).
- [x] Resolve AUTH-16 version grammar and AUTH-17 decisions D17-01 through D17-06 by owner approval (2026-12-11).
- [ ] Apply the approved positive-integer SchemaVersion decision to the authoritative WP06 contract and related DTO/persistence design.
- [ ] Confirm package-data inclusion/build configuration and installed-distribution behavior before implementation.
- [ ] Select and hash-pin the Draft 2020-12 validator dependency.
- [ ] Begin code/schema/manifest implementation only after WP00 E1 Windows 11 + Python 3.12 local acceptance passes.

## 17. Safety and implementation gate

Design-only. No Schema JSON, manifest JSON, Registry module, validator dependency, package metadata, database migration, Host behavior, Extension behavior, or Executor behavior was changed. No network schema loading, runtime hot reload, automatic migration, process execution, production credential issuance/consumption, or Executor activation is authorized.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. `execution_enabled=false`; all executors remain disabled.
