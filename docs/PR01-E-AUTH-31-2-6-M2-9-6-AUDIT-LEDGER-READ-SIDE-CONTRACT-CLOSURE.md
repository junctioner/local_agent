# AUTH-31.2.6 — M2.9.6 Audit Ledger Read-Side Contract Closure

- Stage: PR01-E / AUTH-31.2.6
- Status: Design contract closure; documentation only
- Owning contract: M2.9.6 Audit Event Store and Transaction Coordinator
- Related decisions: AUTH-31.2.3 authoritative Launch Event resolution; AUTH-31.2.4 ReadOnlyUnitOfWork snapshot and consistency; AUTH-31.2.5 read-side gap register and ownership
- Source baseline: main, M2.9.6 blob SHA 830d6a50c7bcc0022e3da00036134b1967e182ab
- PR target: #102, branch design/wp01-pr01-e-auth-08-authorization-schema-closure
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and decision

This document closes the M2.9.6-owned semantic contract for reading the authoritative audit ledger and transaction groups. It specifies what a conforming read must prove, how a bounded complete scan is recognized, and which conditions make the result unavailable or invalid.

**Decision:** an authoritative ledger read for Launch Evidence verification is one read operation set within the single stable snapshot established by the enclosing ReadOnlyUnitOfWork. The verifier captures the ledger head from that snapshot, then scans the event ledger from sequence 1 through that captured head, inclusive, without gaps or duplicates. It also reads and validates the transaction-group metadata and hash/profile facts needed to establish that the scanned events form the complete, internally consistent ledger prefix.

The existing M2.9.6 write-side append, hash-chain, transaction-group, commit, and projection-authority rules remain unchanged. This document does not claim that the existing AuditEventRepository.read_after(sequence_no, limit) signature alone already provides these guarantees.

This is a semantic contract. It does not prescribe new Python method names, Protocol signatures, SQL statements, indexes, columns, migrations, cursor formats, SQLite pragmas, journal modes, or isolation settings.

## 2. Scope and non-goals

In scope:
- ledger-head observation and interpretation;
- bounded, ordered, complete event pagination;
- transaction-group metadata read semantics;
- event-to-transaction membership and group-completeness proof;
- sequence, hash-chain, hash-profile, and metadata-head consistency checks;
- distinction between valid empty/terminal results and failed or incomplete reads;
- dispositions for missing, duplicate, partial, corrupt, unsupported, or unavailable data;
- conformance and integration-test requirements.

Out of scope:
- changing event schemas, event meanings, event payloads, or the 70-event catalog;
- changing M2.9.2 physical schema or M2.9.6 write-side transaction behavior;
- defining the M2.9.3 ReadOnlyUnitOfWork API or its concrete SQLite snapshot mechanism;
- defining new Evidence or Attempt record schemas;
- implementing the verifier, readers, pagination, or database operations;
- authorizing any Executor, process creation, credential use, or external side effect.

The admitted Launch Evidence case remains limited to EvidenceType=launch, source_type=native_host, and authoritative event execution.start_failed@1. This document does not widen that predicate to other event types or Evidence types.

## 3. Contract invariants

A conforming read-side implementation MUST preserve all of the following:

1. **One snapshot:** the captured ledger head, every event page, transaction-group metadata, installation metadata, hash-profile metadata, and any ledger integrity facts used by the decision belong to the same ReadOnlyUnitOfWork snapshot.
2. **Fixed upper bound:** the head is captured once for the attempt. The scan is bounded to that captured head and does not chase later commits.
3. **Complete prefix:** the authoritative scan covers every sequence from 1 through the captured head, inclusive. It is not a search for a convenient matching event.
4. **Strict order:** returned events are strictly increasing by sequence_no and collectively contiguous.
5. **No silent omission:** a missing sequence, duplicate sequence, reordered event, premature empty page, or unexplained short page invalidates completeness.
6. **Transaction closure:** every scanned event belongs to exactly one complete transaction group, and every group intersecting the scanned prefix is validated against its complete declared membership.
7. **Hash closure:** event hash links, active hash profile ranges, and captured metadata head agree with the scanned ledger prefix.
8. **Failure is not absence:** read errors, unsupported formats, snapshot invalidation, or incomplete reads cannot be converted into an empty result, MISSING, or a successful uniqueness decision.
9. **No repair during verification:** the read path is read-only. It does not repair metadata, rebuild projections, append events, or infer missing facts.
10. **Retry isolation:** a retry uses a new ReadOnlyUnitOfWork and a newly captured snapshot/head; pages or partial results from the previous attempt are discarded.

## 4. Ledger-head observation

### 4.1 Captured head

After the enclosing ReadOnlyUnitOfWork has established its stable snapshot, the ledger reader obtains the installation metadata values representing:
- last_event_sequence;
- last_event_hash;
- the fixed genesis identity/version and supported hash-profile metadata required to interpret the ledger.

These are observed as one logical head from the same snapshot. The values MUST NOT be assembled from cached application state, a prior UoW, a second connection, or a later read view.

The captured pair (sequence, hash) is immutable for the duration of the verification attempt. It is the upper bound and expected terminal hash for the complete scan.

### 4.2 Empty ledger

The existing M2.9.6 empty-ledger convention is retained: last_event_sequence=0 and last_event_hash equals the configured genesis hash. In this case there are no event pages to read. The reader still validates that the observed metadata is a valid empty-ledger head and that the required genesis/profile metadata is supported and internally consistent.

A nonzero sequence with no corresponding final event, or a zero sequence with a non-genesis head, is not an empty ledger; it is an integrity failure or an unverifiable read, according to whether the contradiction is established or the required data cannot be read.

### 4.3 Head is a snapshot boundary, not a moving target

Events committed after the snapshot was established MUST NOT appear in any page of this attempt. The reader MUST NOT refresh the head midway, extend the upper bound, or combine a new head with old pages.

If the adapter cannot prove that the head and pages share the enclosing snapshot, the read is UNVERIFIABLE. If the snapshot becomes invalid or the connection/read operation fails, the attempt cannot produce a successful result.

## 5. Bounded event pagination

### 5.1 Required logical scan

For a captured head H:
- if H.sequence=0, validate the empty-ledger condition in §4.2;
- otherwise, read the complete ledger prefix beginning at sequence 1 and ending exactly at H.sequence.

The scan is logically bounded by H.sequence. It MUST NOT read beyond H, and MUST NOT stop before H merely because a page is empty, short, or contains no matching event.

The existing read_after(sequence_no, limit) signature may be used as an implementation building block only if the owning adapter/repository contract additionally guarantees all semantics in this section. The method signature by itself does not establish a fixed upper bound, same-snapshot behavior, strict continuity, or completeness.

### 5.2 Page validation

Across the complete sequence of pages, the reader MUST establish:

- the first returned event has sequence_no=1;
- each subsequent event has sequence_no exactly one greater than the preceding event;
- events are strictly ordered by sequence_no within and across pages;
- no event is duplicated;
- no event is skipped;
- no event has a sequence greater than H.sequence;
- each page's continuation position advances consistently with the last event actually returned;
- the final event has sequence_no=H.sequence;
- the final event's event_hash equals H.hash.

A page that repeats the previous event, skips a sequence, moves backwards, returns an event beyond the captured head, or otherwise violates deterministic ordering invalidates the scan. The reader MUST NOT silently sort, deduplicate, fill gaps, or retry only the defective page and then treat the original attempt as complete.

### 5.3 Terminal condition

A successful non-empty scan terminates only after the event at H.sequence has been read and validated. An empty page before H.sequence is reached is a premature termination and invalidates completeness. An empty page after the captured head has already been reached is not needed to prove completion; the terminal proof is the exact captured-head event and the validated prefix.

A short page is not itself evidence of completion. It is acceptable only when its final returned event is exactly H.sequence. A repository-level end-of-data indicator before H.sequence is a failed/incomplete read, not a valid terminal condition.

### 5.4 Boundedness and page limits

The page size/limit remains an implementation concern governed by the existing repository/adapter design. This contract does not select a numeric limit or invent a new cursor. Whatever bounded page mechanism is used MUST be deterministic, make forward progress, and allow the caller to prove that the entire interval [1,H.sequence] was returned exactly once.

No implementation may use a “first match”, “latest match”, timestamp proximity, sequence proximity, or early-stop optimization to answer the admitted Launch Event uniqueness question. The complete prefix scan is required before the uniqueness result is classified.

## 6. Transaction-group metadata and membership

### 6.1 Existing write-side facts retained

M2.9.6 already defines audit_transactions and audit_events as one atomic write-side group:
- a transaction group has a transaction identity and purpose;
- expected_event_count records the expected number of events;
- first/last sequence describe the group's sequence interval;
- transaction ordinal orders events within the group;
- recorded_at_utc is shared group metadata;
- event count, ordinal, and sequence interval must be contiguous and consistent;
- a group cannot span SQLite commits;
- a missing transaction row or partial group is invalid.

The read-side contract validates these existing facts; it does not alter their representation.

### 6.2 Required metadata read

For every transaction group represented by one or more events in the scanned prefix, the reader MUST obtain the corresponding transaction-group metadata from the same snapshot as the events.

The metadata read must be sufficient to validate the existing group contract, including:
- transaction identity;
- transaction purpose;
- expected event count;
- first and last sequence;
- recorded_at_utc;
- the actual event membership, including each member's transaction ordinal and sequence.

The physical schema remains the authority for the exact stored field names and types. This document does not add fields or assume an unlisted metadata attribute.

### 6.3 Group completeness

For each observed group, validate all of the following:
1. exactly one transaction metadata record exists for the transaction identity;
2. every event in the declared sequence interval belongs to that transaction;
3. the actual member count equals expected_event_count;
4. member ordinals are exactly 1 through expected_event_count, without duplicate or missing ordinals;
5. member sequence numbers are exactly first_sequence through last_sequence, without duplicate or missing sequence numbers;
6. first_sequence and last_sequence equal the minimum and maximum member sequence numbers;
7. the interval length agrees with expected_event_count;
8. the shared recorded_at_utc and purpose values are consistent with the stored transaction-group contract;
9. no event is orphaned from a transaction metadata row;
10. no transaction metadata row claims a partial or absent event group.

A transaction group may straddle the scan's lower/upper boundary only if the ledger prefix itself is valid and the group's full declared membership is still read and validated in the same snapshot. For the complete scan beginning at sequence 1, a valid group cannot begin before the ledger genesis. If a group's declared last_sequence exceeds the captured head, the captured head splits a supposedly atomic committed group; this is an integrity contradiction, not a reason to accept a partial group.

### 6.4 Event-to-transaction proof

For every event, the reader MUST prove membership in exactly one validated transaction group. The event's transaction identity, ordinal, sequence, and group metadata must agree. It is insufficient to observe that the transaction metadata row exists, or that the event contains a transaction identifier.

A transaction group must not be inferred from adjacent sequence numbers alone. Sequence adjacency is necessary but does not establish common transaction membership. Likewise, a shared timestamp does not establish transaction membership.

## 7. Hash-chain, profile, and head consistency

### 7.1 Event-chain validation

The scan MUST validate the existing M2.9.6 chain rules:
- sequence_no begins at 1 and is continuous;
- the first event's previous_event_hash equals the configured genesis hash;
- each later event's previous_event_hash equals the preceding event's event_hash;
- each event hash is recomputed using the hash/canonicalization profile applicable to that event's sequence;
- the active profile ranges are complete, ordered, supported, and consistent with the existing append-only metadata convention;
- the final event's sequence and event_hash equal the captured head.

The exact canonicalization, framing, domain-separator, and hash algorithm definitions remain those of the owning M2.9.6 write-side contract. This document does not redefine them.

### 7.2 Hash-profile metadata

The reader MUST obtain all profile-range metadata needed to interpret every event in the scanned prefix, from the same snapshot. It MUST validate the existing rules that:
- the profile range set begins at sequence 1;
- start_sequence values are strictly increasing;
- each range is selected by sequence according to the existing range convention;
- every profile is supported by the Host;
- profile key/value representations agree;
- the current single-value metadata agrees with the latest profile record;
- no unsupported or malformed profile is silently interpreted using the current algorithm.

Missing, malformed, conflicting, unsupported, or non-monotonic profile metadata prevents a successful integrity conclusion. A positively established contradiction is FAIL; inability to read or interpret the required metadata is UNVERIFIABLE.

### 7.3 Head agreement

For a non-empty ledger, the final scanned event MUST agree with both captured head components:
- final event sequence_no equals last_event_sequence;
- final event event_hash equals last_event_hash.

The event chain and transaction groups must also validate through that exact final event. A matching sequence with a mismatched hash is not a valid head. A matching hash value without a complete prefix is not proof of a valid ledger.

## 8. Read consistency and integration with AUTH-31.2.4

This contract depends on AUTH-31.2.4 and does not replace it.

The following observations are one indivisible logical read set for the verification attempt:
- captured installation ledger head;
- all event pages from sequence 1 through captured head;
- all transaction-group metadata and membership needed for those events;
- genesis and hash-profile metadata required to validate the event chain;
- any integrity metadata used to classify the result.

All must be read through the same ReadOnlyUnitOfWork and its one stable snapshot. The concrete M2.9.3 owner contract must ensure the readers are enlisted in that UoW and bound to its one connection/snapshot.

A second connection, independent repository session, later snapshot, cached head, or data copied from a prior attempt cannot be used to complete the current read set.

If a concurrent writer commits after the snapshot is established, the current attempt continues to evaluate only its captured snapshot. The later commit belongs to a later snapshot and is not spliced into the current attempt. If the adapter cannot demonstrate this behavior, the result is UNVERIFIABLE.

Any retry begins a new ReadOnlyUnitOfWork and repeats the head capture, complete scan, group validation, and chain validation from the beginning. Partial pages and previously captured metadata are discarded.

## 9. Failure and result dispositions

The ledger reader must preserve the distinction between a valid ledger result and a failed attempt to obtain one.

| Condition | Required disposition |
|---|---|
| Complete valid empty ledger with sequence 0 and genesis hash | Valid empty ledger; no events exist in the snapshot |
| Complete valid scan through captured head, all groups and hashes valid | Valid complete ledger prefix |
| Captured nonzero head but final event is absent | FAIL if absence is conclusively established in the snapshot; otherwise UNVERIFIABLE |
| Empty page before captured head | Incomplete read; UNVERIFIABLE unless a definite persisted sequence gap is established, then FAIL |
| Missing sequence within the returned/authoritative snapshot | FAIL |
| Duplicate or out-of-order sequence | FAIL |
| Event beyond captured head returned as part of the bounded scan | Read contract violation; UNVERIFIABLE or FAIL according to whether persisted inconsistency is established |
| Missing transaction metadata for an event | FAIL |
| Duplicate transaction metadata identity | FAIL |
| Actual group count/ordinal/sequence interval differs from declared metadata | FAIL |
| Transaction group extends beyond captured head | FAIL |
| Hash mismatch, broken previous-hash link, or head hash mismatch | FAIL |
| Missing, malformed, or unsupported hash-profile metadata | UNVERIFIABLE; malformed persisted contradiction may be FAIL |
| Database/connection/read failure, lock/read timeout, snapshot invalidation, or adapter cannot prove same-snapshot reads | UNVERIFIABLE |
| Unsupported schema/event/hash version | UNVERIFIABLE; never reinterpret using a newer version |
| Any incomplete check or missing required read | UNVERIFIABLE |

The exact FAIL versus UNVERIFIABLE classification must follow the existing M2.9.6 distinction: FAIL means a persisted integrity contradiction has been established; UNVERIFIABLE means the required proof could not be completed. Neither disposition may be mapped to PASS.

A failure in any required ledger read invalidates the entire verification attempt. It is not a negative event lookup and cannot produce MISSING.

## 10. Launch Event resolution compatibility

AUTH-31.2.3 remains authoritative for the Launch Event matching and uniqueness semantics. This document supplies the ledger-read proof those semantics require; it does not alter the predicate.

The verifier must evaluate the full, validated event prefix and match only the exact approved tuple:
- event type/version: execution.start_failed@1;
- exact evidence_id association;
- Host authority, as required by the admitted contract.

Only after the complete scan and all relevant ledger integrity checks succeed may the verifier classify:
- zero exact matches: MISSING;
- exactly one exact match: UNIQUE_CANDIDATE;
- more than one exact match: AMBIGUOUS_DUPLICATE.

No first/latest match, timestamp proximity, sequence proximity, or projection-only inference is allowed. An incomplete scan, invalid group, hash/head mismatch, unsupported profile, or unverifiable snapshot produces no uniqueness classification.

This document does not decide the later Evidence verification status, map failed to rejected, or close the M2.9.3 reader-enlistment and adapter-proof gaps.

## 11. Projection boundary

Audit events remain the authoritative facts. Projections remain derived read models and cannot replace the complete ledger scan or transaction-group proof.

If a Launch predicate clause requires a projection, its source alignment and same-snapshot semantics must be defined by the projection owner and traced by the predicate owner. If the predicate does not require a projection, it must not be used as a shortcut to avoid the authoritative ledger scan.

A projection that is absent, stale, ahead of the captured ledger head, or inconsistent with its authoritative event source cannot be treated as proof that an event is missing or unique. Projection rebuild/repair is outside this read path.

## 12. Required conformance and integration tests

The owning implementation review must provide tests proving, at minimum:

### 12.1 Head and snapshot
- empty-ledger sequence/genesis agreement;
- non-empty captured head agrees with the final event;
- a commit after snapshot establishment is invisible to every read in the current attempt;
- head, pages, transaction metadata, and profile metadata are all read from one UoW snapshot;
- a new attempt obtains a new snapshot and recaptures the head;
- an adapter unable to prove snapshot consistency returns UNVERIFIABLE.

### 12.2 Pagination
- one-page and multi-page complete scans;
- exact first sequence 1 and exact terminal sequence H.sequence;
- gaps at page boundaries and within pages;
- duplicated, reordered, skipped, or beyond-head events;
- empty page before the captured head;
- short page before the captured head;
- deterministic forward progress and no duplicate inclusion across pages;
- read exception/timeout is not treated as end-of-data;
- no early termination when a matching event has already been found.

### 12.3 Transaction groups
- valid single-event and multi-event groups;
- missing transaction row and orphan event;
- duplicate transaction metadata identity;
- expected count mismatch;
- missing/duplicate ordinal;
- first/last sequence mismatch;
- group sequence gap or overlap;
- group extending beyond captured head;
- event identity/ordinal not matching its transaction group;
- group metadata read from a different snapshot is rejected as non-conforming.

### 12.4 Hash and metadata integrity
- genesis mismatch;
- previous-event-hash mismatch;
- event hash recomputation mismatch;
- missing, reordered, malformed, or unsupported hash-profile ranges;
- profile key/value mismatch;
- current profile metadata disagrees with the latest profile range;
- installation metadata sequence/hash disagrees with final event;
- correct handling of historical profile ranges without reinterpreting them under the current profile.

### 12.5 Failure semantics and Launch resolution
- distinguish a valid zero-match complete scan from an incomplete/unavailable scan;
- zero, one, and multiple exact matches are classified only after full scan;
- no first/latest/time/sequence proximity fallback;
- any integrity failure prevents uniqueness classification;
- retry discards all partial state and begins from a new snapshot.

These are required test cases, not claims that tests have been implemented or run.

## 13. Ownership and dependency handoff

This stage closes the M2.9.6 semantic requirements for G-09, G-11, and G-12 from AUTH-31.2.5, subject to cross-review against the actual owning document and adapter.

Remaining ownership:
- **M2.9.3 owner:** expose ledger-head, event, transaction-group, and profile reads through the same ReadOnlyUnitOfWork; establish and preserve one stable snapshot and one connection; define invalidation and read-error behavior; provide adapter-level evidence. G-02 through G-08, G-10, G-14, and G-15 are not closed by this document.
- **Projection owners:** close G-13 for projections retained by the Launch predicate, or explicitly document their exclusion.
- **Predicate/Evidence owner:** close G-16 with a clause-to-reader read-set traceability table using the finalized owner contracts.
- **Cross-review:** verify that the complete read set is actually enlisted in one stable RO-UoW and that the verifier cannot access writable ports.

Therefore this stage does not close LQ-02, TX-01, TX-02, or Launch Evidence verification readiness. Those remain BLOCKED / NOT READY until M2.9.3 integration and adapter evidence, projection disposition, and predicate traceability are complete.

## 14. Acceptance criteria for AUTH-31.2.6

- [x] Captured-head semantics and empty-ledger handling are defined.
- [x] Complete bounded scan from sequence 1 through the captured head is defined.
- [x] Page ordering, continuity, progress, and terminal conditions are defined.
- [x] Existing transaction-group metadata and membership invariants are translated into read-side proof requirements.
- [x] Hash-chain, hash-profile, and metadata-head validation requirements are defined.
- [x] FAIL versus UNVERIFIABLE semantics preserve the existing M2.9.6 distinction.
- [x] AUTH-31.2.3 exact-match and uniqueness semantics are preserved.
- [x] AUTH-31.2.4 single-snapshot dependency is explicit.
- [x] No method signature, SQL, schema field, index, migration, SQLite setting, or runtime behavior is invented.
- [x] No implementation, test execution, database operation, or Executor activation is authorized.
- [x] Launch Evidence remains NOT READY / BLOCKED pending the remaining owners' work.

Completion of this stage means the M2.9.6 read-side semantic contract is documented. It does not mean the implementation, RO-UoW integration, adapter behavior, or Launch Evidence verifier is ready.

## 15. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:
- modify the M2.9.6 source document or M2.9.2 schema;
- add or change repository methods, Protocols, SQL, tables, columns, indexes, cursors, or migrations;
- choose SQLite pragmas, journal mode, isolation level, lock strategy, timeout, or retry count;
- implement or execute readers, verifiers, database checks, fixtures, or tests;
- repair, rebuild, append, or mutate ledger data;
- change Evidence status semantics or the admitted Launch predicate;
- authorize process creation, credential issuance/consumption, Executor activation, or external side effects;
- change execution_enabled=false or any Executor disabled state;
- merge PR #102 or change its Draft status.

PR #102 remains Open, Draft, and unmerged. All Executors remain disabled.

---

AUTH-31.2.6 design contract closure. Documentation only; no implementation, schema, database, or test execution.
