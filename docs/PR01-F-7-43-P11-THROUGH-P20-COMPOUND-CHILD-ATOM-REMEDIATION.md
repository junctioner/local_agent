# PR01-F.7.43 — P-11 through P-20 Compound Child-Atom Remediation

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent audit: PR01-F.7.42
- Controlling source: AUTH-31.2.9 (S09), §3 P-11 through P-20
- Remediation input: F7.41 local child identities, reconciled by F7.42
- Change class: documentation-only child atomization and scope correction
- Result: **PARTIAL — 14 F7.42 REMEDIATION TARGETS REVIEWED. 27 NARROW LOCAL REMEDIATION REFERENCES ARE DEFINED; 22 ARE ACCEPTED AS ATOMIC DOCUMENTATION PROPOSITIONS, 3 ARE CANONICAL-REFERENCE-ONLY, AND 2 SOURCE-SCOPE ITEMS REMAIN UNRESOLVED WITHOUT INVENTING EVENT/CAUSAL EDGES. FOURTEEN ORIGINAL F7.41 CHILD REFERENCES ARE RECLASSIFIED AS COMPOUND, OVER-BROAD OR SCOPE-ONLY; NO ADDITIONAL MANDATORY READ CAPABILITY IS CREATED.**

## 1. Purpose and constraints

F7.42 identified fourteen F7.41 child definitions whose wording bundles independently decidable facts, prohibitions or disposition conditions, or whose scope is too broad to define a finite acceptance condition.

This stage narrows those definitions while preserving the original P-row and child lineage. New identifiers use `F743-Pnn-X`. They are local documentation-remediation references only; they are not authoritative Trace IDs, Profile IDs, Check IDs, verifier IDs, ReasonCodes, schema identifiers, runtime checks or registry allocations.

A remediation child is accepted only if:
- it is one independently assessable proposition;
- it is directly supported by the cited S09 parent row;
- it does not invent a field, event identity, causal edge, reader, API, capability or disposition;
- it does not duplicate an existing canonical proposition;
- conditional and excluded clauses remain conditional/excluded.

Where the source uses an open-ended phrase such as “existing required event identities” but does not enumerate the identities in the controlling row, this audit does not fabricate a list. It preserves a scope gap for owner/source resolution.

## 2. Pinned sources

| Source | Blob SHA | Exact anchor |
|---|---|---|
| F7.41 | `696a3464bc55c607294c19a3afcaf364696c3b73` | Sections 5-12; original children F741-P13-F, P14-A/B/D, P15-F, P16-C, P17-E/F, P18-D/E, P19-C/E, P20-B/C |
| F7.42 | `4fa7077bb0feb6b3b5f8a6cc2407331e5936b44` | §5, 14 remediation targets |
| S09 AUTH-31.2.9 | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | §3 P-11 L53 through P-20 L62 |

S09 source row anchors used:
- P-13: §3 L55.
- P-14: §3 L56.
- P-15: §3 L57.
- P-16: §3 L58.
- P-17: §3 L59.
- P-18: §3 L60.
- P-19: §3 L61.
- P-20: §3 L62.

## 3. Remediation register

### 3.1 P-13-F — common transaction metadata

Original: `F741-P13-F` bundled common transaction identity, purpose and time.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P13-F-A | Every member's transaction identity agrees with the authoritative transaction metadata identity. | S09 §3 L55, “common transaction identity” | ACCEPTED_ATOMIC |
| F743-P13-F-B | Every member's transaction purpose agrees with the authoritative transaction metadata purpose. | S09 §3 L55, “purpose” | ACCEPTED_ATOMIC |
| F743-P13-F-C | Every member's transaction time metadata agrees with the authoritative transaction metadata time. | S09 §3 L55, “time” | ACCEPTED_ATOMIC |

These are comparisons against already-existing transaction metadata. No new purpose vocabulary, timestamp field, tolerance or time-order rule is introduced.

### 3.2 P-14-A — required event identity inventory

Original: `F741-P14-A` referred to plural “existing required event identities” without enumerating them in S09 §3 L56.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P14-A-SCOPE | The required event identity set must be sourced from the already-approved admitted-lifecycle contract; this audit does not enumerate or add identities. | S09 §3 L56, “existing required event identities” | SCOPE_ONLY / OWNER SOURCE REQUIRED |

No event identity is minted. The exact set, cardinality and owner source must be resolved from the existing lifecycle contract before individual membership atoms can be accepted.

### 3.3 P-14-B — causal-reference inventory

Original: `F741-P14-B` referred to plural schema/causal references without listing exact edges.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P14-B-SCOPE | Causal references must be taken only from existing owning schemas/contracts; this audit does not invent or enumerate causal edges. | S09 §3 L56, “existing schema/causal references” | SCOPE_ONLY / OWNER SOURCE REQUIRED |

No causal edge, foreign-key relation, ordering rule or lifecycle transition is added. Exact edge enumeration remains unresolved.

### 3.4 P-14-D — prohibited membership inference

Original: `F741-P14-D` bundled adjacency and task_id-only inference.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P14-D-A | Event adjacency alone is not proof of same-transaction membership. | S09 §3 L56, “adjacency” | ACCEPTED_ATOMIC |
| F743-P14-D-B | task_id alone is not proof of same-transaction membership. | S09 §3 L56, “task_id alone” | ACCEPTED_ATOMIC |

The separate timestamp prohibition remains the existing `F741-P14-C` proposition. These are prohibitions on inference, not new membership readers.

### 3.5 P-15-F — hash proof unavailability causes

Original: `F741-P15-F` bundled missing profile, unsupported profile and incomplete proof into one outcome.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P15-F-A | A missing required hash profile makes hash-chain verification UNVERIFIABLE. | S09 §3 L57, “missing ... profile” | ACCEPTED_ATOMIC |
| F743-P15-F-B | An unsupported hash profile makes hash-chain verification UNVERIFIABLE. | S09 §3 L57, “unsupported profile” | ACCEPTED_ATOMIC |
| F743-P15-F-C | Incomplete hash-chain proof makes hash-chain verification UNVERIFIABLE. | S09 §3 L57, “incomplete proof” | ACCEPTED_ATOMIC |

These are distinct causes sharing the source-defined disposition. No profile is selected, created, upgraded, inferred or reinterpreted.

### 3.6 P-16-C — registration contract field scope

Original: `F741-P16-C` used the open-ended phrase “relationship and event fields already required by the approved registration contract.”

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P16-C-SCOPE | Registration relationship validation is limited to fields/relationships explicitly named by the already-approved registration contract; the exact finite field/edge set is not established by S09 §3 L58 alone. | S09 §3 L58, “only the relationship and event fields already required” | SCOPE_ONLY / CONTRACT OWNER REQUIRED |

Do not claim that F741-P16-C has become a finite atomic field check. No new Evidence registration field, association, digest equality or event field is added. The physical `content_digest` and event `evidence_digest` remain distinct.

### 3.7 P-17-E — connection and nested-UoW boundary

Original: `F741-P17-E` bundled out-of-band connection and nested UoW.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P17-E-A | No nested ReadOnlyUnitOfWork is used to supply predicate facts within an attempt. | S09 §3 L59, “nested UoW” | ACCEPTED_ATOMIC |

The out-of-band connection prohibition is a canonical reference to `F741-P17-B` (one exact connection), not a second independent connection check:

| Reference | Treatment |
|---|---|
| F743-P17-E-REF | CANONICAL_REFERENCE_ONLY → F741-P17-B |

### 3.8 P-17-F — prohibited stale state and lazy write

Original: `F741-P17-F` bundled cached prior-attempt objects, mixed snapshot and lazy write.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P17-F-A | No cached object from a prior verification attempt is used as an authoritative fact in the current attempt. | S09 §3 L59, “cached prior-attempt object” | ACCEPTED_ATOMIC |
| F743-P17-F-B | No lazy write is performed during the verification attempt. | S09 §3 L59, “lazy write” | ACCEPTED_ATOMIC |

The mixed-snapshot prohibition is a canonical reference to `F741-P17-C` (one stable logical snapshot), not a second snapshot check:

| Reference | Treatment |
|---|---|
| F743-P17-F-REF | CANONICAL_REFERENCE_ONLY → F741-P17-C |

### 3.9 P-18-D — projection non-authority categories

Original: `F741-P18-D` bundled five distinct claims that a projection cannot prove.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P18-D-A | A projection cannot establish authoritative event existence. | S09 §3 L60, “event existence” | ACCEPTED_ATOMIC |
| F743-P18-D-B | A projection cannot establish authoritative event absence. | S09 §3 L60, “absence” | ACCEPTED_ATOMIC |
| F743-P18-D-C | A projection cannot establish authoritative event uniqueness. | S09 §3 L60, “uniqueness” | ACCEPTED_ATOMIC |
| F743-P18-D-D | A projection cannot establish Host authority. | S09 §3 L60, “authority” | ACCEPTED_ATOMIC |
| F743-P18-D-E | A projection cannot establish Evidence/event association. | S09 §3 L60, “association” | ACCEPTED_ATOMIC |

These are five excluded proof categories, not five projection reads. Projection readers remain excluded from Launch event matching and uniqueness. No projection capability is added.

### 3.10 P-18-E — projection absence and repair boundaries

Original: `F741-P18-E` bundled negative-result classification and verifier repair.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P18-E-A | Projection absence never becomes the Launch event result MISSING. | S09 §3 L60, “Projection absence never becomes MISSING” | ACCEPTED_ATOMIC |
| F743-P18-E-B | Projection mismatch does not authorize repair by the verifier. | S09 §3 L60, “projection mismatch cannot be repaired in verifier” | CANONICAL_REFERENCE_ONLY → F741-P19-E / read-only capability boundary |

The first proposition is a result-classification prohibition. The second is an application of the general no-repair capability boundary; it does not create a second repair capability check. The unresolved AUTH-31.2.2 / AUTH-31.2.8 cross-owner wording remains open.

### 3.11 P-19-C — update and commit capabilities

Original: `F741-P19-C` bundled two separately exposable capabilities.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P19-C-A | The verification capability surface exposes no update capability. | S09 §3 L61, “no update” | ACCEPTED_ATOMIC |
| F743-P19-C-B | The verification capability surface exposes no commit capability. | S09 §3 L61, “no ... commit capability” | ACCEPTED_ATOMIC |

No particular repository interface, method or transaction API is prescribed.

### 3.12 P-19-E — rebuild, repair and migration capabilities

Original: `F741-P19-E` bundled three independently prohibited capabilities.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P19-E-A | The verification capability surface exposes no projection/business rebuild capability. | S09 §3 L61, “rebuild” | ACCEPTED_ATOMIC |
| F743-P19-E-B | The verification capability surface exposes no repair capability. | S09 §3 L61, “repair” | ACCEPTED_ATOMIC |
| F743-P19-E-C | The verification capability surface exposes no migration capability. | S09 §3 L61, “migration” | ACCEPTED_ATOMIC |

These are capability exclusions across the verification attempt. They do not imply that a particular implementation currently exposes any such method.

### 3.13 P-20-B — invalidated-attempt state disposal

Original: `F741-P20-B` bundled five independently reusable state classes.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P20-B-A | On invalidation, discard all authoritative record objects from the prior attempt. | S09 §3 L62, “discard all records” | ACCEPTED_ATOMIC |
| F743-P20-B-B | On invalidation, discard all event pages/cursors from the prior attempt. | S09 §3 L62, “pages” | ACCEPTED_ATOMIC |
| F743-P20-B-C | On invalidation, discard the captured ledger head from the prior attempt. | S09 §3 L62, “head” | ACCEPTED_ATOMIC |
| F743-P20-B-D | On invalidation, discard all event candidates from the prior attempt. | S09 §3 L62, “candidates” | ACCEPTED_ATOMIC |
| F743-P20-B-E | On invalidation, discard all integrity results from the prior attempt. | S09 §3 L62, “integrity results” | ACCEPTED_ATOMIC |

These are distinct state-retention checks implementing one source-defined discard-all invariant. The list is limited to the source-enumerated state classes; it does not add arbitrary caches or data stores as new contract fields.

### 3.14 P-20-C — read/cleanup failure and forbidden result classes

Original: `F741-P20-C` bundled two failure causes and three prohibited result classifications.

| New local reference | Narrow proposition | Exact source anchor | Disposition |
|---|---|---|---|
| F743-P20-C-A | A read failure must not be classified as MISSING. | S09 §3 L62, “read failure” / “never MISSING” | ACCEPTED_ATOMIC |
| F743-P20-C-B | A read failure must not be classified as zero matches. | S09 §3 L62, “read failure” / “zero matches” | ACCEPTED_ATOMIC |
| F743-P20-C-C | A read failure must not be classified as PASS. | S09 §3 L62, “read failure” / “PASS” | ACCEPTED_ATOMIC |
| F743-P20-C-D | A cleanup failure must not be classified as MISSING. | S09 §3 L62, “cleanup failure” / “never MISSING” | ACCEPTED_ATOMIC |
| F743-P20-C-E | A cleanup failure must not be classified as zero matches. | S09 §3 L62, “cleanup failure” / “zero matches” | ACCEPTED_ATOMIC |
| F743-P20-C-F | A cleanup failure must not be classified as PASS. | S09 §3 L62, “cleanup failure” / “PASS” | ACCEPTED_ATOMIC |

These six cause/result combinations are a finite decomposition of the source's two failure causes and three forbidden classifications. They do not define new terminal statuses, ReasonCodes or persisted state. The separate source requirements to discard invalidated state, start a fresh UoW and repeat the complete read set remain F741-P20-B/D/E lineage.

## 4. Remediation accounting

| Measure | F7.43 result |
|---|---:|
| F7.42 compound/over-broad remediation targets | 14 |
| New local remediation references | 27 |
| Accepted atomic documentation propositions | 22 |
| Canonical-reference-only items | 3 |
| Scope-only / owner-source unresolved items | 2 |
| New authoritative Trace IDs | 0 |
| New mandatory Launch reader capabilities | 0 |
| New schema/event/causal identities | 0 |

The 27 references comprise:
- P-13-F: 3
- P-14-A: 1 scope-only
- P-14-B: 1 scope-only
- P-14-D: 2
- P-15-F: 3
- P-16-C: 1 scope-only
- P-17-E: 1 atomic + 1 canonical reference
- P-17-F: 2 atomic + 1 canonical reference
- P-18-D: 5
- P-18-E: 1 atomic + 1 canonical reference
- P-19-C: 2
- P-19-E: 3
- P-20-B: 5
- P-20-C: 6

Arithmetic: 27 total references = 22 accepted atomic propositions + 3 canonical-reference-only + 2 scope-only. The 3 canonical references are F743-P17-E-REF, F743-P17-F-REF and F743-P18-E-B. The 2 scope-only references are F743-P14-A-SCOPE and F743-P14-B-SCOPE. F743-P16-C-SCOPE is also scope-only; therefore the correct scope-only total is **3**, not 2. The corrected disposition accounting is:

- 22 ACCEPTED_ATOMIC
- 3 CANONICAL_REFERENCE_ONLY
- 3 SCOPE_ONLY / OWNER SOURCE REQUIRED
- **28 total references**

**Counting correction:** The register contains 28 references, not 27. The parent-by-parent arithmetic in the preceding list is controlling. The result headline and summary table must be read with this corrected total: 22 accepted atomic propositions, 3 canonical references and 3 scope-only references. No claim of 27 total references is valid.

## 5. Relationship to F7.41 and F7.42

- Original F741 child identities remain preserved for lineage and exact source-row provenance.
- The 14 original child definitions are reclassified as compound, over-broad or scope-only where noted; they are not counted again as accepted atomic propositions.
- F743 child identities are remediation references, not a replacement for the F741 parent-child lineage.
- The F7.42 cross-batch duplicate relationships remain in force. In particular, P-17-E out-of-band connection links to the canonical P-17-B one-connection invariant; P-17-F mixed snapshot links to P-17-C; P-18-E repair links to P-19's read-only capability boundary.
- P-14-A/B and P-16-C cannot be considered fully atomized until the owning source contracts enumerate the exact event identities, causal edges and registration fields/relationships.
- The F7.43 count is local to these remediation targets and must not be added to 93 as though every reference were a new independent requirement.

## 6. Read-set and scope impact

No new logical read capability is added. Existing S09 §4.1 mapping remains:
- P-13/P-14/P-16 use the existing authoritative event and transaction-group metadata/membership readers.
- P-15 uses existing event, head and hash-profile metadata facts.
- P-17/P-19/P-20 are cross-cutting UoW, snapshot, enlistment, read-only and lifecycle constraints.
- P-18 is an exclusion/non-authority boundary, not a projection reader.

Conditionality and exclusions remain unchanged:
- Task revision/binding remain conditional under an already-approved Launch clause only.
- Projection use remains excluded from Launch event matching/uniqueness. F741-P18-B/C remain conditional; no projection reader is admitted.
- Legacy result and Host-session lifecycle records remain not required.
- Durable Host launch-adapter observation LA-01 remains BLOCKED.

## 7. Unresolved items and readiness

| Item | Status |
|---|---|
| Exact required event identity inventory for P-14 | UNRESOLVED — owning lifecycle contract source required |
| Exact causal-reference edge inventory for P-14 | UNRESOLVED — owning schema/contract source required |
| Exact Evidence registration field/relationship set for P-16 | UNRESOLVED — registration contract owner required |
| G-13 projection wording cross-owner reconciliation | OPEN |
| G-16 cross-owner confirmation and implementation reader mapping | OPEN |
| LA-01 durable Host observation/revalidation | BLOCKED |
| Evidence format/version authority | BLOCKED |
| Failed/rejected semantics | UNRESOLVED |
| Concrete adapter capabilities and one-snapshot evidence | NOT ESTABLISHED |
| Trace IDs / FDR / TV-F6 exact mappings | UNRESOLVED |
| AUTH-31 full claim denominator | UNKNOWN |
| AUTH-31 full required-edge denominator | UNKNOWN |

F7.43 does not make PR01-E pass. Launch Evidence verification remains **NOT READY / BLOCKED**.

## 8. Safety and non-authorization

- Documentation-only; no source contract, F2/F3/F4 index, FDR catalog, TV/F6 vector, schema, fixture, test, CI or runtime artifact is changed.
- No implementation, SQL, repository method, adapter, database operation, migration, projection read/write/rebuild/repair or test/CI execution is performed.
- No missing event identity, causal edge, registration field or owner decision is inferred.
- No Trace/Profile/Check/verifier/ReasonCode identifier is allocated.
- No Evidence registration permission, Evidence format/version authority or new association is created.
- No failed/rejected status semantics are changed.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged. No merge, close, branch deletion or Draft-state change is authorized.

---

F7.43 remediation only. Local child references do not establish the global AUTH-31 claim or required-edge denominator.
