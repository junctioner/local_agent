# PR01-F.7.40 — P-01 through P-10 Child-Atom Identity Allocation, Exact Anchor Reassignment and Independent Atomicity Review

- Workstream: WP01 / PR01-F
- Target: PR #102 Draft branch
- Parent audit: PR01-F.7.39
- Controlling source: AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure
- Scope: S09 §3, P-01 through P-10 (source lines 43-52)
- Change class: documentation-only child-atom identity and source-anchor review
- Result: **PARTIAL — 31 LOCAL CHILD-ATOM REVIEW IDENTITIES ASSIGNED FOR P-01 THROUGH P-10; 30 ARE ACCEPTED AS ATOMIC DOCUMENTATION PROPOSITIONS AND 1 REMAINS CONDITIONAL. P-07 REMAINS ONE ACCEPTED ATOMIC PREDICATE REFERENCE. NO TRACE ID, FDR, TV/F6 MAPPING OR IMPLEMENTATION CONFORMANCE IS ESTABLISHED.**

## 1. Purpose and identity semantics

F7.39 decomposed P-01 through P-10 into independently assessable propositions. This stage gives those proposed children stable **local review identities** and rechecks each against the exact S09 row.

Identity format: `F740-Pnn-X`, where `nn` is the original predicate row and `X` is the child suffix. These identifiers are scoped only to this F7.40 documentation audit. They are not Trace IDs, Profile IDs, Check IDs, verifier IDs, ReasonCodes, schema identifiers, or allocations in the product's authoritative identifier registry.

The original P-01 through P-10 parent references remain unchanged. Parent rows are retained as lineage/grouping references and are not additionally counted as atomic obligations where their children represent the same proposition.

A child is accepted only when:
1. it expresses one independently assessable proposition;
2. its anchor is the exact S09 source row that directly supports it;
3. its acceptance condition does not bundle a second independently decidable condition;
4. it does not expand the admitted predicate, read set, schema, or authority;
5. any conditionality is explicit and is not counted as an unconditional mandatory Launch requirement.

## 2. Source revision pin

| Source | Document | Blob SHA | Exact row anchors |
|---|---|---|---|
| S09 | AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | §3 P-01 through P-10, L43-L52 |

The source was re-fetched from the PR #102 target branch. Its Blob SHA matches the pin recorded by F7.39. The row anchors below refer to this exact blob, 1-based line numbering.

## 3. P-01 — Evidence identity and type (S09 §3 L43)

Parent disposition: COMPOUND. Five local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P01-A | Requested `evidence_id` equals the immutable Evidence record identity. | S09 §3 L43, “Exact requested Evidence identity” | The requested identifier and returned immutable record identity are exactly equal. | ACCEPTED_ATOMIC |
| F740-P01-B | Evidence `evidence_type` equals `launch`. | S09 §3 L43, “type=launch” | The persisted type field equals the one admitted value. | ACCEPTED_ATOMIC |
| F740-P01-C | Evidence `source_type` equals `native_host`. | S09 §3 L43, “source_type=native_host” | The persisted source field equals the one admitted value. | ACCEPTED_ATOMIC |
| F740-P01-D | The Evidence record is interpreted only under a supported owning record-format contract. | S09 §3 L43, “record is readable and supported by its owning format contract” | The applicable format contract is identified and supports interpretation of this record. | ACCEPTED_ATOMIC |
| F740-P01-E | Unsupported Evidence format is UNVERIFIABLE, not interpreted as compatible. | S09 §3 L43, “Unsupported format is UNVERIFIABLE” | Unsupported format yields UNVERIFIABLE; no fallback format inference is accepted. | ACCEPTED_ATOMIC |

**Boundary:** The valid-absence clause in L43 is a separate predicate/result rule, not part of the immutable identity equality. It remains outside these five children and is not converted into a new mandatory read or a general absence rule. A positively contradictory immutable value is FAIL; inability to read or interpret the format is UNVERIFIABLE.

## 4. P-02 — Evidence association (S09 §3 L44)

Parent disposition: COMPOUND. Three local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P02-A | Evidence `task_id` is preserved as an exact association identifier. | S09 §3 L44, “task_id” | The value used in association is exactly the immutable Evidence task_id. | ACCEPTED_ATOMIC |
| F740-P02-B | Evidence `execution_attempt_id` is preserved as an exact association identifier. | S09 §3 L44, “execution_attempt_id” | The value used in association is exactly the immutable Evidence execution_attempt_id. | ACCEPTED_ATOMIC |
| F740-P02-C | Association is not inferred from timestamps, projections, or partial identifiers. | S09 §3 L44, “no inference from timestamps, projection or partial identifiers” | No listed substitute is accepted as proof of the exact association. | ACCEPTED_ATOMIC |

**Boundary:** A and B are independently mismatchable fields. Together they form the already-approved association tuple; this audit does not create a different association key. C is a prohibition, not a third association field. No `host_session_id` promotion is permitted.

## 5. P-03 — Attempt identity and task association (S09 §3 L45)

Parent disposition: COMPOUND. Four local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P03-A | The Attempt read is keyed by Evidence `execution_attempt_id`. | S09 §3 L45, “identified by Evidence.execution_attempt_id” | The requested Attempt identity is the exact Evidence execution_attempt_id. | ACCEPTED_ATOMIC |
| F740-P03-B | The returned Attempt identity equals the requested Attempt identity. | S09 §3 L45, “Exact attempt identity” | The immutable Attempt identity matches the requested identity. | ACCEPTED_ATOMIC |
| F740-P03-C | Attempt `task_id` equals Evidence `task_id`. | S09 §3 L45, “Attempt.task_id equals Evidence.task_id” | The two persisted task identifiers are equal. | ACCEPTED_ATOMIC |
| F740-P03-D | No substitute Attempt is accepted. | S09 §3 L45, “no substitute attempt” | A different Attempt record cannot satisfy the requested identity. | ACCEPTED_ATOMIC |

**Boundary:** Missing/invalid association, read failure and established mismatch retain the source-defined distinct dispositions. This outcome taxonomy is not folded into D because it is a result classification, not an identity proposition. No alternate Attempt selection or “closest match” is allowed.

## 6. P-04 — Task identity and association (S09 §3 L46)

Parent disposition: COMPOUND. Four local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P04-A | The authoritative Task read is identified by Evidence `task_id`. | S09 §3 L46, “Task record identified by Evidence.task_id” | Task lookup uses the exact Evidence task identity. | ACCEPTED_ATOMIC |
| F740-P04-B | The authoritative Task read is also identified consistently with Attempt `task_id`. | S09 §3 L46, “and Attempt.task_id” | Attempt task identity agrees with the Task identity selected for the predicate. | ACCEPTED_ATOMIC |
| F740-P04-C | Evidence `task_id` equals Attempt `task_id`. | S09 §3 L46, “Evidence.task_id = Attempt.task_id” | The two persisted identifiers are exactly equal. | ACCEPTED_ATOMIC |
| F740-P04-D | Event `task_id` equals the same Task identity. | S09 §3 L46, “= event.task_id” | The authoritative event's task identifier equals the already-established Evidence/Attempt Task identity. | ACCEPTED_ATOMIC |

**Boundary:** The equality chain is not permission to infer Task identity from an event alone. Established mismatch is FAIL; incomplete read is UNVERIFIABLE. The Task reader remains the authoritative Task source.

## 7. P-05 — Exact Task revision/binding (S09 §3 L47)

Parent disposition: CONDITIONAL. Four local child identities assigned; none is an unconditional mandatory Launch obligation.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P05-A | Read exact Task revision only when an already-approved Launch clause explicitly depends on that revision. | S09 §3 L47, “only if an already-approved Launch predicate clause explicitly depends” | An existing approved clause names the revision dependency before the read is required. | CONDITIONAL |
| F740-P05-B | Read exact binding only when an already-approved Launch clause explicitly depends on that binding. | S09 §3 L47, same clause and “revision/binding” | An existing approved clause names the binding dependency before the read is required. | CONDITIONAL |
| F740-P05-C | Do not infer a specific revision from `current_revision`. | S09 §3 L47, “Do not infer a revision from current_revision” | No current-revision shortcut is used to claim the required exact revision. | ACCEPTED_ATOMIC |
| F740-P05-D | Do not infer a binding from a projection. | S09 §3 L47, “or a binding from projection” | No projection value is used as binding authority. | ACCEPTED_ATOMIC |

**Boundary:** If no approved clause requires revision or binding, do not read it. If an approved clause does require it and the exact reader is unavailable, result is UNVERIFIABLE. These children do not add a revision/binding predicate, a new reader, or a mandatory Launch read-set edge.

## 8. P-06 — Event type/version (S09 §3 L48)

Parent disposition: COMPOUND. Four local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P06-A | Event type equals exactly `execution.start_failed`. | S09 §3 L48, “event_type=execution.start_failed” | Persisted event type matches the exact admitted event type. | ACCEPTED_ATOMIC |
| F740-P06-B | Event schema version equals exactly 1. | S09 §3 L48, “event_schema_version=1” | Persisted schema version equals 1. | ACCEPTED_ATOMIC |
| F740-P06-C | Unsupported event schema versions are not reinterpreted. | S09 §3 L48, “unsupported versions are not reinterpreted” | No fallback parser or newer/older schema reinterpretation is used. | ACCEPTED_ATOMIC |
| F740-P06-D | Unsupported/malformed schema and established persisted contradiction retain distinct dispositions. | S09 §3 L48, failure-disposition cell | Unsupported/malformed schema is UNVERIFIABLE; established persisted contradiction is FAIL. | ACCEPTED_ATOMIC |

**Boundary:** The admitted event identity remains exactly `execution.start_failed@1`. D is a disposition partition, not a new schema rule. Do not use event schema version as Evidence record version.

## 9. P-07 — Host event authority (S09 §3 L49)

Parent disposition: ACCEPTED_ATOMIC — one local reference retained; no child split required.

| Local identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P07-ROOT | The matched authoritative event satisfies the existing Host-authored authority contract. | S09 §3 L49, validation/success condition | The authoritative event's source/actor evidence meets the existing owner-defined Host-authored contract. | ACCEPTED_ATOMIC — predicate reference only |

**Boundary:** Caller, Extension, DOM, Executor and imported claims cannot qualify. Unreadable authority fields are UNVERIFIABLE; established non-Host authority is FAIL/non-match under the exact predicate. This acceptance is semantic/documentary only; it does not establish that Host provenance evidence or its reader is implemented.

## 10. P-08 — Exact Evidence reference (S09 §3 L50)

Parent disposition: COMPOUND. Three local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P08-A | Event payload `evidence_id` exactly equals the requested immutable Evidence identity. | S09 §3 L50, “Exact equality with requested Evidence.evidence_id” | Payload identity equals the immutable requested Evidence identity. | ACCEPTED_ATOMIC |
| F740-P08-B | Zero exact matches may be concluded only after a complete valid ledger scan. | S09 §3 L50, “after complete valid scan” | The full authoritative prefix and its required integrity proof are complete before zero-match classification. | ACCEPTED_ATOMIC |
| F740-P08-C | An incomplete read remains UNVERIFIABLE, not MISSING. | S09 §3 L50, “incomplete read is UNVERIFIABLE” | Incomplete/unavailable read cannot be mapped to MISSING. | ACCEPTED_ATOMIC |

**Boundary:** B is a scan-completeness prerequisite, not another event match predicate. P-08 does not itself define pagination; P-11 owns complete event search and uniqueness. Avoid duplicate counting by linking B/C to P-11 rather than treating them as a second pagination implementation.

## 11. P-09 — Event envelope association (S09 §3 L51)

Parent disposition: COMPOUND. Five local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P09-A | Event `task_id` exactly matches Evidence `task_id`. | S09 §3 L51, “Event task_id ... exactly match Evidence association” | Persisted event and Evidence task identifiers are equal. | ACCEPTED_ATOMIC |
| F740-P09-B | Event `execution_attempt_id` exactly matches Evidence `execution_attempt_id`. | S09 §3 L51, same association clause | Persisted event and Evidence Attempt identifiers are equal. | ACCEPTED_ATOMIC |
| F740-P09-C | Event `host_session_id` is present and valid under the existing event schema. | S09 §3 L51, “host_session_id is present/valid under event schema” | The envelope field satisfies its existing schema validity rule. | ACCEPTED_ATOMIC |
| F740-P09-D | `host_session_id` is not a new Evidence association key. | S09 §3 L51, “but is not a new Evidence association” | No association or lookup is keyed by host_session_id. | ACCEPTED_ATOMIC |
| F740-P09-E | Established association mismatch and inability to validate retain distinct dispositions. | S09 §3 L51, failure-disposition cell | Established mismatch is FAIL/INVALID_ASSOCIATION; inability to validate is UNVERIFIABLE. | ACCEPTED_ATOMIC |

**Boundary:** P09-C does not create a Host-session lifecycle reader or require a HostSessionRepository. P09-D is a prohibition. Keep it distinct from P-02's no-inference rule because this clause addresses the event envelope's host_session_id semantics specifically.

## 12. P-10 — Event payload semantics (S09 §3 L52)

Parent disposition: COMPOUND. Four local child identities assigned.

| Local child identity | Atomic proposition | Exact anchor | Independent acceptance condition | Disposition |
|---|---|---|---|---|
| F740-P10-A | `reason_code` equals `PROCESS_CREATE_FAILED`. | S09 §3 L52, reason_code clause | Persisted reason_code equals the exact admitted value. | ACCEPTED_ATOMIC |
| F740-P10-B | `side_effect_status` equals `not_started`. | S09 §3 L52, side_effect_status clause | Persisted side_effect_status equals the exact admitted value. | ACCEPTED_ATOMIC |
| F740-P10-C | `observed_at_utc` satisfies the existing schema validity rule. | S09 §3 L52, observed_at_utc clause | Timestamp representation/value passes the existing event schema validator. | ACCEPTED_ATOMIC |
| F740-P10-D | Positively malformed persisted data under a supported schema is FAIL; unsupported schema/validator is UNVERIFIABLE. | S09 §3 L52, failure-disposition cell | The validator/schema is supported and establishes malformed persisted data before FAIL; otherwise unsupported interpretation remains UNVERIFIABLE. | ACCEPTED_ATOMIC |

**Boundary:** Do not invent payload fields, timestamp tolerance, clock-skew policy, normalization rule, or new schema. P10-D is a classification rule; it does not alter the existing schema validator.

## 13. Atomicity and overlap reconciliation

1. **P-01 identity/type/source/format:** five independent checks; the unsupported-format result is separated from the positive identity/type/source facts. The parent row is not counted again.
2. **P-02 association fields:** task_id and execution_attempt_id can independently mismatch. The no-inference rule is a separate prohibition. No third association identifier is introduced.
3. **P-03 versus P-04:** P-03 establishes the exact Attempt and its Task relation. P-04 establishes the authoritative Task identity and the event's Task relation. Shared equality edges are not counted twice; each child is scoped to its stated source pair.
4. **P-05 conditionality:** revision and binding are independent conditional reads. The anti-inference rules are accepted prohibitions, not mandatory reader requirements.
5. **P-06:** event type and schema version are independent persisted fields. Unsupported versions are not silently reinterpreted.
6. **P-07:** one atomic Host-authority predicate reference. Negative provenance examples are illustrations of the same authority condition, not separately counted positive obligations.
7. **P-08 versus P-11:** P-08 binds the exact payload reference and prevents invalid negative classification; P-11 owns complete scan mechanics/cardinality. The same complete-scan evidence must not be counted twice.
8. **P-09:** event task and Attempt associations are separate; host_session_id schema validity and its non-association boundary are separate. No lifecycle lookup is created.
9. **P-10:** three payload field checks are independent; disposition classification is separate from field equality/validity.
10. Cross-parent references are allowed, but a single underlying acceptance check may have one canonical atom and other rows should cite it rather than mint duplicate obligations.

## 14. Traceability and evidence status

| Relationship | F7.40 result |
|---|---|
| Local child identity → parent P-row | Assigned for P-01 through P-10 |
| Local child identity → exact S09 row | Direct anchor assigned for each listed identity |
| Local child identity → independent acceptance condition | Reviewed; 30 accepted, 1 conditional |
| P-07 atomic predicate reference | Retained as one accepted root |
| Local identity → authoritative Trace ID | **UNRESOLVED — NONE ESTABLISHED** |
| Local identity → exact FDR rule | **UNRESOLVED** |
| Local identity → exact TV/F6 subcase | **UNRESOLVED** |
| Local identity → concrete adapter method | **NOT ESTABLISHED** |
| Local identity → implementation/test evidence | **NOT ESTABLISHED** |

The 31 local review identities comprise 5 (P-01), 3 (P-02), 4 (P-03), 4 (P-04), 4 (P-05), 4 (P-06), 1 (P-07), 3 (P-08), 5 (P-09), and 4 (P-10). Of these, 29 are unconditional atomic propositions, 1 is a conditional read obligation, and 1 is an accepted predicate reference whose implementation evidence remains absent. For the headline 30 accepted documentation propositions, conditional P-05-A and P-05-B are not counted as unconditional accepted obligations; they remain conditionally specified. P-07-ROOT is included in the accepted documentation count.

**Counting clarification:** The 30 accepted count includes 28 unconditional child propositions among the decomposed P-01..P-06/P-08..P-10 rows plus the two P-05 anti-inference prohibitions, and the single P-07 root predicate reference. The 2 P-05 conditional read children are not accepted as unconditional mandatory obligations. The report headline therefore records 29 unconditional accepted propositions and one accepted P-07 predicate reference, with 2 conditional children. This is the controlling breakdown; any count inconsistent with this breakdown must be corrected before downstream aggregation.

## 15. Readiness and safety boundary

- AUTH-31.2.9 source semantics are decomposed for P-01 through P-10 only.
- P-11 through P-20 remain for the next atomization stage.
- Full AUTH-31 claim denominator: **UNKNOWN**.
- Full required-edge denominator: **UNKNOWN**.
- Direct Trace IDs, exact FDR mappings, exact TV/F6 mappings: **UNRESOLVED**.
- G-13 projection wording and G-16 cross-owner confirmation remain open.
- LA-01 durable Host observation remains BLOCKED.
- Evidence format/version authority and failed/rejected semantics remain unresolved.
- Concrete adapter capabilities and same-snapshot integration evidence are not established.
- PR01-E Evidence Verification Exit Gate: **NOT PASSED**.
- Launch Evidence verification: **NOT READY / BLOCKED**.
- No source contract, F2/F3/F4 index, FDR, vector, schema, fixture, test, CI or runtime artifact is modified.
- No code, database operation, test or CI execution is performed.
- No projection read/write/rebuild/repair is authorized by this audit.
- Executors remain disabled; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged.

## 16. Result and next stage

**F7.40 result: PARTIAL — LOCAL CHILD IDENTITIES AND EXACT SOURCE ANCHORS HAVE BEEN ASSIGNED FOR P-01 THROUGH P-10. CONDITIONAL P-05 READS REMAIN CONDITIONAL; P-07 REMAINS A SINGLE ACCEPTED ATOMIC PREDICATE REFERENCE. NO AUTHORITATIVE TRACE/FDR/TV-F6 EDGE OR IMPLEMENTATION CONFORMANCE IS ESTABLISHED.**

Completed:
1. Re-fetched S09 and verified the pinned Blob SHA.
2. Assigned local review identities to P-01 through P-10 child propositions.
3. Rechecked each child's exact source-row anchor and independent acceptance condition.
4. Preserved the P-05 revision/binding conditional boundary.
5. Preserved P-07 as one atomic predicate reference.
6. Separated event association, Host-session envelope semantics, payload checks and result dispositions.
7. Recorded cross-parent overlap controls and the P-08/P-11 complete-scan boundary.

Next: **PR01-F.7.41 — P-11 through P-20 Child-Atom Identity Allocation, Exact Anchor Reassignment and Independent Atomicity Review.**

---

Documentation-only. Local review identifiers are not authoritative Trace/Profile/Check/ReasonCode allocations. No implementation, source-contract change, schema/index/FDR/vector change, test/CI execution, database operation, projection mutation, Executor activation, production side effect, PR merge or Draft-state change is authorized.
