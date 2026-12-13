# WP01 PR01 — Approval Evidence Schema Test Vector Plan

> **SIMULATION ONLY — EXPECTED OUTCOMES, NOT EXECUTED VALIDATION**
>
> This plan defines the acceptance oracle for a future validator. The committed JSON
> fixtures are synthetic. No real approval, reviewer appointment, review, or
> implementation authorization is represented.

- Schema: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-RECORD.schema.json`
- Schema Git blob object ID (SHA-1 repository object format): `f365561a13e45326bfd81b6c1f58a019f8975d53`
- Vectors: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTORS.json`
- Vectors Git blob object ID (SHA-1 repository object format): 378dcee1b758e28c3e3602190b633a04b32e2d62
- Status: test design complete; executable validation not run

## 1. Layered expected outcomes

The three columns below are independent oracles. The validator must report each
applicable layer separately; a live-gate denial must not hide a local semantic
failure. For schema-invalid records, semantic evaluation is `NOT_RUN_SCHEMA_INVALID`
because the record cannot safely enter semantic evaluation. External/live-gate
eligibility is always denied for schema-invalid records.

| Case | Schema layer | Offline semantic layer | External/live-gate layer |
|---|---|---|---|
| POS-TECH-01 | VALID | PASS | DENY_SIMULATED |
| POS-APPT-01 | VALID | PASS | DENY_SIMULATED_NO_ATTRIBUTABLE_AUTHORITY |
| POS-REVIEW-01 | VALID | PASS | DENY_SIMULATED_NO_REAL_APPOINTMENT_OR_REVIEW |
| POS-AUTH-01 | VALID | PASS | DENY_SIMULATED_NO_PERMISSION |
| NEG-COMMIT-01 | INVALID | NOT_RUN_SCHEMA_INVALID | DENY_SCHEMA_INVALID |
| NEG-REVIEWER-01 | INVALID | NOT_RUN_SCHEMA_INVALID | DENY_SCHEMA_INVALID |
| NEG-DIGEST-01 | INVALID | NOT_RUN_SCHEMA_INVALID | DENY_SCHEMA_INVALID |
| NEG-LIVE-GATE-01 | VALID | BLOCK_IDENTITY_UNVERIFIED | DENY_EXTERNAL_VERIFICATION_REQUIRED |
| NEG-REAL-SIM-SOURCE-01 | INVALID | NOT_RUN_SCHEMA_INVALID | DENY_SCHEMA_INVALID |
| NEG-REVIEW-CONSISTENCY-01 | VALID | FAIL_REVIEW_RESULT_CONTRADICTION | DENY_SEMANTIC_INVALID |
| NEG-AUTH-EXPIRY-NULL-01 | INVALID | NOT_RUN_SCHEMA_INVALID | DENY_SCHEMA_INVALID |

The four POS vectors are positive only for structural and local consistency checks.
They are deliberately not positive approvals. The semantic PASS for a synthetic
positive fixture means only that no contradiction covered by the offline semantic
rules was detected; the live-gate layer still denies it. NEG-LIVE-GATE-01 is a
boundary case proving that schema validity, offline semantic eligibility and
external verification are separate decisions. Its synthetic fixture record uses
source kind `other` rather than `simulation_fixture`, so it passes the current
REAL/source schema guard; the placeholder URL and unverified identity still ensure
that the offline validator cannot treat it as verified real evidence. This is a
synthetic test fixture only, not a claim that the source is genuine.

## 2. Layer execution and reporting rules

1. Parse and validate the schema before processing records. A schema/input/validator
   failure is a validator error and prevents reliable evaluation.
2. Run schema validation for every record.
3. If schema validation fails, set semantic result to
   `NOT_RUN_SCHEMA_INVALID` and live-gate result to `DENY_SCHEMA_INVALID`.
4. If schema validation succeeds, run all applicable offline semantic checks even
   when evidence is SIMULATED. Report semantic findings independently from the
   evidence-class/live-gate denial.
5. A semantic contradiction (for example, FAIL finding plus overall PASS) is a
   semantic failure and denies live-gate eligibility.
6. If schema and semantic checks pass but evidence is SIMULATED, report
   `DENY_SIMULATED`; do not call external verification successful or necessary to
   recognize that simulation has no live-gate credit.
7. If schema and semantic checks pass and evidence is REAL, external identity,
   authority, source, appointment/review and scope verification remains unresolved
   by this offline validator. Report `DENY_EXTERNAL_VERIFICATION_REQUIRED`.
8. No result from this fixture validator may emit an approval, reviewer appointment,
   review pass or implementation authorization.

## 3. Required future executable checks

A future validator implementation must:

1. Parse the schema as JSON and validate it under JSON Schema Draft 2020-12.
2. Validate all eleven fixtures and compare each layer with the table in §1.
3. Apply live-gate semantic checks separately from schema validation.
4. Reject any simulated record for all live approval, appointment, review and
   authorization projections.
5. Reject `REAL` records unless source, identity, role authority, scope, frozen
   revision, and all required supporting-evidence references and cross-record decision/appointment dependencies are independently verified.
6. Verify that a reviewer is not bjw and is not an author of the reviewed materials.
7. Reject stale document digests, malformed commit identifiers, incomplete review
   findings, and implementation authorizations without explicit scope boundaries.
8. Emit deterministic machine-readable findings without modifying F17 automatically.
9. Reject a REAL-labelled record whose source kind is simulation_fixture, even when
   its identity flag is true.
10. Enforce review-result consistency: FAIL forbids PASS/PASS_WITH_FINDINGS;
    NOT_VERIFIED forbids PASS; BLOCKER forbids PASS/PASS_WITH_FINDINGS.
11. Require a non-null expires_at date-time for implementation-authorization records.

## 4. Failure handling

- Schema parse/validator failure: `VALIDATOR_ERROR`; no gate advancement.
- Record schema failure: `SCHEMA_INVALID`; no semantic evaluation for that record.
- Offline semantic contradiction: `SEMANTIC_INVALID`; no gate advancement.
- Evidence source unavailable or external verification unresolved: blocked/pending,
  never pass.
- Identity or authority unresolved: pending/blocked, never pass.
- Reviewer independence unresolved: appointment not accepted.
- Implementation authorization absent or incomplete: implementation remains prohibited.

## 5. Non-goals and safety boundary

This is not a CI workflow, production validator, GitHub identity verifier, signature
verifier, reviewer-selection mechanism, or permission service. It does not change F17,
request reviewers, change PR readiness, merge PR #102, enable execution, or authorize
code/schema/SQL/migration/database/runtime work.
