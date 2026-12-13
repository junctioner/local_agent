# PR01-E AUTH-31.4.3 — Policy Evaluation Read-Side and Historical Snapshot Availability Closure

- Workstream: WP01 / PR01-E
- Status: existing audit-ledger immutability and generic RO-UoW semantics reconciled; Policy Evaluation read capability and historical Catalog/Settings byte availability remain BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.4.1; AUTH-31.4.2; AUTH-31.2.3; AUTH-31.2.4; AUTH-31.2.6; AUTH-31.2.7
- Scope: task-evaluation-scoped Policy Evidence candidate read set; no source/association admission
- Change class: documentation-only read-side and historical availability closure
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and disposition

This review determines what the current Host design actually makes available for reading a historical policy evaluation and its exact policy inputs. It distinguishes immutable event retention from availability of the original policy/catalog/settings snapshot bytes.

**Disposition:**

1. The authoritative historical evaluation fact is the Host-authored `policy.evaluated@2` audit event, with its exact `evaluation_id` and `task_id + request_revision` envelope association. The policy decision events refer to that same evaluation.
2. M2.9.2/M2.9.6 define an append-only Audit Event ledger and immutable Task Revision records. They provide a design basis for retaining the recorded event facts; they do not define a dedicated `policy_evaluations` table or a Policy Evaluation read repository.
3. The current physical schema has an index on `audit_events(event_type, sequence_no)`, but no declared unique constraint/index over the `evaluation_id` inside policy event payload JSON. The semantic uniqueness rule is not, by itself, an implemented exact lookup/uniqueness proof.
4. The documented RO-UoW contract requires one connection and one stable logical snapshot for all enlisted authoritative readers. That is an architecture-level contract; the adapter's concrete snapshot establishment and integration proof remain outstanding. The existing read-side work was scoped to Launch Evidence predicates, not a Policy Evidence reader.
5. The Host Policy Catalog is a versioned read-only package resource. Host Settings are loaded from a fixed local configuration location into an immutable per-evaluation snapshot. The reviewed design does not define durable versioned retention of the exact historical Catalog and Settings bytes for later independent retrieval.
6. A recorded `policy_digest` is a binding claim, not the historical bytes. Without the exact original Catalog and Settings bytes, a later verifier cannot claim byte-level digest recomputation.
7. Audit event retention/no-delete rules do not imply retention of the package artifact, Settings file versions, ResourceResolver inputs or all snapshot source bytes.

**Gate result:** historical event semantics and generic ledger integrity contract are closed at design level; Policy Evaluation exact read API, policy-specific same-snapshot enlistment, historical snapshot byte retrieval and retention/tombstone behavior remain BLOCKED. Policy Evidence remains unadmitted.

## 2. Reviewed sources

| Source | Read-side / retention fact | Limitation |
|---|---|---|
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | `audit_events` and `audit_transactions` are append-only; Task Revisions and Evidence are immutable; default audit retention is no automatic deletion | No PolicyEvaluation table; no Catalog/Settings snapshot archive table; no policy-specific read repository |
| `docs/M2.9.4-HOST-INDEPENDENT-POLICY-EVALUATION-DESIGN.md` | PolicyEvaluation is an immutable result model; evaluation facts are written as policy events; no `policy_evaluations` physical table; current revision/settings/catalog are rechecked before commit | Does not define historical snapshot storage/retrieval or a Policy Evaluation reader |
| `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` | Audit event append-only ledger, transaction groups, sequence and hash-chain contracts | Design only; no Policy Evidence read adapter proof |
| `docs/PR01-E-AUTH-31-2-6-M2-9-6-AUDIT-LEDGER-READ-SIDE-CONTRACT-CLOSURE.md` | Complete bounded event-prefix scan, captured head, transaction membership and hash-profile validation semantics | Launch predicate read-side contract; does not define policy-specific exact evaluation lookup |
| `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` | One verification attempt, one RO-UoW, one connection and one stable snapshot; no cross-snapshot reads | Explicitly architecture-level; adapter integration and policy reader are not proven |
| `docs/M2.10.10-WP05-HOST-POLICY-ENGINE-RESOURCE-RESOLVER-DESIGN.md` | Catalog is package resource; Settings Provider loads fixed-location settings into a single-evaluation immutable snapshot | WP05 design, not historical snapshot archive/retention implementation |
| `docs/PR01-E-AUTH-31-4-1-POLICY-EVALUATION-AUTHORITY-AND-SNAPSHOT-BINDING-CLOSURE.md` | Exact evaluation and snapshot binding semantics | Explicitly leaves byte retrieval and retention open |
| `docs/PR01-E-AUTH-31-4-2-POLICY-EVIDENCE-PRODUCER-SOURCE-AND-EVALUATION-ASSOCIATION-CLOSURE.md` | No source pair or physical association admitted | Does not establish read capability |

## 3. Existing authoritative read objects

### 3.1 Policy evaluation is event-backed, not a separate physical table

M2.9.4 explicitly states that it does not add a `policy_evaluations` physical table. The PolicyEvaluation object is the immutable result model used by the service; its durable audit representation is the `policy.evaluated@2` event and its related decision event(s).

The physical `audit_events` row stores:

- event identity/type/schema version and timestamps;
- Host session, global sequence, transaction identity and ordinal;
- task_id and request_revision;
- actor/source/outcome/reason;
- serialized payload and event hash-chain fields.

The policy-specific values, including `evaluation_id`, `request_digest`, `policy_version`, conditional `policy_digest`, decision and applicable digest fields, are in the strict event payload contract. They are not separate first-class physical columns.

The Task Revision is separately persisted as an immutable record and is referenced by the audit event's composite foreign key `(task_id, request_revision)`. Its Host `task_digest` is the authoritative request digest for that exact revision.

### 3.2 No dedicated policy read repository is defined

The reviewed M2.9.3/RO-UoW baseline exposes Task, Result, Projection and legacy Result read capabilities. AUTH-31.2.7 documents missing Evidence, Attempt, Task Revision/binding, audit event, ledger head, transaction-group and hash-profile read capabilities for the Launch predicate. It does not add a Policy Evaluation read capability.

No reviewed contract defines a PolicyEvaluationReadRepository, PolicySnapshotReadRepository, exact method signature, SQL query, JSON payload extraction strategy, lookup index, or evaluation uniqueness reader. This closure does not invent one.

### 3.3 Semantic uniqueness versus physical lookup

The policy event contract states that `evaluation_id` is unique and the M2.9.4 idempotency key includes task/revision/request/policy/resource identity. The physical audit schema, however, declares uniqueness for `event_id`, `sequence_no`, and `(transaction_id, transaction_ordinal)`; the general event-type index is `(event_type, sequence_no)`.

There is no declared unique index over the JSON payload's `evaluation_id`, and no Policy Evidence lookup contract proving:

- the exact candidate set searched;
- the search boundary/head;
- how all relevant policy event versions are considered;
- how duplicates and conflicting records are classified;
- how a decision event is joined to its exact evaluation;
- how the query is bound to the approved snapshot.

Therefore the event contract's uniqueness invariant is a required semantic fact, not evidence that an implemented reader can already prove uniqueness. A future read design must either prove uniqueness by a complete authoritative bounded read or introduce a separately reviewed physical/read contract. This document chooses neither implementation.

## 4. Event ledger retention and integrity boundary

### 4.1 What is retained by design

M2.9.2 defines audit events and audit transaction groups as append-only/immutable. Ordinary business APIs do not expose UPDATE/DELETE; SQLite triggers reject those operations. The default retention policy does not automatically delete audit events, transaction groups, attempts and related authoritative metadata. Historical events are not repaired by rewriting event history.

M2.9.6 defines the event sequence, transaction membership and hash-chain integrity model. AUTH-31.2.6 further specifies a read-side contract requiring:

- a captured ledger head from the same snapshot;
- complete bounded scan from sequence 1 through that head;
- continuous sequence and terminal-head agreement;
- transaction group metadata and complete membership proof;
- applicable hash-profile/genesis metadata;
- distinction between definite integrity failure and incomplete/unverifiable reads.

These are design contracts. They do not establish that the current adapter implements the read-side behavior.

### 4.2 What append-only does not prove

Append-only SQLite triggers and the event hash chain do not independently prove that the original policy input files remain available. They also do not prove protection against a local administrator directly modifying the database file or deleting a tail without an external anchor. No such external anchor is introduced here.

The retention statement for audit rows must not be expanded into a claim that all related non-database artifacts are retained indefinitely.

## 5. Historical Policy Catalog and Settings availability

### 5.1 Host Policy Catalog

M2.9.4 and M2.10.10 define the Host Policy Catalog as a versioned, read-only resource shipped with the Host package. Its semantic `policy_version` and structural `catalog_schema_version` are distinct. Catalog changes require version/digest changes; a broken, unsupported or unverifiable catalog fails closed. The Host does not fall back to Extension policy objects or an old unverified cache.

This provides a source and validation model for the Catalog used at evaluation time. The reviewed documents do not define:

- an immutable archive of every historical Catalog package/resource;
- a durable catalog artifact locator/version-to-bytes repository;
- a retention period or deletion/tombstone contract for superseded Catalog artifacts;
- a supported way for a later verifier to retrieve the exact bytes used by a prior evaluation;
- a byte-retrieval and recomputation proof for a historical `policy_digest`.

A Host package that happens to contain one version is not a contract that every historical package remains retrievable for the lifetime of the audit ledger.

### 5.2 Host Settings Snapshot

M2.10.10 defines a fixed-location Settings Provider. It loads one immutable `PolicySettingsSnapshot` per evaluation, including settings schema/revision, validated roots, limits, settings digest and load time. The same evaluation must not mix multiple reads. If Settings changes during evaluation, the staged result is discarded and reevaluated.

That is an evaluation-time consistency rule. It is not a durable historical version store.

The reviewed design does not establish:

- a versioned append-only Settings history table or immutable file archive;
- persistence of every evaluated Settings Snapshot's exact bytes;
- a historical settings_revision-to-bytes resolver;
- retention, deletion, backup and tombstone rules for old Settings snapshots;
- a read-only retrieval capability for the exact historical Settings bytes;
- a guarantee that a later verifier can reproduce the historical Settings digest.

The current Settings file at its fixed path is not a valid substitute for the Settings snapshot used in an earlier evaluation.

### 5.3 Resource and effective-parameter inputs

The policy event may carry a minimal redacted `resource_summary` and digest fields. It deliberately does not store raw paths, file contents, commands, raw effective parameters or credentials. The digest fields do not retain the inputs.

Accordingly:

- `resource_digest` is a recorded identity/scope binding; it is not the original filesystem object or a durable resource snapshot;
- `effective_parameters_digest` does not make raw normalized parameters retrievable;
- `policy_binding_digest` does not contain or preserve the component input bytes;
- `request_digest` is bound to the exact Task Revision, whose canonical payload is retained by the Task Revision contract; it must not be confused with the other digest families.

A future verifier may compare a digest to an authoritative retained object only if the owning contract and exact bytes are available. Otherwise the corresponding byte-level check is unverified.

## 6. Same-snapshot read contract for a future Policy Evidence verifier

The generic AUTH-31.2.7 RO-UoW architecture contract applies as the minimum consistency boundary if a future approved Policy Evidence verifier is designed. It is not a claim that policy readers currently exist.

One verification attempt must use:

1. exactly one RO-UoW;
2. exactly one Infrastructure-owned read connection;
3. one stable logical database snapshot established before any authoritative facts are captured;
4. all required readers enlisted on that connection/snapshot;
5. no out-of-band query, second connection, cross-snapshot cache or projection fallback;
6. no write capability, event append, repair, projection rebuild or migration;
7. invalidation handling that discards the entire read set and requires a fresh UoW/full reread.

### 6.1 Candidate read set (not an implemented API)

| Read set member | Authoritative requirement | Current status |
|---|---|---|
| Task Revision | Exact `task_id + request_revision`, immutable canonical payload and `task_digest` | Physical Task Revision exists by design; policy-verifier RO reader not established |
| Policy evaluation event | Exact Host-authored `policy.evaluated@2`, exact `evaluation_id`, event envelope and strict payload | Audit event write contract exists; exact policy lookup/uniqueness reader not established |
| Decision event | Exact matching `policy.denied@2` or `policy.candidate_eligible@2` where required; same evaluation identity and owning transaction | Event contract exists; policy-specific joined read not established |
| Audit head and ledger metadata | Captured head, sequence/hash profile, transaction groups and complete membership | Generic contract exists; adapter proof remains outstanding |
| Policy Catalog snapshot | Exact historical package/resource bytes and schema/semantic versions used at evaluation | Historical byte repository/retention not established |
| Host Settings snapshot | Exact historical immutable Settings bytes/revision/digest used at evaluation | Historical byte repository/retention not established |
| Resource/parameter inputs | Exact source objects only where a future check requires byte-level recomputation | Raw inputs intentionally not retained in policy events; no separate Evidence storage permission |
| Evidence record and registration mapping | Only after source/association admission; exact Evidence identity and approved link to evaluation | Not admitted; no mapping/read contract |

This table does not create a reader interface or expand the current Launch predicate read set.

### 6.2 Snapshot invalidation and retry

A failed, interrupted, incomplete, unsupported or invalidated read is not a valid absence. It must not be converted to MISSING or successful uniqueness. A positively established duplicate or contradictory authoritative fact may be classified only under the exact owning predicate; inability to complete the lookup is UNVERIFIABLE.

If the RO-UoW snapshot is invalidated, all previously read records/pages/head/candidates are discarded for decision purposes. Any permitted retry begins with a new RO-UoW and repeats the entire read set. A partially completed policy lookup cannot be resumed using cached values.

No retry count, SQLite pragma, isolation level, journal mode or lock strategy is selected by this closure.

## 7. Historical snapshot and lifecycle disposition matrix

| Condition | Classification | Required handling | Policy Evidence consequence |
|---|---|---|---|
| Exact evaluation event and Task Revision resolve, but historical Catalog bytes are unavailable | HISTORICAL-CATALOG-BYTES-UNAVAILABLE | Preserve event and digest; do not use current package | No byte-level policy snapshot verification; unverified |
| Exact evaluation event and Task Revision resolve, but historical Settings bytes are unavailable | HISTORICAL-SETTINGS-BYTES-UNAVAILABLE | Do not substitute current Settings file/revision | No byte-level settings snapshot verification; unverified |
| Only `policy_version` label is available | SNAPSHOT-IDENTITY-INCOMPLETE | Do not infer bytes/digest from version label | Unverified |
| Only `policy_digest` is available, without original input bytes | DIGEST-ONLY | Do not claim recomputation or content availability | Metadata reference only where separately authorized; byte-level check unverified |
| Current Catalog/Settings digest differs from historical event | CURRENT-SNAPSHOT-DIFFERS | Preserve historical event; do not reevaluate or overwrite | Current state cannot verify historical bytes |
| Historical package or Settings snapshot was deleted or is not retrievable | HISTORICAL-SNAPSHOT-DELETED/UNAVAILABLE | Treat as unavailable; no reconstruction from digest | Unverified |
| Event lookup returns no rows after a complete valid bounded scan | VALID-ABSENCE | Apply only exact owning lookup semantics | No evaluation found; not a successful Evidence verification |
| Event lookup is interrupted, partial, out-of-snapshot or lacks captured head | INCOMPLETE-READ | Fail closed; do not call it absence | Unverifiable |
| More than one candidate evaluation resolves for the purported identity | DUPLICATE/AMBIGUOUS | Do not choose first/latest | Unverifiable or exact owner-defined conflict |
| Evaluation and decision event use different `evaluation_id` | CROSS-EVENT-CONFLICT | Preserve both facts; do not merge | Unverified unless exact owning contract defines definitive failure |
| RO-UoW snapshot invalidated after partial reads | SNAPSHOT-INVALIDATED | Discard all read results; retry only as a new full attempt | No success from invalidated attempt |
| Projection is available but authoritative event is not | PROJECTION-ONLY | Do not rebuild or infer event history from projection | Cannot pass |
| Audit event is retained but Evidence registration/mapping is absent | EVENT-WITHOUT-EVIDENCE-LINK | Do not synthesize Evidence | No Policy Evidence object/link |

The event ledger's no-auto-delete policy does not define how long external Catalog/Settings artifacts must be retained. No numeric retention period or deletion policy is invented here.

## 8. Gate matrix

| Gate | Disposition | Closure statement |
|---|---|---|
| Policy evaluation durable fact | DESIGN-CLOSED | Recorded in Host `policy.evaluated@2` event; no separate `policy_evaluations` table |
| Task Revision immutable source | DESIGN-CLOSED | Exact `task_id + request_revision` and TaskRevision digest/payload authority |
| Audit ledger append-only/immutability | DESIGN-CLOSED AT SCHEMA/DESIGN LEVEL | No ordinary UPDATE/DELETE; immutable event/transaction rows; default no automatic deletion |
| Evaluation ID semantic uniqueness | CONTRACT-CLOSED | Event contract says unique; physical payload lookup/uniqueness proof not established |
| Exact Policy Evaluation read repository/API | BLOCKED | No policy-specific RO reader, query contract or adapter proof |
| Same-snapshot policy read-set enlistment | ARCHITECTURE CONTRACT CLOSED; RUNTIME PROOF BLOCKED | AUTH-31.2.7 generic contract applies; no policy adapter conformance evidence |
| Audit ledger complete read-side adapter | CONTRACT CLOSED; RUNTIME PROOF BLOCKED | AUTH-31.2.6 semantics exist; no implementation proof claimed |
| Historical Catalog byte retrieval | BLOCKED | No immutable historical artifact repository/retention contract |
| Historical Settings byte retrieval | BLOCKED | No versioned immutable Settings archive/read contract |
| Resource/effective parameter byte retrieval | NOT ESTABLISHED / NOT APPROVED | Event digests do not retain source inputs; no new raw-data storage approved |
| Policy snapshot retention/tombstone | BLOCKED | No owner-approved retention/deletion lifecycle for historical inputs |
| Evidence registration/association read | BLOCKED | No Policy source pair or Evidence-to-evaluation mapping admitted |
| Policy Evidence Profile/Check | NONE ALLOCATED | Read, source, association and snapshot gates must close first |

## 9. Required owner evidence

Before any positive historical Policy Evidence check can be considered, the responsible owners must supply:

1. The exact Policy Evaluation read capability and owning repository/Port contract, including the complete candidate set and deterministic missing/duplicate/conflict behavior.
2. The exact query boundary and proof that all candidate events and their decision-event relationships are read from one captured ledger snapshot.
3. Concrete RO-UoW adapter evidence showing one connection, one stable snapshot, full enlistment, no connection escape, invalidation visibility and full retry behavior.
4. The historical Catalog artifact locator, immutable bytes, semantic/schema version, digest input representation and retention/tombstone rules.
5. The historical Settings snapshot locator, immutable bytes, settings schema/revision, digest input representation, ACL/backup/retention/tombstone rules.
6. Host recomputation evidence for historical `policy_digest` from the exact retained Catalog and Settings bytes under the exact approved serialization/canonicalization profile.
7. Explicit disposition for resource identity and effective-parameter source bytes: whether a given check is metadata-only or requires retained source bytes; no raw data retention without separate privacy/security approval.
8. Failure and lifecycle fixtures for missing event, duplicate evaluation ID, mismatched decision event, historical Catalog missing, historical Settings missing, digest mismatch, deleted snapshot, current snapshot drift, incomplete scan, invalidated UoW and projection-only reads.
9. Owner-approved Policy Evidence source and registration mapping, followed by a separate revision of AUTH-30.2/AUTH-30.3 if and only if positive admission is supported.

No Owner declaration, historical artifact availability, reader implementation or integration proof is fabricated by this review.

## 10. Explicit non-authorization

This document does not:

- create a `policy_evaluations` table or add any physical schema field/index/trigger/migration;
- add a Policy Evaluation read repository, SQL query, API, Port, cursor or DTO;
- add `evaluation_id` or policy snapshot fields to the Evidence manifest or physical Evidence row;
- admit any Policy Evidence source/producer pair or Evidence association tuple;
- store or archive historical Catalog/Settings snapshots, raw parameters, paths, resource contents or credentials;
- set a numeric retention period or implement deletion/tombstone behavior;
- claim that a package version or current Settings file is a historical snapshot archive;
- use current policy evaluation to replace historical evaluation facts;
- use projection, task state, digest strings or event timestamps as a substitute for authoritative exact lookup;
- allocate Evidence format, Profile, Check, verifier or compatibility identifiers/versions;
- authorize implementation, tests, database access, file/network access, Executor activation, PR readiness change or PR merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 11. Gate result and next dependency

The design establishes a durable Host policy evaluation event and append-only event ledger, but does not establish an independently retrievable historical policy snapshot or a policy-specific read-side verifier.

The next dependency is an owner-backed read/retention capability decision: either provide exact immutable historical Catalog and Settings retrieval plus a Policy Evaluation RO reader and adapter proof, or explicitly declare those historical inputs unavailable/not retained and keep byte-level Policy Evidence verification permanently out of scope for those checks. Source admission and Evidence association remain rejected until their separate gates are approved.

---

Documentation-only read-side and historical snapshot availability closure. No runtime or merge authorization is granted.
