# WP01 PR01 — Approval Evidence Validator Design Review Round 4

> **STATIC CROSS-DOCUMENT REVIEW ONLY — NO VALIDATOR OR TEST EXECUTION**
>
> This review checks the current schema, all eleven fixture records, layered test
> oracle, implementation specification, authorization request and live status
> register. It does not execute JSON Schema validation, install dependencies, run
> tests, authenticate evidence, or perform a formal independent review.

- Repository: `junctioner/local_agent`
- PR: #102
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Review baseline commit: `94bed723af71e8083ce92dec589721c00d32b302`
- Schema Git blob object ID: `f365561a13e45326bfd81b6c1f58a019f8975d53`
- Test vectors Git blob object ID: `378dcee1b758e28c3e3602190b633a04b32e2d62`
- Test plan Git blob object ID: `bee69608b90e733ceaeb56b3652b11e766a3c88c`
- Implementation spec Git blob object ID: `2b8f23df40fa6c6d6d52b17d461e6ee7ccb88d45`
- Authorization request Git blob object ID: `cce1df79f56b704d8557b6e63c8d4292a306ed1f`

## 1. Executive result

The Round 3 documentation changes are present. Static inspection confirms that
`NEG-LIVE-GATE-01` now has `evidence_class=REAL`, `source.kind=other`, and
`identity_verified=false`; the schema's REAL / `simulation_fixture` prohibition
remains intact. The Git blob identifiers are correctly labelled as repository object
IDs, and the authorization request locks the current vector and plan revisions.

The eleven vector IDs appear in the plan's three-layer oracle. The case-level
intent appears broadly aligned with the schema and implementation specification.
However, one authorization-readiness gap remains: the dependency package and exact
version are not fixed in the authorization request, even though the request asks
for permission to create a dependency declaration. This is a scope-control issue,
not evidence of a schema defect.

## 2. Findings

### DR4-01 — Validator dependency is not concretely version-pinned in the decision package

- Severity: **MEDIUM — AUTHORIZATION READINESS BLOCKER**
- The implementation specification calls for a maintained JSON Schema Draft 2020-12
  validator and says the exact package/version is to be selected and pinned in
  `requirements-validator.txt`.
- The authorization request proposes one pinned dependency and authorizes creation
  of `requirements-validator.txt`, but does not name the package or exact version.
- The request therefore does not let the decision holder approve the precise
  third-party dependency, its version, or the exact dependency supply-chain surface.
- Required correction: add a dependency decision addendum naming the exact package,
  exact version, supported Python range, and rationale; or remove dependency-file
  creation and dependency installation from the requested scope until a separately
  approved dependency decision exists. Do not install or add the dependency as part
  of this review.

## 3. Static checks that passed

- The schema parses as JSON and declares JSON Schema Draft 2020-12.
- The top-level schema uses `oneOf` over the four record types.
- Each record type composes the shared evidence base and closes unrecognized
  properties with `unevaluatedProperties: false`.
- The REAL / `simulation_fixture` conditional remains present.
- All eleven vector IDs are present in the test plan.
- The vector records' record types correspond to the intended schema definitions.
- The three intentionally schema-invalid patterns remain represented:
  malformed commit, reviewer-is-bjw, and malformed digest; the REAL/simulation-source
  conflict and null expiry cases are also represented.
- `NEG-LIVE-GATE-01` no longer violates the REAL/source-kind conditional by
  inspection; its source is `other`, and its identity remains unverified.
- The review-consistency vector contains a MAJOR/FAIL finding paired with overall
  PASS, matching the documented semantic contradiction.
- The authorization request's schema, vector, plan and implementation-spec blob IDs
  match the currently fetched files.
- The request remains NOT AUTHORIZED / AWAITING ATTRIBUTABLE AUTHORIZATION.
- F17 remains unchanged at Git blob object ID
  `479a62dca583a49d75ce75a51d9b838a695e3879`.

These are static observations. In particular, this review did not prove that every
fixture passes or fails a real Draft 2020-12 validator, including format assertions.

## 4. Required disposition

1. Resolve DR4-01 by pinning and justifying the proposed dependency in a decision
   addendum, or by narrowing the requested implementation scope so the dependency
   remains unapproved and untouched.
2. Refresh the authorization request and any revision locks affected by the addendum.
3. Obtain attributable approval from the actual authorized decision holder against
   the exact frozen revisions.
4. Obtain a real independent reviewer appointment and independent review before
   treating the governance gate as satisfied.

## 5. Live governance status and limitations

- Technical clause approvals: OPEN / PENDING EVIDENCE.
- Independent reviewer: NOT APPOINTED.
- Independent review: NOT PERFORMED.
- Validator implementation authorization: NOT GRANTED.
- TaskRevision implementation authorization: NOT GRANTED.
- F17 was not modified.
- No schema validator or fixture tests were executed.
- No dependency was installed or added.
- No code, CI, runtime, database or migration changes were made.
- PR #102 remains Open / Draft / Unmerged at the review baseline.

This report is a static design review, not formal independent review, technical
approval, or implementation authorization.


## 6. DR4-01 remediation follow-up

The authorization package has been narrowed instead of selecting a dependency without
a project decision:

- The six proposed source/test paths remain the only paths in the request.
- `requirements-validator.txt`, all dependency/lock/packaging files, dependency
  selection, download and installation are explicitly excluded.
- The implementation specification now states that no package/version is selected;
  a separate decision addendum must identify exact package, version, supported Python
  range, format-checking behavior, license and supply-chain rationale.
- The authorization request's implementation-spec revision lock was refreshed to
  `a6546a810e64414ea0b1f9e4c44962c0b1fc250f`.
- The authorization request remains AWAITING ATTRIBUTABLE AUTHORIZATION and does not
  permit code or test execution. Before any implementation/test work that requires a
  third-party validator, a dependency decision and revised authorization request are
  still required.

This resolves the scope ambiguity in DR4-01 at the documentation level. It does not
approve a dependency, prove runtime compatibility, or authorize installation.
