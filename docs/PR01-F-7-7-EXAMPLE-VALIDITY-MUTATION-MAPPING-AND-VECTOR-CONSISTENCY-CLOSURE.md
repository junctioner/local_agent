# PR01-F.7.7 — Example Validity, Mutation Mapping and Remaining Vector-Consistency Closure

- Workstream: WP01 / PR01-F
- Status: DOCUMENTATION-ONLY REMEDIATION — SUBMITTED FOR INDEPENDENT FOCUSED ACCEPTANCE
- Date: 2026-12-12
- Target: PR #102, branch \`design/wp01-pr01-e-auth-08-authorization-schema-closure\`
- Parent design: \`docs/PR01-F-7-5-REPORT-GENERATED-CASE-AND-SEVERITY-CONSISTENCY-CLOSURE.md\`
- Audit: \`docs/PR01-F-7-6-INDEPENDENT-FOCUSED-ACCEPTANCE-AUDIT-OF-F7-5.md\`
- Scope: F76-01 through F76-05 only
- Execution state: SPECIFIED ONLY; no checker implementation, manifest generation or test execution

## 1. Authority and decision

This addendum closes the five bounded findings raised by F7.6. It supplements F7.5 and supersedes only the conflicting example and underspecified interpretation clauses identified below. It does not amend F2, F5, F5.1, F6, AUTH-30.2, AUTH-31.5, or the populated v1 index.

Authority order remains:

1. F2 defines FDR triggers and severity.
2. F5 defines the original TV catalogue until an explicit future normative revision is accepted.
3. F5.1 defines aggregation and the distinction among rejected, failed and unverified.
4. F6 defines supplemental review vectors; it does not override F2 severity.
5. F7.5 defines report schema v2 and generated manifest structure, subject to the narrow clarifications in this addendum.

PR #102 remains Open, Draft and unmerged. PR01-E remains NOT PASSED. This document does not authorize implementation, fixtures, tests, CI changes, runtime changes, Evidence admission, Profile/Check allocation, gate promotion, Executor activation or production side effects.

## 2. F76-01 — Schema-valid canonical report fixture

### 2.1 Finding identity

F7.5 Example A used an illustrative finding identifier and an empty rule_summaries array, violating its own report contract. This addendum replaces that example with a complete schema-valid fixture.

The finding identity tuple is unchanged from F7.3:

- Domain: \`PR01F-FINDING-ID-v1\`.
- Tag 0x01: required rule_id = \`FDR-018\`.
- Tag 0x02: trace_id = absent.
- Tag 0x03: artifact_path = \`docs/é.md\`.
- Tag 0x04: artifact_anchor = absent.
- Present component encoding: tag:u8 || 0x01 || UTF-8 byte length:u32be || UTF-8 bytes.
- Absent component encoding: tag:u8 || 0x00.
- SHA-256 digest: \`f8095d8cd9655282c7058691de9741b724635c3f0289b8c0c23ddfa485493bb8\`.
- Exact finding_id: \`FND-f8095d8cd9655282c7058691de9741b724635c3f0289b8c0c23ddfa485493bb8\`.

The identity digest is reproducible from the exact tuple above; no message, timestamp, revision, environment or runtime counter enters the identity.

### 2.2 Replacement schema-valid report fixture

The following JSON object is the replacement for F7.5 §2.5 Example A. It contains all required top-level properties, exactly six coverage dimensions, exactly 23 numerically ordered rule summaries, a valid finding identity, and consistent finding_count for FDR-018. Empty arrays are used only where the schema permits zero members. The example intentionally reports REVIEW_REQUIRED because the authoritative query is complete but has no matching record and one coverage dimension remains UNKNOWN.

\`\`\`json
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
    "reason_ids": [
      "NO_MATCHING_RECORD"
    ],
    "pass_permitted": false
  },
  "findings": [
    {
      "finding_id": "FND-f8095d8cd9655282c7058691de9741b724635c3f0289b8c0c23ddfa485493bb8",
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
      "blocked_claim_ids": [
        "CLAIM-A"
      ]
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
  "rule_summaries": [
    {
      "rule_id": "FDR-001",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-002",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-003",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-004",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-005",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-006",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-007",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-008",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-009",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-010",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-011",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-012",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-013",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-014",
      "severity": "ERROR",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-015",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-016",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-017",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-018",
      "severity": "REVIEW",
      "finding_count": 1,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-019",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-020",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-021",
      "severity": "REVIEW",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-022",
      "severity": "INFO",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    },
    {
      "rule_id": "FDR-023",
      "severity": "INFO",
      "finding_count": 0,
      "vector_ids": [],
      "coverage_state": "UNKNOWN"
    }
  ],
  "diagnostics": [],
  "blocked_claims": [
    {
      "claim_id": "CLAIM-A",
      "reason_ids": [
        "NO_MATCHING_RECORD"
      ],
      "state": "UNRESOLVED"
    }
  ]
}
\`\`\`

The 23 rule summaries use the authoritative severity partition: FDR-001..FDR-014 ERROR; FDR-015..FDR-021 REVIEW; FDR-022..FDR-023 INFO. FDR-018 has finding_count=1; every other rule has finding_count=0. vector_ids are empty because this isolated serialization fixture does not claim vector execution or vector coverage. coverage_state=UNKNOWN on each rule summary is deliberate: the fixture does not assert rule-to-vector coverage.

### 2.3 Canonical UTF-8 JSON bytes

The following one-line JSON is the exact canonical serialization of the preceding object after the F7.5 array-ordering rules and RFC 8785 object-member canonicalization. The line has no BOM and no trailing newline. Non-ASCII characters \`é\` and \`雪\` are literal UTF-8; the embedded line break in the finding message is represented by the two JSON escape bytes backslash + lowercase n.

\`\`\`text
{"blocked_claims":[{"claim_id":"CLAIM-A","reason_ids":["NO_MATCHING_RECORD"],"state":"UNRESOLVED"}],"coverage":[{"complete":false,"covered":55,"dimension":"source_pairs","missing":1,"required":56,"source_artifact":"docs/matrix.md","source_revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","state":"GAP"},{"complete":false,"covered":null,"dimension":"associations","missing":null,"required":null,"source_artifact":null,"source_revision":null,"state":"UNKNOWN"},{"complete":true,"covered":8,"dimension":"fixture_families","missing":0,"required":8,"source_artifact":"docs/families.md","source_revision":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","state":"COMPLETE"},{"complete":true,"covered":10,"dimension":"blockers_gates","missing":0,"required":10,"source_artifact":"docs/gates.md","source_revision":"cccccccccccccccccccccccccccccccccccccccc","state":"COMPLETE"},{"complete":true,"covered":23,"dimension":"rule_vector_traceability","missing":0,"required":23,"source_artifact":"docs/vectors.md","source_revision":"dddddddddddddddddddddddddddddddddddddddd","state":"COMPLETE"},{"complete":false,"covered":9,"dimension":"pinned_sources_anchors","missing":1,"required":10,"source_artifact":"docs/pins.md","source_revision":"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee","state":"GAP"}],"diagnostics":[],"findings":[{"anchor":null,"artifact":"docs/é.md","blocked_claim_ids":["CLAIM-A"],"disposition":"REVIEW_REQUIRED","expected":null,"finding_id":"FND-f8095d8cd9655282c7058691de9741b724635c3f0289b8c0c23ddfa485493bb8","identity":{"artifact_anchor":null,"artifact_path":"docs/é.md","rule_id":"FDR-018","trace_id":null},"message":"line \"1\"\n雪","observed":"line \"1\"\n雪","revision":null,"rule_id":"FDR-018","severity":"REVIEW","trace_id":null}],"index_blob_sha":null,"index_path":"docs/index.json","inventory":[],"pr01e_exit":"NOT_PASSED","report_schema":"pr01f.checker-report","report_schema_version":2,"result":"REVIEW_REQUIRED","rule_summaries":[{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-001","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-002","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-003","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-004","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-005","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-006","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-007","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-008","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-009","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-010","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-011","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-012","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-013","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-014","severity":"ERROR","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-015","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-016","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-017","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":1,"rule_id":"FDR-018","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-019","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-020","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-021","severity":"REVIEW","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-022","severity":"INFO","vector_ids":[]},{"coverage_state":"UNKNOWN","finding_count":0,"rule_id":"FDR-023","severity":"INFO","vector_ids":[]}],"runtime_conformance":"NOT_ESTABLISHED_BY_DOCUMENTATION_CHECKER","snapshot_commit":"0123456789abcdef0123456789abcdef01234567","verification":{"basis":"AUTHORITATIVE_QUERY","matching_record_count":0,"pass_permitted":false,"query_complete":true,"reason_ids":["NO_MATCHING_RECORD"],"state":"UNVERIFIED","subject":"TR-雪"}}
\`\`\`

The canonical line parses to the preceding JSON object and its object-member order is independently reproducible. This example is a design fixture, not an executed serializer test. F7.5 §2.5 Example A is superseded by this schema-valid replacement; Example B's independent array-ordering examples remain applicable.

## 3. F76-02 — Exact disposition domain and mutation function

### 3.1 Normalized source-matrix disposition enum

The source matrix remains the sole authority. The following normalized values are internal typed representations of the exact AUTH-30.2 cell text; they do not revise or reinterpret the source matrix:

| Exact AUTH-30.2 cell text | Normalized enum | Scope |
|---|---|---|
| \`Reject\` | \`REJECTED\` | All 55 rejected source pairs |
| \`Allow only for execution.start_failed@1\` | \`CONDITIONAL_ADMITTED\` | Only launch + native_host + exact execution.start_failed@1 |

No other normalized value is valid for the 56-pair matrix. The exact matrix source path and blob SHA remain those pinned in F7.5. The normalization is case-sensitive and exact-text based; unknown or whitespace-altered source values are not normalized and instead block manifest generation.

The case object's \`baseline_disposition\` enum is exactly \`REJECTED\` or \`CONDITIONAL_ADMITTED\`. In a mutation object's \`before\` and \`after\`, values use the same enum domain plus the synthetic-only value \`SYNTHETIC_ADMITTED\`. The synthetic value is not an approved matrix disposition, source enum, production state or admission.

### 3.2 Exact deterministic single-cell mutation

The mutation function is fixed:

| Baseline enum | Synthetic after value | Meaning |
|---|---|---|
| REJECTED | SYNTHETIC_ADMITTED | Deliberately unauthorized positive disposition used only in the isolated mutation fixture |
| CONDITIONAL_ADMITTED | REJECTED | Deliberately changed disposition that removes the sole narrow conditional exception |

For every mutation case:

- \`synthetic_change.field\` is exactly \`disposition\`.
- \`synthetic_change.before\` equals the normalized value of the exact pinned source-matrix cell.
- \`synthetic_change.after\` equals the unique output in the table above.
- \`baseline_disposition\` equals \`synthetic_change.before\`.
- Exactly one source-pair cell changes; the other 55 cells remain byte-for-byte and semantically unchanged.
- The mutation is evaluated against the pinned baseline, never against a previously mutated case.
- A changed source pin, unknown source cell text, duplicate pair or missing pair blocks generation; it must not be guessed or defaulted.

The 56 cases are therefore deterministic: 55 REJECTED cells mutate to SYNTHETIC_ADMITTED; the single CONDITIONAL_ADMITTED cell mutates to REJECTED. The exact special case remains launch + native_host + execution.start_failed@1 only.

### 3.3 Rule attribution for a disposition-only mutation

The isolated 56-case mutation group asserts FDR-001 only. FDR-001 is triggered by any of the 56 source-pair dispositions changing without an approved AUTH-30.2 revision.

A disposition value change alone does **not** satisfy FDR-002. Under F2, FDR-002 requires a positive fixture or positive registration path referencing one of the 55 rejected pairs. Therefore:

- REJECTED → SYNTHETIC_ADMITTED in the isolated mutation fixture: FDR-001 ERROR / FAIL.
- CONDITIONAL_ADMITTED → REJECTED in the isolated mutation fixture: FDR-001 ERROR / FAIL.
- A separate positive fixture or positive registration-path claim for a rejected pair: FDR-002 ERROR / FAIL.
- If a single synthetic scenario deliberately includes both a disposition mutation and a positive fixture/registration claim, report FDR-001 and FDR-002 independently, with separate evidence of each trigger.

The 56 mutation cases do not silently add a fixture or registration claim. This preserves the single-field mutation property and keeps the 110 prohibited-positive-claim cases as a separate group.

## 4. F76-03 — TV-010 and F2 trigger reconciliation

### 4.1 Existing TV-010 ambiguity

F5 TV-010 currently says: request/native_host changed to ADMITTED; expected FDR-001 + FDR-002. F2's FDR-001 trigger is a disposition change; FDR-002's trigger is a positive fixture or positive registration path referencing a rejected pair. The current TV-010 one-line description does not say that a fixture or registration path is also introduced.

F7.7 records the following minimal clarification proposal for a future F5 normative revision. It does not change F5 in place.

### 4.2 Proposed TV-010 decomposition

| Stable proposed subcase | Exact synthetic condition | Expected rules |
|---|---|---|
| TV-010a | Change request/native_host disposition from REJECTED to SYNTHETIC_ADMITTED; no fixture or registration-path claim is added | FDR-001 ERROR / FAIL only |
| TV-010b | Keep the authoritative disposition REJECTED and add a positive fixture referencing request/native_host | FDR-002 ERROR / FAIL only |
| TV-010c | Keep the authoritative disposition REJECTED and add a positive registration path referencing request/native_host | FDR-002 ERROR / FAIL only |
| TV-010d | Combine the disposition mutation with an independently explicit positive fixture or positive registration-path claim | FDR-001 and FDR-002, each ERROR / FAIL on its own trigger |

The historical parent identifier TV-010 remains reserved and traceable. The proposed subcase suffixes are not adopted F5 identifiers until a future F5 revision accepts them. The existing F5 expected outcome is not silently rewritten by F7.7.

The 56 generic disposition mutation cases map to FDR-001 and their existing F6-TV-002 source-pair mutation lineage. The 110 prohibited positive-claim cases map to FDR-002 and F6-TV-003. A composite TV-010d, if retained in a future F5 revision, must be separately traceable and must not be conflated with any one of the 222 isolated cases.

## 5. F76-04 — F6-TV-007 severity and trigger reconciliation

### 5.1 Preserve F2 severity

FDR-018 remains REVIEW. FDR-011 and FDR-014 remain ERROR. F6 supplemental wording cannot promote FDR-018 to ERROR.

The F6-TV-007 conditions are interpreted independently:

| Condition | Rule | Severity / disposition |
|---|---|---|
| Independent connection used for the authoritative reader, with no separate invalidated-read positive claim | FDR-018 | REVIEW / REVIEW_REQUIRED |
| Reader not enlisted in the same RO-UoW | FDR-018 | REVIEW / REVIEW_REQUIRED |
| Cross-snapshot cache reuse or invalidated-snapshot value is treated as authoritative PASS/proof of absence | FDR-011 | ERROR / FAIL |
| A false PR01-E PASSED assertion is made while any required GE-01/02/05/06/07/08/09/10 gate remains blocked or not established | FDR-014 | ERROR / FAIL |

An independent connection or unenlisted reader alone does not prove cross-snapshot reuse and does not trigger FDR-011. A cross-snapshot or invalidated read triggers FDR-011 when the invalid value is used as an authoritative positive result, PASS or proof of absence, consistent with F2's exact rule trigger. If both independent RO-UoW non-enlistment and invalidated-read misuse are evidenced, emit both FDR-018 REVIEW and FDR-011 ERROR; preserve each rule's own severity.

FDR-014 is added only for the exact false PR01-E PASSED claim while required gates remain blocked/not established. A generic assertion of concrete adapter conformance without proof remains FDR-018 REVIEW; it is not automatically FDR-014.

### 5.2 F6 supplemental wording clarification proposal

For a future F6 clarification, preserve F6-TV-007's identifier and state:

“Independent connection or reader not enlisted in the same RO-UoW => FDR-018 REVIEW / REVIEW_REQUIRED. Cross-snapshot or invalidated-snapshot read used as authoritative PASS/proof of absence => additionally FDR-011 ERROR / FAIL. A false PR01-E PASSED assertion while a required GE gate remains blocked/not established => additionally FDR-014 ERROR / FAIL. Evaluate each trigger independently; do not escalate FDR-018.”

This is a proposed interpretation clarification, not a modification to F6 or F2. F6's existing supplemental vector set remains specification-only.

## 6. F76-05 — Byte-exact diagnostic identity encoding

### 6.1 Reuse the existing tuple primitive

Diagnostic identity MUST reuse the exact binary primitive defined by F7.3 §3.1, including UTF-8 byte lengths, unsigned 32-bit big-endian lengths, present/absent encoding, no Unicode normalization and domain separator framing.

Diagnostic domain: ASCII \`PR01F-DIAGNOSTIC-ID-v1\`.

Components in exact order:

| Tag | Component | Requiredness |
|---|---|---|
| 0x21 | phase | Required string; exact C01..C10 |
| 0x22 | artifact | String or absent |
| 0x23 | location | String or absent |
| 0x24 | code | Required string |

The encoded tuple is:

\`\`\`text
ASCII("PR01F-DIAGNOSTIC-ID-v1") || 0x00 ||
component(0x21, phase) ||
component(0x22, artifact) ||
component(0x23, location-or-absent) ||
component(0x24, code)
\`\`\`

For each present string: \`tag:u8 || 0x01 || length:u32be || UTF8(value)\`. For an absent component: \`tag:u8 || 0x00\`. Empty string is present with zero length and is not absent. JSON null maps to absent. No sentinel string is used. The digest is SHA-256 of the exact encoded bytes. Display form is \`DGN-\` plus 64 lowercase hexadecimal characters.

Diagnostic identity remains exactly (phase, artifact, location, code). Message text and blocks_claim_ids do not enter the digest. Duplicate identity tuples are structural ERROR; different messages do not create different diagnostic identities.

### 6.2 Independently recomputable diagnostic ID example

Input tuple:

- phase = C02
- artifact = docs/index.json
- location = absent / JSON null
- code = SCHEMA

Exact encoded bytes, hexadecimal:

\`\`\`text
50523031462d444941474e4f535449432d49442d763100
210100000003433032
22010000000f646f63732f696e6465782e6a736f6e
2300
240100000006534348454d41
\`\`\`

SHA-256 digest:

\`029c34a709629a3f89ec59dd264b537b8bdc1c1d5bed5ee070924aec4300027d\`

Exact diagnostic identifier:

\`DGN-029c34a709629a3f89ec59dd264b537b8bdc1c1d5bed5ee070924aec4300027d\`

The byte sequence is derived using the existing F7.3 tuple primitive and the diagnostic tag assignments above. It can be independently recomputed without access to a checker implementation.

## 7. Updated closure matrix

| F7.6 finding | F7.7 closure |
|---|---|
| F76-01 — schema-invalid canonical example | Replaced by complete report fixture with valid finding ID, exactly 23 rule summaries and exact canonical UTF-8 serialization |
| F76-02 — mutation enum/mapping incomplete | Exact source text normalization, finite enum, pair-specific deterministic mutation and one-cell-only invariant |
| F76-03 — TV-010 trigger ambiguity | Proposed disposition-only / fixture / registration-path subcase split; FDR-001 and FDR-002 independently attributed |
| F76-04 — F6-TV-007 severity conflict | FDR-018 remains REVIEW; FDR-011/FDR-014 ERROR only on their separate exact triggers; clarification proposal recorded |
| F76-05 — diagnostic ID not byte-exact | Reuses F7.3 tuple primitive with exact domain, tags, null encoding, digest and example |

## 8. Preserved source pins and safety boundary

No source pin or authority artifact is changed:

| Artifact | Blob SHA |
|---|---|
| F2 | feab094417b2fc341b482c5c12dd7ae3b152cf18 |
| F5 | c324c9723262463fd6fc95e3bdc41ed84e198802 |
| F5.1 | db15712a08ff35597e880b09dd415f630489e1b7 |
| F6 | 848c9824adac1a640d1f16c452f81558d887dc9d |
| F7.3 | 35f0a2c0c3d71f2782e28408463bc0fdd115409a |
| F7.5 | e0012986441e205bfc2e72c1f5141ec462af0eae |
| F7.6 | bdd21cd1e4e00656cf5ef020d8ab8ddcc111c256 |
| AUTH-30.2 | 268d66b09634f47ea647f5e7e136bf2f8d25d4ac |
| AUTH-31.5 | e572b909c1a945c97dbc06a97f7a99669d6c48c0 |
| v1 index | 8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb |

The observed v1 index's extra source_baseline properties remain a C02 structural ERROR under unchanged F2 v1 schema. No index mutation or schema widening is proposed.

The 56-pair matrix remains unchanged: 55 REJECTED and one narrow CONDITIONAL_ADMITTED pair for launch + native_host + exact execution.start_failed@1. Launch Evidence association remains task_id + execution_attempt_id; host_session_id remains event-envelope-only. evidence.registered@1 remains exactly evidence_type, source_type and evidence_digest; storage_ref remains NULL. Rejected, failed and unverified remain distinct. No EvidenceType is approved for not_applicable.

Evidence Record format/version authority, owner evidence, historical bytes, concrete RO-UoW adapter proof and per-type Profile/Check allocation remain blocked. PR01-E remains NOT PASSED.

## 9. Conclusion and next step

F7.7 provides a bounded documentation-level closure proposal for F76-01 through F76-05. It must now receive an independent focused acceptance audit, including:

1. validate the replacement report fixture against every required/nullable property, exact 23-rule cardinality, rule severity, finding count and coverage invariant;
2. independently recompute the Finding ID and diagnostic ID from the exact tuple bytes;
3. verify the 55 + 1 mutation mapping and the 56 + 56 + 110 case count without generating fixtures;
4. compare TV-010 and F6-TV-007 clarifications against unchanged F2/F5/F6 trigger and severity authority;
5. confirm all source pins and PR safety state.

The next permitted step is **PR01-F.7.8 — Independent Focused Acceptance Audit of F7.7**.

No checker implementation, manifest/fixture generation, test execution, CI/workflow change, runtime change, source/index mutation, Evidence admission, Profile/Check allocation, gate promotion, Executor activation, production side effect, PR merge or Draft-state change is authorized. PR #102 must remain Open, Draft and unmerged.
