# PR01-E AUTH-31.2.4 — ReadOnlyUnitOfWork Snapshot and Consistency Contract Closure

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: consistency requirements specified; owning-port closure and implementation readiness remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.3 — Authoritative Launch Event Resolution Contract
- Scope: read-side consistency required by the admitted Launch Evidence case
- Decision policy: conservative recommended direction adopted; no further manual confirmation required
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Decision and outcome

A Launch Evidence verification attempt MUST observe every authoritative record used by that attempt through one logically consistent read snapshot, owned by one ReadOnlyUnitOfWork (RO-UoW).

The consistency boundary covers, when required by the approved predicate: the immutable Evidence record; associated ExecutionAttempt; Task and required revision/binding facts; the authoritative Audit Event ledger and captured ledger head; transaction/group metadata required to validate the event group and ledger integrity; and every authoritative projection consulted by the predicate.

The verifier MUST NOT combine independently opened read transactions, connections, snapshots, cached objects, or reads performed before entering the RO-UoW. Individually valid records do not establish valid cross-record relationships if they cannot be observed within the same snapshot.

This closes the semantic requirement for one consistent read boundary. It does NOT claim that current M2.9.3 ports expose all required readers or that the SQLite adapter already satisfies this contract. Operational LQ-02 and TX-01/TX-02 remain BLOCKED until the owning contracts are revised and approved.

## 2. Consistency invariants

### 2.1 Single read context

One verification attempt MUST:

1. enter exactly one ReadOnlyUnitOfWork;
2. establish one database read snapshot under the approved adapter contract;
3. obtain every required authoritative record through repositories/readers enlisted in that same UoW;
4. retain that snapshot until candidate resolution, association checks, transaction-group checks, and projection checks finish;
5. close the UoW without committing or mutating data.

A repository MUST NOT silently open another connection, begin another transaction, or perform an out-of-band read. A service MUST NOT call a repository instance that is not bound to the active UoW.

### 2.2 Snapshot coherence

All records are interpreted as of the same logical database snapshot. The verifier must not observe a mixture such as Evidence from before a concurrent update and Attempt from after it; Task/projection state from a later commit than the event page; an event row from one snapshot and its transaction metadata from another; or a ledger head captured before UoW entry and pages read afterward.

The selected model is a stable snapshot, not a best-effort sequence of individually consistent SELECT operations. The database adapter's concrete mechanism (transaction mode, isolation configuration, connection behavior, and snapshot establishment point) MUST be specified by its owner. This document does not prescribe an unverified SQLite pragma or isolation-level name.

### 2.3 Read-only guarantee

The RO-UoW MUST prevent writes through its exposed repository ports and MUST NOT expose a write-capable UnitOfWork or writer connection to the verifier.

Read-only is a capability boundary, not merely a naming convention. A read operation that triggers projection repair, migration, cleanup, event append, token-state transition, or lazy write is outside this contract and MUST be unavailable to the verifier.

### 2.4 No cross-attempt reuse

A snapshot is scoped to one verification attempt. Its records, ledger head, page cursor/progress, candidate set, transaction-group evidence, and projection observations MUST NOT be reused by a later attempt.

If the snapshot is lost, the UoW is interrupted, or any read fails in a way that invalidates snapshot consistency, discard all partial results. A retry MUST enter a new RO-UoW and establish a new snapshot from the beginning.

## 3. Snapshot lifecycle contract

The owning RO-UoW contract MUST define the following lifecycle semantics.

### 3.1 Entry and establishment

- UoW entry MUST either establish a usable read context or fail before returning a usable UoW.
- The first authoritative read that establishes the database snapshot MUST be defined explicitly by the adapter contract.
- No authoritative value may be captured before that point and then treated as belonging to the snapshot.
- The ledger head, including sequence/hash and required integrity metadata defined by AUTH-31.2.3 and the ledger owner, MUST be read after snapshot establishment and through the same UoW.
- The UoW MUST expose whether it is active and whether its snapshot/transaction has been invalidated, to the extent required for the application layer to fail closed.

### 3.2 Stable lifetime

The snapshot MUST remain stable across all required reads until the verification attempt completes or fails. The adapter contract must explain how concurrent commits are observed during this lifetime.

A concurrent append/update committed after the snapshot boundary MUST NOT become visible to only some reads in the current attempt. A later attempt may observe it by acquiring a new snapshot.

No long-lived snapshot may be retained across user interaction, network waits, process launch, or unrelated workflow stages. The verification read should be bounded to the operation; no arbitrary duration or timeout value is introduced here.

### 3.3 Exit and invalidation

- Normal completion closes the RO-UoW and releases its read resources.
- Exceptions, connection loss, transaction abort, or adapter-reported consistency loss make the attempt non-authoritative.
- The application layer MUST NOT continue with cached records after invalidation.
- A failed read MUST NOT be converted into an empty collection, missing record, successful end-of-pagination, or negative verification result.
- Close failure MUST be surfaced according to the owning error contract; it must not turn a partial read into success.

## 4. Required read-set and repository enlistment

The exact set is predicate-driven, but every required reader MUST be enlisted in the same RO-UoW. The minimum read set for the admitted Launch case is:

| Read set | Required facts | Same-snapshot requirement | Current contract disposition |
|---|---|---|---|
| Evidence | Immutable identity, type/source, task/attempt association and predicate fields | Yes | EvidenceRepository.get is named in prior design; enlistment and snapshot binding need explicit definition |
| Attempt | Identity, task association and required lifecycle facts | Yes | AttemptRepository.get is named; same-task check must use this snapshot |
| Task / revision | Task identity/state and exact revision/binding facts | Yes | TaskRepository.get is named; exact revision readers/fields remain owner-defined |
| Audit events | Complete ordered ledger scan through captured snapshot head | Yes | AUTH-31.2.3 defines semantics; RO-UoW audit reader gap remains open |
| Ledger head / integrity | Head sequence/hash and metadata required to prove completeness | Yes | No current port is assumed; owner contract required |
| Transaction groups | Metadata required for event hash/group validation, membership, count/ordinal and same-UoW proof | Yes | Physical table existence is not a read port |
| Projections | Relevant projections and source/version facts used by the predicate | Yes | ProjectionRepository getters are named; exact read-set and source alignment need definition |
| Additional authoritative facts | Only facts required by an approved per-type predicate | Yes | Must be named by the predicate owner; no generic unrestricted reader is implied |

This matrix does not authorize adding fields, tables, repository methods, SQL, indexes, or migrations. It states the consistency property that any approved implementation must satisfy.

### 4.1 Repository binding

The owning architecture contract MUST state how repositories receive and retain the active UoW/connection context. Observable guarantees must include:

- all enlisted repository reads use the same underlying read transaction/snapshot;
- repository methods cannot silently escape to a separately managed connection;
- repositories do not commit, rollback, or close the UoW independently;
- no repository returns a result assembled from mixed snapshots;
- a repository cannot mutate persistent state through this read interface;
- the caller can detect that the UoW is no longer valid.

This document does not select constructor injection, context parameters, ambient context, or another concrete binding mechanism. That is an M2.9.3 architecture-owner decision.

### 4.2 Read-set completeness

The verifier MUST know that it has read every record class required by the approved predicate before claiming success. An omitted reader, unsupported record type, inaccessible projection, missing transaction metadata, or unknown dependency is not equivalent to “not applicable”.

The predicate owner must enumerate required reads and their authoritative source. The verifier MUST NOT widen the read set by guessing from similarly named columns or projections.

## 5. Cross-record relationship validation

All relationship checks MUST use records read from the same snapshot.

At minimum, the Launch predicate must validate the already-approved exact relationships:

1. Evidence.task_id equals the associated Attempt.task_id;
2. the unique candidate event's envelope task_id and execution_attempt_id equal the Evidence association;
3. the event and Evidence facts satisfy the owning transaction-group and same-UoW contract;
4. Task and required revision/binding facts are the exact authoritative objects referenced by Evidence/Attempt/event;
5. each projection used by the predicate is consistent with its authoritative source under the owning projection contract.

Independent foreign-key existence is not proof that two records belong to the same task or transaction. A projection value is not a substitute for its authoritative source record. Similar timestamps, adjacent sequence numbers, matching task IDs alone, or cached state MUST NOT be used to infer a shared transaction.

If a required relationship cannot be proved from the same snapshot and owning metadata, the result is UNVERIFIABLE or the corresponding explicit fail-closed disposition. It is not repaired, inferred, or silently ignored.

## 6. Ledger head, event pages, and transaction metadata

AUTH-31.2.3 defines the event-resolution scan boundary. This document adds the cross-reader consistency requirement:

- snapshot acquisition precedes ledger-head capture;
- ledger head and all event pages are read through the same RO-UoW;
- transaction/group metadata required for each event is read through that same RO-UoW;
- event integrity validation uses metadata belonging to the same snapshot;
- the final event at the captured head and head metadata agree under the ledger owner's integrity contract;
- no event page may be fetched through an independent read transaction.

A page that is complete in isolation is not authoritative if the ledger head or transaction metadata was read from another snapshot.

Transaction group validation MUST use the owning M2.9.6 definitions for group identity, event count, ordinal/order, hash inputs, and commit boundary. Until those definitions are exposed as same-snapshot read capabilities, the verifier cannot claim TX-01/TX-02 closure.

## 7. Projection consistency

Projections are derived state and MUST NOT be treated as interchangeable with authoritative source records.

For each projection consulted by the predicate, the owning contract MUST define:

- which authoritative source event/record set it represents;
- the version, sequence, watermark, or other source-position fact (if any) used to establish freshness;
- how it is read within the same snapshot;
- how stale, missing, partially updated, or internally inconsistent state is detected;
- whether a mismatch is a verification failure, unverifiable condition, or another explicit disposition;
- whether the projection is required for the predicate at all.

This document does not invent a projection watermark field or require one where the architecture has not defined it. If the owning projection contract cannot prove alignment with the authoritative source state required by the predicate, the verifier MUST NOT accept the projection as proof.

The verifier MUST NOT rebuild, repair, advance, or otherwise mutate projections during a read-only verification attempt. Projection rebuild/recovery belongs to its separately owned workflow.

## 8. Concurrency and isolation behavior

| Concurrent activity | Required behavior for an in-flight verification |
|---|---|
| New audit event appended after snapshot acquisition | Not visible to the current snapshot; a new attempt may observe it |
| Task/projection update committed after snapshot acquisition | Current attempt sees the snapshot-consistent prior state, or fails if the adapter cannot guarantee that |
| Transaction metadata committed with a new event | Neither may be partially mixed into the current snapshot |
| Projection rebuild/repair starts concurrently | Current attempt must not observe a mixed generation; otherwise fail closed |
| Database connection/snapshot is lost | Discard partial results; return unavailable/unverifiable under owner mapping |
| Writer is blocked or database reports busy | Do not bypass the RO-UoW with a second connection; follow explicit retry/error policy |
| New snapshot acquired for retry | Re-read the complete required set; reuse no prior candidate |

The database adapter owner MUST document concrete SQLite transaction and connection semantics that deliver this behavior, including when the snapshot is established and what operations can invalidate it. No specific isolation pragma, journal mode, lock mode, busy timeout, or retry count is approved here.

A retry is a new application-level attempt, not continuation of a cursor under a changed snapshot.

## 9. Error and disposition mapping

These operation-level outcomes are not new global ReasonCodes, Evidence status values, event types, or persisted projection states.

| Condition | Required disposition | Must not be interpreted as |
|---|---|---|
| RO-UoW cannot be entered | UNAVAILABLE | empty read set / MISSING |
| Snapshot cannot be established | UNAVAILABLE or UNVERIFIABLE per owner taxonomy | successful snapshot |
| Required repository not enlisted | UNVERIFIABLE | optional data |
| Repository escapes snapshot | UNVERIFIABLE | same-UoW proof |
| Snapshot invalidated during read | UNAVAILABLE | partial success |
| Required row absent in complete valid snapshot | Predicate-specific missing disposition | database error |
| Transaction metadata absent/inconsistent | UNVERIFIABLE / integrity failure per ledger owner | valid event |
| Projection stale/inconsistent | Explicit projection disposition; never verified by default | authoritative source truth |
| Cross-record association mismatch | INVALID_ASSOCIATION or owning explicit disposition | repairable lookup hint |
| Read-only boundary violated | UNAVAILABLE / integrity incident per owner policy | successful verification |

MISSING is permitted only when the required lookup completed against a valid, complete, stable snapshot and the owning predicate defines absence as meaningful. A read failure is never MISSING.

None of these outcomes may directly write Evidence.verification_status. They do not authorize mapping failed to rejected, or vice versa.

## 10. Required owning-contract updates

The following owner actions are mandatory before implementation readiness can be reconsidered.

### 10.1 M2.9.3 — ReadOnlyUnitOfWork and repository architecture

The M2.9.3 owner MUST specify:

1. RO-UoW entry, snapshot establishment, lifetime, invalidation, and close semantics;
2. the single connection/transaction binding rule for all enlisted repositories;
3. how the RO-UoW exposes Evidence, Attempt, Task/revision, Projection, Audit Event, ledger-head, and required transaction-metadata readers;
4. how repository escape to a second connection is prevented or detected;
5. how read-only capability is enforced, including prohibition of lazy writes/repair;
6. error behavior when the connection, transaction, or snapshot is unavailable;
7. whether existing repository ports can be extended compatibly or require a separately reviewed owner change.

No new method name or signature is mandated. The owner must preserve existing naming and abstraction conventions and explicitly document any port additions.

### 10.2 M2.9.6 — Audit ledger and transaction-group read contract

The M2.9.6 owner MUST specify:

1. same-snapshot access to event pages and ledger head;
2. same-snapshot access to transaction/group metadata required for hash and group validation;
3. deterministic ordered/no-skip pagination and termination through the captured head;
4. transaction group identity, membership, count/ordinal and commit-boundary validation;
5. event hash and previous-hash validation inputs and failure reporting;
6. behavior for missing, duplicate, partial, unsupported, or corrupt transaction/event records;
7. how a reader distinguishes a complete valid ledger from an incomplete or unverifiable one.

M2.9.6 must not assume that a physical audit_transactions table automatically supplies a repository read capability.

### 10.3 Projection owners

Each projection owner consulted by the Launch predicate MUST document source alignment, same-snapshot reads, stale/missing/mismatch detection, and explicit disposition. If a projection is not required, the predicate owner must say so and remove it from the required read set through a reviewed decision.

### 10.4 Predicate / Evidence owner

The Launch Evidence predicate owner MUST maintain a closed read-set inventory: each predicate clause maps to an authoritative record, a repository/read capability, same-snapshot requirement, and failure disposition. A change to that inventory requires review; it cannot be inferred by implementation.

## 11. Required tests and acceptance evidence

The owning contracts must define tests for at least:

- all required repositories share one UoW and underlying snapshot;
- repository attempts to open an independent connection are rejected or detected;
- concurrent append after snapshot acquisition is excluded consistently;
- concurrent Task/Attempt/Evidence/projection changes do not create mixed reads;
- event and transaction metadata are read from the same snapshot;
- projection rebuild cannot expose mixed generations;
- snapshot invalidation during each read phase discards all partial results;
- UoW entry, snapshot establishment, read, and close failures are surfaced;
- missing required reader fails closed;
- complete valid absence is distinguishable from read failure;
- read-only calls cannot mutate or repair state;
- retry obtains a new snapshot and repeats the entire read set;
- no prior candidate, page cursor, or projection observation leaks into retry;
- exact association and transaction-group mismatch dispositions;
- empty ledger and captured-head boundary remain consistent with AUTH-31.2.3;
- no Evidence status transition or event append occurs during verification.

A passing unit test with fake repositories is not evidence that the real SQLite adapter provides snapshot consistency. Adapter-level integration tests must exercise actual connection/transaction behavior. Platform/database-mode limitations must be recorded.

## 12. Readiness impact

| Gate | Effect of AUTH-31.2.4 | Current status |
|---|---|---|
| LQ-01 event resolution semantics | AUTH-31.2.3 semantic closure retained | Semantics closed; operationally BLOCKED |
| LQ-02 consistent multi-record read | Required contract and owner actions defined | BLOCKED pending M2.9.3 closure and adapter proof |
| TX-01 same-UoW event/record/transaction proof | Same-snapshot transaction metadata read required | BLOCKED pending M2.9.6 + M2.9.3 |
| TX-02 group/projection/integrity mismatch | Explicit owner dispositions and projection alignment required | BLOCKED pending owner contracts |
| Launch Evidence verification | No implementation readiness granted | NOT READY / BLOCKED |

Completion of this document does not close the owning gaps. Owner documents must be revised, cross-reviewed, and verified before a later readiness review can change any gate.

## 13. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:

- implement or change ReadOnlyUnitOfWork, Repository, SQLite adapter, transaction, connection, snapshot, or isolation behavior;
- add or change repository methods, SQL, tables, columns, indexes, cursors, watermarks, projections, DDL, migrations, or database contents;
- select an SQLite pragma, journal mode, isolation level, locking mode, timeout, or retry count;
- authorize projection rebuild, ledger repair, event append, or historical record reinterpretation;
- allocate Evidence Profile IDs, Check IDs, record versions, or verifier versions;
- change Evidence verification status or map failed/rejected;
- execute fixtures, tests, or runtime behavior;
- start processes, activate Executors, issue/consume credentials, or change execution_enabled=false;
- inspect historical assets.

All Executors remain disabled. PR #102 must remain Open, Draft, and unmerged. WP00 E1 remains PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; ESU/OS security-maintenance remains a separate production security gate.

---

Documentation-only consistency contract closure. No code, schema, database, or tests are changed.
