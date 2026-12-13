# WP01 PR01 — Approval Evidence Schema Test Vector Plan

> **SIMULATION ONLY — EXPECTED OUTCOMES, NOT EXECUTED VALIDATION**
>
> This plan defines the acceptance oracle for a future validator. The committed JSON
> fixtures are synthetic. No real approval, reviewer appointment, review, or
> implementation authorization is represented.

- Schema: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-RECORD.schema.json`
- Vectors: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-TEST-VECTORS.json`
- Status: test design complete; executable validation not run

## 1. Expected vector outcomes

| Case | Expected schema result | Expected live-gate result |
|---|---|---|
| POS-TECH-01 | Valid shape | Reject: SIMULATED |
| POS-APPT-01 | Valid shape | Reject: SIMULATED / no attributable authority |
| POS-REVIEW-01 | Valid shape | Reject: no real appointment or review |
| POS-AUTH-01 | Valid shape | Reject: SIMULATED; grants no permission |
| NEG-COMMIT-01 | Invalid | Reject |
| NEG-REVIEWER-01 | Invalid | Reject |
| NEG-DIGEST-01 | Invalid | Reject |
| NEG-LIVE-GATE-01 | Valid shape | Reject: identity is not verified |
| NEG-REAL-SIM-SOURCE-01 | Invalid | Reject: REAL evidence cannot cite a simulation fixture |
| NEG-REVIEW-CONSISTENCY-01 | Valid shape | Reject: FAIL finding conflicts with overall PASS |
| NEG-AUTH-EXPIRY-NULL-01 | Invalid | Reject: authorization expiry must be a non-null date-time |

The four positive vectors are positive only for structural shape. They are deliberately
not positive approvals. The last vector is a boundary case proving that schema shape
validity and live evidence acceptance are separate decisions.

## 2. Required future executable checks

A future validator implementation must:

1. Parse the schema as JSON and validate it under JSON Schema Draft 2020-12.
2. Validate each fixture and compare the result with its expected schema outcome.
3. Apply live-gate semantic checks separately from schema validation.
4. Reject any simulated record for all live approval, appointment, review and
   authorization projections.
5. Reject `REAL` records unless source, identity, role authority, scope, frozen
   revision, and all required dependency evidence are independently verified.
6. Verify that a reviewer is not bjw and is not an author of the reviewed materials.
7. Reject stale document digests, malformed commit identifiers, incomplete review
   findings, and implementation authorizations without explicit scope boundaries.
8. Emit deterministic machine-readable findings without modifying F17 automatically.
9. Reject a REAL-labelled record whose source kind is simulation_fixture, even when its identity flag is true.
10. Enforce review-result consistency: FAIL forbids PASS/PASS_WITH_FINDINGS; NOT_VERIFIED forbids PASS; BLOCKER forbids PASS/PASS_WITH_FINDINGS.
11. Require a non-null expires_at date-time for implementation-authorization records.

## 3. Failure handling

- Schema parse failure: validator unavailable; no gate advancement.
- Fixture mismatch: test suite fails; no gate advancement.
- Evidence source unavailable: pending/unverifiable, never pass.
- Identity or authority unresolved: pending/blocked, never pass.
- Reviewer independence unresolved: appointment not accepted.
- Implementation authorization absent or incomplete: implementation remains prohibited.

## 4. Non-goals and safety boundary

This is not a CI workflow, production validator, GitHub identity verifier, signature
verifier, reviewer-selection mechanism, or permission service. It does not change F17,
request reviewers, change PR readiness, merge PR #102, enable execution, or authorize
code/schema/SQL/migration/database/runtime work.
