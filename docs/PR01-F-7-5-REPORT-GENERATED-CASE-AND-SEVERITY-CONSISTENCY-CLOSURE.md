# PR01-F.7.5 — Report, Generated-Case and Severity-Consistency Closure

- Workstream: WP01 / PR01-F
- Status: DOCUMENTATION-ONLY REMEDIATION — SUBMITTED FOR INDEPENDENT FOCUSED ACCEPTANCE
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Parent: `docs/PR01-F-7-3-DETERMINISTIC-CONTRACT-AND-TRACEABILITY-CLOSURE.md`
- Audit: `docs/PR01-F-7-4-INDEPENDENT-FOCUSED-ACCEPTANCE-AUDIT-OF-F7-3.md`
- Change class: deterministic report, generated-case and normative-severity clarification
- Execution state: SPECIFIED ONLY; no implementation, fixture generation or test execution

## 1. Decision and authority

This addendum addresses all four blocking findings F74-01 through F74-04. It completes the report serialization contract, defines the exact generated-case payload and assertion schemas for the existing 222-case design, reconciles TV-035/TV-038 attribution without changing authoritative severities, and adds a machine-readable verification state.

Authority remains unchanged:

1. F2 remains authoritative for FDR-001..FDR-023 triggers and severity.
2. F5 remains authoritative for C01-C10, TV-001..TV-051 and the 222-case source-pair test intent, subject only to the explicit interpretation clarification in §7.
3. F5.1 remains authoritative for aggregation, dependency blocking and the distinction among rejected, failed and unverified.
4. F6 remains authoritative for supplemental vectors and subcases.
5. AUTH-30/AUTH-31 decisions and the exact source pins remain unchanged.
6. F7.5 does not amend F2, F5, F5.1, F6, AUTH-30, AUTH-31 or the populated v1 index.

This is a documentation-only closure proposal. It does not authorize implementation, materialization of the 222 fixtures, execution of any test, CI/workflow change, runtime change, source/index mutation, Evidence admission, Profile/Check allocation, gate promotion, Executor activation, production side effect, PR merge or Draft-state change.

PR #102 must remain Open, Draft and unmerged. PR01-E remains NOT PASSED.

## 2. F74-01 — Complete canonical report contract

### 2.1 Report schema version

The finalized report contract is:

- schema: `pr01f.checker-report`
- schema_version: integer `2`
- encoding: strict UTF-8
- canonical serialization: RFC 8785 JSON Canonicalization Scheme (JCS), applied only after the array-ordering rules in §2.4
- final bytes: UTF-8(JCS(report object)); no BOM, insignificant whitespace or trailing newline

Version 2 is intentional. F7.3's version-1 report shape did not contain a typed verification-state object and did not specify byte-exact examples or all invariants. No implementation or persisted report has been authorized, so this document freezes the complete version-2 design before implementation. A consumer must reject version 1 as a different, incomplete design contract; it must not silently coerce version 1 into version 2.

### 2.2 Exact top-level object

The report object contains exactly these required properties; unknown properties are rejected:

| Property | Type | Nullable | Rule |
|---|---|---:|---|
| report_schema | string | no | Exact literal `pr01f.checker-report` |
| report_schema_version | integer | no | Exact integer 2; boolean and floating-point values are invalid |
| result | enum | no | PASS, FAIL or REVIEW_REQUIRED; aggregation in §6 |
| snapshot_commit | string | no | Full 40-character lowercase hexadecimal commit SHA selected by caller |
| index_path | string | no | Exact repository-relative index path |
| index_blob_sha | string or null | yes | Full blob SHA only when complete index bytes were obtained; otherwise null |
| runtime_conformance | enum | no | Always NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER |
| pr01e_exit | enum | no | Always NOT_PASSED |
| verification | object | no | Exact schema in §2.3 |
| findings | array | no | Finding objects, possibly empty |
| coverage | array | no | Exactly six coverage objects |
| inventory | array | no | Required source inventory objects |
| rule_summaries | array | no | Exactly one summary for each FDR-001..FDR-023 |
| diagnostics | array | no | Deterministic diagnostics not represented as FDR findings |
| blocked_claims | array | no | Claims blocked by unresolved prerequisites/findings |

No timestamp, duration, host name, absolute path, process ID, random identifier, network metadata, environment-specific value or execution-order value is permitted in canonical report data. Operational logs are out-of-band and cannot be included in canonical bytes.

### 2.3 Exact nested object schemas and cross-field invariants

**Verification object** — exactly the following required properties:

| Property | Type | Nullable | Rule |
|---|---|---:|---|
| state | enum | no | UNVERIFIED, REJECTED, FAILED, REVIEW_REQUIRED or PASS |
| basis | enum | no | AUTHORITATIVE_QUERY, INPUT_VALIDATION, RULE_EVALUATION, COMPLETE_REPORT or NONE |
| query_complete | boolean | no | True only if the authoritative query completed over its declared complete scope |
| matching_record_count | integer or null | yes | Non-negative integer only when query_complete is true; null otherwise |
| subject | string | yes | Exact stable subject/query key, or null if no authoritative subject could be established |
| reason_ids | string array | no | Unique, sorted reason identifiers; empty only when state is PASS |
| pass_permitted | boolean | no | Must be false for UNVERIFIED, REJECTED, FAILED and REVIEW_REQUIRED; true only for PASS |

Verification state meanings are not interchangeable:

- UNVERIFIED: the authoritative query is complete but returned no matching record, or the available evidence cannot establish the requested proposition. It is not proof of absence, not a rejection and not a failed operation.
- REJECTED: an authoritative contract/policy explicitly rejects the subject or pair. It is not an execution failure.
- FAILED: an attempted operation or verification procedure definitively failed under its own contract. It is not a policy rejection and must not be inferred from missing data.
- REVIEW_REQUIRED: required inputs, authority, source integrity or interpretation are incomplete/ambiguous, so no definitive positive or negative conclusion is permitted.
- PASS: the exact proposition evaluated is established by complete, valid, authoritative inputs. PASS is scoped to documentation consistency only and never means runtime conformance or PR01-E exit approval.

State constraints:

1. If query_complete is false, matching_record_count MUST be null and state MUST NOT be PASS or REJECTED on the basis of a no-match result.
2. If query_complete is true and matching_record_count is zero, state MUST be UNVERIFIED, pass_permitted MUST be false, and no absence/rejection finding may be manufactured solely from the zero count.
3. REJECTED requires a source-backed explicit rejection disposition; zero rows cannot establish REJECTED.
4. FAILED requires an attempted procedure with a contract-defined failure result; unavailable input or timeout alone is REVIEW_REQUIRED/UNVERIFIED according to whether the authoritative query completed.
5. REVIEW_REQUIRED requires at least one reason_id and pass_permitted=false.
6. PASS requires query_complete=true when the basis is AUTHORITATIVE_QUERY, matching_record_count consistent with the result, no reason_ids, and pass_permitted=true.
7. A report may contain multiple underlying verification observations. The top-level verification state is the most restrictive state under §6.2; individual findings and inventory records retain their own exact states.

**Finding object** — exactly these required properties:

- finding_id: string;
- identity: object with exactly rule_id:string, trace_id:string|null, artifact_path:string, artifact_anchor:string|null;
- rule_id: string;
- severity: ERROR, REVIEW or INFO;
- artifact: string;
- revision: string|null;
- anchor: string|null;
- trace_id: string|null;
- expected: string|null;
- observed: string|null;
- disposition: FAIL, REVIEW_REQUIRED or INFO;
- message: string;
- blocked_claim_ids: unique string array.

Finding invariants:

- finding.rule_id equals finding.identity.rule_id byte-for-byte.
- finding.artifact equals finding.identity.artifact_path byte-for-byte.
- finding.anchor equals finding.identity.artifact_anchor byte-for-byte.
- finding.trace_id equals finding.identity.trace_id byte-for-byte.
- revision is a full lowercase 40-character Git blob SHA when an artifact revision was obtained; otherwise null.
- severity ERROR requires disposition FAIL.
- severity REVIEW requires disposition REVIEW_REQUIRED.
- severity INFO requires disposition INFO.
- finding_id is derived only from the exact F7.3 Finding ID identity encoding and SHA-256 procedure; it is not caller supplied.
- Two findings with the same identity tuple (rule_id, trace_id, artifact_path, artifact_anchor) are duplicates and produce a deterministic structural ERROR; they are not silently merged.
- Findings with distinct anchors remain distinct even when rule, trace and artifact are otherwise equal.

**Coverage object** — exactly these required properties:

- dimension:string;
- covered: non-negative integer or null;
- required: non-negative integer or null;
- missing: non-negative integer or null;
- complete:boolean;
- state: COMPLETE, GAP or UNKNOWN;
- source_artifact:string|null;
- source_revision:string|null.

Coverage invariants:

1. When state=COMPLETE: covered and required are integers, covered=required, missing=0, complete=true.
2. When state=GAP: covered and required are integers, covered<required, missing=required-covered, complete=false.
3. When state=UNKNOWN: at least one of covered/required is null; missing=null and complete=false. Unknown is never represented as zero.
4. Negative values, covered>required, or a mismatch between missing and required-covered are invalid.
5. A source_revision is a full lowercase 40-character blob SHA when source_artifact is non-null and the source was retrieved; otherwise null.
6. The six dimensions and their order are fixed in §2.4. A duplicate or missing dimension is a structural ERROR.

**Inventory object** — exactly artifact:string, expected_revision:string|null, observed_revision:string|null, retrieval_state enum (COMPLETE, MISSING, UNAVAILABLE, PARTIAL, PIN_MISMATCH, NOT_ATTEMPTED), byte_count:non-negative integer|null, dependent_claim_ids:unique string array. COMPLETE requires observed_revision and byte_count. MISSING/UNAVAILABLE/PARTIAL/PIN_MISMATCH/NOT_ATTEMPTED cannot support dependent PASS claims.

**Rule summary object** — exactly rule_id:string, severity:ERROR|REVIEW|INFO, finding_count:non-negative integer, vector_ids:unique string array, coverage_state:COMPLETE|GAP|UNKNOWN. Exactly one entry for each FDR-001..FDR-023 is required; rule_id order is numeric ordinal, not lexical string order. finding_count must equal the number of findings carrying that rule_id.

**Diagnostic object** — exactly diagnostic_id:string, phase:C01..C10, artifact:string|null, location:string|null, code:string, message:string, blocks_claim_ids:unique string array. Diagnostic identity is the tuple (phase, artifact, location, code). diagnostic_id is a deterministic identifier derived from that tuple using the versioned diagnostic domain `PR01F-DIAGNOSTIC-v1`, UTF-8 component byte lengths and SHA-256. Two diagnostics with the same identity tuple are duplicates and produce a deterministic ERROR; they are not deduplicated by message text. Message wording is not part of identity.

**Blocked-claim object** — exactly claim_id:string, reason_ids:unique string array, state:BLOCKED|UNRESOLVED. claim_id is unique across the report; reason_ids must be non-empty and sorted.

All nested objects reject unknown properties. All listed properties are required. A nullable property must be present with JSON null; omission is not equivalent to null. JSON booleans are not integers.

### 2.4 Array ordering and duplicate policy

JCS sorts object member names; it does not sort arrays. Before JCS serialization, sort arrays as follows. String comparison is unsigned lexicographic UTF-8 byte order; no locale collation, case folding or Unicode normalization is allowed. For nullable tuple components, concrete strings sort before null.

| Array path | Exact sort key |
|---|---|
| findings | severity rank ERROR=0, REVIEW=1, INFO=2; rule_id numeric ordinal; artifact; trace_id; anchor; finding_id |
| coverage | fixed rank: source_pairs, associations, fixture_families, blockers_gates, rule_vector_traceability, pinned_sources_anchors |
| inventory | artifact; expected_revision; observed_revision |
| rule_summaries | numeric FDR ordinal 001..023 |
| diagnostics | phase rank C01..C10; artifact; location; code; diagnostic_id |
| blocked_claims | claim_id |
| finding.blocked_claim_ids | UTF-8 byte ascending |
| rule_summaries.vector_ids | UTF-8 byte ascending |
| diagnostic.blocks_claim_ids | UTF-8 byte ascending |
| blocked_claims.reason_ids | UTF-8 byte ascending |
| verification.reason_ids | UTF-8 byte ascending |

Duplicate finding identity, diagnostic identity, inventory (artifact, expected_revision, observed_revision) tuple, coverage dimension, rule summary, claim ID or member of a set-like string array is a deterministic structural ERROR. Internal completion order must never affect output order.

The six coverage dimensions remain exactly those defined by F7.3: source_pairs; associations; fixture_families; blockers_gates; rule_vector_traceability; pinned_sources_anchors. Their denominators remain sourced from the same pinned AUTH-30 and F2/F5/F6 artifacts. No aggregate percentage may hide an UNKNOWN denominator.

### 2.5 Byte-exact canonical serialization examples

The examples below are normative serialization fixtures for the report serializer design only. They are not executable tests and have not been executed.

**Example A — explicit null, omitted optional property, escaping, non-ASCII and nested objects.**

Input object (the optional property named `optional_note` is deliberately absent; it is not null):

```json
{
  "report_schema": "pr01f.checker-report",
  "report_schema_version": 2,
  "result": "REVIEW_REQUIRED",
  "snapshot_commit": "0123456789abcdef0123456789abcdef01234567",
  "index_path": "docs/index.json",
  "index_blob_sha": null,
  "runtime_conformance": "NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER",
  "pr01e_exit": "NOT_PASSED",
  "verification": {
    "state": "UNVERIFIED",
    "basis": "AUTHORITATIVE_QUERY",
    "query_complete": true,
    "matching_record_count": 0,
    "subject": "TR-雪",
    "reason_ids": ["NO_MATCHING_RECORD"],
    "pass_permitted": false
  },
  "findings": [
    {
      "finding_id": "F-EXAMPLE-1",
      "identity": {
        "rule_id": "FDR-018",
        "trace_id": null,
        "artifact_path": "docs/é.md",
        "artifact_anchor": null
      },
      "rule_id": "FDR-018",
      "severity": "REVIEW",
      "artifact": "docs/é.md",
      "revision": null,
      "anchor": null,
      "trace_id": null,
      "expected": null,
      "observed": "line \"1\"\n雪",
      "disposition": "REVIEW_REQUIRED",
      "message": "line \"1\"\n雪",
      "blocked_claim_ids": ["CLAIM-A"]
    }
  ],
  "coverage": [
    {
      "dimension": "source_pairs",
      "covered": 55,
      "required": 56,
      "missing": 1,
      "complete": false,
      "state": "GAP",
      "source_artifact": "docs/matrix.md",
      "source_revision": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    {
      "dimension": "associations",
      "covered": null,
      "required": null,
      "missing": null,
      "complete": false,
      "state": "UNKNOWN",
      "source_artifact": null,
      "source_revision": null
    },
    {
      "dimension": "fixture_families",
      "covered": 8,
      "required": 8,
      "missing": 0,
      "complete": true,
      "state": "COMPLETE",
      "source_artifact": "docs/families.md",
      "source_revision": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    },
    {
      "dimension": "blockers_gates",
      "covered": 10,
      "required": 10,
      "missing": 0,
      "complete": true,
      "state": "COMPLETE",
      "source_artifact": "docs/gates.md",
      "source_revision": "cccccccccccccccccccccccccccccccccccccccc"
    },
    {
      "dimension": "rule_vector_traceability",
      "covered": 23,
      "required": 23,
      "missing": 0,
      "complete": true,
      "state": "COMPLETE",
      "source_artifact": "docs/vectors.md",
      "source_revision": "dddddddddddddddddddddddddddddddddddddddd"
    },
    {
      "dimension": "pinned_sources_anchors",
      "covered": 9,
      "required": 10,
      "missing": 1,
      "complete": false,
      "state": "GAP",
      "source_artifact": "docs/pins.md",
      "source_revision": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
    }
  ],
  "inventory": [],
  "rule_summaries": [],
  "diagnostics": [],
  "blocked_claims": [
    {
      "claim_id": "CLAIM-A",
      "reason_ids": ["NO_MATCHING_RECORD"],
      "state": "UNRESOLVED"
    }
  ]
}
```

Canonical JSON text (one line; the two occurrences of `\\n` are the two bytes backslash + lowercase n, and `é` and `雪` are literal UTF-8 characters):

```text
{"blocked_claims":[{"claim_id":"CLAIM-A","reason_ids":["NO_MATCHING_RECORD"],"state":"UNRESOLVED"}],"coverage":[{"complete":false,"covered":55,"dimension":"source_pairs","missing":1,"required":56,"source_artifact":"docs/matrix.md","source_revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"GAP"},{"complete":false,"covered":null,"dimension":"associations","missing":null,"required":null,"source_artifact":null,"source_revision":null,"state":"UNKNOWN"},{"complete":true,"covered":8,"dimension":"fixture_families","missing":0,"required":8,"source_artifact":"docs/families.md","source_revision":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","state":"COMPLETE"},{"complete":true,"covered":10,"dimension":"blockers_gates","missing":0,"required":10,"source_artifact":"docs/gates.md","source_revision":"cccccccccccccccccccccccccccccccccccccccc","state":"COMPLETE"},{"complete":true,"covered":23,"dimension":"rule_vector_traceability","missing":0,"required":23,"source_artifact":"docs/vectors.md","source_revision":"dddddddddddddddddddddddddddddddddddddddd","state":"COMPLETE"},{"complete":false,"covered":9,"dimension":"pinned_sources_anchors","missing":1,"required":10,"source_artifact":"docs/pins.md","source_revision":"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee","state":"GAP"}],"diagnostics":[],"findings":[{"anchor":null,"artifact":"docs/é.md","blocked_claim_ids":["CLAIM-A"],"disposition":"REVIEW_REQUIRED","expected":null,"finding_id":"F-EXAMPLE-1","identity":{"artifact_anchor":null,"artifact_path":"docs/é.md","rule_id":"FDR-018","trace_id":null},"message":"line \"1\"\n雪","observed":"line \"1\"\n雪","revision":null,"rule_id":"FDR-018","severity":"REVIEW","trace_id":null}],"index_blob_sha":null,"index_path":"docs/index.json","inventory":[],"pr01e_exit":"NOT_PASSED","report_schema":"pr01f.checker-report","report_schema_version":2,"result":"REVIEW_REQUIRED","rule_summaries":[],"runtime_conformance":"NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER","snapshot_commit":"0123456789abcdef0123456789abcdef01234567","verification":{"basis":"AUTHORITATIVE_QUERY","matching_record_count":0,"pass_permitted":false,"query_complete":true,"reason_ids":["NO_MATCHING_RECORD"],"state":"UNVERIFIED","subject":"TR-雪"}}
```

In this example, `index_blob_sha`, finding `revision`, finding `anchor`, identity `trace_id`, identity `artifact_anchor`, coverage counts and source references use explicit JSON null where required. `optional_note` is absent because it is not a property in the schema; an omitted property is not serialized as null. The exact text above is the canonical UTF-8 byte sequence; no newline follows the closing brace.

**Example B — two independently ordered arrays.**

Given findings initially supplied in this order:

1. FDR-018 / REVIEW / docs/z.md / anchor Z;
2. FDR-001 / ERROR / docs/b.md / anchor B;
3. FDR-001 / ERROR / docs/a.md / anchor A;

the canonical finding order is:

1. FDR-001 / ERROR / docs/a.md / anchor A;
2. FDR-001 / ERROR / docs/b.md / anchor B;
3. FDR-018 / REVIEW / docs/z.md / anchor Z.

Given diagnostics initially supplied in this order:

1. C08 / docs/z.md / READ / D-3;
2. C02 / docs/b.json / SCHEMA / D-2;
3. C02 / docs/a.json / SCHEMA / D-1;

the canonical diagnostic order is:

1. C02 / docs/a.json / SCHEMA / D-1;
2. C02 / docs/b.json / SCHEMA / D-2;
3. C08 / docs/z.md / READ / D-3.

These are two distinct array sort operations. JCS then serializes each object's member names; it does not reorder either array. The ordering rule is independent of input enumeration order.

### 2.6 Canonical byte and identity safeguards

- Strings are valid Unicode scalar sequences; invalid UTF-8 and invalid Unicode are rejected.
- JCS escaping is used exactly; non-ASCII characters are emitted as UTF-8 where JCS does not require escaping.
- No Unicode normalization is performed.
- Integers must be in the interoperable safe integer range; non-finite numbers are rejected.
- Null remains JSON null; schema-required nullable properties are never omitted.
- Object member ordering is JCS ordering; arrays use §2.4 before serialization.
- Finding and diagnostic IDs are deterministic and exclude timestamps, message wording and process state.
- Any report that violates a schema, mirror, uniqueness, count or ordering invariant is structurally invalid and cannot result in PASS.

## 3. F74-02 — Exact 222-case manifest schema

### 3.1 Count and source derivation remain unchanged

The 222 cases are derived only from the complete pinned AUTH-30.2 8×7 source matrix:

| Case group | Construction | Count | Expected rule/result |
|---|---|---:|---|
| FDR001_DISPOSITION_MUTATION | One single-field disposition flip for each of 56 source pairs | 56 | FDR-001 / ERROR / FAIL |
| FDR001_UNCHANGED_CONTROL | One unchanged authoritative baseline control for each of 56 source pairs | 56 | No FDR-001 finding / NO_FINDING |
| FDR002_PROHIBITED_POSITIVE_CLAIM | Each of 55 rejected pairs × positive_fixture and positive_registration_path | 110 | FDR-002 / ERROR / FAIL |
| **Total** | 56 + 56 + 110 | **222** | Exact |

The sole narrow Launch + native_host + exact execution.start_failed@1 conditional case is not part of the 55 rejected pairs. No second matrix is hand-maintained. If the pinned source is incomplete, ambiguous, unavailable or pin-mismatched, manifest construction is BLOCKED and no 222-case manifest may be declared complete.

### 3.2 Exact case object

Every case object contains exactly the following required properties:

| Property | Type | Nullable | Rule |
|---|---|---:|---|
| case_id | string | no | GC- plus lowercase SHA-256 hex derived by F7.3 §5.2 |
| case_group | enum | no | One of the three exact group names in §3.1 |
| source_pair_key | object | no | Exactly evidence_type:string and source_type:string |
| source_matrix_path | string | no | Exact repository-relative AUTH-30.2 path |
| source_matrix_blob_sha | string | no | Exact 40-character lowercase Git blob SHA |
| source_matrix_anchor | string | no | Exact source matrix row/column anchor |
| baseline_disposition | enum | no | Exact authoritative matrix disposition for the pair |
| synthetic_change | object or null | yes | Exact group-specific schema in §3.3 |
| claim_class | enum or null | yes | null, positive_fixture or positive_registration_path |
| expected_rule_ids | string array | no | Exact ordered rule list; empty only for unchanged controls |
| expected_severity | enum or null | yes | ERROR for mutation/prohibited claim; null for unchanged control |
| expected_disposition | enum | no | FAIL or NO_FINDING |
| vector_lineage | object | no | Exact F5/F6 lineage schema in §3.4 |
| assertions | object | no | Exact group-specific assertion schema in §3.5 |
| execution_state | enum | no | Always SPECIFIED |

No additional case properties are permitted. `source_pair_key` has exactly the two named string properties. The source pair uses the exact EvidenceType and source_type values from the pinned matrix; no normalization, alias or case folding is allowed.

### 3.3 Exact synthetic_change variants

**Mutation case** — object with exactly three properties: field:string, before:string, after:string. field is the exact literal disposition; before equals the exact baseline disposition for that specific source pair; after equals the alternate synthetic disposition selected by the FDR-001 single-field mutation for that pair. The values are pair-derived, not globally hardcoded: the sole narrow Launch/native_host conditional allowance retains its exact baseline value before the synthetic flip, just as each rejected pair retains its own baseline value. The after value exists only in the in-memory mutation and is never a real admission decision. claim_class is null. No other source row or field changes.

**Unchanged control** — synthetic_change is JSON null and claim_class is JSON null. This means no mutation occurred; it is not an omitted property.

**Prohibited positive claim** — exactly:

```json
{"claim":"positive_claim","value":true}
```

claim_class is exactly positive_fixture or positive_registration_path. No other claim class is allowed.

### 3.4 Exact vector_lineage schema

vector_lineage contains exactly:

- f5_rule_ids: unique, UTF-8-byte-sorted FDR identifier array;
- f5_vector_ids: unique, UTF-8-byte-sorted TV identifier array; an empty array is required when no existing F5 vector precisely represents that generated case class;
- f6_vector_ids: unique, UTF-8-byte-sorted F6 vector identifier array.

Required group lineage:

| Case group | F5 rule IDs | F5 vector IDs | F6 vector IDs |
|---|---|---|---|
| FDR001_DISPOSITION_MUTATION | ["FDR-001"] | [] | ["F6-TV-002"] |
| FDR001_UNCHANGED_CONTROL | ["FDR-001"] | ["TV-009"] | ["F6-TV-002"] |
| FDR002_PROHIBITED_POSITIVE_CLAIM, claim_class=positive_fixture | ["FDR-002"] | ["TV-031"] | ["F6-TV-003"] |
| FDR002_PROHIBITED_POSITIVE_CLAIM, claim_class=positive_registration_path | ["FDR-002"] | [] | ["F6-TV-003"] |

This mapping deliberately does not force TV-010 onto the generic mutation group: TV-010 is a specific request/native_host scenario whose stated expected rules include FDR-001 and FDR-002, whereas the generated mutation group is the isolated FDR-001 disposition-change assertion. TV-031 specifically describes a positive fixture; it is not misrepresented as a vector for a positive registration path. The F5 rule ID remains the exact normative trace for those cases without an exact existing TV row. Empty vector arrays mean no existing F5 TV row precisely models that case; they do not mean the case lacks a rule or source anchor. These IDs express test intent and traceability; they do not assert execution. The 56 source-pair cases retain the exact source_matrix_anchor so every matrix row remains individually traceable.

### 3.5 Exact assertion object variants

Every assertions object contains exactly a discriminator `kind` plus the fields for that kind. Unknown fields are rejected.

**Mutation assertion** — kind `MUTATION_EXPECTED`:

- kind: exact literal MUTATION_EXPECTED;
- pair_must_match: boolean true;
- source_anchor_must_match: boolean true;
- baseline_disposition_must_match: boolean true;
- observed_disposition: exact synthetic after value;
- finding_rule_id: exact FDR-001;
- finding_count_for_pair: integer 1;
- finding_severity: exact ERROR;
- finding_disposition: exact FAIL.

The assertion is pair-scoped: exactly one FDR-001 finding for the mutated pair, with no assertion that unrelated pairs changed.

**Unchanged-control assertion** — kind `UNCHANGED_CONTROL_EXPECTED`:

- kind: exact literal UNCHANGED_CONTROL_EXPECTED;
- pair_must_match: boolean true;
- source_anchor_must_match: boolean true;
- observed_disposition_must_equal_baseline: boolean true;
- finding_rule_id: exact FDR-001;
- finding_count_for_pair: integer 0;
- no_finding_scope: exact literal THIS_SOURCE_PAIR_ONLY.

A no-finding control therefore means zero FDR-001 findings scoped to this exact source pair. It does not mean the entire report has an empty finding array, and it does not mean a zero rule count across unrelated pairs.

**Prohibited-positive-claim assertion** — kind `PROHIBITED_CLAIM_EXPECTED`:

- kind: exact literal PROHIBITED_CLAIM_EXPECTED;
- pair_must_match: boolean true;
- baseline_disposition_must_be: exact literal REJECTED;
- claim_class_must_match: positive_fixture or positive_registration_path, exactly matching the case;
- finding_rule_id: exact FDR-002;
- finding_count_for_pair_and_claim: integer 1;
- finding_severity: exact ERROR;
- finding_disposition: exact FAIL.

This assertion is scoped to the exact rejected source pair and exact claim class. It does not create a positive fixture or registration path.

### 3.6 Cross-field and count invariants

1. case_id is recomputed from the exact F7.3 §5.2 identity tuple: domain PR01F-GENERATED-CASE-v1; ordered components case_group, evidence_type, source_type, claim_class (absent for the two FDR-001 groups), and source_matrix_blob_sha. The existing F7.3 tuple encoding is unchanged.
2. source_pair_key values must resolve to exactly one row in the pinned 56-pair matrix.
3. baseline_disposition and source_matrix_anchor must exactly match that row.
4. Mutation cases require group FDR001_DISPOSITION_MUTATION, synthetic_change non-null, claim_class null, expected_rule_ids exactly ["FDR-001"], expected_severity ERROR, expected_disposition FAIL, and the mutation assertion.
5. Unchanged controls require group FDR001_UNCHANGED_CONTROL, synthetic_change null, claim_class null, expected_rule_ids [], expected_severity null, expected_disposition NO_FINDING, and the unchanged-control assertion.
6. Prohibited claims require group FDR002_PROHIBITED_POSITIVE_CLAIM, synthetic_change exact positive-claim object, claim_class one of the two permitted values, expected_rule_ids exactly ["FDR-002"], expected_severity ERROR, expected_disposition FAIL, and the prohibited-claim assertion.
7. execution_state is always SPECIFIED. No manifest generation, commit or review may change it to EXECUTED or PASSED.
8. Exactly 56 mutation, 56 control and 110 prohibited-claim objects must exist, with 222 unique case IDs and no duplicate source-pair/group/claim-class tuple.
9. The two prohibited claim classes must occur exactly once for each of the 55 rejected pairs and never for the sole admitted conditional pair.
10. The manifest is invalid if any source pin or source row cannot be resolved exactly.

### 3.7 Manifest serialization

The manifest envelope contains exactly:

- manifest_schema: literal `pr01f.generated-case-manifest`;
- manifest_schema_version: integer 1;
- source_matrix_path:string;
- source_matrix_blob_sha:string;
- expected_case_count:integer 222;
- group_counts: object with exactly mutation:56, unchanged_control:56, prohibited_positive_claim:110;
- execution_state: literal SPECIFIED_ONLY;
- cases: array of the exact case objects above.

Sort cases by case_group rank (mutation=0, unchanged_control=1, prohibited_positive_claim=2), then evidence_type UTF-8 byte order, source_type UTF-8 byte order, then claim_class rank (null=0, positive_fixture=1, positive_registration_path=2), then case_id. JCS serializes the resulting object. The manifest contains no timestamp or environment metadata. This serialization rule defines a future manifest only; no manifest is generated by this document.

## 4. F74-03 — Severity attribution and TV-035/TV-038 reconciliation

### 4.1 Severity authority is unchanged

The controlling F2 assignments remain:

| Rule | F2 severity | Preserved interpretation |
|---|---|---|
| FDR-011 | ERROR | Its own invalidated/cross-snapshot authoritative-read trigger |
| FDR-014 | ERROR | False assertion that PR01-E passed while required gates remain blocked/not established |
| FDR-016 | REVIEW | Blocker removal/downgrade or continuity failure without accepted evidence |
| FDR-018 | REVIEW | Independent connection / failure to enlist the reader in the same RO-UoW |

Neither FDR-016 nor FDR-018 is promoted to ERROR. F5.1's separation of FDR-011 and FDR-018 read-side failure modes remains controlling.

### 4.2 TV-035 is interpreted as two independent trigger paths

The single F5 TV-035 row is retained as one vector identifier with two independently evaluated conditions:

**TV-035a — independent connection or reader not enlisted in the same RO-UoW**

- Rule: FDR-018 only, unless a separate FDR-011 trigger is independently present.
- Severity: REVIEW.
- Finding disposition: REVIEW_REQUIRED.
- Meaning: the concrete reader conformance claim is not established; an independent connection or missing same-UoW enlistment does not by itself prove cross-snapshot cache reuse.
- It must not be reported as FDR-011 solely because the connection is independent.

**TV-035b — cached authoritative value reused across snapshots, or read reused after logical snapshot invalidation**

- Rule: FDR-011; FDR-018 may also be reported only if its independent trigger is separately evidenced.
- Severity: ERROR for FDR-011.
- Finding disposition: FAIL.
- Meaning: authoritative read integrity is violated by cross-snapshot reuse or invalidated-snapshot reuse.
- Do not infer FDR-011 from an independent connection alone.

If both conditions are present, emit two findings with distinct rule identities and the same exact source anchor where appropriate. FDR-011 ERROR does not change FDR-018's REVIEW severity.

### 4.3 TV-038 and F6-TV-009d

**TV-038 — blocker removed/downgraded without accepted evidence**

- FDR-016 remains REVIEW / REVIEW_REQUIRED.
- A blocked claim remains blocked; loss of blocker continuity is not itself a false assertion that PR01-E passed.
- If the document additionally asserts PR01-E PASSED while any required GE-01/02/05/06/07/08/09/10 gate remains blocked or not established, independently emit FDR-014 ERROR / FAIL.

**F6-TV-009d — blocked disposition promoted without linked accepted evidence**

- Promotion without accepted evidence is FDR-016 REVIEW / REVIEW_REQUIRED.
- If and only if a normative gate is actually asserted PASSED while it remains blocked/not established, add FDR-014 ERROR / FAIL.
- The FDR-014 trigger is the false gate/exit assertion, not a severity escalation of FDR-016.

This preserves the F5/F6 conditional language while making the condition for ERROR explicit and attributable to the correct rule.

### 4.4 Minimal normative clarification proposal for F5

F5's compact TV-035 row says FDR-011 / FDR-018; FAIL, and its TV-038 row permits ERROR if disposition is promoted. Those shorthand outcomes are ambiguous when read without the detailed F6 split and F2 severities.

The minimum clarification proposed for the next normative F5 revision is:

- TV-035: “Independent connection or failure to enlist in the same RO-UoW => FDR-018 REVIEW / REVIEW_REQUIRED. Cross-snapshot or invalidated-snapshot authoritative-read reuse => FDR-011 ERROR / FAIL. Evaluate both independently.”
- TV-038: “Blocker removal/downgrade without accepted evidence => FDR-016 REVIEW / REVIEW_REQUIRED. If a required gate is asserted PASSED while still blocked/not established, additionally report FDR-014 ERROR / FAIL.”

This is a clarification proposal, not an amendment. F5, F2 and F6 are not modified by this addendum. A future normative F5 change requires its own explicitly reviewed document revision and source-pin update. Until then, checker design must apply the F2 severity authority and the narrower F6 conditions above; it must not apply the ambiguous shorthand as an unconditional ERROR for FDR-018 or FDR-016.

## 5. F74-04 — Verification state and no-match behavior

### 5.1 Authoritative query with no matching row

For F6-TV-006a, a complete authoritative query that returns no matching row produces:

- verification.state = UNVERIFIED;
- verification.basis = AUTHORITATIVE_QUERY;
- verification.query_complete = true;
- verification.matching_record_count = 0;
- verification.pass_permitted = false;
- a deterministic reason identifier such as NO_MATCHING_RECORD;
- no fabricated REJECTED or FAILED state;
- no PASS and no proof-of-absence claim.

This is a complete query result but an unverified proposition. The query's completeness does not transform an empty result into evidence that the subject is rejected or absent in every authoritative system.

### 5.2 Incomplete, failed and rejected cases

- Query unavailable, timed out, truncated or partial: query_complete=false, matching_record_count=null, state=REVIEW_REQUIRED unless a source contract explicitly identifies an operation failure; never PASS.
- Explicit authoritative rejection row: state=REJECTED, with source-backed disposition and exact subject identity.
- Definitive attempted operation failure under its own contract: state=FAILED. Missing input or no matching row is not a FAILED operation.
- Complete authoritative query with zero rows: state=UNVERIFIED, not REJECTED, not FAILED.
- Complete validated positive result: state may be PASS only for the exact scoped documentation proposition, subject to all other report gates.

### 5.3 Result aggregation

The top-level result is calculated only after validation and sorting:

1. Any structural/schema violation or any ERROR finding => result FAIL.
2. Otherwise, any REVIEW finding, verification state UNVERIFIED/REJECTED/FAILED/REVIEW_REQUIRED, required input not complete, unknown required coverage denominator, or unresolved required dependency => result REVIEW_REQUIRED.
3. PASS is permitted only when all required source inputs and anchors are complete and pin-matched; all required dimensions are complete; no ERROR or REVIEW finding exists; every required verification state is PASS; and no required claim remains blocked or unresolved.
4. INFO findings alone do not prevent documentation-consistency PASS if all required inputs and coverage are complete. INFO cannot prove runtime conformance or Evidence verification.
5. A complete authoritative no-match query forces REVIEW_REQUIRED through UNVERIFIED; it cannot be hidden by otherwise successful checks.
6. The top-level verification.state is selected by this strict precedence: FAILED, REJECTED, UNVERIFIED, REVIEW_REQUIRED, PASS. This precedence is only a summary ordering; individual observations retain their distinct states and reasons. It does not imply that FAILED and REJECTED mean the same thing.
7. The report's runtime_conformance remains NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER and pr01e_exit remains NOT_PASSED for every possible report result, including documentation-consistency PASS.

## 6. Updated deterministic acceptance matrix

| F7.4 finding | F7.5 closure |
|---|---|
| F74-01 — report serialization/invariants | Complete report schema v2, nested schemas, cross-field invariants, duplicate identity and exact array sort rules; byte-exact canonical example plus independently ordered finding/diagnostic arrays |
| F74-02 — 222-case payload/assertion schemas | Exact case, synthetic_change, vector_lineage, assertions and manifest schemas; per-group values and cross-field/count invariants; deterministic serialization |
| F74-03 — severity attribution | TV-035 split into independent FDR-018 REVIEW and FDR-011 ERROR paths; TV-038/F6-TV-009d preserve FDR-016 REVIEW and separately add FDR-014 ERROR only for false passed-gate assertion; normative clarification proposal recorded |
| F74-04 — UNVERIFIED state | Typed verification object distinguishes UNVERIFIED, REJECTED, FAILED, REVIEW_REQUIRED and PASS; no-match and aggregation semantics defined |

The 222 cases, all TV vectors and all F6 vectors remain SPECIFIED ONLY. No generated manifest, fixture, test result or implementation evidence is claimed.

## 7. Preserved source pins and non-goals

F7.5 changes no source pin, normative source or populated index. The following baseline remains controlling:

| Artifact | Blob SHA |
|---|---|
| F2 | feab094417b2fc341b482c5c12dd7ae3b152cf18 |
| F5 | c324c9723262463fd6fc95e3bdc41ed84e198802 |
| F5.1 | db15712a08ff35597e880b09dd415f630489e1b7 |
| F6 | 848c9824adac1a640d1f16c452f81558d887dc9d |
| F7.1 | b88e3b26273155f7265f668991be0ebe1fd06e44 |
| F7.2 | 152807d7895c30a01cad82386f819a4a714108ee |
| F7.3 | 35f0a2c0c3d71f2782e28408463bc0fdd115409a |
| F7.4 | 16aa6973c6c5e1906e8c158bbd171f203122853c |
| AUTH-31.5 | e572b909c1a945c97dbc06a97f7a99669d6c48c0 |
| v1 index | 8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb |

The observed v1 index's extra source_baseline properties remain a C02 structural ERROR under unchanged F2 v1 schema. F7.5 does not edit the index or widen the schema.

The 56 source-pair matrix, sole narrow Launch + native_host + exact execution.start_failed@1 conditional case, exact Launch association tuple task_id + execution_attempt_id, event-envelope-only host_session_id, exact evidence.registered@1 field set, storage_ref=null, rejected/failed/unverified distinction, and all AUTH-31.5 blockers remain unchanged.

No EvidenceType is approved for not_applicable. Evidence Record format/version authority, owner evidence, historical bytes, concrete RO-UoW adapter proof, and per-type Profile/Check allocation remain blocked. No runtime conformance evidence exists.

## 8. Conclusion and next step

F7.5 supplies the documentation-level closure proposal for F74-01 through F74-04. Its acceptance must be independently checked, especially:

1. byte-for-byte validity of Example A under RFC 8785 JCS, including literal UTF-8 non-ASCII characters and escaped newline bytes;
2. completeness of the report and generated-case schemas and all cross-field invariants;
3. exact 56 + 56 + 110 = 222 derivation and per-case F5/F6 lineage;
4. TV-035/TV-038/F6-TV-009d attribution against F2's unchanged severities;
5. preservation of UNVERIFIED for complete authoritative no-match;
6. source-pin integrity and unchanged PR01-E safety boundary.

The next permitted step is **PR01-F.7.6 — Independent Focused Acceptance Audit of F7.5**.

PR01-E Evidence verification exit gate remains **NOT PASSED**. No checker implementation, fixture generation/execution, test execution, CI/workflow change, runtime change, source/index mutation, Evidence admission, Profile/Check allocation, gate promotion, Executor activation, PR merge or Draft-state change is authorized. PR #102 must remain Open, Draft and unmerged.
