# WP01 PR01 — C05-F02 Digest Uniqueness and Revision Semantics Decision

- Status: **PROJECT-OWNER RECOMMENDED SEMANTICS ADOPTED — TECHNICAL-OWNER CLAUSE APPROVAL AND INDEPENDENT REVIEW PENDING**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Decision authority: Project Owner, under the standing instruction to proceed with recommended values
- Assigned technical decision holders: M2.9.2 Schema/Migration and M2.9.3 Task aggregate roles (`bjw`, per project-owner role allocation)
- Independent reviewer: **NOT APPOINTED**
- Schema / implementation changes: **NOT AUTHORIZED**

## 1. Decision and authority boundary

The project owner adopts the recommended disposition in this record as the project-level design position. This is not represented as a personal approval or authored decision by `bjw`. Technical-owner clause approval and independent review remain open.

The decision resolves whether the existing M2.9.2 constraint `UNIQUE(task_id, task_digest)` is consistent with a content-and-contract digest that excludes `task_id` and `request_revision`.

## 2. Adopted recommended disposition

**Retain `UNIQUE(task_id, task_digest)` and treat identical content under the same complete contract version as an idempotent duplicate of the existing TaskRevision, not as a new revision.**

This is a content-based revision model:

- A new canonical payload under the same contract produces a new digest and may create the next immutable revision.
- The same canonical payload under the same Task Protocol schema, canonicalization profile, and TaskRevision digest profile produces the same digest and resolves to the already persisted revision for that task.
- A duplicate does not allocate a new `request_revision`, change `current_revision`, update the existing immutable row, or create a second TaskRevision row.
- A changed contract/profile is part of the digest envelope and composite ContractVersion; the same payload under a different approved contract therefore has a different digest and is not silently treated as the same contract revision.
- The unique constraint remains scoped to one `task_id`; identical content in different tasks is not made globally unique.

## 3. Required duplicate verification

A matching `(task_id, task_digest)` row is a duplicate only if the authoritative persisted facts agree with the incoming candidate:

1. exact `task_id`;
2. exact `task_digest`;
3. exact canonical payload UTF-8 bytes;
4. exact persisted composite ContractVersion;
5. the resolved Task Protocol schema, canonicalization profile, and digest profile identifiers agree with the digest envelope.

If the digest matches but any digest input or persisted contract fact differs, the system must fail closed as an integrity contradiction. It must not classify the case as an ordinary duplicate or overwrite either record. This protects against corruption, inconsistent version mapping, and the theoretical possibility of a digest collision.

The exact error identifier must be selected from the authoritative taxonomy by the responsible owner; this decision does not invent a new code.

## 4. Revision and conflict behavior

| Incoming condition | Recommended disposition |
|---|---|
| Same task, same payload bytes, same complete ContractVersion, same digest | Return/reference existing immutable revision as duplicate; no new revision |
| Same task, changed canonical payload, same complete ContractVersion, different digest | Create next immutable revision, subject to other domain invariants |
| Same task, same payload, different approved ContractVersion and therefore different digest | Treat as a distinct contract-bound revision; create next revision subject to owner-approved compatibility rules |
| Same task and digest but payload or ContractVersion differs | Fail closed as integrity contradiction; preserve both facts; no overwrite |
| Same task and request revision identity already exists with a different digest | Reject as revision identity conflict; never replace the existing row |
| Different task, same content and digest | Allowed; uniqueness is task-scoped |

The same-content duplicate rule is independent of Native Messaging `request_id` replay detection and any separate idempotency-key scope. A content duplicate must not be used as proof of authorization, policy approval, or execution eligibility.

## 5. Source alignment

- M2.9.2 §4.3 already defines `UNIQUE(task_id, task_digest)`, immutable TaskRevision rows, and the rule that new content creates a new revision.
- M2.9.3 §4.3 says new request content creates a new revision or is identified as a duplicate according to idempotency rules.
- C-01 candidate defines the digest as content-and-contract identity and excludes `task_id` and `request_revision`.
- C-03 candidate correctly identifies that the unique constraint forbids two revision ordinals for the same task with the same digest and requests owner confirmation.

The adopted recommendation interprets the existing uniqueness constraint as the persistence enforcement of the M2.9.3 duplicate-content branch. It does not amend the authoritative M2.9.2 or M2.9.3 documents.

## 6. Required technical-owner clause decisions

The assigned technical decision holders must explicitly review:

| Decision | Required confirmation |
|---|---|
| F02-A | Retain `UNIQUE(task_id, task_digest)` |
| F02-B | Identical payload plus identical complete ContractVersion is a duplicate, not a new revision |
| F02-C | Duplicate resolution returns/references the existing immutable revision and does not mutate it or allocate a new revision |
| F02-D | Matching digest with differing payload/version facts is an integrity contradiction and fails closed |
| F02-E | Contract/profile change remains digest-significant and may produce a distinct revision |

The owners may approve, reject, or request revision. No owner response is fabricated by this record.

## 7. Gate disposition

| Gate | Status |
|---|---|
| Project-owner recommended semantics | ADOPTED |
| C05-F02 project-owner design position | RESOLVED AT PROJECT-OWNER LEVEL |
| M2.9.2 technical-owner approval | PENDING |
| M2.9.3 technical-owner approval | PENDING |
| Independent review | NOT PERFORMED |
| C-03 candidate revision | REQUIRED after technical-owner disposition |
| Schema / runtime implementation | NOT AUTHORIZED |

## 8. Explicit non-authorization

This record does not claim that `bjw` personally approved or authored the decision. It does not amend authoritative baseline documents, change DDL or constraints, authorize migrations, implement duplicate handling, add error identifiers, generate golden vectors, run tests/CI as acceptance, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 9. Superseding F02 technical closure — 2026-12-16

The authoritative, complete decision is `docs/WP01-PR01-C05-F02-TASKREVISION-DUPLICATE-AND-ATOMIC-REVISION-WRITE-CLOSURE.md`.

**F02 CLOSED — DESIGN.** Retain `UNIQUE(task_id, task_digest)`. A duplicate requires exact agreement of task ID, digest, canonical payload UTF-8 bytes, opaque ContractVersion selector, resolved three-part descriptor and envelope/digest profile. A matching digest with any differing fact is an integrity failure, never duplicate success.

Duplicate classification occurs inside the business UoW after `BEGIN IMMEDIATE` and before any revision/event/projection write. Exact duplicate is a successful no-op that returns the existing immutable revision and creates no new revision, event, projection or TaskConflict row. New content or a different registered contract allocates the next revision atomically. Unrelated SQLite constraint errors are never swallowed as duplicate success.

The historical role approval, independent review and separate authorization gates in §§6–8 are superseded by the single-developer workflow. Runtime implementation and exact SQLite concurrency/rollback tests remain required engineering evidence.
