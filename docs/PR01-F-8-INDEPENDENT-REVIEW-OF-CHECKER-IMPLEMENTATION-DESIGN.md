# PR01-F.8 — Independent Review of Checker Implementation Design

- Workstream: WP01 / PR01-F
- Status: REVIEW COMPLETE — F7 DESIGN ACCEPTANCE NOT PASSED
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Reviewed artifact: `docs/PR01-F-7-DOCUMENTATION-ONLY-CHECKER-IMPLEMENTATION-DESIGN.md`
- Reviewed F7 blob SHA: `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea`
- Change class: documentation-only independent architecture review
- Safety posture: no implementation, no workflow change, no runtime verification

## 1. Executive decision

**PR01-F.8 independent review is complete. F7 design acceptance: NOT PASSED.**

F7 establishes a sound high-level read-only architecture and preserves the principal PR01-E boundaries. It is not yet sufficiently implementation-specific to serve as a safe handoff to a future checker implementation plan. Several required F2/F5 contracts are described at a general level but are not mapped into precise parser, phase, finding, serialization, and test-harness requirements.

This is a bounded documentation-design deficiency. It does not indicate that the authoritative Evidence contracts have changed, and it does not justify changing their semantics.

The required next step is **PR01-F.7.1 — Checker Design Gap Remediation**. Correct the gaps below, then conduct a focused acceptance audit. No checker code or CI workflow work is authorized by this review.

## 2. Review baseline and revision integrity

The following artifacts were fetched from the PR #102 head branch and compared with the revisions declared by F7:

| Artifact | Expected blob SHA in F7 | Retrieved blob SHA | Result |
|---|---|---|---|
| PR01-F.1 | `25e6e0e08da303b23ea95c333ae3ed134bb1f3a2` | `25e6e0e08da303b23ea95c333ae3ed134bb1f3a2` | MATCH |
| PR01-F.2 | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | MATCH |
| PR01-F.5 revised | `c324c9723262463fd6fc95e3bdc41ed84e198802` | `c324c9723262463fd6fc95e3bdc41ed84e198802` | MATCH |
| PR01-F.6 | `848c9824adac1a640d1f16c452f81558d887dc9d` | `848c9824adac1a640d1f16c452f81558d887dc9d` | MATCH |
| PR01-F.5.1 | `db15712a08ff35597e880b09dd415f630489e1b7` | `db15712a08ff35597e880b09dd415f630489e1b7` | MATCH |
| AUTH-31.5 | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | MATCH |

All six declared baseline revisions match the retrieved artifacts. No source revision drift was found in this review.

## 3. Findings requiring remediation

### F8-01 — Index parser requirements are not fully mapped to the F2/F5 schema contract

**Severity: REVIEW_REQUIRED**

F2 defines a UTF-8 JSON index with:
- exact schema identifier and schema version;
- duplicate JSON object keys rejected;
- unknown fields rejected for schema version 1;
- exact field types and controlled vocabularies;
- full 40-character Git blob SHAs;
- unique trace IDs and canonical lexicographic record ordering.

F5 C01-C03 separately require JSON parsing, schema/identity validation, duplicate trace-ID rejection and canonical sort validation.

F7 names `DocumentParser` and `IndexValidator`, and generally mentions schema, required fields, vocabularies and references. It does not explicitly carry forward all of the above parser/validator obligations. A future implementer could reasonably build a permissive JSON parser or accept unknown fields and noncanonical ordering while claiming to follow F7.

**Required correction:** add a normative mapping from each F2 index constraint and F5 C01-C03 phase to the responsible F7 module, exact failure classification, and required negative test. Explicitly require duplicate-key detection before ordinary object materialization, unknown-field rejection for v1, full-SHA validation, unique trace IDs, and canonical record ordering.

### F8-02 — F5 C01-C10 evaluation phases are not mapped to F7 modules and outcomes

**Severity: REVIEW_REQUIRED**

F5 defines ten deterministic phases, including separate source-pair reconstruction, association reconstruction, fixture validation, contract-boundary checks, gate continuity, and coverage/report emission. F7 says the RuleEvaluator evaluates FDR-001 through FDR-023 but does not provide a C01-C10-to-module mapping or phase-specific preconditions and failure outcomes.

This omission makes it difficult to verify that the proposed module architecture actually implements every required phase and that a failed prerequisite prevents later positive claims.

**Required correction:** add a phase execution matrix for C01-C10. For each phase specify:
- responsible module(s);
- required complete inputs;
- exact outputs/findings;
- ERROR / REVIEW / INFO behavior;
- whether downstream phases may run;
- dependent claims that must be blocked.

Preserve F5's rule attribution and do not invent a second rule catalog.

### F8-03 — Anchor and reference failure classification is underspecified

**Severity: REVIEW_REQUIRED**

F7 states that missing or ambiguous anchors are REVIEW/ERROR “per rule”, while the F2/F5 contract treats unresolved source references under FDR-015 as blocking review findings, with no dependent positive claim allowed. Other malformed-input cases, such as invalid JSON or invalid schema, are separate ERROR conditions.

Without a precise decision table, an implementation could misclassify an unresolved authority anchor as a hard contract contradiction, or worse, allow a dependent rule to proceed.

**Required correction:** define the classification matrix for:
- missing artifact;
- unavailable or partial retrieval;
- blob SHA mismatch;
- missing anchor;
- duplicate/ambiguous anchor;
- malformed structured content;
- malformed index/schema;
- source anchor resolved but target anchor unresolved.

State the exact FDR/C-phase attribution and dependency-blocking behavior for each. Preserve the distinction between unavailable evidence and a deterministic contradiction.

### F8-04 — Stable finding identity and ordering are not precise enough

**Severity: REVIEW_REQUIRED**

F5 specifies deterministic finding identity derived from rule ID, trace ID and artifact anchor, and defines a stable ordering beginning with severity, then rule ID, artifact path and trace ID. F7 requires a stable finding ID and gives an example ordering, but does not specify the derivation contract or preserve the exact ordering tuple.

This leaves room for findings to change identity between runs or for reports to reorder when severities differ.

**Required correction:** carry forward the exact F5 finding-ID derivation and full ordering tuple, including deterministic tie-breakers. Define behavior when trace ID or anchor is absent, without using timestamps, random values, process IDs, or machine-specific paths.

### F8-05 — Canonical report serialization is not specified sufficiently for byte-identical determinism

**Severity: REVIEW_REQUIRED**

F7 requires byte-for-byte identical machine-readable output for identical inputs but does not define the canonical serialization profile. Stable logical ordering alone does not guarantee byte-identical JSON.

**Required correction:** define or explicitly defer to a named, pinned serialization contract covering at least UTF-8 encoding, object-key ordering, array ordering, escaping, whitespace/indentation, newline convention, numeric representation, and treatment of optional/null fields. Keep operational timestamps and host-specific metadata outside the canonical payload. If the serialization profile is intentionally left to a later implementation plan, F7 must narrow its claim from byte-identical output to deterministic semantic content until that profile is approved.

### F8-06 — The 222-case harness needs a traceable generated-case contract

**Severity: REVIEW_REQUIRED**

F7 correctly states that 222 cases are specifications, not executed tests, and identifies the three component groups (56 mutations, 56 unchanged controls, 110 prohibited positive claims). However, it does not define the stable case identity, input fixture shape, expected output assertion, or explicit link from each generated case to its source-pair row and FDR rule.

**Required correction:** specify a generated-case manifest contract with stable case IDs and explicit fields for source-pair identity, mutation/claim class, baseline revision, expected finding/rule, expected disposition, and vector lineage. The case generator must derive its rows from the pinned 56-pair matrix and 55 rejected-pair set, not from a hand-maintained duplicate list. Keep F6-TV-001 through F6-TV-014 and their subcases separately traceable. No generated case may be described as executed until a real harness run captures results.

### F8-07 — Read-only/no-network boundary needs a precise repository acquisition model

**Severity: REVIEW_REQUIRED**

F7 prohibits external services and production access, while its RepositorySnapshotReader and future CI proposal require a repository snapshot. The design does not explicitly distinguish the trusted checkout/acquisition step from the checker process itself.

**Required correction:** state that the checker consumes an already materialized, immutable local repository snapshot and performs no outbound network access. If a CI checkout action acquires source content, that is a separate platform-controlled step outside the checker process and must use the exact commit SHA. The checker itself must not invoke GitHub APIs, fetch floating refs, follow external links, or resolve remote submodules.

### F8-08 — Test harness and architecture acceptance traceability should be made auditable

**Severity: REVIEW_REQUIRED**

F7 lists test groups and modules, but does not provide a complete traceability table connecting every C-phase, FDR rule, TV vector family, module, and expected report assertion. This is needed to detect orphaned rules or tests that execute without validating the intended result.

**Required correction:** add a cross-reference matrix with at least:
- C01-C10;
- FDR-001 through FDR-023;
- TV-001 through TV-051;
- F6-TV-001 through F6-TV-014 and subcases;
- responsible module;
- required fixture/input;
- expected finding/severity/disposition;
- report assertion;
- whether the test is specified, implemented, executed, or passed.

The matrix must not imply any test has run.

## 4. Areas accepted without change

The following F7 design areas are directionally sound and may be retained:

1. The checker is a read-only documentation consistency consumer, not a runtime Evidence verifier.
2. One immutable repository commit is selected for a run; floating branch reads and silent source re-pinning are prohibited.
3. Missing, unavailable, partial, malformed and pin-mismatched inputs are distinct and cannot be converted to empty successful inputs.
4. Parsing preserves source locations and raw-source provenance.
5. Normalization is constrained and cannot alter normative meaning.
6. Dependency blocking is transitive and prevents dependent positive claims from contributing to PASS.
7. Six coverage dimensions and their denominators are preserved; the AUTH-30.3 denominator must be derived from the complete pinned artifact.
8. ERROR / REVIEW_REQUIRED / PASS precedence is carried forward from F5.1.
9. The 222 generated cases and F6 supplemental vectors are correctly described as future test specifications, not executed results.
10. Future CI is a proposal only and is separate from runtime conformance.
11. Read-only permissions, no production access, no secrets/raw Evidence, no Executor activation, and no automatic mutation are explicit.
12. PR01-E NOT PASSED and PR #102 Open/Draft/unmerged are preserved.

## 5. Review result by dimension

| Dimension | Result |
|---|---|
| Baseline revision integrity | PASS |
| High-level module decomposition | PASS |
| Immutable snapshot and source pin model | PASS WITH DETAIL GAPS |
| F2 schema and F5 C01-C03 parser fidelity | REVIEW_REQUIRED |
| C01-C10 phase-to-module mapping | REVIEW_REQUIRED |
| Anchor/reference failure classification | REVIEW_REQUIRED |
| FDR-001..023 execution mapping | REVIEW_REQUIRED |
| Finding identity and ordering | REVIEW_REQUIRED |
| Canonical deterministic serialization | REVIEW_REQUIRED |
| Six coverage dimensions | PASS |
| 222 generated-case harness contract | REVIEW_REQUIRED |
| F6 supplemental vector traceability | REVIEW_REQUIRED |
| Read-only/no-network acquisition boundary | REVIEW_REQUIRED |
| Aggregation and gate separation | PASS |
| PR01-E and PR #102 safety boundaries | PASS |

## 6. Required F7.1 acceptance criteria

F7.1 remediation may be accepted only when:

1. F8-01 through F8-08 are addressed explicitly, with no normative contract changes.
2. F2 JSON schema constraints and F5 C01-C10 phases map to concrete modules and deterministic outcomes.
3. Every FDR-001 through FDR-023 has an explicit evaluation path and dependency behavior.
4. Finding identity, ordering and canonical serialization are deterministic and testable, or the byte-identical claim is appropriately narrowed.
5. All 222 generated cases have a stable manifest/generation contract and traceable expected assertions.
6. TV-001 through TV-051 and F6-TV-001 through F6-TV-014 remain accounted for without claiming execution.
7. The checker process has no outbound network, production, write, or Executor capability.
8. A focused readback audit confirms the remediation and exact pinned baseline revisions.
9. PR #102 remains Open, Draft and unmerged; PR01-E remains NOT PASSED.

## 7. Preserved authority and non-authorization

This review does not change:
- the 56 AUTH-30.2 source-pair dispositions;
- the sole narrow Launch + `native_host` + exact `execution.start_failed@1` admission;
- exact Launch association `task_id + execution_attempt_id`;
- event-envelope-only status of `host_session_id`;
- AUTH-30.3 association dispositions;
- `evidence.registered@1` exact fields and `storage_ref=NULL`;
- the distinction among rejected, failed and unverified;
- the absence of approved `not_applicable` EvidenceTypes;
- any AUTH-31.5 owner, historical-byte, RO-UoW, Evidence Record version, privacy/retention, or Profile/Check blocker.

**PR01-E Evidence verification exit gate remains NOT PASSED.**

This review authorizes no checker implementation, test execution, CI workflow edit, runtime/schema/manifest/event change, Evidence admission, association widening, Profile/Check allocation, Executor activation, production side effect, PR merge, or Draft-state change.

## 8. Conclusion and next step

**PR01-F.8 independent review: COMPLETE. F7 design acceptance: NOT PASSED.**

Proceed to **PR01-F.7.1 — Checker Design Gap Remediation**, limited to the eight findings in this report. After F7.1 is committed and read back, perform a focused acceptance audit before proposing any implementation plan.

No implementation work should start automatically.
