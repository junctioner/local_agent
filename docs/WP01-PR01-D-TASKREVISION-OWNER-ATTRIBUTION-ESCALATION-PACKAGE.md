# WP01 PR01-D — TaskRevision Owner Attribution Escalation Package

- Status: **ESCALATION PACKAGE PREPARED — GOVERNANCE RECIPIENT IDENTITY NOT ESTABLISHED; NOT SENT**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at preparation)
- Baseline: `f17b1e24e3a6848e7ecd1278da4bb401a47c1d3f`
- Change class: documentation-only escalation and decision-intake package
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose and outcome

This package prepares a bounded governance-level request to identify the competent decision owners for two unresolved TaskRevision contracts. It does not claim that a request has been sent, that a recipient has been identified, or that any response/approval exists.

Repository review found no authoritative governance charter, RACI, maintainer delegation, or decision-routing source that identifies a named project governance recipient empowered to appoint the TaskRevision digest-envelope owner. Therefore the escalation recipient remains **PROJECT GOVERNANCE AUTHORITY / REPOSITORY MAINTAINER DESIGNATED BY THE PROJECT OWNER — IDENTITY NOT ESTABLISHED**.

Two independent technical ownership findings are retained:

- **TR-READ:** M2.9.3 owner role is explicitly accountable for G-06 exact TaskRevision/binding read semantics. Named individual/team and owner-authored concrete contract remain unverified/open.
- **TR-DIGEST:** accountable role for the persisted TaskRevision digest envelope and canonicalization-version mapping remains unidentified. M2.9.2, M2.9.3 and WP01/PR01-D source relevance does not itself confer approval authority.

## 2. Governance-source audit

| Source | Immutable identity | Finding |
|---|---|---|
| `docs/PR01-F-7-49-OWNER-SCOPE-DEPENDENCY-REGISTER-AND-IMPLEMENTATION-AUTHORIZATION-PREREQUISITE-MAP.md` | Blob `ea6637164e1a558de14ccafd3dfa4841347a3dd0` | Requires authoritative owner sources for contract scope and explicit competent authority for exact-scope authorization. Does not name the TaskRevision digest owner or a governance escalation recipient. |
| `docs/PR01-F-7-50-OWNER-EVIDENCE-ARRIVAL-MONITORING-AND-CLOSURE-DECISION-PROTOCOL.md` | Blob `12b1c1db59d61d9b6295b41026fa6700471e24ce` | Requires attributable immutable evidence, provenance/authority validation and independent acceptance; prohibits inferring ownership from PR/repository authorship. |
| `docs/PR01-F-7-51-INDEPENDENT-AUDIT-OF-OWNER-EVIDENCE-ARRIVAL-MONITORING-PROTOCOL.md` | Blob `b39a3756388a12e095c990b29fa944e57db1eb3c` | Accepts F7.50 for documentation-only intake use; does not create owner identity or implementation authority. |
| `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md` | Blob `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` | Assigns G-06 exact read to M2.9.3 owner role; no named person/team and no digest-envelope assignment. |
| `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` | Blob `06430276611bdb9fa37254ca327e13c335419631` | Confirms M2.9.3 read-side and RO-UoW accountability; M2.9.6 event/head/group/profile semantics and co-owned integration. No TaskRevision digest approval assignment. |
| `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-OWNER-DECISION-REQUEST.md` | Blob `9e98c783f925eb7a9431497b355b479633da63c1` | Explicitly leaves digest owner role unidentified and lists eight normative decisions required. |
| `docs/WP01-PR01-D-TASKREVISION-CONTRACT-OWNER-ATTRIBUTION-AND-DECISION-ROUTING.md` | Blob `e675c38b12ef4d55addc752b2248b51ce9d92f73` | Separates TR-READ, TR-DIGEST and TR-PERSIST accountability; no named authority is inferred. |

The governance-source audit is bounded to the named repository sources and repository tree inspected for governance/authority/ownership/maintainer/decision-routing documents. It does not prove that no external or private governance arrangement exists.

## 3. Formal governance request — recipient to be designated

**Subject:** Request to identify accountable owners and approval authority for TaskRevision exact-read and digest-envelope contracts

**Requested recipient:** Project governance authority or repository maintainer formally designated by the project owner. The recipient identity must be established before dispatch; do not assume a GitHub repository owner, PR author, commit author, or historical contributor is the competent authority.

**Request:**

Please provide an attributable governance decision that answers the following, with exact source references and effective revision:

1. Who is the named person/team accountable for the M2.9.3 exact immutable TaskRevision and binding read contract (G-06), and who may act as an authorized delegate?
2. Who is the named person/team accountable for the persisted TaskRevision digest profile, byte-level envelope, canonicalization-version mapping and historical compatibility?
3. Does the digest decision require concurrence from the M2.9.2 schema/migration owner, M2.9.3 Task aggregate/read-side owner, WP01 canonicalization-profile owner, or another designated authority? Identify each required approver and the source of that approval requirement.
4. Which source or governance rule grants each role its decision authority? Please cite exact repository path, immutable revision, and section, or provide a newly approved governance decision.
5. What is the formal response channel and what artifact type constitutes an attributable, immutable owner decision?
6. If an owner role does not exist or no authority can be established, state that explicitly and define who is empowered to establish or amend the contract ownership model. Do not substitute a proposed technical design for owner attribution.

Please keep TR-READ and TR-DIGEST as separate decisions. Identifying the M2.9.3 owner does not automatically identify or authorize the digest-envelope owner.

## 4. Technical decision packages to route after governance attribution

### 4.1 TR-READ — M2.9.3 owner

Route the existing `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-OWNER-DECISION-INTAKE.md` and its follow-up readiness gate to the verified M2.9.3 owner. The response must define the concrete read-only Protocol/signature, exact `(task_id, request_revision)` lookup, immutable return identity, binding facts, same-snapshot RO-UoW enlistment, failure taxonomy and adapter evidence. The semantic requirement alone is not implementation-ready.

### 4.2 TR-DIGEST — owner to be identified

Route `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-OWNER-DECISION-REQUEST.md` only after the governance recipient identifies the accountable owner and required co-approvers. The decision must specify the normative profile/version, exact envelope bytes and hash input, version mapping including `rfc8785/1`, PR01-D digest disposition, historical compatibility, persistence authority and domain separation.

Do not infer that `canonical-json/1` aliases `rfc8785/1`. Do not reuse M2.10.8 Audit Event framing for TaskRevision. Do not create golden vectors before the byte-level contract is approved.

## 5. Intake acceptance criteria

Any returned governance/owner material must be processed under F7.50/F7.51:

1. Preserve exact immutable artifact identity, author/owner attribution, timestamp, version and provenance.
2. Verify the source actually grants the claimed decision authority; self-description or uploader identity is insufficient.
3. Separate governance appointment/attribution from technical contract approval.
4. Confirm the decision's exact scope and effective revision; identify required co-approvers and conflicts.
5. Accept only the dependency actually resolved. TR-READ cannot close TR-DIGEST; an owner appointment cannot itself approve a technical contract.
6. Record an independent acceptance disposition and update downstream gates only when the criteria pass.

An unchanged PR comment, repeated request, elapsed time or unrelated commit is not a new evidence-arrival trigger. Do not repeat substantive review absent a newly identified attributable artifact.

## 6. Current disposition

| Item | State |
|---|---|
| Governance escalation recipient | NOT IDENTIFIED |
| Governance request dispatch | NOT SENT |
| TR-READ functional role | IDENTIFIED: M2.9.3 owner |
| TR-READ named assignee / approved concrete contract | OPEN |
| TR-DIGEST accountable role / named assignee | NOT IDENTIFIED |
| Required digest co-approvers | NOT IDENTIFIED |
| TR-DIGEST normative envelope decision | OPEN |
| TaskRevision implementation readiness | NOT READY |
| TaskRevision implementation authorization | NOT GRANTED / NOT ESTABLISHED |

## 7. Explicit non-authorization and safety

This package authorizes documentation-only preparation. It does not authorize:

- claiming that any owner or governance request was sent or received;
- inferring a named recipient from GitHub account, PR authorship, commit history or repository ownership;
- appointing a technical owner or co-approver without a source-backed governance decision;
- choosing digest algorithms, envelope fields, framing, version aliases, hash input, compatibility rules or migration;
- changing code, schema, SQL, migration, Ports, repositories, adapters, UoW, TaskStore, EventStore or runtime;
- creating normative test vectors, running tests/CI, operating databases or launching processes;
- implementing AUTH-31 Evidence verification, admitting Evidence sources, enabling Executors or issuing production credentials;
- merging/closing PR #102, changing Draft state or deleting branches.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.