# WP01 PR01-D — TaskRevision Digest Envelope Owner Decision Request

- Status: **OWNER ROLE NOT IDENTIFIED; AUTHORITATIVE DECISION NOT RECEIVED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Review branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at time of review)
- Nature: documentation-only owner-decision request
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Purpose

This request follows the TaskRevision digest-envelope reconciliation. The repository establishes that a persisted TaskRevision digest must bind the canonicalization version, but the reviewed approved sources do not specify the byte-level envelope or authoritative version mapping.

The purpose is to identify the accountable contract owner and obtain an attributable decision. This document does not presume that the M2.9.3 read-side owner, M2.9.2 schema author, PR01-D implementation author, or any individual/team is automatically the digest-envelope approval authority.

## 2. Evidence checked

| Source | Finding |
|---|---|
| M2.9.2 §4.3 | `task_digest` must bind canonicalization version; no byte-level envelope formula in the reviewed section. |
| M2.9.3 §4.3 | `TaskRevision.schema_version` is composite and canonicalization version must participate in the digest envelope; the example is not a complete serialization/hash contract. |
| M2.10.6 §4.4 | `task-schema/1.0+canonical-json/1` appears as an example ContractVersion; no authoritative alias to `rfc8785/1` is stated. |
| PR01-D implementation document and source | Existing TaskRequest digest is SHA-256 over JCS canonical payload bytes; `rfc8785/1` is carried separately. No TaskRevision envelope is constructed. |
| AUTH-30.5 digest boundary | Task revision digest is a distinct domain object and must be tied to the exact immutable Host revision; no formula is supplied here. |
| PR #102 discussion and reviews | One discussion comment was present, concerning the separate Host Launch Adapter evidence request. No TaskRevision digest owner response or formal PR review was present at review time. |

## 3. Ownership determination

**Accountable TaskRevision digest-envelope owner role: NOT IDENTIFIED in the reviewed repository evidence.**

The M2.9.3 ownership register assigns specific read-side gaps (G-02 through G-06, G-14 and G-15, with stated co-accountabilities). It does not assign the TaskRevision digest-envelope algorithm or version-mapping decision. The M2.9.2 schema requirement and M2.9.3 aggregate contract are relevant source authorities, but source authorship or adjacent ownership is not sufficient proof of decision authority.

Required next administrative input: identify the role/person/team accountable for the persisted TaskRevision contract spanning M2.9.2 §4.3 and M2.9.3 §4.3, and identify any required co-approver for the PR01-D canonicalization profile. Do not infer names or approval rights from commit authorship.

## 4. Decisions requested from the accountable owner

The owner must provide an attributable response with the exact source path, immutable revision, and section supporting each decision:

1. **Profile identity:** name/version of the TaskRevision digest profile.
2. **Version mapping:** normative mapping among Task Protocol schema version, `rfc8785/1`, persisted composite `schema_version`, and digest-profile version.
3. **Envelope bytes:** exact field set, serialization order/representation, encoding, framing, and domain-separation rules (if any).
4. **Hash input:** exact byte sequence passed to SHA-256 and exact output representation.
5. **PR01-D disposition:** whether the existing JCS payload digest remains a distinct payload digest, or whether a separate version-bound TaskRevision digest is defined. Any replacement must preserve the historical meaning of existing values.
6. **Historical compatibility:** how old values are identified and verified; whether any migration is required and, if so, its separately approved scope.
7. **Persistence authority:** exact immutable TaskRevision write/read and transaction evidence required before the digest is treated as authoritative for a durable revision.
8. **Approval boundary:** named accountable role, required co-approvers, effective revision, and explicit exclusions.

An answer that only repeats the requirement to bind the canonicalization version is insufficient. An illustrative version string is insufficient. A proposed formula without attributable approval is not normative.

## 5. Acceptance and stop conditions

Accept the owner response only when:
- the accountable role and any co-approvers are attributable;
- every decision above has an exact authoritative source or an explicit newly approved contract revision;
- the approved envelope is deterministic and byte-exact;
- version mapping and historical compatibility are explicit;
- TaskRevision, Policy, Evidence, Result, and Audit Event digest domains remain distinct;
- no unsupported claim is made that PR01-D already persists immutable TaskRevision records.

Keep this item OPEN if the owner role is not identified, the response is incomplete, sources conflict, or the envelope remains illustrative.

## 6. Prohibited assumptions and current disposition

Do not:
- treat `canonical-json/1` as an approved alias for `rfc8785/1` without an explicit mapping;
- copy M2.10.8 Audit Event length-framing or domain-separator rules into TaskRevision;
- invent a prefix, separator, field order, framing, formula, digest-profile name, or migration;
- reinterpret or rewrite existing PR01-D digest values;
- claim owner approval based on a PR comment unrelated to TaskRevision digest semantics;
- implement schema, persistence, ports, repository, UoW, runtime, tests, or golden vectors before the contract is approved.

**Disposition: BLOCKED ON OWNER ATTRIBUTION AND AUTHORITATIVE CONTRACT DECISION.**

Once the accountable owner is identified and the exact decision is recorded, the next technical step is a byte-level contract review followed by deterministic cross-language vectors. Until then, no implementation change is authorized.

## 7. Safety and PR boundary

This request changes documentation only. It does not authorize implementation, database/schema/migration changes, TaskStore or EventStore changes, Executor activation, process execution, production credential issuance, PR merge, PR closure, or Draft-state change.

All execution and credential safety boundaries remain unchanged.