# WP01 PR01 — Offline Approval Evidence Validator Design Review Round 2

> **STATIC DOCUMENT REVIEW ONLY — NO VALIDATOR EXECUTION**
>
> This second-pass review inspected the current branch documents and their declared
> relationships. It did not execute a JSON Schema implementation, run test vectors,
> install dependencies, authenticate any source or identity, or change live approval
> state. Findings are documentation/design consistency findings, not runtime test
> results.

- Repository: `junctioner/local_agent`
- PR: #102
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Review baseline commit: `7ddf5cbf6d032ac47639d518130a48edee9f8186`
- Schema blob: `f365561a13e45326bfd81b6c1f58a019f8975d53`
- Vectors blob: `b061d481dd3c9dbf40d8e6dbc0440328e41c9ca3`
- Implementation specification blob: `c72e61bbaf2f661834bd4f87811e7ded89d3a556`
- Authorization request blob: `14e64508d2228afd6a186c56bfbd0e77aa68f3d0`
- Test-vector plan blob: `cf25f78b68e3ef7f8d4a5a684f6f71d1b4c772d4`
- Review status: static review completed; findings require documentation reconciliation

## 1. Executive result

The DR-01, DR-03 and DR-05 corrections are present in the current schema/specification
and corresponding negative vectors. DR-04 is reflected in the authorization request's
exact proposed dependency path. The review record correctly states that these changes
have not been independently verified by executable validation.

The second-pass review found additional cross-document inconsistencies in the test
oracle and authorization request. These should be reconciled before implementation
authorization is considered decision-ready.

No finding changes the live governance gates:
- technical clause approvals remain OPEN / PENDING EVIDENCE;
- independent reviewer remains NOT APPOINTED;
- independent review remains NOT PERFORMED;
- validator implementation and local test execution remain NOT AUTHORIZED;
- TaskRevision implementation authorization remains NOT GRANTED.

## 2. Findings

### DR2-01 — Authorization request still refers to eight vectors, while the committed set contains eleven

- Severity: **MEDIUM**
- Evidence: The authorization request §3 says the future unit tests cover the
  “exact existing eight synthetic vectors”; the current committed vector file contains
  eleven cases, including the three DR-01/02/03 regression cases.
- Risk: An authorization based on the request could unintentionally omit the three
  newly added regression vectors, while the implementation specification §7 requires
  all eleven.
- Required correction: Update the authorization request to require all eleven
  committed vectors and explicitly bind the request to the current vector-file blob
  SHA. Any later vector change must require a refreshed scope decision.

### DR2-02 — Test-vector plan does not expose the semantic result as a separate oracle column

- Severity: **MEDIUM**
- Evidence: The implementation specification §1–3 distinguishes schema-shape
  validation, offline semantic safeguards and external/live-gate verification.
  The test-vector plan §1 presents only “Expected schema result” and “Expected
  live-gate result”. In particular, NEG-REVIEW-CONSISTENCY-01 is described in the
  vector file as SCHEMA_VALID_SEMANTIC_REJECT, but the plan's table records only
  “Valid shape” and “Reject: FAIL finding conflicts with overall PASS”.
- Risk: A future implementation/test report could conflate a local semantic
  consistency failure with a simulated/unverified live-gate rejection. A simulated
  record may be rejected by the live gate independently of whether its review
  findings are internally consistent, so a single aggregate label can mask a missed
  semantic check.
- Required correction: Give each vector explicit independent expected results for
  (a) schema validity, (b) offline semantic findings, and (c) external/live-gate
  eligibility. Specify whether all layers run and report findings even when an earlier
  layer has already made the record ineligible.

### DR2-03 — Validator exit-code and aggregate-outcome mapping is not fully deterministic

- Severity: **MEDIUM**
- Evidence: The implementation specification allows aggregate outcomes
  SCHEMA_VALID_SIMULATION_ONLY, SCHEMA_VALID_REAL_CANDIDATE_NOT_VERIFIED and
  BLOCKED_EXTERNAL_VERIFICATION_REQUIRED. It also states exit code 1 for schema or
  local semantic validation failure, exit code 3 for structurally valid records
  requiring external verification, and exit code 0 for all structurally valid records.
  It does not provide a precedence/mapping table for a structurally valid simulated
  record that is live-gate-ineligible, or for a record that is structurally valid but
  fails an offline semantic consistency check.
- Risk: Different implementations may return different exit codes or aggregate
  outcomes for the same vector while each appears consistent with portions of the
  prose specification.
- Required correction: Add a deterministic decision table mapping schema result,
  local semantic result, evidence class/identity state and external-verification
  state to exactly one aggregate outcome and exit code. Preserve the rule that exit
  code 0 never implies approval.

### DR2-04 — Implementation request is not bound to exact input document revisions

- Severity: **MEDIUM**
- Evidence: The authorization request §8 asks for the implementation-specification
  path and blob SHA, but does not require the authorizer to record the exact schema,
  vector, test-plan and validator-specification blob SHAs together. The specification
  says those documents are implementation inputs.
- Risk: A decision could be interpreted as authorizing implementation against
  subsequently changed inputs that the authorizer did not review.
- Required correction: Bind authorization to the exact blob SHA of every normative
  input: schema, vectors, test-vector plan and implementation specification. Any
  change to one of these inputs must invalidate or require re-confirmation of the
  authorization before coding/testing.

## 3. Checks with no new finding

- The schema's root `oneOf` selects one of four record types.
- Each composed record definition applies `unevaluatedProperties: false`, while
  shared fields are declared through the referenced `evidenceBase` and each
  record-specific property set. This composition is consistent with the intended
  Draft 2020-12 pattern on static inspection; executable meta-schema validation was
  not performed.
- The `REAL` + `simulation_fixture` contradiction is now explicitly excluded by
  the shared base conditional, and the dedicated negative vector asserts
  `identity_verified=true`.
- Implementation-authorization expiry is now a required non-null date-time string.
- The implementation request enumerates `requirements-validator.txt` as its only
  proposed dependency declaration path and explicitly excludes other dependency and
  lock files.
- The CLI example is now a single-line command.
- The current authorization request still states NOT AUTHORIZED and the implementation
  specification remains a proposal only.

## 4. Required disposition

Resolve DR2-01 through DR2-04 as documentation-only changes, then perform a fresh
static consistency pass against the new blob SHAs. Do not begin implementation or
execute tests as part of this remediation.

This review does not independently close the original DR-01 through DR-05 findings;
it confirms only that the described textual corrections are present in the current
documents. It does not replace a formally appointed independent reviewer.

## 5. Verification limitations and live gate

- JSON files were read and parsed for inspection; no Draft 2020-12 validator was run.
- No vector was executed.
- No dependency was installed.
- No live identity, role authority, source authenticity, reviewer appointment,
  independence or approval was authenticated.
- No code, test, dependency, CI, runtime, database or migration file was created or
  modified.
- F17 was not modified by this review.
- PR #102 remains Open / Draft / Unmerged at the reviewed baseline.

