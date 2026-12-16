# PR01-E AUTH-31.2.10 — Cross-Owner Read-Set Reconciliation Review

- Workstream: WP01 / PR01-E
- Status: cross-owner semantic reconciliation recorded; runtime and owner-evidence gates remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2.9 — Launch Evidence Predicate Read-Set Traceability Closure
- Scope: EvidenceType=launch, source_type=native_host, owning event=execution.start_failed@1
- Decision policy: apply the standing instruction to use the recommended conservative values without pausing for item-by-item confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and determination

AUTH-31.2.9 mapped the admitted Launch predicate to logical authoritative read capabilities and explicitly left four cross-owner questions unresolved. This review reconciles those questions against the current M2.9.3, M2.9.5, M2.9.6, M2.7.3 and AUTH-31.2.1 through AUTH-31.2.9 contracts.

**Determination:** the Task revision/binding and Projection cursor scope questions are resolved conservatively for this narrow Launch predicate. Durable Host observation and Evidence format/status semantics remain blocked because the owning contracts do not yet supply the required authoritative facts or explicit mappings.

This review does not expand the admitted predicate, create a new Evidence profile/check, add a reader/API/schema/field, or claim runtime readiness.

## 2. Fixed scope and authority baseline

The only admitted Launch case remains:

- EvidenceType=launch;
- Evidence source_type=native_host;
- owning event=execution.start_failed@1;
- Evidence association=task_id + execution_attempt_id;
- event-envelope association=task_id + execution_attempt_id + host_session_id;
- host_session_id remains event-envelope-only.

Relevant authority:

| Source | Authority used in this reconciliation |
|---|---|
| M2.7.3 | Event meaning, Host producer authority, event envelope and process-creation-failure trigger semantics |
| M2.9.2 | Physical Evidence, Task revision, audit transaction/event and projection records |
| M2.9.3 | Repository, read-only Port and ReadOnlyUnitOfWork boundaries |
| M2.9.5 | Authorization workflow revision/binding requirements; applicable to authorization, not automatically to Launch Evidence |
| M2.9.6 | Authoritative audit ledger, transaction grouping, event ordering, hash chain and writer-side atomicity |
| AUTH-30.2 / AUTH-30.3 / AUTH-30.4 | Exact source admission, association tuple and per-type authoritative record boundaries |
| AUTH-30.6 | Initial unverified status and separately approved verification profile/check requirements |
| AUTH-31.2.1 through AUTH-31.2.9 | Narrow Launch decisions, read-side requirements, projection exclusion and predicate-to-reader traceability |

No lower-level document is treated as authority to silently amend a higher-level event, Evidence, association or status contract.

## 3. Reconciliation decisions

### 3.1 Task revision/binding is not part of the current admitted Launch read set

**Recommended decision: CLOSE the scope question as NOT REQUIRED for the currently admitted Launch predicate.**

Existing authority:

- AUTH-30.3 and AUTH-30.4 admit the Launch Evidence association tuple task_id + execution_attempt_id.
- AUTH-31.2.1 and AUTH-31.2.2 retain that exact association and do not add request_revision or policy binding to the Evidence association.
- AUTH-31.2.9 P-04 validates authoritative Task identity and the exact task association across Evidence, Attempt and the qualifying event.
- AUTH-31.2.9 P-05 already states that exact Task revision/binding facts are conditional: read them only if an already-approved Launch predicate clause explicitly depends on them.
- M2.9.3 defines TaskRecord.current_revision and immutable TaskRevision records, but the existence of those records does not make every Evidence type revision-scoped.
- M2.9.5 requires task revision, request digest and policy binding revalidation for AuthorizationService. That authorization-specific requirement must not be transplanted into the separate Launch start-failure Evidence predicate without an approved Launch clause.

Reconciled rule:

1. The current Launch predicate reads the authoritative Task record needed to validate task identity and the admitted Evidence/Attempt/event associations.
2. It does not require reading TaskRevision, current_revision, request_digest or policy binding solely because those fields exist or are required by M2.9.5 AuthorizationService.
3. No Task revision/binding reader is admitted as a mandatory Launch read-set member under AUTH-31.2.9.
4. If a future approved Launch clause explicitly requires a particular immutable revision or binding, that clause must identify its authority, exact comparison, same-snapshot requirement and failure disposition before the reader becomes mandatory.
5. A projection or current_revision value must not be used to invent a historical revision binding.

Owner and disposition:

- Primary owner: Launch Evidence Predicate owner.
- Consulted owner: M2.9.3 Task Repository owner.
- Status: **CLOSED — current predicate does not require Task revision/binding.**
- Residual: implementation must still provide the authoritative Task identity read required by P-04; this decision does not close G-05/G-15 or prove an adapter capability.

### 3.2 Projection cursor references are not transaction-group membership proof

**Recommended decision: CLOSE the scope question by excluding Projection cursor references from the Launch transaction-group membership proof.**

Existing authority:

- M2.9.6 makes audit_events and audit transaction metadata the authoritative historical record of committed event groups. The transaction group is established through transaction identity, expected membership/count, transaction ordinal, sequence range and event membership.
- M2.9.3 distinguishes authoritative records and read-only projections. Its ReadOnlyUnitOfWork declaration does not itself expose all of the Evidence, Attempt, Audit Event, ledger-head or transaction-group readers required by AUTH-31.2.
- AUTH-31.2.6 requires transaction-group metadata and membership to be read and validated with the authoritative ledger prefix.
- AUTH-31.2.8 defines projections as derived read models. A projection cursor points to an aggregate-relevant event; it cannot prove the completeness of an event history, the existence/absence/uniqueness of a Launch event, or transaction-group membership.
- AUTH-31.2.9 already excludes projections from event matching and uniqueness and explicitly preserves this unresolved wording for owner reconciliation.

Reconciled distinction:

| Question | Authoritative proof |
|---|---|
| Does the exact Launch event exist, and is it unique? | Complete authoritative Audit Event scan bounded by the captured ledger head |
| Does the event belong to a committed transaction group? | Authoritative transaction metadata plus complete event membership, count, ordinal and sequence consistency |
| Is the ledger prefix intact? | Authoritative event sequence, hash chain, genesis/profile metadata and captured head |
| Is a derived aggregate projection current and correct? | A separate projection-source alignment check, only if an independently approved predicate requires that projection |

The same-UoW writer invariant that updates a projection with its corresponding event does not make the projection cursor a substitute for the transaction membership record. Nor does it make projection-row validation a prerequisite for proving the event's transaction membership.

Reconciled rule:

1. No Projection cursor reference is required to prove Launch transaction-group membership under the currently admitted predicate.
2. No Projection may establish event existence, absence, uniqueness, Host authority or Evidence association.
3. No Projection may shorten or replace the complete authoritative ledger scan.
4. If a future independently approved business-state predicate requires a Projection, it must be specified as a separate projection-alignment check under AUTH-31.2.8, with its own source, same-snapshot proof and failure semantics. It must not alter the Launch event-cardinality result.
5. This decision does not delete or rewrite historical wording in AUTH-31.2.2; it records the reconciled scope for the Launch predicate.

Owner and disposition:

- Primary owner: M2.9.6 Audit Ledger / Transaction Group owner.
- Co-owner: Projection contract owner.
- Predicate confirmation: Launch Evidence Predicate owner.
- Status: **CLOSED — no Projection cursor read is required for current Launch transaction-group membership proof.**
- Residual: M2.9.6 transaction-group reader and adapter evidence remain required; G-10/G-11/G-15 are not implementation-closed.

### 3.3 Durable Host launch-adapter observation remains blocked

**Recommended decision: RETAIN LA-01 BLOCKED. Do not infer durable independent revalidation from the event row alone, and do not invent a second observation record.**

Existing authority:

- M2.7.3 defines the trigger: Host must observe an explicit operating-system process-creation API failure and establish that the target process was not created. PID absence, permission denial without authoritative proof, uncertain process creation, and Host crash during the creation window are insufficient.
- The admitted event is Host-authored execution.start_failed@1. Its existing payload remains evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started and observed_at_utc.
- AUTH-31.2.1 selected the conservative direction: preserve the Host trigger semantics but do not claim durable independent revalidation until an owning Host launch-adapter observation/read contract exists.
- AUTH-31.2.9 keeps LA-01 BLOCKED and does not invent an observation record, reader or storage mechanism.

Reconciled rule:

1. The Host process-creation failure observation remains a normative precondition for authoring execution.start_failed@1.
2. The event is an authoritative Host-authored ledger fact under its existing event contract; this review does not claim it independently preserves all underlying OS API observation details for later revalidation.
3. No new observation table, event, payload field, log, byte evidence, adapter API, retention rule or Evidence association is introduced.
4. Caller, Extension, DOM, Executor and imported claims remain unacceptable substitutes.
5. Until the owning Host contract defines the observation's identity, persistence, retention, read authority and revalidation semantics—or an explicitly approved alternative authority model—the Launch verification gate remains blocked/unverifiable at this dimension.

Owner and disposition:

- Accountable owner: Host Launch Adapter owner.
- Co-owner: M2.7.3 event semantics owner.
- Consumer: Launch Evidence Predicate / Evidence owner.
- Status: **OPEN / BLOCKED — LA-01.**
- Required future evidence: an owner-approved contract that states what durable fact is available, where its authority originates, how it is bound to the exact launch attempt/event, how it is retained and read, and how missing/unavailable/ambiguous/conflicting observations are classified.
- No implementation or persistence design is authorized by this review.

### 3.4 Evidence record format/version and failed/rejected semantics remain blocked

**Recommended decision: RETAIN LV-01/LV-02 and VS-01 BLOCKED. Do not infer an Evidence version or map status vocabularies.**

Existing authority:

- M2.9.2 physical Evidence record does not declare schema_version, record_version, profile_id or check_id for this Launch Evidence record.
- M2.9.6 event schema versions identify event_type@version contracts. execution.start_failed@1 and evidence.registered@1 therefore identify event schemas, not the Evidence record format or verifier profile.
- AUTH-31.2.1 explicitly selected no inferred or allocated Evidence record version and preserved unsupported historical records as unverified.
- AUTH-30.4 keeps the Launch authority narrow and does not create a record version or profile.
- AUTH-30.6 requires initial status unverified, requires an independently approved per-type profile before verified, and does not authorize an implicit failed/rejected alias.
- The physical projection/status vocabulary and the verifier's semantic outcome vocabulary are distinct until an owning mapping is explicitly approved.

Reconciled rule:

1. Do not infer Evidence record version 1 from execution.start_failed@1 or evidence.registered@1.
2. Do not add schema_version, record_version, profile_id, check_id or any equivalent field in this review.
3. Unsupported or uninterpretable Evidence format/history remains unverified or UNVERIFIABLE under the existing owner taxonomy; it must not be reinterpreted using a newer verifier contract.
4. Keep failed and rejected distinct. Do not create an enum alias, translation, migration, status write or transition rule.
5. Initial Evidence status remains unverified.
6. Verified remains unavailable until a separately approved Launch profile/check contract exists and every required check passes on authoritative inputs.
7. A definitive failure remains limited to an exact approved predicate and authoritative contradiction. Missing, unavailable, ambiguous or unsupported inputs must not be converted into failed.
8. No status transition implementation is authorized by this review.

Owner and disposition:

- Accountable owner: Evidence Catalog / Evidence Record owner for format identity and historical compatibility.
- Accountable owner: Evidence Verification Status owner for failed/rejected mapping and transitions.
- Consulted owners: M2.9.2 physical record/projection owner and M2.9.6 event schema owner.
- Status: **OPEN / BLOCKED — LV-01, LV-02 and VS-01.**
- Required future evidence: explicit record-format authority and compatibility rules; explicit status vocabulary ownership and mapping decision; approved per-type profile/check semantics before any transition implementation.

## 4. Consolidated decision register

| ID | Question | Reconciled recommendation | Owner | Status |
|---|---|---|---|---|
| XCR-01 | Does Launch require exact Task revision/binding? | No, not under the current admitted predicate; only add if an already-approved clause requires it | Launch Predicate owner; M2.9.3 consulted | CLOSED |
| XCR-02 | Are Projection cursors required for transaction-group membership proof? | No; transaction metadata and authoritative event membership are the proof; any Projection check is separate and independently approved | M2.9.6 + Projection owner | CLOSED |
| XCR-03 | Is the Host process-creation observation durably independently revalidatable? | Not established by current contracts; preserve LA-01 block and assign Host owner work | Host Launch Adapter + M2.7.3 | BLOCKED |
| XCR-04 | Is an Evidence record version implied by event schema v1? | No; no Evidence version is allocated or inferred | Evidence Record owner | BLOCKED |
| XCR-05 | Are failed and rejected interchangeable? | No; preserve distinct vocabularies pending explicit owner mapping | Evidence Status owner | BLOCKED |

## 5. Impact on AUTH-31.2.9 and gap register

This review reconciles interpretation only. It does not rewrite prior records or change any historical approval.

- P-05 remains conditional, not mandatory for the current Launch predicate.
- P-13/P-14 continue to require authoritative transaction-group metadata and complete event membership. Projection cursor references are not part of that proof.
- P-18 continues to exclude projections from Launch event matching/uniqueness. A separate projection predicate would require separate approval.
- LA-01 remains BLOCKED.
- LV-01/LV-02 remain BLOCKED.
- VS-01 remains BLOCKED.
- G-02 through G-15 remain subject to their existing owner and adapter evidence requirements. Semantic reconciliation does not close runtime gaps.
- G-16 is semantically reconciled for these four cross-owner questions, but implementation-level reader mapping and adapter proof remain outstanding.
- LQ-01/LQ-02 and TX-01/TX-02 remain BLOCKED pending actual read capability and adapter evidence.

No new ReasonCode, event, schema, Evidence source pair, association tuple, profile/check identifier, method signature, SQL, table, column, index, migration or status value is created.

## 6. Readiness and next dependency

**Launch Evidence verification remains NOT READY / BLOCKED.**

The two semantic scope questions are resolved; the Host observation and Evidence format/status ownership gaps remain open. Even after those owner decisions are documented, M2.9.3/M2.9.6 read-side integration and real adapter evidence must still demonstrate:

- one ReadOnlyUnitOfWork and one SQLite connection;
- one stable logical snapshot shared by every required authoritative reader;
- complete ledger scan from sequence 1 through captured head;
- complete transaction-group membership and integrity proof;
- deterministic distinction between valid absence, persisted contradiction, unavailable read and incomplete proof;
- read-only capability boundary and observable invalidation/cleanup behavior.

The next dependency is owner closure of LA-01, LV-01/LV-02 and VS-01, followed by the existing M2.9.3/M2.9.6 adapter-evidence work. Do not proceed to profile/check allocation or implementation readiness while these gates remain open.

## 7. Explicit non-authorization and safety boundary

This document is documentation-only. It does not:

- implement or run a verifier, repository, adapter, reducer, database operation, fixture or test;
- add a Task revision/binding predicate or make its reader mandatory;
- add Projection reads to Launch transaction-group membership or event uniqueness;
- add Host observation persistence, logs, event payload fields, storage or read APIs;
- allocate an Evidence record version, Evidence Profile ID, Check ID or verifier version;
- map failed to rejected or authorize any Evidence status write/transition;
- change M2.9.2, M2.9.3, M2.9.5, M2.9.6, M2.7.3 or any event schema;
- add or widen Evidence source admission, association tuples, event types, payloads, ReasonCodes, SQL, tables, columns, indexes or migrations;
- authorize process creation, production credentials, Executor activation or external side effects;
- inspect historical assets.

execution_enabled=false; all Executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 remains PASS / CLOSED on its approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; OS security-maintenance remains a separate production gate.

---

Documentation-only cross-owner reconciliation. No code or tests are changed.


## 8. C05-F03 adoption and read-set closure index — 2026-12-16

AUTH-31.2.10 XCR-01 and XCR-02 are adopted as the current project read-set decision. The controlling C05-F03 closure is `docs/WP01-PR01-C05-F03-LAUNCH-PREDICATE-READSET-EXCLUSION-AND-CLOSURE.md`.

For the current Launch predicate, TaskRevision, request_revision, current_revision, request_digest, revision-specific binding, Policy/Authorization binding and Projection cursor reads are excluded. Evidence, Attempt, Task, authoritative event ledger, ledger head/hash metadata, transaction-group membership and one same-snapshot RO-UoW remain required. The C-02 TaskRevision exact-read port remains available for other use cases.

This closes C05-F03 design scope under the single-developer workflow. LA-01, LV-01/LV-02, VS-01 and runtime adapter evidence remain blocked; AUTH-31.2 Launch verification readiness is not changed to PASS.
## 9. LA-01 observation reader reconciliation — 2026-12-16

The C05-F03 Launch read set is updated by the authoritative LA-01 logical contract. ProcessCreationObservation is an additional mandatory reader for the current Launch predicate. It is a dedicated append-only record, captured at the process-creation adapter boundary and committed independently before the existing business event transaction. It is read in the same stable RO-UoW snapshot as the already-required Task, Attempt, Evidence and authoritative event/transaction metadata.

No existing association or exclusion is otherwise changed: Launch association remains task_id + execution_attempt_id; host_session_id remains event-envelope context but must match the observation; TaskRevision/revision bindings, Policy/Authorization bindings and Projection cursors remain excluded.

This reconciles the logical read-set design. It does not claim physical schema, migration, Windows adapter, tests or runtime evidence exist. LA-01 remains implementation/evidence blocked until those are completed.
