# PR01-E AUTH-31.2.5 — M2.9.3 / M2.9.6 Existing Contract Gap Register and Ownership Assignment

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: source-contract cross-check completed; read-side closure remains BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.4 — ReadOnlyUnitOfWork Snapshot and Consistency Contract Closure
- Baseline: M2.9.3 and M2.9.6 on main, cross-checked against AUTH-31.2.3 and AUTH-31.2.4
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and decision

This document compares the already-approved M2.9.3 Host layering/port contract and M2.9.6 audit-event/transaction-coordinator contract against the read-side requirements for the admitted Launch Evidence verification case.

The result is a bounded gap register and an ownership assignment. It does not reopen settled write-side contracts, invent repository signatures, or authorize implementation.

**Decision:** retain the existing M2.9.3 separation between writable and read-only ports, retain the existing one-connection-per-UoW rule, and retain M2.9.6's append/transaction-group model. Close the remaining read-side gaps by owner-authored contract revisions, reviewed together against AUTH-31.2.3 and AUTH-31.2.4.

The current documents establish useful foundations but do not yet prove that all required Launch Evidence records can be read from one stable snapshot. Therefore LQ-02 and TX-01/TX-02 remain BLOCKED, and Launch Evidence verification remains NOT READY.

## 2. Source baseline and scope

The following source documents were fetched from the repository's main branch and compared with the current PR #102 design record:

| Source | Main-branch blob SHA | Relevant scope |
|---|---|---|
| docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md | 609df3545d13d8a7520f126a952f880d0e1c11e8 | Repository Protocols, read-only ports, UoW lifecycle and connection ownership |
| docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md | 830d6a50c7bcc0022e3da00036134b1967e182ab | AuditEventRepository, event ledger, transaction groups, projections, integrity checks |
| AUTH-31.2.3 | Existing PR #102 document | Authoritative launch-event resolution and complete scan semantics |
| AUTH-31.2.4 | Existing PR #102 document | Single stable snapshot requirement across the required read set |

The M2.9.3 and M2.9.6 source documents are on main. This register does not modify them and does not imply that PR #102 changes have been merged into main.

The scope is limited to the admitted use case: EvidenceType=launch, source_type=native_host, event execution.start_failed@1. It does not define read contracts for the other seven Evidence types.

## 3. Existing M2.9.3 contract — what is already closed

M2.9.3 §7 establishes the following:

1. Writable Repository Protocols do not own transactions.
2. Read-only interfaces are separate Protocols and do not expose add/update/delete operations.
3. ReadOnlyUnitOfWork currently exposes tasks, results, projections, and legacy_results.
4. ReadOnlyUnitOfWork has context-manager entry/exit and no commit method.
5. Application Services receive a ReadOnlyUnitOfWorkFactory through dependency injection.
6. Infrastructure creates one SQLite connection on UoW entry; repositories share that UoW connection and must not create their own connections.
7. Read use cases use a read-only connection and query_only.
8. UoWs may not be nested; the Application Service owns the lifecycle.
9. __exit__ performs rollback/close cleanup and must not swallow exceptions.
10. The read-only UoW does not expose commit, add, update, or delete.

These provisions are retained. AUTH-31.2.4 does not replace them with a new transaction model.

### 3.1 M2.9.3 read-only port inventory

The current ReadOnlyUnitOfWork surface contains:

- TaskReadRepository.get(task_id) -> TaskRecord | None;
- ResultReadRepository.list_for_task(task_id, limit);
- ProjectionReadRepository getters for task, authorization, attempt, result, and evidence projections;
- LegacyResultReader.get_for_task(task_id).

The current writable UoW separately exposes TaskRepository, AttemptRepository, EvidenceRepository, AuditEventRepository and other writable repositories. A writable repository's existence does not make it available through ReadOnlyUnitOfWork.

### 3.2 What M2.9.3 does not yet establish

The existing text does not fully specify:

- how a stable SQLite read snapshot is established, including the exact lifecycle point at which its view becomes fixed;
- how the active snapshot's validity/invalidation is represented to the application layer;
- how a read-only verifier reads immutable EvidenceRecord and ExecutionAttempt records through read-only ports;
- how a task's exact immutable revision/binding facts are read;
- how AuditEventRepository read operations are enlisted in ReadOnlyUnitOfWork;
- how ledger head metadata and audit_transactions rows are read through the same read-only connection;
- how repository escape to another connection is prevented or detected at runtime/adapter level;
- how a caller distinguishes a complete, valid end-of-read from a repository/connection failure.

The current statement “read-only connection and query_only” is a read-only capability rule. By itself it does not specify the snapshot boundary, cross-repository snapshot identity, or required read-set completeness.

## 4. Existing M2.9.6 contract — what is already closed

M2.9.6 establishes the following write-side and integrity facts:

1. AuditEventRepository has append(events) and read_after(sequence_no, limit) signatures.
2. TransactionCoordinator is an Infrastructure-internal component; it is invoked by append() inside the current writable UoW transaction.
3. UnitOfWork.commit() commits the existing transaction; it does not append events a second time.
4. Transaction groups are represented by audit_transactions and audit_events, with expected event count, first/last sequence, transaction ordinal and contiguous sequence requirements.
5. A transaction group cannot span SQLite commits; missing transaction rows or partial groups are invalid.
6. The ledger head is maintained in installation metadata and must agree with the last event.
7. Projections are derived read models; audit_events remain authoritative facts.
8. Projection reducers consume events in strict sequence_no order.
9. Integrity checking includes event sequence/hash continuity, schema support, transaction-group completeness, metadata head agreement, and projection last_event_id/last_sequence_no references.
10. Integrity checking defines UNVERIFIABLE for unreadable databases, unsupported versions, lock timeout, missing schemas, or incomplete checks.
11. M2.9.6 §10.2 describes a read-only snapshot preflight and a snapshot_head before a later, separate write-side recheck for integrity-check event recording.

These provisions are retained. This register does not change transaction append order, hash construction, transaction-group write semantics, or projection rebuild authority.

## 5. M2.9.6 read-side gaps

The existence of AuditEventRepository.read_after(sequence_no, limit) does not by itself establish a complete authoritative read API for Launch Evidence verification.

The current contract does not specify, for the read-only verification use case:

- a ledger-head read capability available inside ReadOnlyUnitOfWork;
- that the head and all event pages are obtained through one fixed read snapshot;
- an explicit upper-bound/head parameter or equivalent guarantee that the scan is bounded to the captured head;
- deterministic ordering, no-skip behavior, and termination semantics as observable read guarantees;
- a way to distinguish an empty terminal page from an unavailable/failed read;
- a read-only transaction-group metadata capability;
- a same-snapshot proof that each event's transaction row, count, ordinal, first/last sequence, and recorded_at metadata are the rows belonging to the observed event group;
- a read-side contract for verifying the installation metadata head against the final event and transaction metadata;
- a read-only event/transaction reader that is actually enlisted in the same ReadOnlyUnitOfWork as Evidence, Attempt, Task and projections.

M2.9.6's write-side transaction coordinator validation does not automatically provide the corresponding read-side repository capability. Likewise, a physical audit_transactions table does not itself prove that an application-level reader exists or shares the active read snapshot.

## 6. Consolidated gap register

Disposition meanings:

- CLOSED: explicitly established by the current owning contract.
- PARTIAL: a related rule exists, but the Launch verification guarantee is not fully specified.
- OPEN: no sufficient owning read-side contract is present.
- BLOCKED: cannot be claimed until the named owner closes and verifies the gap.

| ID | Requirement | Existing evidence | Gap / required closure | Owner | Status |
|---|---|---|---|---|---|
| G-01 | Separate read-only ports without write methods | M2.9.3 §7.1 | Preserve existing split; no new action unless owner revision exposes a write capability | M2.9.3 | CLOSED |
| G-02 | One SQLite connection shared by repositories in a UoW | M2.9.3 §7.2 | Adapter must prove all required read ports are bound to that same connection | M2.9.3 | PARTIAL |
| G-03 | Stable snapshot establishment and lifetime | M2.9.3 §7.2 says read-only connection/query_only | Define snapshot establishment point, stable lifetime, invalidation and concurrent-commit visibility | M2.9.3 | OPEN |
| G-04 | EvidenceRecord read capability in RO-UoW | M2.9.3 has writable EvidenceRepository; RO-UoW lacks EvidenceReadRepository | Define read-only Evidence reader using existing owning record contract | M2.9.3 | OPEN |
| G-05 | ExecutionAttempt read capability in RO-UoW | M2.9.3 has writable AttemptRepository; RO-UoW lacks AttemptReadRepository | Define read-only Attempt reader and same-task validation inputs | M2.9.3 | OPEN |
| G-06 | Exact Task revision/binding read capability | RO TaskReadRepository exposes TaskRecord.get only | Define how exact revision and required binding facts are read without inferring from current task state | M2.9.3 | OPEN |
| G-07 | Audit Event read capability enlisted in RO-UoW | M2.9.6 defines read_after on AuditEventRepository; RO-UoW does not expose it | Define read-only event reader enlistment and same-snapshot binding | M2.9.3 + M2.9.6 | OPEN |
| G-08 | Ledger head read in the same snapshot | M2.9.6 write path reads installation metadata head; integrity preflight records snapshot_head | Define read-side access and guarantee that head is captured after snapshot establishment | M2.9.6 + M2.9.3 | OPEN |
| G-09 | Bounded complete event pagination | M2.9.6 read_after(sequence_no, limit); AUTH-31.2.3 requires complete scan to captured head | Specify stable upper bound, strict order, no-skip, terminal condition, page validation and failure semantics | M2.9.6 | OPEN |
| G-10 | Transaction-group metadata read capability | M2.9.6 defines write and integrity invariants for audit_transactions | Define same-snapshot read of group identity, expected count, ordinal, sequence range and recorded_at metadata | M2.9.6 + M2.9.3 | OPEN |
| G-11 | Event-to-transaction membership proof | M2.9.6 requires group integrity on writes and checks it during integrity scan | Define exact read-side checks joining each event to its transaction group without cross-snapshot inference | M2.9.6 | OPEN |
| G-12 | Ledger head / final event / hash continuity proof | M2.9.6 defines metadata head and hash-chain invariants | Define read-side proof against captured head and behavior for missing, mismatched or corrupt metadata | M2.9.6 | OPEN |
| G-13 | Projection source alignment | M2.9.6 identifies projections as derived and stores last_event_id/last_sequence_no | Define per-projection freshness/source-alignment check or explicitly exclude projection from the Launch predicate | Projection owners + predicate owner | PARTIAL |
| G-14 | Snapshot invalidation and error distinction | M2.9.3 __exit__ cleanup; M2.9.6 UNVERIFIABLE classification | Define observable invalidation/error behavior; never convert read failure to MISSING or terminal page | M2.9.3 + M2.9.6 | OPEN |
| G-15 | Adapter-level evidence for consistency | M2.9.3/M2.9.6 describe design-level rules/tests | Define actual SQLite adapter integration tests for snapshot behavior and concurrent commits | M2.9.3 | OPEN |
| G-16 | Read-set inventory for Launch predicate | AUTH-31.2.3/31.2.4 define semantic read set | Map each predicate clause to one owning reader, same-snapshot requirement and fail-closed disposition | Predicate / Evidence owner | PARTIAL |

No gap above is closed merely because a similarly named writable repository, physical table, projection, or write-side invariant exists.

## 7. Ownership assignment and required deliverables

### 7.1 M2.9.3 owner — ReadOnlyUnitOfWork and adapter consistency

The M2.9.3 owner is accountable for G-02 through G-06, G-14 and G-15, and co-accountable for G-07/G-08/G-10.

Required deliverable: a focused M2.9.3 contract revision that defines:

1. ReadOnlyUnitOfWork snapshot lifecycle: entry, snapshot establishment point, stable lifetime, invalidation and close behavior;
2. one-connection enlistment for every read repository exposed by the RO-UoW;
3. read-only access to the authoritative Evidence, Attempt and Task/revision records required by the approved Launch predicate;
4. read-only enlistment of event, ledger-head and transaction-metadata readers once their owning semantics are defined by M2.9.6;
5. prohibition/detection of out-of-band repository connections and lazy writes;
6. error mapping that distinguishes valid absence from failed/incomplete reads;
7. adapter-level SQLite integration-test requirements.

The owner may choose the concrete binding mechanism consistent with the existing architecture. This register does not mandate new Python method names or signatures.

### 7.2 M2.9.6 owner — Audit ledger and transaction-group read contract

The M2.9.6 owner is accountable for G-09, G-11 and G-12, and co-accountable for G-07, G-08, G-10 and G-14.

Required deliverable: a focused M2.9.6 read-side contract revision that defines:

1. a ledger-head observation available through the active read-only UoW;
2. event pagination from a defined starting point through the captured head, with deterministic order, no skipped sequence, stable termination and explicit read-failure distinction;
3. how the existing read_after(sequence_no, limit) semantics are constrained or supplemented without silently assuming its current signature proves completeness;
4. same-snapshot transaction-group metadata reads;
5. exact event-to-transaction membership and expected_event_count / ordinal / first_sequence / last_sequence consistency checks;
6. head sequence/hash, final event and event-chain integrity checks;
7. missing, duplicate, partial, corrupt, unsupported and unavailable data dispositions;
8. adapter/repository integration-test cases for pages and transaction metadata sharing the same snapshot.

The owner must preserve the existing write-side append/commit sequence and transaction-group invariants.

### 7.3 Projection owners — derived-state alignment

Projection owners are accountable for G-13.

Required deliverable: for each projection actually used by the Launch predicate, define its authoritative source, last_event_id/last_sequence_no interpretation, same-snapshot read, stale/missing/mismatch behavior and whether it is required. If the predicate does not need a projection, record that exclusion explicitly through predicate-owner review.

No new watermark field or projection schema change is assumed.

### 7.4 Launch Evidence predicate / Evidence owner

The predicate owner is accountable for G-16 and co-accountable for G-13.

Required deliverable: a closed read-set traceability table mapping each Launch predicate clause to:

- authoritative record/fact;
- owning contract and repository reader;
- same-snapshot requirement;
- exact association/integrity check;
- fail-closed disposition;
- required fixture/integration test.

The owner must not widen the predicate based on convenient available fields or infer relationships from timestamps, sequence proximity, or projection presence.

## 8. Required closure sequence

The following order minimizes circular contract changes:

1. **M2.9.6 read semantics first:** define the ledger head, bounded event scan, transaction metadata, group integrity and failure outcomes. Do not add code.
2. **M2.9.3 RO-UoW integration second:** expose the owner-defined read capabilities through the single RO-UoW and define snapshot establishment/lifetime/invalidation and connection binding.
3. **Projection contract alignment third:** close source-alignment requirements for projections actually retained in the predicate; explicitly exclude unnecessary projections.
4. **Predicate traceability fourth:** update the Launch read-set inventory against the finalized owner contracts.
5. **Cross-review fifth:** verify that all required reads are available through one stable RO-UoW, and that the read-only verifier cannot access write ports.
6. **Readiness review last:** reconsider LQ-02/TX-01/TX-02 only after document closure and adapter-level test evidence exist.

This order is a design dependency sequence, not authorization to begin implementation.

## 9. Acceptance criteria for this gap register

This AUTH-31.2.5 stage is complete when:

- [x] M2.9.3 current RO-UoW surface is inventoried accurately.
- [x] Existing one-connection/read-only rules are preserved rather than discarded.
- [x] M2.9.6 existing event-read signature and write-side transaction-group guarantees are identified.
- [x] Missing ledger-head, bounded-scan and transaction-group read capabilities are distinguished from existing write-side guarantees.
- [x] Each gap has an accountable owner and a concrete deliverable.
- [x] Closure sequence and cross-review dependencies are defined.
- [x] No repository signature, SQL, schema field, index, migration, isolation pragma or runtime behavior is invented or authorized.
- [x] Launch Evidence remains NOT READY / BLOCKED pending owning-contract closure and adapter proof.

Completion means the gap inventory and ownership assignment are documented. It does not mean the gaps themselves are closed.

## 10. Readiness impact

| Gate | AUTH-31.2.5 outcome | Status |
|---|---|---|
| LQ-01 authoritative event resolution | AUTH-31.2.3 semantics retained | Operationally BLOCKED pending M2.9.6 read contract |
| LQ-02 consistent multi-record read | Existing M2.9.3 foundation identified; missing snapshot/read-set details assigned | BLOCKED |
| TX-01 same-UoW event/record/transaction proof | Missing same-snapshot transaction metadata reader assigned | BLOCKED |
| TX-02 group/projection/integrity mismatch | Owner-specific read dispositions assigned | BLOCKED |
| Launch Evidence verification | No implementation readiness granted | NOT READY / BLOCKED |

## 11. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:

- modify M2.9.3, M2.9.6, M2.9.2 or any other owning contract;
- add repository methods, Protocol fields, SQL, tables, columns, indexes, cursors, watermarks or migrations;
- select a SQLite pragma, journal mode, isolation level, locking mode, timeout or retry count;
- implement a read-only verifier, snapshot manager, ledger reader or projection validator;
- execute fixtures, tests, runtime behavior or database integrity operations;
- change Evidence status semantics or map failed to rejected;
- allocate Profile IDs, Check IDs or Evidence record versions;
- start processes, activate Executors, issue/consume credentials or change execution_enabled=false;
- inspect historical assets.

All Executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 remains PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; ESU/OS security-maintenance remains a separate production security gate.

---

Documentation-only gap register and ownership assignment. No code, schema, database or tests are changed.
