# PR01-F.7.28 — F7.23 Launch Compound-Claim Child Atomization and Exact Source-Anchor Remediation

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: PR01-F.7.27
- Scope: the 13 F7.23 rows classified as GROUPED_SUMMARY; Launch-only AUTH-31.2 source set
- Method: source-pinned child decomposition; one child row per independently assessable proposition/acceptance condition
- Result: **CHILD-LEVEL SOURCE DECOMPOSITION RECORDED; OWNER/ADAPTER PROOF AND FULL TRACE EDGE RECONCILIATION REMAIN OPEN**
- Implementation class: documentation only

## 1. Determination and limits

F7.28 decomposes the 13 grouped parent rows identified in F7.27: F723-LA-011, 015, 026, 032, 033, 034, 035, 036, 037, 039, 041, 043 and 045. The original F723-LA identifiers remain stable parent references. The new F728 identifiers are child-claim references, not Trace IDs, Profile IDs, Check IDs, verifier IDs or ReasonCodes.

The child rows below identify separately assessable requirements, decisions or evidence conditions. An exact source anchor establishes what the cited document says; it does **not** prove that the required adapter, owner response, durable observation, reader, fixture or runtime capability exists.

No complete AUTH-31 claim universe or required-edge denominator is established. The F7.23 historical total of 46 remains a historical row count and is not replaced by the child-row count in this document. No overall coverage percentage is asserted.

### Classification correction note

F7.27 §4.1's atomic-candidate listing contains a contradictory sentence saying F723-LA-038 is “classified above as grouped”; its actual grouped list does not include LA-038. F7.28 treats LA-038 as a separate historical parent outside this 13-parent remediation scope and does not alter its classification. This note corrects the cross-reference interpretation only; it does not silently change F7.27.

## 2. Source revision pins

All listed sources were fetched from the exact PR #102 branch for this stage. Line numbers below are 1-based and refer to these exact Blob SHAs.

| Source | Document | Blob SHA | Lines |
|---|---|---|---:|
| S00 | AUTH-31.2 Launch start-failure evidence contract closure | `c814f62999ffa54543e7482d29720d357b9b2afb` | 467 |
| S02 | AUTH-31.2.2 Launch Evidence read-side contract specification | `4741e1c449be60f135adb7998f785ed33e077c64` | 297 |
| S05 | AUTH-31.2.5 read-side gap register and ownership | `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` | 261 |
| S06 | AUTH-31.2.6 Audit Ledger read-side contract closure | `edeebe3eb2853e4ecb39e063d83e3efd6f629f36` | 382 |
| S07 | AUTH-31.2.7 ReadOnly UoW read-side integration contract closure | `06430276611bdb9fa37254ca327e13c335419631` | 435 |
| S08 | AUTH-31.2.8 Projection read-side source alignment contract closure | `b177912ea1898ea6bfe451488848bd2c4550a128` | 408 |
| S09 | AUTH-31.2.9 Launch Evidence predicate read-set traceability closure | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | 224 |
| S11 | AUTH-31.2.11 residual owner gate closure plan | `05341b67b0d5abf7545873c0041bab96daee6f57` | 268 |
| S12 | AUTH-31.2.12 owner contract evidence acquisition review | `b866861221d83e469f3386306cc4c24844a7f1ba` | 247 |
| S14 | AUTH-31.2.14 Host Launch Adapter owner evidence request | `f1aa09756ae6989c8681f34c14b333ae83421e2b` | 191 |

The source pin is the revision authority. A later source revision requires a new pin and revalidation of all affected line anchors; line numbers must not be carried forward by assumption.

## 3. Child atomization register

Classification vocabulary:
- `EXACT_SOURCE_ANCHOR`: the child is supported by the exact pinned source interval shown.
- `EXPLICIT_DEPENDENCY`: the source expressly requires another identified contract/capability.
- `BROAD_REFERENCE_ONLY`: retained only as parent navigation; not accepted as child proof.
- `UNRESOLVED`: the required external owner/adapter evidence or a downstream trace edge is absent.

Status labels describe the source's current decision, not runtime implementation.

### 3.1 Parent F723-LA-011 — writer-side atomicity versus read-side proof

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA011-01 | S00 §5.1 L194-L194 | Evidence registration, start-failure event, task-state event and task/attempt projections are required in the same write UoW. | NORMATIVE WRITER REQUIREMENT |
| F728-LA011-02 | S00 §5.1 L196-L203 | The existing write transaction uses one SQLite connection/transaction and immutable transaction-group facts, including identity, ordinal, purpose, count and sequence consistency. | NORMATIVE WRITER BASELINE |
| F728-LA011-03 | S00 §5.1 L203-L205 | Commit success is the visibility boundary; this writer guarantee does not itself establish a read-side verifier contract. | DESIGN DISTINCTION |
| F728-LA011-04 | S00 §5.2 L207-L211 | Declared read ports lack transaction-group lookup; Evidence has no transaction_id or registered_event_id field, and no such manifest field may be inferred or added by this packet. | READ CAPABILITY GAP / NO SCHEMA CHANGE |
| F728-LA011-05 | S00 §5.2 L213-L217 | Independent verification of transaction row, expected count, exact event membership, Evidence and projections is not yet specified; timestamps/separate reads are not substitutes. | BLOCKED READ PROOF |
| F728-LA011-06 | S00 §5.2 L219-L219 | TX-01 requires an existing-authority read contract for the committed UoW containing the required Evidence/event/state/projection facts; no manifest field may be added. | OPEN OWNER/READ CONTRACT GATE |
| F728-LA011-07 | S00 §5.2 L221-L221 | TX-02 requires deterministic handling of missing/incomplete transaction metadata, count/ordinal mismatch, absent expected event, projection mismatch, unavailable database and corrupt ledger. | OPEN FAILURE-DISPOSITION GATE |

### 3.2 Parent F723-LA-015 — event outcome, Evidence status and fail-closed distinctions

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA015-01 | S00 §8.1 L293-L296 | LN-SEM-1 is the bounded semantic candidate: exact Host start-failure fact and same-task association. | DESIGN CANDIDATE ONLY |
| F728-LA015-02 | S00 §8.1 L297-L299 | The candidate requires unique resolution of the exact Host-authored event and its Evidence reference. | DESIGN REQUIREMENT |
| F728-LA015-03 | S00 §8.1 L300-L302 | The Evidence record must be immutable, Launch/native_host, and carry task_id plus execution_attempt_id. | DESIGN REQUIREMENT |
| F728-LA015-04 | S00 §8.1 L303-L304 | The exact Attempt must resolve to the same task, and event task/attempt identifiers must agree with Evidence. | DESIGN REQUIREMENT |
| F728-LA015-05 | S00 §8.1 L305-L306 | Event trigger semantics and all required authoritative, unique, available, version-compatible lookup inputs must be satisfied. | DESIGN REQUIREMENT |
| F728-LA015-06 | S00 §8.1 L308-L308 | LN-SEM-1 is not an executable check, profile, registry entry or implementation authorization. | NON-AUTHORIZATION |
| F728-LA015-07 | S00 §8.2 L312-L312 | Event outcome=verified means the event satisfies its trigger contract; it does not set Evidence.verification_status=verified. | STATUS DISTINCTION |
| F728-LA015-08 | S00 §8.2 L314-L314 | Evidence initial status remains unverified; verified requires every check in a separately approved per-type profile. | PROFILE GATE BLOCKED |
| F728-LA015-09 | S00 §8.2 L316-L318 | Persisted rejected and semantic failed are not silently normalized; VS-01 must be resolved before status writer/verifier implementation. | BLOCKED / NO STATUS WRITE |
| F728-LA015-10 | S00 §8.3 L322-L327 | Missing event, missing/unavailable Evidence or Attempt, foreign-task association and ambiguous event resolution have distinct non-pass dispositions; no latest/first/closest selection. | FAIL-CLOSED REQUIREMENT |
| F728-LA015-11 | S00 §8.3 L328-L332 | Uncertain process creation remains UNKNOWN/RECOVERY_REQUIRED; unsupported versions remain unverified; corrupt/incomplete ledger cannot pass; caller/Extension/DOM/Executor/imported claims and source label alone are insufficient. | FAIL-CLOSED REQUIREMENT |
| F728-LA015-12 | S00 §8.3 L334-L334 | No new conflict event, ReasonCode or status value is introduced by this contract. | NO VOCABULARY EXPANSION |

### 3.3 Parent F723-LA-026 — Host session, version domains, historical compatibility and durable observation

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA026-01 | S02 §3.4 L147-L147 | host_session_id is required in the execution.start_failed@1 event envelope. | CLOSED DESIGN |
| F728-LA026-02 | S02 §3.4 L148-L151 | host_session_id is not Evidence association; no HostSessionRepository or session lifecycle query is implied. | CLOSED DESIGN / NO EXTRA READER |
| F728-LA026-03 | S02 §3.4 L153-L153 | Any future session lifecycle validation requires a new owner decision, authoritative source, consistency and failure semantics. | NEW DECISION REQUIRED |
| F728-LA026-04 | S02 §3.5 L157-L164 | Event schema version and Evidence record/profile version are distinct; event @1 does not allocate or imply record/profile/check/verifier version or new persisted fields. | CLOSED DESIGN / NO VERSION INFERENCE |
| F728-LA026-05 | S02 §3.5 L166-L171 | Historical verification requires an owning format contract for identity, supported formats, profile compatibility, unsupported/malformed handling and verifier availability over retention. | BLOCKED OWNER CONTRACT |
| F728-LA026-06 | S02 §3.5 L173-L179 | Unsupported/uninterpretable records remain unverified; no guessed newer parser, automatic migration, rewrite or reclassification. | FAIL-CLOSED HISTORICAL RULE |
| F728-LA026-07 | S02 §3.6 L183-L191 | failed and rejected are not aliases; event outcome=verified is not Evidence verified; process-start failure is not Evidence verification failure. | STATUS DISTINCTION |
| F728-LA026-08 | S02 §3.6 L193-L201 | Any status mapping requires an authoritative owner decision covering meanings, mapping, actors, transitions, unavailable/ambiguous inputs and projection compatibility; initial status remains unverified. | VS-01 BLOCKED / NO WRITE |
| F728-LA026-09 | S02 §3.7 L207-L213 | The trigger remains explicit Host observation of process-creation API failure and process non-creation; the event payload fields remain the exact existing fields. | NORMATIVE TRIGGER/PAYLOAD |
| F728-LA026-10 | S02 §3.7 L215-L216 | The event envelope continues to require task_id, execution_attempt_id and host_session_id. | NORMATIVE EVENT ENVELOPE |
| F728-LA026-11 | S02 §3.7 L217-L224 | Host owner contract must define observer, definitive OS/API failure, non-creation proof, uncertain/crash/permission cases, any durable observation/binding, immutability/retention/lookup and later revalidation. | LA-01 BLOCKED |
| F728-LA026-12 | S02 §3.7 L226-L228 | The owner requirement is not approval for a new table, event, payload, log, byte store or repository method; independent durable revalidation remains blocked. | NON-AUTHORIZATION |

### 3.4 Parent F723-LA-032 — read-side capability gaps and owner register

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA032-01 | S05 §3.2 L67-L70 | Stable SQLite snapshot establishment point, lifetime and invalidation visibility are not fully specified by the existing M2.9.3 text. | OPEN |
| F728-LA032-02 | S05 §3.2 L71-L73 | Read-only Evidence/Attempt readers and AuditEventRepository enlistment in RO-UoW are not established. | OPEN |
| F728-LA032-03 | S05 §3.2 L72-L72 | Exact immutable Task revision/binding read capability is not established by TaskRecord.get alone. | OPEN |
| F728-LA032-04 | S05 §3.2 L74-L76 | Same-snapshot ledger head/transaction metadata reads, connection escape prevention and observable complete-read termination are not established. | OPEN |
| F728-LA032-05 | S05 §3.2 L78-L78 | Read-only connection/query_only does not by itself prove snapshot boundary, cross-repository snapshot identity or read-set completeness. | DESIGN LIMITATION |
| F728-LA032-06 | S05 §6 L127-L128 | G-01/G-02: preserve separate read-only ports; adapter proof is required that all required readers share one SQLite connection. | CLOSED BASELINE / ADAPTER PROOF PARTIAL |
| F728-LA032-07 | S05 §6 L129-L129 | G-03: define snapshot establishment, stable lifetime, invalidation and concurrent-commit visibility. | OPEN |
| F728-LA032-08 | S05 §6 L130-L132 | G-04/G-05/G-06: define read-only Evidence, Attempt and exact Task revision/binding capabilities. | OPEN |
| F728-LA032-09 | S05 §6 L133-L134 | G-07/G-08: enlist event reader and capture ledger head from the same snapshot. | OPEN |
| F728-LA032-10 | S05 §6 L135-L135 | G-09: define bounded complete event pagination, ordering, no-skip, terminal, page validation and failure semantics. | OPEN |
| F728-LA032-11 | S05 §6 L136-L137 | G-10/G-11: read transaction-group metadata and prove exact event-to-group membership within the same snapshot. | OPEN |
| F728-LA032-12 | S05 §6 L138-L138 | G-12: prove captured head/final event/hash continuity and distinguish contradiction from unreadable proof. | OPEN |
| F728-LA032-13 | S05 §6 L139-L139 | G-13: each required projection needs source alignment, or the predicate must explicitly exclude it. | PARTIAL |
| F728-LA032-14 | S05 §6 L140-L140 | G-14: make snapshot invalidation observable; never convert invalidation/read failure to MISSING or terminal page. | OPEN |
| F728-LA032-15 | S05 §6 L141-L141 | G-15: adapter-level SQLite integration evidence is required for snapshot behavior and concurrent commits. | OPEN |
| F728-LA032-16 | S05 §6 L142-L144 | G-16: map every predicate clause to an owning reader, same-snapshot requirement and fail-closed disposition; similarly named tables/writers do not close gaps. | PARTIAL |

### 3.5 Parent F723-LA-033 — ledger head, complete prefix and transaction-group proof

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA033-01 | S06 §4.1 L62-L69 | Capture sequence, hash, genesis and required profile metadata as one logical head after snapshot establishment; do not use cache, prior UoW or second connection. | CONTRACT REQUIREMENT |
| F728-LA033-02 | S06 §4.2 L71-L75 | Empty ledger requires sequence zero and configured genesis hash; contradictory head is not valid absence. | CONTRACT REQUIREMENT |
| F728-LA033-03 | S06 §4.3 L77-L81 | Captured head is immutable; later commits cannot enter pages; inability to prove shared snapshot or any invalidation prevents success. | CONTRACT REQUIREMENT |
| F728-LA033-04 | S06 §5.1 L87-L93 | Scan the complete prefix from sequence 1 through captured head; never stop early; read_after alone does not prove completeness or snapshot consistency. | CONTRACT REQUIREMENT |
| F728-LA033-05 | S06 §5.2 L97-L107 | Validate first sequence, strict continuity/order, no duplicates/skips, upper bound, advancing continuation, final sequence and final hash. | CONTRACT REQUIREMENT |
| F728-LA033-06 | S06 §5.2 L109-L109 | Do not silently sort, deduplicate, fill gaps or retry only a defective page while treating the original scan as complete. | CONTRACT REQUIREMENT |
| F728-LA033-07 | S06 §5.3 L111-L115 | Successful termination requires reading the captured-head event; early empty/end-of-data is incomplete, and short page is complete only at exact head. | CONTRACT REQUIREMENT |
| F728-LA033-08 | S06 §5.4 L117-L121 | Page limits are not fixed here; mechanism must be deterministic and prove exact-once coverage; first/latest/nearby/early-stop match selection is prohibited. | CONTRACT REQUIREMENT |
| F728-LA033-09 | S06 §6.1 L127-L137 | Existing transaction group semantics include identity/purpose/count/sequence interval/ordinal/time and atomic membership; this work validates but does not alter representation. | EXISTING WRITE CONTRACT |
| F728-LA033-10 | S06 §6.2 L139-L151 | Every observed group requires same-snapshot metadata sufficient to verify identity, purpose, expected count, sequence bounds, time and actual membership. | READ CAPABILITY REQUIRED |
| F728-LA033-11 | S06 §6.3 L153-L165 | Validate unique transaction row, every interval event's membership, exact count, contiguous ordinals/sequences, matching min/max/interval, consistent shared metadata, no orphan/partial group. | CONTRACT REQUIREMENT |
| F728-LA033-12 | S06 §6.3 L167-L167 | A group extending beyond captured head is an integrity contradiction; a partial group is not accepted as complete. | CONTRACT REQUIREMENT |
| F728-LA033-13 | S06 §6.4 L169-L173 | Each event must belong to exactly one validated group with matching identity/ordinal/sequence; timestamp or adjacency alone cannot prove membership. | CONTRACT REQUIREMENT |

### 3.6 Parent F723-LA-034 — hash chain, profile and head integrity

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA034-01 | S06 §7.1 L177-L187 | Validate sequence continuity, genesis linkage, previous-hash linkage, recomputed event hash and final head agreement under the existing profile. | CONTRACT REQUIREMENT |
| F728-LA034-02 | S06 §7.2 L189-L198 | Read all required profile-range metadata from the same snapshot; ranges begin at 1, increase strictly and select by existing sequence convention. | READ/CONTRACT REQUIREMENT |
| F728-LA034-03 | S06 §7.2 L194-L198 | Every profile must be Host-supported; profile representations and current/latest metadata must agree; no unsupported profile may be interpreted using the current algorithm. | CONTRACT REQUIREMENT |
| F728-LA034-04 | S06 §7.2 L200-L200 | Missing/malformed/conflicting/unsupported profile metadata blocks success; distinguish established contradiction (FAIL) from inability to read/interpret (UNVERIFIABLE). | FAILURE CLASSIFICATION |
| F728-LA034-05 | S06 §7.3 L204-L206 | Final scanned event sequence and hash must agree with both captured head components. | CONTRACT REQUIREMENT |
| F728-LA034-06 | S06 §7.1 L187-L187 | Hash/profile/head verification is a read-side proof over the captured snapshot, not authority to change the owning hash algorithm or metadata representation. | SCOPE PRESERVATION |

### 3.7 Parent F723-LA-035 — RO-UoW invariants, lifecycle, enlistment and capability separation

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA035-01 | S07 §4 L71-L73 | One verification attempt enters exactly one RO-UoW, one Infrastructure-owned connection and one stable snapshot. | CONTRACT REQUIREMENT |
| F728-LA035-02 | S07 §4 L74-L76 | No authoritative fact is captured before snapshot establishment; head follows establishment; every predicate-required reader is enlisted. | CONTRACT REQUIREMENT |
| F728-LA035-03 | S07 §4 L77-L80 | Verifier has read-only capability only; no second connection, transaction, snapshot, out-of-band read, lazy mutation or mixed snapshot. | CONTRACT REQUIREMENT |
| F728-LA035-04 | S07 §4 L81-L84 | Failed/incomplete/unsupported/invalidated reads are not absence; no cross-attempt reuse, nested UoW or unbounded snapshot lifetime. | CONTRACT REQUIREMENT |
| F728-LA035-05 | S07 §5.1 L90-L96 | Application obtains UoW from injected factory; entry must provide a usable active context or fail before reads; partial initialization is never usable. | CONTRACT REQUIREMENT |
| F728-LA035-06 | S07 §5.2 L100-L112 | Adapter must identify the exact snapshot-establishment operation and prove subsequent enlisted reads share it; connection creation/query_only alone is insufficient. | ADAPTER CONTRACT OPEN |
| F728-LA035-07 | S07 §5.3 L116-L123 | All enlisted readers retain one logical view through the complete read set; no refresh/swap; UoW does not span user/network/process waits. | CONTRACT REQUIREMENT |
| F728-LA035-08 | S07 §5.4 L127-L131 | Normal exit releases snapshot/connection; no commit/write event; cleanup exception/failure cannot be swallowed or followed by success. | CONTRACT REQUIREMENT |
| F728-LA035-09 | S07 §5.5 L135-L142 | Invalidation is observable; after invalidation discard all prior reads and restart only in a new UoW. | ADAPTER PROOF OPEN |
| F728-LA035-10 | S07 §6.1 L148-L158 | Every reader is bound to its owning UoW; it cannot escape, reconnect, independently close the connection or remain usable after exit. | ADAPTER CONTRACT OPEN |
| F728-LA035-11 | S07 §6.2 L162-L171 | Adapter prevents/detects factory, helper, lazy-load, cached-connection and reconnect escapes; actual adapter evidence is required. | ADAPTER PROOF OPEN |
| F728-LA035-12 | S07 §6.3 L175-L182 | Verifier receives no writable repository/UoW/factory, raw connection, SQL/cursor or repair/write service. | CONTRACT REQUIREMENT |
| F728-LA035-13 | S07 §6.3 L184-L184 | Read-only event reader is separate from writable AuditEventRepository; read_after on writable interface does not authorize exposing it to verifier. | CONTRACT REQUIREMENT |
| F728-LA035-14 | S07 §7 L188-L203 | Required read-set capabilities are predicate-driven; table lists Task, exact revision/binding, Evidence, Attempt, events, head, groups, profiles, projections and conditional legacy results. | READ-SET BASELINE; NOT ALL EXPOSED |

### 3.8 Parent F723-LA-036 — orchestration, completeness, absence, errors and retry

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA036-01 | S07 §8 L245-L254 | Application orchestration begins with one UoW, confirms snapshot, captures head, reads all required facts, validates, classifies only after completion and includes close result. | CONTRACT REQUIREMENT |
| F728-LA036-02 | S07 §8 L256-L258 | Logical order is not a prescribed SQL/API order; every predicate clause must have an authoritative reader and completed read. | CONTRACT REQUIREMENT |
| F728-LA036-03 | S07 §8 L260-L267 | Success requires active valid UoW, same-snapshot reads, complete ledger/group/hash proof, exact association/event checks, required projection alignment and no unhandled failure. | SUCCESS PRECONDITIONS |
| F728-LA036-04 | S07 §9.1 L273-L279 | A valid absent value requires active valid snapshot, successful enlisted read, owner-defined absence and predicate-defined meaning; absence from one lookup is not ledger completeness. | ABSENCE RULE |
| F728-LA036-05 | S07 §9.2 L283-L295 | Connection/read/timeout/schema/malformed/escape/invalidation/early-pagination/UoW/group/profile failures are not absence and cannot become None, empty, MISSING, zero matches or terminal page. | FAILURE IS NOT ABSENCE |
| F728-LA036-06 | S07 §9.3 L299-L303 | FAIL is a positively established persisted contradiction; UNVERIFIABLE is inability to complete required proof; neither can map to PASS. | FAILURE TAXONOMY |
| F728-LA036-07 | S07 §9.3 L305-L305 | Non-ledger record dispositions remain with the owning repository/predicate contract; no new domain error codes are invented. | AUTHORITY BOUNDARY |
| F728-LA036-08 | S07 §9.4 L309-L314 | Retry discards prior UoW, records, pages, cursors, head, candidates and integrity results; it restarts the complete read set in a new UoW/snapshot. | RETRY REQUIREMENT |
| F728-LA036-09 | S07 §9.4 L316-L316 | A retry is a new verification attempt, not continuation or repair of a failed read set. | RETRY REQUIREMENT |
| F728-LA036-10 | S07 §8 L258-L258 | Missing reader, unsupported fact, omitted read or unknown predicate dependency is not “not applicable.” | COMPLETENESS REQUIREMENT |

### 3.9 Parent F723-LA-037 — projection source alignment

| Child ID | Exact source anchor | Independent proposition / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA037-01 | S08 §3.2 L70-L77 | A projection is derived state; its cursor identifies the last consumed authoritative event and cannot establish its own correctness. | CONTRACT REQUIREMENT |
| F728-LA037-02 | S08 §4.1 L94-L102 | A projection cursor event must exist in the authoritative ledger and match its event_id/sequence; it must be causally relevant to that aggregate. | CONTRACT REQUIREMENT |
| F728-LA037-03 | S08 §4.1 L100-L102 | A projection cannot borrow another aggregate's cursor or infer ownership from timestamps, similar IDs or adjacent sequences. | CONTRACT REQUIREMENT |
| F728-LA037-04 | S08 §4.2 L106-L113 | last_event_id and last_sequence_no must identify the same real event, within captured head, monotonic and supported; cursor is not a projection version. | CONTRACT REQUIREMENT |
| F728-LA037-05 | S08 §4.3 L117-L125 | Projection correctness requires authoritative aggregate history, schema validation, existing reducer/state-machine order, last relevant event and stored-state/cursor comparison. | CONTRACT REQUIREMENT |
| F728-LA037-06 | S08 §4.3 L125-L127 | Reducers cannot sort by occurred_at_utc, skip unsupported events or ignore failed transitions; only projections actually required by predicate need source proof. | CONTRACT REQUIREMENT |
| F728-LA037-07 | S08 §4.4 L129-L133 | Projection row, head, events and integrity metadata must be read in one RO-UoW snapshot; otherwise projection is UNVERIFIABLE. | CONTRACT REQUIREMENT |
| F728-LA037-08 | S08 §4.5 L135-L143 | Missing projection does not prove aggregate/event absence; only predicate may define valid absence; no projection absence becomes “no event exists.” | FAIL-CLOSED REQUIREMENT |

### 3.10 Parent F723-LA-039 — predicate clause-to-reader requirements P-01 through P-20

Each P-row is a separate predicate/read obligation. The source table row is the exact anchor. This register preserves the existing P identifiers; it does not create a new predicate or approve an implementation.

| Child ID | Exact source anchor | Independent predicate obligation |
|---|---|---|
| F728-LA039-P01 | S09 §3 L43-L43 | P-01: exact immutable Evidence identity/type/source; unsupported format is UNVERIFIABLE. |
| F728-LA039-P02 | S09 §3 L44-L44 | P-02: exact Evidence task_id and execution_attempt_id association; no timestamp/projection inference. |
| F728-LA039-P03 | S09 §3 L45-L45 | P-03: exact Attempt identity and same-task relationship; no substitute attempt. |
| F728-LA039-P04 | S09 §3 L46-L46 | P-04: exact Task identity and Evidence/Attempt/event task equality. |
| F728-LA039-P05 | S09 §3 L47-L47 | P-05: exact revision/binding read only if an already-approved clause requires it; do not infer or add predicate. |
| F728-LA039-P06 | S09 §3 L48-L48 | P-06: exact event type/version; unsupported schema is not reinterpreted. |
| F728-LA039-P07 | S09 §3 L49-L49 | P-07: Host-authored event authority; caller/Extension/DOM/Executor/imported claim cannot qualify. |
| F728-LA039-P08 | S09 §3 L50-L50 | P-08: payload evidence_id exactly equals requested Evidence ID; only complete valid scan can establish no match. |
| F728-LA039-P09 | S09 §3 L51-L51 | P-09: event task/attempt association matches Evidence; host_session_id is envelope context, not Evidence association. |
| F728-LA039-P10 | S09 §3 L52-L52 | P-10: exact existing payload semantics and supported schema validation. |
| F728-LA039-P11 | S09 §3 L53-L53 | P-11: complete prefix scan and uniqueness classification only after full scan. |
| F728-LA039-P12 | S09 §3 L54-L54 | P-12: captured ledger head/genesis/profile metadata from same snapshot and final-event agreement. |
| F728-LA039-P13 | S09 §3 L55-L55 | P-13: exact transaction metadata and complete membership proof for every group. |
| F728-LA039-P14 | S09 §3 L56-L56 | P-14: validate existing required event identities/causal references; no timestamp/adjacency/task-only inference. |
| F728-LA039-P15 | S09 §3 L57-L57 | P-15: event hash-chain and applicable profile validation. |
| F728-LA039-P16 | S09 §3 L58-L58 | P-16: Evidence registration relationship via existing event/transaction facts; do not equate content_digest and event evidence_digest. |
| F728-LA039-P17 | S09 §3 L59-L59 | P-17: one active RO-UoW, one connection, one stable snapshot; no escape/nesting/cache/lazy write. |
| F728-LA039-P18 | S09 §3 L60-L60 | P-18: projections do not establish Launch event matching/uniqueness; separate projection use needs approval and source proof. |
| F728-LA039-P19 | S09 §3 L61-L61 | P-19: separate read-only capabilities; no append/update/commit/status write/rebuild/repair/migration. |
| F728-LA039-P20 | S09 §3 L62-L62 | P-20: cleanup/invalidation failure discards all read state; retry repeats full set in a new UoW. |

### 3.11 Parent F723-LA-041 — four independent owner gates

| Child ID | Exact source anchor | Independent owner deliverable / acceptance condition | Current disposition |
|---|---|---|---|
| F728-LA041-LA01 | S11 §3 LA-01 L52-L96 | Host Launch Adapter owner must provide or explicitly deny an independently durable, attempt/event-bound OS-call observation and revalidation contract; evidence must cover provenance, durability, read path, snapshot, failure and crash/concurrency boundaries. | BLOCKED |
| F728-LA041-LV01 | S11 §4 LV-01 L98-L127 | Evidence Record owner must identify existing authoritative format identity or explicitly state absence; separate event version from record/profile/check version; define deterministic bounded interpretation. | BLOCKED |
| F728-LA041-LV02 | S11 §5 LV-02 L129-L159 | Evidence Record owner must define supported/legacy/unknown/unsupported/malformed/unavailable/conflicting historical handling and any bounded legacy rule. | BLOCKED |
| F728-LA041-VS01 | S11 §6 VS-01 L161-L194 | Status owner must approve failed/rejected semantics and scope, preserve distinction from registration rejection and operation-level FAIL/UNVERIFIABLE, and define transition authority without implying writes. | BLOCKED |

The above four child rows separate the four owner gates. Their detailed acceptance conditions remain those of the cited source sections; the child IDs do not themselves satisfy any gate.

### 3.12 Parent F723-LA-043 — reconciled owner findings for LV-01, LV-02 and VS-01

| Child ID | Exact source anchor | Independent reconciled finding | Current disposition |
|---|---|---|---|
| F728-LA043-01 | S12 §5.1 L105-L120 | Existing Evidence DDL fields do not include schema_version, record_version, profile_id or check_id; event schema version is distinct. | FORMAT AUTHORITY ABSENT |
| F728-LA043-02 | S12 §5.2 L122-L125 | No positive Evidence record-format identity/version authority or persisted version field was found. | NOT ESTABLISHED |
| F728-LA043-03 | S12 §5.3 L128-L134 | Existing decision closes only the question that event schema v1 cannot be reused as Evidence record version 1; it does not establish a versioned record contract. | SEMANTIC DECISION ONLY |
| F728-LA043-04 | S12 §6.1 L138-L153 | General fail-closed rules distinguish unsupported/uninterpretable records but do not supply a complete Launch historical compatibility matrix. | PARTIAL / BLOCKED |
| F728-LA043-05 | S12 §6.3 L155-L161 | Unknown/unsupported/uninterpretable formats remain unverified/UNVERIFIABLE; no rewrite, backfill, migration or inferred version. | CONSERVATIVE RULE |
| F728-LA043-06 | S12 §7.1 L165-L177 | AUTH-30.6 semantic failed and M2.9.2 persisted rejected remain distinct; initial status remains unverified; no per-type profile/check is assigned. | NO MAPPING |
| F728-LA043-07 | S12 §7.2 L179-L182 | No approved mapping or transition graph authorizes a persisted status transition. | NOT ESTABLISHED |
| F728-LA043-08 | S12 §7.3 L183-L187 | Explicit no-synonym decision closes semantic equivalence only; it does not close implementation readiness or authorize status writes. | SEMANTICALLY CLOSED / IMPLEMENTATION BLOCKED |

### 3.13 Parent F723-LA-045 — O-01 through O-07 Host owner evidence request

| Child ID | Exact source anchor | Independent owner response requirement | Current disposition |
|---|---|---|---|
| F728-LA045-01 | S14 §3 O-01 L48-L53 | O-01: identify production process-creation adapter and immutable repository/commit/source/call boundary/deployed version, or declare absence within a stated boundary. | RESPONSE NOT RECEIVED |
| F728-LA045-02 | S14 §3 O-01 L54-L54 | O-01: distinguish production implementation from prototype, test, example, plan or documentation. | RESPONSE NOT RECEIVED |
| F728-LA045-03 | S14 §3 O-02 L55-L60 | O-02: evidence exact OS API return/error capture at the call boundary and distinguish it from later assertion/log reconstruction, or declare absence. | RESPONSE NOT RECEIVED |
| F728-LA045-04 | S14 §3 O-03 L62-L68 | O-03: evidence independent durability, persistence/commit boundary and post-session read path; state explicitly if event is the only surviving record. | RESPONSE NOT RECEIVED |
| F728-LA045-05 | S14 §3 O-04 L70-L78 | O-04: bind any existing observation to exact task, attempt and Host identity/context without changing approved Evidence association or promoting host_session_id. | RESPONSE NOT RECEIVED |
| F728-LA045-06 | S14 §3 O-05 L80-L92 | O-05: provide existing behavior for explicit failure, success, uncertainty, capture exception, Host crash, persistence/commit failure, duplicate attempts and unavailable/corrupt/partial/conflicting reads. | RESPONSE NOT RECEIVED |
| F728-LA045-07 | S14 §3 O-06 L94-L103 | O-06: identify existing retention/deletion, format/version, compatibility, historical decoding and integrity/authenticity authority; no inferred version or TTL. | RESPONSE NOT RECEIVED |
| F728-LA045-08 | S14 §3 O-07 L105-L111 | O-07: prove observation can be read in the approved read-only UoW/snapshot without write/repair/rebuild capability, or state the existing boundary and absence of approved contract. | RESPONSE NOT RECEIVED |
| F728-LA045-09 | S14 §4 L115-L128 | An EXISTS—EVIDENCED response requires immutable repository/release identity, source/call boundary, exact capture, binding, durability, independent read, crash/concurrency, retention/format, read-only proof and limitations. | ACCEPTANCE STANDARD |
| F728-LA045-10 | S14 §4 L130-L137 | A DOES NOT EXIST owner declaration must identify owner role/boundary, O-items absent, partial/prototype limits, reviewed evidence and accountable owner/date; no signature or owner is fabricated. | ACCEPTANCE STANDARD |
| F728-LA045-11 | S14 §5 L141-L154 | Until response and provenance review, capability states remain NOT IDENTIFIED/NOT EVIDENCED; these are evidence states, not an owner declaration of non-existence. | CURRENT FACTUAL DISPOSITION |
| F728-LA045-12 | S14 §5 L156-L158 | UNKNOWN/incomplete response leaves LA-01 blocked; even a valid absence declaration does not close LA-01 or authorize replacement design. | GATE PRESERVATION |
| F728-LA045-13 | S14 §6 L162-L169 | Event alone, hash-chain/SQLite atomicity, PID absence/enumeration, user/caller/Extension/Executor statements, imported logs and future/test-only recovery designs are prohibited substitutes. | NON-SUBSTITUTION RULE |
| F728-LA045-14 | S14 §6 L171-L176 | Owner request authorizes no new schema/storage/API/event/field/retention/version, association/predicate/status change, process/Executor action, production side effect, implementation, test or PR promotion. | NON-AUTHORIZATION |
| F728-LA045-15 | S14 §7 L180-L186 | LA-01 remains BLOCKED; response not received/verified; Launch verification not ready; Executors disabled and PR #102 Open/Draft/Unmerged. | CURRENT GATE STATE |

## 4. Child-edge classification and Trace-ID ruling

| Edge family | F7.28 disposition |
|---|---|
| Child → exact source Blob SHA/line anchor | `EXACT_SOURCE_ANCHOR` for every child row in §3 |
| Child → historical F723-LA parent | `EXPLICIT_DEPENDENCY`; parent IDs remain parent identifiers |
| Child → FDR rule | `UNRESOLVED` unless an exact rule-level edge is separately demonstrated |
| Child → TV/F6 vector subcase | `UNRESOLVED`; broad vector-family references are not exact subcase coverage |
| Child → owner response/adapter artifact | `UNRESOLVED` where the source explicitly records absence or non-receipt |
| Child → direct Trace ID | **NONE ESTABLISHED** |

No child identifier is promoted to a Trace ID. No inferred FDR/TV/F6 mapping is created from subject-matter similarity.

## 5. Coverage and acceptance accounting

- Grouped parent rows in scope: 13.
- Child rows recorded in §3: 7 + 12 + 12 + 16 + 13 + 6 + 14 + 10 + 8 + 20 + 4 + 8 + 15 = 145 child references.
- These 145 child references are the bounded decomposition of the 13 selected parent rows, not the complete AUTH-31 claim universe.
- A child row can describe a requirement that is already normative while its adapter/owner proof remains absent. Normative design closure is not implementation conformance.
- No complete FDR/vector/Trace-ID child-edge inventory is established.
- The full AUTH-31 source/claim denominator and required-edge denominator remain **UNKNOWN**.

## 6. Preserved authority and safety boundaries

- PR01-E Evidence verification exit remains **NOT PASSED**.
- Launch remains the sole narrow admitted source/event/association case; Launch verification remains **NOT READY / BLOCKED** and LA-01 remains BLOCKED.
- Request and Policy remain NOT ADMITTED / BLOCKED.
- No Authorization, Runtime, Result, Mock or Import positive admission is created.
- No Evidence record version, compatibility decoder, Profile, Check, verifier or ReasonCode identifier is allocated.
- No Evidence schema, manifest, source/association matrix, traceability index, FDR, vector, fixture, test, CI or runtime artifact is modified.
- No new owner evidence, durable Host observation, adapter conformance, read-side capability or executable proof is claimed.
- No process creation/enumeration, production credential, filesystem/network action, Executor activation or production side effect is authorized.
- All Executors remain disabled; `execution_enabled=false` remains unchanged.
- PR #102 remains Open / Draft / Unmerged.

## 7. Result and next stage

**F7.28 result: CHILD-LEVEL SOURCE DECOMPOSITION RECORDED; INDEPENDENT ACCEPTANCE NOT CLAIMED.**

Completed:
1. Re-fetched and pinned the exact source revisions used for all 13 grouped F7.23 parents.
2. Decomposed writer/read-side, status, session/version, ledger, RO-UoW, projection, predicate and owner-evidence requirements into separately identified child rows.
3. Anchored each child to a specific source line or table row.
4. Separated normative requirements from absent owner/adapter evidence and preserved the existing blocked states.
5. Preserved the absence of direct per-atom Trace IDs and exact FDR/vector-subcase edges.

Still open:
1. Independently validate the semantic atomicity of every child against the full paragraph/list/table-row context; a single source row may still contain multiple independently testable predicates.
2. Reconcile the 145 child references to F2/F3/F4 index records, FDR rules and exact F5/F6 test-vector subcases without inference.
3. Complete F7.24 Request/Policy grouped-parent child atomization.
4. Reconfirm all owner/adapter evidence states if a genuine attributable owner response or new authoritative source is later supplied.

Recommended next stage: **PR01-F.7.29 — F7.28 Independent Child-Atom Atomicity and Exact Anchor Audit**. Continue documentation-only; do not change source contracts, index/schema, fixtures, tests, CI or runtime, and do not promote PR01-E or PR #102.

---

Documentation-only child-atomization record. No implementation, admission, allocation, execution, readiness promotion, production side effect or merge is authorized.
