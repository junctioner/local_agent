# PR01-E AUTH-31.2.1 — Launch Evidence Read-Side Authority and Lifecycle Decision Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: conservative decisions recorded; read-side and lifecycle contracts remain BLOCKED
- Date: 2026-12-11
- Target: PR #102 Draft branch
- Parent: AUTH-31.2 — Launch Start-Failure Evidence Contract Closure
- Scope: only EvidenceType=launch, Evidence source_type=native_host, owning event=execution.start_failed@1
- Decision policy: recommended conservative option B is recorded without manual confirmation
- Implementation: documentation only
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Purpose and determination

AUTH-31.2 established the exact admitted Launch start-failure case and identified unresolved read-side, transaction, session, version, status and Host-observation contracts. This packet records conservative owner decisions for those dimensions.

**Determination: decision direction is recorded, but Launch Evidence verification remains NOT READY / BLOCKED.** These decisions do not create missing repository methods, query semantics, schema fields, event payloads, profiles, check identifiers or runtime behavior.

The only admitted case remains:
- EvidenceType=launch;
- Evidence source_type=native_host;
- owning event=execution.start_failed@1;
- Evidence association=task_id + execution_attempt_id;
- event-envelope associations=task_id + execution_attempt_id + host_session_id.

## 2. Authority baseline

This packet inherits the authority hierarchy and source inventory recorded in AUTH-31.2. In particular:
- M2.7.3 remains authoritative for event trigger semantics and event catalog.
- M2.9.2 defines physical records and projections.
- M2.9.3 declares Repository and ProjectionRepository read ports.
- M2.9.6 defines event transaction grouping and writer-side UoW mechanics.
- AUTH-24 / AUTH-30 decisions constrain the admitted Evidence type, source, association and metadata interpretation.
- AUTH-30.6 defines initial unverified status and the requirement for a separately approved per-type profile before verified.
- AUTH-30.8 has not allocated a Launch Profile ID, Check ID or version.

Existing read ports named by AUTH-31.2 are not expanded here: EvidenceRepository.get(evidence_id), AttemptRepository.get(attempt_id), TaskRepository.get(task_id), ProjectionRepository getters, and AuditEventRepository.read_after(sequence_no, limit).

## 3. Decision register

All seven decisions use the recommended conservative option B. “B” records the selected direction, not a claim that the missing owning contract now exists.

### A31.2.1-01 — Authoritative event resolution

- A: Treat an unbounded or multi-page read_after scan as the approved unique lookup for events referencing evidence_id.
- **B (recommended; recorded): Do not infer an authoritative lookup procedure from read_after. Require a separately specified and approved event-resolution contract for execution.start_failed@1 and evidence.registered@1 by evidence_id.**
- C: Add an implementation-defined event query method without a design-level completeness contract.

**Recorded selection: B.**

Required future contract dimensions: exact event type and schema version; evidence_id matching semantics; uniqueness; complete result-set semantics; pagination termination; stable snapshot/watermark; and deterministic missing, duplicate, ambiguous, unavailable and corrupt-ledger dispositions. Until those are defined, event resolution is BLOCKED. No method name or API is prescribed.

### A31.2.1-02 — Multi-record read consistency

- A: Treat independent Repository and ProjectionRepository calls as one consistent read.
- **B (recommended; recorded): Require an explicit consistent read snapshot/isolation contract covering all authoritative rows and projections used by the Launch check; existing interfaces do not establish that guarantee.**
- C: Accept best-effort reads and infer consistency from matching identifiers or timestamps.

**Recorded selection: B.**

The future contract must specify the read boundary and behavior when records change, disappear, or cannot be read within that boundary. Evidence.task_id must still equal Attempt.task_id based on authoritative records. Matching timestamps, independent successful reads, and foreign-key existence are not substitutes. Until an owning snapshot contract is approved, the check is BLOCKED.

### A31.2.1-03 — Same-UoW membership proof

- A: Infer same-UoW membership from event timestamps, sequence proximity or matching task/attempt identifiers.
- **B (recommended; recorded): Preserve the normative writer-side same-UoW requirement, but do not claim independent read-side proof until an authoritative transaction-group read contract exists.**
- C: Add transaction identifiers to the Evidence record or manifest to simplify verification.

**Recorded selection: B.**

A future read contract must establish the committed transaction row and complete expected event group, including membership, count, ordinal and sequence consistency, and the relationship to the Evidence row and required projections. It must define incomplete group, missing transaction row, mismatch, projection inconsistency, unavailable database and uncertain/corrupt ledger behavior. No Evidence field, manifest association, transaction identifier propagation or timestamp-based inference is approved. Until then, independent UoW verification is BLOCKED.

### A31.2.1-04 — Host session lifecycle requirement

- A: Require a separately resolved Host session lifecycle record and active-session predicate as an additional Launch Evidence check.
- **B (recommended; recorded): For this narrow Launch predicate, require host_session_id in the authoritative execution.start_failed@1 event envelope, but do not add a separate session lifecycle check unless an owning contract later makes it necessary.**
- C: Ignore host_session_id entirely.

**Recorded selection: B.**

This decision preserves the existing event-envelope requirement. It does not remove host_session_id from the event, add it to the Evidence manifest, or establish that a session was active through an independently verified lifecycle query. No HostSessionRepository or session query API is created. Any future proposal to require lifecycle validation must identify its owning contract, authoritative records and failure semantics before inclusion in a profile.

### A31.2.1-05 — Evidence record version and historical compatibility

- A: Infer Evidence record version 1 from execution.start_failed@1 or evidence.registered@1.
- **B (recommended; recorded): Do not infer or allocate an Evidence record version. Keep event schema versions distinct from Evidence record/profile versions; unsupported or uninterpretable historical records remain unverified.**
- C: Interpret every historical row using the newest available verifier contract.

**Recorded selection: B.**

The physical Evidence row currently has no schema_version, record_version, profile_id or check_id. This packet adds none. A future owner decision must define record-format identity/compatibility, any relationship to event versions, and deterministic historical handling. Unknown or unsupported formats must not be reinterpreted under a newer profile and cannot become verified. LV-01/LV-02 remain BLOCKED.

### A31.2.1-06 — failed versus rejected status mapping

- A: Treat AUTH-30.6 failed and M2.9.2 rejected as synonyms.
- **B (recommended; recorded): Preserve the two vocabularies as distinct until an explicit authoritative mapping is approved; do not write either value as a substitute for the other.**
- C: Prefer rejected everywhere because it exists in the physical projection enum.

**Recorded selection: B.**

No implicit enum alias, translation, migration or status write is authorized. Initial status remains unverified. A definitive failed conclusion still requires an approved predicate and authoritative inputs; verified still requires every check in a separately approved per-type profile to pass. Status transition implementation remains BLOCKED pending an owning mapping decision and profile/check approval.

### A31.2.1-07 — Durable Host launch-adapter observation

- A: Treat the emitted event alone as proof that the underlying process-creation API failure observation is independently revalidatable.
- **B (recommended; recorded): Preserve the normative Host trigger semantics, but do not claim durable independent revalidation until an owning Host launch-adapter observation/read contract is defined.**
- C: Accept caller, Extension, Executor or imported claims as substitute observations.

**Recorded selection: B.**

The event contract continues to require that Host explicitly observe OS process-creation API failure and establish that the target process was not created. The event payload remains exactly as already approved: evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started, observed_at_utc. This packet does not add adapter fields, observation records, events, logs, byte evidence or APIs. The durable observation source, identity, persistence, retention, lookup and revalidation semantics remain an exact owning-contract gap. Until closed, the event's normative trigger is defined but the underlying observation is not independently revalidatable under a specified read contract.

## 4. Consolidated gate disposition

| Gate | Decision direction | Current disposition |
|---|---|---|
| LQ-01 event resolution | Separate explicit complete/unique read contract | BLOCKED |
| LQ-02 read consistency | Explicit consistent snapshot/isolation contract | BLOCKED |
| LQ-03 Host session | Event-envelope ID required; no extra lifecycle predicate | Narrow decision recorded; no session query contract added |
| TX-01 UoW proof | Writer invariant retained; read-side proof requires transaction-group contract | BLOCKED |
| TX-02 inconsistency handling | Must be specified fail-closed; no repair/synthesis | BLOCKED |
| LV-01 Evidence record version | No inferred or allocated version | BLOCKED |
| LV-02 historical compatibility | Unsupported/uninterpretable remains unverified | BLOCKED |
| VS-01 status mapping | failed and rejected remain distinct | BLOCKED |
| LA-01 adapter observation | Trigger semantics retained; durable read/revalidation contract missing | BLOCKED |
| PR-01 profile/check lifecycle | No allocation in this packet | BLOCKED |

No gate is marked implementation-ready by recording these decisions.

## 5. Required future closure sequence

The next design work must remain limited to the same exact Launch special case and close the owning contracts in dependency order:

1. Specify authoritative event resolution, including uniqueness, complete pagination and stable read boundary.
2. Specify a consistent multi-record read boundary for Evidence, Attempt, Task and projections.
3. Specify transaction-group read evidence and all incomplete/corrupt/unavailable dispositions.
4. Define whether any future session lifecycle check is needed; this packet's selected baseline does not require one.
5. Define Evidence record format/version compatibility and historical unsupported-record behavior without inferring a version from event schema.
6. Obtain an explicit owner mapping for failed versus rejected before any status transition implementation.
7. Define the Host launch-adapter's durable authoritative observation and revalidation source.
8. Only after those owning contracts close, reassess per-type profile/check readiness and identifier allocation in a separately authorized packet.

If an owning contract is absent, record the exact gap and required owner decision. Do not invent APIs, fields, schemas, enum mappings, event semantics or runtime behavior to make the sequence appear complete.

## 6. Non-authorization and safety boundary

This packet is documentation-only. It does not:
- add or widen any Evidence source pair, association tuple, event, payload field, ReasonCode, repository method, query API, schema, enum, DDL, migration, registry or runtime behavior;
- allocate Evidence Profile IDs, Check IDs, record versions or profile versions;
- authorize Evidence status writes, profile execution, historical reinterpretation or automatic cleanup;
- add Host session lifecycle validation;
- authorize durable logs, process output capture, arbitrary paths, byte storage, remote fetch, Base64 or hidden temporary files;
- change the exact Host process-creation failure trigger or the event payload;
- launch processes, activate Executors or issue/consume production credentials;
- inspect historical assets.

execution_enabled=false; all Executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 remains PASS / CLOSED on the approved Windows 10 Enterprise 22H2 x64 + Python 3.12.7 baseline; ESU/OS security-maintenance remains a separate production security gate.

---

Documentation-only decision packet. No code or tests are changed.
