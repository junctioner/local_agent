# PR01-E-AUTH-16 — Version Identifier Grammar and Compatibility Design

**Status:** Owner-approved design baseline (2026-12-11); authoritative-document synchronization remains pending  
**Scope:** Design-only. No code, JSON Schema, package manifest, or authoritative main-branch document changed.

## 1. Objective and source authority

AUTH-16 turns AUTH-15's recommended mixed typed version system into a concrete proposal for syntax, identity, publication, compatibility, and tests.

Authority:
- M2.10.6 §§4.4, 8: SchemaVersion is a positive integer; ContractVersion is a controlled string; schema/manifest lookup is local and fail-closed.
- M2.10.10 WP05 §§4, 7: `policy_version` is policy-rule semantics; `catalog_schema_version` is Catalog file structure; ResourceIdentity records `resolver_version`.
- M2.10.11 WP06 §§6, 6.5, 9.1: renderer/template/schema/locale versions are bound into immutable snapshots; published templates are immutable; unsupported assets fail closed.
- PR01-D: `canonicalization_version=rfc8785/1` is already established.
- AUTH-15: typed version families are distinct and must not be collapsed.

This document proposes formats for review. It does not claim that any new grammar is already normative.

## 2. Version type taxonomy

| Type / field | Proposed serialized form | Owner and meaning | Comparison |
|---|---|---|---|
| EventSchemaVersion / `event_schema_version` | Positive JSON integer, UInt32-bounded | Schema Registry; exact event_type/version pair | Numeric only for supported version lookup |
| SchemaVersion / `schema_version`, `risk_notice_schema_version`, `confirmation_view_schema_version`, `catalog_schema_version` | Positive JSON integer | Schema/resource structure | Numeric only within the same schema family |
| PolicyVersion / `policy_version` | `policy/<N>` | Host Policy Catalog semantic rule set | Exact identity; no implicit ordering |
| TemplateVersion / `template_version` | `template/<template-key>/<N>` | One immutable renderer template asset | Exact identity within the same template-key |
| RendererVersion / `renderer_version` | `renderer/<N>` | Renderer implementation/behavior contract | Exact identity |
| ResolverVersion / `resolver_version` | `resolver/<N>` | Resource resolver behavior contract | Exact identity |
| AuthorizationFlowVersion / `authorization_flow_version` | `authorization-flow/<N>` | Authorization state-machine semantics | Exact identity |
| CanonicalizationVersion / `canonicalization_version` | `rfc8785/1` (existing profile form) | Canonicalization algorithm/profile | Exact identity |
| HostVersion / `host_version` | SemVer 2.0.0, without a leading `v` | Packaged Host release | SemVer precedence, but compatibility still declared separately |

Here `N` is a positive base-10 integer without leading zeroes. It is a revision identifier, not an automatically inferred compatibility promise.

## 3. Proposed lexical grammar

### 3.1 Namespaced immutable identifiers

For PolicyVersion, TemplateVersion, RendererVersion, ResolverVersion and AuthorizationFlowVersion:

~~~text
PolicyVersion             = "policy/" PositiveRevision
TemplateVersion           = "template/" TemplateKey "/" PositiveRevision
RendererVersion           = "renderer/" PositiveRevision
ResolverVersion           = "resolver/" PositiveRevision
AuthorizationFlowVersion  = "authorization-flow/" PositiveRevision

PositiveRevision = [1-9][0-9]{0,8}
TemplateKey      = [a-z][a-z0-9-]{0,47}
~~~

Additional constraints:
- ASCII only; case-sensitive; no whitespace, percent-encoding, Unicode normalization, query, fragment, or path traversal segments.
- Maximum serialized length 96 ASCII bytes.
- The namespace is fixed by the Value Object type; e.g. PolicyVersion rejects `resolver/1`.
- TemplateKey is a stable asset identity (e.g. `risk-notice`, `confirmation-view`), not a display label.
- Revision numbers are never reused. A published identifier is immutable forever.
- A new identifier must be explicitly registered in a package-local manifest/catalog. Syntactic validity alone does not mean the identifier is supported.

### 3.2 HostVersion

Proposed strict SemVer 2.0.0:
- `MAJOR.MINOR.PATCH`, each numeric core component is non-negative and has no leading zero except literal `0`.
- Optional prerelease follows SemVer 2.0.0; build metadata may be omitted from the identity to avoid two package builds comparing as the same release, or retained only as a separate build provenance field.
- No leading `v`.
- Release channel policy (stable vs prerelease) is enforced by the local package/update channel, not by string parsing alone.

**Recommendation:** initially accept stable `MAJOR.MINOR.PATCH` only for production HostVersion; prerelease builds remain development artifacts and are not accepted by production bootstrap. This is a proposed release policy, not an existing gate.

### 3.3 SchemaVersion and EventSchemaVersion

- SchemaVersion: JSON integer, 1 through the implementation's declared positive-integer bound (M2.10.6 does not currently declare a separate maximum; use UInt32 only if the owner explicitly aligns the type).
- Event Envelope `event_schema_version`: UInt32 and positive; lookup key is the exact pair `(event_type, event_schema_version)`.
- They are not interchangeable merely because both are numeric.
- A schema payload field named `schema_version` identifies the referenced snapshot/resource schema, not the Event Envelope schema version.

### 3.4 CanonicalizationVersion

Keep the existing `rfc8785/1` exact identifier. Do not rewrite it as SemVer or SchemaVersion. A future canonicalization profile requires a new identifier and test vectors; old digests retain the profile under which they were created.

## 4. Important source conflict: WP06 schema_version type

M2.10.6 §4.4 defines SchemaVersion as a positive integer. However, M2.10.11 WP06 §6.1 currently annotates `RenderRequest.schema_version: str`, while WP06 §6.5 persists the same concept as `schema_version` without fixing its storage type.

This is a real contract inconsistency. Proposed resolution:
1. `RenderRequest.schema_version` must use the shared SchemaVersion Value Object (serialized as a JSON integer).
2. Snapshot persistence and the event payload fields `risk_notice_schema_version` / `confirmation_view_schema_version` use the same positive-integer representation.
3. The renderer/template version identifiers remain strings under their own typed Value Objects.
4. Update WP06 type annotation and related DTO/DB serialization design before PR01-E schema freeze.

Do not silently accept both integer and string representations. If any deployed historical record already contains strings, that would require an explicit migration/read-compatibility decision; no such deployment is assumed here.

## 5. Compatibility and evolution policy

### 5.1 Immutable identity, mutable support policy

Version identifiers and assets are immutable. The local manifest may add a new supported identifier or retire an identifier from new writes, but must never repoint an existing identifier to different bytes or semantics.

Each manifest entry should bind:
- typed version identifier;
- asset identity/key;
- content digest;
- owner/component;
- supported lifecycle status (current-write/current-render/read-only/retired);
- explicit compatibility declaration;
- optional minimum/maximum HostVersion range only where the owner defines a tested range.

### 5.2 PolicyVersion

- Any change to action allowlists, parameter schemas, risk mapping, confirmation mapping, limits, or prohibitions increments PolicyVersion.
- Any change to Catalog file structure increments catalog_schema_version independently.
- A PolicyVersion is never reused for different policy content.
- A digest mismatch or unknown PolicyVersion fails closed; do not fall back to a previous Catalog.
- Do not infer that PolicyVersion 3 is backward compatible with PolicyVersion 2. Compatibility is an explicit relation recorded in the catalog manifest and verified by tests.

### 5.3 TemplateVersion / RendererVersion / SchemaVersion

- Published template bytes and meaning are immutable.
- Text, field order, visible field set, or display semantics change => new TemplateVersion.
- Renderer behavior/normalization change => new RendererVersion.
- Snapshot schema structure change => new SchemaVersion.
- A snapshot records all three exact identifiers plus locale and digest.
- Historical snapshots are validated/rendered only by an explicitly retained compatible renderer/schema/template combination. If the exact asset is unavailable or digest mismatches, fail closed; never silently render an old snapshot using the current template.
- A locale content change either creates a new locale-specific asset digest/version or is captured in the immutable snapshot digest. The manifest must make the selected policy explicit.

### 5.4 ResolverVersion

- Any change to path normalization, volume/file identity resolution, reparse-point policy, hard-link policy, root handling, or resource classification increments ResolverVersion.
- Resource identity records the resolver version used.
- Revalidation under a different ResolverVersion is not presumed equivalent. An explicit compatibility declaration and a fresh identity check are required.
- Unknown resolver version or unavailable resolver implementation fails closed; no fallback to a weaker resolver.

### 5.5 AuthorizationFlowVersion

- Any change to state transitions, challenge lifecycle, stage mapping, confirmation semantics, token lifecycle, replay classification, or restart recovery increments AuthorizationFlowVersion.
- Outstanding requests/challenges/tokens must be handled by an explicit migration/terminalization policy; never reinterpret an old challenge under a new flow version.
- Existing approved mappings for `cancel_stage` and `replay_type` remain unchanged unless a separately reviewed contract revision is approved.
- Host restart/recovery follows the current authorization design's explicit terminalization rules.

### 5.6 HostVersion

- HostVersion identifies a software release; it is not a compatibility promise.
- Compatibility is expressed as explicit package/manifest constraints and tested against supported data/schema versions.
- A patch release must not silently change policy, template, resolver, or authorization semantics without incrementing the corresponding semantic version identifier.
- Host downgrade is not assumed safe. Persistent data written by a newer Host may be unreadable by an older Host; unsupported downgrade fails closed.

### 5.7 Event schema compatibility

- Event schema version remains per-event, not a global project release.
- Current write version is unique for each event_type.
- Historical read validators remain explicitly read-only.
- A new version does not mutate old event bytes or reinterpret old digests.
- Unknown event_type/version, unsupported historical version, manifest digest mismatch, or missing schema resource fails closed.
- The 70 current write versions + 7 historical read-only validators = 77 registry entries remains unchanged by this proposal.

## 6. Registry and package manifest representation

Proposed package-local manifest fields (illustrative contract, not a frozen JSON schema):

~~~json
{
  "version_id": "template/risk-notice/2",
  "version_kind": "template",
  "asset_key": "risk-notice",
  "content_digest": "sha256:<64-lowercase-hex>",
  "lifecycle": "current",
  "compatibility": {
    "host_versions": ["1.2.0", "1.2.1"],
    "schema_versions": [1, 2]
  }
}
~~~

Rules:
- This is a conceptual example; the final manifest format must follow PR01-E's single Registry/Manifest design and PR01-D JCS digest rules.
- Never store a compatibility claim that has not been tested.
- Avoid duplicating the same compatibility data across multiple manifests; one authoritative owner manifest supplies it.
- All resources load only from the installed Python package; no network or user-writable path.
- A manifest digest covers canonicalized manifest content; every referenced asset digest is verified at startup.

## 7. Value Object and test contract

Each string family gets a dedicated immutable Value Object with:
- strict parser and serializer;
- exact namespace/type enforcement;
- bounded ASCII length;
- equality by exact serialized identifier;
- no implicit ordering operators except HostVersion SemVer precedence and numeric SchemaVersion comparison;
- no coercion from arbitrary strings after construction.

Required tests:
1. Valid boundary examples and invalid namespace/type combinations for each type.
2. Reject leading zeroes, empty/zero revision, extra path segments, uppercase namespace, whitespace, non-ASCII, percent encoding, query/fragment and overlong strings.
3. HostVersion SemVer core/prerelease boundary tests; reject leading v and invalid leading zeroes.
4. SchemaVersion rejects bool, float, string, zero, negative and out-of-bound values.
5. Exact identity lookup: syntactically valid but unregistered version fails closed.
6. Immutable manifest: same version ID with changed bytes/digest is rejected.
7. Template/renderer/schema compatibility matrix tests; unsupported combinations fail closed.
8. Resolver version mismatch forces explicit revalidation; no weaker fallback.
9. AuthorizationFlowVersion mismatch never reinterprets existing challenge/token state.
10. Host downgrade and unsupported persistent data tests fail closed.
11. Event schema current-write vs historical-read permissions remain exactly 70/7/77.
12. Canonicalization profile change has independent cross-language vectors; existing rfc8785/1 digest fixtures remain stable.
13. Snapshot round-trip confirms schema_version remains integer and template_version remains a typed string.
14. No sensitive data or asset content is exposed in version-validation errors.

## 8. Decision register

| Decision | Recommendation | Status |
|---|---|---|
| Mixed typed version families | Adopt AUTH-15 option C | Approved by owner (2026-12-11) |
| Namespaced immutable IDs for policy/template/renderer/resolver/authorization flow | Adopt grammar in §3.1 | Approved by owner (2026-12-11) |
| HostVersion | Strict SemVer 2.0.0; production accepts stable releases only | Approved by owner (2026-12-11) |
| SchemaVersion | Positive integer; resolve WP06 `str` annotation conflict in favor of M2.10.6; update WP06 contract and reject dual-type/coercion | Approved by owner (2026-12-11) |
| Template identity | `template/<template-key>/<revision>` | Approved by owner (2026-12-11) |
| Compatibility | Exact immutable manifest binding; no implicit cross-version compatibility or fallback | Approved by owner (2026-12-11) |
| Existing `rfc8785/1` | Preserve unchanged | Existing contract; no new approval required |

## 9. Acceptance checklist

- [x] Enumerated all version families and separated semantic, schema, software, renderer, resolver, authorization-flow and canonicalization versions.
- [x] Defined candidate lexical grammars and comparison semantics.
- [x] Defined immutable publication and compatibility rules per owner.
- [x] Defined fail-closed behavior for unknown identifiers, digest mismatch, unsupported combinations and downgrade.
- [x] Identified WP06 RenderRequest.schema_version string vs shared positive-integer SchemaVersion conflict.
- [x] Preserved existing event schema version arithmetic and rfc8785/1.
- [x] Defined Value Object and compatibility test matrix.
- [x] Obtain explicit owner approval for the proposed grammar and compatibility policy (2026-12-11).
- [ ] Synchronize the approved grammar and SchemaVersion resolution into M2.10.6/M2.10.10/M2.10.11 and PR01-A design notes; approval is complete, document synchronization remains pending.
- [ ] Implement typed Value Objects and manifest integration only after WP00 E1 gate passes.

## 10. Safety and implementation gate

This is design-only. No code, JSON Schema, package manifest, Host/Extension behavior, database migration, policy enablement, credential flow, or executor capability is changed.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. `execution_enabled=false`; all executors remain disabled. No process creation, production credential issuance/consumption, or external side effect is authorized.
