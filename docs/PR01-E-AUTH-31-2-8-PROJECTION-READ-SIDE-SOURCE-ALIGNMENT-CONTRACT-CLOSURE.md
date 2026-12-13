# AUTH-31.2.8 — Projection Read-Side Source Alignment Contract Closure

- Stage: PR01-E / AUTH-31.2.8
- Status: Design contract closure; documentation only
- Owners: M2.9.6 Projection Reducer / Rebuild contract; M2.9.3 ReadOnlyUnitOfWork read-side integration; Launch Predicate / Evidence owner
- Related decisions: AUTH-31.2.3 authoritative Launch Event resolution; AUTH-31.2.4 stable RO-UoW snapshot; AUTH-31.2.5 read-side gap register; AUTH-31.2.6 ledger read-side contract; AUTH-31.2.7 RO-UoW integration
- Source baselines:
  - M2.9.3 Host Layering and Interface Contracts, main blob SHA 609df3545d13d8a7520f126a952f880d0e1c11e8
  - M2.9.5 Authorization Confirmation and Credential Services, main blob SHA f31e936079ffc68a551e536a2fff756cebd29ae1
  - M2.9.6 Audit Event Store and Transaction Coordinator, main blob SHA 830d6a50c7bcc0022e3da00036134b1967e182ab
  - AUTH-31.2.5 read-side gap register and ownership, PR #102
  - AUTH-31.2.7 RO-UoW integration contract, PR #102
- PR target: #102, branch design/wp01-pr01-e-auth-08-authorization-schema-closure
- Safety baseline: execution_enabled=false; all Executors remain disabled

## 1. Purpose and decision

This document closes the projection-specific read-side contract: what projections represent, how a projection is aligned with its authoritative event source, how a projection is evaluated under the captured ledger snapshot, and when a projection may or may not participate in a verification predicate.

**Primary decision:** projections are derived read models, never authoritative evidence. A projection may support a predicate only when that predicate explicitly names the projection and its required facts, and only after the projection is proven aligned with its authoritative event source within the same ReadOnlyUnitOfWork snapshot. A projection cannot replace an authoritative record, a complete audit-ledger scan, transaction-group validation, or event matching.

**Launch Evidence decision:** none of the five projections (Task, Authorization, Attempt, Result, Evidence) is required to establish the AUTH-31.2.3 exact Launch Event uniqueness result. They are explicitly excluded from the Launch Event matching and uniqueness read set. The verifier uses authoritative Evidence/Attempt/Task facts as required by the approved association contract and the complete authoritative Audit Event ledger read set defined by AUTH-31.2.6. A projection may not be used to shortcut the full ledger scan, prove event absence, or decide uniqueness.

If a separate, independently approved predicate later requires a current business-state projection, that projection is an additional read and consistency check; it does not alter the Launch Event uniqueness rule and cannot weaken the authoritative read set.

## 2. Scope and non-goals

In scope:
- projection authority boundary and event-source ownership;
- the five existing projection families;
- per-projection source alignment requirements;
- last_event_id / last_sequence_no interpretation;
- projection freshness, staleness, absence, ahead-of-head, and mismatch dispositions;
- same-snapshot requirements under AUTH-31.2.4 / AUTH-31.2.7;
- Launch Evidence projection inclusion/exclusion decision;
- rebuild and correction boundary;
- projection-specific conformance and integration-test requirements;
- ownership handoff and remaining evidence.

Out of scope:
- changing M2.9.2 physical schema, columns, indexes, foreign keys, or migrations;
- inventing projection fields, source-event mapping tables, reducer APIs, SQL, or repository signatures;
- redefining any event schema, event payload, event meaning, or state machine;
- changing the existing reducer order or rebuild rules in M2.9.6;
- rebuilding, repairing, or writing projections;
- changing Evidence/Attempt/Task authoritative record semantics;
- changing the AUTH-31.2.3 exact event predicate or uniqueness algorithm;
- implementing readers/reducers or running tests;
- authorizing process creation, credentials, Executor activation, or external side effects.

## 3. Authority model

### 3.1 Authoritative facts versus derived state

M2.9.6 establishes:
- audit_events are authoritative historical facts;
- Task, Authorization, Attempt, Result, and Evidence projections are derived current read models;
- reducers consume events in strict sequence_no order;
- event_type@schema_version and the applicable domain state machine govern reduction;
- projection cursor fields last_event_id and last_sequence_no must advance monotonically;
- projection cursor references a real event relevant to that projected aggregate;
- projection mismatch is an integrity failure, not a reason to rewrite the event history.

M2.9.3 establishes separate read-only and writable projection interfaces. ProjectionReadRepository exposes only getters for the five projection families; writable ProjectionRepository additionally exposes save operations and must never be given to a verifier.

M2.9.5 confirms that authorization state is Host-owned and audit-event-backed, and that authorization and task projections are updated in the same UoW as their corresponding authoritative records/events. Extension UI state is not an authority source.

### 3.2 Projection cannot prove its own correctness

A projection row, including its cursor, cannot independently prove:
- that all relevant events were consumed;
- that no relevant event was omitted;
- that the referenced event belongs to the projected aggregate;
- that the projection state is the correct reduction of its event history;
- that the ledger prefix itself is complete or valid.

Those claims require comparison against the authoritative event source and the applicable reducer/state-machine contract. A cursor pointing to a real event is necessary but not sufficient.

### 3.3 Global ledger head versus aggregate projection cursor

The captured ledger head is a global ledger boundary. A projection cursor is the sequence of the last event relevant to one aggregate/projection, not necessarily the latest global event.

Therefore:
- projection.last_sequence_no MUST NOT be required to equal the global captured ledger head;
- projection.last_sequence_no MUST NOT exceed the captured head in the same snapshot;
- projection.last_event_id MUST identify the real event at that sequence;
- that event MUST be relevant to the projected aggregate and projection family;
- proving the projection is current requires proving that no later event relevant to that aggregate was omitted through the captured head.

A projection may legitimately lag the global ledger head because intervening events can concern other aggregates. It may not be declared current merely because its cursor is less than or equal to the head.

## 4. Common source-alignment contract

When a predicate explicitly requires a projection, the following checks are mandatory within the same RO-UoW snapshot as the captured ledger head and complete authoritative event scan.

### 4.1 Identity and ownership

- The projection's aggregate identifier must equal the requested aggregate identifier.
- The projection family must match the aggregate and event types that its reducer is authorized to consume.
- The cursor event must exist in the authoritative event ledger and its event_id/sequence pair must agree.
- The cursor event must be causally/semantically relevant to that aggregate under the existing event envelope and reducer rules.
- No projection may borrow another aggregate's cursor or infer ownership from timestamps, similar identifiers, or adjacent sequence numbers.

### 4.2 Cursor integrity

For a present projection:
- last_event_id and last_sequence_no must both identify the same real authoritative event;
- the event sequence must be positive and no greater than the captured head;
- cursor progression must be monotonic under the existing reducer contract;
- the cursor must not point to a missing, unsupported, malformed, or unrelated event;
- cursor fields must not be independently updated or interpreted as a projection version.

The exact physical representation and type constraints remain those of M2.9.2 and the owning projection contract. This document does not add a cursor field or alter its type.

### 4.3 Reduction completeness and state correctness

To establish that a projection is current and correct for an aggregate:
1. identify the authoritative event history relevant to that aggregate, within the captured complete ledger prefix;
2. apply the existing event_type@schema_version validation;
3. apply the existing reducer and M2.7.3/M2.8.2 state-machine semantics in strict sequence_no order;
4. establish the last relevant event through the captured head;
5. compare the resulting state and cursor with the stored projection;
6. classify any missing, extra, out-of-order, or semantically inconsistent update as a projection mismatch.

No reducer may sort by occurred_at_utc. No reducer may skip unsupported events, silently ignore a failed transition, or substitute a newer schema interpretation for an unsupported historical event.

This contract does not require every predicate to rebuild every projection. It requires a source-alignment proof for each projection actually used by that predicate. The implementation may use an existing integrity result only if that result is demonstrably bound to the same snapshot and covers the exact projection/aggregate needed.

### 4.4 Snapshot binding

The projection row, captured ledger head, authoritative events, and any integrity metadata used to validate it MUST all be read through the same RO-UoW and stable snapshot under AUTH-31.2.4, AUTH-31.2.6, and AUTH-31.2.7.

A projection read from a different connection, a cached projection from a prior attempt, or a cursor checked against a later ledger head is not admissible. If same-snapshot alignment cannot be established, the projection is UNVERIFIABLE for the predicate.

### 4.5 Projection absence

A missing projection row is not proof that the corresponding aggregate or event does not exist. It may indicate:
- the aggregate has not yet produced a projection-relevant event;
- projection materialization is incomplete;
- projection data is damaged or missing;
- a prior transaction failed or an integrity issue exists.

Only the owning predicate may define whether a validly absent projection is an acceptable business state. If the predicate requires a projection and absence is not explicitly an allowed state, the result is UNVERIFIABLE or FAIL according to whether a persisted integrity contradiction is established. It must never be mapped to “no event exists.”

## 5. Projection-family contracts

The following table inventories the five projection families explicitly exposed by M2.9.3 ProjectionReadRepository and governed by M2.9.6.

| Projection family | Existing read identity | Authoritative source | Source-alignment requirement | Launch Event uniqueness use |
|---|---|---|---|---|
| TaskStateProjection | task_id | Task lifecycle and task-related audit events | Reconcile task state and cursor against the complete relevant task event history and existing Task state machine | EXCLUDED |
| AuthorizationStateProjection | authorization_id | Authorization lifecycle audit events and authoritative AuthorizationRequest | Reconcile authorization state with its request and all relevant authorization events; task projection is not a substitute | EXCLUDED |
| AttemptStateProjection | attempt_id | Execution lifecycle audit events and authoritative ExecutionAttempt | Reconcile attempt state with the attempt record and all relevant attempt events; preserve exact attempt identity | EXCLUDED |
| ResultStateProjection | result_id | Result ingestion/lifecycle audit events and authoritative Result record | Reconcile result state with its authoritative result record and relevant result events | EXCLUDED |
| EvidenceStateProjection | evidence_id | Evidence registration/verification lifecycle events and authoritative Evidence record | Reconcile projection status with the immutable Evidence identity and allowed status-transition events | EXCLUDED |

The table defines source families at the level supported by the existing design. It does not create a new event-to-projection mapping catalogue. Exact event membership remains governed by the existing event schemas, event catalog, domain state machines, and reducer contract.

### 5.1 TaskStateProjection

M2.9.3 defines TaskStateProjection with task_state, last_event_id, last_sequence_no, and updated_at. It is derived from Task lifecycle events; Extension-provided status or policy fields cannot assign it.

Alignment requires:
- matching task_id;
- a valid cursor event relevant to that task;
- strict sequence-order reduction of all task-relevant events through the captured head;
- agreement with the existing Task state machine;
- consistency with the authoritative TaskRecord/current revision where the owning contract requires it.

Task projection state must not be used to infer that an execution event exists or is absent. For Launch Evidence uniqueness, TaskStateProjection is excluded. The authoritative Task/Attempt records and Audit Event ledger govern the admitted association and event proof.

### 5.2 AuthorizationStateProjection

Authorization state is Host-owned and audit-event-backed. M2.9.5 requires authorization request facts, corresponding events, and authorization/task projection updates to share their defined UoW transaction boundaries.

Alignment requires:
- matching authorization_id and authoritative AuthorizationRequest;
- all relevant authorization events reduced in sequence order;
- state transitions consistent with the existing authorization state machine;
- correct separation between authorization substate and Task state;
- no inference from Extension UI state, confirmation view, or cached challenge data.

AuthorizationStateProjection is excluded from Launch Evidence uniqueness because the admitted Launch Event predicate does not ask whether authorization is currently in a particular state. It cannot prove the presence or absence of execution.start_failed@1.

### 5.3 AttemptStateProjection

Attempt state is derived from execution lifecycle events and must correspond to the authoritative ExecutionAttempt record. M2.9.6 requires attempt projection updates to be committed atomically with the corresponding event and attempt lifecycle transaction.

Alignment requires:
- matching attempt_id and authoritative ExecutionAttempt;
- event-to-attempt association validated using exact identifiers;
- relevant attempt lifecycle events reduced in strict sequence order;
- the resulting state consistent with the existing attempt state machine and transition rules.

AttemptStateProjection is excluded from Launch Event uniqueness. The verifier must read the authoritative Attempt record and the full Audit Event ledger. A projection's state (including FAILED) cannot substitute for the exact execution.start_failed@1 event, its evidence_id, Host authority, or uniqueness proof.

### 5.4 ResultStateProjection

Result state is a derived view over authoritative Result facts and result-related audit events. Legacy result snapshots remain explicitly legacy/unverified and must not be promoted by a projection.

Alignment requires:
- matching result_id and authoritative Result record;
- relevant result lifecycle/ingestion events reduced in sequence order;
- projection state consistent with the Result record and applicable event schema;
- no inference that a result is execution-verified solely from projection state.

ResultStateProjection is excluded from Launch Event uniqueness. Result facts are not part of the admitted Launch Event exact-match tuple.

### 5.5 EvidenceStateProjection

Evidence is an authoritative immutable record; EvidenceStateProjection is only its derived status/read model. Evidence identity, type, source, task/attempt association, and immutable metadata are read from the authoritative Evidence record under the owning Evidence contract.

Alignment requires:
- matching evidence_id and authoritative Evidence record;
- status transitions supported by the permitted evidence lifecycle events;
- strict sequence-order reduction and cursor/source agreement;
- no inference of Evidence type/source/association from projection fields;
- no conflation of event outcome=verified with Evidence verification_status=verified.

EvidenceStateProjection is excluded from Launch Event uniqueness. The verifier reads the authoritative Evidence record and the exact matching authoritative Audit Event. The projection cannot establish Evidence authenticity, create a missing event, or decide the uniqueness count. In particular, the presence of a projection status must not be treated as proof that the Evidence verification status is verified.

## 6. Launch Evidence predicate read-set decision

### 6.1 Required authoritative read set

For the currently admitted Launch Evidence case, the read set remains the one established by AUTH-31.2.3, AUTH-31.2.6, and AUTH-31.2.7:
- authoritative Evidence record and its immutable association facts;
- authoritative ExecutionAttempt and Task facts required by the approved association;
- captured ledger head and complete event prefix from sequence 1 through that head;
- complete transaction-group metadata/membership proof;
- genesis and hash-profile metadata required for the ledger integrity proof;
- any additional authoritative record explicitly required by the final predicate traceability contract.

All reads use one RO-UoW snapshot. The exact event match remains execution.start_failed@1, exact evidence_id association, and Host authority. Complete scan and integrity proof precede uniqueness classification.

### 6.2 Explicit projection exclusions

The following are excluded from the Launch Event matching/uniqueness read set:

- TaskStateProjection;
- AuthorizationStateProjection;
- AttemptStateProjection;
- ResultStateProjection;
- EvidenceStateProjection.

Reason:
- the approved event predicate is defined over authoritative records and the authoritative Audit Event ledger;
- projections are derived and cannot establish event existence, absence, uniqueness, Host authority, or Evidence association;
- no projection is necessary to prove the exact event match or complete ledger prefix;
- adding an unnecessary projection would introduce an additional consistency dependency without strengthening the authoritative proof.

The verifier MUST NOT read a projection merely because ProjectionReadRepository exposes a getter. Capability availability does not make a projection predicate-required.

### 6.3 No projection shortcut

For Launch Evidence:
- a projection saying FAILED does not establish execution.start_failed@1;
- a projection lacking FAILED does not establish that the event is absent;
- a projection with a cursor before the captured head does not establish that no matching event exists later;
- a projection with a cursor at or near the matching event does not establish uniqueness;
- a projection's last_event_id cannot replace full event pagination;
- projection absence cannot become MISSING;
- projection mismatch cannot be repaired or bypassed to obtain a successful verification result.

The exact 0 / 1 / multiple match classifications from AUTH-31.2.3 remain available only after the complete valid ledger scan and all required authoritative checks succeed.

## 7. Stale, ahead, mismatch, and error dispositions

| Observed condition for a predicate-required projection | Required disposition |
|---|---|
| Projection and source reduction agree through the captured snapshot | Projection alignment valid for that predicate |
| Projection cursor is behind the latest relevant event through captured head | FAIL if persisted staleness is established; otherwise UNVERIFIABLE if completeness cannot be proved |
| Projection cursor sequence exceeds captured ledger head | FAIL if same-snapshot contradiction is established |
| Cursor event_id/sequence does not identify the same event | FAIL |
| Cursor event belongs to another aggregate or projection family | FAIL |
| Projection state differs from reduction of authoritative events | FAIL |
| Required projection row absent where the predicate requires a present row | FAIL if the owner contract proves it should exist; otherwise UNVERIFIABLE |
| Projection row absent where the predicate explicitly permits absence | Valid absence only for that projection clause; does not prove source event absence |
| Unsupported event schema or reducer version prevents replay | UNVERIFIABLE |
| Read error, timeout, connection failure, snapshot invalidation, or different snapshot | UNVERIFIABLE |
| Projection data read but authoritative source cannot be completely read | UNVERIFIABLE; no projection-only success |
| Projection mismatch could be fixed only by rebuilding or repair | No repair in verification path; FAIL/UNVERIFIABLE as above |

FAIL means a persisted contradiction has been positively established. UNVERIFIABLE means the proof could not be completed. Neither disposition may be mapped to PASS or to a valid negative event lookup.

For the current Launch Event uniqueness predicate, projections are excluded; a projection-only mismatch does not independently change the uniqueness result because no projection is part of that predicate. The authoritative ledger and record checks remain mandatory.

## 8. Rebuild and correction boundary

M2.9.6's projection rebuild contract remains unchanged:
- rebuild is permitted only after full ledger integrity validation succeeds;
- reducers consume the complete supported event stream in strict sequence order;
- rebuild affects only the five projection tables;
- rebuild does not recreate or modify authoritative business records;
- if a difference is attributable to a real source event, correction recording must follow the existing event/schema rules;
- if no valid original_event_id can be supplied, do not misuse correction events;
- any rebuild failure rolls back and preserves the old projection;
- a broken event chain, incomplete transaction group, unsupported schema, or causal-reference error cannot be repaired by rebuilding projections;
- a missing projection row never proves that the underlying business event or record is absent.

Rebuild, repair, correction append, and projection mutation are prohibited during Launch Evidence verification and during any read-only predicate evaluation. They require their separately authorized write-side workflow and must not be hidden inside a getter, lazy load, or integrity read.

## 9. Required conformance and integration evidence

These are required tests/evidence for future implementation review; none are claimed to have been implemented or run in AUTH-31.2.8.

### 9.1 Per-family source alignment
- each of the five projection families is bound to its correct aggregate identity;
- cursor event_id/sequence identifies one real event;
- cursor event is relevant to the aggregate and projection family;
- reducer consumes events in strict sequence_no order, not occurred_at_utc order;
- projection state matches the reducer result through the captured head;
- cursor is not required to equal the global ledger head;
- projection cursor cannot exceed the captured head;
- a later unrelated event does not incorrectly make a valid projection stale;
- a later relevant event omitted from the projection is detected.

### 9.2 Failure and snapshot behavior
- projection, source events, captured head, and any integrity metadata are read in one RO-UoW snapshot;
- concurrent event append after snapshot establishment does not produce mixed projection/source observations;
- read errors and snapshot invalidation are not mapped to absence;
- unsupported event schema/reducer semantics produce UNVERIFIABLE;
- stale, ahead, wrong-aggregate, wrong-event, and state-mismatch projections fail closed;
- retry discards prior projection and source data and starts a new snapshot.

### 9.3 Launch Evidence exclusion proof
- Launch verifier does not call any of the five projection getters for the event uniqueness decision;
- missing or stale projection rows do not change the authoritative ledger scan's 0/1/multiple classification;
- projection state cannot short-circuit full event pagination;
- projection presence cannot create a match;
- projection absence cannot create MISSING;
- the verifier still validates Evidence/Attempt/Task authoritative associations and full ledger integrity.

### 9.4 Rebuild boundary
- read-only verifier cannot access writable ProjectionRepository;
- no getter invokes rebuild/repair;
- rebuild is rejected when event chain, transaction group, schema, or causal integrity fails;
- projection rebuild does not mutate authoritative business records or event history;
- rebuild failure preserves the prior projection state.

## 10. Gap register disposition and ownership

AUTH-31.2.5 remains the consolidated gap register. AUTH-31.2.8 closes the **design-level projection source-alignment and Launch projection-inclusion decision** for G-13. It does not claim that runtime alignment checks or adapter tests exist.

| Gap | AUTH-31.2.8 disposition | Remaining evidence |
|---|---|---|
| G-13 Projection source alignment | Design semantics closed: all five families have source/identity/cursor/reducer rules; Launch predicate explicitly excludes all five | Owning implementation review, real RO-UoW integration, and source-alignment tests remain required |
| G-16 Predicate read-set inventory | Projection portion resolved: zero projections required for Launch Event uniqueness | Predicate/Evidence owner must complete full clause-to-reader traceability across all authoritative record and ledger readers |
| G-03 stable snapshot | No change | M2.9.3 adapter evidence remains open |
| G-07/G-08/G-09/G-10/G-11/G-12 ledger read set | No change | M2.9.3/M2.9.6 integration and adapter proof remain open |

Ownership:
- **M2.9.6 Projection Reducer owner:** authoritative event-to-projection semantics, reducer ordering, cursor correctness, rebuild boundary, and mismatch classification.
- **M2.9.3 owner:** same-RO-UoW read enlistment, snapshot consistency, read-only projection capability, and prohibition on connection escape.
- **Predicate/Evidence owner:** ensure no projection is silently introduced into Launch Event uniqueness; maintain clause-to-reader traceability for all authoritative facts.
- **Cross-review:** verify the implementation does not call projection getters for the Launch uniqueness decision and does not allow projections to override authoritative facts.

## 11. Readiness impact

AUTH-31.2.8 establishes the projection design contract and resolves the projection-inclusion question for Launch Event uniqueness.

It does not establish:
- real adapter source-alignment behavior;
- reducer implementation correctness;
- snapshot integration evidence;
- G-03/G-07/G-08/G-09/G-10/G-11/G-12 runtime closure;
- G-16 full predicate traceability;
- Launch Evidence verifier implementation readiness.

Launch Evidence verification remains **NOT READY / BLOCKED**. The five projection families remain derived read models. All Executors remain disabled.

## 12. Acceptance criteria for AUTH-31.2.8

- [x] Audit events are explicitly authoritative; projections are derived read models.
- [x] All five existing projection families are inventoried.
- [x] Common source-alignment, cursor, aggregate identity, and same-snapshot requirements are defined.
- [x] Global ledger head is distinguished from each aggregate's last relevant projection event.
- [x] Stale, ahead, absent, mismatched, unsupported, and unavailable conditions are distinguished.
- [x] Launch Event uniqueness explicitly excludes all five projections.
- [x] Projection state cannot replace exact event matching, full ledger scan, or authoritative Evidence/Attempt/Task association.
- [x] Existing M2.9.6 reducer/rebuild/correction boundary is preserved.
- [x] No schema fields, SQL, repository signatures, reducer APIs, or migration details are invented.
- [x] No implementation, database operation, rebuild, test execution, or Executor activation is authorized.
- [x] G-13 design semantics are closed; runtime evidence remains outstanding.
- [x] Launch Evidence remains NOT READY / BLOCKED.

Completion means the projection read-side semantic contract is documented. It does not mean runtime projection alignment, adapter behavior, or verifier readiness has been proven.

## 13. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- modify M2.9.3, M2.9.5, or M2.9.6 source documents;
- change M2.9.2 schema, database, projection rows, event history, or migrations;
- add or modify Python classes, Protocols, methods, fields, SQL, indexes, or reducer APIs;
- run projection rebuild, correction append, repair, or integrity mutation;
- execute readers, verifiers, adapters, or tests;
- change the admitted Launch Evidence predicate or event uniqueness algorithm;
- change Evidence verification status semantics;
- authorize process creation, credentials, Executor activation, or external side effects;
- change execution_enabled=false or any Executor disabled state;
- merge PR #102, close it, or change its Draft status.

PR #102 remains Open, Draft, and unmerged. All Executors remain disabled.

---

AUTH-31.2.8 design contract closure. Documentation only; no implementation, schema, database, rebuild, or test execution.
