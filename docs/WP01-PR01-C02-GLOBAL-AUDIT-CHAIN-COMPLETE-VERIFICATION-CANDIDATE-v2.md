# WP01 PR01 C-02 — Global Audit Chain Complete Verification Candidate v2

- Status: AUTHOR-SIDE TECHNICAL CANDIDATE; **NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Branch: `design/clea-v1-b01-ddl`
- Supersedes for review purposes: v1 candidate only; v1 remains immutable historical evidence.
- Scope: define a complete, same-snapshot, full-ledger chain verification capability for WP06 admission, with explicit separation from the broader WP03 IntegrityChecker workflow.
- Non-goals: checkpointing, external anchoring, local-administrator tamper-proofing, hash formula changes, schema/DDL changes, runtime implementation, or test execution.
- Safety: fresh-only; no historical import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

## 1. Decision sought

Adopt the rule that WP06 admission may rely on PolicyEvaluation audit events only after the complete current audit ledger has been verified from the trusted genesis value through the current metadata head, using the same active Write UoW connection and transaction as the admission read set and writes.

A task/revision-filtered event query is not a chain verification. A verified prefix, suffix, selected subset, or mutable local checkpoint is not a complete chain verification. This candidate requires a sequential scan from sequence 1 through the captured head and rejects partial completion.

The v2 revision resolves the v1 review findings by:
1. separating the read-only full-chain verification core from the broader WP03 IntegrityChecker workflow;
2. defining a transaction-group validation algorithm that does not retain all event IDs in a group;
3. using the existing schema's primary/unique indexes for bounded point lookups and group aggregates, without proposing new indexes;
4. separating persisted contradictions (FAIL) from inability to verify (UNVERIFIABLE);
5. making the UoW exposure shape an explicit proposal, not an existing approved M2.9.3 contract.

## 2. Authority and immutable inherited rules

The verifier MUST reuse the authoritative M2.9.6/M2.10.8 event hash contract unchanged:

- Genesis version: `clea-audit-genesis-v1`.
- Genesis hash: `6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8`.
- Canonicalization: RFC 8785/JCS UTF-8; no extra Unicode normalization, trimming, case conversion, or locale transformation.
- Event canonicalization version: `clea-event-jcs-v1`.
- Event hash algorithm version: `clea-event-hash-v1`.
- Domain separator, 8-byte unsigned big-endian length framing, previous-hash framing, canonical event field set and transaction metadata fields are exactly those specified by M2.9.6/M2.10.8.
- `previous_event_hash` participates both in canonical_event JSON and as the decoded 32-byte previous digest frame.
- Event ordering is strictly `sequence_no ASC`; timestamps never establish ordering.
- Genesis, profile registry, event rows, and transaction rows are read from the same database snapshot/transaction.
- Metadata head is not an independent external trust anchor. No claim is made against an actor able to rewrite the entire local database and metadata consistently.

The M2.9.6 fixed vectors MUST remain byte-for-byte unchanged, including the canonical event bytes, domain separator, and expected event hash. The genesis fixed value MUST remain unchanged. This candidate does not redefine or duplicate the hash formula.

## 3. Capability boundary: chain verifier versus WP03 IntegrityChecker

M2.10.8 §10.1 defines a broader IntegrityChecker inventory. It includes schema migration/user-version/schema-format consistency; genesis and profile metadata; SQLite `integrity_check` and `foreign_key_check`; sequence and event-hash validation; event schema support; transaction group validation; metadata head; projection last-event consistency; five-event semantics; result/evidence source constraints; and payload secret/size constraints.

The capability specified here is deliberately narrower:

**FullLedgerChainVerifier** (working capability name; not a second adopted Port) verifies:
- genesis and hash-profile metadata needed for the event chain;
- complete event sequence continuity;
- event schema/canonicalization/hash validity;
- transaction row linkage and complete transaction-group structural invariants;
- event-specific causal references declared by the authoritative event schema;
- exact metadata head agreement.

It does **not**, by itself, certify:
- whole-database SQLite page integrity or `PRAGMA integrity_check`;
- whole-database `PRAGMA foreign_key_check` across unrelated tables;
- projection correctness/rebuildability;
- all business base-record predicates;
- the complete five-event business semantics beyond the event-specific reference checks explicitly included in the chain contract;
- result/evidence source policy;
- payload secret/size policy unless separately included in the event schema validator and explicitly reported as part of the enclosing IntegrityChecker result.

The WP03 Infrastructure IntegrityChecker remains the broader orchestrator and must not be replaced by this capability. A PASS from the chain verifier means only that its stated chain-verification scope passed.

## 4. Two distinct invocation workflows

### 4.1 WP06 admission invocation

WP06 already owns an active Write UoW for the admission transaction.

1. Open the existing Write UoW and acquire `BEGIN IMMEDIATE`.
2. Read Task, exact TaskRevision, Task Projection, PolicyEvaluation event set, and required authorization/policy facts through the same active UoW.
3. Invoke the read-only full-ledger chain verifier bound to this exact Write UoW connection and snapshot.
4. Reconcile every PolicyEvaluation event returned by the task/revision query against the full-ledger scan using exact event identity, sequence, and stored hash.
5. Proceed only when both the WP06-specific predicates and full-ledger chain verification return their required successful outcomes.
6. Keep admission writes and required audit events in this same Write UoW.

The verifier MUST NOT append `audit.integrity_check_started` or `audit.integrity_check_passed`, mutate metadata, repair records, or commit/rollback. WP06 admission must not trigger the standalone IntegrityChecker event lifecycle.

### 4.2 Standalone WP03 IntegrityChecker workflow

The existing M2.10.8 §10.1 lifecycle remains authoritative:
1. complete read-only preflight and capture `snapshot_head`;
2. open a new Write UoW and acquire `BEGIN IMMEDIATE`;
3. reread and compare the current head;
4. if the head changed, abandon the preflight and restart the complete preflight; do not use a stale snapshot;
5. only after a successful head recheck, append `audit.integrity_check_started`;
6. verify the closed range including the started event;
7. append a passed assertion only when the required checked range is valid;
8. if preflight, head recheck, or closed-range verification finds a damaged chain, rollback the entire integrity-check UoW, including the started event; do not append an assertion to an untrusted chain.

The full-ledger chain verifier is a side-effect-free primitive that may be used by both workflows. The orchestrator, not the verifier, owns lifecycle events, lock acquisition, retries of preflight, and rollback.

## 5. Port and UoW binding proposal — NOT YET ADOPTED

M2.10.8 lists an `AuditIntegrityVerifier` Port, but M2.9.3's current ReadOnlyUnitOfWork and Write UnitOfWork contracts do not define a verifier member or a verifier factory bound to the Write UoW connection. Therefore no exact verifier invocation shape is currently treated as approved.

**Candidate proposal:** expose a UoW-scoped read-only verification capability from the active Write UoW, conceptually:

```python
class AuditIntegrityVerificationCapability(Protocol):
    def verify_current_ledger(self) -> AuditIntegrityVerification: ...

class UnitOfWork(Protocol):
    # existing members remain unchanged unless owner adopts this addition
    audit_integrity: AuditIntegrityVerificationCapability
```

This is a proposed contract shape only. The capability must be created by Infrastructure using the exact connection owned by the active UoW. Application receives only the narrow capability and immutable result; it never receives the SQLite connection or imports the Infrastructure implementation.

Alternative injection arrangements may be accepted if they satisfy all of these invariants:
- exactly one active UoW connection and transaction;
- no hidden connection or independent snapshot;
- no cached result or cross-UoW capability reuse;
- no cursor/connection escapes;
- verifier is read-only and cannot commit or rollback;
- Application dependency direction from M2.9.3 remains intact.

No UoW member is added to M2.9.3 by this candidate. Owner adoption is required before changing the authoritative interface document.

Candidate result:

```python
@dataclass(frozen=True)
class AuditIntegrityVerification:
    status: IntegrityStatus  # PASS | FAIL | UNVERIFIABLE
    verified_through_sequence: int | None
    verified_head_hash: HexDigest | None
    failure_code: AuditIntegrityFailureCode | None
```

Exact concrete names, result fields, error identifiers, and Port placement remain open for owner adoption.

## 6. Snapshot and head capture

For WP06, after `BEGIN IMMEDIATE`, read on the active connection:
- `last_event_sequence`;
- `last_event_hash`;
- `genesis_version`;
- current canonicalization/hash algorithm metadata;
- every `audit_hash_profile_range:` metadata row.

Capture immutable target `(head_sequence, head_hash)`. Read events and transaction metadata on the same connection. Before PASS, reread the head and require exact equality with the captured pair. A mismatch is a conclusive transaction/snapshot contradiction; do not silently refresh inside the same admission attempt.

Empty ledger is valid only when all conditions hold:
- `last_event_sequence=0`;
- `last_event_hash` equals the fixed genesis hash;
- zero `audit_events` rows;
- zero `audit_transactions` rows;
- initial profile metadata exactly matches the fresh-install contract.

Any inconsistent empty-ledger combination is FAIL when positively established; inability to read required metadata is UNVERIFIABLE.

## 7. Full-ledger sequential scan

### 7.1 Scan algorithm

- Initialize `expected_sequence=1` and `expected_previous_hash=genesis_hash`.
- Read global event rows joined to their owning transaction row in ascending sequence order.
- Use keyset pagination: `sequence_no > last_seen_sequence ORDER BY sequence_no ASC LIMIT page_size`.
- All pages use the same UoW connection and snapshot.
- Validate each row completely before advancing the expected sequence/hash.
- An empty page before the captured head is reached is a gap/truncation failure.
- After reaching the head, explicitly check that no event row exists above the captured head.
- Do not return PASS on a prefix, timeout, cancellation, partial page, or interrupted scan.

### 7.2 Per-event validation

For each event:
1. `sequence_no` must equal the expected positive integer.
2. `previous_event_hash` must be canonical lowercase 64-hex and equal the expected previous digest.
3. Exactly one owning `audit_transactions` row must exist.
4. Transaction purpose must be in the authoritative WP03 allowlist.
5. Envelope and event-specific schema must validate using the authoritative versioned EventSchemaRegistry.
6. Exactly one profile range must apply to this sequence.
7. Canonical event fields must be reconstructed exactly as M2.10.8 §5.1 defines, including transaction metadata from the joined row.
8. JCS bytes and event hash must be recomputed exactly.
9. Stored hash must match the recomputed digest.
10. Validate the event's schema-declared causal references using the point-lookup algorithm in §9.
11. Advance the expected sequence and previous hash.

No missing transaction metadata may be reconstructed from neighboring events or a different connection.

## 8. Transaction-group validation without retaining group event IDs

### 8.1 Authoritative schema facts available

M2.9.2 §4.6 defines:
- `audit_transactions.transaction_id` as primary key;
- `audit_events.event_id` as primary key;
- `audit_events.sequence_no` as unique;
- `UNIQUE(audit_events.transaction_id, audit_events.transaction_ordinal)`;
- an FK from `audit_events.transaction_id` to `audit_transactions.transaction_id`;
- `idx_audit_events_task_sequence`, `idx_audit_events_auth_sequence`, `idx_audit_events_attempt_sequence`, and `idx_audit_events_type_sequence`.

The unique `(transaction_id, transaction_ordinal)` index has `transaction_id` as its leftmost key and can support a group-scoped aggregate/lookup. The primary key on `event_id` supports event-identity point lookup. This candidate proposes no new index and no DDL change.

### 8.2 One aggregate query per encountered transaction

When the sequential scan first encounters a transaction ID, load its one transaction row and execute one aggregate query over `audit_events WHERE transaction_id = ?`. The query returns only scalar aggregates, not all group rows:

- `COUNT(*)`;
- `MIN(sequence_no)`, `MAX(sequence_no)`;
- `MIN(transaction_ordinal)`, `MAX(transaction_ordinal)`;
- `COUNT(DISTINCT transaction_ordinal)`;
- `COUNT(DISTINCT sequence_no)`;
- count of rows whose `recorded_at_utc` differs from the transaction row's timestamp.

Require:
- count equals `expected_event_count`;
- min/max sequence equal `first_sequence/last_sequence`;
- count equals `last_sequence - first_sequence + 1`;
- min ordinal is 1 and max ordinal equals expected count;
- distinct ordinal count equals expected count;
- distinct sequence count equals expected count;
- mismatched event recorded_at count is zero.

Given the schema's unique sequence and unique (transaction_id, ordinal) constraints, these aggregate equalities establish no ordinal or sequence gaps within the declared contiguous range without retaining a per-event ID map.

The transaction row's CHECK already requires `expected_event_count = last_sequence - first_sequence + 1`; the verifier must still compare the actual event aggregate to that row. A valid transaction group is contiguous in the global sequence. If a transaction ID reappears after another transaction's sequence, its aggregate count cannot equal the full declared sequence interval, and the group fails.

The aggregate is run on the same connection/snapshot as the scan. It may see later rows in the same transaction group even when the current page has not reached them; this is intentional and safe because the snapshot is fixed. The sequential scan still recomputes every event hash in global order.

### 8.3 Detect transaction rows with no events

Maintain only a scalar count of distinct transaction groups encountered during the global scan. At completion, compare it to the total number of `audit_transactions` rows in the same snapshot. Since every event has an FK to a transaction row, all encountered group IDs are distinct when their sequence intervals are valid, and each group aggregate is validated, a count mismatch detects unused transaction rows. If the database FK check or table consistency is otherwise unavailable, the broader WP03 IntegrityChecker remains responsible for the whole-database FK audit.

### 8.4 Resource complexity

The verifier does not retain all event IDs or all rows of a transaction group. Working memory is:
- O(P) for the current scan page;
- O(1) scalar state for sequence/head and transaction aggregates;
- O(S + R) for one event's decoded/canonical payload and its schema-declared references;
- O(1) active profile state when profile metadata is streamed in key order.

Here P is configured page size, S is the maximum size of one event's decoded/canonical representation, and R is the number of references declared by one event schema. This is independent of the largest transaction-group size G: **there is no O(G) retained group map**.

This is a bounded-memory claim only if the authoritative event schema contract supplies finite per-event payload/reference bounds and the implementation enforces them before allocation. M2.10.8's payload safety inventory requires such limits to be checked, but the exact numeric per-event limits must be resolved against the event catalogue. Until those limits are authoritative and enforced, report memory as O(P + S + R), with S/R not yet numerically bounded; do not call it a fully proven fixed memory ceiling.

If a payload exceeds its authoritative maximum, that is a persisted contract violation (FAIL). If a resource guard or runtime failure prevents decoding/validation before a conclusion can be established, return UNVERIFIABLE.

## 9. Causal-reference validation using indexed point lookups

The verifier must not retain an event-ID map for a transaction group.

For each event, the authoritative event schema validator returns a finite list of typed causal-reference requirements for that one event. Each requirement states:
- referenced event ID;
- expected event type;
- relation scope (same transaction, same task/revision, or other exact scope defined by the event contract);
- any required sequence ordering constraint.

For each reference, execute a point lookup by `audit_events.event_id` (the primary key) on the same connection/snapshot and compare the returned row to the requirement. Missing row, wrong event type, wrong transaction/scope, or invalid ordering is FAIL when the persisted contradiction is established. The referenced event's own schema and hash are independently verified when the global sequential scan reaches its row.

Reference extraction must be schema-driven, not based on arbitrary recursive key-name matching. The event schema must cap the number of causal references per event. No untrusted payload may choose a SQL identifier or alter query shape.

This method uses O(R) per-event reference memory, not O(G) group memory. It performs indexed point reads; no new event-ID index is needed because `event_id` is the table primary key.

If the event catalogue cannot enumerate a causal reference's expected type/scope, that contract is incomplete and verification is UNVERIFIABLE until the authoritative registry is complete. Do not infer reference semantics from field names.

## 10. Profile metadata validation as a stream

Read `audit_hash_profile_range:` metadata ordered by key. Validate one row at a time:
- exact 19-digit zero-padded start-sequence key;
- JCS JSON value has exactly `start_sequence`, `canonicalization_version`, `hash_algorithm_version`;
- key and value start sequence agree;
- first profile begins at sequence 1;
- starts are strictly increasing;
- no start exceeds head+1;
- each profile applies through the sequence before the next profile;
- every event sequence is covered exactly once;
- current single-value canonicalization/hash metadata equals the final profile;
- every profile version is supported by the verifier's historical registry.

Retain only the previous and current profile rows. Unknown but structurally valid profile algorithms that the current runtime cannot verify are UNVERIFIABLE. Malformed, overlapping, missing, reordered, or contradictory persisted metadata is FAIL when positively established. The initial profile is required even for an empty ledger and must match the fresh-install contract.

## 11. PolicyEvaluation query reconciliation

WP06's exact task/revision PolicyEvaluation query remains a separate application predicate. Collect only the finite query result set required by the WP06 read contract (not the entire ledger). During the full sequential scan, match each queried event's event ID, sequence, and stored hash to the verified row. At completion, every queried event must have been encountered exactly once; no query result may point outside the captured head or mismatch the scanned record.

The full scan does not replace WP06 validation of:
- task and exact TaskRevision identity;
- projection state;
- evaluation_id and terminal-event relationships;
- policy result semantics;
- authorization bindings and admission predicates.

A missing/mismatched queried event is a conclusive integrity contradiction, not an empty query result.

## 12. FAIL versus UNVERIFIABLE

Apply the following evidence-based distinction:

**FAIL** only when the persisted snapshot provides a conclusive contradiction against an authoritative rule, for example:
- sequence gap, duplicate, out-of-order row, or row above head;
- previous-hash or recomputed-hash mismatch;
- malformed persisted hash encoding;
- transaction row/event aggregate mismatch;
- invalid causal reference with a fully known expected type/scope;
- malformed or contradictory profile metadata;
- persisted event declares a schema version that the authoritative event catalogue positively declares invalid for that event type;
- persisted payload exceeds an authoritative schema size/shape constraint;
- metadata head contradicts the actual complete chain.

**UNVERIFIABLE** when verification cannot reach a reliable conclusion, for example:
- SQL/connection/snapshot error;
- lock timeout, cancellation, resource exhaustion, or interrupted scan;
- required historical schema validator is absent from the verifier runtime even though the version may be valid;
- authoritative schema/profile registry cannot be loaded;
- an algorithm/profile version is unknown to this verifier and no authoritative rule proves the persisted declaration invalid;
- payload decode/canonicalization infrastructure fails for an environmental or indeterminate reason;
- required Port/UoW binding is unavailable or cannot prove same-connection ownership.

A persisted version that is known by the authoritative catalogue to be forbidden is FAIL. A version that may be valid but cannot be interpreted by the current runtime is UNVERIFIABLE. Do not use a blanket “unsupported version” mapping for both cases.

Neither status may be mapped to PASS. Do not map integrity failure to “no matching PolicyEvaluation.” No automatic retry. Any separately authorized retry must start a new UoW and repeat the entire WP06 read set and full verification.

Exact stable Application error identifiers and safe messages remain open under C-02; this candidate does not invent them.

## 13. Chain verifier result and broader IntegrityChecker result

The chain verifier returns only its chain-scope result. The broader WP03 IntegrityChecker must separately aggregate:
- SQLite `integrity_check` and `foreign_key_check`;
- schema/migration/version compatibility;
- projection and business-record consistency;
- five-event semantics and related base records;
- result/evidence source constraints;
- payload secret/size controls not already included in chain schema validation;
- the full chain verifier outcome.

The enclosing IntegrityChecker may return PASS only when every required check in its authoritative inventory passes. A chain verifier PASS is necessary but not sufficient for the broader IntegrityChecker PASS.

The WP03 standalone event lifecycle and rollback rules in §4.2 remain unchanged.

## 14. Resource, performance, and operational rules

- Full-ledger verification is O(N) event processing plus indexed per-transaction aggregate queries and indexed causal-reference lookups.
- Page size affects performance and O(P) memory only; it never changes correctness.
- No age, row-count, sequence, or time cutoff may produce PASS.
- A timeout, cancellation, resource guard, or incomplete scan returns UNVERIFIABLE.
- Telemetry may include elapsed time, events scanned, page count, transaction groups checked, point lookups, and terminal status; never log payload secrets.
- Benchmark empty, small, representative, and large ledgers; large transaction groups; maximum allowed single-event payload; high causal-reference count; and varied page boundaries.
- Capture EXPLAIN QUERY PLAN evidence for sequence scan, transaction aggregate, and event-ID point lookup before implementation sign-off.
- No new index, table, column, trigger, or migration is proposed.
- If full scan cost is unacceptable, document a performance blocker. Do not switch to suffix/task-only verification. A checkpoint architecture requires separate design, independent trust anchor, and adopted rollback/replacement threat model.

## 15. Required tests before adoption/implementation

All tests use isolated fresh databases and synthetic fixtures. No user activity DB, production token, real attempt, Executor, or external side effect.

Positive:
- exact empty ledger/genesis state;
- M2.9.6 fixed single-event vector;
- multi-page scan across every page boundary;
- group aggregate validation for single- and multi-event transactions;
- very large synthetic transaction group without group-sized memory growth;
- transaction ID reappearing after an interleaved group is rejected;
- causal references before/after their source row, with type/scope/order checks;
- multiple profile ranges, streamed with exact boundaries;
- query result reconciliation;
- same connection and same snapshot proof;
- exact final metadata head.

Negative/fault:
- missing/duplicate/out-of-order sequence;
- previous hash and event hash mismatch;
- malformed hash bytes;
- missing transaction row, empty transaction row, duplicate or mismatched group metadata;
- ordinal gaps/duplicates and sequence gaps;
- recorded_at mismatch;
- invalid typed causal reference, wrong group/scope, wrong order;
- missing/overlapping/reordered/unknown profile range;
- genesis/head mismatch and row above head;
- known-invalid schema version versus runtime-missing historical validator;
- malformed payload versus transient decode/resource failure;
- SQL failure mid-scan, lock timeout, cancellation, head mismatch;
- second connection attempt, cursor escape, mutation, commit, rollback;
- no partial scan or failure mode returns PASS.

Compatibility:
- exact M2.9.6 canonical event/hash fixed vector and M2.10.8 genesis;
- existing AuditEventRepository `append/read_after` signatures unchanged;
- M2.9.2 physical schema unchanged;
- no new DDL objects or migrations;
- no change to TaskRevision digest owner decisions.

No tests have been run as part of this design candidate.

## 16. Open adoption blockers

1. Owner adoption of the verifier capability's exact UoW-bound placement and signature.
2. M2.9.3 interface update, if any, to expose the capability without violating layering.
3. Complete event-catalogue declaration of causal references, expected target types/scopes/order, and finite per-event reference limits.
4. Authoritative per-event payload-size/shape limits required to prove a numeric memory ceiling.
5. Historical EventSchemaRegistry availability and version-retention policy.
6. Exact stable Application error identifiers and safe messages.
7. Performance budgets and measured EXPLAIN QUERY PLAN/benchmark evidence.
8. Independent algorithm and threat-model review.
9. Formal owner adoption record update before any implementation authorization.

No checkpoint is defined. No DDL/index change is proposed. No implementation authorization is granted.

## 17. Status and non-authorization

- Full-ledger chain algorithm: **REVISED CANDIDATE v2 / NOT ADOPTED**.
- Transaction-group O(G) memory retention: **REMOVED**; aggregate-based validation proposed.
- Causal-reference O(G) map: **REMOVED**; schema-driven PK point lookups proposed.
- Fixed numeric memory ceiling: **NOT YET PROVEN**, pending authoritative per-event payload/reference limits.
- Port/UoW exposure: **PROPOSAL ONLY / OWNER DECISION REQUIRED**.
- Broader WP03 IntegrityChecker: **UNCHANGED**.
- C-02: **OPEN**.
- WP01 E1: **NOT PASSED**.
- WP03 implementation: **BLOCKED / NOT STARTED**.
- Runtime, DDL, migrations, and tests changed: **NONE**.
- Tests executed: **NONE**.
- Owner adoption or independent review claimed: **NONE**.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 18. Source documents

- `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md`
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/WP01-PR01-C02-WP03-FULL-CHAIN-CANDIDATE-CONSISTENCY-AUDIT-v1.md`
- `docs/WP01-PR01-C02-READ-CONTRACT-CLOSURE-PACKAGE-v1.md`
- `docs/WP01-PR01-C02-WP03-POLICY-EVALUATION-EVENT-QUERY-CANDIDATE-v1.md`
- `docs/WP01-PR01-C02-ERROR-TAXONOMY-AND-READ-PORT-AUDIT-v2.md`

This candidate is a design artifact only. It does not amend or supersede any authoritative design or adoption record.
