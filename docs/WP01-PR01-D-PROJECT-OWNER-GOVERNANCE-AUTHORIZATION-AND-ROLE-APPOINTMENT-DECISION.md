# WP01 PR01-D — Project-Owner Governance Authorization and Role Appointment Decision

- Status: **ROLE-LEVEL GOVERNANCE DECISION RECORDED — NAMED INCUMBENTS AND TECHNICAL CONTRACT APPROVALS REMAIN OPEN**
- Decision date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at decision time)
- Decision basis: explicit user instruction in this conversation selecting option A and authorizing the recommended governance role allocation as project owner
- Change class: documentation-only governance decision record
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Decision and authority basis

The user explicitly selected governance option A and directed that PR01 proceed under the recommended project-owner authorization route. This record captures that instruction as a project-owner decision supplied in the conversation.

The assistant has not independently verified the user's identity or any external organizational appointment instrument. This record therefore preserves the provenance accurately: it is a user-provided project-owner authorization, not an independently authenticated corporate or legal instrument.

The decision authorizes role-level governance allocation and documentation. It does not authorize the assistant to impersonate a human role-holder, sign a technical contract on behalf of an owner, or invent named individuals/teams.

## 2. Role appointments and accountability

### 2.1 TR-READ — exact immutable TaskRevision and binding read

**Decision:** Ratify the existing functional accountability assignment to the **M2.9.3 owner role** for G-06 exact TaskRevision/binding read semantics.

Scope:
- exact immutable `(task_id, request_revision)` lookup contract;
- immutable revision identity and authoritative binding facts;
- same-snapshot read-only UoW integration;
- read outcome taxonomy and adapter conformance evidence.

This ratifies the role assignment already stated by AUTH-31.2.5 and AUTH-31.2.7. It does not create a named person/team or substitute for the owner-authored exact-read Protocol/signature and adapter evidence.

**Incumbent:** Not identified in the repository evidence reviewed. The project owner must associate a named person/team or authorized delegate with the M2.9.3 role before an attributable technical owner response can be accepted.

### 2.2 TR-DIGEST — TaskRevision digest-envelope contract owner

**Decision:** Establish and appoint the distinct functional role **TaskRevision Digest Envelope Contract Owner (TR-DIGEST)**. This role is separate from TR-READ and is accountable for preparing and obtaining approval of the persisted TaskRevision digest contract.

Scope:
- normative TaskRevision digest profile and version;
- mapping among Task Protocol schema version, canonicalization version, persisted composite schema version and digest-profile version;
- ordered envelope fields, exact serialization/encoding/framing/domain separation, hash input and digest representation;
- disposition of PR01-D's current JCS payload digest relative to the version-bound durable TaskRevision digest;
- historical compatibility and verification requirements;
- explicit separation from Policy, Evidence, Result and Audit Event digest domains.

**Incumbent:** Not yet named. This decision creates and appoints the functional role, but does not fabricate a person/team. The role is not eligible to issue an attributable technical approval until its incumbent or authorized delegate is named in an attributable project-owner record.

### 2.3 Project-owner governance authority

The project owner retains the governance authority to:
- appoint or replace named incumbents for TR-READ and TR-DIGEST;
- designate authorized delegates;
- resolve role-boundary disputes;
- determine whether a further governance co-approval is required where the contract crosses an independently governed domain.

This governance authority does not make the project owner an automatic technical approver for every digest/schema decision. Technical approval must come from the accountable role-holder and any required domain co-approvers below.

## 3. Minimum necessary co-approval policy

Co-approval is clause-scoped, not blanket approval of the entire TaskRevision contract.

| Contract clause affected | Required concurrence |
|---|---|
| JCS/canonicalization profile semantics or profile-version compatibility | The authorized WP01 canonicalization-profile owner |
| Persisted TaskRevision physical schema, migration or historical data transformation | The authorized M2.9.2 schema/migration owner |
| Task aggregate, Task Protocol schema version or revision identity semantics | The authorized M2.9.3 owner |
| Exact-read interface, binding resolution and same-snapshot read behavior | The authorized M2.9.3 owner under TR-READ |
| Pure TaskRevision envelope serialization and digest framing that does not alter another domain contract | TR-DIGEST owner; no additional co-approver unless one of the above domain boundaries is affected |

The existence and authority of each named functional owner must be evidenced before accepting that role's concurrence. The table does not assert that any person/team has already been appointed, has reviewed the decision, or has approved a technical design.

No blanket M2.9.6 EventStore approval is imposed for TaskRevision. Audit Event digest rules remain a separate domain and must not be reused as TaskRevision rules.

## 4. Decision workflow now authorized

1. Record this role-level governance decision on the PR01 branch.
2. Prepare a short named-incumbent appointment addendum for the project owner to complete when names/teams are available; do not guess identities from GitHub authorship or repository permissions.
3. Route the exact-read intake to the named M2.9.3 owner after incumbent attribution is recorded.
4. Route the digest-envelope decision request to the named TR-DIGEST owner after incumbent attribution is recorded.
5. Obtain only clause-relevant co-approvals under §3.
6. Independently validate provenance, authority, effective revision, scope and approvals before closing either dependency.

## 5. Gate state after this decision

| Gate | State |
|---|---|
| Project-owner authorization to establish role allocation | RECORDED FROM EXPLICIT USER INSTRUCTION |
| TR-READ functional role | RATIFIED: M2.9.3 owner |
| TR-READ named incumbent/delegate | OPEN |
| TR-READ owner-authored exact-read contract and adapter evidence | OPEN |
| TR-DIGEST functional role | ESTABLISHED: TaskRevision Digest Envelope Contract Owner |
| TR-DIGEST named incumbent/delegate | OPEN |
| Clause-scoped co-approver policy | ESTABLISHED |
| Named co-approvers and their authority evidence | OPEN |
| Byte-exact TaskRevision digest contract decision | OPEN |
| TaskRevision implementation readiness | NOT READY |
| TaskRevision implementation authorization | NOT GRANTED |

This decision resolves the governance question of **which distinct functional roles are required and how their approval boundaries are separated**. It does not resolve the still-open named-incumbent attribution or technical contract decisions.

## 6. Explicit non-authorization and safety

This record does not authorize:
- claiming a named person/team has been appointed when none is evidenced;
- claiming any owner request has been sent or any owner response/review exists;
- choosing a digest profile, alias, envelope, field order, framing, hash input, migration or historical compatibility rule;
- modifying code, schema, SQL, migrations, Ports, repositories, adapters, UoW, TaskStore, EventStore or runtime;
- creating normative golden vectors before the byte-level contract is approved;
- implementing AUTH-31 Evidence verification or changing Evidence admission;
- running tests/CI, operating databases, launching processes, activating Executors or issuing production credentials;
- merging/closing PR #102, changing its Draft state, or deleting branches.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.
