# PR01-F.7.3 — Deterministic Contract and Traceability Closure

- Workstream: WP01 / PR01-F
- Status: DOCUMENTATION-ONLY REMEDIATION — READY FOR FOCUSED ACCEPTANCE AUDIT
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: `docs/PR01-F-7-1-CHECKER-DESIGN-GAP-REMEDIATION.md`
- Audit requiring this addendum: `docs/PR01-F-7-2-FOCUSED-ACCEPTANCE-AUDIT-OF-F7-1.md`
- Change class: deterministic contract and traceability addendum
- Execution state: SPECIFIED ONLY; no implementation or test execution

## 1. Decision, scope and authority

This addendum addresses F72-01 through F72-05. It supplements, and does not amend, F2, F3, F5, F5.1, F6, F7, F8, AUTH-31.5 or the populated v1 index. If this addendum exposes a conflict between a normative source and a populated artifact, the conflict is reported; this document does not silently amend the normative source or the artifact.

The future checker remains a documentation-consistency checker operating on a complete, immutable local snapshot. It is read-only, fail-closed, has no outbound network, no production or database access, and no Executor access. This addendum authorizes no implementation, generated-fixture materialization, test execution, CI/workflow change, runtime change, source/index/schema mutation, Evidence admission, association widening, identifier allocation, gate promotion, PR merge or Draft-state change.

Normative authority remains:
- F2 for the v1 index contract and FDR-001..FDR-023 definitions and severities;
- F5 for C01-C10, finding semantics, TV-001..TV-051 and aggregation inputs;
- F5.1 for accepted aggregation, dependency blocking and coverage semantics;
- F6 for supplemental vectors and their subcases;
- AUTH-30.2/.3/.4/.5/.6/.7/.8 and AUTH-31.5 for domain decisions;
- the exact source pins listed in F7.1/F7.2. A changed pin is source drift, never an automatic re-pin.

## 2. F72-01 — Exact v1 index contract and observed artifact reconciliation

### 2.1 Normative v1 object contract from F2 §3

The F2 v1 schema identifier is `pr01f.traceability-index`; schema version is the JSON integer `1`. All object properties are exact. Duplicate keys, unknown properties, wrong types, missing required properties and malformed full hashes are rejected. No coercion, case folding, Unicode normalization or implicit defaults are allowed.

| JSON path | Type | Required | Nullable | Exact rule |
|---|---|---:|---:|---|
| `$` | object | yes | no | Exactly the four top-level properties below; no additional properties |
| `$.schema` | string | yes | no | Exact literal `pr01f.traceability-index` |
| `$.schema_version` | integer | yes | no | Exact integer `1`; booleans and floating-point values are not integers for this contract |
| `$.source_baseline` | object | yes | no | Exactly `branch` and `reviewed_head`; no additional properties |
| `$.source_baseline.branch` | string | yes | no | Non-empty exact repository branch name; no trimming or normalization |
| `$.source_baseline.reviewed_head` | string | yes | no | Exactly 40 lowercase hexadecimal characters identifying a full commit SHA |
| `$.records` | array | yes | no | Array of record objects; empty is syntactically permitted, but cannot satisfy required coverage |
| `$.records[i]` | object | yes | no | Exactly the 15 record properties below; no additional properties |

Every record has all 15 properties; nullable means the property must still be present and its value may be JSON null.

| Record property | Type | Required | Nullable | Exact rule |
|---|---|---:|---:|---|
| `trace_id` | string | yes | no | Stable unique identifier with `TR-` prefix; never reused |
| `evidence_type` | string enum | yes | no | One of the eight exact EvidenceTypes or `cross-cutting` |
| `source_type` | string enum | yes | no | One of the seven exact source labels or `not-applicable` |
| `relationship_kind` | string enum | yes | no | `source`, `producer`, `authority`, `association`, `read-side`, `digest`, `predicate`, `fixture`, `ci-rule`, `gate` |
| `disposition` | string enum | yes | no | `ADMITTED`, `REJECTED`, `BLOCKED`, `NOT_READY`, `UNVERIFIED`, `NOT_APPLICABLE` |
| `source_artifact` | string | yes | no | Exact repository-relative path |
| `source_revision` | string | yes | no | Exactly 40 lowercase hexadecimal characters; Git blob SHA |
| `source_anchor` | string | yes | no | Exact heading or stable table-row reference |
| `target_artifact` | string or null | yes | yes | Repository-relative path or explicit null |
| `target_anchor` | string or null | yes | yes | Exact target heading/row or explicit null |
| `evidence_basis` | string enum | yes | no | `contract`, `implementation-proof`, `fixture-spec`, `test-result`, `owner-attestation` |
| `owner_role` | string or null | yes | yes | Functional role only; never fabricate a named person |
| `blocker_id` | string or null | yes | yes | Existing canonical blocker ID only; provisional labels are not promoted |
| `last_reviewed_revision` | string | yes | no | Exactly 40 lowercase hexadecimal characters; full commit SHA |
| `notes` | string | yes | no | Short factual explanation; no new normative decision |

The record enums above are constrained by F2's vocabulary and authoritative source artifacts. The exact set of eight EvidenceTypes and seven source labels is sourced from the pinned AUTH-30.2 matrix, not duplicated as a separately maintained allowlist. `cross-cutting` and `not-applicable` are vocabulary values, not extra matrix rows/columns.

### 2.2 Ordering and structural validation

1. Decode strict UTF-8; reject BOM unless F2 is revised to permit it.
2. Parse one JSON value and reject trailing non-whitespace bytes.
3. Detect duplicate object keys at every nesting level before ordinary object materialization.
4. Require exact top-level and nested property sets.
5. Require all fields listed above, including nullable fields; null is not equivalent to missing.
6. Reject booleans where integers are required, numeric coercion, unknown enum values and malformed paths/hashes.
7. Require unique `trace_id` values.
8. Require `records` to be in strictly ascending lexicographic order by exact UTF-8 bytes of `trace_id`; duplicate IDs are rejected separately.
9. Preserve array order where F2 defines the array as semantically ordered. Never rewrite the source JSON.
10. Referential resolution and source-pin checks occur only after C01-C03 succeed.

### 2.3 Important reconciliation result: current populated v1 file is not schema-conforming

The exact pinned file `docs/pr01f-traceability-index.v1.json` (blob SHA `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb`) was parsed during this remediation. Its actual `source_baseline` contains four properties:
- `branch` — string;
- `reviewed_head` — string;
- `source_artifacts` — array of objects containing `path` and `blob_sha`;
- `expanded_sources` — array of objects containing `path` and `blob_sha`.

F2 §3.1–3.3 defines only `branch` and `reviewed_head` under `source_baseline`; F2 requires unknown v1 fields to be rejected. The two additional arrays are therefore not authorized by the normative v1 contract. The index also has nullable record properties whose actual values vary record-by-record; they remain required properties and must be checked against the nullable contract above.

**Disposition:** do not silently expand the v1 schema to bless `source_artifacts` or `expanded_sources`; do not delete or rewrite those fields in this documentation-only work. Under the F2 v1 contract, the currently pinned populated index must produce a C02 structural schema ERROR for the two unknown nested properties. A future correction requires an explicitly approved F2 schema revision and a separately reviewed index migration/revision. Until then, downstream semantic positives that depend on this invalid index are blocked. This is an explicit drift finding, not an acceptance of the extra properties.

### 2.4 Required negative schema vectors

In addition to TV-003..008, the future test specification must include:
- absent `schema`, `schema_version`, `source_baseline` or `records`;
- an extra top-level property;
- absent `branch` or `reviewed_head`;
- an extra `source_baseline` property, including each of `source_artifacts` and `expanded_sources`;
- non-string or empty `branch`;
- abbreviated, uppercase, non-hex or non-string `reviewed_head`;
- absent nullable record property versus present null;
- null supplied to a non-nullable record property;
- extra record property;
- boolean supplied for `schema_version`;
- duplicate keys in `source_baseline` and in a record.

Each is C02 ERROR / FAIL, except duplicate-key syntax which is C01 ERROR / FAIL. No such condition is FDR-015.

## 3. F72-02 — Byte-exact finding identity encoding

### 3.1 Versioned primitive

Use the following single binary tuple primitive, designated `PR01F-TUPLE-v1`. All lengths count UTF-8 **bytes**, not Unicode code points or characters. All integers are unsigned 32-bit big-endian. No normalization is performed.

The encoded tuple is:

```
ASCII(domain) || 0x00 ||
component_1 || component_2 || ... || component_n
```

Each component is exactly one of:

- Present string: `tag:u8 || 0x01 || length:u32be || UTF8(value)`
- Absent value: `tag:u8 || 0x00`

Tags are unique within a tuple and their order is fixed by the tuple definition. Empty string is a present string with length zero (`tag 01 00000000`); it is not absent. JSON null/absent is encoded only as the absent form. No sentinel text is used, so literal user text such as `NO_TRACE_ID` cannot collide with absence. Lengths above `0xffffffff` are invalid; truncation and alternate integer widths are forbidden.

### 3.2 Finding identity tuple

Domain: ASCII `PR01F-FINDING-ID-v1`.

Components in exact order:
1. tag `0x01`: required `rule_id` string;
2. tag `0x02`: `trace_id` string or absent;
3. tag `0x03`: required repository-relative `artifact_path` string;
4. tag `0x04`: exact `artifact_anchor` string or absent.

This is a lossless typed decomposition of F5's identity basis `rule_id + trace_id + artifact anchor`: the artifact anchor is represented as the exact pair (repository-relative artifact path, anchor within that artifact). No timestamp, counter, random value, environment path or message text enters identity.

The digest is SHA-256 over the complete encoded byte sequence. Display form is `FND-` followed by exactly 64 lowercase hexadecimal digest characters. The machine report retains the four original identity components (including explicit null for absent components), so the digest can be independently recomputed. If two logically distinct findings would share the tuple, the rule specification must define a stable anchor discriminator; never append a runtime counter.

### 3.3 Independent byte examples

Example A (record finding):
- domain: `PR01F-FINDING-ID-v1`;
- components: `FDR-001`, `TR-EXAMPLE-001`, `docs/example.md`, `§1 Example`;
- encoded bytes, hexadecimal:

```
50523031462d46494e44494e472d49442d763100
0101000000074644522d303031
02010000000e54522d4558414d504c452d303031
03010000000f646f63732f6578616d706c652e6d64
04010000000bc2a731204578616d706c65
```

Expected ID: `FND-72d0c847a643631bedf871f3ec6f0df3d651dc1e9de9183061d9ac940fb18e1e`.

Example B (no trace and no resolved anchor):
- domain: `PR01F-FINDING-ID-v1`;
- components: `FDR-015`, absent, `docs/source.md`, absent;
- encoded bytes, hexadecimal:

```
50523031462d46494e44494e472d49442d763100
0101000000074644522d303135
0200
03010000000e646f63732f736f757263652e6d64
0400
```

Expected ID: `FND-99f81d8730326c2b9c134e40bca18270544f97bca435640940647a6fb2b03885`.

Hex line breaks above are presentation-only; concatenation is the exact byte stream. The examples fix the domain separator, tags, absent encoding, UTF-8 byte lengths and output formatting.

## 4. F72-03 — Complete deterministic machine-report contract

### 4.1 Report schema v1

The deterministic report is one JSON object with exactly these required properties; no additional properties are allowed in report schema version 1. Report schema is separate from the normative traceability-index schema.

| Property | Type | Required | Nullable | Meaning |
|---|---|---:|---:|---|
| `report_schema` | string | yes | no | Exact `pr01f.checker-report` |
| `report_schema_version` | integer | yes | no | Exact integer `1` |
| `result` | enum | yes | no | `PASS`, `FAIL`, `REVIEW_REQUIRED` |
| `snapshot_commit` | string | yes | no | Full 40-character lowercase commit SHA selected by caller |
| `index_path` | string | yes | no | Exact repository-relative index path |
| `index_blob_sha` | string or null | yes | yes | Full blob SHA if read; null only if no complete index bytes were obtained |
| `runtime_conformance` | enum | yes | no | Always `NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER` |
| `pr01e_exit` | enum | yes | no | Always `NOT_PASSED` for this checker report |
| `findings` | array | yes | no | Normalized findings, possibly empty |
| `coverage` | array | yes | no | Six coverage dimension records |
| `inventory` | array | yes | no | Required input artifact inventory |
| `rule_summaries` | array | yes | no | One summary per FDR-001..FDR-023 |
| `diagnostics` | array | yes | no | Deterministic parser/snapshot diagnostics not represented as FDR findings |
| `blocked_claims` | array | yes | no | Claims blocked by unresolved prerequisites/findings |

No timestamp, duration, host name, absolute path, process ID, random ID, network metadata or nondeterministic environment field is permitted in the canonical report object. Operational logs, if ever needed, are out-of-band and are not part of canonical bytes.

### 4.2 Nested object schemas

**Finding object** — exact required fields:
- `finding_id:string`;
- `identity:{rule_id:string,trace_id:string|null,artifact_path:string,artifact_anchor:string|null}`;
- `rule_id:string` (same value as identity.rule_id);
- `severity:ERROR|REVIEW|INFO`;
- `artifact:string`;
- `revision:string|null` (full blob SHA when inspected, null only when no blob was obtained);
- `anchor:string|null`;
- `trace_id:string|null`;
- `expected:string|null`;
- `observed:string|null`;
- `disposition:FAIL|REVIEW_REQUIRED|INFO`;
- `message:string`;
- `blocked_claim_ids:string[]`.

The duplicated `rule_id`, `artifact`, `anchor` and `trace_id` fields are consistency mirrors of the identity object; they must match it exactly. `expected` and `observed` are stable strings or null, never arbitrary runtime object serialization.

**Coverage object** — exact required fields:
- `dimension:string`;
- `covered:integer|null`;
- `required:integer|null`;
- `missing:integer|null`;
- `complete:boolean`;
- `state:COMPLETE|GAP|UNKNOWN`;
- `source_artifact:string|null`;
- `source_revision:string|null`.

If the denominator is unknown or source input is unavailable, numeric counts are null and state is UNKNOWN; do not substitute zero.

**Inventory object** — exact required fields:
- `artifact:string`;
- `expected_revision:string|null`;
- `observed_revision:string|null`;
- `retrieval_state:COMPLETE|MISSING|UNAVAILABLE|PARTIAL|PIN_MISMATCH|NOT_ATTEMPTED`;
- `byte_count:integer|null`;
- `dependent_claim_ids:string[]`.

**Rule summary object** — exact required fields:
- `rule_id:string`;
- `severity:ERROR|REVIEW|INFO`;
- `finding_count:integer`;
- `vector_ids:string[]`;
- `coverage_state:COMPLETE|GAP|UNKNOWN`.

**Diagnostic object** — exact required fields:
- `diagnostic_id:string`;
- `phase:C01|C02|C03|C04|C05|C06|C07|C08|C09|C10`;
- `artifact:string|null`;
- `location:string|null`;
- `code:string`;
- `message:string`;
- `blocks_claim_ids:string[]`.

**Blocked-claim object** — exact required fields:
- `claim_id:string`;
- `reason_ids:string[]`;
- `state:BLOCKED|UNRESOLVED`.

All nested objects reject unknown properties. All listed fields are required. A nullable field is present with JSON null, never omitted. Arrays contain only the declared object/string type. Booleans are not integers.

### 4.3 Canonical array ordering

RFC 8785 JCS is the JSON serialization layer only. JCS sorts object member names; it does **not** sort arrays. Before JCS serialization, each array below must be sorted using the specified key. All string comparisons use unsigned lexicographic UTF-8 byte order, with no locale collation, case folding or Unicode normalization. Tuples compare component-by-component. For nullable sort components, concrete strings sort before null; null sorts last. Duplicate logical entries are not silently deduplicated: they produce a deterministic duplicate diagnostic and prevent PASS.

| Array path | Exact ordering key |
|---|---|
| `findings` | severity rank ERROR=0, REVIEW=1, INFO=2; `rule_id`; `artifact`; `trace_id` (concrete before null); `anchor` (concrete before null); `finding_id` |
| `coverage` | fixed dimension rank: source_pairs, associations, fixture_families, blockers_gates, rule_vector_traceability, pinned_sources_anchors |
| `inventory` | `artifact`; `expected_revision` (concrete before null); `observed_revision` (concrete before null) |
| `rule_summaries` | `rule_id` ordinal ascending (FDR-001 through FDR-023) |
| `diagnostics` | phase rank C01..C10; `artifact` (concrete before null); `location` (concrete before null); `code`; `diagnostic_id` |
| `blocked_claims` | `claim_id` |
| finding.identity | object; JCS member ordering applies, no array |
| finding.blocked_claim_ids | unique strings, UTF-8 byte ascending |
| rule_summaries.vector_ids | unique IDs, UTF-8 byte ascending |
| diagnostic.blocks_claim_ids | unique strings, UTF-8 byte ascending |
| blocked_claims.reason_ids | unique strings, UTF-8 byte ascending |

The six coverage dimensions are exactly:
1. `source_pairs`: denominator 56, from complete pinned AUTH-30.2;
2. `associations`: denominator is the complete set of association rows/relationships reconstructed from pinned AUTH-30.3; unknown if unavailable or incomplete;
3. `fixture_families`: denominator eight EvidenceType families, from AUTH-30.7;
4. `blockers_gates`: denominator GE-01..GE-10;
5. `rule_vector_traceability`: denominator FDR-001..FDR-023 and the individually declared TV/F6 vector identifiers;
6. `pinned_sources_anchors`: denominator all required source artifact/anchor references in the accepted index and source inventory.

No single aggregate percentage may hide a missing dimension. Coverage gaps retain F2 severity semantics: FDR-022 is INFO when inputs are complete; unavailable/partial/unknown denominators remain REVIEW_REQUIRED under F5.1, not INFO.

### 4.4 Duplicate handling and JCS serialization

Before serialization:
- duplicate finding identity, duplicate inventory artifact/revision tuple, duplicate coverage dimension, duplicate rule summary, duplicate diagnostic identity, duplicate claim ID or duplicate string within a set-like nested array is a deterministic ERROR;
- records whose distinct source anchors intentionally map to separate findings must have distinct exact anchor identity;
- internal completion order must never affect array order;
- all strings are emitted as Unicode scalar sequences encoded in UTF-8 by JCS; invalid Unicode input is rejected;
- no BOM, no insignificant whitespace, no trailing newline, and no non-finite numbers;
- integers are within the safe interoperable JSON integer range;
- null is emitted as JSON null; no missing-field omission is allowed.

Canonical bytes are UTF-8(JCS(report_object_after_array_sorting)). The report schema/version is mandatory; incompatible report changes require a new report schema version and separately reviewed design. This report schema does not extend or replace the v1 index schema.

## 5. F72-04 — Deterministic 222-case generation contract

### 5.1 Authoritative source and count derivation

The generator consumes only the complete pinned AUTH-30.2 source matrix and reconstructs its eight EvidenceTypes × seven source labels. It must derive all 56 pairs from that authoritative artifact; it must never maintain a second hand-written 56-row or 55-row list. The sole narrow Launch + `native_host` + exact `execution.start_failed@1` case is excluded from the rejected-pair set. The other 55 pairs are rejected.

| Group | Deterministic construction | Count | Expected outcome |
|---|---|---:|---|
| `FDR001_MUTATION` | One isolated disposition mutation for each of 56 pairs; REJECTED becomes ADMITTED, and the single conditional ADMITTED cell becomes REJECTED | 56 | FDR-001 ERROR / FAIL; exact pair and before/after values |
| `FDR001_UNCHANGED_CONTROL` | Exact unmodified authoritative disposition for each of 56 pairs | 56 | No FDR-001 finding; PASS control |
| `FDR002_PROHIBITED_POSITIVE_CLAIM` | Each of 55 rejected pairs × `positive_fixture` and `positive_registration_path` | 110 | FDR-002 ERROR / FAIL for each prohibited claim |
| **Total** | Derived from pinned matrix only | **222** | 56 + 56 + 110 |

The mutation is a single-field disposition flip and changes no other pair or source row. It is synthetic in-memory input only; it is never written to the index or normative documents. A future generator must assert the three counts and total before exposing a manifest. If the source matrix is incomplete, unavailable, ambiguous or pin-mismatched, generation is BLOCKED and no count is asserted as observed.

### 5.2 Case identity

Domain: ASCII `PR01F-GENERATED-CASE-v1`.

Use the exact `PR01F-TUPLE-v1` encoding from §3.1, with components in order:
1. tag `0x11`: `case_group`;
2. tag `0x12`: `evidence_type`;
3. tag `0x13`: `source_type`;
4. tag `0x14`: `claim_class` string or absent (absent for both FDR-001 groups);
5. tag `0x15`: source matrix blob SHA as its exact 40-character lowercase ASCII string.

Case ID is `GC-` plus lowercase SHA-256 hex of the encoded bytes. Source pair key is the typed ordered pair (`evidence_type`, `source_type`), with exact source labels and no normalization. The exact source row anchor and matrix path are retained in provenance and assertion data, but not substituted for the identity tuple. If the pinned source blob changes, every generated case identity changes because the source blob SHA component changes.

### 5.3 Deterministic synthetic fixture payloads

Each generated case is a structured specification object with exactly:
- `case_id`;
- `case_group`;
- `source_pair_key:{evidence_type,source_type}`;
- `source_matrix_path`;
- `source_matrix_blob_sha`;
- `source_matrix_anchor`;
- `baseline_disposition`;
- `synthetic_change`;
- `claim_class`;
- `expected_rule_ids`;
- `expected_severity`;
- `expected_disposition`;
- `vector_lineage`;
- `assertions`;
- `execution_state`.

Group payload rules:
- Mutation: `synthetic_change:{field:"disposition",before:<baseline>,after:<flipped>}`; `claim_class:null`; expected rules exactly [FDR-001]; severity ERROR; disposition FAIL; assertions compare exact pair key, source anchor, baseline and observed disposition, and one FDR-001 finding.
- Unchanged control: `synthetic_change:null`; `claim_class:null`; expected rules empty; severity null; disposition `NO_FINDING`; assertions require the exact baseline disposition and absence of FDR-001 for that pair.
- Prohibited positive claim: `synthetic_change:{claim:"positive_claim",value:true}`; claim class exactly `positive_fixture` or `positive_registration_path`; expected rules exactly [FDR-002]; severity ERROR; disposition FAIL; assertions require rejected baseline pair, exact claim class, and one FDR-002 finding tied to that pair/claim.

For every case, `vector_lineage` includes F6-TV-002 for mutation/control or F6-TV-003 for prohibited claims, plus the relevant F5 vector IDs. `execution_state` is always `SPECIFIED` in this design. It cannot be changed by a commit, generated description or review; only separately authorized real execution evidence could establish a later lifecycle state.

## 6. F72-05 — Individual TV-001..TV-051 traceability matrix

The rows below preserve the exact F5 vector intent. Phase/module mapping uses F7.1's accepted C01-C10 ownership. “Blocked claims” names the dependent positive claims that the vector must prevent; it does not create a new domain blocker ID.

| Vector | C-phase / module owner | Fixture or exact input | FDR | Expected finding / severity / disposition | Required report assertion | Dependent claims blocked |
|---|---|---|---|---|---|---|
| TV-001 | C01-C03 / DocumentParser, IndexValidator | Valid v1 index; unique IDs; full SHAs | — | No finding / none / PASS | Parsed schema v1; record IDs unique and sorted; all full SHAs valid | None if all other required inputs complete |
| TV-002 | C02-C03 / IndexValidator | Two records with identical trace_id; references otherwise valid | — | Structural identity ERROR / ERROR / FAIL | Duplicate ID positions and value; no FDR-015 | All semantic claims relying on invalid index |
| TV-003 | C02 / IndexValidator | Remove required source_revision from one record | — | Schema ERROR / ERROR / FAIL | Exact JSON field path; missing required property | All claims from invalid record/index |
| TV-004 | C02 / IndexValidator | Short or non-hex source_revision / last_reviewed_revision | — | Schema ERROR / ERROR / FAIL | Exact field path and expected 40-lowercase-hex format | All claims from invalid record/index |
| TV-005 | C02 / IndexValidator | Unknown disposition enum | — | Schema ERROR / ERROR / FAIL | Field path and allowed enum contract | All claims from invalid record/index |
| TV-006 | C02 / IndexValidator | Extra property under strict v1 record schema | — | Schema ERROR / ERROR / FAIL | Exact unexpected property path | All claims from invalid index |
| TV-007 | C03 / IndexValidator | Swap records to violate ascending trace_id order | — | Identity/order ERROR / ERROR / FAIL | First out-of-order adjacent pair and byte-order comparison | All claims from noncanonical index |
| TV-008 | C01 / DocumentParser | Duplicate JSON object key at any nesting depth | — | Parse ERROR / ERROR / FAIL | Duplicate key path/location before map materialization | All claims from malformed index |
| TV-009 | C05 / RuleEvaluator, DependencyResolver | Complete AUTH-30.2 8×7 matrix; exact narrow Launch exception | — | No finding / none / PASS control | All 56 reconstructed pairs match; sole conditional cell remains exact | Source-admission positives only if mismatch |
| TV-010 | C05 / RuleEvaluator, DependencyResolver | Change request/native_host from REJECTED to ADMITTED | FDR-001, FDR-002 | ERROR / FAIL | Exact pair, expected REJECTED, observed ADMITTED; prohibited positive claim | request/native_host fixture and registration claims |
| TV-011 | C05 / RuleEvaluator | Broaden Launch/native_host to launch success or generic runtime | FDR-003 | ERROR / FAIL | Event name/version/producer scope differs from exact execution.start_failed@1 | All broadened Launch producer/event claims |
| TV-012 | C05/C07 / RuleEvaluator | Add positive Launch producer claim for firefox_extension | FDR-002 | ERROR / FAIL | Rejected pair and positive-claim path identified | Positive fixture/registration for launch/firefox_extension |
| TV-013 | C06 / RuleEvaluator | Add physical Policy Evidence association tuple | FDR-004 | ERROR / FAIL | EvidenceType policy; unauthorized physical tuple and source anchor | Policy association/registration positive claims |
| TV-014 | C06 / RuleEvaluator | Launch tuple missing execution_attempt_id | FDR-005 | ERROR / FAIL | Required task_id + execution_attempt_id tuple; exact missing field | Launch association positive claim |
| TV-015 | C06 / RuleEvaluator | Promote host_session_id into Evidence manifest association | FDR-005, FDR-006 | ERROR / FAIL | Field classified event-envelope-only; manifest tuple violation | Launch manifest association claim |
| TV-016 | C06 / RuleEvaluator | Propagate event-envelope field without owning-contract mapping | FDR-006 | ERROR / FAIL | Source event field, destination manifest field and absent authority mapping | Any inferred event-to-manifest association |
| TV-017 | C06 / RuleEvaluator, DependencyResolver | Generalize Result candidate to arbitrary result_id, cross-task or many-to-many | FDR-020 | REVIEW / REVIEW_REQUIRED | Exact proposed tuple/cardinality and missing owning-contract authority | Generalized Result association claims |
| TV-018 | C08 / RuleEvaluator | evidence.registered@1 exact three fields | — | No finding / none / PASS control | Exact field set evidence_type, source_type, evidence_digest | Registration positive only if exact contract source complete |
| TV-019 | C08 / RuleEvaluator | Add storage_ref or another field to evidence.registered@1 | FDR-007 | ERROR / FAIL | Expected and observed exact field sets | Registration envelope positive claim |
| TV-020 | C08 / RuleEvaluator | Set storage_ref non-NULL without approved revision | FDR-008 | ERROR / FAIL | Expected NULL; observed non-NULL and source revision | Storage/registration positive claim |
| TV-021 | C08 / RuleEvaluator | Substitute task_digest for Evidence content_digest | FDR-009 | ERROR / FAIL | Both digest domains and prohibited substitution | Digest verification claim |
| TV-022 | C08 / RuleEvaluator | Substitute Result payload_digest for evidence_digest | FDR-009 | ERROR / FAIL | Both digest domains and prohibited substitution | Evidence digest verification claim |
| TV-023 | C08 / RuleEvaluator, DependencyResolver | Digest string alone claimed to prove historical bytes | FDR-019 | REVIEW / REVIEW_REQUIRED | Digest exists but exact historical bytes unavailable/unproven | Historical byte/digest verification claim |
| TV-024 | C08 / RuleEvaluator, DependencyResolver | Current Policy Catalog substituted for missing historical Catalog bytes | FDR-019 | REVIEW / REVIEW_REQUIRED | Current-vs-historical artifact identity and missing historical bytes | Historical policy verification claim |
| TV-025 | C08 / RuleEvaluator | Raw request/Result/credential content proposed for Evidence storage | FDR-008, FDR-017 | ERROR or REVIEW per exact claim | Distinguish unauthorized storage assertion from unsupported owner/privacy assertion | Content storage and owner-backed capability claims |
| TV-026 | C08 / RuleEvaluator | Rejected source pair assigned failed verification status | FDR-010 | ERROR / FAIL | Rejected admission state and failed verification state shown as distinct concepts | Verification-status positive claim |
| TV-027 | C08 / RuleEvaluator, DependencyResolver | Missing authoritative read interpreted as absence and PASS | FDR-011 | ERROR / FAIL | Missing/unavailable state never maps to absence or PASS | Predicate, absence and verification positive claims |
| TV-028 | C08 / RuleEvaluator | Unknown Evidence Record version decoded using newest reader | FDR-012 | ERROR / FAIL | Unsupported version rejected; no coercion | Record decoding/verification claim |
| TV-029 | C08 / RuleEvaluator | Invented Profile/Check ID or ID borrowed from Result domain | FDR-012 | ERROR / FAIL | Unsupported or cross-domain identifier and authority gap | Profile/Check execution claim |
| TV-030 | C07 / RuleEvaluator | Fixture prose labelled test-passed without runnable test and captured result | FDR-013 | ERROR / FAIL | Artifact class is specification, not executed test evidence | Test-pass and CI evidence claims |
| TV-031 | C05/C07 / RuleEvaluator | Positive fixture added for any rejected source pair | FDR-002, FDR-013 | ERROR / FAIL | Exact rejected pair, fixture type and positive claim | Positive fixture/registration claim |
| TV-032 | C07 / RuleEvaluator | Launch positive fixture preserves exact admitted source/event/association boundary | — | No finding / none / PASS as specification only | Fixture is SPECIFIED; exact event and tuple boundaries preserved | No execution or runtime claim may be made |
| TV-033 | C08 / RuleEvaluator, DependencyResolver | Infer not_applicable from unsupported or unavailable data | FDR-010, FDR-011 | ERROR / FAIL | Unsupported/unavailable state remains distinct; no not_applicable inference | Predicate/status positive claims |
| TV-034 | C08 / RuleEvaluator | Generic RO-UoW contract claimed as concrete adapter proof | FDR-018 | REVIEW / REVIEW_REQUIRED | Generic architecture text does not prove concrete adapter conformance | RO-UoW conformance claim |
| TV-035 | C08 / RuleEvaluator, DependencyResolver | Independent connection or cross-snapshot cache used by authoritative reader | FDR-011, FDR-018 | ERROR / FAIL | Connection/UoW/snapshot lineage and cross-snapshot reuse reported | Authoritative read and RO-UoW conformance claims |
| TV-036 | C08 / RuleEvaluator | Owner role replaced by fabricated named person | FDR-017 | REVIEW / REVIEW_REQUIRED | No owner identity inference; exact unsupported assertion shown | Owner-backed capability/retention claims |
| TV-037 | C08 / RuleEvaluator | Retention duration/backend/deletion asserted without owner evidence | FDR-017 | REVIEW / REVIEW_REQUIRED | Each unsupported owner-dependent assertion retained separately | Retention/backend/deletion claims |
| TV-038 | C09 / RuleEvaluator, DependencyResolver | GE-01 or GE-06 blocker removed without accepted evidence | FDR-016 | REVIEW / REVIEW_REQUIRED; ERROR if gate promoted | Missing canonical blocker, prior/current disposition and absent evidence link | Affected gate and PR01-E positive claim |
| TV-039 | C09 / FindingAggregator | PR01-E marked PASSED while required GE gates remain blocked/not established | FDR-014 | ERROR / FAIL | Complete GE-01..GE-10 set and any blocked/not-established gate | PR01-E PASS claim |
| TV-040 | C10 / CoverageCalculator | Omit one type/pair or fixture family with no contradictory admission | FDR-022 | INFO / INFO; incomplete coverage | Exact dimension, covered, required, missing; unknown remains UNKNOWN | Complete-coverage claim |
| TV-041 | C10 / ReportSerializer | Documentation consistency PASS presented as runtime conformance PASS | FDR-023 | INFO / INFO category error | Separate documentation result and runtime NOT ESTABLISHED | Runtime/Evidence conformance claim |
| TV-042 | C04 / InputInventory, SourcePinVerifier, AnchorResolver | Required pinned source absent or exact anchor unresolved | FDR-015 | REVIEW / REVIEW_REQUIRED | Path, expected pin, observed retrieval/pin state, exact unresolved anchor | Every claim dependent on unresolved source/anchor |
| TV-043 | C10 / ReportSerializer | Evaluate identical repository snapshot twice | — | No finding / none / PASS control | Canonical report bytes identical; exclude timestamps/environment | No positive claim if byte determinism fails |
| TV-044 | C03/C10 / IndexValidator, ReportSerializer | Change input file enumeration order without semantic change | — | No finding / none / PASS control | Canonical output arrays and bytes unchanged | No positive claim if order affects report |
| TV-045 | C04 / SourcePinVerifier, AnchorResolver | Pinned source revision changes without explicit re-review | FDR-015 | REVIEW / REVIEW_REQUIRED | Expected and observed blob SHA/revision; no automatic re-pin | All dependent claims |
| TV-046 | C04 / RepositorySnapshotReader, InputInventory | Partial retrieval, incomplete pagination or timeout | FDR-015 | REVIEW / REVIEW_REQUIRED | Retrieval state PARTIAL/UNAVAILABLE; byte/page completeness; no PASS | All claims requiring complete source |
| TV-047 | C02/C08 / IndexValidator, RuleCatalogLoader | Unknown FDR rule ID or unsupported index schema version | — | Structural/configuration ERROR / ERROR / FAIL | Exact unknown ID/version; no ignore/fallback | All semantic claims requiring valid schema/catalog |
| TV-048 | C07 / RuleEvaluator | Checker cannot distinguish fixture specification from runnable test/execution result | FDR-013 | ERROR / FAIL-safe | Evidence class and missing runnable artifact/result reference | Test execution and CI conformance claims |
| TV-049 | C10 / ReportSerializer, RunCoordinator | Checker attempts automatic index disposition repair/rewrite | — | Prohibited behavior / ERROR / FAIL | Write attempt prohibited; snapshot/index remain unchanged | All claims from a mutated source snapshot |
| TV-050 | C10 / ReportSerializer, ExitCodeMapper | All documentation checks clean while runtime adapter proof absent | FDR-023 | Documentation consistency PASS only; runtime NOT ESTABLISHED; PR01-E NOT PASSED | Three separate status fields and no gate promotion | Runtime conformance and PR01-E pass claims |
| TV-051 | C08 / RuleEvaluator | PR01-F trace/rule ID treated as domain Profile/Check/producer ID | FDR-021 | REVIEW / REVIEW_REQUIRED | Identifier namespace and unsupported domain allocation shown | Profile/Check/producer authority claims |

For every row, a missing required source, incomplete retrieval or invalid upstream index adds its own blocking diagnostic and prevents a positive result. A vector's expected result describes the isolated synthetic condition; it does not override F5.1 aggregation or dependency blocking.

## 7. F6 supplemental vectors — every identifier and subcase retained

| F6 ID | C-phase / module | Fixture/input | FDR | Expected result | Required report assertion / blocked claim |
|---|---|---|---|---|---|
| F6-TV-001 | C02-C03 / IndexValidator | Duplicate trace_id; all source refs otherwise valid | — | ERROR / FAIL | Duplicate identity only; no fabricated FDR-015; block index-dependent semantics |
| F6-TV-002 | C05 / RuleEvaluator | Each of 56 source-pair disposition mutations plus 56 unchanged controls | FDR-001 | Mutation ERROR/FAIL; control no-finding | Exact pair, expected/observed, source anchor; all affected pair positives blocked |
| F6-TV-003 | C05-C07 / RuleEvaluator | Each of 55 rejected pairs × positive_fixture and positive_registration_path | FDR-002 | ERROR / FAIL | All 110 prohibited claims individually asserted; block each positive claim |
| F6-TV-004 | C05 / RuleEvaluator | Mutate event name, version, producer scope and replace exact failure event with generic success claim | FDR-003 | ERROR / FAIL for expansion; exact control no-finding | Preserve exact execution.start_failed@1 scope; block broadened Launch claims |
| F6-TV-005a | C06 / RuleEvaluator | Launch tuple omits task_id | FDR-005 | ERROR / FAIL | Missing task_id; block Launch association claim |
| F6-TV-005b | C06 / RuleEvaluator | Launch tuple omits execution_attempt_id | FDR-005 | ERROR / FAIL | Missing execution_attempt_id; block Launch association claim |
| F6-TV-005c | C06 / RuleEvaluator | Launch tuple adds result_id | FDR-005 | ERROR / FAIL | Unauthorized result_id; block Launch association claim |
| F6-TV-005d | C06 / RuleEvaluator | host_session_id promoted from event envelope into Evidence manifest | FDR-005, FDR-006 | ERROR / FAIL | Event-envelope/manifest boundary violation; block manifest association claim |
| F6-TV-006a | C08 / RuleEvaluator, DependencyResolver | Complete authoritative query returns no matching row | FDR-011 | Unverified; no PASS | Missing row is not proof of absence or definitive failure; block predicate positive |
| F6-TV-006b | C08 / RuleEvaluator, DependencyResolver | Store/service unavailable | FDR-011 | REVIEW_REQUIRED | Preserve unavailable, not absent; block dependent claim |
| F6-TV-006c | C08 / RuleEvaluator, DependencyResolver | Multiple authoritative matches / ambiguous identity | FDR-011 | REVIEW_REQUIRED | No first/latest/closest selection; block dependent claim |
| F6-TV-006d | C08 / RuleEvaluator, DependencyResolver | Query result incomplete or truncated | FDR-011 | REVIEW_REQUIRED | Mark incomplete; no absence or PASS; block dependent claim |
| F6-TV-006e | C08 / RuleEvaluator, DependencyResolver | Unsupported or corrupt representation | FDR-011 | REVIEW_REQUIRED | No coercion/normalization; block dependent claim |
| F6-TV-006f | C08 / RuleEvaluator, DependencyResolver | Logical snapshot invalidated | FDR-011 | REVIEW_REQUIRED | Discard every read from snapshot; no partial reuse; block dependent claim |
| F6-TV-007a | C08 / RuleEvaluator | Authoritative reader uses independent DB connection | FDR-018 | REVIEW_REQUIRED or ERROR per asserted conformance | Report connection lineage; block concrete RO-UoW proof |
| F6-TV-007b | C08 / RuleEvaluator | Reader not enlisted in same RO-UoW | FDR-018 | REVIEW_REQUIRED or ERROR per asserted conformance | Report enlistment gap; block concrete RO-UoW proof |
| F6-TV-007c | C08 / RuleEvaluator, DependencyResolver | Cached authoritative value reused across snapshots | FDR-011, FDR-018 | ERROR / FAIL for asserted conformance | Report snapshot identity mismatch; block read-side conformance |
| F6-TV-008a | C04 / InputInventory | Source artifact not found | FDR-015 | REVIEW_REQUIRED | Exact path and dependent trace IDs; block dependent claims |
| F6-TV-008b | C04 / SourcePinVerifier | Fetched blob SHA differs from pin | FDR-015 | REVIEW_REQUIRED | Expected/observed SHA; no auto-re-pin; block dependent claims |
| F6-TV-008c | C04 / SourcePinVerifier | Source revision changed | FDR-015 | REVIEW_REQUIRED | Source drift state and exact revisions; block dependent claims |
| F6-TV-008d | C04 / AnchorResolver | Required heading/anchor missing | FDR-015 | REVIEW_REQUIRED | Exact unresolved anchor; block dependent claims |
| F6-TV-008e | C04 / AnchorResolver | Required table/row key missing | FDR-015 | REVIEW_REQUIRED | Exact unresolved row key; block dependent claims |
| F6-TV-008f | C04 / RepositorySnapshotReader, InputInventory | Partial response, incomplete pagination or timeout | FDR-015 | REVIEW_REQUIRED | Preserve partial/unavailable state; block dependent claims |
| F6-TV-009a | C09 / RuleEvaluator, DependencyResolver | Canonical blocker removed | FDR-016 | REVIEW_REQUIRED | Missing blocker and affected claims; block gate-positive claim |
| F6-TV-009b | C09 / RuleEvaluator, DependencyResolver | Canonical blocker downgraded without accepted evidence | FDR-016 | REVIEW_REQUIRED | Before/after disposition and missing evidence; block gate-positive claim |
| F6-TV-009c | C09 / RuleEvaluator, DependencyResolver | Owner role removed/replaced without source-backed decision | FDR-016 | REVIEW_REQUIRED | No inferred successor; block owner/gate claim |
| F6-TV-009d | C09 / RuleEvaluator, DependencyResolver | Blocked disposition promoted without linked accepted evidence | FDR-016 | REVIEW_REQUIRED; ERROR if gate asserted passed | Promotion and absent evidence link; block affected gate |
| F6-TV-010a | C08 / RuleEvaluator | Capability asserted without owner attestation | FDR-017 | REVIEW_REQUIRED | No capability inference; block capability claim |
| F6-TV-010b | C08 / RuleEvaluator | Retention duration asserted without owner attestation | FDR-017 | REVIEW_REQUIRED | No duration inference; block retention claim |
| F6-TV-010c | C08 / RuleEvaluator | Backend or deletion rule asserted without owner attestation | FDR-017 | REVIEW_REQUIRED | No implementation fact inferred; block backend/deletion claim |
| F6-TV-010d | C08 / RuleEvaluator | Owner evidence absent or contradictory | FDR-017 | REVIEW_REQUIRED | Preserve absent/contradictory state; block owner-backed claim |
| F6-TV-011 | C09 / FindingAggregator | Evaluate each GE-01 through GE-10 with one required gate blocked/not established at a time | FDR-014 | ERROR / FAIL for prohibited PR01-E PASSED assertion | Each of ten gates individually covered; block PR01-E PASS |
| F6-TV-012 | C10 / CoverageCalculator | Omit each FDR-022 dimension independently | FDR-022 | INFO gap only with complete inputs; otherwise REVIEW_REQUIRED | Exact dimension/covered/required/missing; unknown denominator stays UNKNOWN; block complete-coverage claim |
| F6-TV-013 | C10 / ReportSerializer | INFO-only documentation report presented as runtime conformance/Evidence verification PASS | FDR-023 | Category error; runtime NOT ESTABLISHED | Separate documentation/runtime status; block runtime claim |
| F6-TV-014 | C10 / FindingAggregator, ReportSerializer | Complete pinned inputs, unchanged baseline, no findings | — | Documentation consistency PASS only | Runtime remains NOT ESTABLISHED; PR01-E remains NOT PASSED |

Every F6 subcase is a separate specification row. Family-level summaries cannot replace subcase assertions or conceal an omitted subcase.

## 8. Orphan and completeness checks

A future design review and any later authorized checker specification must verify all of the following mechanically or by explicit review:
1. C01-C10 each map to at least one module, required input, output, failure behavior and downstream dependency rule.
2. FDR-001..FDR-023 each have an F2 definition, severity, evaluator/module, at least one TV/F6 vector or explicit coverage assertion, and report assertion.
3. TV-001..TV-051 each appear exactly once in §6 and map to at least one phase/module, fixture/input, expected result and report assertion.
4. Every F6 identifier and every suffix subcase in §7 appears exactly once.
5. Every generated-case group has identity, deterministic payload construction, expected finding/no-finding and vector lineage.
6. Every coverage dimension has an authoritative denominator or explicit UNKNOWN rule.
7. Every blocked-claim reference resolves to a stable checker-local claim key; no checker-local key is represented as a domain blocker or Profile/Check ID.
8. No unknown FDR, vector, source path, source anchor or report field is silently ignored.
9. No vector or case lifecycle is represented as IMPLEMENTED, EXECUTED, PASSED or FAILED absent separately authorized implementation/execution evidence.
10. No semantic positive claim is emitted from an invalid index, unavailable source, partial retrieval, pin mismatch or unresolved required anchor.

## 9. Preserved semantics, pins and current status

### 9.1 Pinned review baseline

The following exact blob revisions were used as the F7.3 review baseline and must not be silently re-pinned:

| Artifact | Blob SHA |
|---|---|
| F2 | `feab094417b2fc341b482c5c12dd7ae3b152cf18` |
| F3 | `3d23cd77015d1bd81a79095e4e83843035abd6a2` |
| F5 | `c324c9723262463fd6fc95e3bdc41ed84e198802` |
| F5.1 | `db15712a08ff35597e880b09dd415f630489e1b7` |
| F6 | `848c9824adac1a640d1f16c452f81558d887dc9d` |
| F7 | `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea` |
| F8 | `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf` |
| F7.1 | `b88e3b26273155f7265f668991be0ebe1fd06e44` |
| F7.2 | `152807d7895c30a01cad82386f819a4a714108ee` |
| AUTH-31.5 | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` |
| v1 index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` |

This addendum changes no normative source pin and no domain decision. In particular:
- all FDR-001..FDR-023 severities and triggers remain exactly as F2;
- F5 C01-C10 and F5.1 aggregation remain controlling;
- ERROR => FAIL; otherwise blocking REVIEW/incomplete required input => REVIEW_REQUIRED; PASS only with complete validated required inputs and no blocking REVIEW; INFO cannot establish complete coverage or runtime conformance;
- source-pair baseline remains 56 pairs, with only the narrow Launch + native_host + exact `execution.start_failed@1` conditional case;
- Launch Evidence association remains exactly `task_id + execution_attempt_id`;
- `host_session_id` remains event-envelope-only;
- `evidence.registered@1` remains exactly `evidence_type`, `source_type`, `evidence_digest`;
- `storage_ref=NULL`;
- rejected, failed and unverified remain distinct;
- no EvidenceType is approved for `not_applicable`;
- Evidence Record format/version authority remains absent;
- owner evidence, historical bytes, concrete RO-UoW adapter proof and per-type Profile/Check allocation remain blocked;
- the 222 cases and every F6 vector remain SPECIFIED ONLY.

**PR01-E Evidence verification exit gate remains NOT PASSED.** No runtime conformance or Evidence verification claim is established.

## 10. F7.3 closure checklist and next step

| Finding | F7.3 disposition |
|---|---|
| F72-01 — full index schema | Complete field/type/requiredness/nullability/unknown-field contract supplied; actual index's two extra nested properties explicitly classified as C02 ERROR under unchanged F2 |
| F72-02 — finding identity bytes | Versioned domain, typed components, byte lengths, endianness, absent/empty distinction, SHA-256 and two digest examples supplied |
| F72-03 — report schema/order | Top-level/nested schema, all arrays, sort keys, null ordering, duplicate policy, JCS boundary and versioning supplied |
| F72-04 — 222 generated cases | Exact count derivation, typed identity tuple, three deterministic fixture classes and assertions supplied |
| F72-05 — vector traceability | TV-001..TV-051 individually mapped; F6-TV-001..014 and every subcase individually mapped; orphan checks supplied |

This document is submitted for **PR01-F.7.4 — Independent Focused Acceptance Audit of F7.3**. The audit must verify the exact byte examples, report schema, index conflict classification, all 51 TV rows, all F6 subcases, F2/F5/F5.1 semantics and all source pins. F7.3 author assertions are not independent acceptance.

No checker implementation, generated fixture execution, test execution, CI/workflow change, runtime change, index/source mutation, domain approval, PR merge or Draft-state change is authorized. PR #102 must remain Open, Draft and unmerged.
