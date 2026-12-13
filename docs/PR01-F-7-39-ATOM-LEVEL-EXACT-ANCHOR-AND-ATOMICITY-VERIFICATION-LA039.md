# PR01-F.7.39 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification: F723-LA-039

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent register: PR01-F.7.30
- Prior stage: PR01-F.7.38
- Scope: F723-LA-039 / F728-LA039-P01 through P20 — predicate clause-to-reader mapping and exact read-set coverage
- Change class: documentation-only source-anchor and atomicity audit
- Result: **PARTIAL — 1/20 P-ROWS ACCEPTED AS AN INDEPENDENT ATOMIC PREDICATE REFERENCE; 19/20 REQUIRE CHILD-LEVEL ATOMIZATION OR CONDITIONAL/OWNER-SCOPE SEPARATION. ALL 20 SOURCE ROWS ARE DIRECTLY ANCHORED, BUT NO PER-ATOM TRACE/FDR/TV-F6 EDGE OR IMPLEMENTATION CONFORMANCE IS ESTABLISHED.**

## 1. Determination and counting rules

AUTH-31.2.9 §3 contains 20 predicate/read-set rows. This stage re-fetched that exact source revision, checked its Blob SHA against the F7.28/F7.30 pin, and reviewed every P-row against its own table row.

A P-row is a stable predicate-clause reference, not automatically one atomic proposition. The review distinguishes:
- predicate facts and identity/association conditions;
- read-capability obligations;
- same-snapshot constraints;
- validation conditions;
- failure dispositions;
- conditional clauses and explicit non-requirements.

Where these dimensions can independently pass, fail, or remain unverifiable, they require separate child atoms. A row is not split merely because it contains several identifiers that form one indivisible exact tuple; however, an identity tuple and a separate prohibition on inference are distinct obligations.

The count 1/20 is intentionally conservative and local to the 20 P-rows. It is not a count of the child atoms proposed below, and it is not the total AUTH-31 claim or required-edge denominator.

## 2. Source revision pin

| Source | Document | Blob SHA | Lines |
|---|---|---|---:|
| S09 | AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | 224 |

S09 was re-fetched from the exact PR #102 branch. The Blob SHA matches the F7.28/F7.30 source pin. The P-row table is S09 §3 L37-L62; each row has its own exact anchor L43-L62.

## 3. P-row audit

### P-01 — Evidence identity and type
**Anchor:** S09 §3 L43.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P01-A: requested `evidence_id` equals the immutable Evidence record identity.
- P01-B: `evidence_type` equals `launch`.
- P01-C: `source_type` equals `native_host`.
- P01-D: record-format interpretation is supported by the owning format contract.
- P01-E: unsupported format is UNVERIFIABLE, not an inferred compatible record.

Identity, type, source and format support have independently assessable outcomes. The valid-absence qualification is a separate conditional result rule and must not be collapsed into the identity atom.

### P-02 — Evidence association
**Anchor:** S09 §3 L44.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P02-A: preserve exact Evidence `task_id` association.
- P02-B: preserve exact Evidence `execution_attempt_id` association.
- P02-C: do not infer association from timestamps, projections or partial identifiers.

The pair is the approved association tuple, but each component can be independently mismatched; the no-inference boundary is a separate prohibition. Do not create a new association field or promote `host_session_id`.

### P-03 — Attempt identity and task association
**Anchor:** S09 §3 L45.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P03-A: read the exact Attempt identified by Evidence `execution_attempt_id`.
- P03-B: Attempt `task_id` equals Evidence `task_id`.
- P03-C: no substitute Attempt is accepted.
- P03-D: missing/invalid association, read failure and established mismatch retain their distinct owner-defined dispositions.

Identity, same-Task relation, substitution prohibition and disposition are not one independently testable condition.

### P-04 — Task identity and association
**Anchor:** S09 §3 L46.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P04-A: read the authoritative Task identified by Evidence `task_id`.
- P04-B: Attempt `task_id` equals the Evidence Task identity.
- P04-C: event `task_id` equals the same Task identity.
- P04-D: established mismatch is FAIL; incomplete read is UNVERIFIABLE.

Do not conflate the Task record lookup with each equality edge or its failure classification.

### P-05 — Exact Task revision/binding
**Anchor:** S09 §3 L47.

**Disposition: CONDITIONAL — SPLIT REQUIRED; NOT A MANDATORY LAUNCH READ.**
- P05-A: revision facts are read only if an already-approved predicate clause explicitly depends on a specific revision.
- P05-B: binding facts are read only if an already-approved predicate clause explicitly depends on a specific binding.
- P05-C: do not infer revision from `current_revision` or binding from a projection.
- P05-D: if no approved clause requires either fact, do not read it; if required but unavailable, UNVERIFIABLE.

The current admitted association is exact Task/Attempt identity. This row does not add a revision or binding predicate, and it does not authorize a new reader.

### P-06 — Event type/version
**Anchor:** S09 §3 L48.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P06-A: event type is exactly `execution.start_failed`.
- P06-B: event schema version is exactly 1.
- P06-C: unsupported versions are not reinterpreted.
- P06-D: unsupported/malformed schema and established persisted contradiction retain distinct dispositions.

Type and schema version are separate persisted fields and independently testable. Preserve the exact admitted event identity `execution.start_failed@1`.

### P-07 — Host event authority
**Anchor:** S09 §3 L49.

**Disposition: ACCEPTED_ATOMIC — PREDICATE REFERENCE ONLY.**

The single predicate proposition is that the matched authoritative event satisfies the existing Host-authored authority contract. Caller, Extension, DOM, Executor and imported claims are examples of non-qualifying provenance, not separate positive authorities. Unreadable authority fields remain UNVERIFIABLE; established non-Host authority is a non-match/FAIL under the exact owning predicate. The row does not establish that Host provenance evidence is currently implemented.

### P-08 — Exact Evidence reference
**Anchor:** S09 §3 L50.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P08-A: event payload `evidence_id` exactly equals the requested immutable Evidence identity.
- P08-B: zero matches can be concluded only after the complete valid ledger scan.
- P08-C: incomplete read remains UNVERIFIABLE, not MISSING.

Exact equality and complete-scan absence proof are independent. No projection, timestamp or partial scan may supply the missing proof.

### P-09 — Event envelope association
**Anchor:** S09 §3 L51.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P09-A: event `task_id` exactly matches Evidence `task_id`.
- P09-B: event `execution_attempt_id` exactly matches Evidence `execution_attempt_id`.
- P09-C: `host_session_id` is present and valid under the event schema.
- P09-D: `host_session_id` is envelope context only and is not added to Evidence association.
- P09-E: established association mismatch and inability to validate retain distinct dispositions.

Do not turn P09-C into a Host-session lifecycle lookup or a new Evidence association key.

### P-10 — Event payload semantics
**Anchor:** S09 §3 L52.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P10-A: `reason_code` equals `PROCESS_CREATE_FAILED`.
- P10-B: `side_effect_status` equals `not_started`.
- P10-C: `observed_at_utc` satisfies the existing schema's validity rule.
- P10-D: positively malformed persisted data under a supported schema is FAIL; unsupported schema/validator is UNVERIFIABLE.

The three payload conditions are separately testable. Do not invent new payload fields or broaden the event schema.

### P-11 — Complete event search and uniqueness
**Anchor:** S09 §3 L53.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P11-A: scan the complete contiguous authoritative prefix from sequence 1 through the captured head.
- P11-B: collect exact matches using the approved event/evidence predicate.
- P11-C: classify cardinality only after the complete valid scan: zero=MISSING, one=UNIQUE_CANDIDATE, multiple=AMBIGUOUS_DUPLICATE.
- P11-D: missing sequence, duplicate sequence and out-of-order history are persisted integrity contradictions when established.
- P11-E: early empty page, incomplete or unavailable scan is UNVERIFIABLE and cannot be classified as zero matches.

Completeness, match selection, cardinality classification and scan-integrity disposition are distinct obligations. A partial page is never a negative result.

### P-12 — Captured ledger head
**Anchor:** S09 §3 L54.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P12-A: capture `last_event_sequence`.
- P12-B: capture `last_event_hash`.
- P12-C: capture required genesis/hash-profile identity.
- P12-D: capture head and integrity metadata only after snapshot establishment and within the same RO-UoW snapshot.
- P12-E: for an empty ledger, sequence is zero and hash equals configured genesis hash.
- P12-F: for a non-empty ledger, final event agrees with captured sequence and hash.
- P12-G: established contradiction is FAIL; missing/unreadable metadata or snapshot uncertainty is UNVERIFIABLE.

The head tuple is captured as one snapshot-bound fact set, but its components and empty/non-empty terminal conditions have distinct acceptance checks.

### P-13 — Event-to-transaction membership
**Anchor:** S09 §3 L55.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P13-A: resolve exactly one transaction metadata row for each transaction identity.
- P13-B: read complete declared membership for every group intersecting the scanned prefix.
- P13-C: expected event count agrees with actual membership.
- P13-D: ordinal continuity and sequence-range agreement hold.
- P13-E: common transaction identity, purpose and time metadata agree across the group.
- P13-F: each scanned event is a member of its declared transaction group.
- P13-G: established missing/duplicate/incomplete/corrupt group is FAIL; inability to prove it is UNVERIFIABLE.

Do not count metadata lookup and actual event-membership proof as the same read or infer group membership from adjacency/timestamps.

### P-14 — Transaction group required event relationships
**Anchor:** S09 §3 L56.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P14-A: validate the existing required event identities for the admitted lifecycle.
- P14-B: validate existing schema-defined causal references.
- P14-C: prohibit inference of same transaction from timestamp, adjacency or `task_id` alone.
- P14-D: missing/extra/invalid required member or causal contradiction is FAIL; incomplete read is UNVERIFIABLE.

The source does not provide authority to invent additional required event identities or causal edges.

### P-15 — Event hash-chain integrity
**Anchor:** S09 §3 L57.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P15-A: validate genesis linkage.
- P15-B: validate continuous event sequence.
- P15-C: validate each `previous_event_hash` linkage.
- P15-D: recompute each event hash under the already-applicable existing profile.
- P15-E: validate final event agreement with captured head.
- P15-F: persisted sequence/hash contradiction is FAIL; missing/unsupported profile or incomplete proof is UNVERIFIABLE.

The owning write-side canonicalization/hash contract remains authoritative. This predicate row does not redefine hash framing, canonicalization, domain separator or algorithm.

### P-16 — Evidence registration relationship
**Anchor:** S09 §3 L58.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P16-A: read immutable Evidence identity and the existing `evidence.registered@1` event in authoritative history.
- P16-B: validate only the relationship and event fields already required by the approved registration contract.
- P16-C: do not equate physical `content_digest` with event `evidence_digest`.
- P16-D: established identity/transaction contradiction is FAIL; absent/unreadable required fact follows owner-defined valid absence or UNVERIFIABLE.

No digest equivalence, new registration field or expanded association is authorized.

### P-17 — Same-UoW consistency
**Anchor:** S09 §3 L59.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P17-A: one active ReadOnlyUnitOfWork per verification attempt.
- P17-B: exactly one connection and one stable logical snapshot.
- P17-C: every predicate-required reader is enlisted in that UoW.
- P17-D: no out-of-band connection, nested UoW, cached prior-attempt object, mixed snapshot or lazy write.
- P17-E: snapshot is established before authoritative facts are captured.
- P17-F: inability to prove enlistment/snapshot is UNVERIFIABLE; detected escape/integrity violation fails closed.

The one-UoW cardinality, connection/snapshot identity, reader enlistment, prohibited escape paths and ordering are independently assessable.

### P-18 — Projection usage
**Anchor:** S09 §3 L60.

**Disposition: COMPOUND / OWNER CROSS-REVIEW REQUIRED; PROJECTION NOT REQUIRED FOR LAUNCH UNIQUENESS.**
- P18-A: no projection reader is used for exact Launch Event matching/uniqueness.
- P18-B: a separate projection use requires an independently approved predicate clause.
- P18-C: any separately approved projection use requires same-snapshot source alignment under AUTH-31.2.8.
- P18-D: projections cannot establish event existence, absence, uniqueness, Host authority or Evidence association.
- P18-E: projection absence never becomes MISSING; projection mismatch is not repaired in the verifier.
- P18-F: the unresolved AUTH-31.2.2 transaction-group projection-reference wording remains an owner cross-review item.

P18-A and P18-D preserve the explicit Launch exclusion. P18-F is not authority to add a projection read. Until the relevant owners reconcile the wording, no projection reader is admitted to the Launch event-uniqueness path, and no implementation may assume a projection read is required or available.

### P-19 — Read-only capability boundary
**Anchor:** S09 §3 L61.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P19-A: use separate read-only reader capabilities.
- P19-B: expose no append capability.
- P19-C: expose no update/commit capability.
- P19-D: expose no status-transition write capability.
- P19-E: expose no projection rebuild/repair or migration capability.
- P19-F: boundary violation invalidates the attempt and follows owner-defined unavailable/integrity-incident taxonomy.

The prohibition list describes distinct capabilities/actions; no writable Repository/UoW/raw connection/SQL/cursor or repair path may be inferred as acceptable merely because it is not named in a particular child.

### P-20 — Retry and cleanup
**Anchor:** S09 §3 L62.

**Disposition: COMPOUND — SPLIT REQUIRED.**
- P20-A: observe UoW cleanup/close outcome.
- P20-B: on invalidation, discard all prior records, pages, head, candidates and integrity results.
- P20-C: on read or cleanup failure, do not return MISSING, zero matches or PASS.
- P20-D: retry starts a new UoW and repeats the complete read set.
- P20-E: retain UNAVAILABLE/UNVERIFIABLE dispositions; never continue the failed attempt's read set.

Cleanup, invalidation, state discard, retry isolation and result classification are separately assessable.

## 4. Mandatory, conditional and excluded reader reconciliation

S09 §4.1 L66-L79 defines the required logical read capabilities for the admitted Launch case:
1. immutable Evidence reader;
2. authoritative Attempt reader;
3. authoritative Task reader;
4. read-only authoritative event-page reader enlisted in the RO-UoW;
5. ledger-head and required genesis/hash-profile metadata reader;
6. transaction-group metadata and complete-membership reader;
7. existing schema/authority validation inputs;
8. RO-UoW lifecycle/invalidation evidence proving one connection and one stable snapshot.

These are architectural capabilities, not proof that concrete adapter methods exist. S09 states that the current M2.9.3 declared surface does not yet expose all required capabilities.

S09 §4.2 L81-L88 keeps the following conditional or outside the mandatory Launch read set:
- Task revision/binding facts only if an already-approved predicate clause depends on them;
- any additional authoritative record only when an existing approved clause names it and its owner identifies the source;
- projection only after separate explicit owner approval, source alignment and same-snapshot proof; no projection is added to Launch event uniqueness;
- legacy result data and Host-session lifecycle record are not required;
- durable Host launch-adapter observation remains LA-01 BLOCKED; no reader/storage record is invented.

S09 §4.3 L90-L102 identifies non-authoritative substitutes, including Extension/DOM state, caller claims, Executor output, projections, timestamps/sequence proximity, foreign-key existence alone, event rows without transaction metadata, partial/recent-window scans, cached/prior-UoW records, and event schema version used as inferred Evidence record version. Each is a prohibition or evidentiary limitation, not a positive reader capability.

## 5. Evaluation order and result gates

S09 §5 L104-L121 states a logical dependency order, not SQL/API order:
- enter one RO-UoW;
- establish the adapter-defined stable snapshot before facts;
- capture head and required genesis/hash-profile metadata;
- read Evidence, Attempt and Task;
- validate exact identity/association;
- scan the complete event prefix;
- prove transaction-group metadata and membership;
- validate sequence/schema/Host authority/hash/profile/head;
- evaluate exact event and association;
- classify cardinality only after complete valid scan/integrity proof;
- exit the UoW and include cleanup/close success.

The order must not be mistaken for an implementation call sequence. Failure, unsupported format, incomplete page, snapshot invalidation or cleanup failure cannot be normalized into an empty result, MISSING, zero matches or successful terminal page.

S09 §6 L123-L141 distinguishes UNIQUE_CANDIDATE from final Evidence verification and keeps FAIL, MISSING, AMBIGUOUS_DUPLICATE, UNAVAILABLE and UNVERIFIABLE separate. These operation-level dispositions do not create ReasonCodes, Evidence status values, event types or persisted projection states.

## 6. Cross-owner conflicts and unresolved edges

S09 §7 L143-L167 records that:
- G-02/G-03 one connection and stable snapshot need adapter proof;
- G-04 through G-12 reader, pagination, transaction, membership and hash/head evidence remain owner implementation work;
- G-13 projection alignment preserves Launch uniqueness exclusion, while transaction-group wording needs owner cross-review;
- G-14 invalidation/error evidence and G-15 adapter proof remain open;
- G-16 is semantically mapped but requires cross-owner confirmation and implementation-level reader traceability;
- LV-01/LV-02 Evidence format, VS-01 failed/rejected, and LA-01 durable Host observation remain blocked.

S09 §8 L169-L178 explicitly reserves Task revision/binding, projection reference in transaction-group proof, durable Host observation, Evidence format and status semantics for owner confirmation. These questions must not be settled by atomization, implementation inference or subject-matter similarity.

## 7. Exact anchor and duplication controls

1. Each P-row is anchored to its own table row, S09 §3 L43-L62. No row is anchored to the entire table or a neighboring row.
2. The F728 P identifier is preserved; proposed child identities in this report are review labels only and do not allocate Trace IDs or alter predicate semantics.
3. P-01/P-02/P-03/P-04/P-09 identity and association checks must remain separate; shared identifiers do not make their acceptance tests duplicates.
4. P-08 exact payload equality and P-11 complete-prefix uniqueness proof are distinct: one identifies a match, the other establishes that the scan was complete before cardinality is classified.
5. P-11/P-12/P-13/P-14/P-15 overlap in ledger integrity but prove different facts: complete event coverage, captured head, transaction membership, causal relationships and hash-chain integrity. Do not double-count the same check under multiple IDs, but do not collapse their distinct obligations.
6. P-17/P-20 both concern UoW lifecycle but differ: P-17 proves single-attempt/snapshot/read-set consistency; P-20 proves invalidation, cleanup, state discard and fresh retry.
7. P-18 cannot be used to introduce a projection reader into Launch uniqueness. The unresolved projection cursor reference is an owner cross-review, not an implicit approval.
8. P-19 prohibits writes and mutation in verification; it does not establish a complete implementation capability inventory.
9. P-05 and P-18 conditional obligations remain conditional. They must not be included in the unconditional Launch mandatory-reader denominator without the required owner approval.

## 8. Traceability and evidence state

| Edge / evidence class | F7.39 outcome |
|---|---|
| P-row → exact S09 source Blob SHA and table row | **20/20 directly anchored** |
| P-row → proposed child-level proposition | Decomposition recorded; compound rows require child IDs/independent acceptance |
| P-row/atom → direct Trace ID | **UNRESOLVED — NONE ESTABLISHED** |
| Atom → exact FDR rule | **UNRESOLVED** |
| Atom → exact TV/F6 subcase | **UNRESOLVED** |
| Logical reader → concrete adapter method | **NOT ESTABLISHED** |
| Logical reader → one-connection/stable-snapshot integration evidence | **NOT ESTABLISHED** |
| G-16 cross-owner and implementation-level traceability | **OPEN** |
| Full AUTH-31 claim denominator | **UNKNOWN** |
| Full required-edge denominator | **UNKNOWN** |

No Trace ID, Profile ID, Check ID, verifier ID, ReasonCode, FDR mapping or TV/F6 subcase is inferred from a P-row identifier or matching terminology.

## 9. Readiness and safety boundary

- PR01-E Evidence Verification Exit Gate: **NOT PASSED**.
- Launch Evidence verification: **NOT READY / BLOCKED**.
- LA-01 durable Host observation/revalidation remains BLOCKED.
- Evidence format/version and compatibility authority remain absent/unresolved.
- Failed/rejected semantics and transition authority remain unresolved.
- Concrete reader/adapter availability, single-connection snapshot proof and integration evidence remain unproven.
- No schema, source contract, F2/F3/F4 index, FDR, vector, fixture, test, CI or runtime artifact is modified.
- No implementation, database operation, projection read/write/rebuild/repair, test or CI execution is performed.
- No Executor activation or production side effect is authorized; `execution_enabled=false`.
- PR #102 remains Open / Draft / Unmerged.

## 10. Result and next stage

**F7.39 result: PARTIAL — 1/20 P-ROWS ACCEPTED AS AN INDEPENDENT ATOMIC PREDICATE REFERENCE; 19/20 REQUIRE CHILD-LEVEL ATOMIZATION OR CONDITIONAL/OWNER-SCOPE SEPARATION. ALL 20 SOURCE ROWS ARE DIRECTLY ANCHORED, BUT NO PER-ATOM TRACE/FDR/TV-F6 EDGE OR IMPLEMENTATION CONFORMANCE IS ESTABLISHED.**

Completed:
1. Re-fetched S09 and verified the pinned Blob SHA.
2. Reviewed all 20 predicate rows against their own exact source table lines.
3. Separated identity, association, reader, snapshot, validation, failure and prohibition obligations.
4. Preserved conditional revision/binding and projection scope.
5. Preserved the explicit Launch projection exclusion and unresolved owner cross-review.
6. Reconciled the logical mandatory/conditional/excluded reader sets and end-to-end dependency order.

Still open:
1. Mint stable child-of-child identities for the proposed P-row splits and verify each child independently against its exact source wording.
2. Reconcile the child atoms with the full F2/F3/F4 index and exact FDR/TV/F6 subcases without inference.
3. Obtain cross-owner resolution for G-13 projection wording and G-16 read-set confirmation.
4. Obtain real adapter/read-port and RO-UoW conformance evidence through separately authorized work.
5. Establish the full AUTH-31 claim and required-edge denominators.

Next: **PR01-F.7.40 — P-01 through P-10 Child-Atom Identity Allocation, Exact Anchor Reassignment and Independent Atomicity Review.** Continue documentation-only. Do not modify source contracts, predicate semantics, schema, indexes, FDR, vectors, fixtures, tests, CI or runtime.

---

Documentation-only. No implementation, admission, identifier allocation outside this review's local child labels, execution, database operation, projection mutation, Executor activation, production side effect, PR merge or Draft-state change is authorized.
