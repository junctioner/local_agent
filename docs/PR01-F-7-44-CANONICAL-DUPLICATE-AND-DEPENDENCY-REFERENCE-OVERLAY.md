# PR01-F.7.44 — Canonical Duplicate and Dependency Reference Overlay

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Inputs: F7.40, F7.41, F7.42, F7.43 and AUTH-31.2.9 (S09)
- Scope: canonical ownership of repeated predicates, shared invariants, dependent source clauses and remediated child references across P-01 through P-20.
- Change class: documentation-only identity/reference overlay.
- Result: **PARTIAL — 12 CANONICAL OWNERSHIP CLUSTERS AND 11 DEPENDENCY/OVERLAP RELATIONSHIPS ARE REGISTERED. FOUR DIRECT DUPLICATE PAIRS ARE COLLAPSED TO SINGLE CANONICAL CHECK OWNERS; SHARED-INVARIANT AND DEPENDENCY LINKS ARE KEPT DISTINCT WHERE THEY REPRESENT DIFFERENT ACCEPTANCE CONDITIONS. ALL 20 P-ROWS RETAIN SOURCE TRACEABILITY. THREE OWNER-SCOPE ITEMS AND ALL GLOBAL TRACE/FDR/TV-F6 AND DENOMINATOR GAPS REMAIN OPEN.**

## 1. Purpose and counting rule

F7.40 through F7.43 created local child references and exposed cross-parent repetition. This overlay designates a single canonical owner for each repeated acceptance condition and records dependent references without counting them as additional checks.

The overlay does not delete historical identifiers. It changes only their counting and dependency interpretation:
- A canonical owner defines the one acceptance condition and owns its evidence/result.
- A dependent reference cites the canonical owner and may add source lineage or a narrower use-site, but does not create another check for the same condition.
- A shared invariant may have multiple predicate consumers. It is counted once as an invariant, while consumer-specific conditions remain separately assessed.
- Two clauses that look similar are not merged when their independently testable conditions differ.
- Compound source rows remain parent summaries until F7.43 child references or owner source contracts provide a valid atomization.

Local identifiers remain documentation references only. No authoritative Trace ID, Profile ID, Check ID, verifier ID, ReasonCode, schema ID or runtime registry allocation is created.

## 2. Pinned inputs and integrity

| Input | Blob SHA |
|---|---|
| F7.40 P-01..P-10 | `26634689cdae22f312a7f4f76eb42d733f54bd44` |
| F7.41 P-11..P-20 | `696a3464bc55c607294c19a3afcaf364696c3b73` |
| F7.42 cross-batch audit | `4fa7077bb0feb6b3b5f8a6cc2407331e5936b44` |
| F7.43 compound-child remediation (corrected accounting) | `1001310d6fcdd0682c5cd063573612e71c953ad5` |
| S09 AUTH-31.2.9 | `f122956bb216726e7f873b0ed46b576ccc3e3be1` |

The source predicate anchors remain S09 §3 L43-L62 (P-01 through P-20 respectively). The inputs were re-fetched from the PR #102 branch before preparing this overlay; F7.43's corrected count is 39 references = 33 atomic propositions + 3 canonical references + 3 scope-only references.

## 3. Canonical ownership register

### 3.1 Identity and association

| Canonical owner | Canonical condition | Dependent/source references | Counting disposition |
|---|---|---|---|
| C-01 — F740-P03-C | Attempt.task_id exactly equals Evidence.task_id. | F740-P04-C | One symmetric equality check. P-04-C remains a source-clause reference, not a second equality check. |
| C-02 — F740-P04-D | Authoritative event.task_id equals the already-established Evidence/Attempt Task identity. | F740-P09-A | One event-to-Task identity check. P-09-A does not add a second event.task_id equality. |
| C-03 — F740-P02-C | Association is not inferred from timestamps, projections or partial identifiers. | F740-P09-D only for its shared no-extra-association/host_session_id aspect | General no-inference prohibition has one owner. P-09-D remains the field-specific statement that host_session_id is envelope-only; the shared non-association aspect is not counted twice. |
| C-04 — F740-P03-A/B and F740-P04-A/B | Exact lookup keys and returned identities for Attempt and Task. | None; these are separate identity/key checks, not duplicates of C-01/C-02. | Retain distinct canonical checks: requested key and returned immutable identity are different conditions. |

### 3.2 Event scan and cardinality

| Canonical owner | Canonical condition | Dependent/source references | Counting disposition |
|---|---|---|---|
| C-05 — F741-P11-A/B | Complete authoritative event-prefix coverage from sequence 1 through the captured head. | F740-P08-B; F741-P12-E only for snapshot ordering, not scan mechanics | One complete-prefix coverage obligation. P-08-B is a prerequisite reference and does not define a second scan. |
| C-06 — F741-P11-D | Cardinality is classified only after complete valid scan and required integrity proof. | F740-P08-B | One post-scan classification gate. P-08-B cites this gate for zero-match classification. |
| C-07 — F741-P11-E | A complete valid scan with zero exact matches yields MISSING. | F740-P08-B (zero-match precondition only) | One zero-result classification. P-08-B does not create a second zero-result rule. |
| C-08 — F741-P11-F | A complete valid scan with multiple exact matches yields AMBIGUOUS_DUPLICATE. | None | One multiple-match classification. Single-match remains UNIQUE_CANDIDATE, not final verification success. |
| C-09 — F741-P11 scan-failure boundary | Incomplete/unavailable/invalid scan cannot be converted to zero, MISSING or a completed cardinality result. | F740-P08-C; F741-P20-C result guards | One scan-completeness disposition owner. P-08-C is a dependent use-site; P-20 remains the broader invalidation/read/cleanup lifecycle rule. |

P-11 owns authoritative pagination, full-prefix coverage and cardinality. P-08 owns the exact Evidence payload match predicate. These are related but not the same check: exact candidate matching is distinct from proving that the scan was complete.

### 3.3 Snapshot, connection and lifecycle

| Canonical owner | Canonical condition | Dependent/source references | Counting disposition |
|---|---|---|---|
| C-10 — F741-P17-B | Every required reader uses the same single connection for the active attempt. | F743-P17-E-REF; out-of-band-connection portion of F741-P17-E | One connection-identity invariant. Nested UoW prohibition remains separately owned by F743-P17-E-A. |
| C-11 — F741-P17-C | All required facts are read under one stable logical snapshot. | F741-P12-E for capture ordering; F743-P17-F-REF and mixed-snapshot portion of F741-P17-F | One snapshot-consistency invariant. Head capture ordering is a dependent sequencing constraint; it is not another snapshot identity. |
| C-12 — F743-P19-E-B | Verification capability has no repair capability. | F741-P19-E parent lineage; F743-P18-E-B projection-specific use | One no-repair capability check. Projection mismatch is a use-site, not another capability. |

The one-connection, stable-snapshot and one-active-UoW constraints remain distinct:
- one active UoW is a lifecycle ownership condition;
- one connection is a resource identity condition;
- one stable snapshot is a consistency condition.
They must not be collapsed into one opaque “transaction works” assertion.

### 3.4 Additional shared-invariant/dependency links

| Link | Owner / reference | Relationship | Treatment |
|---|---|---|---|
| D-01 | F741-P12-E → F741-P17-C | Snapshot must exist before head/integrity capture. | P-17-C owns snapshot identity; P-12-E owns the capture-order dependency. Do not merge the ordering check into the snapshot check. |
| D-02 | F741-P17-A → F741-P17-B/C | One active UoW provides the attempt lifecycle within which one connection and one snapshot apply. | Lifecycle parent and resource/snapshot invariants remain separately assessable. |
| D-03 | F741-P17-D → F741-P17-B/C | Every required reader is enlisted in the same UoW/snapshot. | Enlistment coverage remains its own condition; it is not implied solely by connection identity. |
| D-04 | F743-P17-F-A → F741-P20-B / F743-P20-B-A..E | No prior-attempt object is reused; invalidation also requires disposal of source-enumerated prior-attempt state. | Related but distinct: prevention of stale use vs affirmative discard on invalidation. Do not collapse. |
| D-05 | F743-P17-F-B → F741-P19-A..F | Lazy writes are prohibited under read-only verification capability. | Retain lazy-write prohibition as its own observable/capability condition; read-only capability is supporting boundary. |
| D-06 | F743-P18-D-A..E → P-18 | Projection cannot prove existence, absence, uniqueness, Host authority or association. | Five distinct excluded proof categories; none is a projection read or a Launch read-set edge. |
| D-07 | F743-P18-E-A → F741-P11-E / C-07 | Projection absence cannot yield Launch MISSING. | P-11-E owns authoritative zero-match classification; P-18 exclusion prevents projection from satisfying its proof. |
| D-08 | F743-P19-C-A/B → P-19 | No update and no commit capabilities. | Two independently assessable capability exclusions. |
| D-09 | F743-P19-E-A/C → P-19 | No rebuild and no migration capabilities. | Separate from no-repair C-12; do not collapse all prohibited capabilities into one opaque flag. |
| D-10 | F743-P20-B-A..E → P-20 | Discard records, pages/cursors, head, candidates and integrity results after invalidation. | Five state classes are independently observable; together implement the source-defined discard-all invariant. |
| D-11 | F743-P20-C-A..F → P-20 | Read failure / cleanup failure cannot become MISSING / zero / PASS. | Six finite cause-result guards; do not duplicate P-11 scan failure guard where it is the same incomplete-scan cause. P-20 retains broader cleanup and invalidation scope. |

## 4. F7.43 remediation child disposition

The 39 F7.43 references are not 39 new obligations added on top of F7.40/F7.41. They refine original parent-child lineage:

| Original F7.41 child | Canonical treatment after F7.43 |
|---|---|
| F741-P13-F | Superseded as one broad acceptance row by F743-P13-F-A/B/C. Three independently assessable comparisons. |
| F741-P14-A | F743-P14-A-SCOPE; unresolved source-owned event identity set. No child event identities fabricated. |
| F741-P14-B | F743-P14-B-SCOPE; unresolved source-owned causal edge set. No causal edges fabricated. |
| F741-P14-D | F743-P14-D-A/B; adjacency and task_id-only prohibitions are separate. Timestamp prohibition remains F741-P14-C. |
| F741-P15-F | F743-P15-F-A/B/C; missing profile, unsupported profile and incomplete proof are separate UNVERIFIABLE causes. |
| F741-P16-C | F743-P16-C-SCOPE; exact registration field/relationship set awaits contract owner. |
| F741-P17-E | F743-P17-E-A nested-UoW prohibition; F743-P17-E-REF points to C-10 for out-of-band connection. |
| F741-P17-F | F743-P17-F-A stale prior-attempt object; F743-P17-F-B lazy write; F743-P17-F-REF points to C-11 for mixed snapshot. |
| F741-P18-D | F743-P18-D-A..E; five distinct non-authority proof categories. |
| F741-P18-E | F743-P18-E-A projection absence cannot be MISSING; F743-P18-E-B points to C-12 for repair capability. |
| F741-P19-C | F743-P19-C-A/B; update and commit capability exclusions. |
| F741-P19-E | F743-P19-E-A/B/C; rebuild, repair and migration capability exclusions. |
| F741-P20-B | F743-P20-B-A..E; five prior-attempt state classes to discard. |
| F741-P20-C | F743-P20-C-A..F; two failure causes × three forbidden result classes. |

F7.43 accounting is **39 references = 33 accepted atomic documentation propositions + 3 canonical-reference-only + 3 scope-only**. The three scope-only items are F743-P14-A-SCOPE, F743-P14-B-SCOPE and F743-P16-C-SCOPE. The three canonical references are F743-P17-E-REF, F743-P17-F-REF and F743-P18-E-B.

## 5. Conditions intentionally not deduplicated

These pairs have related wording but remain distinct because they have different inputs, evaluation points or acceptance outcomes:

1. **P-08 exact Evidence payload match vs P-11 complete scan:** one asks whether an event candidate references the requested Evidence; the other proves the authoritative search was complete and cardinality may be classified.
2. **P-11 zero vs multiple classification:** MISSING and AMBIGUOUS_DUPLICATE are distinct result predicates.
3. **P-12 head capture vs P-15 hash-chain validation:** metadata acquisition and integrity recomputation are separate.
4. **P-13 transaction metadata vs membership:** metadata row resolution and complete event membership proof are separate.
5. **P-14 required lifecycle events vs causal references:** exact source-owned event set and exact source-owned causal edge set are distinct; both inventories remain unresolved.
6. **P-16 Evidence registration relation vs P-01 Evidence identity:** the immutable record identity and its registration-event relationship are different conditions.
7. **P-17 one active UoW vs one connection vs stable snapshot vs reader enlistment:** lifecycle, resource identity, snapshot consistency and participation are independent invariants.
8. **P-17 stale-object non-use vs P-20 invalidation disposal:** one prohibits stale authoritative use; the other requires affirmative disposal on invalidation.
9. **P-18 projection exclusion vs P-19 no-repair capability:** proof-source exclusion and verifier capability exclusion have different owners.
10. **P-19 no update / commit / rebuild / repair / migration:** separately exposed capabilities must remain separately auditable.
11. **P-20 failure disposition vs retry lifecycle:** prohibited terminal classifications and the requirement to discard state/start a fresh UoW/repeat the complete read set are related but not identical.

## 6. Conditional and excluded obligations

| Item | Canonical disposition |
|---|---|
| F740-P05-A/B Task revision/binding reads | CONDITIONAL only if an already-approved Launch clause explicitly depends. Not mandatory otherwise. |
| F741-P18-B/C separate projection-use clauses | CONDITIONAL; no projection read is admitted by these references. |
| Projection in Launch event matching/uniqueness | EXCLUDED. |
| Legacy result data | Not required for admitted Launch case. |
| Host-session lifecycle reader | Not required; host_session_id remains event-envelope-only. |
| Durable Host launch-adapter observation LA-01 | BLOCKED; P-07 semantic Host-authority condition does not establish durable Host observation evidence. |
| P-14 event/causal inventory and P-16 registration field set | OWNER SOURCE REQUIRED; no inference. |

## 7. Canonical read-set ownership mapping

The overlay does not change the eight logical read-capability families in S09 §4.1.

| Logical capability family | Canonical owners / predicate families | Read-set impact |
|---|---|---|
| Immutable Evidence record | P-01, P-02, P-08, P-16 | Existing required capability; exact registration contract fields remain owner-unresolved. |
| ExecutionAttempt | P-03 | Existing required capability. |
| Task | P-04; P-05 conditionally | Existing required capability; revision/binding is not unconditional. |
| Authoritative event pages | P-06..P-11, P-14, P-16 | One event-page reader family; P-11 owns complete-prefix scan. |
| Ledger head/genesis/hash-profile metadata | P-12, P-15 | One metadata capability family; capture and validation remain separate checks. |
| Transaction-group metadata/membership | P-13, P-14, P-16 | Existing required capability; exact P-14 event/causal set remains unresolved. |
| Schema/authority validation inputs | P-01, P-06, P-07, P-09, P-10, P-14, P-15, P-16 | Existing validation inputs only; no new schema/authority source created. |
| RO-UoW lifecycle/invalidation evidence | P-17, P-19, P-20 | Cross-cutting lifecycle/capability evidence; not an additional record reader per child. |

## 8. Count and readiness ruling

| Measure | F7.44 result |
|---|---|
| Source predicate rows | 20 |
| F7.40 local references | 37 |
| F7.41 local references | 56 |
| F7.43 remediation references | 39 (lineage refinement; not additive) |
| Canonical ownership clusters | 12 |
| Dependency/overlap relationships | 11 |
| Direct duplicate pairs explicitly collapsed | 4 |
| Scope-only owner-source items | 3 |
| Conditional read/use children | 4 |
| Unique atomic runtime-check denominator | UNKNOWN |
| AUTH-31 full claim denominator | UNKNOWN |
| AUTH-31 full required-edge denominator | UNKNOWN |
| Authoritative Trace IDs | UNRESOLVED |
| Exact FDR / TV-F6 mapping | UNRESOLVED |
| Adapter methods and conformance evidence | NOT ESTABLISHED |

The 12 ownership clusters are a local overlay grouping, not a claim that the entire 93-reference inventory reduces to exactly 12 checks. Many other references remain independently owned by their predicate row or are not yet atomized. A complete global denominator cannot be calculated from the current inputs.

F7.44 result: **PARTIAL — REPEATED ACCEPTANCE CONDITIONS HAVE CANONICAL OWNERS; DEPENDENT REFERENCES NO LONGER INFLATE THE LOCAL COUNT; DISTINCT CONDITIONS REMAIN SEPARATE. OWNER-SCOPE, GLOBAL TRACEABILITY, ADAPTER CONFORMANCE AND COMPLETE DENOMINATORS REMAIN UNRESOLVED.**

PR01-E Evidence Verification Exit Gate remains **NOT PASSED**. Launch Evidence verification remains **NOT READY / BLOCKED**.

## 9. Required next stage

**F7.45 — Canonical Predicate-to-Read-Set Edge Traceability Register**

For each canonical proposition:
1. identify the exact S09 source clause and canonical owner;
2. map to one of the eight logical capability families, or mark as cross-cutting/exclusion/disposition;
3. record the evidence required to prove the edge;
4. identify owner/source authority and unresolved dependencies;
5. preserve conditional and excluded status;
6. keep Trace/FDR/TV-F6 mappings unresolved unless exact authoritative evidence is present.

Do not infer the full AUTH-31 denominator from local child counts.

## 10. Safety and non-authorization

- Documentation-only. No S09 source contract, F2/F3/F4 index, FDR catalog, TV/F6 vectors, schema, fixture, test, CI or runtime artifact is changed.
- No implementation, SQL, repository method, adapter, database operation, migration, projection read/write/rebuild/repair or test/CI execution is performed.
- No event identity, causal edge, registration field or owner decision is invented.
- No Trace/Profile/Check/verifier/ReasonCode identifier is allocated.
- No Evidence registration permission or Evidence format/version authority is created.
- No failed/rejected status semantics are changed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged. No merge, close, branch deletion or Draft-state change is authorized.

---

F7.44 canonical ownership/reference overlay only. It does not establish implementation conformance or global AUTH-31 completeness.
