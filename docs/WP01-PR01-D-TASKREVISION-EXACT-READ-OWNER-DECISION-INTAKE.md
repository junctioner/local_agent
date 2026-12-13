# WP01 PR01-D — TaskRevision Exact-Read Owner Decision Intake

- Status: **M2.9.3 OWNER ROLE IDENTIFIED; OWNER-AUTHORED EXACT-READ CONTRACT NOT LOCATED; G-06 OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Review branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at intake)
- Nature: documentation-only decision-intake record
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose and disposition

This record advances the existing TaskRevision exact-read reconciliation to an owner-decision intake. It does not reopen the semantic requirement and does not design a replacement read architecture.

**Disposition: G-06 remains OPEN.** The accountable owner role is already assigned to the M2.9.3 owner. The reviewed branch contains the semantic requirement, the ownership assignment, and the same-RO-UoW constraint, but no owner-authored concrete TaskRevision read Protocol/signature or adapter evidence was located. The next required artifact is an attributable M2.9.3 contract revision (or an exact citation to an already-approved revision) that closes the remaining items in §4.

## 2. Repository evidence and intake checks

| Source / check | Finding |
|---|---|
| `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md` (blob `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01`), §6 G-06 and §7.1 | G-06 is exact Task revision/binding read capability; accountable owner is the M2.9.3 owner. The register deliberately does not prescribe method names or signatures. |
| `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` (blob `06430276611bdb9fa37254ca327e13c335419631`), §§7.1 and 11 | Requires exact immutable revision/binding facts through the same RO-UoW; forbids inference from `current_revision`, projection, or a newer substitute. Exact Protocol/signature remains owner-defined. G-06 remains OPEN. |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` (blob `609df3545d13d8a7520f126a952f880d0e1c11e8`), §§4.3 and 7 | Defines TaskRevision concept and the existing `TaskReadRepository.get(task_id)` surface; it does not provide the required exact immutable revision reader. |
| `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-CONTRACT-RECONCILIATION.md` (blob `0e1fc17bea5e07cf4e434dd13882d65020f30774`) | Already reconciles semantics, ownership, snapshot rule, and outstanding contract/implementation gaps. This intake does not duplicate that analysis. |
| PR #102 discussion | One comment concerns the separate Host Launch Adapter evidence request. No TaskRevision exact-read owner decision or attributable response was present in the fetched discussion. |
| PR #102 formal reviews | No review submissions were returned. |
| PR #102 current state | Open / Draft / Unmerged; HEAD `8110d9d9f200742ac075b01ff2ce6fceec20f20a`. |

These findings are bounded to the repository branch, PR discussion, and formal reviews inspected for this intake. They are not a claim that no response exists in private communications or outside the inspected repository sources.

## 3. Ownership and authority

- **Accountable role:** M2.9.3 owner, specifically for G-06 exact Task revision/binding read capability and its RO-UoW integration/adapter evidence, as assigned by AUTH-31.2.5 and reiterated by AUTH-31.2.7.
- **Named person/team identity:** not established by the reviewed repository evidence. No identity is inferred from commit authorship, PR authorship, or adjacent ownership.
- **Decision boundary:** the M2.9.3 owner must author or identify the approved read-side contract. This intake does not assign the separate TaskRevision digest-envelope decision to the M2.9.3 owner.

## 4. Required owner decision package

The M2.9.3 owner is requested to provide one attributable contract revision, or identify an already-approved authoritative repository revision with exact path, immutable commit/blob, and section, that resolves all of the following:

1. **Read capability and signature:** the concrete read-only capability exposed through the existing RO-UoW, including its owner-selected Protocol/interface and exact method signature. This document intentionally proposes no name or signature.
2. **Exact identity input:** how the caller's already-approved exact TaskRevision identity is supplied and validated. Preserve the existing `(task_id, request_revision)` identity; do not infer or silently substitute a revision.
3. **Returned representation:** the immutable read representation and the authoritative stored identity/version/digest metadata it returns, without adding fields or relationships not established by the owning Task/policy contracts.
4. **Binding resolution:** how the required policy/binding facts are obtained from their existing authoritative contracts, without treating projections as authority or inventing duplicate binding fields.
5. **Same-snapshot enlistment:** how the reader is bound to the active RO-UoW connection and stable snapshot, with no independent connection, cache, or post-UoW read.
6. **Outcome taxonomy:** distinct owner-approved outcomes for complete-snapshot absence, invalid or mismatched reference, unsupported stored version, incomplete read, and unavailable/invalidated snapshot. Incomplete or unavailable reads must not be collapsed into `None`, empty data, MISSING, or a negative verification result.
7. **Adapter evidence:** the concrete adapter and evidence proving exact-key lookup, no fallback to current/newer revisions, same-snapshot behavior, immutable record handling, and the specified absence/error distinctions.
8. **Contract authority:** effective revision, accountable owner role, required co-approvers (if any), and explicit compatibility/non-authorization boundaries.

A response that merely repeats the semantic requirement or the one-snapshot rule does not close G-06. A proposed signature without attributable owner approval is not normative.

## 5. Independent digest-envelope dependency

The TaskRevision digest-envelope decision remains a separate OPEN item tracked by `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-OWNER-DECISION-REQUEST.md`.

This intake does not:
- assign digest-profile ownership to the M2.9.3 read-side owner;
- select a digest profile, canonicalization alias, envelope, framing, domain separator, hash input, or migration;
- treat `rfc8785/1` and `canonical-json/1` as equivalent without an authoritative mapping;
- treat a correct exact-read interface as proof that the digest profile is approved, or vice versa.

The exact-read contract must return the stored metadata needed for later verification under the separately approved digest contract, but it must not invent that contract.

## 6. Acceptance criteria and gate

G-06 may be reconsidered only after:

- an attributable M2.9.3 owner-authored contract revision or exact approved-source citation is recorded;
- all eight decision areas in §4 are explicitly resolved or scoped by an approved disposition;
- the concrete reader is exposed read-only through the same RO-UoW and does not widen verifier write capability;
- adapter-level evidence is supplied and reviewed against AUTH-31.2.4 / AUTH-31.2.7;
- the separate digest-envelope dependency is tracked independently and is not represented as closed by this intake.

**Current gate:**

- Exact-read semantic requirement: **CLOSED**.
- M2.9.3 accountable owner role: **IDENTIFIED**.
- Owner-authored exact-read Protocol/signature: **OPEN / NOT LOCATED**.
- Exact-read adapter and same-snapshot evidence: **OPEN / NOT PROVIDED**.
- G-06 implementation gate: **NOT PASSED**.
- TaskRevision digest-envelope gate: **INDEPENDENTLY OPEN**.

## 7. Explicit non-authorization

This record is documentation-only. It does not authorize:

- implementation or modification of Python Protocols, method signatures, DTOs, schema, SQL, migrations, repositories, adapters, or UoW;
- changes to TaskRequest, TaskRevision identity, policy/binding identity, or historical digest meaning;
- tests, CI execution, Executor activation, process execution, or production credential issuance;
- PR #102 merge/closure, Draft-state change, or branch deletion.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.