# WP01 PR01 — Simulation-to-Live Register Consistency Guard

> **DOCUMENTATION SPECIFICATION ONLY — NOT AN EXECUTABLE CHECKER**
>
> This specification prevents synthetic workflow fixtures from being mistaken for
> attributable project evidence. It defines validation rules and expected findings;
> no checker, CI workflow, test, or repository automation is implemented by this
> document. Simulation fixtures remain non-authoritative.

- Guard ID: `SIM-LIVE-GUARD-001`
- Related simulation: `SIM-WP01-PR01-PHASE4-001`
- Related transition test specification: `SIM-WP01-PR01-GATE-TRANSITIONS-001`
- Live status source: `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`
- Authority: none
- Scope: documentation consistency and provenance boundary only

## 1. Objective

Keep two separate ledgers:

1. **Simulation ledger:** synthetic actors, simulated dispositions, fixture revisions and hypothetical reports.
2. **Live governance ledger:** attributable decisions by actual accountable role holders, valid reviewer appointment/acceptance, actual review reports and separately granted implementation authorization.

A simulation result must never update, satisfy, or be used as evidence for a live gate.

## 2. Required provenance fields

Every simulation record must carry all of:
- `record_class: SIMULATION`
- `authority: NONE`
- `synthetic: true`
- `non_authoritative: true`
- `simulation_id`
- `fixture_revision`
- `simulated_actor_id` (placeholder only; no real-person attribution)
- `simulated_disposition`
- `not_for_live_gate_credit: true`

Every live evidence record, if later supplied, must independently establish:
- actual author identity and attributable source;
- actual accountable role and authority basis;
- exact document path, immutable revision/blob identity and clause scope;
- explicit disposition and normative decision text;
- limitations, evidence and rationale;
- valid reviewer independence/competence evidence where relevant;
- no simulation marker or synthetic provenance.

A missing live-evidence field is not repaired by a corresponding simulation field.

## 3. Consistency rules

| Rule | Condition | Required finding |
|---|---|---|
| G-01 | A simulated record is referenced as live approval evidence | `BLOCK — SIMULATION_CANNOT_SATISFY_LIVE_GATE` |
| G-02 | F17 live status says approved/passed but supporting source is synthetic | `BLOCK — FALSE_LIVE_PROMOTION` |
| G-03 | Simulated actor is rendered as an actual named role holder | `BLOCK — SYNTHETIC_IDENTITY_ATTRIBUTION` |
| G-04 | Simulated reviewer appointment/acceptance is rendered as real | `BLOCK — SYNTHETIC_REVIEWER_ATTRIBUTION` |
| G-05 | Review report does not bind to the current frozen revision | `BLOCK — REVIEW_REVISION_MISMATCH` |
| G-06 | Technical approval/review is treated as implementation authorization | `BLOCK — MISSING_SEPARATE_IMPLEMENTATION_AUTHORIZATION` |
| G-07 | Live gate remains pending and simulation says passed | `PASS — LEDGERS_REMAIN_SEPARATE` |
| G-08 | Simulation fixture lacks explicit warning/provenance markers | `BLOCK — SIMULATION_LABEL_MISSING` |
| G-09 | A real evidence record has complete attribution but has not been independently validated | `PENDING — LIVE_EVIDENCE_VALIDATION_REQUIRED` |
| G-10 | No implementation authorization record exists | `BLOCK — IMPLEMENTATION_NOT_AUTHORIZED` |

## 4. Required cross-document assertions

A future checker or manual audit should verify these assertions without treating this specification as evidence that the checks have run:

1. The simulation approval document contains a prominent simulation-only warning.
2. The simulation transition test document contains only synthetic scenarios and states that no actual approvals/review were obtained.
3. F17 retains the live gate statuses independently of simulation outcomes.
4. No simulated actor is presented as `bjw` or another actual person.
5. No simulated reviewer is represented as a real GitHub account.
6. The live implementation-authorization status remains `NOT GRANTED` until a separate attributable authorization is recorded.
7. PR state is read from live GitHub metadata, not inferred from a simulation fixture.
8. Any future automation reports its exact commit, file revisions, checks executed, findings and limitations.

## 5. Expected result against the current documented fixture

This section is an expected-value specification, not a claim that an automated check ran.

| Assertion | Expected value |
|---|---|
| Simulation fixture explicitly labeled synthetic | `true` |
| Simulation transition scenarios explicitly non-authoritative | `true` |
| Live technical approval | `OPEN / PENDING EVIDENCE` |
| Live independent reviewer | `NOT APPOINTED` |
| Live independent review | `NOT PERFORMED` |
| Live implementation authorization | `NOT GRANTED` |
| Simulated pass promoted into live F17 | `false` |
| Implementation enabled by simulation | `false` |

The expected live values above must be re-read from F17 at the time of any actual audit; they are not permanently hard-coded project facts.

## 6. Failure handling

- Any G-01 through G-06 or G-08 violation is a blocking provenance/integrity finding.
- A checker must fail closed; it must not auto-correct F17 or infer a real decision.
- It must report the exact offending file and line/range, the source revision and the violated rule.
- Remediation requires a human-authored correction with preserved history; never silently rewrite an audit trail.
- If evidence is ambiguous, retain the pending state and request attributable evidence.
- A clean simulation consistency check does not close any live governance gate.

## 7. Acceptance criteria for a future implementation

A separately authorized implementation may be considered only after:
- a project owner approves the checker scope and intended enforcement point;
- the checker is designed to be read-only and deterministic;
- positive and negative fixtures include synthetic contamination cases;
- it never mutates F17, PR reviews, reviewer assignments, authorization state or branch protection;
- output clearly distinguishes `PASS`, `BLOCK`, and `PENDING`;
- tests prove simulated evidence cannot satisfy live gates;
- implementation and CI integration receive separate explicit authorization.

No implementation is authorized by this document.

## 8. Current non-authorization boundary

This specification does not authorize:
- creating an executable validator or CI workflow;
- changing F17 live statuses or any formal approval record;
- TaskRevision code, API, Ports, adapter, schema, SQL or migration work;
- database access, test execution or claims of CI success;
- reviewer appointment, review completion or implementation authorization;
- Executor activation, production credential issuance, PR merge or Draft-state transition.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.

## 9. Documentation review checklist

- [x] Simulation and live evidence are defined as separate ledgers.
- [x] Synthetic identity attribution is prohibited.
- [x] Revision binding is required for live decisions and reviews.
- [x] Implementation authorization is treated as a separate gate.
- [x] Fail-closed findings and remediation boundaries are defined.
- [x] The document states that no executable checker has been built or run.

**Documentation result:** `SPECIFICATION_RECORDED` — not an automated test pass and not a live governance approval.
