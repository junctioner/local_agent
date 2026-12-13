# WP01 PR01 — SQLite ReadOnlyUnitOfWork Snapshot Adapter Design Addendum

- Status: **PROJECT-OWNER DESIGN DIRECTION — CONCRETE ADAPTER MECHANISM SELECTED FOR IMPLEMENTATION DESIGN**
- Date: 2026-12-14
- Related: M2.9.2 §§3, 6; M2.9.3 §§7.2, 11; AUTH-31.2.4; AUTH-31.2.7; AUTH-31.2.9
- Scope: SQLite implementation mechanism for the already-adopted one-attempt / one-connection / one-snapshot RO-UoW contract.
- Runtime code, DDL, migration, database access and tests: not authorized / not performed.

## 1. Decision

Retain the AUTH-31.2.7 architecture invariant and select the following SQLite adapter mechanism as the implementation design direction:

**One read-only SQLite connection + explicit deferred read transaction + first authoritative anchor SELECT against `installation_metadata` to establish the snapshot + all subsequent reads on that same connection.**

M2.9.2 already selects WAL mode and requires read-only connections to use URI `mode=ro` and `query_only=ON`. The RO-UoW must not silently switch journal mode or open a second connection.

This is a design selection, not evidence that an adapter exists or that the behavior has passed integration tests.

## 2. Entry and snapshot establishment

The ReadOnlyUnitOfWorkFactory performs the following sequence:

1. Open exactly one SQLite connection using the configured database URI with `mode=ro`; use the supported Python sqlite3 connection API and do not expose the raw connection to Application code.
2. Apply and verify the required read-only connection settings, including `PRAGMA query_only=ON`. Verify the database is using the required M2.9.2 WAL mode. Any mismatch or unavailable WAL access blocks entry; do not fall back to a weaker mode.
3. Start an explicit deferred read transaction with `BEGIN`.
4. Execute the first authoritative read on this connection:
   `SELECT value FROM installation_metadata WHERE key = 'installation_id'`.
5. Require exactly one non-empty, valid installation identity. This first read is the adapter-defined snapshot-establishment boundary. If the metadata table/row is missing, duplicated, unreadable or malformed, the UoW never becomes application-usable.
6. Only after step 5 succeeds, bind and expose the read-only repositories and permit capture of ledger head, Evidence, Attempt, Task/TaskRevision, event pages, transaction-group metadata and hash-profile metadata.

Connection creation, PRAGMA configuration, context-manager entry or `BEGIN` alone is not treated as proof that a stable snapshot has been established.

## 3. Snapshot consistency and lifetime

- All enlisted repositories use the exact connection and transaction created at entry.
- Every authoritative value used in one verification attempt is read after the anchor SELECT.
- A concurrent commit after the anchor read must not become visible to only some reads in the same attempt.
- No repository may reconnect, refresh, open an independent transaction, read through a cache, or use a second UoW.
- No read may write, repair, rebuild, append, update access timestamps or otherwise mutate persistent state.
- The snapshot remains open only through the bounded read set, association checks, ledger integrity proof and candidate classification. It never spans user interaction, UI waits, network waits, process execution or unrelated work.

## 4. Exit, invalidation and retry

Normal exit:
- expose no commit operation;
- end the read transaction with rollback/close semantics;
- close the one owned connection;
- treat cleanup failure as failure of the complete attempt.

Failure/invalidation:
- connection loss, read-transaction abort, adapter-reported snapshot loss, repository escape, or inability to prove continued use of the same snapshot invalidates the entire attempt;
- no further read contributes to a successful result;
- discard every previously read object, page, cursor, captured head, candidate and integrity result;
- never convert invalidation to `None`, MISSING, an empty collection or zero matches.

Automatic retry remains disabled by default. If an explicit higher-level policy later authorizes retry for a classified transient error, it must close the previous UoW and repeat the entire read set in a new UoW/new snapshot.

## 5. SQLite/WAL behavior that must be proven

The implementation test suite must demonstrate against the supported SQLite version and actual database configuration:

1. The anchor SELECT establishes a read snapshot on the intended connection.
2. A concurrent writer commit after the anchor SELECT is not visible to later reads in that same RO-UoW.
3. A new RO-UoW after the writer commit can observe the newer committed state.
4. Every repository is bound to the same connection; no hidden second connection is opened.
5. A repository cannot be used after UoW exit.
6. Read-only settings reject attempted writes.
7. Connection loss, lock/read errors and cleanup errors invalidate the attempt and cannot become absence.
8. WAL/checkpoint behavior under the bounded read duration does not violate the read contract; operational limits are measured and documented.

If any supported platform/configuration cannot meet the snapshot invariant, implementation stops for design revision. Do not weaken the one-snapshot requirement to accommodate an adapter limitation.

## 6. Boundaries and open implementation details

This addendum does not define new Repository Protocol names, SQL for business records, physical schema changes, migration numbers, busy-timeout changes, retry counts, or event-ledger semantics. Those remain governed by their owning contracts.

The installation identity anchor is a required existing M2.9.2 metadata fact. Its exact uniqueness/format validation must be enforced by the adapter before the UoW becomes usable.

## 7. Readiness

- [x] Concrete snapshot-establishment operation selected.
- [x] One-connection and one-snapshot lifecycle specified.
- [x] Read-only entry and no-commit exit specified.
- [x] Invalidation and whole-read-set discard specified.
- [x] Retry default specified as disabled.
- [ ] Concrete adapter implementation and SQLite concurrency/fault-injection evidence remain pending.
- [ ] Full R1-R8 reader enlistment remains pending and is not implied by this addendum.

## 8. Non-authorization

No runtime code, DDL, migration, database access, test execution, Executor activation, credential issuance or process execution is authorized. `execution_enabled=false`; all Executors remain disabled.
