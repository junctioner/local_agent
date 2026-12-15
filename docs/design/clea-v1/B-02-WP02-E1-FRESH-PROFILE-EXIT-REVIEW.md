# WP02 E1 Fresh-Profile Migration Readiness Exit Review

- Status: `PASS — FRESH/EMPTY PROFILE ONLY`
- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Exact-runtime evidence: [GitHub Actions 49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590)
- Scope boundary: WP02 fresh/empty source profile; legacy TaskStore v0 remains non-runnable.

## 1. Exit decision

WP02 E1 passes for the fresh/empty source profile. The independent WP02 Manifest v2, six-version SQL candidate, file-backed MigrationRunner, and whole-database Fresh Init Runner have passed the exact SQLite 3.37.0 + JSON1 / CPython 3.10.12 workflow.

This is a phase acceptance result, not a production release or a claim that legacy TaskStore semantic import is complete. The legacy source profile remains excluded from `manifest-wp02-candidate-v2.json`.

## 2. Acceptance evidence

### 2.1 Exact runtime and complete regression suite

Run [49467229590](https://github.com/junctioner/local_agent/actions/runs/49467229590) completed successfully:
- SQLite runtime: exactly 3.37.0, built with JSON1;
- CPython: 3.10.12 linked against that exact SQLite library;
- protected B-01 suite: 301 tests passed;
- WP02 suite groups: 106 tests passed.

WP02 test breakdown:

| Suite | Tests |
|---|---:|
| Composite FK contract | 11 |
| Cross-version FK parent dependency | 14 |
| v1 SQL candidate | 9 |
| Genesis/hash fixed vectors | 2 |
| Manifest v2 | 13 |
| File-backed MigrationRunner | 7 |
| File-backed Fresh Init Runner | 3 |
| v1-v5 candidate integration | 21 |
| Legacy source fingerprint | 1 |
| Legacy v2 SQL import | 5 |
| Legacy source reconciliation | 7 |
| v6 Results guards | 8 |
| Full fresh migration / rollback matrix | 5 |
| **Total WP02** | **106** |

### 2.2 Fresh profile

- Six ordered migrations v1→v6 execute with the dedicated WP02 Fresh Init Runner in one SQLite UoW and one COMMIT.
- Final schema contains 22 tables and 29 triggers.
- Fresh schema fingerprint:
  `be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779`.
- Genesis metadata, sequence-zero ledger head, hash-profile range and fixed event/hash vectors pass.
- `foreign_key_check`, `integrity_check` and `quick_check` pass.
- Injected failure at each v1–v6 step rolls the entire Fresh Init database back to empty.
- File-backed upgrade Runner tests inject failure at each v2–v6 upgrade version and verify transaction rollback and restart/resume behavior.
- Fresh source v2 no-op still advances Ledger, `user_version`, and `schema_format_version`.

### 2.3 Protected baseline and safety

- Protected B-01 v0001 target Schema Fingerprint remains:
  `11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b`.
- B-01 MigrationRunner, Fresh Init Runner and `manifest-v1.json` were not replaced by WP02 candidates.
- All tests use temporary/in-memory or file-backed test fixtures; no user database was accessed.
- `execution_enabled=false`; no Executor was enabled, no production token issued/consumed, no real attempt created and no process launched.

## 3. Legacy TaskStore v0 disposition

The exact legacy source fingerprint is:
`a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5`.

The following are verified:
- schema-only legacy v1→v6 path and final fingerprint `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`;
- v2 task/revision/conflict import and read-only legacy Results snapshot;
- exact payload/result digest recomputation, row/PK-set reconciliation, timestamp normalization and fail-closed rollback tests.

The following are deliberately not claimed:
- no legacy `task.received@2` Audit Event batch has been appended;
- no `RECEIVED` task-state Projection has been created from EventStore;
- the legacy source profile is not in the runnable Manifest.

The legacy profile can be published only after WP03 EventStore/Reducer implementation and exact-runtime v5 semantic-import tests. Its contract is defined in M2.9.6 §3.2.2 and M2.10.8 §12.1.

## 4. Out-of-scope release gates

WP02 E1 fresh-profile acceptance does not release a production migration package. Remaining post-E1 work includes:
1. WP03 EventStore/TransactionCoordinator/Projection Reducer implementation and tests;
2. post-WP03 legacy semantic import and profile publication;
3. final stable diagnostic catalog and production release manifest/checksum binding;
4. production COMMIT-outcome fault injection and Windows 11 local acceptance.

## 5. Stage-gate decision

WP02 E1 is accepted for the fresh/empty source profile only. This does **not** waive the WP03 implementation gate.

WP03 implementation may start only after WP00 E1, WP01 E1 and WP02 E1 are all passed. The current authoritative WP00 record `docs/WP00-E1-FINAL-ENGINEERING-ACCEPTANCE.md` marks WP00 E1 PASS/CLOSED on the approved Windows 10 Enterprise 22H2 x64 target, including Python 3.12.7 local verification and Firefox 162 smoke. WP01 E1 is not yet accepted: `docs/WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md` remains DESIGN CLOSURE IN PROGRESS / NO IMPLEMENTATION AUTHORIZATION, with the byte-exact TR-DIGEST contract, exact TR-READ contract, and M2.9.2 field-level alignment still open. Therefore WP03 remains BLOCKED; the next stage-gate work is to close WP01 E1, then WP03 may be considered after the other prerequisites are verified.

## 6. Authoritative references

- [WP02 / WP03 E1 Dependency Resolution](./B-02-WP02-WP03-E1-DEPENDENCY-RESOLUTION-PROPOSAL.md)
- [WP02 Runner / Manifest v2 Integration Spec](./B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md)
- [WP02 Migration Candidate Manifest](./sql-candidate/MIGRATION-CANDIDATE-MANIFEST.md)
- [Legacy Source Reconciliation and Timestamp Normalization](./B-02-WP02-LEGACY-SOURCE-RECONCILIATION-AND-TIMESTAMP-NORMALIZATION.md)
- [Legacy task.received Event / Projection Contract](./B-02-WP02-LEGACY-TASK-RECEIVED-EVENT-PROJECTION-GAP.md)
