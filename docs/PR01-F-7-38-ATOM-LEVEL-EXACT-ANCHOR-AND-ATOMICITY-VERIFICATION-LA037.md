# PR01-F.7.38 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-037

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent register: PR01-F.7.30
- Prior stage: PR01-F.7.37
- Scope: F723-LA-037 — projection source alignment, cursor integrity, aggregate ownership, reducer ordering, predicate-scoped projection requirements, absence and mismatch boundaries
- Change class: documentation-only source-anchor and atomicity audit
- Result: **PARTIAL — 13/15 PROPOSED F730-LA037 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 2 REQUIRE FURTHER ATOMIZATION. THREE OF FOUR EXISTING F728 LEAF CANDIDATES REQUIRE FURTHER ATOMIZATION; ONE LEAF IS ACCEPTED AT DOCUMENTATION LEVEL. PROJECTION IMPLEMENTATION CONFORMANCE AND GLOBAL ACCEPTANCE REMAIN UNRESOLVED.**

## 1. Determination

F7.30 proposes 15 child-of-child candidates under F728-LA037-01, -05, -06 and -08. This stage re-fetched the controlling AUTH-31.2.8 source from the target branch, verified its Blob SHA against the F7.28/F7.30 source pin, assigned narrow line anchors, and assessed independent atomicity.

The 13/15 accepted count is local to the 15 proposed F730 candidates. It means only that each accepted candidate states one independently assessable proposition directly supported by the pinned design source. It does not establish that projection readers, reducers, source-alignment verification, or snapshot binding are implemented or conformant.

F728-LA037-02, -03, -04 and -07 remain existing leaf candidates in F7.30. They were reviewed separately below and are not included in the 15 F730 candidates. Three contain multiple independently assessable conditions and require further atomization; F728-LA037-07 is accepted as one snapshot-binding proposition.

## 2. Source revision pin

| Source | Document | Blob SHA | Lines |
|---|---|---|---:|
| S08 | AUTH-31.2.8 — Projection Read-Side Source Alignment Contract Closure | `b177912ea1898ea6bfe451488848bd2c4550a128` | 408 |

S08 was re-fetched from the exact PR #102 branch. Its Blob SHA matches the F7.28/F7.30 pinned revision. All anchors below refer to this exact revision and use 1-based line numbering.

## 3. Candidate-by-candidate review

Disposition vocabulary:
- **ACCEPTED_ATOMIC** — one independently assessable contract proposition with a direct, narrow source anchor.
- **COMPOUND — SPLIT REQUIRED** — the candidate contains multiple independently testable conditions; it is not counted as accepted.
- **DUPLICATE / OVERLAP** — already represented by a canonical atom; retain a cross-reference, not a second count.
- **CONDITIONAL** — applies only when an approved predicate explicitly requires the projection; not an unconditional Launch requirement.

### 3.1 F728-LA037-01 — derived state, cursor and self-proof boundary

| Candidate | Exact S08 anchor | Disposition |
|---|---|---|
| F730-LA037-01-01 — projection is derived state | §3.1 L57; §3.2 L70 | **ACCEPTED_ATOMIC** — projection rows are derived current read models, not authoritative historical facts. |
| F730-LA037-01-02 — cursor identifies last consumed authoritative event | §3.1 L60-L61 | **ACCEPTED_ATOMIC** — projection cursor fields identify the last consumed event relevant to that projected aggregate; the cursor is not the global ledger head. |
| F730-LA037-01-03 — projection cannot prove its own correctness | §3.2 L70-L77 | **COMPOUND — SPLIT REQUIRED** — the source lists independently assessable proof gaps: consumed-event completeness, omitted relevant events, aggregate ownership of cursor event, correct reduction of history, and ledger-prefix completeness. Split those claims into separate child atoms; do not accept the summary as one atomic proposition. |

### 3.2 F728-LA037-05 — reduction completeness and stored projection comparison

| Candidate | Exact S08 anchor | Disposition |
|---|---|---|
| F730-LA037-05-01 — identify authoritative aggregate history | §4.3 L117-L118 | **ACCEPTED_ATOMIC** — identify the authoritative event history relevant to the aggregate within the captured complete ledger prefix. |
| F730-LA037-05-02 — validate event schema | §4.3 L119 | **ACCEPTED_ATOMIC** — apply existing event_type@schema_version validation to the relevant history. |
| F730-LA037-05-03 — apply existing reducer/state-machine order | §4.3 L120 | **ACCEPTED_ATOMIC** — use the existing reducer and applicable state-machine semantics in strict sequence_no order. |
| F730-LA037-05-04 — establish last relevant event | §4.3 L121 | **ACCEPTED_ATOMIC** — establish the last event relevant to the aggregate through the captured head. |
| F730-LA037-05-05 — compare stored state and cursor | §4.3 L122 | **COMPOUND — SPLIT REQUIRED** — comparison of reduced state to stored projection state and comparison of expected cursor to stored cursor are separately assessable. Split into state-equality and cursor-equality propositions. |

The mismatch classification in §4.3 L123 is a consequence of those comparisons; it does not authorize treating a single combined state/cursor comparison as one indivisible acceptance test.

### 3.3 F728-LA037-06 — reducer prohibitions and predicate scope

| Candidate | Exact S08 anchor | Disposition |
|---|---|---|
| F730-LA037-06-01 — no sorting by occurred_at_utc | §4.3 L125 | **ACCEPTED_ATOMIC** — reducers must not sort the authoritative event history by occurred_at_utc. |
| F730-LA037-06-02 — no skipping unsupported events | §4.3 L125 | **ACCEPTED_ATOMIC** — reducers must not skip unsupported historical events or reinterpret them using a newer schema. The prohibition is one bounded unsupported-event handling rule. |
| F730-LA037-06-03 — no ignoring failed transitions | §4.3 L125 | **ACCEPTED_ATOMIC** — reducers must not silently ignore a failed state transition. |
| F730-LA037-06-04 — source proof only for predicate-required projections | §4.3 L127 | **ACCEPTED_ATOMIC** — source-alignment proof is required for each projection actually used by the predicate; this does not require rebuilding or reading every projection for every predicate. |

### 3.4 F728-LA037-08 — projection absence semantics

| Candidate | Exact S08 anchor | Disposition |
|---|---|---|
| F730-LA037-08-01 — missing projection does not prove aggregate absence | §4.5 L137-L141 | **ACCEPTED_ATOMIC** — a missing projection row is not evidence that its aggregate or event does not exist. |
| F730-LA037-08-02 — predicate defines valid projection absence | §4.5 L143 | **ACCEPTED_ATOMIC** — only the owning predicate may define whether a validly absent projection is an acceptable business state. |
| F730-LA037-08-03 — projection absence never means no event exists | §4.5 L143 | **ACCEPTED_ATOMIC** — a missing projection must never be mapped to “no event exists.” This is the explicit prohibited result mapping, distinct from the broader epistemic limitation in -08-01. |

## 4. Existing F728 leaf candidate review

These rows are separate from the 15 F730 candidates and retain their existing identifiers.

| Existing leaf | Exact S08 anchor | Disposition |
|---|---|---|
| F728-LA037-02 — cursor event exists, identity pair agrees and is relevant | §4.1 L100-L101 | **COMPOUND — SPLIT REQUIRED** — (1) cursor event exists in authoritative ledger; (2) event_id/sequence pair agrees; (3) event is causally/semantically relevant to aggregate under existing envelope/reducer rules. |
| F728-LA037-03 — no borrowed cursor or inferred ownership | §4.1 L102 | **COMPOUND — SPLIT REQUIRED** — prohibit cursor borrowing from another aggregate and separately prohibit ownership inference from timestamps, similar identifiers, and adjacent sequence numbers. Each inference source can be independently assessed. |
| F728-LA037-04 — cursor integrity | §4.2 L106-L113 | **COMPOUND — SPLIT REQUIRED** — the paragraph includes: event_id/sequence identify the same event; sequence is positive; sequence is at/below captured head; progression is monotonic; cursor does not point to missing/unsupported/malformed/unrelated event; fields are not independently updated; cursor is not a projection version. Split these into separately assessable cursor invariants. Do not alter physical types or add fields. |
| F728-LA037-07 — same-snapshot binding | §4.4 L129-L133 | **ACCEPTED_ATOMIC — LEAF** — projection row, captured head, authoritative events and integrity metadata used for alignment are read through the same RO-UoW and stable snapshot; a different connection/prior-attempt cache/later head is inadmissible. If same-snapshot alignment cannot be established, the projection is UNVERIFIABLE for that predicate. |

## 5. Projection family scope and Launch exclusion

S08 §5 table L147-L157 inventories five existing projection families and their authoritative sources:

| Projection family | Existing identity | Authoritative source |
|---|---|---|
| TaskStateProjection | task_id | Task lifecycle and task-related audit events |
| AuthorizationStateProjection | authorization_id | Authorization lifecycle events and authoritative AuthorizationRequest |
| AttemptStateProjection | attempt_id | Execution lifecycle events and authoritative ExecutionAttempt |
| ResultStateProjection | result_id | Result ingestion/lifecycle events and authoritative Result record |
| EvidenceStateProjection | evidence_id | Evidence registration/verification lifecycle events and authoritative Evidence record |

This inventory describes source families only. It does not create an event-to-projection membership catalogue, expand the approved predicate, or prove the five reader capabilities are implemented.

For the currently admitted Launch Evidence uniqueness predicate, S08 §6.1 L224-L234 defines the authoritative read set: Evidence, Attempt and Task facts required by the approved association; captured ledger head and complete event prefix; transaction-group metadata/membership; genesis/hash-profile metadata; and any further authoritative record explicitly required by the final predicate traceability contract. All use one RO-UoW snapshot.

S08 §6.2 L236-L252 explicitly excludes all five projections from Launch event matching/uniqueness. A getter's availability does not make a projection predicate-required. S08 §6.3 L254-L265 further prohibits projection state/cursor/absence from substituting for the exact event match, complete pagination, uniqueness proof or valid negative lookup.

Therefore:
- no projection is added to the Launch Evidence read set by this audit;
- no projection can establish presence, absence, uniqueness, Host authority or Evidence association for the admitted Launch event;
- projection source-alignment obligations apply only when a separately approved predicate actually requires that projection;
- no F730 candidate creates a new predicate or approves projection use.

## 6. Failure, mismatch and rebuild boundaries

S08 §7 L267-L286 distinguishes positive persisted contradictions from incomplete proof:

- A stale cursor is FAIL only when persisted staleness is established; otherwise UNVERIFIABLE if completeness cannot be proved.
- A cursor ahead of the captured head, mismatched event identity/sequence, foreign aggregate cursor or state/reduction mismatch is FAIL when the same-snapshot contradiction is established.
- Missing required projection is FAIL only if the owner contract proves it should exist; otherwise UNVERIFIABLE.
- Explicitly permitted projection absence is valid only for that projection clause and does not prove source-event absence.
- Unsupported event/reducer format, read/timeout/connection error, invalidation, different snapshot, or incomplete authoritative source is UNVERIFIABLE.
- Neither FAIL nor UNVERIFIABLE maps to PASS or to a valid negative event lookup.

S08 §8 L288-L301 preserves rebuild/correction as a separate write-side workflow. Rebuild requires full ledger integrity validation and strict-order supported replay; it cannot repair broken chains, incomplete groups, unsupported schemas or causal-reference errors. Rebuild, repair, correction append and projection mutation are prohibited during Launch Evidence verification and read-only predicate evaluation.

This audit does not specify or invoke a rebuild, repair, correction event, projection write, or migration.

## 7. Cross-parent deduplication and atomization controls

1. F730-LA037-01-03 is a summary of five proof limitations at S08 §3.2 L70-L77; split the five claims rather than count the summary and its detailed claims twice.
2. F730-LA037-05-05 combines reduced-state equality and cursor equality; retain two child propositions.
3. F730-LA037-06-01/-06-02/-06-03 are distinct reducer prohibitions despite appearing in one source sentence.
4. F730-LA037-08-01 and -08-03 are related but distinct: one states what cannot be inferred from a missing row; the other prohibits a specific result mapping.
5. F728-LA037-02/-03/-04 remain compound leaf candidates; do not silently count them as one accepted proposition each.
6. F728-LA037-07 is a same-snapshot invariant, distinct from cursor identity, ownership and reducer correctness.
7. Projection-family inventory is not an event membership mapping and must not be expanded by inference.
8. The five projection families remain explicitly excluded from Launch Evidence event matching/uniqueness; do not add them to the Launch read set.

## 8. Requirement versus implementation evidence

S08 defines the source-alignment contract, not implementation conformance.

- Projection is derived state and cannot prove its own history completeness or correctness (S08 §3.1 L55-L66; §3.2 L68-L77).
- Global ledger head and aggregate cursor are different boundaries; a projection may legitimately lag global head, but cannot be declared current merely because its cursor is at/below head (S08 §3.3 L79-L90).
- Identity, ownership, cursor integrity and strict reduction requirements are specified (S08 §4.1-L4.3 L96-L127).
- Same-snapshot binding is required (S08 §4.4 L129-L133).
- Absence and failure dispositions are explicitly predicate-scoped (S08 §4.5 L135-L143; §7 L267-L286).
- Projection getters do not authorize verifier access where the approved predicate excludes them (S08 §6.2 L236-L252).
- Adapter/repository conformance tests are future evidence requirements; none are claimed implemented or run in AUTH-31.2.8 (S08 §9 L303 onward).

No SQL, schema, projection field, reducer, event mapping, reader API, cursor type, rebuild algorithm or physical implementation choice is added by this audit.

## 9. Traceability, readiness and safety gates

- Per-atom direct Trace IDs: **UNRESOLVED / NONE ESTABLISHED**.
- Exact FDR mapping: **UNRESOLVED** absent direct rule-level evidence.
- Exact TV/F6 subcase mapping: **UNRESOLVED**.
- Full AUTH-31 source/claim denominator: **UNKNOWN**.
- Full required-edge denominator: **UNKNOWN**.
- PR01-E Evidence Verification Exit Gate: **NOT PASSED**.
- Launch Evidence verification: **NOT READY / BLOCKED**; LA-01 remains BLOCKED.
- No source contract, F2/F3/F4 index, FDR, schema, fixture, test, CI or runtime artifact is modified.
- No projection reader, reducer, source-alignment checker, snapshot binding, rebuild or repair is implemented or tested.
- No owner evidence or adapter conformance is claimed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged.

## 10. Result and next stage

**F7.38 result: PARTIAL — 13/15 PROPOSED F730-LA037 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 2 REQUIRE FURTHER ATOMIZATION. THREE OF FOUR EXISTING F728 LEAF CANDIDATES REQUIRE FURTHER ATOMIZATION; ONE LEAF IS ACCEPTED AT DOCUMENTATION LEVEL. PROJECTION IMPLEMENTATION CONFORMANCE AND GLOBAL ACCEPTANCE REMAIN UNRESOLVED.**

Completed:
1. Re-fetched S08 and verified its pinned Blob SHA.
2. Reviewed all 15 proposed F730-LA037 candidates against exact source lines.
3. Reviewed F728-LA037-02, -03, -04 and -07 as separate leaf candidates.
4. Separated aggregate cursor from global ledger head and projection source proof from projection self-assertion.
5. Preserved the five projection-family inventory and explicit Launch exclusion.
6. Preserved valid absence, FAIL/UNVERIFIABLE, and no-rebuild boundaries.

Not completed:
1. Split F730-LA037-01-03 and -05-05 into stable child identities and reconcile atom lineage.
2. Split the three compound F728 leaf candidates without changing their historical parent identifiers.
3. Reconcile projection obligations and duplicates against the complete AUTH-31 claim/edge universe.
4. Establish exact Trace/FDR/TV/F6 mappings.
5. Obtain implementation and adapter conformance evidence through separately authorized work.

Next: **PR01-F.7.39 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-039** (predicate clause-to-reader mapping, exact predicate read-set coverage, and clause-level source/authority edge reconciliation).

---

Documentation-only. No implementation, schema change, test/CI execution, database operation, projection rebuild/repair, Executor activation, production side effect, PR merge or Draft-state change is authorized.
