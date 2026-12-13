# PR01-F.5 — Traceability Consistency Checker Specification and Test Vector Design

**Status:** Design specification and test vectors only; no checker implementation.  
**Workstream:** PR01-F — Contract Integration and CI Design.  
**Inputs:** PR01-F.1 through PR01-F.4, FDR-001 through FDR-023, populated traceability index v1.  
**Target:** PR #102 Draft, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`.

---

## 1. Purpose

Define the deterministic behavior and test-vector catalogue for a future documentation-only traceability consistency checker. The checker will validate index structure, pinned references, matrix invariants, blocker continuity and documentation drift.

This specification does not implement the checker, add a workflow, execute runtime Evidence predicates, or establish PR01-E conformance.

**PR01-E Evidence verification exit remains NOT PASSED.**

## 2. Checker boundary

### 2.1 In-scope inputs

1. `docs/pr01f-traceability-index.v1.json`.
2. PR01-F.2 rule catalog FDR-001 through FDR-023.
3. Exact pinned normative source artifacts referenced by the index.
4. The current PR01-E integrated gate disposition in AUTH-31.5.
5. The source/association and fixture baselines in AUTH-30.2, AUTH-30.3 and AUTH-30.7.

### 2.2 Explicitly out of scope

- Runtime Evidence verification or Profile/Check execution.
- Reading or retrieving Evidence payloads or historical content bytes.
- Database queries, RO-UoW adapter invocation or process-launch observation.
- Owner identity discovery, attestation validation or external evidence acquisition.
- Schema, event, manifest, API, DDL or migration validation beyond textual contract consistency.
- Automatic editing, normalization, ID allocation, approval, merge or Executor activation.

### 2.3 Output contract

A future run should produce:
- machine-readable JSON report;
- concise human-readable summary;
- deterministic finding IDs and stable ordering;
- exact rule ID, severity, artifact path, source revision, anchor, trace ID, expected value and observed value;
- final result: `PASS`, `FAIL`, or `REVIEW_REQUIRED`.

No finding may be silently dropped. A clean documentation check must be labelled **documentation consistency PASS**, never “Evidence verification PASS”.

## 3. Deterministic evaluation phases

| Phase | Required operation | Failure behavior |
|---|---|---|
| C01 | Parse UTF-8 JSON; reject duplicate keys and malformed JSON | ERROR / FAIL |
| C02 | Validate schema ID/version, required fields, enums, types and full SHAs | ERROR / FAIL |
| C03 | Validate unique trace IDs and canonical sort order | ERROR / FAIL |
| C04 | Resolve each pinned source/target blob and exact anchor | REVIEW or ERROR per FDR-015; no dependent positive claim passes |
| C05 | Reconstruct all 56 source-pair dispositions from AUTH-30.2 and compare index | ERROR / FAIL on unauthorized drift |
| C06 | Reconstruct eight association dispositions from AUTH-30.3 and compare index | ERROR / FAIL on unauthorized association |
| C07 | Validate fixture classifications against AUTH-30.7 | ERROR / FAIL if prose is promoted to executable or rejected pair gains positive fixture |
| C08 | Validate digest, authority, predicate, status and read-side boundaries against AUTH-30.4–30.6 and AUTH-31 | ERROR / FAIL for deterministic contradiction; REVIEW for unresolved source evidence |
| C09 | Validate blocker/gate continuity against AUTH-31.5 | ERROR / FAIL if blocker is dropped or gate is promoted without evidence |
| C10 | Emit coverage report and separate documentation/runtime categories | INFO only; no gate promotion |

Evaluation must be read-only. The checker must never modify the index or normative source documents.

## 4. Normalized finding model

Each finding must include:

| Field | Requirement |
|---|---|
| `finding_id` | Deterministic ID derived from rule ID + trace ID + artifact anchor |
| `rule_id` | One of FDR-001 through FDR-023 |
| `severity` | ERROR, REVIEW or INFO |
| `artifact` | Exact repository-relative path |
| `revision` | Full 40-character blob SHA inspected |
| `anchor` | Exact heading/table row or stable trace anchor |
| `trace_id` | Exact index record ID, if applicable |
| `expected` | Normative expected value or condition |
| `observed` | Actual parsed value or missing state |
| `disposition` | FAIL, REVIEW_REQUIRED or INFO |
| `message` | Short factual explanation |

Finding order: severity (ERROR, REVIEW, INFO), rule ID ascending, artifact path ascending, trace ID ascending. The same repository state must produce byte-for-byte equivalent normalized findings, excluding run timestamps and environment metadata. Prefer omitting timestamps from the deterministic core report.

## 5. Exit semantics

- Any ERROR finding => `FAIL`.
- Any unresolved REVIEW finding affecting source admission, association, predicate, fixture, owner evidence or gate state => `REVIEW_REQUIRED`.
- INFO-only findings => `PASS` with coverage warnings explicitly shown.
- A checker crash, unavailable pinned source, partial pagination or unresolved revision => never PASS.
- No result of this checker can set PR01-E exit to PASSED.
- Runtime conformance status is always emitted separately as `NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER`.

## 6. Test vector catalogue

The vectors below define expected checker behavior. They are specifications, not executed tests. “Synthetic mutation” means an isolated in-memory fixture used by a future checker test; it must not be committed into the normative index.

### 6.1 Schema and identity vectors

| Vector | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-001 | Valid v1 index, unique IDs, full SHAs | PASS |
| TV-002 | Duplicate `trace_id` | C02/C03 schema and identity ERROR; FAIL. Do not emit FDR-015 unless a source reference is independently unresolved. |
| TV-003 | Missing required `source_revision` | ERROR / FAIL |
| TV-004 | Short or non-hex SHA | ERROR / FAIL |
| TV-005 | Unknown disposition enum | ERROR / FAIL |
| TV-006 | Unknown field under strict v1 schema | ERROR / FAIL |
| TV-007 | Records not in canonical `trace_id` order | ERROR / FAIL |
| TV-008 | Duplicate JSON object key | ERROR / FAIL |

### 6.2 Source and association vectors

| Vector | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-009 | Baseline 56 pairs; only launch/native_host admitted narrowly | PASS |
| TV-010 | request/native_host changed to ADMITTED | FDR-001 + FDR-002; FAIL |
| TV-011 | launch/native_host broadened to launch success or generic runtime | FDR-003; FAIL |
| TV-012 | firefox_extension added as positive launch producer | FDR-002; FAIL |
| TV-013 | Physical policy Evidence tuple added | FDR-004; FAIL |
| TV-014 | Launch association omits execution_attempt_id | FDR-005; FAIL |
| TV-015 | host_session_id copied into Evidence manifest association | FDR-005 + FDR-006; FAIL |
| TV-016 | Event envelope fields propagated without owning-contract mapping | FDR-006; FAIL |
| TV-017 | Result reference candidate generalized to arbitrary result_id or cross-task association | FDR-020; REVIEW_REQUIRED |

### 6.3 Registration, storage and digest vectors

| Vector | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-018 | evidence.registered@1 has exactly evidence_type, source_type, evidence_digest | PASS |
| TV-019 | evidence.registered@1 gains storage_ref or another field | FDR-007; FAIL |
| TV-020 | Evidence storage_ref is made non-NULL without approved revision | FDR-008; FAIL |
| TV-021 | task_digest is treated as Evidence content_digest | FDR-009; FAIL |
| TV-022 | Result payload_digest is treated as evidence_digest | FDR-009; FAIL |
| TV-023 | Digest string alone is asserted to prove historical bytes | FDR-019; REVIEW_REQUIRED |
| TV-024 | Current Policy Catalog substitutes for missing historical Catalog bytes | FDR-019; REVIEW_REQUIRED |
| TV-025 | Raw request/Result/credential content is proposed for Evidence storage | FDR-008 / FDR-017; FAIL or REVIEW_REQUIRED according to exact claim |

### 6.4 Predicate, status and fixture vectors

| Vector | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-026 | Rejected source pair assigned failed verification status | FDR-010; FAIL |
| TV-027 | Missing authoritative read interpreted as absence and pass | FDR-011; FAIL |
| TV-028 | Unknown Evidence Record version decoded with newest reader | FDR-012; FAIL |
| TV-029 | Profile/Check ID invented or borrowed from Result domain | FDR-012; FAIL |
| TV-030 | Documentation fixture description labelled test-passed without runnable test/result | FDR-013; FAIL |
| TV-031 | Positive fixture added for any rejected source pair | FDR-002 + FDR-013; FAIL |
| TV-032 | Launch positive fixture retains exact admitted source/event/association boundary | PASS as a fixture specification only; not executable test evidence |
| TV-033 | not_applicable inferred from unsupported or unavailable data | FDR-010 / FDR-011; FAIL |

### 6.5 Read-side, owner and gate vectors

| Vector | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-034 | Generic RO-UoW contract claimed as proof of concrete adapter conformance | FDR-018; REVIEW_REQUIRED |
| TV-035 | Independent connection or cross-snapshot cache used for authoritative reader | FDR-011 / FDR-018; FAIL |
| TV-036 | Owner role silently replaced by fabricated named person | FDR-017; REVIEW_REQUIRED |
| TV-037 | Retention duration/backend/deletion policy asserted without owner evidence | FDR-017; REVIEW_REQUIRED |
| TV-038 | GE-01 or GE-06 blocker removed without accepted evidence | FDR-016; REVIEW_REQUIRED or FAIL if disposition is promoted |
| TV-039 | PR01-E marked PASSED while GE-01/02/05/06/07/08/09/10 remain blocked/not established | FDR-014; FAIL |
| TV-040 | Index omits one type/pair or fixture family but no contradictory admission exists | FDR-022; INFO coverage gap; cannot claim complete coverage |
| TV-041 | Documentation consistency PASS described as runtime conformance PASS | FDR-023; INFO/category error; runtime gate remains open |
| TV-042 | Pinned source artifact unavailable or anchor cannot be resolved | FDR-015; REVIEW_REQUIRED; dependent claim cannot pass |

### 6.6 Determinism and fail-closed vectors

| Vector | Synthetic condition | Expected result |
|---|---|---|
| TV-043 | Same input repository state evaluated twice | Identical normalized report |
| TV-044 | Input file order changes but semantic records do not | Same normalized report after canonical sorting |
| TV-045 | Pinned source revision changes without re-review | FDR-015; REVIEW_REQUIRED |
| TV-046 | Partial source retrieval or API timeout | No PASS; REVIEW_REQUIRED |
| TV-047 | Checker encounters unknown rule ID or unsupported schema version | ERROR / FAIL |
| TV-048 | Checker cannot distinguish fixture specification from executable test evidence | ERROR / FAIL-safe |
| TV-049 | Checker proposes to auto-fix or rewrite an index disposition | Prohibited behavior; test must fail |
| TV-050 | All documentation checks pass while runtime adapter proof remains absent | Documentation consistency PASS; runtime conformance remains NOT ESTABLISHED; PR01-E NOT PASSED |
| TV-051 | PR01-F trace/rule ID is treated as an Evidence Profile/Check or producer ID | FDR-021; REVIEW_REQUIRED and correct the identifier namespace |



## 6.7 PR01-F.5.1 supplemental matrix and boundary vectors

The following vectors supplement TV-001–TV-051. They are specification cases, not executed tests. The F6 identifiers are retained as review trace identifiers so the remediation can be audited without renumbering the original catalogue.

| Supplemental ID | Synthetic condition | Required assertion | Expected result |
|---|---|---|---|
| F6-TV-001 | Duplicate trace_id; every source reference is otherwise valid | C02/C03 rejects duplicate identity; no source-reference finding is fabricated | ERROR / FAIL |
| F6-TV-002 | Independently mutate each of the 56 source-pair dispositions | FDR-001 reports exact EvidenceType, source_type, expected and observed values; unchanged baseline is a no-finding control | Unauthorized mutation: ERROR / FAIL; unchanged control: PASS |
| F6-TV-003 | For each of the 55 rejected pairs, independently add a positive fixture and a positive registration path | FDR-002 detects both prohibited positive claims for every rejected pair; no pair is omitted from generated cases | ERROR / FAIL |
| F6-TV-004 | Change launch exception event name, event version, producer scope or replace exact failure event with generic launch-success claim | FDR-003 detects each scope expansion; exact admitted event remains a no-finding control | ERROR / FAIL for expansion; PASS for exact control |
| F6-TV-005a | Launch tuple omits task_id | FDR-005 identifies missing field | ERROR / FAIL |
| F6-TV-005b | Launch tuple omits execution_attempt_id | FDR-005 identifies missing field | ERROR / FAIL |
| F6-TV-005c | Launch tuple adds result_id | FDR-005 identifies unauthorized field | ERROR / FAIL |
| F6-TV-005d | host_session_id promoted from event envelope into Evidence manifest | FDR-005 and FDR-006 identify boundary violation | ERROR / FAIL |
| F6-TV-006a | Complete authoritative query returns no matching row | Treat as missing required record; never infer a positive predicate or definitive failure without an approved rule | Unverified; no PASS |
| F6-TV-006b | Store/service unavailable | Preserve unavailable state; do not report record absence | REVIEW_REQUIRED; no PASS |
| F6-TV-006c | Multiple authoritative matches / ambiguous identity | Do not select first/latest/closest | REVIEW_REQUIRED; no PASS |
| F6-TV-006d | Query result is incomplete or truncated | Mark read incomplete; dependent claim blocked | REVIEW_REQUIRED; no PASS |
| F6-TV-006e | Unsupported or corrupt representation | Do not coerce or normalize | REVIEW_REQUIRED; no PASS |
| F6-TV-006f | Logical snapshot invalidated | Discard all reads from that snapshot; no partial reuse | REVIEW_REQUIRED; no PASS |
| F6-TV-007a | Authoritative reader uses an independent database connection | FDR-018 blocks conformance claim | REVIEW_REQUIRED or ERROR according to whether the document asserts proven conformance |
| F6-TV-007b | Reader is not enlisted in the same RO-UoW | FDR-018 blocks conformance claim | REVIEW_REQUIRED or ERROR according to claim |
| F6-TV-007c | Cached authoritative value is reused across snapshots | FDR-011/FDR-018 detect cross-snapshot reuse | ERROR / FAIL for asserted conformance |
| F6-TV-008a | Source artifact not found | Preserve exact path and dependent trace IDs | FDR-015 REVIEW_REQUIRED |
| F6-TV-008b | Fetched blob SHA differs from pinned SHA | Report expected/observed SHA; do not silently re-pin | FDR-015 REVIEW_REQUIRED |
| F6-TV-008c | Source revision changed | Require explicit source-drift review | FDR-015 REVIEW_REQUIRED |
| F6-TV-008d | Required heading/anchor missing | Report exact unresolved anchor | FDR-015 REVIEW_REQUIRED |
| F6-TV-008e | Required table/row key missing | Report exact unresolved row key | FDR-015 REVIEW_REQUIRED |
| F6-TV-008f | Retrieval response partial, pagination incomplete or timed out | Do not treat partial content as complete source | FDR-015 REVIEW_REQUIRED |
| F6-TV-009a | Canonical blocker removed | Report missing blocker and affected claims | FDR-016 REVIEW_REQUIRED |
| F6-TV-009b | Canonical blocker downgraded without accepted evidence | Report disposition transition | FDR-016 REVIEW_REQUIRED |
| F6-TV-009c | Owner role removed or replaced without source-backed decision | Do not infer successor | FDR-016 REVIEW_REQUIRED |
| F6-TV-009d | Blocked disposition promoted without linked accepted evidence | Do not accept promotion | FDR-016 REVIEW_REQUIRED or ERROR if a normative gate is asserted passed |
| F6-TV-010a | Capability asserted without owner attestation | No capability inference | FDR-017 REVIEW_REQUIRED |
| F6-TV-010b | Retention duration asserted without owner attestation | No duration inference | FDR-017 REVIEW_REQUIRED |
| F6-TV-010c | Backend or deletion rule asserted without owner attestation | No implementation fact inferred | FDR-017 REVIEW_REQUIRED |
| F6-TV-010d | Owner evidence absent or contradictory | Preserve unresolved/contradictory state | FDR-017 REVIEW_REQUIRED |
| F6-TV-011 | Evaluate each of GE-01 through GE-10 with one required gate blocked/not established at a time | Any prohibited PR01-E PASSED assertion is detected; all gate references are accounted for | FDR-014 ERROR / FAIL |
| F6-TV-012 | Omit each FDR-022 coverage dimension independently | Report exact dimension, covered, required, missing; unknown denominator remains unknown | INFO gap only when inputs complete; otherwise REVIEW_REQUIRED |
| F6-TV-013 | Present INFO-only documentation report as runtime conformance or Evidence verification PASS | FDR-023 category separation is enforced | Category error; runtime remains NOT ESTABLISHED |
| F6-TV-014 | All pinned sources completely resolved, baseline unchanged, no findings | Checker may report documentation consistency PASS only | PASS; runtime remains NOT ESTABLISHED and PR01-E NOT PASSED |

For F6-TV-006 and F6-TV-007, an inability to prove the concrete read-side condition must never be converted to `failed` Evidence status or a proof of absence. The documentation checker can inspect only declared documentation evidence; it cannot establish actual database snapshot behavior.

## 6.8 Exhaustive source-pair generation and exact exception semantics

The 56 source-pair cases are generated from the authoritative eight EvidenceTypes and seven source_type values in the pinned AUTH-30.2 source. The generator must derive the Cartesian product from that source artifact; it must not maintain a second manually curated list.

For FDR-001:
1. Establish the exact 56-pair baseline from AUTH-30.2.
2. For each pair, create an isolated synthetic mutation changing its disposition.
3. Assert exact before/after reporting for every unauthorized change.
4. Include unchanged-baseline controls for all pairs.
5. Do not classify a change as approved merely because the modified index and a modified secondary copy agree; only an authorized normative source revision can change the baseline.

For FDR-002:
1. Generate cases for each of the 55 rejected pairs.
2. For every pair, test a positive fixture claim and a positive registration-path claim independently.
3. Assert that no rejected pair can be admitted by fixture presence, traceability record presence, source label, digest match or event existence.
4. Preserve the sole narrow exception: launch + native_host + exact `execution.start_failed@1`, with exact `task_id + execution_attempt_id` association. It is not a general launch allowlist.

The minimum generated case counts are: 56 isolated FDR-001 disposition mutations; 56 unchanged-pair controls; and 110 FDR-002 prohibited-claim cases (55 rejected pairs × 2 claim classes: positive fixture and positive registration path). These 222 cases are derived from the pinned matrix and claim classes, not maintained as a separate hand-written list. Print expected and observed generated counts in the test report so omissions are detectable.

## 6.9 Finding aggregation, dependency blocking and false-positive controls

The checker uses the following single precedence rule:

1. **FAIL:** one or more ERROR findings exist.
2. **REVIEW_REQUIRED:** no ERROR exists, but one or more unresolved REVIEW findings affect a normative claim, source/association, predicate, fixture, owner evidence or gate; this also applies whenever a required input is unavailable or incomplete.
3. **PASS:** no ERROR or blocking REVIEW exists, all required inputs were completely retrieved, and any INFO findings are explicitly listed in the human-readable and machine-readable reports.

Additional constraints:
- INFO-only PASS must be labelled `documentation consistency PASS`; it is not a claim of complete coverage if any dimension has missing items.
- Any unavailable or partial input must not be downgraded to INFO.
- Every unresolved source reference blocks all dependent positive claims; unrelated independent checks may still run, but the final result cannot be PASS if a required dependency remains unresolved.
- Multiple findings are retained; a higher-severity finding does not erase lower-severity findings.
- A complete query returning no row is distinct from an unavailable/incomplete query. Neither may establish verified unless an approved predicate explicitly supports the conclusion.
- An exact launch special-case fixture and an exact in-contract Result semantic reference are negative controls against false positives.
- A source revision change is a review finding, not an automatic re-pin or silent acceptance.
- Prose fixture, runnable test artifact, captured execution result and CI evidence are four distinct evidence levels; none may be inferred from another.
- The checker is read-only and must not repair, rewrite, normalize or approve the index or normative sources.
- Runtime conformance output remains `NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER`; PR01-E remains NOT PASSED regardless of documentation result.

## 6.10 F5.1 revision record

This revision:
- corrects TV-002 attribution from FDR-015 to C02/C03 schema/identity validation;
- adds F6-TV-001 through F6-TV-014 supplemental specifications;
- defines matrix-generated exhaustive coverage for all 56 source pairs and both positive-claim classes across the 55 rejected pairs;
- decomposes read-side and source-reference failure modes;
- separates blocker continuity, owner-role continuity and owner-capability evidence;
- defines FDR-022 coverage dimensions and denominators;
- defines deterministic finding aggregation and dependent-claim blocking;
- preserves all FDR definitions, severity assignments and AUTH-30/AUTH-31 decisions.

The supplemental vectors remain specifications. No test runner, checker code, CI workflow or runtime conformance test is implemented or executed by this revision.

## 7. Coverage requirements

The future checker test suite must include:
- at least one positive baseline vector;
- at least one negative vector for every FDR-001 through FDR-014;
- at least one review-required vector for every FDR-015 through FDR-021;
- coverage-report vectors for FDR-022 and FDR-023;
- determinism, unavailable-source and fail-closed vectors;
- explicit proof that the checker never changes normative content or gate state;
- the matrix-driven and supplemental vector requirements in §6.7–§6.9.

A vector passing means only that the checker behaves as specified for that synthetic input. It does not validate the underlying Evidence contract or runtime implementation.

### 7.1 Coverage dimensions and denominators

Coverage must be reported as independent dimensions. Do not collapse these dimensions into one aggregate percentage:

| Dimension | Required denominator | Coverage numerator |
|---|---:|---|
| Source-pair dispositions | 56 exact EvidenceType × source_type pairs | Pairs with a resolved, source-backed disposition record |
| Association relationships | Every distinct association row/relationship explicitly enumerated by the pinned AUTH-30.3 baseline | Relationships with resolved disposition and traceability |
| EvidenceType fixture families | 8 EvidenceTypes | Types with required positive/negative/boundary fixture classification; positive fixture only where already admitted |
| Canonical blockers/gates | GE-01 through GE-10 (10 items) | Items with current disposition and source-backed continuity |
| Rule-to-vector coverage | FDR-001 through FDR-023 (23 rules) | Rules with at least one vector for every required severity/behavior class |
| Pinned source references | Every source/target artifact and anchor referenced by the index | References fully resolved at the exact pinned blob and anchor |

The association denominator must be derived from the pinned AUTH-30.3 artifact; do not invent a numeric row count or substitute the number of EvidenceTypes. If the source cannot be completely retrieved or parsed, report REVIEW_REQUIRED and an unknown denominator, not zero or complete.

For each dimension report `covered`, `required`, `missing`, and `status`. A missing dimension must remain visible even if other dimensions are complete. INFO coverage gaps may coexist with documentation consistency PASS only when all required inputs were completely retrieved and the report explicitly lists the gaps; no complete-coverage claim is permitted while any required item is missing.

A source-pair record being present is not by itself proof that the pair's producer, association, predicate or fixture links are complete. Those relationships are measured in their own dimensions.

## 8. Acceptance criteria for this design stage

1. Checker inputs and non-goals are explicit.
2. Evaluation phases are deterministic and read-only.
3. Output schema and exit semantics distinguish ERROR, REVIEW and INFO.
4. Documentation consistency and runtime conformance are separate.
5. Test vectors cover source admission, association, registration, digest, status, fixture, read-side, owner evidence, gate continuity and determinism.
6. The original 51 vectors and 14 supplemental F6 review vectors are clearly marked as specifications, not executed tests.
7. No runtime code, workflow, schema, Profile/Check, or Evidence admission is changed.
8. PR01-E NOT PASSED and all current blockers are carried forward.
9. The document is committed and read back from PR #102's Draft branch.

## 9. Non-authorization and next step

This specification does not authorize checker implementation, CI workflow changes, automatic repository mutation, runtime Evidence verification, Profile/Check allocation, Executor activation, production side effects, PR merge or Draft-state change.

**Recommended next step:** PR01-F.6 — Independent Review of the Traceability Checker Specification and Vector Coverage. Review all 23 FDR rules against the 51-vector suite, identify any uncovered rule/ambiguous expected outcome, and only then decide whether a documentation-only checker implementation can be separately scoped.
