# PR01-F.6 — Independent Review of Traceability Checker Specification and Vector Coverage

**Status:** Independent review complete; F5 design acceptance NOT PASSED pending bounded revision.  
**Workstream:** PR01-F — Contract Integration and CI Design.  
**Target:** PR #102 Draft, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`.  
**Review basis:** F5 checker specification and TV-001–TV-051; FDR-001–FDR-023; AUTH-30.2, AUTH-30.3, AUTH-30.6, AUTH-30.7 and AUTH-31.5.  
**Change class:** Documentation-only review. No checker implementation, CI workflow, runtime change, source admission, association, Profile/Check allocation, gate promotion or merge.

---

## 1. Executive decision

**F5 is directionally sound but is not yet sufficiently precise to authorize a documentation-only checker implementation design.**

The review confirms that:
- all 23 FDR identifiers are mentioned by at least one F5 vector or coverage requirement;
- all principal contract domains are represented: source admission, association, registration, storage/content, digest separation, status, fixtures, read-side, owner evidence, blocker continuity, gate state, source pinning, identifier namespace, coverage and documentation/runtime separation;
- the F5 boundary correctly states that vectors are specifications, not executed tests;
- the checker is read-only and cannot establish PR01-E runtime conformance or promote its exit gate.

However, nominal rule-ID coverage is not equivalent to adequate behavioral coverage. Several vectors conflate distinct conditions, have ambiguous rule attribution or do not test the complete boundary described by their FDR rule. The following must be corrected before implementation design is authorized:

1. Correct TV-002's rule attribution.
2. Define parameterized/exhaustive matrix coverage for FDR-001 and FDR-002.
3. Split important fail-closed read and reference-resolution conditions into separately asserted cases.
4. Cover blocker, owner-role and owner-capability continuity independently.
5. Define the dimensions and denominators of FDR-022 coverage reporting.
6. Make result aggregation and dependency blocking deterministic when a source is unavailable or a finding is unresolved.
7. Explicitly test that INFO findings cannot be misrepresented as complete coverage or runtime success.

This is a bounded F5 specification-quality issue, not a reason to change any AUTH-30 or AUTH-31 decision.

## 2. Source baseline inspected

The review used the PR #102 branch artifacts and the following exact source revisions:

| Artifact | Blob SHA | Review use |
|---|---|---|
| PR01-F.2 rule catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | Normative FDR-001–FDR-023 definitions |
| AUTH-30.2 source/producer matrix | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | 8 × 7 source-pair baseline |
| AUTH-30.3 association closure | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` | Association and event/manifest separation |
| AUTH-30.6 predicate/status closure | `1073c031189a64b0a81aaaadf5f259b85cc6490d` | Predicate and status semantics |
| AUTH-30.7 fixture/traceability closure | `84f368283da67eef3bff564662bb782a73adc6a1` | Fixture classes and traceability chain |
| AUTH-31.5 integrated gate review | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Current integrated disposition and exit gate |
| F5 checker specification | `b593fd8d6abdcbebdafddd481f824ba19320034c` | Subject of review |

The F5 source baseline remains a pinned review snapshot. A later source revision must trigger source-drift review; this document does not silently rebase or approve changed normative decisions.

## 3. Rule-by-rule coverage determination

| FDR | F5 vector(s) | Review result | Required refinement |
|---|---|---|---|
| FDR-001 | TV-009, TV-010 | PARTIAL | Use a matrix-driven test over all 56 pairs; verify unauthorized changes in both directions and exact before/after reporting. |
| FDR-002 | TV-010, TV-012, TV-031 | PARTIAL | Exercise every one of the 55 rejected pairs against both positive-fixture and positive-registration-path claims. |
| FDR-003 | TV-011 | PARTIAL | Add boundary mutations for event version, event name, generic launch-success claims and broadened producer scope. |
| FDR-004 | TV-013 | PARTIAL | Add per-EvidenceType assertions that no physical association tuple is invented for types whose association is not admitted. |
| FDR-005 | TV-014, TV-015 | PARTIAL | Assert missing task_id, missing execution_attempt_id, added result_id, and host_session_id promotion as distinct cases. |
| FDR-006 | TV-015, TV-016 | PARTIAL | Distinguish event-envelope-only fields from manifest fields and test a purported owner mapping that is absent, ambiguous or points to the wrong owning contract. |
| FDR-007 | TV-018, TV-019 | ADEQUATE AT CATALOG LEVEL | Keep exact-field equality and reject both added and removed/renamed fields. |
| FDR-008 | TV-020, TV-025 | PARTIAL | Separate non-NULL storage_ref, raw content, arbitrary path, remote retrieval and transient-content workarounds. |
| FDR-009 | TV-021, TV-022 | PARTIAL | Add pairwise substitution cases across request/task, authorization, policy, Evidence content and Result digest domains. |
| FDR-010 | TV-026, TV-033 | PARTIAL | Assert all three concepts independently: admission rejection, definitive verification failure and unverified uncertainty. |
| FDR-011 | TV-027, TV-035 | PARTIAL | Split missing, unavailable, ambiguous, incomplete, unsupported, corrupt and snapshot-invalidated reads; none may prove absence or pass. |
| FDR-012 | TV-028, TV-029 | PARTIAL | Test unknown record version, unsupported historical version, invented Profile/Check IDs, cross-domain IDs and version coercion independently. |
| FDR-013 | TV-030, TV-031, TV-032, TV-048 | PARTIAL | Distinguish prose fixture, runnable test artifact, captured execution result and CI evidence. |
| FDR-014 | TV-039 | PARTIAL | Derive the gate result from the complete required-gate set, not only a fixed subset in a prose example. |
| FDR-015 | TV-042, TV-045, TV-046 | PARTIAL | Distinguish missing artifact, wrong blob SHA, missing heading, missing row/anchor, partial retrieval and source-revision drift. |
| FDR-016 | TV-038 | PARTIAL | Independently test disappearance/downgrade of blocker, owner role and blocked disposition, with and without linked accepted evidence. |
| FDR-017 | TV-036, TV-037 | PARTIAL | Add unsupported capability and owner-attestation cases; retain separate identity, retention, backend and deletion assertions. |
| FDR-018 | TV-034, TV-035 | PARTIAL | Explicitly test cross-snapshot cache reuse, reader outside the enlisted UoW, second connection and snapshot invalidation. |
| FDR-019 | TV-023, TV-024 | PARTIAL | Separate digest-string-only, current-state substitution, missing historical bytes and inability to recompute exact bytes. |
| FDR-020 | TV-017 | PARTIAL | Test arbitrary result_id, cross-task reference, cardinality broadening and missing owning-contract permission separately. |
| FDR-021 | TV-051 | ADEQUATE AT CATALOG LEVEL | Preserve explicit namespace separation; add no domain identifier or allocation authority. |
| FDR-022 | TV-040 | INSUFFICIENT | Define independent coverage denominators for source pairs, associations, fixture families, blockers and gates. |
| FDR-023 | TV-041, TV-050 | PARTIAL | Ensure a documentation PASS and an INFO category warning cannot be rendered as runtime conformance or complete Evidence verification. |

“Adequate at catalog level” means the rule's central distinction is represented; it does not mean an executable test exists or has passed. All F5 vectors remain design specifications.

## 4. Defects and ambiguities requiring correction

### 4.1 TV-002 has incorrect rule attribution

TV-002 describes a duplicate `trace_id`, but assigns FDR-015 or a schema failure. FDR-015 is specifically about unresolved source references, revisions and anchors. Duplicate identity is an index schema/identity invariant and must not be reported as a source-reference finding.

**Required correction:** assign TV-002 to the index schema/identity validation phase (C02/C03) and the corresponding schema validation failure. Do not emit FDR-015 unless a source reference is independently unresolved.

### 4.2 FDR-001 and FDR-002 need matrix-driven coverage

The source baseline has 56 exact EvidenceType × source_type pairs: one narrowly conditional launch/native_host case and 55 rejected pairs. A single request/native_host mutation cannot demonstrate that the checker detects every unauthorized disposition change.

**Required correction:**
- Define a table-driven mutation for each of the 56 pairs under FDR-001.
- For FDR-002, exercise all 55 rejected pairs against both positive fixture and positive registration claims.
- Assert that the sole conditional launch/native_host admission remains limited to exact `execution.start_failed@1`; do not treat the matrix cell as a general allowlist.
- Include a control case proving that an unchanged baseline does not produce a false positive.

The expected test count may be generated from the fixed matrix; it must not be hand-maintained as a second source of truth.

### 4.3 FDR-011 and FDR-018 need separate read-side failure modes

TV-027 and TV-035 do not distinguish all relevant read failures. AUTH-30.6 and AUTH-31.5 require missing, unavailable, ambiguous, unsupported, incomplete and invalidated reads to remain unverified and prohibit independent/cross-snapshot authoritative reads.

**Required correction:** add distinct cases for:
- complete query with no matching row;
- unavailable store/service;
- duplicate or ambiguous authoritative matches;
- incomplete or truncated result;
- unsupported/corrupt representation;
- invalidated logical snapshot;
- independent connection;
- cross-snapshot cache reuse;
- authoritative reader not enlisted in the same RO-UoW.

For each case, specify whether the outcome is ERROR/FAIL or REVIEW_REQUIRED, and state explicitly that no case proves absence or produces verified.

### 4.4 FDR-015 source resolution must be decomposed

TV-042 combines unavailable source and unresolved anchor; TV-045 combines changed revision; TV-046 combines partial retrieval/API timeout. These conditions have different observed states and should not collapse into one finding.

**Required correction:** distinguish artifact not found, blob SHA mismatch, revision changed, heading missing, table/row key missing, partial response, pagination incomplete and timeout. A dependent positive claim must be blocked in every case. The report must preserve the exact unresolved reference.

### 4.5 FDR-016 and FDR-017 continuity dimensions are incomplete

FDR-016 covers disappearance/downgrade of a blocker, owner role or blocked disposition. TV-038 only names two blockers and does not independently assert all three dimensions. FDR-017 also includes capability assertions without source-backed owner attestation; TV-036/037 do not cover that dimension explicitly.

**Required correction:** add separate cases for blocker removed, blocker downgraded, owner role removed/replaced, blocked disposition promoted, capability asserted without attestation, and owner evidence that is absent or contradictory. Never infer a named person or capability.

### 4.6 FDR-022 coverage report is underspecified

TV-040 says one type/pair or fixture family may be omitted, but does not define the expected denominators or how a coverage gap is calculated.

**Required correction:** define separate coverage dimensions:
- 56 source-pair dispositions;
- all association rows/relationships required by AUTH-30.3;
- eight EvidenceType fixture families;
- canonical GE-01 through GE-10 gates/blockers;
- FDR-001 through FDR-023 rule-to-vector coverage;
- pinned source artifact and anchor coverage.

A single aggregate percentage must not conceal a missing critical dimension. Coverage gaps remain INFO only where the FDR catalog says INFO, but they must prevent a claim of complete coverage. If an input needed to calculate coverage is unavailable, emit REVIEW_REQUIRED rather than treating it as zero or complete.

### 4.7 Exit aggregation and false-positive policy need a single precedence rule

F5 defines ERROR, REVIEW and INFO behavior, but the future checker specification should state the aggregation rule for multiple findings and dependent claims in one place.

**Required correction:**
1. Any ERROR yields overall FAIL.
2. Otherwise, any unresolved REVIEW that affects a normative claim, source/association, predicate, fixture, owner evidence or gate yields REVIEW_REQUIRED.
3. INFO-only findings may yield documentation consistency PASS only when all required inputs were completely retrieved and the report explicitly lists every coverage gap.
4. Missing/partial inputs must never be treated as INFO-only.
5. No outcome may change PR01-E from NOT PASSED or claim runtime conformance.

## 5. Required supplemental vector set

The following supplemental vectors are required for the next F5 revision. They are specification additions, not executed tests.

| Supplemental ID | Required condition | Expected behavior |
|---|---|---|
| F6-TV-001 | Duplicate trace_id with all source references otherwise valid | Schema/identity ERROR; do not misattribute to FDR-015 |
| F6-TV-002 | Each of 56 source-pair dispositions mutated independently | FDR-001 detects every unauthorized change; unchanged baseline control passes |
| F6-TV-003 | Positive fixture and positive registration path attempted for each of 55 rejected pairs | FDR-002 detects every prohibited pair |
| F6-TV-004 | Launch exception changed by event name/version or broadened to generic launch success | FDR-003 FAIL |
| F6-TV-005 | Each prohibited launch tuple mutation applied independently | FDR-005 FAIL with exact field-level difference |
| F6-TV-006 | Each read failure mode: missing, unavailable, ambiguous, incomplete, unsupported/corrupt, invalidated snapshot | FDR-011 fail-closed; never pass or prove absence |
| F6-TV-007 | Independent connection, unenlisted reader and cross-snapshot cache reuse | FDR-018 blocks concrete conformance claim |
| F6-TV-008 | Source artifact missing, SHA mismatch, revision drift, heading missing, row missing, partial retrieval, pagination incomplete, timeout | FDR-015 REVIEW_REQUIRED; dependent claim blocked |
| F6-TV-009 | Blocker, owner role and blocked disposition each removed/downgraded independently | FDR-016 review/block; no silent continuity break |
| F6-TV-010 | Capability/retention/backend/deletion asserted without accepted owner attestation | FDR-017 REVIEW_REQUIRED |
| F6-TV-011 | All required GE gates evaluated with one blocked gate at a time | FDR-014 FAIL for any prohibited PR01-E PASSED claim |
| F6-TV-012 | Each FDR-022 coverage dimension omitted independently | INFO gap with exact numerator/denominator; no complete-coverage claim |
| F6-TV-013 | INFO-only report presented as runtime conformance or Evidence verification PASS | FDR-023 category error; runtime gate remains open |
| F6-TV-014 | All pinned sources fully resolved, baseline unchanged, no findings | Documentation consistency PASS only; runtime remains NOT ESTABLISHED |

The next F5 revision should preserve TV-001–TV-051 identifiers and add these vectors using a non-colliding stable namespace. If any existing vector's expected outcome changes, document the reason and retain a clear revision history.

## 6. False-positive and false-negative controls

The revised specification must include both positive controls and negative controls:

- An unchanged authoritative baseline must not trigger a drift finding.
- An exact launch special-case fixture must not be rejected merely because it is the only positive registration fixture.
- A Result reference that remains within its exact owning contract must not be mistaken for a general physical association.
- A source revision change must be a review finding, not an automatic rejection or silent acceptance.
- A complete read returning no record must not be confused with an unavailable or incomplete read.
- A prose fixture must not be mistaken for an executable test; a real test without a captured result must not be called passed.
- A documentation consistency PASS must not be confused with Evidence verification or runtime conformance.
- An INFO coverage gap must not be silently dropped from the human-readable summary.

## 7. Revised acceptance criteria for F5

F5 may be considered ready for a separate implementation-design proposal only after all of the following are documented and independently checked:

1. TV-002 attribution is corrected.
2. FDR-001 and FDR-002 have matrix-driven exhaustive test definitions.
3. FDR-011 and FDR-018 distinguish each material read-side failure mode.
4. FDR-015 separates all source/revision/anchor/retrieval failure modes.
5. FDR-016 and FDR-017 cover blocker, owner-role and capability continuity independently.
6. FDR-022 has explicit coverage dimensions and denominators.
7. Result aggregation and dependent-claim blocking are deterministic.
8. False-positive controls and INFO-only behavior are explicit.
9. All FDR-001 through FDR-023 remain covered without changing their authority or severity.
10. The revised F5 is read back from the PR branch and checked against the same pinned AUTH-30/AUTH-31 baselines.

Passing these criteria would authorize only a separately scoped **documentation-only checker implementation design**. It would not itself authorize checker code, CI workflow changes, runtime verification, schema changes, source admission, Profile/Check allocation, Executor activation, production side effects, PR merge or Draft-state change.

## 8. Preserved authoritative decisions and gate

The review makes no change to the following:
- 56 source pairs remain unchanged; only launch + native_host + exact `execution.start_failed@1` remains narrowly admitted.
- Launch Evidence association remains exact `task_id + execution_attempt_id`; `host_session_id` remains event-envelope-only.
- Other EvidenceTypes retain their existing rejected/unadmitted dispositions.
- `evidence.registered@1` remains exactly `evidence_type`, `source_type`, `evidence_digest`; `storage_ref=NULL`.
- Rejected, failed and unverified remain distinct; no EvidenceType is approved for `not_applicable`.
- Fixture descriptions remain specifications, not executable tests.
- Owner evidence, historical bytes, concrete RO-UoW adapter proof, Evidence Record version authority and per-type Profile/Check allocation remain unresolved as recorded by AUTH-31.5.
- **PR01-E Evidence verification exit gate remains NOT PASSED.**
- PR #102 remains Open, Draft and unmerged.

## 9. Conclusion and next step

**PR01-F.6 independent review: COMPLETE. F5 checker specification acceptance: NOT PASSED.**

The next bounded step is **PR01-F.5.1 — Checker Specification Gap Remediation**: amend the existing F5 specification with the corrections and supplemental vectors in this review, then perform readback and a focused acceptance audit. Do not begin checker implementation design until that audit passes.

No runtime code, CI workflow, schema, manifest, event, Evidence admission, Profile/Check identifier, Executor behavior or production side effect is authorized by this review.
