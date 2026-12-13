# PR01-F.1 — Contract Integration Architecture and Traceability Model

**Status:** Design proposal; bounded to documentation and governance.
**Workstream:** PR01-F — Contract Integration and CI Design.
**Parent review:** PR01-E Evidence verification contract integration and exit-gate review (AUTH-31.5).
**Target PR:** #102, branch `design/wp01-pr01-e-auth-08-authorization-schema-closure`.
**Decision posture:** Preserve all PR01-E dispositions. No admission, implementation, or exit-gate status is widened by this document.

---

## 1. Purpose

Define the integration architecture and traceability model that PR01-F will use to connect the approved Evidence contract artifacts, their unresolved decisions, and future CI checks. The model is intended to make contract drift visible and prevent documentation or automation from silently converting an unapproved possibility into an admitted producer, association, predicate, or verification profile.

This document is an architecture/design artifact. It is not evidence that the runtime conforms to the contract, that historical bytes exist, or that an exit gate has passed.

## 2. Scope and non-goals

### 2.1 In scope

- A stable traceability chain across Evidence type, source type, producer authority, authoritative fact, association, read-side/UoW, digest/privacy, verification predicate/status, fixtures, CI checks, and gate disposition.
- Normative distinctions between admitted, rejected, blocked, unsupported, and not-yet-proven items.
- Document-level consistency checks and their boundaries.
- CI design constraints that prevent false-positive admission and silent blocker removal.
- Traceability coverage and review evidence requirements.

### 2.2 Explicitly out of scope

- Runtime implementation, database schema changes, migrations, API changes, or event changes.
- Evidence Record format/version authority or allocation.
- New source/producer/association admissions, per-type executable Profile/Check identifiers, or positive fixtures beyond the single already-narrow launch case.
- Retention duration, storage backend, archive format, encryption, deletion policy, or owner identity invention.
- Executor activation, production side effects, PR merge, or changing PR #102 from Draft.
- Declaring PR01-E exit passed.

## 3. Normative inputs and precedence

PR01-F consumes, but does not supersede, the approved PR01-E contract artifacts:

| Input family | Role in this model |
|---|---|
| AUTH-30.2 source matrix | Source-type admission/rejection by Evidence type |
| AUTH-30.3 association matrix | Permitted or rejected physical/semantic association |
| AUTH-30.4 authoritative record and metadata | Authority, event/record provenance, metadata boundaries |
| AUTH-30.5 digest, content, and privacy | Digest domains, byte availability, privacy constraints |
| AUTH-30.6 predicates and status semantics | Verification predicate and status vocabulary |
| AUTH-30.7 fixtures and traceability | Positive, negative, boundary, and non-substitution fixture intent |
| AUTH-31.x closure artifacts | Type-specific authority, producer, read-side, historical availability, and gate conclusions |
| AUTH-31.5 integration and exit-gate review | Cross-document reconciliation and current gate disposition |

If a source artifact is absent, stale, ambiguous, or internally contradictory, PR01-F must record the discrepancy as unresolved and block any dependent positive claim. A later integration document cannot silently override a more specific approved decision. Conflicts require an explicit, reviewed amendment to the authoritative source artifact and an updated traceability record.

## 4. Traceability architecture

### 4.1 Required chain

Every claim that could affect Evidence eligibility or verification must be traceable through this ordered chain:

1. **Evidence type** — the exact type under consideration.
2. **Source type** — one of the enumerated source labels, with explicit admitted/rejected disposition.
3. **Producer authority** — the component and provenance basis allowed to assert the fact.
4. **Authoritative fact** — exact event, record, or explicitly approved semantic reference, including schema/version where known.
5. **Association** — exact admitted tuple and cardinality, or an explicit statement that no association is admitted.
6. **Read-side / RO-UoW** — authoritative lookup, uniqueness, completeness, snapshot consistency, and error semantics.
7. **Digest / bytes / privacy** — digest domain, algorithm/representation authority, byte source and availability, retention, and privacy constraints.
8. **Predicate / status** — exact verification checks and allowed result-state interpretation.
9. **Fixtures** — positive, negative, boundary, unavailable, ambiguous, and non-substitution cases as applicable.
10. **CI control** — the documentation or executable check that verifies the preceding relationship.
11. **Exit-gate disposition** — passed, blocked, not ready, or not applicable, with evidence and owner role.

A link at one layer does not imply a link at another. In particular, an event reference does not imply a manifest association; a digest string does not prove byte availability; a fixture description does not constitute an executable test; and a CI documentation check does not establish runtime conformance.

### 4.2 Traceability record fields

The PR01-F traceability index should use the following fields. These are documentation-model fields only, not proposed runtime schema fields:

| Field | Requirement |
|---|---|
| `trace_id` | Stable, unique identifier for the claim/relationship |
| `evidence_type` | Exact Evidence type or `cross-cutting` |
| `source_type` | Exact source label or `not-applicable` |
| `relationship_kind` | Producer, authority, association, read-side, digest, predicate, fixture, CI, or gate |
| `disposition` | Controlled vocabulary from §5 |
| `source_artifact` | Repository-relative path |
| `source_revision` | Commit SHA or immutable blob identifier |
| `source_anchor` | Heading/section/table row or stable anchor |
| `target_artifact` | Linked artifact path, if any |
| `target_anchor` | Target heading/section/table row |
| `evidence_basis` | Contract statement, implementation proof, fixture result, or owner attestation |
| `owner_role` | Accountable role; do not fabricate a named individual |
| `blocker_id` | Stable blocker reference when disposition is blocked |
| `last_reviewed_revision` | Revision at which the relationship was checked |

No field above authorizes adding a field to Evidence manifests, events, database tables, or runtime APIs.

### 4.3 Stable identifiers

PR01-F may allocate identifiers only for its own traceability records, document checks, and CI design requirements. It must not allocate Evidence Profile IDs, Check IDs, schema versions, Evidence Record versions, producer IDs, or missing domain identifiers. Domain identifiers remain unallocated until their owning contract and authority are explicitly approved.

## 5. Controlled disposition vocabulary

Use the following terms consistently:

- **ADMITTED** — an explicit, approved contract permits the exact relationship. This does not by itself prove runtime implementation.
- **REJECTED** — the exact relationship is prohibited by the current contract. It must not appear as a positive path or fixture.
- **BLOCKED** — required authority, owner evidence, implementation proof, historical bytes, or other prerequisite is absent.
- **NOT_READY** — the available contract/evidence is insufficient to claim verification readiness.
- **UNVERIFIED** — no definitive pass or contradiction can be established; missing, unavailable, ambiguous, incomplete, unsupported, or invalidated reads remain in this class unless an approved rule says otherwise.
- **NOT_APPLICABLE** — only when explicitly approved for the exact Evidence type/profile; never inferred from missing data.
- **IMPLEMENTED_UNVERIFIED** — optional reporting label for a future implementation that exists but lacks conformance proof; it is not a verification result.

Do not collapse **REJECTED** into `failed`. Rejection is an admission decision; `failed` is reserved for a definitive contradiction under an approved verification predicate. Missing or unavailable information is not proof of absence and must not be converted into pass or failed.

## 6. Current admission baseline to preserve

The following baseline is inherited from the PR01-E closure and must be encoded as explicit negative constraints in PR01-F checks.

### 6.1 Evidence registration envelope

The canonical `evidence.registered@1` envelope remains exactly:

- `evidence_type`
- `source_type`
- `evidence_digest`

Evidence remains metadata-only with `storage_ref = NULL`. No additional envelope field, implicit payload, or Evidence Record format/version may be inferred.

### 6.2 Source/association baseline

- Request: all source pairs rejected; no physical Evidence association and no positive registration fixture.
- Policy: all seven source types rejected; `policy.evaluated@2` is an authoritative Host evaluation fact for its own semantics, not an Evidence registration trigger or physical association.
- Authorization: all source pairs rejected; no universal workflow ID or physical tuple.
- Launch: the only narrow admitted case remains `native_host` with exact `execution.start_failed@1`, associated by exact `task_id + execution_attempt_id`; `host_session_id` remains event-envelope-only. This narrow admission is still NOT READY/BLOCKED for verification readiness.
- Runtime: all source pairs rejected.
- Result: all source pairs rejected; a narrow semantic Result reference is not a general Evidence association and only applies if its owning contract explicitly permits it.
- Mock: all source pairs rejected; Mock Result rules do not propagate into Evidence admission.
- Import: all source pairs rejected.

The traceability index must preserve the complete source-type matrix and its row-level disposition from the authoritative matrix. The summary above is not a replacement for those rows.

### 6.3 Read-side and digest baseline

- Generic RO-UoW contract: one verification attempt, one connection, one stable logical snapshot, with all authoritative readers enlisted. Concrete adapter integration proof remains incomplete.
- Snapshot invalidation requires discarding the affected reads and retrying the complete verification under a new UoW/snapshot; partial reads cannot be mixed across snapshots.
- Incomplete, invalidated, unavailable, ambiguous, unsupported, or failed reads cannot establish absence or pass.
- A digest string alone does not prove bytes were received, retained, retrieved, or recomputed.
- Byte-level verification requires exact Host-available bytes, authoritative expected digest, approved algorithm and representation, and Host recomputation.
- Request/task, authorization, policy, Evidence content, and Result digest domains remain separate; no cross-domain substitution is permitted.

## 7. Fixture and CI architecture

### 7.1 Two separate CI layers

**Layer A — document/contract consistency checks.** These can be designed and implemented during PR01-F without runtime code. They may validate:
- Required artifacts and traceability references exist.
- Referenced anchors/identifiers resolve.
- Every source-type row has an explicit disposition.
- Rejected pairs are not represented as positive admissions or positive fixtures.
- The single narrow launch admission is not generalized to other Evidence types or event types.
- Registration envelope field set remains exactly the approved three fields in normative documentation.
- `storage_ref = NULL` is not contradicted by documentation.
- Status vocabulary and rejected/failed/unverified distinctions remain consistent.
- Blocker IDs, owner roles, and gate dispositions are not silently removed or downgraded.
- No unapproved Profile/Check/Record-format identifiers are introduced.
- Cross-document digest domains and RO-UoW constraints remain consistent.

**Layer B — executable runtime conformance tests.** These require an implemented adapter/runtime and approved per-type Profile/Check contracts. PR01-F may specify future test categories and evidence requirements, but must not claim they exist or pass. No executable runtime conformance test can be synthesized from prose-only fixture descriptions.

### 7.2 Fail-closed CI invariants

CI must fail (or mark the relevant gate blocked) when any of the following occurs:

1. A currently REJECTED source pair is changed to ADMITTED without an explicit approved amendment to the authoritative source matrix.
2. A positive fixture references a rejected pair or an unapproved event/producer.
3. A physical association or tuple is introduced where the current association contract says none is admitted.
4. The launch-only admission is copied to another Evidence type, event, producer, or association shape.
5. `evidence.registered@1` is documented with fields beyond its exact approved three-field envelope.
6. A non-NULL `storage_ref` or content payload is implied without an approved contract revision.
7. Digest domains are merged, substituted, or treated as interchangeable.
8. Missing, unavailable, ambiguous, incomplete, unsupported, or invalidated reads are treated as absence, pass, or definitive failure.
9. `REJECTED`, `failed`, and `unverified` are collapsed into one state.
10. A fixture specification is described as an executable test without an actual test artifact and result.
11. An unresolved blocker, owner role, or NOT READY/BLOCKED gate is removed or changed without linked evidence and an authorized decision.
12. An unapproved Evidence Record version, Profile ID, Check ID, retention rule, owner identity, or implementation capability is invented.

A textual CI check may initially be conservative and produce false-positive review failures. It must never silently accept an unrecognized positive admission. Ambiguous changes should require explicit human review, not automatic normalization.

### 7.3 Fixture classification

Each fixture reference must be labeled as one of:

- `contract-example` — illustrative prose only;
- `documented-fixture-spec` — expected inputs/outcomes described, not executable;
- `executable-test` — runnable test artifact with command, environment, and captured result;
- `implementation-integration-proof` — test demonstrating the actual adapter/runtime path;
- `owner-attestation` — accountable role's explicit evidence statement.

Only the narrow launch case may be described as a positive contract fixture under the current baseline. Its verification readiness remains blocked. All other Evidence types use rejection, non-substitution, boundary, or unverified fixtures until an explicit approved contract change exists.

## 8. Gate model and evidence requirements

PR01-F must keep these gates independent:

| Gate | Minimum evidence | Current inherited disposition |
|---|---|---|
| Contract consistency | Cross-document source, association, authority, digest, status, and fixture reconciliation | Reconciled at design level in AUTH-31.5 |
| Source/producer admission | Explicit approved source + producer + authoritative fact | Rejected for all pairs except narrow launch case |
| Association | Explicit tuple/cardinality and owning contract | Mostly no association; launch tuple narrowly admitted |
| Read-side/UoW | Actual adapter proof of complete authoritative reads in one stable snapshot | BLOCKED |
| Historical bytes/retention | Owner-backed availability and retention evidence for exact bytes | BLOCKED |
| Byte-level digest | Approved algorithm/representation plus Host recomputation over exact bytes | BLOCKED |
| Record/profile authority | Approved Evidence Record format/version and per-type executable Profile/Check | BLOCKED / not allocated |
| Executable conformance | Runnable fixtures and CI/runtime results | NOT ESTABLISHED |
| PR01-E verification exit | All required gates passed with evidence | NOT PASSED |

No gate inherits a pass merely because another gate passes. In particular, contract consistency does not imply implementation conformance, and PR01-F design completion does not imply PR01-E verification readiness.

## 9. Blocker carry-forward register

At minimum, PR01-F must carry forward these blocker classes without inventing closure:

- **B-EVID-READSIDE:** concrete authoritative read-side and RO-UoW adapter integration proof.
- **B-EVID-HISTORICAL-BYTES:** exact historical Catalog/Settings/Evidence byte availability, retention, and retrieval evidence where applicable.
- **B-EVID-OWNER:** owner-backed factual capability/retention statements; roles may be named, individuals may not be fabricated.
- **B-EVID-RECORD-FORMAT:** Evidence Record format/version authority.
- **B-EVID-PROFILES:** per-type executable Profile/Check allocation and approval.
- **B-EVID-FIXTURES:** executable fixtures, test harness, and CI/runtime conformance evidence.
- **B-EVID-LAUNCH-OBSERVATION:** independent implementation-level proof of the narrowly admitted launch OS process-creation failure observation and durable read path.

These labels are PR01-F tracking labels only unless an authoritative blocker registry already defines canonical IDs. Before using them as canonical identifiers, reconcile against that registry; do not create duplicate or conflicting IDs.

## 10. Review and change-control rules

Any proposed change affecting an admission, association, authority, digest domain, status meaning, fixture classification, or gate disposition must:
1. Identify the exact source artifact and row/anchor being changed.
2. State the before/after disposition.
3. Provide the owning authority and evidence basis.
4. Update every dependent traceability edge and fixture.
5. Add or revise negative CI assertions so the previous boundary cannot regress silently.
6. Preserve historical revisions and identify the commit that contains the approved change.
7. Be reviewed as a contract change; a PR01-F integration document alone is not sufficient authority.

Changes that only improve navigation, stable anchors, or consistency reporting may be made without changing domain semantics, provided they do not obscure the original decision record.

## 11. PR01-F.1 deliverables and acceptance criteria

PR01-F.1 is complete when:
- The traceability chain and record model are documented.
- Controlled disposition vocabulary is defined.
- Current source/association/admission baseline is preserved.
- Document-level CI and runtime-conformance CI are explicitly separated.
- Fail-closed invariants cover unauthorized positive admission and silent blocker removal.
- Gate independence and current blocked dispositions are explicit.
- No runtime/schema/Profile/Check/Record-format change or PR merge is performed.
- The document is committed to the existing PR #102 branch and read back from GitHub.

This acceptance is limited to the PR01-F.1 design artifact. It does not close any PR01-E blocker or pass the PR01-E exit gate.

## 12. Recommended next step

Proceed to **PR01-F.2 — Traceability Index Schema and Contract Drift Rule Catalog**. Build the concrete document index and deterministic rule catalog from the authoritative source artifacts, first verifying their exact paths, revisions, and anchors. Keep every currently rejected or blocked relationship fail-closed. Do not begin runtime conformance implementation or merge PR #102.
