# WP01 PR01 — Digest Envelope Candidate v1 Independent Vector and Consistency Audit

- Status: **AUTHOR-SIDE VERIFICATION — CANDIDATE FORMULA NOT ADOPTED**
- Reviewed candidate: `WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-v1.md`
- Reviewed owner record: `WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`
- Related contracts: `M2.10.6-WP01-SHARED-CONTRACTS-AND-BASE-TYPES-DESIGN.md`, `WP01-PR01-C-STRICT-JSON-DTO-TASK-REQUEST-FACTORY-IMPLEMENTATION.md`, `M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md`, `WP01-PR01-C06-CURRENT-CONTRACT-ALIGNMENT-DELTA.md`
- Scope: independently recompute the candidate's synthetic vector and inspect cross-document compatibility. This is not technical-owner clause approval, project-owner adoption, or independent reviewer approval.
- No source code, DDL, migration, tests, or owner adoption record changed.

## 1. Audit result

The synthetic golden vector in Digest Envelope Candidate v1 is **arithmetically correct under the exact formula written in that candidate**.

An independent recomputation using a separate standard-library implementation of byte framing and SHA-256 produced:

- Domain bytes length: 29
- ContractVersion UTF-8 length: 58
- TaskId UTF-8 length: 13
- Revision field length: 8
- Canonical payload length: 15
- Total envelope length: 147 bytes
- SHA-256 lowercase hex:
  `5f5abe7cb2e219008a26dc5b1557693745d343b77ba3397db988c4f5efec6bc0`

This confirms the candidate's sample vector's arithmetic and hash output. It does **not** prove that the candidate formula is the correct owner-approved semantic contract. The owner adoption record explicitly leaves DIG-04, DIG-05 and DIG-06 OPEN and prohibits treating any exact prefix, framing, field order, or golden vector as adopted.

## 2. Reproduced vector details

Inputs:

| Field | Exact value |
|---|---|
| Domain | ASCII `CLEA-TASK-REVISION-DIGEST\0v1\0` |
| ContractVersion | `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` |
| TaskId | `task_demo_001` |
| request_revision | integer 1 |
| JCS payload | `{"a":1,"b":"x"}` |

Byte framing:

| Component | Bytes |
|---|---|
| Domain | `434c45412d5441534b2d5245564953494f4e2d44494745535400763100` |
| ContractVersion length | `000000000000003a` |
| ContractVersion | `7461736b2d736368656d612f312e302b726663383738352f312b636c65612d7461736b2d7265766973696f6e2d6a63732d7368613235362d7631` |
| TaskId length | `000000000000000d` |
| TaskId | `7461736b5f64656d6f5f303031` |
| Revision | `0000000000000001` |
| Payload length | `000000000000000f` |
| Payload | `7b2261223a312c2262223a2278227d` |

The concatenated input is 147 bytes. Its SHA-256 result exactly matches the candidate's stated result.

## 3. Cross-document consistency findings

### 3.1 ContractVersion

The candidate uses:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

This matches the three-component selector recorded in the project-owner adoption record and C-06 alignment delta. The complete selector must remain case-sensitive and map one-to-one to:
- Task Protocol schema `task-schema/1.0`;
- canonicalization profile/version `rfc8785/1`;
- TaskRevision digest profile/version `clea-task-revision-jcs-sha256-v1`.

No `canonical-json/1` alias may be introduced. The existing PR01-D digest remains SHA-256 over JCS payload bytes and is not this TaskRevision envelope.

### 3.2 TaskId source and byte representation

The digest candidate requires the exact canonical string emitted by the existing TaskId value object/factory and explicitly forbids the digest adapter from independently trimming, case-folding, or normalizing it.

The reviewed contracts establish:
- TaskId is an externally supplied identifier validated by Host; Host must not silently replace it.
- Task Protocol 1.0's existing character and length rules remain authoritative.
- The Task intake contract rejects non-ASCII identifiers.
- The TaskId type is distinct from RequestId and other identifier value objects.

Therefore, for an accepted TaskId, strict UTF-8 encoding is byte-preserving for its ASCII characters. However, the digest candidate should cite the exact authoritative TaskId grammar/validator contract and state that the digest input is the exact validated TaskId string, not a second canonicalization. Do not invent a new regex, prefix, or TaskId rewrite rule in this digest document.

### 3.3 Revision field

The candidate uses one fixed-width 8-byte unsigned big-endian integer and restricts values to 1 through 2^63−1. This is compatible with SQLite's positive signed INTEGER range. The formula must reject zero, negative values, booleans masquerading as integers in Python, and out-of-range values before hashing.

### 3.4 Payload field

The candidate correctly uses the exact RFC 8785/JCS canonical UTF-8 bytes, not parsed JSON, pretty-printed JSON, or the PR01-D digest string. F05 must prove that the exact bytes supplied are recoverable from SQLite TEXT by strict UTF-8 encoding of the exact adapter-returned text.

### 3.5 F02 duplicate semantics

Because the proposed envelope includes `request_revision`, its digest is revision-bound. It therefore cannot replace the F02 pre-allocation duplicate tuple lookup. This is consistent with the integrated F02/F05 candidate:
- first perform exact TaskId + complete ContractVersion + canonical payload byte matching under the existing `BEGIN IMMEDIATE` Write UoW;
- return the existing revision on one exact match;
- allocate a new revision only after a complete successful no-match scan;
- calculate the new revision-bound digest only after a new revision number is allocated.

The owner-adopted `UNIQUE(task_id, task_digest)` remains a separate integrity constraint and must not be dropped.

## 4. Remaining normative gaps before DIG-04–DIG-06 can close

| ID | Gap | Required resolution |
|---|---|---|
| DIG-AUDIT-01 | Candidate formula is not adopted | Project-owner adoption must explicitly accept/reject exact bytes and fields; no inference from arithmetic correctness |
| DIG-AUDIT-02 | TaskId grammar source is not directly linked in candidate | Cite exact TaskId validator/Protocol 1.0 contract; specify exact validated string is encoded unchanged |
| DIG-AUDIT-03 | TaskId value-object canonical string accessor is not named | M2.10.6/identifier owner must identify authoritative accessor/representation; no second normalization |
| DIG-AUDIT-04 | Domain prefix/profile version compatibility lifecycle | Define whether v2 requires a new digest profile and complete ContractVersion selector; no in-place reinterpretation |
| DIG-AUDIT-05 | TaskRevision digest output storage constraints | Confirm lowercase 64-character hex and exact parser/validator mapping in the owning digest contract |
| DIG-AUDIT-06 | Cross-runtime conformance | After adoption and implementation authorization, require at least two independent implementations to match the full 147-byte vector and digest |
| DIG-AUDIT-07 | Golden vector approval boundary | Mark the sample as illustrative until formula adoption; after adoption publish normative vectors with exact bytes and provenance |

No additional envelope field is inferred. No new TaskId grammar is proposed. No existing digest domain is reused.

## 5. Recommended C-01 closure sequence

1. Update the candidate to cite the exact TaskId Protocol/value-object source and state that the accepted TaskId string is encoded unchanged as strict UTF-8.
2. Confirm the exact TaskId accessor/representation with the owning identifier contract; if the contract does not provide a stable representation, leave digest support blocked rather than inventing one.
3. Present the complete candidate formula and vector for explicit project-owner adoption. This adoption must be recorded in the controlling adoption record or a linked, immutable decision record.
4. Only after adoption, promote the verified sample and additional mutation/boundary vectors to normative conformance fixtures.
5. Only after separate implementation authorization, implement cross-runtime parity tests and report actual results.
6. Reconcile C-03 schema and F02/F05 contracts against the adopted digest formula.

## 6. Explicit non-authorization and status

This audit verifies the arithmetic of one candidate vector only. It does not adopt the formula, close DIG-04–DIG-06, authorize a TaskRevision digest implementation, or approve DDL/migration changes.

- DIG-04: OPEN.
- DIG-05: OPEN.
- DIG-06: OPEN.
- F02/F05: OPEN pending their remaining technical approval and evidence.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
