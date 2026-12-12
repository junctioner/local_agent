# PR01-F.7.31 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Baseline: PR01-F.7.30, Blob SHA `c4c2c67e211b0aa6ef915815a98f88748ae950b7`
- Source baseline: AUTH-31.2 S00, Blob SHA `c814f62999ffa54543e7482d29720d357b9b2afb`
- Scope: first deterministic verification tranche, parent groups F723-LA-011 and F723-LA-015
- Change class: documentation-only source-anchor reassignment and atomicity audit
- Result: **PARTIAL — EXACT SOURCE ANCHORS VERIFIED FOR 55 PROPOSED ATOMS; ATOMIC ACCEPTANCE LIMITED TO BOUNDED SUBSET; DIRECT TRACE EDGES UNRESOLVED**

## 1. Scope and method

F7.30 proposed child-of-child atoms under the existing F728 children. F7.31 does not treat the proposal list as accepted by default. This tranche independently reviews the first two parent groups in deterministic order:

- F723-LA-011: writer atomicity and read-side proof;
- F723-LA-015: Launch predicate and fail-closed dispositions.

The exact S00 source revision was fetched again from the target branch. Its Blob SHA matches the F7.28/F7.30 pin. All line references below are one-based source line numbers from that exact blob. Each atom is mapped to the narrowest supporting bullet or sentence available. Where a source line itself enumerates several independently assessable conditions, the atom rows point to the same line but identify a single subclause; this is recorded as a shared-line anchor, not as separate source text.

Atomic acceptance is not the same as evidence satisfaction. A proposition may be accepted as an atomic requirement while its owner proof, implementation, Trace ID, FDR edge or TV/F6 subcase remains unresolved.

## 2. Re-fetched source and baseline integrity

| Artifact | Blob SHA | Lines | Result |
|---|---|---:|---|
| AUTH-31.2 S00 Launch start-failure contract | `c814f62999ffa54543e7482d29720d357b9b2afb` | 467 | MATCH |
| F7.30 remediation register | `c4c2c67e211b0aa6ef915815a98f88748ae950b7` | 364 | MATCH |
| F7.29 independent audit | `323669456737059a4f5bd4756d877ef5fab1519e` | 360 | MATCH |
| F7.28 child baseline | `f57920191b4de36fee9accb42ab8c02b82c60d8b` | 323 | MATCH |

The source line contexts re-fetched and inspected were S00 L194-L221 and L293-L334. No source document was modified.

## 3. Atomicity and anchor decision vocabulary

- **ACCEPTED_ATOMIC**: one independently assessable proposition with a direct, exact source anchor and a distinct acceptance condition.
- **ATOMICITY_REVIEW_REQUIRED**: candidate remains compound, duplicates another atom, or has no independently meaningful acceptance condition.
- **ANCHOR_RECHECK_REQUIRED**: exact supporting text is not established at the required granularity.
- **PARENT_SUMMARY_ONLY**: retained for navigation; not counted as an additional leaf obligation.
- **UNRESOLVED_EDGE**: exact Trace/FDR/TV-F6 mapping not established.
- **BLOCKED_OWNER_EVIDENCE**: requirement is clear but the required owner/adapter evidence is absent.

A shared source line is acceptable only where its subclauses can be independently assessed. A source line that merely repeats a parent heading or summary cannot be used as the child atom's sole normative anchor.

## 4. F723-LA-011 — writer atomicity and read-side proof

### 4.1 F728-LA011-02 — writer transaction facts

S00 §5.1 L196-L203 contains the enumerated writer baseline. The proposed atoms are independently distinguishable as follows:

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA011-02-01 | S00 §5.1 L197 | A write UoW uses a single SQLite connection and transaction. | ACCEPTED_ATOMIC |
| F730-LA011-02-02 | S00 §5.1 L198 | audit_events is append-only. | ACCEPTED_ATOMIC |
| F730-LA011-02-03 | S00 §5.1 L198 | audit_transactions is immutable. | ACCEPTED_ATOMIC |
| F730-LA011-02-04 | S00 §5.1 L199 | Transaction identity is represented by transaction_id. | ACCEPTED_ATOMIC |
| F730-LA011-02-05 | S00 §5.1 L199 | Event ordinal is represented by transaction_ordinal. | ACCEPTED_ATOMIC |
| F730-LA011-02-06 | S00 §5.1 L199 | Transaction-group metadata is defined. | ACCEPTED_ATOMIC |
| F730-LA011-02-07 | S00 §5.1 L200 | transaction_purpose uses the fixed enum, including execution_lifecycle. | ACCEPTED_ATOMIC |
| F730-LA011-02-08 | S00 §5.1 L201 | Transaction row/event group count, ordinal and sequence consistency are required. | ATOMICITY_REVIEW_REQUIRED |
| F730-LA011-02-09 | S00 §5.1 L202 | Projection updates occur within the same UoW. | ACCEPTED_ATOMIC |
| F730-LA011-02-10 | S00 §5.1 L203 | Commit success is the only visibility point for the complete group. | ACCEPTED_ATOMIC |

F730-LA011-02-08 remains under review because L201 names three consistency dimensions in one aggregate invariant. They may be split only if each has a separately stated normative rule elsewhere; this tranche does not invent such rules.

### 4.2 F728-LA011-04 — declared read ports and Evidence schema boundary

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA011-04-01 | S00 §5.2 L209 | Declared Repository ports do not include a transaction lookup/read contract. | ACCEPTED_ATOMIC |
| F730-LA011-04-02 | S00 §5.2 L209 | AuditEventRepository exposes only read_after. | ACCEPTED_ATOMIC |
| F730-LA011-04-03 | S00 §5.2 L211 | Evidence base row has no transaction_id column. | ACCEPTED_ATOMIC |
| F730-LA011-04-04 | S00 §5.2 L211 | Evidence base row has no registered_event_id column. | ACCEPTED_ATOMIC |
| F730-LA011-04-05 | S00 §5.2 L211 | No new transaction_id field may be added to the Evidence manifest or row by this packet. | ACCEPTED_ATOMIC |

### 4.3 F728-LA011-05 — independent read-side proof gap

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA011-05-01 | S00 §5.2 L216 | A read contract has not specified independent proof of the transaction row. | ACCEPTED_ATOMIC |
| F730-LA011-05-02 | S00 §5.2 L216 | A read contract has not specified independent proof of expected event count. | ACCEPTED_ATOMIC |
| F730-LA011-05-03 | S00 §5.2 L216 | A read contract has not specified exact event-membership proof. | ACCEPTED_ATOMIC |
| F730-LA011-05-04 | S00 §5.2 L216 | A read contract has not specified Evidence-row proof. | ACCEPTED_ATOMIC |
| F730-LA011-05-05 | S00 §5.2 L216 | A read contract has not specified projection proof. | ACCEPTED_ATOMIC |
| F730-LA011-05-06 | S00 §5.2 L217 | Matching timestamps are not a substitute for transaction proof. | ACCEPTED_ATOMIC |
| F730-LA011-05-07 | S00 §5.2 L217 | Separately observed rows are not a substitute for transaction proof. | ACCEPTED_ATOMIC |

### 4.4 F728-LA011-07 — TX-02 failure disposition gate

S00 §5.2 L221 contains one open gate enumerating distinct failure conditions. Each condition is independently classifiable, but the common owner gate is not evidence that any disposition has been implemented.

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA011-07-01 | S00 §5.2 L221, clause 1 | Missing transaction row/metadata requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-02 | S00 §5.2 L221, clause 2 | Incomplete transaction row/metadata requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-03 | S00 §5.2 L221, clause 3 | Event-group count/ordinal mismatch requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-04 | S00 §5.2 L221, clause 4 | Absent expected event requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-05 | S00 §5.2 L221, clause 5 | Projection mismatch requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-06 | S00 §5.2 L221, clause 6 | Database unavailable requires deterministic handling. | ACCEPTED_ATOMIC |
| F730-LA011-07-07 | S00 §5.2 L221, clause 7 | Uncertain/corrupt ledger requires deterministic handling. | ACCEPTED_ATOMIC |

### 4.5 F728-LA011 leaf candidates

| Existing child | Anchor | Finding |
|---|---|---|
| F728-LA011-01 | S00 §5.1 L194 | Same-UoW commit requirement is one bounded transaction-membership obligation; ACCEPTED_ATOMIC as parent leaf. |
| F728-LA011-03 | S00 §5.1 L205 | Writer-side guarantee does not create a read-side verifier contract; ACCEPTED_ATOMIC as a design-boundary proposition. |
| F728-LA011-06 | S00 §5.2 L219 | TX-01 is an open owner/read-contract gate with several required facts and a no-manifest-field constraint; retain as PARENT_SUMMARY_ONLY, do not count as another leaf beside its independently listed proof requirements and prohibition. |

**F723-LA-011 result:** 28 accepted F730 atoms plus two accepted bounded F728 leaf propositions (30 accepted propositions total); one compound consistency atom remains under review, and one parent gate remains summary-only. The 27 count is a local decomposition result, not a complete AUTH-31 denominator.

## 5. F723-LA-015 — Launch predicate and fail-closed dispositions

### 5.1 F728-LA015-02 — unique event and Evidence resolution

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-02-01 | S00 §8.1 L298 | The exact Host-authored execution.start_failed@1 event must resolve uniquely. | ACCEPTED_ATOMIC |
| F730-LA015-02-02 | S00 §8.1 L299 | The event payload evidence_id must resolve to exactly one immutable Host Evidence record. | ACCEPTED_ATOMIC |

### 5.2 F728-LA015-03 — Evidence record properties

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-03-01 | S00 §8.1 L299 | The resolved Evidence record is immutable. | ACCEPTED_ATOMIC |
| F730-LA015-03-02 | S00 §8.1 L300 | Evidence type is launch. | ACCEPTED_ATOMIC |
| F730-LA015-03-03 | S00 §8.1 L300 | Evidence source type is native_host. | ACCEPTED_ATOMIC |
| F730-LA015-03-04 | S00 §8.1 L301 | The Evidence record has task_id. | ACCEPTED_ATOMIC |
| F730-LA015-03-05 | S00 §8.1 L301 | The Evidence record has execution_attempt_id. | ACCEPTED_ATOMIC |

### 5.3 F728-LA015-04 — Attempt and event association

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-04-01 | S00 §8.1 L302 | The exact Attempt record resolves. | ACCEPTED_ATOMIC |
| F730-LA015-04-02 | S00 §8.1 L302 | Attempt.task_id equals Evidence.task_id. | ACCEPTED_ATOMIC |
| F730-LA015-04-03 | S00 §8.1 L303 | Event task_id agrees with the Evidence task association. | ACCEPTED_ATOMIC |
| F730-LA015-04-04 | S00 §8.1 L303 | Event execution_attempt_id agrees with the Evidence attempt association. | ACCEPTED_ATOMIC |

### 5.4 F728-LA015-05 — trigger and lookup inputs

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-05-01 | S00 §8.1 L304 | The event satisfies the owning process-creation-failure semantics. | ACCEPTED_ATOMIC |
| F730-LA015-05-02 | S00 §8.1 L305 | Every required lookup input is authoritative. | ACCEPTED_ATOMIC |
| F730-LA015-05-03 | S00 §8.1 L305 | Every required lookup input is unique. | ACCEPTED_ATOMIC |
| F730-LA015-05-04 | S00 §8.1 L305 | Every required lookup input is available. | ACCEPTED_ATOMIC |
| F730-LA015-05-05 | S00 §8.1 L305 | Every required lookup input is version-compatible. | ACCEPTED_ATOMIC |
| F730-LA015-05-06 | S00 §8.1 L306 | Any selected transaction predicate must be supported by an approved read contract and pass. | ACCEPTED_ATOMIC |
| F730-LA015-05-07 | S00 §8.1 L306 | Any selected projection predicate must be supported by an approved read contract and pass. | ACCEPTED_ATOMIC |

### 5.5 F728-LA015-09 — status vocabulary distinction

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-09-01 | S00 §8.2 L316 | Persisted rejected and semantic failed are not silently normalized. | ACCEPTED_ATOMIC |
| F730-LA015-09-02 | S00 §8.2 L318 | VS-01 must be resolved before status-writer/verifier implementation. | ACCEPTED_ATOMIC |

### 5.6 F728-LA015-10 — distinct missing/ambiguous conditions

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-10-01 | S00 §8.3 L323 | No matching Host event does not establish the admitted special case. | ACCEPTED_ATOMIC |
| F730-LA015-10-02 | S00 §8.3 L323 | Event absence alone is not a definitive Evidence failure. | ACCEPTED_ATOMIC |
| F730-LA015-10-03 | S00 §8.3 L324 | Missing Evidence record is not a pass. | ACCEPTED_ATOMIC |
| F730-LA015-10-04 | S00 §8.3 L324 | Unavailable Evidence record is not a pass. | ACCEPTED_ATOMIC |
| F730-LA015-10-05 | S00 §8.3 L325 | Missing Attempt is not a pass. | ACCEPTED_ATOMIC |
| F730-LA015-10-06 | S00 §8.3 L325 | Unavailable Attempt is not a pass. | ACCEPTED_ATOMIC |
| F730-LA015-10-07 | S00 §8.3 L326 | Attempt belonging to another task is a forbidden association. | ACCEPTED_ATOMIC |
| F730-LA015-10-08 | S00 §8.3 L327 | Ambiguous event resolution permits no latest/first/closest selection. | ACCEPTED_ATOMIC |

### 5.7 F728-LA015-11 — uncertain, unsupported, corrupt and untrusted inputs

| F730 atom | Exact anchor | Atomic proposition | Decision |
|---|---|---|---|
| F730-LA015-11-01 | S00 §8.3 L328 | Uncertain process-creation outcome must not synthesize execution.start_failed. | ACCEPTED_ATOMIC |
| F730-LA015-11-02 | S00 §8.3 L328 | Uncertain process-creation outcome remains UNKNOWN/RECOVERY_REQUIRED. | ACCEPTED_ATOMIC |
| F730-LA015-11-03 | S00 §8.3 L329 | Unsupported event version remains unverified. | ACCEPTED_ATOMIC |
| F730-LA015-11-04 | S00 §8.3 L329 | Unsupported record version remains unverified. | ACCEPTED_ATOMIC |
| F730-LA015-11-05 | S00 §8.3 L329 | Unsupported profile version remains unverified. | ACCEPTED_ATOMIC |
| F730-LA015-11-06 | S00 §8.3 L330 | Corrupt event/transaction ledger cannot claim verified. | ACCEPTED_ATOMIC |
| F730-LA015-11-07 | S00 §8.3 L330 | Incomplete event/transaction ledger cannot claim verified. | ACCEPTED_ATOMIC |
| F730-LA015-11-08 | S00 §8.3 L331 | Caller-only claim cannot pass. | ACCEPTED_ATOMIC |
| F730-LA015-11-09 | S00 §8.3 L331 | Extension-only claim cannot pass. | ACCEPTED_ATOMIC |
| F730-LA015-11-10 | S00 §8.3 L331 | DOM-only claim cannot pass. | ACCEPTED_ATOMIC |
| F730-LA015-11-11 | S00 §8.3 L331 | Executor-only claim cannot pass. | ACCEPTED_ATOMIC |
| F730-LA015-11-12 | S00 §8.3 L331 | Imported-claim-only evidence cannot pass. | ACCEPTED_ATOMIC |
| F730-LA015-11-13 | S00 §8.3 L332 | source_type=native_host label alone is insufficient proof. | ACCEPTED_ATOMIC |

### 5.8 F728-LA015 leaf candidates

| Existing child | Anchor | Finding |
|---|---|---|
| F728-LA015-01 | S00 §8.1 L293-L296 | Semantic candidate heading and bounded proposition are parent-summary context; retain as PARENT_SUMMARY_ONLY, not an additional requirement atom. |
| F728-LA015-06 | S00 §8.1 L308 | Non-authorization boundary; ACCEPTED_ATOMIC. |
| F728-LA015-07 | S00 §8.2 L312 | Event outcome=verified does not set Evidence.verification_status=verified; ACCEPTED_ATOMIC. |
| F728-LA015-08 | S00 §8.2 L314 | Initial unverified status and per-type profile prerequisite are separate clauses; split into two leaf atoms if retained in the denominator. |
| F728-LA015-12 | S00 §8.3 L334 | No new conflict event, ReasonCode or status value; split the three prohibited additions if counted separately, otherwise retain as a bounded vocabulary-expansion prohibition. |

**F723-LA-015 result:** 41 accepted F730 atoms plus two accepted bounded F728 leaf propositions (43 accepted propositions total), plus one parent summary, one child requiring split/denominator treatment, and one bounded multi-prohibition row. The 42 count is a local reviewed subset, not a complete AUTH-31 denominator.

## 6. Count reconciliation and duplicate controls

The two groups contain the following reviewed results:

| Parent group | Accepted F730 atoms | Review/summary items |
|---|---:|---|
| F723-LA-011 | 28 F730 + 2 leaf | 1 compound consistency atom; 1 summary-only gate |
| F723-LA-015 | 41 F730 + 2 leaf | 1 parent summary; 1 child requiring split/denominator treatment; 1 bounded multi-prohibition row |
| **Total** | **69 F730 + 4 leaf = 73** | **5** |

The 69 accepted F730 atoms are the rows explicitly marked ACCEPTED_ATOMIC in §§4-5. Four additional existing F728 leaf propositions (two in each parent group) are accepted without artificial F730 child IDs. The local accepted proposition total is therefore 73. Parent summaries and unresolved compound rows are excluded; existing F728 parent/child rows are not counted again.

## 7. Direct-edge and evidence disposition

For all 69 ACCEPTED_ATOMIC rows:
- direct per-atom Trace ID: **UNRESOLVED / NONE ESTABLISHED**;
- exact FDR rule edge: **UNRESOLVED** unless a controlling source explicitly names the atom-level mapping;
- exact TV/F6 vector subcase: **UNRESOLVED**; no broad family mapping is promoted;
- owner/adapter implementation evidence: **NOT ESTABLISHED** by this documentation audit;
- test/CI execution evidence: **NOT COLLECTED / NOT AUTHORIZED**;
- Profile/Check/verifier/ReasonCode allocation: **NOT AUTHORIZED**.

The S00 normative statements and design constraints are source-anchored. That does not mean the production Host adapter, read-side ports, transaction reader, Evidence linkage or verifier satisfy them.

## 8. Preserved authority and safety boundaries

- PR01-E Evidence verification exit remains **NOT PASSED**.
- Launch remains the sole narrow admitted source/event/association case; Launch verification remains **NOT READY / BLOCKED** and LA-01 remains BLOCKED.
- Request and Policy remain NOT ADMITTED / BLOCKED.
- No Authorization, Runtime, Result, Mock or Import positive admission is created.
- No Evidence record version, compatibility decoder, Profile, Check, verifier or ReasonCode identifier is allocated.
- No source matrix, association matrix, index, schema, FDR, vector, fixture, test, CI or runtime artifact is modified.
- No owner evidence, durable Host observation, adapter conformance, read-side capability or executable proof is claimed.
- No process creation/enumeration, production credential, filesystem/network action, Executor activation or production side effect is authorized.
- All Executors remain disabled; `execution_enabled=false` remains unchanged.
- PR #102 remains Open / Draft / Unmerged.

## 9. F7.31 result and next stage

**F7.31 result: PARTIAL — 73 ATOMIC PROPOSITIONS ACCEPTED AT DOCUMENTATION LEVEL (69 F730 + 4 EXISTING LEAF PROPOSITIONS); IMPLEMENTATION/EVIDENCE/TRACE EDGES REMAIN UNRESOLVED.**

Completed:
1. Re-fetched S00 and verified the exact pinned Blob SHA and source line count.
2. Reassigned exact sentence/bullet anchors for the first two parent groups.
3. Reviewed 70 proposed F730 atoms across F723-LA-011 and F723-LA-015; 69 are accepted at F730 level, with four additional accepted bounded F728 leaf propositions. 
4. Identified compound or summary-only cases rather than forcing acceptance.
5. Kept direct Trace/FDR/TV-F6 mappings and owner/adapter evidence unresolved.

Not completed:
1. F730 atom-level source-anchor review for F723-LA-026 through F723-LA-045.
2. Reconciliation of all leaf candidates and summary-only rows into a globally non-duplicated denominator.
3. Complete AUTH-31 source/claim and required-edge denominator; both remain **UNKNOWN**.
4. Exact FDR and TV/F6 subcase mapping.
5. Owner evidence acquisition and adapter conformance.

Recommended next stage: **PR01-F.7.32 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-026**. Continue in deterministic parent order, one source group at a time.

---

Documentation-only audit. No implementation, admission, allocation, test/CI execution, Executor activation, readiness promotion, production side effect, PR merge or Draft-state change is authorized.
