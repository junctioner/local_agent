# PR01-E AUTH-17 — Version Compatibility Matrix and Historical Data Migration Design

- Status: owner-approved design decisions (2026-12-11); authoritative-document synchronization remains pending
- Scope: design-only; no runtime code, schema, manifest, database migration, or main-branch document changed
- Branch: design/wp01-pr01-e-auth-08-authorization-schema-closure
- Depends on: AUTH-13/14/15/16, M2.9.6, M2.10.1, M2.10.10, M2.10.11, M2.10.12

## 1. Purpose and invariants

This document defines how versioned contracts and persisted records coexist across Host upgrades, schema evolution, policy changes, renderer changes, resolver changes, authorization-flow changes, and canonicalization changes.

Primary invariant: a version identifies the exact contract or behavior that created an artifact. A newer version does not silently reinterpret, rewrite, or claim compatibility with an older artifact.

AUTH-16's typed version families and exact lexical grammar were explicitly approved by the owner on 2026-12-11. AUTH-17 applies those approved identifiers as compatibility dimensions.

## 2. Authority

| Source | Authority | Treatment |
|---|---|---|
| M2.7.3 §§5.2–5.2.1 | Event names, semantics, ownership, associations, idempotency | Sole event catalog authority |
| M2.9.6 §§3–4 | Event schema versions, 70/7/77 arithmetic, immutable event history, validation and digest rules | Normative for event compatibility |
| M2.10.1 | Result v2 and execution.start_failed@1 | Normative for current event versions |
| M2.10.10 §§4, 5, 8 | policy_version vs catalog_schema_version; Settings snapshots; ResourceIdentity/resolver_version; digest binding/revalidation | Normative for policy/resource semantics |
| M2.10.11 §§6, 6.5, 9, 12 | Renderer/template/schema/locale snapshots; immutable snapshots; challenge/token restart behavior | Normative for authorization snapshots/lifecycle |
| M2.10.12 | Result/Evidence provenance, historical result validators, legacy result read-only boundary | Normative for Result/Evidence behavior |
| PR01-D | JCS profile and existing rfc8785/1 identity | Preserve existing digest profile |
| AUTH-16 | Typed version grammar and compatibility policy | Owner-approved on 2026-12-11; AUTH-17 applies the approved contract |

If a general compatibility proposal conflicts with an explicit source rule, the source rule wins until an owner-approved revision changes it.

## 3. Version dimensions and matrix

These dimensions are independent. Equality in one dimension does not imply equality or compatibility in another.

| Dimension | Identifies | Compatibility key | Established behavior | Proposed policy |
|---|---|---|---|---|
| EventSchemaVersion | One event payload contract | Exact event_type + event_schema_version | Current write version unique per event type; retained historical versions read-only; unknown pair fails closed | No automatic payload upgrade or rewrite |
| SchemaVersion | Resource/snapshot schema structure | Schema family + exact version | M2.10.6 says positive integer; WP06 RenderRequest annotation says str | Resolve to positive integer only, after approval and WP06 correction |
| TemplateVersion | Immutable template asset/display semantics | Exact asset key + version + digest | Published templates immutable; text/field/order changes require version change | Historical snapshot uses only exact retained asset |
| RendererVersion | Renderer implementation/behavior | Exact renderer version + declared asset compatibility | Snapshot records renderer_version; unsupported renderer fails closed | No implicit renderer substitution |
| Locale | Localized presentation content | Exact locale + snapshot digest | Snapshot binds locale and digest | Locale update cannot alter persisted snapshot |
| PolicyVersion | Policy rule semantics | Exact policy version + policy digest | Rule/allowlist/parameter/risk/limit changes increment policy_version | No assumed compatibility between adjacent versions |
| CatalogSchemaVersion | Policy Catalog structure | Catalog schema family + version | Distinct from policy_version | Structural change does not imply semantic equivalence |
| ResolverVersion | Resource identity resolution behavior | Exact resolver version + fresh resource identity | Resource summary records resolver_version; resource identity revalidated before commit | Cross-version use requires explicit tested compatibility and fresh resolution |
| AuthorizationFlowVersion | Authorization state-machine semantics | Exact flow version + request/challenge/token state | Flow version bound into authorization digest design; restart terminalizes outstanding workflow state | Never reinterpret old live challenge/token under new flow |
| CanonicalizationVersion | Canonical JSON/digest profile | Exact canonicalization profile | rfc8785/1 is established | Preserve historical digest interpretation |
| HostVersion | Packaged Host release | Exact release + explicit support declaration | host.session_started records host_version | HostVersion alone is not a compatibility promise |

### 3.1 Compatibility relation vocabulary

A registry/migration plan must distinguish:
- same: exact version identity and content digest;
- read-compatible: a named reader safely interprets the historical artifact without changing its meaning;
- write-current: the sole currently permitted write version;
- read-only: accepted for historical validation/query, prohibited for new writes;
- migratable: a separately specified deterministic migration with preconditions, verification and abort behavior;
- unsupported: no safe interpretation or migration; fail closed.

A numerically higher version does not establish compatibility.

## 4. Event Schema compatibility: 70 / 7 / 77

### 4.1 Fixed registry arithmetic

| Registry set | Count | Permission |
|---|---:|---|
| Current v1 write versions | 63 | Write + read |
| Current v2 write versions | 7 | Write + read |
| Historical v1 validators for upgraded event types | 7 | Read only |
| Total event_type@version entries | 77 | As above |
| Unique event types | 70 | Exactly one current write version each |

The seven current v2 event types are:
- policy.evaluated
- policy.denied
- policy.candidate_eligible
- result.received
- result.normalized
- result.verification_passed
- result.verification_failed

The seven historical read-only entries are the corresponding three policy v1 validators and four result v1 validators. The other 63 event types have current v1 write validators. execution.start_failed@1 is included in the 70-event catalog.

This is not “70 v1 plus 7 v2”. It is 70 current write versions plus 7 historical read-only versions.

### 4.2 Read/write decision table

| Stored event | Validate | New write | Rewrite to current schema |
|---|---|---|---|
| Known current version | Exact validator | Yes, if unique current write version | No |
| Known historical read-only version | Exact historical validator | No | No |
| Unknown event_type | Reject | No | No |
| Known event_type, unknown version | Reject | No | No |
| Missing/corrupt schema resource or digest mismatch | Reject and fail closed | No | No |
| Extra field, missing field or invalid primitive | Reject | No | No |

Validation proves schema conformance, not truth of the event or source.

### 4.3 Historical event immutability

- Persisted event bytes, event_schema_version, canonical payload, event hash, transaction association and chain position are immutable.
- A new validator does not change the validator under which an old event was written.
- Historical event payloads are never upgraded in place.
- Projections may be rebuilt from validated events under separately versioned projection logic; rebuilding must not rewrite authoritative events.
- Additional derived information requires a separately designed derived artifact; it must not be inserted into an old event payload.
- This design authorizes no new migration event type.

## 5. Snapshot, schema, template, renderer and locale compatibility

### 5.1 Immutable snapshot identity

A RiskNoticeSnapshot or ConfirmationView is interpreted using the exact tuple recorded at creation:

(snapshot_id, schema_version, template_version, renderer_version, locale, canonical_json, digest)

Stored bytes and digest are immutable. A current renderer must not silently replace the template, locale, schema or renderer that produced a historical snapshot.

### 5.2 Compatibility matrix

| Stored snapshot condition | Decision |
|---|---|
| Exact schema, template, renderer, locale and digest all available and verified | Validate/read under exact tuple |
| Schema version unavailable | Fail closed; no coercion or guessing |
| Template version unavailable | Fail closed; no current-template substitution |
| Renderer version unavailable | Fail closed; no current-renderer substitution |
| Locale unavailable or locale asset digest differs | Fail closed; no silent locale fallback |
| Snapshot bytes altered or digest mismatch | Integrity failure; do not display as trusted snapshot |
| Exact historical tuple retained but no longer allowed for new snapshots | Historical read/verification only |

WP06 requires snapshot persistence before Extension presentation. Only after a validated presentation report may the corresponding prompted event be committed. Version upgrades do not change this ordering.

### 5.3 SchemaVersion type conflict

M2.10.6 §4.4 defines SchemaVersion as a positive integer. WP06 §6.1 annotates RenderRequest.schema_version as str. These cannot both be authoritative for the same serialized field.

AUTH-16 proposes positive integer SchemaVersion and no dual-type acceptance. AUTH-17 recommends:
- do not accept both JSON integer and JSON string;
- do not silently coerce strings to integers;
- correct WP06 annotation and DTO/persistence contract only after explicit approval;
- if persisted string values are discovered, stop and design a dedicated migration/read-compatibility policy first.

event_schema_version remains a distinct UInt32-bounded event envelope field; it is not interchangeable with snapshot schema_version.

## 6. Policy and Catalog compatibility

policy_version and catalog_schema_version describe different things:
- policy_version identifies policy rule semantics;
- catalog_schema_version identifies Catalog file structure.

| Change | Version action | Historical interpretation |
|---|---|---|
| Change allowlist, action rules, parameter constraints, risk mapping, limits or prohibitions | Increment policy_version and Catalog digest | Old evaluation remains bound to original policy version/digest |
| Change Catalog serialization/field structure only | Increment catalog_schema_version | Does not imply policy semantic equivalence |
| Both structure and semantics change | Increment both | Explicit compatibility declaration required |
| Catalog digest mismatch, unsupported structure or unknown policy version | Fail closed | No fallback to previous Catalog |
| Settings snapshot/revision/digest changes during evaluation | Discard stale evaluation and reload/re-evaluate | Do not submit stale result |

No event's policy_version may be reinterpreted using a later Catalog. A higher policy version does not make an earlier authorization or confirmation valid.

## 7. Resolver compatibility and resource identity

Resource identity is not a path string. Resolver behavior is part of the security meaning of that identity. Changes to path normalization, volume/file identity, root containment, reparse-point/hard-link behavior, resource classification or missing/inaccessible resource handling change resolver semantics.

| Situation | Required behavior |
|---|---|
| Same ResolverVersion and current identity revalidates | Continue only if all other bindings remain current |
| Resource object/file identity changed | Invalidate resource digest and policy binding; deny/re-evaluate |
| ResolverVersion changed | Do not assume equivalence; perform fresh resolution and apply an explicit reviewed rule |
| Old resolver implementation unavailable | Cannot claim successful revalidation; fail closed |
| Root, Settings, Catalog or effective parameters changed | Discard stale evaluation and recompute bindings |
| Resource cannot be verified | Omit unavailable digests as specified; deny rather than invent placeholder digests |

A resolver upgrade must not relabel an old resource_digest with a new resolver_version. A new identity requires a fresh resolver observation.

## 8. AuthorizationFlow compatibility

AuthorizationFlowVersion governs state-machine meaning: request/stage transitions, challenge lifecycle, cancellation mapping, confirmation semantics, token lifecycle, replay classification and restart recovery.

| Persisted object at upgrade | Safe default | Prohibited |
|---|---|---|
| Active AuthorizationRequest | Terminalize/invalidate under approved lifecycle; require a new request under new flow | Continue as if created under new flow |
| Outstanding Challenge | Invalidate; new flow requires new challenge and view | Reinterpret old challenge/stage/nonce |
| RiskNoticeSnapshot / ConfirmationView | Retain immutable historical bytes and identity | Rewrite under current template |
| Prompted event | Retain as historical fact | Treat as proof of current challenge validity |
| Terminal authorization request | Retain terminal state and historical flow identity | Reopen or reverse terminal state |
| Issued but unconsumed token | Apply existing restart/revocation rule; do not restore secret | Resume old token under new flow |
| Consumed token / attempt association | Preserve authoritative transaction and event history | Re-consume or remap to a new attempt |

WP06 explicitly states that Host restart invalidates unfinished challenges, terminalizes unfinished authorization requests as session-lost, and does not restore an unconsumed token secret. AUTH-17 does not broaden this into a general in-place flow migration.

Previously approved mappings remain unchanged:
- authorization_request = request-level cancellation before a stage-specific Challenge exists;
- risk_notice = R3/R4 risk-notice challenge;
- confirmation = single_confirmation or final_confirmation;
- post-issuance cancellation is revocation, not pre-issuance cancellation;
- duplicate_consumption = second consume attempt after successful consumption;
- challenge_replay = rejected submission of used/expired/invalidated/non-current challenge;
- credential_replay = non-consume credential-validation path using an invalid credential; excludes repeated consume.

These mappings are not migration instructions and do not authorize reinterpretation of old records.

## 9. Host upgrade and downgrade

HostVersion identifies a packaged release; it does not prove compatibility with every persisted schema, event, snapshot, policy, resolver, authorization flow or canonicalization profile.

| Transition | Gate | Decision |
|---|---|---|
| Upgrade declares support for every encountered persisted version | Verify package manifest, resources, readers and migration preconditions | Proceed only if all checks pass |
| Required historical reader/asset absent | Startup validation fails | Fail closed |
| Declared tested additive reader | Validate historical records under original versions | Do not rewrite history |
| Downgrade after newer Host wrote data | Older Host must support every persisted version and state | Deny by default |
| HostVersion is newer but compatibility undeclared | No compatibility evidence | Fail closed |
| Package/resource manifest digest mismatch | Integrity gate fails | Do not enable dependent writes |

Host upgrade must not implicitly migrate database, policy, snapshots or event history. Database migration requires its own reviewed migration plan and schema-version gate.

## 10. Canonicalization and digest compatibility

PR01-D establishes rfc8785/1. It is a digest-profile identity, not an ordinary release number.

1. Existing digests retain the exact canonicalization profile used when created.
2. A future profile requires a new identifier, independent vectors and cross-language verification.
3. Never recalculate an old digest with a new profile and overwrite it.
4. Digest comparison is meaningful only for the same declared profile and semantic input contract.
5. A profile change does not imply policy, resource, authorization, result or evidence semantics are unchanged.
6. If a reader cannot implement the recorded profile, report unsupported verification; do not apply the current profile as a substitute.

For Result, preserve the distinction between received-byte payload_digest and normalized JSON result_digest. An Evidence digest string alone does not prove source trust or verification; required original bytes and verification steps still apply.

## 11. Historical data and migration policy

### 11.1 Data classes

| Data class | Authority | Default treatment |
|---|---|---|
| Audit events and hash-chain fields | Immutable event history | Exact historical validator; never update in place |
| Event projections | Rebuildable derived state | Rebuild only through separately validated projection logic |
| Authorization snapshots/views | Immutable presentation record | Retain exact bytes, digest, schema/template/renderer/locale |
| Policy Catalog and Settings snapshots | Versioned evaluation inputs | Preserve original version/digest; current evaluation loads current validated inputs |
| Resource identities/digests | Resolver-version-bound observation | Re-resolve before a new decision; never relabel old identity |
| Results and Evidence | Provenance-bearing records | Preserve source, scope, digest and verification state; never infer trust from schema validity |
| Legacy result records | WP07 read-only compatibility surface | Read-only; malformed/missing legacy structures mean compatibility unavailable |
| Host/package metadata | Release and installation provenance | Preserve recorded HostVersion; do not infer compatibility from it |

### 11.2 Migration classes

A future migration must be classified before implementation:
- No migration/read old format: retain historical bytes and use exact retained reader.
- Derived projection rebuild: rebuild derived state from authoritative events; never alter event history.
- Additive metadata: add separately versioned metadata only when source and derivation are verifiable; never fabricate missing facts.
- Schema migration: change physical storage only under a separately approved database migration with preflight, backup, integrity verification, atomicity and recovery design.
- Semantic migration: change policy/authorization/resource meaning; requires owner approval and explicit source-to-target mapping. It is not implied by schema migration.
- Unsupported historical data: preserve original bytes for reference, mark dependent feature unavailable and fail closed.

### 11.3 Required migration workflow

Every future migration proposal must include:
1. Inventory source tables/files, version IDs, counts, unknown versions and references.
2. Preflight database integrity, event-chain continuity, schema manifest digests, source digests and verified backup/restore path.
3. Classify every encountered version as same, read-compatible, migratable or unsupported.
4. Publish complete deterministic source-to-target mapping and migration implementation; no best-effort coercion.
5. Preserve original authoritative event/evidence bytes and provenance for derived data.
6. Define transaction boundaries, idempotency, interruption recovery and uncertain-commit handling.
7. Verify counts, IDs, references, digests, chain heads, projections and domain invariants.
8. Abort on unknown version, digest mismatch, missing reference, lossy conversion or failed invariant; no partial success.
9. Define rollback/restore; irreversible migration requires verified backup and restore drill before approval.
10. Identify exact HostVersion/manifest and require separate approval to execute.

This workflow does not authorize running a migration now.

### 11.4 Legacy Result boundary

WP07 describes legacy result compatibility as read-only:
- query returns an immutable snapshot;
- query does not change Result/Evidence state, run Schema Migration, trigger verification or access arbitrary storage_ref;
- malformed/missing legacy table structures make the compatibility layer unavailable;
- it does not automatically create or repair legacy data;
- historical v1 result event validators remain read-only while current result writes use v2.

Legacy result data and the seven historical event v1 validators are separate compatibility concerns. Neither permits new v1 result writes or rewriting old event payloads.

## 12. Registry/manifest requirements

The single package-local registry/manifest should make compatibility machine-checkable. Each versioned asset entry should identify:
- typed version family and exact version identifier;
- owning component and stable asset key;
- content digest and digest profile;
- lifecycle (current-write, current-read, historical-read-only, retired);
- exact reader/validator identity;
- explicit compatibility edges, if any;
- tested HostVersion range only where established;
- migration identifier and source/target versions only for an approved migration.

Rules:
- no wildcard compatibility, implicit same-major guarantee or fallback to latest;
- no duplicate version identity or repointing immutable IDs to new bytes;
- every event_type has exactly one current write version;
- the 77 event entries remain 70 current-write + 7 historical-read-only;
- load resources only from installed package resources; no network, Extension, user-writable path or working-directory fallback;
- verify manifest and referenced resource digests before enabling dependent writes;
- unsupported compatibility fails closed.

This does not freeze AUTH-16's proposed manifest JSON shape.

## 13. Required test matrix

### Event/history
- Assert 70 unique event types, 77 unique event_type@version entries, 70 current writes and 7 historical read-only validators.
- Assert the exact seven current v2 and seven historical v1 pairs.
- Historical validators accept their own fixtures but reject new writes.
- Unknown pair, duplicate manifest entry, missing schema, corrupt digest, extra field and invalid primitive fail closed.
- Validator upgrades never rewrite event bytes, schema version, hash-chain fields or transaction ordinal.
- Projection rebuild cannot mutate authoritative history.

### Snapshot/rendering
- Round-trip exact snapshot tuple: schema, template, renderer, locale, canonical bytes and digest.
- Unknown schema/template/renderer/locale and digest mismatch fail closed.
- Current renderer cannot substitute for missing historical renderer/template.
- Locale/template updates cannot change existing snapshots.
- If integer-only SchemaVersion is approved, reject bool, float, string, zero and negative values.

### Policy/resolver
- policy_version and catalog_schema_version independently validated.
- Policy semantic change requires new policy_version and digest.
- Catalog/Settings digest change invalidates stale evaluation.
- Resolver mismatch never relabels old identity.
- Resource replacement, reparse-point/hard-link changes, root changes and resolver failure invalidate prior binding.

### Authorization/Host
- Old active requests/challenges are not resumed under a new flow version.
- Restart/upgrade invalidates outstanding challenges and applies approved terminalization/revocation.
- Terminal authorization states remain terminal.
- Host downgrade fails when any persisted version is unsupported.
- HostVersion alone cannot satisfy compatibility check.

### Canonicalization/Result/Evidence
- rfc8785/1 vectors remain byte-for-byte stable.
- New canonicalization profile cannot validate old digests by substitution.
- payload_digest and result_digest remain distinct.
- Schema validity does not imply Evidence source trust or digest verification.
- Legacy result query is read-only; malformed legacy storage returns unavailable.

### Migration
- Inventory detects unknown versions and dangling references.
- Digest/count/chain mismatch aborts before mutation.
- Migration is deterministic and idempotent under its specified transaction model.
- Injected failure/uncertain commit follows approved recovery procedure.
- Original events/evidence bytes remain unchanged.
- No automatic migration occurs at Host startup.

## 14. Open decisions

| ID | Decision | Recommendation | Status |
|---|---|---|---|
| D17-01 | Adopt AUTH-16 typed version families and exact grammar | Adopt the AUTH-16 approved typed families and exact grammar | Approved by owner (2026-12-11) |
| D17-02 | SchemaVersion serialization and WP06 str conflict | Positive integer only; correct WP06 contract; reject string/number coercion and dual representation | Approved by owner (2026-12-11) |
| D17-03 | Historical snapshot retention | Retain exact reader/assets while supported; otherwise feature unavailable, never substitute | Approved by owner (2026-12-11) |
| D17-04 | Host downgrade | Deny unless every persisted version is explicitly supported and tested | Approved by owner (2026-12-11) |
| D17-05 | Migration model | No startup auto-migration; explicit inventory/preflight/atomicity/verification/abort gate | Approved by owner (2026-12-11) |
| D17-06 | Semantic migration of policy/authorization/resource facts | Prohibit implicit migration; require a separate explicit owner-approved design | Approved by owner (2026-12-11) |
| D17-07 | Historical event v1 policy/result validators | Exactly 7 read-only validators; no new v1 writes | Established by M2.9.6/M2.10.1 |
| D17-08 | Existing canonicalization profile | Preserve rfc8785/1 and historical digest interpretation | Established by PR01-D |

## 15. Acceptance checklist

- [x] Separated independent version dimensions and compatibility relations.
- [x] Preserved 70 current write / 7 historical read-only / 77 total event registry arithmetic.
- [x] Defined event read/write behavior and historical immutability.
- [x] Defined snapshot/template/renderer/locale compatibility.
- [x] Identified SchemaVersion integer vs WP06 string conflict without declaring it resolved.
- [x] Separated policy_version from catalog_schema_version.
- [x] Defined resolver-version revalidation requirements.
- [x] Defined authorization flow upgrade/restart boundaries and preserved approved mappings.
- [x] Defined Host upgrade/downgrade fail-closed gates.
- [x] Preserved rfc8785/1 and distinguished payload/result/evidence digests.
- [x] Defined historical data classes, migration classes, preflight and abort workflow.
- [x] Defined compatibility and migration tests.
- [x] Obtain explicit owner approval for AUTH-16 grammar and AUTH-17 decisions D17-01 through D17-06 (2026-12-11).
- [ ] Apply the owner-approved positive-integer SchemaVersion resolution to the authoritative WP06 annotation and related DTO/persistence design.
- [ ] Update authoritative documents and freeze PR01-E schema/manifest contracts after approval.
- [ ] Implement only after WP00 E1 Windows 11 + Python 3.12 local acceptance passes.

## 16. Safety and implementation gate

Design-only. No schemas, manifests, migration scripts, database changes, new event types, runtime compatibility code or package release behavior were created. No startup migration, historical event rewriting, authorization recovery, token issuance/consumption or Executor activation is authorized.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. execution_enabled=false; all executors remain disabled. No process creation, production credential issuance/consumption or external side effect is authorized.
