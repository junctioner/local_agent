# WP01 PR01 — Approval Evidence Validator Design Review Round 3

> **STATIC CONTENT REVIEW ONLY — NO SCHEMA VALIDATOR OR TEST EXECUTION**
>
> This review inspected the current schema, fixture contents, test plan, implementation
> specification, authorization request and live status register. It did not execute a
> JSON Schema validator or any fixture tests, install dependencies, authenticate
> identities, or modify live governance state.

- Repository: `junctioner/local_agent`
- PR: #102
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Review baseline commit: `719553e5bf724c9284ada3d9d520d8bb55a94bc1`
- Schema blob: `f365561a13e45326bfd81b6c1f58a019f8975d53`
- Vectors blob: `b061d481dd3c9dbf40d8e6dbc0440328e41c9ca3`
- Test-plan blob: `083c74ebc1b43669d6cb2ae7b05651fbc05effba`
- Implementation-spec blob: `2b8f23df40fa6c6d6d52b17d461e6ee7ccb88d45`
- Authorization-request blob: `ea3ef9a84496fbfab51b466dffa118827a8f9f0e`

## 1. Executive result

The DR2-01 through DR2-04 textual remediations are present. The request references
eleven fixtures and binds all four normative input blob identifiers. The test plan
has separate schema, offline semantic and external/live-gate columns. The
implementation specification contains an aggregate outcome and exit-code table.

However, content-level review found a blocking contradiction between one fixture,
the current schema rule and the test-plan oracle. Therefore DR2-01 through DR2-04
cannot yet be treated as fully closed, and the vector set is not ready for executable
acceptance testing.

## 2. Findings

### DR3-01 — NEG-LIVE-GATE-01 contradicts the REAL/simulation source schema guard

- Severity: **HIGH — BLOCKING**
- Fixture: `NEG-LIVE-GATE-01`
- Fixture content: `evidence_class = REAL` and `source.kind = simulation_fixture`.
- Schema rule: the shared evidence-base conditional prohibits a REAL record whose
  source kind is `simulation_fixture`.
- Test-plan oracle: currently declares this fixture `VALID` at the schema layer,
  `BLOCK_IDENTITY_UNVERIFIED` at the semantic layer and
  `DENY_EXTERNAL_VERIFICATION_REQUIRED` at the live-gate layer.
- Contradiction: under the current schema, the fixture must fail schema validation
  before semantic evaluation. Its declared semantic result and live-gate classification
  are therefore unreachable under the documented layer execution rules.
- Required correction: choose one coherent intent:
  1. If this is a schema-valid REAL candidate whose identity is unverified, change
     its source to a non-simulation source representation suitable for a REAL
     candidate, while keeping the fixture clearly synthetic in the enclosing test
     harness and not asserting that the source is genuine; or
  2. If the sample must retain `simulation_fixture`, change its expected schema
     result to INVALID, semantic result to `NOT_RUN_SCHEMA_INVALID`, and
     live-gate result to `DENY_SCHEMA_INVALID`, and remove the duplicate purpose
     with `NEG-REAL-SIM-SOURCE-01` or redefine one of the two cases.
- Safety note: do not weaken the schema guard merely to make the fixture pass.

### DR3-02 — Schema Git blob identifier is labelled as SHA-256

- Severity: **LOW**
- Evidence: the test-vector plan labels the 40-character schema Git blob identifier
  `f365561a13e45326bfd81b6c1f58a019f8975d53` as “Schema blob SHA-256 (Git blob SHA)”.
- Risk: Git blob object IDs and SHA-256 content digests are different identifiers.
  The current value is a 40-character Git blob object ID, not a 64-character SHA-256
  digest. This can confuse future digest verification and authorization binding.
- Required correction: rename the field to “Git blob object ID (SHA-1 repository
  object format)” or explicitly compute and store a separate SHA-256 content digest.
  Do not call the current 40-character value SHA-256.

## 3. Checks that passed by static inspection

- The vector JSON parses as JSON and contains eleven case IDs.
- All eleven case IDs appear in the plan's three-layer table.
- The authorization request's four input blob identifiers match the current schema,
  vector, plan and specification Git blob IDs.
- The request states NOT AUTHORIZED / AWAITING ATTRIBUTABLE AUTHORIZATION.
- The plan separates schema, offline semantic and external/live-gate expectations.
- The implementation specification defines exit codes 0, 1, 2 and 3 and states that
  exit code 0 is not approval.
- The original DR2-01 through DR2-04 changes are present textually.

These checks are text/content inspections only. They are not executable schema
validation, test execution, or formal independent review.

## 4. Required disposition

1. Resolve DR3-01 without weakening the REAL/simulation source guard.
2. Resolve DR3-02 by correcting the identifier label or adding a separately computed
   SHA-256 digest with an explicit algorithm definition.
3. Refresh the affected vector/test-plan/authorization-request revision locks.
4. Perform another static cross-document pass before any implementation authorization
   decision is treated as ready.

## 5. Live governance status and limitations

- Technical clause approvals: OPEN / PENDING EVIDENCE.
- Independent reviewer: NOT APPOINTED.
- Independent review: NOT PERFORMED.
- Validator implementation authorization: NOT GRANTED.
- TaskRevision implementation authorization: NOT GRANTED.
- F17 was not modified by this review.
- No schema validator or fixture tests were executed.
- No code, dependency, CI, runtime, database or migration changes were made.
- PR #102 remains Open / Draft / Unmerged at the review baseline.

This report is an internal static design review, not an independent approval or
independent review appointment. It does not authorize implementation or gate transition.


## 6. Documentation remediation follow-up (after initial review)

The following documentation-only corrections were committed after the initial Round 3
finding report:

- DR3-01: `NEG-LIVE-GATE-01` now uses `source.kind = other` with an
  `example.invalid` placeholder URL, while retaining `evidence_class = REAL`
  and `identity_verified = false`. This preserves the schema's REAL /
  `simulation_fixture` prohibition and makes the intended unverified-identity
  boundary case structurally plausible. The fixture remains synthetic and is not
  real evidence. The plan describes this explicitly.
- DR3-02: the plan now calls the 40-character identifiers Git blob object IDs
  (SHA-1 repository object format), not SHA-256.
- The plan's vector revision lock and the authorization request's vector/plan
  revision locks were refreshed.

Updated Git blob object IDs:

- Test vectors: `378dcee1b758e28c3e3602190b633a04b32e2d62`
- Test-vector plan: `bee69608b90e733ceaeb56b3652b11e766a3c88c`
- Authorization request: `cce1df79f56b704d8557b6e63c8d4292a306ed1f`

These edits are a documented remediation, not proof from an executed JSON Schema
validator. DR3-01 remains pending executable schema validation; the test fixture
must be run against the pinned Draft 2020-12 schema before this finding can be
considered technically verified. DR3-02 is corrected in the document text and
should be confirmed by final read-back. No independent reviewer has closed either
finding.
