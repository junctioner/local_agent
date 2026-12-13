# WP01 PR01 — C05-F16 Technical Approval and Independent Review Evidence Intake

- Status: **INTAKE PACKAGE PREPARED — NO NEW ROLE-HOLDER APPROVAL OR REVIEW EVIDENCE RECEIVED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102
- Scope: consolidate the exact evidence, response format and collection procedure needed to close outstanding role acceptance, technical clause approval and independent review gates
- Change class: documentation-only intake/governance artifact
- Implementation, schema, migration, tests, external contact and approval actions: **NOT AUTHORIZED**

## 1. Executive summary

F16 converts the outstanding governance queue into an auditable evidence-intake package. It distinguishes:

1. project-owner nomination of a named incumbent;
2. role-holder acceptance of the assigned responsibility;
3. clause-scoped technical approval by the applicable role holder;
4. independent reviewer appointment and acceptance;
5. independent review of exact document revisions;
6. separate implementation authorization.

These are separate gates. One cannot be inferred from another.

The project owner previously directed that all named module-owner roles be assigned to `bjw`. The project owner accepted PR #102 comment `issuecomment-7665516829` as the workflow's role-acceptance evidence. The user has explicitly clarified that `bjw` and GitHub login `junctioner` refer to the same person. Accordingly, the comment authored under `junctioner` is attributable to that same role holder for this workflow, subject to the stated user/project-owner identity mapping. This is not a claim that GitHub or an independent third party verified the person's civil identity.

No new response from `bjw`, no technical clause approval, no independent reviewer appointment, and no independent review evidence was received or created by F16.

## 2. Current authoritative governance state

| Item | Current record | What remains open |
|---|---|---|
| Named module-owner direction | Project owner designated `bjw` for TR-READ/M2.9.3, TR-DIGEST, M2.9.2 Schema/Migration and WP01 Canonicalization | No new action unless project owner changes allocation |
| Role acceptance | Project owner accepted PR #102 comment `issuecomment-7665516829` as workflow role-acceptance evidence; source/authorship limitation is recorded | Treat as same role holder under that identity mapping; do not claim independent civil-identity verification |
| TR-READ / M2.9.3 technical clauses | Open | Clause-specific bjw decision and independent review |
| TR-DIGEST clauses | Open | Exact envelope, bytes, profile, version mapping, legacy mapping decision |
| M2.9.2 Schema/Migration clauses | Open | Schema, source disposition, C1, migration/artifact compatibility decisions |
| WP01 Canonicalization clauses | Open | JCS profile, version identity, compatibility and byte-level decisions |
| Independent reviewer | Not appointed | Named appointment, authority/scope, acceptance and conflict disclosure |
| Independent review | Not performed | Review exact immutable commit/document revisions |
| TaskRevision implementation authorization | Not granted | Separate explicit authorization after prior gates close |

The role nomination is not evidence that the named role holder personally approved any technical clause.

## 3. Approval package scope and exact decision inventory

F16 requires approvals to identify the exact document revision and clause, rather than a generic “approve PR01” statement.

### 3.1 TR-DIGEST / canonicalization

Required decision coverage:
- C-01 exact TaskRevision digest envelope member set and serialization/framing.
- Exact UTF-8/JCS canonical byte source, strict parsing and failure behavior.
- Digest algorithm, lowercase representation and domain separation.
- Canonicalization version and digest-profile identity; no aliases unless explicitly approved.
- Three-component ContractVersion mapping adopted in C05-F01, or a precise replacement.
- Historical legacy digest mapping eligibility: Path A evidence, Path B versioned import contract, or no historical import under C1.
- C05-F05 byte-exact persistence/read-back invariant and evidence required from a real adapter.
- C05-F14 distinction among legacy `payload_sha256`, PR01-D payload digest, TaskRevision envelope `task_digest` and Audit Event `event_hash`.

### 3.2 M2.9.2 Schema / Migration

Required decision coverage:
- C-03 seven-field TaskRevision schema and exact composite-key/read invariants.
- C05-F01 version/profile storage mapping.
- C05-F02 uniqueness/idempotency semantics.
- C05-F05 SQLite TEXT byte-roundtrip acceptance criteria.
- C05-F06/F07/F08 historical import conflict and Path C/C1 choice.
- C05-F11 separation of schema migration ledger from source disposition.
- C05-F12 published artifact/deployed database population compatibility.
- C05-F15 C1 migration delta: source disposition, physical persistence and atomicity, v1 snapshot preservation, v2 deferral, v5 event/projection behavior, later import/versioning, restart/recovery.
- Immutable migration artifact/checksum policy and whether a forward remediation migration is required.

### 3.3 TR-READ / M2.9.3 Host contract

Required decision coverage:
- C-02 exact immutable revision reader contract.
- C05-F03 binding/read-set responsibility and explicit no-generic-binding default.
- C05-F04 read outcomes and error taxonomy mapping.
- C05-F09 deferred-mode exact-read prohibition and no legacy fallback.
- C05-F10 startup admission, RO-UoW lifecycle, stable snapshot, close/invalidation and migration/restore quiescence.
- C05-F13 P0–P7 Host capability matrix.
- C05-F15 maintenance/no-RO-UoW/no-business-write behavior for C1 deferred mode.
- Actual adapter evidence remains separate from approval of design text.

### 3.4 Event / Projection cross-contract decisions

Required decision coverage:
- M2.9.6 event-ledger hash/profile/transaction-group proof.
- C05-F14 v5 migration-origin `task.received` semantics, preserving migration time/request provenance and not fabricating original receipt facts.
- Projection construction only from authoritative event sources.
- AUTH-31.2.8 exclusion of all five projections from the current Launch Event uniqueness read set.
- No event/projection repair or backfill as part of read verification.

These clauses require the applicable event/projection authority to be identified. The fact that `bjw` was nominated for four roles does not silently make the nomination cover any other module's authority unless the project owner explicitly amends the role map.

## 4. Exact response record required from the designated role holder

For each decision ID, the role holder must provide one of:
- `APPROVE`
- `REJECT`
- `APPROVE WITH LIMITATIONS`
- `NEEDS REVISION`

Each response must contain all fields:

| Field | Required content |
|---|---|
| Decision ID | Exact ID(s) from §5 |
| Role | The specific role being exercised |
| Exact scope | Document path, section/clause and proposed normative behavior |
| Revision identity | Branch and exact commit SHA; document blob SHA where applicable |
| Decision | One allowed disposition |
| Approved normative text | Exact wording/value/byte rule, or explicit rejection rationale |
| Limitations | Conditions, excluded populations, compatibility boundary |
| Evidence | Source code, vectors, migration artifact, test/evidence record or explicit statement that evidence is not yet available |
| Rationale | Why the decision is technically acceptable |
| Supersedes | Prior decision ID/revision, if any |
| Attribution | Role-holder-authored GitHub comment or traceable signed acknowledgement |

A response such as “按推荐值”, “同意整体方案”, “PR looks good”, or a general emoji reaction is not sufficient for a technical clause because it does not identify exact scope, normative content or revision.

### Copy-ready role-holder response template

```text
WP01 PR01 — Technical Clause Decision

Decision ID(s):
Role exercised:
Repository:
Branch:
Commit SHA:
Document path(s) and section(s):
Disposition: APPROVE / REJECT / APPROVE WITH LIMITATIONS / NEEDS REVISION

Exact normative decision:
[Write the exact accepted rule, value, bytes, mapping or behavior.]

Limitations / excluded cases:
[State none, or list each limitation.]

Evidence reviewed:
[Exact artifact, code, vector, test, database inventory or other evidence; if unavailable, say NOT AVAILABLE.]

Rationale:
[Technical reasoning.]

Supersedes:
[Prior decision ID/revision, or NONE.]

Role-holder attribution:
[Name/account and explicit confirmation that this response is made in the designated role.]
```

The role holder should publish this response under their own authenticated GitHub account in the PR discussion or provide another traceable acknowledgement that can be independently attributed. Project-owner adoption of a recommendation is not a substitute.

## 5. Decision register for the next role-holder response

The following IDs are an intake index only. They do not pre-decide the technical answer.

| ID | Role | Required disposition |
|---|---|---|
| F16-TRD-01 | TR-DIGEST | Exact envelope framing/member set and canonical byte input |
| F16-TRD-02 | TR-DIGEST + WP01 Canonicalization | Canonicalization/profile/version identity and compatibility mapping |
| F16-TRD-03 | TR-DIGEST + M2.9.2 | Historical digest eligibility and Path A/B/C treatment |
| F16-TRD-04 | TR-DIGEST + M2.9.2 | Exact persisted schema_version/profile binding and no alias rules |
| F16-TRD-05 | TR-DIGEST + M2.9.3 | Byte-exact SQLite text persistence/read-back contract and required adapter evidence |
| F16-SCH-01 | M2.9.2 | TaskRevision fields, key, unique and immutability constraints |
| F16-SCH-02 | M2.9.2 | Idempotent duplicate vs new revision/current_revision semantics |
| F16-SCH-03 | M2.9.2 + TR-DIGEST | C1 historical import deferral and later Path A/B entry criteria |
| F16-SCH-04 | M2.9.2 | Durable source-disposition semantics, physical representation, atomicity and recovery |
| F16-SCH-05 | M2.9.2 + M2.9.6 | v5 migration event/projection behavior under deferred import |
| F16-SCH-06 | M2.9.2 + Host release owner | Immutable artifact history and P0–P7 deployment compatibility |
| F16-READ-01 | TR-READ / M2.9.3 | Exact TaskRevision read and binding/read-set responsibility |
| F16-READ-02 | TR-READ / M2.9.3 + taxonomy owner | Valid absence vs unavailable/incomplete/unverifiable/FAIL |
| F16-READ-03 | M2.9.3 + SQLite adapter owner | Same-snapshot RO-UoW and adapter evidence contract |
| F16-READ-04 | M2.9.3 + Host owner | Startup admission, C1 maintenance gate, restart/restore and write denial |
| F16-EVT-01 | M2.9.6 Event owner | Event ledger/hash/transaction/profile/head proof |
| F16-EVT-02 | M2.9.6 Event owner | Migration-origin task.received event semantics |
| F16-PRJ-01 | Projection owner | Projection source alignment and non-authoritative boundary |

A multi-domain decision requires every affected role to respond. One role's approval must not be represented as approval by another role.

## 6. Independent reviewer appointment package

### 6.1 Eligibility

The independent reviewer must:
- be a specifically named natural person;
- be a different person from `bjw` (the same person as GitHub login `junctioner`);
- be different from the author of each reviewed material item;
- have demonstrated competence in the domains actually reviewed (canonical JSON/digest, SQLite migration/persistence, repository/RO-UoW consistency, event-ledger integrity as applicable);
- have no undisclosed conflict that undermines independence;
- accept the appointment and exact scope;
- be appointed by the project owner or through an authoritative governance source.

A GitHub reviewer request, repository administrator status, PR participation, commit authorship, organization membership or similar account metadata is not by itself an appointment or independence proof.

### 6.2 Appointment record

Required fields:
- Reviewer full name or unambiguous professional identity.
- GitHub account or traceable review identity.
- Appointing authority and evidence/source.
- Exact review scope and excluded scope.
- Competency evidence relevant to the assigned review.
- Relationship/conflict-of-interest disclosure.
- Explicit acceptance of appointment.
- Independence statement: not `bjw`, not an author of the reviewed material, and no disqualifying conflict.
- Exact target commit SHA and document blob SHAs once frozen.

### Copy-ready reviewer acceptance template

```text
WP01 PR01 — Independent Reviewer Appointment Acceptance

Reviewer identity:
GitHub / traceable review identity:
Appointing authority:
Appointment evidence:
Assigned scope:
Excluded scope:
Competency evidence:
Relationship to bjw:
Authorship of reviewed materials:
Conflict-of-interest disclosure:
Disposition: ACCEPT / DECLINE / ACCEPT WITH LIMITATIONS

Independence statement:
I am not bjw, I did not author the materials assigned for my review, and I have disclosed any relationship or conflict relevant to this review.

Review commitment:
I will review the exact commit/document revisions identified in the appointment and issue APPROVE / REJECT / NEEDS REVISION with rationale.
```

### 6.3 Review report

For each exact decision, the reviewer must report:
- reviewed commit SHA and document blob SHA;
- decision ID and normative clause;
- evidence independently examined;
- technical correctness and cross-contract consistency;
- unresolved assumptions and unverified claims;
- conflicts or scope gaps;
- disposition `APPROVE`, `REJECT` or `NEEDS REVISION`;
- rationale and required corrective action.

Review of a moving branch without recording the exact revision is not sufficient. A later change to a reviewed document invalidates approval for the changed scope until re-review.

## 7. Evidence collection procedure

1. Freeze the candidate review set by recording branch HEAD and each relevant document blob SHA.
2. Collect role-holder decisions authored/confirmed by the designated role holder.
3. Validate each response against §4; incomplete or unattributed responses remain pending.
4. For cross-domain clauses, collect each required role response; do not merge distinct approvals into one.
5. Project owner appoints an eligible reviewer using §6; no reviewer is appointed by this document.
6. Reviewer explicitly accepts and discloses conflicts.
7. Reviewer examines exact frozen revisions and publishes a reasoned review report.
8. If any decision is revised, update the affected design and repeat review for the changed scope.
9. Update the governance register with evidence URLs, attribution, exact SHAs and final status.
10. Only after all applicable technical decisions and independent review close may the project owner consider a separate implementation authorization. Implementation does not follow automatically.

Do not request, impersonate, or fabricate a response on behalf of `bjw` or a reviewer. This F16 document itself does not send notifications or external requests.

## 8. Evidence checklist and current collection status

| Evidence | Required | Current status |
|---|---:|---|
| Project-owner role nomination of bjw | Yes | RECORDED |
| Existing role-acceptance evidence under project-owner accepted workflow rule | Yes | RECORDED WITH AUTHORSHIP LIMITATION |
| Fresh direct bjw confirmation | Supplementary only under current project-owner rule | NOT PRESENT; NOT CLAIMED |
| TR-DIGEST clause decisions | Yes | NOT PROVIDED |
| WP01 Canonicalization clause decisions | Yes | NOT PROVIDED |
| M2.9.2 clause decisions | Yes | NOT PROVIDED |
| M2.9.3 / TR-READ clause decisions | Yes | NOT PROVIDED |
| M2.9.6 Event/Projection owner decisions where in scope | Yes | NOT PROVIDED |
| Reviewer identity and appointing authority | Yes | NOT APPOINTED |
| Reviewer acceptance and conflict disclosure | Yes | NOT PROVIDED |
| Exact-revision independent review report | Yes | NOT PERFORMED |
| Separate implementation authorization | Yes, before implementation | NOT GRANTED |

## 9. Gate evaluation rules

- **Role nomination** may be recorded by the project owner.
- **Role acceptance** must follow the explicit evidence rule already adopted in the existing intake; F16 does not silently weaken or rewrite that rule.
- **Technical approval** must be authored or explicitly confirmed by the applicable role holder and tied to exact revision and scope.
- **Independent review** must be performed by a qualified, appointed person who is independent of `bjw` and the authors.
- **Implementation authorization** is a separate project-owner decision and must enumerate exact permitted implementation scope, repositories/files, tests, migration/operational exclusions and stop conditions.
- No technical approval can be inferred from a project-owner preference for recommended values.
- No reviewer approval can be inferred from a PR review request or ordinary comment.
- No implementation authorization can be inferred from completion of design documentation.

## 10. Current decision and implementation gate

| Gate | Status |
|---|---|
| Role allocation | RECORDED |
| Role acceptance under existing project-owner evidence rule | RECORDED WITH SOURCE/AUTHORSHIP LIMITATION |
| Clause-scoped technical approvals | OPEN |
| C05-F14/F15 owner decisions | OPEN |
| Independent reviewer appointment | NOT APPOINTED |
| Independent reviewer acceptance | NOT PROVIDED |
| Independent review | NOT PERFORMED |
| TaskRevision implementation readiness | NOT READY |
| TaskRevision implementation authorization | NOT GRANTED |

## 11. Non-authorization

F16 does not amend existing role allocations, claim a new response from `bjw`, approve or reject any technical clause, appoint a reviewer, contact any person, request a GitHub review, create a review event, modify M2.9.2/M2.9.3/M2.9.6, change schemas/APIs/Ports/Repositories/UoW/Storage, create golden vectors, run tests/CI, access databases, perform backup/restore/migration, backfill digests, modify immutable artifacts, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.
