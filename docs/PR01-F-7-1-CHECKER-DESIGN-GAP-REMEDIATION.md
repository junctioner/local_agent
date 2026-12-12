# PR01-F.7.1 — Checker Design Gap Remediation

- Workstream: WP01 / PR01-F
- Status: DESIGN REMEDIATION COMPLETE — PENDING FOCUSED ACCEPTANCE AUDIT
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent design: `docs/PR01-F-7-DOCUMENTATION-ONLY-CHECKER-IMPLEMENTATION-DESIGN.md`
- Independent review: `docs/PR01-F-8-INDEPENDENT-REVIEW-OF-CHECKER-IMPLEMENTATION-DESIGN.md`
- Parent F7 blob SHA: `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea`
- F8 review blob SHA: `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf`
- Change class: documentation-only remediation addendum
- Safety posture: read-only, fail-closed, deterministic; no implementation or test execution authorization

## 1. Decision and scope

This addendum resolves the eight design findings F8-01 through F8-08 against the exact pinned F2/F5 contracts. It supplements F7; it does not overwrite or silently reinterpret F2, F5, F5.1, F6, AUTH-30.x or AUTH-31.x.

The resulting design is a more precise future implementation specification for a **documentation consistency checker only**. It does not verify runtime Evidence, establish owner capability, prove historical byte availability, prove a concrete RO-UoW adapter, allocate Evidence Record/Profile/Check identifiers, or pass PR01-E.

This addendum is not implementation authorization. It authorizes no source-code changes, tests, generated fixture execution, CI/workflow edits, schema/index/source mutations, network access, production access, Executor activation, PR merge, or Draft-state change.

## 2. Exact baseline and authority

The following source revisions were retrieved from the PR #102 head before authoring this addendum:

| Artifact | Repository path | Required blob SHA | Role |
|---|---|---|---|
| F2 | `docs/PR01-F-2-TRACEABILITY-INDEX-SCHEMA-AND-CONTRACT-DRIFT-RULE-CATALOG.md` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | v1 index schema and FDR-001..023 |
| F3 | `docs/PR01-F-3-TRACEABILITY-INDEX-POPULATION-AND-COVERAGE-RECONCILIATION.md` | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | Population and coverage reconciliation |
| F5 | `docs/PR01-F-5-TRACEABILITY-CONSISTENCY-CHECKER-SPECIFICATION-AND-TEST-VECTOR-DESIGN.md` | `c324c9723262463fd6fc95e3bdc41ed84e198802` | C01-C10, finding contract, TV-001..051, F6 vectors |
| F5.1 | `docs/PR01-F-5-1-CHECKER-SPECIFICATION-GAP-REMEDIATION-ACCEPTANCE-AUDIT.md` | `db15712a08ff35597e880b09dd415f630489e1b7` | Accepted F5 remediation |
| F6 | `docs/PR01-F-6-INDEPENDENT-REVIEW-OF-TRACEABILITY-CHECKER-SPECIFICATION-AND-VECTOR-COVERAGE.md` | `848c9824adac1a640d1f16c452f81558d887dc9d` | Independent review and supplemental vectors |
| F7 | `docs/PR01-F-7-DOCUMENTATION-ONLY-CHECKER-IMPLEMENTATION-DESIGN.md` | `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea` | Architecture being remediated |
| F8 | `docs/PR01-F-8-INDEPENDENT-REVIEW-OF-CHECKER-IMPLEMENTATION-DESIGN.md` | `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf` | Eight required findings |
| AUTH-31.5 | `docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | PR01-E authority and gate state |
| v1 index | `docs/pr01f-traceability-index.v1.json` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | Populated traceability records |

These pins are an audit baseline, not permission to follow a moving branch or to update pins automatically. The checker must additionally resolve the exact AUTH-30.2 through AUTH-30.8 and AUTH-31.x source revisions declared by the accepted index and applicable authority records. F7's complete source inventory remains controlling.

If any listed baseline pin differs at implementation planning or execution time, stop dependent evaluation and report source drift; do not silently replace this baseline.

## 3. F8-01 — Exact v1 JSON parser and schema-validation contract

### 3.1 Parsing pipeline

The future parser is a strict two-stage pipeline:

1. Read the complete byte sequence from the immutable local snapshot. Decode UTF-8 strictly; reject invalid byte sequences and do not replace invalid bytes with U+FFFD. A UTF-8 BOM is rejected unless F2 is explicitly revised to allow it.
2. Parse JSON with an object-pairs-preserving/token-aware parser that detects duplicate keys **before** materializing ordinary map/dictionary objects. Reject duplicate keys at every nesting depth, including `source_baseline` and every record.
3. Require exactly one top-level JSON object. Reject trailing non-whitespace data, malformed JSON, invalid escape sequences, and invalid number syntax.
4. Validate exact schema identity: `schema == "pr01f.traceability-index"` and integer `schema_version == 1`.
5. Validate exact allowed fields at every object level. For schema v1, reject every unknown field; do not silently ignore extensions.
6. Validate required fields, nullability, exact JSON types, controlled enum values, path constraints and reference integrity according to F2. Booleans are not accepted where an integer is required; numeric coercion is prohibited.
7. Validate every `source_revision` as exactly 40 lowercase hexadecimal characters and every `last_reviewed_revision` as exactly 40 lowercase hexadecimal characters. Validate the source baseline reviewed head as a full immutable commit SHA under its own field contract; never accept abbreviated hashes.
8. Validate unique `trace_id` values across all records. A duplicate is an identity/schema ERROR, not an unresolved-source finding.
9. Validate that the `records` array is in strict ascending lexicographic order by the exact UTF-8 `trace_id` string. Equal IDs are already rejected as duplicates. Do not normalize case, Unicode, whitespace or punctuation before ordering.
10. Preserve declared order for arrays inside each record, as F2 requires. Do not sort semantically ordered record fields or rewrite the input.

### 3.2 C01-C03 ownership and failures

| F5 phase | Owner | Preconditions | Exact validation | Failure attribution | Required negative controls |
|---|---|---|---|---|---|
| C01 | `DocumentParser` | Complete index bytes available | Strict UTF-8; JSON syntax; duplicate object-key detection before map construction; one top-level object; no trailing data | ERROR / FAIL; parser finding with byte offset where available | TV-008; malformed UTF-8; nested duplicate key; trailing data |
| C02 | `IndexValidator` | C01 parse tree valid | Exact schema ID/version; required fields; exact types/nullability; enums; unknown v1 fields rejected; 40-char full blob SHAs; path/field constraints | ERROR / FAIL; schema/identity finding; do not misattribute as FDR-015 | TV-003..006; unsupported schema; wrong type; short/non-hex SHA |
| C03 | `IndexValidator` | C02 schema-valid records | Unique trace IDs; strict lexicographic record order; declared array order retained | ERROR / FAIL; identity/order finding | TV-002; TV-007; F6-TV-001 |

C01-C03 failures prevent downstream semantic phases from treating the index as valid. The checker may still emit independent parser/schema diagnostics from the available bytes, but must not produce positive source, association, fixture, predicate or gate claims from an invalid index.

### 3.3 F2 field contract

The implementation must enforce the F2 v1 field table exactly:

- `trace_id`: string, stable unique `TR-` identifier; never reused.
- `evidence_type`: one of the eight exact EvidenceTypes or `cross-cutting`.
- `source_type`: one of the seven exact source labels or `not-applicable`.
- `relationship_kind`: one of `source`, `producer`, `authority`, `association`, `read-side`, `digest`, `predicate`, `fixture`, `ci-rule`, `gate`.
- `disposition`: one of `ADMITTED`, `REJECTED`, `BLOCKED`, `NOT_READY`, `UNVERIFIED`, `NOT_APPLICABLE`.
- `source_artifact`: exact repository-relative path string.
- `source_revision`: full 40-character Git blob SHA.
- `source_anchor`: exact heading or stable table-row reference.
- `target_artifact`: repository-relative path string or null.
- `target_anchor`: exact target anchor string or null.
- `evidence_basis`: one of `contract`, `implementation-proof`, `fixture-spec`, `test-result`, `owner-attestation`.
- `owner_role`: string or null; never a fabricated named person.
- `blocker_id`: existing canonical blocker ID or null; provisional labels are not promoted.
- `last_reviewed_revision`: full 40-character commit SHA.
- `notes`: factual string; no new normative decision.

F2's exact schema object is authoritative. This prose list is an implementation mapping, not a replacement schema. No additional fields are authorized by F7.1.

## 4. F8-02 — C01-C10 phase execution matrix

The ten phases execute in dependency order. A phase may produce findings and continue only where its required inputs are independently complete. A failed prerequisite blocks dependent positive claims; it does not convert unknown input into an empty or negative fact.

| Phase | Module owner(s) | Required complete inputs | Output and rule attribution | Severity / disposition | Downstream policy |
|---|---|---|---|---|---|
| C01 Parse | `RepositorySnapshotReader`, `DocumentParser` | Exact index bytes from selected immutable snapshot | Parsed token tree; syntax/encoding/duplicate-key findings | ERROR / FAIL | Invalid index blocks C02-C10 semantic positives |
| C02 Schema/identity | `IndexValidator` | Valid C01 token tree; pinned F2 schema/rule catalog | Schema, type, enum, full-SHA and required-field findings | ERROR / FAIL | Invalid index blocks C03-C10 semantic positives |
| C03 Unique/canonical identity | `IndexValidator` | C02-valid index records | Duplicate trace-ID and canonical-order findings | ERROR / FAIL | Invalid identity/order blocks C04-C10 semantic positives |
| C04 Source/target resolution | `SourcePinVerifier`, `AnchorResolver`, `InputInventory` | Exact pinned artifacts and complete local snapshot inventory | Per-reference retrieval, blob-pin, anchor and completeness results; FDR-015 | REVIEW / REVIEW_REQUIRED for unresolved references; malformed index remains C01/C02 ERROR | Block all claims dependent on each unresolved reference; unrelated independent checks may continue |
| C05 Source-pair reconstruction | `RuleEvaluator`, `DependencyResolver` | Complete AUTH-30.2 artifact, exact matrix anchor, valid index | Reconstruct 8 × 7 = 56 pairs; compare each disposition; FDR-001, FDR-002, FDR-003 | ERROR / FAIL on unauthorized matrix or positive-claim contradiction | Block affected pair and every dependent positive fixture/registration claim |
| C06 Association reconstruction | `RuleEvaluator`, `DependencyResolver` | Complete AUTH-30.3 artifact, exact association anchors, valid index | Reconstruct eight EvidenceType association dispositions and exact Launch/Result boundaries; FDR-004, FDR-005, FDR-006, FDR-020 | ERROR / FAIL for prohibited tuple/field; REVIEW for generalized Result candidate | Block dependent association and registration claims |
| C07 Fixture classification | `RuleEvaluator`, `DependencyResolver` | Complete AUTH-30.7 and F6/F5 vector definitions | Distinguish prose specification, runnable test artifact, captured execution result and CI evidence; FDR-002, FDR-013 | ERROR / FAIL for false promotion or prohibited positive fixture | Block any test-pass or positive-fixture claim lacking required lineage |
| C08 Contract-boundary checks | `RuleEvaluator`, `DependencyResolver` | Complete AUTH-30.4..30.6 and applicable AUTH-31 artifacts | Registration, storage, digest, status, record/version, predicate, owner, read-side and historical-byte checks; FDR-007..012, FDR-017..019, FDR-021 | ERROR for deterministic contradiction; REVIEW for unresolved owner/read/byte evidence | Block only dependent claims; unresolved normative prerequisites prevent PASS |
| C09 Gate continuity | `RuleEvaluator`, `DependencyResolver`, `FindingAggregator` | Complete AUTH-31.5 and every referenced gate/blocker source | GE-01..GE-10 continuity and PR01-E gate assertion; FDR-014, FDR-016 | ERROR for false PR01-E pass; REVIEW for dropped/unsupported blocker or owner continuity | Any unresolved gate blocks PR01-E positive claim and final checker PASS |
| C10 Coverage/report | `CoverageCalculator`, `FindingAggregator`, `ReportSerializer`, `ExitCodeMapper` | Valid upstream findings, complete declared denominators or explicit unknown state | Six coverage dimensions; FDR-022/FDR-023; human/machine report and exit class | INFO for coverage/category observations; incomplete required input remains REVIEW_REQUIRED; prior ERROR dominates | Never promotes a gate; final precedence is F5.1 |

### 4.1 Phase execution rules

- C01-C03 are structural gates. Their failure prevents semantic interpretation of malformed index data.
- C04 resolves exact source references. A required unresolved source blocks only dependent claims, while independent complete references may still be checked.
- C05-C09 reconstruct and compare against authoritative pinned documents; the index is never its own authority.
- C10 reports coverage and aggregation. It cannot repair, approve, re-pin or promote any earlier result.
- The FDR catalog remains the sole rule authority. C-phase mapping does not create duplicate rules or alter FDR severity.
- FDR-001..023 are all required in the rule catalog; an unknown or missing rule definition is a C02/C08 configuration/schema ERROR, not an ignored rule.

## 5. F8-03 — Source, retrieval, anchor and malformed-input classification

### 5.1 Failure decision table

| Condition | Detection owner | Classification / attribution | Required report fields | Dependency behavior |
|---|---|---|---|---|
| Required artifact absent at selected commit | `InputInventory` | FDR-015 REVIEW_REQUIRED | Exact path, selected commit, expected pin, retrieval state | Block all records and claims requiring that artifact |
| Artifact retrieval unavailable | `RepositorySnapshotReader` | FDR-015 REVIEW_REQUIRED | Path, immutable commit, error class, unavailable state | Block dependent claims; do not treat as absent |
| Retrieval partial/truncated or pagination incomplete | `RepositorySnapshotReader` | FDR-015 REVIEW_REQUIRED | Expected completeness, received range/bytes, partial state | Block dependent claims; no parse-as-complete |
| Retrieved blob SHA differs from declared full SHA | `SourcePinVerifier` | FDR-015 REVIEW_REQUIRED | Expected SHA, observed SHA, path, selected commit | Block all claims depending on that pinned revision; no auto-re-pin |
| Required source anchor missing | `AnchorResolver` | FDR-015 REVIEW_REQUIRED | Source path/SHA, exact anchor expression, failed resolution | Block dependent positive claim |
| Required target anchor missing while source anchor resolves | `AnchorResolver` | FDR-015 REVIEW_REQUIRED | Source and target path/SHA/anchors independently | Block the edge/claim requiring target; source resolution does not imply target resolution |
| Duplicate/ambiguous anchor or multiple matching row keys | `AnchorResolver` | FDR-015 REVIEW_REQUIRED | All candidate locations and exact anchor | Do not select first/closest; block dependent claim |
| Malformed JSON index, duplicate object key, invalid UTF-8 | `DocumentParser` | C01 ERROR / FAIL | Byte offset or parser location; artifact and pin | Index-dependent semantic phases blocked |
| Invalid index schema, unknown v1 field, bad type/enum/SHA | `IndexValidator` | C02 ERROR / FAIL | Field path, expected contract, observed type/value category | Index-dependent semantic phases blocked |
| Duplicate trace ID or noncanonical trace ordering | `IndexValidator` | C03 ERROR / FAIL | Conflicting IDs or out-of-order positions | Index-dependent semantic phases blocked |
| Malformed authoritative Markdown/table/structured source such that a required anchor/row cannot be reliably resolved | `DocumentParser` + `AnchorResolver` | FDR-015 REVIEW_REQUIRED unless a separate FDR explicitly defines a deterministic contradiction | Path/SHA, parse status, source location, unresolved reference | Block dependent claims; do not invent missing rows |
| Deterministic normative contradiction in a completely retrieved, correctly parsed authoritative source | `RuleEvaluator` | Applicable FDR-001..014/016..021 severity; ERROR or REVIEW exactly as F2 assigns | Expected vs observed normative value, source path/SHA/anchor | Retain finding; block affected claims |

### 5.2 Classification boundaries

1. **Unavailable is not absent.** A failed retrieval cannot establish that a file or record does not exist.
2. **Partial is not complete.** A truncated file or incomplete pagination cannot support a positive or negative completeness claim.
3. **Pin mismatch is drift, not automatic authority change.** Report expected and observed blob SHA; never update the index.
4. **Missing/ambiguous authority is REVIEW, not fabricated contradiction.** Use FDR-015 and block dependent positive claims.
5. **Malformed index is structural ERROR.** Do not mislabel duplicate JSON keys, invalid schema, duplicate trace IDs or invalid field types as FDR-015.
6. **Malformed source content is not automatically a domain contradiction.** If parsing prevents exact resolution, classify under FDR-015 unless an explicit FDR defines the deterministic contradiction.
7. **No first-match fallback.** Multiple matching anchors, duplicate row keys or conflicting source pins remain unresolved.
8. **Independent checks may continue** only when they do not consume the unresolved artifact, anchor, record or derived claim. Final PASS remains prohibited while any required dependency is unresolved.

## 6. F8-04 — Finding identity, ordering and absent-field behavior

### 6.1 Stable identity tuple

F5 defines finding identity from `rule_id + trace_id + artifact_anchor`. F7.1 makes the tuple construction explicit without introducing a domain identifier:

`FindingIdentity = (rule_id, trace_id_component, artifact_path, anchor_component)`

- `rule_id`: exact FDR identifier.
- `trace_id_component`: exact trace ID when the finding belongs to a record; otherwise the reserved typed value `NO_TRACE_ID`.
- `artifact_path`: exact repository-relative path using forward slashes; never an absolute host path.
- `anchor_component`: exact resolved anchor key when available; otherwise the reserved typed value `NO_ANCHOR`.

The implementation must encode each component with an unambiguous length-prefixed UTF-8 representation before deriving the displayed `finding_id`. The displayed ID is the fixed prefix `FND-` followed by lowercase hexadecimal SHA-256 of those encoded identity bytes. This is a checker-local presentation identifier only; it is not a Profile ID, Check ID, Evidence ID, ReasonCode or producer identifier.

The exact identity tuple is retained in the machine-readable finding alongside `finding_id`, so the ID can be independently recomputed. If multiple findings from the same rule/trace/artifact/anchor require distinct identities, the rule definition must provide a stable sub-anchor discriminator; the checker must not append timestamps, counters or random suffixes. A rule lacking a deterministic discriminator is a design defect and must be reported, not worked around.

### 6.2 Ordering

Findings are sorted by the complete F5 primary tuple, with deterministic tie-breakers:

1. severity rank: ERROR, then REVIEW, then INFO;
2. `rule_id` ascending, ordinal ASCII identifier order;
3. `artifact` repository-relative path ascending, ordinal UTF-8 byte order;
4. `trace_id` ascending, with `NO_TRACE_ID` ordered after concrete trace IDs;
5. exact anchor key ascending, with `NO_ANCHOR` ordered after concrete anchors;
6. `finding_id` ascending as the final tie-breaker.

This preserves F5's required severity → rule ID → artifact path → trace ID ordering and completes deterministic tie resolution. Do not sort by localized display text.

### 6.3 Prohibited identity inputs

Finding identity and ordering must never depend on wall-clock time, random values, process/thread IDs, machine name, user name, absolute checkout path, filesystem enumeration order, network response order, or mutable branch names.

## 7. F8-05 — Canonical machine-report serialization

### 7.1 Serialization profile

The canonical machine-readable report uses RFC 8785 JSON Canonicalization Scheme (JCS) as its report serialization profile. This is a checker-report encoding decision only. It does not change the separate PR01-D digest/canonicalization contract and must not be used to infer Evidence digest semantics.

The canonical report contract is:

- Input is a schema-valid JSON data model; duplicate object keys are impossible at this stage because they were rejected at C01.
- Encode as UTF-8 without BOM.
- Apply RFC 8785 JCS canonicalization: deterministic object member ordering, JSON string escaping, and ECMAScript-compatible JSON number serialization as specified by JCS.
- Emit no insignificant whitespace and no indentation.
- Emit no leading or trailing whitespace and no final newline in the canonical byte sequence.
- Arrays retain their contract-defined order. Findings use §6.2 order; coverage dimensions use the fixed F7 six-dimension order; inventory and rule summaries use their explicit stable keys. Arrays are not globally sorted without regard to meaning.
- Required report properties are always present. A field that is not applicable or has no value is represented as explicit JSON `null` where the report schema defines it nullable; optional omission is not used as a second representation of null.
- Counts and integer quantities are JSON integers. Non-finite numbers are prohibited. No floating-point values are needed for this report contract.
- Timestamps, elapsed durations, host metadata, absolute paths and other operational values are excluded from the canonical payload. If a future operational envelope is needed, it must be a separate noncanonical sidecar and must not be merged into or hashed as the canonical report.
- Human-readable Markdown is a separate presentation artifact. Its line endings or formatting do not affect canonical machine-report bytes.

### 7.2 Determinism guarantee

For identical checker specification revision, immutable repository snapshot, pins, declared options and input bytes, the canonical report bytes must be identical. This claim applies to the canonical machine report only. The checker must not claim deterministic runtime behavior or Evidence verification.

The test specification must compare canonical bytes, not only parsed object equality. F5 TV-043/044 remain required repeatability and input-order controls.

## 8. F8-06 — Generated 222-case manifest contract

### 8.1 Generation authority

The generator consumes the exact pinned AUTH-30.2 source matrix and reconstructs the 56 EvidenceType × source_type pairs from its authoritative eight EvidenceTypes and seven source labels. It derives the 55 rejected pairs by excluding only the exact narrow Launch + `native_host` + `execution.start_failed@1` case.

It must not maintain a second hand-written 56-row or 55-row list. It must not infer admission from the index, fixture inventory or a secondary copy. If the source matrix cannot be completely retrieved, parsed or pinned, generation is BLOCKED and no expected count is fabricated.

### 8.2 Generated case manifest fields

Each ephemeral generated case record contains:

| Field | Type | Requirement |
|---|---|---|
| `case_id` | string | Stable deterministic ID from case class + exact EvidenceType + exact source_type + claim/mutation class |
| `case_group` | enum | `FDR001_MUTATION`, `FDR001_UNCHANGED_CONTROL`, or `FDR002_PROHIBITED_POSITIVE_CLAIM` |
| `source_pair_key` | object | Exact `evidence_type` and `source_type` from the pinned AUTH-30.2 matrix |
| `source_matrix_path` | string | Exact authoritative repository path |
| `source_matrix_blob_sha` | string | Full 40-character pinned blob SHA |
| `source_matrix_anchor` | string | Exact source matrix row/anchor |
| `baseline_disposition` | enum | Reconstructed authoritative disposition |
| `synthetic_change` | object | Exact isolated mutation or positive-claim shape; never written to normative files |
| `claim_class` | enum/null | `positive_fixture`, `positive_registration_path`, or null for FDR-001 cases |
| `expected_rule_ids` | array | Exact expected FDR rule IDs |
| `expected_severity` | enum | ERROR for prohibited mutations/claims; no finding for unchanged controls |
| `expected_disposition` | enum | `FAIL` for prohibited changes/claims; `NO_FINDING` for unchanged controls |
| `vector_lineage` | array | F5/F6 vector IDs that specify the behavior |
| `assertions` | array | Exact fields/values that the future harness must assert |
| `execution_state` | enum | Initially `SPECIFIED`; only a real authorized harness run may change a result record to IMPLEMENTED/EXECUTED/PASSED/FAILED/BLOCKED |

Case identity is generated from a canonical tuple, not row number or enumeration order. The generator must preserve source matrix row identity and exact source anchor. No generated record is written back to the normative index or source matrix.

### 8.3 Required counts and expected assertions

| Group | Generation rule | Count | Expected assertion |
|---|---|---:|---|
| FDR-001 isolated mutations | One mutation for each of 56 pairs | 56 | Exact pair, expected disposition, observed unauthorized disposition and FDR-001 ERROR |
| FDR-001 unchanged controls | One unchanged control for each of 56 pairs | 56 | No FDR-001 finding; baseline disposition retained |
| FDR-002 prohibited positive claims | Each of 55 rejected pairs × two claim classes | 110 | FDR-002 ERROR for positive fixture and positive registration path independently |
| **Total** | Derived only from complete pinned source matrix | **222** | Generator asserts 56 + 56 + 110 = 222 |

For each FDR-002 case, the assertion must prove that the rejected pair cannot be made positive by a traceability record, fixture presence, source label, digest match or event existence. The single narrow Launch exception is not generated as one of the 55 rejected pairs and is retained as a separate exact-boundary control under F6-TV-004 and the relevant F5 vectors.

### 8.4 Stable case IDs

The stable case ID is `GC-` plus a lowercase hexadecimal SHA-256 over the canonical length-prefixed tuple:

`(case_group, evidence_type, source_type, claim_class_or_NO_CLAIM, source_matrix_blob_sha)`.

The source row anchor is retained as provenance and assertion input; if the authoritative source row identity changes under an approved source revision, the baseline pin changes and a newly reviewed generated manifest is required. The generator never reuses a previous manifest merely because the pair labels match.

### 8.5 F6 vectors remain separately traceable

F6-TV-001 through F6-TV-014 and every named subcase remain distinct review-vector identifiers. They are not renumbered, absorbed into the 222 cases or represented as executed. F6-TV-002 and F6-TV-003 define the exhaustive generated groups; F6-TV-004..014 and their subcases define separate controls for launch scope, association, reads, RO-UoW, source pins/anchors, blockers, owner evidence, gates, coverage and category separation.

## 9. F8-07 — Read-only, no-network snapshot acquisition boundary

### 9.1 Checker process contract

The checker process consumes an already materialized, immutable local repository snapshot and declared local fixture files. It has no outbound network capability and must not:

- call GitHub REST/GraphQL APIs or any other network endpoint;
- fetch a branch, tag, commit, raw URL, external link or remote submodule;
- resolve floating refs or update the local checkout;
- run Git commands that contact a remote;
- access production systems, databases, user data, secrets, credentials, tokens or Evidence payloads;
- write to the source snapshot, index, rule catalog, normative documents or repository metadata;
- invoke an Executor, Host adapter, application workflow or runtime verifier.

The process receives only read-only filesystem access to the declared snapshot and write access, if required, to a separate caller-provided report destination outside the snapshot. No repository write credentials are available to the checker.

### 9.2 External acquisition is a separate boundary

A platform-controlled CI checkout or an operator-controlled preparation step may acquire repository bytes before checker invocation. That acquisition step is outside the checker process and must:

1. select the exact immutable commit SHA, not a branch name;
2. verify that the checkout's HEAD is that exact commit;
3. avoid unpinned remote submodules and unreviewed generated inputs;
4. materialize all required files before the checker starts;
5. pass the snapshot location and expected commit SHA as immutable invocation inputs.

A CI checkout is not checker network access. The checker itself begins only after the snapshot is complete. Any future workflow proposal remains design-only and requires separate authorization; F7.1 does not edit or enable CI.

### 9.3 Snapshot integrity

The checker treats the snapshot as immutable for the full run. It records the expected commit SHA and verifies local file bytes against declared blob pins using the documented repository-object model. If the snapshot changes during evaluation or a required file cannot be read completely, the run is invalidated and dependent claims are blocked. No cached content from a prior run is substituted.

## 10. F8-08 — Full architecture and test traceability

### 10.1 C-phase to module mapping

The C01-C10 execution matrix in §4 is the authoritative phase-to-module map. Every phase has an owner, complete-input preconditions, output class, failure severity and downstream block rule. No C-phase is intentionally orphaned.

### 10.2 FDR-001 through FDR-023 evaluation map

| Rule | Severity | Evaluator/module path | Primary vector lineage | Expected report assertion |
|---|---|---|---|---|
| FDR-001 | ERROR | C05 RuleEvaluator + DependencyResolver | TV-010; F6-TV-002; generated 56 mutations/56 controls | Exact 56-pair matrix comparison; changed pair and before/after disposition |
| FDR-002 | ERROR | C05/C07 RuleEvaluator | TV-010, TV-012, TV-031; F6-TV-003; generated 110 claims | Every rejected pair's positive fixture/registration claim rejected |
| FDR-003 | ERROR | C05 RuleEvaluator | TV-011; F6-TV-004 | Exact Launch event/version/scope; no generalized exception |
| FDR-004 | ERROR | C06 RuleEvaluator | TV-013 | No physical tuple where AUTH-30.3 rejects it |
| FDR-005 | ERROR | C06 RuleEvaluator | TV-014/015; F6-TV-005a..d | Exact Launch tuple requires task_id + execution_attempt_id; forbids result_id and host_session_id in manifest |
| FDR-006 | ERROR | C06 RuleEvaluator | TV-015/016; F6-TV-005d | Event-envelope/manifest separation preserved |
| FDR-007 | ERROR | C08 RuleEvaluator | TV-018/019 | evidence.registered@1 has exactly three authorized fields |
| FDR-008 | ERROR | C08 RuleEvaluator | TV-019/020/025 | storage_ref remains NULL; no raw content storage implication |
| FDR-009 | ERROR | C08 RuleEvaluator | TV-021/022 | Task/Policy/Authorization/Evidence/Result digest domains are not substituted |
| FDR-010 | ERROR | C08 RuleEvaluator | TV-026/033 | REJECTED, failed and unverified remain distinct; no inferred not_applicable |
| FDR-011 | ERROR | C08 RuleEvaluator + DependencyResolver | TV-027/035; F6-TV-006a..f; F6-TV-007c | Unavailable/ambiguous/incomplete/invalidated reads never become absence or PASS |
| FDR-012 | ERROR | C08 RuleEvaluator | TV-028/029 | No unsupported Evidence Record version or unapproved Profile/Check ID |
| FDR-013 | ERROR | C07 RuleEvaluator | TV-030/031/032; F6-TV-014 | Specification, runnable test, execution result and CI evidence remain distinct |
| FDR-014 | ERROR | C09 FindingAggregator | TV-039; F6-TV-011 | PR01-E cannot be marked PASSED while required gates remain blocked |
| FDR-015 | REVIEW | C04 InputInventory/SourcePinVerifier/AnchorResolver | TV-042/045/046; F6-TV-008a..f | Exact unresolved path/pin/anchor/retrieval state; dependent claims blocked |
| FDR-016 | REVIEW | C09 RuleEvaluator/DependencyResolver | TV-038; F6-TV-009a..d | Blocker/owner/disposition continuity; unsupported promotion blocked |
| FDR-017 | REVIEW | C08 RuleEvaluator | TV-036/037; F6-TV-010a..d | No fabricated owner, capability, retention, backend or deletion facts |
| FDR-018 | REVIEW | C08 RuleEvaluator | TV-034/035; F6-TV-007a..c | Generic RO-UoW wording is not concrete adapter proof |
| FDR-019 | REVIEW | C08 RuleEvaluator | TV-023/024 | Digest/current-state value is not historical bytes |
| FDR-020 | REVIEW | C06 RuleEvaluator | TV-017 | Result reference is not generalized to arbitrary/cross-task/many-to-many association |
| FDR-021 | REVIEW | C08 RuleEvaluator | TV-051 | PR01-F trace/rule IDs are not domain Profile/Check/producer IDs |
| FDR-022 | INFO | C10 CoverageCalculator | TV-040; F6-TV-012 | Six coverage dimensions, exact denominators, missing items and unknown denominator |
| FDR-023 | INFO | C10 ReportSerializer | TV-041/050; F6-TV-013/014 | Documentation consistency and runtime conformance categories remain separate |

The FDR rule definitions, severities and normative triggers remain exactly those in F2. This table maps execution responsibilities; it does not restate or alter the rule catalog.

### 10.3 Original TV-001 through TV-051 traceability

| Vector range | Primary phase/module | Rule/expected assertion |
|---|---|---|
| TV-001..008 | C01-C03: DocumentParser, IndexValidator | Valid v1 parse; exact schema, required fields, full SHAs, enums, unknown-field rejection, canonical order, duplicate-key and duplicate-ID errors |
| TV-009..017 | C05-C06: RuleEvaluator, DependencyResolver | 56-pair baseline; FDR-001..006 source admission, Launch exception, association and envelope separation; TV-017 FDR-020 REVIEW |
| TV-018..025 | C08: RuleEvaluator | FDR-007..009 registration field, storage/content and digest-domain assertions; TV-023/024 FDR-019 REVIEW |
| TV-026..033 | C07-C08: RuleEvaluator | FDR-010..013 status, read, version, Profile/Check and fixture classification; TV-032 narrow fixture spec is not execution evidence |
| TV-034..042 | C04/C08/C09/C10: AnchorResolver, RuleEvaluator, DependencyResolver, CoverageCalculator | FDR-014..019, FDR-022/FDR-023 owner, RO-UoW, blockers, coverage, category and source-reference assertions |
| TV-043..051 | C01-C10 cross-cutting; ReportSerializer, ExitCodeMapper | Determinism, canonical ordering, pin drift, partial retrieval, unknown rule/schema, test-evidence distinction, no mutation, PR01-E gate separation and identifier namespace |

Every TV identifier remains individually addressable and must be retained in the future test manifest. A range in this summary is a grouping aid, not permission to collapse vector IDs or skip individual assertions.

### 10.4 F6 supplemental vector and subcase traceability

| F6 vector family | Phase/module | Required assertion |
|---|---|---|
| F6-TV-001 | C02/C03 IndexValidator | Duplicate trace identity rejected; no fabricated FDR-015 |
| F6-TV-002 | C05 RuleEvaluator | 56 isolated source mutations and 56 unchanged controls generated from AUTH-30.2 |
| F6-TV-003 | C05/C07 RuleEvaluator | 55 rejected pairs × two prohibited claim classes = 110 FDR-002 cases |
| F6-TV-004 | C05 RuleEvaluator | Exact Launch exception; no event/version/producer-scope broadening |
| F6-TV-005a..d | C06 RuleEvaluator | Missing task_id, missing execution_attempt_id, extra result_id, host_session_id manifest promotion |
| F6-TV-006a..f | C08 RuleEvaluator/DependencyResolver | Complete-empty, unavailable, ambiguous, incomplete, unsupported/corrupt and invalidated snapshot remain distinct |
| F6-TV-007a..c | C08 RuleEvaluator | Independent connection, unenlisted reader and cross-snapshot cache do not prove RO-UoW conformance |
| F6-TV-008a..f | C04 InputInventory/SourcePinVerifier/AnchorResolver | Missing source, pin mismatch, changed revision, missing heading, missing row and partial retrieval |
| F6-TV-009a..d | C09 RuleEvaluator/DependencyResolver | Blocker removal/downgrade, owner-role loss and unsupported blocked-state promotion |
| F6-TV-010a..d | C08 RuleEvaluator | Unsupported owner capability, retention, backend/deletion or contradictory owner evidence |
| F6-TV-011 | C09 FindingAggregator | Each GE-01..GE-10 blocker preserved; no false PR01-E pass |
| F6-TV-012 | C10 CoverageCalculator | Every FDR-022 coverage dimension and denominator gap exposed |
| F6-TV-013 | C10 ReportSerializer | INFO-only documentation output cannot be presented as runtime conformance |
| F6-TV-014 | C10 FindingAggregator/ReportSerializer | Documentation-consistency PASS only under complete prerequisites; runtime remains NOT ESTABLISHED and PR01-E NOT PASSED |

The complete F6 subcase identifiers are preserved exactly as listed in F5 §6.7. The future harness must create an explicit result row for each subcase; family-level aggregation cannot conceal a missing subcase.

### 10.5 Required traceability row fields

Every future test/traceability row must include:

- stable vector/case ID and source revision;
- C-phase and FDR rule IDs;
- responsible module;
- exact fixture/input identity and immutable source pin;
- expected finding ID or explicit no-finding assertion;
- expected severity and disposition;
- expected report field/value assertion;
- dependency claims that must be blocked;
- lifecycle state: SPECIFIED, IMPLEMENTED, EXECUTED, PASSED, FAILED or BLOCKED;
- execution evidence reference when and only when execution actually occurred.

A missing implementation/run artifact remains SPECIFIED or BLOCKED. The checker design, this addendum, a fixture description or a GitHub commit is not evidence that a test executed.

## 11. Preserved F5.1 aggregation, coverage and source semantics

All F5.1 accepted behavior remains unchanged:

1. Any ERROR finding yields FAIL.
2. If no ERROR exists, any unresolved REVIEW affecting a normative claim or any required incomplete/unavailable input yields REVIEW_REQUIRED.
3. PASS is allowed only when all required inputs are complete and validated and no blocking REVIEW remains.
4. INFO findings may coexist with documentation-consistency PASS only when explicitly listed; INFO does not establish complete coverage or runtime conformance.
5. Unavailable, partial, malformed or pin-mismatched required inputs cannot be downgraded to INFO.
6. A higher-severity finding does not erase lower-severity findings.
7. An unresolved source reference blocks all dependent positive claims; unrelated checks may continue.
8. The six coverage dimensions and their denominators remain exactly those in F7/F5.1. The association denominator is derived from the complete pinned AUTH-30.3 artifact and remains unknown if that artifact is unavailable or incomplete.
9. The 222 generated cases and all F6 supplemental vectors remain specifications only.
10. Documentation-consistency PASS is never runtime conformance PASS and never Evidence verification PASS.

## 12. Explicit preserved domain boundaries and blockers

This remediation does not change:

- the exact 56 AUTH-30.2 source-pair dispositions;
- the sole narrow Launch + `native_host` + exact `execution.start_failed@1` admission;
- exact Launch Evidence association `task_id + execution_attempt_id`;
- event-envelope-only status of `host_session_id`;
- AUTH-30.3 association dispositions, including no generalized Result association;
- `evidence.registered@1` exact fields `evidence_type`, `source_type`, `evidence_digest`;
- `storage_ref=NULL`;
- distinction among rejected, failed and unverified;
- absence of an approved EvidenceType for `not_applicable`;
- absence of Evidence Record format/version authority;
- owner evidence, historical bytes, concrete RO-UoW adapter proof, privacy/retention and per-type Profile/Check blockers;
- the F5.1 rule catalog, severity, coverage and aggregation decisions.

**PR01-E Evidence verification exit remains NOT PASSED.** No source admission, association, predicate, fixture, status, profile, identifier or runtime capability is widened by this document.

## 13. F7.1 remediation acceptance checklist

| F8 finding | Remediation section(s) | Design result |
|---|---|---|
| F8-01 JSON parser/schema contract | §3 | ADDRESSED |
| F8-02 C01-C10 phase mapping | §4 | ADDRESSED |
| F8-03 Anchor/reference classification | §5 | ADDRESSED |
| F8-04 Finding identity/order | §6 | ADDRESSED |
| F8-05 Canonical serialization | §7 | ADDRESSED |
| F8-06 Generated 222-case contract | §8 | ADDRESSED |
| F8-07 Read-only/no-network boundary | §9 | ADDRESSED |
| F8-08 Complete traceability matrix | §10 | ADDRESSED |

This is the author's remediation checklist, not an independent acceptance result. F7.1 remains pending the focused acceptance audit. Any inconsistency found in that audit must be corrected in a subsequent documentation-only revision before implementation planning is considered.

## 14. Non-authorization and PR state

This addendum authorizes no:

- checker source-code implementation or test execution;
- fixture generation or test-result creation;
- CI/workflow file edit, enablement or execution;
- runtime Evidence verification or conformance claim;
- schema, manifest, event, source index or normative document mutation;
- source-pair admission or association widening;
- Profile, Check, Evidence Record format/version or verifier identifier allocation;
- Executor activation, production access, credentials or network access by the checker;
- PR #102 merge, conversion from Draft, or readiness promotion.

PR #102 must remain Open, Draft and unmerged. Executors remain disabled. The PR01-E gate remains NOT PASSED.

## 15. Conclusion and next step

**PR01-F.7.1 remediation document is complete as a design addendum. Acceptance is not yet established.**

The next step is **PR01-F.7.2 — Focused Acceptance Audit of F7.1**, independently checking all eight F8 findings, the exact pinned source revisions, F2/F5 compatibility, generated-case arithmetic and traceability coverage. Only after that audit may a separate design-readiness decision be considered. No implementation starts automatically.

---

Documentation-only remediation. No implementation, test execution, CI change, domain approval, gate promotion, PR merge or Draft-state change is authorized.
