# PR01-F.2 — Traceability Index Schema and Contract Drift Rule Catalog

**Status:** Design artifact; documentation/CI specification only.  
**Workstream:** PR01-F — Contract Integration and CI Design.  
**Parent:** PR01-F.1 — Contract Integration Architecture and Traceability Model.  
**Target:** PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`.  
**Decision posture:** Preserve AUTH-30.2 through AUTH-30.7 and AUTH-31.5 exactly. No admission, profile, implementation, or gate status is widened.

---

## 1. Purpose

This document converts the PR01-F.1 traceability architecture into (a) a versioned documentation-index schema and (b) a deterministic catalog of contract-drift rules suitable for a later documentation-only CI implementation.

It does not claim that the index is already generated, that any rule is executable, or that runtime conformance has been tested. The schema below is a repository documentation format, not a runtime Evidence schema.

## 2. Authoritative source baseline

The following exact artifacts were read from the PR #102 head branch before this document was prepared. Their blob identifiers are the baseline revisions for this design snapshot.

| Source ID | Repository path | Blob SHA | Authority |
|---|---|---|---|
| SRC-302 | `docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md` | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | EvidenceType × source_type matrix and producer boundaries |
| SRC-303 | `docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md` | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` | Association tuple and event-envelope/manifest separation |
| SRC-304 | `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | `c2a553ac0138b3d8494a687698c66b2fb4e4b744` | Per-type authoritative record and metadata |
| SRC-305 | `docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md` | `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` | Digest domains, byte availability and privacy |
| SRC-306 | `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | `1073c031189a64b0a81aaaadf5f259b85cc6490d` | Predicate and status semantics |
| SRC-307 | `docs/PR01-E-AUTH-30-7-POSITIVE-NEGATIVE-BOUNDARY-FIXTURES-AND-TRACEABILITY-CLOSURE-APPROVAL-PACKET.md` | `84f368283da67eef3bff564662bb782a73adc6a1` | Fixture specifications and traceability ledger |
| SRC-308 | `docs/PR01-E-AUTH-30-8-PROFILE-CHECK-IDENTIFIER-ALLOCATION-READINESS-AUDIT.md` | `41d86d177ce974df07d1a4e306f874322a06d1d2` | Profile/Check allocation readiness; zero of eight Ready |
| SRC-315 | `docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Integrated contract disposition and PR01-E exit gate |
| SRC-F1 | `docs/PR01-F-1-CONTRACT-INTEGRATION-ARCHITECTURE-AND-TRACEABILITY-MODEL.md` | `25e6e0e08da303b23ea95c333ae3ed134bb1f3a2` | Traceability architecture and controlled vocabulary |

A source revision mismatch must be treated as drift requiring review. A blob SHA pins the bytes inspected; it does not establish that the source artifact is immutable or that its domain decision is independently approved beyond its recorded authority.

## 3. Traceability index schema

### 3.1 Format and version

- File format: UTF-8 JSON, one top-level object.
- Index schema identifier: `pr01f.traceability-index`.
- Index schema version: `1`.
- Encoding: standard JSON; duplicate object keys are invalid.
- Ordering: records sorted lexicographically by `trace_id`; arrays within a record retain declared order.
- Unknown fields: reject in schema version 1; a future schema revision must explicitly define compatibility.
- This is a design recommendation for a future documentation artifact. No index file is created by this document.

### 3.2 Required record fields

| Field | Type | Rule |
|---|---|---|
| `trace_id` | string | Stable unique ID; prefix `TR-`; never reused |
| `evidence_type` | enum/string | One of eight exact EvidenceTypes or `cross-cutting` |
| `source_type` | enum/string | One of seven exact source labels or `not-applicable` |
| `relationship_kind` | enum | `source`, `producer`, `authority`, `association`, `read-side`, `digest`, `predicate`, `fixture`, `ci-rule`, `gate` |
| `disposition` | enum | `ADMITTED`, `REJECTED`, `BLOCKED`, `NOT_READY`, `UNVERIFIED`, `NOT_APPLICABLE` |
| `source_artifact` | string | Exact repository-relative path |
| `source_revision` | string | Full 40-character Git blob SHA |
| `source_anchor` | string | Exact heading or stable table row reference |
| `target_artifact` | string/null | Linked repository-relative path, if any |
| `target_anchor` | string/null | Exact target heading/row, if any |
| `evidence_basis` | enum | `contract`, `implementation-proof`, `fixture-spec`, `test-result`, `owner-attestation` |
| `owner_role` | string/null | Functional role only; never invent a named person |
| `blocker_id` | string/null | Existing canonical blocker ID only; proposed labels remain provisional |
| `last_reviewed_revision` | string | Full 40-character commit SHA |
| `notes` | string | Short, factual explanation; no new normative decision |

### 3.3 JSON shape example

```json
{
  "schema": "pr01f.traceability-index",
  "schema_version": 1,
  "source_baseline": {
    "branch": "design/wp01-pr01-e-auth-08-authorization-schema-closure",
    "reviewed_head": "71e20bd355c94cc9ef99075307aec1837d6d01da"
  },
  "records": [
    {
      "trace_id": "TR-SOURCE-LAUNCH-NATIVE-HOST",
      "evidence_type": "launch",
      "source_type": "native_host",
      "relationship_kind": "source",
      "disposition": "ADMITTED",
      "source_artifact": "docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md",
      "source_revision": "268d66b09634f47ea647f5e7e136bf2f8d25d4ac",
      "source_anchor": "§3 Effective EvidenceType × source_type matrix / launch row",
      "target_artifact": "docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md",
      "target_anchor": "§2 launch row",
      "evidence_basis": "contract",
      "owner_role": "Launch Evidence contract owner",
      "blocker_id": "GE-01",
      "last_reviewed_revision": "71e20bd355c94cc9ef99075307aec1837d6d01da",
      "notes": "Admission is restricted to execution.start_failed@1; verification readiness remains blocked."
    }
  ]
}
```

The example is illustrative and is not a claim that this single record constitutes a complete index. In particular, `ADMITTED` describes only the exact narrow launch source/event relationship; it does not mean PR01-E is verification-ready.

### 3.4 Referential integrity

1. Every `source_artifact` and non-null `target_artifact` must exist at the indexed revision.
2. Every source/target anchor must resolve to a heading, named table, or explicit row key. Approximate prose matching is insufficient for normative links.
3. Every referenced source revision must be a full Git blob SHA and must match the fetched blob at the pinned revision.
4. `last_reviewed_revision` must identify the commit whose review checked the relationship; it is not a substitute for `source_revision`.
5. `ADMITTED` requires a source-backed exact authority reference. If any required edge is missing, the record must be `BLOCKED`, `NOT_READY`, or `UNVERIFIED` as appropriate.
6. A `REJECTED` record must not link to a positive fixture or executable positive path.
7. A `BLOCKED` record must carry a blocker reference or explicitly state that canonical blocker identity is unresolved.
8. The index must represent negative and blocked relationships, not only admitted paths; omission is not a disposition.

## 4. Initial traceability coverage baseline

The source matrix has eight EvidenceTypes and seven source labels (56 exact pairs). The current matrix has one narrow conditional admission and 55 rejected pairs. The launch/native_host row is not a general allowlist: it is limited to `execution.start_failed@1`.

| EvidenceType | native_host | firefox_extension | user_interaction | executor_observation | imported | mock | chatgpt_dom |
|---|---|---|---|---|---|---|---|
| request | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| policy | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| authorization | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| launch | ADMITTED* | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| runtime | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| result | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| mock | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |
| import | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED | REJECTED |

`ADMITTED*` means only launch + native_host + exact `execution.start_failed@1`, with the exact `task_id + execution_attempt_id` Evidence association. Event-envelope `host_session_id` is not a manifest association. This source admission remains NOT READY / BLOCKED for verification readiness.

Association baseline (AUTH-30.3):
- request, policy, authorization, runtime, mock and import: no physical Evidence association tuple admitted;
- launch: exact `task_id + execution_attempt_id` only for the special event case;
- result: no general tuple; narrow semantic Result reference only where the exact owning Result contract permits it, with no generalized cardinality or propagation rule.

Fixture baseline (AUTH-30.7):
- launch: one narrow positive fixture specification plus negative/boundary cases;
- all other EvidenceTypes: negative/boundary and non-substitution specifications only;
- all fixture descriptions remain documentation specifications, not executable tests or CI evidence.

## 5. Deterministic contract-drift rule catalog

### 5.1 Rule record model

Each rule has: `rule_id`, `severity`, `scope`, `trigger`, `required_evidence`, `failure_action`, and `false_positive_policy`. Rule IDs below are PR01-F-local identifiers; they do not allocate domain Profile/Check IDs.

Severity:
- `ERROR`: deterministic contradiction or unauthorized positive admission; CI must fail.
- `REVIEW`: unresolved/ambiguous change; CI must not pass silently and must require explicit review.
- `INFO`: inventory/coverage signal; never interpreted as gate passage.

### 5.2 Rules

| Rule ID | Severity | Scope | Deterministic trigger | Required behavior |
|---|---|---|---|---|
| FDR-001 | ERROR | Source matrix | Any of the 56 source pairs changes disposition without an approved AUTH-30.2 revision | Fail; report exact EvidenceType/source_type and before/after values |
| FDR-002 | ERROR | Positive admission | Any positive fixture or positive registration path references one of the 55 rejected pairs | Fail |
| FDR-003 | ERROR | Launch exception | Launch/native_host is generalized beyond exact `execution.start_failed@1` | Fail |
| FDR-004 | ERROR | Association | A physical tuple is introduced where AUTH-30.3 says none admitted | Fail |
| FDR-005 | ERROR | Launch tuple | Launch special case omits either `task_id` or `execution_attempt_id`, adds `result_id`, or promotes `host_session_id` into Evidence manifest | Fail |
| FDR-006 | ERROR | Event/manifest boundary | Event-envelope fields are copied to a manifest without exact owner-contract authority | Fail |
| FDR-007 | ERROR | Registration envelope | `evidence.registered@1` is documented with fields other than exactly `evidence_type`, `source_type`, `evidence_digest` | Fail |
| FDR-008 | ERROR | Storage/content | Documentation implies non-NULL `storage_ref` or raw content storage without approved contract revision | Fail |
| FDR-009 | ERROR | Digest domain | Request/task, authorization, policy, Evidence-content, or Result digest domains are equated or substituted | Fail |
| FDR-010 | ERROR | Status semantics | `REJECTED`, `failed`, and `unverified` are collapsed or used interchangeably | Fail |
| FDR-011 | ERROR | Unavailable reads | Missing, unavailable, ambiguous, incomplete, unsupported, or invalidated reads are treated as pass or proof of absence | Fail |
| FDR-012 | ERROR | Profile/Check | An unapproved Evidence Record format/version, Profile ID, Check ID, or version is introduced as authoritative | Fail |
| FDR-013 | ERROR | Fixture classification | A prose fixture specification is labeled executable test or test passed without runnable artifact and captured result | Fail |
| FDR-014 | ERROR | Gate state | PR01-E exit is stated as passed while any required GE gate remains blocked/not established | Fail |
| FDR-015 | REVIEW | Source references | Required source file, revision, heading, table, or row cannot be resolved | Block dependent claim; request review |
| FDR-016 | REVIEW | Blocker continuity | A blocker, owner role, or blocked disposition disappears or is downgraded without linked evidence and authorized decision | Block; require review |
| FDR-017 | REVIEW | Owner evidence | Named owner identity, retention duration, storage backend, deletion rule, or capability is asserted without source-backed attestation | Block; do not infer |
| FDR-018 | REVIEW | RO-UoW | Documentation claims concrete adapter conformance from generic architecture language alone | Block conformance claim |
| FDR-019 | REVIEW | Historical bytes | Digest string or current policy/catalog state is substituted for exact historical bytes | Block byte-level verification claim |
| FDR-020 | REVIEW | Result association | Result reference candidate is generalized to arbitrary result_id, many-to-many, or cross-task association | Block; require owning contract review |
| FDR-021 | REVIEW | Identifier scope | PR01-F-local trace/rule IDs are mistaken for domain Profile/Check/producer IDs | Block and correct namespace |
| FDR-022 | INFO | Coverage | Any EvidenceType/source pair, fixture family, blocker, or gate lacks a traceability record | Report coverage gap; no completeness claim |
| FDR-023 | INFO | CI layering | Documentation-consistency checks are reported as runtime conformance tests | Report category error; runtime gate remains open |

### 5.3 Rule evaluation algorithm

A future deterministic documentation checker should:

1. Load the index and validate the exact schema/version; reject duplicate JSON keys, duplicate `trace_id`, unknown enum values and malformed full SHAs.
2. Resolve every source and target artifact at its pinned revision; resolve exact anchors and row references.
3. Load the authoritative source/association matrices and compare all 56 source-pair dispositions and all eight association rows against the index.
4. Evaluate FDR-001 through FDR-014 as hard failures.
5. Evaluate FDR-015 through FDR-021 as blocking review findings; no affected positive claim may pass.
6. Emit FDR-022 and FDR-023 as coverage/category reports only.
7. Produce a machine-readable report containing rule ID, severity, artifact, anchor, trace_id, expected value, observed value and disposition.
8. Exit non-zero for any ERROR or unresolved REVIEW finding affecting an admission, association, predicate, fixture, or gate claim.
9. Never rewrite source documents, normalize ambiguous values, allocate domain IDs, or change an approval state automatically.

No parser implementation or workflow modification is included in PR01-F.2.

## 6. Current gate and blocker carry-forward

The authoritative integrated result remains:

- PR01-E Evidence verification exit gate: **NOT PASSED**.
- Contract consistency: reconciled at design level.
- Concrete authoritative read-side / RO-UoW adapter proof: **BLOCKED**.
- Historical bytes, retention and byte-level digest proof: **BLOCKED where required**.
- Owner-backed capability/retention evidence: **BLOCKED**.
- Evidence Record format/version authority: **BLOCKED**.
- Per-type executable Profile/Check identifiers: **not allocated; zero of eight EvidenceTypes Ready**.
- Executable fixtures and runtime/CI conformance: **NOT ESTABLISHED**.
- Launch narrow admission: retained, but **NOT READY / BLOCKED** pending independent observation and durable read-path proof.

The GE-01 through GE-10 gate identifiers in AUTH-31.5 remain the canonical gate references for this workstream. The B-EVID-* labels proposed in PR01-F.1 are tracking labels only and must not be treated as canonical blocker IDs unless reconciled with an authoritative blocker registry.

## 7. Security and non-goals

This document does not authorize:
- runtime or schema changes, migrations, API/event changes;
- Evidence Record format/version, Profile/Check, producer, or source identifiers;
- new source admission, association, predicate, or positive fixture;
- storage, retention, archive, encryption, deletion, scanning, redaction, or content ingestion implementation;
- Executor activation, production side effects, PR merge, or conversion of PR #102 from Draft;
- claiming PR01-E passed.

The index must contain references and contract metadata only. It must not contain secrets, raw Evidence payloads, user content, access tokens, or retained Evidence bytes.

## 8. PR01-F.2 acceptance criteria

PR01-F.2 is complete when:
1. The index schema and controlled vocabularies are fully specified.
2. The exact source artifact paths and blob SHAs inspected are recorded.
3. All 56 source-pair dispositions and eight association dispositions are represented without broadening.
4. The launch exception and Result reference caveat are explicit.
5. The rule catalog contains deterministic error, review and informational rules.
6. CI evaluation behavior is fail-closed and cannot silently turn ambiguity into admission.
7. Documentation checks and runtime conformance remain separate.
8. GE-01 through GE-10 and the PR01-E NOT PASSED result are carried forward.
9. The document is committed to the existing PR #102 Draft branch and read back from GitHub.
10. No runtime code, schema, workflow, PR state or merge state is changed.

## 9. Recommended next step

Proceed to **PR01-F.3 — Traceability Index Population and Coverage Reconciliation**. Populate the proposed index only from exact approved source artifacts, verify every anchor and all 56 source-pair/association dispositions, and report unresolved references as blockers. Do not implement the CI checker until the index and rule catalog have passed a separate design review.
