# PR01-E AUTH-28.1 — EvidenceType request Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28-01 through A28-08 approved; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- Scope: EvidenceType `request` only
- Implementation: not authorized
- Safety: `execution_enabled=false`; all executors remain disabled

## 1. Purpose and decision boundary

This packet turns the approved AUTH-27 governance direction into a reviewable proposal for the existing EvidenceType `request`. It asks the owner to decide what a request Evidence verification result is allowed to mean, which authoritative inputs may be used, and what remains unverified.

This packet does not approve or create a profile identifier, schema, field, enum, ReasonCode, event payload, source allowlist, association permission, storage mechanism or runtime behavior. Until the owner approves the decisions below and the remaining contract details are separately closed, all proposed checks are design-only and must not affect a live status.

## 2. Binding authority

The following constraints are already approved and are not reopened here:

1. AUTH-24-06: no universal `evidence_v1`; verification requirements are per EvidenceType.
2. AUTH-24-10 and AUTH-24-11: metadata-only Evidence; `evidence.storage_ref=NULL`; `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`.
3. AUTH-24-12: each subsequently approved source/association combination requires positive, negative and boundary fixtures.
4. AUTH-25-01 through AUTH-25-07: unapproved source/association tuples fail closed; task/attempt/result associations follow their owning contracts; supplied references must resolve and satisfy same-task constraints; no inferred association propagation.
5. AUTH-26-01 through AUTH-26-08: status is a projection over append-only verification facts; initial status defaults to `unverified`; `verified` requires every check in an approved per-type profile to pass on authoritative inputs; `failed` requires definitive failure; `not_applicable` requires explicit per-type approval; re-verification is versioned and append-only; unavailable bytes cannot be described as byte-verified.
6. AUTH-27-01 through AUTH-27-08: independent per-type ownership; metadata-only completion is possible only if a later approved profile precisely defines that meaning; provenance is separate from verification status; no current `not_applicable` eligibility; profile names/versions follow requirements approval; fixture requirements apply; metadata-only storage boundary remains.

Source baseline in M2.7.3:
- A task may have multiple immutable `request_revision` values; a revision's content is not modified in place.
- Task receipt and schema validation are Host-produced facts tied to `task_id` and `request_revision`.
- The event catalog distinguishes `task.received`, `task.schema_validated`, `task.validation_failed`, and `task.revision_created`.
- The event catalog describes `task.received` with `request_id`, `task_digest` and `source_type`; `task.schema_validated` carries `schema_version` and `validation_summary`.
- The M2.7.3 task model binds authorization to a task revision and its digest. This does not make request Evidence itself an authorization fact.

These event names and payload descriptions are source context, not permission to modify or extend their contracts through AUTH-28.1.

## 3. Proposed meaning of request Evidence

**Recommendation:** define request Evidence as metadata describing or referencing a particular immutable request revision, with verification limited to explicitly approved checks over Host-authoritative request-revision records. Do not assume the Evidence object contains the request body.

This keeps three separate objects distinct:

1. **Request content/revision:** the immutable task revision governed by the task domain.
2. **Task receipt/validation facts:** Host-authored events and authoritative task records.
3. **Evidence registration:** metadata-only Evidence registration using the already fixed registration payload.

The request Evidence verification contract must state whether it verifies:
- the existence and binding of a request revision;
- a Host-computed digest relationship to that revision;
- a schema/protocol validation fact already recorded by the task domain; or
- some combination of the above.

It must not silently turn a reference check into proof that the original request bytes are retained or independently revalidated.

## 4. Candidate checks and authoritative inputs

The following checks are proposals, not active checks.

| Candidate check | Candidate predicate | Required authoritative input | Unavailable-input behavior |
|---|---|---|---|
| E28-RQ-01 Metadata shape | Evidence metadata conforms to the already approved Evidence manifest and registration contract | Host-parsed metadata and exact approved Evidence schema/version | Remain `unverified`; malformed input may be rejected at its owning boundary, but AUTH-28.1 does not invent a ReasonCode |
| E28-RQ-02 Revision reference | Referenced `task_id` and `request_revision` resolve to one immutable task revision | Authoritative task/revision repository | Missing or ambiguous revision: no verification; fail closed |
| E28-RQ-03 Task binding | Evidence's supplied task association, if any, matches the resolved revision's task | Owning Evidence association contract and authoritative task/revision record | Missing association semantics or unavailable record: no verification |
| E28-RQ-04 Digest relationship | Evidence digest matches the authoritative digest for the exact referenced request revision, using the exact already-approved digest semantics | Authoritative revision digest record; if this is claimed as byte-level verification, actual bytes available to Host and Host recomputation | A caller-provided digest alone is insufficient; no byte-verified claim without bytes |
| E28-RQ-05 Protocol/schema result linkage | A referenced Host validation fact exists for the same revision and uses an approved protocol/schema version | Authoritative `task.schema_validated` or `task.validation_failed` record and its owning contract | No validation fact or unsupported version: remain unverified; do not infer success |
| E28-RQ-06 Provenance observation | Record only the source context Host actually observed and whether the owning source contract permits it | Host-observed source context plus separately approved source-type contract | Source label/claim alone does not authenticate origin; provenance remains separate from verification status |

No candidate check is approved merely by being listed. The exact predicates, identifiers, versioning, input locations and failure semantics must be closed before a profile can be assigned.

## 5. Input authority and non-inference rules

### 5.1 Authoritative inputs

Potentially authoritative inputs, subject to the relevant owner contract, are:
- the Host's immutable task-revision record;
- the Host's recorded task digest for that exact revision;
- Host-authored task receipt and schema-validation events;
- the exact approved protocol/schema and canonicalization version applicable to that revision;
- Host-observed source context.

The following are not authoritative by themselves:
- caller-supplied `task_digest`, `request_id`, revision labels or source labels;
- a ChatGPT DOM rendering, screenshot, transcript or copied text claiming that a request was accepted or validated;
- an imported document's embedded origin or digest claim;
- a syntactically valid digest string;
- a successful schema validation fact from a different revision or unsupported schema version.

### 5.2 Prohibited inferences

A verified request Evidence result must not imply:
- policy approval or eligibility;
- user authorization or token issuance/consumption;
- permission to launch an Executor;
- that a request was executed;
- runtime success, result correctness or task completion;
- authenticity of an external author or origin unless a separate trust contract establishes it.

A schema-valid request is not necessarily policy-eligible, authorized, safe or executable.

## 6. Association boundary

M2.7.3 establishes immutable task revisions and Host task events, but AUTH-25 requires association semantics to come from the owning Evidence/event contract. Therefore this packet does not add a new task association tuple.

**Recommendation:** if request Evidence is intended to reference a task revision, require an explicit `task_id + request_revision` association in the future request Evidence contract and require both identifiers to resolve to the same immutable revision. Do not infer task identity from a digest, request label or revision number alone.

Open association questions:
- Is `task_id` required for every `request` Evidence item, or can a pre-task request observation exist without a task association?
- Is `request_revision` an explicit association field, or is it reachable only through an owning event/reference?
- Which existing `source_type` values, if any, are permitted for request Evidence? No allowlist is proposed here.
- Are any request Evidence uses outside task receipt/revision history in scope?

Until answered by an approved owning contract, all unapproved tuples remain rejected.

## 7. Candidate status semantics

These are proposed constraints consistent with AUTH-26, not an approved transition graph.

| Status | Request-specific candidate meaning |
|---|---|
| `unverified` | Default; required authoritative revision, validation fact, approved check/profile, or required input is absent or unavailable |
| `verified` | Only if a later owner-approved request profile explicitly defines a metadata/reference-only completion predicate and every required check passes on authoritative records; the status must be named as verification of those checks, not byte/content verification |
| `failed` | Only when an approved deterministic check proves a definitive mismatch or invalid condition; missing records, unavailable bytes and unknown schema versions are not automatically definitive failures |
| `not_applicable` | Not proposed or granted for request Evidence; requires a separate explicit owner decision in the per-type contract |

A metadata-only profile could potentially verify the integrity of the reference relationship between Evidence and a Host task-revision record. It cannot claim independent verification of request content bytes unless the bytes are actually available and recomputed by Host.

No status upgrade is allowed based solely on a caller-supplied digest or source label.

## 8. Candidate fixtures

The following fixture set is proposed. Expected status/event outcomes must be finalized only after the owner approves the predicates and owning event mappings.

| Fixture | Input condition | Purpose |
|---|---|---|
| RQ-P01 | Valid Evidence metadata referencing an existing immutable revision with matching authoritative task binding | Positive reference-integrity case |
| RQ-N01 | Referenced task revision does not exist | Negative reference-resolution case |
| RQ-N02 | Supplied task identifier conflicts with the resolved revision's task | Negative cross-task binding case |
| RQ-N03 | Evidence digest differs from the authoritative revision digest | Negative digest-relationship case |
| RQ-N04 | Caller supplies a plausible digest but no authoritative revision record exists | Reject caller-claim substitution |
| RQ-B01 | Digest exists but actual request bytes are unavailable | Boundary: no byte-level verified claim |
| RQ-B02 | Revision exists but no authoritative schema-validation event exists | Boundary: no inferred protocol validation |
| RQ-B03 | Schema-validation fact refers to a different revision | Boundary: revision mismatch |
| RQ-B04 | Schema version is unknown or no longer available | Boundary: unsupported/missing validation authority |
| RQ-B05 | Request source is DOM/imported/user-claimed and no approved source rule exists | Boundary: preserve provenance uncertainty |
| RQ-B06 | A new request revision supersedes an older one | Boundary: old revision remains immutable; no in-place rewrite or implicit transfer of verification |

A24-12 requires positive, negative and boundary coverage for every subsequently approved source/association combination. The fixture table above is a candidate baseline, not a claim that all possible combinations have been enumerated.

## 9. Owner decisions requested

Choose one value for each decision. Recommended values are proposals only.

### A28-01 — Request Evidence semantic scope
- A: Verify only Evidence metadata syntax.
- B (recommended): Verify the relationship to an immutable Host task revision and its authoritative digest/validation facts, but only for the exact checks later approved.
- C: Require independent request-content byte verification for every request Evidence item.

### A28-02 — Revision association
- A: Require explicit `task_id + request_revision` association for all request Evidence.
- B (recommended): Require this pair when request Evidence is task-revision-scoped; keep any pre-task/unbound use case out of scope until separately specified.
- C: Allow task/revision association to be inferred from digest or request labels.

### A28-03 — Digest semantics
- A: Treat a match to the authoritative stored task-revision digest as a metadata/reference check only; reserve byte-level verification for Host recomputation from actual bytes.
- B: Treat any matching digest string as digest verification.
- C: Require actual bytes for every `verified` request Evidence status, regardless of any reference-integrity checks.

### A28-04 — Schema/protocol validation linkage
- A: Require request Evidence verifier to independently parse and validate request content.
- B (recommended): Permit verification of a Host-authored validation fact for the exact revision and approved schema version; independent parsing is a separate check only if its inputs are authorized and available.
- C: Do not use task schema-validation facts in request Evidence verification.

### A28-05 — Provenance
- A: Keep provenance independent from request verification status; preserve Host-observed source facts and do not infer trust.
- B: Include provenance as a mandatory condition for every `verified` request status.
- C: Treat Host receipt as sufficient proof of original request authorship.

### A28-06 — `not_applicable`
- A: Prohibit `not_applicable` for request Evidence.
- B (recommended): Do not grant eligibility now; revisit only in a later explicit request-specific approval packet.
- C: Permit it when request content is unavailable.

### A28-07 — Profile assignment
- A: Assign a named profile/version in this packet.
- B (recommended): Approve semantic requirements first; assign profile/check identifiers and immutable versions only after predicates, inputs and fixtures are finalized.
- C: Reuse a WP07 Result profile or global `evidence_v1`.

### A28-08 — Fixture gate
- A: Require the fixture cases in §8, with expected outcomes and additional source/association combinations completed before profile approval.
- B: Defer fixtures to implementation.
- C: Accept only one happy-path fixture.

## 10. Recommended decision posture

Recommended: **A28-01 B, A28-02 B, A28-03 A, A28-04 B, A28-05 A, A28-06 B, A28-07 B, A28-08 A.**

Rationale:
- The immutable task revision is the strongest existing Host authority for request identity without inventing a new request-body store.
- Digest equality against an authoritative revision record is not the same as recomputing a digest from actual bytes.
- A Host-authored schema-validation event can be referenced without duplicating or silently redefining the task protocol validator.
- Provenance remains distinct from verification, consistent with AUTH-27.
- The packet does not widen source/association permissions or introduce new storage.

## 11. Remaining gates after these decisions

Even if all recommended choices are approved, the following remain unresolved and must not be inferred:
1. Exact existing Evidence manifest fields and the precise way a request Evidence item references a task revision.
2. Whether the owning Evidence contract permits the proposed task/revision association.
3. Exact protocol/schema version authority and canonicalization/digest framing for the request revision.
4. The authoritative repository lookup contract and behavior for missing, deleted, or unavailable revision records.
5. Exact deterministic check predicates, check IDs and versioning.
6. Exact status completion predicate and append-only verification-fact representation.
7. Event and ReasonCode mapping, using only already authorized catalog entries; any missing code needs separate approval.
8. Complete positive, negative and boundary fixtures for every approved source/association combination.

## 12. Implementation and safety gate

Documentation-only. No code, tests, enum, ReasonCode, payload, JSON Schema, manifest, Registry, SQLite DDL, migration, storage, verifier, export or runtime behavior is changed. No historical asset search is performed. No process is launched, no Executor is activated, and no production credential is issued or consumed.

PR #102 must remain Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a prerequisite to PR01-E implementation.


## 13. Owner approval record — 2026-12-11

The owner approved all recommended values for A28-01 through A28-08.

| Decision | Approved value | Recorded meaning |
|---|---|---|
| A28-01 | B | Request Evidence may verify its relationship to an immutable Host task revision and authoritative digest/validation facts, but only through exact checks approved later. |
| A28-02 | B | Require `task_id + request_revision` when task-revision-scoped; pre-task/unbound use remains out of scope until separately specified. |
| A28-03 | A | A match to the authoritative stored revision digest is a metadata/reference check only. Byte-level verification requires Host recomputation from actual bytes. |
| A28-04 | B | A Host-authored schema-validation fact for the exact revision and approved schema version may be referenced; independent parsing is separate and requires authorized, available inputs. |
| A28-05 | A | Provenance remains independent from request verification status; preserve Host-observed source facts without inferring trust. |
| A28-06 | B | No `not_applicable` eligibility is granted now; reconsider only through a later explicit request-specific approval. |
| A28-07 | B | Approve semantic requirements first; assign exact profile/check identifiers and immutable versions only after predicates, inputs and fixtures are finalized. |
| A28-08 | A | Require §8 fixture cases, expected outcomes, and additional source/association combinations before profile approval. |

### Approval scope and remaining gates

This approval accepts the recommended semantic direction only. It does not approve:
- an exact request Evidence profile name/version or check identifier/version;
- exact manifest fields or a new task/revision association field;
- any new source-type allowlist or association tuple;
- a complete status-transition graph or concrete append-only verification-event representation;
- new event payloads, ReasonCodes, schema, DDL, migration or runtime behavior.

The unresolved gates in §11 remain mandatory. In particular, the exact owning association contract, authoritative revision lookup contract, digest framing/version, schema-version authority, deterministic predicates, event/ReasonCode mapping and fixture expected outcomes must be resolved before any profile can be assigned.

No implementation, PR merge, PR readiness change, historical asset search, process launch, Executor activation, or production credential issuance/consumption is authorized.
