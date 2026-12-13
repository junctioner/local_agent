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


## 10. Prior governance records discovered in the current PR tree — 2026-12-13

A subsequent recursive Git-tree inspection at the register's current PR lineage found the following existing governance records. These must be read together with this register; the initial §6 intake was a first-pass statement based on the evidence then surfaced and is refined by this addendum.

| Existing record | Blob SHA at inspected commit | What it records | What it does not establish |
|---|---|---|---|
| `docs/WP01-PR01-D-GOVERNANCE-AUTHORITY-DISCOVERY-AUDIT.md` | `6dc0bbe061ef6f536dd9ec92718bcbb875aa7d38` | Earlier bounded repository-tree audit found no authoritative appointment source in that inspected tree and no named incumbent in the then-inspected records | It does not prove external/private governance sources do not exist; its tree checkpoint predates this register |
| `docs/WP01-PR01-D-PROJECT-OWNER-GOVERNANCE-AUTHORIZATION-AND-ROLE-APPOINTMENT-DECISION.md` | `5cbe2231e7d06bf3b30dd2b00d47bc48bbce8633` | Records a user instruction selecting governance option A; establishes TR-DIGEST functional role, ratifies TR-READ role-level accountability to M2.9.3 owner, and defines clause-scoped co-approval boundaries | Does not identify all named incumbents, authenticate the user's external organizational appointment, or approve technical clauses |
| `docs/WP01-PR01-GOVERNANCE-MODULE-OWNER-CLAUSE-APPROVAL-INDEPENDENT-REVIEW-DECISION.md` | `189c48558b9cc7e2bed75ee4d1363ec5393a4404` | Records the user's explicit direction that named module-owner roles point to `bjw`, including TR-READ, TR-DIGEST, M2.9.2 and WP01 Canonicalization; requires separate independent review | Does not prove `bjw` personally accepted each role, authenticate the GitHub identity-to-person mapping, or establish an independent reviewer |
| `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md` | `34eeb6a8b05dc1cdc76a47c10adf684b2eadc821` | Records project-owner adoption of several recommended design positions, while leaving byte-exact DIG-04..06 and other clause-level details open | Explicitly is not `bjw`'s personal technical approval and is subject to independent review; does not authorize implementation |

### 10.1 Refined authority conclusions

1. **Project-owner decision within this project workflow:** prior user instructions and the corresponding repository records document role-level governance allocation and project-owner adoption decisions. They are valid records of what was instructed in the project conversation. The repository cannot independently authenticate the user's external corporate/legal authority; that remains outside the evidence available here.
2. **Functional role allocation:** TR-READ and TR-DIGEST roles and the clause-scoped co-approval model have already been established at the project-record level. The named-incumbent direction to `bjw` is also already recorded. Do not ask the user to repeat these decisions.
3. **Role-holder acceptance and attributable technical decisions:** still require evidence from the actual role holder under the project's acceptance process. The earlier workflow role-acceptance comment retains its authorship/source limitation. No clause-scoped `bjw)-authored approval is inferred.
4. **Independent reviewer appointment:** still requires a real person other than `bjw`, an evidenced appointing authority, competence and conflict disclosure, appointment, and explicit acceptance.
5. **Implementation authorization:** remains a separate gate and has not been granted.

### 10.2 Corrected intake status

| Item | Refined status |
|---|---|
| Project-owner role allocation / governance decisions | **RECORDED IN PROJECT WORKFLOW; EXTERNAL AUTHORITY BASIS NOT INDEPENDENTLY AUTHENTICATED** |
| TR-READ functional accountability | **RECORDED: M2.9.3 OWNER ROLE** |
| TR-DIGEST functional role | **ESTABLISHED IN PROJECT RECORD** |
| Named module-owner direction | **RECORDED: `bjw` FOR THE FOUR LISTED ROLES** |
| Direct role-holder acceptance / identity attribution | **LIMITED / PENDING DIRECT ATTRIBUTABLE EVIDENCE** |
| Clause-scoped technical approvals | **OPEN / PENDING EVIDENCE** |
| Unassigned domain authorities | **PENDING; DO NOT INFER** |
| Reviewer appointment authority and reviewer acceptance | **PENDING / NOT APPOINTED** |
| Independent review | **NOT PERFORMED** |
| Validator implementation authorization | **NOT GRANTED** |
| TaskRevision implementation authorization | **NOT GRANTED** |

### 10.3 Process correction

The next evidence request should not ask the project owner to reselect the already recorded role allocation. It should instead request only the missing evidence:
- the actual governance instrument or attributable basis that establishes the project-owner's authority, if external authority validation is required;
- direct, attributable acceptance by `bjw` of the already-recorded role scopes, where required;
- clause-scoped technical decisions from `bjw` against exact frozen revisions;
- appointment authority plus a real independent reviewer's nomination, acceptance, competence and independence evidence.

No external person has been contacted by this audit. No response, acceptance, approval, appointment, or review has been created or implied by this addendum.


## 11. Live evidence-surface recheck — 2026-12-13

A fresh read of PR #102 was performed before this addendum.

### 11.1 Observed GitHub evidence

- PR #102 is **Open / Draft / Unmerged** at HEAD `1de02552060fde8380af2607477261a96b124708`.
- The PR conversation contains 24 issue comments. Every comment in the retrieved conversation is authored by GitHub account `junctioner`; **no comment authored by GitHub account `bjw` is present**.
- The previously recorded role-acceptance statement remains comment [#7665516829](https://github.com/junctioner/local_agent/pull/102#issuecomment-7665516829). Its GitHub author is `junctioner`, not `bjw`. Its claim to speak for the designated roles remains subject to the previously documented source/authority limitation. It is not direct GitHub evidence of a `bjw`-authored acceptance or technical decision.
- Formal PR review submissions: **0**.
- The current `bjw` technical clause approval package was fetched at blob `00bb5f32810cc1fed6943db62a611a26b8c2cd5c`. Its own status says **PREPARED FOR CLAUSE-SCOPED DECISIONS — NO TECHNICAL APPROVAL RECORDED**. It is a decision aid, not a completed response.
- The latest authority-boundary register before this addendum was blob `2fb0227776430aa18bb6faa9df348cb7db7f32f9`.

### 11.2 Resulting evidence disposition

| Evidence item | Live result |
|---|---|
| Project-owner role allocation | Previously recorded; no reselection requested |
| Workflow role-acceptance statement | Recorded with source/author limitation; not direct `bjw` authorship |
| Direct `bjw` role acceptance | **NOT VERIFIED IN PR #102 CONVERSATION** |
| Clause-scoped technical decisions | **NONE FOUND; OPEN / PENDING EVIDENCE** |
| Formal review submission | **NONE FOUND** |
| Independent reviewer nomination / appointment / acceptance | **NOT EVIDENCED / NOT APPOINTED** |
| Independent review report | **NOT FOUND / NOT PERFORMED** |
| Validator implementation authorization | **NOT GRANTED** |
| TaskRevision implementation authorization | **NOT GRANTED** |

This is a bounded statement about the retrieved PR conversation and review surface; it does not prove that no evidence exists in another authorized channel or external governance system.

### 11.3 Actionable next handoff — no duplicate decision request

The existing formal request at [PR comment #7666682443](https://github.com/junctioner/local_agent/pull/102#issuecomment-7666682443) already specifies the required clause-scoped decisions and reviewer intake. The existing package `docs/WP01-PR01-BJW-TECHNICAL-CLAUSE-APPROVAL-PACKAGE.md` supplies the decision sheets and source baseline. Therefore this update does not issue a redundant request or represent that any person was contacted.

The next valid state transition requires evidence to arrive through an attributable channel:
1. `bjw` directly confirms acceptance of the already-recorded role scopes, if direct acceptance is required by the governing process.
2. Each applicable role holder records a separate clause-scoped disposition against the exact frozen document revisions. For multi-role decisions, each role's approval must be separately attributable.
3. The authorized project-owner role identifies/appoints a real eligible independent reviewer; the candidate supplies competence and conflict/independence evidence and explicitly accepts.
4. The reviewer publishes a report against the final frozen commit and blob set.

Until those inputs exist, the register remains an evidence-intake record only. No approval, appointment, review result, or implementation authorization is inferred from this recheck or its commit.

### 11.4 Safety and PR controls reaffirmed

No external person was contacted, no response was fabricated, and no role or decision was attributed to `bjw`. No code, schema, SQL, migration, database, dependency, test, runtime, CI, credential, or execution setting was changed. `execution_enabled=false`; Executors and Production Credential Issuer remain disabled. PR #102 remains Open / Draft / Unmerged.


## 12. Role-acceptance rule reconciliation and approval-package baseline check — 2026-12-13

A cross-check of the existing C05-F16 intake, the original role-acceptance comment, the project-owner governance decision, and the four-role allocation decision identified a distinction that must remain explicit.

### 12.1 Role acceptance — current workflow rule

- The project-owner-approved workflow records role acceptance through PR comment [#7665516829](https://github.com/junctioner/local_agent/pull/102#issuecomment-7665516829).
- That comment was authored by `junctioner`, not the `bjw` GitHub account. It expressly asserts authority to speak for the designated `bjw` account/person, but GitHub authorship alone does not independently authenticate that assertion.
- The later C05-F16 intake (blob `7834f2768782bd87ef544f49b27a29ae4b4ac870`) expressly classifies the existing role acceptance as **RECORDED WITH AUTHORSHIP LIMITATION** and states that fresh direct `bjw` confirmation is **SUPPLEMENTARY ONLY UNDER THE CURRENT PROJECT-OWNER RULE**.
- Accordingly, under the currently recorded project workflow, role acceptance is **RECORDED WITH SOURCE/AUTHORSHIP LIMITATION**. A fresh `bjw`-authored confirmation is not an additional blocking prerequisite unless the project owner changes the adopted evidence rule or a governing instrument requires it.
- This does not upgrade the comment into direct `bjw` authorship, independently authenticated identity, or proof of external organizational authority.

This clarification supersedes any implication in earlier intake wording that a fresh direct `bjw` confirmation is necessarily required before technical decisions can be collected. The historical observation that no `bjw`-authored PR comment exists remains factually correct.

### 12.2 Technical approval remains a separate open gate

The role-acceptance workflow does not approve any technical clause. The C05-F16 intake and the `bjw` technical clause package remain decision requests, not completed approvals. Required clause-scoped responses must still be attributable to the applicable role holder, identify the decision ID, exact normative rule, source revision, evidence, limitations and rationale. Cross-domain decisions require each applicable role's separate concurrence.

### 12.3 Frozen approval-package source baseline — static check

The current branch copies of the six controlling source documents were fetched and their blob SHAs compared with the six SHAs listed in `docs/WP01-PR01-BJW-TECHNICAL-CLAUSE-APPROVAL-PACKAGE.md` (package blob `00bb5f32810cc1fed6943db62a611a26b8c2cd5c`).

| Source | Current blob SHA | Package baseline |
|---|---|---|
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | `31440375e405d1468b1ae852e7fb210ad26b4f09` | MATCH |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | `609df3545d13d8a7520f126a952f880d0e1c11e8` | MATCH |
| `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` | `ef965a3053b50f062cbfd4bbd32dc37ca159f9c7` | MATCH |
| `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-CONTRACT-RECONCILIATION.md` | `672487d9c99d499503f52610b57d664db31f2560` | MATCH |
| `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-CONTRACT-RECONCILIATION.md` | `0e1fc17bea5e07cf4e434dd13882d65020f30774` | MATCH |
| `docs/WP01-PR01-D-TASKREVISION-DURABLE-PERSISTENCE-BOUNDARY-AUDIT.md` | `2f4f53df213031c4183516db9abe23eee0f59e97` | MATCH |

All six source blob SHAs match the package baseline at this check. The approval package itself is a decision aid; this consistency check does not freeze the entire F16 decision inventory, approve any clause, or constitute independent review. F16's current blob is `7834f2768782bd87ef544f49b27a29ae4b4ac870`.

### 12.4 Updated gate disposition

- Role allocation: RECORDED.
- Role acceptance under the currently adopted project-owner workflow rule: **RECORDED WITH SOURCE/AUTHORSHIP LIMITATION**; fresh direct `bjw` confirmation is supplementary, not a current blocking prerequisite.
- Clause-scoped technical approvals: OPEN / NOT PROVIDED.
- Independent reviewer: NOT APPOINTED.
- Independent review: NOT PERFORMED.
- Validator and TaskRevision implementation authorization: NOT GRANTED.
- No external person was contacted, and no response or approval was created. No implementation, dependency, test, runtime, credential or execution change was made.
