# WP01 PR01 — Offline Approval Evidence Validator Design Review

> **STATIC DOCUMENT REVIEW ONLY — NO VALIDATOR EXECUTION**
>
> This review inspected the committed schema, vectors, intake contract, test-vector
> plan, implementation specification and authorization request. It did not run a
> JSON Schema validator, execute tests, authenticate evidence, or change any live
> approval state. Findings are design-level observations, not proof of runtime defects.

- Review baseline branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Review baseline commit: `9b95c16d471fd96fb51a0b57d2d2364fffd215c9`
- Schema blob: `4c809b66ff61f2343e0bb853cba9c236783c08dd`
- Vectors blob: `8b475ac6329a8f282592ddd193982379bfb526cf`
- Validator specification blob: `a0bf30ed7015c36e39d5d8b669fded6ac5ea19de`
- Authorization request blob: `245df4a8ff3efeb990bb57deede0da8c3d71e822`
- Review status: findings recorded; no source change or implementation authorized

## 1. Executive result

The documents consistently state that schema validity is not approval and that
simulation data has no live-gate credit. The current design nevertheless has several
gaps that should be resolved before implementation authorization is considered ready.
Most importantly, an explicitly contradictory `REAL` record can identify its source
as a `simulation_fixture`, and the current semantic safeguards do not explicitly
reject that contradiction.

No finding in this report changes the current formal gates. Technical approvals remain
pending, the independent reviewer remains unappointed, independent review remains
unperformed, and implementation remains unauthorized.

## 2. Findings

### DR-01 — REAL evidence can declare a simulation fixture as its source

- Severity: **HIGH**
- Evidence: Schema `evidenceBase.source.kind` permits `simulation_fixture` for every
  evidence class. Vector `NEG-LIVE-GATE-01` demonstrates a `REAL` record with
  `source.kind = simulation_fixture`, but its rejection relies on
  `identity_verified = false`.
- Risk: If a similar record asserted `identity_verified = true`, the written
  semantic rules do not explicitly state that the contradictory source kind itself
  blocks live-gate eligibility. A local boolean assertion is not source authentication.
- Required design correction: Add an unconditional semantic rejection for
  `evidence_class = REAL` combined with `source.kind = simulation_fixture`.
  Add a dedicated negative vector with identity marked true to prove the contradiction
  is rejected. Continue to treat every other REAL source as externally unverified
  until authoritative source, identity and authority checks occur outside this offline
  validator.

### DR-02 — Review PASS can conflict with individual FAIL findings

- Severity: **HIGH**
- Evidence: The schema independently permits each finding result to be `PASS`,
  `FAIL`, or `NOT_VERIFIED`, and permits `overall_result = PASS`; it defines no
  cross-field consistency rule.
- Risk: A record containing a `FAIL` finding and an overall `PASS` can be structurally
  accepted unless the semantic layer explicitly rejects the contradiction.
- Required design correction: Define a deterministic consistency table. At minimum,
  any `FAIL` finding must prohibit overall `PASS` or `PASS_WITH_FINDINGS`; any
  `NOT_VERIFIED` finding must prohibit an unqualified `PASS`. Specify treatment of
  `BLOCKER` severity and test each combination. This remains a consistency check,
  not proof that the review itself is genuine.

### DR-03 — Implementation authorization expiry is nullable in the schema

- Severity: **MEDIUM**
- Evidence: `implementationAuthorization.expires_at` accepts either a date-time
  string or `null`. The authorization request proposes a 14-day expiry unless the
  authorizer specifies a shorter period, and the intake contract describes expiry as
  part of the authorization record.
- Risk: A shape-valid authorization record may have no expiry, contrary to the
  bounded-duration model in the request.
- Required design correction: Decide whether expiry is mandatory. Recommended:
  require a non-null valid `date-time` for implementation authorization records and
  add a negative vector for null/missing expiry. If indefinite authorization is ever
  intended, require a separately defined exceptional disposition and rationale.

### DR-04 — Proposed exact implementation file list omits dependency declaration

- Severity: **MEDIUM**
- Evidence: The authorization request enumerates six source/test paths but also says
  the implementation must use one pinned JSON Schema dependency and document its
  version. No dependency manifest or lockfile path is included in the six paths.
- Risk: An implementer could not add a reproducible pinned dependency without
  exceeding the proposed exact file scope, or might incorrectly treat dependency
  installation as already approved.
- Required design correction: Before an authorization decision, either add the exact
  dependency/lockfile path and its permitted modification to the request, or explicitly
  require a standard-library-only implementation (if technically feasible) or a
  separately approved dependency change. Do not infer permission to add files.

### DR-05 — CLI example is not directly executable as formatted

- Severity: **LOW**
- Evidence: The multi-line command in the implementation specification is shown as
  separate lines without shell continuation characters or a single-line invocation.
- Risk: Copying the displayed block into a shell may execute only the first line and
  treat subsequent options as separate commands.
- Required design correction: Present a single-line command or use explicit,
  platform-appropriate continuation examples. If both Windows PowerShell and POSIX
  shells are supported, show both or use a shell-neutral single line.

## 3. Positive observations

- Schema and intake contract clearly distinguish structural validity from
  authenticity, authority and permission.
- All eight committed vectors are explicitly synthetic or deliberately unverified;
  the four POS cases are structural positives only.
- The validator specification prohibits positive live-gate outputs and automatic
  F17 mutation.
- The authorization request has a bounded proposed source/test scope and explicit
  exclusions; it clearly states that no authorization has been granted.

## 4. Recommended disposition

Resolve DR-01 and DR-02 before implementation. Resolve DR-03 and DR-04 in the schema
and authorization request before any implementation decision. DR-05 should be fixed
as a documentation clarification.

This report itself authorizes only documentation review. It does not authorize edits
to the schema, vectors, implementation specification, source code, dependency files,
tests, F17, PR metadata, or runtime behavior. Any corrective document changes should
be made as a separate reviewable documentation change and must preserve the
SIMULATED/REAL boundary.

## 5. Validation limitations

- JSON files were parsed for inspection; no Draft 2020-12 schema validator was run.
- The eight vectors were not executed.
- No live source, identity, authority, reviewer appointment or review report was
  authenticated.
- No formal approval or implementation authorization was inferred.


## 6. Remediation follow-up — documentation changes committed

The following documentation-only changes were subsequently committed on the same
PR branch:

| Finding | Remediation recorded | Current documentation status |
|---|---|---|
| DR-01 | Schema conditional rejects `REAL` plus `source.kind=simulation_fixture`; added `NEG-REAL-SIM-SOURCE-01` with identity flag true | Addressed in schema/vector design; executable validation pending |
| DR-02 | Validator specification and vector plan define cross-field review-result consistency; added `NEG-REVIEW-CONSISTENCY-01` | Addressed in semantic specification; executable validation pending |
| DR-03 | Schema now requires non-null `expires_at` date-time; added `NEG-AUTH-EXPIRY-NULL-01` | Addressed in schema/vector design; executable validation pending |
| DR-04 | Authorization request now enumerates `requirements-validator.txt` as the only proposed dependency declaration path | Addressed in request text; still NOT AUTHORIZED |
| DR-05 | CLI invocation changed to a single-line shell-neutral example | Addressed in implementation specification |

Updated vector set: 11 cases. These are expected outcomes only; neither the schema
validator nor the vectors have been executed. The remediation does not grant
implementation or test-execution permission. A fresh technical review of the revised
schema, vectors, specification and authorization request is still required before any
authorization decision. The earlier findings are not marked as independently verified
or closed by this documentation update alone.

