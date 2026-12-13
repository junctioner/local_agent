# WP01 PR01 — Machine-Readable Approval Evidence Intake Contract

> **DOCUMENTATION AND DATA-CONTRACT SPECIFICATION ONLY**
>
> The companion JSON Schema validates record shape. It does not authenticate a person,
> establish role authority, prove reviewer independence, verify a GitHub event, or grant
> implementation permission. No executable validator or CI enforcement is included.

- Schema: `docs/simulations/WP01-PR01-APPROVAL-EVIDENCE-RECORD.schema.json`
- Scope: PR #102, approval and independent-review evidence intake
- Status: proposed intake contract; not a normative governance amendment

## 1. Record classes

Every record declares exactly one `evidence_class`:

- `REAL`: a claim that must be independently checked against its cited source and
  the exact frozen subject revision.
- `SIMULATED`: synthetic fixture data used only for exercising parsers and workflow
  transitions. It has zero approval, appointment, review, or authorization credit.

A schema-valid `SIMULATED` record MUST NOT be copied, promoted, transformed, or
relabelled as `REAL`. Changing the field is not an evidence conversion process.

## 2. Record types

The schema defines four separate record types:

1. `technical_decision`: one clause-scoped decision by an attributable authorized
   role holder, bound to a branch, commit, document path, document digest and scope.
2. `reviewer_appointment`: appointment authority, reviewer acceptance, competence,
   independence and conflict disclosures.
3. `independent_review`: the appointment record, exact reviewed decision IDs,
   individual findings and overall outcome.
4. `implementation_authorization`: authorizing person, exact paths, permitted and
   excluded actions, test scope, expiry and revocation rule.

These records are not interchangeable. A review does not substitute for a technical
decision; a collection of approvals and a review does not itself substitute for a
separate implementation authorization.

## 3. Required live-evidence checks outside JSON Schema

Before any `REAL` record can affect the formal status register, an authorized
evidence processor or human gate owner must verify all of the following:

- Source URL resolves to the actual GitHub review/comment or approved signed record.
- Source author identity is attributable; display names and copied text alone are
  insufficient.
- The author held the required role and authority for the stated scope at decision time.
- The source explicitly expresses the recorded disposition; silence, reactions,
  acknowledgements, and project-owner adoption are not clause approval.
- Branch, commit, document path, digest and sections match the exact frozen revision.
- Supersession is explicit; stale or superseded decisions do not silently carry forward.
- Reviewer appointment is authorized, accepted, competent, independent and conflict
  disclosed; the reviewer is neither `bjw` nor an author of the reviewed material.
- Review findings actually cover the cited decision set and exact revisions.
- Implementation authorization is a distinct explicit decision with bounded scope.

If any required fact cannot be verified, retain the gate as pending or blocked. Do not
convert missing or inaccessible evidence into a pass.

## 4. Fail-closed status projection

The formal register may project a positive status only from verified `REAL` records
that satisfy the applicable role, scope, revision and dependency checks. A malformed
record, unknown role, missing source, unverified identity, stale digest, incomplete
review, or simulation fixture cannot advance a gate.

A JSON Schema validation result means only “record shape accepted by this schema”.
It MUST NOT be reported as “approval passed”, “review passed”, or “implementation
authorized”.

## 5. Current live state is unchanged

This contract and its fixtures do not modify the formal F17 status register:

- Technical clause approvals: pending attributable evidence.
- Independent reviewer: not appointed.
- Independent review: not performed.
- TaskRevision implementation authorization: not granted.
- Execution remains disabled.

No implementation, migration, database mutation, runtime test, credential enablement,
PR merge, or PR readiness change is authorized by this document.
