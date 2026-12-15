# WP01 PR01 — TaskRevision Digest v2 Independent Arithmetic and Consistency Audit

- Status: AUTHOR-SIDE INDEPENDENT RECOMPUTATION; NOT A SUBSTITUTE FOR THE FORMALLY APPOINTED INDEPENDENT REVIEWER
- Branch: `design/clea-v1-b01-ddl`
- Candidate reviewed: `WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-v2.md`, blob `bfbd7c0d3f53f58a07b09daccffd6e02dd1830ba`
- Scope: arithmetic, byte framing, and cross-contract consistency for DIG-04–DIG-06.
- No runtime source, DDL, migration, or tests were changed or run.

## 1. Executive finding

The v2 byte-level formula is internally implementable and is consistent with the reviewed TaskId, ContractVersion, digest type, TaskRevision storage, and digest-domain separation constraints. However, its worked-vector SHA-256 result is WRONG and has 59 hexadecimal characters, not the required 64. This is a blocking defect in the candidate's conformance vector, not in the formula.

The exact 147-byte envelope recomputes to:

```
5f5abe7cb2e219008a26dc5b1557693745d343b77ba3397db988c4f5efec6bc0
```

## 2. Byte-level recomputation

Inputs:
- domain bytes: 29
- ContractVersion UTF-8: 58
- TaskId UTF-8: 13
- request_revision U64BE: 8
- payload UTF-8: 15
- three LP64 prefixes: 24

Total: 29 + 8 + 58 + 8 + 13 + 8 + 8 + 15 = 147 bytes.

The complete byte sequence is the sequence recorded in the normative contract's V1-001 vector. The U64BE encodings are:
- ContractVersion length 58: `000000000000003a`
- TaskId length 13: `000000000000000d`
- revision 1: `0000000000000001`
- payload length 15: `000000000000000f`

Independent digest computations:
- Python `hashlib.sha256` over the assembled 147-byte file: `5f5abe7cb2e219008a26dc5b1557693745d343b77ba3397db988c4f5efec6bc0`.
- OpenSSL `dgst -sha256` over the same byte file: identical 64-character result.

Candidate v2's printed value `5f5abe7cb2e219008a26dc5b1557693745d343b77ba3398c4f5efec6bc0` is 59 characters and does not equal the recomputed result.

## 3. Cross-contract consistency review

| Source | Verified point | Finding |
|---|---|---|
| M2.10.6 WP01 Shared Contracts, §4.1 | TaskId is an opaque typed value; ASCII and established Task Protocol grammar apply | Consistent |
| `host/clea_host/domain/identifiers.py` | TaskId regex is `[A-Za-z0-9._-]{8,128}`; ASCII and 1–128 byte base validation | Consistent; candidate's stricter 8–128 grammar is the actual TaskId rule |
| M2.10.6, §4.1 | HexDigest is 64 lowercase hex; TaskDigest wraps HexDigest | Consistent |
| M2.10.6, §7 | Canonical JSON uses RFC 8785/JCS; digest profiles must be versioned | Consistent |
| M2.9.2 physical schema | `task_revisions.task_digest TEXT NOT NULL CHECK(length(task_digest)=64)`; `schema_version TEXT NOT NULL`; `UNIQUE(task_id, task_digest)` | Consistent; schema does not itself enforce lowercase hex |
| M2.9.3, TaskRevision model and 2026-12-15 correction | `schema_version` is the composite selector; three-component selector is the current adopted candidate; byte framing remained open in the source | Normative contract resolves the previously open byte-level portion without changing the column |
| Owner adoption record | PR01-D payload digest remains separate; TaskRevision digest is distinct and version-bound; CAN-03 prohibits implicit aliasing | Consistent |
| F02 owner adoption | Duplicate identity uses TaskId + complete ContractVersion + exact canonical payload bytes; `UNIQUE(task_id, task_digest)` retained | Consistent; digest is not substituted for F02 predicate |

## 4. Defects and corrections

1. **Blocking vector defect:** v2 digest text is 59 hex characters and wrong. Corrected in the normative V1-001 vector.
2. **No formula defect found in this arithmetic review:** field order, LP64/U64BE framing, revision encoding, and domain bytes assemble to 147 bytes as claimed.
3. **Schema enforcement note:** SQLite's existing `length(task_digest)=64` check does not prove lowercase hexadecimal. The domain value-object/application contract must enforce lowercase hex; this audit does not propose a DDL change.
4. **Independent reviewer governance:** this recomputation is not the formally appointed independent review because the project adoption record requires a reviewer other than the author of the decision material. Reviewer appointment and signed disposition remain pending.
5. **F02/F05 are not closed here:** exact duplicate semantics remain separate; SQLite TEXT byte-round-trip still requires implementation evidence from a supported TaskRevision adapter.

## 5. Disposition

- Byte-level formula arithmetic: PASS.
- V2 printed worked-vector digest: FAIL; corrected.
- TaskId / HexDigest / TaskRevision selector consistency: PASS at document level.
- DDL/runtime behavior: NOT TESTED.
- Cross-language implementation parity: NOT TESTED; OpenSSL and Python library cross-check only.
- Formal independent review: PENDING.
- C-01 owner decision/specification: may be recorded CLOSED with this corrected normative contract.
- Overall WP01 E1: remains NOT PASSED.
- Implementation authorization: NOT GRANTED.
