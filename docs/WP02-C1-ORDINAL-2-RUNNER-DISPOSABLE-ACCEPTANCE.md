# C1 Ordinal-2 Runner — Disposable Acceptance

- Status: IMPLEMENTED; END-TO-END ORDINAL-1 → ORDINAL-2 ACCEPTANCE PASSED
- Branch: `impl/wp02-c1-migration-materialization`
- Production migration: DISABLED
- Runtime: exact SQLite 3.37.0 only

## 1. Runner contract

`host/clea_host/infrastructure/c1_ordinal2_runner.py` exposes `apply_ordinal2`. It requires:

- an existing regular database accepted by the Ordinal-1 runner;
- the successful Ordinal-1 result and its sealed admission evidence;
- canonical Manifest bytes;
- exact raw SQL bytes for Ordinal 1, Ordinal 2 and Ordinal 3;
- explicit `disposable_acceptance=True`.

It rejects production invocation, non-3.37.0 SQLite, a missing/symlink database path, a mismatched Ordinal-1 result, noncanonical SQL statement markers, any artifact SHA mismatch, or a Manifest-chain mismatch.

## 2. Execution sequence

1. Verify the complete three-artifact Manifest and all three raw artifact hashes.
2. Re-open the existing database read-only and independently reproduce Ordinal-1 pre-state admission.
3. Generate a runtime UUIDv4 installation ID and a canonical database-creation timestamp. The database-creation timestamp is distinct from the Ordinal-2 ledger `applied_at_utc`.
4. Open a write connection, enable and verify `PRAGMA foreign_keys=ON`, and acquire `BEGIN IMMEDIATE`.
5. Re-run Ordinal-1 read-only preflight while the write lock is held.
6. Parse the exact 79 numbered statements and execute each statement individually. S069–S077 receive bound installation metadata values; S078 receives the eleven bound ledger values; S079 sets `user_version=2`.
7. Immediately before S078, compute the Phase-A Ordinal-2 candidate from the live transaction connection and require exact equality with the Manifest post-fingerprint.
8. After S078–S079, verify user_version, encoding, application ID, foreign-key state, quick_check, foreign_key_check, exact schema/active-table inventory, exact installation metadata, both ledger rows, and unchanged Ordinal-1 lineage/disposition/history.
9. Commit once. If commit acknowledgement is ambiguous, do not replay; reconcile from a fresh read-only connection.
10. Open a new read-only connection and independently run Phase B. Acceptance requires byte-identical canonical envelope and matching semantic fingerprint.

## 3. End-to-end test

`tests/test_c1_ordinal2_runner.py` runs on exact SQLite 3.37.0. It:

- creates a scratch Ordinal-1 state by executing the frozen Ordinal-1 SQL;
- executes Ordinal-2 S001–S077 on a scratch transaction and calculates the deterministic Phase-A post-fingerprint;
- builds a canonical disposable Manifest with all three actual SQL hashes and the resulting ordinal-1/ordinal-2 fingerprint continuity;
- runs the real Ordinal-1 runner against a fresh temporary file;
- runs `apply_ordinal2` against that same file;
- verifies Phase B, physical metadata, the two ledger rows and `user_version=2`.

The test Manifest retains a provisional Ordinal-3 post-fingerprint because the Ordinal-3 runner and post-fingerprint do not yet exist. This is explicitly a disposable Ordinal-2 acceptance fixture, not the final three-ordinal Manifest.

## 4. Handoff to Ordinal 3

The Ordinal-2 result now returns the sealed Ordinal-1 admission object, Ordinal-1 Manifest digest/timestamp, Ordinal-2 operational fields, runtime installation ID/database-creation timestamp, Phase-A candidate and Phase-B result. These are the evidence inputs needed to re-admit Ordinal 2 before starting Ordinal 3.

Remaining work:
- implement Ordinal-3 post-state fingerprint projection and independent oracle reproduction;
- implement the Ordinal-3 runner and S001–S009 bound execution;
- build and verify the genuine three-ordinal fixture;
- calculate final three-entry Manifest hashes/fingerprints;
- run complete fault-injection and fresh read-only postflight acceptance.

No production migration is authorized by this runner.
