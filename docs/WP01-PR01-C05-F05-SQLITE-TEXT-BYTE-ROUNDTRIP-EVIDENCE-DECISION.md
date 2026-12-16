# WP01 PR01 — C05-F05 SQLite TEXT Byte-Round-Trip Evidence Decision

- Status: **PROJECT-OWNER ACCEPTANCE CRITERIA ADOPTED — TASKREVISION ADAPTER EVIDENCE NOT AVAILABLE**
- Date: 2026-12-13
- PR: #102
- Decision authority: Project Owner, under standing instruction to proceed with recommended values
- Technical decision holders: M2.9.2 Schema/Migration and TR-DIGEST roles (`bjw`, per project-owner role allocation); adapter implementation evidence must be reviewed by the independent reviewer
- Independent reviewer: NOT APPOINTED
- Implementation authorization: NOT GRANTED

## 1. Executive finding

The M2.9.2 design declares `task_revisions.canonical_payload_json TEXT NOT NULL` and requires the canonical JCS payload text, when read and UTF-8 encoded, to reproduce the exact canonical bytes. C-03 correctly treats this as an adapter-level proof obligation; the SQL `TEXT` declaration alone is not proof.

The reviewed Host implementation does not contain a TaskRevision table or TaskRevision repository. The existing `host/clea_native_host.py` implements a legacy single-row TaskStore with `tasks.payload_json` / `payload_sha256`, and uses Python sqlite3 connections. It does not demonstrate the M2.9.2 TaskRevision adapter, exact-revision read, migration, or RO-UoW. Consequently **no TaskRevision byte-round-trip test has been executed or evidenced**, and this decision does not claim otherwise.

## 2. Project-owner adopted acceptance contract

For any future authorized TaskRevision adapter, the normative application-level invariant is:

```text
canonical_utf8_before_write
    == canonical_payload_json_read_as_text.encode("utf-8", errors="strict")
```

The equality is byte-for-byte, not JSON semantic equivalence, visual equality, or digest equality after repair.

Required conditions:

1. The canonicalizer produces the authoritative UTF-8 byte sequence under the approved TaskRevision digest/canonicalization contract.
2. The persistence boundary decodes those bytes as strict UTF-8 exactly once to bind a SQLite TEXT value. Invalid UTF-8 is rejected before write.
3. No application layer applies Unicode normalization (NFC/NFD/NFKC/NFKD), pretty-printing, key sorting, JSON parse-and-reserialize, newline conversion, trimming, BOM insertion/removal, lossy decoding, or replacement-character substitution between canonicalization and persistence.
4. On read, the SQLite TEXT value is returned as text and encoded using strict UTF-8. The resulting bytes must equal the original canonical UTF-8 bytes exactly.
5. The verifier independently checks strict JSON validity and the approved JCS canonicality rule. If the canonicalized bytes differ from stored-text UTF-8 bytes, reject; do not repair or overwrite.
6. The exact stored `schema_version` / contract selector is resolved before selecting the canonicalization and digest verification profile. Unknown or ambiguous selectors fail closed.
7. Read-after-write verification is not sufficient by itself: close/reopen, read-only connection, and authorized backup/restore test paths must also preserve the same application-level bytes.

This contract is conditional on approval of the C-01 digest/canonicalization clauses. It does not itself approve a digest envelope, profile, or version mapping.

## 3. SQLite TEXT encoding clarification

SQLite TEXT is a text value, not a promise that the database's on-disk byte representation is UTF-8. SQLite databases may use UTF-8, UTF-16le, or UTF-16be database encoding; a SQLite API/driver may expose a TEXT value as a host-language string. Therefore:

- Do **not** compare the raw bytes of `CAST(canonical_payload_json AS BLOB)` to the canonical UTF-8 bytes as a universal rule. That BLOB reflects the database encoding representation and is not, by itself, the contract's UTF-8 application representation.
- The required comparison is between the exact canonical UTF-8 bytes supplied at the persistence boundary and the strict UTF-8 encoding of the text value returned by the supported adapter.
- Record `PRAGMA encoding` as diagnostic context, not as a substitute for the round-trip assertion.
- Record `typeof(canonical_payload_json)` and require `text`; a BLOB value in this column is a type/integrity failure.
- The adapter must not silently coerce a BLOB, invalid byte sequence, NULL, or other SQLite storage class into a valid-looking string.

No claim is made here that every SQLite build, encoding, driver configuration, or adapter implementation has already passed this invariant.

## 4. Required future evidence protocol (isolated test database only)

After separate implementation authorization, the adapter owner must produce reproducible evidence against a newly created isolated temporary database. Do not run this protocol against a user's active database or production state.

For each test vector, capture:
- vector identifier and approved canonicalizer/profile version;
- canonical UTF-8 input bytes (hex plus length; redact payload content if sensitive);
- exact UTF-8-decoded text bound to SQLite;
- database encoding from `PRAGMA encoding`;
- `typeof(canonical_payload_json)` and character length as diagnostics;
- text returned by the supported read adapter, encoded as strict UTF-8 (hex plus length);
- byte-equality result;
- close/reopen and read-only read result;
- canonicality and digest verification result under the approved contract.

Minimum vector coverage:

1. ASCII JSON with deterministic object key order and numbers.
2. Non-ASCII BMP characters.
3. Supplementary-plane Unicode characters.
4. Combining sequences and precomposed characters as distinct code-point sequences; no normalization is allowed.
5. JSON strings containing escaped control characters, CR and LF.
6. Empty strings, nested arrays/objects, and boundary-size payloads allowed by the approved schema.
7. Rejection cases: invalid UTF-8 before binding, malformed JSON, duplicate object keys, non-finite numbers, unsupported surrogate input, wrong SQLite storage class, NULL, truncated/corrupt read, and unsupported contract selector.

For each supported database encoding used by the product's supported matrix, create a separate test database with that encoding selected at database creation. Do not change the encoding of an existing database as part of a test. If product policy supports only one encoding, the owner must state that policy and the test must assert it.

The test must exercise:
- insert then read on the same connection;
- close/reopen then read on a fresh connection;
- read through the intended read-only connection mode;
- backup and restore using the approved SQLite backup mechanism, then read and compare again;
- rollback on failed write and no partial revision row;
- exact-revision read by `(task_id, request_revision)`, without current-revision fallback.

All test outputs must identify the adapter revision, SQLite runtime version, Python runtime version, database encoding, schema/migration revision, and test vector set. Golden vectors for the digest envelope must not be generated until the digest contract is approved.

## 5. Transformation and integrity failure handling

| Observation | Required disposition |
|---|---|
| Strict UTF-8 decode fails before insert | Reject input; no row written |
| Read text re-encoded as UTF-8 differs from original canonical bytes | Integrity failure; do not repair |
| SQLite storage class is not TEXT | Integrity failure |
| JSON parse/canonicality check proves stored value violates its declared contract | FAIL-closed persisted contradiction |
| I/O, connection, truncation, or snapshot failure prevents obtaining the text | UNAVAILABLE / INCOMPLETE / UNVERIFIABLE; do not call it corruption without proof |
| Contract selector is unknown or ambiguous | UNVERIFIABLE; no default profile |
| Backup/restore result differs | Backup/restore integrity gate fails; preserve source and evidence, no automatic repair |

Do not conflate inability to read bytes with proof that stored bytes are corrupt. Preserve the C05-F04 distinction between positively established persisted contradiction and inability to complete proof.

## 6. Current repository evidence and limitations

Reviewed source/design evidence:

- M2.9.2 §3.2 declares `canonical_payload_json TEXT NOT NULL`, composite primary key `(task_id, request_revision)`, and immutable TaskRevision rows.
- C-03 §6 states that TEXT declaration alone does not prove byte-exact round-trip; it requires exact UTF-8 bytes after read and rejects normalization/pretty-printing/newline insertion/lossy conversion.
- `host/clea_native_host.py` defines legacy `tasks.payload_json TEXT NOT NULL` and `payload_sha256`; its `_connect()` uses `sqlite3.connect` and sets `busy_timeout`. The read path fetches legacy task metadata only. No TaskRevision adapter is present in the reviewed source.
- M2.10.7 describes a future ConnectionFactory, READ_ONLY mode, WAL, UoW, migration runner and isolated SQLite test suite; the document explicitly describes the module tree as target design and WP02 implementation as not started.

Therefore:
- Legacy TaskStore behavior is not TaskRevision adapter evidence.
- Design text is not a passing test report.
- No test, CI, SQLite database, migration, or backup/restore operation was executed for this decision.
- The TaskRevision byte-preservation evidence obligation remains OPEN.

## 7. Required owner disposition

M2.9.2 Schema/Migration owner must:
1. approve or revise the TEXT/application UTF-8 contract and database-encoding support policy;
2. confirm the exact column/type/length constraints and supported SQLite/Python versions;
3. define the approved adapter's strict decode/bind/read behavior and storage-class validation;
4. confirm how backup/restore and migration preserve the canonical payload text;
5. provide implementation and test evidence only after separate implementation authorization.

TR-DIGEST owner must confirm the canonicalization/profile inputs and byte source used by the digest verifier, consistent with the approved C-01 contract. Independent review must inspect the exact adapter/test revision and reproducible evidence.

## 8. Gate disposition

| Gate | Status |
|---|---|
| Project-owner byte-round-trip acceptance criteria | ADOPTED |
| M2.9.2 TaskRevision adapter exists in reviewed Host tree | NO |
| TaskRevision SQLite round-trip test executed | NO |
| Close/reopen and read-only proof | NOT AVAILABLE |
| Backup/restore proof | NOT AVAILABLE |
| Database encoding support policy | OWNER DECISION OPEN |
| M2.9.2 owner approval | OPEN |
| TR-DIGEST byte-source alignment | OPEN |
| Independent review | NOT PERFORMED |
| TaskRevision implementation authorization | NOT GRANTED |

## 9. Explicit non-authorization

This record does not claim `bjw` personal approval; does not modify M2.9.2, M2.10.7, schema, DDL, migration, SQLite files, adapters, repositories, UoW, ports, digest profile, or runtime; does not run a SQLite test or claim a passing result; does not authorize golden-vector generation, TaskRevision implementation, migration, production database access, backup/restore against user data, Executor activation, credential issuance, or process execution; and does not change PR #102 state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.

## 10. Addendum — database-encoding policy recommendation and gate separation

Date: 2026-12-16

### 10.1 Evidence reconciliation

M2.9.2 §§3.1–3.2 fixes SQLite >= 3.37.0 and the connection PRAGMAs, but does not specify an allowed database-encoding set. Its WAL, synchronous, foreign-key and migration rules do not imply a database-encoding policy. F05 §3 correctly distinguishes the database's internal TEXT representation from the application's strict UTF-8 byte contract.

The present design therefore has two independent requirements:
- **Application representation invariant:** for every supported database encoding, the adapter must return TEXT whose strict UTF-8 encoding is byte-identical to the canonical UTF-8 bytes originally bound.
- **Database compatibility policy:** the product owner and M2.9.2 technical owner must explicitly state which SQLite database encodings are admitted. Passing the first invariant in one encoding does not prove it in another.

### 10.2 Recommended policy for owner disposition

Recommended conservative product policy: **new CLEA databases are created and admitted only with SQLite database encoding UTF-8**. Startup/migration preflight must read and verify `PRAGMA encoding`; an unexpected encoding must fail closed before business service/UoW admission. Do not attempt to change the encoding of an existing database in place. Any conversion or support for an existing UTF-16 database requires a separately specified, backup-protected migration/rebuild path and byte-preservation evidence.

Rationale:
1. The product controls creation of its own database files; a single declared encoding keeps the supported runtime/test matrix deterministic.
2. The canonical TaskRevision persistence boundary is already explicitly UTF-8.
3. The recommendation does not confuse SQLite's on-disk encoding with application bytes: the strict read-back byte comparison remains mandatory even when `PRAGMA encoding=UTF-8`.
4. Supporting UTF-16 variants is technically possible in principle but expands the compatibility and backup/restore evidence matrix without a currently identified product requirement.

This is a **recommendation for M2.9.2 technical-owner disposition**, not a claim that the policy has been approved. If the owner selects a broader encoding set, every selected encoding must be created as a separate test database and pass the complete F05 vector, close/reopen, read-only and backup/restore protocol. Existing databases must never be relabeled by changing `PRAGMA encoding`.

### 10.3 Exact preflight and test obligations

Subject to owner approval, the future contract must require:
- read `PRAGMA encoding` on the opened database and compare against the approved allowlist before exposing any business service or UoW;
- record the observed encoding in diagnostic/acceptance evidence;
- reject unsupported encodings without auto-conversion, schema mutation or fallback;
- independently assert `typeof(canonical_payload_json)='text'`;
- compare the canonicalizer's original UTF-8 bytes against strict UTF-8 encoding of the adapter-returned text;
- test with the exact supported SQLite 3.37.0 runtime baseline as well as any separately approved supported runtime versions; identify the actual SQLite and Python versions in every report;
- exercise new-database creation, close/reopen, read-only reads, SQLite Online Backup API restore, and failed-write rollback.

The `CAST(... AS BLOB)` value remains diagnostic only and is not the application-byte oracle.

### 10.4 Updated gate disposition

| Gate | Status |
|---|---|
| Application UTF-8 byte invariant | PROJECT-OWNER ACCEPTANCE CRITERIA ADOPTED |
| Database encoding allowlist | UTF-8-only recommended; M2.9.2 technical-owner approval OPEN |
| Existing non-UTF-8 database handling | No in-place conversion; migration/rebuild policy requires separate owner approval |
| SQLite >= 3.37.0 baseline | Existing M2.9.2 design requirement; exact 3.37.0 adapter evidence NOT AVAILABLE |
| TaskRevision adapter and byte-round-trip evidence | NOT AVAILABLE |
| Backup/restore and read-only proof | NOT AVAILABLE |
| TR-DIGEST byte-source alignment | OPEN |
| Independent review | NOT PERFORMED |
| Implementation authorization | NOT GRANTED |

No SQLite database was created or opened, no PRAGMA was executed, and no test or runtime operation was performed by this addendum. The recommendation does not amend M2.9.2 or authorize implementation.


## 11. Superseding F05 policy decision — 2026-12-16

The recommendation in §10 is now adopted as the project technical decision. The controlling contract is `docs/WP01-PR01-C05-F05-UTF8-DATABASE-ENCODING-AND-TEXT-ROUNDTRIP-CLOSURE.md`.

**F05 policy/design CLOSED:** new CLEA databases must be UTF-8; set encoding before creating schema objects; startup/migration/restore preflight must reject any existing database whose `PRAGMA encoding` is not `UTF-8`; no in-place conversion is permitted. The strict application-level invariant remains canonical UTF-8 bytes equal to strict UTF-8 encoding of adapter-returned TEXT. `CAST(... AS BLOB)` is diagnostic only.

This adopts the former conservative recommendation and supersedes §10's “owner decision open” wording and the pending owner-disposition rows. It does NOT close adapter evidence: TaskRevision close/reopen, read-only, rollback, backup/restore and exact SQLite 3.37.0 tests remain unexecuted and required. No runtime, DDL, migration or database operation is claimed.
