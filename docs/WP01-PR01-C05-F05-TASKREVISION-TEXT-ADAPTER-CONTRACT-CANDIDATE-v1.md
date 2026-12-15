# WP01 PR01 — C05-F05 TaskRevision SQLite TEXT Adapter Contract Candidate v1

- Date: 2026-12-15
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE CONTRACT CANDIDATE — PROPOSAL ONLY; NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Scope: Turn the owner-adopted C05-F05 byte-round-trip acceptance criteria into a concrete TaskRevision adapter boundary and evidence plan.
- Controlling sources: `WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md` §2I; `WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md` C05-F05; `M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` §3.2.
- This document changes no owner decision, DDL, migration, runtime code, test expectation, or schema fingerprint.

## 1. Owner-adopted invariant

The controlling owner record adopts this invariant:

`canonical_utf8_bytes_supplied == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)`

The SQLite declaration `TEXT` is not sufficient proof. SQLite database encoding may be UTF-8 or UTF-16. Raw `CAST(TEXT AS BLOB)` bytes and `PRAGMA encoding` are diagnostic only; neither replaces application-level UTF-8 comparison.

The current Host has no TaskRevision persistence adapter. No TaskRevision byte-round-trip test has been executed or evidenced. This candidate therefore defines a future adapter contract, not evidence that the contract is implemented.

## 2. Canonical payload boundary

The TaskRevision write path must retain the exact canonical JCS byte sequence produced by the approved canonicalization boundary.

Required input facts:
- canonicalization profile/version is resolved by the complete approved ContractVersion;
- canonical bytes are valid UTF-8;
- decoding uses strict UTF-8 (no replacement or ignore mode);
- the resulting Python text is the exact text representation to bind to SQLite TEXT;
- no normalization, parse/reserialize, pretty-print, reformatting, trimming, newline conversion, BOM insertion/removal, or lossy substitution is permitted between canonicalization and persistence.

A proposed adapter input value is an immutable pair:
- exact canonical UTF-8 bytes;
- exact decoded Unicode text obtained by strict UTF-8 decoding those bytes.

This is a conceptual contract only. It does not prescribe a new public type or Port name.

## 3. Write adapter requirements

For a TaskRevision insert:

1. Receive the exact canonical UTF-8 bytes from the canonicalization owner.
2. Decode those bytes with strict UTF-8. Any decoding error fails before persistence.
3. Bind the resulting exact text as a SQLite TEXT parameter using the supported SQLite driver.
4. Do not bind the payload as a BLOB, and do not use SQL casts to force storage.
5. In the same transaction, verify `typeof(canonical_payload_json) = 'text'` for the inserted row.
6. Read the stored text through the same supported adapter/connection.
7. Strictly encode the exact returned text as UTF-8.
8. Require byte-for-byte equality with the original canonical UTF-8 input.
9. Any storage-class mismatch, decode/encode error, or byte mismatch aborts the entire Write UoW. It must not be downgraded to a warning or accepted because JSON parsing produces an equivalent object.

The verification read must not commit independently or open a second connection. The outer Application Service remains the owner of commit/rollback.

## 4. Read adapter requirements

Every supported TaskRevision read path that returns `canonical_payload_json` must preserve the same invariant:

1. Query the exact immutable row using the approved identity and the caller's existing UoW connection/snapshot.
2. Retrieve `typeof(canonical_payload_json)` alongside the value.
3. Require the SQLite storage class to be TEXT.
4. Require the driver to return a text value without lossy decoding. A driver decoding exception is a read failure, not absence.
5. Strictly encode the exact returned text as UTF-8.
6. Expose or verify the resulting bytes against the expected canonical bytes whenever the caller's predicate requires byte identity.
7. Never parse and reserialize the stored JSON to manufacture the comparison bytes.

The adapter must distinguish:
- valid row with exact bytes;
- valid row with byte contradiction;
- non-TEXT storage class;
- text decoding/encoding failure;
- SQL/connection/snapshot failure.

No new Application error identifier is proposed here. Each failure must be mapped to an existing authoritative error taxonomy before implementation; an unmapped case remains a blocker and must fail closed.

## 5. Duplicate lookup consequence for C03-01 v2

The C03-01 F02 candidate currently illustrates a SQL predicate using BINARY equality on both `schema_version` and `canonical_payload_json`. That SQL shape must not be treated as the final proof of exact UTF-8 byte equality.

**Safer candidate query shape:** use the existing TaskRevision primary-key prefix to fetch the rows for one TaskId, then perform complete ContractVersion and strict UTF-8 byte comparisons in the adapter/application boundary.

Illustrative query only:

```sql
SELECT
    request_revision,
    schema_version,
    canonical_payload_json,
    typeof(canonical_payload_json) AS canonical_payload_storage_class,
    task_digest
FROM task_revisions
WHERE task_id = ?
ORDER BY request_revision;
```

For each returned row:
- compare the complete ContractVersion exactly, without aliases or case folding;
- require storage class TEXT;
- strictly UTF-8 encode the exact returned text;
- compare those bytes with the incoming canonical JCS bytes.

Classification:
- exactly one exact tuple match: F02 duplicate; return its immutable revision;
- no exact tuple match: continue to revision allocation, subject to integrity checks described below;
- more than one exact tuple match: persisted F02 uniqueness contradiction; fail closed;
- matching digest with differing version or payload bytes: integrity contradiction; fail closed;
- invalid storage class or undecodable text: unavailable/integrity failure, never ordinary absence.

The SQL query is not permitted to turn a decoding failure or malformed stored TEXT into an empty result. The adapter must surface the failure.

## 6. Index and query-cost assessment

M2.9.2 defines the TaskRevision primary key as `(task_id, request_revision)` and separately lists an index on `(task_id, request_revision DESC)`.

The primary key already provides a TaskId-leading access path. The illustrative query in §5 can use that prefix to scan only revisions belonging to the requested TaskId. It requires no new payload-derived index and no new persisted column.

The separately listed descending index appears to duplicate the same leading key and should be evaluated for redundancy during the schema freeze. This candidate does not remove it or change DDL.

Before final schema freeze, measure:
- query plan for a TaskId-prefix scan;
- latency and rows visited at the approved maximum revisions per task;
- database size and write amplification if the descending index is retained;
- behavior with a task at the maximum supported revision count.

No maximum per-task revision count is currently established in the cited controlling material. Do not invent one. If an unbounded history scan is unacceptable, the design needs an explicitly approved bound or a separately justified lookup structure; it must not silently add a payload index or digest field.

## 7. Required evidence matrix after implementation authorization

The eventual test suite must use fixed, reproducible canonical UTF-8 vectors and exercise:

| Case | Required result |
|---|---|
| Insert then read on same connection | exact byte equality; TEXT storage class |
| Close connection, reopen read-write | exact byte equality |
| Read through read-only connection | exact byte equality |
| Isolated SQLite backup and restore | exact byte equality |
| UTF-8 multi-byte characters | exact byte equality |
| Escaped JSON characters and canonical escaping | exact byte equality |
| Empty string / boundary-size payload, if permitted by Task Protocol | exact byte equality |
| Deliberate non-TEXT storage class | fail closed |
| Invalid or undecodable stored TEXT | read failure, never ABSENT |
| Adapter that normalizes or reformats text | test must fail |
| Newline/BOM/whitespace mutation | test must fail |
| Injected failure after insert but before verification | full UoW rollback |
| Read failure during duplicate lookup | no revision allocation and no false duplicate/absence |
| Exact duplicate submission | return existing revision, no current_revision advance |

The test vectors must record the input UTF-8 bytes (hex), exact decoded text, and expected re-encoded bytes (hex). Golden vectors for the TaskRevision digest itself remain a separate DIG-04–DIG-06 obligation.

## 8. SQLite encoding policy

The owner-adopted criteria correctly state that SQLite may use UTF-8 or UTF-16 database encoding. This candidate does not require UTF-8 database-file encoding and does not treat `PRAGMA encoding` as proof of application-level UTF-8 preservation.

M2.9.2's schema/migration owner must explicitly state:
- supported SQLite database encodings for the product baseline;
- supported SQLite runtime/driver combinations;
- how the driver exposes TEXT values and reports decoding failures;
- whether backup/restore is required to preserve the database encoding or only the application-level TEXT round-trip invariant.

Until those points are specified and tested, F05 remains open.

## 9. Non-goals and status

- No new TaskRevision column, lookup index, repository, Port, or public API is authorized.
- No use of `CAST(canonical_payload_json AS BLOB)` as the acceptance oracle.
- No semantic JSON comparison in place of exact canonical-byte comparison.
- No changes to the PR01-D digest or TaskRevision digest formula.
- No DDL, migration, runtime code, tests, or CI gate changes.
- No TaskRevision adapter evidence is claimed.
- F05 remains **OPEN / NOT EVIDENCED**.
- C03-01 remains **OPEN** pending exact duplicate lookup binding, error mapping, and performance bound/evidence.
- WP01 E1 remains **NOT PASSED**; WP03 remains **BLOCKED**.
- `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.
