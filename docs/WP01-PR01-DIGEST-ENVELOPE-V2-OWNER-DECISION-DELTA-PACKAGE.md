# WP01 PR01 — Digest Envelope v2 Owner Decision Delta Package

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **DECISION PACKAGE — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Candidate under review: `WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-v2.md`
- Controlling authority: `WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`
- Scope: DIG-04, DIG-05, DIG-06 only.

## 1. Purpose and decision boundary

This package maps every material normative choice in Digest Envelope Candidate v2 to the existing project-owner adoption record. It makes the remaining choices explicit and decision-ready.

It does not adopt the candidate, amend the controlling adoption record, represent a technical-role approval by `bjw`, appoint an independent reviewer, or authorize implementation, DDL, migration, or tests.

The v2 candidate is a complete byte-level proposal. Completeness of a proposal is not adoption of its contents.

## 2. Existing adopted constraints (not reopened here)

The following remain controlling:

1. PR01-D payload digest remains SHA-256 over the RFC 8785/JCS canonical payload bytes, identified exactly as `rfc8785/1`.
2. `canonical-json/1` is not an alias for `rfc8785/1`.
3. TaskRevision digest is a distinct, version-bound digest.
4. TaskRevision digest must bind Task Protocol schema version and canonicalization profile/version.
5. The persisted selector remains the existing `schema_version` field; this package proposes no additional profile column.
6. The proposed complete ContractVersion is `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`, subject to the existing technical-role approval and review gates.
7. Unknown, partial, ambiguous, unsupported, and legacy-unmapped selectors fail closed.
8. Historical PR01-D values retain their original meaning and are not silently rewritten or reinterpreted.
9. F02 duplicate identity remains TaskId + complete ContractVersion + exact canonical payload bytes. `UNIQUE(task_id, task_digest)` remains in force.
10. No formula may be inferred from another digest domain, including Audit Event hashing.

These constraints are not optional alternatives in the DIG-04–DIG-06 decision.

## 3. Clause-by-clause candidate mapping

| Candidate v2 choice | Existing adoption record | Delta / decision |
|---|---|---|
| Separate TaskRevision digest from PR01-D | DIG-01, DIG-02 adopted | Consistent; no new decision required |
| Bind schema + canonicalization profile/version | DIG-03 adopted | Consistent; no new decision required |
| Three-part complete ContractVersion | C05-F01 adopted as recommended mapping; technical clause approval pending | Retain exact candidate value; do not claim technical-role approval |
| Exact field set and order: domain, ContractVersion, TaskId, revision, JCS bytes | DIG-04 explicitly open | Requires explicit adoption or replacement |
| Domain bytes `CLEA-TASK-REVISION-DIGEST\0v1\0` (29 octets) | DIG-05 explicitly open | Requires explicit adoption or replacement |
| Strict UTF-8 without BOM for ContractVersion and TaskId | DIG-05 explicitly open | Requires explicit adoption or replacement |
| TaskId source is validated `TaskId.value`, unchanged | Existing identity contract is cited by candidate; DIG-04/05 remain open | Candidate is internally consistent; explicitly accept as envelope input rule |
| Variable-length fields use U64BE(byte_length) followed by bytes | DIG-05 explicitly open | Requires explicit adoption or replacement |
| request_revision is positive exact integer, 1..2^63-1, encoded as U64BE | DIG-04/05 explicitly open | Requires explicit adoption or replacement |
| JCS payload included as exact canonical UTF-8 bytes, not reserialized | Consistent with adopted JCS and byte-preservation principles; exact envelope inclusion remains open | Explicitly accept as envelope input rule |
| SHA-256 over exact concatenated envelope | DIG-05 explicitly open | Requires explicit adoption or replacement |
| Output is lowercase 64-character hexadecimal | Existing HexDigest contract cited by candidate; DIG-05 remains open as persisted digest encoding | Explicitly accept or identify contrary controlling type |
| Only exact complete ContractVersion mapping is accepted | C05-F01 adopted as recommended behavior | Consistent; technical-role approval remains pending |
| Worked vector: 147-byte input and stated SHA-256 | DIG-04–DIG-06 expressly say no golden vector is approved | Candidate vector becomes normative only after formula adoption and independent reproduction |
| PR01-D historical payload digest remains unchanged | DIG-01 and DIG-07 preservation principle adopted | Consistent; historical verification procedure remains open |

No inconsistency with the adopted principles was identified in this mapping. The open items are unadopted normative details, not permission to infer approval from consistency.

## 4. Exact decision requested

The project owner / authorized technical decision holder must decide whether to adopt the following indivisible v1 byte contract as written in Candidate v2:

### DIG-04 — Envelope identity and field order

Adopt exactly this ordered field sequence:

1. 29-octet domain-separation constant;
2. complete ContractVersion as LP64(strict UTF-8, no BOM);
3. validated TaskId.value as LP64(strict UTF-8, no BOM);
4. positive request_revision as exactly 8-byte unsigned big-endian;
5. exact JCS canonical payload bytes as LP64.

Here LP64(x) means U64BE(byte_length(x)) concatenated with x. Length is measured in octets. No other field, null, terminator, padding, timestamp, source type, event identifier, or PR01-D digest is included.

**Decision:** OPEN — no adoption recorded.

### DIG-05 — Exact serialization and hash input

Adopt exactly:
- domain bytes, hex:
  `434c45412d5441534b2d5245564953494f4e2d44494745535400763100`;
- strict UTF-8 without BOM for the two string fields;
- U64BE 8-octet byte-length prefixes for variable-length fields;
- U64BE 8-octet encoding for request_revision;
- exact canonical JCS payload bytes, without parse/reserialize or normalization;
- SHA-256 over the complete concatenated envelope;
- lowercase 64-character hexadecimal persisted representation.

Reject invalid field representations, unsupported selectors, invalid lengths, and out-of-range revisions before hashing. Never hash truncated or lossy input.

**Decision:** OPEN — no adoption recorded.

### DIG-06 — Profile and compatibility

Adopt:
- digest profile identifier `clea-task-revision-jcs-sha256-v1`;
- exact complete ContractVersion `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`;
- strict case-sensitive one-to-one registry mapping to Task Protocol schema `task-schema/1.0`, canonicalization `rfc8785/1`, and this TaskRevision digest profile;
- no alias, partial selector, case folding, fallback, or inferred legacy mapping;
- any future formula change requires a new digest profile and a new complete ContractVersion;
- historical PR01-D payload digest remains SHA-256(JCS bytes) under `rfc8785/1`, with no TaskRevision envelope.

**Decision:** OPEN — the profile name/value is consistent with the project-owner recommended mapping, but the complete byte-level compatibility contract has not been adopted.

## 5. Golden vector disposition

Candidate v2 supplies this synthetic vector:

- ContractVersion: `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`
- TaskId: `task_demo_001`
- request_revision: `1`
- JCS payload: `{"a":1,"b":"x"}`
- complete envelope length: 147 bytes
- proposed SHA-256:
  `5f5abe7cb2e219008a26dc5b1557693745d343b77ba3398c4f5efec6bc0`

Disposition:
- The vector is internally specified by the candidate.
- It is not yet a normative golden vector because DIG-04–DIG-06 remain open.
- After adoption, require independent reproduction of every envelope byte and the final digest; a digest-only match is insufficient.
- No conformance tests are claimed or authorized by this package.

## 6. Decision recording template

The authorized decision record should record one of the following, against exact candidate blob SHA `bfbd7c0d3f53f58a07b09daccffd6e02dd1830ba`:

- **ADOPT AS WRITTEN** — all clauses in §4 accepted without modification;
- **REJECT** — candidate not accepted, with reasons and replacement direction;
- **ADOPT WITH REVISIONS** — enumerate exact clause-level changes, issue a new candidate revision, and repeat the consistency audit before adoption.

A partial acceptance must list each accepted and rejected clause explicitly. Silence, consistency, author-side analysis, or a successful arithmetic check is not adoption.

## 7. Exit criteria and downstream sequence

C-01 / DIG-04–DIG-06 may close only when:
1. the exact byte-level contract is adopted by the authorized decision holder;
2. the controlling adoption record is amended with attribution and exact candidate/document revision;
3. the golden vector is independently reproduced against the adopted formula;
4. the independent-review gate is completed against the exact immutable revisions.

After C-01 closes, continue C-02: define the exact TaskRevision read Protocol, immutable return record, same-snapshot enlistment, binding-read-set boundary, and outcome mapping to existing authoritative taxonomy. C-03 schema alignment follows the approved C-01 and C-02 contracts.

## 8. Current safety and gate status

- DIG-01 through DIG-03: adopted principles remain in force.
- DIG-04: OPEN.
- DIG-05: OPEN.
- DIG-06: OPEN.
- DIG-07: preservation principle adopted; historical procedure open.
- C-01: decision package prepared; adoption pending.
- C-02: OPEN.
- C-03: OPEN.
- Independent reviewer: NOT APPOINTED.
- TaskRevision implementation: NOT AUTHORIZED.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

No source code, DDL, migration, runtime adapter, tests, or production settings were changed.
