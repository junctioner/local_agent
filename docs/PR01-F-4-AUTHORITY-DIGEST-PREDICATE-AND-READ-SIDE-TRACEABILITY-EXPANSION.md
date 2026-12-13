# PR01-F.4 — Authority, Digest, Predicate and Read-Side Traceability Expansion

**Status:** Expanded index populated; GitHub readback and static reconciliation completed.  
**Workstream:** PR01-F — Contract Integration and CI Design.  
**Parent:** PR01-F.3 — Traceability Index Population and Coverage Reconciliation.  
**Target:** PR #102 Draft, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`.  
**Index schema:** `pr01f.traceability-index` version 1.  
**Expanded index blob SHA:** `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb`.  
**Index expansion commit:** `3997ed8d6f9e74e9d195ab552c57506b8763a225`.

---

## 1. Outcome

The traceability index has been expanded against AUTH-30.4, AUTH-30.5, AUTH-30.6 and the relevant AUTH-31 closure artifacts. The expanded index was read back from GitHub and parsed as JSON.

The index now contains **117 unique traceability records**, including the original 82 records and 35 additional records covering per-type authority, digest/content boundaries, candidate predicates, owner-evidence intake, Evidence Record version/historical compatibility, Policy historical read-side, RO-UoW, and cross-cutting status semantics.

This is a documentation/index coverage result only. It does not establish that the referenced runtime capabilities exist, that any predicate is executable, or that any blocked gate has passed.

**PR01-E Evidence verification exit remains NOT PASSED.**

## 2. Newly incorporated normative inputs

| Source artifact | Blob SHA | Traceability scope |
|---|---|---|
| `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | `c2a553ac0138b3d8494a687698c66b2fb4e4b744` | Eight per-type authoritative-record and metadata boundaries |
| `docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md` | `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` | Eight per-type digest/content dispositions; digest taxonomy, exact-byte and privacy boundaries |
| `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | `1073c031189a64b0a81aaaadf5f259b85cc6490d` | Eight per-type candidate predicate/status sections; no Profile/Check allocation |
| `docs/PR01-E-AUTH-31-2-15-OWNER-EVIDENCE-RESPONSE-INTAKE-AND-INDEPENDENT-ACCEPTANCE-REVIEW.md` | `d809f0ce36464fe1c2d2b7d62732f6ad32f631bf` | Owner-response intake and LA-01 independent acceptance status |
| `docs/PR01-E-AUTH-31-3-1-EVIDENCE-RECORD-VERSION-AUTHORITY-AND-HISTORICAL-COMPATIBILITY-MATRIX-CLOSURE.md` | `a66eb20ca8f6156d6e83ff51c14e559dcbd1260e` | No positive Evidence Record version authority; conservative historical compatibility |
| `docs/PR01-E-AUTH-31-4-5-POLICY-EVIDENCE-HISTORICAL-VERIFICATION-READINESS-CONSOLIDATION.md` | `0c809c33584bf38bbfaec540eb95523f33f03168` | Exact Policy lookup, stable snapshot, historical Catalog/Settings bytes and digest separation |
| `docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Cross-cutting authority, read-side, digest/privacy, status and gate invariants |

All seven files are pinned by full Git blob SHA in the index.

## 3. Index expansion

| Added family | Records | Meaning |
|---|---:|---|
| Per-type authority | 8 | Semantic authoritative-record identity and limits; does not admit Evidence producers |
| Per-type digest/content | 8 | Domain-specific digest and content/privacy boundaries |
| Per-type candidate predicates | 8 | Candidate checks and status semantics; not allocated Profiles/Checks |
| Owner-evidence intake | 1 | LA-01 remains blocked; no owner response or attestation inferred |
| Evidence Record version authority | 1 | No positive format/version authority; event schema version is not Record version |
| Historical compatibility | 1 | Unknown/unversioned/unsupported records remain unverified |
| Policy exact read-side | 1 | Exact evaluation candidate-set lookup remains unproven |
| Policy RO-UoW | 1 | One connection/snapshot contract retained; concrete adapter proof absent |
| Policy historical bytes | 1 | Historical Catalog/Settings bytes and recomputation not demonstrated |
| Policy digest separation | 1 | Domain digest values remain distinct |
| Cross-cutting read-side | 1 | Incomplete/unavailable/ambiguous reads do not prove absence or pass |
| Cross-cutting digest/privacy | 1 | Exact bytes and Host recomputation required; no general ingestion/scanning/redaction |
| Cross-cutting status semantics | 1 | verified/failed/unverified/not_applicable boundaries retained |
| Cross-cutting global blockers | 1 | GE-01 through GE-10 carried forward |
| **Total added** | **35** | |

The full index therefore contains 117 records. Original source matrix coverage remains 56/56 pairs, with exactly one narrow conditional admission: launch + native_host + exact `execution.start_failed@1`.

## 4. Contract boundaries retained

### 4.1 Authority is not source admission

A semantic authoritative record may be defined without admitting an Evidence producer, registration event, physical association, or verifier. Examples retained in the index:
- Request: exact immutable Host Task Revision `(task_id, request_revision)` and Host-computed revision digest.
- Policy: exact Host-generated `evaluation_id`, `policy.evaluated@2`, Task Revision binding and exact policy snapshot.
- Launch: exact Host-observed process-creation API failure under `execution.start_failed@1`; independent observation evidence remains blocked.
- Result: reference-only and conditional on the exact owning Result contract.
- Runtime, Mock and Import: no generic event-catalog, caller, Executor, scenario-label or external-origin authority is inferred.

### 4.2 Digest domains remain isolated

The index preserves distinct domains for Task Request Revision, Policy snapshot/binding, resource/effective parameters, Evidence `content_digest/evidence_digest`, and Result payload/result digests. Equality or substitution is not inferred.

A digest string or version label does not establish that exact historical bytes were received, retained, retrieved or recomputed. Byte-level verification requires exact Host-available bytes, expected-digest authority, algorithm and representation, and Host recomputation.

### 4.3 Predicate candidates are not executable Profiles

AUTH-30.6 candidate predicates remain contract descriptions. No Evidence Profile/Check identifier or version is allocated. `verified` requires every check in a separately approved per-type profile to pass; `failed` requires an exact approved definitive contradiction; missing/unavailable/ambiguous/unsupported remains `unverified`. `not_applicable` still requires explicit per-type approval and is not currently authorized.

### 4.4 Read-side requirements are not adapter proof

The generic RO-UoW contract remains one verification attempt, one connection, one stable logical snapshot and all authoritative readers enlisted. Policy-specific exact lookup, uniqueness and adapter conformance remain unproven. Invalidation discards the full read set; independent connections, projection fallback, cross-snapshot caches and current-state substitution remain disallowed.

## 5. Static reconciliation

The GitHub-readback index was parsed and checked for:
1. schema identifier/version;
2. unique trace IDs;
3. unchanged 56-pair source matrix and sole narrow Launch admission;
4. eight per-type authority, digest and predicate records;
5. seven newly pinned source artifact revisions;
6. full 40-character source and review SHAs;
7. source/target anchor resolution for the newly added records;
8. carry-forward of GE-01 and GE-10 and the narrow Launch association boundary.

The final index readback contains 117 unique records. The source anchors added in this stage resolve to the inspected normative headings. This validation is static and manually orchestrated; no automated checker or CI workflow has been implemented.

## 6. Remaining gaps

The index expansion does not resolve:
- independent Host OS process-creation failure observation and attributable owner acceptance (LA-01 / GE-01);
- Evidence Record format/version authority and positive historical compatibility (GE-02);
- exact per-type lookup, uniqueness, completeness and concrete RO-UoW adapter proof (GE-05 / GE-06);
- historical Catalog/Settings bytes, retention/lifecycle, privacy approval and byte-level recomputation (GE-07 / GE-08);
- approved per-type Profiles/Checks and executable fixtures/runtime conformance (GE-09 / GE-10).

The index is not yet a complete paragraph-level graph for every AUTH-31.2 sub-contract or every historical evidence artifact. Additional source-specific edges may be added only when exact source revisions and anchors are inspected. Missing trace edges remain coverage gaps, not implicit admission or pass.

## 7. Non-authorization

No runtime code, schema, DDL, migration, API/event, Evidence Record format, Profile/Check ID, source/association admission, positive fixture, CI workflow, Executor activation, production side effect, PR state change or merge is authorized by this stage.

PR #102 must remain Open, Draft and unmerged. `execution_enabled=false`; all Executors remain disabled.

## 8. Acceptance and next step

PR01-F.4 is complete for the bounded expansion defined above: 35 records added, 117 total, source revisions pinned and static reconciliation performed.

**PR01-F remains in progress. PR01-E remains NOT PASSED.**

Recommended next step: **PR01-F.5 — Traceability Consistency Checker Specification and Test Vector Design**. Define a deterministic, documentation-only checker contract and positive/negative/boundary test vectors from the index and FDR-001–FDR-023. Keep checker implementation and CI workflow changes out of scope until that design is separately reviewed.
