# PR01-F.7.17 — AUTH-30.6/30.7/30.8 Predicate, Fixture and Readiness Claim Atomization and Edge Gap Ledger

- Workstream: PR01-F — documentation-only traceability design
- Status: **BOUNDED CLAIM ATOMIZATION COMPLETE; SUBSECTION TRACES PRESERVED; CHILD-EDGE COVERAGE INCOMPLETE; FULL CLAIM DENOMINATOR UNKNOWN**
- Date: 2026-12-12
- PR: #102 — Open / Draft / Unmerged
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: per-EvidenceType predicate semantics, fixture/traceability specifications, Profile/Check readiness and identifier non-allocation
- Method: pinned source revisions, independently falsifiable/gated claims, exact existing trace IDs only
- Safety: no authority source, index, schema, registry, fixture implementation, test, CI, runtime or execution artifact modified

## 1. Pinned source baseline

| Source | Blob SHA | Use |
|---|---|---|
| AUTH-30.6 per-type predicates/status | `1073c031189a64b0a81aaaadf5f259b85cc6490d` | Predicate, status and eight type-specific semantic boundaries |
| AUTH-30.7 fixture/traceability | `84f368283da67eef3bff564662bb782a73adc6a1` | Fixture classes, mandatory chain, per-type fixture and coverage rules |
| AUTH-30.8 readiness audit | `41d86d177ce974df07d1a4e306f874322a06d1d2` | Nine readiness gates, eight-type matrix and no-allocation decision |
| AUTH-31.5 integrated exit review | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Integrated blockers and PR01-E NOT PASSED |
| F2 rule catalog | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | FDR relevance; not proof of child trace |
| F5 vector catalog | `c324c9723262463fd6fc95e3bdc41ed84e198802` | TV relevance; vectors remain specifications |
| F6 supplemental review | `848c9824adac1a640d1f16c452f81558d887dc9d` | Supplemental read-side/authority vector relevance |
| v1 traceability index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | Exact existing subsection rows and their current status |

A source revision change invalidates the corresponding pin and requires a source-drift review. This ledger does not silently rebase authority.

## 2. Atomization rules and coverage vocabulary

Each row below is an independently falsifiable obligation, prohibited inference, conditional boundary, readiness dependency or decision consequence. Atom IDs are local inventory labels only; they are not Evidence Profile IDs, Check IDs, fixture IDs or executable test identifiers.

- **SUBSECTION_TRACE_ONLY**: an exact existing index row covers the named per-type subsection, fixture ledger row or cross-cutting summary. It does not close each child claim within that subsection.
- **UNRESOLVED**: no exact child-level index edge is established.
- **BLOCKED**: the source explicitly identifies an unavailable owner, record, mapping, read-side proof or other prerequisite.
- **NOT_APPLICABLE_AUTHORIZED**: not used; no N/A is inferred.
- FDR/TV/F6 references below mean relevance only. They do not themselves establish a trace edge, implemented checker behavior or executed test evidence.
- A broad per-type trace row must never be copied onto every predicate, failure condition, input field or fixture branch as if each had a distinct exact edge.
- Unknown or absent authority is not converted into a zero denominator, a passing check, a definitive failure or a scoped N/A.

## 3. Cross-type status and predicate atoms

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing exact trace | Edge state / gap |
|---|---|---|---|---|---|---|
| P17-X01 | AUTH-30.6 §2.1 | Initial verification status is unverified. | REQUIRE | FDR-010/011; TV-026/027/033 | TR-CROSS-STATUS-SEMANTICS | SUBSECTION_TRACE_ONLY; no child edge for initial-state invariant |
| P17-X02 | AUTH-30.6 §2.1 | verified requires every check in a later separately approved per-type profile to pass on its exact authoritative inputs and versions. | CONDITIONAL | FDR-010/012; TV-026/028 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; profile and check set are not allocated |
| P17-X03 | AUTH-30.6 §2.1–2.2 | failed requires an approved predicate to establish a definitive contract-defined contradiction. | CONDITIONAL | FDR-010/011; TV-026/027/033 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; no generic failure mapping |
| P17-X04 | AUTH-30.6 §2.1–2.2 | Missing, unavailable, ambiguous, unsupported, incomplete or contract-undefined inputs remain unverified, not failed. | PROHIBIT | FDR-011/012; TV-027/028 | TR-CROSS-STATUS-SEMANTICS | SUBSECTION_TRACE_ONLY; child branches not separately traced |
| P17-X05 | AUTH-30.6 §2.1 and §5 | No EvidenceType is eligible for not_applicable under current approval. | PROHIBIT | FDR-010/011; TV-033 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; no per-type eligibility child edge |
| P17-X06 | AUTH-30.6 §2.2 | A source/association rejection is an admission disposition, not a verification failure. | REQUIRE | FDR-002/010; TV-026/031/033 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; rejection-vs-failed edge not independently indexed |
| P17-X07 | AUTH-30.6 §3 | Each future predicate names EvidenceType, admitted source/producer, owning contract/version, authoritative owner, identity/lookup, compared representation, pass, definitive failure and uncertainty behavior. | REQUIRE | FDR-004/011/012/015; TV-013/027/028/042 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; construction checklist is not a per-predicate trace graph |
| P17-X08 | AUTH-30.6 §3 | Caller-supplied IDs, labels, timestamps, digests, paths, filenames or verdicts cannot independently pass a check. | PROHIBIT | FDR-009/011/017/019; TV-021/023/024/036 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; individual substitution edges absent |
| P17-X09 | AUTH-30.6 §5 | A check pass is scoped to the exact object, identity, version and representation evaluated. | REQUIRE | FDR-012/019; TV-023/028 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; scope projection not separately indexed |
| P17-X10 | AUTH-30.6 §5 | Provenance, Evidence verification and Result verification remain independent. | PROHIBIT | FDR-009/010/021; TV-022/026/051 | TR-CROSS-STATUS-SEMANTICS | SUBSECTION_TRACE_ONLY; each non-equivalence needs its own edge |
| P17-X11 | AUTH-30.6 §5 | Revalidation is versioned and append-only; a new evaluation cannot rewrite prior facts or silently change profile interpretation. | REQUIRE | FDR-016/017; TV-036/038 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; append-only/profile-version child edges absent |
| P17-X12 | AUTH-30.6 §5 | No universal cross-type profile, check completion rule, version or identifier is assigned. | PROHIBIT | FDR-012/021; TV-029/051 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED; no allocation edge |

## 4. Per-EvidenceType predicate atoms

### 4.1 Request

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-RQ01 | AUTH-30.6 §4.1 RQ-SEM-1 | Resolve exactly one immutable Host task revision for the exact task_id + request_revision under its owning contract. | CONDITIONAL | FDR-004/011/015; TV-013/027/042 | TR-PREDICATE-REQUEST | SUBSECTION_TRACE_ONLY |
| P17-RQ02 | §4.1 RQ-SEM-2 | Validation fact must be Host-authored and bound to that same immutable revision and exact schema/protocol version. | REQUIRE | FDR-009/011/012; TV-021/027/028 | TR-PREDICATE-REQUEST | UNRESOLVED; no child trace for revision/version binding |
| P17-RQ03 | §4.1 RQ-SEM-2 | A validation_failed fact can be definitive only if its owning contract defines that exact revision/version outcome as failure. | CONDITIONAL | FDR-010/011; TV-026/027 | TR-PREDICATE-REQUEST | UNRESOLVED |
| P17-RQ04 | §4.1 RQ-SEM-3 | Host-recorded revision digest is metadata associated with the exact revision; it is not byte-level verification. | PROHIBIT | FDR-009/019; TV-021/023 | TR-PREDICATE-REQUEST | UNRESOLVED |
| P17-RQ05 | §4.1 Not approved | DOM/transcript request body, caller labels or re-running a parser cannot substitute for Host revision authority. | PROHIBIT | FDR-008/009/017; TV-020/021/025/036 | TR-PREDICATE-REQUEST | UNRESOLVED |
| P17-RQ06 | §4.1 overall status | Semantic candidates do not admit request Evidence registration or an Evidence profile. | DEPENDENCY | FDR-002/012; TV-013/029/031 | TR-PREDICATE-REQUEST | SUBSECTION_TRACE_ONLY |

### 4.2 Policy

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-PL01 | AUTH-30.6 §4.2 PL-SEM-1 | Resolve exactly one Host policy evaluation under its owning evaluation contract. | CONDITIONAL | FDR-011/015; TV-027/042 | TR-PREDICATE-POLICY | SUBSECTION_TRACE_ONLY |
| P17-PL02 | §4.2 PL-SEM-2 | Bind the evaluation to one exact immutable policy/catalog snapshot and version. | REQUIRE | FDR-011/012/019; TV-024/027/028 | TR-PREDICATE-POLICY | UNRESOLVED |
| P17-PL03 | §4.2 PL-SEM-3 | Compare policy identity/version/digest only from the snapshot bound to that evaluation and exact representation. | REQUIRE | FDR-009/019; TV-021/023/024 | TR-PREDICATE-POLICY | UNRESOLVED |
| P17-PL04 | §4.2 Not approved | Current policy re-evaluation, caller policy claims or catalog membership cannot replace the historical evaluation/snapshot. | PROHIBIT | FDR-009/019; TV-021/024 | TR-PREDICATE-POLICY | UNRESOLVED |
| P17-PL05 | §4.2 overall status | Snapshot binding alone does not verify policy correctness, authorization or operational effect. | PROHIBIT | FDR-009/010/021; TV-021/026/051 | TR-PREDICATE-POLICY | UNRESOLVED |

### 4.3 Authorization

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-AZ01 | AUTH-30.6 §4.3 AZ-SEM-1 | Workflow/stage predicate resolves the exact Host-owned object and explicit stage fact under its owning contract. | CONDITIONAL | FDR-011/015; TV-027/042 | TR-PREDICATE-AUTHORIZATION | SUBSECTION_TRACE_ONLY |
| P17-AZ02 | §4.3 AZ-SEM-2 | Challenge predicate resolves the exact challenge identity and authoritative current/used/expired/invalidated state. | CONDITIONAL | FDR-011/012; TV-027/028 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |
| P17-AZ03 | §4.3 AZ-SEM-3 | Risk notice/confirmation facts must exist in the exact sequence required by the owning contract. | REQUIRE | FDR-009/011; TV-021/027 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |
| P17-AZ04 | §4.3 AZ-SEM-4 | Credential predicate may use only exact non-secret lifecycle facts; secret material is never an input. | PROHIBIT | FDR-008/017; TV-025/036/037 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |
| P17-AZ05 | §4.3 semantic separations | prompted, acknowledged, confirmed, issued, consumed, launched, revoked and cancelled are not interchangeable states. | PROHIBIT | FDR-009/010/021; TV-021/026/051 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |
| P17-AZ06 | §4.3 AUTH-09/AUTH-10 | cancel_stage and replay_type distinctions remain stage-, challenge- and token-specific; no universal authorization predicate is permitted. | REQUIRE | FDR-003/009/012; TV-011/021/028 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |
| P17-AZ07 | §4.3 Not approved | Extension UI, DOM, screenshot, transcript, click/read/display state and caller assertion are not proof of Host authorization facts. | PROHIBIT | FDR-009/017; TV-021/036/037 | TR-PREDICATE-AUTHORIZATION | UNRESOLVED |

### 4.4 Launch

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-LN01 | AUTH-30.6 §4.4 | Only launch + native_host + exact execution.start_failed@1 with task_id + execution_attempt_id is admitted; host_session_id remains event-envelope-only. | REQUIRE | FDR-001/003/005/006; TV-009/011/014/015/016 | TR-PREDICATE-LAUNCH | SUBSECTION_TRACE_ONLY |
| P17-LN02 | §4.4 LN-SEM-1 | Exact Host-authored event, admitted producer, both resolving IDs and same-task attempt ownership are all required conjuncts. | REQUIRE | FDR-003/005/006; TV-011/014/015/016 | TR-PREDICATE-LAUNCH | UNRESOLVED; no child edge per conjunct |
| P17-LN03 | §4.4 process-creation semantics | Process-creation failure must be established under the existing contract; PID absence alone or uncertain creation is insufficient. | REQUIRE | FDR-003/011/015; TV-011/027/042 | TR-PREDICATE-LAUNCH | UNRESOLVED |
| P17-LN04 | §4.4 not approved | Caller/Extension/Executor PID, path, error, status or checksum cannot establish the Host predicate. | PROHIBIT | FDR-009/017/019; TV-021/023/036 | TR-PREDICATE-LAUNCH | UNRESOLVED |
| P17-LN05 | §4.4 missing/ambiguous behavior | Missing event/attempt, cross-task attempt, ambiguous outcome or unavailable Host record cannot pass and remains unverified; forbidden tuple is rejected under its owner contract. | CONDITIONAL | FDR-005/011; TV-014/015/027 | TR-PREDICATE-LAUNCH | UNRESOLVED |
| P17-LN06 | §4.4 meaning of pass | Pass establishes only the Host-authored start-failure fact and approved association, not launch success, runtime execution or task/Result success. | PROHIBIT | FDR-009/010/021; TV-021/026/051 | TR-PREDICATE-LAUNCH | UNRESOLVED |
| P17-LN07 | §4.4 final boundary | No broader launch event, source pair, association or launch digest is admitted/defined. | PROHIBIT | FDR-001/002/003/004/019; TV-009/010/011/013/023 | TR-PREDICATE-LAUNCH | UNRESOLVED |

### 4.5 Runtime

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-RT01 | AUTH-30.6 §4.5 RT-SEM-1 | Runtime predicate requires an individually named event mapped to Evidence with immutable identity/version and lookup rule. | DEPENDENCY | FDR-004/011/012/015; TV-013/027/028/042 | TR-PREDICATE-RUNTIME | SUBSECTION_TRACE_ONLY |
| P17-RT02 | §4.5 RT-SEM-2 | Predicate may verify only the exact fact defined by the owning event contract. | REQUIRE | FDR-003/006/011; TV-011/016/027 | TR-PREDICATE-RUNTIME | UNRESOLVED |
| P17-RT03 | §4.5 RT-SEM-3 | Task/attempt association is checkable only if the named event/domain contract supplies and authorizes that exact tuple. | CONDITIONAL | FDR-004/005/006; TV-013/014/016 | TR-PREDICATE-RUNTIME | UNRESOLVED |
| P17-RT04 | §4.5 RT-SEM-4 | Ordering is limited to the exact event contract; no universal cross-event ordering predicate exists. | PROHIBIT | FDR-003/006; TV-011/016 | TR-PREDICATE-RUNTIME | UNRESOLVED |
| P17-RT05 | §4.5 not approved | Executor output capture, summary schema, content digest, secret filtering/redaction or inference of task success is not authorized. | PROHIBIT | FDR-008/009/017/019; TV-020/021/025/036/037 | TR-PREDICATE-RUNTIME | UNRESOLVED |

### 4.6 Result

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-RS01 | AUTH-30.6 §4.6 RS-SEM-1 | Resolve one exact Host Result under the owning identity contract; absence alone is not content failure. | CONDITIONAL | FDR-011/015/020; TV-017/027/042 | TR-PREDICATE-RESULT | SUBSECTION_TRACE_ONLY |
| P17-RS02 | §4.6 RS-SEM-2 | A reference is permitted only where the exact owning contract allows it, exists and is same-task where required. | CONDITIONAL | FDR-005/020; TV-014/017 | TR-PREDICATE-RESULT | UNRESOLVED |
| P17-RS03 | §4.6 RS-SEM-3 | Result lifecycle eligibility and retention/reference rules remain unresolved; no lifecycle predicate is defined. | DEPENDENCY | FDR-011/015/020; TV-017/027/042 | TR-PREDICATE-RESULT | UNRESOLVED / BLOCKED |
| P17-RS04 | §4.6 RS-SEM-4 | payload_digest, result_digest and Evidence digest remain distinct; no comparison is approved. | PROHIBIT | FDR-009/019; TV-022/023 | TR-PREDICATE-RESULT | UNRESOLVED |
| P17-RS05 | §4.6 not approved | Result content is not copied; Result verification/status and Result source_type do not transfer to Evidence. | PROHIBIT | FDR-008/009/010/021; TV-022/025/026/051 | TR-PREDICATE-RESULT | UNRESOLVED |

### 4.7 Mock

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-MK01 | AUTH-30.6 §4.7 MK-SEM-1 | Host Mock provenance requires an approved Host Mock producer, source admission and exact immutable record identity/version. | DEPENDENCY | FDR-002/011/017; TV-031/027/036 | TR-PREDICATE-MOCK | SUBSECTION_TRACE_ONLY / BLOCKED |
| P17-MK02 | §4.7 MK-SEM-2 | Scenario identity requires a separately approved immutable scenario registry and lookup contract. | DEPENDENCY | FDR-011/012/015; TV-027/028/042 | TR-PREDICATE-MOCK | UNRESOLVED |
| P17-MK03 | §4.7 MK-SEM-3 | Generator identity/version requires a separately approved immutable generator registry and lookup contract. | DEPENDENCY | FDR-011/012/015; TV-027/028/042 | TR-PREDICATE-MOCK | UNRESOLVED |
| P17-MK04 | §4.7 MK-SEM-4 | Mock Evidence cannot establish real execution, authorization, launch or real task success. | PROHIBIT | FDR-009/010/021; TV-021/026/051 | TR-PREDICATE-MOCK | UNRESOLVED |
| P17-MK05 | §4.7 pass/fail boundary | mock_only flags, free-form labels, matching digests and Result.source_type=mock cannot pass Host provenance. | PROHIBIT | FDR-009/017/019; TV-021/023/036 | TR-PREDICATE-MOCK | UNRESOLVED |

### 4.8 Import

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-IM01 | AUTH-30.6 §4.8 | All seven import × source_type pairs remain rejected; no local task/attempt/Result association is admitted. | PROHIBIT | FDR-001/002/004/005; TV-009/010/013/014 | TR-PREDICATE-IMPORT | SUBSECTION_TRACE_ONLY |
| P17-IM02 | §4.8 IM-SEM-1 | Host receipt predicate is unresolved until exact receipt identity, producer, version and lookup contract exist. | DEPENDENCY | FDR-011/015/017; TV-027/036/042 | TR-PREDICATE-IMPORT | UNRESOLVED / BLOCKED |
| P17-IM03 | §4.8 IM-SEM-2 | No external-origin/signature predicate is approved; trust roots, signer, revocation, timestamp and algorithm policy are absent. | PROHIBIT | FDR-017/019; TV-036/037/023 | TR-PREDICATE-IMPORT | UNRESOLVED |
| P17-IM04 | §4.8 IM-SEM-3 | Source-provided digest is an untrusted claim; syntax alone is not byte verification. | PROHIBIT | FDR-009/019; TV-023/024 | TR-PREDICATE-IMPORT | UNRESOLVED |
| P17-IM05 | §4.8 IM-SEM-4 | Byte consistency is unavailable under metadata-only/no-content-flow boundary; exact Host bytes, expected-digest authority, algorithm and representation would require separate approval. | DEPENDENCY | FDR-008/019; TV-020/023/025 | TR-PREDICATE-IMPORT | UNRESOLVED / BLOCKED |
| P17-IM06 | §4.8 pass/fail boundary | External IDs, filenames, paths, timestamps, origin labels and signatures do not establish local Host authority. | PROHIBIT | FDR-009/017/019; TV-021/023/036/037 | TR-PREDICATE-IMPORT | UNRESOLVED |

## 5. Fixture specification and traceability atoms

| Atom | Source anchor | Atomic obligation | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-FX01 | AUTH-30.7 §1–3 | A fixture specification is not executable test code, test execution or a new profile/schema/implementation contract. | PROHIBIT | FDR-013/023; TV-030/032/048/050 | TR-CROSS-STATUS-SEMANTICS | SUBSECTION_TRACE_ONLY |
| P17-FX02 | §1–2 | Only the exact admitted launch case may have a positive fixture; the other seven EvidenceTypes receive negative/boundary/non-substitution fixtures only. | REQUIRE | FDR-002/013; TV-031/032 | TR-FIXTURE-LAUNCH and per-type TR-FIXTURE-* | SUBSECTION_TRACE_ONLY |
| P17-FX03 | §2 | Every proposed combination not already admitted requires a negative fixture; no positive fixture can bootstrap admission. | PROHIBIT | FDR-002/013; TV-031 | Per-type TR-FIXTURE-* | UNRESOLVED; matrix-to-fixture child edges absent |
| P17-FX04 | §3 | Positive means an already admitted combination satisfies the exact prerequisites and narrowly scoped predicate. | REQUIRE | FDR-002/013; TV-031/032 | TR-FIXTURE-LAUNCH | SUBSECTION_TRACE_ONLY |
| P17-FX05 | §3 | Negative rejection is not verification_status=failed; a rejected operation may leave verification unverified. | REQUIRE | FDR-010/013; TV-026/030/033 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED |
| P17-FX06 | §3 | Boundary conditions such as missing, unavailable, ambiguous, unsupported or incomplete inputs normally remain unverified. | REQUIRE | FDR-011/013; TV-027/028/033 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED |
| P17-FX07 | §3 | A definitive-failure fixture requires a separately approved predicate and authoritative contract-defined contradiction. | CONDITIONAL | FDR-010/011/013; TV-026/027 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED |
| P17-FX08 | §4 | Every fixture link must trace EvidenceType → source → producer → owning record → permitted association → authoritative input/version → predicate → fixture class → expected result → rationale → decision. | REQUIRE | FDR-013/015/022; TV-030/040/042 | Per-type TR-FIXTURE-* | SUBSECTION_TRACE_ONLY; chain is not child-edge-complete |
| P17-FX09 | §4 | If source/producer is not admitted, record the gate as closed and do not fabricate downstream links. | PROHIBIT | FDR-002/013; TV-031 | Per-type TR-FIXTURE-* | UNRESOLVED |
| P17-FX10 | §4 | If record mapping, physical association, authoritative input/version or lookup rule is missing, mark unresolved and do not create a positive fixture. | PROHIBIT | FDR-004/005/011/012/013/015; TV-013/014/027/028/042 | Per-type TR-FIXTURE-* | UNRESOLVED |
| P17-FX11 | §5 | Shared fixture families (authority substitution, identity/version, association isolation, digest boundary, status, provenance, immutability and privacy) remain separate semantic families, not one universal Evidence check. | REQUIRE | FDR-004/008/009/010/011/012/016/017/019; TV-013/020/021/026/027/028/036/038 | Per-type TR-FIXTURE-* | UNRESOLVED |
| P17-FX12 | §6–7 | Per-type fixtures may assert only the owning type's approved source, association, predicate and expected disposition; no invented field, ID, API or authoritative record. | PROHIBIT | FDR-002/004/013/015; TV-013/030/031/042 | Per-type TR-FIXTURE-* | UNRESOLVED |
| P17-FX13 | §8 | Fixture completeness is measured against admitted source/producer/association/check combinations, not semantic candidates or rejected pairs as positive cases. | REQUIRE | FDR-002/013/022; TV-031/040 | Per-type TR-FIXTURE-* | UNRESOLVED; complete combination denominator not established |
| P17-FX14 | §8–9 | Traceability coverage must preserve unresolved links and must not claim full coverage from subsection-level index rows. | REQUIRE | FDR-015/022; TV-040/042/045/046 | Per-type TR-FIXTURE-* | UNRESOLVED |
| P17-FX15 | §10 A30.7-01..08 | All eight fixture/traceability owner decisions are recorded as B; they retain the narrow launch-positive rule, reject positive bootstrap, preserve uncertainty and prohibit treating prose as test evidence. | DECISION | FDR-002/010/011/013/022; TV-026/027/030/031/032/033/040 | Per-type TR-FIXTURE-* | SUBSECTION_TRACE_ONLY; decision consequence atoms not separately indexed |
| P17-FX16 | §14 | Fixture specification does not authorize parsers, scanners, malware verdicts, archive extraction, redaction, DLP, quarantine, content rejection or runtime behavior. | PROHIBIT | FDR-008/017/023; TV-020/025/036/050 | TR-CROSS-STATUS-SEMANTICS | UNRESOLVED |

## 6. Profile/Check readiness and identifier atoms

### 6.1 Nine readiness gates

| Atom | Source anchor | Atomic gate | Class | Relevant FDR / vector | Existing trace | Edge state |
|---|---|---|---|---|---|---|
| P17-G01 | AUTH-30.8 §3 G1 | Exact EvidenceType × source_type, producer identity and owning producer contract/version must be admitted. | DEPENDENCY | FDR-001/002/003; TV-009/010/011 | TR-GATE-GE-03 | SUBSECTION_TRACE_ONLY; GE gate is broader than per-type readiness |
| P17-G02 | §3 G2 | Exact manifest tuple, required/optional/forbidden semantics, existence/same-task rules and event-to-manifest boundary must be explicit. | DEPENDENCY | FDR-004/005/006/020; TV-013/014/015/016/017 | TR-GATE-GE-04 | SUBSECTION_TRACE_ONLY |
| P17-G03 | §3 G3 | Exact owning record, immutable identity/version, lookup and lifecycle/conflict behavior must be defined. | DEPENDENCY | FDR-011/012/015/016; TV-027/028/038/042 | TR-GATE-GE-05 | SUBSECTION_TRACE_ONLY |
| P17-G04 | §3 G4 | Every check input needs an authoritative owner, exact field/object representation and compatible version. | DEPENDENCY | FDR-007/009/012/015; TV-019/021/028/042 | TR-GATE-GE-09 | SUBSECTION_TRACE_ONLY |
| P17-G05 | §3 G5 | Each check needs deterministic predicate, pass, definitive-failure and unavailable/ambiguous/unsupported behavior. | DEPENDENCY | FDR-010/011/012; TV-026/027/028/033 | TR-GATE-GE-09 | SUBSECTION_TRACE_ONLY |
| P17-G06 | §3 G6 | Digest checks need exact object/representation and byte-availability rule; metadata-only and secret/content restrictions remain binding. | DEPENDENCY | FDR-008/009/017/019; TV-020/021/023/025/036 | TR-GATE-GE-07/08 | SUBSECTION_TRACE_ONLY |
| P17-G07 | §3 G7 | Per-type completion, status eligibility, append-only verification facts, revalidation, projection and version semantics must close. | DEPENDENCY | FDR-010/011/012/016; TV-026/027/028/038 | TR-GATE-GE-09 | SUBSECTION_TRACE_ONLY |
| P17-G08 | §3 G8 | Positive/negative/boundary specifications must cover every admitted source/producer/association/check combination and trace to exact contracts/versions. | DEPENDENCY | FDR-002/013/015/022; TV-030/031/032/040/042 | TR-GATE-GE-10 | SUBSECTION_TRACE_ONLY |
| P17-G09 | §3 G9 | Identifier grammar, immutability, versioning, compatibility, supersession and allocation ownership require explicit approval. | DEPENDENCY | FDR-012/021; TV-028/029/051 | TR-GATE-GE-09 | SUBSECTION_TRACE_ONLY |

A gate is not closed by a proposal, enum value, catalog entry, semantic candidate, fixture description, matching label or successful check in another domain.

### 6.2 Per-type readiness atoms

| Atom | Source anchor | Atomic readiness determination | Class | Existing predicate/fixture trace | Edge state |
|---|---|---|---|---|---|
| P17-RDY01 | AUTH-30.8 §4.1 | request: no source pair or physical tuple admitted; Host revision/validation candidates lack complete lookup, immutable version and producer mapping. | DEPENDENCY | TR-PREDICATE-REQUEST; TR-FIXTURE-REQUEST | SUBSECTION_TRACE_ONLY |
| P17-RDY02 | §4.2 | policy: evaluation/snapshot candidates exist, but evaluation lookup, immutable binding, representation, source admission and association remain incomplete. | DEPENDENCY | TR-PREDICATE-POLICY; TR-FIXTURE-POLICY | SUBSECTION_TRACE_ONLY |
| P17-RDY03 | §4.3 | authorization: per-stage/per-object facts do not establish producer admission, exact mapping, lookup/lifecycle versions, metadata representation or association. | DEPENDENCY | TR-PREDICATE-AUTHORIZATION; TR-FIXTURE-AUTHORIZATION | SUBSECTION_TRACE_ONLY |
| P17-RDY04 | §4.4 | launch: narrow source/event/association admission and fixture specification do not close complete Evidence profile, lookup/version, status/revalidation or allocation lifecycle. | DEPENDENCY | TR-PREDICATE-LAUNCH; TR-FIXTURE-LAUNCH | SUBSECTION_TRACE_ONLY |
| P17-RDY05 | §4.5 | runtime: event allowlist, per-event identity/version, fact predicates, producer admission and associations remain unresolved. | DEPENDENCY | TR-PREDICATE-RUNTIME; TR-FIXTURE-RUNTIME | SUBSECTION_TRACE_ONLY |
| P17-RDY06 | §4.6 | result: reference candidate does not close source admission, exact reference field/lookup, lifecycle/retention, digest relation or Evidence predicates. | DEPENDENCY | TR-PREDICATE-RESULT; TR-FIXTURE-RESULT | SUBSECTION_TRACE_ONLY |
| P17-RDY07 | §4.7 | mock: Host Mock producer/record, scenario/generator registries, identity/version, lifecycle and Evidence association are not admitted. | DEPENDENCY | TR-PREDICATE-MOCK; TR-FIXTURE-MOCK | SUBSECTION_TRACE_ONLY |
| P17-RDY08 | §4.8 | import: all current source pairs rejected; Host receipt/transport/identity/version/trust contract and local association are absent. | DEPENDENCY | TR-PREDICATE-IMPORT; TR-FIXTURE-IMPORT | SUBSECTION_TRACE_ONLY |

**Readiness outcome:** zero of eight EvidenceTypes is Ready. This is an explicit source determination, not a claim that the full child-level trace graph is complete.

### 6.3 Identifier and decision consequences

| Atom | Source anchor | Atomic obligation / decision | Class | Relevant FDR / vector | Edge state |
|---|---|---|---|---|---|
| P17-ID01 | AUTH-30.8 §5.1 | Existing evidence_v1 registry value is not assigned to any EvidenceType and does not define checks. | PROHIBIT | FDR-012/021; TV-029/051 | UNRESOLVED |
| P17-ID02 | §5.1 | Result-domain result_v1/rollback_v1 or WP07 Result checks cannot be reused as Evidence Profile/Check IDs. | PROHIBIT | FDR-012/021; TV-029/051 | UNRESOLVED |
| P17-ID03 | §5.2 | No Profile ID/version, Check ID/version, placeholder, reservation or synthetic identifier is allocated for any of the eight types. | PROHIBIT | FDR-012/021; TV-029/051 | TR-GATE-GE-09 (subsection only) |
| P17-ID04 | §5.2 | Identifier grammar, immutable lifecycle, compatibility, supersession and allocation owner remain unresolved pending explicit approval. | DEPENDENCY | FDR-012/021; TV-028/029/051 | TR-GATE-GE-09 (subsection only) |
| P17-ID05 | §5.3 | No generic minimum Evidence profile or universal evidence_v1 assignment may be inferred from the EvidenceType enum. | PROHIBIT | FDR-012/021; TV-029/051 | UNRESOLVED |
| P17-DEC01 | §6–7 A30.8-01..08 | All eight readiness/identifier decisions are recorded B: per-type all-gates threshold; launch remains Not Ready; no placeholders or reuse; candidates remain non-executable; lifecycle unresolved; fixtures are specifications; documentation-only gate remains. | DECISION | FDR-002/010/011/012/013/021; TV-026/027/028/029/030/031/033/051 | SUBSECTION_TRACE_ONLY; eight decision consequences are not eight child traces |

## 7. Existing index edge inventory and exact interpretation

The pinned v1 index has exact subsection-level records for:
- eight `TR-PREDICATE-{type}` rows, all `NOT_READY`;
- eight `TR-FIXTURE-{type}` rows, each describing the current per-type fixture scope;
- `TR-CROSS-STATUS-SEMANTICS`;
- ten `TR-GATE-GE-01` through `TR-GATE-GE-10` rows, including the owner/read-side, format, source, association, read-side, UoW, historical bytes/privacy, predicate/profile and executable-evidence blockers.

These records are useful exact anchors for their declared subsection scope only. They do not establish an edge for every atom in §§3–6. In particular:
1. Predicate subsection trace does not separately trace each pass, failure, missing/unavailable/ambiguous branch or prohibited substitute.
2. Fixture subsection trace does not separately trace each fixture class, expected outcome, source decision and exact prerequisite link.
3. GE gate rows do not replace per-type readiness-gate edges.
4. FDR/TV mentions in this ledger are relevance annotations, not trace records.
5. No fixture specification is an executed test; no Profile/Check identifier is allocated.

## 8. Required-edge gap ledger

| Gap family | Missing child edge | Why existing row is insufficient | Closure evidence required later |
|---|---|---|---|
| EG-01 Status transitions | Initial, verified, failed and not_applicable eligibility by type | One cross-status row is subsection-level | Exact approved status contract and per-type completion mapping |
| EG-02 Uncertainty branches | Missing, unavailable, ambiguous, incomplete, unsupported, invalidated and corrupt reads | One predicate row cannot prove every branch | Exact read contract and separately asserted branch mapping |
| EG-03 Predicate inputs | Owner, identity, lookup, field and representation for each predicate | Semantic candidates do not define complete executable inputs | Exact owning contract/version and unique lookup proof |
| EG-04 Definitive failure | Contract-defined contradictions vs mere absence or mismatch | Broad status semantics do not define each type's failure | Owner-approved per-type definitive-failure contract |
| EG-05 Cross-stage separation | Authorization stage/challenge/credential state distinctions | One authorization subsection row does not trace each non-equivalence | Exact AUTH-09/AUTH-10 owner mappings and stage-level child edges |
| EG-06 Launch conjunction | Each required source/event/ID/ownership/process-failure conjunct | One launch row cannot prove all conjunctions | Exact event and association contract edges per conjunct |
| EG-07 Runtime event mapping | Named event, fact, association and ordering semantics | Catalog presence is not Evidence admission | Individually approved event-to-Evidence mapping and source admission |
| EG-08 Result reference | Cardinality, owner permission, existence, same-task, lifecycle and digest separation | Result predicate row is broader than each reference rule | Exact Result owner contract and Evidence-specific reference decision |
| EG-09 Mock authority | Host producer, simulation identity, scenario registry, generator registry and isolation | Candidate semantics are not an admitted producer or registry | Approved Host Mock producer and immutable registry contracts |
| EG-10 Import authority | Host receipt, transport, origin/signature policy, digest and bytes | External claims are not local authority | Approved Host receipt/transport/trust/content contract; no current admission |
| EG-11 Fixture coverage | Every admitted combination × predicate × fixture class × expected disposition | Per-type fixture row does not expose the complete denominator | Approved finite combination inventory and exact fixture-to-claim edges |
| EG-12 Readiness/allocation | G1–G9 per type, identifier lifecycle and decision consequences | Global GE gates do not allocate or close type-specific Profile/Check contracts | All nine per-type gates closed plus separate allocation approval |

## 9. Decision and non-authorization record

The standing owner instruction is to use recommended conservative values without repeated manual confirmation. The source decision registers in AUTH-30.6, AUTH-30.7 and AUTH-30.8 record the recommended B values. This ledger preserves those decisions without extending their authority.

No decision in this ledger:
- admits any new source/producer pair or association;
- creates or assigns a Profile ID, Check ID or version;
- changes the EvidenceType/source_type/event/field/schema/manifest/enum/ReasonCode catalog;
- authorizes content bytes, Base64, arbitrary paths, remote fetch, parsing, scanning, redaction, DLP, signature validation, archive extraction or hidden temporary storage;
- creates fixture code, tests, CI evidence, checker behavior or runtime implementation;
- changes retention, Result semantics, event semantics, execution_enabled=false or Executor-disabled state;
- authorizes implementation, production credentials, process launch, PR merge, Draft removal or branch deletion.

## 10. Current determination and handoff

- AUTH-30.6/30.7/30.8 source pins are recorded above.
- Predicate, fixture and readiness claims have been atomized into bounded inventories in this document.
- Existing `TR-PREDICATE-*`, `TR-FIXTURE-*`, `TR-CROSS-STATUS-SEMANTICS` and `TR-GATE-GE-*` records remain subsection-level only.
- Full claim-level denominator remains **UNKNOWN**; no complete coverage percentage or PASS is asserted.
- All eight EvidenceTypes remain **Not Ready** for Profile/Check allocation.
- PR01-E Evidence verification exit remains **NOT PASSED**.
- PR #102 remains **Open / Draft / Unmerged**.
- No authority source, v1 index, schema, fixture, test, CI or runtime artifact was modified.

**Next bounded design step:** atomize the remaining AUTH-30.9 implementation-readiness review and AUTH-31.3.2 request-evidence revision authority into independent claims and required edges, while preserving all blocked gates and the no-allocation boundary.

---
Documentation-only claim atomization and edge-gap inventory. No tests were implemented or executed.
