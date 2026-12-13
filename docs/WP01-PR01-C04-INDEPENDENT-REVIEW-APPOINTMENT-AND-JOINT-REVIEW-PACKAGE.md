# WP01 PR01 — C-04 Independent Reviewer Appointment and Joint Review Package

- Status: **REVIEW PACKAGE PREPARED — REVIEWER NOT APPOINTED; REVIEW NOT PERFORMED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Review scope: C-01 TR-DIGEST, C-02 TR-READ, C-03 M2.9.2 Schema/Migration alignment
- Named technical role allocation: `bjw` for TR-READ, TR-DIGEST, M2.9.2 Schema/Migration, and WP01 Canonicalization Profile, as recorded by the project owner
- Independent reviewer: **UNASSIGNED**
- Implementation authorization: **NOT GRANTED**

## 1. Purpose

Prepare a single review package and a defensible appointment rule for the independent review gate. This document does not appoint a person, request a review from an unverified account, claim that review has occurred, or treat a GitHub repository role as evidence of technical independence.

The project owner has assigned the four technical responsibilities to `bjw`. The independent reviewer must be a different, identifiable person and must not be the author of the material being reviewed. The reviewer must have sufficient competence and authority to challenge the contracts, not merely permission to comment on the repository.

## 2. Current evidence check

At the time this package was prepared, PR #102 was Open / Draft / Unmerged, with no requested individual reviewers and no requested team reviewers in the PR metadata. The visible PR discussion contained the project-owner role-acceptance record posted by `junctioner`; it did not establish a separate independent reviewer appointment or completed technical review.

No reviewer identity is inferred from:
- repository ownership or administration;
- GitHub commit authorship or contribution volume;
- PR participation, issue comments, or the ability to submit a review;
- the `bjw` role allocation itself;
- a project-owner statement that does not identify and appoint a distinct reviewer.

This is a bounded check of PR #102 metadata and visible discussion, not a claim about all external organizational records.

## 3. Required reviewer qualification and independence

The appointment record must identify one natural person (or a formally accountable review body with a named lead) and provide evidence for all of the following:

1. **Distinct identity:** the reviewer is not `bjw` and is not an alias/account controlled by `bjw`.
2. **Material independence:** the reviewer did not author or materially draft C-01, C-02, C-03, their controlling contract text, or the decision package under review.
3. **No self-review:** the reviewer did not make the technical decisions now presented as approved decisions and will not certify their own work.
4. **Relevant competence:** demonstrable experience in canonical JSON/digest design, persistence/schema migration, and read-only transaction/snapshot consistency, or an explicitly documented division of review among competent reviewers.
5. **Access to controlling evidence:** ability to inspect the cited authoritative documents and exact PR commit.
6. **Authority and acceptance:** explicit acceptance of the reviewer role and its scope, recorded by the appointing authority.
7. **Conflict disclosure:** disclose employment, reporting, authorship, financial, or other relationships that could reasonably impair independent judgment.

A person may have general repository access or be a maintainer and still qualify, but that fact alone is neither sufficient evidence of competence nor disqualifying. The actual relationship and work history must be assessed and recorded.

## 4. Appointment evidence record

The appointment is not complete until a signed or otherwise attributable record contains:

| Required field | Evidence required |
|---|---|
| Reviewer full name | Explicit identity supplied by the appointing authority |
| GitHub login / review identity | Exact account to be used for review; mapping to the person evidenced |
| Appointing authority | Name/role and source of authority |
| Appointment date | Actual date, not a placeholder |
| Acceptance | Reviewer-authored acceptance or attributable formal acknowledgement |
| Independence declaration | Explicit confirmation against the criteria in §3 |
| Relevant competence | Concise evidence or reference to verifiable experience |
| Conflict disclosure | None declared, or details and mitigation |
| Scope accepted | Exact C-01/C-02/C-03 document revisions and PR head SHA |
| Review outcome | Pending until review is actually performed |

No values may be fabricated or filled from commit metadata. Until these fields are supported, appointment status remains **UNASSIGNED**.

## 5. Joint review package — exact documents

The reviewer must inspect the following documents at the exact PR head under review:

| ID | Candidate document | Review focus |
|---|---|---|
| C-01 | `docs/WP01-PR01-TR-DIGEST-BYTE-EXACT-CANDIDATE-V1.md` | Envelope field set/order, canonicalization, byte serialization, UTF-8, hash input, output, domain separation, version mapping, legacy digest treatment |
| C-02 | `docs/WP01-PR01-TR-READ-EXACT-REVISION-PORT-CANDIDATE-V1.md` | Exact composite-key lookup, immutable return record, no fallback/substitution, valid absence vs read failure, same-RO-UoW snapshot, error taxonomy |
| C-03 | `docs/WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md` | Existing field mapping, composite PK, digest/version mapping, uniqueness semantics, canonical-text round trip, historical migration preservation |

Controlling sources to cross-check include:
- `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`;
- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md`;
- `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md`;
- `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md`;
- `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md`;
- `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-CONTRACT-RECONCILIATION.md`;
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`.

The reviewer must record exact blob/commit identifiers for the source revisions actually examined. If a controlling source changed, the review must identify the changed source and its effect.

## 6. Review checklist and required findings

### C-01 — Digest envelope

- [ ] Confirm the envelope is unambiguous and byte-exact across supported runtimes.
- [ ] Confirm the relationship among Task Protocol schema version, canonicalization version, composite `schema_version`, and digest profile is deterministic.
- [ ] Confirm the treatment of `task_id`, `request_revision`, metadata, and other domain objects is consistent with the approved identity model.
- [ ] Confirm strict parsing and re-canonicalization rules do not silently repair stored content.
- [ ] Confirm PR01-D legacy payload digests are not reinterpreted.
- [ ] Identify missing golden vectors or test obligations; do not claim tests exist when they do not.

### C-02 — Exact revision read

- [ ] Confirm exact identity is `(task_id, request_revision)`.
- [ ] Confirm no current/newer revision or projection substitution is possible.
- [ ] Confirm returned fields are sourced from one immutable persisted row.
- [ ] Confirm valid absence is distinguishable from corrupt, unsupported, incomplete, unavailable, or invalidated reads.
- [ ] Confirm all required readers share the one stable RO-UoW snapshot.
- [ ] Confirm binding facts are resolved only through existing authoritative contracts.

### C-03 — Schema and migration

- [ ] Confirm every existing field and constraint has an explicit disposition.
- [ ] Confirm digest profile selection is unambiguous from persisted version metadata, or identify the exact additional metadata needed.
- [ ] Confirm `UNIQUE(task_id, task_digest)` matches the intended revision/idempotency semantics.
- [ ] Confirm canonical payload text round-trips byte-for-byte.
- [ ] Confirm historical rows and legacy digest meaning are preserved without inferred backfill.
- [ ] Confirm future migrations are forward-only and require separate implementation authorization.

### Cross-document consistency

- [ ] No contradiction among C-01 digest inputs, C-02 returned fields, and C-03 persisted fields.
- [ ] No candidate treats another unapproved candidate as an approved contract.
- [ ] Every unresolved issue is listed with owner, dependency, and required decision.
- [ ] No implementation, runtime, schema, migration, execution, or credential activation is implied.

## 7. Review finding categories

The reviewer should classify each finding as one of:

- **BLOCKER:** ambiguity, contradiction, unsafe fallback, missing authority, or unsupported assumption prevents approval.
- **MAJOR:** material correction is required before approval.
- **MINOR:** clarification or editorial correction that does not alter contract semantics.
- **OBSERVATION:** non-blocking risk or future test/evidence recommendation.

For each finding, record: ID, document/section, exact text or rule, rationale, severity, proposed resolution, and whether it blocks approval.

A review may conclude:
- **APPROVE WITH NO BLOCKING FINDINGS**;
- **APPROVE SUBJECT TO LISTED NON-BLOCKING CORRECTIONS**;
- **REQUEST CHANGES**;
- **UNABLE TO CONCLUDE — INSUFFICIENT EVIDENCE**.

Approval must identify exact document blob SHAs and PR head SHA. A generic PR approval without scope or revision binding is insufficient for this gate.

## 8. Review sign-off template

The following template is intentionally blank. It is not an actual review or an assertion of acceptance.

```text
Independent reviewer:
GitHub login:
Appointing authority:
Appointment evidence reference:
Acceptance date:
Independence declaration:
Competence evidence:
Conflict disclosure:
Reviewed PR head SHA:
C-01 blob SHA:
C-02 blob SHA:
C-03 blob SHA:
Controlling source revisions:
Findings (IDs and severities):
Disposition:
Conditions / follow-up:
Reviewer signature or attributable GitHub review URL:
```

## 9. Gate logic

C-04 is closed only when all of the following are evidenced:

1. A qualified, distinct reviewer is formally appointed and accepts the role.
2. Independence and conflicts are documented.
3. The reviewer examines the exact C-01/C-02/C-03 revisions and controlling sources.
4. Findings are recorded with traceable resolutions.
5. The reviewer publishes an attributable review decision bound to the exact PR head.
6. Any blocking findings are resolved and re-reviewed.

A GitHub `APPROVE` event alone does not replace the scope-specific findings and independence evidence. Conversely, this prepared package does not count as a review.

## 10. Current disposition and non-authorization

- C-01 candidate: prepared; owner technical approval pending.
- C-02 candidate: prepared; owner technical approval pending.
- C-03 candidate: prepared; owner technical approval pending.
- Independent reviewer appointment: **UNASSIGNED**.
- Independent joint review: **NOT PERFORMED**.
- TaskRevision implementation: **NOT AUTHORIZED**.
- PR #102: retain Open / Draft / Unmerged.

This document does not request a reviewer, send an external message, submit a GitHub review, alter PR state, modify runtime/schema/migrations, run tests/CI, activate Executors, issue production credentials, or enable process execution.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
