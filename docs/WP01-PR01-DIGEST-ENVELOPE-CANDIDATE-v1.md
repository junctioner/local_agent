# WP01 PR01 — TaskRevision Digest Envelope Candidate v1

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **PROPOSAL ONLY — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Scope: DIG-04, DIG-05 and DIG-06 candidate closure.
- Supersedes: nothing. The controlling adoption record and C-06 remain authoritative until this proposal is explicitly adopted.

## 1. Decision requested

Adopt one byte-exact formula for `TaskRevision.task_digest` using a domain-separated, length-prefixed binary envelope.

This proposal deliberately keeps the existing PR01-D payload digest unchanged:

```
PR01-D payload digest = SHA-256(JCS canonical payload bytes)
identifier            = rfc8785/1
```

The proposed TaskRevision digest is a separate identity-bound digest. It covers the complete persisted ContractVersion selector, TaskId, request revision, and canonical payload bytes. It MUST NOT be treated as an alias or replacement for the PR01-D payload digest.

## 2. Profile and selector

The candidate profile identifier is:

`clea-task-revision-jcs-sha256-v1`

The complete candidate ContractVersion remains exactly:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

The selector is case-sensitive and MUST resolve to exactly one tuple:

- Task Protocol schema: `task-schema/1.0`
- Canonicalization: `rfc8785/1`
- TaskRevision digest profile: `clea-task-revision-jcs-sha256-v1`

Unknown, partial, ambiguous, unsupported, or legacy-unmapped selectors MUST fail closed. No fallback, alias, or implicit profile negotiation is permitted.

## 3. Normative candidate byte formula

All integers below are unsigned, big-endian binary integers. `LP64(x)` means an unsigned 64-bit big-endian byte length followed by exactly that many bytes.

The hash input is this exact concatenation, in this exact order:

1. Domain-separation bytes:
   `43 4c 45 41 2d 54 41 53 4b 2d 52 45 56 49 53 49 4f 4e 2d 44 49 47 45 53 54 00 76 31 00`
   (ASCII `CLEA-TASK-REVISION-DIGEST`, then NUL, ASCII `v1`, then NUL).
2. `LP64(ContractVersion UTF-8 bytes)`.
3. `LP64(TaskId UTF-8 bytes)`.
4. `U64BE(request_revision)`.
5. `LP64(JCS canonical payload bytes)`.

The candidate digest is:

```
task_digest = lowercase_hex(SHA-256(hash_input_bytes))
```

No JSON envelope serialization, delimiter, implicit terminator, platform-native integer representation, or additional field is included.

### 3.1 Field encoding rules

**ContractVersion**
- Use the complete persisted selector value, byte-for-byte.
- Encode as strict UTF-8 without a BOM.
- Do not trim, case-fold, normalize Unicode, or substitute aliases.
- The currently adopted candidate selector is ASCII, so its UTF-8 representation is its ASCII byte sequence.

**TaskId**
- Use the exact canonical string value exposed by the existing TaskId value object/factory.
- Encode as strict UTF-8 without a BOM.
- Do not independently trim, case-fold, normalize Unicode, or invent a second TaskId grammar in the digest adapter.
- If the existing TaskId contract cannot supply one stable canonical string representation, digest calculation is unsupported and MUST fail closed.

**request_revision**
- Use the exact positive integer stored for the requested revision.
- Candidate range: 1 through 2^63−1, matching SQLite's signed INTEGER range.
- Encode as exactly 8 bytes, unsigned big-endian. Because the accepted range is positive signed-63-bit, the high bit is zero.
- Do not encode as decimal text, JSON number text, varint, or platform-native integer bytes.

**Canonical payload**
- Input is the exact RFC 8785 JCS canonical JSON byte sequence for the payload, not a parsed object and not the PR01-D digest.
- Bytes are UTF-8, without BOM.
- The payload MUST already have passed the adopted JCS canonicalization and validation path. The digest adapter MUST NOT silently canonicalize a second, potentially different representation.
- If persisted `canonical_payload_json` is used as the source, its strict UTF-8 encoding MUST byte-for-byte equal the canonical payload bytes supplied to the digest calculation. A lossy decode/encode or altered TEXT round trip is an integrity failure.

### 3.2 Length and framing rules

- Each variable-length field is framed with an 8-byte unsigned big-endian byte count.
- Length counts bytes, never Unicode code points or UTF-16 code units.
- The field bytes immediately follow the length.
- No padding or terminator follows a field.
- A field whose byte length cannot be represented in unsigned 64-bit form is rejected before hashing.
- The implementation MUST reject truncation, overrun, invalid UTF-8, and arithmetic overflow; it MUST NOT hash a partial envelope.
- Empty byte strings are framed as an eight-byte zero length. Whether an empty value is semantically valid is controlled by the owning field contract, not by this framing primitive.

## 4. Reference pseudocode

```text
function task_revision_digest(contract_version, task_id, request_revision, jcs_payload_bytes):
    require exact_supported_contract_version(contract_version)
    require task_id_is_canonical_value_object_output(task_id)
    require 1 <= request_revision <= 2^63 - 1
    require jcs_payload_bytes_are_validated_rfc8785_output(jcs_payload_bytes)

    cv = strict_utf8_without_bom(contract_version)
    tid = strict_utf8_without_bom(task_id)

    input =
        DOMAIN_BYTES
        || U64BE(byte_length(cv))   || cv
        || U64BE(byte_length(tid))  || tid
        || U64BE(request_revision)
        || U64BE(byte_length(jcs_payload_bytes)) || jcs_payload_bytes

    return lowercase_hex(SHA256(input))
```

The function is pure. It performs no database writes, revision allocation, current-revision advancement, or duplicate resolution.

## 5. Golden vector (synthetic)

This vector is a candidate conformance fixture, not production data.

Inputs:

| Field | Value |
|---|---|
| ContractVersion | `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| TaskId | `task_demo_001` |
| request_revision | `1` |
| JCS payload text | `{"a":1,"b":"x"}` |
| JCS payload byte length | `15` |

The JCS payload bytes in hex are:

```
7b 22 61 22 3a 31 2c 22 62 22 3a 22 78 22 7d
```

Length prefixes:

| Field | Byte length | U64BE prefix |
|---|---:|---|
| ContractVersion | 58 | `00 00 00 00 00 00 00 3a` |
| TaskId | 13 | `00 00 00 00 00 00 00 0d` |
| request_revision | fixed integer 1 | `00 00 00 00 00 00 00 01` |
| JCS payload | 15 | `00 00 00 00 00 00 00 0f` |

Complete hash-input byte sequence (hex, line wrapping is presentation-only):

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

- Total hash-input length: **147 bytes**
- SHA-256 result:

```
5f5abe7cb2e219008a26dc5b1557693745d343b77ba3397db988c4f5efec6bc0
```

An independent implementation MUST reproduce both the 147-byte input and the exact 64-character lowercase digest. Comparing only the final digest is insufficient when diagnosing cross-language framing mismatches.

## 6. Required conformance tests after adoption

The implementation test suite MUST include:

1. Exact reproduction of the golden vector, including intermediate field bytes, length prefixes, total length, and digest.
2. One-field-at-a-time mutation tests: changing ContractVersion, TaskId, revision, or payload changes the digest.
3. Framing distinction tests: values containing NUL, delimiter-like bytes, non-ASCII UTF-8, and prefix-related strings cannot produce ambiguous concatenations.
4. Revision encoding tests for 1, 255, 256, and the maximum supported SQLite positive INTEGER.
5. Rejection tests for revision 0, negative revision, out-of-range revision, invalid UTF-8, BOM where forbidden, truncated frames, and unsupported ContractVersion.
6. Payload tests proving the hash uses exact JCS bytes and rejects a TEXT round trip that changes those bytes.
7. Cross-runtime parity tests using at least two independent implementations/languages before the profile is declared interoperable.
8. A regression test proving PR01-D remains exactly SHA-256(JCS payload bytes), with no TaskRevision envelope prefix or identity fields added to it.

## 7. Duplicate and integrity semantics

The envelope formula does not change the already-adopted duplicate rules:

- Same canonical payload under the same complete ContractVersion: idempotent duplicate; return the existing immutable revision; do not allocate a revision or advance `current_revision`.
- Changed canonical payload or a different approved complete ContractVersion: may produce a distinct revision according to the owning command contract.
- Same `task_digest` with contradictory canonical payload bytes, TaskId, revision, or ContractVersion facts: integrity contradiction; fail closed.
- A digest match is not permission to skip authoritative identity and payload consistency checks.

The existing `UNIQUE(task_id, task_digest)` and immutable TaskRevision row design remain unchanged by this proposal.

## 8. Explicit non-goals

This proposal does not:
- alter the TaskRevision table shape or add a digest-profile column;
- change the historical PR01-D payload digest;
- define Audit Event hash-chain bytes;
- define the exact-read Protocol (C-02);
- authorize DDL, migrations, runtime implementation, or production execution;
- introduce legacy table import, historical data conversion, or compatibility aliases;
- change WP02's accepted fresh-schema fingerprint.

## 9. Adoption checklist

Before marking DIG-04–DIG-06 closed, the controlling technical decision record must explicitly accept or reject:

- [ ] the domain bytes exactly as shown;
- [ ] field set and order;
- [ ] strict UTF-8/no-BOM rules and canonical TaskId source;
- [ ] U64BE length framing and U64BE revision encoding;
- [ ] canonical payload bytes as the direct payload input;
- [ ] SHA-256 and lowercase hexadecimal output;
- [ ] the golden vector and conformance requirements.

Until then, all details in §§3–6 are proposals only. No code, DDL, migration, or test expectation may treat this candidate as adopted.

## 10. Status

- DIG-04: OPEN pending adoption of field set/order and exact framing.
- DIG-05: OPEN pending adoption of encoding, domain separation, and exact hash input.
- DIG-06: OPEN pending adoption and independent reproduction of golden vectors.
- C-02 exact-read Protocol: OPEN and next in the WP01 closure sequence.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
