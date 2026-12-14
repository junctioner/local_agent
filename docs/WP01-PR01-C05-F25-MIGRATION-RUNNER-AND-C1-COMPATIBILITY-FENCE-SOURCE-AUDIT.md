# WP01 PR01 — C05-F25 Migration Runner and C1 Compatibility Fence Source Audit

- Status: **REPOSITORY SOURCE INVENTORY CLOSED; IMPLEMENTATION ATOMICITY / OLD-RUNNER BYPASS NOT PROVEN**
- Date: 2026-12-14
- Audited ref: `design/wp01-pr01-readiness-closure`
- Audited HEAD: `6ead992edc04216657a492258074c8d84d885871`
- Related: M2.9.2 §§4.2, 6.1–6.4, 8; M2.10.7 §§6, 7, 12; C05-F12, F18, F19, F20, F24
- Scope: repository tree and design-source inspection only. No database, external package, local workstation, private artifact store or deployed Host was accessed.

## 1. Executive result

The requested source-level verification cannot be completed because the audited repository ref contains **no Migration Runner implementation and no immutable v1–v6 migration source artifacts**.

The repository contains M2.9.2 (physical-schema/migration design), M2.10.7 (detailed WP02 implementation design), F12/F19/F20/F24 (lineage and compatibility design), and current Host source under host/clea_host. The audited tree does not contain migration_runner.py, a migration registry/manifest implementation, v0001–v0006 migration modules, or SQLite migration runner/fault-injection tests.

This is a positive repository-tree inventory finding for the audited ref. It is **not** proof that no implementation, artifact, package or database exists outside this ref or repository.

Results:
- Repository-visible migration implementation: NOT PRESENT ON AUDITED REF.
- Original v2 transaction atomicity: DESIGN-REQUIRED, IMPLEMENTATION-UNVERIFIED.
- Original v2 ability to bypass/drop a C1 guard: UNVERIFIED.
- C1 old-runner protection: DESIGN CONTRACT ONLY; NOT PROVEN AGAINST AN ACTUAL RUNNER.
- External publication/distribution and deployed database populations: UNKNOWN.

Do not mark D05 fully closed or C1 migration implementation-ready on the basis of this audit.

## 2. Evidence inspected

| Evidence | Finding | What it establishes |
|---|---|---|
| Audited Git tree at HEAD above | No migration runner, registry, v0001–v0006 modules, or SQLite migration test files | These implementation paths are absent from this ref's tree |
| M2.9.2 SQLite physical schema/migrations | Describes target schema and contiguous v1–v6 migration sequence | Requirements and intended semantics, not executable artifacts |
| M2.10.7 WP02 §§6.1–6.4 | Specifies static registry, checksum checks, BEGIN IMMEDIATE, ledger + user_version update in one migration transaction, and whole-transaction rollback | Intended runner contract only; named implementation and tests are absent |
| F12 inventory | Records no visible migration implementation, no visible repository Releases, and zero currently listed Actions artifacts at its inventory time | Repository-visible publication surfaces only; external distribution and deployed databases remain unknown |
| F19 / F20 | Establish semantic conflict between v2/v5 legacy import and C1 deferred disposition; require separate lineage/bootstrap | Design conflict and required migration strategy |
| F24 | Proposes runner-level lineage selection plus durable DB compatibility guards | Proposed defense model, not a tested guard |

The M2.10.7 planned paths (migration_runner.py, migrations/v0001...v0006, and tests/test_migration_*.py) are names in a design document. They must not be reported as files that exist.

## 3. Answers to the six source-audit questions

### 3.1 Are original v1–v6 migration files actually available and immutable?

No, not on the audited ref. The design describes the v1–v6 sequence and planned module names, but no executable migration modules or immutable artifact manifest were found. Exact bytes and SHA-256 checksums cannot be extracted or compared. Historical publication/application status remains unknown.

### 3.2 Does v2 guarantee complete transaction rollback?

The design requires it; implementation proof is unavailable. M2.10.7 §6.3 requires migration apply, ledger and user_version work to share one migration transaction and says failure rolls back as a whole. M2.9.2 likewise specifies an atomic migration transaction.

No v2 implementation exists on the audited ref to inspect for transaction begin/commit boundaries, executescript or implicit transaction behavior, DDL/data effects before the transaction, filesystem/subprocess side effects, exception/rollback paths, or ledger/user_version ordering. Therefore the old-v2 all-or-nothing property is not verified. A design statement cannot establish runtime atomicity.

### 3.3 Can the original runner bypass, remove or defeat a C1 database guard?

Unknown; no original runner source is available. The audit cannot determine whether an old runner executes schema DDL before v2, drops/replaces triggers, rebuilds/renames guarded tables, uses another transaction path, writes directly to the ledger, or rejects unknown objects safely.

F24's proposed trigger/guard contract is not proof against an actual binary. Treat the database fence as defense-in-depth, not a proven barrier against every historical runner. SQLite triggers are not a security boundary against a process with unrestricted schema-modification privileges.

### 3.4 How does the runner select the old or C1 migration lineage?

No implemented selector exists in the audited source. F20/F24 specify the intended rule: validate exactly one durable active lineage; use only that lineage's immutable manifest; preserve the original ledger as historical evidence after C1 bootstrap; never use user_version alone as the lineage selector; and block unknown, mixed, partial or contradictory lineage state.

Actual precedence rules, manifest parser, registry, ledger ownership and binary compatibility handshake are not implemented or source-verified.

### 3.5 How does bootstrap recover after interruption?

The documents require atomic bootstrap, backup, exclusive database ownership and fail-closed recovery. No bootstrap implementation or recovery tests exist on the audited ref.

Executable-level gaps include durable pre-bootstrap journal/state transitions, exact commit point and idempotent restart behavior, detection of interrupted DDL/data changes, restore verification and post-restore lineage reclassification, recovery when lineage marker/guard/source disposition disagree, and prevention of Host admission while bootstrap is ambiguous. No crash-recovery claim is made.

### 3.6 How are v2/v5/v6-applied databases prevented from being misclassified?

F12/F19/F20/F24 define the correct design rule: classify using exact ledger/checksum evidence and actual physical/data state; preserve original lineage; never relabel an already-imported graph as deferred; and treat missing, contradictory or partial evidence as blocked/unknown.

No executable classifier or per-population tests exist on the audited ref. P0–P7 classification remains a design contract, not demonstrated runtime behavior.

## 4. C1 compatibility-fence conclusion

F24's two-fence model remains the recommended design direction, with these evidence qualifications:

1. Runner-level selection is required so a C1-aware binary selects only the active C1 manifest.
2. Database-level guards are useful defense-in-depth against accidental invocation of an unaware runner, but their sufficiency cannot be asserted until the exact historical runner/artifact is inspected and adversarial bypass cases are tested.
3. Old Host binary admission control remains necessary. A C1 database must not be opened for normal service by a binary that does not understand the active lineage and source-disposition contract.
4. Unknown external artifact history means the design must preserve original v1–v6 semantics/checksums; Path A (rewriting v2/v5 as unpublished artifacts) is not justified.
5. If an actual v2 runner can perform non-transactional effects or bypass/drop the proposed guard, F24 must be revised before implementation. A second ledger alone does not solve that problem.

## 5. Readiness impact

| Item | Result |
|---|---|
| Repository tree inventory | CLOSED for audited ref and HEAD |
| Migration implementation availability | Absent on audited ref |
| v2 transaction atomicity | OPEN / UNVERIFIED |
| Old-runner guard bypass | OPEN / UNVERIFIED |
| C1 lineage selector implementation | Absent |
| Bootstrap crash recovery | OPEN / DESIGN + IMPLEMENTATION EVIDENCE REQUIRED |
| P0–P7 population classifier | Design rule recorded; implementation evidence absent |
| External artifact publication / deployed DB populations | UNKNOWN |
| D05 | PARTIAL; not implementation-ready |
| D11 / D12 | Remain open; cannot be frozen against a nonexistent runner implementation |

This result does not prevent isolated design or implementation of unrelated components. It blocks claiming C1 migration implementation is ready or that the proposed database guard has been proven against an old runner.

## 6. Required next work

When migration implementation is separately authorized and exists, review the exact runner and v2 artifact, then test:
- injected failure after every v2 DDL/data statement and before/after ledger and user_version writes;
- process termination at each transaction boundary;
- proof that no side effect escapes rollback;
- guard-preserving and guard-removal/bypass attempts using the exact historical runner;
- C1 lineage selection with original/C1 manifests, missing/duplicate/mixed markers and checksum mismatch;
- bootstrap crash/restart and verified backup/restore;
- P0–P7 fixtures, especially v1-only, v2-applied, v5-applied and v6-applied populations.

External publication and deployed database evidence must come from relevant release/deployment/database owners; it cannot be inferred from this repository audit.

## 7. Non-authorization

This audit creates no runtime code, migration module, SQL/DDL, trigger, database, fixture or test. It does not inspect or modify a user database, create a backup, restore data, publish a package, run tests, enable an Executor, issue production credentials, create an OS process, merge PR #102 or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.