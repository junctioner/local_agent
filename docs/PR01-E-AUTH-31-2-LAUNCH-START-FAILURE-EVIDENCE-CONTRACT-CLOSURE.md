# PR01-E AUTH-31.2 — Launch Start-Failure Evidence Contract Closure

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: normative boundaries reconciled; lookup/lifecycle/profile gates remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Branch baseline before this packet: 4665e47a894d3e1bde5cb1424485c81c8f36a2a6
- Main baseline: ed73c4efcb8b5652ba4dd4de57c5b72bb85d006d
- Scope: one exact use case — EvidenceType=launch, Evidence source_type=native_host, owning event=execution.start_failed@1
- Decision policy: use the recommended conservative value without requesting manual confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and determination

AUTH-31.1 selected the only currently admitted Evidence use case as the first vertical slice. AUTH-31.2 re-reads the current main-branch Host contracts and the current PR #102 Evidence decisions to determine which parts of this narrow Launch contract are already normative and which are still missing.

**Determination: partial contract closure only; Launch Evidence verification remains NOT READY.**

The following are already normatively established:
- the exact process-creation failure condition for execution.start_failed@1;
- the event's required envelope associations and payload;
- the exact Host-generated launch Evidence type/source relationship;
- the Evidence manifest association tuple task_id + execution_attempt_id;
- host_session_id is event-envelope-only;
- Evidence registration, execution.start_failed, task.state_changed and task/attempt projections share one UoW;
- Evidence metadata is immutable and its verification state is a separate projection;
- launch Evidence metadata retention is at least as long as referencing audit events;
- Evidence remains metadata-only, storage_ref=NULL, and no launch digest check is defined or required.

The following remain unresolved:
- an authoritative, complete and deterministic read contract for resolving execution.start_failed and its corresponding evidence.registered event by evidence_id;
- a queryable contract for proving the coupled Evidence row, event group, transaction record and projections committed as one UoW;
- the exact persisted Host launch-adapter observation contract, beyond the event's normative trigger semantics;
- a version/lifecycle contract for the Evidence record itself (the event schema is versioned, the Evidence row is not);
- the projection mapping between AUTH-30.6's failed status semantics and M2.9.2's rejected projection value;
- deterministic revalidation behavior for missing, unavailable, ambiguous, conflicting or unsupported-version records;
- an approved per-type verification profile/check contract and identifier lifecycle.

No new source pair, association, field, event, ReasonCode, API, repository method, registry, schema, profile, check ID, version or runtime behavior is created by this packet.

## 2. Sources re-read and authority hierarchy

The following files were fetched from the current repository branch/main baseline before this packet was drafted:

| Source | Revision | Normative use in this packet |
|---|---|---|
| docs/M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md | main blob 99a81929ebba5aedd37526fe283a14251f7bd8d1 | Event semantics, execution.start_failed@1, Evidence manifest concepts, UoW and retention boundaries |
| docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md | main blob 31440375e405d1468b1ae852e7fb210ad26b4f09 | Evidence/attempt/task/event/transaction physical records, immutable-record triggers and projections |
| docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md | main blob 609df3545d13d8a7520f126a952f880d0e1c11e8 | Declared read/write Repository and ProjectionRepository contracts |
| docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md | main blob 830d6a50c7bcc0022e3da00036134b1967e182ab | Event schema version, transaction grouping, event lookup surface and UoW mechanics |
| docs/M2.7.4-TIMEOUT-IDEMPOTENCY-RECOVERY-DESIGN.md | main blob 73dc1b7648d623fd61e3f462584107a93b3f9eba | Attempt identity non-reuse and UNKNOWN/RECOVERY_REQUIRED boundary |
| docs/M2.8.2-STATE-AND-EVENT-CONTRACTS.md | main blob ba1ce2ab627852f58dabd2c9c0168fe28a234fdd | START_REQUESTED→FAILED and same-UoW state transition |
| docs/M2.10.12-WP07-RESULT-V2-EVIDENCE-PIPELINE-DESIGN.md | main blob a49ce7a58bd7146b87bd89258dd2b319c8d224c9 | Evidence model and metadata-only pipeline boundaries |
| docs/PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md | PR #102 branch blob 21bb10feacb8ce1cb449835f71a0fa08a6245e23 | Source/association and retention decisions; digest semantics |
| docs/PR01-E-AUTH-28-4-LAUNCH-EVIDENCE-VERIFICATION-APPROVAL-PACKET.md | PR #102 branch blob 25d87e2966989d5a7c6b2610f3048b406638afb9 | Launch-specific unresolved check dimensions |
| docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md | PR #102 branch blob 2f1bff5d3eb8e13ee717762e9858b505b49941c4 | Exact launch Evidence association |
| docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md | PR #102 branch blob c2a553ac0138b3d8494a687698c66b2fb4e4b744 | Launch authoritative-record boundary |
| docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md | PR #102 branch blob cd79cb1489b9c2c4f2482ac3749fc04dd9524edf | Digest distinctions and no-byte-verification boundary |
| docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md | PR #102 branch blob 1073c031189a64b0a81aaaadf5f259b85cc6490d | Launch predicate candidate and status semantics |
| docs/PR01-E-AUTH-31-1-EVIDENCE-PER-TYPE-CONTRACT-GAP-CLOSURE-PLAN.md | PR #102 branch head before this packet | AUTH-31 sequencing and safety invariants |

Authority precedence:
1. M2.7.3 §5.2.1 remains the sole normative event catalog for event trigger, producer, required associations, outcome/payload and idempotency.
2. M2.9.6 expands those event contracts into field-level schema and transaction mechanics; it does not create a second event catalog.
3. M2.9.2 and M2.9.3 define physical record and Repository/Projection access surfaces.
4. AUTH-24 and AUTH-30 decisions constrain which Evidence type/source/association combinations are admitted and how Evidence metadata may be interpreted.
5. AUTH-28.4 and AUTH-30.6 candidate predicates do not override missing owning contracts or create an executable profile.

Where a semantic rule exists but the declared read interface cannot establish it, the rule remains normative but its verification predicate is not yet implementable.


**WP00 baseline note:** Any stale Windows 11 / Python 3.12 prerequisite wording in earlier AUTH-24 material is superseded by the formal AUTH-30.9 and M2.10.19 WP00 E1 acceptance record. WP00 E1 is PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline and is not an outstanding AUTH-31.2 Launch contract gap.

## 3. Closed normative contract — exact launch start failure

### 3.1 Exact admission

The sole admitted use case remains:

- EvidenceType: launch
- Evidence source_type: native_host
- Owning event: execution.start_failed@1
- Evidence association: task_id + execution_attempt_id
- Event-envelope associations: task_id + execution_attempt_id + host_session_id

No other Launch source, event, use case or association is admitted.

### 3.2 Event trigger and payload

M2.7.3 §5.2.1 and §5.2.4, mirrored by M2.9.6 §4.4.4, establish:

- Producer: Host.
- Trigger: Host explicitly observes the operating-system process-creation API fail and can establish that the target process was not created.
- Required envelope associations: task_id, execution_attempt_id, host_session_id.
- Required payload: evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started, observed_at_utc.
- Event schema: execution.start_failed@1.
- Event outcome: verified.
- Idempotency: at most once per attempt.
- State effect: only START_REQUESTED→FAILED for the attempt and EXECUTION_PENDING→FAILED for the task.
- Atomicity: execution.start_failed, evidence.registered, task.state_changed and attempt/task projections commit in the same UoW.

The following are explicitly insufficient and must not produce execution.start_failed:
- absence of an execution.started event;
- PID NOT_FOUND by itself;
- permission denied by itself;
- Host crash during the process-creation window;
- an uncertain process-creation API result;
- caller, Extension, DOM, Executor or imported claims.

Uncertain cases remain UNKNOWN / RECOVERY_REQUIRED as applicable. The event's outcome=verified describes the event fact under its event contract. It is not a promotion of the Evidence verification_status.

### 3.3 Evidence registration and identity

The event payload evidence_id must resolve to one Host-registered Evidence record with:
- evidence_id equal to the event payload reference;
- evidence_type=launch;
- source_type=native_host;
- task_id present;
- execution_attempt_id present;
- task_id and execution_attempt_id matching the exact same-task ownership rule.

The corresponding evidence.registered@1 event uses evidence_id in its event envelope and retains exactly the payload fields evidence_type, source_type and evidence_digest. It does not gain task_id, execution_attempt_id or host_session_id in its payload by implication.

The Evidence association tuple and event-envelope association tuple remain independent. In particular, host_session_id is never added to the Evidence record/manifest on the basis that it appears in execution.start_failed's event envelope.

### 3.4 Same-task attempt binding

AUTH-24/AUTH-30.3 require the supplied execution_attempt_id to exist and belong to the same task as the Evidence association. M2.9.2 stores:
- Evidence.task_id and Evidence.execution_attempt_id as separate nullable columns with separate foreign keys;
- ExecutionAttempt.execution_attempt_id as its primary key and ExecutionAttempt.task_id as the owning task.

The physical schema therefore establishes existence references independently; it does not declare a composite foreign key proving Evidence.task_id equals ExecutionAttempt.task_id. The approved same-task invariant must be enforced by the Domain/application contract and checked by comparing the authoritative Evidence and Attempt records. A database foreign-key success alone is not proof of same-task ownership.

## 4. Existing read and persistence surfaces

### 4.1 Declared read ports

M2.9.3 §7.1 declares:

| Port | Existing method | What it can establish |
|---|---|---|
| EvidenceRepository | get(evidence_id) | Retrieve the Evidence record by its primary identity |
| AttemptRepository | get(attempt_id) | Retrieve the attempt record, including its owning task identity |
| TaskRepository | get(task_id) | Retrieve the task record |
| ProjectionRepository | get_attempt(attempt_id) | Retrieve the attempt state projection |
| ProjectionRepository | get_task(task_id) | Retrieve the task state projection |
| ProjectionRepository | get_evidence(evidence_id) | Retrieve the Evidence verification-state projection |
| AuditEventRepository | read_after(sequence_no, limit) | Read the append-only event stream by sequence page |

These existing ports are sufficient to name a non-invented read path for Evidence and Attempt records and their projections. They do not, by themselves, close the full Launch verification query contract.

### 4.2 Event lookup gap

AuditEventRepository declares append(events) and read_after(sequence_no, limit). It does not declare:
- get(event_id);
- lookup by event_type + payload evidence_id;
- a unique resolution operation for the execution.start_failed@1 event referencing an Evidence ID;
- a snapshot/watermark contract defining how a multi-page read proves that the full relevant event range was examined consistently;
- a read result that independently establishes transaction-row completeness.

A full append-only ledger scan might locate matching events, but M2.9.3 does not define that scan as the normative Evidence lookup operation, its termination/snapshot semantics, or its uniqueness/error dispositions. AUTH-31.2 therefore does not silently treat a possible full scan as an approved lookup contract.

**Open gate LQ-01:** define or explicitly approve the authoritative event-resolution procedure for the exact event and evidence_id, including completeness, uniqueness, pagination/snapshot behavior and missing/ambiguous outcomes. Do not invent a Repository method or query API in this packet.

### 4.3 Evidence and Attempt lookup

EvidenceRepository.get(evidence_id) and AttemptRepository.get(attempt_id) are existing contracts. M2.9.2 defines evidence_id and execution_attempt_id as primary keys and defines the relevant record columns.

The following can be checked once both records are returned under a consistent approved read context:
1. Evidence record exists exactly once by evidence_id.
2. Evidence.evidence_type is launch.
3. Evidence.source_type is native_host.
4. Evidence.task_id and Evidence.execution_attempt_id are both present.
5. Attempt record exists by execution_attempt_id.
6. Evidence.task_id equals Attempt.task_id.

The Repository contract does not state a multi-record read snapshot/isolation guarantee for this verification use case. That consistency requirement must be stated by the future verifier/query contract; do not assume that independent calls automatically form one consistent snapshot.

**Open gate LQ-02:** define the read consistency/snapshot rule for the Evidence+Attempt+Task/Projection facts used by the exact Launch check.

### 4.4 Host session

host_session_id is required in the execution.start_failed event envelope and remains event-level. M2.7.3 defines host.session_started and host.session_ended facts. M2.9.3 does not declare a HostSessionRepository or a direct session lookup method.

The event's own host_session_id can be read as part of the event envelope. Any additional claim that the session was valid, active, or correctly bounded by session lifecycle records requires a separately defined query rule. No Host session lookup API is invented here.

**Open gate LQ-03:** decide whether the approved Launch predicate needs only the Host-authored event envelope's host_session_id or also requires a separately resolved session lifecycle fact. If the latter, its owning query contract is missing.

## 5. Transaction and atomicity closure

### 5.1 What is already normative

M2.7.3 and M2.8.2 require the Evidence registration, execution.start_failed, task.state_changed and task/attempt projections to be committed in the same UoW.

M2.9.6 defines:
- a single SQLite connection and transaction per write UoW;
- append-only audit_events and immutable audit_transactions;
- transaction_id, transaction_ordinal and transaction-group metadata;
- the fixed transaction_purpose enum, including execution_lifecycle;
- transaction row/event group count, ordinal and sequence consistency;
- projection updates within the same UoW;
- commit success as the only point at which the complete group becomes visible.

This closes the normative writer-side atomicity requirement. It does not automatically create a read-side verifier contract.

### 5.2 What is not yet queryable under the declared ports

M2.9.2 stores audit_transactions separately from audit_events. The event rows carry transaction_id and transaction_ordinal. M2.9.6 defines the transaction group invariants. However, the declared Repository ports do not include a transaction lookup/read contract, and the AuditEventRepository interface only exposes read_after.

The Evidence base row also has no transaction_id or registered_event_id column. The approved linkage is through the evidence_id reference and the evidence.registered event in the same UoW; no new transaction_id field may be added to the Evidence manifest or Evidence row by this packet.

Therefore:
- same-UoW commit remains a normative producer guarantee;
- event transaction_id/ordinal can describe event grouping when the relevant events are read;
- a complete independent check of transaction row, expected event count, exact event membership, Evidence row and projections is not yet specified by a read contract;
- matching timestamps or separately observed rows must not be used as a substitute for transaction proof.

**Open gate TX-01:** define the read-side evidence needed to establish the exact committed UoW containing the Evidence record, evidence.registered, execution.start_failed, task.state_changed and required projections. The contract must use existing authoritative transaction facts or explicitly approve a bounded read capability; it must not add manifest fields or infer atomicity from timestamps.

**Open gate TX-02:** define how the verifier handles an incomplete/missing transaction row, event-group count/ordinal mismatch, absent expected event, projection mismatch, database unavailable and uncertain/corrupt ledger. Preserve fail-closed and recovery semantics; do not repair or synthesize historical events.

## 6. Record identity, schema version and lifecycle

### 6.1 Closed identity and immutability facts

M2.9.2 defines:
- evidence.evidence_id as the Evidence primary key;
- execution_attempts.execution_attempt_id as the Attempt primary key;
- task_id as the owning Task key;
- evidence row fields task_id, execution_attempt_id, result_id, evidence_type, source_type, content_digest, storage_ref and recorded_at_utc;
- Evidence state separately in evidence_state_projection;
- immutable-record triggers for Evidence rows; UPDATE/DELETE of the Evidence base record is prohibited through the specified design;
- projection state changes do not rewrite the original Evidence record.

M2.9.3 declares EvidenceRepository.get/add and ProjectionRepository.get_evidence. The exact Launch case uses get for lookup; no new mutation behavior is proposed.

### 6.2 Event version is known; Evidence-record version is not

The owning event versions are fixed by the current authority:
- execution.start_failed@1;
- evidence.registered@1;
- task.state_changed under its existing event contract/version.

M2.9.6 requires event_type and event_schema_version to be treated as a pair; unknown event types/versions are not silently accepted. No event schema upgrade is proposed.

The Evidence physical row has no schema_version, record_version, profile_id or check_id column. M2.9.3's EvidenceRecord interface does not define an Evidence record version. AUTH-24/30.8 do not allocate a Launch profile/check identifier or version.

Thus event schema versioning is closed for this exact event pair, but Evidence record schema/version compatibility and profile/check version lifecycle are not closed. Do not infer that event schema v1 implies Evidence profile v1 or evidence_v1.

**Open gate LV-01:** define the Evidence record schema/version compatibility contract and its relation (if any) to event schema versions, without adding a column or version identifier unless separately approved.

**Open gate LV-02:** define historical behavior for an Evidence record whose record format or verifier contract is no longer supported. Unknown/unsupported interpretations remain unverified; do not reinterpret old records using the newest profile.

### 6.3 Retention

AUTH-24 RET-01 approves that request, policy, authorization, launch and runtime Evidence metadata remain retained at least as long as the audit event(s) that reference them. This is a relative retention rule, not a numeric duration.

AUTH-24 also states:
- expiry creates only a cleanup candidate;
- reference checks are mandatory;
- retained references block cleanup;
- this does not authorize automatic deletion or set an audit-event retention duration.

This closes the minimum Launch metadata retention relationship. It does not close:
- exact deletion/cleanup eligibility when multiple event references exist;
- backup/restore or database reset behavior;
- legal hold or user-clear behavior;
- retention of any hypothetical launch bytes (no bytes are admitted).

**Open gate LV-03:** only if future implementation requires a concrete cleanup/revalidation procedure, define reference enumeration and lifecycle behavior without weakening RET-01. No numeric retention period is invented.

## 7. Digest, content and metadata boundaries

The Launch-specific check contract does not require a launch digest predicate.

Binding facts:
- evidence.storage_ref remains NULL.
- Evidence remains metadata-only; no launch bytes, file attachment, trace, arbitrary path, remote fetch, Base64 or hidden temporary file is admitted.
- evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- M2.9.2 Evidence row uses content_digest; AUTH-30.5 explicitly treats evidence_digest and content_digest as separate semantic objects unless an exact owning contract binds them.
- AUTH-30.6 §4.4 states no launch digest is defined or required.
- evidence.digest_verified@1 is reserved for Host recomputation from actual bytes under its exact SHA-256 contract; a digest string alone cannot produce byte-level verification.

The physical column name content_digest must not be silently treated as equivalent to the event payload's evidence_digest. This is not a blocker for the current Launch semantic predicate because no launch digest check is approved or required. If a future profile wants digest comparison, it must first close the exact field/object/representation binding and byte-availability authority.

**Recorded disposition:** no digest check, no content check and no digest-based status promotion for this Launch use case.

## 8. Verification predicate and status semantics

### 8.1 Narrow semantic candidate

The only currently defensible semantic predicate remains:

**LN-SEM-1 — exact Host start-failure fact and same-task association**

A future separately approved profile could pass this predicate only if:
1. the exact Host-authored execution.start_failed@1 event is uniquely resolved;
2. the event payload evidence_id resolves to exactly one immutable Host Evidence record;
3. that record has evidence_type=launch and source_type=native_host;
4. the Evidence record has both task_id and execution_attempt_id;
5. the exact Attempt record resolves and Attempt.task_id equals Evidence.task_id;
6. the event's task_id and execution_attempt_id agree with the Evidence association;
7. the event satisfies the owning process-creation-failure semantics;
8. all required lookup inputs are authoritative, unique, available and version-compatible;
9. any transaction/projection predicates selected by the future profile are supported by an approved read contract and pass.

This is a semantic candidate only. It is not an executable check, a profile, a registry entry or implementation authorization.

### 8.2 Event outcome is not Evidence status

The event catalog requires execution.start_failed@1 outcome=verified. That outcome means the Host-authored event satisfies the event contract's trigger semantics. It does not set Evidence.verification_status to verified.

AUTH-30.6 requires Evidence initial status unverified and allows verified only when every check in a separately approved per-type profile passes. No Launch profile/check IDs or version exist.

M2.9.2 evidence_state_projection currently constrains verification_state to unverified, verified or rejected. AUTH-30.6 uses failed for the Evidence verification status model and prohibits not_applicable for every EvidenceType. No approved mapping between rejected and failed is identified in the reviewed authority. This mismatch must not be silently normalized.

**Open gate VS-01:** resolve the status vocabulary/projection mapping before any Evidence status writer or verifier is implemented. Until then, do not promote Launch Evidence to verified or failed through a new implementation.

### 8.3 Missing, unavailable, ambiguous and conflicting facts

Current fail-closed semantics:
- no matching Host event: does not establish the admitted special case; absence alone is not a definitive Evidence failure;
- Evidence record missing/unavailable: no pass; remain unverified or reject admission only where the owning registration contract explicitly requires it;
- Attempt missing/unavailable: no pass; preserve the exact association rule;
- attempt belongs to another task: forbidden association; reject under the owning association contract;
- multiple/ambiguous event resolution: no selection by latest/first/closest; remain unverified pending deterministic owner rule;
- process-creation outcome uncertain: never synthesize execution.start_failed; preserve UNKNOWN/RECOVERY_REQUIRED;
- unsupported event/record/profile version: remain unverified;
- event or transaction ledger corrupt/incomplete: do not claim verified; preserve integrity/recovery handling;
- caller/Extension/DOM/Executor/imported claim only: cannot pass;
- source label native_host by itself: insufficient proof.

No new conflict event, ReasonCode or status value is introduced.

## 9. Gap register and closure owner requirements

| Gate | Exact unresolved contract | What is already available | Closure requirement |
|---|---|---|---|
| LQ-01 | Unique event lookup by evidence_id and complete paged-read semantics | AuditEventRepository.read_after(sequence_no, limit); append-only sequence ledger | Normative event resolution, completeness, uniqueness, missing/ambiguous and snapshot/watermark semantics |
| LQ-02 | Consistent read of Evidence, Attempt, Task and relevant projections | EvidenceRepository.get; AttemptRepository.get; TaskRepository.get; ProjectionRepository getters | Read snapshot/isolation and cross-record consistency contract |
| LQ-03 | Whether session lifecycle lookup is part of the Launch predicate | host_session_id in event envelope; host.session_started/ended event definitions | Explicitly include or exclude a separate session-record check; no inferred HostSessionRepository |
| TX-01 | Read-side proof of same-UoW commit across Evidence row, event group and projections | M2.7.3/M2.9.6 normative writer-side atomicity; audit_transactions schema; event transaction_id/ordinal | Exact authoritative transaction read and group verification contract |
| TX-02 | Incomplete transaction/event group and projection mismatch behavior | M2.9.6 integrity rules and M2.7.4 recovery boundaries | Exact read-side disposition and no-repair/no-synthesis rule |
| LV-01 | Evidence record schema/version compatibility | Event versions are known; Evidence primary key and immutable row exist | Explicit Evidence record versioning/compatibility decision; do not infer from event @1 |
| LV-02 | Historical record behavior under unsupported version | Immutable Evidence row; unknown event versions fail closed | Exact historical interpretation policy |
| LV-03 | Cleanup/reference enumeration for retained Launch metadata | RET-01 relative retention and mandatory reference blocking | Only required if cleanup implementation is proposed; no numeric duration |
| VS-01 | rejected versus failed status vocabulary mapping | M2.9.2 projection uses rejected; AUTH-30.6 semantics use failed | Owner-approved status-to-projection mapping before implementation |
| LA-01 | Persisted Host launch-adapter observation/read contract | Normative event trigger requires explicit API failure and process non-creation | Exact producer observation contract and what authoritative fact survives for later revalidation |
| PR-01 | Profile/check ID and version lifecycle | No Launch identifiers allocated; no complete profile | Per-type profile/check/version contract after all applicable gates close |

A gate is not closed by the existence of a similarly named field, a table, a semantic candidate, a fixture specification or a writer-side invariant alone.

## 10. Recommended owner decisions recorded automatically

Under the owner's standing instruction, recommended conservative choices are recorded without asking for manual confirmation.

### A31.2-01 — Event lookup

- A: Add a new event lookup API and assume its behavior in this packet.
- **B (recommended; recorded):** Do not invent a new API. Record the existing read_after surface and keep exact event resolution blocked until its completeness/uniqueness/snapshot contract is explicitly closed.
- C: Treat scanning a subset of recent events as sufficient.

**Recorded selection: B.**

### A31.2-02 — Same-task binding

- A: Trust independent foreign keys as proof that Evidence and Attempt belong to the same task.
- **B (recommended; recorded):** Use the existing EvidenceRepository/AttemptRepository records and require exact task_id equality under an approved consistent read; no generic association tuple or composite constraint is invented.
- C: Infer task_id from execution_attempt_id alone.

**Recorded selection: B.**

### A31.2-03 — Versioning

- A: Infer Evidence profile version 1 from execution.start_failed@1.
- **B (recommended; recorded):** Pin the owning event schemas to their existing @1 contracts; leave Evidence record version and profile/check identifiers unassigned until their owner contract is closed.
- C: Reuse evidence_v1 or a WP07 Result profile.

**Recorded selection: B.**

### A31.2-04 — Atomicity

- A: Infer same-UoW verification from timestamps or co-occurrence.
- **B (recommended; recorded):** Preserve the normative same-UoW producer requirement but do not claim an independently verified atomicity predicate until authoritative transaction/read semantics are closed.
- C: Add transaction_id to the Evidence manifest.

**Recorded selection: B.**

### A31.2-05 — Digest

- A: Compare content_digest and evidence_digest as equivalent.
- **B (recommended; recorded):** Keep digest concepts distinct; no launch digest check is required or approved; storage_ref remains NULL.
- C: Add a launch trace byte store.

**Recorded selection: B.**

### A31.2-06 — Status

- A: Treat execution.start_failed outcome=verified as Evidence verified.
- **B (recommended; recorded):** Keep event outcome and Evidence verification status independent; initial Evidence status remains unverified; resolve rejected/failed mapping before any status implementation.
- C: Permanently mark Launch Evidence failed because it describes a failed process start.

**Recorded selection: B.**

### A31.2-07 — Readiness and implementation

- A: Declare Launch Evidence verification ready and begin implementation.
- **B (recommended; recorded):** Mark AUTH-31.2 as partial contract closure; keep Launch Evidence verification BLOCKED; no Profile/Check IDs, code, tests, migration, merge or Executor activation.
- C: Remove the narrow Launch special case.

**Recorded selection: B.**

## 11. Owner decision register

| Decision | Recorded value | Binding disposition |
|---|---|---|
| A31.2-01 | B | No invented event lookup API; exact event lookup remains open |
| A31.2-02 | B | Same-task equality must be checked from authoritative records |
| A31.2-03 | B | Event @1 versions retained; Evidence record/profile versions unassigned |
| A31.2-04 | B | Same-UoW is normative; read-side atomicity proof remains open |
| A31.2-05 | B | No Launch digest check; no digest equivalence inference |
| A31.2-06 | B | Event outcome and Evidence status remain independent |
| A31.2-07 | B | Partial closure only; implementation remains BLOCKED |

These decisions do not authorize any new source pair, association, event, payload field, manifest field, repository method, query API, transaction API, status value, profile/check identifier, version, schema, DDL, migration, executable test, verifier or runtime behavior.

## 12. Next work package

Recommended next design work package:

**AUTH-31.2.1 — Launch Evidence Read-Side Authority and Lifecycle Decision Packet**

It should address only the exact Launch special case and resolve, through explicit owner decisions:
1. whether event resolution uses a bounded append-only ledger scan or a separately specified read capability;
2. the read completeness/snapshot rule across event, Evidence, Attempt and projections;
3. the transaction-group read contract needed to establish same-UoW membership;
4. whether Host session lifecycle is a required check or only an event-envelope fact;
5. the Evidence record version/historical compatibility policy;
6. the rejected-versus-failed projection mapping;
7. the durable Host launch-adapter observation needed for later revalidation.

If an owner contract or durable fact does not exist, AUTH-31.2.1 must leave that gate blocked and identify the exact contract owner/decision needed. It must not invent APIs, fields, schema or runtime semantics.

## 13. Safety and non-authorization

This packet is documentation-only. It does not:
- create or implement an Evidence verifier, registration API, lookup API, query service, profile, check, registry or status writer;
- add an Evidence or event field, event type, ReasonCode, enum, table, index, DDL, migration or repository method;
- change evidence.storage_ref=NULL or enable Evidence bytes/content ingestion;
- treat content_digest and evidence_digest as equivalent;
- add host_session_id to Evidence associations;
- infer a new source pair or association tuple;
- assign a Profile ID, Check ID or version;
- implement or execute fixtures/tests;
- mutate task, attempt, authorization or Evidence status;
- start a process, enable an Executor, issue or consume production credentials, or change execution_enabled=false;
- install Native Host/Git Runtime, alter Registry/ACL/DPAPI, enable automatic send or deploy production behavior;
- waive the independent OS security-maintenance gate;
- merge PR #102, change its Draft status, close it or delete its branch.

PR #102 remains Open / Draft / unmerged. All Executors remain disabled and production credential issuance remains disabled.

---

AUTH-31.2 closes only the normative boundaries that already exist. Launch Evidence verification remains BLOCKED until the read-side authority, transaction, lifecycle, status and profile/check contracts are explicitly closed and separately approved.
