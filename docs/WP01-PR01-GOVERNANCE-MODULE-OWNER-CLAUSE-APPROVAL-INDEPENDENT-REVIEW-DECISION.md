# WP01 PR01 — Module-Owner Appointments, Clause-Scoped Approval and Independent Review Decision

- Decision status: **MODULE-OWNER NOMINATION RECORDED — INDEPENDENT REVIEWER NOT YET APPOINTED**
- Governance model: module-owner appointment + clause-scoped approval + independent review
- Decision source: project owner's explicit statements in this conversation, including “具名负责人都指向 bjw”
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Change class: documentation-only governance decision
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Decision

Adopt **module-owner appointment + clause-scoped approval + independent review** for the outstanding PR01 TaskRevision contract roles.

The project owner has now identified **`bjw` as the named incumbent for all module-owner / technical co-approval roles listed below**. This records the user's explicit designation; it is not an independently verified GitHub identity or evidence of an external organization's employment/authority record. The designated account/person must confirm acceptance and control of the relevant role where operationally required.

This designation does not appoint `bjw` as the independent reviewer. Independent review must be performed by a different person.

## 2. Named module-owner allocation

| Role | Named incumbent | Clause scope |
|---|---|---|
| TR-READ / M2.9.3 owner | `bjw` | Exact immutable TaskRevision read, binding facts, RO-UoW consistency, snapshot and adapter contract |
| TR-DIGEST / WP01 Canonicalization-Digest owner | `bjw` | TaskRevision digest-envelope serialization/framing and its byte-exact contract |
| M2.9.2 Schema / Migration co-approver | `bjw` | Persisted fields, schema constraints, migration behavior, and historical data transformation |
| WP01 Canonicalization Profile co-approver | `bjw` | JCS profile semantics, canonicalization version identity, version compatibility and canonical bytes |

The same named incumbent is assigned across these functional roles by the project owner's direction. Therefore, the earlier preference for separating TR-READ and TR-DIGEST holders is not satisfied. This concentration is an explicit governance risk, not an independent-control pass. It must be mitigated by the separate reviewer requirement below; no self-review may be counted.

## 3. Clause-scoped approval rules

1. Pure TaskRevision envelope framing/serialization that does not change another module's contract: TR-DIGEST approval by `bjw`.
2. Canonicalization profile, JCS semantics, version identity or compatibility mapping: WP01 Canonicalization co-approval by `bjw`.
3. Persistence schema, migration, or historical transformation impact: M2.9.2 co-approval by `bjw`.
4. Exact Task aggregate/revision identity, protocol-version binding, read API, or same-snapshot read semantics: TR-READ approval by `bjw`.
5. A change spanning multiple domains must identify each affected clause and record the applicable role approval. One approval must not be silently represented as multiple independent approvals.

This role allocation is not itself approval of any open technical clause, digest formula, byte sequence, schema, signature, or compatibility mapping.

## 4. Independent review — separate appointment required

- Every contract decision must receive an independent review by a person other than `bjw`, the author of the decision text, and any other person whose work is being reviewed.
- Because `bjw` holds all four module-owner roles, an independent reviewer is mandatory for every affected contract decision, not merely optional risk mitigation.
- The independent reviewer must be explicitly named by the project owner or established by an authoritative governance artifact, and their review must be recorded against the exact document revision / commit.
- `bjw` may explain or amend a proposal but cannot independently review or approve their own work.
- A requested GitHub reviewer, commit author, repository owner, or PR participant is not automatically an appointed technical authority. The appointment or governance source must establish the person's authority and scope.

Independent reviewer identity remains **NOT IDENTIFIED / NOT APPOINTED**.

## 5. Evidence and acceptance boundaries

The designation of `bjw` is recorded as a project-owner statement in this conversation. The following have not been independently established by repository evidence:

- the GitHub login-to-person identity mapping for `bjw`;
- acceptance by `bjw` of each listed role;
- any external employment, team-membership, or delegation record;
- the identity and appointment of the independent reviewer.

If the repository needs auditable acceptance, record an owner-authored acknowledgement from `bjw` against the exact role scopes. Do not infer acceptance from commits, authorship, contribution frequency, PR ownership, or repository administration.

## 6. Immediate disposition

- Governance model: selected and recorded.
- Named module-owner direction: `bjw` recorded for TR-READ, TR-DIGEST, M2.9.2 and WP01 Canonicalization.
- Independent reviewer: still unassigned; must be someone other than `bjw`.
- TaskRevision digest-envelope bytes, profile/version mapping and compatibility decision: still open pending explicit technical decisions by the applicable role holder(s) and independent review.
- TaskRevision implementation: **NOT READY / NOT AUTHORIZED** until technical contracts are closed, independent review is recorded, and separate explicit implementation authorization is granted.

The repository-only search did not establish a prior named appointment. The current named designation is sourced to the project owner's explicit statement in this conversation, not retroactively inferred from repository history.

## 7. Explicit non-authorization and safety

This decision does not select a digest formula, approve an alias between `rfc8785/1` and another version label, define new schema/signatures, modify implementation, or authorize implementation. It does not run tests/CI, request reviewers, contact external people, change PR status, merge/close PR #102, activate Executors, or issue credentials.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.

## 7. Superseding project-owner direction — single-developer governance
Date: 2026-12-16

The project owner has explicitly superseded the multi-role approval and independent-review workflow for this project. The project is to be delivered by one developer. The assistant is directed to determine and document the recommended technical solutions, trade-offs, assumptions, risks and acceptance criteria, and to proceed through design closure without waiting for additional role-holder approvals.

Effective governance for this work:
- No separate module-owner appointments or clause-scoped technical approvals are required.
- No independent reviewer appointment, independence declaration or independent-review report is required.
- No separate post-design implementation authorization gate is required. Once the design closure criteria are met, implementation may proceed under this project-owner direction.
- The assistant's technical recommendations are the working design decisions unless a material product/business choice requires the project owner's input. Unresolved facts must be recorded as assumptions or blockers, not fabricated.
- Engineering assurance remains mandatory: automated tests, reproducible evidence, data-integrity checks, migration/rollback safety, security review by the implementer, and cross-document consistency checks.

This addendum supersedes §§1, 4 and 6 to the extent they require multiple role approvals, independent review, or a separate implementation authorization. Earlier records remain historical evidence of the workflow previously used, not current gates.

This is a project-owner governance instruction, not evidence that technical design is already closed. Runtime implementation must still wait until the remaining design decisions and implementation specifications are complete.
