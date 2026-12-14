# PR01-F.7.60 — Path A Index Migration Candidate Preview

- Workstream: WP01 / PR01-F
- Status: **CANDIDATE PREVIEW VERIFIED AGAINST CURRENT GITHUB BASELINE; NO INDEX OR NORMATIVE SOURCE MODIFIED**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Working branch: `design/wp01-pr01-readiness-closure`
- Baseline HEAD: `5f4e0feae2dc1423a53afad36f11b7984ea66bac`
- Change class: documentation-only candidate preview
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and boundary

This document performs the F7.59 / F7.60 next step: prepare a precise, non-mutating Path A candidate for reconciling the populated traceability index with the existing strict F2 version-1 contract.

**No migration has been applied.** The authoritative F2 document and populated index remain unchanged. This document records the exact proposed JSON-pointer removals, baseline pins, read-only comparison results, and acceptance checks for a separately authorized migration.

## 2. Exact baseline read from GitHub

All three artifacts were fetched from `design/wp01-pr01-readiness-closure` at baseline HEAD `5f4e0feae2dc1423a53afad36f11b7984ea66bac`.

| Artifact | Repository path | Blob SHA |
|---|---|---|
| F2 v1 schema/rule catalog | `docs/PR01-F-2-TRACEABILITY-INDEX-SCHEMA-AND-CONTRACT-DRIFT-RULE-CATALOG.md` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` |
| Populated v1 index | `docs/pr01f-traceability-index.v1.json` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` |
| Prior Path A decision packet | `docs/PR01-F-7-11-INDEX-SCHEMA-RECONCILIATION-DECISION-PACKET.md` | `d25be59bf6c1340824283b7068a5b4747cc6bb6f` |

F2 §3.1 states that v1 rejects unknown fields, records are lexicographically ordered by `trace_id`, and duplicate JSON object keys are invalid. F2 §3.2 defines the 15 record fields. F7.11 recommends Path A but explicitly leaves F2 and the populated index unchanged pending a separate migration.

## 3. Exact proposed before/after change

### 3.1 JSON Patch candidate

The complete proposed structural change is exactly these two RFC 6902-style remove operations:

```json
[
  { "op": "remove", "path": "/source_baseline/source_artifacts" },
  { "op": "remove", "path": "/source_baseline/expanded_sources" }
]
```

No other operation is part of Path A.

### 3.2 Before

The current `source_baseline` has four properties:

```json
{
  "branch": "design/wp01-pr01-e-auth-08-authorization-schema-closure",
  "reviewed_head": "ff15599072f006a2acfaf4a0be9d147cb6c4e2d8",
  "source_artifacts": [ /* 4 inventory rows */ ],
  "expanded_sources": [ /* 7 inventory rows */ ]
}
```

The two arrays contain 11 rows in total and 10 unique `(path, blob_sha)` pairs. The AUTH-31.5 source pin appears in both groups; this is the one duplicate pair.

### 3.3 After — candidate only, not written

```json
{
  "branch": "design/wp01-pr01-e-auth-08-authorization-schema-closure",
  "reviewed_head": "ff15599072f006a2acfaf4a0be9d147cb6c4e2d8"
}
```

The top-level index shape remains `schema`, `schema_version`, `source_baseline`, and `records`. The schema identifier remains `pr01f.traceability-index`; version remains `1`.

The `records` array is not edited, reordered, normalized, regenerated, or re-pinned.

## 4. Source-pin preservation comparison

The current index was parsed from the GitHub-fetched bytes. Its 11 inventory rows were compared as exact path/SHA pairs against the set derived from all record-level `source_artifact` + `source_revision` fields.

| Check | Observed result |
|---|---:|
| `source_artifacts` rows | 4 |
| `expanded_sources` rows | 7 |
| Total inventory rows | 11 |
| Unique inventory path/SHA pairs | 10 |
| Unique record-level path/SHA pairs | 10 |
| Inventory pairs absent from records | 0 |
| Record-level pairs absent from inventory | 0 |

All ten unique pairs are preserved by record-level fields. The candidate removes only the duplicate index-level inventory copies; it does not remove a unique source pin from the traceability graph.

The exact ten unique source path/SHA pairs are:

| Source artifact | Blob SHA |
|---|---|
| `docs/PR01-E-AUTH-30-2-EVIDENCE-SOURCE-PRODUCER-MATRIX-APPROVAL-PACKET.md` | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` |
| `docs/PR01-E-AUTH-30-3-EVIDENCE-ASSOCIATION-TUPLE-CLOSURE-APPROVAL-PACKET.md` | `2f1bff5d3eb8e13ee717762e9858b505b49941c4` |
| `docs/PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md` | `c2a553ac0138b3d8494a687698c66b2fb4e4b744` |
| `docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md` | `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` |
| `docs/PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md` | `1073c031189a64b0a81aaaadf5f259b85cc6490d` |
| `docs/PR01-E-AUTH-30-7-POSITIVE-NEGATIVE-BOUNDARY-FIXTURES-AND-TRACEABILITY-CLOSURE-APPROVAL-PACKET.md` | `84f368283da67eef3bff564662bb782a73adc6a1` |
| `docs/PR01-E-AUTH-31-2-15-OWNER-EVIDENCE-RESPONSE-INTAKE-AND-INDEPENDENT-ACCEPTANCE-REVIEW.md` | `d809f0ce36464fe1c2d2b7d62732f6ad32f631bf` |
| `docs/PR01-E-AUTH-31-3-1-EVIDENCE-RECORD-VERSION-AUTHORITY-AND-HISTORICAL-COMPATIBILITY-MATRIX-CLOSURE.md` | `a66eb20ca8f6156d6e83ff51c14e559dcbd1260e` |
| `docs/PR01-E-AUTH-31-4-5-POLICY-EVIDENCE-HISTORICAL-VERIFICATION-READINESS-CONSOLIDATION.md` | `0c809c33584bf38bbfaec540eb95523f33f03168` |
| `docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` |

## 5. Read-only structural comparison

The candidate was constructed in memory by cloning the fetched index and deleting only the two properties in §3.1. No GitHub write was issued for the index or F2.

| Invariant | Baseline | Candidate preview | Result |
|---|---:|---:|---|
| Top-level keys | 4 | 4, unchanged | PASS |
| `source_baseline` keys | 4 | 2: `branch`, `reviewed_head` | PASS — target shape |
| Schema identifier/version | v1 | v1, unchanged | PASS |
| Trace records | 117 | 117 | PASS |
| Unique `trace_id` | 117 | 117 | PASS |
| Lexicographic `trace_id` order | Preserved | Preserved | PASS |
| Parsed record content | Baseline | Deep-equal to baseline | PASS |
| Unique record-level source pins | 10 | 10, unchanged | PASS |
| Source matrix records | 56 | 56, unchanged | PASS |
| Source matrix dispositions | 55 REJECTED, 1 ADMITTED | Unchanged | PASS |
| Association records | 8 | 8, unchanged | PASS |

The eight association records retain their original identities and dispositions: launch remains the single `ADMITTED` association row, and the other seven remain `BLOCKED`. This preview makes no change to any source-pair disposition, association meaning, fixture classification, predicate, gate, or owner dependency.

The parsed-record equality check establishes semantic equality of the parsed record values in this candidate construction; it is not a claim that a migrated file has been written or that a future serializer will preserve byte formatting.

## 6. Migration acceptance checklist — future authorized step only

A separately authorized migration must perform and record all of the following before the candidate index can be accepted:

1. Re-fetch F2 and the index at the exact intended migration base; abort if either blob SHA differs from §2 unless the baseline is deliberately re-reviewed.
2. Apply only the two JSON-pointer removals in §3.1.
3. Preserve top-level keys, schema identifier/version, `source_baseline.branch`, and `source_baseline.reviewed_head`.
4. Validate UTF-8 JSON with duplicate object keys rejected.
5. Validate the complete F2 v1 field contract, including exact top-level and nested allowed properties, required fields, types, enums, full 40-character SHA fields, and unknown-field rejection.
6. Verify exactly 117 records, 117 unique trace IDs, and lexicographic trace-ID ordering.
7. Verify all 15 record fields and all record values are unchanged from the pinned baseline.
8. Verify the same ten unique source path/SHA pairs and zero missing/extra pairs.
9. Verify all 56 source-pair dispositions and all eight association records remain unchanged.
10. Verify all target/source references, anchors, blocker references and ordering remain unchanged.
11. Read the migrated index back from GitHub; record its new blob SHA and migration commit SHA.
12. Review any downstream documents that pin the old index blob SHA. Do not silently refresh those pins.
13. Complete a focused acceptance review before reconsidering checker handoff.

This preview has not executed the complete schema validator, a duplicate-key-rejecting parser, or the post-migration GitHub readback. Those remain acceptance steps for the actual migration.

## 7. Consequences and explicit non-effects

If later authorized and accepted, Path A will align the populated index with the existing strict F2 v1 schema without expanding F2. The index file's blob SHA will change because its bytes change; the ten source artifact blob SHAs will not.

This candidate does not:
- amend F2, F5, or F6;
- alter any source artifact or record-level source pin;
- change any of the 56 source-pair dispositions or eight association rows;
- close the global traceability denominator or claim-level coverage gaps;
- generate or execute the 222 checker cases or F6 vectors;
- implement the checker or modify CI;
- establish runtime conformance or owner evidence;
- change AUTH-31 implementation authorization;
- change PR01-E Evidence Verification Exit from **NOT PASSED**;
- enable any Executor or set `execution_enabled=true`;
- merge, close, or change the Draft state of PR #102.

## 8. Result and next step

**F7.60 candidate preview: COMPLETE within the non-mutating scope.** The exact two-field removal candidate is supported by the current fetched baseline; the record graph and source-pin comparison show no loss of unique source path/SHA coverage.

**CF-01 status:** migration candidate prepared; actual index migration remains pending separate explicit authorization and focused acceptance. The checker handoff is not unblocked by this preview alone.

Next recommended work is **F7.61 — Normative clarification diff packet**: prepare minimal proposal-only F5 TV-010 and F6-TV-007 amendments, with no change to F2 severity authority or AUTH-30/AUTH-31 semantics. F7.62 coverage-denominator work remains a separate unresolved design blocker.

---

**F7.60 disposition:** candidate only; F2 and populated index unchanged; no implementation, test execution, CI, runtime verification, or gate transition authorized.
