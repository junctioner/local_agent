# PR01-F.7.32 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-026

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent register: PR01-F.7.30
- Prior method/acceptance baseline: PR01-F.7.31
- Source: AUTH-31.2.2 — Launch Evidence Read-Side Contract Specification (S02)
- Scope: F723-LA-026 only; Host session treatment, Evidence record/version compatibility, status vocabulary, Host launch-adapter observation and non-authorization boundaries
- Change class: documentation-only source-anchor and atomicity audit
- Result: **PARTIAL — 30 OF 42 PROPOSED F730 ATOMS ACCEPTED AT DOCUMENTATION LEVEL; 12 REQUIRE REMEDIATION OR DENOMINATOR TREATMENT**

## 1. Determination

F7.32 re-fetched S02 from the PR #102 branch and reviewed all 42 F730 child-of-child candidates assigned to F723-LA-026. Each candidate was assessed for direct source support, bounded proposition, independent acceptance condition, duplication, and parent/child counting.

Results:

| Disposition | Count |
|---|---:|
| Accepted atomic F730 propositions | 30 |
| Not accepted: duplicate, compound, summary/gate, or further split required | 12 |
| **Total proposed F730 candidates reviewed** | **42** |

These are local documentation-level results for F723-LA-026. They are not a complete AUTH-31 claim denominator, a Trace-ID allocation, an implementation finding, or evidence that any Host capability exists.

## 2. Source revision and line verification

S02 was re-fetched from:

`docs/PR01-E-AUTH-31-2-2-LAUNCH-EVIDENCE-READ-SIDE-CONTRACT-SPECIFICATION.md`

- Blob SHA: `4741e1c449be60f135adb7998f785ed33e077c64`
- Source line count: 297
- F7.30 pinned Blob SHA: `4741e1c449be60f135adb7998f785ed33e077c64`
- Result: **SHA MATCH**

The relevant exact source intervals were inspected at S02 §3.4 L147-L153, §3.5 L157-L179, §3.6 L183-L203, and §3.7 L207-L228. Anchors below use the narrowest line that directly states the proposition. Where a line contains several independently testable clauses, the candidate is not accepted as atomic merely because one line supports it.

## 3. Atom-by-atom review

Status meanings:
- **ACCEPTED_ATOMIC** — one bounded proposition with a direct exact source anchor and one independently assessable condition.
- **NOT_ACCEPTED_DUPLICATE** — repeats a proposition already represented by a parent/leaf or sibling; do not count twice.
- **NOT_ACCEPTED_COMPOUND** — contains independently testable propositions and requires further decomposition.
- **PARENT_SUMMARY_ONLY** — describes a gate or bundle rather than a separate atomic requirement.

### 3.1 F728-LA026-02 — Host session treatment

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-02-01 | S02 §3.4 L148 | host_session_id is required in the execution.start_failed@1 event envelope. | NOT_ACCEPTED_DUPLICATE — same proposition is already represented by F728-LA026-01; retain one denominator entry only. |
| F730-LA026-02-02 | S02 §3.4 L149 | host_session_id is not added to the Evidence association or manifest. | ACCEPTED_ATOMIC |
| F730-LA026-02-03 | S02 §3.4 L150 | The narrow Launch predicate does not require a separate Host-session lifecycle lookup or active-session predicate. | ACCEPTED_ATOMIC |
| F730-LA026-02-04 | S02 §3.4 L151 | The decision does not imply a HostSessionRepository or session query API. | ACCEPTED_ATOMIC |

### 3.2 F728-LA026-04 — Version-domain separation and physical fields

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-04-01 | S02 §3.5 L157 | Event schema version and Evidence record/profile version are distinct version domains. | ACCEPTED_ATOMIC |
| F730-LA026-04-02 | S02 §3.5 L160 | execution.start_failed@1 remains the required owning event schema. | ACCEPTED_ATOMIC |
| F730-LA026-04-03 | S02 §3.5 L161 | evidence.registered@1 remains its existing event contract. | ACCEPTED_ATOMIC |
| F730-LA026-04-04 | S02 §3.5 L163 | The physical Evidence row has no schema_version field. | ACCEPTED_ATOMIC |
| F730-LA026-04-05 | S02 §3.5 L163 | The physical Evidence row has no record_version field. | ACCEPTED_ATOMIC |
| F730-LA026-04-06 | S02 §3.5 L163 | The physical Evidence row has no profile_id or check_id field. | NOT_ACCEPTED_COMPOUND — split profile_id absence and check_id absence into independently inspectable physical-schema facts. |
| F730-LA026-04-07 | S02 §3.5 L164 | This specification adds no field. | ACCEPTED_ATOMIC |

The no-field-addition proposition is a scope statement about this specification, not proof that a future implementation has no such fields.

### 3.3 F728-LA026-05 — Evidence format/version owner contract

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-05-01 | S02 §3.5 L167 | The Evidence record format must be identified without inferring it from an event version. | ACCEPTED_ATOMIC |
| F730-LA026-05-02 | S02 §3.5 L168 | The owning contract must identify which record formats a verifier can interpret. | ACCEPTED_ATOMIC |
| F730-LA026-05-03 | S02 §3.5 L169 | The owning contract must define compatibility between a record format and a separately approved profile/check version. | ACCEPTED_ATOMIC |
| F730-LA026-05-04 | S02 §3.5 L170 | The owning contract must define handling of unknown, unsupported, malformed, and partially interpretable historical records. | NOT_ACCEPTED_COMPOUND — four independently classifiable historical input conditions are bundled; split them or explicitly define a single shared disposition predicate before acceptance. |
| F730-LA026-05-05 | S02 §3.5 L171 | The owning contract must define verifier availability over the retention period. | ACCEPTED_ATOMIC |

### 3.4 F728-LA026-06 — Conservative historical behavior

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-06-01 | S02 §3.5 L174 | Unsupported or uninterpretable records remain unverified. | ACCEPTED_ATOMIC — one fail-closed disposition for the stated combined class; retain the class boundary in the atom wording. |
| F730-LA026-06-02 | S02 §3.5 L175 | A newer verifier must not reinterpret an old record under a format it does not explicitly support. | ACCEPTED_ATOMIC |
| F730-LA026-06-03 | S02 §3.5 L176 | Event schema @1 does not imply Evidence record version 1. | ACCEPTED_ATOMIC |
| F730-LA026-06-04 | S02 §3.5 L177 | Automatic migration, rewrite, and reclassification of immutable Evidence records are not authorized. | NOT_ACCEPTED_COMPOUND — split the three distinct prohibited operations or retain this row only as a parent prohibition summary, not an atomic denominator item. |

### 3.5 F728-LA026-07 — Failed/rejected and event/Evidence status distinctions

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-07-01 | S02 §3.6 L188-L189 | failed and rejected are distinct and must not be treated as aliases. | NOT_ACCEPTED_DUPLICATE — L188 and L189 express the two directions of one symmetric non-alias rule; retain one proposition, not two separately counted atoms. |
| F730-LA026-07-02 | S02 §3.6 L189 | rejected is not an alias for failed. | ACCEPTED_ATOMIC only if retained as the single normalized bidirectional non-alias proposition; do not also count -07-01. |
| F730-LA026-07-03 | S02 §3.6 L190 | event outcome=verified is not Evidence verification_status=verified. | ACCEPTED_ATOMIC |
| F730-LA026-07-04 | S02 §3.6 L191 | A process-start failure does not itself mean Evidence verification failed. | ACCEPTED_ATOMIC |

For counting, the symmetric failed/rejected distinction contributes exactly one proposition. The table therefore contains three accepted propositions in this group, not four.

### 3.6 F728-LA026-08 — Status mapping and transition authority

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-08-01 | S02 §3.6 L194 | The owning decision must define the semantic meaning of each status. | ACCEPTED_ATOMIC |
| F730-LA026-08-02 | S02 §3.6 L195 | The owning decision must define the exact mapping, if any, between domain status and persisted projection value. | ACCEPTED_ATOMIC |
| F730-LA026-08-03 | S02 §3.6 L196 | The owning decision must identify which actor/use case may transition status. | ACCEPTED_ATOMIC |
| F730-LA026-08-04 | S02 §3.6 L197 | The owning decision must define allowed transitions and their authoritative predicates. | ACCEPTED_ATOMIC |
| F730-LA026-08-05 | S02 §3.6 L198 | The owning decision must define handling for unavailable/ambiguous evidence and unsupported versions. | NOT_ACCEPTED_COMPOUND — unavailable evidence, ambiguous evidence, and unsupported versions require separate disposition checks. |
| F730-LA026-08-06 | S02 §3.6 L199 | The owning decision must define projection rebuild and historical compatibility behavior. | NOT_ACCEPTED_COMPOUND — projection rebuild and historical compatibility are distinct owner obligations. |

The initial-state rule at L201 is an additional source proposition. It is not silently folded into any of the six candidates; it must be represented once in the global leaf/denominator reconciliation.

### 3.7 F728-LA026-09 — Trigger and event payload

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-09-01 | S02 §3.7 L207 | The trigger requires explicit Host observation of process-creation API failure and establishment that the target process was not created. | ACCEPTED_ATOMIC — retain as one conjunctive trigger predicate; the two clauses jointly define the single trigger and are not independently substitutable. |
| F730-LA026-09-02 | S02 §3.7 L210-L213 | The event payload remains exactly evidence_id, reason_code, side_effect_status, and observed_at_utc. | NOT_ACCEPTED_COMPOUND — four separately inspectable payload-field preservation requirements are bundled; split by field if included in an atom denominator. |

### 3.8 F728-LA026-11 — Durable Host observation and later revalidation

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-11-01 | S02 §3.7 L218 | The owner contract must identify the Host-owned component that observes the process-creation API result. | ACCEPTED_ATOMIC |
| F730-LA026-11-02 | S02 §3.7 L219 | The owner contract must define the exact OS/API result treated as definitive failure. | ACCEPTED_ATOMIC |
| F730-LA026-11-03 | S02 §3.7 L220 | The owner contract must define how Host establishes that the target process was not created. | ACCEPTED_ATOMIC |
| F730-LA026-11-04 | S02 §3.7 L221 | The owner contract must distinguish uncertain outcomes. | ACCEPTED_ATOMIC |
| F730-LA026-11-05 | S02 §3.7 L221 | The owner contract must distinguish Host crash windows and permission-denied cases. | NOT_ACCEPTED_COMPOUND — crash-window handling and permission-denied handling are independently assessable; split them. |
| F730-LA026-11-06 | S02 §3.7 L222 | The owner contract must define the durable structured observation and its binding to event/Evidence identity. | NOT_ACCEPTED_COMPOUND — existence/identity of the durable observation and its binding relation are separate obligations. |
| F730-LA026-11-07 | S02 §3.7 L223 | The owner contract must define observation immutability, retention, and authoritative lookup semantics. | NOT_ACCEPTED_COMPOUND — three independent lifecycle/lookup obligations are bundled. |
| F730-LA026-11-08 | S02 §3.7 L224 | A later verifier must revalidate the observation without relying on caller/Extension/DOM/Executor claims. | ACCEPTED_ATOMIC |

The source requires a future owner contract; it does not establish that a durable observation mechanism currently exists.

### 3.9 F728-LA026-12 — Non-authorization and blocked gate

| F730 atom | Exact anchor | Proposition / acceptance condition | Result |
|---|---|---|---|
| F730-LA026-12-01 | S02 §3.7 L226 | The owner-contract requirement does not authorize a new observation table, event, payload field, log, process-output capture, byte store, or repository method. | NOT_ACCEPTED_COMPOUND — the sentence enumerates several distinct non-authorizations; preserve it as a parent prohibition summary or split each prohibited addition. |
| F730-LA026-12-02 | S02 §3.7 L228 | Independent durable revalidation remains blocked until the Host launch-adapter owner supplies and obtains approval for the observation/read contract. | PARENT_SUMMARY_ONLY — gate disposition, not an additional normative atom; do not add to the claim denominator. |

## 4. Existing F728 leaf candidates and cross-row reconciliation

F7.28 marked F728-LA026-01, -03 and -10 as leaf candidates. Their disposition is:

| Existing child | Exact source | Audit disposition |
|---|---|---|
| F728-LA026-01 | S02 §3.4 L148 | The host_session_id event-envelope requirement is a valid proposition, but it duplicates F730-LA026-02-01. Keep one canonical denominator entry only; retain F728-LA026-01 as lineage/navigation, not a second claim. |
| F728-LA026-03 | S02 §3.4 L153 | Compound: a future session-validation proposal requires a new owner decision and must identify authoritative source, read consistency, lifecycle semantics, and failure dispositions. Split into distinct owner obligations or retain as a parent summary. |
| F728-LA026-10 | S02 §3.7 L215 | Compound event-envelope requirement: task_id, execution_attempt_id, and host_session_id are three independently inspectable field-presence requirements. Split into three atoms; host_session_id overlaps the existing L148 proposition and must not be counted twice. |

Additional global reconciliation item:
- S02 §3.6 L201 states the initial Evidence state remains unverified and this specification authorizes no status write, alias, translation, migration, or projection change. This is not fully represented by the proposed F730-LA026-08 atoms. Preserve it as a separately tracked source proposition and split its distinct prohibitions if the global denominator counts them independently.

## 5. Count and duplication controls

The 42 proposed F730 candidates yield 30 accepted atomic propositions after duplicate normalization:
- LA026-02: 3 accepted; 1 duplicate.
- LA026-04: 6 accepted; 1 compound.
- LA026-05: 4 accepted; 1 compound.
- LA026-06: 3 accepted; 1 compound.
- LA026-07: 3 accepted; 1 duplicate/symmetric-rule normalization.
- LA026-08: 4 accepted; 2 compound.
- LA026-09: 1 accepted; 1 compound.
- LA026-11: 6 accepted; 2 compound.
- LA026-12: 0 accepted; 1 compound prohibition summary and 1 gate summary.

The group total is **30 accepted atomic propositions**. The 12 non-accepted candidates remain in remediation/summary treatment and are not counted as accepted atoms. The existing F728 leaf candidates are not added to this total; they are reconciled separately above.

The 30 count is a local audit count, not the AUTH-31 total. The complete AUTH-31 source/claim denominator and required-edge denominator remain **UNKNOWN**.

## 6. Direct traceability and authority edges

For all accepted propositions in this document:
- direct per-atom Trace ID: **UNRESOLVED / NONE ESTABLISHED**;
- exact FDR rule mapping: **UNRESOLVED** unless a controlling source directly establishes the mapping;
- exact TV/F6 vector subcase mapping: **UNRESOLVED**;
- Profile ID, Check ID, verifier ID and ReasonCode allocation: **NOT AUTHORIZED**;
- owner/adapter implementation evidence: **NOT ESTABLISHED**;
- test/CI execution evidence: **NOT COLLECTED / NOT AUTHORIZED**.

A source anchor proves only that the design proposition appears in S02. It does not prove Host adapter conformance, durable observation, record-format support, status mapping, or read-side capability.

## 7. Preserved gates and safety boundaries

- PR01-E Evidence verification exit remains **NOT PASSED**.
- Launch remains the sole narrow admitted source/event/association case; Launch verification remains **NOT READY / BLOCKED** and LA-01 remains BLOCKED.
- No Host session lifecycle predicate is added to the narrow Launch check.
- No Evidence record version, compatibility decoder, Profile, Check, verifier or ReasonCode identifier is allocated.
- No status mapping, status write, migration, reclassification, schema field, event, payload field, repository method, observation table, log, byte store, or runtime behavior is authorized.
- No source matrix, association matrix, index, schema, FDR, vector, fixture, test, CI or runtime artifact is modified.
- No owner evidence, durable Host observation, adapter conformance, or executable proof is claimed.
- No process creation/enumeration, production credential, filesystem/network action, Executor activation or production side effect is authorized.
- All Executors remain disabled; `execution_enabled=false` remains unchanged.
- PR #102 remains Open / Draft / Unmerged.

## 8. F7.32 result and next stage

**F7.32 result: PARTIAL — 30/42 F730-LA026 CANDIDATES ACCEPTED AT DOCUMENTATION LEVEL; 12 REQUIRE ATOMIZATION, DEDUPLICATION, OR SUMMARY-ONLY TREATMENT.**

Completed:
1. Re-fetched S02 and verified its exact pinned Blob SHA and 297-line source revision.
2. Reassigned exact source-line anchors for all 42 proposed F730-LA026 candidates.
3. Identified duplicate host_session_id coverage and the symmetric failed/rejected duplication.
4. Identified compound owner obligations, payload-field bundles, lifecycle prohibitions, and gate summaries.
5. Reconciled the three F728 leaf candidates without double counting.
6. Preserved all unresolved direct traceability, owner evidence, readiness, and execution gates.

Not completed:
1. Remediation of the 12 non-accepted F730 candidates and any necessary new child-of-child identifiers.
2. Global reconciliation of F728 leaf candidates and summary-only rows across all parent groups.
3. Complete AUTH-31 source/claim and required-edge denominator; both remain **UNKNOWN**.
4. Exact FDR and TV/F6 subcase mapping.
5. Owner evidence acquisition and Host adapter conformance.

Recommended next stage: **PR01-F.7.33 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-032**. Continue in deterministic parent order, preserving the F7.32 unresolved items for later remediation rather than treating them as accepted.

---

Documentation-only audit. No implementation, admission, allocation, test/CI execution, Executor activation, readiness promotion, production side effect, PR merge or Draft-state change is authorized.
