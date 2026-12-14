# PR01-F.7.61 — Normative Clarification Diff Packet for F5 TV-010 and F6-TV-007

- Workstream: WP01 / PR01-F
- Status: **PROPOSAL-ONLY SOURCE DIFF PACKET; F5 AND F6 UNCHANGED**
- Date: 2026-12-14
- Repository: `junctioner/local_agent`
- Working branch: `design/wp01-pr01-readiness-closure`
- Baseline HEAD: `d143a1ea37484a3ec9e265b50b39fbd88e34b55d`
- Change class: documentation-only proposal packet
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and strict boundary

This packet performs F7.61 from F7.59. It translates the already documented F7.7/F7.8 clarification decisions into minimal proposed edits for the two normative source documents:

1. F5 — disambiguate the legacy TV-010 expected result by separating disposition mutation from prohibited positive fixture/registration claims.
2. F6 — state the independent triggers and severities represented by F6-TV-007 without escalating FDR-018.

**This packet does not modify F5, F6, F2, or any index.** The text below is a proposed patch, not effective normative text. The proposals require an explicit source-revision decision before being applied to F5/F6. No checker implementation, fixture generation, test execution, CI change, runtime verification, gate promotion or PR merge is authorized.

## 2. Exact baseline pins

All sources were fetched from `design/wp01-pr01-readiness-closure`.

| Artifact | Path | Blob SHA |
|---|---|---|
| F2 authority catalog | `docs/PR01-F-2-TRACEABILITY-INDEX-SCHEMA-AND-CONTRACT-DRIFT-RULE-CATALOG.md` | `feab094417b2fc341b482c5c12dd7ae3b152cf18` |
| F5 normative vector catalog | `docs/PR01-F-5-TRACEABILITY-CONSISTENCY-CHECKER-SPECIFICATION-AND-TEST-VECTOR-DESIGN.md` | `c324c9723262463fd6fc95e3bdc41ed84e198802` |
| F6 supplemental vector review | `docs/PR01-F-6-INDEPENDENT-REVIEW-OF-TRACEABILITY-CHECKER-SPECIFICATION-AND-VECTOR-COVERAGE.md` | `848c9824adac1a640d1f16c452f81558d887dc9d` |
| F7.7 clarification source | `docs/PR01-F-7-7-EXAMPLE-VALIDITY-MUTATION-MAPPING-AND-VECTOR-CONSISTENCY-CLOSURE.md` | `90ba9691c143bc32f8057c53d9e0abf7d7477078` |
| F7.8 focused acceptance | `docs/PR01-F-7-8-INDEPENDENT-FOCUSED-ACCEPTANCE-AUDIT-OF-F7-7.md` | `f24667e69c37adb41d9042bb654a64d998f75229` |

F7.8 records a focused documentation acceptance of F7.7 and explicitly states that it does not amend F5/F6 or authorize implementation or test execution.

## 3. Proposal A — F5 TV-010 clarification

### 3.1 Existing source text

F5 §6.2 currently contains:

```text
| TV-010 | request/native_host changed to ADMITTED | FDR-001 + FDR-002; FAIL |
```

The one-line condition describes a disposition change. It does not state that a positive fixture or positive registration-path claim is also added. Under F2 §5.2, these are distinct triggers:

- FDR-001 ERROR: any of the 56 source pairs changes disposition without an approved AUTH-30.2 revision.
- FDR-002 ERROR: any positive fixture or positive registration path references one of the 55 rejected pairs.

Consequently, the existing TV-010 wording does not independently establish both triggers.

### 3.2 Proposed minimal replacement

Replace the single TV-010 row in F5 §6.2 with the following parent row and four explicitly isolated subcases:

```markdown
| TV-010 | Legacy parent: request/native_host disposition mutation and prohibited positive-claim cases; see TV-010a–TV-010d | Evaluate each isolated trigger below; the parent ID remains reserved for traceability |

| Subcase | Synthetic condition | Expected rule/result |
|---|---|---|
| TV-010a | Change request/native_host disposition from REJECTED to SYNTHETIC_ADMITTED; do not add a fixture or registration-path claim | FDR-001 ERROR / FAIL only |
| TV-010b | Keep the authoritative disposition REJECTED and add a positive fixture referencing request/native_host | FDR-002 ERROR / FAIL only |
| TV-010c | Keep the authoritative disposition REJECTED and add a positive registration path referencing request/native_host | FDR-002 ERROR / FAIL only |
| TV-010d | Combine the disposition mutation with an independently explicit positive fixture or positive registration-path claim | FDR-001 and FDR-002, each ERROR / FAIL on its own trigger |
```

The proposed subcase IDs are scoped under the existing TV-010 parent and do not consume or renumber any other TV identifier. The historical parent identifier remains reserved and traceable.

### 3.3 Required interpretation note proposed for F5 §6.2 or its immediately following explanatory text

```text
The 56 generic source-pair disposition mutations test FDR-001 only. They do not implicitly add a positive fixture or registration-path claim. Positive fixture and positive registration-path cases for rejected pairs test FDR-002 separately. A composite case may report both rules only when both triggers are independently present and independently evidenced. The unchanged authoritative baseline remains the control; a modified secondary copy cannot authorize a disposition change.
```

### 3.4 F5 traceability and compatibility constraints

- Preserve all existing identifiers TV-001 through TV-051.
- Preserve F5's existing vector ordering outside the replacement of the TV-010 row and its local explanatory note.
- Do not change the 56 isolated disposition mutation cases: they remain FDR-001 cases.
- Do not change the 110 prohibited-positive-claim cases: they remain FDR-002 cases.
- A composite TV-010d is a distinct combined scenario and must not be counted as one of the isolated 222 cases unless the future test inventory explicitly defines and accounts for it.
- Do not change FDR-001 or FDR-002 definitions, triggers, severity or result semantics.

## 4. Proposal B — F6-TV-007 clarification

### 4.1 Existing source text

F6 currently states:

```text
| F6-TV-007 | Independent connection, unenlisted reader and cross-snapshot cache reuse | FDR-018 blocks concrete conformance claim |
```

This combines three conditions with different evidentiary meanings. F2 §5.2 defines:

- FDR-011 ERROR: missing, unavailable, ambiguous, incomplete, unsupported or invalidated reads are treated as pass or proof of absence.
- FDR-014 ERROR: PR01-E exit is stated as passed while any required GE gate remains blocked/not established.
- FDR-018 REVIEW: documentation claims concrete adapter conformance from generic architecture language alone.

F6 must not convert an independent connection or unenlisted reader, by itself, into proof of cross-snapshot reuse or an FDR-011 trigger.

### 4.2 Proposed minimal replacement

Replace the F6-TV-007 row with:

```markdown
| F6-TV-007 | Evaluate independent connection, reader not enlisted in the same RO-UoW, and cross-snapshot/invalidated-snapshot reuse as separate trigger conditions | Independent connection or unenlisted reader => FDR-018 REVIEW / REVIEW_REQUIRED. Cross-snapshot or invalidated-snapshot read used as authoritative PASS/proof of absence => additionally FDR-011 ERROR / FAIL. A false PR01-E PASSED assertion while a required GE gate remains blocked/not established => additionally FDR-014 ERROR / FAIL. Evaluate each trigger independently; do not escalate FDR-018. |
```

### 4.3 Proposed explanatory note immediately after the F6 vector table

```text
An independent connection or reader not enlisted in the same RO-UoW, without separate evidence that an invalidated or cross-snapshot value was used as an authoritative positive result, triggers FDR-018 REVIEW only. Cross-snapshot cache reuse or an invalidated-snapshot read triggers FDR-011 ERROR only when the invalid value is treated as authoritative PASS or proof of absence, consistent with the exact F2 trigger. If both conditions are evidenced, report both findings at their respective F2 severities. FDR-014 applies only when a false PR01-E PASSED assertion is made while a required GE gate remains blocked or not established. FDR-018 remains REVIEW in every case.
```

### 4.4 F6 traceability and compatibility constraints

- Preserve identifier F6-TV-007; do not renumber any F6 vector.
- Preserve the existing vector count and vector-family organization.
- Do not create a new supplemental vector identifier in this proposal.
- Do not broaden FDR-011 to cover every independent connection or unenlisted reader.
- Do not promote FDR-018 from REVIEW to ERROR.
- Do not infer a false PR01-E PASSED assertion merely from a generic adapter-conformance claim.
- If independent non-enlistment and invalidated-read misuse are both evidenced, emit two independently supported findings; do not collapse the triggers.

## 5. Cross-source authority and semantic non-change review

| Concern | Controlling authority | Proposal effect |
|---|---|---|
| Source-pair disposition mutation | F2 FDR-001 | Clarifies vector trigger only; no change |
| Positive fixture/registration for rejected pair | F2 FDR-002 | Clarifies vector trigger only; no change |
| Invalidated/unavailable read used as PASS/proof of absence | F2 FDR-011 | Clarifies F6 vector interpretation only; no change |
| False PR01-E PASSED assertion with required GE gate blocked/not established | F2 FDR-014 | Clarifies F6 vector interpretation only; no change |
| Concrete adapter conformance asserted from generic architecture language | F2 FDR-018 | Remains REVIEW; no change |
| Runtime evidence verification | F2/F5/F6 scope boundaries and AUTH-31.5 | Remains outside documentation checker; no runtime claim |

The F7.7 proposal decomposition and F7.8 focused acceptance support the bounded interpretation. This packet does not create authority to change F2 or any AUTH-30/AUTH-31 source.

## 6. Mechanical acceptance checklist for a future source revision

A future authorized F5/F6 source revision must satisfy all of the following:

1. Re-fetch F2, F5, F6, F7.7 and F7.8 at the intended revision base; stop if any pinned blob SHA differs from §2 until the change is reviewed.
2. Apply only the replacement text in §§3.2–3.3 and §§4.2–4.3.
3. Preserve all pre-existing TV-001..TV-051 and F6-TV identifiers; no unrelated vector is renumbered or removed.
4. Confirm TV-010a yields FDR-001 only; TV-010b and TV-010c yield FDR-002 only; TV-010d yields both only when both triggers are independently present.
5. Confirm the unchanged baseline remains a non-finding control and the 56/110 case populations are not conflated.
6. Confirm independent connection / non-enlistment alone yields FDR-018 REVIEW / REVIEW_REQUIRED.
7. Confirm cross-snapshot or invalidated-read misuse yields FDR-011 ERROR / FAIL only when used as authoritative PASS/proof of absence.
8. Confirm false PR01-E PASSED with a required GE gate blocked/not established yields FDR-014 ERROR / FAIL independently.
9. Confirm FDR-018 remains REVIEW and F2's rule table is byte-for-byte unchanged.
10. Confirm no AUTH-30/AUTH-31 semantics, evidence admission, runtime behavior or gate status has changed.
11. Read back the revised F5/F6 source files, record their new blob SHAs and commit SHA, and perform a focused consistency review.

This packet itself has not executed those future-source-revision acceptance checks. No test vector was generated or executed.

## 7. Explicit non-effects and authorization boundary

This proposal does not:
- modify F2, F5, F6 or the populated traceability index;
- adopt TV-010a–TV-010d as effective normative identifiers;
- change the 56 disposition-mutation or 110 prohibited-positive-claim case definitions;
- change any FDR trigger, severity, disposition or gate rule;
- establish concrete database adapter or RO-UoW runtime conformance;
- execute tests, generate fixtures, modify CI or run Actions;
- admit Evidence, allocate Profile/Check IDs or authorize AUTH-31 implementation;
- change PR01-E Evidence Verification Exit from **NOT PASSED**;
- enable any Executor or set `execution_enabled=true`;
- merge, close or change the Draft state of PR #102.

## 8. Result and next step

**F7.61 proposal packet: COMPLETE within documentation-only, proposal-only scope.**

The F5 and F6 ambiguities now have exact minimal candidate text and a bounded future acceptance checklist. CF-02 is **proposal-ready but not normatively closed**: the F5/F6 files remain unchanged until a distinct source-revision decision is made and applied.

Next recommended work is **F7.62 — Coverage Denominator Continuation Checkpoint**. It will continue source-anchored atom reconciliation only, preserve unavailable owner/historical/runtime populations as UNKNOWN/BLOCKED, and avoid inventing a global denominator or coverage percentage.

---

**F7.61 disposition:** proposal packet only; F2/F5/F6/index unchanged; no implementation, test execution, CI, runtime verification, gate transition or PR state change authorized.
