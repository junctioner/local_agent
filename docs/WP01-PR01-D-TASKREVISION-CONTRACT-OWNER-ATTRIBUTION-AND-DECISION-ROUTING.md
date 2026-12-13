# WP01 PR01-D — TaskRevision Contract Owner Attribution and Decision Routing

- Status: **EXACT-READ ROLE IDENTIFIED; DIGEST-ENVELOPE AUTHORITY UNIDENTIFIED; BOTH OWNER DECISIONS OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at review)
- Review baseline: PR #102 HEAD `f3bbb4c19943518a86a6c7ccfc1c2733c17a2aa6`
- Change class: documentation-only source attribution and decision-routing review
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Decision

This review confirms two different ownership outcomes:

1. **Exact TaskRevision read / G-06:** the accountable functional role is the **M2.9.3 owner**. The role assignment is explicit in AUTH-31.2.5 and reiterated in AUTH-31.2.7. The repository does not identify a named individual or team, and the owner-authored concrete exact-read contract/signature and adapter evidence remain open.
2. **TaskRevision digest envelope:** the accountable approval role is **not identified** in the reviewed repository evidence. The requirement spans M2.9.2 TaskRevision persistence/schema semantics, M2.9.3 Task aggregate/version semantics, and the canonicalization profile introduced through WP01/PR01-D. None of the reviewed sources explicitly assigns the byte-level TaskRevision digest profile/version-mapping decision to one accountable role or defines required co-approvers.

These are not interchangeable ownership domains. The M2.9.3 exact-read assignment must not be extended to digest-profile approval by proximity. Similarly, authorship of M2.9.2, M2.9.3, M2.10.6, or PR01-D is not proof of decision authority.

**Combined outcome: owner attribution and authoritative decisions are not complete; TaskRevision implementation remains NOT READY / NOT AUTHORIZED.**

## 2. Source attribution ledger

| Source | Immutable identity | What it establishes | What it does not establish |
|---|---|---|---|
| `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md` | Blob `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` | §6 assigns G-06 exact Task revision/binding read to M2.9.3; §7.1 assigns M2.9.3 owner accountability for G-02..G-06, G-14 and G-15. | No named person/team; no digest-envelope ownership; no concrete method signature. |
| `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` | Blob `06430276611bdb9fa37254ca327e13c335419631` | §§11–12 confirm M2.9.3 owner owns Task revision reads, RO-UoW lifecycle/binding and adapter evidence; M2.9.6 owns event/head/group/profile reader semantics and co-owns integration. | No transfer of TaskRevision digest-profile authority to M2.9.3 or M2.9.6; no exact TaskRevision read signature. |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | Blob `609df3545d13d8a7520f126a952f880d0e1c11e8` | §4.3 defines TaskRevision fields and requires canonicalization version to participate in the digest envelope; §7 defines existing repository/RO-UoW structure. | No byte-exact envelope, normative profile mapping, named owner or digest approval route. |
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | Blob `31440375e405d1468b1ae852e7fb210ad26b4f09` | §4.3 requires `task_digest` to bind the canonicalization version and defines target TaskRevision persistence schema. | No envelope serialization/hash-input specification and no explicit accountable digest approver. |
| `docs/M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md` | Blob `ef965a3053b50f062cbfd4bbd32dc37ca159f9c7` | WP01 defines shared types, canonicalization and schema-version design; the related exit review records design completion. | The reviewed design/exit review does not assign TaskRevision digest-envelope decision authority or approve an alias between `canonical-json/1` and `rfc8785/1`. |
| `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md` | Current branch source inspected; Audit Event digest profile is separately governed | Audit Event hash/canonicalization rules belong to the EventStore domain. | No authority to reuse its framing, separator or profile for TaskRevision. |
| `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-OWNER-DECISION-REQUEST.md` | Blob `9e98c783f925eb7a9431497b355b479633da63c1` | Prior intake explicitly records digest owner role not identified and lists required decisions. | It is a request, not an owner response or approval. |
| `docs/WP01-PR01-D-TASKREVISION-EXACT-READ-OWNER-DECISION-INTAKE.md` | Blob `f6a51ce111d5a1bc73570f9039348e7e24b4e6d4` | Prior intake confirms M2.9.3 role assignment and separates digest ownership. | It does not identify the individual/team or close G-06. |

## 3. Ownership determination and routing

| Decision package | Accountable role supported by evidence | Named assignee | Required route | Current state |
|---|---|---|---|---|
| TR-READ / G-06 exact immutable revision and binding read | M2.9.3 owner | NOT IDENTIFIED | Route the eight-item exact-read decision package to the M2.9.3 contract owner or an explicitly authorized delegate. | ROLE IDENTIFIED; OWNER CONTRACT NOT RECEIVED/LOCATED |
| TR-DIGEST TaskRevision digest profile/envelope/version mapping | NOT IDENTIFIED | NOT IDENTIFIED | First obtain an authoritative governance/maintainer attribution naming the owner of the persisted TaskRevision digest contract and any required canonicalization-profile co-approver. Only then route the byte-exact decision package. | OWNER ATTRIBUTION OPEN |
| TR-PERSIST persistence/migration implementation boundary | M2.9.2 schema/migration contract authority, with M2.9.3 Task aggregate/read-side integration | NOT IDENTIFIED | After TR-READ and TR-DIGEST decisions, reconcile the two owning contracts and identify any separately required persistence/migration approval. | NOT READY |

The role descriptions above are functional accountability classifications. They are not named organizational assignments. This review found no source that authorizes the reviewer to appoint an individual, team, or co-approver.

## 4. Decision routing packages

### 4.1 TR-READ — route to M2.9.3 owner

Request one attributable owner-authored contract revision or exact citation to an already-approved revision that resolves:

1. The owner-selected read-only Protocol/interface and exact method signature exposed through the existing RO-UoW.
2. Exact identity input and validation for `(task_id, request_revision)`.
3. Immutable returned representation and authoritative stored identity/version/digest metadata.
4. Binding-fact resolution under existing authoritative contracts.
5. Enlistment in the same RO-UoW connection and stable logical snapshot.
6. Distinct outcomes for complete-snapshot absence, invalid/mismatched reference, unsupported version, incomplete read, and unavailable/invalidated snapshot.
7. Adapter evidence for exact lookup, no current/newer revision substitution, and same-snapshot behavior.
8. Effective revision, owner authority, required co-approvers (if any), and explicit compatibility/non-authorization boundaries.

Acceptance requires attributable M2.9.3 owner authority. Repeating semantic requirements or proposing a plausible signature is insufficient.

### 4.2 TR-DIGEST — first obtain owner attribution, then route the decision

Before asking for an algorithm decision, the project governance authority or repository maintainer responsible for contract ownership must identify:

- the accountable role for the persisted TaskRevision digest profile and version mapping;
- the source clause or governance rule establishing that role's approval authority;
- whether the M2.9.2 schema/migration owner, M2.9.3 Task aggregate owner, and WP01 canonicalization-profile owner are separate required co-approvers;
- the identity of the person/team authorized to submit the attributable decision, without inferring it from commit history.

After attribution is established, the accountable owner must decide:

1. Normative TaskRevision digest profile name and version.
2. Exact mapping among Task Protocol schema version, `rfc8785/1`, persisted composite `schema_version`, and digest-profile version.
3. Ordered envelope fields and exact serialization/encoding/framing/domain separation, if any.
4. Exact byte sequence passed to SHA-256 and digest representation.
5. Whether PR01-D's current JCS payload digest remains a distinct payload digest alongside a version-bound TaskRevision digest, or another explicitly versioned disposition is approved.
6. Historical compatibility and verification of existing values; any migration requires separate approval.
7. Persistence authority and proof required before a digest is authoritative for a durable immutable TaskRevision.
8. Effective revision, co-approvers, and explicit domain boundaries keeping Task, Policy, Evidence, Result and Audit Event digests distinct.

Do not copy M2.10.8 Audit Event hash framing into TaskRevision. Do not assume `canonical-json/1` is an alias for `rfc8785/1`.

## 5. Routing and acceptance rules

- A request document, PR comment, code author, commit author, reviewer, or historical contributor is not by itself proof of contract approval authority.
- A role may be accepted only when an existing governance/ownership source or attributable delegation establishes its decision scope.
- If one role owns only a portion of the contract, record the boundary and require explicit concurrence from every other role whose contract is changed or whose approval is required by governance.
- Keep TR-READ and TR-DIGEST as independent decisions; one cannot close the other.
- A no-response or no-capability statement is not a positive design approval and cannot authorize replacement implementation.
- No external owner contact is claimed by this record. No message was sent to any person or team.

## 6. Current gate state

| Gate | State |
|---|---|
| TR-READ accountable functional role | IDENTIFIED: M2.9.3 owner |
| TR-READ named person/team | NOT IDENTIFIED |
| TR-READ owner-authored exact-read contract and adapter evidence | OPEN |
| TR-DIGEST accountable functional role | NOT IDENTIFIED |
| TR-DIGEST required co-approvers | NOT IDENTIFIED |
| TR-DIGEST byte-exact contract decision | OPEN |
| TR-PERSIST implementation boundary/approval | OPEN |
| TaskRevision implementation readiness | NOT READY |
| TaskRevision implementation authorization | NOT GRANTED / NOT ESTABLISHED |

## 7. Explicit non-authorization and safety

This record authorizes only documentation and bounded decision routing. It does not authorize:

- appointing an owner or co-approver without source-backed authority;
- selecting a digest profile, alias, envelope, framing, separator, hash input, or migration;
- modifying TaskRevision schema, SQL, migration, Ports, repositories, adapters, UoW, TaskStore, EventStore or runtime;
- creating normative golden vectors or reinterpreting historical digest values;
- implementing AUTH-31 Evidence verification or changing Evidence source/association admission;
- running tests, CI, database operations, Host/process execution, or activating any Executor;
- merging/closing PR #102, changing Draft state, or deleting branches.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.