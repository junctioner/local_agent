# WP01 PR01-D — TaskRevision Owner Response Readiness and Dependency Gate

- Status: **NO ACCEPTABLE OWNER DECISION RECEIVED; BOTH CONTRACT DEPENDENCIES OPEN; IMPLEMENTATION GATE BLOCKED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- PR: #102 (Open / Draft / Unmerged at review)
- Review basis: current branch tree, PR #102 discussion, and formal review submissions inspected on 2026-12-13
- Nature: documentation-only dependency gate
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive disposition

Two independent authoritative decisions are prerequisites to a defensible TaskRevision implementation plan:

1. **Exact-read / G-06 contract:** accountable owner role is identified as the M2.9.3 owner, but the concrete owner-authored read Protocol/signature and adapter evidence have not been located or received.
2. **Digest-envelope contract:** the accountable owner role itself remains unidentified in the reviewed repository evidence; the byte-exact envelope, normative version mapping, and historical compatibility decision have not been received.

**Neither dependency is closed. The combined TaskRevision implementation gate is BLOCKED.** The semantic requirements already established in AUTH-31.2.7 and M2.9.3 are not reopened by this gate. No implementation work is authorized.

## 2. Current response-intake evidence

| Intake surface | Observed result | What it establishes |
|---|---|---|
| PR #102 discussion | One comment, dated 2026-12-11, concerning the separate Host Launch Adapter owner evidence request | No TaskRevision exact-read or digest-envelope owner decision appears in the fetched discussion. |
| PR #102 formal reviews | No review submissions returned | No formal review decision was available in the inspected PR review surface. |
| Branch decision documents | Existing exact-read owner intake and digest-envelope owner decision request are present | Requests and requirements are recorded; their existence is not an owner response or approval. |
| PR #102 state | Open / Draft / Unmerged; HEAD `01b450ab692f7d33db4671bc9257195841883b83` | The review branch remains unmerged and in Draft state. |

These are bounded findings from the inspected repository branch and PR surfaces. They do not establish that no private or off-repository communication exists. No external owner contact is claimed or implied.

## 3. Dependency register

| Gate | Accountable owner | Required authoritative output | Current status |
|---|---|---|---|
| TR-READ / G-06 | M2.9.3 owner role | Approved exact-read capability and signature; exact identity and immutable return representation; binding resolution; same-RO-UoW enlistment; distinct absence/error outcomes; adapter evidence | **OPEN — role identified; owner contract and evidence not received/located** |
| TR-DIGEST | Not identified in reviewed repository evidence | Attributable owner/approver; normative profile identity; version mapping; exact envelope bytes and SHA-256 input; PR01-D disposition; historical compatibility; persistence/approval boundary | **OPEN — owner attribution and decision missing** |

These gates are independent. Closing TR-READ does not approve the digest algorithm. Closing TR-DIGEST does not prove durable immutable TaskRevision storage or exact same-snapshot reads.

## 4. Response acceptance rules

A response is not accepted merely because it appears in a comment, repeats an existing semantic rule, or proposes a plausible design. Intake must capture the attributable author/role, exact source revision, decision scope, and explicit approval status.

### 4.1 Exact-read response

Accept for contract review only if the response:

- is attributable to the M2.9.3 accountable owner role or an explicitly authorized delegate;
- identifies an owner-authored approved contract revision or supplies the complete decision in a new revision;
- defines the concrete read-only Protocol/interface and exact signature, requested identity, and immutable returned representation;
- defines how binding facts are resolved from existing authoritative contracts;
- demonstrates that the reader is enlisted in the same RO-UoW connection and stable snapshot;
- distinguishes complete-snapshot absence from invalid/mismatched references, unsupported versions, incomplete reads, and unavailable/invalidated snapshots;
- supplies adapter-level evidence for exact lookup, no newer/current revision substitution, and same-snapshot behavior;
- preserves the existing no-write verifier boundary.

### 4.2 Digest-envelope response

Accept for byte-level contract review only if the response:

- identifies the accountable owner and any required co-approver with decision authority;
- specifies the normative TaskRevision digest profile and version mapping, including the relationship (if any) among Task Protocol schema version, `rfc8785/1`, persisted composite `schema_version`, and digest-profile version;
- gives the exact envelope fields, serialization, encoding, framing, domain separation, byte sequence hashed, SHA-256 output representation, and deterministic rules;
- states whether PR01-D's current JCS payload digest remains a distinct payload digest or how a separate version-bound TaskRevision digest is defined;
- preserves historical digest meaning and defines legacy identification/verification and any separately authorized migration boundary;
- keeps Task, Policy, Evidence, Result, and Audit Event digest domains distinct;
- states the exact persistence authority and approval boundary; it must not imply that PR01-D already persists immutable TaskRevision records.

## 5. Stop conditions and dependency ordering

Until both decisions are accepted:

1. Do not invent the exact-read Protocol name/signature or error taxonomy beyond the already approved semantic requirements.
2. Do not invent a digest profile, version alias, envelope formula, prefix, separator, framing, hash input, or migration.
3. Do not implement or modify TaskRevision schema, migration, repository, adapter, Ports, UoW, TaskStore, EventStore, or runtime.
4. Do not generate or bless new golden vectors as normative for an unapproved digest profile.
5. Do not treat PR comments, commit authorship, or adjacent ownership as proof of approval authority.

Once both owner decisions are received, review them independently first, reconcile their metadata boundary second, and only then prepare a separately authorized implementation plan. Any implementation authorization must be explicit and must not be inferred from these design records.

## 6. Current gate matrix

| Criterion | Status |
|---|---|
| Exact-read semantic rule | CLOSED as a semantic requirement |
| M2.9.3 accountable role | IDENTIFIED |
| Exact-read owner-authored signature | OPEN |
| Exact-read adapter / same-snapshot proof | OPEN |
| Digest-envelope accountable role | NOT IDENTIFIED |
| Digest-envelope normative byte contract | OPEN |
| Digest version mapping and historical compatibility | OPEN |
| Combined TaskRevision implementation readiness | **NOT READY / BLOCKED** |

## 7. Explicit non-authorization

This document records readiness and dependencies only. It does not authorize code/schema/migration/API/Ports/repository/adapter/UoW changes, tests or CI, Executor activation, process execution, credential issuance, PR merge/closure, Draft-state change, or branch deletion.

`execution_enabled=false` remains in force. All Executors and the Production Credential Issuer remain disabled.