# PR01-E AUTH-31.2.13 — Host Launch Adapter Authority Gap Analysis

- Workstream: WP01 / PR01-E
- Status: analysis complete; LA-01 remains BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.12 — Owner Contract Evidence Acquisition Review
- Scope: only EvidenceType=launch, source_type=native_host, execution.start_failed@1
- Change class: documentation-only architecture and source inventory
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Executive determination

The repository defines the normative condition for execution.start_failed@1, and it defines an append-only Audit Event store and recovery observation model. It does not define or implement a durable, independently readable Host observation of the operating-system process-creation API result that underlies the event.

The critical distinction is:

1. Normative trigger: Host must observe an explicit process-creation API failure and establish that the target process was not created.
2. Persisted business fact: Host may append execution.start_failed@1, evidence.registered@1, task.state_changed and related projections atomically in the Audit/SQLite UoW.
3. Independent observation authority: a separately specified source, identity/binding, durability boundary and read/revalidation contract for the underlying Host adapter observation.

The first two are described at design level. The third is not.

The existing event is not accepted as independent proof of its own underlying observation. AUTH-31.2.1 A31.2.1-07 already records that decision. The current analysis confirms that no reviewed Host, EventStore or Recovery contract supersedes it.

**Final disposition: LA-01 remains BLOCKED.** The gap is architectural and implementation-level, not a missing event payload field. No design proposal in this analysis authorizes a new persistence mechanism, event, field, API or Windows process operation.

## 2. Evidence reviewed

The current PR #102 branch was read at head 89e8fc73a796ea0c4ab554d158cb1457cbcdf239 before this analysis.

| Source | Relevant sections / inspected source | Finding |
|---|---|---|
| M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md | §§4.3–4.4, 5.2.1, 5.2.4, 6.1–6.4, 7 | Defines explicit process-creation failure semantics, Host-authored event, transaction atomicity and audit chain; does not define an independent durable launch-call observation object/read path |
| M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md | §§1–3, 5–7 | Defines modular Host layers, connection-scoped HostSession, repository/UoW boundaries and future service placeholders; no launch observation reader/adapter contract |
| M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md | §§1–2, 6–7 | Defines append-only audit facts, transaction groups and hash chain; event persistence occurs within the SQLite UoW; AuditEvent is not an independent OS-call observation source |
| M2.9.7-RECOVERY-EVIDENCE-BACKUP-AND-MANUAL-REMEDIATION-DESIGN.md | §§2–5 | Treats ProcessObservation as a future ProcessSupervisor source; no production ProcessSupervisor; recovery is evidence-based read/reconciliation, not execution |
| M2.10.13-WP08-RECOVERY-RECONCILIATION-BACKUP-DESIGN.md | §§1–4 | Explicitly states that the production ProcessSupervisor adapter is absent/unavailable; recovery does not enumerate or take over Windows processes |
| M2.10.15-WP10-FIREFOX-EXTENSION-NATIVE-HOST-INTEGRATION-DESIGN.md | §§1–3 | Defines Extension as adapter/UI and Host as authority; does not provide a Host process-launch observation source |
| AUTH-31.2.1-LAUNCH-EVIDENCE-READ-SIDE-AUTHORITY-AND-LIFECYCLE-DECISION-PACKET.md | A31.2.1-07, §§4–5 | Explicitly rejects treating the event alone as independently revalidatable; durable observation source/identity/persistence/retention/lookup/revalidation remain an owner-contract gap |
| AUTH-31.2.7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md | §§4–7, 10–12 | Defines same-snapshot read-side requirements, but does not create a Host process observation record or source |
| AUTH-31.2.12-OWNER-CONTRACT-EVIDENCE-ACQUISITION-REVIEW.md | §§4, 10 | Records LA-01 as BLOCKED pending Host owner evidence |

### 2.1 Current source inventory

The following current branch paths were inspected:

- host/clea_native_host.py
- host/clea_host/application/task_request_factory.py
- host/clea_host/ports/
- host/clea_host/infrastructure/
- host/clea_host/domain/

The Native Host entry point currently validates and registers tasks, handles health/session protocol, and provides task/result queries over its existing task store. The executor identifier allowlist is a vocabulary/schema constraint; it is not an enabled executor or process launcher.

The inspected ports/ and infrastructure/ directories contain only the currently listed minimal ports/infrastructure modules; no ProcessSupervisor, process-creation adapter, launch observation repository, durable observation reader or Evidence/Audit read-side implementation was found in this source inventory.

This is a bounded inventory of the current branch source tree, not a claim that every possible external or untracked machine artifact was inspected.

## 3. Authority decomposition

| Layer | Existing authority | What it proves | What it does not prove |
|---|---|---|---|
| OS process-creation call | M2.7.3 normative trigger requirement | The required proposition that a qualifying Host observation must establish | No concrete implemented adapter, captured result record or independent read authority is identified |
| Host Application / Domain | M2.9.3 layering and M2.7.3 state/event rules | Host owns validation, state transition and event orchestration | No specific launch-observation owner contract or durable observation object |
| Audit EventStore | M2.9.6 append-only AuditEvent/AuditTransaction and hash chain | Integrity and transaction membership of persisted event records, subject to its assumptions | Truth of the underlying OS call result; independent revalidation of that result |
| Evidence metadata | M2.7.3 and AUTH-30.x / AUTH-31.2 | Metadata identity and approved association for the narrow Launch case | No process-call bytes or independent observation source; storage_ref remains NULL |
| Recovery / ProcessSupervisor | M2.9.7 and M2.10.13 future ProcessSupervisor Port | A future path for attempt-scoped process observation and reconciliation | No currently available production adapter; no proof of a past process-creation API return |
| HostSession | M2.9.3 connection-scoped session and host.session_started/ended events | Session identity and recorded lifecycle facts where those events exist | No process-creation observation and no independent session-lifecycle predicate for this Launch profile |

## 4. Why existing mechanisms do not close LA-01

### 4.1 execution.start_failed is the resulting assertion, not independent corroboration

M2.7.3 §5.2.4 requires Host to emit execution.start_failed only after an explicit process-creation API failure and confirmation that the target process was not created. It also defines the payload and same-UoW relationship.

That contract defines when the event is permitted. It does not define a separate durable observation source from which a later verifier can independently re-read the OS adapter's result. Treating the event as both the assertion and independent proof of that assertion would collapse the distinction explicitly preserved by AUTH-31.2.1 A31.2.1-07.

### 4.2 Audit hash-chain integrity is not external truth

M2.9.6 and M2.7.3 define event immutability, sequence/hash continuity and transaction-group consistency. These mechanisms can establish that the persisted event history is internally consistent under the documented trust assumptions.

They cannot establish that the operating-system API actually returned the claimed result, that the process was not created, or that a Host-authored payload is independently corroborated. A valid hash chain proves integrity of the recorded bytes, not the real-world truth of the observation.

### 4.3 Same-UoW atomicity does not provide pre-commit observation durability

M2.7.3 requires the start-failure event, Evidence registration and state/projection updates to commit atomically. M2.9.6 makes the Audit Event append and related projections part of a SQLite transaction.

This ensures all-or-nothing persistence of the business facts when the transaction outcome is known. It does not, by itself, specify a durable observation record that survives a Host crash before that transaction commits, nor a separate read path for revalidation.

The existing design explicitly leaves uncertain process creation / Host crash during the creation window as UNKNOWN/RECOVERY_REQUIRED rather than inventing a start-failure fact. This behavior is correct and must remain.

### 4.4 Recovery ProcessObservation is a future capability

M2.9.7 and M2.10.13 describe ProcessObservation through a future ProcessSupervisor Port. M2.10.13 explicitly says the production adapter does not exist and that recovery must not enumerate Windows processes in its absence.

The recovery observation types PROCESS_IDENTITY_OBSERVED and PROCESS_EXIT_OBSERVED concern process identity or exit observations. They are not a record of the return value from the original process-creation API call. They cannot be substituted for the exact start-failure observation.

Recovery also cannot retroactively recreate an observation that was never durably recorded. User statements, imported logs, PID_NOT_FOUND, process-name matching or a missing process entry are not authoritative substitutes.

### 4.5 Authorization snapshots are unrelated

M2.7.3's immutable risk-notice and confirmation-view snapshots demonstrate a pattern for preserving authorization presentation artifacts. They concern authorization content and challenge binding, not OS process creation. They do not establish a reusable launch-observation authority and must not be repurposed by analogy without an owning contract.

## 5. LA-01 gap matrix

| Required dimension | Existing evidence | Assessment |
|---|---|---|
| Observation proposition | Explicit OS process-creation API failure and target process not created | Defined normatively |
| Authoritative producer | Host is the only permitted event author | Role defined; concrete launch adapter/owner contract not identified |
| Observation identity | Event/evidence IDs exist for resulting persisted facts | No independent observation identity/binding contract |
| Attempt binding | task_id + execution_attempt_id for Launch Evidence; host_session_id event envelope only | Resulting event association defined; independent observation binding absent |
| Durability boundary | Audit/Evidence facts persist in same SQLite UoW | No independent pre-commit observation durability contract |
| Read authority | RO-UoW requirements exist for database facts | No Host launch-adapter observation read capability |
| Revalidation | AUTH-31.2.1 requires a separately defined owner contract | Missing |
| Retention | Audit/Evidence retention baseline exists for referencing records | No specific independent observation retention contract |
| Crash/concurrency boundary | Uncertain creation outcome remains UNKNOWN; Audit transaction atomicity defined | No adapter-specific proof for observation loss, commit uncertainty or concurrent launch attempts |
| Failure taxonomy | General FAIL/UNVERIFIABLE and recovery classifications exist | No adapter-owned classification of unavailable, ambiguous, unsupported or contradictory launch observations |

## 6. Required owner clarification before any future contract proposal

The Host Launch Adapter owner must first answer, using existing implementation evidence or an explicit no-capability statement:

1. Is there a concrete process-creation adapter in the current implementation? If yes, identify its exact source file, call boundary and owner. If no, state that no production adapter exists.
2. Does that adapter produce any independently durable observation of the exact OS API return result? Identify the existing record and persistence boundary; do not propose a new one in this analysis.
3. Can the observation be re-read after the original Host call/session has ended, without trusting the execution.start_failed event as the sole source?
4. How is the observation bound to the exact task, attempt and Host installation/session without treating host_session_id as a new Evidence manifest association?
5. What is the documented behavior for process creation success, explicit failure, uncertain outcome, exception, Host crash, persistence failure, duplicate/concurrent attempt and unavailable read?
6. What retention and version/format authority applies to the observation, and how is a historical observation interpreted without guessing?
7. Can the observation be read under the approved read-only UoW/snapshot boundary, or does a separately approved authority boundary exist?

A statement that an event is written to SQLite, a hash chain is valid, or a PID is absent does not answer these questions.

## 7. Recommended disposition and next work

**Recommendation: keep LA-01 BLOCKED and do not draft a new persistence/API design yet.**

The current evidence indicates there is no production launch adapter or independent ProcessSupervisor observation source in the inspected implementation. The next safe action is a narrowly scoped Host owner fact-finding response:

- identify whether a process-creation adapter exists at all;
- identify whether any existing durable observation exists;
- if either does not exist, record that absence explicitly;
- do not assign a person/team name where the repository only defines an owner role;
- do not turn a future ProcessSupervisor proposal into current evidence.

Only after that owner response should a later design stage determine whether an existing authoritative source can be reused or whether a separately authorized contract change is needed. This analysis does not choose the latter.

### Gate result

- LA-01: **BLOCKED**.
- AUTH-31.2.1 A31.2.1-07: existing conservative decision preserved.
- AUTH-31.2.12 LA-01 finding: confirmed and refined by current source inventory.
- Launch Evidence verification: **NOT READY / BLOCKED**.
- No basis to advance Launch Evidence to implementation-ready or verification-ready.

## 8. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:

- implement or enable a process launcher, ProcessSupervisor, Executor or Windows process API call;
- create an observation record, table, column, event, payload field, Evidence type, ReasonCode, repository method, Port, API, log or file;
- define a new retention duration, version, schema, migration or recovery classification;
- use PID absence, process enumeration, process names, caller/Extension/Executor statements or imported files as a substitute for the Host API result;
- alter the approved task_id + execution_attempt_id Evidence association or add host_session_id to Evidence;
- change Audit Event semantics, transaction boundaries, RO-UoW rules, verification statuses or Launch predicates;
- authorize code changes, tests, production credentials or side effects.

execution_enabled=false; all Executors remain disabled. PR #102 must remain Open, Draft and unmerged. No code or tests are changed.

---

Documentation-only Host Launch Adapter authority gap analysis. The normative start-failure trigger exists; independent durable observation and revalidation authority does not.
## 10. Superseding LA-01 logical design decision — 2026-12-16

The architectural gap identified in this analysis is now addressed at logical design level by `docs/WP01-PR01-C05-LA-01-DURABLE-PROCESS-CREATION-OBSERVATION-CONTRACT.md`. The selected design introduces a dedicated append-only ProcessCreationObservation captured at the exact process-creation API boundary, committed independently before the business event UoW, and independently read in the same stable Launch predicate snapshot.

This supersedes the earlier statement that no replacement design is defined. The factual source inventory in §§2–3 remains valid for the source revision actually inspected; this addendum does not claim that an adapter or durable store has since been implemented.

The existing execution.start_failed event remains a business assertion, not independent proof. The new logical observation contract does not change Evidence manifest fields, event payload, ReasonCodes, or M2.7.3 eligibility. Physical schema/migration, Windows API failure eligibility matrix, implementation and runtime evidence remain open. LA-01 is therefore logically designed but not implementation-ready; Launch verification remains BLOCKED.
