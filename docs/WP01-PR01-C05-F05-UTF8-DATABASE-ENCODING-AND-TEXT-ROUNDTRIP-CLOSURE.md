# WP01 PR01 — C05-F05 UTF-8 Database Encoding and TEXT Round-Trip Closure

- Date: 2026-12-16
- Status: **F05 POLICY AND CONTRACT CLOSED — DESIGN; ADAPTER EVIDENCE OPEN**
- Scope: SQLite database encoding admission and application-level canonical UTF-8 byte preservation for `task_revisions.canonical_payload_json`.
- Runtime evidence: NOT PRESENT; no TaskRevision adapter/database/backup test is claimed.

## 1. Decision

Adopt the conservative single-encoding policy:

**All newly created CLEA databases MUST use SQLite database encoding UTF-8. Only databases whose `PRAGMA encoding` reports `UTF-8` may pass Host startup/migration preflight and enter business-service/UoW admission.**

This is an admission policy, not an assertion that SQLite TEXT is inherently UTF-8 bytes. The application-level byte-roundtrip invariant remains mandatory even when the database encoding is UTF-8.

Do not change an existing database's encoding in place. An existing UTF-16LE/UTF-16BE or otherwise unexpected-encoding database is blocked before business service/UoW admission. Any future conversion requires a separately specified, backup-protected rebuild/migration, source/target byte reconciliation and recovery design.

## 2. Application-level byte invariant

For every TaskRevision canonical payload:

```text
canonical_utf8_bytes_at_write
==
strict_utf8_encode(text_returned_by_supported_adapter)
```

The comparison is byte-for-byte. JSON semantic equality, visual equality, digest equality after reserialization, or an adapter's implicit coercion is not sufficient.

Write boundary:
1. The approved canonicalizer returns authoritative UTF-8 bytes.
2. Decode those bytes once using strict UTF-8 to bind SQLite TEXT.
3. Reject invalid UTF-8 before any persistence side effect.
4. Do not normalize Unicode, pretty-print, reorder keys, add/remove newlines, replace characters or otherwise transform the text.

Read boundary:
1. Require SQLite storage class TEXT; do not silently coerce BLOB, NULL or another storage class.
2. Encode returned text using strict UTF-8.
3. Require exact byte equality with the canonical bytes whose digest is being verified.
4. Independently strict-parse and re-canonicalize under the exact registered C-01/C-03 profile; the canonical output must equal the stored text's UTF-8 bytes.
5. Any positively established mismatch is an integrity failure; never repair or overwrite persisted content.

If the adapter cannot complete the read/encoding proof due to I/O, connection, snapshot or decoding availability, preserve the C-02 distinction between incomplete/unavailable proof and positively established persisted corruption.

## 3. Database encoding preflight and creation

New database creation:
- On the first connection to a genuinely new empty file, set `PRAGMA encoding='UTF-8'` before creating any tables or schema objects.
- Read `PRAGMA encoding` back and require the exact SQLite-reported value `UTF-8`.
- Only then create the initial schema/migration ledger.
- Never issue the encoding-setting PRAGMA as a conversion attempt against an existing database.

Existing database startup/migration:
- Open in the preflight mode required by the migration design.
- Read and record `PRAGMA encoding` before admitting any business service, write UoW or TaskRevision exact-read service.
- Require `UTF-8`; otherwise fail closed and enter a non-serving maintenance/blocked state.
- Apply this check to normal startup, migration startup, restore/recovery startup and every new connection-factory admission path as specified by the Host lifecycle.
- Recheck after restore and before reopening business admission.

The encoding check supplements, and does not replace, SQLite version, quick_check, migration-ledger, user_version, PRAGMA, source-disposition and lineage preflight.

## 4. Diagnostic-only SQLite byte representation

Do not use `CAST(canonical_payload_json AS BLOB)` as the universal application-byte oracle. SQLite's internal database encoding and the bytes exposed by a TEXT-to-BLOB cast are not the application contract.

`CAST(... AS BLOB)`, database header bytes and `PRAGMA encoding` may be recorded as diagnostics. The normative assertion is strict UTF-8 encoding of the text returned by the supported adapter equals the exact canonical UTF-8 bytes supplied at write time.

## 5. Failure and admission behavior

| Condition | Required disposition |
|---|---|
| New database cannot be established as UTF-8 before schema creation | Do not initialize business schema; fail closed |
| Existing database reports non-UTF-8 encoding | Block business admission; do not convert in place |
| Invalid UTF-8 before binding | Reject candidate; no row written |
| Returned TEXT strict-UTF-8 bytes differ from canonical bytes | Integrity failure; no repair |
| Storage class is not TEXT or value is NULL | Persisted-record integrity failure |
| Read cannot complete or snapshot becomes invalid | C-02 incomplete/unavailable/snapshot-invalid classification, not fabricated corruption or absence |
| Backup/restore changes application-level bytes | Restore integrity gate fails; preserve source and diagnostics; no automatic repair |
| Encoding check passes but byte comparison fails | Fail closed; UTF-8 database encoding is not a substitute for the adapter invariant |

No C-02 error identifier is reused for a distinct write-side validation failure. Read-side mapping follows the existing C-02 catalogue.

## 6. Required implementation evidence

The adapter acceptance suite MUST run against the exact supported Python/SQLite matrix, including SQLite 3.37.0 as the declared minimum, and record the actual linked SQLite runtime version.

Required evidence:
1. New database creation sets UTF-8 before schema objects exist and reads back `PRAGMA encoding='UTF-8'`.
2. Startup, migration, restore and normal admission reject non-UTF-8 databases before business service/UoW exposure.
3. Exact write/read byte comparison for ASCII, non-ASCII BMP, supplementary Unicode, escaped characters, quotes, backslashes and representative whitespace/newline content.
4. Close connection/process and reopen; bytes remain identical.
5. Read through the supported read-only connection/UoW; bytes remain identical.
6. SQLite Online Backup API backup, restore to a new file, reopen and compare bytes and digest.
7. Failed write and transaction rollback leave no partial TaskRevision row.
8. Wrong storage class, NULL, invalid UTF-8, truncated/corrupt read, non-canonical text and unsupported ContractVersion are rejected with correct error distinctions.
9. Record adapter commit/revision, Python version, SQLite runtime version, database encoding, schema/migration revision, test vector set, input/output byte lengths and hashes. Do not log sensitive payload contents.

A passing in-memory or read-after-write-only test is insufficient. A fresh-profile WP02 acceptance result is not F05 evidence unless it executes this exact TaskRevision adapter/vector/close-reopen/read-only/backup-restore suite.

## 7. Alternatives considered

- **Support UTF-8 and both UTF-16 encodings:** technically possible in principle, but expands every adapter, backup/restore and runtime compatibility test matrix without an identified product requirement. Not selected.
- **Permit arbitrary database encoding and rely only on TEXT conversion:** rejected because startup would admit an unbounded compatibility surface and byte-preservation behavior would remain unproven.
- **Use `CAST(... AS BLOB)` equality:** rejected because it tests SQLite's internal text representation, not the application-level UTF-8 contract.
- **Convert existing database encoding automatically:** rejected because SQLite encoding cannot safely be treated as a metadata relabel; a rebuild requires independent backup/recovery design.

## 8. Cross-document effects

- M2.9.2's minimum SQLite version remains 3.37.0; WAL, synchronous, foreign-key and migration contracts remain unchanged.
- C-01 continues to hash the exact four-member JCS envelope; F05 does not change digest inputs.
- C-02 continues to distinguish valid absence, persisted corruption and inability to complete a read.
- C-03/F01 continues to resolve the opaque ContractVersion selector by exact registry lookup.
- F05 does not decide or resolve F08/F20 migration lineage, old-runner fencing, historical data population or source disposition.

## 9. Closure status

| Item | Status |
|---|---|
| Database encoding allowlist | **CLOSED — UTF-8 ONLY** |
| New database creation rule | **CLOSED — set UTF-8 before schema creation** |
| Existing non-UTF-8 database handling | **CLOSED — block; no in-place conversion** |
| Application-level TEXT byte invariant | **CLOSED — strict UTF-8 byte equality mandatory** |
| Diagnostic role of CAST AS BLOB | **CLOSED — diagnostic only** |
| Adapter close/reopen/read-only/backup/restore tests | OPEN — implementation evidence |
| Exact SQLite 3.37.0 F05 test run | NOT EXECUTED / NOT EVIDENCED |
| Migration/restore startup admission integration | OPEN — implementation evidence |

F05 design is closed. Runtime byte-roundtrip and backup/restore evidence remains an implementation acceptance gate. No code, DDL, migration, adapter, database, test, CI or user data was changed or accessed by this decision.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
