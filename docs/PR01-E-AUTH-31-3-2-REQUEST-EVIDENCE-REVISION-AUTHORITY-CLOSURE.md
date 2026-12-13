# PR01-E AUTH-31.3.2 — Request Evidence Revision Authority Closure

- Workstream: WP01 / PR01-E
- Status: task-revision authority semantics closed; Evidence source/association admission and repository read contract remain BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.1; AUTH-28.1; AUTH-30.4; AUTH-30.6
- Scope: EvidenceType `request`, limited to task-revision-scoped semantic authority
- Change class: documentation-only authority reconciliation
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and bounded conclusion

AUTH-31.3.2 re-examines the existing Host task-revision contracts and determines which facts are authoritative for a task-revision-scoped Request Evidence use case, and which remaining gaps prevent Request Evidence registration or verification.

**Disposition:**

1. The semantic identity of an immutable task revision is closed as `(task_id, request_revision)`.
2. The exact revision's Host-computed `task_digest` and canonical payload are authoritative task-domain facts under the existing Task contract; a caller-provided digest or request label is not.
3. Host-authored `task.schema_validated` and `task.validation_failed` facts are revision-scoped through their event association fields. They remain Task-domain validation facts, not Evidence verification outcomes.
4. The current physical Task Revision schema defines immutable storage and a composite primary key, but this review does not establish a production repository read API, retention/tombstone behavior, or an Evidence-facing lookup capability.
5. **All Request Evidence source pairs remain rejected and no Request Evidence physical association is admitted.** Semantic authority does not create Evidence producer permission, source admission, registration mapping, or manifest fields.
6. Request Evidence remains unverified and profile-blocked. No Profile ID, Check ID, Evidence format/version, ReasonCode, field, event, API, or runtime behavior is created.

This is a bounded authority closure, not a claim that Request Evidence is ready for registration, verification, or implementation.

## 2. Sources re-read on the PR #102 branch

The following branch documents were fetched and reconciled for this decision:

| Source | Relevant authority | Limit |
|---|---|---|
| `docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md` | §3.1–3.3 task/revision identity and digest semantics; §5 event catalog, including `task.received`, `task.schema_validated`, `task.validation_failed`, `task.revision_created` | Logical domain/event contract; not an Evidence source/association grant |
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | §4.1 and §4.3 `tasks` / `task_revisions` physical schema; composite identity, uniqueness, immutable revision rule | Target schema design; does not by itself prove a deployed database or a public read port |
| `docs/M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md` | §8–9 TaskRequestFactory, JCS canonicalization, Task Intake UoW, revision insertion, idempotency and receipt behavior | Intake/write path; not an Evidence read-side API |
| `docs/PR01-E-AUTH-28-1-REQUEST-EVIDENCE-VERIFICATION-APPROVAL-PACKET.md` | Request Evidence semantics, candidate predicates, source/association and outstanding gates | Candidate requirements; not source/association approval |
| `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | §5.1 request authority and unresolved lookup/retention/source/association gaps | Explicitly leaves repository lookup/API and Evidence admission unresolved |
| `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | §4.1 request semantic predicates and status boundaries | Predicates are candidates, not an executable profile |
| `docs/PR01-E-AUTH-31-1-EVIDENCE-PER-TYPE-CONTRACT-GAP-CLOSURE-PLAN.md` | §4.1 request closure order and prohibited inference | Planning contract; no new permission |

The current branch's AUTH-31.3.1 decision is also preserved: Evidence Record format/version must not be inferred from event schema versions, and unknown/unsupported historical Evidence representations remain unverified.

## 3. Authoritative task-revision identity and lifecycle

### 3.1 Exact semantic identity

For a task-revision-scoped use case, the authoritative identity is the exact pair:

`(task_id, request_revision)`

This is grounded in the M2.7.3 object model and M2.9.2 physical schema:

- `task_revisions` uses composite primary key `(task_id, request_revision)`;
- `request_revision` is constrained to a positive integer;
- `task_digest` is stored on the exact revision;
- `UNIQUE(task_id, task_digest)` prevents duplicate same-task revision content under the target schema;
- `tasks.current_revision` references the corresponding revision;
- the revision row stores canonical task payload and its task schema version.

A revision number alone is not globally unique. A task ID alone identifies the logical task, not a particular immutable content revision. A digest alone is not a substitute for the composite identity.

### 3.2 Immutable revision semantics

The M2.9.2 contract explicitly states that task revision rows are not updated or deleted; new content is inserted as a new revision. M2.7.3 likewise states that one task may have multiple immutable revisions and that a revision's content is not modified in place.

Consequences:

- a later revision does not rewrite an earlier revision;
- a new revision does not silently inherit an earlier revision's validation outcome;
- a validation fact for revision N cannot validate revision N+1;
- a task-level current-revision pointer is not a substitute for resolving the exact requested historical revision;
- a caller cannot choose the authoritative revision by supplying a revision label or digest.

### 3.3 Digest and canonical payload

M2.10.9 specifies TaskRequestFactory canonicalization through the WP01 Canonicalizer using RFC 8785/JCS and produces an immutable TaskRequest and TaskDigest. M2.9.2 stores `task_digest` and `canonical_payload_json` on each task revision.

For Request Evidence purposes:

- the authoritative digest is the Host-recorded `task_revisions.task_digest` for the exact `(task_id, request_revision)`;
- the canonical payload is the task-domain stored representation, not an Evidence body;
- digest equality against that authoritative row is a metadata/reference consistency fact;
- it is not proof of byte-level verification of separately retained request bytes;
- no Evidence digest field is inferred to be equal to `task_digest`, `content_digest`, or any other digest family.

The exact canonicalization/digest version framing for a Request Evidence predicate remains subject to the owning task/digest contract and is not expanded by this document.

## 4. Host-authored revision and validation facts

M2.7.3's event catalog defines the following task-domain facts:

| Event | Required association | Payload facts | Domain meaning |
|---|---|---|---|
| `task.received` | `task_id`, `request_revision` | `request_id`, `task_digest`, `source_type` | Host received/registered the exact task revision |
| `task.schema_validated` | `task_id`, `request_revision` | `schema_version`, `validation_summary` | Host completed Schema validation for that revision |
| `task.validation_failed` | `task_id` if safely allocated, `request_revision` | `reason_code`, redacted `field_path` | Host recorded a validation failure for that input/revision |
| `task.revision_created` | `task_id`, `request_revision` | `previous_revision`, `new_digest` | Host accepted an explicit new immutable revision |

The event association is part of the event envelope/association contract. A verifier must not bind a validation event to a revision using payload similarity, timestamps, request labels, or the task's current-revision pointer.

### 4.1 Validation outcome is not Evidence status

The catalog's event outcome labels and Task validation semantics must not be copied into Evidence verification status:

- `task.schema_validated` records that the Host task validator accepted the exact revision under the event's schema contract.
- `task.validation_failed` records that the Host task validator rejected the exact input/revision under its contract.
- Neither event alone establishes that a Request Evidence object was admitted, registered, associated, or verified.
- A Task validation failure is not automatically an Evidence `failed` result. AUTH-30.6 requires a later approved Evidence predicate to define whether an authoritative contradiction is a definitive Evidence failure.
- A successful validation fact for another revision or unsupported schema version cannot substitute.
- Missing, unavailable, ambiguous, unsupported or conflicting validation authority remains `unverified`, not a definitive Evidence failure.

### 4.2 Schema version boundary

The `schema_version` on `task.schema_validated` and the Task Revision's schema version identify Task Protocol/schema interpretation. They are not Evidence Record format versions, Evidence profile versions, or Evidence Check versions.

This preserves AUTH-31.2.1 A31.2.1-05 and AUTH-31.3.1. No Evidence version is inferred from any Task or Event version.

## 5. Source and association admission remain closed

The Task domain has source labels and Task Revision storage semantics. Those do not grant the same labels to the Evidence domain.

M2.9.2's Task Revision `source_type` values are:

- `extension_request`;
- `host_import`;
- `legacy_migration`.

The Evidence source_type vocabulary is a separate contract (including `native_host`, `firefox_extension`, `user_interaction`, `executor_observation`, `imported`, `mock`, and `chatgpt_dom`). No implicit mapping exists between Task Revision source_type and Evidence source_type.

The current Evidence admission decision remains:

- every Request Evidence source pair is rejected;
- no Request Evidence registration event mapping is admitted;
- no physical Request Evidence association tuple is admitted;
- no `task_id + request_revision` Evidence manifest field or tuple is created;
- the semantic identity pair is usable only to describe the task-domain record in this design analysis, not to authorize an Evidence association.

The only currently admitted Evidence source/association use case remains the separate narrow Launch case already recorded by AUTH-31.2.

## 6. Lookup, retention and conflict gaps

The reviewed contracts establish the intended physical composite key and immutable row lifecycle, but they do not provide a complete Request Evidence read-side integration contract.

| Concern | Existing evidence | Disposition |
|---|---|---|
| Revision identity | `(task_id, request_revision)` composite key | SEMANTICALLY CLOSED |
| Revision immutability | Task Revision UPDATE/DELETE prohibited; new revision inserted | DESIGN CONTRACT CLOSED; deployed enforcement not asserted |
| Digest source | Host-computed TaskDigest stored on exact revision | SEMANTICALLY CLOSED |
| Canonical payload | Stored on exact revision; produced through JCS TaskRequestFactory path | SEMANTICALLY CLOSED at design level |
| Exact read API / repository Port | No Request Evidence read-side lookup signature or approved Evidence-facing read capability identified | OPEN / BLOCKED |
| Unique read behavior | Composite PK gives target-schema uniqueness; adapter-level same-snapshot proof is not supplied here | DESIGN KEY CLOSED; READ-SIDE PROOF OPEN |
| Missing/deleted revision | No complete Request-specific tombstone/deletion/read disposition contract identified beyond conservative unverified handling | OPEN; missing/unavailable remains unverified |
| Retention/cleanup | No Request-specific retention/tombstone lifecycle authority identified | OPEN / BLOCKED |
| Conflicting immutable records | Existing contracts prohibit overwriting immutable revisions; no last-write-wins resolution | SEMANTICALLY CLOSED; conflicting/corrupt reads remain unverified |
| Validation fact lookup | Event associations identify task/revision, but no dedicated Evidence-facing read API/complete read-set contract is established | OPEN / BLOCKED |
| Stable snapshot integration | AUTH-31.2.7 read-only UoW semantics exist, but Request-specific reader enlistment/runtime proof is absent | OPEN / BLOCKED |

A future implementation must not add a second SQLite connection, out-of-band query, cache, or current-state fallback to resolve these gaps. Any read-side integration must follow the approved single ReadOnlyUnitOfWork/stable-snapshot contract and be separately evidenced.

## 7. Request semantic predicates — disposition only

The existing AUTH-30.6 candidate semantics remain unchanged:

| Candidate | Authoritative input | Current disposition |
|---|---|---|
| RQ-SEM-1 — revision identity resolution | Exact Host Task Revision at `(task_id, request_revision)` | Semantic authority identified; not executable until Evidence source/association and read contract are approved |
| RQ-SEM-2 — validation-fact binding | Host-authored validation event for the same exact revision and approved Task schema version | Semantic authority identified; no Evidence status mapping or Evidence check approval |
| RQ-SEM-3 — revision digest metadata consistency | Host-recorded TaskDigest on that exact immutable revision | Reference-consistency candidate only; no byte-level claim and no definitive Evidence failure predicate approved |

No predicate is assigned an ID/version or marked executable. The matrix is not a Profile, and no overall Request Evidence completion condition is approved.

## 8. Required future closure evidence

Before Request Evidence source admission or profile allocation can be reconsidered, the owning parties must provide:

1. An explicit Evidence Record owner decision identifying whether a task-revision-scoped Request Evidence producer/use case is permitted.
2. An explicit source/producer contract and exact permitted Evidence source_type, if any.
3. An explicit decision on whether any physical Evidence association is necessary; if so, the exact already-supported representation or a separately reviewed schema change.
4. A named authoritative Task Revision read capability with exact lookup key, missing/deleted behavior, conflict behavior and retention/tombstone semantics.
5. A named validation-event read capability resolving the exact `task_id + request_revision` facts under the same read-only UoW/snapshot as the Task Revision.
6. Exact task digest/canonicalization version and representation authority for any proposed comparison.
7. Deterministic positive, negative and boundary fixture specifications for every separately approved source/association combination.
8. A separate approval of per-type predicates, completion semantics, append-only verification facts and status projection behavior.
9. Only after all applicable gates close, a separate Profile/Check identifier and version allocation decision.

No owner declaration, implementation evidence, or source permission is fabricated by this document.

## 9. Explicit non-authorization

This document does not:

- admit any Request Evidence source_type or producer;
- authorize a Request Evidence registration or Evidence manifest association;
- add `request_revision` to Evidence metadata or the Evidence physical schema;
- create a repository method, Port, API, SQL query, event, event payload, field, enum, ReasonCode, profile, check, or version;
- reinterpret `task.schema_validated` as Evidence `verified`, or `task.validation_failed` as Evidence `failed`;
- treat Task Revision source_type as Evidence source_type;
- authorize request body retention, import, DOM capture, screenshot/transcript ingestion, or content hashing;
- authorize historical data migration, verification implementation, tests, runtime writes, Executor activation, or PR merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 10. Gate result

- Request task-revision identity `(task_id, request_revision)`: **SEMANTIC AUTHORITY CLOSED**.
- Task Revision immutability and exact-revision digest semantics: **DESIGN CONTRACT CLOSED**.
- Host validation facts bound to exact task revision: **DOMAIN EVENT SEMANTICS CLOSED**.
- Request Evidence source/producer admission: **BLOCKED — ALL CURRENT PAIRS REJECTED**.
- Request Evidence physical association: **BLOCKED — NONE ADMITTED**.
- Evidence-facing read API, retention/tombstone and same-snapshot reader proof: **OPEN / BLOCKED**.
- Request Evidence Profile/Check IDs and versions: **NONE ALLOCATED**.
- Request Evidence verification implementation: **BLOCKED**.

The next dependency is the owner-backed Request Evidence source/producer and association decision, followed by a concrete read-side contract. This work must not be skipped by treating semantic task-revision authority as Evidence registration permission.

---

Documentation-only authority reconciliation. No implementation or merge authorization is granted.
