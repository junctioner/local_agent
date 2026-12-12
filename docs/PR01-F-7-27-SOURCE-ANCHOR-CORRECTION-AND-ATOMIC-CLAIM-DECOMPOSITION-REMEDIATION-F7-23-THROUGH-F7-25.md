# PR01-F.7.27 — Source-Anchor Correction and Atomic Claim Decomposition Remediation for F7.23–F7.25

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent review: PR01-F.7.26
- Scope: remediation overlay for F7.23, F7.24 and F7.25; historical batch documents remain immutable
- Method: exact source-revision re-fetch, classification of every existing row, correction of demonstrable AUTH-31.5 anchors, and explicit child decomposition of finite GE/exit-criterion sets
- Result: **PARTIAL REMEDIATION RECORDED — F7.23/F7.24 COMPOUND-CLAIM CHILD ANCHORS REMAIN OPEN**
- Implementation class: documentation only

## 1. Determination

F7.27 establishes an authoritative remediation overlay; it does not rewrite or erase the historical claims made by F7.23–F7.25. The original row IDs remain stable parent identifiers. A row classified as `GROUPED_SUMMARY` or `DEPENDENCY_SUMMARY` is not an independently countable atomic obligation. The original totals 46, 56 and 43 therefore remain historical row counts only, not an atomic-claim denominator.

This remediation closes the five specific F7.25 anchor defects identified by F7.26 and decomposes the ten global gates and eleven PR01-E exit criteria into separate child identifiers. It also records a complete row-classification disposition for all 145 existing rows.

The F7.23 and F7.24 compound rows are conservatively retained as grouped parents. Their child obligations are enumerated as remediation targets, but child-specific paragraph/table-row anchors have not all been independently re-fetched and pinned in this stage. They are therefore **not accepted as fully atomized**. No claim is made that the full AUTH-31 claim or required-edge denominator is known.

## 2. Re-fetched revision pins

All nine directly relevant documents were fetched again from the exact PR #102 branch during this stage. Their returned Blob SHAs match the source/batch revisions recorded by F7.23–F7.26.

| Artifact | Blob SHA | Lines | Use |
|---|---|---:|---|
| F7.23 | `4bf26873cae4386e34a7789807f438fda53cbb7b` | 216 | Batch 1 row classification |
| F7.24 | `408cf06043b96723ec267b13cce4ef998353a16c` | 206 | Batch 2 row classification |
| F7.25 | `16bf4e4b89d8b014cba40e43acacec6df591728f` | 173 | Batch 3 row classification |
| F7.26 | `d8c3903e482f73886290e294c03379b36e98cbc3` | 223 | Findings and correction authority |
| F7.22 | `2190e89f9c0436c98d6a65db0789c05815b12b1a` | 206 | Source census and revision baseline |
| AUTH-31.5 | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | 235 | Corrected anchors; GE/exit criteria |
| AUTH-31.2 base | `c814f62999ffa54543e7482d29720d357b9b2afb` | 467 | Launch source anchor cross-check |
| AUTH-31.2.2 | `4741e1c449be60f135adb7998f785ed33e077c64` | 297 | Launch read-side source anchor cross-check |
| AUTH-31.2.15 | `d809f0ce36464fe1c2d2b7d62732f6ad32f631bf` | 78 | Owner-response disposition cross-check |

The seven AUTH-31.3/31.4 source revisions in F7.24 and the remaining AUTH-31.2 source revisions in F7.23 remain pinned by their batch records and F7.22 census. This stage did not change those source documents. A full 24-file semantic re-atomization is not claimed by the nine-file focused re-fetch above.

## 3. Corrected F7.25 source anchors

The controlling AUTH-31.5 Blob SHA is `e572b909c1a945c97dbc06a97f7a99669d6c48c0`, 235 lines. Its actual section anchors are §7 at L176, §8 at L200 and §9 at L214. There is no §10.

| Finding | Parent atom | Corrected source anchor | Remediation disposition |
|---|---|---|---|
| F726-A01 | F725-XG-003 | X00 §1 L24-L24 | Corrected: the no-new-approval sentence is at L24; L27 is blank. |
| F726-A02 | F725-XG-007 | X00 §2 L42-L42 | Corrected: matrix-preservation sentence is at L42; L43 begins §3. |
| F726-A03 | F725-XG-040 | X00 §9 L214-L228 | Corrected: final review-result table and PR01-E disposition are in §9. L229 is the following blank/terminating boundary and is not included. |
| F726-A04 | F725-XG-041 | Split into XG-041H and XG-041N below | Corrected: §7 handoff is L176-L198; §8 explicit non-authorization and PR state is L200-L212. No §10 locator remains. |
| F726-A05 | F725-XG-039 | X00 §8 L200-L212 | Corrected: use the exact explicit non-authorization and PR-state section, not the mixed §7/§8 interval L195-L203. |

Additional anchor tightening:
- F725-XG-036 is a PR01-F handoff-scope claim and should use X00 §7 L178-L186 when asserting the permitted design activities; use L188-L198 only for the corresponding prohibitions and separate authorization boundary.
- F725-XG-038 is the PR01-F prohibition list and should use X00 §7 L188-L196.
- F725-XG-002 should be narrowed to the actual three-outcome statement at X00 §1 L18-L26 only when the complete distinction is required; it remains a grouped outcome summary, not three atomic obligations.
- F725-XG-023 remains a Launch readiness summary; its child gate references must not be counted as a single atomic proof.

## 4. Row classification for the complete historical populations

Classification is exhaustive over the row IDs present in the three re-fetched batch documents. It is a classification of existing rows, not a claim that all source obligations have been discovered.

### 4.1 F7.23 — 46 historical rows

**GROUPED_SUMMARY (13):**
- F723-LA-011 — writer-side registration/event/task-state/projection facts plus read-side proof gap.
- F723-LA-015 — event outcome versus Evidence status and multiple independent unavailable/ambiguous/conflicting dispositions.
- F723-LA-026 — Host-session treatment, record version, status vocabulary and durable adapter observation.
- F723-LA-032 through F723-LA-036 — broad owner/read-side/ledger/RO-UoW groups; each row needs a narrower child-level review.
- F723-LA-037 and F723-LA-039 — projection/source-alignment and predicate/read-set requirements; retain as parent summaries pending child-reader mapping.
- F723-LA-041 — LA-01, LV-01, LV-02 and VS-01 owner gates.
- F723-LA-043 — format/version authority, historical compatibility and failed/rejected vocabulary.
- F723-LA-045 — O-01 through O-07 owner evidence request and prohibited substitutes.

**ATOMIC_CLAIM (33, bounded to the proposition stated in each row):**
F723-LA-001 through F723-LA-010, excluding 011;
F723-LA-012 through F723-LA-014;
F723-LA-016 through F723-LA-025;
F723-LA-027 through F723-LA-031;
F723-LA-038 is classified above as grouped;
F723-LA-040;
F723-LA-042;
F723-LA-044;
F723-LA-046.

No F7.23 row is classified as a direct Trace ID. The listed atomic classification does not supply a missing Trace ID or exact FDR/vector-subcase edge.

### 4.2 F7.24 — 56 historical rows plus 14 gap summaries

**GROUPED_SUMMARY (9):**
- F724-010 — future format-compatibility owner package.
- F724-020 — future Request closure package.
- F724-029 — multiple historical-input and conflict dispositions.
- F724-038 — physical association, manifest propagation, cardinality, registration, uniqueness, lookup and fallback.
- F724-043 — physical repository absence plus multiple exact-read proof requirements.
- F724-047 — lifecycle, owner, read, artifact retrieval and recomputation.
- F724-050 and F724-051 — multi-owner evidence packages.
- F724-055 — owner decision-field package plus current evidence-intake disposition.

**DEPENDENCY_SUMMARY (1):**
- F724-056 — consolidated Policy readiness summary; not an independent atomic obligation.

**ATOMIC_CLAIM (46):**
F724-001 through F724-009;
F724-011 through F724-019;
F724-021 through F724-028;
F724-030 through F724-037;
F724-039 through F724-042;
F724-044 through F724-046;
F724-048 through F724-049;
F724-052 through F724-054.

The 14 F724-G rows remain dependency summaries. Their number is not an exhaustive required-edge denominator.

### 4.3 F7.25 — 43 historical rows

**GROUPED_SUMMARY (16):**
- F725-XG-002 — three distinct integrated outcomes.
- F725-XG-004 and F725-XG-005 — multi-type source/association disposition summaries.
- F725-XG-013 — Launch OS-observation and Authorization/Result association boundary.
- F725-XG-016 — Launch, Request and Policy exact read-set summary.
- F725-XG-027 — five EvidenceType families with independent contracts.
- F725-XG-028 — ten global gates; decomposed into children in §5.
- F725-XG-030 through F725-XG-034 — grouped exit-criteria sets; decomposed into children in §6.
- F725-XG-038 and F725-XG-039 — multi-prohibition summaries; XG-039 anchor corrected in §3.
- F725-XG-041 — historical invalid parent, replaced by XG-041H and XG-041N child references in §3.1.
- F725-XG-043 — cumulative GE/exit relationship summary.

**DEPENDENCY_SUMMARY (1):**
- F725-XG-042 — overlapping status-separation reconciliation with XG-021; retain as a cross-reference, not a second independent status rule.

**ATOMIC_CLAIM (26):**
F725-XG-001, F725-XG-003, F725-XG-006 through F725-XG-012,
F725-XG-014, F725-XG-015, F725-XG-017 through F725-XG-026,
F725-XG-029, F725-XG-035 through F725-XG-037, and F725-XG-040.

The new XG-041H and XG-041N identifiers are child replacements for the invalid historical XG-041 locator; they are not added to the 43-row historical count.

## 5. Global blocker decomposition: ten independently identified gates

Each child below is anchored to its own row in AUTH-31.5 §5. The parent F725-XG-028 remains a grouped summary and is excluded from the atomic count.

| Child ID | Exact source anchor | Independently assessable gate | Current disposition |
|---|---|---|---|
| F727-GE-01 | X00 §5 L145 | Launch observation authority: attributable Host Launch Adapter owner evidence and independent acceptance | BLOCKED — no owner response |
| F727-GE-02 | X00 §5 L146 | Evidence Record format authority or explicit unsupported declaration within a stated boundary | BLOCKED |
| F727-GE-03 | X00 §5 L147 | Per-type source admission: owner-backed producer and explicit matrix revision for any new pair | CLOSED AS REJECTED except exact Launch special case |
| F727-GE-04 | X00 §5 L148 | Per-type association: owner-approved tuple/event mapping and cardinality | CLOSED AS REJECTED / NOT ADMITTED except exact Launch tuple |
| F727-GE-05 | X00 §5 L149 | Exact read-side: per-type lookup, uniqueness, completeness and failure/conflict semantics | BLOCKED where not established |
| F727-GE-06 | X00 §5 L150 | RO-UoW adapter proof: concrete one-connection/one-snapshot enlistment and invalidation proof | Contract baseline exists; adapter proof outstanding |
| F727-GE-07 | X00 §5 L151 | Historical bytes and digest: exact bytes, provenance, lifecycle, representation and Host recomputation | Policy blocked; other types remain governed by their own contracts |
| F727-GE-08 | X00 §5 L152 | Privacy and retention: classification, ACL, retention/deletion/tombstone and backup/restore approval | NOT DEMONSTRATED where required |
| F727-GE-09 | X00 §5 L153 | Status/profile lifecycle: format authority, approved per-type predicates, definitive-failure mapping and Profile/Check approval | BLOCKED |
| F727-GE-10 | X00 §5 L154 | Executable fixtures and CI: implemented tests, provenance, expected results and CI evidence for approved combinations | NOT CLAIMED / NOT ESTABLISHED |

The gate child IDs are documentation cross-reference identifiers only. They are not Profile IDs, Check IDs, verifier IDs, ReasonCodes, admission grants or executable checks.

## 6. PR01-E exit-criteria decomposition: eleven independent criteria

Each child below is anchored to its own numbered criterion in AUTH-31.5 §6. The parent XG-030..034 rows remain grouped summaries; they are not additional atomic criteria.

| Child ID | Exact source anchor | Independent exit criterion |
|---|---|---|
| F727-EC-01 | X00 §6 L162 | Every admitted EvidenceType/source pair has an exact owner-backed producer and registration contract. |
| F727-EC-02 | X00 §6 L163 | Every admitted physical association has an explicit owner-approved tuple and event-to-manifest mapping, including cardinality and cross-task boundaries. |
| F727-EC-03 | X00 §6 L164 | Each EvidenceType has an authoritative record identity and supported format/version/compatibility contract. |
| F727-EC-04 | X00 §6 L165 | Every required exact lookup has complete-set, uniqueness, missing, duplicate, ambiguous, unavailable, corrupt and conflict semantics. |
| F727-EC-05 | X00 §6 L166 | All authoritative readers are proven to participate in one stable RO-UoW snapshot; no independent or fallback reads are used. |
| F727-EC-06 | X00 §6 L167 | Historical byte claims have exact immutable bytes, provenance, lifecycle controls and Host recomputation where byte-level verification is claimed. |
| F727-EC-07 | X00 §6 L168 | Privacy/security, retention, deletion/tombstone and backup/restore boundaries are approved for the actual retained data. |
| F727-EC-08 | X00 §6 L169 | Each executable per-type profile has separately approved predicates, status mapping and Profile/Check identity. |
| F727-EC-09 | X00 §6 L170 | Positive, negative and boundary fixtures cover admitted combinations; rejected/unresolved combinations have appropriate negative/boundary coverage. |
| F727-EC-10 | X00 §6 L171 | Executable tests and CI evidence exist for the approved implementation scope. |
| F727-EC-11 | X00 §6 L172 | A separate independent exit review confirms no source, association, status, schema or runtime behavior was widened by implication. |

These eleven child criteria are separate obligations. A single GE gate may contribute evidence to more than one criterion, and a single criterion may depend on multiple GE gates. This document does not invent a one-to-one GE-to-criterion mapping or claim that the underlying child-edge matrix is complete.

## 7. Cross-batch child-edge vocabulary and current edge disposition

Every future child-level edge must use exactly one of these classifications:

- `DIRECT_TRACE_ID`: an exact Trace ID is explicitly present in the authoritative source/index and points to the exact child claim. None is newly established by F7.27.
- `EXACT_SOURCE_ANCHOR`: exact source Blob SHA plus paragraph/table-row/list-item line interval supports the child claim. F7.27 establishes this for corrected F7.25 anchors and the 21 GE/exit children.
- `EXPLICIT_DEPENDENCY`: a source explicitly states a dependency between two identified requirements; it is not a Trace ID.
- `BROAD_REFERENCE_ONLY`: a range, section, parent atom or family reference is useful for navigation but does not prove child-level coverage.
- `UNRESOLVED`: the exact child source, authority target, rule/vector subcase or dependency is not yet established.

Current disposition:
1. F7.25 corrected anchors A01–A05: `EXACT_SOURCE_ANCHOR`.
2. F727-GE-01..10 and F727-EC-01..11: `EXACT_SOURCE_ANCHOR` to AUTH-31.5; their downstream owner/artifact/reader/fixture/CI evidence edges remain unresolved where not supplied.
3. F7.23/F7.24 grouped parents: `BROAD_REFERENCE_ONLY` for child-level mapping until narrower child anchors are re-fetched and assigned.
4. F7.23/F7.24/F7.25 batch IDs remain parent/dependency identifiers only; none is promoted to `DIRECT_TRACE_ID`.
5. Exact child claim → authority anchor → FDR → TV/F6 vector-subcase edges remain `UNRESOLVED` unless separately evidenced by an exact controlling source.

## 8. Denominator and coverage ruling

- Historical row populations: 46 + 56 + 43 = 145 rows.
- Those 145 rows are now classified as atomic candidates, grouped summaries or dependency summaries as listed in §4.
- The 21 new GE/exit child identifiers are a finite decomposition of the explicitly numbered AUTH-31.5 §5 and §6 items only.
- The F7.23/F7.24 child obligations identified by F7.26 have not all been given independently verified narrow source anchors in this stage.
- The full AUTH-31 source universe, paragraph/table-row/independent-claim denominator and required-edge denominator remain **UNKNOWN**.
- No coverage percentage or overall design-completion percentage is asserted.

## 9. Preserved safety and authority boundaries

No status or authorization is widened by this overlay:

- PR01-E Evidence verification exit remains **NOT PASSED**.
- Launch remains the sole narrow admitted source/event/association case, and remains **NOT READY / BLOCKED**; LA-01 remains blocked.
- Request and Policy remain **NOT ADMITTED / BLOCKED**.
- Authorization, Runtime, Result, Mock and Import receive no positive admission from this document.
- Request Task Revision identity and Policy evaluation identity remain semantic authorities only, not Evidence association grants.
- Evidence Record format/version authority and historical compatibility remain absent/not established.
- Historical Catalog/Settings bytes, retrieval, retention, privacy and recomputation remain blocked.
- Profile/Check/verifier/ReasonCode identifiers remain unallocated.
- Fixture specifications are not executed tests; executable fixture/CI evidence remains not established.
- All Executors remain disabled; `execution_enabled=false` remains unchanged.
- No source matrix, association matrix, index, schema, FDR, vector, fixture, test, CI or runtime artifact is modified.
- PR #102 remains Open / Draft / Unmerged.

## 10. Acceptance result and next work

**F7.27 result: PARTIAL REMEDIATION RECORDED.**

Completed in this overlay:
1. Re-fetched the three batch documents, F7.22/F7.26, AUTH-31.5 and focused Launch source documents from the PR branch.
2. Corrected all five F7.25 source-anchor findings; removed the nonexistent §10 reference.
3. Classified every existing F7.23/F7.24/F7.25 row, preserving compound rows as summaries rather than falsely counting them as atomic.
4. Decomposed AUTH-31.5's ten global gates and eleven exit criteria into separately anchored child identifiers.
5. Defined the cross-batch edge vocabulary and explicitly prohibited atom-ID-to-Trace-ID promotion.
6. Preserved all PR01-E blocked states and non-authorizations.

Still open:
1. Re-fetch and decompose each F7.23 grouped parent into child claims with exact paragraph/table-row/list-item anchors and independent acceptance predicates.
2. Do the same for each F7.24 grouped parent, including the separate owner packages, historical-input dispositions, physical association/read requirements and owner decision/evidence-intake distinction.
3. Build the full child-edge inventory to authority anchors, FDR rules and exact TV/F6 subcases without treating broad references as exact edges.
4. Independently verify every child anchor against its exact pinned source Blob SHA and update the classification if a purported atom contains multiple predicates.

Recommended next stage: **PR01-F.7.28 — F7.23 Launch Compound-Claim Child Atomization and Exact Source-Anchor Remediation**. Continue documentation-only. Do not modify source contracts, index/schema, fixtures, tests, CI or runtime; do not advance PR01-E or merge/promote PR #102.

---

Documentation-only remediation overlay. No implementation, admission, allocation, execution, readiness promotion, production side effect or merge is authorized.
