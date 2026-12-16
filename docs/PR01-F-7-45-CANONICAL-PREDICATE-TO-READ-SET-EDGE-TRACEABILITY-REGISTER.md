# PR01-F.7.45 — Canonical Predicate-to-Read-Set Edge Traceability Register

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Source contract: AUTH-31.2.9 (S09), §3 P-01..P-20 and §4.1
- Inputs: F7.40, F7.41, F7.42, F7.43, F7.44
- Scope: trace each source predicate row and canonical owner to its logical read-capability edge, required proof, source authority, and readiness disposition.
- Change class: documentation-only traceability register.
- Result: **PARTIAL — ALL 20 SOURCE PREDICATE ROWS ARE MAPPED TO THE EIGHT S09 LOGICAL CAPABILITY FAMILIES OR EXPLICITLY CLASSIFIED AS CROSS-CUTTING, CONDITIONAL OR EXCLUDED. 8 CAPABILITY DEFINITIONS AND 20 PREDICATE EDGE RECORDS ARE REGISTERED. 6 PREDICATE AREAS REMAIN PARTIAL/OWNER-DEPENDENT, LA-01 REMAINS BLOCKED, AND NO CONCRETE ADAPTER/REPOSITORY METHOD OR RUNTIME EDGE IS PROVEN. GLOBAL AUTH-31 CLAIM AND REQUIRED-EDGE DENOMINATORS REMAIN UNKNOWN.**

## 1. Decision and interpretation

S09 §4.1 defines eight logical read-capability families for the admitted Launch case. S09 §3 P-01..P-20 defines predicate facts, same-snapshot constraints, validation rules and dispositions. This register connects those two layers without treating every child atom as a new reader.

An edge in this document means: **a predicate needs an authoritative fact or lifecycle proof supplied by an existing S09 logical capability family**. It does not mean a concrete API, repository method, SQL query, table, adapter implementation or independently allocated runtime check exists.

Counting rules:
- One logical reader family may support many predicate edges.
- A predicate may consume more than one family.
- A cross-cutting invariant may constrain all required readers without becoming a ninth record reader.
- Exclusions and result dispositions have no positive read edge merely because they appear in the predicate.
- A shared fact/evidence artifact is referenced by dependent predicates but is not counted as a second reader.
- F7.44 canonical owners govern duplicate counting; source rows remain separately traceable.
- A conditional edge is not part of the mandatory Launch read set until its approved source clause explicitly requires it.

## 2. Pinned source and input revisions

| Input | Blob SHA | Use |
|---|---|---|
| S09 AUTH-31.2.9 | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | Controlling predicate/read-set contract |
| F7.40 P-01..P-10 | `26634689cdae22f312a7f4f76eb42d733f54bd44` | Local child identity and exact anchors |
| F7.41 P-11..P-20 | `696a3464bc55c607294c19a3afcaf364696c3b73` | Local child identity and exact anchors |
| F7.42 cross-batch audit | `4fa7077bb0feb6b3b5f8a6cc2407331e5936b44` | Cross-batch overlap and read-set reconciliation |
| F7.43 remediation | `1001310d6fcdd0682c5cd063573612e71c953ad5` | Compound child remediation; 39 references |
| F7.44 canonical overlay | `aea0afb037c08534c5c515831d077997e54d9883` | Canonical owners and dependency links |

S09 §3 exact row anchors:
- P-01 L43; P-02 L44; P-03 L45; P-04 L46; P-05 L47.
- P-06 L48; P-07 L49; P-08 L50; P-09 L51; P-10 L52.
- P-11 L53; P-12 L54; P-13 L55; P-14 L56; P-15 L57.
- P-16 L58; P-17 L59; P-18 L60; P-19 L61; P-20 L62.

## 3. Canonical logical capability register

These eight capability families are copied conceptually from S09 §4.1. Labels R1-R8 are local cross-reference labels only.

| Local family | S09 §4.1 logical capability | Authoritative facts / proof supplied | Predicate consumers | Edge status |
|---|---|---|---|---|
| R1 | Immutable Evidence record reader | Immutable Evidence identity, type/source fields, task_id, execution_attempt_id, and existing registration relationship facts. | P-01, P-02, P-08, P-16 | REQUIRED logical capability; concrete reader/format authority not proven. |
| R2 | Authoritative ExecutionAttempt record reader | Attempt identity and task association. | P-03, P-04 | REQUIRED logical capability; concrete reader not proven. |
| R3 | Authoritative Task record reader | Task identity and association. | P-04; P-05 only conditionally | REQUIRED for Task identity; revision/binding edge conditional. |
| R4 | Authoritative read-only event-ledger page reader | Event envelope/payload, authoritative event sequence and pages, exact candidate matching, event membership references. | P-06..P-11, P-14, P-16; P-13 membership inputs | REQUIRED logical capability; complete pagination/adapter proof absent. |
| R5 | Ledger-head and genesis/hash-profile metadata reader | Captured last_event_sequence/hash, genesis identity and applicable hash-profile identity. | P-12, P-15 | REQUIRED logical capability; metadata authority and adapter proof absent. |
| R6 | Transaction-group metadata and complete membership reader | Transaction identity/purpose/time, declared count, ordinal/range and complete member set. | P-13, P-14, P-16 | REQUIRED logical capability; P-14 source inventory and P-16 contract field scope partial. |
| R7 | Existing schema/authority validation inputs | Existing event schema/version, Host authority contract, payload validator, hash-profile interpretation and owner-defined registration/causal schema facts. | P-01, P-06, P-07, P-09, P-10, P-14, P-15, P-16 | REQUIRED validation inputs; no new schema or authority source is created. |
| R8 | RO-UoW lifecycle/invalidation evidence | One active UoW, one connection, one stable snapshot, reader enlistment, read-only capability and invalidation/cleanup/retry proof. | P-12 ordering; P-17, P-19, P-20; applies across R1-R7 | REQUIRED cross-cutting proof family; not a ninth record reader; adapter evidence absent. |

### 3.1 R8 applicability

R8 constrains every mandatory read edge in R1-R7. The edge evidence must show that all required readers participate in the same active RO-UoW, connection and stable logical snapshot. R8 does not prove the data facts themselves and cannot replace any record reader.

P-17's subconditions remain distinct:
- one active UoW: attempt lifecycle;
- one connection: resource identity;
- one stable snapshot: consistency;
- all required readers enlisted: participation;
- snapshot established before authoritative fact capture: ordering.

P-19 read-only capability and P-20 invalidation/cleanup/retry remain separate capability/lifecycle predicates.

## 4. Predicate-to-capability edge register

Each row below is one source predicate row, not a claim of one indivisible runtime check. Child references are listed to preserve lineage. Where a child is a canonical dependent reference, the canonical owner is named.

| Predicate / exact S09 anchor | Canonical owner or child lineage | Required logical edge(s) | Required edge proof / evidence artifact | Authority / dependency | Status |
|---|---|---|---|---|---|
| P-01 — §3 L43 Evidence identity/type | F740-P01-A..E | R1 + R7 | Read exact immutable Evidence record; prove requested ID equals returned identity; exact evidence_type=launch and source_type=native_host; establish supported owning record-format interpretation. | Evidence record owner and format contract owner. Unsupported format remains UNVERIFIABLE. | PARTIAL — logical edge mapped; format/version authority and reader conformance absent. |
| P-02 — §3 L44 Evidence association | F740-P02-A..C; C-03 shared no-inference owner | R1 | Read immutable task_id and execution_attempt_id from same Evidence record; preserve exact pair; do not substitute timestamp, projection or partial identifier. | Evidence owner; exact association contract already approved. | MAPPED — concrete reader and same-snapshot proof absent. |
| P-03 — §3 L45 Attempt identity/task relation | F740-P03-A..D; C-01 owns Attempt.task_id=Evidence.task_id | R2 + R1 | Read Attempt by Evidence.execution_attempt_id; prove returned Attempt identity exact; compare Attempt.task_id to Evidence.task_id; reject substitute Attempt. | Attempt owner and Evidence owner. C-01 is one equality check; P-04-C is a dependent reference. | MAPPED — adapter reader and exact identity evidence absent. |
| P-04 — §3 L46 Task identity/association | F740-P04-A..D; C-01/C-02 references | R3 + R1 + R2 + R4 | Read authoritative Task by exact Evidence.task_id; prove selected Task identity; preserve Evidence/Attempt Task equality; prove authoritative event.task_id equals same Task identity. | Task owner; event envelope owner. C-01 owns Evidence/Attempt equality; C-02 owns event-to-Task equality. | MAPPED — concrete Task/event reader and equality evidence absent. |
| P-05 — §3 L47 Task revision/binding | F740-P05-A..D | R3 only if an already-approved clause explicitly requires revision/binding; R7 for its existing schema/contract interpretation | First identify the already-approved clause that names the exact revision/binding dependency; only then prove exact read. Never infer from current_revision or projection. | Launch predicate owner must establish dependency before edge becomes mandatory. | CONDITIONAL — not part of mandatory Launch read set otherwise. |
| P-06 — §3 L48 Event type/version | F740-P06-A..D | R4 + R7 | Read authoritative event envelope; validate exact event_type=execution.start_failed and event_schema_version=1 under existing schema authority; preserve unsupported-version UNVERIFIABLE boundary. | Event schema owner. No Evidence format version is inferred. | MAPPED — event reader/schema validator conformance absent. |
| P-07 — §3 L49 Host event authority | F740-P07-ROOT | R4 + R7 for event source/actor contract; separate LA-01 durable Host observation requirement is not discharged by this edge | Validate source/actor fields against the existing Host-authored authority contract; reject caller, Extension, DOM, Executor and imported claims. Separately require owner-defined durable Host observation/revalidation evidence for LA-01. | Host authority contract owner; LA-01 owner evidence absent. | PARTIAL / BLOCKED — semantic authority edge mapped; durable Host observation remains BLOCKED. |
| P-08 — §3 L50 Exact Evidence reference | F740-P08-A..C; C-05/C-06/C-07 complete-scan/cardinality owners | R4 + R1; R8 same-snapshot constraint | Compare event payload evidence_id to immutable Evidence identity. For zero result, reference P-11 complete-prefix proof and integrity gate; do not implement a second scan. | Event owner and Evidence owner; P-11 owns scan mechanics/cardinality. | MAPPED — exact match edge mapped; complete scan proof belongs to P-11 and remains unimplemented. |
| P-09 — §3 L51 Event envelope association | F740-P09-A..E; C-02 owns event.task_id relation; C-03 only shared no-inference aspect | R4 + R1 + R7 | Validate event task_id and execution_attempt_id against Evidence; validate host_session_id only as existing envelope schema field; do not add it to Evidence association or HostSession lookup. | Event schema owner and Evidence association owner. | MAPPED — reader/schema conformance absent; no Host-session lifecycle edge. |
| P-10 — §3 L52 Event payload semantics | F740-P10-A..D | R4 + R7 | Validate reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started and observed_at_utc under existing supported schema; distinguish established malformed persisted data from unsupported validator/schema. | Existing event schema/validator owner. | MAPPED — existing validator authority and adapter evidence absent. |
| P-11 — §3 L53 Complete event search/uniqueness | F741-P11-A..F; C-05..C-09 | R4 + R5 + R8; R6 for transaction proof over scanned prefix | Prove complete authoritative prefix 1..captured head; deterministic full coverage; collect exact candidates; establish integrity and transaction completeness before cardinality. Zero=MISSING, one=UNIQUE_CANDIDATE, multiple=AMBIGUOUS_DUPLICATE only after valid complete scan. | Event-ledger owner, ledger metadata owner and transaction-group owner. C-05 owns scan; C-06..C-09 own result gates. | PARTIAL — semantic mapping complete; actual page reader, pagination and integrity proof absent. |
| P-12 — §3 L54 Captured ledger head | F741-P12-A..G; D-01 snapshot-before-capture dependency | R5 + R8 | Capture last_event_sequence, last_event_hash, genesis and hash-profile identity only after snapshot establishment. Prove empty-ledger seq=0 and configured genesis hash; non-empty final event must agree with head. | Ledger metadata owner; R8 snapshot owner. P-12 capture ordering remains separate from P-17 snapshot identity. | PARTIAL — logical fields and order mapped; metadata authority/reader proof absent. |
| P-13 — §3 L55 Event-to-transaction membership | F741-P13-A..G; F743-P13-F-A/B/C; D-03 enlistment dependency | R6 + R4 + R8 | Prove exactly one metadata row per transaction identity; complete declared membership; expected count, ordinal continuity, sequence range, common identity/purpose/time and each event's actual group membership. | Transaction-group owner and event-ledger owner. Metadata resolution and membership proof are distinct evidence. | MAPPED / PARTIAL — semantic checks mapped; complete membership reader and adapter proof absent. |
| P-14 — §3 L56 Required event relationships | F741-P14-A..D; F743-P14-A-SCOPE, P14-B-SCOPE, P14-D-A/B | R4 + R6 + R7 | Validate only already-defined required event identities and schema-defined causal references; use transaction membership evidence; prohibit timestamp, adjacency or task_id-only inference. | Owning lifecycle contract must enumerate exact required event identities; owning schemas/contracts must enumerate exact causal edges. | PARTIAL / OWNER SOURCE REQUIRED — no identities or causal edges may be invented. |
| P-15 — §3 L57 Event hash-chain integrity | F741-P15-A..F; F743-P15-F-A/B/C; C-11 snapshot owner | R4 + R5 + R7 + R8 | Prove genesis linkage, continuous sequence, previous_event_hash linkage, recomputed event_hash under existing applicable profile, and final event/head agreement. Missing/unsupported profile or incomplete proof is UNVERIFIABLE. | Existing ledger write-side hash/canonicalization contract and profile owner. | PARTIAL — source-defined validation mapped; profile authority and runtime proof absent. |
| P-16 — §3 L58 Evidence registration relationship | F741-P16-A..D; F743-P16-C-SCOPE | R1 + R4 + R6 + R7 + R8 | Read immutable Evidence and existing evidence.registered@1 event from authoritative transaction history; validate only fields/relationships explicitly defined by approved registration contract; keep content_digest distinct from evidence_digest. | Evidence registration contract owner must enumerate exact finite fields/relationships. | PARTIAL / OWNER SOURCE REQUIRED — no field/edge expansion or digest equivalence. |
| P-17 — §3 L59 Same-UoW consistency | F741-P17-A..F; F743-P17-E-A, P17-E-REF, P17-F-A/B/REF; C-10/C-11 | R8 constrains R1-R7 | Prove one active RO-UoW, one connection, one stable logical snapshot, all required readers enlisted, snapshot-before-capture, no out-of-band connection, nested UoW, stale prior-attempt object, mixed snapshot or lazy write. | Adapter/UoW owner and every reader owner. One UoW, one connection, snapshot and enlistment remain separate assertions. | PARTIAL — exact logical invariants mapped; adapter conformance evidence absent. |
| P-18 — §3 L60 Projection usage | F741-P18-A..E; F743-P18-D-A..E, P18-E-A/B; C-12 repair capability owner | No R-family projection reader for Launch matching/uniqueness. R8 only if separate independently approved use is later authorized. | Evidence must show Launch matching/uniqueness is sourced from authoritative event history, not projections. Projection cannot prove existence, absence, uniqueness, Host authority or association. Projection absence never becomes MISSING. | AUTH-31.2.2 / AUTH-31.2.8 cross-owner wording remains open; separate use requires explicit owner approval. | EXCLUDED from Launch event matching/uniqueness; separate use CONDITIONAL and not admitted. |
| P-19 — §3 L61 Read-only capability boundary | F741-P19-A..F; F743-P19-C-A/B, P19-E-A/B/C; C-12 | R8 cross-cutting capability proof; no additional record reader | Prove exposed verification surface is read-only: no append, update, commit, status transition, rebuild, repair or migration; boundary violation invalidates attempt. | Adapter/port owner and RO-UoW owner. No API names or implementation surface inferred. | PARTIAL — capability contract mapped; actual capability surface not inspected/proven. |
| P-20 — §3 L62 Retry and cleanup | F741-P20-A..E; F743-P20-B-A..E, P20-C-A..F | R8 cross-cutting lifecycle/invalidation proof; retry repeats R1-R7 complete read set | Prove invalidation/read/cleanup failure discards prior records, pages/cursors, head, candidates and integrity results; new UoW and full read-set restart; failure never becomes MISSING, zero or PASS. | UoW factory/lifecycle and adapter cleanup owner. Failure result taxonomy remains owner-defined. | PARTIAL — semantic lifecycle mapped; observable invalidation/cleanup/retry evidence absent. |

## 5. Edge evidence contract

The following evidence categories are required to close an edge. They are evidence expectations, not new schema fields or newly authorized artifacts.

| Evidence label | What must be demonstrated | Applicable edges | Current state |
|---|---|---|---|
| E-RD-01 — Authoritative reader ownership | Named owning contract for each logical reader and its source of truth. | R1-R7 | Incomplete; capability names are logical only. |
| E-RD-02 — Exact identity/association proof | Requested key, returned immutable identity and exact approved relationship comparisons. | P-01..P-04, P-08..P-09, P-16 | Semantic requirements mapped; implementation proof absent. |
| E-RD-03 — Event scan completeness proof | Full sequence-prefix coverage, deterministic pagination and captured-head termination, with no gaps/duplicates/reordering. | P-08, P-11, P-13..P-16 | Not established by adapter evidence. |
| E-RD-04 — Ledger integrity proof | Head/genesis/profile acquisition, sequence/hash-chain recomputation and terminal head agreement. | P-11..P-12, P-15 | Not established. |
| E-RD-05 — Transaction membership proof | Exact transaction metadata, complete declared membership, count/ordinal/range and event membership. | P-13..P-16 | Not established; P-14 and P-16 owner scopes incomplete. |
| E-RD-06 — Schema/authority proof | Existing schema/version support, Host authority contract and payload validator evidence. | P-01, P-06..P-10, P-14..P-16 | Authority sources/format support not fully pinned; no new validators inferred. |
| E-RD-07 — Snapshot/enlistment proof | One active UoW, connection identity, stable snapshot, all required readers enlisted and snapshot-before-capture. | P-12, P-17 | Not established by concrete adapter evidence. |
| E-RD-08 — Read-only capability proof | Verification surface has no prohibited write/repair/migration capability. | P-18..P-19 | Contract mapped; concrete port surface not proven. |
| E-RD-09 — Invalidation/cleanup/retry proof | Observable invalidation/close outcome, state disposal and fresh full-read-set retry. | P-17, P-20 | Not established. |
| E-RD-10 — Durable Host observation | Independent Host-authored process-creation failure observation and durable revalidation under LA-01. | P-07 related but separate | BLOCKED; P-07's semantic authority check cannot substitute. |

A single evidence artifact may support more than one edge only where it proves the exact fact and snapshot required by each. Shared artifacts do not create duplicate readers or collapse distinct acceptance conditions.

## 6. Conditional, excluded and owner-dependent edge register

| Item | Edge disposition | Closure requirement |
|---|---|---|
| P-05 exact Task revision/binding | CONDITIONAL; R3/R7 edge is not mandatory absent an already-approved dependent Launch clause. | Existing clause must explicitly name the dependency and owning reader. No clause is inferred. |
| P-18 separate projection use | CONDITIONAL; no projection reader admitted. | Explicit independent owner-approved predicate clause, source alignment and same-snapshot proof; cross-owner AUTH-31.2.2/2.8 review first. |
| Projection for Launch event matching/uniqueness | EXCLUDED | No evidence can make a projection authoritative for this excluded decision under current S09. |
| P-14 required event identity inventory | OWNER SOURCE REQUIRED | Exact identities from existing approved lifecycle contract. |
| P-14 causal-reference inventory | OWNER SOURCE REQUIRED | Exact edges from existing owning schemas/contracts. |
| P-16 registration field/relationship set | OWNER SOURCE REQUIRED | Finite field/edge inventory from approved Evidence registration contract. |
| P-07 LA-01 durable Host observation | BLOCKED | Independent Host observation/revalidation contract and evidence source. |
| Legacy result reader | NOT REQUIRED | No edge in admitted Launch read set. |
| Host-session lifecycle reader | NOT REQUIRED | host_session_id remains event-envelope-only. |
| Trace IDs / FDR / TV-F6 mappings | UNRESOLVED | Exact authoritative mappings must be supplied; do not derive identifiers from local labels. |

## 7. Coverage and gap accounting

| Measure | F7.45 ruling |
|---|---|
| Source predicate rows mapped | 20 / 20 |
| S09 logical capability families registered | 8 / 8 |
| Predicate edge records | 20 |
| Canonical ownership clusters referenced | 12 (F7.44 local overlay) |
| F7.40 local references | 37 |
| F7.41 local references | 56 |
| F7.43 remediation references | 39 (lineage refinement, not additive) |
| Conditional read/use children | 4 |
| Owner-source scope items | 3 |
| Projection read for Launch event matching/uniqueness | EXCLUDED |
| Concrete repository/adapter reader methods proven | 0 established by this documentation review |
| End-to-end read-set implementation conformance | NOT ESTABLISHED |
| Durable Host observation LA-01 | BLOCKED |
| AUTH-31 full claim denominator | UNKNOWN |
| AUTH-31 full required-edge denominator | UNKNOWN |
| Unique atomic runtime-check denominator | UNKNOWN |
| Exact authoritative Trace IDs | UNRESOLVED |
| Exact FDR / TV-F6 mapping | UNRESOLVED |

“20/20 mapped” means each S09 parent predicate has an explicit logical edge disposition. It does not mean every child atom has a unique reader, that all edge proofs exist, or that the complete AUTH-31 universe is covered. The 20 rows include cross-cutting, conditional and excluded cases; they must not be added to the 8 capability families as though they were 20 new readers.

### 7.1 Predicate areas still partial

1. P-01: Evidence owning format/version authority and reader conformance.
2. P-07: durable Host observation/revalidation under LA-01.
3. P-11/P-12/P-15: complete event scan, authoritative metadata and hash proof by a real adapter.
4. P-13/P-14: complete transaction membership plus source-owned required-event and causal-edge inventories.
5. P-16: exact registration field/relationship inventory.
6. P-17/P-19/P-20: concrete adapter proof for snapshot, read-only capability, invalidation, cleanup and retry.

These are evidence/owner gaps, not permission to add readers, fields or runtime checks speculatively.

## 8. Readiness ruling

F7.45 result: **PARTIAL — LOGICAL PREDICATE-TO-READ-SET TRACEABILITY IS EXPLICIT FOR ALL 20 S09 P-ROWS; THE EIGHT REQUIRED CAPABILITY FAMILIES ARE NOT PROVEN TO EXIST AS IMPLEMENTED READERS. OWNER-SCOPE ITEMS, LA-01, ADAPTER CONFORMANCE, EXACT TRACE/FDR/TV-F6 MAPPINGS AND GLOBAL DENOMINATORS REMAIN OPEN.**

PR01-E Evidence Verification Exit Gate remains **NOT PASSED**. Launch Evidence verification remains **NOT READY / BLOCKED**. No PR01-E acceptance is implied by documentation coverage.

## 9. Required next stage

**F7.46 — Read-Set Edge Evidence Gap and Owner-Closure Matrix**

For every R1-R8 edge, classify the exact missing proof as one of:
- owning contract/source missing;
- logical capability not bound to a concrete adapter;
- adapter method/capability evidence missing;
- same-snapshot/enlistment proof missing;
- integrity/membership proof missing;
- owner-scope decision missing;
- implementation conformance not assessed.

Identify the smallest owner evidence package that can close each gap. Do not allocate Trace IDs, infer missing schema/causal edges, or start implementation.

## 10. Safety and non-authorization

- Documentation-only. No S09 source contract, F2/F3/F4 index, FDR catalog, TV/F6 vector, schema, fixture, test, CI or runtime artifact is changed.
- No implementation, SQL, repository method, adapter, database operation, migration, projection read/write/rebuild/repair or test/CI execution is performed.
- No event identity, causal edge, registration field, reader or owner decision is invented.
- No Trace/Profile/Check/verifier/ReasonCode identifier is allocated.
- No Evidence registration permission, Evidence format/version authority or new association is created.
- No failed/rejected status semantics are changed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged. No merge, close, branch deletion or Draft-state change is authorized.

---

F7.45 logical edge traceability only. It does not establish concrete adapter implementation, operational readiness or global AUTH-31 completeness.


## 8. C05-F03 current Launch conditional-edge disposition — 2026-12-16

The controlling decision is `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`.

P-05's TaskRevision/revision-binding edge is conditional in the general traceability model and **EXCLUDED** from the currently admitted Launch predicate under AUTH-31.2.10 XCR-01. No TaskRevision, request_revision, current_revision, request_digest or Policy/Authorization binding reader is part of the mandatory Launch set. Projection cursor edges are likewise excluded from Launch event uniqueness and transaction-group membership proof under XCR-02. Required Evidence, Attempt, Task, event, ledger-head, transaction-group and RO-UoW capabilities remain as already mapped.

This closes the C05-F03 design question only. It does not change the broader predicate graph, resolve LA-01/LV-01/LV-02/VS-01, or prove any concrete adapter edge.
