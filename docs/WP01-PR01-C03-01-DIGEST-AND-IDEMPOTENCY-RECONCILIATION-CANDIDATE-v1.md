# WP01 PR01 — C03-01 Digest and F02 Idempotency Reconciliation Candidate v1

- Date: 2026-12-15
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **SUPERSEDED HISTORICAL CANDIDATE — NOT ADOPTED; DO NOT USE AS THE ACTIVE RECOMMENDATION**
- Superseded by: `docs/WP01-PR01-C03-01-F02-DUPLICATE-LOOKUP-AND-REVISION-BOUND-DIGEST-CANDIDATE-v2.md`
- Scope: Resolve the conflict between the unadopted Digest Envelope Candidate v1 and the project-owner-adopted F02 duplicate semantics.
- Controlling records: project-owner technical decision adoption record; C-06 current-contract alignment delta; Digest Envelope Candidate v1; C-03 TaskRevision schema alignment delta.
- This document changes no controlling decision, DDL, migration, runtime code, test expectation, or schema fingerprint.

## Supersession notice (2026-12-15)

The recommendation in this v1 document to remove `request_revision` from the digest envelope is withdrawn as the active recommendation. The active candidate is now v2, which preserves a revision-bound digest candidate and resolves F02 through an exact pre-allocation lookup by `(task_id, complete ContractVersion, exact canonical payload bytes)` inside the existing `BEGIN IMMEDIATE` Write UoW. This v1 remains only as historical design discussion; it is not adopted and must not be used as the current recommendation.

## 1. Executive decision requested

The current digest candidate includes `request_revision` in the TaskRevision digest input. F02 requires identical canonical payload under the same complete ContractVersion to resolve to the existing immutable revision without allocating a new revision.

Those rules conflict if the digest is expected to be the duplicate identity: a digest containing a newly allocated revision necessarily differs when the same content is submitted again with a later proposed revision.

**Recommended candidate direction: remove `request_revision` from the TaskRevision digest envelope.**

Define `task_digest` as a version-bound content identity over:
- the complete ContractVersion selector;
- the canonical TaskId;
- the exact JCS canonical payload bytes.

Keep `request_revision` in the immutable row primary key and exact-read identity, but not in the content digest.

This preserves the adopted requirement that TaskRevision has a distinct, version-bound digest and binds Task Protocol schema plus canonicalization profile/version. It also makes the adopted F02 idempotency rule naturally compatible with the existing per-task `UNIQUE(task_id, task_digest)` constraint.

This is a proposal, not an adopted amendment to DIG-04–DIG-06. The current Digest Envelope Candidate v1 remains unadopted and must not be treated as normative.

## 2. Controlling invariants

The following are treated as already adopted and are not reopened here:

1. PR01-D payload digest remains exactly SHA-256(JCS canonical payload bytes), identifier `rfc8785/1`; this proposal does not redefine it.
2. TaskRevision `task_digest` is a separate digest and must be version-bound.
3. The complete candidate ContractVersion remains:
   `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`.
4. ContractVersion matching is complete, case-sensitive and registry-resolved; unknown, partial, ambiguous or unsupported values fail closed.
5. Same TaskId + same complete ContractVersion + same canonical payload is an idempotent duplicate: return the existing immutable revision; allocate no new revision; do not advance the current-revision pointer.
6. Changed payload or a different approved complete ContractVersion may create a new revision.
7. A digest match accompanied by contradictory payload bytes or contract facts is an integrity contradiction, not an ordinary duplicate.
8. The uniqueness scope remains per TaskId, not global.
9. No separate digest-profile column is introduced by this candidate.

## 3. Candidate digest semantics

### 3.1 Digest meaning

Candidate v2 would define:

`task_digest = lowercase_hex(SHA-256(envelope))`

where the envelope binds:
- a new, explicitly versioned domain-separation value for this revised profile;
- the complete ContractVersion UTF-8 bytes;
- the canonical TaskId UTF-8 bytes;
- the exact JCS canonical payload bytes.

**The envelope MUST NOT include `request_revision`.**

The domain-separation value and byte framing must be specified afresh as a complete DIG-04/DIG-05 contract. The v1 prefix, field order, golden vector and digest output MUST NOT be reused or silently relabeled as v2.

The profile identifier may remain `clea-task-revision-jcs-sha256-v1` only if the owner explicitly decides that the identifier denotes this first adopted profile and that the unadopted candidate's revision-bound formula never became a released contract. Otherwise a new profile identifier is required. This identifier question is intentionally left OPEN; no selector change is authorized here.

### 3.2 Why this matches F02

For the same TaskId, ContractVersion and canonical payload, the digest input is identical regardless of the proposed next revision. Therefore the digest is stable across duplicate submissions.

For a changed payload, the payload bytes change and so does the digest, barring a cryptographic collision.

For a different complete ContractVersion, the version bytes change and so does the digest, barring a cryptographic collision.

For a different TaskId, the TaskId bytes change. The database uniqueness constraint remains scoped to TaskId, and the digest itself remains domain-separated by TaskId.

## 4. Candidate write-path protocol

The following is a proposed transaction-level algorithm. It does not prescribe a new Port, Repository, UoW API or error identifier.

1. Validate the complete ContractVersion using the authoritative exact registry. Reject unsupported or ambiguous selectors.
2. Obtain the exact canonical TaskId representation and exact JCS canonical payload bytes from their owning contracts.
3. Compute the candidate content-bound TaskRevision digest **before** allocating a revision.
4. Within the active write transaction, look for an existing TaskRevision for the same TaskId and digest.
5. If a row is found, compare its complete ContractVersion and canonical payload bytes with the incoming facts:
   - exact agreement: return that existing immutable revision as the F02 duplicate; do not allocate a revision, insert/update a TaskRevision, or advance current revision;
   - any disagreement: fail closed as an integrity contradiction; do not return a duplicate.
6. If no row is found, allocate the next revision and insert the immutable TaskRevision with the precomputed digest.
7. Advance the task current-revision pointer in the same transaction under the existing atomic lifecycle contract.
8. Commit atomically.

### 4.1 Concurrency requirement

The duplicate lookup and subsequent revision allocation/insert must be protected against concurrent writers for the same TaskId.

The active write UoW must provide a serialization/locking guarantee that prevents two writers from both observing no duplicate and independently inserting the same content as separate revisions.

SQLite's single-writer behavior may be sufficient only if the actual transaction mode and UoW lifecycle acquire the write reservation before the duplicate lookup and retain it through commit. This candidate does **not** assume that property is already guaranteed.

Before adoption, the write-UoW contract must prove one of the following:
- a write reservation/serialization boundary is acquired before the duplicate lookup and held through commit; or
- an equivalent database-enforced uniqueness mechanism prevents duplicate insertion and the conflict path re-reads and verifies the existing row within a valid transaction.

If neither can be demonstrated, the write-path contract remains blocked. Do not paper over the race with an application-only check.

## 5. Role of UNIQUE(task_id, task_digest)

Under this candidate, the existing per-task unique constraint has direct semantic value:

- it prevents a second row for the same TaskId and content-bound digest;
- it provides a database backstop for duplicate submissions that race or bypass an application pre-check;
- on a uniqueness conflict, the caller must resolve the existing row and compare ContractVersion and exact payload bytes before classifying the result as a duplicate;
- a matching digest with contradictory facts is an integrity contradiction.

The unique constraint is not a substitute for the F02 return-existing-revision behavior. The application command still needs a defined conflict-resolution path.

The constraint does not prove collision impossibility. Exact fact comparison remains mandatory whenever a digest match is used to classify a duplicate.

## 6. Exact payload equality and SQLite TEXT

The duplicate predicate is based on exact canonical payload bytes, not semantic JSON equivalence.

The stored `canonical_payload_json` TEXT can participate only if the approved F05 adapter contract establishes:
- strict UTF-8 decoding at the persistence boundary;
- no normalization, parse/reserialize, formatting, trimming, newline conversion, BOM changes or lossy substitution;
- strict UTF-8 re-encoding of the returned text equals the original canonical payload bytes;
- the same invariant holds for the relevant same-connection and close/reopen read paths.

A SQL comparison using explicit BINARY collation may be a candidate implementation detail, but it is not by itself proof of original UTF-8 byte identity. The authoritative comparison must be defined at the adapter boundary using the F05 byte-round-trip invariant.

Do not add a persisted duplicate-key column or a new digest-profile column under this proposal.

## 7. Alternative A — retain revision-bound digest and pre-allocation exact duplicate scan

The alternative is to retain the current Digest Envelope Candidate v1, including `request_revision`, and detect duplicates before allocating a revision by comparing:

`(task_id, complete ContractVersion, exact canonical_payload_bytes)`

This can satisfy F02 in principle because a duplicate is returned before a new revision value is assigned.

However, it introduces additional unresolved requirements:
- a deterministic exact duplicate scan over prior revisions;
- same-transaction writer serialization before the scan;
- exact TEXT-to-UTF-8 byte equality under F05;
- a defined access path and performance bound as a task accumulates revisions;
- uniqueness-conflict handling for concurrent requests;
- clarification that `UNIQUE(task_id, task_digest)` now detects only same-digest collisions/contradictions, not ordinary same-content duplicates.

The existing composite primary key begins with `task_id`, so a scan restricted by TaskId is structurally possible without adding a new persisted field. Whether this is acceptable at scale must be established from an authoritative revision-count bound or measured query plan; neither is asserted here.

This alternative preserves the v1 envelope bytes but makes duplicate detection a separate payload scan. It is less direct than a content-bound digest and leaves more operational complexity in the write path.

## 8. Comparison and recommendation

| Criterion | Candidate v2: content-bound digest | Alternative A: revision-bound digest + pre-allocation scan |
|---|---|---|
| F02 duplicate identity | Directly represented by stable digest | Separate exact tuple scan |
| Revision allocation | Only after digest lookup | Only after full prior-revision scan |
| Existing UNIQUE(task_id, task_digest) | Direct duplicate/race backstop | Does not detect same-content duplicates across revisions |
| Concurrent writers | Still requires serialized write transaction / conflict resolution | Requires serialized write transaction / conflict resolution |
| Payload byte equality | Required for conflict verification | Required for every duplicate scan |
| Existing v1 candidate bytes | Requires a new envelope candidate and vector | Preserves v1 candidate |
| Query growth with revision history | Digest lookup can use unique index | Scan cost grows with revisions absent another approved index |

**Recommendation:** advance Candidate v2 for explicit owner decision, subject to completion of the exact byte envelope, profile identifier decision, and proof of the write-UoW concurrency boundary. Do not adopt Alternative A merely to preserve an unadopted candidate formula.

## 9. Required decisions before C03-01 can close

- [ ] Confirm that TaskRevision digest denotes content identity bound to TaskId and complete ContractVersion, not revision identity.
- [ ] Approve removal of `request_revision` from the digest envelope.
- [ ] Define a new complete domain-separated byte formula and golden vector; do not reuse the v1 vector.
- [ ] Decide whether the existing profile identifier remains valid or a new digest profile identifier is required.
- [ ] Confirm that `UNIQUE(task_id, task_digest)` remains the normative duplicate/race backstop.
- [ ] Specify the duplicate conflict-resolution path using existing authoritative error taxonomy only.
- [ ] Prove the write UoW acquires serialization before duplicate lookup and holds it through commit, or specify an equivalent database-enforced strategy.
- [ ] Confirm F05 exact canonical payload byte comparison at the TaskRevision adapter boundary.
- [ ] Reconcile the controlling owner adoption record, C-06, Digest Candidate, and C-03 schema delta after explicit adoption/rejection.

Until these decisions are recorded by the project owner in the controlling adoption record, C03-01 remains OPEN.

## 10. Non-authorization and gate status

- This document is proposal-only and does not amend any adopted decision.
- Digest Envelope Candidate v1 remains unadopted.
- No digest formula or profile identifier is adopted by this document.
- No DDL, migration, schema fingerprint, runtime code, Port, Repository, UoW, test expectation, or CI acceptance criterion is changed.
- No historical data import or legacy compatibility path is introduced; the active design remains fresh-only.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`.
- All Executors remain disabled.
- Production Credential Issuer remains disabled.
- No implementation, migration, production credential issuance, or process execution is authorized.
