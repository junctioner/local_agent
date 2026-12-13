# PR01-E AUTH-31.2.3 — Authoritative Launch Event Resolution Contract

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: resolution semantics closed as a design contract; implementation and verification readiness remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.2 — Launch Evidence Read-Side Contract Specification
- Scope: only EvidenceType=launch, Evidence source_type=native_host, owning event=execution.start_failed@1
- Decision policy: recommended conservative direction adopted; no further manual confirmation required
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Decision and outcome

This document closes LQ-01 at the semantic-contract level.

**Selected resolution model: one complete, read-only ledger snapshot, bounded by the ledger head observed inside that same snapshot, scanned in monotonically increasing sequence order, with exact evidence_id matching and exactly-one cardinality.**

The initial correctness baseline is a complete scan from the beginning of the authoritative ledger through the snapshot head. A partial recent-window scan, first-match lookup, timestamp search, or unbounded live pagination is not authoritative.

This is a design decision, not a claim that the current Repository ports already implement it. The current M2.9.3 AuditEventRepository exposes read_after(sequence_no, limit), but the declared ReadOnlyUnitOfWork does not currently expose an audit-event reader or a ledger-head/metadata read contract. The missing read-side capability must be supplied by its owning architecture contract before implementation.

**Disposition:** LQ-01 semantic requirements are closed by this document. Operational LQ-01 remains BLOCKED until the required read-only snapshot, ledger-head, complete-scan and result-disposition capabilities are explicitly added to and approved in their owning contracts. Launch Evidence verification remains NOT READY / BLOCKED.

## 2. Exact admitted event and association

The only event eligible to resolve this Evidence is:

- event_type = execution.start_failed;
- event_schema_version = 1;
- event source/actor must satisfy the authoritative Host-authored event contract;
- payload.evidence_id must exactly equal the immutable Evidence.evidence_id being resolved;
- envelope task_id must equal Evidence.task_id;
- envelope execution_attempt_id must equal Evidence.execution_attempt_id;
- envelope host_session_id must be present and valid under the existing event schema.

The Evidence association remains task_id + execution_attempt_id. host_session_id remains event-envelope-only and is not added to Evidence metadata or the manifest.

The event payload must satisfy the existing execution.start_failed@1 schema, including:
- evidence_id;
- reason_code = PROCESS_CREATE_FAILED;
- side_effect_status = not_started;
- observed_at_utc.

No field, event, association or schema version is added or changed here.

## 3. Snapshot-bounded complete scan

### 3.1 Snapshot acquisition

The resolver MUST operate within one ReadOnlyUnitOfWork and one stable database read snapshot.

The snapshot acquisition contract must guarantee:
1. the first authoritative read establishes the read snapshot;
2. the ledger head (last_event_sequence and corresponding last_event_hash, with required integrity metadata) is read inside that same snapshot;
3. every subsequent event page is read from the same snapshot and same underlying read transaction/connection;
4. no page is fetched through a separately opened connection or a newly created read transaction;
5. the snapshot remains stable until the scan and its candidate validation finish;
6. the read-only context cannot commit writes or mutate records.

The captured last_event_sequence is the immutable upper boundary for this resolution attempt. Events appended after the snapshot begins are outside this attempt's boundary and must not be mixed into its pages. A subsequent verification attempt may acquire a new snapshot.

The resolver must not use a head value read before entering the ReadOnlyUnitOfWork, from a cache, or from a different connection.

### 3.2 Sequence range and page traversal

The correctness baseline scans the authoritative event sequence range:

- first expected sequence = 1;
- final expected sequence = snapshot.last_event_sequence;
- empty ledger is represented only by the authoritative genesis state with last_event_sequence = 0;
- each page is requested strictly after the last sequence actually accepted from the preceding page;
- accepted event sequence numbers must be strictly increasing and contiguous;
- scanning terminates only after every sequence through snapshot.last_event_sequence has been read and validated.

The existing read_after(sequence_no, limit) shape may be used by a future implementation only if its owning read contract guarantees that:
- it reads from the same ReadOnlyUnitOfWork snapshot;
- it returns events in ascending sequence_no order;
- it never silently skips a row;
- it does not return duplicate sequence numbers;
- its limit is applied deterministically;
- empty/short page behavior is unambiguous;
- the caller can distinguish reaching the captured head from an incomplete read.

The method signature alone does not establish these guarantees.

### 3.3 Pagination termination and progress

For each page:
1. the page must be non-empty while the next expected sequence is less than or equal to the captured head;
2. the first returned sequence must equal the next expected sequence;
3. every subsequent sequence in the page must increment by exactly one;
4. the final returned sequence must not exceed the captured head;
5. the next page starts strictly after the final returned sequence;
6. the scan ends only when the final accepted sequence equals the captured head.

The following are terminal incomplete-read conditions, not successful end-of-ledger:
- an empty page before the captured head is reached;
- a short page that does not reach the head and provides no contractually valid continuation;
- repeated page contents or repeated cursor/progress;
- duplicate, decreasing, skipped or out-of-range sequence values;
- page-limit exhaustion before the head;
- database/connection error;
- snapshot loss or transaction boundary change;
- mismatch between captured head and the event at that sequence;
- any inability to prove that the scan covered the entire range.

A page size is an implementation tuning parameter, not a correctness boundary. No fixed page size is mandated here.

### 3.4 Integrity boundary

The resolver may not claim an authoritative result if the ledger range needed to establish completeness is not readable and internally consistent.

At minimum, the owning integrity contract must make available and define validation of:
- genesis and sequence continuity;
- previous_event_hash linkage and event_hash validation;
- supported event_type/schema_version;
- the transaction metadata required to validate each event's canonical hash;
- the snapshot head's agreement with the final event and ledger metadata.

M2.9.6 states that an event cannot be independently validated from its event row alone when the corresponding audit_transactions row is absent. Therefore an event whose required transaction metadata cannot be resolved and validated cannot be treated as a valid match.

This document does not replace the full audit integrity checker, define a second hash algorithm, or authorize projection rebuild. It requires the resolver to consume only a read boundary whose required ledger integrity is established under the owning contract. If that contract cannot provide the proof, resolution is unavailable/unverifiable.

## 4. Exact candidate matching and cardinality

During the complete scan, the resolver collects only records satisfying all of these conditions:
1. exact event_type execution.start_failed;
2. exact event_schema_version 1;
3. event source/actor authority satisfies the Host event contract;
4. payload is valid under execution.start_failed@1;
5. payload.evidence_id exactly equals the requested Evidence ID.

After the complete scan:
- zero matching events = MISSING;
- exactly one matching event = UNIQUE_CANDIDATE;
- more than one matching event = AMBIGUOUS_DUPLICATE.

The resolver MUST NOT:
- return the first matching event before scan completion;
- choose the latest or earliest match;
- choose by timestamp, sequence proximity or event_id ordering;
- deduplicate multiple matching events and report one as authoritative;
- infer evidence_id from task_id, attempt ID, host_session_id, event order or projection state;
- treat an Evidence row's existence as proof that its registration or owning event exists.

The event's exact task_id and execution_attempt_id must then match the Evidence row's exact association. A mismatch is an association-integrity failure, not a reason to search for another event.

Exactly-one matching event is necessary but not sufficient for verification. The transaction group, same-UoW relationships, immutable Evidence row, Attempt/Task association and projections remain subject to the separate read contracts in AUTH-31.2.2.

## 5. Result states and fail-closed dispositions

The resolution operation must distinguish these outcomes internally. These labels are contract dispositions, not additions to the global ReasonCode registry, Evidence status enum, event schema or persisted projection enum.

| Resolution disposition | Meaning | Permitted conclusion |
|---|---|---|
| UNIQUE_CANDIDATE | Complete stable scan; exactly one valid exact match | Candidate may proceed to the remaining Launch read checks; not verified |
| MISSING | Complete stable scan; zero exact matches | No owning event found in the scanned authoritative history; does not by itself prove Evidence failure |
| AMBIGUOUS_DUPLICATE | Complete stable scan; more than one exact match | Integrity/uniqueness violation; do not choose one |
| INCOMPLETE | Scan did not reach the captured head | No authoritative lookup conclusion |
| UNAVAILABLE | Snapshot, database or required read capability unavailable | No authoritative lookup conclusion |
| UNVERIFIABLE | Ledger integrity, transaction metadata, schema version or snapshot proof cannot be established | No authoritative lookup conclusion |
| INVALID_ASSOCIATION | Unique candidate exists but task/attempt/Evidence association conflicts | Fail closed; do not infer or repair association |

Only UNIQUE_CANDIDATE can proceed to subsequent checks. None of these dispositions directly writes Evidence verification_status. In particular, MISSING, INCOMPLETE, UNAVAILABLE and UNVERIFIABLE must not be converted into failed or rejected.

The durable mapping of these operation-level dispositions to any future domain result or projection remains subject to the separate VS-01 status decision.

## 6. Concurrency and retry semantics

- A scan is evaluated only against the single snapshot head captured inside its ReadOnlyUnitOfWork.
- New events committed after snapshot acquisition do not extend the current scan.
- If the read snapshot is lost, the read transaction is interrupted, or the database reports an error, discard the partial candidate set and return UNAVAILABLE or UNVERIFIABLE as defined by the owning error taxonomy.
- A retry starts a new ReadOnlyUnitOfWork and captures a new snapshot head. It does not resume a partial scan against a different snapshot.
- A retry must not reuse a candidate collected under an earlier failed snapshot.
- No write lock, writer transaction, event append or projection update is permitted as part of event resolution.
- No process launch, Executor invocation, credential operation or external side effect is permitted.

## 7. Performance and optimization boundary

The full sequence scan is selected as the initial correctness baseline because the current declared read port is sequential read_after(sequence_no, limit), while no authoritative evidence_id index/query contract has been established.

A future optimization may propose an indexed evidence_id lookup only if it proves all of the following:
- index coverage is complete for every relevant authoritative event and supported historical version;
- index and ledger reads share the same stable snapshot;
- missing index entries, stale index state, duplicate entries and corruption are detected;
- the indexed result is reconciled against authoritative ledger facts sufficiently to preserve exact completeness and uniqueness;
- no schema/index migration is silently assumed.

No index, table, column, query API, cache, materialized lookup projection or DDL change is authorized by this document. Performance concerns do not permit weakening completeness or uniqueness.

## 8. Required owning-contract updates before implementation

The following are mandatory implementation prerequisites:

1. **M2.9.3 ReadOnlyUnitOfWork contract:** expose the required audit-event read capability within the read-only UoW, or explicitly revise the owning architecture contract with an equivalent capability. It must define shared snapshot/connection semantics.
2. **M2.9.3 ledger-head read contract:** define how last_event_sequence, last_event_hash and required integrity metadata are obtained from the same snapshot. No existing port is assumed.
3. **M2.9.6 read_after contract:** define ordered, contiguous, non-skipping page semantics and the behavior at the captured head. Keep the existing signature unless a separately reviewed owner change proves it insufficient.
4. **M2.9.6 transaction metadata read contract:** make the transaction rows required for event hash and group validation readable under the same snapshot. A physical table alone is not a Repository port.
5. **Integrity contract:** define whether complete ledger integrity is checked before the scan or incrementally as part of it, and how unsupported/corrupt records are surfaced without partial success.
6. **Tests:** specify empty ledger, single-page, multi-page, exact-head boundary, concurrent append after snapshot, missing sequence, duplicate/decreasing sequence, early empty page, repeated page, unsupported event schema, transaction-row missing, hash mismatch, zero/one/multiple evidence_id matches, association mismatch, snapshot interruption and retry with a new snapshot.

These owner updates must not be implemented as an unreviewed side effect of the Evidence verifier. Each owning document must be revised and reviewed before runtime work is considered.

## 9. Traceability to AUTH-31.2.2

| AUTH-31.2.2 requirement | Closure in this document |
|---|---|
| Exact event type/version and evidence_id match | Sections 2 and 4 |
| Exactly-one cardinality; no first/latest selection | Section 4 |
| Complete pagination and deterministic termination | Sections 3.2 and 3.3 |
| Stable snapshot/high-water boundary | Sections 3.1 and 6 |
| Ledger/transaction integrity needed for authoritative result | Section 3.4 |
| Missing/duplicate/unavailable/incomplete dispositions | Section 5 |
| No inference from task/attempt/time/projection | Section 4 |
| No new API/schema/field/enum/DDL implied | Sections 7, 8 and 10 |

## 10. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- implement the resolver or add a production query;
- add or change Repository methods, SQL, indexes, tables, columns, cursors, watermark fields, projections or Unit of Work behavior;
- modify M2.9.2 physical DDL or database contents;
- add event types, payload fields, Evidence fields, associations, enums, ReasonCodes or persisted resolution states;
- allocate an Evidence Profile ID, Check ID, record version or verifier version;
- close LQ-02, TX-01/TX-02, LV-01/LV-02, VS-01 or LA-01;
- authorize status transitions, Evidence verification or historical record reinterpretation;
- execute fixtures/tests or change runtime behavior;
- start processes, activate Executors, issue/consume credentials or change execution_enabled=false;
- inspect historical assets.

All Executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 remains PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; ESU/OS security-maintenance remains a separate production security gate.

---

Documentation-only contract closure. No code, schema, database or tests are changed.
