# WP01 PR01 — C05-F17 Technical Approval and Independent Review Status Register

- Status: **EVIDENCE COLLECTION OPERATIONALIZED — TECHNICAL APPROVALS NOT RECEIVED — REVIEWER NOT APPOINTED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Baseline HEAD inspected before this document: `42ba718f05c8b3a46b806b9bc6ca1fa0aedf6373`
- Evidence surfaces inspected: PR #102 metadata, PR conversation comments, F16 intake, remaining technical closure queue, bjw approval package and cross-document audit
- Change class: documentation-only governance/status register
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive result

This document turns F16 into a live, clause-scoped status register and defines the shortest valid closure sequence.

**Verified outcome at the inspection point:**
- The project-owner designation of `bjw` and the project's acceptance of the existing role-acceptance comment remain recorded.
- No clause-scoped technical approval was found in the inspected PR discussion or formal review surface.
- No independent reviewer appointment or acceptance was found.
- No independent review report was found.
- TaskRevision implementation authorization remains NOT GRANTED.

The existing role-acceptance comment is `https://github.com/junctioner/local_agent/pull/102#issuecomment-7665516829`. Its GitHub author is `junctioner`, while its body states that the author is authorized to speak for the designated `bjw` roles. The project owner previously accepted this comment as workflow role-acceptance evidence. This register preserves that limited acceptance and the source-attribution caveat; it does not claim that the GitHub author is `bjw`, that GitHub independently verified the asserted authority, or that any technical clause was approved.

The PR conversation contains a separate Host Launch Adapter evidence-request comment (`issuecomment-7626960081`), not a WP01 PR01 TaskRevision technical approval. No formal review submission was present in the inspected review surface.

## 2. Gate status

| Gate | Required evidence | Verified status | Closure rule |
|---|---|---|---|
| Project-owner role allocation | Project-owner decision naming role holders | RECORDED: `bjw` designated for TR-READ/M2.9.3, TR-DIGEST, M2.9.2 co-approval and WP01 Canonicalization co-approval | Change only through an authoritative project-owner decision |
| Role acceptance | Attributable role-holder acceptance | ACCEPTED FOR THIS WORKFLOW WITH SOURCE/AUTHORSHIP LIMITATION | Do not upgrade to direct bjw-authored confirmation |
| Technical clause approvals | Role-holder-authored, clause-scoped decisions tied to exact immutable revisions | **OPEN — NONE RECEIVED/VERIFIED** | Every required role approves or explicitly rejects/limits each applicable decision |
| Unassigned domain authorities | Authoritative role-holder mapping for M2.9.6 Event, Projection, Host release/deployment, Recovery and taxonomy clauses | **OPEN — NOT ESTABLISHED BY THE CURRENT ROLE MAP** | Obtain authority from governance source; do not infer assignment to bjw |
| Independent reviewer appointment | Named person, appointing authority, competence, independence/conflict declaration, scope, acceptance | **NOT APPOINTED** | All appointment fields complete and reviewer explicitly accepts |
| Independent review | Review report against exact commit and document blob revisions | **NOT PERFORMED** | Reviewer records findings, disposition, evidence and unresolved issues |
| Implementation authorization | Separate explicit authorization defining scope and constraints | **NOT GRANTED** | Only after technical approvals and independent review close |

## 3. Clause-scoped technical decision register

Decision IDs and required scope are inherited from F16. Status below is the verified intake state, not a technical judgment.

| Decision IDs | Required role(s) | Required decision scope | Status |
|---|---|---|---|
| F16-TRD-01 | TR-DIGEST (`bjw`) | Exact digest envelope members, framing and canonical byte input | OPEN — no decision |
| F16-TRD-02 | TR-DIGEST (`bjw`) + WP01 Canonicalization (`bjw`) | Canonicalization/profile/version identity and compatibility mapping | OPEN — no decision |
| F16-TRD-03 | TR-DIGEST (`bjw`) + M2.9.2 (`bjw`) | Historical digest eligibility and Path A/B/C treatment | OPEN — no decision |
| F16-TRD-04 | TR-DIGEST (`bjw`) + M2.9.2 (`bjw`) | Persisted schema/profile binding and alias rejection | OPEN — no decision |
| F16-TRD-05 | TR-DIGEST (`bjw`) + M2.9.3 (`bjw`) | SQLite TEXT byte-roundtrip normative contract and evidence boundary | OPEN — no decision |
| F16-SCH-01 | M2.9.2 (`bjw`) | TaskRevision fields, keys, uniqueness and immutability | OPEN — no decision |
| F16-SCH-02 | M2.9.2 (`bjw`) | Duplicate/idempotency and revision advancement semantics | OPEN — no decision |
| F16-SCH-03 | M2.9.2 (`bjw`) + TR-DIGEST (`bjw`) | C1 historical import deferral and later import entry criteria | OPEN — no decision |
| F16-SCH-04 | M2.9.2 (`bjw`) | Durable source disposition, physical representation, atomicity and recovery | OPEN — no decision |
| F16-SCH-05 | M2.9.2 (`bjw`) + M2.9.6 Event authority | v5 event/projection semantics under deferred import | OPEN — event authority also unresolved |
| F16-SCH-06 | M2.9.2 (`bjw`) + Host release/deployment authority | Immutable artifacts and P0–P7 deployment compatibility | OPEN — Host authority unresolved |
| F16-READ-01 | TR-READ/M2.9.3 (`bjw`) | Exact revision read contract and binding/read-set responsibility | OPEN — no decision |
| F16-READ-02 | TR-READ/M2.9.3 (`bjw`) + taxonomy authority | Absence vs unavailable/incomplete/unverifiable/FAIL | OPEN — taxonomy authority unresolved |
| F16-READ-03 | M2.9.3 (`bjw`) + SQLite adapter authority | Same-snapshot RO-UoW and adapter evidence contract | OPEN — no decision |
| F16-READ-04 | M2.9.3 (`bjw`) + Host authority | Startup admission, maintenance gate, restart/restore and write denial | OPEN — Host authority unresolved |
| F16-EVT-01 | M2.9.6 Event authority | Event ledger/hash/transaction/profile/head proof | OPEN — authority and decision unresolved |
| F16-EVT-02 | M2.9.6 Event authority | Migration-origin `task.received` event semantics | OPEN — authority and decision unresolved |
| F16-PRJ-01 | Projection authority | Projection source alignment and non-authoritative boundary | OPEN — authority and decision unresolved |

A role listed twice on a multi-role decision must make an attributable decision in each role. A single approval cannot be imputed to a second role merely because the same person was nominated for both. The role-holder must identify each role exercised.

## 4. Evidence acceptance and intake rules

A technical approval is accepted only when the evidence contains:
1. the exact decision ID;
2. the role exercised and the source establishing authority;
3. exact repository, branch, commit SHA, document path, section and blob SHA;
4. an explicit disposition: `APPROVE`, `REJECT`, `APPROVE WITH LIMITATIONS`, or `NEEDS REVISION`;
5. exact normative wording/value/byte behavior accepted or rejected;
6. limitations and excluded populations;
7. evidence actually reviewed, including an explicit `NOT AVAILABLE` where appropriate;
8. technical rationale and superseded decision reference;
9. attributable role-holder-authored GitHub review/comment or another traceable acknowledgement.

The following do not close an approval: role acceptance, project-owner adoption of a recommendation, “按推荐值”, a general PR approval without clause mapping, commit authorship, repository administration, or a reaction.

A decision that depends on an unresolved authority (Event, Projection, Host release/deployment, Recovery or taxonomy) remains blocked until the authority is established. Do not route it to `bjw` by assumption.

## 5. Independent reviewer appointment — minimum complete record

No candidate identity is currently recorded. The project must supply and appoint a real person; the register must not invent one.

Required appointment record:
- reviewer full name and unambiguous professional identity;
- GitHub account or other traceable review identity;
- appointing authority and source;
- explicit acceptance of the appointment;
- competence evidence for each assigned domain;
- independence statement and conflict-of-interest disclosure;
- confirmation that reviewer is not `bjw` and is not an author of the material being reviewed;
- exact scope, excluded scope and review baseline commit;
- review method and required output format.

If a candidate is not independent for one domain or document, exclude that scope or appoint another reviewer. A GitHub review request alone is not an appointment. A review submission without documented appointment/eligibility is not sufficient to close the governance gate.

## 6. Fastest valid execution sequence

1. Freeze the current candidate document revisions and publish a decision index containing each path, section and blob SHA.
2. Obtain the four assigned-role decision sets from `bjw` (TR-READ/M2.9.3, TR-DIGEST, M2.9.2 co-approval, WP01 Canonicalization co-approval). Each response must be attributable and clause-scoped.
3. Establish the actual accountable authorities for Event, Projection, Host release/deployment, Recovery and taxonomy; route only their own clauses to them.
4. Validate decision completeness and cross-role consistency. Record REJECT / NEEDS REVISION / limitations without silently converting them to approval.
5. Obtain project-owner appointment of an eligible independent reviewer and the reviewer's explicit acceptance.
6. Freeze the approved revisions; reviewer examines those exact revisions and produces a signed/attributable report.
7. Resolve findings, re-freeze changed revisions and obtain targeted re-review where needed.
8. Update the closure queue and request separate implementation authorization only after all preceding gates close.

This is the minimum defensible sequence. Parallel work is allowed only across independent owner decisions; reviewer final review must be against the final frozen revisions.

## 7. What is and is not completed by F17

Completed:
- PR #102 discussion/review surfaces were inspected for relevant approval and reviewer evidence.
- Role-acceptance source attribution was rechecked and its limitation retained.
- F16 decision IDs were converted into a per-decision status register.
- Missing authority domains and reviewer appointment evidence were explicitly separated from bjw's accepted role set.
- A shortest valid closure sequence and evidence acceptance rule are now recorded.

Not completed:
- no technical clause was approved by F17;
- no missing domain authority was appointed;
- no reviewer candidate was named or appointed;
- no reviewer acceptance or independent review report exists;
- no implementation authorization was granted.

## 8. Explicit non-authorization

F17 authorizes documentation/status tracking only. It does not authorize:
- code, schema, SQL, migration, API, Ports, repository, adapter, UoW, TaskStore, EventStore or runtime changes;
- normative golden-vector creation, database operation, migration, restore or test/CI execution;
- Executor activation, process execution, Evidence-source admission or production credential issuance;
- external contact or representation of another person's approval;
- PR merge/closure, Draft-state change, reviewer request, or branch deletion.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.


---

## 9. Live verification addendum — 2026-12-13

F17 was rechecked against live GitHub data after the earlier baseline recorded above. The live PR metadata and branch reference now agree on:

- PR #102: **Open / Draft / Unmerged**.
- Current branch HEAD: `bef3e0b5a99f5e7e3a8f4037c97cb6aa39789eac`.
- Requested individual reviewers: none.
- Requested team reviewers: none.
- Formal PR reviews: **0**.
- Inline review comments: **0**.
- PR issue comments: **2**. The two inspected comments are the existing role-acceptance evidence (`issuecomment-7665516829`) and the Host Launch Adapter evidence request (`issuecomment-7626960081`). Neither is a clause-scoped TaskRevision technical approval; no response to the Host evidence request is present in the inspected discussion.

The current branch document blob identities for the primary candidate set are:

| Document | Blob SHA |
|---|---|
| `docs/WP01-PR01-TR-DIGEST-BYTE-EXACT-CANDIDATE-V1.md` | `88a176f81fe3d5a308ca980030c919a84b3da715` |
| `docs/WP01-PR01-TR-READ-EXACT-REVISION-PORT-CANDIDATE-V1.md` | `03a79e773bd3e79b834eca1602d3391b71e966a9` |
| `docs/WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md` | `1b3128824546ad79b3fd9d2280403f5fef03527a` |
| `docs/WP01-PR01-C05-F01-PERSISTED-DIGEST-PROFILE-MAPPING-DECISION.md` | `3f67b2f330d82ab53636a50a27dc3ab0bcba8d4e` |
| `docs/WP01-PR01-C05-F02-DIGEST-UNIQUENESS-AND-REVISION-SEMANTICS-DECISION.md` | `92bc8a24de6e2e193bd7ff28a3db6d6cb1ae7d16` |
| `docs/WP01-PR01-C05-F03-TASKREVISION-BINDING-READSET-DECISION.md` | `dbc5fd75f62f37560b829eb5655ae5a8b76c291b` |
| `docs/WP01-PR01-C05-F04-READ-OUTCOME-AND-ERROR-TAXONOMY-MAPPING-DECISION.md` | `b454caf571de6af072c4a7cbc31f6c085b3f8d43` |
| `docs/WP01-PR01-C05-F05-SQLITE-TEXT-BYTE-ROUNDTRIP-EVIDENCE-DECISION.md` | `7c64484a9b01381f1908328636f6526efec2425c` |
| `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md` | `ff091c0cbd2ef995ce1ff1c804f5cbd82ec63203` |
| `docs/WP01-PR01-C05-F15-C1-DEFERRED-IMPORT-M2-9-2-MIGRATION-DESIGN-DELTA-CANDIDATE.md` | `ad19fae1fea088eb92a3e062e1a311fc7247c701` |
| `docs/WP01-PR01-C05-F16-TECHNICAL-APPROVAL-AND-INDEPENDENT-REVIEW-EVIDENCE-INTAKE.md` | `7834f2768782bd87ef544f49b27a29ae4b4ac870` |

The role-acceptance comment remains accepted for workflow bookkeeping under the project's prior rule, with its authorship/source caveat. No technical decision, reviewer appointment/acceptance, or independent review was found. The reviewer gate and all clause-approval gates therefore remain open.

**Revision handling:** the earlier F17 baseline HEAD `42ba718f05c8b3a46b806b9bc6ca1fa0aedf6373` is historical. For any review starting now, use current HEAD `bef3e0b5a99f5e7e3a8f4037c97cb6aa39789eac` and the blob SHAs listed above. If any listed blob changes, refreeze and review the changed revision.


## 10. Formal Phase Four follow-up posted to PR conversation

A formal request was posted to PR #102 conversation at [issuecomment-7666682443](https://github.com/junctioner/local_agent/pull/102#issuecomment-7666682443).

The comment requests:
- clause-scoped technical decisions from the already designated `bjw` roles for F16-TRD-01..05, F16-SCH-01..06 and F16-READ-01..04, including explicit role attribution and one of the four required dispositions;
- project-owner identification of the unassigned Event, Projection, Host release/deployment, Recovery, Taxonomy and SQLite adapter authorities where applicable;
- nomination of a real independent reviewer with GitHub identity, competence evidence, domain scope, independence/conflict disclosure, followed by project-owner appointment and explicit candidate acceptance.

**Posting the request is not evidence that any response, approval, nomination, appointment or acceptance has occurred.** Until attributable responses are received and validated, all technical approval statuses remain OPEN, reviewer status remains NOT APPOINTED, and independent review remains NOT PERFORMED.


## 11. Project-owner instruction recorded — 2026-12-13

The project owner instructed: **“提交记录”**, following the proposed handling that records the project-owner decision while preserving the distinction between project-owner adoption, accountable technical approval and independent review.

This instruction is recorded as the following project-level disposition:

- The project owner adopts the recommended administrative handling and directs that the current gate status and outstanding evidence be recorded in this register.
- This is a project-owner instruction to maintain and publish the governance record. It is **not** a technical clause approval attributed to `bjw`, and it does not approve any F16 decision ID or freeze a normative technical contract.
- Technical clause approvals remain **OPEN / PENDING EVIDENCE** until attributable, clause-scoped decisions are received from the applicable real role holders against the exact revisions.
- Independent reviewer appointment remains **NOT APPOINTED**. Independent review remains **NOT PERFORMED** until an eligible person is actually nominated, appointed by the authorized project owner, explicitly accepts, and issues a review report against the frozen revisions.
- No technical approval or independent-review pass is inferred from the project owner's instruction, the act of committing this record, or the author of this commit.

### 11.1 Authorization boundary reaffirmed

This record update authorizes documentation/status tracking only. It does not authorize TaskRevision implementation, code/schema/SQL/migration changes, database operations, test execution, Executor activation, production credential issuance, PR merge/closure, Draft-state transition, or branch deletion. `execution_enabled=false`; all Executors and the Production Credential Issuer remain disabled.

### 11.2 Evidence and live PR state

- Source instruction: project-owner message in the ChatGPT conversation on 2026-12-13, “提交记录”.
- Repository record: this F17 section, committed to the PR #102 head branch.
- PR #102 remains Open / Draft / Unmerged at the time of this update.
- This section records the project-owner instruction only; it does not create missing third-party evidence.


## 12. Blocking-gate escalation and live evidence recheck — 2026-12-13

Following the project owner's instruction to force execution of Phase Four, a live recheck and formal escalation were performed.

### 12.1 Live evidence observed before escalation

- PR #102 was Open / Draft / Unmerged at HEAD `f7e34db52c5bc9c49f8a5fd1125a7330d33f2383`.
- Requested individual reviewers: none; requested team reviewers: none.
- Formal PR reviews: none.
- The conversation contains the prior role-acceptance comment and formal clause-approval/reviewer-intake request. No attributable clause-scoped technical decision response to that request was present in the retrieved comments.
- No independent reviewer nomination, appointment, explicit acceptance, or review report was evidenced.
- The role-acceptance comment authored by `junctioner` remains limited to workflow bookkeeping under the previously recorded project-owner rule; it is not a clause approval and is not authored by the `bjw` GitHub account.

### 12.2 Escalation action

A blocking-gate escalation was posted to the PR conversation: [issuecomment-7666872629](https://github.com/junctioner/local_agent/pull/102#issuecomment-7666872629).

It requires:
1. Attributable, clause-scoped decisions from the designated `bjw` role holders for the applicable F16-TRD, F16-SCH and F16-READ decision IDs, tied to exact reviewed revisions.
2. Project-owner nomination and appointment of an eligible independent reviewer, plus the candidate's explicit acceptance and independence/competence evidence.
3. An attributable independent review report against the final frozen revisions.

The escalation is a request and audit action; it does not compel or impersonate any person and is not itself evidence of a response.

### 12.3 Gate result

- Technical clause approvals: **OPEN / PENDING EVIDENCE**.
- Independent reviewer: **NOT APPOINTED**.
- Independent review: **NOT PERFORMED**.
- TaskRevision implementation authorization: **NOT GRANTED**.

### 12.4 Safety boundary

PR #102 remains Draft and unmerged. This escalation authorizes documentation and governance tracking only. It does not authorize implementation, code/schema/SQL/migration changes, database operations, test execution, Executor activation, production credential issuance, or PR state transition. `execution_enabled=false`; all Executors and the Production Credential Issuer remain disabled.


## 13. Live PR01 evidence checkpoint — 2026-12-14

A fresh read-only verification was performed against PR #102 after the Round 37 documentation-only audit.

### 13.1 Exact repository state

- PR: `https://github.com/junctioner/local_agent/pull/102`
- State at verification: **Open / Draft / Unmerged**.
- Base branch: `main`; observed base SHA: `08041cda1e66096d86e663041de68c12fd2fb941`.
- Observed head before this register update: `c8dfddf8e5a15ffc3769dce0f47058fcff5ff337`.
- Latest preceding governance checkpoint: Round 37, issue comment `7674457781`.
- Formal PR reviews: **0**.
- Inline review threads: **0**.
- Requested individual/team reviewers: **none**.
- Issue-comment count returned by the all-pages fetch: **59**.

### 13.2 Candidate revision pin verification

The following current blob SHAs were re-fetched at the observed pre-update HEAD and match the revision pins already recorded in §9:

| Candidate | Current blob SHA | Result |
|---|---|---|
| TR-DIGEST | `88a176f81fe3d5a308ca980030c919a84b3da715` | MATCH |
| TR-READ | `03a79e773bd3e79b834eca1602d3391b71e966a9` | MATCH |
| M2.9.2 TaskRevision schema alignment | `1b3128824546ad79b3fd9d2280403f5fef03527a` | MATCH |
| C05-F01 | `3f67b2f330d82ab53636a50a27dc3ab0bcba8d4e` | MATCH |
| C05-F02 | `92bc8a24de6e2e193bd7ff28a3db6d6cb1ae7d16` | MATCH |
| C05-F03 | `dbc5fd75f62f37560b829eb5655ae5a8b76c291b` | MATCH |
| C05-F04 | `b454caf571de6af072c4a7cbc31f6c085b3f8d43` | MATCH |
| C05-F05 | `7c64484a9b01381f1908328636f6526efec2425c` | MATCH |
| C05-F14 | `ff091c0cbd2ef995ce1ff1c804f5cbd82ec63203` | MATCH |
| C05-F15 | `ad19fae1fea088eb92a3e062e1a311fc7247c701` | MATCH |
| C05-F16 | `7834f2768782bd87ef544f49b27a29ae4b4ac870` | MATCH |

This confirms the listed candidate document revisions have not changed since the §9 pin set. It does not constitute approval of their contents.

### 13.3 Discussion and approval evidence result

The latest discussion checkpoint is Round 37. It records that D27-01..D27-14 remain OPEN / PROPOSED; the fourteen forms are not signable; item-level dependencies are not established; and the signing package is not ready to freeze.

The live formal-review surfaces remain empty. No attributable clause-scoped technical approval, independent-reviewer appointment/acceptance, or independent review report was evidenced in this verification.

### 13.4 Gate disposition

- bjw role acceptance: retain only the previously documented workflow-bookkeeping scope and authorship caveat.
- Technical clause approvals: **OPEN / PENDING EVIDENCE**.
- Missing domain authorities: **NOT ESTABLISHED**.
- Independent reviewer: **NOT APPOINTED**.
- Independent review: **NOT PERFORMED**.
- TaskRevision implementation authorization: **NOT GRANTED**.
- PR #102: retain **Open / Draft / Unmerged**.

### 13.5 Next valid action

The next action is controlled intake of real, attributable evidence—not another speculative template round. The authorized project owner must provide/verify the applicable authority-chain evidence and appoint/obtain acceptance from a qualified independent reviewer; designated technical owners must submit clause-scoped decisions bound to the pinned revisions. Only then can the package be frozen and independently reviewed.

This checkpoint is a documentation/status update only. It does not create or imply any third-party identity, authority, approval, appointment, acceptance, review result, or implementation grant. No code/schema/SQL/migration changes, database operations, tests/CI, Executor activation, production credential issuance, PR merge, or Draft-state transition is authorized. `execution_enabled=false` remains in force.


## 14. Identity mapping clarification — 2026-12-14

The user explicitly clarified that `bjw` and GitHub login `junctioner` refer to the same person. This supersedes wording in earlier checkpoints that could be read as treating them as two different people. The PR #102 role-acceptance comment `issuecomment-7665516829`, authored under `junctioner`, is therefore attributable to the designated `bjw` role holder under this user/project-owner identity mapping.

This clarification resolves the username/person distinction for this workflow. It does not assert that GitHub or an independent third party has verified civil identity. The existing project-owner acceptance of the comment as role-acceptance evidence remains valid; no duplicate role-acceptance submission is required for that gate.

No technical clause decision is thereby approved. F16-TRD, F16-SCH and F16-READ decisions remain open pending explicit clause-scoped dispositions tied to exact revisions. The independent reviewer must be a different person from `bjw`/`junctioner` and from the author of the material under review. Reviewer appointment, independent review, formal technical approval and implementation authorization remain separate unmet gates.

## 10. Superseding workflow disposition — single-developer project
Date: 2026-12-16

The project owner has superseded the multi-role technical-approval and independent-review workflow. This register remains as historical evidence of the earlier intake process, but its approval and reviewer gates are no longer current implementation prerequisites.

Current workflow:
- The assistant acts as the single technical design decision-maker for recommendations and records the rationale, assumptions, risks and acceptance criteria.
- No separate clause-scoped role-holder approval is required.
- No independent reviewer appointment or independent-review report is required.
- No separate implementation authorization is required after design closure.
- Implementation may begin when the design closure checklist is complete and the project owner has already directed the assistant to proceed under this single-developer model.

The prior F16/F17 approval IDs may still be used as traceability labels for issues, but their OPEN status must not be interpreted as requiring external role-holder responses. Convert each item into an engineering decision/evidence task, then close it with a documented recommendation and appropriate verification.

This does not waive engineering evidence. Automated tests, exact-version compatibility checks, migration/rollback/recovery validation, data integrity and cross-document consistency remain required. Missing external facts must remain explicit blockers.

Current governance status: SINGLE-DEVELOPER / ASSISTANT-LED DESIGN; NO INDEPENDENT REVIEW GATE; NO SEPARATE IMPLEMENTATION AUTHORIZATION GATE.

## 11. F16-READ-02 disposition — read-error taxonomy selected
Date: 2026-12-16

F16-READ-02 is reclassified from an external taxonomy-authority/approval request to a completed assistant-led engineering design decision. The authoritative design is `docs/WP01-PR01-C05-F04-APPLICATION-READ-ERROR-CATALOGUE-AND-CONSUMER-SEMANTICS.md`.

The seven stable Application identifiers and consumer/retry semantics are selected there. No event ReasonCode reuse or raw SQLite exception mapping is permitted. Valid exact-key absence remains `None` only after a complete successful read in a valid active snapshot.

**Disposition:** DESIGN DECISION COMPLETE. Runtime mapping and tests remain implementation acceptance tasks. No external role-holder response, independent review or separate implementation authorization is required under the superseding single-developer workflow.


## 12. C-03 / F01 design disposition — 2026-12-16

Historical role-approval and independent-review rows in this register are non-gating under the superseding single-developer project workflow.

**C-03 / C05-F01 ContractVersion design: COMPLETE.** The authoritative decision is `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`. The exact v1 opaque selector is resolved by an immutable Application-level registry; the generic ContractVersion Value Object remains lexical-only; two-part and illustrative values remain unsupported. No separate approval or reviewer evidence is required to close this design item.

Remaining work is implementation acceptance evidence: ContractVersion value-object and registry tests, C-01 golden vectors, exact profile integration and adapter verification. These are engineering tasks, not outstanding approval signatures. Runtime compatibility remains NOT DEMONSTRATED.


## 13. C05-F02 design disposition — 2026-12-16

**F02 DESIGN: COMPLETE.** The controlling decision is `docs/WP01-PR01-C05-F02-TASKREVISION-DUPLICATE-AND-ATOMIC-REVISION-WRITE-CLOSURE.md`. Historical clause-approval and independent-review entries are non-gating. The selected semantics retain task-scoped digest uniqueness, require full duplicate-fact equality, classify duplicates inside a `BEGIN IMMEDIATE` transaction before writes, and make exact duplicates no-op returns. Concurrency and rollback tests remain implementation evidence; runtime behavior is not yet demonstrated.


## 14. C05-F05 policy disposition — 2026-12-16

**F05 DESIGN POLICY: COMPLETE.** The project adopts UTF-8-only database encoding for new CLEA databases and admission. Set UTF-8 before schema creation; reject non-UTF-8 existing databases before business admission; never convert in place. The strict application-level byte-roundtrip invariant remains mandatory. The controlling decision is `docs/WP01-PR01-C05-F05-UTF8-DATABASE-ENCODING-AND-TEXT-ROUNDTRIP-CLOSURE.md`.

Historical owner/reviewer approval entries are non-gating. TaskRevision adapter, close/reopen, read-only, backup/restore and exact SQLite 3.37.0 tests remain implementation evidence and are not represented as completed.


## 15. F08/F20 project design disposition — 2026-12-16

**F08/F20 DESIGN DECISIONS: COMPLETE.** The controlling decision is `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`. Path C1 and separate C1 lineage are adopted; original v1–v6 artifacts remain immutable; unknown external/deployed populations remain blocked; WP11 installer/Registry/process-quiescence fence is the selected supported deployment contract.

Historical owner-approval and independent-review signatures are non-gating under the single-developer workflow. This does not assert that external deployment facts are known or that the fence/runner/DDL/tests exist. Those are implementation/evidence gates, not approval gates.


## 16. C05-F03 current Launch read-set disposition — 2026-12-16

**C05-F03 DESIGN: CLOSED for the current admitted Launch predicate.** Controlling decision: `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`. AUTH-31.2.10 XCR-01/XCR-02 are adopted: TaskRevision/revision-specific/Policy binding and Projection cursor reads are excluded; Evidence, Attempt, Task, event ledger, ledger head, transaction-group membership and one same-snapshot RO-UoW remain required.

No clause-owner signature or independent reviewer is a gate. LA-01, LV-01/LV-02, VS-01 and adapter implementation/evidence remain separate blockers; Launch verification is not implementation-ready.
## 17. LA-01 durable process-creation observation — 2026-12-16

**LOGICAL DESIGN: CLOSED.** Normative contract: `docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md`. The selected authority is a dedicated append-only ProcessCreationObservation captured at the exact OS process-creation API boundary and committed in its own transaction before the existing execution.start_failed business UoW. The observation is independently readable and is now a required reader in the current Launch predicate's same-snapshot RO-UoW.

**IMPLEMENTATION / EVIDENCE: OPEN.** Remaining work: physical schema and C1-compatible migration, exact Windows API/error eligibility matrix, production adapter, repository and RO-UoW integration, immutable adapter registry, canonical vectors, positive/negative/boundary tests, crash/fault-injection, backup/restore and exact-runtime acceptance. No reviewer or separate owner sign-off is a gate. Engineering evidence remains mandatory. Launch verification remains BLOCKED; execution_enabled=false and all Executors remain disabled.
## 18. LA-01 Windows API baseline — 2026-12-16

The first Windows adapter baseline is CreateProcessW. Its completed-call contract is grounded in Microsoft documentation: nonzero means success, zero means failure, and GetLastError provides extended failure information; success returns before application initialization completes. The adapter must capture the BOOL return and immediate same-thread GetLastError on failure. A crash before result capture remains INDETERMINATE.

The exact permission/access/privilege-denial exclusion mapping and supported error eligibility matrix remain OPEN. No generic nonzero error code is automatically eligible for execution.start_failed. Normative contract and source link are recorded in the LA-01 observation document. This is design only; no process operation or implementation is performed.
## 19. LA-01 exact CreateProcessW error eligibility policy — 2026-12-16

**POLICY DESIGN: CLOSED.** Normative source: M2.7.3 §5.2.5, incorporated by reference in the LA-01 durable observation contract. The first-version allowlist is exact GetLastError DWORDs 2, 3, 193, 206 and 216 after a direct CreateProcessW FALSE return and immediate same-thread capture. Explicit permission/access/elevation/privilege/policy/signature/malware exclusions are 5, 65, 740, 577, 786, 1259, 1260, 1275, 1277, 1278, 1314, 191, 192, 225 and 226. All other values are not event-eligible in v1. No message-text or generic nonzero fallback.

The policy is not implementation evidence. The physical schema/migration, adapter, repository/UoW, immutable adapter registry, golden vectors, positive/negative/boundary tests, crash/fault-injection, backup/restore and exact-runtime acceptance remain open. No process operation is authorized.

## 20. LA-01 physical ProcessCreationObservation schema decision — 2026-12-16

**PHYSICAL SCHEMA DESIGN: CLOSED; IMPLEMENTATION/EVIDENCE: OPEN.** Normative source: LA-01 §12. The adopted design is a dedicated STRICT `process_creation_observations` table, one row per execution_attempt_id, RESTRICT foreign keys to task and attempt, immutable update/delete triggers, JCS UTF-8 canonical envelope with domain-separated SHA-256, exact typed CreateProcessW BOOL/GetLastError data, and a durable observation sequence. The C1 form of `audit_transactions` stores a nullable FK to that sequence for eligible start-failed event groups, proving the observation committed first without changing event payload or Evidence schemas.

No migration artifact, runtime adapter, test or process execution has been created or run. Concrete migration fingerprint/checksum, repository implementation, adapter registry and all acceptance evidence remain open. Single-developer decision governance remains in force; no separate reviewer or implementation-authorization gate is introduced. execution_enabled=false; all Executors disabled.

## 21. LA-01 Repository/UoW and commit-uncertainty semantics — 2026-12-16

**REPOSITORY/UoW DESIGN: CLOSED; IMPLEMENTATION/EVIDENCE: OPEN.** Normative source: LA-01 §14. The writer owns an independent transaction; the CreateProcessW call is never repeated after invocation; the reader reuses the caller-owned Launch RO-UoW snapshot. Commit uncertainty is non-retryable and prohibits the business event until observation durability is confirmed. Recovery is read-only classification only and never synthesizes an event, repeats process creation or automatically creates a fresh attempt.

Typed internal outcomes distinguish invalid input, duplicate attempt, unconfirmed commit, pre-commit storage unavailability, integrity failure, unsupported contract, invalid UoW and incomplete read. They are not public ReasonCodes and do not reuse F04 TaskRevision read codes. No runtime code, migration, tests or process execution has been produced or run. execution_enabled=false; all Executors disabled.


## 22. LA-01 Adapter Registry and canonical golden vectors — 2026-12-16

**ADAPTER REGISTRY / CANONICALIZATION DESIGN: CLOSED; IMPLEMENTATION / EVIDENCE: OPEN.** Normative source: LA-01 §16–17. The initial exact registry tuple is `WIN32_CREATE_PROCESS_W / clea.win32.create_process_w / 1.0.0 / clea-process-creation-observation/1`. Registry entries are immutable; no alias, default, normalization or fallback is allowed. Adapter behavior changes require a new adapter version; envelope or digest semantics changes require a new record-format version.

The exact 18-key v1 envelope, explicit-null and strict-type rules, DWORD range, timestamp format/order, UTF-8/JCS canonicalization, domain-separated SHA-256 profile and two deterministic golden vectors are now specified. `observation_sequence` is relational metadata and excluded from canonical bytes/digest. The INDETERMINATE boundary is corrected: a durable row requires captured BOOL FALSE and call-return time; if the API return itself is unknown, no row is persisted.

Remaining: implement the immutable registry and canonicalizer; independently reproduce both vectors; add all positive/negative/boundary conformance tests; materialize the C1 migration and fingerprint; complete exact SQLite 3.37.0, crash/fault, backup/restore and old-runner acceptance. These are engineering evidence, not reviewer or separate authorization gates. No runtime code, DDL, migration or tests were run; execution_enabled=false and all Executors remain disabled.


## 23. C1 LA-01 migration materialization design — 2026-12-16

**MIGRATION MATERIALIZATION DESIGN: CLOSED; ARTIFACT / FINGERPRINT / RUNTIME EVIDENCE: OPEN.** Normative source: `docs/WP01-PR01-C05-C1-LA-01-MIGRATION-MATERIALIZATION-DESIGN.md`.

LA-01 is C1 ordinal 3 (`c1_0003_process_creation_observation_v1`), after ordinal 1 metadata bootstrap and ordinal 2 core application-schema baseline. It may run only for an exact admitted `NO_LEGACY_SOURCE` population with the WP11 old-runner fence, verified Online Backup, exact baseline and complete preflight. `LEGACY_IMPORT_DEFERRED` cannot advance to either business-schema migration.

The object inventory, manifest fields, raw-byte checksum rule, pre/post baseline fingerprint, one-transaction DDL/ledger/user_version boundary, fresh-connection postflight, uncertain-commit recovery, no-down-migration and compatibility-gated rollback are closed as design. SQL bytes, checksum, concrete fingerprints, runner, installer and exact SQLite 3.37.0 evidence remain open. No migration or test was executed. No independent review or separate implementation authorization gate is introduced.


## 24. C1 ordinal-1 bootstrap design status — 2026-12-16

C1 ordinal-1 physical design is closed in `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`; exact SQL bytes, checksums, fixture fingerprints and runtime acceptance remain open. The corrected sequence is ordinal 1 metadata bootstrap, ordinal 2 C1 core schema baseline, ordinal 3 LA-01 ProcessCreationObservation. This replaces the earlier LA-01 ordinal-2 assignment. No independent reviewer or separate implementation authorization gate is introduced; engineering acceptance evidence remains required.



## 25. C1 ordinal-2 Core Schema Baseline design status — 2026-12-16

**C1 ordinal-2 Core Schema Baseline: DESIGN CLOSED; SQL/CHECKSUM/FINGERPRINT/RUNTIME EVIDENCE OPEN.** Normative document: `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`.

The artifact `c1_0002_core_schema_baseline_v1` creates 21 STRICT active application tables, exact indexes/triggers and EventStore genesis/profile metadata, all business tables empty. It is eligible only after exact ordinal 1 and `NO_LEGACY_SOURCE`. `LEGACY_IMPORT_DEFERRED` remains metadata-only and cannot advance to ordinal 2 or LA-01 ordinal 3. LA-01 remains ordinal 3 and requires exact ordinal-2 predecessor/fingerprint and `user_version=2`.

No original v1-v6 migration, legacy import, DDL, SQL, runtime code or tests are executed by this design. No independent reviewer or separate implementation authorization gate is introduced; engineering acceptance evidence remains mandatory.



## 26. C1 ordinal-2 cross-document consistency audit — 2026-12-16

The concentrated cross-document audit is complete. The authoritative sequence is ordinal 1 metadata bootstrap, ordinal 2 `c1_0002_core_schema_baseline_v1`, ordinal 3 LA-01 `c1_0003_process_creation_observation_v1`. All audited design documents agree on predecessor, source-disposition admission, `user_version`, core object inventory, EventStore genesis, F02/F03 semantics and LA-01's ordinal-3 audit transaction FK addition. No stale LA-01 ordinal-2 identity remains in the audited document set.

Design closure is complete for ordinal 2. Exact SQL bytes, raw checksum, manifest digest, fixture fingerprints, SQLite 3.37.0 execution evidence, fault injection, backup/restore and Windows runner acceptance remain open. No DDL, runtime or test execution is claimed.



## 27. C1 ordinal-2 statement-level specification status — 2026-12-16

**Statement-level materialization design: CLOSED.** The exact ordered inventory is in `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`: 21 STRICT tables, 13 explicit indexes, 34 triggers, nine installation/genesis metadata seed rows, validation sequence, FK dependency map and ledger/user_version finalization. SQL bytes, checksums, fingerprints and runtime evidence remain open. No executable SQL or migration has been generated or run.


The statement catalog additionally fixes exactly 79 mutating statements (S001–S079); read-only validation queries are a separately versioned runner postcondition set.


## 28. C1 ordinal-1 parent-key integrity correction — 2026-12-16

The ordinal-1 bootstrap design now explicitly declares `c1_lineage_state.lineage_id` UNIQUE because it is the parent key referenced by `c1_migration_ledger.lineage_id`. This resolves the SQLite foreign-key parent-key requirement at design level. Exact SQLite 3.37.0 execution evidence remains open; no DDL or test was run.
