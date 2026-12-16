# C1 Ordinal-2 Materialization Acceptance Contract

Status: DESIGN CLOSED — IMPLEMENTATION AND RUNTIME EVIDENCE OPEN  
Date: 2026-12-16  
Applies to: `c1_0002_core_schema_baseline_v1`  
Normative inputs:
- `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`
- `docs/WP01-PR01-C05-F08-F20-C1-LINEAGE-AND-OLD-RUNNER-FENCE-DECISION.md`

This document defines how a future implementation proves that the ordinal-2 artifact was admitted, applied atomically, committed, and independently verified. It does not contain executable SQL, does not authorize migration execution, and does not claim that any test has run. `execution_enabled=false`; all Executors and the Production Credential Issuer remain disabled.

## 1. Acceptance outcome

A migration run has exactly one terminal classification:

- `ACCEPTED_COMMITTED`: the exact artifact was admitted, all 79 statements executed in order in one transaction, all in-transaction postconditions passed, the C1 ledger and `user_version=2` were finalized, COMMIT was positively acknowledged, and a new read-only connection independently verified the committed state.
- `CONFIRMED_NOT_COMMITTED`: the transaction is proven absent and the database exactly matches the admitted pre-migration baseline. This is a diagnostic outcome, not permission for an automatic retry.
- `BLOCKED_PRECONDITION`: admission or preflight failed before the transaction began; no mutating statement ran.
- `ROLLED_BACK_CONFIRMED`: a failure before COMMIT was followed by a positively confirmed rollback and exact pre-state verification.
- `COMMIT_UNRESOLVED`: COMMIT outcome cannot be proven either way. No retry, second migration attempt, downgrade, or fallback is permitted.
- `COMMITTED_POSTFLIGHT_FAILED`: COMMIT was acknowledged, but independent postflight failed. The database is treated as migrated-but-untrusted; no rollback or rerun is permitted.
- `RECOVERY_BLOCKED`: lineage, source inventory, ledger, schema, storage, or transaction state is contradictory, unavailable, or otherwise not classifiable.

Only `ACCEPTED_COMMITTED` establishes ordinal-2 acceptance. A successful SQL execution loop or a successful COMMIT alone is insufficient.

## 2. Admission and immutable inputs

Before opening the write transaction, the runner MUST establish and record:

1. C1 lineage identity and exact ordinal-1 artifact ID/checksum.
2. Exact ordinal-1 committed ledger row and lineage-state row.
3. Exact source inventory and disposition `NO_LEGACY_SOURCE`; no source drift from the accepted ordinal-1 descriptor.
4. `PRAGMA user_version=1`, with agreement to the C1 ordinal-1 ledger.
5. No ordinal-2 ledger row, no ordinal-2 application objects, and no unexplained schema objects.
6. Database encoding and expected baseline fingerprint exactly match the frozen ordinal-2 manifest precondition.
7. The artifact identity is `c1_0002_core_schema_baseline_v1`; predecessor identity/checksum, manifest digest, and raw artifact SHA-256 are concrete values, not placeholders.
8. The SQLite runtime is exactly the supported tested runtime declared by the eventual manifest. The design target remains SQLite 3.37.0; an untested runtime is not accepted by assumption.
9. Verified pre-migration Online Backup exists, is readable, and has a recorded backup identity and checksum. Backup verification must not mutate the source database.
10. The WP11 old-runner fence and Host admission requirements are satisfied before any database write.

Any unknown, partial, mixed, drifted, or contradictory value stops as `BLOCKED_PRECONDITION` or `RECOVERY_BLOCKED`. The runner MUST NOT reinterpret an unknown database as fresh.

## 3. Connection setup and transaction boundary

Connection setup is divided into pre-transaction configuration and transactional work.

### 3.1 Before BEGIN

On the exact migration connection, set and read back all required connection/database settings that cannot safely be changed inside the migration transaction:

- enable foreign-key enforcement and verify it is enabled;
- set `trusted_schema=OFF` and verify;
- set `recursive_triggers=ON` and verify;
- configure the bounded busy timeout and record the effective value;
- establish WAL mode and verify the returned journal mode;
- set `synchronous=FULL` and verify the effective setting;
- verify the expected database encoding and runtime/build facts.

A setting that cannot be set or verified is a hard stop. Do not silently continue with a weaker setting. No mutating schema statement is executed during this phase.

### 3.2 One write transaction

After all preconditions pass, execute exactly one `BEGIN IMMEDIATE`. The 79 catalogued mutating statements S001–S079 and all in-transaction read-only postconditions belong to this single transaction.

- Execute S001 through S079 individually and strictly in ascending order.
- Do not use `executescript()`, implicit transaction wrappers, statement batching, generated schema discovery, or conditional omission.
- Do not open a second write connection.
- Do not perform network, filesystem, backup, registry, process-launch, or other external side effects while the transaction is open.
- Do not retry a statement after an execution error.
- Do not commit if any statement or postcondition fails.
- S078 is the sole ordinal-2 ledger insertion; S079 is the exact `PRAGMA user_version=2) finalization step. Read back both inside the transaction and require exact agreement before COMMIT.
- The ledger must include the concrete artifact checksum, predecessor identity/checksum, pre/post fingerprints, and manifest digest defined by the immutable manifest.

The runner records each statement ID, ordinal, start/end outcome, SQLite result/error classification, and transaction identity in an external run trace. The trace is diagnostic evidence, not authoritative database state, and must never be used to infer that a statement committed.

## 4. In-transaction postconditions

Before S078/S079 finalization, and again after them but before COMMIT, require all of the following:

1. Exact object inventory: 21 expected STRICT tables, 13 explicit indexes, 34 triggers, and only the expected SQLite-generated autoindexes.
2. Exact per-table columns, declared types, nullability, defaults, PK order, UNIQUE constraints, CHECK constraints, and STRICT flags.
3. Exact FK inventory and parent-key validity; `PRAGMA foreign_key_check` returns zero rows.
4. Exact trigger inventory and SQL definitions; immutable-record, Task identity, capability-token transition, and hash-profile protections match the artifact.
5. Exactly nine expected `installation_metadata` records with exact values; no clean-shutdown timestamp.
6. Exactly zero rows in all 20 active business tables; `installation_metadata` is the only seeded active table.
7. EventStore genesis/profile values exactly match the frozen M2.10.8 profile; no fabricated genesis event or transaction.
8. Exact ordinal-1 predecessor and unchanged `NO_LEGACY_SOURCE` source inventory.
9. `PRAGMA quick_check` returns exactly `ok`.
10. Computed post-schema fingerprint exactly matches the manifest descriptor.
11. Exactly one ordinal-2 C1 ledger row exists and agrees with the manifest and `user_version=2`.
12. No unlisted schema object, metadata key, active row, source mutation, or legacy import exists.

Any unexpected row or object is a failure, not a warning. No cleanup or auto-repair is allowed.

## 5. COMMIT and independent postflight

### 5.1 Positive COMMIT acknowledgement

Only a positive successful return from COMMIT allows the runner to enter postflight. An exception, process termination, connection loss, or timeout during COMMIT is `COMMIT_UNRESOLVED` until reconciled using the read-only recovery procedure in §7.

### 5.2 Fresh read-only postflight

After positive COMMIT acknowledgement:

1. Close the migration connection and ensure no stale write transaction remains.
2. Open a new connection in read-only mode.
3. Re-establish and verify the required read-side safety settings.
4. Re-read lineage state, C1 ledger, `user_version`, all schema inventories, metadata seeds, source disposition, FK check, quick check, and post-fingerprint.
5. Verify exact agreement with the manifest and the in-transaction values.
6. Record the read-only postflight result and connection/runtime identity.

Only if every check passes is the result `ACCEPTED_COMMITTED`. If COMMIT was acknowledged but any independent check fails, classify `COMMITTED_POSTFLIGHT_FAILED`; do not attempt rollback or rerun ordinal 2.

## 6. Failure-injection acceptance matrix

The implementation acceptance suite MUST inject failures at every mutating statement boundary, not merely at selected representative statements.

For each S001–S079, exercise:
- failure immediately before the statement;
- failure during/at statement execution;
- failure immediately after successful execution but before the next statement.

For every pre-COMMIT injected failure, prove:
- the transaction does not commit;
- rollback is positively confirmed;
- a fresh read-only connection sees the exact admitted ordinal-1 baseline fingerprint;
- no ordinal-2 ledger row, schema object, metadata seed, or `user_version=2) survives;
- no external side effect occurred;
- the same test does not rely only on the migration connection's uncommitted view.

Additional mandatory cases:

| Area | Required cases | Acceptance condition |
|---|---|---|
| Admission | wrong lineage, wrong predecessor checksum, wrong user_version, legacy/deferred source disposition, source drift, unexpected object | no mutating statement starts |
| Runtime/settings | unsupported SQLite version/build, FK off, trusted_schema on, recursive triggers off, WAL or FULL sync unavailable | hard stop before BEGIN |
| DDL | duplicate object, malformed schema, missing parent key, invalid CHECK/FK | rollback and exact pre-state |
| Trigger behavior | UPDATE/DELETE against immutable records; legal and illegal Task/token transitions | exact expected allow/abort behavior |
| Seed state | missing, extra, duplicate, wrong metadata value; non-empty business table | postcondition failure and rollback |
| Integrity | FK violation, quick_check failure, fingerprint mismatch | rollback and exact pre-state |
| Ledger/finalization | wrong predecessor, checksum, manifest, duplicate ledger, wrong user_version | rollback; no partial finalization |
| COMMIT | success, explicit failure before commit, connection loss/timeout during commit | accepted only after positive ack plus postflight; ambiguity enters reconciliation |
| Postflight | stale connection, read-only open failure, schema/ledger drift, FK/quick_check/fingerprint mismatch | `COMMITTED_POSTFLIGHT_FAILED` or `RECOVERY_BLOCKED`; never rerun |
| Backup/restore | backup unreadable, checksum mismatch, restore to isolated target, restored fingerprint mismatch | no migration admission or no acceptance |

The failure suite must include a fresh-database fixture created from the accepted ordinal-1 state and must retain the exact fixture bytes/checksum and pre-fingerprint. Tests must not use hand-edited or partially fabricated schema fixtures.

## 7. Uncertain-COMMIT reconciliation

When COMMIT acknowledgement is uncertain:

1. Stop all migration activity and close/drain the original connection without issuing another mutating statement.
2. Do not rerun S001–S079, insert another ledger row, set `user_version`, downgrade, or restore over the source database.
3. Open a separate read-only connection after the original connection is fully drained.
4. Compare the complete database state against both the exact ordinal-1 precondition and exact ordinal-2 postcondition, including ledger, `user_version`, object inventory, metadata, source inventory, FK/quick checks, and fingerprints.
5. Classify:
   - exact ordinal-2 state and all postconditions: candidate committed state; still require complete fresh postflight before `ACCEPTED_COMMITTED`;
   - exact ordinal-1 baseline and no ordinal-2 residue: `CONFIRMED_NOT_COMMITTED`;
   - anything mixed, unavailable, corrupt, or contradictory: `RECOVERY_BLOCKED`.

A diagnostic classification never authorizes automatic retry. Any later retry requires a separately scheduled operator-directed recovery decision and a newly admitted run; it is outside this design contract.

## 8. Backup, restore, and evidence package

Before migration, create and verify an Online Backup using the approved backup path. Restore testing is performed against an isolated target, never over the source database.

The immutable acceptance evidence package must include:
- exact ordinal-1 source fixture identity, raw bytes checksum, source inventory, and pre-fingerprint;
- exact ordinal-2 SQL artifact bytes and SHA-256;
- manifest bytes and digest;
- SQLite library version, source ID/build facts, Python version and sqlite binding facts;
- connection setting readbacks;
- ordered S001–S079 execution trace;
- every in-transaction postcondition result;
- COMMIT acknowledgement or uncertainty classification;
- fresh read-only postflight trace and post-fingerprint;
- failure-injection test report for every statement boundary;
- trigger/constraint and golden-vector test reports;
- backup and isolated restore checksums/fingerprints;
- runner/Host fence acceptance evidence.

Evidence must distinguish design, generated artifact, executed test, and accepted runtime result. No design document or generated fixture is represented as runtime evidence.

## 9. Explicit non-goals and safety invariants

- No legacy import, rename, conversion, or synthesized business rows.
- No automatic repair, schema guessing, downgrade, or fallback to an empty database.
- No blind retry after uncertain COMMIT or statement error.
- No migration execution during design closure.
- No claim of SQLite 3.37.0 or Windows acceptance before exact execution evidence exists.
- No activation of Executors or Production Credential Issuer.
- No relaxation of the WP11 old-runner fence or verified-backup prerequisite.

## 10. Closure statement

The ordinal-2 materialization acceptance contract is design-closed when read together with the Core Schema Baseline and 79-statement materialization specification. It makes the acceptance result, admission predicates, transaction protocol, statement-boundary fault coverage, postflight, uncertain-COMMIT handling, backup/restore, and evidence package deterministic.

Still open: executable SQL bytes, manifest/checksum/fingerprints, implementation, exact SQLite 3.37.0 execution, Windows runner acceptance, failure-injection results, and verified backup/restore evidence. No SQL or migration has been generated or executed by this design document.


## 11. Baseline fixture and fingerprint binding

The normative fixture and fingerprint contract is `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`. It separates raw artifact/fixture SHA-256 from semantic database fingerprints; requires the canonical positive fixture to originate from an accepted ordinal-1 `NO_LEGACY_SOURCE` database; defines pre/post inventory scopes and exact SQLite storage-class preservation; and requires isolated backup/restore verification. The acceptance contract consumes the exact fixture identity, pre-fingerprint, artifact checksum, Manifest digest and post-fingerprint. Concrete values and runtime evidence remain open until materialization/implementation.


## 12. S078 parameter and fingerprint cycle binding

S078 is one immutable prepared INSERT with eleven fixed positional parameters in exact C1 ledger column order: lineage_id; ordinal 2; artifact ID; raw SQL artifact SHA-256; predecessor ordinal 1; predecessor artifact ID; predecessor artifact SHA-256; pre-fingerprint SHA-256; post-fingerprint SHA-256; canonical UTC application timestamp; Manifest digest SHA-256. The SQL artifact contains fixed placeholders only; values are bound, never interpolated. The SQL checksum therefore does not depend on itself.

The ordinal-2 post-fingerprint ledger projection includes lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, predecessor_artifact_id and predecessor_artifact_sha256. It excludes exactly pre_fingerprint_sha256, post_fingerprint_sha256, manifest_digest_sha256 and applied_at_utc to prevent self-reference. Those four values remain mandatory independent predicates and must exactly match the admitted pre-fingerprint, computed post-fingerprint, source-controlled Manifest digest and run timestamp. No other ledger field is excluded. This rule is normative with the statement specification and fingerprint contract.
