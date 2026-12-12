# PR01-F.7.42 — Cross-Batch Child-Atom Identity, Duplicate/Dependency Reconciliation and Predicate-to-Read-Set Coverage Audit

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Inputs:
  - F7.40 — P-01 through P-10 child-atom identity and exact-anchor review
  - F7.41 — P-11 through P-20 child-atom identity and exact-anchor review
  - AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure (S09)
- Scope: cross-batch reconciliation of all local child references derived from S09 §3 P-01 through P-20 and mapping to S09 §4.1/4.2 logical read-set inventory.
- Change class: documentation-only reconciliation and coverage audit.
- Result: **PARTIAL — 93 UNIQUE LOCAL REVIEW IDENTIFIERS RECONCILED AGAINST 20 SOURCE PREDICATE ROWS AND 8 REQUIRED LOGICAL READ-CAPABILITY FAMILIES. AT LEAST 4 DIRECT DUPLICATE/OVERLAPPING CHECK PAIRS AND 14 COMPOUND OR OVER-BROAD CHILD DEFINITIONS REQUIRE REFERENCE-ONLY DEDUPLICATION OR FURTHER ATOMIZATION. FOUR CHILD REFERENCES ARE CONDITIONAL, NOT UNCONDITIONAL LAUNCH READ OBLIGATIONS. GLOBAL AUTH-31 CLAIM/REQUIRED-EDGE DENOMINATORS REMAIN UNKNOWN.**

## 1. Audit purpose and governing interpretation

F7.40 and F7.41 assigned local review identifiers to source predicate rows P-01 through P-20. F7.42 checks whether the combined set is internally coherent, whether the same acceptance condition has been counted more than once, whether child descriptions remain atomic, and whether the resulting coverage maps to the actual logical read-set inventory in S09 §4.

The local identifiers are:
- F7.40: `F740-Pnn-X`, scoped to P-01 through P-10.
- F7.41: `F741-Pnn-X`, scoped to P-11 through P-20.

They are documentation audit references only. They are not authoritative Trace IDs, Profile IDs, Check IDs, verifier IDs, ReasonCodes, schema identifiers, runtime checks or registry allocations.

A child reference is not automatically a unique runtime check. A single underlying read, comparison, invariant, or result boundary may support multiple source clauses. The canonical obligation must be counted once; other clauses may cite it as a dependency or use-site. Conversely, a row containing independently decidable fields or prohibitions must be atomized before it can be counted as a set of atomic obligations.

F7.42 does not rewrite the S09 contract and does not silently repair prior-stage arithmetic or classifications. It records the reconciled interpretation and identifies required downstream corrections.

## 2. Pinned source revisions and input integrity

| Input | Path | Blob SHA | Lines |
|---|---|---|---:|
| F7.40 | `docs/PR01-F-7-40-P01-THROUGH-P10-CHILD-ATOM-IDENTITY-AND-EXACT-ANCHOR-REVIEW.md` | `26634689cdae22f312a7f4f76eb42d733f54bd44` | 229 |
| F7.41 | `docs/PR01-F-7-41-P11-THROUGH-P20-CHILD-ATOM-IDENTITY-AND-EXACT-ANCHOR-REVIEW.md` | `696a3464bc55c607294c19a3afcaf364696c3b73` | 255 |
| S09 | `docs/PR01-E-AUTH-31-2-9-LAUNCH-EVIDENCE-PREDICATE-READ-SET-TRACEABILITY-CLOSURE.md` | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | Source pin from F7.39 onward |

All three files were re-fetched from the PR #102 target branch for this audit. Blob SHA values match the referenced pins. S09 P-row anchors are P-01 L43, P-02 L44, P-03 L45, P-04 L46, P-05 L47, P-06 L48, P-07 L49, P-08 L50, P-09 L51, P-10 L52, P-11 L53, P-12 L54, P-13 L55, P-14 L56, P-15 L57, P-16 L58, P-17 L59, P-18 L60, P-19 L61, and P-20 L62.

## 3. Reconciled identifier inventory

The two input documents contain 37 unique F7.40 identifiers and 56 unique F7.41 identifiers. No identifier string collision exists between the two namespaces.

### 3.1 F7.40 identifiers — 37

| Parent row | Local identifiers | Count | Conditionality / note |
|---|---|---:|---|
| P-01 | F740-P01-A, F740-P01-B, F740-P01-C, F740-P01-D, F740-P01-E | 5 | Documentation propositions |
| P-02 | F740-P02-A, F740-P02-B, F740-P02-C | 3 | Exact Evidence association and no-inference boundary |
| P-03 | F740-P03-A, F740-P03-B, F740-P03-C, F740-P03-D | 4 | Attempt identity and Task relation |
| P-04 | F740-P04-A, F740-P04-B, F740-P04-C, F740-P04-D | 4 | Task identity and event Task relation; overlaps P-03/P-09 |
| P-05 | F740-P05-A, F740-P05-B, F740-P05-C, F740-P05-D | 4 | A/B conditional reads; C/D accepted prohibitions |
| P-06 | F740-P06-A, F740-P06-B, F740-P06-C, F740-P06-D | 4 | Event type/version and interpretation boundary |
| P-07 | F740-P07-ROOT | 1 | Single Host-authority predicate reference; implementation remains blocked |
| P-08 | F740-P08-A, F740-P08-B, F740-P08-C | 3 | Exact payload reference; scan/result dependencies overlap P-11 |
| P-09 | F740-P09-A, F740-P09-B, F740-P09-C, F740-P09-D, F740-P09-E | 5 | Event association and host_session envelope semantics |
| P-10 | F740-P10-A, F740-P10-B, F740-P10-C, F740-P10-D | 4 | Payload field and disposition semantics |
| **Total** | | **37** | **2 conditional read children: P05-A and P05-B** |

### 3.2 F7.41 identifiers — 56

| Parent row | Local identifiers | Count | Conditionality / note |
|---|---|---:|---|
| P-11 | F741-P11-A through F741-P11-F | 6 | Complete scan and cardinality |
| P-12 | F741-P12-A through F741-P12-G | 7 | Head and integrity metadata capture |
| P-13 | F741-P13-A through F741-P13-G | 7 | Transaction metadata and membership |
| P-14 | F741-P14-A through F741-P14-D | 4 | Required event and causal relationships |
| P-15 | F741-P15-A through F741-P15-F | 6 | Hash-chain integrity |
| P-16 | F741-P16-A through F741-P16-D | 4 | Evidence registration relationship |
| P-17 | F741-P17-A through F741-P17-F | 6 | One UoW, connection, snapshot and enlistment |
| P-18 | F741-P18-A through F741-P18-E | 5 | A/D/E boundaries; B/C are conditional separate projection-use clauses |
| P-19 | F741-P19-A through F741-P19-F | 6 | Read-only capability boundary |
| P-20 | F741-P20-A through F741-P20-E | 5 | Invalidation, cleanup and retry |
| **Total** | | **56** | **2 conditional projection-use children: P18-B and P18-C** |

**Combined inventory: 93 unique local review identifiers = 37 F7.40 references + 56 F7.41 references.** This is an identifier count only. It is not the number of distinct runtime checks, source claims, required read-set edges, adapter methods, or test cases.

## 4. Direct duplicate and overlap register

The following relationships prevent naïve addition of all 93 identifiers as independent acceptance checks.

| Relationship | Reconciliation | Canonical treatment |
|---|---|---|
| F740-P03-C ↔ F740-P04-C | Both state the same symmetric equality: Attempt.task_id = Evidence.task_id. The second row does not establish a new edge. | Retain one canonical Evidence/Attempt Task-equality check; the other is a source-clause reference. |
| F740-P04-D ↔ F740-P09-A | Both require event.task_id to equal the Evidence/Task identity. Once the P-03/P-04 equality chain is established, the same event-to-Task equality must not be counted twice. | Retain one canonical event.task_id association check; link the second source row to it. |
| F740-P08-B ↔ F741-P11-D/P11-E | P-08-B says zero exact matches only after a complete valid scan. P-11-D says classify only after full scan; P-11-E defines zero=MISSING. The scan-completeness prerequisite is shared. | P-11 owns complete-scan/cardinality mechanics. P-08-B is a dependency reference, not a second scan or zero-classification check. |
| F740-P08-C ↔ F741-P11 complete-scan failure boundary | Both preserve incomplete scan/read as UNVERIFIABLE rather than MISSING. | Keep one canonical incomplete-scan disposition rule under P-11; P-08-C references it for the Evidence match result. |
| F740-P02-C ↔ F740-P09-D | Both constrain Evidence association against inferred or extra identifiers; P-09-D specifically excludes host_session_id from the event envelope association. | Keep P-02-C as the general no-inference boundary and P-09-D as a field-specific application/reference. Do not count the shared host_session exclusion twice. |
| F741-P12-E ↔ F741-P17 snapshot-order requirement | P-12 requires head capture after snapshot establishment; P-17 requires snapshot established before authoritative fact capture. | P-17 owns the canonical lifecycle/snapshot precondition; P-12 references it as a capture-order dependency. |
| F741-P17-B ↔ F741-P17-E (out-of-band connection portion) | One-connection rule and prohibition on out-of-band connection are two formulations of the same connection-identity invariant. | One canonical same-connection invariant; keep nested-UoW prohibition as a separate child after atomization. |
| F741-P17-C ↔ F741-P17-F (mixed-snapshot portion) | Stable snapshot and no mixed-snapshot use express the same snapshot-consistency invariant. | One canonical snapshot invariant; cached prior-attempt state and lazy write remain separate prohibitions. |
| F741-P18-E ↔ F741-P19-E (repair portion) | Projection mismatch must not be repaired by verifier; P-19 prohibits verifier rebuild/repair capability generally. | P-19 owns the capability prohibition; P-18 records the projection-specific application. |
| F741-P20-B ↔ F741-P17-F (cached prior-attempt portion) | Discarding prior attempt state on invalidation and not using cached prior-attempt objects are the same invalidation/reuse boundary. | P-20 owns the discard/retry lifecycle; P-17 references the prohibition on stale cross-attempt state. |

The first four rows are direct duplicate/overlap relationships affecting check counting. The remaining rows are shared invariant/dependency relationships. These are not ten additional obligations; they are reconciliation links.

## 5. Compound or over-broad child definitions requiring atomization

F7.41 described all 56 children as atomic. Cross-batch review finds that this blanket acceptance is too strong. The following child definitions each contain more than one independently decidable field, prohibition, failure condition or outcome boundary, or are too broad to establish one acceptance test without further decomposition.

| Child identity | Issue | Required treatment |
|---|---|---|
| F741-P13-F | Bundles common transaction identity, purpose and time consistency. Each can independently contradict. | Split into three child propositions or define one source-owned composite invariant with independently reported sub-results. |
| F741-P14-A | “Required event identities” is plural; multiple required event types can independently be present/missing/extra. | Enumerate each source-defined required event identity as a separate child only after exact source clause mapping. |
| F741-P14-B | “Causal references” is plural and may represent multiple independently invalid references. | Enumerate the exact source-defined causal reference edges; do not invent edges. |
| F741-P14-D | Bundles “adjacency” and “task_id alone” as two independent prohibited inference methods. | Split the two prohibitions or link each to its canonical no-inference atom. |
| F741-P15-F | Bundles missing profile, unsupported profile and incomplete proof; they have distinct failure causes despite a shared UNVERIFIABLE disposition. | Split causes into separate child identities or record separate subcase outcomes under an explicit canonical disposition rule. |
| F741-P16-C | “Relationship and event fields already required” is an open-ended set, not a directly atomic check. | Replace with exact owner-defined fields/edges from the approved registration contract; until enumerated, mark SCOPE_ONLY / UNRESOLVED. |
| F741-P17-E | Bundles out-of-band connection and nested UoW prohibitions. | Keep out-of-band connection as a reference to the canonical one-connection rule; split nested-UoW prohibition. |
| F741-P17-F | Bundles cached prior-attempt object, mixed snapshot and lazy write. These are separate failure modes; mixed snapshot overlaps P17-C. | Split stale-attempt reuse and lazy-write prohibitions; cross-reference P17-C for mixed snapshot. |
| F741-P18-D | Bundles five distinct proof categories: existence, absence, uniqueness, authority and association. | Split into five projection non-authority propositions or maintain one parent summary with explicit child references; do not count as one atomic check. |
| F741-P18-E | Bundles projection absence not becoming MISSING and projection mismatch not authorizing repair. | Split result-classification prohibition from repair-capability prohibition; link repair to P19. |
| F741-P19-C | Bundles no update and no commit capabilities. | Split update and commit capability checks if both are independently exposed by the adapter. |
| F741-P19-E | Bundles rebuild, repair and migration capabilities. | Split into three capability prohibitions or enumerate the exact read-only port capability surface. |
| F741-P20-B | Bundles discard of records, pages, head, candidates and integrity results. These are distinct retained-state classes that may be independently leaked/reused. | Preserve one parent invariant but enumerate independently testable state classes in child references; do not claim a single atomic check without such enumeration. |
| F741-P20-C | Bundles read failure and cleanup failure causes with three forbidden result classifications (MISSING, zero matches, PASS). | Split cause/result combinations or link to a canonical failure-disposition matrix with explicit per-cause coverage. |

**Disposition correction:** The above 14 rows are not independently accepted atomic children as currently worded. Their parent-level meaning remains source-supported, but the child atomization is **REMEDIATION REQUIRED**. The count of 56 F7.41 identities remains a count of references, not 56 accepted atomic propositions. Further splitting may create additional local child identities; do not retroactively pretend those identities already exist.

Additional conditionality:
- F740-P05-A and F740-P05-B are conditional Task revision/binding reads; not mandatory Launch read-set edges unless an already-approved Launch clause explicitly depends on them.
- F741-P18-B and F741-P18-C are conditional separate projection-use clauses. They do not authorize projection reads. The admitted Launch event matching/uniqueness path remains projection-free.

## 6. Canonical predicate-to-read-set coverage

S09 §4.1 defines eight logical read-capability families required for the admitted Launch case. The following mapping is semantic coverage only; it does not establish that an adapter, repository method or concrete reader exists.

| S09 §4.1 required logical capability | Canonical predicate coverage | Supporting local references | Coverage result |
|---|---|---|---|
| Immutable Evidence record reader | P-01, P-02, P-08, P-16 | F740-P01-A..E; F740-P02-A..C; F740-P08-A..C; F741-P16-A..D | SEMANTICALLY MAPPED; registration contract field scope remains unresolved |
| Authoritative ExecutionAttempt reader | P-03 | F740-P03-A..D | SEMANTICALLY MAPPED |
| Authoritative Task reader | P-04; P-05 only conditionally | F740-P04-A..D; F740-P05-A..D | SEMANTICALLY MAPPED; revision/binding conditional |
| Authoritative read-only event-ledger page reader | P-06 through P-11, P-14, P-16 | F740-P06-A..D; F740-P07-ROOT; F740-P08-A..C; F740-P09-A..E; F740-P10-A..D; F741-P11-A..F; F741-P14-A..D; F741-P16-B..D | SEMANTICALLY MAPPED; complete page/adapter proof absent |
| Ledger-head and genesis/hash-profile metadata reader | P-12 and P-15 | F741-P12-A..G; F741-P15-A..F | SEMANTICALLY MAPPED; metadata authority and adapter proof absent |
| Transaction-group metadata and complete membership reader | P-13, P-14, P-16 | F741-P13-A..G; F741-P14-A..D; F741-P16-B..C | PARTIAL; P-14 exact required event/causal edge inventory needs owner-level atomization |
| Existing schema/authority validation inputs | P-01 format; P-06 event schema; P-07 Host authority; P-09 envelope; P-10 payload; P-14 causal refs; P-15 hash profile; P-16 registration contract | F740-P01-D/E; F740-P06-A..D; F740-P07-ROOT; F740-P09-C/E; F740-P10-A..D; F741-P14-A/B; F741-P15-A..F; F741-P16-C | PARTIAL; Evidence format/version and registration field contracts remain unresolved |
| RO-UoW lifecycle/invalidation evidence | P-17, P-19, P-20; P-12 capture ordering | F741-P17-A..F; F741-P19-A..F; F741-P20-A..E; F741-P12-E | SEMANTICALLY MAPPED; real adapter evidence absent |

### 6.1 Conditional and excluded sources

| Source / capability | Treatment |
|---|---|
| Task revision/binding | Conditional only under an already-approved Launch clause; no mandatory reader added. |
| Projection readers | Excluded from exact Launch event matching/uniqueness. Any separate use requires explicit owner approval and same-snapshot source alignment; unresolved AUTH-31.2.2/AUTH-31.2.8 cross-owner wording remains open. |
| Legacy result data | Not required for the admitted Launch case. |
| Host-session lifecycle record | Not required; host_session_id remains event-envelope-only. |
| Durable Host launch-adapter observation | LA-01 remains BLOCKED. P-07 semantic Host-authority condition does not establish a durable observation reader or evidence store. |
| Extension, DOM, caller, Executor output, projections, timestamps, adjacency, partial pages, cached prior-UoW records | Not authoritative substitutes. |

## 7. Predicate dependency graph and canonical ownership

The following dependency relationships govern evaluation and counting:

1. **Evidence/Attempt/Task identity chain:** Evidence identity and association (P-01/P-02) anchor the exact Attempt (P-03), then the authoritative Task (P-04). P-05 is conditional and must not be pulled into the mandatory path.
2. **Event candidate identity:** event type/version (P-06), Host authority (P-07), exact Evidence payload reference (P-08), envelope association (P-09) and payload semantics (P-10) apply to an authoritative event candidate. Their common event-row read is one event-reader capability, not one reader per atom.
3. **Complete scan and uniqueness:** P-11 owns the full authoritative prefix scan and post-scan cardinality. P-08-B/C are dependent result guards; they do not create a second scan or separate pagination implementation.
4. **Head and hash proof:** P-12 captures the head/genesis/profile metadata after snapshot establishment; P-15 validates the chain and final head agreement against those captured values.
5. **Transaction integrity:** P-13 proves metadata and complete membership; P-14 validates source-defined required event identities and causal references. P-16's registration event relation uses the same authoritative event/transaction evidence but remains a distinct registration relationship.
6. **Snapshot and capability envelope:** P-17 establishes the shared UoW/connection/snapshot/enlistment constraints; P-19 enforces read-only capability; P-20 controls invalidation, cleanup and fresh retry. These are cross-cutting invariants, not additional per-record readers.
7. **Projection exclusion:** P-18 prevents projections from becoming evidence of event existence/absence/uniqueness/authority/association. It does not add a required read capability.
8. **Host durable observation:** P-07's Host-authored authority predicate does not discharge LA-01. Durable Host observation remains a separate blocked evidence requirement.

## 8. Denominator, acceptance and readiness ruling

| Measure | F7.42 ruling |
|---|---|
| F7.40 unique local references | 37 |
| F7.41 unique local references | 56 |
| Combined unique local references | 93 |
| F7.40 conditional children | 2 |
| F7.41 conditional children | 2 |
| Combined conditional children | 4 |
| Direct duplicate/overlap relationships requiring canonical references | At least 4 direct pairs; additional shared-invariant links listed in §4 |
| F7.41 child definitions requiring further atomization/scope repair | 14 identified |
| Eight S09 §4.1 logical capability families | All have semantic mapping; several remain partial/owner-blocked |
| Unique atomic runtime checks | UNKNOWN |
| AUTH-31 full claim denominator | UNKNOWN |
| AUTH-31 full required-edge denominator | UNKNOWN |
| Authoritative Trace ID allocation | UNRESOLVED |
| Exact FDR mapping | UNRESOLVED |
| Exact TV/F6 subcase mapping | UNRESOLVED |
| Adapter method/read capability existence | NOT ESTABLISHED |
| Implementation and integration conformance | NOT ESTABLISHED |

F7.40's 35 accepted documentation propositions and F7.41's prior 56 accepted atomicity headline are stage-local documentary classifications. F7.42 supersedes any interpretation that their sum is 91 distinct atomic runtime checks. F7.41's blanket atomicity claim is specifically qualified by the 14 remediation rows in §5.

**F7.42 result: PARTIAL — ALL 20 SOURCE PREDICATE ROWS HAVE LOCAL CHILD-REFERENCE COVERAGE AND THE EIGHT LOGICAL READ-CAPABILITY FAMILIES ARE SEMANTICALLY MAPPED. CROSS-BATCH DUPLICATION, CONDITIONALITY AND 14 COMPOUND/OVER-BROAD F7.41 CHILD DEFINITIONS ARE RECORDED. GLOBAL ATOMIC CHECK AND REQUIRED-EDGE DENOMINATORS REMAIN UNKNOWN.**

PR01-E Evidence Verification Exit Gate remains **NOT PASSED**. Launch Evidence verification remains **NOT READY / BLOCKED**.

## 9. Required remediation sequence

Next documentation-only work should proceed in this order:

1. **F7.43 — P-11 through P-20 compound child remediation:** atomize the 14 identified F7.41 compound/over-broad child definitions; retain parent lineage and exact S09 row anchors; do not mint authoritative Trace IDs.
2. **F7.44 — canonical duplicate/reference overlay:** publish one canonical check owner for the direct duplicate pairs and shared invariant links; make dependent child references point to the canonical identity rather than inflate counts.
3. **F7.45 — read-set edge traceability reconciliation:** map each canonical proposition to one of the eight logical capability families, snapshot constraints, owner and evidence requirement; keep unknown Trace/FDR/TV/F6 mappings explicitly unresolved.
4. Only after owner/source evidence is available may a later stage calculate a defensible complete denominator. Do not estimate or extrapolate it from local review rows.

## 10. Safety and non-authorization

- Documentation-only. No source contract, F2/F3/F4 index, FDR catalog, TV/F6 vectors, schema, fixture, test, CI or runtime artifact is changed.
- No implementation, database operation, adapter method, SQL, migration, projection read/write/rebuild/repair or test/CI execution is performed.
- No unresolved owner question is decided by inference.
- No Trace/Profile/Check/verifier/ReasonCode ID is allocated.
- No Evidence registration permission or Evidence format/version authority is created.
- No Host observation storage/reader is invented; LA-01 remains BLOCKED.
- No failed/rejected status semantics are changed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged. No merge, close, branch deletion or Draft-state change is authorized.

---

F7.42 cross-batch reconciliation only. The 93 identifiers are local audit references, not an accepted global requirement denominator.
