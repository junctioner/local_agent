# PR01-F.7.12 — Traceability Coverage Denominator and Required-Edge Inventory

- Workstream: PR01-F — Contract Integration and CI Design
- Status: **DENOMINATOR MODEL AND KNOWN REQUIRED-EDGE INVENTORY DOCUMENTED; FULL PARAGRAPH-LEVEL DENOMINATOR REMAINS UNKNOWN**
- Date: 2026-12-12
- Target: PR #102 Draft, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: PR01-F.7.11 — Index Schema Reconciliation Decision Packet
- Scope: documentation-only inventory and coverage semantics
- Authority boundary: no source, index, schema, rule catalog, fixture, test, CI or runtime artifact is modified

## 1. Executive determination

This packet establishes a defensible denominator model for traceability coverage and inventories the required edge families already identifiable from the approved AUTH-30.x / AUTH-31.x contract set.

**The complete claim-/paragraph-level denominator is not yet numerically established.** The current 117-record index and its 56/56 source-pair coverage are not valid substitutes for that denominator. F3 explicitly describes the index as an initial graph rather than a complete claim-level graph; F4 retains the same limitation for AUTH-31.2 sub-contracts and historical artifacts. F7.3 requires every coverage dimension to have an authoritative denominator or an explicit UNKNOWN rule.

The packet therefore distinguishes:

1. **Known finite denominators** that are directly enumerated by normative sources (for example, 8 EvidenceTypes × 7 source types = 56 source-pair obligations; GE-01 through GE-10 = 10 gate obligations).
2. **Known required edge families** whose individual edges are traceable at the contract-subsection level but whose complete paragraph/claim atomization is not yet closed.
3. **Unknown denominators** where the authoritative source has not yet been exhaustively decomposed into independently testable claims, predicates, historical artifacts, owner evidence items or exact read-side obligations.

No percentage or overall completeness score is emitted. Unknown is not zero, not complete, and not a pass.

## 2. Reviewed source baseline

The following exact source blobs were read from the PR #102 branch for this inventory:

| Artifact | Blob SHA | Role in denominator model |
|---|---|---|
| F2 — Traceability Index Schema and Contract Drift Rule Catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | Index record/anchor requirements, FDR-001..023, coverage and gate semantics |
| F3 — Traceability Index Population and Coverage Reconciliation | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | Initial 82-record population and explicit coverage limitations |
| F4 — Authority, Digest, Predicate and Read-Side Traceability Expansion | `490828debc4aae6e7c9d33854a83025c6df1b824` | 117-record population and expanded edge families |
| AUTH-30.2 — Evidence Source/Producer Matrix | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | Eight EvidenceTypes × seven source types |
| AUTH-30.3 — Evidence Association Tuple Closure | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` | Per-type association and event-envelope boundaries |
| AUTH-30.4 — Per-Type Authoritative Record and Metadata Contract | `c2a553ac0138b3d8494a687698c66b2fb4e4b744` | Eight per-type authority/metadata contracts |
| AUTH-30.5 — Digest, Content Availability and Privacy Boundary | `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` | Digest domains, exact bytes, privacy, retention and content limits |
| AUTH-30.6 — Per-Type Check Predicates and Verification Status Semantics | `1073c031189a64b0a81aaaadf5f259b85cc6490d` | Eight per-type candidate predicate/status contracts |
| AUTH-30.7 — Positive/Negative Boundary Fixtures and Traceability Closure | `84f368283da67eef3bff564662bb782a73adc6a1` | Per-type fixture families and cross-cutting boundary cases |
| AUTH-30.8 — Profile/Check Identifier Allocation Readiness Audit | `41d86d177ce974df07d1a4e306f874322a06d1d2` | Eight EvidenceType Profile/Check readiness decisions |
| AUTH-31.2.15 — Owner Evidence Response Intake and Independent Acceptance Review | `d809f0ce36464fe1c2d2b7d62732f6ad32f631bf` | Owner evidence and independent acceptance requirements |
| AUTH-31.3.1 — Evidence Record Version Authority and Historical Compatibility | `a66eb20ca8f6156d6e83ff51c14e559dcbd1260e` | Format/version authority and historical compatibility matrix |
| AUTH-31.4.5 — Policy Evidence Historical Verification Readiness | `0c809c33584bf38bbfaec540eb95523f33f03168` | Policy historical lookup, snapshot, bytes, digest and owner requirements |
| AUTH-31.5 — Evidence Verification Contract Integration and Exit Gate Review | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Cross-type integration, GE-01..GE-10 and PR01-E exit decision |
| F7.3 — Deterministic Contract and Traceability Closure | `35f0a2c0c3d71f2782e28408463bc0fdd115409a` | Six coverage dimensions and unknown-denominator behavior |
| F7.10 — Independent Audit of F7.9 Consolidation | `cddb6e0614e1165f70bdf96262d2b174189e6271` | Independent confirmation that completeness gaps remain |
| F7.11 — Index Schema Reconciliation Decision Packet | `d25be59bf6c1340824283b7068a5b4747cc6bb6f` | Recommended strict-v1 schema reconciliation; no migration performed |

Current index reviewed for comparison: `docs/pr01f-traceability-index.v1.json`, blob SHA `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb`.

## 3. Denominator principles

### 3.1 Count obligations, not rows

A trace record is a representation of one or more required relationships; it is not itself proof that all required relationships have been identified. One record may support a contract edge while multiple independent claim edges remain absent. Conversely, one authoritative source paragraph may generate several obligations across EvidenceTypes, source types, event versions, predicates or gates.

Therefore:

- index record count is a numerator candidate, never a denominator;
- source-pair count is one finite dimension only;
- each dimension has its own typed denominator;
- the denominator must be derived from an authoritative source enumeration, not from the records already present;
- any incomplete source retrieval, unresolved source revision or unexhausted claim universe makes the affected denominator UNKNOWN;
- no aggregate percentage may hide a missing dimension.

### 3.2 Required-edge identity

A required edge must be independently identifiable by at least:

`requirement_id + dimension + source_artifact + source_revision + source_anchor + target_scope`

Where applicable, the edge also carries EvidenceType, source_type, event/version, predicate/check, fixture family, gate/blocker, owner role and exact historical object identity.

The requirement ID is a PR01-F-local inventory identifier only. It does not allocate a domain Profile, Check, EvidenceType, producer, event or blocker ID.

### 3.3 Status vocabulary

Use exactly these coverage dispositions in the future inventory/report layer:

| Disposition | Meaning | Coverage interpretation |
|---|---|---|
| `TRACE_PRESENT` | Exact required source/target edge is represented and its pinned source/anchor resolves | Count as traced only; does not mean the underlying runtime capability passed |
| `BLOCKED` | Required edge is identified, but required authority, owner evidence, artifact, adapter, bytes, privacy approval, profile or executable evidence is absent | Edge is known; dependent positive claim remains blocked |
| `NOT_APPLICABLE_AUTHORIZED` | The exact owning authority explicitly declares the exact scoped check/edge not applicable | Exclude only from that narrowly scoped applicable denominator; preserve the authority citation |
| `UNRESOLVED` | The required edge, exact source/anchor, denominator, owner, or disposition cannot yet be determined | Denominator is incomplete/UNKNOWN; never count as covered or absent-proof |
| `REJECTED` | An authoritative source explicitly rejects a source pair or association | This is a traced negative decision, not N/A and not a missing edge |

A rejected source pair remains part of the 56-pair denominator and must be traced. A blocked gate remains a known gate obligation. A missing or unavailable read is not an authorized N/A. The Evidence verification status `not_applicable` is not allocated for any EvidenceType by the current contract.

## 4. Finite denominator register

These are the finite sets that can be enumerated from the reviewed sources now. They are independent dimensions and must not be summed into one undifferentiated total because the same contract may participate in several dimensions.

| ID | Required-edge family | Authoritative denominator | Count | Current index count | Current trace disposition |
|---|---|---|---:|---:|---|
| D-01 | EvidenceType × source_type admission | 8 EvidenceTypes × 7 source_type values | 56 | 56 source records | 55 REJECTED; 1 narrow ADMITTED |
| D-02 | Per-EvidenceType association contract | Eight named EvidenceTypes | 8 | 8 association records | 7 BLOCKED; 1 narrow ADMITTED |
| D-03 | Per-EvidenceType authoritative record/metadata contract | Eight named EvidenceTypes | 8 | 8 authority records | Trace family exists; per-type outcomes remain subject to source-specific blockers |
| D-04 | Per-EvidenceType digest/content/privacy disposition | Eight named EvidenceTypes | 8 | 8 digest records | Trace family exists; byte/privacy/retention readiness remains incomplete |
| D-05 | Per-EvidenceType candidate predicate/status contract | Eight named EvidenceTypes | 8 | 8 predicate records | 8 NOT_READY; no executable Profile/Check allocation |
| D-06 | Per-EvidenceType fixture family | Eight named EvidenceTypes | 8 | 8 fixture records | 8 NOT_READY; specifications are not executed fixtures |
| D-07 | Canonical global exit gates | GE-01 through GE-10 | 10 | 10 gate records are required; index currently has 11 gate-kind records | GE-01..GE-10 remain carried forward; extra gate-kind record is not an extra canonical gate |
| D-08 | Six report coverage dimensions | F7.3 fixed dimension set | 6 | Report contract defines six dimensions; index records do not themselves establish their coverage result | Requires per-dimension calculated coverage |
| D-09 | Rule catalog traceability | FDR-001 through FDR-023 | 23 | Rule/vector traceability is represented in F5/F6/F7 artifacts, not as 23 index records | Requires exact rule-to-vector-to-report assertion inventory |
| D-10 | F5 test-vector traceability | TV-001 through TV-051 | 51 | Defined in F5/F7.3 artifacts | Specification trace exists; executable test evidence not established |
| D-11 | F6 supplemental vector traceability | F6-TV-001 through F6-TV-014 | 14 | Defined in F6/F7.3 artifacts | Specification trace exists; executable test evidence not established |

### 4.1 D-01 exact source-pair set

The 56 source-pair obligations are the full Cartesian product of:
- EvidenceTypes: `request`, `policy`, `authorization`, `launch`, `runtime`, `result`, `mock`, `import`;
- source types: `native_host`, `firefox_extension`, `user_interaction`, `executor_observation`, `imported`, `mock`, `chatgpt_dom`.

Current decision remains 55 rejected and one narrow conditional admission: `launch + native_host + execution.start_failed@1`. The 56 source-pair rows are complete for this dimension only. No other source admission is inferred.

### 4.2 D-02 association set

The eight per-type rows are the association obligations for the eight EvidenceTypes. Each row must preserve distinctions among:
- `task_id`;
- `execution_attempt_id`;
- `result_id`;
- event-envelope identifiers;
- semantic identity bindings that are not physical Evidence-manifest associations.

The current narrow Launch case requires exact `task_id + execution_attempt_id`; `host_session_id` remains event-envelope-only. No wildcard or propagation rule is inferred for other types.

### 4.3 D-07 canonical gate set

GE-01 through GE-10 are the canonical gate IDs. Proposed tracking labels are not additional canonical gates. A trace edge for a gate means the obligation and current state are represented; it does not mean the gate has passed.

### 4.4 D-08 six report dimensions

F7.3 defines exactly six coverage dimensions:
1. `source_pairs`;
2. `associations`;
3. `fixture_families`;
4. `blockers_gates`;
5. `rule_vector_traceability`;
6. `pinned_sources_anchors`.

Each dimension requires its own `covered`, `required`, `missing` and `coverage_state` semantics. `UNKNOWN` is required where the denominator is not authoritative or the inputs are incomplete. FDR-022 INFO is available only when inputs and denominators are complete; incomplete/unknown inputs remain REVIEW_REQUIRED under F5.1.

## 5. Required-edge inventory beyond finite cross-product dimensions

The following families are required for end-to-end traceability. Their existence is established by AUTH-30.x / AUTH-31.x, but their exhaustive paragraph-/claim-level atomization is not yet complete. Each family therefore has a **known scope with an UNKNOWN fine-grained denominator** until a source-by-source anchor inventory is completed.

| ID | Required-edge family | Minimum edge atoms to enumerate | Current disposition |
|---|---|---|---|
| E-01 | Normative source and revision pins | Every controlling AUTH-30.x/AUTH-31.x/F2/F5/F6 source, exact Git blob SHA, precedence role, supersession/review relation | Partially traced; full source universe/revision baseline must be revalidated |
| E-02 | Source anchors | Every normative heading, table, row key, subsection and paragraph that creates an independently testable rule or invariant | UNKNOWN; current 117 unique source-anchor pairs do not prove complete denominator |
| E-03 | Claim-to-authority edges | Every positive, negative, conditional, prohibited and unresolved claim mapped to its exact controlling authority and target claim | UNKNOWN; F3/F4 expressly say claim-level graph incomplete |
| E-04 | Producer/provenance edges | Each EvidenceType/source_type pair plus producer identity, authority, registration trigger, provenance and source-specific limits | 56 pair baseline known; owner-backed producer/registration evidence remains blocked for rejected/unadmitted cases |
| E-05 | Association/cardinality edges | Per-type physical tuple, semantic binding, event-to-manifest mapping, cardinality, uniqueness, ownership and non-propagation rules | Eight per-type summary rows known; paragraph-level event/tuple edge denominator UNKNOWN |
| E-06 | Authoritative record/metadata edges | Per-type authoritative record identity, exact version, metadata fields, source of truth, missing/duplicate/conflict behavior, immutability | Eight per-type summary rows known; fine-grained field/predicate edges UNKNOWN |
| E-07 | Digest-domain edges | Every digest domain, object, byte representation, algorithm, canonicalization/version, expected-digest authority, producer and prohibited equivalence | Eight per-type summaries plus cross-cutting digest families; exhaustive domain/field edge denominator UNKNOWN |
| E-08 | Exact-byte availability edges | Each byte-bearing historical object, source, retrieval path, exact representation, availability state, recomputation and failure behavior | BLOCKED where required; complete historical artifact universe UNKNOWN |
| E-09 | Privacy/secret/content edges | Data class, secret/PII boundary, minimization, access, retention, deletion/tombstone, backup/restore, scanning/redaction non-inference | BLOCKED/not demonstrated where required; owner-scoped artifact/retention denominator UNKNOWN |
| E-10 | Candidate predicate/status edges | Every per-type candidate predicate, exact input authority, positive condition, definitive contradiction, unavailable/ambiguous behavior, status transition | Eight per-type summary records; individual predicate count and executable status remain UNKNOWN/NOT_READY |
| E-11 | Profile/Check lifecycle edges | Per-type Profile/Check identifier, version, ownership, approval, lifecycle, status mapping and evidence binding | Zero of eight EvidenceTypes Ready; no Profile/Check allocated |
| E-12 | Read-side lookup edges | Every exact reader, lookup key, candidate-set boundary, uniqueness rule, completeness, missing/duplicate/ambiguous/conflict outcome | Partially traced; exact per-type reader denominator UNKNOWN; GE-05 blocked where not established |
| E-13 | RO-UoW/snapshot edges | Every authoritative reader enlisted in one connection/snapshot; transaction membership, invalidation, retry, cache isolation, independent-reader prohibition | Generic contract traced; concrete adapter proof outstanding; exact reader inventory UNKNOWN |
| E-14 | Historical compatibility edges | Every Evidence Record format/version family, decoder, schema, legacy state, migration prohibition and read-only compatibility rule | Conservative matrix traced; positive format/version authority and legacy support absent/blocked |
| E-15 | Owner evidence edges | Each required owner role × specific assertion × retained artifact × independent acceptance decision | One summary owner-evidence record does not enumerate all role/assertion/artifact obligations; denominator UNKNOWN; GE-01/GE-02/GE-07/GE-08/GE-09 blockers remain |
| E-16 | Fixture family and case edges | Each positive, negative, boundary, mutation, unchanged control, unavailable, ambiguity and regression case; exact expected finding/status | Eight per-type fixture families plus F5/F6 vectors specified; executable fixture inventory/evidence not established |
| E-17 | Rule-to-vector edges | Every FDR rule → evaluator/module → TV/F6 vector/subcase → report assertion → dependent claim | FDR-001..023 and TV/F6 identifiers known; complete edge-by-edge mapping needs independent inventory reconciliation |
| E-18 | CI/report/exit edges | Each report field, aggregation rule, exit code, required input, coverage dimension, CI layer and runtime/non-runtime distinction | Design contract present; CI/runtime execution evidence not established |
| E-19 | Blocker continuity edges | Every canonical GE gate/blocker → owner → required evidence → dependent claim → closure authority → status history | GE-01..GE-10 known; owner/closure evidence and complete claim dependency graph not closed |
| E-20 | Cross-contract non-inference edges | Every prohibited equivalence, inheritance, fallback, substitution, implicit admission, implicit N/A and status conflation | Multiple examples traced; complete paragraph-level inventory UNKNOWN |

## 6. Current index reconciliation — observed, not completeness

The current JSON index contains 117 records. Its observed relationship-kind distribution is:

| Relationship kind | Current records |
|---|---:|
| source | 56 |
| association | 8 |
| authority | 10 |
| digest | 11 |
| read-side | 4 |
| predicate | 9 |
| fixture | 8 |
| gate | 11 |
| **Total** | **117** |

Observed disposition distribution:

| Relationship kind | Disposition | Records |
|---|---|---:|
| source | REJECTED | 55 |
| source | ADMITTED | 1 |
| association | BLOCKED | 7 |
| association | ADMITTED | 1 |
| authority | UNVERIFIED | 9 |
| authority | BLOCKED | 1 |
| digest | BLOCKED | 11 |
| read-side | BLOCKED | 4 |
| predicate | NOT_READY | 9 |
| fixture | NOT_READY | 8 |
| gate | BLOCKED | 8 |
| gate | REJECTED | 2 |
| gate | NOT_READY | 1 |

These counts are a census of the current file only. They are **not** a denominator and are not interpreted as completeness percentages.

Important observations:
- The 10 authority records are not interchangeable with the eight per-type authority obligations; two records are cross-cutting.
- The 11 digest records include cross-cutting scope beyond the eight per-type summaries.
- The 11 gate-kind records do not create 11 canonical gates; GE-01..GE-10 remain the canonical set.
- The current index has 117 unique source-anchor pairs, but uniqueness does not establish that every required source anchor has been inventoried.
- No current record with `REJECTED` disposition may be reclassified as `NOT_APPLICABLE_AUTHORIZED`.
- A trace record marked BLOCKED/NOT_READY/UNVERIFIED is evidence that the obligation is represented with a non-passing disposition, not evidence that its underlying requirement is satisfied.

## 7. Six-dimension coverage computation contract

The future coverage inventory/report must calculate each F7.3 dimension independently.

| Dimension | Denominator source | Numerator rule | UNKNOWN condition |
|---|---|---|---|
| source_pairs | Exact 8 × 7 matrix in AUTH-30.2 | Exact pair edges with resolved source/target anchors and authoritative disposition | Any source matrix row missing, source revision unavailable or matrix authority ambiguous |
| associations | Eight per-type obligations plus separately enumerated event/tuple/cardinality rules | Each required association edge explicitly traced to exact owner authority | Event-to-manifest, tuple or cardinality edge universe not fully enumerated |
| fixture_families | Eight per-type families plus F5/F6 global and supplemental case/subcase inventory | Each required family/case has exact source, input, expected finding/status and dependency assertion | Fixture family or subcase enumeration incomplete; executable evidence is a separate state |
| blockers_gates | Canonical GE-01..GE-10 plus authoritative blocker/owner closure obligations | Each gate and dependent blocker has source, owner, evidence requirement, current state and closure rule | Owner/blocker registry or dependent-claim universe incomplete |
| rule_vector_traceability | FDR-001..FDR-023 × required evaluator/module/vector/report assertions; TV/F6 inventory | Every rule has exact definition, trigger, evaluator, vector/subcase and report assertion | Any rule/vector/subcase mapping or required assertion remains unenumerated |
| pinned_sources_anchors | Every required source artifact/revision and every required anchor/row/paragraph in the accepted source inventory | Every required pin and anchor resolves at exact blob SHA and has an explicit review state | Source inventory incomplete, source retrieval partial, anchor denominator unexhausted or any revision/pin unknown |

Coverage state mapping:
- `COMPLETE`: authoritative denominator known, all required inputs available, every required edge resolved and classified; this is a documentation-coverage statement only.
- `GAP`: denominator known and one or more required edges are missing or unresolved.
- `UNKNOWN`: denominator or required input universe is incomplete, unavailable, ambiguous or not authoritative.

A dimension cannot be COMPLETE merely because all currently indexed rows resolve. No aggregate percentage is permitted to override UNKNOWN.

## 8. Explicit NOT APPLICABLE boundary

Only a narrow, source-authorized N/A may be excluded from an applicable edge denominator. The reviewed sources provide at least one scoped example: AUTH-30.5 §7.4 states that byte-level checking is not applicable to the currently admitted Launch failure fact because no process output or executable bytes are Evidence content.

This scoped N/A:
- applies only to that exact Launch failure fact and byte-level check;
- does not make Launch Evidence verification-ready;
- does not authorize Evidence verification status `not_applicable`;
- does not make other digest, metadata, read-side, privacy or gate requirements N/A;
- must retain the exact source blob and anchor.

No broad N/A may be inferred from source-pair rejection, missing bytes, unsupported format, unavailable reader, missing owner evidence or blocked gate.

## 9. Unresolved denominator closure work

The following work is required before the fine-grained denominator can be declared complete:

1. Freeze the authoritative source set and precedence order for all controlling AUTH-30.x and AUTH-31.x artifacts, including exact blob SHA and supersession status.
2. Decompose each controlling source into an exhaustive list of normative headings, tables, stable row keys and paragraphs that create a testable obligation.
3. For each anchor, enumerate separate claims/invariants where one paragraph contains multiple independent obligations.
4. Enumerate per-type predicate atoms, including positive conditions, definitive contradictions, unavailable/ambiguous behavior and status consequences.
5. Enumerate every historical object and byte-retention assertion that a historical verification claim depends on.
6. Enumerate owner roles and individual evidence assertions; map each to the exact gate, dependent claim and independent acceptance evidence.
7. Enumerate every read-side query/reader, candidate set, uniqueness/completeness rule and transaction/snapshot enlistment dependency.
8. Enumerate every FDR-to-vector/subcase-to-report assertion edge, including all F5/F6 supplemental subcases and the F7.7 proposed clarifications without promoting proposals to normative authority.
9. Reconcile each required edge against current 117 records; assign one of the status values in §3.3 and explain every missing or blocked edge.
10. Independently review the denominator itself before calculating coverage. The denominator must not be generated by filtering the existing index.

Until these steps are complete, the denominator for E-02, E-03, E-05 through E-20 and any aggregate claim-level coverage remains **UNKNOWN**.

## 10. Non-authorization and preserved status

This packet does not:
- amend F2 or the v1 index;
- perform the F7.11 recommended index migration;
- declare complete paragraph-/claim-level traceability;
- change any of the 56 source-pair dispositions;
- approve any new source, producer, association, predicate, fixture or Profile/Check;
- turn a rejected/blocked/unverified condition into N/A or PASS;
- establish owner evidence, historical bytes, privacy/retention approval, exact read-side or concrete RO-UoW adapter proof;
- implement a checker, generate fixtures, execute tests or modify CI;
- enable runtime, Executor or production side effects;
- merge PR #102 or change its Draft state.

**PR01-E Evidence verification exit remains NOT PASSED.** GE-01 through GE-10 remain subject to the dispositions in AUTH-31.5. The current 117-record index remains schema-invalid under F2 v1 until the separately authorized F7.11 Path A migration is performed and accepted.

## 11. Recommended next step

Proceed to **PR01-F.7.13 — Required-Edge Atomization and Source-Anchor Inventory**. Begin with the controlling source set already pinned in this packet; decompose each source into exact normative anchors and independent obligation atoms, preserving the UNKNOWN denominator wherever source retrieval or paragraph-level completeness is not proven. Do not update the v1 index or F2 schema during atomization.

---

**F7.12 result:** finite denominators are identified; 20 additional edge families are catalogued; the current 117-record index is reconciled as an observed population only; the complete paragraph-/claim-level denominator remains UNKNOWN; no implementation or gate status advanced.
