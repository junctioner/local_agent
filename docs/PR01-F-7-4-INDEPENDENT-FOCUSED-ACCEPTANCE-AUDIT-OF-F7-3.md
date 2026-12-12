# PR01-F.7.4 — Independent Focused Acceptance Audit of F7.3

- Workstream: WP01 / PR01-F
- Status: REVIEW COMPLETE — F7.3 ACCEPTANCE NOT PASSED
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Reviewed artifact: `docs/PR01-F-7-3-DETERMINISTIC-CONTRACT-AND-TRACEABILITY-CLOSURE.md`
- Reviewed F7.3 blob SHA: `35f0a2c0c3d71f2782e28408463bc0fdd115409a`
- Audit type: independent document, source-pin, byte-example and traceability review
- Change class: documentation-only; no implementation or test execution

## 1. Executive decision

**PR01-F.7.4 independent focused acceptance is complete. F7.3 acceptance: NOT PASSED.**

F7.3 materially improves the checker design:
- it supplies a byte-level tuple encoding and two correct Finding ID examples;
- it enumerates all 51 original TV rows and all 35 F6 vector/subcase rows;
- it defines top-level and nested report object shapes and array sort keys;
- it defines the 222-case count derivation and typed case identity;
- it detects that the current populated v1 index contains unauthorized nested properties under the unchanged F2 v1 contract.

However, the deterministic report contract and generated-case assertion contract remain incomplete, and some vector outcomes conflict with F2's controlling severity assignments and F5.1's accepted aggregation. The design cannot yet be handed to implementation without allowing different implementations to produce materially different report states or severity outcomes.

This is a bounded documentation-design deficiency. It does not alter AUTH-30/AUTH-31 domain decisions and does not authorize implementation.

## 2. Review baseline and revision integrity

The following pinned artifacts were fetched from the PR #102 head branch. Every observed blob SHA matched the F7.3 declared baseline or the previously controlling pin:

| Artifact | Expected blob SHA | Observed blob SHA | Result |
|---|---|---|---|
| F2 | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | MATCH |
| F3 | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | `3d23cd77015d1bd81a79095e4e83843035abd6a2` | MATCH |
| F5 | `c324c9723262463fd6fc95e3bdc41ed84e198802` | `c324c9723262463fd6fc95e3bdc41ed84e198802` | MATCH |
| F5.1 | `db15712a08ff35597e880b09dd415f630489e1b7` | `db15712a08ff35597e880b09dd415f630489e1b7` | MATCH |
| F6 | `848c9824adac1a640d1f16c452f81558d887dc9d` | `848c9824adac1a640d1f16c452f81558d887dc9d` | MATCH |
| F7 | `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea` | `6cc51e4f492d0cbbf283bd295ccf025bfdca4eea` | MATCH |
| F8 | `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf` | `b22260177b4ef6a6c63aebb0e5a1872d5a9036cf` | MATCH |
| F7.1 | `b88e3b26273155f7265f668991be0ebe1fd06e44` | `b88e3b26273155f7265f668991be0ebe1fd06e44` | MATCH |
| F7.2 | `152807d7895c30a01cad82386f819a4a714108ee` | `152807d7895c30a01cad82386f819a4a714108ee` | MATCH |
| AUTH-30.2 | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | `268d66b09634f47ea647f5e7e136bf2f8d25d4ac` | MATCH |
| AUTH-31.5 | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | MATCH |
| v1 index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | MATCH |

No reviewed source-pin drift was detected.

## 3. Independent verification results

### 3.1 Finding identity examples

Both F7.3 hexadecimal input streams were independently decoded and SHA-256 recomputed:
- Example A digest: `72d0c847a643631bedf871f3ec6f0df3d651dc1e9de9183061d9ac940fb18e1e` — MATCH.
- Example B digest: `99f81d8730326c2b9c134e40bca18270544f97bca435640940647a6fb2b03885` — MATCH.

The domain separator, component tags, UTF-8 byte lengths, absent-value encoding and displayed digest format are internally consistent in these two examples.

### 3.2 Vector inventory

| Inventory check | Observed | Result |
|---|---:|---|
| TV-001..TV-051 rows | 51 | PASS |
| Duplicate/missing TV identifiers | 0 | PASS |
| F6 primary and suffixed rows | 35 | PASS |
| Missing F6 identifier/subcase | 0 | PASS |
| Unexpected F6 identifier | 0 | PASS |
| 222-case arithmetic | 56 + 56 + 110 = 222 | PASS |

These are document inventory and arithmetic checks only. No generated fixture was materialized and no test was executed.

### 3.3 Actual v1 index reconciliation

The exact pinned v1 index was parsed:
- top-level keys: `schema`, `schema_version`, `source_baseline`, `records`;
- record count: 117;
- record objects: all 15 F2 record fields present;
- trace IDs: unique and strictly sorted;
- `source_baseline`: contains `branch`, `reviewed_head`, plus `source_artifacts` (4 entries) and `expanded_sources` (7 entries).

F2 v1 rejects unknown fields. F7.3 correctly classifies the two additional `source_baseline` arrays as C02 structural schema ERROR rather than silently expanding v1. This finding is correctly surfaced, not accepted as a conforming index. Until an explicitly approved schema revision and index migration exist, no downstream semantic positive may rely on this invalid index.

## 4. Findings requiring F7.5 remediation

### F74-01 — Canonical report schema still lacks byte-exact serialization examples and cross-field invariants

**Severity: BLOCKING / deterministic report contract**

F7.3 §4 defines the report's top-level and nested object fields, array order keys and JCS boundary. It does not supply the byte-exact JCS examples expressly required by F7.2, including:
- JSON null versus omitted field;
- escaping and non-ASCII text;
- nested finding and coverage objects;
- at least two independently ordered arrays;
- exact UTF-8 canonical output bytes.

The schema also omits cross-field invariants needed for independently identical reports:
- the exact mirror mapping between `finding.artifact` and `identity.artifact_path`, and between `finding.anchor` and `identity.artifact_anchor`;
- the allowed relationship among `coverage.covered`, `required`, `missing`, `complete` and `state`;
- the exact identity tuple used to detect duplicate diagnostics (the text says “duplicate diagnostic identity” but defines no diagnostic identity tuple);
- whether `diagnostic_id` is derived from phase/artifact/location/code or supplied by a deterministic rule key.

**Required correction:**
1. Add at least two byte-exact canonical report examples covering null, escaping, non-ASCII, nested objects and array sorting.
2. Define all cross-field invariants and exact mirror mappings.
3. Define diagnostic identity and duplicate handling.
4. Ensure every valid report object has exactly one canonical byte representation.

### F74-02 — Generated-case assertion and payload schema is not yet byte-/field-complete

**Severity: BLOCKING / reproducible 222-case generation**

F7.3 §5 defines the 222-case arithmetic, source-derived pair identity, case-ID tuple and broad group construction. It does not define exact field/type schemas for the nested `synthetic_change`, `assertions` and `vector_lineage` values. The three group descriptions remain prose-level assertions rather than a complete machine-comparable expected-result object.

For example, a future generator still has to decide:
- the exact keys and types inside mutation `synthetic_change`;
- the exact assertion object keys for expected FDR-001 finding/no-finding and FDR-002 claim detection;
- whether a no-finding control represents an empty finding array, a zero rule count, or a pair-scoped absence assertion;
- the exact F5 vector lineage for each generated pair and claim class;
- the required nullability and value domains for `expected_severity`, `expected_disposition`, `claim_class` and `synthetic_change`.

Those choices can produce different fixture manifests while using the same case ID.

**Required correction:**
1. Define exact nested schemas and allowed values for every generated payload field.
2. Define one canonical assertion shape for mutation, unchanged-control and prohibited-claim cases.
3. Define exact per-case vector lineage, including the F5 and F6 IDs.
4. Define byte-exact fixture serialization or a deterministic canonical serialization rule for the generated manifest.
5. Keep all 222 cases SPECIFIED ONLY.

### F74-03 — TV-035 and TV-038 severity attribution conflicts with F2/F5.1

**Severity: BLOCKING / normative severity consistency**

F2 assigns:
- FDR-011 = ERROR;
- FDR-016 = REVIEW;
- FDR-018 = REVIEW;
- FDR-014 = ERROR.

F5.1 explicitly records that FDR-011 and FDR-018 read-side failure modes were separated, and preserves the original FDR severity model.

F7.3 §6 nevertheless gives TV-035 (independent connection **or** cross-snapshot cache) a combined FDR-011/FDR-018 mapping with unconditional ERROR/FAIL. This is not valid for the independent-connection-only case: FDR-018 is REVIEW. F7.3 §7's F6-TV-007a/007b correctly allows REVIEW_REQUIRED or ERROR according to the actual assertion, so §6 and §7 are inconsistent.

F7.3 §6 also says TV-038's FDR-016 outcome becomes ERROR if a gate is promoted. FDR-016 remains REVIEW under F2. A false PR01-E PASSED assertion is separately FDR-014 ERROR. F6-TV-009d repeats the conditional ERROR wording without explicitly adding FDR-014 to the rule attribution.

**Required correction:**
1. Split TV-035 into independent-connection and cross-snapshot/invalidated-read conditions, preserving FDR-018 REVIEW and FDR-011 ERROR only when its own trigger is present.
2. Keep FDR-016 as REVIEW for blocker continuity loss/downgrade.
3. Add FDR-014 explicitly when a required gate is actually asserted PASSED while blocked/not established.
4. Reconcile F5's original TV-035/TV-038 expected outcomes through an explicit normative erratum or approved clarification; F7.3 must not silently override F2 severity.

### F74-04 — Report cannot represent the distinct UNVERIFIED state from F6-TV-006a

**Severity: BLOCKING / status semantics and machine report**

F6-TV-006a requires a complete authoritative query with no matching row to remain **Unverified; no PASS**. F5.1 and AUTH-31.5 require rejected, failed and unverified to remain distinct.

F7.3's Finding `disposition` permits only `FAIL`, `REVIEW_REQUIRED` or `INFO`. The report has no separate machine-readable verification/status field that can represent `UNVERIFIED` without collapsing it into failure, review or informational output. A prose `message` is not a substitute for a typed status value.

**Required correction:**
1. Add an explicit typed status field or a separate status object that preserves `UNVERIFIED` distinctly from `REJECTED`, `FAILED`, `REVIEW_REQUIRED` and `PASS`.
2. Define its interaction with final report result aggregation.
3. Preserve F6-TV-006a's no-PASS behavior without manufacturing a definitive failure or proof of absence.

## 5. Acceptance matrix

| F7.2 finding | F7.4 assessment |
|---|---|
| F72-01 — complete v1 index schema | SUBSTANTIALLY CLOSED; actual index conflict correctly identified as C02 ERROR |
| F72-02 — byte-exact finding identity | CLOSED; both digest examples independently match |
| F72-03 — canonical report schema and ordering | NOT CLOSED; byte-exact examples and cross-field invariants missing |
| F72-04 — deterministic 222-case generation | NOT CLOSED; nested payload/assertion schemas and exact lineage incomplete |
| F72-05 — individual vector traceability | INVENTORY CLOSED; severity attribution and status semantics still inconsistent |

The vector inventory being complete does not override the semantic findings in F74-03 and F74-04.

## 6. Preserved authority and safety boundaries

This audit changes no normative source, index, domain decision or source pin:
- F2 remains authoritative for all FDR definitions and severity assignments;
- F5 remains authoritative for the original TV catalogue, subject to explicit resolution of identified internal conflicts;
- F5.1 remains authoritative for aggregation and dependency blocking;
- F6 supplemental vectors remain specifications, not executed tests;
- the 56-pair source matrix remains unchanged, with only the narrow Launch + `native_host` + exact `execution.start_failed@1` conditional case;
- Launch Evidence association remains exactly `task_id + execution_attempt_id`;
- `host_session_id` remains event-envelope-only;
- `evidence.registered@1` remains exactly `evidence_type`, `source_type`, `evidence_digest`;
- `storage_ref=NULL`;
- rejected, failed and unverified remain distinct;
- no EvidenceType is approved for `not_applicable`;
- Evidence Record format/version authority, owner evidence, historical bytes, concrete RO-UoW adapter proof and per-type Profile/Check allocation remain blocked.

**PR01-E Evidence verification exit gate remains NOT PASSED.** No runtime conformance or Evidence verification claim is established.

## 7. Conclusion and next step

**F7.3 acceptance is NOT PASSED.** The four blocking findings F74-01 through F74-04 require a documentation-only remediation addendum.

The next permitted step is **PR01-F.7.5 — Report, Generated-Case and Severity-Consistency Closure**. It must address these four findings without changing F2/F5/F5.1/F6 semantics silently. Where F5's original expected outcome conflicts with F2's severity authority, the addendum must record the conflict and propose the smallest explicit normative clarification; it must not reclassify FDR-018 or FDR-016 as ERROR.

No checker implementation, generated fixture execution, test execution, CI/workflow change, runtime change, source/index mutation, Evidence admission, Profile/Check allocation, gate promotion, PR merge or Draft-state change is authorized. PR #102 must remain Open, Draft and unmerged.
