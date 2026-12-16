# AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure

- Workstream: WP01 / PR01-E
- Status: predicate-to-read traceability documented; operational readiness remains BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Scope: EvidenceType=launch, source_type=native_host, owning event=execution.start_failed@1
- Related: AUTH-31.2.1 through AUTH-31.2.8; M2.9.3; M2.9.5; M2.9.6
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and decision

This document consolidates the approved Launch Evidence read-side semantics into a clause-to-reader traceability inventory. Each predicate clause is mapped to its authoritative fact, required read capability, same-snapshot boundary, validation rule, failure disposition, and required future evidence.

**Decision:** the Launch predicate is not satisfied by a single event lookup. It requires a coherent read of the immutable Evidence and associated authoritative Task/Attempt records, a complete snapshot-bounded authoritative audit-ledger prefix, the transaction-group metadata needed to prove event membership and integrity, and the exact event/association checks defined by AUTH-31.2.3 and AUTH-31.2.6.

The required readers are architectural capabilities, not claims about currently implemented methods. AUTH-31.2.7 defines their RO-UoW enlistment requirements; actual adapter availability and behavior remain unproven.

**Projection reconciliation:** AUTH-31.2.8 explicitly excludes all five projections from the exact Launch Event matching and uniqueness decision. This document preserves that exclusion. AUTH-31.2.2 also contains a transaction-group clause referring to required projection cursor references. That clause is not silently erased or reinterpreted: for the Launch predicate, no projection may be used to establish event existence, absence, uniqueness, Host authority, or Evidence association. Whether a separate transaction-group consistency check requires projection-row reads remains an owner cross-review item and is not necessary to classify the event uniqueness result. Until that owner review resolves the scope, no projection reader is admitted to the event uniqueness path, and no implementation may assume a projection read is required or available.

## 2. Predicate boundary and admitted case

The only admitted case remains:
- Evidence type: launch;
- Evidence source_type: native_host;
- owning event: execution.start_failed@1;
- Evidence association: task_id + execution_attempt_id;
- event envelope association: task_id + execution_attempt_id + host_session_id;
- exact event payload requirements: evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started, observed_at_utc;
- event authority: Host-authored authoritative ledger record.

The Host trigger semantics remain narrow: the Host must observe an explicit operating-system process-creation API failure and establish that the target process was not created. A missing started event, PID NOT_FOUND, permission denial alone, or Host crash during the creation window is not sufficient.

No Host-session lifecycle lookup is added. host_session_id remains required in the event envelope but is not added to the Evidence association or manifest. Event schema version does not imply an Evidence record version. No failed/rejected status mapping is inferred.

## 3. Predicate clause-to-reader traceability

The table uses logical reader capabilities. It deliberately does not invent concrete Protocol names, method signatures, SQL, table columns, or adapter implementation details. A capability marked REQUIRED is an owning-contract requirement, not a statement that the capability currently exists.

| Clause | Predicate fact / authoritative source | Required read capability | Same-snapshot boundary | Validation / success condition | Failure disposition |
|---|---|---|---|---|---|
| P-01 Evidence identity and type | Immutable Evidence base record: evidence_id, evidence_type, source_type | Read-only Evidence record reader | Same RO-UoW as Task, Attempt, ledger head, events and transaction metadata | Exact requested Evidence identity; type=launch; source_type=native_host; record is readable and supported by its owning format contract | Valid absence only if complete snapshot and owner predicate defines it; otherwise UNVERIFIABLE. Unsupported format is UNVERIFIABLE. Positively contradictory immutable values are FAIL |
| P-02 Evidence association | Immutable Evidence task_id and execution_attempt_id | Same Evidence reader | Same snapshot as Attempt, Task and event envelope | Preserve exact identifiers; no inference from timestamps, projection or partial identifiers | Mismatch is FAIL / INVALID_ASSOCIATION; inability to read is UNVERIFIABLE |
| P-03 Attempt identity and task association | Authoritative ExecutionAttempt record identified by Evidence.execution_attempt_id | Read-only Attempt record reader | Same snapshot as Evidence and Task | Exact attempt identity; Attempt.task_id equals Evidence.task_id; no substitute attempt | Missing/invalid association follows owning predicate disposition; read failure is UNVERIFIABLE; established mismatch is FAIL |
| P-04 Task identity and association | Authoritative Task record identified by Evidence.task_id and Attempt.task_id | Read-only Task record reader | Same snapshot as Evidence, Attempt and all ledger facts | Exact task identity; Evidence.task_id = Attempt.task_id = event.task_id | Established mismatch is FAIL; incomplete read is UNVERIFIABLE |
| P-05 Exact Task revision/binding | Task revision/binding facts only if an already-approved Launch predicate clause explicitly depends on them | Exact read-only revision/binding capability, if required by that clause | Same snapshot as Task and all other required records | Do not infer a revision from current_revision or a binding from projection; no revision/binding predicate is added by this document | If predicate requires it and reader is absent/unavailable: UNVERIFIABLE. If no approved clause requires it, do not read it |
| P-06 Event type/version | Authoritative audit event envelope and schema version | Read-only authoritative event-ledger reader | Same snapshot as captured head and transaction metadata | Exact event_type=execution.start_failed and event_schema_version=1; unsupported versions are not reinterpreted | Unsupported/malformed schema: UNVERIFIABLE; established persisted contradiction: FAIL |
| P-07 Host event authority | Authoritative event source/actor fields under existing event contract | Same authoritative event reader and owning event-schema/authority validation | Same snapshot as event and ledger integrity facts | Event must satisfy Host-authored authority; caller, Extension, DOM, Executor or imported claim cannot qualify | Established non-Host authority is FAIL / non-match under the exact predicate; unreadable authority fields are UNVERIFIABLE |
| P-08 Exact Evidence reference | execution.start_failed@1 payload.evidence_id | Same authoritative event reader | Same snapshot as immutable Evidence record | Exact equality with requested Evidence.evidence_id; no inferred reference | No exact match after complete valid scan contributes to MISSING; incomplete read is UNVERIFIABLE |
| P-09 Event envelope association | Event task_id, execution_attempt_id and host_session_id | Same authoritative event reader | Same snapshot as Evidence and Attempt | Event task_id and execution_attempt_id exactly match Evidence association; host_session_id is present/valid under event schema but is not a new Evidence association | Established association mismatch is FAIL / INVALID_ASSOCIATION; inability to validate is UNVERIFIABLE |
| P-10 Event payload semantics | Existing execution.start_failed@1 payload | Same authoritative event reader and existing schema validator | Same snapshot as event and schema/profile metadata required to interpret it | reason_code=PROCESS_CREATE_FAILED; side_effect_status=not_started; observed_at_utc valid under the existing schema | Invalid persisted payload/schema is FAIL if contradiction is established; unsupported schema/validator is UNVERIFIABLE |
| P-11 Complete event search and uniqueness | All authoritative audit events from sequence 1 through captured ledger head | Read-only event-page reader with bounded complete-scan semantics | Same RO-UoW connection/snapshot as head, Evidence, Attempt, Task and transaction metadata | Complete contiguous prefix; collect exact matches; classify only after full scan: zero=MISSING, one=UNIQUE_CANDIDATE, multiple=AMBIGUOUS_DUPLICATE | Missing sequence/duplicate/out-of-order is FAIL; early empty page or incomplete/unavailable scan is UNVERIFIABLE; no uniqueness classification on incomplete scan |
| P-12 Captured ledger head | Installation ledger metadata: last_event_sequence, last_event_hash, required genesis/hash-profile identity | Read-only ledger-head and integrity-metadata capability | Captured after snapshot establishment, same RO-UoW snapshot as all event pages | Immutable head for attempt; empty ledger requires sequence 0 and configured genesis hash; non-empty final event agrees with sequence and hash | Established head/final-event contradiction is FAIL; missing/unreadable metadata or snapshot uncertainty is UNVERIFIABLE |
| P-13 Event-to-transaction membership | Authoritative transaction metadata and every event member in each group intersecting the scanned prefix | Read-only transaction-group metadata and membership capability | Same snapshot as events and captured head | Exactly one transaction metadata row per identity; complete declared membership; expected count, ordinal continuity, sequence range, common transaction identity/purpose/time and event membership agree | Missing/duplicate/incomplete/corrupt group is FAIL when contradiction established; inability to read/prove group is UNVERIFIABLE |
| P-14 Transaction group required event relationships | Authoritative event members and their existing schema/causal references | Same event and transaction-group readers | Same snapshot | Validate the existing required event identities and causal references for the admitted lifecycle; do not infer same transaction from timestamp, adjacency or task_id alone | Missing/extra/invalid required member or causal contradiction is FAIL; incomplete read is UNVERIFIABLE |
| P-15 Event hash-chain integrity | Authoritative event sequence, previous_event_hash, event_hash and applicable hash profile | Read-only event, head and hash-profile metadata capabilities | Same snapshot | Genesis linkage; continuous sequence; previous-hash linkage; recomputed event hash under existing profile; final event agrees with captured head | Persisted hash/sequence contradiction is FAIL; missing/unsupported profile or incomplete proof is UNVERIFIABLE |
| P-16 Evidence registration relationship | Immutable Evidence record and the existing evidence.registered@1 event within the authoritative transaction history | Evidence reader plus authoritative event and transaction-group readers | Same snapshot | Verify only the relationship and event fields already required by the approved Evidence registration contract; do not equate physical content_digest with event evidence_digest | Established identity/transaction contradiction is FAIL; absent/unreadable required fact is UNVERIFIABLE or owner-defined valid absence; no digest equivalence is inferred |
| P-17 Same-UoW consistency | All predicate-required authoritative records, events, ledger metadata and transaction metadata | One active ReadOnlyUnitOfWork with all required readers enlisted | Exactly one connection and one stable logical snapshot per attempt | No out-of-band connection, nested UoW, cached prior-attempt object, mixed snapshot or lazy write; snapshot established before any authoritative facts are captured | Adapter cannot prove enlistment/snapshot: UNVERIFIABLE; detected escape or integrity violation fails closed |
| P-18 Projection usage | Five derived projection families | No projection reader for exact Launch Event matching/uniqueness; any separate use requires an independently approved clause | If separately approved, same snapshot and source alignment under AUTH-31.2.8 | Projection cannot establish event existence, absence, uniqueness, authority or association; no projection is required for the uniqueness result | Projection absence never becomes MISSING; projection mismatch cannot be repaired in verifier. Unresolved separate transaction-group projection clause remains owner-review item |
| P-19 Read-only capability boundary | Read-only ports and active RO-UoW | Separate read-only reader capabilities; no writable repositories exposed | Entire verification attempt | No append, update, commit, status transition, rebuild, repair, cleanup write or migration | Boundary violation invalidates the attempt; owner-defined UNAVAILABLE / integrity incident |
| P-20 Retry and cleanup | UoW lifecycle and adapter invalidation/close outcome | RO-UoW factory/lifecycle and observable invalidation/cleanup result | One snapshot per attempt; retry starts a new UoW | On any invalidation/read/cleanup failure discard all records, pages, head, candidates and integrity results; retry repeats full read set | UNAVAILABLE or UNVERIFIABLE; never MISSING, zero matches or PASS |

## 4. Authoritative read-set inventory

### 4.1 Required for the admitted Launch case

The following logical read capabilities are required before an implementation can be considered:

1. Immutable Evidence record reader.
2. Authoritative ExecutionAttempt record reader.
3. Authoritative Task record reader.
4. Authoritative event-ledger page reader, read-only and enlisted in the RO-UoW.
5. Ledger-head and required genesis/hash-profile metadata reader.
6. Transaction-group metadata and complete membership reader.
7. Existing schema/authority validation inputs needed to interpret the event and its transaction.
8. RO-UoW lifecycle/invalidation evidence proving one connection and one stable snapshot.

Each capability must be owner-defined and bound to the same active RO-UoW. The current M2.9.3 declared surface does not yet expose all of these read capabilities.

### 4.2 Conditional, not automatically required

- Exact Task revision/binding facts: read only if an approved Launch predicate clause depends on a specific revision or binding. Current admitted association clauses identify Task and Attempt by exact IDs; this document does not add a policy/revision predicate.
- Any additional authoritative record: only when an existing approved predicate clause names it and its owner identifies the source.
- Projection: excluded from event matching and uniqueness. A separate projection-dependent clause would require explicit owner approval, source alignment and same-snapshot proof; no such clause is added here.
- Legacy result data: not required for this Launch case.
- Host session lifecycle record: not required; host_session_id remains event-envelope-only.
- Durable Host launch-adapter observation: trigger semantics require the Host observation, but its independent durable revalidation contract remains LA-01 BLOCKED. This document does not invent a reader or storage record.

### 4.3 Explicitly not authoritative substitutes

The following cannot substitute for any required authoritative read:
- Extension or DOM state;
- caller-supplied claims;
- Executor output or process observations;
- Task/Attempt/Evidence projections;
- timestamps or sequence proximity;
- foreign-key existence without exact association checks;
- an event row without its required transaction metadata;
- a partial event page or recent-window query;
- cached records or records from another UoW;
- event schema version as an inferred Evidence record version.

## 5. End-to-end evaluation order and gates

This is a logical dependency order, not a prescribed SQL sequence or new API call sequence.

1. Enter one RO-UoW. If entry fails, stop with UNAVAILABLE/UNVERIFIABLE.
2. Establish and confirm the adapter-defined stable snapshot before capturing authoritative facts.
3. Capture the ledger head and required genesis/hash-profile metadata from that snapshot.
4. Read the immutable Evidence, Attempt and Task records required by the admitted predicate.
5. Validate exact Evidence/Attempt/Task identity and association relationships.
6. Read the complete authoritative event prefix from sequence 1 through the captured head.
7. Read transaction-group metadata and prove complete membership for every group intersecting the prefix.
8. Validate event sequence continuity, event schemas, Host authority, hash chain, profile ranges and head agreement.
9. Evaluate the exact execution.start_failed@1 / evidence_id match and exact event-envelope association.
10. Only after the complete valid scan and integrity proof, classify cardinality: zero=MISSING, one=UNIQUE_CANDIDATE, multiple=AMBIGUOUS_DUPLICATE.
11. A UNIQUE_CANDIDATE may proceed only to other separately approved Launch checks. It is not itself Evidence verification success.
12. Exit the RO-UoW and include cleanup/close success in the attempt result. Any failure invalidates success.

A failed read, missing required reader, unsupported format, incomplete page, snapshot invalidation or cleanup failure must not be converted to an empty result, MISSING, zero matches, or a successful terminal page.

## 6. Disposition matrix

| Condition | Disposition | May continue to verification success? |
|---|---|---|
| Complete valid scan, exactly one exact Host-authored match, all required associations and ledger/group integrity valid | UNIQUE_CANDIDATE | Only to separately approved checks; not verified by itself |
| Complete valid scan, zero exact matches | MISSING | No |
| Complete valid scan, multiple exact matches | AMBIGUOUS_DUPLICATE / integrity failure | No |
| Evidence/Attempt/Task exact association contradiction | FAIL / INVALID_ASSOCIATION | No |
| Event schema or payload is positively malformed under a supported schema | FAIL | No |
| Unsupported event schema, Evidence format or hash profile | UNVERIFIABLE | No |
| Missing transaction metadata, broken group count/ordinal/range or orphan event | FAIL if persisted contradiction established | No |
| Ledger sequence/hash/head contradiction | FAIL | No |
| Early empty page, timeout, connection failure, incomplete scan or snapshot loss | UNAVAILABLE / UNVERIFIABLE | No |
| Required reader not enlisted or adapter cannot prove one snapshot | UNVERIFIABLE | No |
| Read-only boundary or cleanup failure | UNAVAILABLE / integrity incident under owner taxonomy | No |
| Projection absent/stale/mismatched | Cannot alter Launch event uniqueness; never maps to MISSING or PASS | No projection-based continuation |
| Host observation cannot be durably revalidated under LA-01 | Remains BLOCKED / UNVERIFIABLE under owning contract | No |

FAIL means a persisted contradiction has been positively established. UNVERIFIABLE means the required proof could not be completed. These operation-level dispositions do not add ReasonCodes, Evidence status values, event types or persisted projection states. They do not resolve failed versus rejected.

## 7. Gap and owner traceability

| Gap / gate | Traceability outcome in AUTH-31.2.9 | Remaining owner work |
|---|---|---|
| G-02 one connection | Required for every listed reader | M2.9.3 adapter proof |
| G-03 stable snapshot | Required before head and all facts | M2.9.3 concrete snapshot establishment and concurrency evidence |
| G-04 Evidence reader | P-01/P-02 | M2.9.3 read-only Evidence capability |
| G-05 Attempt reader | P-03 | M2.9.3 read-only Attempt capability |
| G-06 Task revision/binding | P-04/P-05 | M2.9.3 reader only if an approved clause requires exact revision/binding |
| G-07 event reader | P-06 through P-11 | M2.9.3/M2.9.6 read-only event enlistment |
| G-08 ledger head | P-12 | M2.9.3/M2.9.6 same-snapshot head capability |
| G-09 pagination | P-11 | M2.9.6 adapter/repository complete-page evidence |
| G-10 transaction metadata | P-13/P-14 | M2.9.6 read-only transaction-group metadata capability |
| G-11 membership | P-13/P-14 | M2.9.6 complete membership proof |
| G-12 hash/head | P-12/P-15 | M2.9.6 hash/profile/head validation evidence |
| G-13 projection alignment | P-18 | Launch uniqueness excludes projections; remaining transaction-group wording requires owner cross-review |
| G-14 invalidation/errors | P-17/P-20 | M2.9.3/M2.9.6 observable error and invalidation evidence |
| G-15 adapter proof | All clauses | M2.9.3 real adapter integration evidence |
| G-16 predicate read-set | All clauses P-01 through P-20 | Semantic traceability documented; cross-owner confirmation and actual reader mapping remain outstanding |
| LQ-01 event resolution | P-06 through P-11 | Semantics specified; operational read capability remains blocked |
| LQ-02 snapshot consistency | P-17/P-20 | Adapter proof remains blocked |
| TX-01/TX-02 transaction proof | P-13/P-14 | Read-side group metadata capability and adapter proof remain blocked |
| LV-01/LV-02 Evidence record format | P-01 | Evidence format/version owner contract remains blocked |
| VS-01 failed/rejected mapping | Section 6 | Status semantics and transition authority remain blocked |
| LA-01 durable Host observation | Section 4.2 | Host launch-adapter observation/revalidation contract remains blocked |

## 8. Cross-owner reconciliation items

The following must remain visible rather than being silently decided by the predicate owner:

1. **Task revision/binding scope:** AUTH-31.2.4 and AUTH-31.2.7 require exact revision/binding reads when the approved predicate needs them. The currently admitted Launch association is task_id + execution_attempt_id. No additional revision/binding predicate is introduced here. The owner must confirm whether any existing Launch clause actually depends on such facts before making that reader mandatory.
2. **Projection reference in transaction-group proof:** AUTH-31.2.2 describes required projection cursor references as part of the same-UoW proof, while AUTH-31.2.8 explicitly excludes all five projections from the event matching/uniqueness read set. This document excludes projections from uniqueness and does not allow them to substitute for authoritative facts. The M2.9.6 / predicate owners must confirm whether transaction-group integrity requires any separate projection-row validation for the broader Launch check. Until resolved, no projection read is assumed, and no projection can affect the exact event cardinality result.
3. **Durable Host observation:** the event trigger semantics are defined, but durable independent revalidation remains LA-01 BLOCKED. No observation record or read API is invented.
4. **Evidence format and status:** event schema v1 does not allocate Evidence record version; failed and rejected remain distinct; no status transition is authorized.

These are design-owner confirmations, not permission to widen the predicate or invent implementation behavior.

## 9. Readiness impact

AUTH-31.2.9 completes the semantic mapping of the currently approved Launch predicate clauses to logical authoritative read capabilities, snapshot constraints, checks and dispositions.

It does not prove that the capabilities exist in the adapter, that one real SQLite snapshot is established, that all readers share one connection, or that integration tests pass.

Launch Evidence verification remains **NOT READY / BLOCKED**. LQ-02, TX-01/TX-02, G-02 through G-15 runtime evidence, LV-01/LV-02, VS-01 and LA-01 remain open or blocked as recorded by their owners. G-16 is semantically mapped but requires cross-owner confirmation and implementation-level reader traceability.

All Executors remain disabled. execution_enabled remains false.

## 10. Acceptance criteria

- [x] Every currently admitted Launch predicate clause is mapped to an authoritative fact and logical read capability.
- [x] Same-snapshot requirements are explicit for every required record, event, head and transaction read.
- [x] Exact Evidence/Attempt/Task associations are mapped without inferred relationships.
- [x] Exact event type/version, Host authority, payload and evidence_id matching are mapped.
- [x] Complete scan, head, pagination, transaction membership, hash/profile and integrity proof are separately traceable.
- [x] FAIL, MISSING, AMBIGUOUS_DUPLICATE, UNAVAILABLE and UNVERIFIABLE are distinguished.
- [x] Conditional readers are separated from mandatory readers; no unapproved revision/binding or projection predicate is added.
- [x] Projection exclusion for event uniqueness is preserved and the remaining cross-document wording is explicitly assigned for owner reconciliation.
- [x] No repository method, schema field, SQL, index, table, migration or adapter behavior is invented.
- [x] No implementation, database operation, rebuild, repair or test execution is authorized.
- [x] Launch Evidence remains NOT READY / BLOCKED.

## 11. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- modify M2.9.2, M2.9.3, M2.9.5, M2.9.6 or any existing event schema;
- add or change Repository Protocols, method signatures, SQL, indexes, tables, columns, cursor/watermark fields or migrations;
- decide unresolved owner questions by implementation inference;
- allocate Evidence Profile IDs, Check IDs, Evidence record versions or verifier versions;
- implement or run a verifier, adapter, reducer, database operation, fixture or test;
- rebuild, repair, append, migrate or mutate projections, events or business records;
- change Evidence status semantics or map failed to rejected;
- add a Host-session lifecycle predicate or HostSessionRepository;
- authorize process creation, credentials, Executor activation or external side effects;
- change execution_enabled=false or any Executor disabled state;
- merge PR #102, close it, or change its Draft status.

PR #102 remains Open, Draft and unmerged. All Executors remain disabled.

---

AUTH-31.2.9 predicate read-set traceability closure. Documentation only; no implementation, schema, database, rebuild, repair or test execution.


## 8. C05-F03 current Launch read-set closure — 2026-12-16

The controlling read-set decision is `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`, reconciled with AUTH-31.2.10 XCR-01/XCR-02.

P-05 remains conditional in the generic predicate table but is **EXCLUDED for the currently admitted Launch predicate**: no TaskRevision, request_revision, current_revision, request_digest, revision-specific binding or Policy/Authorization binding read is required. The exact Launch association remains `task_id + execution_attempt_id`. Projection cursors are excluded from event uniqueness and transaction-group membership proof; authoritative transaction metadata and complete event membership are required instead.

All other S09 required readers and one-snapshot RO-UoW constraints remain unchanged. LA-01, LV-01/LV-02, VS-01 and adapter evidence remain blocked. This addendum resolves scope only; it does not assert runtime readiness.
## 9. LA-01 ProcessCreationObservation read authority — 2026-12-16

The current Launch predicate requires a dedicated ProcessCreationObservation reader in addition to the S09 readers already enumerated. The authoritative logical contract is `docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md`.

The reader must return the unique immutable observation for the exact execution_attempt_id and validate task_id and host_session_id association against the authoritative Task, Attempt and event envelope. It participates in the same active RO-UoW and stable snapshot as Evidence, Attempt, Task, the complete authoritative event ledger, ledger head/hash metadata and transaction-group metadata/membership. Missing, duplicate, mismatched, unsupported or unverifiable observation data cannot be replaced by execution.start_failed@1 itself.

The F03 exclusions remain: no TaskRevision/revision binding, Policy/Authorization binding or Projection cursor read is required. The TaskRevision exact-read port remains available to other use cases. This addendum closes logical read-set traceability only; physical schema, migration, adapter and runtime read-side evidence remain open.
