# PR01-F.7.21 — Cross-Batch Claim/Trace Reconciliation and Uncovered AUTH-31 Source Census

- Workstream: PR01-F — Contract Integration and Traceability
- Status: **BOUNDED CROSS-BATCH RECONCILIATION COMPLETE; EXACT MATRIX TRACE PRESERVED; CHILD-CLAIM TRACE COVERAGE INCOMPLETE; FULL CLAIM DENOMINATOR UNKNOWN**
- Date: 2026-12-12
- PR: #102 — Open / Draft / Unmerged
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: PR01-F.7.20
- Change class: documentation-only reconciliation
- Safety: no authority source, traceability index, schema, fixture, test, CI, runtime or execution behavior modified

## 1. Executive determination

This packet reconciles the bounded atomization batches F7.14 and F7.17–F7.20 against the current PR-branch v1 traceability index and the F2/F3/F5/F6/F7.12 denominator rules.

The reconciliation confirms:

1. The v1 index contains **117 records**, but its schema records source/target artifact and anchor, relationship, disposition, owner/blocker and notes; it has no child-claim identifier field and no first-class FDR/vector mapping fields.
2. F7.14 has exact trace IDs for all **56 source-pair cells** and all **8 per-EvidenceType association rows**. These are exact finite matrix edges only. They do not cover separate event-envelope, event-to-manifest, producer, owner, registration, fixture, predicate, read-side or lifecycle claims.
3. F7.17–F7.20 contain **239 explicitly identified claim atoms** (97 + 62 + 39 + 41). The current index does not contain a direct child-claim key for these atoms. Existing TR-PREDICATE-*, TR-FIXTURE-*, TR-GATE-GE-*, TR-READSIDE-* and related rows are subsection/gate summaries, not exact child-claim edges.
4. F7.19 and F7.20 separately enumerate **18 + 20 = 38** remaining required-edge gaps. These are known gaps, not a complete universe of gaps.
5. The full paragraph-/claim-/required-edge denominator remains **UNKNOWN**. No percentage, aggregate completeness score, checker PASS or PR01-E gate promotion is supportable.

This is a bounded reconciliation of the named batches, not a claim that every AUTH-31 source has been atomized or every required edge has been discovered.

## 2. Pinned artifacts and revision integrity

All listed artifacts were fetched from the current PR branch during this reconciliation. Blob SHAs are the exact revisions used below.

| Artifact | Blob SHA | Reconciliation use |
|---|---|---|
| F7.14 AUTH-30.2/30.3 child atomization | `1bd0c7b2e09318b44aa60a4a56b07c9343cc9f18` | 56 source cells, 8 association rows, event/manifest residuals |
| F7.17 predicate/fixture/readiness ledger | `f5c469e7ce18735880628a1be1545a3fdf710358` | 97 identified claim atoms |
| F7.18 AUTH-30.9 / AUTH-31.3.2 ledger | `d8d9ed348c7845ae6a2de9a813894d99145c1314` | 62 identified claim atoms |
| F7.19 remaining AUTH-31 authority/read-side ledger | `fa6e06dd4dcb475495d326db39bf18918de47ce5` | 39 identified claim atoms; 18 gap rows |
| F7.20 owner/producer/association/lifecycle ledger | `c0a8f7fcd1e0e4b759b8371275c69cb7ce9634f2` | 41 identified claim atoms; 20 gap rows |
| v1 traceability index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | 117-record population and field-level reconciliation |
| F2 schema/rule catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | v1 schema and FDR-001..023 authority |
| F3 index population review | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | Initial-graph limitation |
| F5 checker specification | `c324c9723262463fd6fc95e3bdc41ed84e198802` | FDR/vector/report semantics |
| F6 independent vector review | `848c9824adac1a640d1f16c452f81558d887dc9d` | Supplemental vector boundaries |
| F7.12 denominator/edge inventory | `7674014687c159fc882e6b26efcbc1e0300ed2c7` | Finite denominators and UNKNOWN rules |
| AUTH-31.5 integrated exit review | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Controlling PR01-E gate disposition |

The five atomization batch blobs and index blob matched the previously recorded revisions. This establishes revision identity for this bounded reconciliation only; it does not establish that the entire authoritative source universe is exhausted.

## 3. Cross-batch population reconciliation

### 3.1 Explicitly identified child atoms

| Batch | Bounded subject | Explicit atom population | Interpretation |
|---|---|---:|---|
| F7.14 | AUTH-30.2 / AUTH-30.3 | 237 general body child anchors; plus 56 source-pair cells and 8 association rows | Source-anchor inventory and finite matrix atoms; not a complete independent-claim denominator |
| F7.17 | AUTH-30.6 / AUTH-30.7 / AUTH-30.8 | 97 | Predicate, fixture, readiness, identifier and decision claims |
| F7.18 | AUTH-30.9 / AUTH-31.3.2 | 62 | Implementation-readiness and Request revision-authority claims |
| F7.19 | Remaining AUTH-31 authority/read-side sources | 39 | Authority, historical/read-side and lifecycle claims |
| F7.20 | Remaining AUTH-31 owner/producer/association/lifecycle sources | 41 | Owner, producer, association, observation, RO-UoW, ledger, projection and Policy lifecycle claims |

F7.17–F7.20 therefore contribute 239 explicitly numbered claim atoms. The 237 F7.14 body anchors are deliberately not added to that total: a source paragraph/table-row anchor may contain multiple obligations or no independently testable claim, and F7.14 explicitly does not equate anchors with claim atoms.

These counts are bounded populations of the named documents only. They must not be described as the complete AUTH-30/AUTH-31 claim denominator.

### 3.2 Exact matrix edges

| Finite dimension | Source denominator | Exact trace result | Permitted conclusion |
|---|---:|---:|---|
| AUTH-30.2 EvidenceType × source_type | 56 | 56/56 exact trace IDs | Finite source-pair matrix is traced |
| AUTH-30.3 per-type association rows | 8 | 8/8 exact trace IDs | Finite per-type association matrix is traced |

The source-pair baseline remains 55 REJECTED and one narrow conditional admission: Launch + native_host + exact `execution.start_failed@1`. The association baseline remains seven BLOCKED and one narrow Launch admission for `task_id + execution_attempt_id`. `host_session_id` remains event-envelope-only.

The 56 and 8 matrix edges do not establish the independent event-row, registration-trigger, producer-identity, owner-evidence, fixture-case, predicate-conjunct, read-side, historical-byte, privacy/retention or lifecycle edges that surround those matrices. In particular, the event-envelope-to-manifest rows identified in F7.14 have no exact event-row-specific trace ID; no per-type matrix row is inherited to fill that gap.

## 4. Index schema and claim-level mapping result

### 4.1 Observed index shape

The current index parses as `pr01f.traceability-index`, version 1, with 117 records and these record fields:

- `trace_id`
- `evidence_type`
- `source_type`
- `relationship_kind`
- `disposition`
- `source_artifact`
- `source_revision`
- `source_anchor`
- `target_artifact`
- `target_anchor`
- `evidence_basis`
- `owner_role`
- `blocker_id`
- `last_reviewed_revision`
- `notes`

The observed record-family population is:

| Trace family | Records |
|---|---:|
| TR-SOURCE | 56 |
| TR-ASSOCIATION | 8 |
| TR-AUTHORITY | 8 |
| TR-DIGEST | 8 |
| TR-FIXTURE | 8 |
| TR-GATE | 10 |
| TR-CROSS | 4 |
| TR-POLICY | 4 |
| TR-HISTORICAL | 1 |
| TR-READSIDE | 1 |
| TR-RECORD | 1 |
| **Total** | **117** |

The schema has no `claim_id`, no atomization-batch/claim reference, no explicit `fdr_id`, and no `tv_id`/supplemental-vector subcase field. FDR/vector references appearing in F7.17–F7.20 prose/tables therefore remain design-side references; they are not persisted as first-class index mappings in v1.

This is a field-capability observation, not authorization to extend or migrate the schema. F7.11's Path A recommendation and the existing F2 strict-v1 boundary remain unchanged. No index/schema edit is made here.

### 4.2 Exact versus broad trace classification

For this reconciliation, a child claim is classified as follows:

- **EXACT_TRACE_PRESENT** — an index record resolves to the exact source artifact revision and exact source anchor for that independently identified obligation, and its target anchor identifies the same obligation/decision. A shared subject or broad section name is insufficient.
- **BROAD_TRACE_ONLY** — one or more records cover the same subsection, EvidenceType, gate or semantic family, but do not identify the child claim and its exact target obligation.
- **BLOCKED** — the obligation is known, but its required owner evidence, authoritative record, adapter proof, historical bytes, privacy/retention approval, mapping or other prerequisite is absent.
- **UNRESOLVED** — the exact edge, denominator, source/target anchor or disposition cannot yet be established.
- **REJECTED** — an authority explicitly rejects the exact source pair/association. This is a traced negative disposition, not N/A and not a missing edge.
- **NOT_APPLICABLE_AUTHORIZED** — usable only where the exact owning authority expressly declares that exact scoped obligation N/A. No new N/A is assigned by this reconciliation.

A single claim may have a broad trace and still be BLOCKED for the positive capability it describes. Trace presence is not capability acceptance.

### 4.3 Batch-level disposition

| Batch | Exact child-claim edge conclusion | Reconciliation disposition |
|---|---|---|
| F7.14 | Exact for the 56 source-pair cells and 8 association matrix rows only; event/manifest and general body child edges remain uncovered | EXACT finite matrices; other claims BROAD_TRACE_ONLY / UNRESOLVED |
| F7.17 | Existing predicate, fixture, cross-status and GE gate records are subsection-level; 97 child atoms do not each have a distinct index edge | BROAD_TRACE_ONLY; child edges UNRESOLVED |
| F7.18 | GE-03/04/05/09 and per-type summary references do not resolve each of the 62 Request/readiness atoms individually | BROAD_TRACE_ONLY; child edges UNRESOLVED or BLOCKED |
| F7.19 | Some source/target authority rows support bounded semantic distinctions, but no child-atom key or exact per-claim target mapping exists; 18 residual gaps remain | BROAD_TRACE_ONLY where supported; 18 known BLOCKED gaps; remaining child edges UNRESOLVED |
| F7.20 | Some exact owner decisions and integrated dispositions are cited, but 41 claim atoms are not individually indexed; 20 residual gaps remain | BROAD_TRACE_ONLY where supported; 20 known gaps (mostly BLOCKED, one REJECTED/NOT ADMITTED, one NOT ESTABLISHED, one UNKNOWN); remaining child edges UNRESOLVED |

No numeric exact-child-edge coverage ratio is calculated: the child-claim universe is not complete, and broad/subsection references cannot be counted as exact child edges.

## 5. FDR and vector crosswalk reconciliation

F7.17–F7.20 identify relevant FDR and TV/F6 vector references for their respective atoms. The current v1 index does not store those references in dedicated fields. Consequently:

1. This packet preserves the FDR/vector crosswalks as evidence in the atomization ledgers, not as verified index-level mappings.
2. A rule being named in an atom row does not prove that the referenced vector asserts the full atom's positive, negative, uncertainty and dependency behavior.
3. F5/F6 rule coverage is not equivalent to AUTH claim coverage. The vector suite is a checker-specification design, not executed evidence.
4. FDR-022 coverage dimensions remain separate; an aggregate percentage cannot hide an UNKNOWN claim/anchor denominator.
5. FDR-011/FDR-018 read-side failure semantics and FDR-015 source/anchor resolution remain distinct; no cross-mapping is inferred merely because the same claim cites multiple rules.

The following are retained as bounded review categories, not new authoritative trace records:

| Claim family | Relevant rule/vector families | Cross-batch finding |
|---|---|---|
| Source-pair disposition and positive-claim prohibition | FDR-001/002/003; TV-009/010/011; F6 supplemental matrix vectors | Exact 56-cell trace exists; conditional Launch trigger remains conjunctive |
| Association and event/manifest separation | FDR-004/005/006/020; TV-013–017 | 8 matrix rows exact; event-row and child tuple edges remain incomplete |
| Predicate, status and identity/version | FDR-009/010/011/012/019/021; TV-021–029/033/051 | Subsection trace only; individual predicate conjuncts remain unresolved |
| Fixture and executable-evidence distinction | FDR-002/013/023; TV-030–032/048/050; F6 supplemental vectors | Fixture prose is not executable test or captured test evidence |
| Read-side, snapshot and source resolution | FDR-011/015/018; TV-027/034/035/042/045/046; F6-TV-006/007/008 | Required failure modes are specified; concrete adapter conformance and child edges remain blocked/unresolved |
| Owner, capability and blocker continuity | FDR-016/017; TV-036/037/038; F6-TV-009/010 | Owner-role/capability claims remain individually unaccepted absent attributable evidence |
| Coverage and exit-gate non-inference | FDR-014/022/023; TV-039–041/050; F6-TV-011/012/013/014 | UNKNOWN denominators and NOT PASSED gate must remain explicit |

No FDR severity or expected result is changed by this crosswalk.

## 6. Uncovered AUTH-31 source census and residual edge families

The PR #102 changed-file inventory contains AUTH-31 source artifacts spanning Launch, Request, Policy, record-version authority, read-side, owner evidence, historical compatibility and the integrated exit review. F7.19/F7.20 atomize bounded subsets of these sources; the presence of a source in the PR is not proof that every paragraph/table row has been atomized.

The following census preserves known residual families:

| Residual family | Current bounded evidence | Census result |
|---|---|---|
| Per-type producer identity and owner authority | AUTH-30.2 matrix plus F7.20 G20-01..03 | BLOCKED; matrix disposition is not a complete producer contract |
| Event-to-Evidence registration trigger/mapping | F7.14 event-envelope rows; F7.20 G20-04/15 | BLOCKED / UNRESOLVED; event existence does not authorize registration |
| Per-type physical tuple/cardinality and non-propagation | AUTH-30.3 eight rows; F7.20 G20-05/06/14 | Launch narrow tuple only; other types remain blocked or unadmitted |
| Launch independent observation and owner response | F7.20 G20-07..12 | BLOCKED; no attributable owner response or independent durable observation evidence established |
| RO-UoW, ledger and projection adapter conformance | F7.20 G20-13..15 | BLOCKED; semantic design contracts do not prove concrete same-connection/snapshot behavior |
| Policy historical bytes, privacy and lifecycle | F7.20 G20-16/17 and AUTH-31.4.5 | BLOCKED; exact historical bytes, retention/tombstone and privacy/security acceptance absent |
| Executable per-type fixtures | F7.17 fixture atoms and F7.20 G20-18 | NOT ESTABLISHED; specifications are not executed fixtures |
| Profile/Check identifiers and status lifecycle | F7.17 readiness/ID atoms; F7.20 G20-19 | BLOCKED; no per-type IDs allocated and all eight types remain Not Ready |
| Complete child-claim graph | F7.19 G19-18 and F7.20 G20-20 | UNKNOWN; exact claim-to-trace/FDR/vector denominator is not exhausted |
| Evidence Record version and historical compatibility | F7.18/F7.19 pinned AUTH-31.3.1 and related source claims | BLOCKED/UNRESOLVED where authority, byte inventory and accepted compatibility evidence are absent |
| Request revision evidence authority | F7.18 31.3.2 atoms | Semantic identity is bounded; source admission, physical association, lookup, retention and same-snapshot proof remain blocked |

This is a residual-source census, not an assertion that the listed rows exhaust all AUTH-31 sources or every required edge. The complete source/anchor inventory remains open.

## 7. Denominator and coverage determination

The finite denominators established by F7.12 remain valid only for their bounded dimensions:

- 56 EvidenceType × source_type pairs;
- 8 per-type association obligations;
- 8 per-type predicate summary rows;
- 8 per-type fixture-family summary rows;
- 10 canonical GE gates;
- 23 FDR rules;
- 51 F5 test vectors and 14 F6 supplemental vectors.

These finite counts do not provide the complete denominator for independent claim atoms, source paragraphs, event-to-manifest relationships, owner-role × assertion × artifact obligations, historical byte objects, exact read-side readers, or all fixture subcases.

The known atom populations in §3 are batch-local counts. The 18 F7.19 and 20 F7.20 gap rows are known residuals. The number of all required edges remains unknown because the authoritative source/anchor universe and claim atomization are not proven complete.

Accordingly:

- Do not calculate a global coverage percentage.
- Do not use 117 current index records as the required denominator.
- Do not count a subsection trace as every child claim's exact edge.
- Do not count REJECTED as N/A or as missing.
- Do not count BLOCKED as satisfied.
- Do not count fixture specifications as executed tests.
- Do not treat unavailable/partial source retrieval as proof of absence.
- Preserve UNKNOWN until the full source universe, claim denominator and exact required-edge inventory are independently established.

## 8. Required next closure work

The next documentation-only work should proceed in this order:

1. **Complete AUTH-31 source/anchor census:** enumerate every controlling AUTH-31 source and exact current blob SHA, precedence/supersession relation, normative heading, table row and paragraph. Include AUTH-31.2.2–2.11 and all AUTH-31.3/31.4 sub-contracts, not only those already atomized.
2. **Atomize uncovered source anchors:** create stable claim atoms for each independently testable positive, negative, conditional, prohibited, dependency, lifecycle and non-authorization obligation. Keep source anchors separate from claim IDs.
3. **Build a claim-to-edge reconciliation ledger:** for every atom, record exact source artifact/blob/anchor, exact authority target/blob/anchor, applicable FDR definition, TV/F6 vector/subcase and expected report assertion. Use EXACT_TRACE_PRESENT only where all required dimensions resolve.
4. **Preserve schema boundary:** do not modify v1 index or F2 schema as part of atomization. Any future claim-ID/FDR/vector fields require a separately scoped schema decision and authorization.
5. **Independently audit the bounded census:** verify no duplicate claim IDs, no broad trace promoted to exact, no omitted source revision and no false N/A/PASS.

No implementation design is authorized merely by completing this reconciliation. The next batch remains documentation-only.

## 9. Preserved decisions and non-authorization

- AUTH-30.2 remains 55 REJECTED and one narrow conditional Launch + native_host + exact `execution.start_failed@1` case.
- AUTH-30.3 remains seven BLOCKED and one narrow Launch association using `task_id + execution_attempt_id`; `host_session_id` remains event-envelope-only.
- Request and Policy semantic identity does not create Evidence source admission or a physical manifest tuple.
- Rejected, failed and unverified remain distinct; no EvidenceType is approved for `not_applicable`.
- No Evidence Record format/version authority, per-type Profile/Check allocation, owner acceptance, historical byte proof, privacy/retention approval or concrete RO-UoW adapter conformance is newly established.
- Fixture specifications remain specifications, not executable tests.
- No checker implementation, test execution, CI modification, schema/index migration, runtime change, Evidence admission, Profile/Check allocation, Executor activation or production side effect is authorized.
- PR01-E Evidence verification exit remains **NOT PASSED**.
- PR #102 remains **Open / Draft / Unmerged**.

## 10. Acceptance and handoff

**PR01-F.7.21 bounded cross-batch reconciliation: COMPLETE.** Exact matrix trace presence is preserved; the 239 explicitly numbered F7.17–F7.20 child atoms remain without direct child-claim index edges; F7.14 event/manifest and general claim residuals remain open; the 38 F7.19/F7.20 gap rows remain recorded; full denominator remains UNKNOWN.

**Recommended next step:** PR01-F.7.22 — AUTH-31 Complete Source/Revision and Normative Anchor Census, beginning with the not-yet-exhaustively atomized AUTH-31.2.x, AUTH-31.3.x and AUTH-31.4.x source artifacts. Continue documentation-only and do not modify the index/schema or advance PR01-E.

---

Documentation-only reconciliation. No implementation, admission, allocation, readiness promotion, test/CI execution or merge is authorized.
