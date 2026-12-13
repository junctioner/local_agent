# WP01 PR01 — Authority Boundary Verification Register

> **GOVERNANCE INTAKE / EVIDENCE REGISTER — NOT AN APPOINTMENT, APPROVAL, OR IMPLEMENTATION AUTHORIZATION**
>
> This document records authority claims and the evidence needed to verify them. It does not confer authority, appoint a person, accept a role on anyone's behalf, approve technical clauses, or authorize implementation.

- Register ID: `AUTHORITY-BOUNDARY-VERIFICATION-001`
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Baseline HEAD before this register: `bb1fed406398ed3f749c6f8e42c2f41f4318e946`
- Related status register: `docs/WP01-PR01-C05-F17-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-STATUS-REGISTER.md`
- Related implementation request: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-VALIDATOR-IMPLEMENTATION-AUTHORIZATION-REQUEST.md`
- Change class: documentation-only authority/evidence intake
- Safety state: `execution_enabled=false`; Executors disabled; Production Credential Issuer disabled

## 1. Purpose and governing rule

Before any formal technical approval, independent-review appointment, or implementation authorization is treated as valid, the project must establish **who has authority to perform that specific act, under what source of authority, and for what scope**.

Authority is action-specific. A person may hold project coordination authority without holding technical approval authority, reviewer-appointment authority, or implementation-signing authority. Repository write access, PR authorship, a recommendation, a prior informal instruction, or a role label alone does not establish every such authority.

**No authority is inferred from silence, convenience, account ownership, or this register's creation.** Where evidence is missing, status remains `PENDING EVIDENCE`.

## 2. Current evidence baseline

The current F17 status register records the following limited facts:

- It records a project-owner role allocation naming `bjw` for specified TR-READ/M2.9.3, TR-DIGEST, M2.9.2 co-approval, and WP01 Canonicalization co-approval roles.
- It records that the project previously accepted a role-acceptance comment for workflow bookkeeping, while preserving the caveat that the comment was authored by `junctioner`, not the `bjw` GitHub account, and that GitHub did not independently verify the asserted authority.
- It records no clause-scoped technical approvals, no independent reviewer appointment/acceptance, no independent review report, and no implementation authorization.

This register does **not** upgrade those recorded facts. In particular, workflow acceptance of the role-acceptance comment is not direct identity-authenticated acceptance by `bjw`, and it does not establish the authority source or scope for unrelated approval acts.

The baseline PR metadata checked while preparing this register showed PR #102 Open, Draft, and Unmerged at HEAD `bb1fed406398ed3f749c6f8e42c2f41f4318e946`.

## 3. Authority matrix

| Authority domain | Required authority to establish | Current evidence/status | Closure evidence required |
|---|---|---|---|
| Project governance / project-owner decisions | Authority to allocate project roles, accept governance records, appoint reviewers, and set project gates | F17 records prior project-owner actions; underlying governing instrument and complete scope are not reproduced here. **VERIFY SOURCE AND SCOPE** | Governing charter, appointment/delegation, or attributable decision identifying the person, powers, limits, effective period, and supersession/revocation rule |
| Technical clause approval | Authority for each specific technical domain and decision ID | F17 records role allocation for named `bjw` roles, but no clause approvals; authority basis and any domain gaps must be checked against source governance records. **PENDING VERIFICATION / APPROVAL** | Source establishing role-holder authority, attributable identity, exact role/domain, decision IDs, frozen document revisions, and explicit disposition |
| Independent reviewer appointment | Authority to appoint a reviewer for the defined scope | Not evidenced as completed. **NOT ESTABLISHED / NOT APPOINTED** | Project-governance source delegating appointment power; attributable appointment naming reviewer and scope |
| Independent review performance | Reviewer eligibility and authority/acceptance to perform the review | No reviewer appointed or accepted; no report. **NOT PERFORMED** | Appointment, explicit reviewer acceptance, competence evidence, independence/conflict disclosure, frozen review baseline, and attributable report |
| Validator implementation authorization | Authority to grant the narrowly scoped validator work request | Request remains awaiting attributable authorization. **NOT GRANTED** | Decision-maker's authority source plus explicit decision bound to exact request and normative input revisions |
| TaskRevision / product implementation authorization | Authority to authorize changes to TaskRevision and associated runtime/data paths | F17 says **NOT GRANTED**. **NOT GRANTED** | Separate attributable authorization by the correct technical/project authority, exact scope, paths, exclusions, test limits, expiry, and revocation |

## 4. Required evidence record for each authority claim

For every person/role/power claim, record all applicable fields:

- Person's full name and stable, verifiable identity (for example, the person's own GitHub account).
- Exact role and authority domain; do not use a generic label such as "owner" without defining powers.
- Source instrument: charter, policy, appointment, delegation, contract, or attributable decision.
- Source location and immutable identifier (document path + blob/commit SHA, or canonical record URL/ID).
- Issuing authority and evidence that the issuer could grant the authority.
- Scope: permitted decisions/actions, affected components/domains, exclusions, and any multi-role co-approval requirement.
- Effective date/time, expiry, suspension, revocation, and supersession conditions.
- Evidence of the person's own acceptance where acceptance is required.
- Verification method and verifier; distinguish document inspection from identity authentication.
- Result: `VERIFIED`, `PARTIALLY VERIFIED`, `PENDING EVIDENCE`, or `REJECTED`, with rationale.

A statement made by another account on a person's behalf is not direct evidence that the named person personally accepted the role unless the governance rules explicitly permit that representation and the representation authority is itself established.

## 5. Decision-specific intake checklist

### 5.1 Project governance authority

- [ ] Identify the governing source that defines the project-owner role.
- [ ] Identify the person currently holding that role and the evidence of appointment.
- [ ] Confirm the role's powers include each action being taken (role allocation, reviewer appointment, gate administration, etc.).
- [ ] Confirm limits, effective period, and revocation/supersession rules.
- [ ] Record any powers that remain reserved to another authority.

### 5.2 Technical approval authority

- [ ] Map each F16 decision ID to its actual accountable domain authority.
- [ ] Verify the source that grants that authority; do not infer unassigned Event, Projection, Host release/deployment, Recovery, taxonomy, or SQLite adapter authority.
- [ ] Verify the named role-holder's identity and acceptance under the applicable governance process.
- [ ] Require an attributable decision against exact frozen paths and blob SHAs.
- [ ] For decisions requiring multiple roles, capture each role's decision separately.

### 5.3 Independent reviewer appointment and review

- [ ] Verify who has appointment power and the source granting it.
- [ ] Record a real candidate's identity and relevant competence.
- [ ] Record independence and conflict-of-interest disclosure.
- [ ] Confirm the reviewer is not the author of the reviewed material and is not a decision-maker whose own work is being reviewed.
- [ ] Record the appointing authority's attributable appointment and the candidate's explicit acceptance.
- [ ] Freeze review baseline and obtain an attributable report with findings and dispositions.

### 5.4 Implementation authorization

- [ ] Verify the authorizer's power for the exact implementation scope.
- [ ] Bind the decision to exact request/document revisions.
- [ ] Enumerate allowed paths, actions, tests, dependencies, and environment.
- [ ] Enumerate excluded paths/actions and production boundaries.
- [ ] Set effective time, expiry, revocation, and stop-work conditions.
- [ ] Confirm prerequisite technical approvals and independent review are closed where required.

## 6. Intake log

No new external authority evidence was supplied with the instruction to begin this register. Therefore, this initial version records the known status without inventing identities, source instruments, acceptance, or decisions.

| Item | Initial result | Evidence / next required input |
|---|---|---|
| Project-owner authority source and exact powers | **PENDING EVIDENCE** | Locate governing charter/appointment/delegation and verify scope |
| `bjw` technical-role authority source and direct role acceptance | **PARTIALLY RECORDED; SOURCE/IDENTITY LIMITATION REMAINS** | Obtain governing role-allocation source and direct attributable acceptance where required |
| Event / Projection / Host / Recovery / taxonomy / SQLite adapter authorities | **PENDING EVIDENCE** | Identify actual accountable authorities from governance source; do not assign by assumption |
| Reviewer-appointment authority | **PENDING EVIDENCE** | Verify appointing power and source |
| Reviewer candidate appointment and acceptance | **NOT APPOINTED** | Requires real candidate, appointment, and explicit acceptance |
| Validator implementation authorizer | **PENDING EVIDENCE; NOT AUTHORIZED** | Verify authorizer power and obtain attributable decision on the exact request |
| TaskRevision implementation authorizer | **NOT GRANTED** | Separate authorization required after prerequisite gates close |

## 7. Next actions and evidence owners

1. **Project governance source:** retrieve the charter, role appointment, delegation, or other authoritative instrument that establishes the project-owner's powers and limits.
2. **Technical role source:** retrieve the source establishing `bjw`'s assigned technical roles and identify any unassigned domains. Obtain direct, attributable role-holder confirmation if required by the governing process.
3. **Reviewer appointment:** identify the authorized appointing role before proposing a candidate; then obtain a real candidate's acceptance and independence/competence evidence.
4. **Implementation authorization:** identify the authorized decision-maker separately for the validator request and TaskRevision work. Do not treat one authorization as covering the other.

These actions are evidence requests and document intake only. This register does not contact people, speak on their behalf, or create their responses.

## 8. Explicit non-authorization and preserved gates

This register authorizes documentation and governance evidence tracking only. It does not authorize:

- any technical clause approval or approval attributed to `bjw` or another person;
- any role appointment, reviewer nomination/appointment, or acceptance on another person's behalf;
- independent review or a claim that review passed;
- validator, TaskRevision, or other implementation;
- dependency declaration, resolution, download, installation, or execution;
- code, schema, SQL, migration, database, runtime, CI, or production changes;
- test execution, Executor activation, or production credential issuance;
- PR merge/closure, Draft-state change, reviewer request, or branch deletion.

Current gates remain:

- Technical approvals: **OPEN / PENDING EVIDENCE**.
- Independent reviewer: **NOT APPOINTED**.
- Independent review: **NOT PERFORMED**.
- Validator implementation: **NOT AUTHORIZED**.
- TaskRevision implementation: **NOT GRANTED**.
- `execution_enabled=false`; Executors disabled; Production Credential Issuer disabled.
- PR #102 must remain **Open / Draft / Unmerged**.

## 9. Change control

Any later evidence must be appended with its source, exact identity, scope, verification result, and date. Do not overwrite an earlier claim in a way that obscures its history. If authority is revoked, expires, or is superseded, record the event and reassess every dependent approval or authorization. A change to this register is not itself an authority grant.
