# PR01-F.7.30 — F7.28 Compound Child-Atom Remediation and Anchor Precision Register

- Workstream: WP01 / PR01-F — Contract Integration and Traceability
- Target: PR #102 Draft branch, `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent audit: PR01-F.7.29
- Decomposition baseline: PR01-F.7.28
- Scope: remediation of compound F7.28 children, corrected source anchors, child-of-child identity rules, and acceptance/edge accounting
- Change class: documentation-only remediation register
- Result: **REMEDIATION PLAN RECORDED — CHILD-OF-CHILD ATOMS NOT YET INDEPENDENTLY ACCEPTED**

## 1. Purpose and controlling interpretation

F7.29 rejected the assumption that 145 F7.28 child references are 145 atomic claims. F7.30 converts the F7.29 findings into a deterministic child-of-child remediation register.

This document:
1. preserves every existing F723-LA parent and F728 child identifier;
2. defines proposed F730 atom identifiers for independently assessable propositions within each compound child;
3. separates normative requirements, owner deliverables, failure dispositions, prohibitions and current evidence states;
4. records the two corrected anchors and one scope-narrowing correction;
5. defines a strict acceptance rule for each proposed atom.

**Important:** F730 identifiers are remediation identifiers, not Trace IDs, Profile IDs, Check IDs, verifier IDs, ReasonCodes, FDR IDs or TV/F6 vector IDs. A proposed atom is not accepted merely because it has been named. The inherited source anchor remains provisional until the atom's exact supporting sentence/list item/table cell is re-fetched and verified. No new authority or implementation fact is created.

## 2. Re-fetched source revision pins

All ten source documents used by F7.28/F7.29 were fetched again from the exact PR #102 branch for this register. All ten Blob SHAs match the F7.28 pins.

| Source | Blob SHA | Lines | F7.28 rows |
|---|---|---:|---:|
| S00 | `c814f62999ffa54543e7482d29720d357b9b2afb` | 467 | 19 |
| S02 | `4741e1c449be60f135adb7998f785ed33e077c64` | 297 | 12 |
| S05 | `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` | 261 | 16 |
| S06 | `edeebe3eb2853e4ecb39e063d83e3efd6f629f36` | 382 | 19 |
| S07 | `06430276611bdb9fa37254ca327e13c335419631` | 435 | 24 |
| S08 | `b177912ea1898ea6bfe451488848bd2c4550a128` | 408 | 8 |
| S09 | `f122956bb216726e7f873b0ed46b576ccc3e3be1` | 224 | 20 |
| S11 | `05341b67b0d5abf7545873c0041bab96daee6f57` | 268 | 4 |
| S12 | `b866861221d83e469f3386306cc4c24844a7f1ba` | 247 | 8 |
| S14 | `f1aa09756ae6989c8681f34c14b333ae83421e2b` | 191 | 15 |
| **Total** | **10/10 SHA matches** | | **145** |

The F7.29 audit artifact is pinned at Blob SHA `323669456737059a4f5bd4756d877ef5fab1519e`. The F7.28 baseline is pinned at Blob SHA `f57920191b4de36fee9accb42ab8c02b82c60d8b`.

## 3. Identifier and acceptance rules

### 3.1 Stable hierarchy

- Historical parent: `F723-LA-xxx`.
- Existing F7.28 child: `F728-LAxxx-nn`.
- Proposed child-of-child atom: `F730-LAxxx-nn-aa`, where `aa` is a two-digit sequence scoped to the existing F728 child.
- Existing F728 identifiers are retained as parent/navigation references. They are never recycled or silently redefined.
- In a table cell, the first proposed atom is written with its full identifier. Subsequent shorthand such as `-02-02` inherits the same `F730-LAxxx` prefix from the first full identifier in that cell; it is not a separate namespace.
- A parent child with only one proposition may remain a leaf after exact anchor review; it does not need an artificial F730 child.

### 3.2 Atomicity test

A proposed F730 atom is eligible for acceptance only if all are true:
1. it states one proposition or one independently observable obligation;
2. it has one unambiguous subject/owner and one bounded scope;
3. it has one independently assessable acceptance condition;
4. its source anchor directly states that proposition and is no broader than necessary;
5. its status is separate from other atoms (a sibling may be PASS/FAIL/UNVERIFIABLE/BLOCKED without forcing the same status);
6. its parent and sibling relationships are explicit;
7. its authority, FDR and TV/F6 edges are direct-source mappings, or explicitly UNRESOLVED.

Conjunctive clauses are not automatically compound if they form one indivisible predicate. Conversely, a sentence or source row containing several independently testable conditions must be split even if it has one grammatical subject.

### 3.3 Status vocabulary

- `PROPOSED`: decomposition target only.
- `ANCHOR_RECHECK_REQUIRED`: inherited source interval not yet narrowed to the atom.
- `ATOMICITY_REVIEW_REQUIRED`: wording still needs independent acceptance review.
- `BLOCKED_OWNER_EVIDENCE`: normative request exists, owner evidence absent.
- `UNRESOLVED_EDGE`: no exact Trace/FDR/TV/F6 edge established.
- `NOT_AUTHORIZED`: prohibited or outside the current scope.
- `ACCEPTED_ATOMIC`: may be used only after all §3.2 conditions are independently verified. No F730 atom is assigned this status in this document.

## 4. Corrected anchor register

| Existing child | Prior F7.28 anchor | F7.30 disposition | Exact correction |
|---|---|---|---|
| F728-LA026-01 | S02 §3.4 L147-L147 | Corrected | **S02 §3.4 L148-L148** — line 147 is only an introductory owner-decision phrase. |
| F728-LA045-02 | S14 §3 O-01 L54-L54 | Corrected | **S14 §3 O-01 L53-L53** — line 54 is blank; line 53 states the production-versus-prototype distinction. |
| F728-LA034-06 | S06 §7.1 L187-L187 | Narrowed | Retain only the no-redefinition/scope-preservation proposition at L187. Any captured-snapshot/read-side-proof proposition must become a separate atom with a separately verified exact source anchor. |

The two corrected lines were re-fetched in this stage. S02 line 148 is the event-envelope requirement; S14 line 53 is the production/prototype distinction. These corrections are source-anchor corrections only; they do not establish the corresponding owner capability or evidence.

## 5. Child-of-child decomposition register

The following tables define the proposed atomization targets. Each atom name is intentionally short and proposition-oriented. The inherited F728 source interval is a search starting point, not an accepted final anchor. For every atom, the next anchor review must inspect the full source paragraph/table context and narrow the interval to the exact sentence, bullet or cell.

### 5.1 F723-LA-011 — writer atomicity and read-side proof

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA011-02 | F730-LA011-02-01 writer connection/UoW count; -02-02 append-only/immutable store rule; -02-03 transaction identity metadata; -02-04 ordinal/group metadata; -02-05 transaction purpose; -02-06 count/sequence consistency; -02-07 projection enlistment; -02-08 commit visibility. |
| F728-LA011-04 | F730-LA011-04-01 transaction lookup/read-port availability; -04-02 physical Evidence linkage-column inventory; -04-03 no-new-field/non-authorization boundary. |
| F728-LA011-05 | F730-LA011-05-01 transaction-row proof; -05-02 expected-count proof; -05-03 event membership proof; -05-04 Evidence linkage proof; -05-05 projection proof boundary; -05-06 prohibited timestamp inference; -05-07 prohibited separate-read substitution. |
| F728-LA011-07 | F730-LA011-07-01 missing transaction metadata; -07-02 incomplete transaction metadata; -07-03 count/ordinal mismatch; -07-04 absent event; -07-05 projection mismatch; -07-06 unavailable database; -07-07 corrupt ledger. |

F728-LA011-01 and -06 remain leaf candidates, subject to exact anchor and direct authority-edge review.

### 5.2 F723-LA-015 — predicate and failure dispositions

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA015-02 | F730-LA015-02-01 unique event resolution; -02-02 unique Evidence-record resolution. |
| F728-LA015-03 | F730-LA015-03-01 record immutability; -03-02 Evidence type/source validation; -03-03 task association presence; -03-04 attempt association presence. |
| F728-LA015-04 | F730-LA015-04-01 Attempt belongs to the exact Task; -04-02 event Evidence identifier equals requested Evidence identifier. |
| F728-LA015-05 | F730-LA015-05-01 authoritative lookup source; -05-02 unique lookup result; -05-03 lookup availability; -05-04 supported version; -05-05 conditional transaction predicate approval; -05-06 conditional projection predicate approval. |
| F728-LA015-09 | F730-LA015-09-01 persisted vocabulary remains distinct; -09-02 prerequisite gate remains required. |
| F728-LA015-10 | F730-LA015-10-01 no matching event; -10-02 Evidence missing; -10-03 Evidence unavailable; -10-04 Attempt missing; -10-05 Attempt unavailable; -10-06 foreign-Task association; -10-07 ambiguous event. |
| F728-LA015-11 | F730-LA015-11-01 process-creation uncertainty; -11-02 unsupported version; -11-03 corrupt ledger; -11-04 incomplete ledger; -11-05 untrusted caller; -11-06 untrusted Extension/DOM/Executor/imported claim; -11-07 source-label insufficiency. |

F728-LA015-01, -06, -07, -08 and -12 remain leaf candidates. Where one listed failure class is itself a collection of distinct input origins or dispositions, atomization must continue until each sibling has an independently determinable result.

### 5.3 F723-LA-026 — session, version, status and Host observation

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA026-02 | F730-LA026-02-01 event-envelope field presence; -02-02 exclusion from Evidence association; -02-03 no lifecycle lookup requirement; -02-04 no implied repository/API capability. |
| F728-LA026-04 | F730-LA026-04-01 version-domain separation; -04-02 event schema version fact; -04-03 second event-version fact; -04-04 physical absence of schema_version; -04-05 physical absence of record_version; -04-06 physical absence of profile_id/check_id; -04-07 no field-addition authorization. |
| F728-LA026-05 | F730-LA026-05-01 authoritative format identity; -05-02 record-version authority; -05-03 compatibility authority; -05-04 unsupported-data disposition; -05-05 verifier/retention owner contract. |
| F728-LA026-06 | F730-LA026-06-01 unsupported interpretation; -06-02 parser compatibility boundary; -06-03 no inferred version; -06-04 no migration/rewrite/reclassification. |
| F728-LA026-07 | F730-LA026-07-01 failed/rejected distinction; -07-02 rejected/registration-rejection distinction; -07-03 operation FAIL distinction; -07-04 UNVERIFIABLE distinction. |
| F728-LA026-08 | F730-LA026-08-01 status meanings; -08-02 status mapping; -08-03 authorized actors; -08-04 transition rules; -08-05 unavailable/ambiguous inputs; -08-06 projection compatibility. |
| F728-LA026-09 | F730-LA026-09-01 trigger semantics; -09-02 payload-field preservation. |
| F728-LA026-11 | F730-LA026-11-01 observer identity; -11-02 definitive OS failure capture; -11-03 non-creation proof; -11-04 uncertainty handling; -11-05 crash/permission boundary; -11-06 durable task/attempt binding; -11-07 lifecycle/lookup; -11-08 later revalidation. |
| F728-LA026-12 | F730-LA026-12-01 non-authorization boundary; -12-02 current blocked disposition. |

F728-LA026-01 uses corrected S02 L148. F728-LA026-03 and -10 remain leaf candidates.

### 5.4 F723-LA-032 — capability gaps

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA032-02 | F730-LA032-02-01 Evidence/Attempt reader capability; -02-02 Task revision/binding capability; -02-03 AuditEventRepository enlistment capability. Its anchor must be narrowed to each corresponding source bullet. |
| F728-LA032-04 | F730-LA032-04-01 same-snapshot head/transaction reads; -04-02 connection-escape prevention; -04-03 complete-read termination. |
| F728-LA032-06 | F730-LA032-06-01 separate read-port capability; -06-02 one-connection adapter proof. |
| F728-LA032-08 | F730-LA032-08-01 Evidence reader; -08-02 Attempt reader; -08-03 exact Task revision/binding reader. |
| F728-LA032-09 | F730-LA032-09-01 event-reader enlistment; -09-02 ledger-head capture. |
| F728-LA032-11 | F730-LA032-11-01 transaction metadata read; -11-02 event-to-group membership proof. |
| F728-LA032-16 | F730-LA032-16-01 predicate-clause reader mapping; -16-02 same-snapshot requirement; -16-03 fail-closed disposition. |

F728-LA032-01, -03, -05, -07, -10, -12, -13, -14 and -15 remain leaf candidates pending exact source-context review.

### 5.5 F723-LA-033 — ledger head, prefix and transaction groups

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA033-01 | F730-LA033-01-01 captured head fields; -01-02 snapshot timing; -01-03 no cache/prior-UoW/second-connection assembly. |
| F728-LA033-02 | F730-LA033-02-01 empty-ledger sequence; -02-02 genesis hash; -02-03 profile/genesis metadata consistency. |
| F728-LA033-03 | F730-LA033-03-01 head immutability; -03-02 no later-commit contamination; -03-03 same-snapshot proof; -03-04 invalidation/read-failure disposition. |
| F728-LA033-04 | F730-LA033-04-01 complete-prefix range; -04-02 no early stop; -04-03 read_after interface insufficiency. |
| F728-LA033-05 | F730-LA033-05-01 sequence continuity; -05-02 strict ordering; -05-03 duplicate detection; -05-04 gap/skip detection; -05-05 captured upper bound; -05-06 continuation completeness; -05-07 terminal sequence; -05-08 terminal hash. |
| F728-LA033-07 | F730-LA033-07-01 captured-head termination; -07-02 premature empty page; -07-03 short-page handling. |
| F728-LA033-08 | F730-LA033-08-01 no fixed numeric page limit; -08-02 deterministic progress; -08-03 exact-once coverage; -08-04 prohibited match-selection optimization. |
| F728-LA033-09 | F730-LA033-09-01 transaction identity; -09-02 purpose; -09-03 expected count; -09-04 sequence range; -09-05 ordinal; -09-06 timestamp; -09-07 atomicity; -09-08 non-modification boundary. |
| F728-LA033-10 | F730-LA033-10-01 transaction identity; -10-02 purpose; -10-03 expected count; -10-04 sequence bounds; -10-05 timestamp; -10-06 event membership. |
| F728-LA033-11 | F730-LA033-11-01 transaction identity agreement; -11-02 purpose agreement; -11-03 expected-count agreement; -11-04 ordinal uniqueness; -11-05 ordinal continuity; -11-06 sequence-range agreement; -11-07 event membership; -11-08 no foreign member; -11-09 no duplicate member; -11-10 atomic group completeness. |
| F728-LA033-13 | F730-LA033-13-01 exactly-one-group membership; -13-02 metadata agreement; -13-03 no adjacency inference; -13-04 no timestamp inference. |

F728-LA033-06 and -12 remain leaf candidates. All listed compound children require exact bullet/table-cell anchors after the final atom wording is fixed.

### 5.6 F723-LA-034 — hash chain and profile metadata

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA034-01 | F730-LA034-01-01 sequence continuity; -01-02 genesis linkage; -01-03 previous-hash linkage; -01-04 event-hash recomputation; -01-05 profile support; -01-06 captured-head agreement. |
| F728-LA034-02 | F730-LA034-02-01 same-snapshot metadata read; -02-02 initial range validity; -02-03 strict ordering; -02-04 range selection. |
| F728-LA034-03 | F730-LA034-03-01 Host profile support; -03-02 profile representation consistency; -03-03 latest metadata consistency; -03-04 unsupported-profile disposition. |
| F728-LA034-04 | F730-LA034-04-01 invalid metadata contradiction cases; -04-02 inability-to-read/interpret cases; -04-03 FAIL classification; -04-04 UNVERIFIABLE classification. |
| F728-LA034-05 | F730-LA034-05-01 captured sequence equality; -05-02 captured hash equality. |
| F728-LA034-06 | F730-LA034-06-01 owning canonicalization/framing/domain-separator/hash algorithm is not redefined here. Any read-side snapshot proof is a separate atom only if its own exact source authority is located. |

### 5.7 F723-LA-035 — RO-UoW lifecycle and capability separation

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA035-01 | F730-LA035-01-01 one verification attempt; -01-02 one UoW; -01-03 one connection; -01-04 one stable snapshot. |
| F728-LA035-02 | F730-LA035-02-01 snapshot established before facts; -02-02 head captured after snapshot; -02-03 all required readers enlisted. |
| F728-LA035-03 | F730-LA035-03-01 read-only capability; -03-02 no connection escape; -03-03 no lazy mutation; -03-04 no mixed snapshots. |
| F728-LA035-04 | F730-LA035-04-01 failure is not absence; -04-02 no cross-attempt reuse; -04-03 no nested UoW; -04-04 bounded UoW lifetime. |
| F728-LA035-05 | F730-LA035-05-01 injected factory; -05-02 usable active context; -05-03 fail before read when context invalid; -05-04 partial initialization behavior. |
| F728-LA035-06 | F730-LA035-06-01 exact snapshot-establishment operation; -06-02 shared-snapshot proof; -06-03 connection creation alone is insufficient; -06-04 query_only alone is insufficient. |
| F728-LA035-07 | F730-LA035-07-01 one logical view; -07-02 concurrent-commit isolation; -07-03 no snapshot refresh/swap; -07-04 bounded UoW lifetime. |
| F728-LA035-08 | F730-LA035-08-01 resource release; -08-02 no write/commit event; -08-03 cleanup failure propagation. |
| F728-LA035-09 | F730-LA035-09-01 invalidation observable; -09-02 no successful reads after invalidation; -09-03 discard all prior values; -09-04 retry only in a new UoW. |
| F728-LA035-10 | F730-LA035-10-01 reader bound to owning UoW; -10-02 no independent session; -10-03 no reconnect; -10-04 no independent close; -10-05 no post-exit use; -10-06 invalid-state detection. |
| F728-LA035-11 | F730-LA035-11-01 no factory escape; -11-02 no helper escape; -11-03 no lazy-load escape; -11-04 no cached-connection escape; -11-05 no reconnect escape; -11-06 adapter evidence for prevention/detection. |
| F728-LA035-12 | F730-LA035-12-01 no writable repository; -12-02 no writable UoW/factory; -12-03 no raw connection/SQL/cursor; -12-04 no repair/write service. |
| F728-LA035-14 | F730-LA035-14-01 Task reader; -14-02 exact revision/binding reader; -14-03 Evidence reader; -14-04 Attempt reader; -14-05 event reader; -14-06 head reader; -14-07 transaction-group reader; -14-08 profile reader; -14-09 conditional projection reader; -14-10 conditional legacy-result handling. |

F728-LA035-13 remains a leaf candidate. Each F730 capability atom is a contract/capability requirement, not proof that an adapter currently exposes or enforces it.

### 5.8 F723-LA-036 — orchestration, completeness, absence, errors and retry

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA036-01 | F730-LA036-01-01 begin one UoW; -01-02 confirm snapshot; -01-03 capture head; -01-04 read all required facts; -01-05 validate facts; -01-06 classify only after completion; -01-07 include close result. |
| F728-LA036-02 | F730-LA036-02-01 logical order is not SQL/API order; -02-02 every predicate clause has an authoritative reader; -02-03 every required read completes. |
| F728-LA036-03 | F730-LA036-03-01 active valid UoW; -03-02 same-snapshot reads; -03-03 complete ledger/group/hash proof; -03-04 exact association/event checks; -03-05 required projection alignment; -03-06 no unhandled failure. |
| F728-LA036-04 | F730-LA036-04-01 active valid snapshot; -04-02 successful enlisted read; -04-03 owner-defined absence; -04-04 predicate-defined absence meaning; -04-05 single lookup absence is not ledger completeness. |
| F728-LA036-05 | F730-LA036-05-01 connection failure; -05-02 read/timeout failure; -05-03 schema/malformed data; -05-04 connection escape; -05-05 invalidation; -05-06 early pagination; -05-07 UoW failure; -05-08 group failure; -05-09 profile failure. Each remains a failure, never valid absence. |
| F728-LA036-06 | F730-LA036-06-01 FAIL requires a positively established persisted contradiction; -06-02 UNVERIFIABLE means required proof could not complete; -06-03 neither maps to PASS. |
| F728-LA036-08 | F730-LA036-08-01 discard prior UoW; -08-02 discard prior records; -08-03 discard pages/cursors; -08-04 discard head/candidates/integrity results; -08-05 restart full read set; -08-06 use new UoW/snapshot. |
| F728-LA036-10 | Duplicate/completeness overlap with F728-LA036-02: retain as a cross-reference to the same missing-reader/unsupported-fact/omitted-read rule, not a separately counted obligation unless an exact distinct authority edge is found. |

F728-LA036-07 and -09 remain leaf candidates. F730 must preserve the source's domain ownership for non-ledger record dispositions; no new error codes are created.

### 5.9 F723-LA-037 — projection source alignment

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA037-01 | F730-LA037-01-01 projection is derived state; -01-02 cursor identifies last consumed authoritative event; -01-03 projection cannot prove its own correctness. |
| F728-LA037-05 | F730-LA037-05-01 authoritative aggregate history; -05-02 event schema validation; -05-03 existing reducer/state-machine order; -05-04 last relevant event; -05-05 stored-state/cursor comparison. |
| F728-LA037-06 | F730-LA037-06-01 no sorting by occurred_at_utc; -06-02 no skipping unsupported events; -06-03 no ignoring failed transitions; -06-04 only predicate-required projections need source proof. |
| F728-LA037-08 | F730-LA037-08-01 missing projection does not prove aggregate absence; -08-02 predicate alone defines valid absence; -08-03 no inference that event does not exist. |

F728-LA037-02, -03, -04 and -07 remain leaf candidates. S08 §3.2 L70-L77 contains multiple projection limitations; any child retained from this section must use the exact bullet that states it, not the entire explanatory range.

### 5.10 F723-LA-039 — P-01 through P-20 predicate/read-set rows

F7.29 did not prove that the P-rows are all compound; it identified specific P-rows requiring child-level review. F730 therefore records **decomposition candidates**, not accepted atom counts:

| Existing P-row child | Proposed review split |
|---|---|
| F728-LA039-P01 | Evidence identity; Evidence type; Evidence source; unsupported-format disposition. |
| F728-LA039-P03 | Attempt identity; same-Task relationship. |
| F728-LA039-P08 | exact payload evidence_id match; complete-scan absence proof. |
| F728-LA039-P11 | complete-prefix scan; uniqueness classification only after full scan. |
| F728-LA039-P12 | captured head; genesis; profile metadata; same-snapshot read; final-event agreement. |
| F728-LA039-P13 | transaction metadata; complete membership proof for every group. |
| F728-LA039-P14 | required event identity; causal references; prohibition on timestamp/adjacency/task-only inference. |
| F728-LA039-P17 | one active RO-UoW; one connection; one stable snapshot; no escape/nesting/cache/lazy write. |
| F728-LA039-P19 | separate read-only capability; no append; no update; no commit; no status write; no rebuild/repair/migration. |
| F728-LA039-P20 | cleanup failure; invalidation failure; discard all read state; full retry in new UoW. |

P-02, P-04, P-05, P-06, P-07, P-09, P-10, P-15, P-16 and P-18 remain atomic candidates only. Each P-row remains a predicate-clause reference, not an independently accepted Trace edge. Do not alter P-01..P-20 source identifiers or predicate semantics.

### 5.11 F723-LA-041 — owner gates

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA041-LA01 | F730-LA041-LA01-01 observation authority; -01-02 durable task/attempt binding; -01-03 provenance; -01-04 approved read path; -01-05 snapshot semantics; -01-06 failure behavior; -01-07 crash/concurrency evidence. |
| F728-LA041-LV01 | F730-LA041-LV01-01 format identity; -01-02 event/record/profile/check version separation; -01-03 bounded interpretation. |
| F728-LA041-LV02 | F730-LA041-LV02-01 supported; -02-02 legacy; -02-03 unknown; -02-04 unsupported; -02-05 malformed; -02-06 unavailable; -02-07 conflicting historical records. |
| F728-LA041-VS01 | F730-LA041-VS01-01 failed/rejected meaning; -01-02 scope; -01-03 registration-rejection distinction; -01-04 operation FAIL/UNVERIFIABLE distinction; -01-05 transition authority; -01-06 no-write boundary. |

These are owner deliverables and decision dimensions. They remain BLOCKED until attributable owner evidence is received and independently reviewed. No owner is inferred or assigned.

### 5.12 F723-LA-043 — owner findings

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA043-01 | F730-LA043-01-01 DDL field inventory; -01-02 absence of schema_version; -01-03 absence of record_version; -01-04 absence of profile_id/check_id; -01-05 event-version distinction. |
| F728-LA043-04 | F730-LA043-04-01 unsupported-record rule; -04-02 uninterpretable-record rule; -04-03 incomplete Launch compatibility matrix remains absent. |
| F728-LA043-05 | F730-LA043-05-01 unknown format disposition; -05-02 unsupported format disposition; -05-03 uninterpretable format disposition; -05-04 no rewrite; -05-05 no backfill; -05-06 no migration; -05-07 no inferred version. |
| F728-LA043-06 | F730-LA043-06-01 semantic failed vocabulary; -06-02 persisted rejected vocabulary; -06-03 initial unverified status; -06-04 no per-type Profile/Check allocation. |
| F728-LA043-08 | F730-LA043-08-01 semantic no-synonym decision; -08-02 implementation readiness remains open; -08-03 no Profile/Check allocation; -08-04 no status-write authorization. |

F728-LA043-02, -03 and -07 remain leaf candidates. Source anchors for the compound rows must be narrowed to the exact DDL/table cell or normative sentence for each resulting atom.

### 5.13 F723-LA-045 — O-01 through O-07 Host owner evidence

| Existing F728 child | Proposed F730 atoms |
|---|---|
| F728-LA045-01 | F730-LA045-01-01 production adapter existence; -01-02 immutable repository identity; -01-03 commit/source identity; -01-04 call boundary; -01-05 deployed version; -01-06 bounded absence declaration. |
| F728-LA045-03 | F730-LA045-03-01 exact OS API return capture; -03-02 exact OS error capture; -03-03 source/call-boundary evidence; -03-04 distinction from later reconstruction. |
| F728-LA045-04 | F730-LA045-04-01 independent durability; -04-02 persistence/commit boundary; -04-03 post-session availability; -04-04 independent read path; -04-05 explicit event-only-record declaration. |
| F728-LA045-05 | F730-LA045-05-01 Task binding; -05-02 Attempt binding; -05-03 Host identity/context binding; -05-04 no promotion of host_session_id into Evidence association. |
| F728-LA045-06 | F730-LA045-06-01 explicit failure; -06-02 success; -06-03 uncertainty; -06-04 capture exception; -06-05 Host crash; -06-06 persistence/commit failure; -06-07 duplicate attempts; -06-08 unavailable/corrupt/partial/conflicting reads. |
| F728-LA045-07 | F730-LA045-07-01 retention/deletion; -07-02 format/version; -07-03 compatibility; -07-04 historical decoding; -07-05 integrity/authenticity. |
| F728-LA045-08 | F730-LA045-08-01 approved read-only UoW eligibility; -08-02 same-snapshot proof; -08-03 no write/repair/rebuild capability; -08-04 explicit no-approved-contract disposition. |
| F728-LA045-09 | F730-LA045-09-01 immutable repository/release identity; -09-02 source/call boundary; -09-03 exact capture; -09-04 binding; -09-05 durability; -09-06 independent read; -09-07 crash/concurrency; -09-08 retention/format; -09-09 read-only proof; -09-10 limitations. |
| F728-LA045-10 | F730-LA045-10-01 owner role/boundary; -10-02 O-item absence scope; -10-03 partial/prototype limits; -10-04 reviewed evidence; -10-05 accountable owner/date. |
| F728-LA045-11 | F730-LA045-11-01 NOT IDENTIFIED state; -11-02 NOT EVIDENCED state; -11-03 distinction from owner declaration of non-existence. |
| F728-LA045-12 | F730-LA045-12-01 incomplete response leaves LA-01 blocked; -12-02 absence declaration does not close LA-01; -12-03 absence declaration does not authorize replacement design. |
| F728-LA045-13 | F730-LA045-13-01 event-only substitute prohibited; -13-02 hash/SQLite atomicity substitute prohibited; -13-03 PID absence/enumeration substitute prohibited; -13-04 caller/Extension/Executor statement substitute prohibited; -13-05 imported-log substitute prohibited; -13-06 future/test-only recovery design substitute prohibited. |
| F728-LA045-14 | F730-LA045-14-01 no schema/storage/API/event/field change; -14-02 no retention/version change; -14-03 no association/predicate/status change; -14-04 no process/Executor action; -14-05 no production side effect; -14-06 no implementation/test/PR promotion. |
| F728-LA045-15 | F730-LA045-15-01 LA-01 remains BLOCKED; -15-02 owner response not received/verified; -15-03 Launch verification not ready; -15-04 Executors disabled; -15-05 PR #102 Open/Draft/Unmerged. |

F728-LA045-02 remains a single production/prototype distinction with corrected anchor S14 L53. F728-LA045-12 and -15 are state summaries; their atoms must not be misrepresented as new authority or owner deliverables.

## 6. Anchor precision backlog

The following is the mandatory anchor remediation order. Exact line numbers for atoms not explicitly corrected in §4 must not be guessed from the F728 parent interval.

| Priority | Existing child/group | Anchor action | Completion evidence |
|---|---|---|---|
| A0 | F728-LA026-01 | Apply S02 L148 correction | Re-fetch line and verify exact event-envelope requirement |
| A0 | F728-LA045-02 | Apply S14 L53 correction | Re-fetch line and verify production/prototype distinction |
| A0 | F728-LA034-06 | Narrow to S06 L187 scope statement | Atom wording excludes snapshot-proof clause |
| A1 | F728-LA032-02 | Split/narrow S05 list anchor | Each capability atom maps to its own source bullet |
| A1 | F728-LA037-01 | Split S08 §3.2 bullets | Each projection limitation has its own exact bullet anchor |
| A1 | F728-LA033-02/-03/-04/-07/-08 | Narrow S06 intervals | Exact normative source sentence/table row per atom |
| A1 | F728-LA043-01/-04/-05/-06/-08 | Narrow S12 intervals | Exact DDL field/table row or decision sentence per atom |
| A1 | F728-LA045-01/-03..-15 | Narrow S14 owner-question/acceptance bullets | One owner request or acceptance dimension per atom |
| A2 | All other proposed F730 atoms | Inspect inherited source context | No blank, introductory, adjacent or cross-section anchors |

Anchor status remains `ANCHOR_RECHECK_REQUIRED` until evidence is recorded. Re-fetch source revisions before final anchor assignment; if any SHA changes, recompute all line numbers against the new blob and preserve the old revision as history.

## 7. Duplicate and overlap controls

1. F728-LA036-10 overlaps the missing-reader/unsupported-fact/omitted-read rule at F728-LA036-02 / S07 L258. Keep it as a cross-reference, not an additional counted obligation, unless a distinct controlling source is demonstrated.
2. F728-LA037-01's general projection limitation must not double-count the individual bullet-level propositions when those become F730 atoms. Retain the F728 row as parent summary.
3. F728-LA034-06's no-redefinition proposition and any snapshot-proof proposition must not share one atom or one unsupported anchor.
4. F728-LA045-09 and -10 are acceptance standards for owner response types; they are not evidence that an owner response exists.
5. F728-LA041 owner gates and F728-LA045 owner request rows are related but not interchangeable: gate definition, request content and received owner evidence are distinct record types.
6. A child and its child-of-child atoms must never both be counted as separate obligations in the same denominator.

## 8. Parent/child/edge accounting

| Relationship | F7.30 treatment |
|---|---|
| F723-LA parent → F728 child | Preserve original mapping unchanged |
| F728 child → F730 proposed atom | Add explicit one-to-many mapping as defined in §5 |
| F730 atom → exact source revision/line | Provisional until §6 anchor check passes |
| F730 atom → direct Trace ID | UNRESOLVED; none assigned |
| F730 atom → FDR rule | UNRESOLVED absent exact rule-level authority |
| F730 atom → TV/F6 exact vector subcase | UNRESOLVED absent exact subcase mapping |
| F730 atom → owner/adapter evidence | BLOCKED/UNRESOLVED where source records no response or no proof |
| F730 atom → implementation/test result | Not in scope; no execution evidence created |

The F7.30 proposal list is a remediation inventory, not a final count of accepted atoms. Some proposed items may be consolidated if the source proves they form one indivisible predicate; others may require further splitting after exact source context is inspected. Any such change must be recorded with rationale and stable ID lineage.

## 9. Preserved authority, readiness and safety boundaries

- PR01-E Evidence verification exit remains **NOT PASSED**.
- Launch remains the sole narrow admitted source/event/association case; Launch verification remains **NOT READY / BLOCKED** and LA-01 remains BLOCKED.
- Request and Policy remain NOT ADMITTED / BLOCKED.
- No Authorization, Runtime, Result, Mock or Import positive admission is created.
- No Evidence record version, compatibility decoder, Profile, Check, verifier or ReasonCode identifier is allocated.
- No source/association matrix, F2/F3/F4 index, FDR, schema, fixture, test, CI or runtime artifact is modified.
- No owner evidence, durable Host observation, adapter conformance, read-side capability or executable proof is claimed.
- No process creation/enumeration, production credential, filesystem/network action, Executor activation or production side effect is authorized.
- All Executors remain disabled; `execution_enabled=false` remains unchanged.
- PR #102 remains Open / Draft / Unmerged.

## 10. F7.30 result and next stage

**F7.30 result: REMEDIATION PLAN RECORDED — CHILD-OF-CHILD ATOMS NOT YET INDEPENDENTLY ACCEPTED.**

Completed:
1. Re-fetched all ten AUTH-31.2 source documents; 10/10 Blob SHA matches.
2. Converted the F7.29 compound-row findings into a stable proposed F730 child-of-child identity scheme.
3. Recorded proposed split targets for the compound F728 children across all 13 selected parent groups.
4. Corrected the F728-LA026-01 and F728-LA045-02 anchors and narrowed F728-LA034-06.
5. Defined anchor precision, duplicate controls, parent/child lineage and direct-edge rules.
6. Preserved all unresolved evidence, authority, readiness and execution gates.

Not completed:
1. Atom-by-atom source-line reassignment and independent semantic acceptance.
2. Full exact FDR and TV/F6 subcase mapping.
3. Direct Trace ID allocation/mapping.
4. Owner evidence acquisition or adapter conformance.
5. Complete AUTH-31 source/claim or required-edge denominator; both remain **UNKNOWN**.

Recommended next stage: **PR01-F.7.31 — F7.30 Atom-Level Exact Source-Anchor Reassignment and Independent Atomicity Verification**. Continue with the F730 proposed atoms in deterministic parent order, re-fetching exact source context and recording one acceptance result per atom. Do not begin F7.24 Request/Policy atomization until the Launch remediation has a stable audited baseline.

---

Documentation-only remediation register. No implementation, admission, allocation, execution, readiness promotion, production side effect, PR merge or Draft-state change is authorized.
