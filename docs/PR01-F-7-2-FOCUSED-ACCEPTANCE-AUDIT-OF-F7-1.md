# PR01-F.7.2 — Focused Acceptance Audit of F7.1

- Workstream: WP01 / PR01-F
- Audit status: **NOT PASSED — REMEDIATION REQUIRED**
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Audited artifact: `docs/PR01-F-7-1-CHECKER-DESIGN-GAP-REMEDIATION.md`
- Audited F7.1 blob SHA: `b88e3b26273155f7265f668991be0ebe1fd06e44`
- Parent F7 blob SHA: `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea`
- F8 review blob SHA: `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf`
- F2 schema/rule catalog blob SHA: `feab094417b2fc341b482c5c12dd7ae3b152cf18`
- F3 population/coverage reconciliation blob SHA: `3d23cd77015d1bd81a79095e4e83843035abd6a2`
- F5 checker specification blob SHA: `c324c9723262463fd6fc95e3bdc41ed84e198802`
- F5.1 acceptance audit blob SHA: `db15712a08ff35597e880b09dd415f630489e1b7`
- F6 independent review blob SHA: `848c9824adac1a640d1f16c452f81558d887dc9d`
- AUTH-31.5 blob SHA: `e572b909c1a945c97dbc06a97f7a99669d6c48c0`
- v1 index blob SHA: `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb`
- Review class: documentation-only focused acceptance audit

## 1. Audit decision

F7.1 materially improves the F7 design and correctly addresses several F8 concerns. However, it does not yet provide a fully unambiguous implementation contract for the index schema, deterministic identifiers, canonical report arrays and complete per-vector traceability.

**F7.1 acceptance is NOT PASSED.** The next permitted work is a bounded documentation-only remediation, **PR01-F.7.3**, limited to the findings in §4. No checker implementation, generated fixture execution, test execution, CI edit, runtime change, PR merge or Draft-state change is authorized.

This is an acceptance review of the design artifact. It is not a test run and does not establish implementation correctness or runtime Evidence conformance.

## 2. Baseline and audit method

The audit re-read F7.1 and compared it with the exact F2, F3, F5, F5.1, F6, F7, F8, AUTH-31.5 and v1 index revisions listed above. The retrieved blob SHA values matched those recorded in F7.1 for all eight external baseline documents and the index. F7.1's own current blob SHA was separately confirmed as listed above.

The audit evaluated each F8-01..F8-08 remediation against:
- F2 §3 index format, schema fields, referential integrity and FDR-001..023;
- F5 §§2.3–4, C01-C10, normalized finding model, test vectors and coverage requirements;
- F5.1 accepted aggregation, dependency-blocking and coverage semantics;
- F6 supplemental vectors and subcases;
- F3's explicit limitation that AUTH-30.4/.5/.6/.8 still require expanded trace coverage;
- AUTH-31.5's continuing PR01-E blockers and NOT PASSED gate.

## 3. F8 remediation disposition

| F8 finding | F7.1 result | Audit assessment |
|---|---|---|
| F8-01 JSON parser/schema contract | PARTIAL | Parser behavior is materially specified, but the complete top-level and nested schema contract is not fully enumerated. |
| F8-02 C01-C10 phase mapping | PASS WITH BOUNDARY NOTE | All ten phases have owners, preconditions, outputs, severity and dependency behavior. Preserve F2 severity and F5.1 aggregation as controlling. |
| F8-03 Anchor/reference failure classification | PASS | Missing, unavailable, partial, pin mismatch, malformed index and unresolved anchors are distinguished with dependent-claim blocking. |
| F8-04 Finding identity and ordering | PARTIAL | Ordering is materially specified; the hash input encoding and complete identity serialization remain underspecified. |
| F8-05 Canonical report serialization | PARTIAL | JCS is named and byte-level encoding is improved, but report schema and ordering of every array are not defined. |
| F8-06 Generated 222-case contract | PARTIAL | Counts, source derivation and manifest fields are specified; stable case-ID byte encoding and fully reproducible assertion payload remain incomplete. |
| F8-07 Read-only/no-network boundary | PASS | Immutable local snapshot and separation of external checkout from checker process are explicit. |
| F8-08 Full traceability matrix | PARTIAL | FDR and F6 mappings are useful, but TV-001..TV-051 are grouped into ranges rather than individually mapped to their exact assertion and owner module. |

A PASS here means only that the F8 design concern is adequately addressed at the current documentation level. It does not mean implementation or tests have passed.

## 4. Findings requiring F7.3 remediation

### F72-01 — F2 index schema is not fully machine-definable from the F7.1 contract

**Severity:** BLOCKING / design acceptance

F7.1 §3 requires exact allowed fields at every object level and exact validation, but its field inventory lists only the record object. F2 §3.1–3.3 defines the top-level shape through a format statement and example:
- `schema`;
- `schema_version`;
- `source_baseline`, with `branch` and `reviewed_head`;
- `records`.

F7.1 does not provide a complete field/type/requiredness/nullability/unknown-field contract for the top-level object and the nested `source_baseline` object. It also does not state whether the exact F2 example shape is the exhaustive allowed property set or merely illustrative for those objects. F2's record-field table is detailed, but it is not a formal JSON Schema document.

**Required correction:**
1. Add a complete top-level object contract: exact required keys, types, additional-property rejection and array/object constraints.
2. Add a complete `source_baseline` contract for `branch` and `reviewed_head`, including type, requiredness, nullability, full commit-SHA format and whether any other properties are forbidden.
3. Reconcile the contract with the actual pinned v1 index file without changing that file.
4. Explicitly distinguish F2 normative fields from any future report-schema fields. Do not invent additional v1 index properties.
5. Add negative vector specifications for missing/extra top-level keys, missing/extra nested keys, wrong `branch` type and malformed `reviewed_head`.

### F72-02 — Finding ID derivation does not define a byte-exact tuple encoding

**Severity:** BLOCKING / deterministic identity

F7.1 §6 defines a tuple and says each component uses an “unambiguous length-prefixed UTF-8 representation” before SHA-256. It does not define:
- length field width and byte order;
- whether the length counts UTF-8 bytes or Unicode scalar values;
- component tags/type tags;
- encoding of reserved `NO_TRACE_ID` and `NO_ANCHOR` versus literal strings with those values;
- tuple/domain prefix and version;
- exact treatment of empty strings and absent values.

“Length-prefixed” alone is not a byte-level algorithm. Two implementations could produce different IDs while claiming conformance.

**Required correction:**
1. Define an exact versioned binary or textual tuple encoding, including domain separator, component order, component tags, byte-length representation, endianness and null/absent representation.
2. Define escaping or typed encoding so sentinel values cannot collide with user-provided values.
3. Define exact SHA-256 input bytes and output format.
4. Add at least two independent hand-calculable examples, including one record finding and one finding with absent trace/anchor.
5. Preserve F5's semantic identity basis `rule_id + trace_id + artifact anchor`; any decomposition into path and anchor must be explicitly defined as a lossless representation of that basis.

### F72-03 — Canonical report arrays and report data model remain incomplete

**Severity:** BLOCKING / byte-identical report

F7.1 §7 correctly names RFC 8785 JCS, UTF-8, no BOM, whitespace behavior and JCS object-member ordering. JCS does not define semantic ordering for arrays. F7.1 says inventory and rule-summary arrays use “their explicit stable keys”, but those keys and their comparison rules are not actually enumerated in the addendum. Nor does F7.1 define the complete machine-report object schema, so required/null fields and all array properties cannot yet be checked exhaustively.

**Required correction:**
1. Define the complete canonical report object schema: top-level fields, nested finding fields, coverage dimensions, inventory entries, rule summaries, status and nullable properties.
2. For every array field, specify whether order is semantic-preserving or canonicalized, and if sorted, specify the exact key tuple, comparison encoding, tie-breaker and absent-value order.
3. State how duplicate logical entries are handled and how deterministic report content is formed when independent checks complete in different internal orders.
4. Define whether report schema/version is mandatory and how future incompatible changes are versioned.
5. Keep JCS as the byte serialization layer; do not imply JCS sorts arrays.
6. Add byte-exact serialization examples covering null, escaping, non-ASCII text, nested objects, findings, coverage and at least two array-order cases.

### F72-04 — Generated case IDs also need byte-exact deterministic encoding

**Severity:** BLOCKING / reproducible 222-case generation

F7.1 §8 defines a stable case ID as SHA-256 over a “canonical length-prefixed tuple”, but does not define the byte encoding. This repeats the ambiguity identified in F72-02. The generator also needs an explicit, reproducible representation for the synthetic mutation/claim input so two implementations generate the same fixture content and expected assertion, not merely the same number of rows.

**Required correction:**
1. Reuse a single documented, versioned tuple-encoding primitive from the finding-ID contract where suitable; define a separate domain separator for generated cases.
2. Define the exact case identity tuple, source-pair key encoding, claim-class null representation and source blob SHA bytes.
3. Define deterministic synthetic fixture construction for each of the three groups: mutation, unchanged control and prohibited positive claim.
4. Define the exact expected finding/no-finding assertion fields for every generated case class, including expected FDR-001 before/after pair values and FDR-002 rejected pair plus claim class.
5. Retain source-matrix derivation from the authoritative pinned 56-pair matrix; do not create a duplicate pair list.
6. Keep all 222 records at SPECIFIED until authorized implementation and actual execution produce evidence.

### F72-05 — TV-001..TV-051 are not individually mapped to module and exact assertion

**Severity:** BLOCKING / traceability completeness

F7.1 §10.3 maps the original vectors in ranges such as TV-001..008 and TV-043..051. The range descriptions are useful summaries, but they do not establish an individual row for every vector with its exact C-phase, owning module, input/fixture, expected finding or no-finding, severity/disposition and report assertion. The statement that every identifier remains individually addressable does not itself supply that mapping.

F6 supplemental vectors are mapped more granularly, but this does not cure the missing per-vector mapping for the original TV catalogue.

**Required correction:**
1. Create 51 individual rows, TV-001 through TV-051, without collapsing them into ranges.
2. For each row, provide exact C-phase, module owner, fixture/input identity, FDR rule(s), expected finding/no-finding, expected severity/disposition, report assertion and dependent claims blocked.
3. Preserve the original TV IDs and original F5 expected behavior; do not rewrite vector semantics while improving traceability.
4. Retain F6-TV-001..014 and every subcase as separate rows, not only family references.
5. Include explicit orphan checks for every C-phase, FDR rule, TV ID and F6 subcase.

## 5. Items accepted without further change

The following F7.1 design elements are accepted at the documentation level, subject to the unresolved findings above:

- C01-C10 phase ownership and dependency model, while retaining F2/F5 severity and F5.1 aggregation as controlling;
- distinction between malformed index structural ERROR and unresolved source-reference REVIEW;
- no first-match anchor resolution and no automatic re-pin;
- exact source-pair and association reconstruction from authoritative pinned sources rather than trusting the index as authority;
- preservation of FDR-001..023 and their F2 severity classifications;
- F6 supplemental vectors and explicit distinction between specification and execution evidence;
- separation of checker process from external immutable commit acquisition;
- read-only local snapshot, no checker outbound network and no production/Executor access;
- preservation of PR01-E NOT PASSED and all AUTH-31.5 blockers.

No change to the normative Evidence source/association matrix, registration envelope, storage_ref, status semantics, Evidence Record format/version, owner evidence, historical bytes, RO-UoW adapter proof, Profile/Check allocation or gate state is accepted or implied.

## 6. Acceptance criteria for F7.3

F7.3 may be submitted for a new focused audit only when all of the following are true:

- [ ] F72-01: complete F2 v1 top-level, nested and record schema mapping.
- [ ] F72-02: byte-exact finding identity encoding and examples.
- [ ] F72-03: complete report schema and every array's deterministic ordering.
- [ ] F72-04: byte-exact generated-case identity and deterministic fixture/assertion generation.
- [ ] F72-05: 51 individual TV rows and all F6 subcase rows with full traceability.
- [ ] Existing F2/F5/F5.1/F6 semantics and all source pins remain unchanged.
- [ ] The 222 cases remain specifications only; no test execution is claimed.
- [ ] PR01-E remains NOT PASSED.

## 7. PR and safety state

At audit time PR #102 is Open, Draft and unmerged. Its head is `c6a08855432ff66e0edd4fee49b6844f279b31cd`. The PR contains 74 changed files. No merge or Draft-state change is requested.

This audit authorizes only the next documentation-only remediation addendum. It does not authorize:
- checker implementation or any test execution;
- generated fixture materialization or result capture;
- CI/workflow edits or workflow execution;
- runtime Evidence verification or conformance;
- schema/index/manifest/event/source mutation;
- source admission or association widening;
- Profile/Check or Evidence Record version allocation;
- Executor activation, production access, credentials or checker network access;
- PR merge or Draft conversion.

**PR01-E Evidence verification exit gate remains NOT PASSED.**

## 8. Conclusion and next step

**PR01-F.7.2 focused acceptance audit: NOT PASSED.**

F7.1 closes the broad architecture gaps but leaves five blocking precision gaps: F72-01 through F72-05. The next step is **PR01-F.7.3 — Deterministic Contract and Traceability Closure**, a documentation-only addendum resolving exactly those five findings. After F7.3 is committed and read back, conduct a fresh focused acceptance audit. Do not begin checker implementation before that audit passes and a separate implementation authorization exists.

---

Independent documentation audit. No implementation, test execution, CI change, runtime approval, gate promotion, PR merge or Draft-state change is authorized.
