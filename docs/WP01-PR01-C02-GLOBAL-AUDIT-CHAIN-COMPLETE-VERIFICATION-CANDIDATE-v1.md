# WP01 PR01 C-02 — Global Audit Chain Complete Verification Candidate v1

- Status: AUTHOR-SIDE TECHNICAL CANDIDATE; **NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Branch: `design/clea-v1-b01-ddl`
- Scope: define a complete, snapshot-bound audit ledger verification procedure suitable for WP06 admission and consistent with M2.10.8 IntegrityChecker.
- Non-goals: checkpointing, external anchoring, database tamper-proofing against a local administrator, changing event hash formulas, changing schema, or implementing runtime code.
- Safety: fresh-only; no historical import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

## 1. Decision sought

Adopt a rule that WP06 admission may rely on PolicyEvaluation events only after the complete current audit ledger has been verified from the trusted genesis hash through the ledger head observed inside the same active Write UoW used for admission.

This candidate deliberately chooses **full-ledger verification from genesis through the snapshot head**, rather than stopping at the last PolicyEvaluation event. It is stricter than a target-event prefix check: it also detects malformed or broken suffixes already present in the same ledger snapshot.

A successful task/revision-filtered query is not a chain verification. A successful hash check of only the events relevant to one task is not a chain verification. No checkpoint shortcut is defined or accepted here.

## 2. Authority and invariants inherited from WP03

The verifier MUST reuse the authoritative M2.10.8 event hash contract without modification:

- Genesis version: `clea-audit-genesis-v1`.
- Genesis hash: `6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`.
- Canonicalization: RFC 8785/JCS UTF-8; no extra Unicode normalization, trimming, case conversion, or locale transformation.
- Event canonicalization version: `clea-event-jcs-v1`.
- Event hash algorithm version: `clea-event-hash-v1`.
- Domain separator and 8-byte unsigned big-endian length framing exactly as M2.10.8 §5.2.
- `previous_event_hash` participates both in canonical_event JSON and as the decoded 32-byte previous digest frame.
- The full canonical_event includes envelope fields and the associated `audit_transactions` metadata specified by M2.10.8 §5.1.
- Event ordering is strictly `sequence_no ASC`; timestamps never establish ordering.
- Genesis and the complete profile registry are read from the same active database snapshot/transaction as the events.
- The metadata head is not an independent external trust anchor. The design does not claim resistance to a local administrator who can rewrite the entire database and its metadata consistently.

The verifier MUST reproduce the M2.9.6/M2.10.8 fixed vectors byte-for-byte, including the 894-byte canonical event, 25-byte domain separator, and expected event hash. This candidate does not restate or revise the canonical event field list or hash formula.

## 3. Verification Port placement

M2.10.8 already identifies an `AuditIntegrityVerifier` Port and an Infrastructure IntegrityChecker. This candidate does not add a second competing Port.

Candidate contract for a verifier instance bound to one active UoW:

```python
class AuditIntegrityVerifier(Protocol):
    def verify_current_ledger(self) -> AuditIntegrityVerification: ...
```

Candidate immutable result:

```python
@dataclass(frozen=True)
class AuditIntegrityVerification:
    status: IntegrityStatus  # PASS | FAIL | UNVERIFIABLE
    verified_through_sequence: int | None
    verified_head_hash: HexDigest | None
    failure_code: AuditIntegrityFailureCode | None
```

The concrete names and placement remain subject to M2.9.3/M2.10.8 Port adoption. The essential binding rule is not optional:

- The verifier adapter is constructed for, and uses only, the active UoW's single SQLite connection.
- In WP06 it is invoked on the active Write UoW connection after `BEGIN IMMEDIATE`.
- It must not open another connection, create a separate read snapshot, or consult a cached verifier result.
- It must not commit, rollback, mutate metadata, repair data, append events, or update projections.
- It returns detached immutable verification data; no cursor or connection escapes.
- A verifier instance must not be reused across UoWs.

If the current UoW architecture cannot expose the existing verifier on Write UoW without violating layering, the M2.9.3/M2.10.8 owner must resolve the placement. Do not silently create a hidden connection or bypass the UoW.

## 4. Snapshot and head capture

For WP06 admission:

1. Start the existing Write UoW and successfully acquire `BEGIN IMMEDIATE`.
2. On that same connection, read the authoritative installation metadata required by M2.10.8:
   - `last_event_sequence`;
   - `last_event_hash`;
   - `genesis_version`;
   - current canonicalization/hash algorithm metadata;
   - all `audit_hash_profile_range:` entries.
3. Retain this pair as the immutable verification target: `(snapshot_head_sequence, snapshot_head_hash)`.
4. Read all events and transaction rows using this same connection and transaction.
5. Before returning PASS, reread the head metadata and compare it to the captured pair. Since the active `BEGIN IMMEDIATE` transaction owns the writer reservation and this verifier performs no writes, a difference is an integrity/transaction-boundary contradiction, not a condition to silently refresh.
6. The full ledger must terminate exactly at the captured head. No event may exist beyond it, and the last event's hash must equal `snapshot_head_hash`.

Special empty-ledger case:

- `last_event_sequence = 0`;
- `last_event_hash = genesis hash`;
- no `audit_events` rows;
- no `audit_transactions` rows;
- initial profile metadata is internally consistent with the WP03 fresh-install contract.

Any other combination is FAIL if the contradiction is conclusively observed; otherwise UNVERIFIABLE.

## 5. Complete streaming verification algorithm

The algorithm verifies the entire ledger, not a task-filtered subset.

### 5.1 Bounded-memory sequential scan

- Set `expected_sequence = 1`.
- Set `expected_previous_hash = genesis_hash`.
- Read global event rows in strictly ascending `sequence_no`, joined to their owning `audit_transactions` row.
- Use deterministic keyset pagination: `sequence_no > last_seen_sequence ORDER BY sequence_no ASC LIMIT page_size`. Page size is an internal resource parameter, not a verification boundary.
- Each page is read on the same UoW connection/snapshot. Do not open a new connection per page.
- Process one event at a time and discard page/row buffers after validation; memory use is bounded by page size and bounded transaction-group metadata.
- No early success, partial prefix PASS, truncated scan, or “best effort” completion is allowed.
- If a page returns no rows before `snapshot_head_sequence` has been reached, the ledger has a sequence gap/truncation and verification fails.
- After reaching the captured head, issue a final existence check for any row with `sequence_no > snapshot_head_sequence`; any such row contradicts the captured metadata head.

### 5.2 Per-event validation

For each event row:

1. Require `sequence_no == expected_sequence`; reject gaps, duplicates, non-integer values, or non-positive sequence values.
2. Require `previous_event_hash == expected_previous_hash` using exact lowercase 64-hex representation and strict 32-byte decoding.
3. Resolve exactly one valid `audit_transactions` row for `transaction_id`; no row, multiple rows, or malformed metadata is not a successful event.
4. Validate transaction purpose against the WP03 authoritative allowlist.
5. Validate event envelope types, required/nullable fields, identifier formats, and event-specific schema version using the authoritative read-only EventSchemaRegistry.
6. Resolve exactly one applicable hash profile range for this sequence. Validate profile ranges are ordered, non-overlapping, gap-free from sequence 1 through head, and consistent with the current metadata keys. Unknown/missing/ambiguous profile is not PASS.
7. Reconstruct canonical_event using the exact M2.10.8 §5.1 field set, including the joined transaction metadata. No field may be omitted, invented, normalized, or sourced from a different snapshot.
8. JCS-canonicalize to exact UTF-8 bytes.
9. Recompute the event hash using the exact versioned domain separator, framing, previous-hash bytes, and SHA-256 algorithm.
10. Compare recomputed hash to stored `event_hash` using constant-time digest comparison where supported.
11. Advance `expected_previous_hash` to the recomputed digest and increment `expected_sequence`.

A matching stored hash is insufficient if schema, transaction metadata, profile mapping, or canonical event reconstruction cannot be validated.

### 5.3 Transaction-group validation

For every transaction encountered, validate the group as a whole:

- exactly one `audit_transactions` row exists;
- all events with that transaction_id agree on purpose and transaction metadata;
- `expected_event_count` equals the actual number of events in the transaction;
- `first_sequence` and `last_sequence` equal the actual minimum and maximum sequence;
- transaction ordinals are exactly 1..N with no duplicate, gap, or extra ordinal;
- sequence numbers within the group are contiguous;
- all group events have the transaction's `recorded_at_utc`;
- event foreign-key and causal references resolve according to the authoritative event contract;
- no event refers to a transaction row whose group membership is inconsistent.

A transaction may span a pagination page boundary. The verifier must carry only the current group's bounded validation state across pages and must not mark that group verified until its final member is observed. A transaction group that never closes by the declared `last_sequence` is invalid.

The group validator must not assume a maximum group size that is absent from the authoritative contract. If resource limits prevent completing a group, return UNVERIFIABLE rather than partial PASS.

### 5.4 Final head validation

After the final event:

- `expected_sequence == snapshot_head_sequence + 1`;
- the final recomputed event hash (or genesis hash for an empty ledger) equals `snapshot_head_hash`;
- no event exists above the snapshot head;
- all encountered transaction groups are closed and valid;
- all profile ranges and metadata are internally consistent;
- the same-connection head reread equals the captured pair.

Only then may the verifier return PASS.

## 6. Binding PolicyEvaluation query results to the verified ledger

The WP06 admission read-set remains inside the same Write UoW:

1. Read TaskRecord, exact TaskRevision, and Task Projection.
2. Query the candidate PolicyEvaluation event set for the exact task/revision.
3. Validate event payloads, evaluation_id relationships, transaction grouping, and the WP06 allow-candidate predicate.
4. Run complete global ledger verification on the same UoW connection and snapshot.
5. Ensure every event returned by the PolicyEvaluation query is represented in the verified global scan and its exact immutable event identity/hash matches the query result. The simplest safe implementation may collect the queried event IDs and compare them during the streaming scan; it must not retain the entire ledger in memory.
6. Only if both the query-specific predicate and the complete ledger verifier return their required successful outcomes may WP06 proceed to authorization admission writes.
7. Keep all reads, verification, authorization writes, and required audit events within the same Write UoW transaction.

Ordering of steps 2–4 may be optimized only if all reads remain on the same connection/transaction and the verifier's result is not reused outside that UoW. No task-only query result can bypass step 4.

## 7. Result semantics

- **PASS:** every event from genesis through the captured current head, every transaction group, every applicable profile range, and the metadata head has been completely verified on the same active UoW connection.
- **FAIL:** a conclusive contradiction is observed, such as sequence gap/duplicate, previous-hash mismatch, recomputed-hash mismatch, invalid transaction group, unsupported event schema, invalid profile range, or metadata/head contradiction.
- **UNVERIFIABLE:** verification cannot be completed or the evidence is insufficient, including SQL/connection/snapshot errors, lock/resource timeout, unsupported schema/profile version, decode/canonicalization failure whose cause cannot establish a definitive persisted contradiction, or interrupted/incomplete scan.

Never map UNVERIFIABLE to PASS. Never translate an integrity failure into “no matching PolicyEvaluation.” Do not retry automatically. A retry, if separately authorized, must start a new UoW and repeat the complete admission read set and full verification.

The precise stable Application error identifiers and mapping to existing `ApplicationError(code, safe_message, retryable=False)` remain part of C-02 error-taxonomy closure; this candidate does not invent those identifiers.

## 8. Resource and operational behavior

Full-ledger verification is O(N) in the number of audit events and O(P + G) working memory, where P is configured page size and G is the currently open transaction group's bounded metadata. It is not constant-time and cannot be made so by silently skipping old rows.

Required behavior:

- page size is configurable within an implementation-defined safe range and cannot change correctness;
- no maximum sequence, age, or row-count cutoff may produce PASS;
- timeout, cancellation, disk/SQL error, memory/resource guard, or inability to finish returns UNVERIFIABLE;
- telemetry may report elapsed time, rows scanned, page count, and terminal status, but must not expose payload secrets;
- performance benchmarks must include empty, small, representative, and large synthetic ledgers, plus large transaction groups and non-default page boundaries;
- no new index is presumed necessary; measure EXPLAIN QUERY PLAN and realistic data before proposing DDL changes;
- verification is read-only and has no repair side effects.

If full-ledger verification cost is unacceptable, the result is a documented performance blocker requiring a separately adopted trusted-checkpoint architecture. It is not permission to verify a suffix or task subset and call it complete.

## 9. Threat model and explicit limits

This verification establishes internal consistency of the ledger presented by the active SQLite snapshot, anchored at the configured genesis hash and checked through the metadata head.

It does **not** establish protection against an attacker with sufficient local control to rewrite the entire database, its genesis metadata, all events, and all hashes consistently. M2.10.8 explicitly excludes external anchoring at this stage. Do not describe this verifier as tamper-proof against a local administrator or as non-repudiation.

The verifier also does not prove that a business event is truthful. It proves that the event history is internally consistent under the adopted event schema and hash contract. WP06 still must validate authorization-specific predicates, bindings, policy semantics, and event cardinality.

## 10. Required tests before adoption/implementation

All tests must use isolated fresh databases and synthetic event fixtures. No user activity database, production token, real attempt, Executor, or external side effect.

### 10.1 Positive tests

- empty ledger exactly matches genesis metadata;
- one-event ledger matches the M2.9.6 fixed vector;
- multi-page ledger verifies across every possible page boundary;
- transaction groups split across page boundaries still validate;
- multiple hash profile ranges verify with exact sequence applicability (test fixtures only if a future profile is formally approved);
- full ledger ends exactly at captured metadata head;
- task/revision query results reconcile to records encountered in the full scan;
- verification uses one connection and one snapshot/Write UoW.

### 10.2 Negative and fault-injection tests

- missing first, middle, or final sequence;
- duplicate/out-of-order sequence;
- previous hash mismatch;
- stored event hash mismatch;
- malformed hash encoding;
- missing/duplicate transaction row;
- wrong expected count, first/last sequence, ordinal, purpose, or recorded_at;
- transaction group with a page split, missing final member, or extra member;
- unknown event type/schema version;
- missing, overlapping, gapped, reordered, or unknown hash profile range;
- genesis metadata mismatch;
- metadata head sequence/hash mismatch;
- row exists above captured head;
- payload storage/decode/canonicalization failure;
- SQL error during a middle page;
- lock/resource timeout and cancellation;
- head reread mismatch;
- query result event absent from full scan or with different hash;
- verifier attempts to open a second connection;
- verifier attempts mutation/commit/rollback;
- no failure mode returns PASS or empty-event semantics.

### 10.3 Compatibility and vector evidence

- exact M2.9.6 fixed canonical_event bytes and event_hash;
- exact M2.10.8 genesis hash;
- existing AuditEventRepository `append/read_after` signatures unchanged;
- no new table, column, trigger, or index;
- no change to event hash formula, canonicalization profile, schema registry, or owner-adopted digest decisions.

## 11. Open decisions and adoption blockers

This candidate does not close C-02 by itself. The following must be explicitly resolved:

1. M2.9.3/M2.10.8 owner adoption of the verifier's UoW-bound placement and exact Port contract.
2. Whether the existing `AuditIntegrityVerifier` Port can be surfaced on Write UoW without a layering violation, or whether its application invocation must be bound through an existing Application Service/UoW capability.
3. Exact authoritative EventSchemaRegistry read API and whether historical event versions needed for verification remain available for all supported ledger history.
4. Exact transaction metadata retrieval/validation contract and any schema constraints not yet reflected in the DDL.
5. Exact mapping of FAIL versus UNVERIFIABLE for each infrastructure, decoding, schema, and persisted-integrity condition.
6. Stable Application error identifiers and safe messages.
7. Resource/time budgets and performance evidence for full-ledger scans.
8. Independent review of algorithm, canonical bytes, transaction grouping, snapshot binding, and failure semantics.
9. Formal adoption record update before implementation authorization.

No checkpoint is available or assumed. No index/DDL change is proposed. If performance later motivates a checkpoint, it requires a separate design with a trust anchor independent of the mutable ledger and a formally adopted rollback/replacement threat model.

## 12. Status

- Global complete verification: **CANDIDATE ONLY / NOT ADOPTED**.
- C-02: **OPEN**.
- WP01 E1: **NOT PASSED**.
- WP03 implementation: **BLOCKED / NOT STARTED**.
- Runtime, DDL, migrations, and tests changed: **none**.
- Tests executed: **none**.
- Owner adoption or independent review claimed: **none**.

## 13. Source documents

- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/WP01-PR01-C02-READ-CONTRACT-CLOSURE-PACKAGE-v1.md`
- `docs/WP01-PR01-C02-WP03-POLICY-EVALUATION-EVENT-QUERY-CANDIDATE-v1.md`
- `docs/WP01-PR01-C02-ERROR-TAXONOMY-AND-READ-PORT-AUDIT-v2.md`
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`

This document is an author-side proposal. It neither amends the authoritative WP03 design nor changes the owner adoption record.
