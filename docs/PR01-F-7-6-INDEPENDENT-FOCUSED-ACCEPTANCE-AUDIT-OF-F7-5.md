# PR01-F.7.6 — Independent Focused Acceptance Audit of F7.5

- Workstream: WP01 / PR01-F
- Status: REVIEW COMPLETE — F7.5 ACCEPTANCE NOT PASSED
- Date: 2026-12-12
- Target: PR #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Reviewed artifact: `docs/PR01-F-7-5-REPORT-GENERATED-CASE-AND-SEVERITY-CONSISTENCY-CLOSURE.md`
- Reviewed F7.5 blob SHA: `e0012986441e205bfc2e72c1f5141ec462af0eae`
- Audit type: independent focused schema, serialization, vector-semantics and source-pin review
- Change class: documentation-only; no implementation or test execution

## 1. Executive decision

**F7.5 independent focused acceptance is complete. F7.5 acceptance: NOT PASSED.**

F7.5 materially improves the design and addresses the four F7.4 findings in substantial part:

- It supplies a report schema v2, nested object definitions, cross-field mirrors, coverage invariants and explicit array ordering.
- Its Example A canonical JSON line parses successfully and independently reproduces the same object-key ordering and serialized text under the reviewed ASCII-key JCS ordering rules. The canonical line is 2,206 characters/bytes and has no trailing newline.
- It defines the 222-case manifest envelope, case fields, group-specific assertions, pair-scoped no-finding control semantics and a more careful per-group F5/F6 lineage table.
- It keeps FDR-011/FDR-014 as ERROR and FDR-016/FDR-018 as REVIEW.
- It introduces a typed verification state that distinguishes UNVERIFIED, REJECTED, FAILED, REVIEW_REQUIRED and PASS, and preserves the complete-authoritative-query/no-match behavior as UNVERIFIED.
- All reviewed source pins match the declared F7.5 baseline.

However, several remaining ambiguities prevent implementation handoff:

1. The canonical serialization example is not a schema-valid report object: it has zero rule summaries although the schema requires exactly 23, and its illustrative finding_id is not shown to satisfy the required deterministic Finding ID algorithm.
2. The generated mutation payload still does not define the exact finite disposition domain and pair-derived flip mapping. The field types alone do not determine one reproducible 56-case manifest.
3. F5 TV-010's FDR-001 + FDR-002 expectation remains in tension with F2's distinct FDR-001/FDR-002 triggers and F7.5's decision to keep the generic mutation group FDR-001-only.
4. F6-TV-007a/007b's conditional ERROR wording remains unreconciled with the unchanged F2 severity authority; F7.5 resolves TV-035 but does not close the corresponding F6 wording.
5. The new diagnostic ID algorithm lacks a byte-exact tuple encoding contract.

These are bounded design defects. No implementation or test execution is authorized.

## 2. Review baseline and revision integrity

The following exact artifacts were fetched from the PR #102 head branch. Every observed blob SHA matches the expected baseline:

| Artifact | Expected blob SHA | Observed blob SHA | Result |
|---|---|---|---|
| F2 | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` | MATCH |
| F5 | `c324c9723262463fd6fc95e3bdc41ed84e198802` | `c324c9723262463fd6fc95e3bdc41ed84e198802` | MATCH |
| F5.1 | `db15712a08ff35597e880b09dd415f630489e1b7` | `db15712a08ff35597e880b09dd415f630489e1b7` | MATCH |
| F6 | `848c9824adac1a640d1f16c452f81558d887dc9d` | `848c9824adac1a640d1f16c452f81558d887dc9d` | MATCH |
| F7.3 | `35f0a2c0c3d71f2782e28408463bc0fdd115409a` | `35f0a2c0c3d71f2782e28408463bc0fdd115409a` | MATCH |
| F7.4 | `16aa6973c6c5e1906e8c158bbd171f203122853c` | `16aa6973c6c5e1906e8c158bbd171f203122853c` | MATCH |
| AUTH-31.5 | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | MATCH |
| v1 index | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | `8b9f877a79a088bc7982dd9d2091e8c9a4f02eeb` | MATCH |

F7.5 itself was read back at blob SHA `e0012986441e205bfc2e72c1f5141ec462af0eae`, matching the reviewed target. No source-pin drift was detected.

PR #102 remains Open, Draft and unmerged at the time of this audit. The audit does not change that state.

## 3. Independent verification results

### 3.1 Report schema and canonical example

The F7.5 report schema v2 declares the top-level properties, nested finding/coverage/inventory/rule-summary/diagnostic/blocked-claim schemas, mirror invariants, coverage arithmetic and array sort keys.

The Example A canonical JSON text was independently parsed. The object-member keys were recursively checked in canonical order; the resulting serialization matched the exact one-line text in the document. The sample preserves literal UTF-8 non-ASCII characters and JSON null values, and its embedded newline is represented by the JSON escape sequence. No trailing newline is present in the canonical line.

This confirms the byte-ordering example itself is internally consistent for its current ASCII property names. It does not establish that the sample is a schema-valid report, nor does it substitute for an RFC 8785 implementation test.

### 3.2 222-case inventory and lineage

The declared count remains arithmetically correct:

- 56 disposition mutations;
- 56 unchanged controls;
- 55 rejected source pairs × two prohibited claim classes = 110;
- total 222.

The revised lineage table is more accurate than the earlier draft: it does not falsely assign TV-010 to every mutation case and does not pretend TV-031 describes positive-registration-path cases. The exact F5 rule IDs and F6 supplemental vector IDs are identified for each case group.

No generated manifest was created, and no fixture or test was executed.

### 3.3 Verification-state semantics

The new typed state distinguishes the five required values. In particular, a complete authoritative query with zero matching rows is UNVERIFIED, with matching_record_count=0 and pass_permitted=false. The document expressly forbids converting that state into proof of absence, REJECTED or FAILED.

The state definitions are materially clearer than F7.3's message-only representation. Remaining aggregation questions are recorded below.

## 4. Findings requiring F7.7 remediation

### F76-01 — Example A is not a schema-valid report object

**Severity: BLOCKING / canonical report fixture validity**

F7.5 §2.5 calls Example A a normative serialization fixture. However, §2.3 requires exactly one rule summary for each of FDR-001 through FDR-023. Example A contains:

```json
"rule_summaries": []
```

That violates the schema's own exact cardinality rule. The example also uses finding_id `F-EXAMPLE-1`, while §2.3 requires finding_id to be derived from the exact F7.3 Finding ID identity encoding and SHA-256 procedure. The example does not provide a valid derived value or explicitly declare the sample to be a deliberately schema-invalid serialization-only fragment.

**Required correction:**

1. Make Example A a fully schema-valid report: include exactly 23 ordered rule summaries, with finding_count consistent with the sample findings and valid vector_ids/coverage_state values.
2. Replace the illustrative finding_id with the correctly derived value for its exact identity tuple, or explicitly label the sample as a serialization-only fragment that is not a report fixture. The preferred correction is a valid report fixture.
3. Independently verify the completed example's schema constraints and canonical bytes.

### F76-02 — Generated mutation values and pair-specific flip mapping remain underspecified

**Severity: BLOCKING / deterministic 222-case generation**

F7.5 §3.3 now correctly says that before/after values are pair-derived rather than globally hardcoded. However, it defines the fields only as strings and describes after as “the alternate synthetic disposition selected by the FDR-001 single-field mutation for that pair.” It does not define:

- the exact normalized disposition vocabulary for the source matrix (including how the one narrow Launch/native_host conditional allowance is represented);
- the exact normalization from AUTH-30.2's source text (“Reject” / “Allow only for execution.start_failed@1”) into the manifest's baseline_disposition value;
- the exact deterministic after value for each baseline class;
- the exact invariant that proves the after value is the unique alternate value and changes only the selected source pair;
- the finite allowed values for baseline_disposition and synthetic_change.before/after.

This leaves a generator to invent the actual mutation mapping, so two implementations could produce different manifests while satisfying the current prose.

**Required correction:**

1. Define the exact normalized enum, for example REJECTED and ALLOWED_CONDITIONAL, and map each exact AUTH-30.2 cell to one value without changing source authority.
2. Define the exact mutation function for each enum value (REJECTED → the specified synthetic positive disposition; ALLOWED_CONDITIONAL → REJECTED), with the synthetic positive value clearly distinguished from an approved admission.
3. State that before must equal the normalized pinned matrix value and after must equal exactly the output of that finite mapping.
4. Recompute the expected FDR rule set for each mutation case from F2 triggers; do not assume the FDR-001 rule alone if another independent trigger is present.

### F76-03 — F5 TV-010 and generated mutation lineage need an explicit normative reconciliation

**Severity: BLOCKING / F5-F2 vector consistency**

F2 defines FDR-001 as any unauthorized disposition change among the 56 source pairs. F2 defines FDR-002 as a positive fixture or positive registration path referencing one of the 55 rejected pairs.

F5 TV-010 describes request/native_host changed to ADMITTED and expects FDR-001 + FDR-002. F7.5 §3.4 deliberately does not map TV-010 onto the generic generated mutation group because that group asserts only a single disposition mutation and expects FDR-001. That separation is sensible, but F7.5 does not record the required normative clarification to the existing F5 TV-010 row.

The current source text can therefore still be read as making a disposition mutation alone trigger FDR-002, even though F2's FDR-002 trigger requires a positive fixture or positive registration path. The ambiguity affects expected finding sets and the exact per-case lineage.

**Required correction:**

1. Record a minimal F5 clarification proposal: TV-010 must specify whether the synthetic condition also introduces a positive fixture/registration-path claim. If it does, identify that second synthetic claim explicitly; if it does not, its expected rule must follow the F2 FDR-001 trigger only.
2. Keep the generic 56 mutation cases isolated to FDR-001 unless a separate FDR-002 trigger is deliberately included in that case.
3. Preserve a separate exact TV-010 lineage case for its final clarified composite condition.
4. Do not silently change F2 or F5 in F7.7.

### F76-04 — F6-TV-007a/007b conditional ERROR language remains unresolved

**Severity: BLOCKING / severity authority consistency**

F2 assigns FDR-018 severity REVIEW. F7.5 correctly says an independent connection or failure to enlist the reader in the same RO-UoW maps to FDR-018 REVIEW / REVIEW_REQUIRED.

However, F6-TV-007a and F6-TV-007b state that FDR-018 blocks the conformance claim and allow REVIEW_REQUIRED or ERROR according to whether the document asserts proven conformance. F7.5 reconciles TV-035 but does not explicitly resolve this separate F6 wording. F2's FDR-014 ERROR trigger is specifically a false PR01-E PASSED assertion while required gates remain blocked/not established; it is not a general severity override for every proven-conformance statement.

**Required correction:**

1. Preserve FDR-018 as REVIEW for its independent connection / non-enlistment trigger.
2. Define the exact condition under which an ERROR is additionally emitted, and identify the controlling FDR rule. If the condition is a false PR01-E PASSED claim while required gates remain blocked/not established, attribute ERROR to FDR-014.
3. If F6 intended a broader false-conformance claim to be ERROR, record that as a normative F6/F2 conflict and propose a minimal explicit clarification; do not promote FDR-018 to ERROR.
4. Apply the same interpretation to F6-TV-007a, 007b and 007c without changing F2 severities.

### F76-05 — Diagnostic ID derivation is not byte-exact

**Severity: BLOCKING / deterministic diagnostic identity**

F7.5 §2.3 introduces diagnostic identity tuple (phase, artifact, location, code) and domain `PR01F-DIAGNOSTIC-v1`, then says to use UTF-8 component byte lengths and SHA-256. It does not define:

- component tags and exact component order in the encoded stream;
- length-field width and byte order;
- absent/null versus empty-string encoding for artifact and location;
- domain separator framing;
- exact diagnostic ID prefix and hexadecimal format.

The phrase “UTF-8 component byte lengths” is insufficient to produce one byte-exact digest.

**Required correction:**

Reuse the existing F7.3 PR01F-TUPLE-v1 encoding with a separately versioned diagnostic domain and explicitly assigned component tags, or define a complete new encoding table with exact bytes, lengths, endianness, null/absent distinction, prefix and digest format. Include at least one independently recomputable diagnostic ID example.

## 5. Acceptance matrix

| F7.4 finding | F7.6 assessment |
|---|---|
| F74-01 — canonical report schema and byte examples | SUBSTANTIALLY IMPROVED; schema and canonical text supplied, but the example is not schema-valid and diagnostic ID encoding is incomplete |
| F74-02 — 222 generated-case schemas | SUBSTANTIALLY IMPROVED; object/assertion/lineage shapes supplied, but disposition domain and exact mutation mapping remain incomplete |
| F74-03 — severity attribution | PARTIALLY CLOSED; TV-035/TV-038 improved, but TV-010 and F6-TV-007a/b conflicts remain |
| F74-04 — UNVERIFIED state | SUBSTANTIALLY CLOSED; typed state and complete no-match semantics supplied; no-match cannot become PASS |

F7.5 is not ready for implementation handoff. The five findings F76-01 through F76-05 are blocking.

## 6. Preserved authority and safety boundaries

This audit changes no normative source, index, domain decision or source pin:

- F2 remains authoritative for all FDR definitions and severities.
- F5 remains authoritative for the original TV catalogue until an explicit reviewed clarification is accepted.
- F5.1 remains authoritative for aggregation and dependency blocking.
- F6 supplemental vectors remain specifications, not executed tests.
- The 56 source-pair matrix remains unchanged; only the narrow Launch + native_host + exact execution.start_failed@1 conditional case is allowed.
- Launch Evidence association remains exactly task_id + execution_attempt_id.
- host_session_id remains event-envelope-only.
- evidence.registered@1 remains exactly evidence_type, source_type and evidence_digest; storage_ref remains NULL.
- Rejected, failed and unverified remain distinct.
- No EvidenceType is approved for not_applicable.
- Evidence Record format/version authority, owner evidence, historical bytes, concrete RO-UoW adapter proof and per-type Profile/Check allocation remain blocked.

The populated v1 index's extra source_baseline properties remain a C02 structural ERROR under unchanged F2 v1 schema. No index or schema mutation is authorized.

**PR01-E Evidence verification exit gate remains NOT PASSED.** No runtime conformance or Evidence verification claim is established.

## 7. Conclusion and next step

**F7.5 acceptance is NOT PASSED.** F7.5 substantially closes the four F7.4 gaps but leaves five deterministic-contract and normative-consistency blockers.

The next permitted step is **PR01-F.7.7 — Example Validity, Mutation Mapping and Remaining Vector-Consistency Closure**. It must resolve F76-01 through F76-05 without silently changing F2/F5/F5.1/F6 or any AUTH-30/AUTH-31 decision.

No checker implementation, generated fixture materialization, test execution, CI/workflow change, runtime change, source/index mutation, Evidence admission, Profile/Check allocation, gate promotion, Executor activation, PR merge or Draft-state change is authorized. PR #102 must remain Open, Draft and unmerged.
