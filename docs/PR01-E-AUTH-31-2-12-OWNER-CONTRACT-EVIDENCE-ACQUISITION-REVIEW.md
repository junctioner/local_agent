# PR01-E AUTH-31.2.12 — Owner Contract Evidence Acquisition Review

- Workstream: WP01 / PR01-E
- Status: existing owner decisions acquired and reconciled; LA-01 remains BLOCKED; LV-01 and VS-01 have recorded semantic decisions but retain their separately identified contract/implementation limits; LV-02 is PARTIAL and remains BLOCKED for complete compatibility closure
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.11 — Residual Owner Gate Closure Plan
- Scope: only EvidenceType=launch, source_type=native_host, execution.start_failed@1
- Change class: documentation-only evidence inventory and gate-status reconciliation
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and review result

AUTH-31.2.11 requested an acquisition review of existing owner-authored contracts and decision records for LA-01, LV-01, LV-02 and VS-01. This review re-read the current PR branch sources and distinguishes:

1. an owner decision already recorded;
2. a domain contract or compatibility matrix that remains incomplete;
3. runtime/read-side/adapter evidence that has not been produced.

**Important correction to the residual gate framing:** it is inaccurate to treat all four items as having no prior owner decision. AUTH-31.2.1 already records conservative decisions for Evidence record version, historical compatibility posture, failed-versus-rejected vocabulary, and durable Host observation. AUTH-30.6 also records the general verification-status rules. These decisions must be reused rather than requested again.

The evidence does not close every underlying gate:

- LA-01 remains BLOCKED: the normative Host trigger exists, but durable independent observation/read/revalidation is not specified.
- LV-01 has a recorded decision not to infer or allocate a record version, and the physical Evidence schema confirms no version field. The decision is semantically recorded; no positive Evidence format/version authority exists.
- LV-02 has a recorded conservative fallback for unsupported/uninterpretable records, but no complete historical compatibility matrix or legacy interpretation contract. It remains PARTIAL / BLOCKED.
- VS-01 has a recorded explicit no-mapping decision: failed and rejected remain distinct. The vocabulary question is semantically closed for the current Launch scope; status transition/profile implementation remains blocked.

This review does not create a new owner decision, profile, check, schema, field, event, API or runtime behavior.

## 2. Fixed scope and invariants

The admitted case remains exactly:

- EvidenceType=launch;
- source_type=native_host;
- owning Host event=execution.start_failed@1;
- Evidence association=task_id + execution_attempt_id;
- event envelope=task_id + execution_attempt_id + host_session_id;
- host_session_id remains event-envelope-only.

The existing trigger remains an explicit OS process-creation API failure observed by Host, with Host establishing that the target process was not created. PID absence, unsupported permission-denied inference, uncertain process creation and Host crash in the creation window do not qualify.

The existing event payload remains evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started and observed_at_utc. Evidence remains metadata-only; storage_ref remains NULL. No broader launch source/event/association use case is admitted.

## 3. Evidence inventory

The following existing branch documents were fetched and reviewed:

| Source | Relevant authority | Evidence acquired |
|---|---|---|
| M2.7.3-AUDIT-STATE-EVIDENCE-DESIGN.md | §§4.3, 5.2.1 and 8 | Host trigger and event catalog; exact start_failed contract |
| M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md | Evidence DDL and projection DDL | Physical Evidence columns and persisted projection vocabulary |
| PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md | §§1–4 and owner decisions | No complete per-type catalog; only narrow Launch source/event admission |
| PR01-E-AUTH-26-EVIDENCE-VERIFICATION-PROFILE-AND-STATUS-TRANSITION-AUDIT.md | §§1–6 and 9–11 | No assigned EvidenceType profile; status semantics and open profile gates |
| PR01-E-AUTH-28-4-LAUNCH-EVIDENCE-VERIFICATION-APPROVAL-PACKET.md | §§10–14 | Eight Launch owner selections recorded; narrow use case and limits |
| PR01-E-AUTH-30-4-PER-TYPE-AUTHORITATIVE-RECORD-AND-METADATA-CONTRACT-CLOSURE-APPROVAL-PACKET.md | §5.4 and owner register | Exact Host start_failed record authority and association boundary |
| PR01-E-AUTH-30-6-PER-TYPE-CHECK-PREDICATES-AND-VERIFICATION-STATUS-SEMANTICS-CLOSURE-APPROVAL-PACKET.md | §§2, 4.4, 6–8 | Launch predicate and status semantics; A30.6 owner decisions |
| PR01-E-AUTH-31-2-1-LAUNCH-EVIDENCE-READ-SIDE-AUTHORITY-AND-LIFECYCLE-DECISION-PACKET.md | §§2–4 | Seven conservative Launch read-side/lifecycle decisions recorded |
| PR01-E-AUTH-31-2-9-LAUNCH-EVIDENCE-PREDICATE-READ-SET-TRACEABILITY-CLOSURE.md | P-01–P-20 | Predicate-to-authoritative-read mapping |
| PR01-E-AUTH-31-2-10-CROSS-OWNER-READ-SET-RECONCILIATION-REVIEW.md | §§3–6 | Cross-owner scope reconciliation |
| PR01-E-AUTH-31-2-11-RESIDUAL-OWNER-GATE-CLOSURE-PLAN.md | §§4–7 | Requested evidence and acceptance criteria |

The source documents are on this PR's design branch. Their existence and content are evidence of documented design decisions, not proof that runtime code or an adapter implements them.

## 4. LA-01 — Durable Host launch-adapter observation

### 4.1 Evidence found

M2.7.3 §4.3 and its execution state transition table define the required Host observation: the operating-system process-creation call must explicitly fail and Host must know the process was not created. M2.7.3 §5.2.1 records execution.start_failed as Host-authored, with task_id, execution_attempt_id and host_session_id in the event envelope, and evidence_id, PROCESS_CREATE_FAILED, side_effect_status=not_started and observed_at_utc in the payload. The event is attempt-singleton and belongs to the same UoW as evidence.registered, task.state_changed and attempt/task projections.

AUTH-28.4 records B for:
- the narrow Launch use case and Host-authored event authority;
- the explicit process-creation failure trigger;
- the exact source/association boundary;
- same-UoW writer atomicity;
- metadata-only storage and status semantics.

AUTH-30.4 §5.4 and AUTH-30.6 §4.4 preserve the same narrow authoritative event and predicate. AUTH-31.2.1 A31.2.1-07 explicitly records B: the event alone must not be treated as proof that the underlying OS observation is independently revalidatable; a Host launch-adapter observation/read contract is required first.

### 4.2 Evidence not found

No reviewed owner contract supplies all of the following for a durable observation distinct from the normative event:
- durable observation identity and persistence boundary;
- exact binding to the launch attempt and event;
- authoritative post-call read path;
- retention/lifecycle authority;
- same-ReadOnlyUnitOfWork/snapshot integration;
- later revalidation proposition and deterministic missing/unavailable/ambiguous/conflict handling.

The event's Host authorship and normative trigger do not, by themselves, establish these missing read-side capabilities.

### 4.3 Reconciled disposition

**LA-01: BLOCKED — no new owner decision required; existing decision is already recorded.**

Required next evidence is implementation-independent owner contract evidence from the Host Launch Adapter owner, or an explicit owner finding that no durable independent observation exists. If no such source exists, LA-01 remains blocked; no substitute storage design is invented here.

No new table, event, payload field, log, adapter API, retention duration or Evidence association is authorized.

## 5. LV-01 — Evidence record format identity/version

### 5.1 Evidence found

M2.9.2 Evidence DDL contains:
- evidence_id;
- task_id;
- execution_attempt_id;
- result_id;
- evidence_type;
- source_type;
- content_digest;
- storage_ref;
- recorded_at_utc.

It does not contain schema_version, record_version, profile_id or check_id.

AUTH-31.2.1 A31.2.1-05 explicitly records B: do not infer or allocate an Evidence record version from execution.start_failed@1 or evidence.registered@1; unsupported or uninterpretable historical records remain unverified. The packet states that the physical Evidence row currently has no schema_version, record_version, profile_id or check_id and adds none.

AUTH-30.4 §5.4 distinguishes the event contract version execution.start_failed@1 from the Evidence source and association. AUTH-24 and AUTH-26 likewise distinguish Evidence catalog/profile assignments from event schema versions. AUTH-26 confirms no EvidenceType has an assigned profile.

### 5.2 Evidence not found

No positive Evidence record-format identity/version authority or persisted version field was found for this Launch record. No separately approved Evidence format identifier is assigned.

### 5.3 Reconciled disposition

**LV-01: SEMANTIC DECISION RECORDED; format authority remains absent.**

The current owner decision is sufficient to close the question of whether event schema v1 can be reused as Evidence record version 1: it cannot. It is not sufficient to claim that a versioned Evidence record contract exists.

Required future evidence, if a positive record format identity is needed, is a separate Evidence Record owner decision defining the exact existing authority or proposing a separately authorized format change. Until then, do not infer a version; preserve the existing unverified/UNVERIFIABLE treatment.

No field, version, profile ID, check ID, schema or migration is added.

## 6. LV-02 — Historical format compatibility

### 6.1 Evidence found

AUTH-31.2.1 A31.2.1-05 explicitly records that unsupported or uninterpretable historical Evidence records remain unverified. AUTH-30.4 §4 defines the general behavior for unknown required versions/representations: remain unverified and do not compare across guessed versions. AUTH-30.6 §2.2 states that unsupported or unknown versions/representations remain unverified and must not be coerced or normalized by guess.

AUTH-30.6 also distinguishes missing records, unavailable sources, ambiguous identity, unsupported versions and missing owner contracts. These conditions are not definitive verification failures.

### 6.2 Evidence not found

No complete Launch-specific historical compatibility matrix was found that enumerates:
- supported record formats and their exact authoritative identities;
- any legacy format with no explicit version marker;
- the exact conditions under which a legacy interpretation is allowed;
- unsupported/malformed/unavailable/conflicting record classifications;
- whether and how a later profile may re-evaluate historical records without retroactive reinterpretation.

The general fail-closed rule does not constitute a full historical compatibility contract.

### 6.3 Reconciled disposition

**LV-02: PARTIAL / BLOCKED.**

The conservative fallback is already recorded and must not be re-approved: unknown, unsupported or uninterpretable formats cannot be guessed into a newer format and remain unverified/UNVERIFIABLE. The Evidence Record owner still owes a complete compatibility matrix or an explicit statement that no legacy interpretation is supported.

No historical record is rewritten, backfilled, migrated or assigned an inferred version.

## 7. VS-01 — failed versus rejected status semantics

### 7.1 Evidence found

AUTH-30.6 §2.1 defines the semantic verification status vocabulary:
- unverified;
- verified;
- failed;
- not_applicable.

AUTH-30.6 §2.2 defines the distinction between definitive mismatch and missing/unavailable/ambiguous/unsupported inputs. A definitive mismatch may support failed only where an approved profile says so. Missing, unavailable, ambiguous, unsupported or missing-contract inputs remain unverified. AUTH-30.6 A30.6-01 through A30.6-08 owner selections are recorded in §8; no per-type profile/check ID is assigned.

M2.9.2 defines the physical evidence_state_projection.verification_state constraint as unverified, verified or rejected. That persisted projection vocabulary does not itself define the semantic meaning of AUTH-30.6 failed.

AUTH-31.2.1 A31.2.1-06 explicitly records B: preserve failed and rejected as distinct until an explicit authoritative mapping is approved; do not write one as a substitute for the other. It further records that no enum alias, translation, migration or status write is authorized, and that initial status remains unverified.

### 7.2 Evidence not found

No approved mapping from failed to rejected, or from rejected to failed, was found. No transition graph or Launch profile authorizes a persisted status transition.

### 7.3 Reconciled disposition

**VS-01: SEMANTICALLY CLOSED FOR THE CURRENT LAUNCH SCOPE — explicit no-mapping decision recorded.**

This closes the question whether the two terms may be treated as synonyms: they may not. It does not close implementation readiness, assign a profile/check, or authorize status writes. The projection's persisted rejected value and the manifest's semantic failed outcome must remain distinct unless a future owner-approved mapping explicitly changes that decision.

## 8. Corrected gate register

| Gate | Acquired evidence | Reconciled state | Remaining requirement |
|---|---|---|---|
| LA-01 | M2.7.3 trigger/event contract; AUTH-28.4; AUTH-31.2.1 A31.2.1-07 | BLOCKED | Host durable observation/read/revalidation contract or explicit no-source finding |
| LV-01 | M2.9.2 Evidence DDL; AUTH-31.2.1 A31.2.1-05; AUTH-30.4 | SEMANTIC DECISION RECORDED; NO POSITIVE FORMAT AUTHORITY | If a versioned format is required, separate owner-approved format authority/change |
| LV-02 | AUTH-31.2.1 A31.2.1-05; AUTH-30.4 §4; AUTH-30.6 §2.2 | PARTIAL / BLOCKED | Complete historical compatibility matrix or explicit no-legacy-support decision |
| VS-01 | M2.9.2 projection enum; AUTH-30.6 §§2 and 8; AUTH-31.2.1 A31.2.1-06 | SEMANTICALLY CLOSED — NO MAPPING | No further mapping decision required for current scope; profile and transition implementation remain separately blocked |

The gate labels above describe design evidence only. They are not persisted Evidence status values.

## 9. Corrections to AUTH-31.2.11 planning assumptions

AUTH-31.2.11 remains a valid owner-delivery checklist, but its statement that all four gates have no owner decisions must be refined by this acquisition result:

1. Do not re-request the LV-01 decision not to infer/allocate an Evidence version; it is already recorded in AUTH-31.2.1.
2. Do not re-request the VS-01 decision to keep failed and rejected distinct; it is already recorded in AUTH-31.2.1.
3. Treat LV-02 as a remaining compatibility-detail gap, not as absence of all historical handling policy.
4. Treat LA-01 as the outstanding missing Host owner contract, while preserving the already recorded decision that the event alone is not independent revalidation.
5. Do not infer that any of these semantic decisions closes M2.9.3/M2.9.6 runtime read-side or adapter evidence gaps.

This review supersedes only the gate-status interpretation in the planning register. It does not rewrite AUTH-31.2.11 or alter the underlying owner decisions.

## 10. Remaining readiness gates

Even after the semantic items above are reconciled, Launch Evidence verification remains NOT READY / BLOCKED until the separately required capabilities and evidence exist:

- one ReadOnlyUnitOfWork, one SQLite connection and one stable logical snapshot;
- authoritative Evidence, Attempt, Task, Audit Event, ledger-head and transaction-group readers in that same snapshot;
- complete bounded event scan from sequence 1 through captured ledger head;
- transaction-group membership, count, ordinal, sequence and hash-chain integrity proof;
- deterministic separation of MISSING, AMBIGUOUS_DUPLICATE, FAIL, UNAVAILABLE and UNVERIFIABLE;
- read-only capability boundary and invalidation/retry evidence;
- Host launch-adapter observation authority if independent revalidation remains a required check;
- a separately approved per-type Launch profile/check set before any overall Evidence verified conclusion.

No profile/check identifier allocation or verifier implementation is authorized by this review.

## 11. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:

- create a Host observation record, persistence mechanism, event, payload field, log, reader or adapter API;
- allocate an Evidence record version, profile ID, check ID or verifier version;
- define or migrate a historical Evidence format;
- map failed to rejected or rejected to failed;
- add an enum alias, status transition, status write or projection update;
- add SQL, tables, columns, indexes, migrations, retention durations or cleanup behavior;
- widen Evidence source admission, association tuples, event types or ReasonCodes;
- add Projection reads to event matching, uniqueness or transaction-group membership proof;
- authorize process creation, production credentials, Executor activation or external side effects;
- inspect historical assets.

execution_enabled=false; all Executors remain disabled. PR #102 must remain Open, Draft and unmerged. No code or tests are changed.

---

Documentation-only owner evidence acquisition review. Existing decisions are reused; unresolved owner and runtime evidence gaps remain explicit.
