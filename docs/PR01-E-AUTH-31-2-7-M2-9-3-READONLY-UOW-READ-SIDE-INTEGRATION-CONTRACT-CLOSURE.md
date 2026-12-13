# AUTH-31.2.7 — M2.9.3 ReadOnlyUnitOfWork Read-Side Integration Contract Closure

- Stage: PR01-E / AUTH-31.2.7
- Status: Design contract closure; documentation only
- Owning contract: M2.9.3 Host Layering and Interface Contracts
- Related decisions: AUTH-31.2.3 authoritative Launch Event resolution; AUTH-31.2.4 ReadOnlyUnitOfWork snapshot and consistency; AUTH-31.2.5 read-side gap register and ownership; AUTH-31.2.6 M2.9.6 audit-ledger read-side contract
- M2.9.3 source baseline: main, blob SHA 609df3545d13d8a7520f126a952f880d0e1c11e8
- PR target: #102, branch design/wp01-pr01-e-auth-08-authorization-schema-closure
- Safety baseline: execution_enabled=false; all Executors remain disabled

## 1. Purpose and decision

This document closes the M2.9.3 architecture-level contract for integrating the authoritative read set into one ReadOnlyUnitOfWork (RO-UoW). It translates the existing one-connection rule and the decisions in AUTH-31.2.4 and AUTH-31.2.6 into an explicit ownership, lifecycle, enlistment, capability, and failure contract.

**Decision:** one verification attempt owns exactly one RO-UoW. That RO-UoW owns one read connection and one stable logical database snapshot. Every authoritative reader used by the attempt—including task/revision, Evidence, Attempt, audit event pages, ledger head, transaction-group metadata, hash-profile metadata, and any required projections—must be enlisted in that same RO-UoW and must read through its connection/snapshot. No reader may open, retain, or switch to an independent connection or snapshot.

The existing M2.9.3 read-only interface separation, context-manager lifecycle, factory injection, one-connection rule, read-only connection/query_only intent, and no-commit boundary are retained. This document makes their consistency obligations explicit; it does not select an unverified SQLite mechanism or prescribe new Python Protocol signatures.

This closes the M2.9.3 architecture-level integration contract. It does **not** establish that the current adapter already implements the contract, that missing reader capabilities already exist, or that adapter integration tests have passed.

## 2. Scope and non-goals

In scope:
- RO-UoW ownership and lifecycle for a verification attempt;
- snapshot establishment and validity contract;
- single-connection enlistment for all required readers;
- read-only capabilities for Evidence, Attempt, exact Task revision/binding facts, audit events, ledger head, transaction metadata, and required projections;
- repository binding and prohibition of connection escape;
- complete read-set orchestration and cross-record relationship validation;
- valid absence versus incomplete/failed read semantics;
- invalidation, cleanup, retry, and failure disposition;
- adapter conformance and integration-test requirements;
- ownership handoff to the M2.9.6, projection, and predicate owners.

Out of scope:
- changing M2.9.2 physical schema, tables, columns, indexes, triggers, or migrations;
- defining new repository method names, Python Protocol signatures, cursor structures, SQL, or DTO fields;
- selecting sqlite pragmas, journal mode, transaction/isolation mode, lock mode, timeout, or retry count;
- changing M2.9.6 event, transaction-group, hash, or write-side append/commit semantics;
- changing Evidence schemas/status meanings or the admitted Launch predicate;
- implementing any reader, adapter, verifier, or database operation;
- running tests or claiming adapter conformance;
- authorizing any process creation, credential operation, Executor, or external side effect.

## 3. Existing M2.9.3 baseline retained

M2.9.3 §7 already establishes:
1. writable Repository Protocols do not own transactions;
2. read-only interfaces are separate Protocols and do not expose add/update/delete;
3. the current RO-UoW surface exposes tasks, results, projections, and legacy_results;
4. RO-UoW has context-manager entry/exit and no commit method;
5. Application Services receive a ReadOnlyUnitOfWorkFactory by dependency injection;
6. Infrastructure creates one SQLite connection on UoW entry and repositories share that connection;
7. read use cases use a read-only connection and query_only;
8. UoWs are not nested and Application Service owns the lifecycle;
9. __exit__ performs rollback/close cleanup and must not swallow exceptions;
10. RO-UoW does not expose commit, add, update, or delete.

The current read-only inventory remains:
- TaskReadRepository.get(task_id) -> TaskRecord | None;
- ResultReadRepository.list_for_task(task_id, limit);
- ProjectionReadRepository getters for task, authorization, attempt, result, and evidence projections;
- LegacyResultReader.get_for_task(task_id).

The writable TaskRepository, AttemptRepository, EvidenceRepository, and AuditEventRepository remain separate writable-side contracts. Their existence does not grant a verifier read access through RO-UoW. In particular, the writable AuditEventRepository's read_after(sequence_no, limit) must not be exposed to a verifier if that would also expose append capability.

## 4. Core RO-UoW invariants

Every conforming implementation MUST satisfy:

1. **One attempt, one UoW:** one verification attempt enters exactly one RO-UoW.
2. **One connection:** one Infrastructure-owned SQLite connection is created for that RO-UoW; every enlisted reader is bound to it.
3. **One stable snapshot:** all authoritative observations used by the attempt belong to one logical snapshot established by the adapter.
4. **Snapshot before facts:** no authoritative value captured before snapshot establishment may be treated as part of the attempt's read set.
5. **Head after establishment:** ledger head and related integrity metadata are read only after the snapshot boundary is established.
6. **Complete enlistment:** every reader required by the approved predicate is exposed through and enlisted in the active RO-UoW.
7. **Read-only capability:** the verifier receives no write-capable Repository, UnitOfWork, connection, cursor, or mutation API.
8. **No escape:** repositories cannot silently create or use a second connection, another transaction, another snapshot, or an out-of-band read.
9. **No lazy mutation:** reads cannot repair metadata, rebuild projections, append events, update access timestamps, or otherwise mutate persistent state.
10. **No mixed snapshots:** a result cannot be assembled from records observed under different snapshots.
11. **Failure is not absence:** failed, interrupted, incomplete, unsupported, or invalidated reads never become empty results, MISSING, or successful pagination termination.
12. **No cross-attempt reuse:** no record, head, page, cursor, candidate set, or integrity result is reused after an attempt fails or a retry begins.
13. **No nested UoW:** the application flow does not enter a second RO-UoW for any reader required by the same verification decision.
14. **Bounded lifecycle:** the snapshot is retained only for the bounded verification operation; not across user interaction, network waits, process launch, or unrelated workflow stages.

## 5. Lifecycle contract

### 5.1 Factory and entry

The Application Service obtains the RO-UoW from the injected ReadOnlyUnitOfWorkFactory. It does not instantiate a concrete SQLite adapter, connection, or repository.

Entering the RO-UoW MUST either:
- return a usable active read context whose connection and snapshot lifecycle are governed by the adapter contract; or
- fail before the Application Service can treat the UoW as usable.

A partially initialized UoW MUST NOT expose repositories as if they were ready. Entry/initialization failure is surfaced as an unavailable or unverifiable read attempt according to the owning error taxonomy; it is never an empty database result.

### 5.2 Connection ownership and snapshot establishment

Infrastructure owns the one connection for the entire RO-UoW lifetime. The concrete adapter contract MUST identify the first authoritative operation that establishes the stable snapshot and explain why all later enlisted reads observe that same snapshot.

The snapshot establishment point is adapter-defined and MUST be explicit. This document does not assume that connection creation alone, setting query_only, or entering a Python context manager necessarily establishes a stable database snapshot.

No task, Evidence, Attempt, projection, ledger head, event page, transaction metadata, or profile metadata may be captured before the adapter's defined snapshot-establishment point and then mixed into the verification read set.

The RO-UoW becomes application-usable only when:
- its one connection is ready under the approved adapter contract;
- the stable snapshot has been established;
- all exposed read repositories are bound to that connection/snapshot;
- the UoW can report active/invalid state as required for fail-closed behavior.

The adapter owner must document the concrete mechanism and its verified behavior. No pragma, journal mode, isolation name, lock mode, or snapshot API is selected here.

### 5.3 Stable lifetime

From snapshot establishment until normal completion or invalidation:
- every enlisted reader observes the same logical database state;
- a concurrent commit after the snapshot boundary does not leak into only some reads;
- event pages, captured head, transaction metadata, and profile metadata cannot be mixed across views;
- projections and source records used by the predicate cannot be observed at different commit points;
- a repository cannot refresh or replace its underlying connection/snapshot during the attempt.

The UoW MUST remain active for the full read set, relationship checks, ledger integrity validation, and candidate resolution. It MUST NOT remain open while waiting for a user, UI, network, Executor, process, or unrelated workflow.

### 5.4 Normal exit and cleanup

On normal completion, the Application Service exits the context. Infrastructure releases the snapshot/transaction resources and closes the single connection according to the adapter contract.

RO-UoW does not expose commit. Read-only cleanup must not create an application write transaction or persist an audit event. The existing M2.9.3 cleanup/rollback behavior is retained as applicable to the adapter's read context.

Cleanup must not swallow an application exception. If cleanup itself fails, the overall attempt cannot be promoted to success merely because earlier reads appeared complete. The owner-defined disposition must be surfaced.

### 5.5 Invalidation

The adapter/UoW MUST make snapshot/transaction invalidation observable to the application layer to the extent required to fail closed. Invalidation includes, at minimum, connection loss, read transaction abort, adapter-reported snapshot loss, or any condition under which the adapter can no longer guarantee that subsequent reads belong to the original snapshot.

After invalidation:
- no further read may contribute to a successful decision;
- previously read objects and pages are discarded for decision purposes;
- the application cannot continue using cached values;
- the attempt is unavailable/unverifiable under the error mapping;
- any retry begins from a new RO-UoW and repeats the entire read set.

## 6. Repository enlistment and connection binding

### 6.1 Binding rule

Every repository/read capability exposed by a RO-UoW MUST be constructed or bound as a member of that UoW and use its one connection and snapshot.

The M2.9.3 architecture owner must select and document the concrete binding mechanism. It may be constructor/instance binding or another reviewed mechanism consistent with the existing architecture, but it must provide observable guarantees that:
- a repository cannot be used as an independent session outside its owning UoW;
- a repository cannot silently open another connection;
- all read operations use the same active connection/snapshot;
- repository cleanup does not independently close the UoW connection;
- no reader can switch to a new connection after an exception and continue the same attempt;
- the application can identify invalid/inactive UoW use.

This document intentionally does not invent constructor arguments, context variables, ambient connection APIs, Protocol method signatures, or class names.

### 6.2 Connection escape prevention and detection

The adapter must prevent or detect:
- a repository factory creating its own connection during a read;
- a repository method calling a general connection factory;
- a helper performing an out-of-band SELECT;
- a lazy property fetching related data through a second connection;
- a reader using a cached connection from another UoW;
- a repository retaining a connection after its UoW exits;
- a repository silently reconnecting after connection loss.

A design-level statement that repositories “should share” a connection is not sufficient adapter evidence. The real adapter must be tested to demonstrate that all enlisted repositories are bound to the same UoW connection and that escape attempts are rejected or detected.

### 6.3 Capability separation

The verifier receives only read-side capabilities. It MUST NOT receive:
- writable Repository Protocols;
- writable UnitOfWork or UnitOfWorkFactory;
- the connection factory or a raw SQLite connection;
- direct access to SQL execution or cursor APIs;
- a generic infrastructure service capable of writing or repairing records.

The read-side interfaces remain separate from writable interfaces. No read-side type may inherit or expose append/add/update/delete/commit/rollback behavior.

The read-side audit event capability must be distinct from the writable AuditEventRepository. The fact that M2.9.6 currently defines read_after on the writable-side interface does not authorize exposing that combined interface to the verifier. A read-only projection/facade of the required event-reading semantics must be owned and reviewed without adding a write capability to RO-UoW. Its exact Protocol name and signature are deliberately left to the owning contract revision.

## 7. Required read-set enlistment

The exact read set is governed by the approved Launch predicate. For the currently admitted Launch Evidence case, the following record classes/capabilities are required by AUTH-31.2.3, AUTH-31.2.4, and AUTH-31.2.6. They must be enlisted in the same RO-UoW when the predicate requires their facts.

| Read capability | Required authoritative facts | Enlistment requirement | Current baseline |
|---|---|---|---|
| Task | Task identity and authoritative record | Same RO-UoW | TaskReadRepository exists |
| Task revision/binding | Exact immutable revision and required binding facts referenced by the predicate | Same RO-UoW; do not infer from current TaskRecord alone | Not currently exposed by RO-UoW |
| Evidence | Immutable Evidence identity, type/source, task/attempt association, and predicate-required facts | Same RO-UoW; use owning Evidence record contract | Writable EvidenceRepository exists; read-only capability absent |
| Attempt | ExecutionAttempt identity, task association, and predicate-required lifecycle facts | Same RO-UoW; same-task checks use this read | Writable AttemptRepository exists; read-only capability absent |
| Audit events | Complete ordered event prefix from sequence 1 through captured head | Same RO-UoW; conform to AUTH-31.2.6 | Writable AuditEventRepository has read_after; no separate RO enlistment |
| Ledger head | Captured sequence/hash and required installation/genesis metadata | Same RO-UoW; read after snapshot establishment | No RO capability currently exposed |
| Transaction groups | Group identity/purpose/count/sequence range/time and complete event membership proof | Same RO-UoW; conform to AUTH-31.2.6 | No RO capability currently exposed |
| Hash profiles | Genesis/profile metadata needed to validate every event through captured head | Same RO-UoW | No RO capability currently exposed |
| Projections | Only predicate-required projections and their source-alignment facts | Same RO-UoW; derived data never replaces authoritative source | ProjectionReadRepository exists; exact predicate read set/source proof incomplete |
| Legacy results | Only if an approved predicate explicitly requires legacy data | Same RO-UoW | LegacyResultReader exists |

The table defines required capabilities and facts, not new physical fields or method signatures. The predicate owner must keep the read-set inventory closed and clause-driven. No reader may be added merely because a similarly named field or table exists.

### 7.1 Exact Task revision and binding

TaskReadRepository.get(task_id) returns TaskRecord and does not, by itself, prove that the exact immutable TaskRevision or policy/binding facts required by a predicate have been read.

The owning contract must expose a read-only capability sufficient to resolve the exact revision/binding references already defined by the Task and policy contracts. The implementation must not guess a revision from current_revision, infer a binding from a projection, or substitute a newer revision when the predicate refers to a specific revision.

The exact identity and relationship rules come from the existing owning contracts. This document does not add a TaskRevision field, new binding digest, or repository signature.

### 7.2 Evidence and Attempt

Evidence and Attempt are authoritative records, not projections. Their read-only capabilities must return the existing owning record types or reviewed immutable read representations that preserve the existing semantics.

The verifier must be able to establish the approved association using records from the same snapshot:
- Evidence task association and Attempt task association agree;
- Evidence's attempt association is the exact attempt under review where the owning Evidence contract requires it;
- the event envelope task_id and execution_attempt_id agree with the Evidence association;
- the event satisfies the exact admitted event type/version and Host-authority constraints.

No relationship may be inferred from matching timestamps, adjacent sequence numbers, a projection alone, or a record read from another UoW.

### 7.3 Audit event, ledger head, transaction group, and profile readers

These capabilities must be enlisted as one logical ledger read set under AUTH-31.2.6:
- capture head only after snapshot establishment;
- read all event pages bounded by that captured head;
- validate strict sequence continuity and terminal event/head agreement;
- read transaction metadata and prove complete membership for every group;
- read genesis/hash-profile metadata required to verify the event chain;
- classify incomplete or invalid reads according to the M2.9.6 FAIL/UNVERIFIABLE contract.

The reader must not expose append or other writable operations. M2.9.6 read_after(sequence_no, limit) alone does not satisfy the RO-UoW contract and must not be treated as proof of bounded completeness or snapshot enlistment.

### 7.4 Projections

ProjectionReadRepository remains a read-only capability. A projection may be included only when the approved predicate requires it. Every included projection must be checked against its authoritative source and the captured snapshot under the projection owner's contract.

A missing, stale, ahead-of-head, or mismatched projection cannot prove that an authoritative event or record is absent. A projection cannot replace Evidence, Attempt, Task revision, event, ledger head, or transaction metadata. Projection rebuilding/repair is prohibited in the verification read path.

## 8. Application orchestration and read-set completeness

The Application Service owns the verification attempt and orchestrates reads in this logical order:

1. obtain and enter exactly one RO-UoW;
2. ensure the UoW has established its stable snapshot and is active;
3. capture the ledger head through the enlisted read capability;
4. read the predicate-required Task/revision/binding, Evidence, Attempt, and projection facts through the same UoW;
5. read the complete bounded event prefix and its transaction-group/hash-profile metadata through the same UoW;
6. validate record associations, exact event matching, transaction membership, hash/head integrity, and any required projection source alignment;
7. classify the result only after every required read and validation has completed;
8. exit the RO-UoW and surface any read/close failure according to the owning error contract.

This is a logical dependency order, not a prescribed SQL execution order or new API call sequence. The concrete owner contracts may define internal ordering required to establish the snapshot, but they may not violate the snapshot-before-head and same-UoW invariants.

The verifier MUST know that every predicate clause has a corresponding authoritative reader and that the required read completed. An absent reader, unsupported fact, omitted read, or unknown predicate dependency is not equivalent to “not applicable.”

A successful decision requires all of:
- active, valid RO-UoW for the complete attempt;
- same-snapshot reads for all required records;
- complete ledger scan and valid head under AUTH-31.2.6;
- complete transaction-group and hash/profile integrity proof;
- exact association and event predicate checks;
- valid projection alignment for every projection actually required;
- no unhandled read, snapshot, or cleanup failure.

## 9. Absence, errors, invalidation, and retry semantics

### 9.1 Valid absence

A repository may return a valid absent value only when:
- the RO-UoW is active and its snapshot remains valid;
- the relevant read completed successfully on the enlisted connection;
- the owning repository contract defines absence as a valid outcome;
- the predicate explicitly defines the meaning of that absence.

Only then may the predicate map absence to its own missing disposition. A valid absence from one lookup does not prove completeness of a ledger scan or transaction-group read.

### 9.2 Read failure is not absence

The following are not valid absent results:
- connection or cursor failure;
- read exception;
- timeout or interrupted operation;
- unsupported schema or record version;
- malformed or incomplete result;
- repository escape or unknown connection identity;
- snapshot invalidation;
- unexpected early end of pagination;
- inability to establish the UoW;
- failure to read required transaction/profile metadata.

These conditions produce an unavailable/unverifiable attempt according to the owner taxonomy. They MUST NOT be mapped to None, an empty collection, MISSING, zero matches, a successful terminal page, or a negative verification result.

### 9.3 FAIL versus UNVERIFIABLE

The M2.9.6 distinction is retained:
- **FAIL** means a persisted integrity contradiction has been positively established, such as a sequence/hash mismatch, broken transaction group, duplicate identity where uniqueness is required, or inconsistent captured head.
- **UNVERIFIABLE** means required proof could not be completed, such as connection loss, read timeout, unsupported format, snapshot invalidation, missing adapter evidence, or incomplete read.

The exact classification for each ledger condition follows AUTH-31.2.6. Application-level mapping must preserve that distinction and must never map either state to PASS.

For non-ledger records, the owning repository/predicate contract defines the stable missing/invalid/error disposition. This document does not invent new domain error codes.

### 9.4 Retry

A retry is a new verification attempt:
- exit and discard the previous RO-UoW;
- discard all previously read records, pages, cursors, captured head, candidate set, and integrity results;
- enter a new RO-UoW;
- establish a new snapshot;
- repeat the complete read set from the beginning.

No page-level continuation under a new snapshot is permitted. No stale record or candidate from the failed attempt may be reused.

## 10. Required adapter conformance and integration evidence

The design contract is not proof of adapter behavior. Before this architecture can be considered implementation-ready, the owning adapter must provide real SQLite integration evidence for the following.

### 10.1 One-connection enlistment
- all RO-UoW read repositories use the same underlying connection;
- repository calls do not open secondary connections;
- a repository cannot outlive or be reused outside its owning UoW;
- attempts to escape through a general connection factory are rejected or detected;
- no read operation silently reconnects after connection loss;
- read-side capabilities expose no writable methods.

### 10.2 Snapshot establishment and concurrency
- the adapter identifies the operation that establishes the snapshot;
- all required reads after that point observe the same logical snapshot;
- a concurrent append after snapshot establishment is invisible consistently to every read in the current attempt;
- a retry under a new UoW may observe the later commit;
- no head/page/transaction metadata mixture across snapshots is possible;
- actual behavior is verified under the supported SQLite/platform configuration.

### 10.3 Lifecycle and failures
- entry failure does not expose a usable partial UoW;
- snapshot invalidation is observable;
- read failure is not returned as empty/None;
- close failure cannot turn a partial read into success;
- exception paths release the owned connection/resources;
- retry obtains a new connection/UoW/snapshot and re-reads the entire set.

### 10.4 Complete read-set integration
- Evidence and Attempt read-only capabilities are enlisted;
- exact Task revision/binding facts are read from the same snapshot;
- event pages, ledger head, transaction-group metadata, and hash-profile metadata are enlisted together;
- projection reads, if required, use the same snapshot;
- event and transaction metadata cannot be obtained through separate connections;
- verifier has no writable UnitOfWork or Repository capability.

Fake repositories and unit tests are useful for application behavior but are not evidence that the real SQLite adapter provides snapshot consistency. Adapter-level integration tests must exercise the actual connection and transaction behavior. Platform/database-mode limitations must be recorded. These are required tests; none are claimed to have been run in this stage.

## 11. Gap register impact and ownership

AUTH-31.2.5 remains the authoritative consolidated register. This document closes the **M2.9.3 design requirements** for the following items but does not claim implementation/adapter closure:

| Gap | AUTH-31.2.7 design disposition | Remaining evidence |
|---|---|---|
| G-02 one connection shared | Contract reaffirmed and made observable | Real adapter enlistment proof; remains PARTIAL |
| G-03 stable snapshot | Lifecycle and invalidation contract defined | Adapter mechanism and integration evidence; remains OPEN |
| G-04 Evidence reader | Required read-only capability and enlistment defined | Owning type/port integration and adapter tests; remains OPEN |
| G-05 Attempt reader | Required read-only capability and enlistment defined | Owning type/port integration and adapter tests; remains OPEN |
| G-06 exact Task revision/binding | Required facts and no-inference boundary defined | Owning read capability and adapter tests; remains OPEN |
| G-07 Audit Event reader | Separate read-only enlistment requirement defined | M2.9.6/M2.9.3 owner integration; remains OPEN |
| G-08 ledger head | Same-snapshot post-establishment capture defined | Actual reader integration and adapter evidence; remains OPEN |
| G-10 transaction metadata | Same-snapshot group reader requirement defined | Actual reader integration and adapter evidence; remains OPEN |
| G-14 invalidation/error distinction | Lifecycle and failure mapping defined | Adapter observability and fault-injection evidence; remains OPEN |
| G-15 adapter evidence | Required integration evidence enumerated | Tests must be implemented and passed; remains OPEN |

Ownership:
- **M2.9.3 owner:** owns RO-UoW lifecycle, one-connection binding, read-only capability exposure, Evidence/Attempt/Task revision reads, invalidation observability, and adapter evidence.
- **M2.9.6 owner:** owns event/head/group/profile reader semantics and consistency with AUTH-31.2.6; co-owns their RO-UoW integration with M2.9.3.
- **Projection owners:** define source alignment, freshness, missing/mismatch dispositions for each projection required by the predicate.
- **Predicate/Evidence owner:** maintain clause-to-reader read-set traceability and exact missing/error disposition.
- **Cross-review:** verify no writable capability or second connection is reachable from the verifier.

## 12. Readiness impact

AUTH-31.2.7 closes the M2.9.3 architecture-level contract definition for one-snapshot, one-connection read-side integration.

It does not close:
- G-02 adapter proof;
- G-03 snapshot implementation proof;
- G-04/G-05/G-06 actual reader implementation/integration;
- G-07/G-08/G-10 actual ledger reader integration;
- G-14 runtime invalidation/error evidence;
- G-15 adapter integration tests;
- G-13 projection source alignment;
- G-16 predicate read-set traceability;
- LQ-02, TX-01, TX-02 implementation/adapter readiness.

Launch Evidence verification remains **NOT READY / BLOCKED**. No runtime verification may be treated as ready solely because the design contract is now documented.

## 13. Acceptance criteria for AUTH-31.2.7

- [x] Existing M2.9.3 one-connection and read-only separation rules are preserved.
- [x] One verification attempt / one RO-UoW / one stable snapshot invariant is explicit.
- [x] Snapshot establishment must be adapter-defined and precede all authoritative reads.
- [x] All predicate-required readers are required to be enlisted in the same RO-UoW.
- [x] Evidence, Attempt, exact Task revision/binding, event, ledger head, transaction group, profile, and required projection read capabilities are accounted for.
- [x] Read-side audit capability is kept separate from writable append capability.
- [x] Connection escape prevention/detection and repository lifetime boundaries are explicit.
- [x] Valid absence is distinguished from failed/incomplete read.
- [x] Invalidation, cleanup, and new-snapshot retry semantics are explicit.
- [x] Adapter integration evidence requirements are enumerated without claiming tests passed.
- [x] No new method signatures, SQL, schema fields, indexes, migrations, pragmas, journal modes, or isolation names are invented.
- [x] No implementation, database operation, test execution, or Executor activation is authorized.
- [x] Launch Evidence remains NOT READY / BLOCKED pending adapter, projection, and predicate closure.

Completion means the M2.9.3 read-side integration contract is documented. It does not mean the current implementation satisfies it.

## 14. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- edit the M2.9.3 main-branch source document;
- change M2.9.2 schema, database, migrations, or persisted data;
- add or modify Python classes, Protocols, method names/signatures, DTOs, SQL, indexes, or connection APIs;
- select SQLite pragma, journal mode, isolation level, transaction mode, lock mode, timeout, or retry count;
- implement or execute readers, verifiers, adapters, or tests;
- repair or rebuild projections or ledger metadata;
- alter M2.9.6 append/commit or transaction-group write semantics;
- change Evidence verification status or Launch predicate semantics;
- authorize process creation, credential issuance/consumption, Executor activation, or external side effects;
- change execution_enabled=false or any Executor disabled state;
- merge PR #102, close it, or change its Draft status.

PR #102 remains Open, Draft, and unmerged. All Executors remain disabled.

---

AUTH-31.2.7 design contract closure. Documentation only; no implementation, schema, database, or test execution.
