# WP01 PR01 — TaskRevision Digest Envelope Candidate v2

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **COMPLETE BYTE-LEVEL PROPOSAL — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Supersedes: `WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-v1.md` as the current author-side proposal only.
- Independent arithmetic audit: `WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-V1-INDEPENDENT-VECTOR-AND-CONSISTENCY-AUDIT.md`.
- Scope: DIG-04, DIG-05 and DIG-06 proposal, including explicit TaskId representation.
- Authority: the project-owner adoption record remains controlling. It leaves DIG-04–DIG-06 OPEN. This candidate does not amend that record.

## 1. Decision requested

Adopt one exact byte-level formula for `TaskRevision.task_digest`. This candidate fully specifies the proposed inputs, their accepted representations, framing, hash algorithm, output, and rejection behavior.

The existing PR01-D payload digest remains unchanged:

```
PR01-D payload digest = SHA-256(JCS canonical payload bytes)
identifier            = rfc8785/1
```

The proposed TaskRevision digest is a separate revision-bound identity digest. It is not an alias or replacement for the PR01-D payload digest and is not the Audit Event hash.

## 2. Profile identity and supported ContractVersion

Candidate TaskRevision digest profile identifier:

`clea-task-revision-jcs-sha256-v1`

The only supported complete ContractVersion in this candidate is the exact, case-sensitive ASCII string:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

It maps one-to-one to:
- Task Protocol schema: `task-schema/1.0`;
- canonicalization profile/version: `rfc8785/1`;
- TaskRevision digest profile/version: `clea-task-revision-jcs-sha256-v1`.

The complete ContractVersion is encoded as a field in the digest envelope. The digest adapter MUST accept only a value resolved by the authoritative complete ContractVersion registry. It MUST NOT parse a partial selector, infer a missing component, perform case folding, accept aliases, or fall back to another profile.

Unknown, partial, ambiguous, unsupported, or legacy-unmapped selectors MUST fail closed. A future digest formula requires a new digest profile identifier and a new complete ContractVersion mapping; it MUST NOT reinterpret v1 bytes in place.

## 3. Exact input types and accepted representations

The digest function accepts exactly four logical inputs:

1. `contract_version`: the complete supported ContractVersion string described in §2.
2. `task_id`: an instance of the existing `TaskId` value object.
3. `request_revision`: an exact positive integer in the SQLite signed INTEGER positive range.
4. `jcs_payload_bytes`: the exact RFC 8785/JCS canonical UTF-8 byte sequence produced by the validated Task Protocol payload canonicalization path.

No other field, database metadata, timestamp, source type, event identifier, or PR01-D digest string is included.

### 3.1 ContractVersion bytes

- Resolve the complete selector through the authoritative registry before digest construction.
- Encode the exact registry key/string as strict UTF-8, without BOM.
- The v1 selector is ASCII, so its UTF-8 bytes are its ASCII bytes.
- No trim, case-fold, Unicode normalization, alias substitution, or delimiter rewriting is permitted.

### 3.2 TaskId bytes

The authoritative representation is the existing `TaskId.value` string from `host/clea_host/domain/identifiers.py`. The immutable value object also exposes the same string through `str(task_id)`; the digest contract uses `.value` as the explicit source.

The existing TaskId validation contract is:
- Python value must be a string;
- ASCII only;
- length 8 through 128 bytes;
- every character must match `[A-Za-z0-9._-]`;
- no normalization, trimming, case folding, replacement, or Host-side ID regeneration.

The implementation source currently enforces this with `re.fullmatch(r"[A-Za-z0-9._-]{8,128}", value)` after the base OpaqueId ASCII/length validation. The shared-contract design states that TaskId inherits CLEA Task Protocol 1.0 character and length rules and must not be silently replaced by Host. The strict Task Request Factory also requires the existing TaskId regex and length constraints and rejects non-ASCII IDs.

Digest construction MUST:
1. require an actual validated `TaskId` value object (not an untyped arbitrary string);
2. read `task_id.value` unchanged;
3. encode that exact value as strict UTF-8 without BOM;
4. add no second TaskId grammar, canonicalization, or normalization step.

Because accepted TaskId values are ASCII, their strict UTF-8 byte sequence is identical to their ASCII byte sequence. A non-ASCII value, a value outside the established grammar, or a non-TaskId input is rejected before hashing.

### 3.3 request_revision

- The input MUST be an exact integer type; booleans are not integers for this contract.
- Valid range: 1 through `2^63 - 1`, inclusive.
- Encode as exactly 8 bytes, unsigned big-endian.
- Since the accepted value is at most `2^63 - 1`, the high bit is always zero and the representation is unambiguous.
- Reject zero, negative, bool, float, decimal text, values greater than `2^63 - 1`, and any implicit coercion.

This range is compatible with SQLite's positive signed 64-bit INTEGER range and the repository's existing UInt63 boundary type.

### 3.4 Canonical payload bytes

- Input MUST be the exact byte sequence emitted by the approved RFC 8785/JCS canonicalizer for the validated Task Protocol payload.
- Bytes are UTF-8 without BOM.
- The digest function MUST NOT parse and reserialize JSON, re-run canonicalization, pretty-print, normalize Unicode, change line endings, or derive bytes from the PR01-D digest string.
- The payload bytes are included directly in the envelope.
- If the payload is read from persisted `canonical_payload_json`, F05 requires the supported adapter to return TEXT whose strict UTF-8 encoding is byte-for-byte identical to the supplied canonical payload bytes. Any mismatch or decoding failure is an integrity/read failure and MUST NOT be hashed as if it were a valid payload.

## 4. Exact binary envelope

All bytes are concatenated in the order below. There are no optional fields and no null fields.

Definitions:
- `U64BE(n)`: exactly 8 bytes encoding integer `n` as unsigned big-endian.
- `LP64(x)`: `U64BE(byte_length(x)) || x`.
- Lengths count octets/bytes, not Unicode characters, code points, or UTF-16 code units.
- All variable-length string and payload fields use `LP64`.
- No terminator, padding, separator, alignment, or implicit field is present beyond the exact domain bytes and length prefixes below.

Hash input:

| Order | Field | Encoding |
|---:|---|---|
| 1 | Domain separation | exact 29 bytes shown below |
| 2 | Complete ContractVersion | `LP64(strict_utf8_without_bom(contract_version))` |
| 3 | TaskId | `LP64(strict_utf8_without_bom(task_id.value))` |
| 4 | request_revision | `U64BE(request_revision)` |
| 5 | JCS canonical payload | `LP64(jcs_payload_bytes)` |

Exact domain-separation bytes (29 octets):

```
43 4c 45 41 2d 54 41 53 4b 2d 52 45 56 49 53 49 4f 4e
2d 44 49 47 45 53 54 00 76 31 00
```

They represent ASCII `CLEA-TASK-REVISION-DIGEST`, NUL, ASCII `v1`, NUL.

The exact complete hash input is:

```
DOMAIN_BYTES
|| U64BE(byte_length(contract_version_utf8)) || contract_version_utf8
|| U64BE(byte_length(task_id_utf8))           || task_id_utf8
|| U64BE(request_revision)
|| U64BE(byte_length(jcs_payload_bytes))      || jcs_payload_bytes
```

The hash algorithm is SHA-256 over the complete concatenated byte sequence. No JSON serialization or other hash preprocessing is performed.

### 4.1 Length and overflow behavior

- Each length is the byte length of the exact field byte sequence.
- Each length must be representable in unsigned 64-bit form.
- Reject a length overflow before constructing or hashing the envelope.
- Reject invalid UTF-8 input, invalid TaskId, unsupported ContractVersion, invalid revision, truncated input, or any internal framing inconsistency before hashing.
- Never hash a truncated, partially constructed, or lossy envelope.
- Empty variable-length fields can be framed by `LP64` in the abstract, but the owning field rules reject empty ContractVersion, TaskId, and canonical payload for this Task Protocol domain.

## 5. Digest output and persisted representation

```
digest_bytes = SHA-256(hash_input_bytes)
task_digest = lowercase_hex(digest_bytes)
```

- Output is exactly 64 ASCII characters in `[0-9a-f]`.
- Persist as the existing TaskRevision `task_digest TEXT` value.
- The representation matches the repository's `HexDigest` value-object contract: 64 lowercase hexadecimal characters.
- Uppercase hex, prefixes such as `sha256:`, binary blobs, whitespace, or alternate encodings are not accepted as the persisted TaskRevision digest representation.
- Digest comparison is exact and case-sensitive.

## 6. Reference pseudocode

```text
function task_revision_digest(contract_version, task_id, request_revision, jcs_payload_bytes):
    require registry_resolves_exact_supported_complete_contract_version(contract_version)
    require task_id is an instance of the validated TaskId value object
    require type(request_revision) is exact_integer
    require 1 <= request_revision <= 2^63 - 1
    require jcs_payload_bytes are the exact validated RFC8785 output bytes

    cv = strict_utf8_without_bom(contract_version)
    tid = strict_utf8_without_bom(task_id.value)
    require TaskId validation is still satisfied; do not normalize tid

    input =
        DOMAIN_BYTES
        || U64BE(byte_length(cv))  || cv
        || U64BE(byte_length(tid)) || tid
        || U64BE(request_revision)
        || U64BE(byte_length(jcs_payload_bytes)) || jcs_payload_bytes

    digest_bytes = SHA256(input)
    return lowercase_hex(digest_bytes)
```

The function is pure. It does not allocate revisions, read or write the database, resolve duplicates, update `current_revision`, or create events/projections.

## 7. Synthetic worked vector

This is a synthetic arithmetic/conformance example. It becomes a normative golden vector only if this exact formula is adopted.

Inputs:

| Field | Value |
|---|---|
| ContractVersion | `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| TaskId | `task_demo_001` |
| request_revision | `1` |
| JCS payload | `{"a":1,"b":"x"}` |

The TaskId is 13 ASCII bytes and satisfies the established TaskId grammar. The canonical payload is 15 UTF-8 bytes.

Length prefixes:

| Field | Byte length | U64BE |
|---|---:|---|
| ContractVersion | 58 | `000000000000003a` |
| TaskId | 13 | `000000000000000d` |
| request_revision | fixed-width integer 1 | `0000000000000001` |
| JCS payload | 15 | `000000000000000f` |

Complete hash input (hex; line breaks are presentation only):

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

- Complete hash input length: 147 bytes.
- SHA-256 lowercase hexadecimal result:

```
5f5abe7cb2e219008a26dc5b1557693745d343b77ba3398c4f5efec6bc0
```

An independent implementation must compare the full envelope bytes and digest, not only the final digest.

## 8. Compatibility and rejection rules

- The only v1 selector accepted by this proposal is the exact complete ContractVersion in §2.
- No alias, partial selector, case-insensitive comparison, default, or inferred historical mapping is allowed.
- A future change to domain bytes, field set/order, field encoding, framing, hash algorithm, or output representation requires a new digest profile version and a new complete ContractVersion registry entry.
- Existing stored digests are never silently recomputed or reinterpreted under a new version.
- Historical PR01-D payload digest verification remains exactly SHA-256 over the historical JCS canonical payload bytes under `rfc8785/1`; no TaskRevision envelope bytes are added to it.
- Audit Event, Policy, Evidence, and Result digest formats remain separate domains and are not imported into this formula.

## 9. F02 duplicate and revision semantics

This revision-bound digest does not change the adopted F02 duplicate predicate.

Before allocating a new revision, the write UoW must perform the authoritative duplicate scan using:
- same TaskId;
- same complete ContractVersion;
- exact canonical payload UTF-8 bytes.

A single exact match returns the existing immutable revision and MUST NOT allocate a revision, insert another TaskRevision, or advance `current_revision`. A complete successful no-match scan is required before revision allocation. The new digest is then calculated using the allocated revision number.

A digest match with contradictory TaskId, revision, ContractVersion, or payload facts is an integrity contradiction, not an ordinary duplicate. Preserve the owner-adopted `UNIQUE(task_id, task_digest)` constraint; it is not a replacement for F02's exact duplicate predicate.

F02/F05 transaction, adapter, and error-handling requirements remain controlled by their existing contracts.

## 10. Required conformance coverage after adoption and implementation authorization

1. Exact reproduction of all 147 envelope bytes and the digest in §7.
2. TaskId boundary and rejection cases: 7 chars, 8 chars, 128 chars, 129 chars, invalid punctuation, whitespace, NUL, non-ASCII, and non-TaskId string input.
3. ContractVersion exact-match tests: correct selector, case mutation, partial selector, unknown digest profile, and unsupported schema/canonicalization tuple.
4. Revision tests: 1, 255, 256, `2^63 - 1`, 0, negative, bool, float, decimal text, and `2^63`.
5. Field mutation tests proving each envelope field affects the digest.
6. Framing tests for NUL and delimiter-like bytes in canonical payload JSON strings and for variable-length prefix boundaries.
7. Payload byte identity tests, including F05 TEXT adapter round trip and rejection of any byte change.
8. Cross-language parity tests with at least two independent implementations.
9. Regression test proving PR01-D remains exactly SHA-256(JCS payload bytes), without the TaskRevision envelope.
10. Persisted representation tests proving exactly 64 lowercase hexadecimal characters.

No tests are authorized or claimed as run by this proposal.

## 11. Adoption checklist

The controlling project-owner decision record must explicitly accept or reject:
- [ ] digest profile identifier and exact complete ContractVersion;
- [ ] exact domain-separation bytes;
- [ ] complete field set and order;
- [ ] TaskId value-object source and exact unchanged `.value` representation;
- [ ] strict UTF-8/no-BOM rules;
- [ ] U64BE byte-length framing and U64BE positive revision encoding;
- [ ] direct inclusion of exact JCS payload bytes;
- [ ] SHA-256 and lowercase 64-character hex persisted representation;
- [ ] compatibility/rejection rules;
- [ ] worked vector and conformance requirements.

Until that explicit adoption is recorded, this is a fully specified proposal only. It does not close DIG-04–DIG-06 and does not authorize implementation, DDL, migration, tests, Executor activation, or production execution.

## 12. Status

- DIG-04: OPEN pending explicit adoption of exact field set and order.
- DIG-05: OPEN pending explicit adoption of exact serialization, framing, encoding, and hash input.
- DIG-06: OPEN pending explicit adoption of profile/version and compatibility rules.
- F02: OPEN pending remaining technical approval and integrated closure.
- F05: OPEN pending supported TaskRevision adapter and byte-round-trip evidence.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
