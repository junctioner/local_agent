# WP01 PR01 — TR-DIGEST Byte-Exact Candidate v1

- Status: **DECISION-READY CANDIDATE — NOT AN OWNER-AUTHORED CONTRACT; NOT APPROVED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Intended decision holder: TR-DIGEST role (`bjw`, per project-owner role allocation)
- Project-owner adoption status: **NOT YET ADOPTED**
- Independent review: **NOT COMPLETED**
- Implementation: **NOT AUTHORIZED**

## 1. Purpose and authority boundary

This document supplies a complete candidate for the previously open DIG-04 through DIG-06 decisions. It is a design proposal prepared for the assigned decision holder; it is not represented as authored or approved by `bjw`. It does not amend the adopted project-owner decisions and does not close the digest gate.

The proposal is intentionally based on RFC 8785/JCS, already adopted as the Task Protocol payload canonicalization algorithm, and does not copy the separately governed Audit Event hash framing.

## 2. Candidate identifiers

| Concept | Candidate value |
|---|---|
| Task Protocol schema version | `task-schema/1.0` |
| Canonicalization profile | `rfc8785/1` |
| Persisted composite `TaskRevision.schema_version` | `task-schema/1.0+rfc8785/1` |
| TaskRevision digest profile | `clea-task-revision-jcs-sha256-v1` |
| Hash algorithm | SHA-256 |
| Envelope serialization | RFC 8785/JCS |
| Envelope encoding | UTF-8, no BOM |

The composite version value above is a proposed new explicit mapping. It does not claim that the illustrative `canonical-json/1` token is an alias for `rfc8785/1`.

## 3. Candidate envelope

The logical envelope is exactly one JSON object with exactly these four members:

```json
{
  "canonicalization_version": "rfc8785/1",
  "digest_profile": "clea-task-revision-jcs-sha256-v1",
  "payload": {},
  "task_schema_version": "task-schema/1.0"
}
```

The `payload` member is the JSON value represented by the persisted `canonical_payload_json`. It is not a quoted JSON string and is not a precomputed digest.

No other members are permitted. In particular, this candidate does not include `task_id`, `request_revision`, timestamps, source_type, database metadata, policy data, Evidence, Result, or Audit Event data. The digest is a content-and-contract digest, not a database-row identity digest. The immutable revision identity remains the composite key `(task_id, request_revision)`.

## 4. Exact byte construction

Given a candidate TaskRevision:

1. Read the stored `canonical_payload_json` as UTF-8 text.
2. Parse it as JSON using the Task Protocol's strict input rules. Reject duplicate object member names, invalid UTF-8, non-JSON values, NaN/Infinity, and values outside the applicable Task Protocol limits.
3. Canonicalize the parsed payload value using RFC 8785/JCS with profile `rfc8785/1`.
4. Require the resulting canonical payload bytes to equal the UTF-8 bytes of the stored `canonical_payload_json` exactly. If not equal, reject the revision as non-canonical; do not silently repair persisted content.
5. Construct the four-member logical envelope from the exact constant/version values above and the parsed payload value.
6. Serialize that envelope using RFC 8785/JCS. RFC 8785 determines the member ordering and JSON string/number representation; implementations must not hand-sort or use ordinary `json.dumps(sort_keys=True)` as a substitute.
7. Encode the resulting JCS string as UTF-8 without BOM. These bytes are the complete hash input. No newline, NUL terminator, prefix, suffix, delimiter, length prefix, or additional framing bytes are added.
8. Compute SHA-256 over those exact bytes.
9. Represent the digest as exactly 64 lowercase ASCII hexadecimal characters. Persist that representation in `task_digest`.

In compact form, the candidate rule is:

```text
payload_value = strict_json_parse(canonical_payload_json)
assert JCS(payload_value).utf8 == UTF8(canonical_payload_json)

envelope = {
  "canonicalization_version": "rfc8785/1",
  "digest_profile": "clea-task-revision-jcs-sha256-v1",
  "payload": payload_value,
  "task_schema_version": "task-schema/1.0"
}

hash_input = UTF8(JCS(envelope))
task_digest = lowercase_hex(SHA256(hash_input))
```

The object above is a logical JSON value. The exact hash input is the UTF-8 byte sequence of its RFC 8785/JCS serialization, not the pretty-printed code block.

## 5. Version and compatibility rules

1. The profile identifier `clea-task-revision-jcs-sha256-v1` identifies this complete envelope construction, not merely the SHA-256 primitive.
2. The canonicalization profile `rfc8785/1` is explicit in the envelope and is also represented in the proposed composite `schema_version`.
3. A future Task Protocol schema version, canonicalization profile, or envelope rule change must use an explicitly versioned contract. It must not silently change the meaning of this profile.
4. Unknown or unsupported digest profile, task schema version, or canonicalization version must fail closed; implementations must not fall back to the current Host default.
5. The old PR01-D digest remains SHA-256 over the JCS canonical payload bytes alone, under its original meaning. It is not reinterpreted as this TaskRevision envelope digest.
6. Historical records lacking sufficient version metadata must not be assigned this profile by inference. They remain legacy/unclassified until an independently approved historical verification rule identifies their actual format.
7. No automatic rewrite of historical digest values is permitted.

## 6. Domain separation

The literal `digest_profile` member is included inside the canonicalized envelope and therefore participates in the hash input. This is the proposed TaskRevision-domain discriminator.

No separate binary domain-separator prefix is used by this candidate. This is a deliberate candidate choice, not an inference from the Audit Event profile. TaskRevision, Policy, Evidence, Result and Audit Event digests remain separate domains and must not reuse this envelope profile.

## 7. Required decision checklist

| ID | Candidate disposition | Decision still required |
|---|---|---|
| DIG-04 | Four-member envelope; exact member set as §3; JCS-defined canonical member order | Owner must approve or revise exact fields and exclusion of revision identity/metadata |
| DIG-05 | RFC 8785/JCS envelope serialization; UTF-8 no BOM; no extra framing; SHA-256 over complete serialized bytes | Owner must approve every byte-construction rule in §4 and the no-prefix/no-suffix choice |
| DIG-06 | `clea-task-revision-jcs-sha256-v1`; composite schema value `task-schema/1.0+rfc8785/1` | Owner must approve both identifiers and their compatibility semantics |

The assigned decision holder must record an explicit disposition for each item against this document's exact commit. A general approval of the design direction is not sufficient.

## 8. Required validation after approval

Only after the exact candidate revision is approved and independently reviewed may a separate implementation package create normative golden vectors. That package must include:

- the exact canonical payload input;
- the exact serialized envelope text;
- the envelope UTF-8 bytes in hexadecimal;
- the resulting SHA-256 digest;
- independent Python and JavaScript/Node agreement;
- rejection vectors for unsupported versions, non-canonical stored payload, duplicate keys and malformed UTF-8;
- regression proof that the PR01-D payload digest retains its original behavior.

No golden vector is asserted or generated by this candidate document.

## 9. Open questions and risks for the decision holder

1. **Revision identity exclusion:** this proposal deliberately keeps `task_id` and `request_revision` out of the digest so the digest remains a content-and-contract digest. Confirm that the M2.9.2 uniqueness rule `UNIQUE(task_id, task_digest)` and idempotency semantics are intended to remain content-based.
2. **Composite version grammar:** confirm that `task-schema/1.0+rfc8785/1` conforms to the authoritative ContractVersion grammar or provide the approved grammar.
3. **Payload parsing equivalence:** confirm that every supported runtime can implement the same strict JSON parse and RFC 8785/JCS serialization behavior without numeric or Unicode divergence.
4. **Storage representation:** confirm whether `canonical_payload_json` stores the exact JCS serialization bytes as UTF-8 text and whether SQLite text round-tripping preserves the required bytes.

These questions are deliberately surfaced rather than silently assumed.

## 10. Non-authorization

This is a candidate specification only. It does not close DIG-04, DIG-05 or DIG-06; does not authorize golden-vector generation, runtime code changes, schema or migration changes, API/Port/Repository/UoW changes, CI acceptance, Executor activation, production credential issuance, real process execution, PR merge, or changing PR #102 from Draft.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
