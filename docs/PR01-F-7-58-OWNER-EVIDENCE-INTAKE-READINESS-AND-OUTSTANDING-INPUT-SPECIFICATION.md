# PR01-F.7.58 — Owner Evidence Intake Readiness and Outstanding Input Specification

- Workstream: WP01 / PR01-F
- PR: #102 — `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Baseline HEAD before this document: `7af015acf2bb4714c3604fb283efa63107717c9e` (F7.57)
- Date: 2026-12-12
- User-selected evidence search scope: repository code and documentation only (scope A)
- Change class: documentation-only intake specification
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Purpose and disposition

F7.57 reconciled the currently available repository evidence and found no repository-only basis to close OSD-01, OSD-02, OSD-03, PRJ-02, LA-01, EP-09 or EP-10. F7.58 converts the existing F7.46/F7.49 requirements and AUTH-31.2.14 request into a practical intake specification.

This document:
- identifies the functional owner role(s) that must author or attest each input, without inventing a person, team name or organizational assignment;
- defines the minimum submission contents and provenance needed for review;
- provides bounded response templates and a practical submission method;
- states the acceptance checks, stop conditions and downstream effects;
- avoids asking owners to create new runtime capabilities, schemas, fields, APIs, storage, or implementation artifacts.

**Disposition: INTAKE-READY — SPECIFICATION ONLY. No owner evidence is received or accepted by creating this document.** All underlying dependencies remain at their prior status until an attributable submission is received and independently reviewed.

## 2. Governing rules

1. Existing approved contracts and scope are authoritative. This intake does not amend AUTH-30.2, AUTH-30.3, AUTH-31, M2.7.3 or any approved predicate.
2. Each owner must cite an existing source, exact clause/section, immutable repository commit/release or controlled artifact identity, and the boundary for which the response is valid.
3. A response may identify an existing contract and explain that no additional source exists. It must not fill a gap by proposing a new field, event, relationship, owner, reader, API or storage mechanism.
4. The owner role classifications below are functional role descriptions from F7.46/F7.49, not evidence that a particular individual or team has been assigned.
5. Scope acceptance is separate from implementation existence, runtime conformance and implementation authorization.
6. No response is inferred from silence, a PR request comment, a document authored by the requester, or an un-attributed repository commit.
7. A submission can be marked RECEIVED / NOT VERIFIED before acceptance. Only an independent review can mark it ACCEPTED — SCOPE ONLY or another evidence state defined by F7.49.

## 3. Intake package register

| Package | Required author / decision roles | Required submission | Current need |
|---|---|---|---|
| EP-09A / OSD-01 | Authoritative event-catalogue / lifecycle-contract owner for P-14 | Finite P-14 required event identity inventory | Required; not received |
| EP-09B / OSD-02 | Event-schema / causality-contract owner, aligned to OSD-01 | Finite P-14 causal-reference field and relationship inventory | Required; not received |
| EP-09C / OSD-03 | Evidence-registration contract owner; coordinate with event owner | Finite P-16 Evidence registration relation inventory | Required; not received |
| LA-01 / AUTH-31.2.14 | Host Launch Adapter contract owner and Host implementation/evidence owner | O-01..O-07 response with source/evidence, or bounded owner declaration | Required; response not received |
| EP-10 / PRJ-02 | All affected Projection/source contract owners | Exact independent Projection use proposal and explicit cross-owner decision, only if such use is actually proposed | Conditional; no distinct use admitted |
| EP-01..EP-08 / R1-R8 | Relevant record, ledger, transaction, hash-profile, adapter and RO-UoW owner roles identified in F7.46 | Implementation/source and conformance packages | Not an immediate intake request; downstream of owner-scope gates and explicit implementation authorization |

One package may be delivered as a single consolidated artifact only if each independent inventory has a clearly separated section, author/authority, source anchors, and explicit disposition. Combining the documents does not combine their acceptance decisions: OSD-01, OSD-02 and OSD-03 must each be independently assessed.

## 4. EP-09A — OSD-01: finite P-14 required event identity inventory

### Responsible role

The owner of the authoritative event catalogue and/or lifecycle contract that governs the P-14 Launch lifecycle membership. If those responsibilities are split, both source owners must identify their respective authority and reconcile the final finite list. This is a functional role, not a named assignee.

### Minimum submission

1. Owner role and basis of authority over the cited event/lifecycle contract.
2. Exact source repository/document, immutable commit or controlled revision, and exact clause/section.
3. A finite list of already-authoritative event identity values. Include schema/version pairing only where the existing source defines it.
4. For each identity: source anchor, applicability to the already-approved P-14 clause, and the existing producer/authority if defined by the source.
5. Explicit list or explanation of considered but excluded/non-required identities, with source basis.
6. Explicit statement that the list is complete for the stated P-14 scope and revision, or a bounded statement of what remains unknown.

### Acceptance checks

- Every identity is already authorized by the existing event catalogue and applicable approved predicate.
- The inventory is finite and bounded; “all relevant events” is not acceptable.
- No event is inferred from implementation convenience, timestamps, adjacency, common task IDs, projection cursors or generic lifecycle expectations.
- No new event identity, schema version, producer permission or payload field is proposed.
- Source revision conflicts and missing owner authority are resolved before acceptance.

### Response template

```text
Package: EP-09A / OSD-01
Disposition: EXISTS — SOURCE-ANCHORED INVENTORY | UNKNOWN / NOT VERIFIED
Owner role:
Authority basis:
Repository / controlled source:
Immutable commit / revision:
Exact clause / section:
Finite required event identities:
  - <existing identity> — <existing version if specified> — <source anchor> — <P-14 applicability>
Explicit exclusions / non-required identities and source basis:
Completeness boundary:
Known conflicts / limitations:
Owner attestation date:
```

No identity is to be supplied from memory or inferred where the authoritative source does not define it.

## 5. EP-09B — OSD-02: finite P-14 causal-reference inventory

### Responsible role

The owner of the authoritative event schema and causal-reference/relationship contract for the event identities accepted under OSD-01. If schema and lifecycle causality are owned separately, both roles must reconcile the inventory. OSD-02 must use the same event identity/source revision baseline accepted for OSD-01.

### Minimum submission

1. Owner role and authority basis for causal semantics.
2. Exact authoritative source, immutable revision and clause/section.
3. Finite list of each existing causal-reference field/relationship, including:
   - owning event identity and schema version;
   - exact field or contract-defined relation name;
   - source and target identity semantics;
   - nullability, optionality and conditional applicability as already defined;
   - exact source anchor.
4. Explicit exclusions and explanation of why they are not causal references under the contract.
5. Explicit completeness boundary and known limitations.

### Acceptance checks

- Every edge is explicitly defined by an existing contract.
- Source and target semantics are unambiguous and aligned to OSD-01.
- Timestamps, event ordering, adjacency, shared task IDs, transaction membership and Projection links are not substituted for explicit causal references.
- No field, edge, nullability rule or relationship is invented.
- No unbounded phrase or mismatched schema revision remains.

### Response template

```text
Package: EP-09B / OSD-02
Disposition: EXISTS — SOURCE-ANCHORED INVENTORY | UNKNOWN / NOT VERIFIED
Owner role:
Authority basis:
Aligned OSD-01 source/revision:
Causality/schema source and immutable revision:
Exact clause / section:
Finite causal-reference inventory:
  - Owning event identity/version:
    Field / relation:
    Source identity semantics:
    Target identity semantics:
    Nullability / conditionality:
    Source anchor:
Explicit exclusions and source basis:
Completeness boundary:
Known conflicts / limitations:
Owner attestation date:
```

A causal-reference list cannot be accepted independently of a verified event identity baseline.

## 6. EP-09C — OSD-03: finite P-16 Evidence registration relation inventory

### Responsible role

The owner of the authoritative Evidence registration contract under the existing AUTH-30.3/M2.7.3 scope, coordinated with the owner of the relevant event identity/schema. Evidence persistence/adapter owners may identify existing implementation sources, but their implementation claims do not replace the registration contract owner's authority.

### Minimum submission

1. Owner role and authority basis for Evidence registration semantics.
2. Exact existing registration contract/source, immutable revision and clause/section.
3. Finite registration fields and relationships, including:
   - existing registration event identity and schema version;
   - existing producer authority;
   - immutable Evidence identity binding;
   - exact fields/relations and their source anchors;
   - explicit conditionality and exclusions.
4. Explicit mapping between the Evidence record and its registration event, limited to relations already defined by the approved contract.
5. Explicit statement of unsupported or unresolved registration cases.

### Acceptance checks

- Only already-approved fields and relationships are included.
- Event-envelope fields do not automatically become Evidence manifest fields or registration permission.
- `content_digest` is not equated with `evidence_digest`.
- `storage_ref=NULL` remains as already decided unless a separate explicit authorized decision changes it.
- No Evidence format/version/profile/check authority, storage reference, producer permission or relation is invented.
- The inventory is finite and tied to an immutable authoritative source revision.

### Response template

```text
Package: EP-09C / OSD-03
Disposition: EXISTS — SOURCE-ANCHORED INVENTORY | UNKNOWN / NOT VERIFIED
Owner role:
Authority basis:
Registration contract source and immutable revision:
Exact clause / section:
Existing registration event identity/version:
Existing producer authority:
Finite Evidence registration fields/relationships:
  - Evidence identity:
    Registration event binding:
    Existing field/relation:
    Conditionality:
    Source anchor:
Explicit exclusions:
Digest semantics and storage_ref treatment (cite existing source):
Completeness boundary:
Known conflicts / limitations:
Owner attestation date:
```

OSD-03 is independently assessed; neither OSD-01 nor OSD-02 acceptance implies its acceptance.

## 7. LA-01 — Host Launch Adapter O-01..O-07 response

### Responsible roles

- Host Launch Adapter contract owner;
- Host implementation/evidence owner for the actual deployed Host boundary.

Do not infer or invent a named individual/team from repository history. The existing AUTH-31.2.14 request is the controlling questionnaire and acceptance standard. Reuse that document; do not create a second competing O-01..O-07 definition.

### Submission options

**Option A — EXISTS — EVIDENCED:** answer O-01 through O-07 using the complete requirements in AUTH-31.2.14 §3–§4, including exact repository and immutable commit/release/deployment identity, actual OS API call-boundary observation, independent durability, post-session re-read, exact task/attempt binding, crash/concurrency behavior, retention/format authority and read-only verification boundary.

**Option B — DOES NOT EXIST — OWNER DECLARATION:** explicitly state the implementation/deployment boundary, which O-01..O-07 do not exist, any partial/prototype capability and why it is not production authority, reviewed evidence basis, accountable owner role/identity and date.

**Option C — UNKNOWN / NOT VERIFIED:** identify exactly which implementation/deployment surfaces and evidence cannot be inspected or attributed.

### Acceptance checks and prohibitions

- A source pointer alone is insufficient; actual call-boundary and observation behavior must be demonstrated.
- The event `execution.start_failed@1`, Audit hash-chain integrity, SQLite atomicity, PID absence, process enumeration, process-name matching, caller/Extension assertions, imported logs and reconstructed records are not independent OS-call observation proof.
- A bounded no-capability declaration closes only the factual existence question inside its stated boundary; it does not close LA-01, authorize a replacement design or permit implementation.
- UNKNOWN / NOT VERIFIED or incomplete evidence leaves LA-01 BLOCKED.
- No new Host Port, API, table, event, payload field, storage mechanism or retention rule may be proposed as part of the evidence response.

### Response template

Use AUTH-31.2.14 O-01..O-07 verbatim and add:
```text
Owner role / accountable identity:
Authority basis:
Implementation and deployment boundary:
Response option: EXISTS — EVIDENCED | DOES NOT EXIST — OWNER DECLARATION | UNKNOWN / NOT VERIFIED
Repository / immutable commit / release / deployment references:
Evidence artifact references and provenance:
Known exclusions / limitations:
Attestation date:
```

## 8. EP-10 / PRJ-02 — conditional cross-owner decision

### Current requirement

No distinct Projection use has been admitted. PRJ-01's exclusion from Launch matching/uniqueness remains in force. Therefore, no owner is asked to invent a Projection use case merely to fill a form.

### If and only if a distinct use is actually proposed

The proposing Projection contract owner must submit:
1. exact independent use case and predicate/clause;
2. owning Projection and its source events;
3. authority limitations, rebuild/staleness semantics and relationship to authoritative event reads;
4. explicit statement that the use does not participate in Launch matching/uniqueness;
5. source revision and immutable anchors;
6. affected contract owner roles and each explicit approval/disagreement;
7. exact scope of approval and exclusions.

All affected owners must explicitly concur. Partial concurrence, silence, inferred approval or Projection-as-event-truth is rejection/stop. No read edge is admitted until the cross-owner decision is accepted.

Template:
```text
Package: EP-10 / PRJ-02
Proposed distinct use case:
Exact predicate / clause:
Projection and source-event authority:
Rebuild / staleness semantics:
Relationship to authoritative event reads:
Launch matching/uniqueness exclusion preserved: YES
Affected owner roles:
  - Role / decision / source anchor / date:
  - Role / decision / source anchor / date:
Unresolved objections:
Exact approved scope and exclusions:
```

If no distinct use is proposed, retain: **OPEN — NO DISTINCT PROJECTION USE ADMITTED**. This is not a missing mandatory implementation requirement.

## 9. Submission format and provenance

Preferred intake format is a PR #102 comment or attached Markdown evidence package that:
- identifies the package code (OSD-01, OSD-02, OSD-03, LA-01 or conditional PRJ-02);
- names the accountable owner role and, where applicable, attributable author;
- cites exact existing source paths/clauses and immutable revisions;
- separates owner statements from copied source text and reviewer analysis;
- states the implementation/deployment/scope boundary and known limitations;
- contains no secrets, access tokens, credentials or unrelated personal data.

A single combined document is acceptable only with distinct sections and independent attestations for each package. If an artifact is stored outside GitHub, the submission must provide a stable accessible reference and enough provenance to verify its origin; an inaccessible link or unattributed screenshot is not sufficient.

Receipt is not acceptance. The reviewer records the artifact identity, provenance check, source revision, scope check, content check, contradictions, acceptance state and exact downstream dependency affected. An artifact may be partially accepted only for a clearly bounded portion; the remaining portion stays open.

## 10. Independent review workflow

1. **Receive:** register package and exact artifact identity; do not alter dependency state.
2. **Attribute:** verify author/owner role and authority basis; classify provenance.
3. **Pin:** retrieve cited source at immutable revision and confirm exact clause/field/event/relationship exists.
4. **Bound:** verify applicability to existing AUTH-30/AUTH-31 scope and stated environment.
5. **Check completeness:** apply the package-specific criteria above; identify omissions and contradictions.
6. **Classify:** use F7.49 states: RECEIVED / NOT VERIFIED; NOT ASSESSABLE; ACCEPTED — SCOPE ONLY; IMPLEMENTED — SOURCE EVIDENCED; and runtime conformance only when separately authorized and evidenced.
7. **Update narrowly:** update only the exact dependency supported by accepted material. OSD-01, OSD-02, OSD-03 and LA-01 are independent.
8. **Reconcile:** recompute affected traceability only after finite owner inventories are accepted; do not infer global denominators from unrelated counts.
9. **Stop:** if provenance, authority, scope or source identity is missing or contradictory, record the gap and request only the missing bounded evidence.

## 11. Sequencing and dependency effects

| Order | Input | Enables only | Does not enable |
|---|---|---|---|
| 1 | OSD-01 | P-14 event membership mapping | Causal edges, P-16 registration, implementation |
| 2 | OSD-02 aligned to accepted OSD-01 | P-14 causal-reference mapping | New events, P-16 registration, implementation |
| 3 | OSD-03 | P-16 registration relation mapping | New Evidence fields/versions/storage or implementation |
| Independent | LA-01 O-01..O-07 | Factual Host capability determination and possible LA-01 reconsideration after acceptance | Replacement design, Executor activation or implementation authorization |
| Conditional | PRJ-02 proposal + all affected owner decisions | Only the exact approved distinct Projection use | Launch matching/uniqueness or any other predicate |
| Later | Explicit implementation scope/authorization | Only authorized implementation work | Unscoped changes or automatic Executor activation |
| Later | EP-01..EP-08 / R1-R8 evidence | Runtime conformance assessment within authorized scope | Automatic PR merge or PR01-E gate passage |

A bounded no-capability declaration for LA-01 does not satisfy the independent-observation requirement. All three OSD inventories accepted still do not close LA-01. A valid LA-01 response does not close OSD-01..03.

## 12. Stop conditions and prohibited actions

Stop intake acceptance and retain the affected dependency as open if:
- author/owner authority is unverified;
- source path, revision or clause is missing;
- source revisions conflict;
- scope is unbounded or extends beyond existing authorization;
- fields, event identities, causal edges, Evidence associations or Projection reads are inferred;
- an owner response attempts to treat a test fake, design document, log, event assertion or PID absence as independent Host OS observation;
- a package silently changes an existing exclusion or semantic decision.

This specification does not authorize:
- new event identities, payload fields, causal edges, Evidence fields/versions/profiles, registration permissions, Trace/Check IDs or global denominators;
- new Projection use or any Launch matching/uniqueness dependency;
- new API, Port, table, migration, repository, storage mechanism, retention rule or runtime behavior;
- implementation, tests, CI, process operations, Executor activation, deployment or production side effects;
- PR merge, PR close, Draft-state change, branch deletion or external owner contact.

## 13. Current status and safety

- OSD-01: OWNER SOURCE REQUIRED / NOT RECEIVED / NOT VERIFIED.
- OSD-02: OWNER SOURCE REQUIRED / NOT RECEIVED / NOT VERIFIED.
- OSD-03: OWNER SOURCE REQUIRED / NOT RECEIVED / NOT VERIFIED.
- PRJ-01: EXCLUDED — RETAINED.
- PRJ-02: OPEN — NO DISTINCT PROJECTION USE ADMITTED.
- LA-01: BLOCKED — OWNER RESPONSE NOT RECEIVED / NOT VERIFIED.
- EP-09: OPEN.
- EP-10: PARTIAL / OPEN; Launch exclusion recorded, no distinct use admitted.
- R1-R8: 0 / 8 concrete capabilities closed.
- AUTH-31 implementation authorization: NOT GRANTED.
- PR01-E Evidence Verification Exit Gate: NOT PASSED.
- P-14 event identity, P-14 causal-edge, P-16 registration-relation and global AUTH-31 denominators: UNKNOWN.
- `execution_enabled=false`; all Executors remain disabled.
- PR #102 remains Open / Draft / Unmerged.

**F7.58 result: INTAKE-READY — no owner evidence received or accepted.** The next meaningful transition is receipt of one or more attributable owner packages, not another repository-only no-change review.

---

Documentation-only intake specification derived from F7.46, F7.49, F7.57 and AUTH-31.2.14. It does not constitute an owner response, approval, implementation authorization, runtime conformance result or PR01-E gate passage.
