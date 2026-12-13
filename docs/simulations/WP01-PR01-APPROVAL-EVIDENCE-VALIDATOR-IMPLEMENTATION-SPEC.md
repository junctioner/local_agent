# WP01 PR01 — Offline Approval Evidence Validator Implementation Specification

> **PROPOSAL ONLY — IMPLEMENTATION NOT AUTHORIZED OR PERFORMED**
>
> This document specifies a future local, offline, read-only validator. It does not
> create executable code, install dependencies, run tests, inspect or mutate live
> GitHub evidence, update F17, or grant implementation permission.

- Related schema: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-RECORD.schema.json`
- Related vectors: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTORS.json`
- Related test plan: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTOR-PLAN.md`
- Normative input revisions are bound in the authorization request; any input blob SHA change requires renewed authorization.
- Proposed implementation mode: local offline, deterministic, read-only
- Status: design proposal; requires separate explicit implementation authorization

## 1. Purpose and non-purpose

The validator is intended to answer two separate questions:

1. Does an evidence record conform to the published JSON Schema?
2. Does the record satisfy the limited offline semantic safeguards that can be
   checked without external identity, authority, source-authenticity or reviewer
   verification?

It MUST NOT claim that a record is genuinely attributable, that a person held a role,
that a reviewer is actually independent, that a GitHub comment is authentic, or that
an approval/authorization gate has passed. Those checks require authoritative external
evidence and accountable human review.

## 2. Proposed interface

Proposed command (single line; shell-neutral):

```text
python -m approval_evidence_validator validate --schema <schema.json> --vectors <vectors.json> [--records <directory>] [--format text|json]
```

- `--schema` and `--vectors` are required for the fixture-validation mode.
- `--records` is optional and validates standalone record JSON files.
- Default operation reads files only and writes no repository or register content.
- Output is sent to stdout; diagnostics go to stderr.
- No network access, GitHub token, browser, connector, database, or production
  credential is permitted.

## 3. Validation layers

### Layer A — Input and schema integrity

- Parse the schema and input JSON strictly; reject malformed JSON and duplicate object
  member names.
- Require JSON Schema Draft 2020-12.
- Validate the schema itself before validating records.
- Use a pinned, explicitly declared JSON Schema implementation and enable format
  checking for `date-time` and `uri`.
- Report schema and validator version in machine-readable output.

### Layer B — Record-shape validation

- Validate each record against the schema's top-level `oneOf`.
- Report JSON Pointer locations, keyword, and concise failure reason.
- Do not silently coerce values, fill defaults, normalize identities, or repair input.
- Enforce the declared 64-character lowercase SHA-256 document digest pattern.

### Layer C — Offline semantic safeguards

The validator can safely enforce only deterministic local invariants, including:

- `SIMULATED` records are always ineligible for live-gate credit.
- A `REAL` record whose `source.kind` is `simulation_fixture` is structurally invalid; this contradiction is rejected regardless of the identity flag.
- `identity_verified=false` is never eligible for live-gate credit.
- Review finding consistency is checked separately from schema shape: any `FAIL` finding prohibits `overall_result=PASS` and `PASS_WITH_FINDINGS`; any `NOT_VERIFIED` finding prohibits unqualified `PASS`; any `BLOCKER` finding prohibits both positive overall results. These checks do not establish review authenticity.
- The reviewer self-declaration flags must both be false; this is only a necessary
  condition, not proof of independence.
- Review records must reference a supplied appointment record ID if the caller
  requests a closed-fixture-set consistency check.
- Referenced decision IDs must exist in the supplied fixture set when closed-set mode
  is selected.
- A record with a stale/missing local subject file digest can be reported as
  `SUBJECT_DIGEST_MISMATCH`; this is a local consistency finding, not proof that the
  source revision is authoritative.
- Any unresolved external verification is reported as `NOT_VERIFIED`, never PASS.

### Layer D — Live-gate decision

The offline validator MUST NOT emit `APPROVED`, `REVIEW_PASSED`,
`IMPLEMENTATION_AUTHORIZED`, or equivalent positive live statuses.

Allowed aggregate outcomes:

- `SCHEMA_INVALID`
- `SEMANTIC_INVALID`
- `SCHEMA_VALID_SIMULATION_ONLY`
- `SCHEMA_VALID_REAL_CANDIDATE_NOT_VERIFIED`
- `BLOCKED_EXTERNAL_VERIFICATION_REQUIRED`
- `VALIDATOR_ERROR`

### Deterministic aggregate outcome and exit-code precedence

Apply the first matching row. The validator must report the schema result, semantic
result and external/live-gate eligibility as separate fields even when an earlier
layer determines the aggregate outcome.

| Condition (highest precedence first) | Aggregate outcome | Exit code |
|---|---|---:|
| Schema, input, or validator cannot be parsed/initialized reliably | `VALIDATOR_ERROR` | 2 |
| One or more records fail JSON Schema validation | `SCHEMA_INVALID` | 1 |
| Schema-valid record has a deterministic offline semantic contradiction | `SEMANTIC_INVALID` | 1 |
| All records are schema-valid and semantically consistent; all evidence is SIMULATED | `SCHEMA_VALID_SIMULATION_ONLY` | 0 |
| All records are schema-valid and semantically consistent; a REAL candidate has `identity_verified=false` | `SCHEMA_VALID_REAL_CANDIDATE_NOT_VERIFIED` | 3 |
| All records are schema-valid and semantically consistent; a REAL candidate asserts identity verified but source, authority, appointment/review, or scope remains externally unverified | `BLOCKED_EXTERNAL_VERIFICATION_REQUIRED` | 3 |

For mixed fixture sets, precedence is: validator error (2), schema invalid (1),
semantic invalid (1), external verification required for any REAL candidate (3),
otherwise simulation-only (0). The validator never returns a positive live approval
status. A simulated-only fixture set can exit 0 because its schema and offline
consistency checks passed; it remains explicitly ineligible for live-gate credit.
A REAL candidate never receives exit code 0 from this offline validator because
external verification is outside its authority and capabilities.

A future separately authorized evidence-verification service would require its own
security, identity, authority, audit and change-control design. It is outside this
specification.

## 4. Exit codes

| Exit code | Meaning |
|---:|---|
| 0 | All supplied records are structurally valid; no live approval claim is implied |
| 1 | One or more records fail schema or local semantic validation |
| 2 | Validator/schema/input error prevents reliable validation |
| 3 | Records are structurally valid but external verification is required for any live-gate conclusion |

The CLI MUST document that exit code 0 is not an approval or authorization result.

## 5. Deterministic output

JSON output should contain:

- `validator_name`, `validator_version`, `schema_draft`
- schema file digest and test-vector file digest
- one result per case/record: ID, structural result, local semantic findings,
  external-verification status, and aggregate outcome
- stable finding codes and JSON Pointer locations
- no inferred person identity, role, approval, reviewer status or permission

Output ordering must be deterministic. Timestamps must not be generated into the
result unless explicitly supplied as input; if generated in a future mode, they must
be separated from the deterministic result payload.

## 6. Dependency and packaging policy

- Prefer the Python standard library for JSON parsing and CLI behavior.
- A maintained JSON Schema Draft 2020-12 validator will be required for a future
  implementation. The dependency decision addendum now compares the broad
  `jsonschema[format-nongpl]==4.26.0` candidate with a narrower, schema-scoped
  candidate: `jsonschema==4.26.0` plus separately pinned
  `rfc3339-validator` and `rfc3986-validator`. The narrower candidate is
  **PROPOSED / NOT APPROVED**; no exact checker versions or complete transitive
  closure have been selected. The root package declares Python `>=3.10`; the
  repository baseline is `3.12`.
- The candidate is PROPOSED / NOT APPROVED. The addendum is a decision request, not
  project approval. A real attributable decision and a complete transitive hash lock
  plus license/provenance inventory are prerequisites before any dependency file,
  download or installation can be authorized.
- This specification does not itself authorize creating `requirements-validator.txt`
  or any other dependency/lock file, nor installing packages.
- No runtime dependency may perform network access.
- Dependency lock and supported Python versions must follow repository policy.
- No package installation or environment modification is authorized by this proposal.
- The dependency decision addendum is a separate normative input and must be reviewed
  together with this specification before implementation authorization.

## 7. Required test coverage before acceptance

A future authorized implementation must test:

1. Schema parses and validates as Draft 2020-12.
2. All eleven committed vectors produce their documented schema, semantic and external/live-gate outcomes independently, using the layered oracle in the test-vector plan.
3. Duplicate JSON keys are rejected.
4. Unknown record properties are rejected by the composed schema.
5. Invalid date-time and URI formats are rejected when format checking is enabled.
6. Every simulated record is denied live-gate credit.
7. A `REAL` label with unverified identity is denied live-gate credit.
8. A `REAL` record using `simulation_fixture` as its source is rejected even if its identity flag is true.
9. Contradictory review findings and overall results are rejected by semantic consistency checks.
10. Missing/null implementation-authorization expiry is rejected by schema validation.
11. Missing reviewer appointment and unresolved decision references are not treated as
   successful review.
12. Malformed, stale and mismatched subject digests fail closed.
13. CLI exit codes and JSON output are deterministic.
14. Read-only behavior: no writes to F17, repository files, Git metadata, databases,
    or remote services.

## 8. Explicit exclusions

The initial validator must not:

- fetch GitHub comments/reviews or authenticate GitHub users;
- decide role appointment authority or resolve organizational delegation;
- infer that `junctioner` speaks for `bjw`;
- appoint reviewers or decide independence from names alone;
- write or amend F17 or any other live status register;
- request reviewers, post comments, change PR readiness, or merge PR #102;
- implement TaskRevision, migrations, database access, runtime execution, or credential
  issuance;
- enable Executors or change `execution_enabled=false`.

## 9. Authorization required before implementation

Before any source code, tests, dependency files, CI workflow or executable artifact is
created, obtain a separate attributable implementation authorization that names:

- the authorizing person and authority basis;
- exact permitted file paths;
- permitted implementation and test actions;
- explicitly excluded actions;
- supported Python/runtime versions and dependency policy;
- test scope and whether tests may execute locally or in CI;
- expiry, review requirements and revocation rule.

Until that authorization is recorded and verified, this specification remains
documentation only. Current F17 gates remain unchanged: technical approvals pending,
reviewer not appointed, independent review not performed, and TaskRevision
implementation authorization not granted.
