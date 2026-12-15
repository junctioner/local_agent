# WP01 PR01 — TaskRevision Digest Normative Contract v1

- Status: PROJECT-OWNER ADOPTED NORMATIVE CONTRACT; INDEPENDENT REVIEW PENDING
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Decision basis: explicit project-owner instruction in the conversation dated 2026-12-15 to adopt the unique v2 byte-level proposal, subject to correction of the independently detected vector transcription error.
- Replaces as normative source: none; this is the first normative byte-level contract. Candidate v2 remains historical proposal evidence.
- Scope: DIG-04, DIG-05, DIG-06.
- Non-scope: runtime implementation, DDL changes, migration, historical digest rewriting, F02/F05 closure, independent reviewer appointment, implementation authorization.

## 1. Normative distinction between digest domains

The PR01-D payload digest remains exactly:

```
SHA-256(JCS canonical payload bytes)
profile = rfc8785/1
```

The TaskRevision digest defined here is a separate revision-bound identity digest. It MUST NOT replace, alias, or reinterpret the PR01-D payload digest. It is also distinct from Audit Event, Policy, Evidence, Result, and Resource digests.

## 2. DIG-06 — Profile and complete ContractVersion

The TaskRevision digest profile identifier is exactly:

```
clea-task-revision-jcs-sha256-v1
```

The only supported complete, case-sensitive ContractVersion in this contract is:

```
task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1
```

It binds, one-to-one:
- Task Protocol schema: `task-schema/1.0`;
- canonicalization profile/version: `rfc8785/1`;
- TaskRevision digest profile/version: `clea-task-revision-jcs-sha256-v1`.

The complete selector MUST be resolved through the authoritative ContractVersion registry before digest construction. Partial, unknown, ambiguous, unsupported, legacy-unmapped, aliased, case-mutated, or inferred selectors MUST fail closed. No default or fallback is permitted. Any future change to the digest formula requires a new digest profile identifier and a new complete ContractVersion mapping.

The existing `TaskRevision.schema_version` / SQLite `task_revisions.schema_version` field remains the persisted selector. No additional profile column is introduced by this contract.

## 3. DIG-04 — Exact envelope field set and order

The digest function accepts exactly these four logical inputs:
1. complete supported ContractVersion;
2. an instance of the validated `TaskId` value object;
3. exact positive `request_revision`;
4. exact JCS canonical UTF-8 payload bytes.

The complete hash input has exactly five ordered components:

| Order | Component | Exact encoding |
|---:|---|---|
| 1 | Domain separation | 29 fixed bytes: ASCII `CLEA-TASK-REVISION-DIGEST`, NUL, ASCII `v1`, NUL |
| 2 | ContractVersion | `U64BE(byte_length(utf8)) || utf8` |
| 3 | TaskId | `U64BE(byte_length(utf8)) || utf8` |
| 4 | request_revision | exactly 8 bytes, unsigned big-endian |
| 5 | canonical payload | `U64BE(byte_length(payload)) || payload` |

No other fields, optional values, null markers, timestamps, database metadata, source types, event IDs, PR01-D digest strings, padding, separators, or terminators are included.

## 4. DIG-05 — Byte-exact serialization and hash construction

Definitions:
- `U64BE(n)` is exactly 8 octets encoding a non-negative integer in unsigned big-endian order.
- `LP64(x)` is `U64BE(byte_length(x)) || x`.
- Lengths count octets, never characters, code points, or UTF-16 code units.
- Strings use strict UTF-8 without BOM.
- Hash algorithm is SHA-256 over the complete concatenated byte sequence.

Exact domain-separation bytes (29 octets):

```
43 4c 45 41 2d 54 41 53 4b 2d 52 45 56 49 53 49 4f 4e
2d 44 49 47 45 53 54 00 76 31 00
```

Exact formula:

```
DOMAIN_BYTES
|| LP64(strict_utf8_without_bom(complete_contract_version))
|| LP64(strict_utf8_without_bom(task_id.value))
|| U64BE(request_revision)
|| LP64(jcs_payload_bytes)
```

### 4.1 ContractVersion input

The exact registry key/string is encoded as strict UTF-8 without BOM. No trimming, case folding, Unicode normalization, alias substitution, parsing into inferred components, or delimiter rewriting is permitted.

### 4.2 TaskId input

The input MUST be an actual validated `TaskId` value object. The exact source is `task_id.value`, unchanged, encoded as strict UTF-8 without BOM. The existing TaskId rules apply: ASCII, 8–128 bytes, and full match `[A-Za-z0-9._-]{8,128}`. No second normalization or Host-side ID regeneration is allowed.

### 4.3 Revision input

The value MUST have exact integer type (Python `type(value) is int`; bool is rejected) and be in the inclusive range 1 through `2^63 - 1`. It is encoded as exactly 8 bytes unsigned big-endian. Zero, negatives, booleans, floats, decimal strings, implicit coercions, and values above `2^63 - 1` are rejected.

### 4.4 Canonical payload input

The payload MUST be the exact byte sequence emitted by the approved RFC 8785/JCS canonicalizer for the validated Task Protocol payload, UTF-8 without BOM. The digest function MUST NOT parse and reserialize JSON, recanonicalize, pretty-print, normalize Unicode, change line endings, or derive bytes from the PR01-D digest string.

Where persisted `canonical_payload_json` is read, the supported adapter MUST return TEXT whose strict UTF-8 encoding is byte-for-byte identical to the canonical payload bytes originally supplied. Any mismatch or decoding failure is an integrity/read failure, not a digestable alternate representation.

### 4.5 Length and failure behavior

Every length MUST fit in unsigned 64-bit representation. Reject overflow, invalid UTF-8, invalid TaskId, unsupported ContractVersion, invalid revision, truncated input, or internal framing inconsistency before hashing. A partially constructed or lossy envelope MUST never be hashed. Empty ContractVersion, TaskId, and payload are invalid for this domain.

## 5. Output and persistence

```
digest_bytes = SHA-256(hash_input_bytes)
task_digest = lowercase_hex(digest_bytes)
```

The persisted representation is exactly 64 lowercase ASCII hexadecimal characters in `[0-9a-f]`, matching the existing `HexDigest` / `TaskDigest` value-object contract. Uppercase, whitespace, prefixes, binary blobs, or alternate encodings are invalid. Comparison is exact and case-sensitive.

## 6. Pure function boundary

The digest function is pure. It MUST NOT allocate revisions, read or write the database, resolve duplicates, update `current_revision`, or create events/projections.

The adopted F02 duplicate predicate remains authoritative: same TaskId, same complete ContractVersion, and exact canonical payload UTF-8 bytes. A successful exact duplicate returns the existing immutable revision and does not allocate a new revision. Digest equality does not replace the F02 predicate. A digest match with contradictory identity, revision, ContractVersion, or payload facts is an integrity contradiction. The existing `UNIQUE(task_id, task_digest)` constraint remains unchanged.

## 7. Normative golden vector V1-001

Inputs:
- ContractVersion: `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`
- TaskId: `task_demo_001`
- request_revision: `1`
- JCS payload bytes (15 octets): UTF-8 for `{"a":1,"b":"x"}`

Lengths:
- Domain: 29 octets
- ContractVersion: 58 octets
- TaskId: 13 octets
- Revision: fixed 8 octets
- Payload: 15 octets
- Complete hash input: 147 octets

Complete hash input, hex (line breaks are presentation only):

```
434c45412d5441534b2d5245564953494f4e2d44494745535400763100
000000000000003a
7461736b2d736368656d612f312e302b726663383738352f312b636c65612d7461736b2d7265766973696f6e2d6a63732d7368613235362d7631
000000000000000d
7461736b5f64656d6f5f303031
0000000000000001
000000000000000f
7b2261223a312c2262223a2278227d
```

Normative SHA-256 result:

```
5f5abe7cb2e219008a26dc5b1557693745d343b77ba3397db988c4f5efec6bc0
```

The previous candidate v2 printed an incorrect 59-character digest. The correct result above was recomputed from the exact 147 bytes using Python `hashlib.sha256` and independently cross-checked using the OpenSSL command-line SHA-256 implementation. Both produced the same 64-character result. The full input bytes, not only the digest, are normative.

## 8. Compatibility and historical preservation

- Existing PR01-D payload digest semantics remain unchanged.
- Existing stored digests MUST NOT be silently recomputed or reinterpreted under another version.
- No historical TaskRevision selector may be inferred where authoritative metadata is absent.
- Any future formula change requires a new profile and complete ContractVersion.
- No changes are made to Audit Event, Policy, Evidence, Result, or Resource digest domains.

## 9. Conformance requirements (implementation not yet authorized)

Required tests include:
1. exact reproduction of all 147 bytes and V1-001 digest;
2. TaskId length/grammar/type rejection boundaries;
3. exact ContractVersion acceptance and unknown/partial/case-mutated selector rejection;
4. revision boundary and bool-not-int rejection;
5. one-field-at-a-time mutation tests;
6. framing tests including NUL and delimiter-like payload content;
7. persisted TEXT byte-round-trip tests;
8. at least two independent implementation/library parity checks;
9. regression proving PR01-D remains SHA-256(JCS payload bytes);
10. exact lowercase 64-character persisted representation.

No runtime conformance suite, database adapter test, or CI acceptance run is claimed by this document.

## 10. Adoption and gate status

- DIG-04: PROJECT-OWNER ADOPTED; normative field set/order defined above.
- DIG-05: PROJECT-OWNER ADOPTED; byte encoding/framing/hash construction defined above.
- DIG-06: PROJECT-OWNER ADOPTED; profile and complete ContractVersion defined above.
- C-01 specification: CLOSED at the project-owner design-decision level.
- Independent review: PENDING; reviewer must not be the author of the decision material.
- F02/F05 and remaining WP01 clauses: remain governed by their own closure records.
- WP01 E1: this document is C-01 closure evidence for inclusion in the E1 package; overall WP01 E1 remains NOT PASSED until all other gates and required independent review are satisfied.
- TaskRevision implementation authorization: NOT GRANTED by this document.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
