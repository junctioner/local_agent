# PR01-E-AUTH-12 — Event Catalog, Version Set, and Manifest Consistency Audit

**Status:** Catalog/version arithmetic and source-to-mirror comparison verified; implementation remains gated  
**Scope:** Design-only consistency audit. No event schemas, manifest, registry, validator, or runtime code created.

## 1. Audit sources and method

Authoritative sources re-read from `main`:

- `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` §5.2.1 — sole event catalog.
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` §§1, 3.1–3.2, 4.4, 13, 17.3.
- `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` §§8.1–8.3, 10.

The audit extracted the 70 catalog rows from M2.7.3 §5.2.1 and the 70-row normative mirror from M2.9.6 §3.2, then compared the event-name sets and row order.

## 2. Event catalog reconciliation

| Check | Result |
|---|---:|
| M2.7.3 authoritative catalog rows | 70 |
| Unique event_type values | 70 |
| Duplicate event_type values | 0 |
| M2.9.6 §3.2 normative mirror rows | 70 |
| Unique mirror event_type values | 70 |
| Missing names in mirror | 0 |
| Extra names in mirror | 0 |
| Ordering differences | 0 |

The two lists are identical, in identical order, from `task.received` through `audit.anchor_created`.

Group counts:

| Group | Events |
|---|---:|
| task | 6 |
| policy | 3 |
| authorization | 11 |
| execution | 33 |
| result | 4 |
| evidence | 4 |
| host | 2 |
| audit | 7 |
| **Total** | **70** |

No new event type is authorized by this audit. M2.7.3 remains the only source of truth for event names and event-level fields.

## 3. Version-set reconciliation

The current write set is exactly:

- 63 event types at v1.
- 7 event types at v2.

The seven current v2 entries are:

1. `policy.evaluated@2`
2. `policy.denied@2`
3. `policy.candidate_eligible@2`
4. `result.received@2`
5. `result.normalized@2`
6. `result.verification_passed@2`
7. `result.verification_failed@2`

The seven additional historical read-only entries are:

- `policy.evaluated@1`
- `policy.denied@1`
- `policy.candidate_eligible@1`
- `result.received@1`
- `result.normalized@1`
- `result.verification_passed@1`
- `result.verification_failed@1`

Therefore:

| Version class | Entries | read_allowed | write_allowed |
|---|---:|---:|---:|
| Current v1 | 63 | true | true |
| Current v2 | 7 | true | true |
| Historical v1 | 7 | true | false |
| **Manifest total** | **77** | **77** | **70** |

The seven historical v1 entries are additional to, not included in, the 70 current write entries. This distinction prevents the common misreading that the registry contains 70 v1 plus 7 v2 entries.

Every one of the 70 event types must have exactly one current writable version. The seven historical v1 entries must remain readable and must never be writable. Historical payloads are validated with their original v1 schema; they are not upgraded, backfilled, or validated permissively with v2.

## 4. Manifest invariants

Each manifest entry must contain at least:

- `event_type`
- `schema_version`
- `schema_resource_path`
- `schema_sha256`
- `read_allowed`
- `write_allowed`
- `introduced_in`
- `deprecated_in` when applicable

Registry-wide invariants:

1. Exactly 77 unique `event_type@version` keys.
2. Exactly 70 entries with `write_allowed=true`.
3. Exactly 7 historical entries with `read_allowed=true` and `write_allowed=false`.
4. Exactly one writable version for each of the 70 event types.
5. No duplicate key, missing schema resource, extra manifest entry, or unknown version.
6. Current writes select only the single writable version; reads select only explicitly retained versions.
7. The manifest has a deterministic stable order (event_type, then numeric schema_version); canonical manifest digest is computed over the agreed canonical representation.
8. Startup verifies the manifest digest and each referenced schema digest before enabling audit writes or authorization/task-state writes.
9. A missing, malformed, duplicate, unknown, or digest-mismatched resource fails closed. There is no fallback to a network, Extension, task parameter, working directory, or user-controlled schema source.

## 5. Schema resource and package boundary

M2.10.6 §4–§5 and §8 defines the target separation:

- Version-controlled machine-readable event schemas and manifest live under the package `contracts/**` resource tree.
- Registry and validator adapter live under `infrastructure/schema/*`.
- Registry loads only from local Python package resources.
- No duplicate schema tree should be created under a second legacy path.

The implementation layout must follow the M2.10.6 package/layer boundary. Any older M2.9.6 illustrative schema path must not be used to create a parallel copy. The exact resource package path and packaging inclusion mechanism must be verified against the actual Python package layout before implementation; the registry must not depend on the process working directory.

## 6. Schema and validation boundary

M2.10.6 requires JSON Schema Draft 2020-12 or an approved equivalent strict implementation, with:

- object properties closed by default (`additionalProperties=false`);
- exact required/optional/conditional fields;
- custom formats for OpaqueId, TaskId, HexDigest, PrefixedDigest, UtcTimestamp, and SchemaFieldPath;
- custom validation for cross-field, same-task/attempt association, and event transaction-order constraints;
- stable `ContractError` output that does not expose raw user payload;
- one selected and pinned validator implementation, not multiple inconsistent validators.

Schema validation does not own business state transitions. Domain validators enforce state-machine legality and cross-event ownership. TransactionCoordinator enforces transaction group membership, ordering, and atomicity.

## 7. Findings and remaining closure items

### Closed by this audit

- The authoritative 70-event catalog and M2.9.6 mirror match exactly.
- The 63@v1 + 7@v2 current write set is consistent.
- The additional seven historical v1 validators yield exactly 77 manifest entries.
- The one-writable-version-per-event rule is arithmetically consistent with the catalog.
- The M2.10.6 resource/Registry layer boundary is the implementation target; no second schema tree should be introduced.

### Still requiring explicit decisions or implementation-time evidence

1. **Authorization mapping decisions:** AUTH-08/AUTH-10 replay_type association and cancel_stage-to-Challenge mappings remain proposed, not approved. AUTH-11 correctly marks them as unresolved. This audit does not ratify them.
2. **Exact resource import path:** verify package resource names and wheel/source packaging once the implementation gate opens; do not assume the working directory.
3. **Validator dependency:** select one Draft 2020-12 validator and pin its exact version and dependency hashes in PR01-E.
4. **Manifest digest envelope:** freeze exact manifest canonicalization and digest framing, reusing PR01-D JCS/SHA-256; do not introduce a second canonicalizer.
5. **Schema inventory:** create and test all 77 versioned schema resources only after the implementation gate opens. Verify each manifest digest against the exact packaged bytes/object representation defined by the implementation contract.

## 8. Acceptance tests required when implementation is authorized

- Compare all 70 event names against M2.7.3-derived checked-in fixtures: exact set and order, zero missing/extra/duplicate.
- Assert 77 unique manifest keys and 70 unique current writable event types.
- Assert the seven historical entries are read-only and each uses its own v1 validator.
- Assert every event type has exactly one writable version.
- Reject duplicate manifest keys, unknown event types/versions, missing resources, malformed manifest, and altered manifest/schema digests.
- Verify deterministic manifest ordering and digest across independent runs.
- Verify package-resource loading works without relying on current working directory and with packaged installation resources.
- Verify no network, Extension, or task-parameter schema loading path exists.
- Verify audit/authorization/task-state writes fail closed when registry startup integrity checks fail.

## 9. Scope and safety gate

This is a documentation-only audit. No schema, manifest, registry, validator, package metadata, database, Host, Extension, or Executor code has been changed.

WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite for WP01 implementation. This design review does not waive that gate. `execution_enabled=false`; all executors remain disabled. No process execution, production credential issuance/consumption, or external side effect is introduced.
