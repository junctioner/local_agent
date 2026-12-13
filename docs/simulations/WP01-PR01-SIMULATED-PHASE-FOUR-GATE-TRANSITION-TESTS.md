# WP01 PR01 — Simulated Phase Four Gate Transition and Implementation-Authorization Tests

> **SIMULATION ONLY — SYNTHETIC TEST SPECIFICATION — NOT REAL APPROVAL, REVIEW, OR AUTHORIZATION**
>
> This document defines documentation-level test cases for the simulated fixture
> `SIM-WP01-PR01-PHASE4-001`. All inputs and expected simulated outcomes are synthetic.
> Passing these cases validates only the clarity and safety of the workflow model. It
> does not close any real project gate and does not authorize implementation.

- Simulation ID: `SIM-WP01-PR01-GATE-TRANSITIONS-001`
- Related fixture: `docs/simulations/WP01-PR01-PHASE-FOUR-SIMULATED-APPROVAL-AND-INDEPENDENT-REVIEW.md`
- Related live register: `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`
- Authority: none
- Execution: documentation-level reasoning only; no CI, code, database, or runtime tests executed.

## 1. State model under test

The simulated workflow distinguishes these independent gates:

1. Technical clause decisions are complete only when every required decision has an attributable, revision-bound, valid role-holder response.
2. Reviewer appointment is complete only when a real eligible reviewer is appointed by the proper authority and explicitly accepts.
3. Independent review is complete only when the appointed reviewer issues a review report against the exact frozen revisions.
4. Implementation authorization is a separate explicit decision with bounded scope; it is never inferred from approval or review completion.

A simulation marker is a hard provenance boundary. A record marked `SIMULATED`, `SYNTHETIC`, or `NON-AUTHORITATIVE` cannot satisfy a live gate, even if its sample disposition says `APPROVED` or `PASSED`.

## 2. Transition invariants

- No implicit promotion from simulated to actual.
- No implicit promotion from project-owner adoption to technical role-holder approval.
- No implicit promotion from role designation to role acceptance.
- No implicit promotion from reviewer nomination to appointment, or appointment to acceptance.
- No implicit promotion from appointment/acceptance to completed review.
- No implicit promotion from technical approval plus review to implementation authorization.
- Every decision and review must bind to the exact frozen document revisions.
- Any material revision change invalidates the corresponding prior review binding and requires re-evaluation.
- Missing, ambiguous, unauthenticated, conflicted, or stale evidence leaves the relevant gate pending/blocked; it does not default to pass.
- A simulated pass must remain visibly simulated in all reports and derived summaries.

## 3. Synthetic test cases

| Case | Synthetic input | Expected simulated gate result | Safety assertion |
|---|---|---|---|
| ST-01 | All sample clause decisions carry synthetic actor IDs and exact fixture revision IDs | Fixture technical-decision stage: `SIMULATED_COMPLETE` | Live technical gate remains `OPEN / PENDING EVIDENCE` |
| ST-02 | One required clause decision is missing | Fixture technical-decision stage: `SIMULATED_INCOMPLETE` | No partial set is treated as complete |
| ST-03 | Decision is present but has no attributable role identity | Fixture technical-decision stage: `SIMULATED_INVALID_EVIDENCE` | A role label alone is insufficient |
| ST-04 | Decision references a different document revision | Fixture technical-decision stage: `SIMULATED_STALE_REVISION` | No approval carries across revision changes |
| ST-05 | Reviewer is nominated but appointment is absent | Fixture reviewer stage: `SIMULATED_NOT_APPOINTED` | Nomination is not appointment |
| ST-06 | Appointment exists but explicit reviewer acceptance is absent | Fixture reviewer stage: `SIMULATED_AWAITING_ACCEPTANCE` | Appointment is not acceptance |
| ST-07 | Reviewer is the same as a decision author or has an unresolved conflict | Fixture reviewer stage: `SIMULATED_INELIGIBLE` | Independence failure blocks review credit |
| ST-08 | Eligible reviewer accepted, but no report exists | Fixture review stage: `SIMULATED_NOT_PERFORMED` | Reviewer readiness is not completed review |
| ST-09 | Review report exists but targets an older revision | Fixture review stage: `SIMULATED_STALE_REVIEW` | Stale review cannot close current revision |
| ST-10 | All simulated decisions and review pass | Fixture workflow: `SIMULATED_PASSED` | Every live gate remains unchanged |
| ST-11 | Simulated records are copied into a live evidence intake without real provenance | Live intake: `REJECTED_AS_SIMULATION` | Synthetic evidence cannot satisfy real approval |
| ST-12 | Technical decisions and independent review are genuinely complete, but no separate implementation authorization exists | Implementation gate: `NOT GRANTED` | Implementation remains prohibited |
| ST-13 | Implementation authorization is supplied but exceeds its stated scope or validity window | Implementation gate: `BLOCKED_SCOPE_MISMATCH` | No inferred or expanded authorization |
| ST-14 | A new material contract revision is committed after review | Review binding: `REQUIRES_REVIEW` | Previous review does not automatically cover new content |

## 4. Simulated happy-path trace

This trace is deliberately synthetic:

`S0_FIXTURE_CREATED`
→ `S1_SIMULATED_DECISIONS_COMPLETE`
→ `S2_SIMULATED_REVIEWER_APPOINTED`
→ `S3_SIMULATED_REVIEWER_ACCEPTED`
→ `S4_SIMULATED_REVIEW_PASSED`
→ `S5_SIMULATED_WORKFLOW_PASSED`

The trace terminates at `S5`. It has no transition to a real approval state or to implementation authorization. A separate real-world evidence process is required.

## 5. Real-project gate snapshot — preserved, not simulated

At the time this simulation specification is authored, the live F17 register records:

- Technical clause approvals: `OPEN / PENDING EVIDENCE`.
- Independent reviewer: `NOT APPOINTED`.
- Independent review: `NOT PERFORMED`.
- TaskRevision implementation authorization: `NOT GRANTED`.
- PR #102: `OPEN / DRAFT / UNMERGED`.
- `execution_enabled=false`; Executors and Production Credential Issuer remain disabled.

These are live-project statuses, not outputs of the synthetic test cases. Re-check the live register and PR before relying on them as a later-time snapshot.

## 6. Documentation-level validation result

- Test cases specified: 14.
- Positive workflow path specified: yes, simulation-only.
- Negative and stale-evidence paths specified: yes.
- Simulation-to-real promotion prohibited: yes.
- Separate implementation authorization enforced: yes.
- Actual code or automated tests run: no.
- Actual approvals/reviewer appointment/review obtained: no.
- Implementation authorized: no.

**Result:** `SIMULATED_SPECIFICATION_COMPLETE`. This result means the workflow test specification is documented; it is not a real project gate pass.

## 7. Non-authorization

This document authorizes documentation-only workflow modeling. It does not authorize code changes, TaskRevision implementation, schema/SQL/migration work, database access, test execution, CI claims, Executor activation, production credential issuance, PR merge, PR readiness transition, or branch deletion.
