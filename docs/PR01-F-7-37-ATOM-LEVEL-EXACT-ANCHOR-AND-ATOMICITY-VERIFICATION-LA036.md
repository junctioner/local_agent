# PR01-F.7.37 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-036

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent register: PR01-F.7.30
- Prior stage: PR01-F.7.36
- Scope: F723-LA-036 — orchestration, predicate/read-set completeness, valid absence, read-failure semantics, FAIL/UNVERIFIABLE distinction, and whole-attempt retry
- Change class: documentation-only source-anchor and atomicity audit
- Result: **PARTIAL — 24/39 PROPOSED F730-LA036 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 4 REQUIRE FURTHER ATOMIZATION, 10 ARE DUPLICATE/OVERLAPPING, AND 1 IS CONDITIONAL. OWNER ERROR MAPPINGS AND END-TO-END IMPLEMENTATION EVIDENCE REMAIN UNRESOLVED.**

## 1. Determination

F7.30 proposes 39 child-of-child candidates under F728-LA036-01 through -06 and -08. This stage re-fetched the controlling AUTH-31.2.7 source from the target branch, verified its Blob SHA against the F7.28/F7.30 source pin, assigned narrow line anchors, and assessed each candidate for independent assessability.

The 24 accepted count is local to this parent group. It means only that the candidate expresses one directly anchored, independently assessable contract proposition. It does not prove that Application Service orchestration, repository readers, error mapping, or retry behavior has been implemented or tested.

F728-LA036-07 and -09 were reviewed as separate leaf candidates. F728-LA036-10 is retained as a cross-reference because its missing-reader/completeness proposition overlaps F728-LA036-02. These three leaf/cross-reference rows are not included in the 39 proposed F730 candidates.

## 2. Source revision pin

| Source | Document | Blob SHA | Lines |
|---|---|---|---:|
| S07 | AUTH-31.2.7 — M2.9.3 ReadOnlyUnitOfWork Read-Side Integration Contract Closure | `06430276611bdb9fa37254ca327e13c335419631` | 435 |

S07 was re-fetched from the exact PR #102 branch. Its Blob SHA matches the F7.28/F7.30 pinned revision. Anchors below refer to this exact revision and use 1-based line numbering.

## 3. Candidate-by-candidate review

Disposition vocabulary:
- **ACCEPTED_ATOMIC** — one independently assessable contract proposition with a direct, narrow source anchor.
- **DUPLICATE / OVERLAP** — already represented by a canonical atom in this or another parent group; retain a cross-reference, not a second count.
- **COMPOUND — SPLIT REQUIRED** — the candidate contains multiple independently testable conditions.
- **CONDITIONAL** — applies only when the approved predicate requires the capability; not an unconditional Launch requirement.

### 3.1 F728-LA036-01 — verification orchestration

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-01-01 — begin one RO-UoW | §8 L247 | **DUPLICATE / OVERLAP** — one attempt/one UoW is already represented by F730-LA035-01-01/-01-02. Retain the orchestration-order cross-reference. |
| F730-LA036-01-02 — confirm stable snapshot | §8 L248 | **DUPLICATE / OVERLAP** — stable snapshot establishment is already represented by F730-LA035-01-04 and its adapter-specific establishment atoms. |
| F730-LA036-01-03 — capture ledger head | §8 L249 | **DUPLICATE / OVERLAP** — head-after-snapshot is already represented by F730-LA035-02-02. The orchestration sequence does not create a second head-capture obligation. |
| F730-LA036-01-04 — read all predicate-required facts | §8 L250-L251 | **ACCEPTED_ATOMIC** — the orchestration must perform the complete predicate-required read set through the same UoW. This is the complete-read-set execution obligation, distinct from individual reader capabilities. |
| F730-LA036-01-05 — validate facts and relationships | §8 L252 | **ACCEPTED_ATOMIC** — validate associations, exact event matching, transaction membership, hash/head integrity and required projection alignment before classification. |
| F730-LA036-01-06 — classify only after completion | §8 L253 | **ACCEPTED_ATOMIC** — result classification occurs only after every required read and validation has completed. |
| F730-LA036-01-07 — include UoW close result | §8 L254 | **ACCEPTED_ATOMIC** — exit/close failure must be surfaced under the owning error contract and cannot be ignored after apparently successful reads. |

### 3.2 F728-LA036-02 — logical ordering and read completeness

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-02-01 — logical order is not SQL/API order | §8 L256 | **ACCEPTED_ATOMIC** — the listed verification sequence is a logical dependency order, not a mandated SQL execution order or new API call sequence. |
| F730-LA036-02-02 — every predicate clause has an authoritative reader | §8 L258 | **ACCEPTED_ATOMIC** — the verifier must know that every predicate clause has a corresponding authoritative reader. |
| F730-LA036-02-03 — every required read completes | §8 L258 | **ACCEPTED_ATOMIC** — the verifier must know that each required read completed; omitted or incomplete reads cannot be treated as inapplicable. |

The three candidates express separate obligations: do not over-specify physical query order, establish clause-to-reader coverage, and establish completion of each required read.

### 3.3 F728-LA036-03 — success preconditions

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-03-01 — active valid UoW | §8 L261 | **DUPLICATE / OVERLAP** — same active/valid UoW invariant already anchored in F730-LA035-05-02 and the LA035 lifecycle group. |
| F730-LA036-03-02 — same-snapshot reads | §8 L262 | **DUPLICATE / OVERLAP** — same one-snapshot invariant already anchored in F730-LA035-01-04. |
| F730-LA036-03-03 — complete ledger/group/hash proof | §8 L263-L264 | **ACCEPTED_ATOMIC** — successful verification requires complete ledger scan/head validity and complete transaction-group/hash-profile integrity proof. These clauses jointly describe the ledger-integrity proof boundary governed by AUTH-31.2.6. |
| F730-LA036-03-04 — exact association/event predicate checks | §8 L265 | **ACCEPTED_ATOMIC** — exact record association and event predicate checks must pass before success. |
| F730-LA036-03-05 — required projection alignment | §8 L266 | **CONDITIONAL** — alignment is required only for projections actually required by the approved predicate. It is not a universal Launch read requirement. |
| F730-LA036-03-06 — no unhandled read/snapshot/cleanup failure | §8 L267 | **ACCEPTED_ATOMIC** — no unhandled read, snapshot or cleanup failure may remain in a successful decision. This is the aggregate success guard, not a replacement for classifying each failure under its owner contract. |

### 3.4 F728-LA036-04 — valid absence

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-04-01 — active valid snapshot | §9.1 L273-L275 | **DUPLICATE / OVERLAP** — active valid UoW/snapshot is already represented by LA035 lifecycle atoms. |
| F730-LA036-04-02 — successful enlisted read | §9.1 L274-L276 | **ACCEPTED_ATOMIC** — valid absence requires the relevant read to complete successfully on the enlisted connection. |
| F730-LA036-04-03 — owner-defined absence | §9.1 L276 | **ACCEPTED_ATOMIC** — the owning repository contract must define absence as a valid outcome. |
| F730-LA036-04-04 — predicate-defined meaning | §9.1 L277-L279 | **ACCEPTED_ATOMIC** — the predicate must explicitly define what that valid absence means and which missing disposition may follow. |
| F730-LA036-04-05 — lookup absence is not ledger completeness | §9.1 L279 | **ACCEPTED_ATOMIC** — a valid absence from one lookup does not establish completeness of a ledger scan or transaction-group read. |

A valid absent value is therefore not merely a null return. It is bounded by snapshot validity, successful enlisted read, repository-owned absence semantics and predicate-owned meaning. The four conditions must not be collapsed into an unqualified “not found”.

### 3.5 F728-LA036-05 — failure is not absence

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-05-01 — connection failure | §9.2 L284 | **ACCEPTED_ATOMIC** — connection/cursor failure is not a valid absent result. |
| F730-LA036-05-02 — read/timeout failure | §9.2 L285-L286 | **COMPOUND — SPLIT REQUIRED** — a read exception and a timeout/interrupted operation are separately observable failure classes. Retain separate child atoms in the next reconciliation. |
| F730-LA036-05-03 — schema/malformed data | §9.2 L287-L288 | **COMPOUND — SPLIT REQUIRED** — unsupported schema/record version and malformed/incomplete result are separately assessable conditions. Retain separate child atoms. |
| F730-LA036-05-04 — connection escape | §9.2 L289 | **DUPLICATE / OVERLAP** — connection escape/unknown connection identity is already covered by F730-LA035-11 escape-mode atoms. Keep a failure-taxonomy cross-reference. |
| F730-LA036-05-05 — snapshot invalidation | §9.2 L290 | **DUPLICATE / OVERLAP** — invalidation observability and fail-closed behavior are already represented by F730-LA035-09-01/-09-02. |
| F730-LA036-05-06 — unexpected early pagination end | §9.2 L291 | **ACCEPTED_ATOMIC** — unexpected early end of pagination is not a valid absence or successful terminal page. |
| F730-LA036-05-07 — UoW establishment failure | §9.2 L292 | **DUPLICATE / OVERLAP** — unusable/failed UoW entry is already represented by F730-LA035-05-03/-05-04. |
| F730-LA036-05-08 — transaction metadata read failure | §9.2 L293 | **ACCEPTED_ATOMIC** — inability to read required transaction metadata is a failed/unverifiable attempt, not absence. |
| F730-LA036-05-09 — profile metadata read failure | §9.2 L293 | **ACCEPTED_ATOMIC** — inability to read required profile metadata is a failed/unverifiable attempt, not absence. |

The source list contains nine candidate rows, but two rows are compound and require splitting into their separately assessable source conditions. The candidate count is not increased by silently counting those unreviewed splits as accepted.

### 3.6 F728-LA036-06 — FAIL versus UNVERIFIABLE

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-06-01 — FAIL requires positive persisted contradiction | §9.3 L299-L301 | **ACCEPTED_ATOMIC** — FAIL is reserved for a positively established persisted integrity contradiction, with examples governed by AUTH-31.2.6. |
| F730-LA036-06-02 — UNVERIFIABLE means proof incomplete | §9.3 L301-L302 | **ACCEPTED_ATOMIC** — UNVERIFIABLE applies when required proof cannot be completed, including unavailable reads, unsupported format, invalidation or incomplete reads. |
| F730-LA036-06-03 — neither state maps to PASS | §9.3 L303 | **ACCEPTED_ATOMIC** — application mapping must preserve the distinction and neither state may become PASS. |

The exact classification of ledger conditions remains governed by AUTH-31.2.6. For non-ledger records, the owning repository/predicate contract defines the stable missing/invalid/error disposition. This audit creates no new domain error codes.

### 3.7 F728-LA036-08 — whole-attempt retry

| Candidate | Exact S07 anchor | Disposition |
|---|---|---|
| F730-LA036-08-01 — discard previous UoW | §9.4 L309-L312 | **ACCEPTED_ATOMIC** — a retry exits and discards the previous RO-UoW. |
| F730-LA036-08-02 — discard prior records | §9.4 L311 | **ACCEPTED_ATOMIC** — all records read by the failed attempt are discarded. |
| F730-LA036-08-03 — discard pages/cursors | §9.4 L311 | **COMPOUND — SPLIT REQUIRED** — pages and cursors are separate retained read-state classes; both must be discarded and separately testable. |
| F730-LA036-08-04 — discard head/candidates/integrity results | §9.4 L311 | **COMPOUND — SPLIT REQUIRED** — captured head, candidate set and integrity results are separate derived/read-state classes. Split into independently verifiable discard obligations. |
| F730-LA036-08-05 — restart complete read set | §9.4 L312-L314 | **ACCEPTED_ATOMIC** — retry repeats the complete read set from the beginning, not a page-level continuation. |
| F730-LA036-08-06 — use new UoW/snapshot | §9.4 L312-L314 | **DUPLICATE / OVERLAP** — the new-UoW/new-snapshot condition is already represented by F730-LA035-09-04. Retain a retry-flow cross-reference, not a second invariant count. |

### 3.8 Leaf and cross-reference candidates

| Existing F728 item | Exact S07 anchor | Disposition |
|---|---|---|
| F728-LA036-07 | §9.3 L305 | **ACCEPTED_ATOMIC — LEAF** — non-ledger record dispositions remain owned by the relevant repository/predicate contract; no new domain error codes are invented. |
| F728-LA036-09 | §9.4 L316 | **ACCEPTED_ATOMIC — LEAF** — retry is a new verification attempt, not continuation or repair of a failed read set. |
| F728-LA036-10 | §8 L258 | **DUPLICATE / CROSS-REFERENCE** — missing reader, unsupported fact, omitted read or unknown predicate dependency is the same completeness rule represented by F730-LA036-02-02/-02-03. No separately counted obligation is created without a distinct authority edge. |

## 4. Cross-parent deduplication and atomization controls

1. F730-LA036-01-01/-01-02/-01-03 repeat the one-UoW, snapshot and head-capture invariants already reviewed under LA035. Keep the LA036 orchestration sequence as context, not duplicate obligations.
2. F730-LA036-03-01/-03-02 repeat active-UoW and same-snapshot invariants under LA035.
3. F730-LA036-03-05 remains conditional on the approved predicate; it does not authorize a new projection dependency.
4. F730-LA036-04-01 repeats the active/valid snapshot prerequisite. Valid absence additionally requires successful enlisted read and owner/predicate-defined semantics.
5. F730-LA036-05-04/-05-05/-05-07 repeat connection escape, invalidation and failed-UoW-entry conditions under LA035. Their appearance in the failure list does not create additional LA036 design obligations.
6. F730-LA036-05-02 and -05-03 are compound candidate labels; split the distinct source-listed failure classes before any later accepted-atom accounting.
7. F730-LA036-08-03 and -08-04 each combine multiple independently discardable state classes. They remain compound until split.
8. F730-LA036-08-06 repeats the new-UoW/new-snapshot retry boundary under LA035; retain a cross-reference.
9. F728-LA036-10 is not a new obligation beside the clause-to-reader and read-completion rules under LA036-02.
10. The LA036-07 domain-ownership leaf and LA036-09 new-attempt leaf remain separate from the 39 proposed F730 candidates.

## 5. Requirement versus implementation evidence

S07 §§8-10 define the required behavior but expressly distinguish design contract from adapter behavior.

- The Application Service sequence is logical dependency order, not a prescribed SQL/API order (S07 §8 L247-L256).
- Every predicate clause must map to an authoritative reader and every required read must complete; absent readers/unsupported facts/omitted reads/unknown dependencies are not “not applicable” (S07 §8 L258).
- Success requires all listed preconditions, including active valid UoW, same-snapshot reads, complete ledger/group/hash proof, exact association/event checks, required projection alignment and no unhandled failure (S07 §8 L260-L267).
- Valid absence is conditional on a valid snapshot, successful enlisted read, owner-defined absence and predicate-defined meaning (S07 §9.1 L273-L279).
- Connection/read/timeout/schema/malformed/escape/invalidation/early-pagination/UoW/transaction/profile failures cannot be converted to absence or a negative verification result (S07 §9.2 L283-L295).
- FAIL and UNVERIFIABLE remain distinct, and the exact ledger classification follows AUTH-31.2.6 (S07 §9.3 L299-L305).
- Retry must discard the prior UoW and all old read/derived state, establish a new snapshot and repeat the complete read set (S07 §9.4 L309-L316).

This stage does not run integration tests, inspect an implementation as conformance evidence, select error codes, specify SQL/API ordering, or claim an end-to-end verifier exists.

## 6. Traceability, readiness and safety gates

- Per-atom direct Trace IDs: **UNRESOLVED / NONE ESTABLISHED**.
- Exact FDR mapping: **UNRESOLVED** absent direct rule-level evidence.
- Exact TV/F6 subcase mapping: **UNRESOLVED**.
- Full AUTH-31 source/claim denominator: **UNKNOWN**.
- Full required-edge denominator: **UNKNOWN**.
- PR01-E Evidence Verification Exit Gate: **NOT PASSED**.
- Launch Evidence verification: **NOT READY / BLOCKED**; LA-01 remains BLOCKED.
- No source contract, F2/F3/F4 index, FDR, schema, fixture, test, CI or runtime artifact is modified.
- No Application Service orchestration, repository reader, error mapper, retry handler or adapter is implemented or tested.
- No owner evidence, adapter conformance, end-to-end behavior or executable proof is claimed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged.

## 7. Result and next stage

**F7.37 result: PARTIAL — 24/39 PROPOSED F730-LA036 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 4 REQUIRE FURTHER ATOMIZATION, 10 ARE DUPLICATE/OVERLAPPING, AND 1 IS CONDITIONAL. OWNER ERROR MAPPINGS AND END-TO-END IMPLEMENTATION EVIDENCE REMAIN UNRESOLVED.**

Completed:
1. Re-fetched S07 and verified its pinned Blob SHA.
2. Reviewed all 39 proposed F730-LA036 candidates against exact source lines.
3. Reviewed F728-LA036-07 and -09 as separate leaf propositions and -10 as a duplicate/completeness cross-reference.
4. Separated valid absence from failed/incomplete reads.
5. Preserved the FAIL versus UNVERIFIABLE distinction and the whole-attempt retry boundary.
6. Identified compound retry-discard and failure-class candidates without counting their unreviewed splits as accepted.

Not completed:
1. Split the four compound candidate rows into stable child identities and reconcile the atom lineage.
2. Reconcile LA036 duplicates against the full AUTH-31 claim/edge universe.
3. Establish exact Trace/FDR/TV/F6 mappings.
4. Obtain owner-approved non-ledger error mappings and implementation/integration evidence.

Next: **PR01-F.7.38 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-037** (projection source alignment, authoritative cursor proof, reducer ordering, and predicate-scoped projection requirements).

---

Documentation-only. No implementation, schema change, test/CI execution, database operation, Executor activation, production side effect, PR merge or Draft-state change is authorized.
