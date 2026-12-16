# WP01 PR01 — C1 Ordinal-3 SQL Statement Materialization Specification

- Status: **INITIAL SQL ARTIFACT MATERIALIZED; CANONICAL FIXTURE ACCEPTANCE OPEN**
- Date: 2026-12-16
- Stable artifact: \`c1_0003_process_creation_observation_v1\`
- Path: \`migrations/c1/0003_process_creation_observation_v1.sql\`
- Predecessor: \`c1_0002_core_schema_baseline_v1\`
- Normative sources:
  - \`docs/WP01-PR01-C05-C1-LA-01-MIGRATION-MATERIALIZATION-DESIGN.md\`
  - \`docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md\`
- Safety: \`execution_enabled=false\`; no production migration is authorized.

## 1. Frozen statement inventory

The initial artifact contains nine contiguous statements:

| ID | Operation |
|---|---|
| S001 | Create STRICT observation sequence singleton table |
| S002 | Create STRICT process-creation observation table with normative checks and RESTRICT foreign keys |
| S003 | Create task/attempt lookup index |
| S004 | Reject observation UPDATE |
| S005 | Reject observation DELETE |
| S006 | Add nullable observation-sequence FK to \`audit_transactions\` |
| S007 | Seed exactly the singleton \`(1, 0)\` |
| S008 | Append the ordinal-3 C1 migration ledger row using eleven bound parameters |
| S009 | Set \`PRAGMA user_version=3\` |

All statements are executed individually in one \`BEGIN IMMEDIATE\` transaction. \`executescript()\`, SQL interpolation, automatic repair, omitted constraints and FK disabling are prohibited.

## 2. DDL decisions

- The observation table follows LA-01 §12.2, including the 18-key application envelope being verified outside SQL, outcome-dependent CHECK predicates, DWORD bounds, unique attempt/sequence constraints and RESTRICT task/attempt foreign keys.
- The required lookup index is \`idx_process_creation_observations_task_attempt\`.
- Observation rows are immutable through BEFORE UPDATE and BEFORE DELETE triggers.
- The audit transaction reference is a nullable INTEGER FK to the unique observation sequence, with ON DELETE RESTRICT. Existing transaction rows retain NULL.
- The singleton is seeded only after all schema objects are created. Sequence allocation remains the repository's dedicated \`BEGIN IMMEDIATE\` transaction responsibility.
- S008 binds artifact identity/checksum, predecessor identity/checksum, pre/post fingerprints, applied timestamp and Manifest digest. No expected digest or timestamp is hardcoded.

## 3. Exact SQLite 3.37.0 component evidence

The separate runtime acceptance test verifies nullable FK-column addition against STRICT scratch tables with foreign keys enabled and an explicit write transaction. It verifies existing rows remain NULL, invalid references fail, valid references succeed, and \`foreign_key_check\` is clean. This proves the SQLite operation is supported in the tested conditions; it is not a canonical ordinal-2 fixture or full migration acceptance.


### 3.1 Exact SQLite 3.37.0 artifact execution evidence

The nine statements in the materialized artifact were parsed and executed individually, in order, inside one explicit `BEGIN IMMEDIATE` transaction against a synthetic parent-schema fixture on the exact SQLite 3.37.0 runtime. The test verifies the UTF-8/no-BOM/final-LF artifact envelope, contiguous statement markers, both STRICT tables, singleton seed, ordinal-3 ledger insertion, `user_version=3`, preservation of pre-existing audit rows as NULL, valid and invalid audit references, and observation UPDATE/DELETE rejection.

- CLEA SQLite 3.37.0 Acceptance: **PASS**, run `49772703986`, HEAD `517898983c7036903e0ee831f576d34b5c2acb7f`.
- CLEA CI: **PASS**, Ubuntu and Windows, run `49772704097`, same HEAD.

This is exact-runtime artifact component acceptance only. The parent tables in this test are intentionally synthetic and do not prove compatibility with the complete canonical ordinal-2 fixture or its independently admitted Manifest/operation evidence.

## 4. Remaining acceptance gates

1. Parse and execute all nine statements individually through the ordinal-3 runner.
2. Exercise the complete artifact against a genuine ordinal-2 migration-created fixture with exact 21-table baseline, all parent constraints, admitted Manifest and operation evidence.
3. Verify exact schema inventory, STRICT flags, FK actions, index and trigger definitions, singleton, no duplicate attempt links, and audit reference behavior.
4. Verify application-level same-task/attempt/session association and canonical envelope/digest vectors.
5. Freeze the exact raw artifact SHA-256 and final three-entry Manifest only after all three immutable artifact bytes exist.
6. Produce the ordinal-3 post-fingerprint from the canonical fixture, then perform fresh read-only postflight and negative/fault-injection acceptance.
7. Keep production migration disabled until WP11 fence, backup/restore, runner, Manifest and all admission gates are accepted.

This artifact is a materialization candidate, not a migration authorization. No database was modified and no production DDL was executed.
