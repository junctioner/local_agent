# PR01-E AUTH-31.2.11 — Residual Owner Gate Closure Plan

- Workstream: WP01 / PR01-E
- Status: owner-delivery plan recorded; all four gates remain OPEN / BLOCKED pending owner-authored contracts and review evidence
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.10 — Cross-Owner Read-Set Reconciliation Review
- Scope: the existing admitted Launch + native_host + execution.start_failed@1 use case only
- Decision policy: apply the project owner's standing instruction to use recommended conservative values without item-by-item confirmation
- Change class: documentation-only planning and ownership clarification
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose

AUTH-31.2.10 reconciled two semantic scope questions and retained four residual owner gates:

- LA-01 — durable Host launch-adapter observation and revalidation;
- LV-01 — Evidence record format identity/version authority;
- LV-02 — historical Evidence format compatibility and unsupported-record handling;
- VS-01 — Evidence verification status vocabulary and failed/rejected mapping.

This plan converts those gates into owner deliverables, acceptance criteria, evidence requirements, dependencies and explicit non-authorizations. It does not decide the missing domain contracts on behalf of their owners.

**Current disposition: all four gates remain BLOCKED.** A plan or owner assignment is not evidence that the underlying contract exists.

## 2. Fixed scope and invariants

The only admitted Launch Evidence use case remains:

- EvidenceType=launch;
- source_type=native_host;
- exact Host-authored event execution.start_failed@1;
- Evidence association task_id + execution_attempt_id;
- event envelope task_id + execution_attempt_id + host_session_id;
- host_session_id remains event-envelope-only.

The existing event trigger remains unchanged: Host must observe an explicit operating-system process-creation API failure and establish that the target process was not created. PID absence, permission denial without authoritative proof, uncertain creation outcome, or Host crash during the creation window are not sufficient.

The existing event payload remains exactly evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started and observed_at_utc. No new event, payload field, association, source pair, Evidence type, ReasonCode, record field, profile/check identifier or API is authorized.

Other standing invariants:

1. Evidence remains metadata-only and evidence.storage_ref remains NULL under the existing contract.
2. evidence.registered@1 continues to identify an event schema, not an Evidence record version.
3. execution.start_failed@1 continues to identify an event schema, not an Evidence record version.
4. Initial Evidence verification status remains unverified.
5. Missing, unavailable, ambiguous, unsupported or incomplete proof is not a definitive failed result.
6. Projection records cannot establish Launch event existence, absence, uniqueness, Host authority or transaction-group membership.
7. All required authoritative reads must eventually share one ReadOnlyUnitOfWork, one connection and one stable logical snapshot; the existing adapter proof gaps remain open.
8. No status write, profile execution, process creation or Executor activation is authorized.

## 3. Owner gate register

| Gate | Accountable owner role | Required consulted roles | Current state | Closure artifact |
|---|---|---|---|---|
| LA-01 | Host Launch Adapter owner | M2.7.3 event semantics owner; Launch Evidence Predicate owner | BLOCKED | Owner-approved Host observation and revalidation contract |
| LV-01 | Evidence Catalog / Evidence Record owner | M2.9.2 physical record owner; M2.9.6 event schema owner | BLOCKED | Evidence record format identity/version authority decision |
| LV-02 | Evidence Catalog / Evidence Record owner | Historical data / migration compatibility owner; M2.9.2 record owner | BLOCKED | Historical compatibility and unsupported-format disposition contract |
| VS-01 | Evidence Verification Status owner | Evidence Record owner; M2.9.2 projection/status owner; AUTH-30.6 predicate owner | BLOCKED | Status vocabulary ownership and explicit failed/rejected mapping decision |

Role names are accountability assignments, not assertions about named individuals or current assignees. The repository's owning team must identify the responsible reviewer in its normal review process. This plan does not fabricate assignee identities.

## 4. LA-01 — Durable Host launch-adapter observation

### 4.1 Required owner deliverable

The Host Launch Adapter owner must provide a contract-level explanation of the durable authoritative fact, if one already exists or is separately approved, that supports the existing process-creation-failure trigger after the immediate call returns.

The contract must answer, without presuming a new storage design:

1. **Authority and provenance:** which Host-owned component observes the OS process-creation API result; why that observation is authoritative; and why caller, Extension, DOM, Executor or imported claims cannot substitute.
2. **Observation identity:** how the observation is unambiguously bound to the exact task_id, execution_attempt_id and existing start-failure event. host_session_id remains event-envelope-only unless a separately approved contract changes that boundary.
3. **Durability:** what existing durable fact is available after the process-creation call; what commit/visibility condition makes it authoritative; and whether it survives restart or crash at the relevant boundary.
4. **Read authority:** which existing owning record/reader exposes the fact, and how it participates in the same ReadOnlyUnitOfWork snapshot as the Evidence, Attempt, Task and Audit Event reads. If no such reader exists, state that explicitly.
5. **Retention and lifecycle:** the existing owner-defined retention, deletion/tombstone and cleanup behavior. Do not invent a numeric TTL.
6. **Revalidation:** what can be checked later, what proposition that check proves, and what it cannot prove.
7. **Failure taxonomy:** deterministic behavior for missing, unavailable, ambiguous, conflicting, incomplete, unsupported and snapshot-invalidated observations.
8. **Crash/concurrency boundary:** how the contract distinguishes a confirmed process-creation API failure from an uncertain outcome, including Host interruption around the process-creation call and event commit.

The owner may conclude that no independent durable observation exists. That is a valid owner finding; it does not close the verification gate. Any proposed new persistence mechanism, record, field, event, API or lifecycle change requires a separate design authorization and is outside this plan.

### 4.2 Acceptance criteria

LA-01 may be reconsidered for closure only when all are true:

- The Host owner has approved an authoritative contract and explicitly identified its source and owner.
- The contract binds the fact to the exact admitted attempt/event without widening the Evidence association tuple.
- The contract defines whether the fact is durable and what the durability boundary means.
- A read/revalidation path and its same-snapshot relationship are specified, or the owner explicitly documents why no such path exists.
- Missing/unavailable/ambiguous/conflicting/incomplete observations have distinct fail-closed dispositions.
- The contract preserves the existing OS process-creation failure semantics and excludes PID-absence or uncertain-outcome inference.
- Launch Predicate and Evidence owners confirm that the proposed read proposition matches the admitted predicate without expanding it.

Required evidence: approved contract reference, owner approval record, exact authoritative source/identity description, read-path/snapshot mapping, and a traceability update linking the contract to LA-01 and AUTH-31.2.9 P-07/P-09/P-10 as applicable.

**Until accepted: LA-01 remains BLOCKED; the Launch verification case cannot be marked verified on the basis of this observation.**

## 5. LV-01 — Evidence record format identity/version

### 5.1 Required owner deliverable

The Evidence Catalog / Evidence Record owner must state whether the existing physical Evidence record has an authoritative format identity/version today.

The decision must explicitly address:

1. Whether a record-format identity/version already exists in an authoritative contract or persisted field.
2. If it exists, its exact authority, representation, immutability and lookup source.
3. Whether the identity is independent of event schema versions such as evidence.registered@1 and execution.start_failed@1.
4. How the existing physical record is interpreted when no format identity is stored.
5. Whether a format identity is mandatory for this admitted Launch use case, and if not, what narrowly defined legacy interpretation is permitted.
6. Which owner controls future format evolution and compatibility policy.

Do not infer a record version from an event version. Do not create a version, profile_id, check_id, schema_version, record_version or verifier version in this work item.

### 5.2 Acceptance criteria

LV-01 may be reconsidered for closure only when:

- The Evidence Record owner cites an existing authoritative record-format contract or explicitly records that no such identity exists.
- The decision separates Evidence record format/version from event schema version and verifier profile/check version.
- The exact interpretation of the current Launch Evidence record is deterministic and bounded.
- Unknown or absent format identity cannot be silently treated as the newest format.
- Any proposed addition to persisted representation is deferred to a separately approved schema/change packet.

Required evidence: owner-approved format authority decision, exact source/field/contract reference (or explicit absence statement), compatibility boundary and a traceability update to AUTH-31.2.9 P-01/P-16 and AUTH-30.4.

**Until accepted: LV-01 remains BLOCKED; no Evidence record version is allocated or inferred.**

## 6. LV-02 — Historical format compatibility

### 6.1 Required owner deliverable

The Evidence Record owner must define how historical Launch Evidence records are treated when their format identity is absent, unknown, unsupported, malformed or no longer readable.

The contract must distinguish:

- a supported record whose exact format is known;
- a legacy record with no explicit format marker;
- an unknown or unsupported format;
- a malformed record whose invalidity is positively established;
- a record that cannot be read because the store or reader is unavailable;
- an ambiguous record identity or conflicting immutable representations.

It must specify whether a record can be interpreted under a narrowly defined legacy rule, and the authority for that rule. It must also specify whether any historical record can be re-evaluated under a later verifier profile. No retroactive reinterpretation may be presumed.

### 6.2 Acceptance criteria

LV-02 may be reconsidered for closure only when:

- The owner defines deterministic supported/legacy/unsupported/malformed/unavailable classifications.
- A legacy interpretation, if any, is explicitly bounded and supported by evidence; otherwise the record remains unverified/UNVERIFIABLE.
- Unsupported or unknown formats are not passed through a newer format parser or verifier by guesswork.
- Historical facts are not rewritten, migrated, backfilled or assigned inferred versions by this plan.
- Any migration or persisted-format change is separately reviewed and authorized.
- Missing/unavailable/ambiguous inputs remain distinct from a positively established malformed or contradictory record.

Required evidence: owner-approved compatibility matrix, examples or fixtures from an approved non-production design set if later authorized, historical handling rules, and a traceability update to LV-02.

**Until accepted: LV-02 remains BLOCKED; unsupported or uninterpretable historical records remain unverified/UNVERIFIABLE under the existing taxonomy.**

## 7. VS-01 — failed versus rejected status semantics

### 7.1 Required owner deliverable

The Evidence Verification Status owner must define the relationship, if any, between:

- the AUTH-30.6 semantic verification outcome failed; and
- the M2.9.2 persisted/projection status value rejected.

The owner must explicitly decide whether they are distinct concepts, whether one is a transport/projection representation of the other, or whether no mapping is currently authorized. The decision must identify the authority and scope; a mapping for one domain/event must not be generalized across all Evidence types.

The decision must also distinguish:

- verification outcome from registration/association rejection;
- persisted Evidence status from an operation-level FAIL or UNVERIFIABLE result;
- definitive predicate contradiction from missing/unavailable/ambiguous/unsupported inputs;
- initial unverified state from a later verified or failed conclusion.

### 7.2 Acceptance criteria

VS-01 may be reconsidered for closure only when:

- One accountable owner approves the semantic vocabulary and its scope.
- failed and rejected are either explicitly mapped with direction, conditions and scope, or explicitly retained as distinct with no mapping.
- Registration/association rejection is not conflated with content/verification failure.
- Missing, unavailable, ambiguous, unsupported and incomplete proof cannot become failed merely because verification did not pass.
- Initial status remains unverified.
- Verified still requires every check in a separately approved per-type profile to pass on authoritative inputs.
- No status transition implementation is implied by the semantic decision.
- Any required persistence/projection representation change is separately authorized.

Required evidence: owner-approved status semantics decision, mapping table (including explicit no-mapping if that is the result), transition authority and failure classification table, plus traceability to AUTH-30.6 and AUTH-31.2.9 Section 6.

**Until accepted: VS-01 remains BLOCKED; no enum alias, translation, migration, status write or transition is authorized.**

## 8. Cross-gate dependency and closure order

Recommended order:

1. **LA-01 Host authority finding.** Establish whether an existing durable Host observation/read authority exists. This is a prerequisite to claiming independent revalidation of the OS process-creation trigger.
2. **LV-01 format identity decision.** Establish whether the existing Evidence record has an authoritative format identity.
3. **LV-02 compatibility decision.** Define historical handling using the LV-01 outcome; LV-02 must not invent a version to compensate for absent identity.
4. **VS-01 status semantics decision.** Define status vocabulary independently of the existence of a verifier profile. No status transition implementation follows automatically.
5. **Predicate owner reconciliation.** The Launch Predicate owner reviews the four owner decisions together and records whether they change any already-approved predicate clause. No predicate expansion is presumed.
6. **Readiness reassessment.** Only after owner decisions are approved, reassess the existing M2.9.3/M2.9.6 read-side and adapter evidence gates. A semantic closure does not establish runtime capability.

These items can be prepared in parallel by their owners, but LV-02 depends on LV-01's format-identity finding. The final predicate/readiness review depends on all relevant owner decisions. If an owner finds that the required authority does not exist, record the gate as blocked rather than designing an unapproved substitute.

## 9. Gate evidence and status transition rules

A gate status may move from BLOCKED to OWNER-DECISION-RECORDED only when the accountable owner has approved a durable contract/decision artifact and the artifact is linked in the gate register.

A gate may move to SEMANTICALLY-CLOSED only after:
- the required owner decision is explicit;
- consulted owners have reviewed any cross-domain effect;
- the Launch Predicate owner confirms no unauthorized predicate expansion;
- the exact residual implementation/adapter evidence is listed separately.

A gate must not move to IMPLEMENTATION-READY merely because a design document is approved. Implementation readiness requires the existing read-side integration, same-UoW/snapshot and adapter evidence gates to be independently satisfied.

No gate in this plan is currently closed. The state vocabulary above is a planning convention for tracking owner deliverables; it does not add a persisted Evidence status or runtime enum.

## 10. Consolidated evidence checklist

| Gate | Minimum owner evidence | Required consumer review | Current status |
|---|---|---|---|
| LA-01 | Host observation authority, identity/binding, durability, read/revalidation, retention and failure taxonomy | M2.7.3 + Launch Predicate/Evidence owners | BLOCKED |
| LV-01 | Existing Evidence record format identity/version authority or explicit absence finding | M2.9.2 + M2.9.6 + Evidence owner | BLOCKED |
| LV-02 | Historical compatibility matrix and deterministic unsupported/legacy handling | Evidence Record owner + Predicate owner | BLOCKED |
| VS-01 | Explicit failed/rejected relationship or explicit no-mapping, scope and transition authority | AUTH-30.6 + M2.9.2 status/projection owner | BLOCKED |

## 11. Relationship to existing gaps and readiness

This plan does not close any runtime gap in the existing M2.9.3/M2.9.6 register.

- G-02 one-connection integration remains subject to adapter proof.
- G-03 stable snapshot lifecycle remains open pending adapter evidence.
- G-04/G-05/G-07/G-08/G-10 required authoritative readers remain subject to owner-defined read capability and same-UoW integration.
- G-09/G-11/G-12 ledger pagination, transaction membership and integrity semantics remain subject to adapter evidence.
- G-13 projection source alignment remains separate from Launch event uniqueness.
- G-14 snapshot invalidation/error distinction and G-15 adapter consistency evidence remain open.
- G-16 semantic predicate mapping is improved by AUTH-31.2.9/31.2.10, but actual reader mapping and runtime proof remain outstanding.
- LQ-01/LQ-02 and TX-01/TX-02 remain BLOCKED.
- LA-01, LV-01, LV-02 and VS-01 remain BLOCKED until the owner evidence described above is approved.

**Overall Launch Evidence verification remains NOT READY / BLOCKED.** No profile/check identifier allocation, verifier implementation or status transition work should begin based solely on this plan.

## 12. Explicit non-authorization and safety boundary

This document is a planning and ownership artifact only. It does not:

- implement or execute a verifier, repository, adapter, reducer, migration, fixture or test;
- create a Host observation record, table, field, event, log, persistence mechanism or read API;
- allocate or infer an Evidence record version, profile ID, check ID or verifier version;
- define a new historical migration or reinterpret existing Evidence records;
- map failed to rejected, add enum aliases, write status values or authorize transitions;
- alter Evidence source admission, Evidence association, event schemas, payloads, ReasonCodes or transaction boundaries;
- add SQL, tables, columns, indexes, migrations, retention durations or cleanup behavior;
- add Projection reads to Launch event matching, uniqueness or transaction-group membership proof;
- authorize process creation, production credentials, Executor activation or external side effects;
- inspect historical assets.

execution_enabled=false; all Executors remain disabled. PR #102 must remain Open, Draft and unmerged. No code or tests are changed.

---

Documentation-only owner gate closure plan. No implementation or runtime readiness is claimed.
