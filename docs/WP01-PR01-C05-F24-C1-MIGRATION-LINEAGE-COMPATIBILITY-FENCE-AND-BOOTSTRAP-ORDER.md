# WP01 PR01 — C1 Migration Lineage Compatibility Fence and Bootstrap Ordering

- Status: **PROJECT-OWNER DESIGN DIRECTION — COMPATIBILITY FENCE CONTRACT PROPOSED**
- Date: 2026-12-14
- Related: M2.9.2 §§6.3–6.4; C05-F18; C05-F19; C05-F20; F12; F14; F15
- Runtime code, DDL, migration scripts, database access, backup/restore and tests: NOT AUTHORIZED / NOT PERFORMED.

## 1. Problem

The original M2.9.2 runner follows a contiguous v1-v6 migration sequence. Its v2 artifact imports legacy TaskStore rows into the active Task/TaskRevision graph. C1 requires unproven legacy rows to remain snapshot-only and deferred. A second lineage ledger alone is insufficient: an older runner may ignore it, see original v2 as pending, and attempt to execute v2.

This document defines the compatibility fence and bootstrap ordering required before a C1 migration can be implemented. It does not claim that the current repository contains a migration runner or immutable v1-v6 migration artifacts; the inspected source tree does not establish those implementation facts.

## 2. Selected compatibility model: two independent fences

A C1 database must be protected by both:

1. **Runner-level lineage selection:** a C1-aware runner reads and validates the active lineage marker before selecting any migration. When C1 is active, it selects only artifacts in the immutable C1 manifest. It never enumerates original v2 as a pending migration.
2. **Database-level compatibility fence:** a durable SQLite guard installed during the C1 bootstrap prevents an original/unaware runner from committing original v2 and prevents active business graph writes while source disposition is deferred.

The database fence is a defense against an accidentally invoked older runner, not a defense against a malicious process with unrestricted database DDL privileges. Host process ownership and supported binary policy remain required.

## 3. Required guard semantics

The physical schema names and exact SQL must be reconciled with F19/F20 and M2.9.2 before DDL is written. The logical behavior is normative for the C1 design.

### 3.1 Original v2 application guard

On every C1-lineage database, a database-level guard must reject insertion of original `schema_migrations.version = 2` (or the exact original v2 stable identity if the final ledger uses a different key).

- The guard condition is the durable active C1 lineage marker, not a Host in-memory flag.
- The guard raises an aborting SQLite constraint/trigger failure.
- The original v2 migration transaction must roll back as a whole; no schema/data effect or `user_version` update from the failed attempt may commit.
- The original v2 artifact and its checksum remain unchanged.
- No synthetic v2 ledger row is inserted.
- The guard must be installed atomically with the C1 bootstrap state, before the C1 database is exposed to any Host.

The original migration contract states that migration effects, ledger insertion and `user_version` update commit in one transaction. The implementation must verify this against the exact runner and artifact before relying on rollback behavior.

### 3.2 Deferred active-graph write guard

When source disposition is `LEGACY_IMPORT_DEFERRED`, durable guards must reject creation of active rows representing deferred legacy records in:
- `tasks`;
- `task_revisions`;
- `task_conflicts`;
- task lifecycle `audit_transactions` / `audit_events` and corresponding task projections;
- any other table that would promote deferred legacy source facts into the active Task graph.

The guard is conditional on deferred disposition. It must not block unrelated maintenance bookkeeping that the approved contract explicitly permits, nor may it block normal new-task writes after the source disposition has safely transitioned to `LEGACY_IMPORT_COMPLETED` under the approved forward-import contract.

No deferred legacy Task, Revision, Conflict, Event or Projection may be partially activated. A later import is a separate all-or-nothing forward migration with its own mapping, digest provenance, reconciliation and idempotency contract.

### 3.3 Guard integrity

- The bootstrap must verify the exact guard object names, definitions and checksums/fingerprints as part of its postcondition.
- Missing, altered, duplicate or contradictory guard objects cause `MIGRATION_BLOCKED`.
- The C1-aware runner revalidates the guards before every migration and before Host admission.
- Backup/restore must preserve the lineage marker, source disposition and guards as one consistent database state.
- A restore that separates or contradicts them is `RECOVERY_BLOCKED`.
- The C1-aware runner must never auto-repair a missing guard by guessing. Recovery requires a separately designed and evidenced remediation.

## 4. Bootstrap ordering

### 4.1 Existing legacy database with no target migration

1. Quiesce Host and acquire exclusive database ownership.
2. Positively identify the complete legacy schema and inventory all source rows without changing them.
3. Verify and identify a consistent backup.
4. Apply the C1 bootstrap atomically from the exact recognized legacy baseline.
5. Preserve the legacy tables as immutable snapshots; create the C1 baseline, lineage state, source inventory/disposition and compatibility guards in the same atomic operation where SQLite semantics permit.
6. Record `LEGACY_IMPORT_DEFERRED`; do not create active Task/Revision/Conflict/Event/Projection rows for legacy records.
7. Verify bootstrap postconditions and guard definitions before releasing ownership.
8. Only the C1-aware runner may subsequently select C1 lineage artifacts.

Do not first run original v1-v6 through an unaware runner and then attempt to relabel the result as C1.

### 4.2 Original v1 applied, v2 pending

1. Verify the exact v1 artifact identity/checksum and actual post-v1 physical/data baseline.
2. Quiesce Host and acquire exclusive database ownership.
3. Apply the C1 compatibility bootstrap from that exact v1 baseline.
4. Preserve the original v1 ledger row; do not synthesize v2.
5. Install and verify the v2 guard before any Host can resume.
6. Select only C1 lineage artifacts thereafter.

Until the bootstrap and guards are verified, the database remains blocked for C1 admission. An old runner invoked after bootstrap must fail v2 and roll back the complete v2 transaction.

### 4.3 Original v2/v5/v6 already applied

- Preserve the original lineage and all original ledger rows/checksums.
- Do not relabel the database as C1 deferred.
- Verify the actual active graph, events, projections, conflicts, results and source snapshots against the original migration contract.
- Admit only if the original lineage's complete postconditions pass.
- Any conversion to a deferred state requires a separate forward-remediation design; this fence is not permission to reverse an already completed import.

### 4.4 Unknown, mixed or partial state

Missing ledger rows, checksum mismatch, user_version mismatch, non-contiguous versions, partial schema, unexpected active rows, absent/altered guards, mixed lineage markers, or unprovable publication status remain blocked. Never infer a pristine database from missing tables or infer a deferred database from the continued presence of legacy snapshots.

## 5. Old-runner behavior and limitations

The C1-aware runner must reject a Host binary that does not understand the active lineage contract before exposing services. It must also verify the durable database fence.

An old runner that does not understand the marker may still start and attempt original v2. The database guard is therefore required to make that attempt fail closed. This guarantee depends on the original v2 transaction being atomic and on the exact original artifact not dropping or bypassing the guard. These properties must be verified against the actual immutable artifact and runner before implementation readiness is claimed.

If the actual original runner can perform non-transactional side effects before ledger insertion, or can drop/bypass the guard, the proposed fence is insufficient and the migration design must be revised. Do not assume the guard works without that source inspection.

## 6. Required runner contract

Before implementation, the migration runner design must specify:

- lineage discovery and exact-one-lineage validation;
- manifest canonical bytes, digest framing and signature/trust model if any;
- baseline fingerprint algorithm and accepted physical predicates;
- precedence and freeze/retention rules for original `schema_migrations` versus C1 lineage ledger;
- exact C1 artifact selection and ordering;
- compatibility guard installation, verification and failure behavior;
- bootstrap atomicity and crash recovery;
- Host process exclusivity and cross-process locking;
- backup/restore consistency for all lineage/disposition/guard records;
- minimum supported Host/runner version and rejection behavior;
- exact behavior for every P0-P7 population.

## 7. Acceptance criteria (design only)

- [x] Original v1-v6 artifacts remain immutable.
- [x] No synthetic v2 ledger row is permitted.
- [x] C1 runner selects only the active C1 manifest.
- [x] An old/unaware runner is blocked from committing original v2 on a C1 database.
- [x] Deferred legacy rows cannot be promoted into a partial active graph.
- [x] v2/v5/v6-applied databases are not silently reclassified as deferred.
- [x] Unknown/mixed/partial state remains blocked.
- [ ] Exact original v2 runner/artifact transaction and guard-bypass behavior verified from source.
- [ ] Exact physical guard definitions and checksums reconciled with F19/F20.
- [ ] Bootstrap recovery and backup/restore evidence implemented and tested.
- [ ] External artifact publication and deployed database populations evidenced.

## 8. Non-authorization

This is a design contract only. It does not modify M2.9.2, create DDL, assign a migration number, edit migration artifacts, access a database, create a backup, restore data, run tests, change runtime code, merge PR #102 or authorize any Executor/credential/process capability.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
