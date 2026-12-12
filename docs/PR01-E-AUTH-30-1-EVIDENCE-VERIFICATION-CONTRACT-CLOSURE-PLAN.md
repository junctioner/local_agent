# PR01-E AUTH-30.1 — Evidence Verification Contract Closure Plan

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: planning baseline; no source/association/profile/implementation permission granted
- Date: 2026-12-11
- Target: PR #102 draft branch
- Inputs: AUTH-24 through AUTH-29 and approved AUTH-28.1 through AUTH-28.8 decision packets
- Purpose: sequence the remaining contract closure work before any Evidence verification profile or implementation proposal
- Decision policy: apply the project owner's standing instruction to use recommended conservative values without pausing for manual confirmation; unresolved authority remains fail-closed
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose

AUTH-30.1 converts the AUTH-29 cross-type audit's remaining gates into a dependency-ordered closure plan.

AUTH-28 has approved per-type semantic requirements for all eight EvidenceTypes. AUTH-29 confirmed that those decisions are mutually consistent. Neither stage completed the source matrix, association matrix, producer contracts, check predicates, profile assignments or fixtures.

The plan therefore separates:
1. closure of the source and producer authority;
2. closure of Evidence association contracts;
3. closure of per-type authoritative records and check predicates;
4. closure of digest/content/retention semantics;
5. fixture completion;
6. profile/check allocation;
7. implementation readiness and the independent WP00 E1 safety gate.

No stage may silently skip a dependency or interpret a pending value as permissive.

## 2. Binding baseline

The following are fixed constraints for every work package in this plan:

- Existing EvidenceType enum remains request, policy, authorization, launch, runtime, result, mock and import.
- Existing Evidence source_type enum remains native_host, firefox_extension, user_interaction, executor_observation, imported, mock and chatgpt_dom.
- AUTH-24 effective source admission matrix remains closed except the exact launch + native_host + execution.start_failed@1 special case.
- Unapproved source and association tuples fail closed.
- Owning event/domain contracts determine required, optional and forbidden associations.
- Supplied attempts and Results must resolve and obey same-task constraints; task identity is never inferred from an attempt-only reference.
- Event-envelope and Evidence-manifest associations are independent unless an owning contract explicitly maps them.
- Evidence remains metadata-only; evidence.storage_ref=NULL; evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest.
- No Result body, binary Evidence, Base64 content, arbitrary path, remote fetch or hidden temporary-file storage is introduced.
- Initial verification status is unverified; verified requires every approved check to pass on authoritative inputs; failed requires a definitive approved failure; unavailable/ambiguous prerequisites remain unverified; not_applicable requires explicit per-type approval.
- Provenance and verification status remain independent.
- Byte-level digest verification requires actual bytes and Host recomputation under an exact approved representation/algorithm contract.
- Every subsequently approved source/event/association/profile combination requires positive, negative and boundary fixtures.
- No new EvidenceType/source_type enum member, ReasonCode, event, payload field, schema, manifest field, DDL, migration or runtime behavior is created by this plan.
- PR #102 remains Draft, Open and unmerged.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 3. Dependency graph

The closure sequence is:

1. **AUTH-30.2 — Evidence source/producer contract matrix**
2. **AUTH-30.3 — Evidence association tuple and event-to-manifest mapping closure**
3. **AUTH-30.4 — Per-type authoritative record and metadata contract closure**
4. **AUTH-30.5 — Digest, content availability and privacy boundary closure**
5. **AUTH-30.6 — Per-type check predicates and status semantics closure**
6. **AUTH-30.7 — Positive/negative/boundary fixture and traceability closure**
7. **AUTH-30.8 — Evidence profile/check identifier allocation readiness audit**
8. **AUTH-30.9 — PR01-E implementation readiness gate review**

The order is dependency-sensitive:
- AUTH-30.2 and AUTH-30.3 must precede executable check predicates because a verifier cannot evaluate an unapproved source or association.
- AUTH-30.4 must identify authoritative records and metadata semantics before predicates can be made deterministic.
- AUTH-30.5 must define what exact bytes/content are available and under which approved boundary before digest/content checks are specified.
- AUTH-30.6 may close only predicates whose inputs and authority are already established.
- AUTH-30.7 must finalize expected outcomes and cover every admitted combination before profile allocation.
- AUTH-30.8 may assign profile/check identifiers only after all prior gates for the relevant type are closed.
- AUTH-30.9 must also verify WP00 E1 local acceptance; CI alone is insufficient.

No profile assignment is allowed as a shortcut to settle missing source, association or authority contracts.

## 4. Work package definitions

### 4.1 AUTH-30.2 — Evidence source/producer contract matrix

**Objective:** establish, for each proposed EvidenceType × source_type pair, whether a source-backed producer contract exists and whether the pair should remain rejected or be proposed for explicit owner approval.

Required outputs:
- full eight-by-seven matrix with explicit allow/reject/pending disposition;
- producer identity and authority source for every proposed allowed pair;
- exact event/record contract and owning version;
- distinction between Host-authored facts, extension/user interaction, Executor-originated claims, imported provenance, Mock provenance and DOM claims;
- explicit confirmation that catalog/event membership alone does not admit Evidence registration.

Special cases:
- Preserve launch + native_host + execution.start_failed@1 only for that exact case.
- Result.source_type rules do not authorize Evidence source_type.
- Mock Result does not authorize Mock Evidence source pairs.
- Import × imported remains rejected until a source-backed receipt/producer contract and explicit owner-approved matrix revision exist.
- No new source_type enum value or wildcard.

Exit criteria:
- Every proposed allowed cell has an exact source contract, owner decision and fixtures.
- Every other cell remains explicitly rejected.
- No matrix cell is marked allowed solely by inference from an enum value or label.

### 4.2 AUTH-30.3 — Evidence association tuple and event-to-manifest mapping closure

**Objective:** specify exact required/optional/forbidden Evidence-manifest associations per intended owning use case.

Required outputs:
- per-type association tuple matrix for task_id, execution_attempt_id and result_id;
- owning event/domain contract and version for each tuple;
- required/optional/forbidden semantics and cardinality;
- explicit event-envelope-to-manifest mapping, if any;
- existence and same-task validation predicates;
- taskless/global/session and multi-reference dispositions.

Exit criteria:
- Every admitted tuple has an owning contract and explicit owner approval.
- Attempt-only inference, cross-task references, implicit Result links and event-to-manifest propagation are rejected.
- Every unapproved tuple remains rejected.
- No new manifest field or schema is introduced.

### 4.3 AUTH-30.4 — Per-type authoritative record and metadata contract closure

**Objective:** identify the exact Host-authoritative record(s) each type may reference and define the limited metadata semantics without expanding the existing event payload.

Required outputs by EvidenceType:
- object/fact being described or referenced;
- authoritative owner and immutable identity/version;
- lookup path and behavior for missing/deleted/unavailable/ambiguous records;
- exact source claim versus Host-observed fact distinction;
- metadata fields already authorized by existing contracts;
- event-to-Evidence mapping and conflict/duplicate behavior where defined.

Type-specific focus:
- request: immutable task revision, Host digest and exact validation fact;
- policy: exact Host policy evaluation and immutable catalog snapshot;
- authorization: Host-authored workflow/challenge/confirmation and non-secret lifecycle facts;
- launch: exact execution.start_failed@1 Host record;
- runtime: individually named runtime observation events and Host-established facts;
- result: reference-only Result identity and lifecycle;
- mock: Host Mock simulation record, with scenario/generator registry decisions kept separate;
- import: Host receipt fact, with external origin claims remaining untrusted.

Exit criteria:
- Every check input has a named authoritative owner and exact version.
- No caller/DOM/imported claim is silently promoted to Host authority.
- No new event or payload field is invented to fill a missing contract.

### 4.4 AUTH-30.5 — Digest, content availability and privacy boundary closure

**Objective:** define the exact representation and availability conditions for any digest or content check.

Required outputs:
- exact digest field and domain object;
- algorithm, byte representation and canonicalization/version where applicable;
- authority for the expected digest;
- Host actual-byte availability and recomputation conditions;
- metadata/reference digest checks distinguished from byte-level checks;
- content/schema availability and approved format/version, if any;
- privacy/secret handling boundaries and explicit non-authorization of unapproved scanning/redaction/rejection.

Exit criteria:
- No digest is described as verified without the actual bytes and Host recomputation where the predicate is byte-level.
- Result, Evidence, request revision, policy snapshot and external original digests remain distinct unless an exact owner contract binds them.
- Metadata-only storage remains intact.
- No arbitrary content parser, scanner, remote fetch, file store or Base64 workaround is authorized.

### 4.5 AUTH-30.6 — Per-type check predicates and status semantics closure

**Objective:** turn approved semantic requirements into deterministic, versionable check definitions only after inputs and authority are closed.

Required outputs:
- exact check predicate and input schema references;
- authoritative source for every input;
- pass/fail/unavailable/ambiguous behavior;
- per-type completion predicate for verified;
- definitive failure conditions;
- not_applicable eligibility decision (default remains prohibited);
- append-only verification fact and revalidation semantics, without inventing event payloads.

Exit criteria:
- A check cannot pass on caller-supplied claims, labels or unavailable inputs.
- Missing/unavailable/ambiguous authority remains unverified.
- Failed is used only for a definitive approved mismatch.
- Verified wording is limited to the exact checks performed.
- No shared/global profile semantics are assumed.

### 4.6 AUTH-30.7 — Fixture and traceability closure

**Objective:** prove that every approved source/event/association/check combination has positive, negative and boundary coverage.

Required traceability row:
EvidenceType → source_type → producer contract → owning event/record → association tuple → authoritative inputs → check predicate/version → expected status/fact → positive fixture → negative fixture → boundary fixture.

Required negative/boundary themes:
- forged source and producer labels;
- unavailable or ambiguous authoritative records;
- missing/invalid/cross-task attempt or Result references;
- event-envelope versus manifest association mismatch;
- digest syntax versus actual-byte mismatch;
- unavailable bytes and unsupported versions;
- provenance/status confusion;
- stale/revoked/expired/invalid lifecycle references where applicable;
- duplicate/conflicting immutable facts;
- retention expiry with live references;
- attempts to add content or promote imported/Mock material to Host truth.

Exit criteria:
- Every approved combination has all three fixture classes.
- Expected results are deterministic and tied to an approved predicate.
- Rejected combinations have negative fixtures.
- Fixture coverage does not imply source/association permission beyond the approved matrix.

### 4.7 AUTH-30.8 — Profile/check identifier allocation readiness audit

**Objective:** determine whether an EvidenceType is ready to receive immutable profile/check identifiers.

Required outputs:
- per-type readiness result;
- completed source and association gates;
- exact predicates and inputs;
- fixture coverage;
- profile/check versioning and compatibility requirements;
- explicit unresolved gates and reason for any hold.

Exit criteria:
- All preceding gates for the type are closed.
- Only then may a separate owner-approved packet allocate profile/check identifiers and versions.
- No automatic reuse of Result, evidence_v1 or another type's profile.

### 4.8 AUTH-30.9 — PR01-E implementation readiness gate review

**Objective:** verify all design and local acceptance prerequisites before any implementation proposal.

Required outputs:
- cross-reference to completed AUTH-30.2 through AUTH-30.8 artifacts;
- WP00 E1 Windows 11 + Python 3.12 local acceptance evidence;
- CI evidence as supplemental, not replacement;
- exact scope and rollback/migration plan only if later separately authorized;
- final explicit owner authorization before implementation.

Exit criteria:
- All required design gates are closed.
- WP00 E1 local acceptance is independently verified.
- PR01-E implementation scope is explicitly authorized.
- PR #102 review/merge state is not changed by this plan.

## 5. Type-specific closure checklist

| EvidenceType | First unresolved gate | Special prerequisite before profile |
|---|---|---|
| request | Exact source/association and task-revision lookup contract | Revision digest is reference-only unless Host has actual bytes; schema validation fact must bind exact revision/version. |
| policy | Exact source/association and evaluation lookup contract | Exact immutable evaluation/catalog snapshot; no policy re-evaluation. |
| authorization | Exact source/association and Host workflow record mapping | Secret material excluded; stage/challenge/token lifecycle facts remain distinct. |
| launch | Source/association remains narrow | Only execution.start_failed@1 special case; process creation failure must prove target process was not created. |
| runtime | Event-to-Evidence mappings and source/association | Output-summary schema/privacy contract remains separate; no inference of task success. |
| result | Evidence source/association and Result lifecycle | Reference-only initial scope; Result/Evidence verification independent. |
| mock | Host Mock producer/source/association | Scenario/generator authority unresolved; never inherit Mock Result no-attempt rule. |
| import | Import receipt/source/association | All current source pairs rejected; external signature/trust policy unapproved; preserve imported/unverified. |

## 6. Default dispositions while gates are open

Unless a later explicit owner-approved contract changes them:
- source pair not admitted → reject registration;
- association tuple not admitted → reject tuple;
- producer authority absent → remain unverified or reject registration as owning contract requires; never infer trust;
- authoritative record unavailable/ambiguous → unverified;
- actual bytes unavailable for byte-level digest → unverified;
- content/schema contract absent → do not run an invented validator;
- signature trust policy absent → do not claim trusted signature;
- profile/check identifiers absent → no profile-driven status upgrade;
- fixture coverage incomplete → no profile allocation or implementation acceptance;
- WP00 E1 local acceptance absent → implementation remains blocked.

## 7. Traceability template

The following is a documentation template only. It does not define a Schema, Manifest, database row or runtime object.

| EvidenceType | source_type | Producer contract/version | Owning event/record | Association tuple | Authoritative inputs | Check predicate/version | Unavailable behavior | Expected status/fact | Positive fixture | Negative fixture | Boundary fixture |
|---|---|---|---|---|---|---|---|---|---|---|---|
| request | Pending | Pending | Pending | Pending | Pending | Pending | unverified | Pending | Pending | Pending | Pending |
| policy | Pending | Pending | Pending | Pending | Pending | Pending | unverified | Pending | Pending | Pending | Pending |
| authorization | Pending | Pending | Pending | Pending | Pending | Pending | unverified | Pending | Pending | Pending | Pending |
| launch | native_host only for exact approved special case | Existing Host contract | execution.start_failed@1 only | Exact event contract | Host OS process-creation failure fact and same-UoW event records | Pending | unverified | Pending | Pending | Pending | Pending |
| runtime | Pending | Pending | Pending | Pending | Pending | Pending | unverified | Pending | Pending | Pending | Pending |
| result | Pending | Pending | Pending | One Result reference candidate only under exact owning tuple | Host Result record and lifecycle | Pending | unverified | Pending | Pending | Pending | Pending |
| mock | Pending | Pending | Pending | Pending | Host Mock simulation record if separately approved | Pending | unverified | Pending | Pending | Pending | Pending |
| import | All current pairs rejected | Pending | Host import receipt contract pending | All tuples unapproved | Host receipt fact; external claims untrusted | Pending | unverified | Pending | Pending | Pending | Pending |

“Pending” in this planning matrix means no implementation permission exists. It is not an acceptance wildcard.

## 8. Recommended execution policy

Apply the following sequence automatically without asking for manual confirmation at each design checkpoint:
1. Complete one work package at a time.
2. Fetch the latest PR #102 branch and normative source documents before editing.
3. Create the next design/audit packet on the existing PR #102 branch.
4. Record only source-backed conclusions and conservative recommended values.
5. Re-fetch and verify the created document, decision register and PR state.
6. Preserve unresolved gates as unresolved; do not invent contract data to complete a table.
7. Continue to the next dependent design work package after the preceding artifact is verified.
8. Stop before code, tests, schema/runtime changes, PR readiness/merge changes or local execution unless separately authorized.

## 9. Immediate next work item

Start **AUTH-30.2 — Evidence source/producer contract matrix**.

This is the first dependency because the current EvidenceCatalog matrix admits only one narrow special case. Before defining executable checks or profiles, the project must establish which producer/source combinations are even eligible for Evidence registration.

The initial AUTH-30.2 recommendation is to preserve every currently rejected cell as rejected unless an exact source-backed producer contract and owner-approved matrix revision support a specific new cell. No source pair is opened merely to make the matrix complete.

## 10. Safety and non-authorization

This plan is documentation-only. It does not approve code, tests, event catalog changes, payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migrations, Evidence storage, verifier, parser, signature subsystem, import transport, export behavior, UI or runtime behavior. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

AUTH-30.1 is a dependency plan only. It does not replace AUTH-24 through AUTH-29 or grant any pending source, association, profile or implementation permission.
