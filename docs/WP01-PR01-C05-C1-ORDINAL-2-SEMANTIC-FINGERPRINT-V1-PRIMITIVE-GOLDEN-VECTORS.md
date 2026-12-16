# C1 Semantic Fingerprint v1 — Primitive Golden Vectors

Status: DESIGN VECTOR BASELINE — INDEPENDENT REPRODUCTION AND RUNTIME ACCEPTANCE OPEN  
Date: 2026-12-16  
Normative profile: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md  
Conformance contract: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CONFORMANCE-ACCEPTANCE-CONTRACT.md

This document freezes deterministic primitive input/output vectors for the v1 byte grammar. It is a byte-level design artifact, not an executable test suite, SQLite fixture, SQL artifact, migration, or runtime acceptance report. Hexadecimal strings are lowercase, contain no separators, and represent bytes in transmission order.

## 1. Scope and interpretation

The vectors cover U64BE boundaries; FRAME and COUNTED framing; NULL, INTEGER, REAL, TEXT and BLOB VALUE encodings; one complete RECORD and ROW; and one domain-separated Row digest with its complete preimage.

The byte rules are normative in the byte-grammar document. If a vector and the normative grammar appear inconsistent, resolve the conflict explicitly in both documents; an implementation must not choose whichever interpretation is convenient.

These vectors are independent of SQLite database contents. They do not establish expected sqlite_schema, PRAGMA, source inventory, active inventory, metadata inventory, ledger projection, or full Envelope values for either ordinal. Those higher-level vectors require the canonical admitted fixture and are intentionally not fabricated here.

## 2. Common byte rules

- U64BE is exactly eight bytes, unsigned big-endian.
- Signed INTEGER payloads are exactly eight bytes, two's-complement big-endian.
- REAL payloads are the exact eight-byte IEEE-754 binary64 bit pattern in big-endian order.
- VALUE is tag || U64BE(payload_length) || payload.
- RECORD is ASCII("CRD1") || U64BE(field_count) || FIELD...
- FIELD is FRAME(UTF8(field_name)) || VALUE.
- ROW is ASCII("ROW1") || U64BE(column_count) || (U64BE(column_ordinal) || VALUE)...
- FRAME(x) is U64BE(byte_length(x)) || x.
- COUNTED(items) is U64BE(item_count) || FRAME(item_1) || ... || FRAME(item_n).
- Digest preimage is ASCII(domain) || 00 || ASCII("v1") || 00 || U64BE(payload_length) || payload.
- || means byte concatenation and is not itself encoded.

## 3. Primitive vector catalogue

### P-001 through P-006 — U64BE

| ID | Input integer | Expected 8-byte output |
|---|---:|---|
| P-001 | 0 | 0000000000000000 |
| P-002 | 1 | 0000000000000001 |
| P-003 | 255 | 00000000000000ff |
| P-004 | 256 | 0000000000000100 |
| P-005 | 4,294,967,296 | 0000000100000000 |
| P-006 | 18,446,744,073,709,551,615 (2^64-1) | ffffffffffffffff |

Reject negative input and any integer greater than 2^64-1. No truncation, signed reinterpretation, saturation, or variable-length encoding is permitted.

### P-007 through P-009 — FRAME

| ID | Input bytes | Expected output bytes |
|---|---|---|
| P-007 | empty | 0000000000000000 |
| P-008 | 7f | 00000000000000017f |
| P-009 | 00ff41 | 000000000000000300ff41 |

The prefix is payload byte length, not character count, code-point count, or a terminator.

### P-010 through P-012 — COUNTED

| ID | Input item byte strings | Expected output bytes |
|---|---|---|
| P-010 | zero items | 0000000000000000 |
| P-011 | 78, 78 | 0000000000000002000000000000000178000000000000000178 |
| P-012 | empty, 41, 4243 | 0000000000000003000000000000000000000000000000014100000000000000024243 |

P-011 proves duplicate items are retained as two separately framed entries. P-010 is not the same as a one-item sequence containing an empty byte string.

### P-013 through P-021 — VALUE storage-class encodings

| ID | SQLite storage class and logical value | Expected VALUE bytes |
|---|---|---|
| P-013 | NULL | 000000000000000000 |
| P-014 | INTEGER -1 | 010000000000000008ffffffffffffffff |
| P-015 | INTEGER 256 | 0100000000000000080000000000000100 |
| P-016 | REAL positive zero, bits 0000000000000000 | 0200000000000000080000000000000000 |
| P-017 | REAL negative zero, bits 8000000000000000 | 0200000000000000088000000000000000 |
| P-018 | TEXT ASCII A | 03000000000000000141 |
| P-019 | TEXT U+00E9 (é), UTF-8 c3a9 | 030000000000000002c3a9 |
| P-020 | TEXT embedded NUL followed by A: 0041 | 0300000000000000020041 |
| P-021 | BLOB bytes 00ff | 04000000000000000200ff |

P-016 and P-017 MUST remain distinct. P-019 length is two UTF-8 bytes, not one Unicode code point. P-020 preserves the embedded zero byte. P-021 is BLOB and must not pass through text decoding.

Reject INTEGER values outside signed 64-bit range, invalid UTF-8 TEXT, and REAL NaN/infinities under this profile. Do not convert invalid inputs into replacement characters or normalized numeric representations.

### P-022 — Complete RECORD, ROW and Row digest

This composite vector binds the two higher-level primitive record encodings and the first domain-separated digest.

RECORD input fields, in order:
1. field name a, value NULL;
2. field name b, value INTEGER 1.

Expected complete RECORD bytes (56 bytes):

4352443100000000000000020000000000000001610000000000000000000000000000000001620100000000000000080000000000000001

ROW input columns, in order:
1. column ordinal 0, value NULL;
2. column ordinal 1, value TEXT A.

Expected complete ROW bytes (47 bytes):

524f573100000000000000020000000000000000000000000000000000000000000000000103000000000000000141

The Row digest payload is exactly the complete 47-byte ROW above; it is not wrapped in COUNTED. Its domain-separated preimage is:

434c45412d53514c4954452d524f5700763100000000000000002f524f573100000000000000020000000000000000000000000000000000000000000000000103000000000000000141

Expected SHA-256:

bf17bd1e319563d3756c7c060e804579bf1af7bdb35c927a4b2615b5472340d1

The preimage contains ASCII domain CLEA-SQLITE-ROW, one NUL byte, ASCII v1, one NUL byte, U64BE(47), and the ROW bytes. The expected digest is the lowercase hexadecimal representation of the 32-byte SHA-256 result.

## 4. Vector acceptance rules

A conforming implementation must reproduce every expected byte string exactly and:
1. report byte lengths exactly as specified;
2. reject the stated out-of-range and invalid inputs;
3. preserve duplicate COUNTED entries;
4. preserve REAL signed-zero distinction;
5. preserve exact UTF-8 and embedded NUL bytes;
6. use complete ROW bytes as the Row digest payload;
7. use raw bytes, not hexadecimal ASCII, for digest preimages and child digests.

A test report must identify vector ID, input representation, actual output bytes, expected output bytes, byte lengths, pass/fail result, implementation commit, and runtime identity. Matching these vectors alone does not prove SQLite 3.37.0 database admission or full fingerprint correctness.

## 5. Independent reproduction boundary

These vectors freeze expected outputs implied by the normative grammar. They have not been run against the target application implementation, SQLite 3.37.0, or a canonical database fixture. The Row SHA-256 value is a deterministic reference value for the explicitly printed preimage; it is not evidence of runtime acceptance.

Before implementation acceptance, a separately implemented or independently checked oracle must reproduce all vectors and record oracle language/runtime and version; exact source revision and dependency lock; command line and clean/dirty state; actual bytes and lengths for P-001–P-022; SHA-256 implementation identity and P-022 output; test output and artifact hashes.

The oracle must not import or call the production encoder being tested. Agreement between two wrappers around the same encoder is not independent reproduction.

## 6. Deferred higher-level vectors

The next vector layer must be generated only after the canonical fixture and exact schema artifacts are available. It must include:
- schema-object and parent-bound PRAGMA group streams, including autoindex and STRICT/WITHOUT ROWID cases;
- source-object descriptor/data-digest pairs for all recognized object types;
- all 20 active-table descriptor/data-digest pairs, including zero-row tables;
- six metadata table inventories and the seven-field ordinal-2 ledger projection;
- exact JCS Envelope bytes and all component/final digests for ordinal-1 pre-state and ordinal-2 post-state;
- paired raw-file SHA-256 and semantic fingerprint results for backup/restore metamorphic cases.

No fixture-specific bytes, SQL checksum, Manifest digest, pre/post fingerprint, or final Envelope digest is specified here. Those values must be derived from accepted immutable artifacts and fixture, never guessed.

## 7. Execution boundary

This document changes design/vector documentation only. It does not authorize or perform SQL/DDL generation, migration materialization, database creation, fingerprint implementation, test execution, SQLite runtime probing, Windows execution, backup/restore, or production activation. execution_enabled=false; all Executors and Production Credential Issuer remain disabled.
