# PR01-E AUTH-31.2.2 — Launch Evidence Read-Side Contract Specification

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: normative read-side requirements specified; implementation and verification readiness remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.1 — Launch Evidence Read-Side Authority and Lifecycle Decision Packet
- Scope: only EvidenceType=launch, Evidence source_type=native_host, owning event=execution.start_failed@1
- Decision policy: conservative recommended direction is recorded without manual confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and determination

AUTH-31.2.1 recorded the owner direction for the unresolved read-side and lifecycle dimensions. This specification translates that direction into a precise contract checklist for the one admitted Launch start-failure case.

**Determination: the required read-side contract is now specified as a design target, but it is not implemented or yet backed by all owning repository contracts. Launch Evidence verification remains NOT READY / BLOCKED.**

This document distinguishes:
1. existing authoritative facts and interfaces;
2. required semantics a future owning contract must explicitly provide;
3. gaps that remain blocked because the current repository does not declare the necessary read capability or durable fact.

It does not claim that a requirement written here is already supported by a production method.

## 2. Exact scope and authority

The only admitted case remains:

- EvidenceType = launch;
- Evidence source_type = native_host;
- owning event = execution.start_failed@1;
- Evidence association = task_id + execution_attempt_id;
- event-envelope associations = task_id + execution_attempt_id + host_session_id.

Authority baseline:
- M2.7.3 defines the Host trigger semantics: the operating-system process-creation API must explicitly report failure and the Host must establish that the target process was not created. Missing started event, PID NOT_FOUND, permission denial alone, or Host crash during the creation window are insufficient.
- M2.9.2 defines immutable Evidence and audit transaction/event physical records, and separate Evidence state projection.
- M2.9.3 defines Repository, Unit of Work and ReadOnlyUnitOfWork boundaries; Repository does not own transactions, open a second connection, or commit/rollback.
- M2.9.6 defines audit transaction grouping, event ordering, transaction metadata, writer-side UoW invariants and read-only integrity boundaries.
- AUTH-30.6 defines initial Evidence status unverified and requires a separately approved per-type profile before verified.
- AUTH-31.2 and AUTH-31.2.1 constrain this special case and prohibit inference of missing lookup, snapshot, version, status-mapping or adapter-observation contracts.

No authority in this list is expanded by this document.

## 3. Read-side contract requirements

### 3.1 Event resolution by evidence_id

The verifier needs the exact Host event that owns the admitted Evidence association. A future authoritative event-resolution contract MUST define all of the following before the lookup can be used by a Launch profile:

1. **Event identity filter:** exact event_type=execution.start_failed and event_schema_version=1; no similarly named event or other version is interchangeable.
2. **Reference match:** the event payload evidence_id must match the requested immutable Evidence primary key exactly. The lookup must not infer the reference from task_id, execution_attempt_id, timestamps, sequence proximity or an Evidence row's existence.
3. **Authority:** only Host-authored authoritative ledger records qualify. Caller, Extension, DOM, Executor and imported claims cannot satisfy the lookup.
4. **Uniqueness:** exactly one qualifying event must resolve. The verifier must not choose first, latest, nearest or otherwise rank multiple matches.
5. **Completeness:** the lookup must establish that the result set is complete, not merely that one match was found in a partial page or bounded recent window.
6. **Pagination termination:** the owning contract must define cursor advancement, empty-page/end-of-ledger semantics, repeated-cursor detection, page limits, and the proof that no further matching record can exist within the selected read boundary.
7. **Stable boundary:** the contract must define a stable snapshot or immutable high-water boundary for the entire lookup. Concurrent appends must not make a completed scan appear complete when it was not.
8. **Failure dispositions:** missing, duplicate, ambiguous, unavailable, malformed and corrupt-ledger results must have deterministic dispositions. No result or incomplete result is not proof that the Evidence is invalid.
9. **Version handling:** unknown event types or unsupported event schema versions cannot be reinterpreted as execution.start_failed@1.

Current interface limitation:
- M2.9.3/M2.9.6 expose AuditEventRepository.read_after(sequence_no, limit).
- That method signature alone does not specify an evidence_id query, a stable high-water snapshot, a complete scan protocol, a uniqueness guarantee or deterministic missing/ambiguous dispositions.
- A read_after scan must therefore not be called an approved evidence_id lookup merely because it can enumerate events.

**Required disposition:** until an owning read contract supplies every requirement above, event resolution is BLOCKED. No new method name, SQL query, index, cursor object, watermark field or API is prescribed here.

### 3.2 Consistent multi-record read

A Launch check consumes several independently stored facts:
- the immutable Evidence base row;
- the corresponding Attempt base row;
- the owning Task base row where required by the owning association contract;
- the exact event record(s);
- the corresponding audit transaction group;
- required task, attempt and Evidence projections.

The future read contract MUST establish one coherent read boundary covering every input actually used by the profile. It must define:
- the ReadOnlyUnitOfWork lifetime and database snapshot/isolation semantics;
- whether all repositories used by the check share one SQLite connection and one read transaction;
- when the read snapshot begins and ends;
- whether all reads observe the same committed database state;
- behavior if a required row is absent, changes before the snapshot begins, is unavailable, or cannot be read;
- how the verifier distinguishes a genuinely absent record from an unavailable or incomplete read.

The following are not acceptable substitutes for a consistent read:
- separate successful Repository calls without a shared snapshot guarantee;
- matching timestamps;
- matching identifiers alone;
- foreign-key existence alone;
- reading projections at a different boundary from their authoritative rows/events.

Within the approved read boundary, the exact same-task rule remains mandatory:
- Evidence.task_id must equal Attempt.task_id;
- event task_id and execution_attempt_id must agree with the Evidence association;
- the resolved Attempt must be the Attempt identified by the Evidence execution_attempt_id.
No task or attempt association may be inferred from a partial identifier.

**Required disposition:** current ports do not by themselves prove a cross-repository consistent snapshot. Until the owning ReadOnlyUnitOfWork contract makes that guarantee explicit and testable, the multi-record check is BLOCKED.

### 3.3 Transaction-group membership and same-UoW proof

Writer-side authority requires the Evidence record, evidence.registered event, execution.start_failed event, task.state_changed event and required projections to be committed atomically in the same UoW for the admitted lifecycle.

A future read-side transaction-group contract MUST verify, from authoritative persisted facts:

1. the unique audit_transactions row for the event transaction_id;
2. every event in the transaction group;
3. expected_event_count against the actual group size;
4. transaction_ordinal uniqueness and continuity from 1 through N;
5. sequence_no continuity and agreement with the transaction first/last sequence range;
6. common transaction_id and transaction recorded_at_utc consistency;
7. required event identities and their exact membership in the same transaction;
8. event-specific association and causal-reference consistency;
9. the relation of the Evidence base row to the evidence.registered event and of the Launch failure event to that same Evidence identity;
10. required projection last_event_id/last_sequence_no references to real, relevant events in the same committed history.

The verifier must not treat the following as proof of same-UoW membership:
- event timestamps or timestamp proximity;
- sequence proximity without the complete transaction row and group;
- matching task_id or execution_attempt_id;
- a single event's transaction_id without resolving and validating the transaction row and complete group;
- successful independent reads of the Evidence row, events and projections.

The current declared AuditEventRepository read_after port does not itself expose an authoritative transaction-row read contract. M2.9.2 defines the audit_transactions physical table and M2.9.6 defines writer-side group invariants, but the existence of the table and writer invariant does not create a Repository read capability.

The future contract must specify deterministic fail-closed handling for:
- missing transaction row;
- duplicate or conflicting transaction identity;
- actual event count differing from expected_event_count;
- missing, duplicate or non-contiguous ordinals;
- sequence gap or first/last range mismatch;
- required event missing from the group;
- unexpected event membership or invalid causal reference;
- recorded_at_utc disagreement;
- Evidence/event association mismatch;
- projection mismatch or stale projection;
- database unavailable, incomplete read or uncertain/corrupt ledger.

No verifier may repair, synthesize, reorder or silently omit historical events to make a group pass. Projection rebuild/recovery remains governed by its own owning contracts and is not part of this Launch check.

**Required disposition:** writer-side same-UoW remains normative; independent read-side proof remains BLOCKED until a transaction-group read capability and all mismatch dispositions are explicitly owned and approved. No transaction identifier is added to the Evidence row or manifest.

### 3.4 Host session treatment

The A31.2.1 owner decision is retained:
- host_session_id is required in the execution.start_failed@1 event envelope;
- host_session_id is not added to the Evidence association or manifest;
- no separate Host session lifecycle lookup or active-session predicate is required by this narrow Launch predicate;
- no HostSessionRepository or session query API is implied.

A future proposal to add session lifecycle validation must be treated as a new owner decision and identify its authoritative source, read consistency, lifecycle semantics and failure dispositions. It cannot be introduced as an implementation detail.

### 3.5 Evidence record version and historical compatibility

Event schema version and Evidence record/profile version are different version domains.

For this case:
- execution.start_failed@1 remains the required owning event schema;
- evidence.registered@1 remains its existing event contract;
- neither event version allocates or implies an Evidence record version, Evidence Profile ID, Check ID or verifier version;
- the physical Evidence row currently has no schema_version, record_version, profile_id or check_id field;
- no field is added by this specification.

Before historical verification is possible, an owning Evidence format contract must define:
1. how the Evidence record format is identified without silently inferring it from an event version;
2. which record formats a verifier can interpret;
3. compatibility rules between a record format and a separately approved profile/check version;
4. behavior for unknown, unsupported, malformed or partially interpretable historical records;
5. whether and how verifier implementations remain available for the retention period.

Conservative historical behavior:
- unsupported or uninterpretable records remain unverified;
- a newer verifier must not reinterpret an old record under a format it does not explicitly support;
- event @1 does not imply Evidence record version 1;
- no automatic migration, rewrite or reclassification of immutable Evidence records is authorized.

**Required disposition:** LV-01/LV-02 remain BLOCKED until the owning Evidence record format/version contract is approved.

### 3.6 failed versus rejected projection vocabulary

The current mismatch remains unresolved:
- AUTH-30.6 semantic status language includes unverified, verified and failed;
- M2.9.2 physical evidence_state_projection currently constrains verification_state to unverified, verified and rejected.

No implicit equivalence is allowed:
- failed is not an alias for rejected;
- rejected is not an alias for failed;
- event outcome=verified is not Evidence verification_status=verified;
- a process-start failure does not itself mean Evidence verification failed.

Before any status writer or verifier is implemented, an authoritative owner decision must define:
- the semantic meaning of each status;
- the exact mapping, if any, between domain status and persisted projection value;
- which actor/use case may transition status;
- allowed transitions and their authoritative predicates;
- handling of unavailable/ambiguous evidence and unsupported versions;
- projection rebuild and historical compatibility behavior.

Until that mapping is approved, the only safe initial Evidence state remains unverified. This specification authorizes no status write, alias, translation, migration or projection change.

**Required disposition:** VS-01 remains BLOCKED.

### 3.7 Durable Host launch-adapter observation and revalidation

The semantic trigger remains unchanged: Host must explicitly observe process-creation API failure and establish that the target process was not created.

The event payload remains exactly:
- evidence_id;
- reason_code=PROCESS_CREATE_FAILED;
- side_effect_status=not_started;
- observed_at_utc.

The event envelope continues to require task_id, execution_attempt_id and host_session_id.

A future owning Host launch-adapter contract must define the authoritative observation that survives the immediate API call and can be independently revalidated later. At minimum, that owner contract must state:
1. which Host-owned component observes the process-creation API result;
2. what exact OS/API result is considered definitive failure;
3. how the Host establishes that the target process was not created;
4. how uncertain outcomes, Host crash windows and permission-denied cases are distinguished;
5. what durable structured observation, if any, is persisted and how it is bound to the event and Evidence identity;
6. the observation's immutability, retention and authoritative lookup semantics;
7. how a later verifier revalidates it without relying on caller/Extension/DOM/Executor claims.

This list is a contract requirement, not approval to create an observation table, event, payload field, log, process output capture, byte store or repository method. No such persistence mechanism is assumed to exist.

**Required disposition:** the trigger semantics remain normative, but independent durable revalidation remains BLOCKED until the Host launch-adapter owner supplies and obtains approval for the observation/read contract.

## 4. Consolidated read-side decision table

| Dimension | Required contract | Existing support | Disposition |
|---|---|---|---|
| Event resolution | Exact type/version, evidence_id match, unique complete result, stable boundary, pagination and deterministic failures | read_after(sequence_no, limit) only | BLOCKED |
| Multi-record consistency | One explicit ReadOnlyUnitOfWork snapshot across required records/events/projections | ReadOnlyUnitOfWork and Repository boundaries exist; exact cross-read guarantee not established here | BLOCKED |
| Same-UoW proof | Complete audit_transactions row and event-group membership/count/ordinal/sequence/causal/projection validation | Writer-side UoW and transaction invariants exist; read port absent | BLOCKED |
| Host session | Envelope host_session_id required; no extra lifecycle predicate | A31.2.1 decision | Decision closed; no session read needed |
| Evidence version | Separate record-format identity and compatibility policy | No Evidence record version field or allocated profile/check version | BLOCKED |
| Status mapping | Explicit semantic-to-projection mapping and transition authority | failed/rejected vocabularies differ | BLOCKED |
| Host adapter observation | Durable authoritative fact and later revalidation contract | Trigger semantics exist; durable read contract absent | BLOCKED |
| Profile/check allocation | Only after applicable owning contracts close | No Launch Profile ID or Check ID allocated | BLOCKED |

## 5. Required verification disposition rules

Until all applicable contracts are closed and a separate Launch profile is approved:

- no Launch Evidence can be promoted to verified;
- missing event is not automatically a definitive failed result;
- incomplete pagination or unstable read boundary is not a successful lookup;
- duplicate/ambiguous event matches do not permit arbitrary selection;
- missing/unavailable Attempt or Task data does not pass the check;
- Evidence.task_id != Attempt.task_id is an association violation and cannot pass;
- transaction-group incompleteness or corruption cannot pass;
- projection mismatch cannot be repaired or ignored by this verifier;
- unsupported event or Evidence record versions remain unverified;
- missing durable Host observation cannot be replaced by an external claim;
- no status transition is written while failed/rejected mapping remains unresolved.

A blocked/unavailable read must not be converted into a definitive Evidence failure merely to force a terminal status. The final persisted disposition and recovery behavior require their owning status and integrity contracts.

## 6. Closure dependencies and owner actions

The next closure sequence is:

1. **LQ-01:** approve an authoritative event-resolution contract, including complete pagination, uniqueness and stable read boundary.
2. **LQ-02:** approve the ReadOnlyUnitOfWork snapshot/isolation contract spanning all required records and projections.
3. **TX-01/TX-02:** approve transaction-row/group read capability and every incomplete/corrupt/unavailable disposition.
4. **LV-01/LV-02:** approve Evidence record format/version compatibility and historical handling.
5. **VS-01:** approve failed/rejected semantic-to-projection mapping and transition authority.
6. **LA-01:** approve the durable Host launch-adapter observation and revalidation contract.
7. Reassess the narrow Launch predicate and only then submit a separate profile/check identifier allocation and implementation-readiness packet.

The session-lifecycle question is closed for the current narrow predicate by A31.2.1-04; it is not a prerequisite in this sequence.

If any owner contract cannot be established from current authoritative design, record the exact missing owner and decision. Do not fill the gap with an implementation guess.

## 7. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- add a Repository method, query API, index, cursor, watermark, transaction read port or new Unit of Work behavior;
- add or change any event, payload field, Evidence field, manifest association, enum, ReasonCode, table, DDL or migration;
- allocate Evidence record versions, Profile IDs, Check IDs or verifier versions;
- implement a Launch Evidence verifier, status writer, profile or check;
- authorize Evidence bytes, arbitrary paths, remote fetch, Base64, hidden temporary files, process output capture or new durable logs;
- add Host session lifecycle validation;
- alter process-creation failure trigger semantics or the approved event payload;
- authorize historical record reinterpretation, automatic cleanup, repair or event synthesis;
- execute fixtures/tests or change runtime behavior;
- start processes, activate Executors, issue or consume production credentials, or change execution_enabled=false;
- inspect historical assets.

All Executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 remains PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; ESU/OS security-maintenance remains a separate production security gate.

---

Documentation-only specification. No code, schema or tests are changed.
