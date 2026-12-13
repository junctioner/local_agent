# WP01 PR01 — Module-Owner Appointments, Clause-Scoped Approval and Independent Review Decision

- Decision status: **APPROVED APPROACH — NAMED INCUMBENTS STILL REQUIRE EVIDENCE / APPOINTMENT**
- Decision source: project owner's explicit selection in the current conversation: “模块负责人任职 + 条款范围审批 + 独立复核”
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Change class: documentation-only governance decision
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Decision

Adopt the governance model **module-owner appointment + clause-scoped approval + independent review** for the outstanding PR01 TaskRevision contract roles.

This selects the appointment and approval mechanism. It does not itself identify or appoint named people, approve a technical digest formula, close an open contract, or authorize implementation.

## 2. Role allocation

| Role | Recommended accountable source | Scope |
|---|---|---|
| TR-READ | M2.9.3 module owner | Exact immutable TaskRevision read, binding facts, RO-UoW consistency, snapshot and adapter contract |
| TR-DIGEST | WP01 Canonicalization / Digest module owner | TaskRevision digest-envelope serialization/framing and its byte-exact contract |
| M2.9.2 co-approver | M2.9.2 Schema / Migration module owner | Only clauses changing persisted fields, schema constraints, migration behavior, or historical data transformation |
| WP01 Canonicalization co-approver | WP01 canonicalization-profile owner | JCS profile semantics, canonicalization version identity, version compatibility and canonical bytes |

TR-READ and TR-DIGEST should be held by different people where the repository's actual module appointments permit. The WP01 Canonicalization co-approver may be the same incumbent as TR-DIGEST because the roles share a technical domain; that overlap does not waive independent review.

## 3. Clause-scoped approval rules

1. Pure TaskRevision envelope framing/serialization that does not change another module's contract: TR-DIGEST approval.
2. Canonicalization profile, JCS semantics, version identity or compatibility mapping: WP01 Canonicalization co-approval is required.
3. Persistence schema, migration, or historical transformation impact: M2.9.2 co-approval is required.
4. Exact Task aggregate/revision identity, protocol-version binding, read API, or same-snapshot read semantics: TR-READ approval is required.
5. A change spanning multiple domains requires each affected module owner to approve only their domain clauses. No role's approval is inferred from another role's approval.

## 4. Independent review

- Every contract decision must receive an independent review by a person other than the author of the decision text and other than the sole accountable approver for the clause under review.
- Where one incumbent holds both TR-DIGEST and WP01 Canonicalization, a separate reviewer must independently review the canonicalization-dependent digest-envelope clauses.
- Where an incumbent authored the proposal or implementation evidence, that person may explain or amend the proposal but cannot be counted as its independent reviewer.
- The independent reviewer must be explicitly identified and their review recorded against the exact document revision / commit.
- A requested GitHub reviewer, commit author, repository owner, or PR participant is not automatically an appointed technical authority. The appointment or governance source must establish the person's authority and scope.

## 5. Appointment evidence and unresolved incumbents

The following named incumbents remain **NOT IDENTIFIED** pending an authoritative repository responsibility record or explicit project-owner appointment:

- TR-READ / M2.9.3 owner;
- TR-DIGEST / WP01 Canonicalization-Digest owner;
- M2.9.2 Schema / Migration owner;
- WP01 canonicalization-profile owner;
- independent reviewer(s) for the relevant contract clauses.

For each incumbent, acceptable evidence is:
1. an authoritative responsibility/appointment artifact with exact path, immutable revision and relevant section; or
2. an explicit project-owner appointment naming the person/team, role, scope and effective date/revision.

A delegate additionally requires the delegating authority, delegated scope and validity period. Git authorship, commit frequency, PR ownership, repository administration, and contribution history alone are insufficient.

## 6. Immediate disposition

- The governance model is selected and recorded.
- The functional role boundaries and approval triggers are established.
- Named appointments and independent reviewer identities remain open.
- TaskRevision digest-envelope bytes, profile/version mapping and compatibility decision remain open pending the authorized technical owners' decisions.
- TaskRevision implementation remains **NOT READY / NOT AUTHORIZED** until the technical contracts are closed and separate explicit implementation authorization is granted.

The repository-only incumbent search has not produced authoritative named appointments. Do not infer incumbents or fabricate independent reviews.

## 7. Explicit non-authorization and safety

This decision does not select a digest formula, approve an alias between `rfc8785/1` and another version label, define new schema/signatures, modify implementation, or authorize implementation. It does not run tests/CI, request reviewers, contact external people, change PR status, merge/close PR #102, activate Executors, or issue credentials.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.
