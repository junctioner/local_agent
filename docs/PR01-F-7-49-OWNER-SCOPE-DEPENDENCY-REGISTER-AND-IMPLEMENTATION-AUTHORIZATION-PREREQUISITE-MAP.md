# PR01-F.7.49 — Owner-Scope Dependency Register and Implementation Authorization Prerequisite Map

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent: PR01-F.7.48 — Design-to-Source Gap Reconciliation and Implementation Readiness Boundary Audit
- Baseline: PR #102 head `1b4dde4d0f2392b83808fd4e66a698118b2c229e`
- Change class: documentation-only dependency register and prerequisite map
- Result: **PARTIAL — THREE FINITE OWNER-SOURCE DEPENDENCIES (P-14 EVENT IDENTITIES, P-14 CAUSAL REFERENCES, P-16 REGISTRATION RELATIONS), ONE PROJECTION CROSS-OWNER DECISION, AND THE INDEPENDENT LA-01 HOST OBSERVATION GATE ARE REGISTERED WITH EVIDENCE, ACCEPTANCE AND STOP CONDITIONS. R1-R8 IMPLEMENTATION PREREQUISITES ARE ORDERED WITHOUT INVENTING OWNER ANSWERS, TRACE IDENTIFIERS, GLOBAL DENOMINATORS OR IMPLEMENTATION AUTHORIZATION. PR01-E EXIT GATE REMAINS NOT PASSED.**

## 1. Purpose and governing decision

This register consolidates the outstanding owner-source and cross-owner dependencies that constrain any later AUTH-31 implementation or verification proposal. It distinguishes four separate questions:

1. **What is the approved contract scope?** Answered only by the relevant authoritative owner source and attributable owner decision.
2. **What capability exists in the inspected implementation?** Answered by immutable source references and behavior evidence.
3. **Does the capability conform at runtime?** Answered only by separately authorized and reproducible verification evidence.
4. **Is implementation or activation authorized?** Answered only by an explicit scope/authorization decision from the proper authority.

A document, proposal, inferred field list, source filename, silence, or successful local utility test cannot answer all four questions.

**Current decision: AUTH-31 implementation readiness is NOT ESTABLISHED. This document is a dependency map, not an implementation authorization or PR01-E gate approval.**

## 2. Authority and baseline references

| Reference | Immutable identity | Role in this register |
|---|---|---|
| F7.46 Owner Closure Matrix | `089178108715f155ee33a92a368caf6c3e99b4a4` | Eight capability families, ten evidence packages, three owner-scope gaps and cross-cutting gates |
| F7.47 Source/Adapter Inventory | `e8d2d5c83a22c1d5b21fe42e1e2f3cd9a25a1079` | Bounded source evidence; no AUTH-31 R1-R8 implementation closure |
| F7.48 Design/Source Reconciliation | `d760c1e5c6dd8b4312bf3c6763a2b6bdcac8d5a2` | M2.9 design-only versus inspected source boundary; NOT READY decision |
| AUTH-31.2.14 Owner Evidence Request | `f1aa09756ae6989c8681f34c14b333ae83421e2b` | LA-01 O-01..O-07 owner evidence acceptance requirements |
| AUTH-31.2.15 Intake Review | `d809f0ce36464fe1c2d2b7d62732f6ad32f631bf` | No owner response; O-01..O-07 NOT ASSESSABLE |
| M2.7.3 authoritative event catalogue | Existing governing contract; exact source identity remains governed by its current repository revision | Sole authority for event names, semantics, producer, required associations and payload contracts |
| AUTH-30.2 / AUTH-30.3 / AUTH-31 | Existing governing authorization decisions | Preserve admitted source/event/association scope and all negative dispositions |

This register does not restate or amend the authoritative event catalogue. It does not establish new event identities, payload fields, registration permissions or evidence formats.

## 3. Owner-source dependency register

### 3.1 OSD-01 — P-14 finite required event identity inventory

- **Question:** What exact finite set of already-authoritative event identities is required by the approved Launch predicate and complete read-set?
- **Required source:** authoritative owner-maintained event/contract source aligned to M2.7.3 and the applicable approved Launch clause.
- **Required response:** exact event identity values, schema/version pairing where already defined, source path and immutable revision, ownership/provenance, applicability rationale, and explicit treatment of excluded/non-required events.
- **Acceptance:** every proposed identity is traceable to an existing authoritative contract; no event is added by inference from implementation convenience, timestamp order, adjacency, task_id, projection, or a generic lifecycle expectation.
- **Stop conditions:** missing owner attribution, conflicting source revisions, unbounded phrases such as “all relevant events,” absent source anchors, or a proposed event not authorized by the existing catalogue.
- **Current status:** **OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED.**
- **Effect:** exact required-event membership and its global denominator remain UNKNOWN. Do not allocate Trace IDs, Check IDs or verifier identities.

### 3.2 OSD-02 — P-14 finite causal-reference field/relationship inventory

- **Question:** Which exact already-defined event fields and relationships constitute required causal references for the approved Launch read-set?
- **Required source:** authoritative owner-maintained event schema/causality contract, aligned to the same event identity set as OSD-01.
- **Required response:** finite field/relationship list, owning event and schema version, source/target identity semantics, nullability/conditionality, authoritative source location and immutable revision.
- **Acceptance:** every edge is explicitly defined by an existing contract and has an unambiguous identity/relationship rule. Event ordering, timestamps, common task IDs, adjacency and projection links are not substituted for explicit causal references.
- **Stop conditions:** inferred edges, unbounded relation descriptions, mismatched event/schema revisions, or fields whose authority/meaning is not established.
- **Current status:** **OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED.**
- **Effect:** causal-edge completeness cannot be claimed or counted. Do not invent causal edges or compute a full required-edge denominator.

### 3.3 OSD-03 — P-16 finite Evidence registration relation inventory

- **Question:** Which exact existing fields and relationships establish registration of the immutable Launch Evidence record under the approved contract?
- **Required source:** authoritative Evidence registration contract and its accountable owner source, aligned with AUTH-30.3 and M2.7.3.
- **Required response:** finite registration fields/relationships, event identity and schema version, owning producer, Evidence identity binding, source path and immutable revision, explicit conditionality and exclusions.
- **Acceptance:** only already-approved fields and relations are included. Event-envelope fields do not automatically become Evidence manifest fields or registration permission. `content_digest` must not be equated with `evidence_digest`; `storage_ref=NULL` remains as already decided unless an explicit authorized decision changes it.
- **Stop conditions:** inferred manifest fields, new registration permission, invented storage references, digest semantic substitution, or missing authoritative source ownership.
- **Current status:** **OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED.**
- **Effect:** Evidence registration relation completeness remains unknown. No Evidence format/version/profile/check authority is inferred.

These three dependencies are separate. OSD-01 event membership does not imply OSD-02 causal-edge membership; neither implies OSD-03 registration relation scope. A response to one does not close the others.

## 4. Projection cross-owner decision register

### 4.1 PRJ-01 — Launch matching and uniqueness exclusion

- **Current decision:** Projection is **EXCLUDED** from Launch event matching and uniqueness.
- **Required behavior:** matching, zero/multiple-match determination and event completeness must rely on the approved authoritative read/scan rules, not a derived projection.
- **Closure rule:** this exclusion remains in force. No design or implementation convenience can override it.

### 4.2 PRJ-02 — Any distinct projection use

- **Question:** Is any separately scoped projection use needed for transaction-group interpretation or another non-Launch purpose?
- **Required decision authority:** all affected contract owners, with explicit cross-owner approval and exact clause/scope identification.
- **Required response:** exact use case, owning projection and source events, authority limitations, rebuild/staleness semantics, relationship to authoritative event reads, and explicit statement that it does not participate in Launch matching/uniqueness.
- **Acceptance:** approval is explicit, attributable and limited to the stated use; no transitive permission is inferred for other predicates or checks.
- **Stop conditions:** partial owner concurrence, silent scope expansion, projection treated as event truth, or any attempt to bypass authoritative read-set completeness.
- **Current status:** **OPEN — NO DISTINCT PROJECTION USE ADMITTED.**
- **Effect:** until approved, projection remains excluded from all Launch matching/uniqueness and no new projection dependency is added to the AUTH-31 read set.

## 5. Independent LA-01 owner-evidence gate

LA-01 is not an ordinary schema-scope question and is not closed by OSD-01..03.

- **Scope:** EvidenceType=launch, source_type=native_host, exact event `execution.start_failed@1`.
- **Owner request:** AUTH-31.2.14, O-01 through O-07.
- **Latest intake:** AUTH-31.2.15 records no separate Host Launch Adapter owner response or evidence package.
- **Current state:** **BLOCKED — OWNER RESPONSE NOT RECEIVED / NOT VERIFIED; O-01..O-07 NOT ASSESSABLE.**
- **Required acceptance:** an attributable owner response with stated implementation/deployment boundary and exact immutable implementation/evidence references satisfying AUTH-31.2.14 §4, followed by independent provenance and acceptance review.
- **Prohibited substitutes:** the event itself, Audit hash-chain integrity, SQLite atomicity, PID absence, process enumeration, process-name matching, caller/Extension assertions, imported logs, reconstructed records, future interfaces or test doubles.
- **No-capability declaration:** if attributable and sufficiently bounded, it closes only the factual existence question within the declared boundary; it does not close LA-01, authorize a replacement design or permit implementation.

**LA-01 remains an independent blocking gate even if all three owner-source inventories are later accepted.** Conversely, a valid LA-01 response does not close OSD-01..03.

## 6. R1-R8 implementation prerequisite register

The following table defines evidence needed before a capability can be considered implemented for AUTH-31. It does not assign methods, class names, files, table names or code tasks.

| Capability | Minimum implementation evidence prerequisite | Additional conformance prerequisite | Current state |
|---|---|---|---|
| R1 Immutable Evidence reader | Concrete authoritative reader, immutable record identity, exact approved registration association and format authority | Exact-record retrieval, unsupported/corrupt/unavailable fail-closed behavior, no mutation | OPEN — no reader identified |
| R2 ExecutionAttempt reader | Concrete authoritative Attempt reader and exact identity/task binding | Correct attempt-to-task association and unavailable/ambiguous handling | OPEN — no reader identified |
| R3 Authoritative Task reader | Concrete authoritative Task reader with approved identity/revision semantics | Exact task/attempt/evidence binding; current TaskStore lookup is insufficient | OPEN — current store is bounded/insufficient |
| R4 Event page reader | Concrete authoritative append-only event page/cursor reader | Complete prefix scan through captured head; no partial-window absence claim | OPEN — no reader identified |
| R5 Head/genesis/hash metadata | Concrete authoritative head and genesis/hash-profile metadata reader | Sequence continuity, previous-hash linkage, recomputed hash and final-head match | OPEN — no reader/verifier identified |
| R6 Transaction membership | Concrete transaction-group metadata and complete membership reader | Exact membership, ordinal/order and complete group proof; owner-defined causal scope applied | OPEN — no reader identified |
| R7 Schema/authority inputs | Existing authoritative schema registry/validator and Host authority inputs for the admitted Launch case | Exact event/version/payload/producer authority validation; generic Task Protocol validation is insufficient | OPEN — partial capability, wrong scope |
| R8 Read-only UoW lifecycle | Concrete read-only UoW with one connection, one stable logical snapshot and all required readers enlisted | Read-only enforcement, invalidation, cleanup, discard-all-state and fresh full-read-set retry evidence | OPEN — no implementation identified |

### 6.1 Cross-cutting acceptance conditions

No R1-R8 capability is accepted solely because a class, interface, SQL query or test stub exists. Evidence must establish:
- exact source revision and ownership;
- authoritative identity and association semantics;
- complete/consistent reads under the approved snapshot;
- required readers enlisted in the same UoW;
- no hidden second connection, stale cache or independent snapshot;
- read-only behavior without append, repair, rebuild or mutation capability;
- unavailable, corrupt, partial, ambiguous or invalidated reads fail closed;
- invalidation discards all prior read state and retry starts a new UoW with the complete read set.

The implementation evidence packages EP-01..EP-08 must be mapped to these prerequisites using their existing definitions in F7.46. EP-09 remains owner-source intake for OSD-01..03; EP-10 remains projection cross-owner review. Do not redefine the evidence packages here.

## 7. Dependency ordering and gate logic

The prerequisite sequence is a partial order, not a claim that every task must be serialized or that implementation is authorized.

| Order | Dependency / gate | Must precede | Exit condition |
|---|---|---|---|
| D0 | Preserve current AUTH-30/AUTH-31 source/event/association scope and exclusions | All subsequent work | No scope drift; Launch remains the sole admitted case |
| D1 | OSD-01 event identity inventory | Final read-set membership and completeness mapping | Finite, attributable, source-anchored accepted inventory |
| D2 | OSD-02 causal-reference inventory | Causal validation and membership coverage | Finite, attributable, source-anchored accepted inventory |
| D3 | OSD-03 registration relation inventory | Evidence identity/registration association validation | Finite, attributable, source-anchored accepted inventory |
| D4 | PRJ-02 distinct projection decision, if any use is proposed | Any such projection use | Explicit cross-owner approval; otherwise no use |
| D5 | LA-01 owner response and independent acceptance | Launch Evidence readiness | Accepted independent durable observation/revalidation evidence; otherwise remains BLOCKED |
| D6 | Explicit implementation scope/authorization decision | Any implementation work | Authorized scope, owner, source baseline, boundaries and exclusions recorded |
| D7 | R1-R8 concrete implementation evidence | Runtime conformance assessment | Each capability has exact source and behavior evidence |
| D8 | Same-UoW/snapshot/read-only and complete-read-set evidence | AUTH-31 predicate evaluation | Cross-cutting lifecycle and consistency conditions proven |
| D9 | Separately authorized verification and trace/FDR/TV-F6 reconciliation | Formal exit-gate assessment | Exact verification evidence and mapping accepted; no denominator inferred |

D1-D3 are independent owner inputs but all must be available before claiming the complete P-14/P-16 scope is closed. D5 is independent of D1-D4 and remains a separate Launch gate. D6 is mandatory before implementation, regardless of how many design or owner-source items are closed. D7-D9 cannot be treated as completed by this documentation-only register.

## 8. State transition rules

Use the following evidence states consistently:

- **NOT REQUESTED:** no bounded request exists.
- **REQUESTED:** a bounded request is recorded; response is not implied.
- **RECEIVED / NOT VERIFIED:** material is present but provenance/content has not passed review.
- **NOT ASSESSABLE:** required source or evidence is absent/incomplete.
- **ACCEPTED — SCOPE ONLY:** finite authoritative contract scope is accepted; no implementation is implied.
- **IMPLEMENTED — SOURCE EVIDENCED:** exact implementation source and behavior are identified; runtime conformance is not implied.
- **RUNTIME CONFORMANT — VERIFIED:** separately authorized, reproducible runtime evidence has passed the defined criteria.
- **AUTHORIZED:** explicit approval exists for the exact next activity; this state is not inferred from any of the preceding states.

A transition must cite the evidence and decision authority supporting it. Silence, elapsed time, a merged document, passing unrelated tests or a source inventory cannot advance a gate.

## 9. Current consolidated status

| Dependency / gate | Current status | Can it be treated as closed? |
|---|---|---|
| OSD-01 P-14 event identity inventory | OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED | NO |
| OSD-02 P-14 causal-reference inventory | OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED | NO |
| OSD-03 P-16 registration relation inventory | OWNER SOURCE REQUIRED — NOT RECEIVED / NOT VERIFIED | NO |
| PRJ-01 Launch projection exclusion | EXCLUDED — retained | YES, as a scope prohibition, not as implementation evidence |
| PRJ-02 distinct projection use | OPEN — no use admitted | NO |
| LA-01 durable Host observation | BLOCKED — no owner response verified | NO |
| R1-R8 | 0 / 8 closed | NO |
| EP-01..EP-08 implementation evidence | Partial/not established per F7.46/F7.47 | NO |
| EP-09 owner-source intake | OPEN | NO |
| EP-10 projection cross-owner review | OPEN | NO |
| Explicit AUTH-31 implementation authorization | NOT GRANTED by this register | NO |
| PR01-E Evidence Verification Exit Gate | NOT PASSED | NO |
| Launch Evidence verification readiness | NOT READY / BLOCKED | NO |

The three owner-source inventories, projection review and LA-01 gate are distinct registers and must not be summed into a fabricated global denominator.

## 10. Scope of the next permissible documentation work

Until new attributable owner evidence or an explicit scope decision arrives, do not repeat the same owner review as if new evidence had arrived. The next documentation-only work may:
- maintain this register when actual source/owner evidence is received;
- check whether newly supplied material has immutable identity, provenance and complete scope;
- map accepted owner scope to existing F7.45/F7.46 predicate and evidence records without allocating formal identifiers;
- maintain the R1-R8 prerequisite matrix as implementation evidence becomes available through separately authorized work.

Do not:
- invent owner responses, names, signatures, declarations or missing contracts;
- create new schema, tables, fields, events, Ports, APIs, adapters or storage mechanisms;
- alter AUTH-30/AUTH-31 admitted or rejected scope;
- treat design completion as implementation approval;
- run tests, CI, migrations, database operations, Host processes or Executors;
- change PR state, merge or delete branches.

## 11. Denominator and identifier controls

- P-14 event identity denominator: **UNKNOWN** pending OSD-01.
- P-14 causal-edge denominator: **UNKNOWN** pending OSD-02.
- P-16 registration-relation denominator: **UNKNOWN** pending OSD-03.
- AUTH-31 full claim denominator: **UNKNOWN**.
- AUTH-31 full required-edge denominator: **UNKNOWN**.
- Unique atomic runtime-check denominator: **UNKNOWN**.
- No formal Trace ID, Profile, Check, verifier or ReasonCode is allocated by F7.49.
- F7.40/F7.41/F7.43 child-reference counts remain documentation lineage counts, not runtime-check denominators.

## 12. Non-authorization and safety

- Documentation-only. No source code, authoritative contract, schema, migration, database, fixture, test, CI, runtime or local user file is changed.
- No database or Host process is opened or run; no SQL, migration, OS process-creation or external side effect is performed.
- No owner answer, owner identity, signature, approval or no-capability declaration is fabricated.
- P-05 Task revision/binding remains conditional.
- P-14 event identity and causal-reference inventories remain OWNER SOURCE REQUIRED.
- P-16 registration relation inventory remains OWNER SOURCE REQUIRED.
- Projection remains EXCLUDED from Launch event matching/uniqueness; any distinct use requires explicit cross-owner approval.
- LA-01 remains BLOCKED until genuine owner evidence is received and independently accepted.
- No AUTH-31 implementation or Executor activation is authorized; `execution_enabled=false`; all Executors remain disabled.
- PR #102 remains Open / Draft / Unmerged. No merge, close, branch deletion or Draft-state change is authorized.

---

F7.49 is a bounded owner-scope and prerequisite register. It makes the remaining dependencies explicit without converting missing evidence into assumptions, design work into implementation, or prerequisite completion into authorization.
