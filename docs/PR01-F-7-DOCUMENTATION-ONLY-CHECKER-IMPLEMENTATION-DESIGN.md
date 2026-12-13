# PR01-F.7 — Documentation-only Checker Implementation Design

- Workstream: WP01 / PR01-F
- Status: DESIGN PROPOSAL — NOT IMPLEMENTATION AUTHORIZATION
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Inputs: PR01-F.1, F.2, F.3, F.4, F5 (revised), F6, F5.1 acceptance audit, and AUTH-31.5
- Change class: documentation-only architecture and implementation-boundary design
- Safety posture: read-only, fail-closed, deterministic; no runtime Evidence verification

## 1. Executive decision

This document defines a proposed implementation architecture for a future **documentation consistency checker**. It translates the accepted F5.1 specification into module boundaries, data flow, input-integrity rules, parsing and evaluation responsibilities, report contracts, test-harness design, and a future CI integration proposal.

**This document does not implement or authorize implementation of the checker.** It does not authorize workflow edits, runtime Evidence verification, source or association admission, Profile/Check allocation, schema or manifest changes, Executor activation, production access, PR merge, or Draft-state change.

The checker described here can evaluate whether a pinned set of repository documents is internally consistent with already approved contract artifacts. It cannot establish that runtime behavior conforms, that historical bytes exist, that an owner capability exists, or that an Evidence verification gate has passed.

## 2. Authoritative baseline and design inputs

The following exact revisions were retrieved from the PR #102 head branch before this design was authored:

| Artifact | Blob SHA |
|---|---|
| PR01-F.1 Contract Integration Architecture and Traceability Model | `25e6e0e08da303b23ea95c333ae3ed134bb1f3a2` |
| PR01-F.2 Traceability Index Schema and Contract Drift Rule Catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` |
| PR01-F.5 revised Checker Specification and Test Vector Design | `c324c9723262463fd6fc95e3bdc41ed84e198802` |
| PR01-F.6 Independent Review | `848c9824adac1a640d1f16c452f81558d887dc9d` |
| PR01-F.5.1 Remediation Acceptance Audit | `db15712a08ff35597e880b09dd415f630489e1b7` |
| AUTH-31.5 Evidence Verification Integration and Exit-Gate Review | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` |

The pinned source set and exact anchors are inputs, not mutable defaults. The implementation must also consume the authoritative AUTH-30.2 through AUTH-30.7 and applicable AUTH-31.x artifacts at the exact revisions recorded by the accepted traceability index. The table above is not a substitute for the complete pinned-source inventory in that index.

Precedence is unchanged: a checker specification, traceability index, generated report, or CI result cannot override an authoritative contract decision. Missing, stale, ambiguous, contradictory, or incompletely retrieved authority must block dependent positive claims and surface a finding.

## 3. Product boundary and non-goals

### 3.1 Permitted checker responsibility

The proposed checker may:

1. Read a declared repository revision and its declared document inputs.
2. Verify source revision identity, required file presence, and anchor/reference resolution.
3. Parse the traceability index and rule catalog under their documented schema.
4. Evaluate deterministic documentation-level consistency rules FDR-001 through FDR-023.
5. Evaluate the original TV-001 through TV-051 and supplemental F6-TV-001 through F6-TV-014 when supplied as test fixtures.
6. Report coverage dimensions, findings, dependency blocking, and a bounded documentation-consistency disposition.
7. Exit with a deterministic process status derived from the documented aggregation policy.

### 3.2 Prohibited responsibility

The checker must not:

- read production databases, user data, Evidence payloads, credentials, tokens, or external services;
- invoke an Executor, Host adapter, application workflow, or runtime verifier;
- infer owner capability, historical byte availability, retention, or implementation conformance from documentation wording;
- create, repair, rewrite, normalize, approve, or delete source documents or index records;
- auto-pin a changed source revision, auto-admit a source pair, or auto-create an association;
- allocate Evidence Record versions, Profile IDs, Check IDs, verifier IDs, or domain identifiers;
- generate or claim runtime positive fixtures;
- alter PR state, branches, tags, workflow files, or release artifacts.

The checker is a read-only consumer. It must not possess write credentials or mutation-capable repository permissions.

## 4. Proposed logical architecture

The implementation is divided into small, independently testable components. These are proposed software module names only; they are not domain identifiers or approved runtime schema fields.

| Component | Responsibility | Required invariant |
|---|---|---|
| `RunCoordinator` | Establish one run context, options, pinned revision and deterministic output location | One immutable input revision per run |
| `RepositorySnapshotReader` | Read repository files at the requested commit; expose bytes and resolved paths | No floating branch reads after snapshot selection |
| `SourcePinVerifier` | Compare actual blob identities with expected pins | Never auto-update pins |
| `InputInventory` | Check required artifacts and classify complete, missing, unavailable, or malformed inputs | Unknown is not empty; partial is not complete |
| `DocumentParser` | Parse supported Markdown tables, headings, identifiers and structured index data | Preserve source text and source locations |
| `AnchorResolver` | Resolve declared heading/anchor and table-row references | Ambiguous or missing anchors are REVIEW/ERROR per rule |
| `IndexValidator` | Validate traceability record shape, required fields, controlled vocabularies and references | Invalid identity/schema is ERROR |
| `RuleCatalogLoader` | Load the pinned FDR catalog and its severity/dependency metadata | Unknown rules are not silently ignored |
| `RuleEvaluator` | Evaluate FDR rules against immutable parsed inputs | Pure deterministic evaluation |
| `CoverageCalculator` | Calculate each independent coverage dimension and denominator | Never invent a denominator |
| `DependencyResolver` | Mark findings/claims blocked by unresolved prerequisite findings | Blocked is not PASS or FAIL evidence |
| `FindingAggregator` | Apply the F5.1 precedence and classify final disposition | ERROR dominates; REVIEW cannot be hidden |
| `ReportSerializer` | Emit machine-readable and human-readable reports | Stable ordering and serialization |
| `ExitCodeMapper` | Map final disposition to process exit code | No success code for incomplete required inputs |

The modules are logical boundaries, not a mandated programming language, package layout, CLI syntax, or dependency selection. Those choices belong to a separately authorized implementation plan.

## 5. Input contract and immutable run snapshot

### 5.1 Required input classes

A run consumes the following declared input classes:

- repository identity and one immutable commit SHA;
- traceability index and its declared schema/version;
- FDR-001 through FDR-023 rule catalog;
- pinned authoritative source artifacts and target artifacts;
- required source/anchor inventory and expected blob SHAs;
- test-vector definitions and fixture data, when running the checker test harness;
- an explicit checker-specification revision.

The exact file paths and source pins must come from the accepted index and its pinned-source records. The implementation must not guess missing paths from filenames or silently substitute the default branch.

### 5.2 Snapshot procedure

1. Validate that the requested repository revision is an immutable commit identifier.
2. Resolve every required input at that commit, never by repeatedly reading a moving branch name.
3. Record each file's repository path, blob SHA, byte length, retrieval outcome, and parser status.
4. Compare every declared source pin with the actual blob SHA.
5. Resolve declared anchors against the same retrieved file bytes.
6. Freeze the resulting in-memory input inventory for the remainder of the run.
7. If any required input is missing, unavailable, truncated, undecodable, or inconsistent with its declared pin, preserve that condition explicitly and block dependent claims.

No fallback to a different branch, latest revision, local cache of unknown provenance, or prior run's parsed content is permitted. A source revision change is a review finding requiring a reviewed pin update; it is not automatically accepted or rejected as a domain decision.

### 5.3 Completeness states

Input acquisition must distinguish at least:

- `COMPLETE`: every required input was retrieved and validated;
- `MISSING`: the declared artifact does not exist at the selected revision;
- `UNAVAILABLE`: retrieval could not be completed;
- `PARTIAL`: only part of a required artifact or required page/range was retrieved;
- `PIN_MISMATCH`: retrieved content does not match its declared immutable pin;
- `MALFORMED`: bytes were retrieved but cannot be parsed under the declared input contract.

These are acquisition states, not Evidence verification statuses. None may be converted to an empty artifact or a successful absence check.

## 6. Parsing, normalization and source-location model

### 6.1 Parsing

Parsing is limited to structures required by the accepted F2/F5 specifications: document headings and anchors, Markdown tables, traceability-index records, controlled identifiers, rule declarations, and explicitly defined structured blocks.

The parser must retain raw source bytes and source locations. Each parsed value must carry provenance sufficient to report the source path, blob SHA, line range, table/row identity where available, and anchor. A parser failure must produce an explicit finding rather than silently dropping the affected row.

### 6.2 Constrained normalization

Normalization may be used only to compare syntactic representations where the specification explicitly permits it, such as line-ending handling or a documented anchor slug algorithm. It must not alter or infer normative meaning.

The checker must not:
- equate different disposition words without an explicit controlled-vocabulary mapping;
- treat case, punctuation, whitespace, or Markdown formatting changes as semantically irrelevant unless the rule explicitly defines that comparison;
- infer a missing source pair, association, producer, predicate, owner, or gate disposition;
- rewrite source documents to match a parsed representation.

Every comparison must identify whether it is byte-exact, identifier-exact, anchor-resolved, or rule-defined semantic comparison.

### 6.3 Duplicate and ambiguous input handling

Duplicate trace IDs, duplicate authoritative rows where uniqueness is required, multiple anchor matches, conflicting source pins, or ambiguous rule matches must be surfaced. The checker must not choose the first match or use file ordering to resolve normative ambiguity.

## 7. Rule evaluation and dependency model

### 7.1 Deterministic evaluation

Each FDR rule is evaluated against a fixed input snapshot and produces zero or more normalized findings. Evaluation must be a pure function of:
- checker specification revision;
- immutable repository commit;
- pinned source artifacts;
- parsed index and rule catalog;
- explicit run options that are themselves recorded.

The same inputs and options must yield byte-for-byte identical machine-readable output after excluding explicitly designated non-deterministic execution metadata. Prefer omitting wall-clock timestamps from the canonical report; if operational metadata is included, isolate it from the deterministic report payload.

### 7.2 Rule record execution metadata

The implementation should consume the existing F2/F5 rule definitions rather than inventing a second source of rule truth. Internally, a rule evaluation may track:
- rule ID;
- declared severity;
- required input references;
- evaluated / blocked / not-evaluated state;
- finding identifiers;
- source locations;
- dependent claims;
- vector references.

Any execution metadata is report-internal and must not be written back to the authoritative rule catalog.

### 7.3 Dependency blocking

A rule whose required source, anchor, or prerequisite is unresolved must not be evaluated as though the missing prerequisite were false or absent. It must yield a blocked/not-evaluated result with an explicit dependency finding.

A blocked positive claim cannot contribute to PASS. Dependency blocking must be transitive where a downstream claim relies on an unresolved upstream claim. The report must retain both the root cause and affected dependent claims, without multiplying one root cause into misleading independent domain failures.

### 7.4 Exhaustive source-pair constraints

The accepted F5.1 design requires future test coverage of:
- 56 independent source-pair disposition mutation cases;
- 56 unchanged-pair baseline controls;
- 110 prohibited positive-claim cases from 55 rejected pairs × two claim classes;
- 222 generated cases in total.

These 222 cases are **test specifications only**. They have not been executed by this design activity and must not be represented as passed tests.

The evaluator must preserve the exact single narrow admission: Launch + `native_host` + exact `execution.start_failed@1`. Its association remains exact `task_id + execution_attempt_id`; `host_session_id` remains event-envelope-only. No other pair or association may be generalized from it.

## 8. Coverage calculation

Coverage is reported as independent dimensions, each with `covered`, `required`, `missing`, and `status`:

1. Source-pair dispositions: denominator 56.
2. Association relationships: denominator derived from the complete pinned AUTH-30.3 artifact; never guessed.
3. EvidenceType fixture families: denominator 8.
4. Canonical blockers/gates: denominator GE-01 through GE-10 (10).
5. Rule-to-vector coverage: denominator FDR-001 through FDR-023 (23).
6. Pinned source references: denominator all source/target artifact and anchor references declared by the index.

If the AUTH-30.3 artifact cannot be completely retrieved or parsed, the association denominator is unknown and coverage is REVIEW_REQUIRED; it must not be reported as zero or complete.

Coverage presence does not imply semantic approval, implementation proof, or runtime conformance. INFO-only gaps may be reported alongside documentation-consistency PASS only when all required inputs are complete and every gap is explicitly listed. No complete-coverage claim is allowed while a required item is missing.

## 9. Finding and report contracts

### 9.1 Normalized finding

The machine-readable report should preserve the F5 normalized finding contract. At minimum each finding includes:
- stable finding ID;
- rule ID and severity;
- disposition / evaluation state;
- artifact path and pinned blob SHA;
- source anchor and line range when available;
- trace ID when applicable;
- expected and observed values, with sensitive/raw payloads excluded;
- root-cause and dependency references;
- vector reference(s), where applicable;
- concise explanation and remediation ownership category (not a fabricated individual).

The implementation must not add raw Evidence bytes, user content, secrets, tokens, or credentials to findings.

### 9.2 Machine-readable report

The report contains:
- report schema/version for the checker output only;
- checker specification revision;
- repository identity and immutable commit SHA;
- pinned-input inventory and retrieval completeness;
- rule execution summary;
- findings in deterministic order;
- coverage dimensions;
- dependency-blocked claims;
- final documentation-consistency disposition;
- process exit classification.

The report schema/version is a checker-report concern only. It must not be confused with or reused as an Evidence Record format/version.

### 9.3 Human-readable report

The human report must summarize:
1. final disposition and its exact scope;
2. ERROR, REVIEW and INFO counts;
3. missing/unavailable/pin-mismatched inputs;
4. highest-level root causes and blocked dependent claims;
5. all six coverage dimensions;
6. INFO-only gaps;
7. explicit non-claims: no runtime conformance, no Evidence verification, no PR01-E gate pass.

Both reports must use stable ordering (for example, rule ID, artifact path, anchor, trace ID, finding ID) so repeated runs are diffable.

## 10. Aggregation and process exit semantics

The final aggregation follows the accepted F5.1 precedence:

1. Any ERROR finding => `FAIL`.
2. Otherwise, any REVIEW finding that affects a normative claim, admission, association, predicate, fixture, source pin, or gate disposition => `REVIEW_REQUIRED`.
3. Otherwise, PASS is permitted only when all required inputs are complete and validated.
4. INFO findings may coexist with PASS only when explicitly listed; INFO must not be described as complete coverage or runtime conformance.
5. Any incomplete, unavailable, partial, malformed, or pin-mismatched required input prevents PASS.

A proposed process mapping is:
- exit 0: documentation-consistency PASS;
- exit 1: FAIL (one or more ERROR findings);
- exit 2: REVIEW_REQUIRED or required-input incompleteness;
- exit 3: checker invocation/configuration failure before a valid report can be produced.

This numeric mapping is a proposed CLI contract, not an existing repository convention. It must be confirmed against the implementation environment before code is authorized. A tool crash must never be translated to exit 0.

The word PASS must always be qualified as **documentation-consistency PASS**. It does not mean Evidence verification passed, runtime conformance passed, any EvidenceType is ready, or PR01-E exited.

## 11. Test-harness design

The future test harness should be deterministic, hermetic, and repository-local. It must use synthetic documentation fixtures and controlled repository snapshots only; it must not connect to production systems or use real Evidence payloads.

### 11.1 Required test groups

- Schema and identity validation, including the corrected TV-002 attribution.
- Source-pair exhaustive mutation and unchanged controls (the 112 FDR-001 cases).
- Rejected-pair positive fixture and positive registration claim rejection (110 FDR-002 cases).
- Association, registration envelope, `storage_ref=NULL`, digest-domain and status semantics.
- Read-side distinctions: complete-empty versus unavailable, incomplete, invalidated, ambiguous, duplicate, interrupted, and unsupported.
- Source revision, blob pin, anchor, retrieval and pagination completeness.
- Blocker, owner-role and capability continuity.
- Coverage denominator integrity and INFO-only visibility.
- Deterministic output ordering and repeatability.
- Dependency blocking and aggregation precedence.
- Negative tests proving no source/index/workflow mutation and no network/production access.

The F6-TV-001 through F6-TV-014 supplemental vectors and their defined subcases must remain represented. They supplement, rather than replace, the original TV-001 through TV-051 identifiers.

### 11.2 Test result discipline

A vector is not passed merely because it is documented or loaded. A future implementation report must distinguish:
- specified;
- implemented in the harness;
- executed;
- passed;
- failed;
- blocked/not executed.

No result may be inferred from a missing test result. The 222 generated cases and F6 supplemental vectors remain unexecuted until an authorized implementation and actual test run produce reproducible evidence.

## 12. Future CI integration proposal (not a workflow change)

After a separate implementation authorization and independent review, a future CI job may run the checker against the commit under review using read-only repository contents. The proposed job should:

1. pin the checker and its specification revision;
2. check out one immutable commit;
3. provide no write token, secret, production credential, or deployment permission;
4. run only documentation parsing and consistency evaluation;
5. publish machine-readable and human-readable reports as build artifacts;
6. fail the job for ERROR and for REVIEW_REQUIRED according to the documented exit mapping;
7. preserve INFO findings in the report;
8. avoid automatic commits, pull-request edits, label changes, merges, deployments, or Executor actions.

The CI job must be separate from runtime conformance tests. A future runtime test pipeline, if ever authorized, requires its own owner-backed contracts, per-type approved Profiles/Checks, adapter proof, exact fixtures, privacy controls, and independent gates. No such pipeline is specified as ready here.

No workflow file is changed by this proposal.

## 13. Security, privacy and operational controls

- Read-only filesystem and repository access; no write credential.
- No production database, network endpoint, Host process, or Executor access.
- No secrets or raw Evidence content in inputs, logs, reports, or artifacts.
- Bounded input sizes and parser resource limits to avoid untrusted-document resource exhaustion.
- Treat repository document text as data, never as executable instructions.
- Reject unexpected file types and external references unless explicitly declared by the pinned input contract.
- Avoid following symlinks or paths outside the repository snapshot.
- Deterministic report generation; no hidden environment-dependent policy.
- Preserve raw source locations so reviewers can independently reproduce each finding.

These are design requirements; no security control is claimed implemented or tested by this document.

## 14. Implementation readiness and staged authorization

The checker implementation must not begin solely because this design exists. The following separate gates are required:

1. Independent review of this F7 architecture and its consistency with F2/F5/F5.1.
2. Approval of a bounded implementation plan, language/runtime, dependency policy, CLI contract and report schema.
3. Explicit authorization for documentation-only checker code, with a read-only permission model.
4. Implementation and unit tests against all specified vectors, including 222 generated cases and F6 supplemental vectors.
5. Independent review of actual test evidence, deterministic repeatability, fail-closed behavior and no-mutation guarantees.
6. Separate approval before any CI workflow edit.
7. Runtime conformance remains independently gated by AUTH-31.5 prerequisites and must not be inferred from checker success.

If any stage reveals an authoritative-source ambiguity, stop dependent positive claims and request an explicit contract decision. Do not repair the authority by implementation behavior.

## 15. Preserved PR01-E and PR state

The checker design preserves, without reinterpretation:

- 56 AUTH-30.2 source pairs and their exact dispositions;
- the sole narrow Launch + `native_host` + exact `execution.start_failed@1` admission;
- exact Launch association `task_id + execution_attempt_id`;
- `host_session_id` as event-envelope-only;
- the AUTH-30.3 association baseline;
- `evidence.registered@1` exact fields: `evidence_type`, `source_type`, `evidence_digest`;
- `storage_ref=NULL`;
- distinct meanings for rejected, failed and unverified;
- no EvidenceType approved for `not_applicable`;
- fixture specifications are not executable tests;
- owner evidence, historical bytes, concrete RO-UoW adapter proof, Evidence Record format/version authority and per-type Profile/Check allocation remain unresolved.

**PR01-E Evidence verification exit gate: NOT PASSED.**

PR #102 must remain Open, Draft and unmerged. All Executors remain disabled. No source admission, association widening, Profile/Check allocation, schema/manifest/event change, runtime implementation, workflow edit, production side effect, merge, or Draft-state change is authorized.

## 16. F7 design acceptance checklist

This design is ready for independent review when all of the following are confirmed:

- [x] F2/F5/F6/F5.1 and AUTH-31.5 revisions are pinned in this document.
- [x] Module boundaries and responsibilities are explicit.
- [x] Immutable snapshot acquisition and source-pin verification are defined.
- [x] Partial/unavailable/malformed inputs cannot be treated as empty or complete.
- [x] Parsing and normalization are constrained to non-normative syntax.
- [x] Deterministic rule evaluation and dependency blocking are defined.
- [x] All six independent coverage dimensions and denominator constraints are preserved.
- [x] Finding, machine-report and human-report responsibilities are defined.
- [x] F5.1 aggregation precedence is preserved.
- [x] The 222 generated cases are described as future specifications, not executed tests.
- [x] F6 supplemental vectors and original vector identifiers are retained.
- [x] Future CI integration is proposed without editing workflows.
- [x] Read-only, privacy, no-mutation and no-runtime boundaries are explicit.
- [x] PR01-E NOT PASSED and PR #102 Draft/unmerged status are preserved.
- [ ] Independent review and separate implementation authorization remain outstanding.

## 17. Conclusion and next step

**PR01-F.7 design artifact: authored for independent review; implementation readiness is not granted.**

The next safe step is a documentation-only independent architecture review of F7 against the pinned F2/F5/F6/F5.1 and AUTH-31.5 baselines. Only after that review may a separate bounded implementation proposal be considered. No implementation or CI change should begin automatically.
