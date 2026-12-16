# WP01 PR01 — C05 LA-01 Durable Process-Creation Observation Contract

- Status: **AUTHORITATIVE DESIGN DECISION — LOGICAL CONTRACT CLOSED; PHYSICAL SCHEMA AND IMPLEMENTATION OPEN**
- Date: 2026-12-16
- Repository: junctioner/local_agent
- Branch: design/wp01-pr01-e-auth-08-authorization-schema-closure
- PR: #102
- Scope: existing EvidenceType=launch, source_type=native_host, execution.start_failed@1 special case
- Safety: execution_enabled=false; all Executors remain disabled

## 1. Decision

Adopt a dedicated, append-only **ProcessCreationObservation** as the durable source for the exact target-process creation API outcome. It is distinct from:

- execution.start_failed@1, which is the resulting business assertion;
- Evidence metadata, which remains metadata-only with storage_ref=NULL;
- Audit Event hash-chain integrity, which proves integrity of recorded event bytes, not the underlying OS call;
- ProcessObservation in M2.9.7, which concerns later process identity/state observations such as MATCHED_RUNNING, NOT_FOUND or ACCESS_DENIED.

The observation is captured at the actual process-creation adapter boundary and persisted in its own committed transaction **before** the separate business transaction that appends execution.start_failed, evidence.registered, task.state_changed and projections.

The observation and business event are therefore independently durable facts with a deterministic association. They may share the same SQLite database, but they must not share the same transaction or be represented by the same record. “Independent” here means independent record, transaction boundary, repository and read authority; it does not claim protection against a malicious same-user actor modifying the local database or executable.

This is a logical contract decision. It does not select DDL, table/column names, migration number, or a physical storage encoding. Those remain subject to the already adopted C1 lineage and physical-schema compatibility contract.

## 2. Capture boundary and immutable observation

The production process-creation adapter is the only producer. It must capture the native API's direct return outcome at the call boundary. Any OS-provided error information associated with a failed return must be captured immediately, before another OS call can overwrite thread-local error state. A later log message, PID lookup, process enumeration, exception reconstruction or caller assertion is not an acceptable substitute.

The logical immutable observation contains:

- observation identity;
- exact task_id and execution_attempt_id;
- host_installation_id and host_session_id;
- process-creation API family and adapter implementation/version identity;
- call-start and call-return timestamps in the approved UTC representation;
- native return outcome and its typed result;
- error domain and exact native error value when supplied by the API;
- normalized observation classification;
- canonical record digest and record-format version.

Do not persist arbitrary command lines, environment secrets, credentials, task payloads or raw user content. An executable identity digest may be included only if the existing execution contract requires it; it is not a substitute for the native API result.

Exactly one process-creation call is permitted per ExecutionAttempt. A retry is a new attempt. Enforce uniqueness by execution_attempt_id. A second observation for the same attempt is an integrity contradiction, not an overwrite or “latest wins” update.

## 3. Outcome classification

The capture adapter must preserve the native result and classify it into exactly one of:

- CREATED: the API explicitly reports successful creation and returns the success-side result required by its contract;
- DEFINITE_NOT_CREATED: the API explicitly reports failure and its documented contract establishes that the target process was not created;
- INDETERMINATE: the API result, error capture, adapter state or process-creation outcome is ambiguous, incomplete or unavailable.

The classification is not inferred from PID absence, process enumeration, process name, later process state, timeout, Host crash, or missing records.

For the existing execution.start_failed@1 event, **DEFINITE_NOT_CREATED is necessary but not sufficient**. The existing M2.7.3 §5.2.4 restrictions remain unchanged: only an explicitly eligible failure under that event contract may produce the event. In particular, permission-denied-only, uncertain outcomes, failure to capture the native result, or Host crash during the creation window must not be converted into execution.start_failed. They remain UNKNOWN/RECOVERY_REQUIRED as applicable. This decision adds no ReasonCode and does not broaden the existing PROCESS_CREATE_FAILED meaning.

## 4. Durability and transaction ordering

The required ordering is:

1. Create/bind the attempt and commit the existing five-event authorization-consumption transaction under its current contract.
2. Invoke the process-creation adapter exactly once for that attempt.
3. Capture the exact native API result at the call boundary.
4. Persist ProcessCreationObservation in its own transaction and commit it.
5. Only after step 4 is durably confirmed, evaluate whether the existing event contract permits execution.start_failed.
6. If permitted, append execution.start_failed, evidence.registered, task.state_changed and the required projections in the existing single business UoW.

Failure behavior:

- If the API result is INDETERMINATE, persist that observation if possible; do not emit execution.start_failed.
- If observation persistence fails or commit outcome is uncertain, do not emit execution.start_failed. The attempt remains UNKNOWN/RECOVERY_REQUIRED; do not retry process creation.
- If the observation commits but the later business UoW fails or Host crashes, the observation remains durable. The attempt remains UNKNOWN/RECOVERY_REQUIRED until the existing recovery/manual-remediation contract resolves it. Recovery is read-only and must not synthesize or replay execution.start_failed.
- If the business event commits, its exact task_id + execution_attempt_id + host_session_id association must match the unique durable observation.
- A missing observation is never valid absence for an event that claims a qualifying process-creation failure.

This ordering deliberately prefers an unresolved attempt over a fabricated failure assertion. It does not guarantee that every persisted observation will have a corresponding business event.

## 5. Read and verification contract

Add a dedicated ProcessCreationObservation read repository to the existing Launch Evidence read-side contract. The exact lookup is by execution_attempt_id, with same-snapshot checks for task_id and host_session_id. The verifier must establish:

- exactly one observation exists for the referenced attempt;
- observation.task_id equals the exact Task identity and event task_id;
- observation.execution_attempt_id equals the exact Attempt and event attempt ID;
- observation.host_session_id equals the event envelope host_session_id;
- observation host_installation_id and adapter identity are supported by the verifier's immutable registry;
- record format and digest validate without normalization or repair;
- captured native result is complete and its classification is consistent with the raw typed result;
- classification is DEFINITE_NOT_CREATED and the native failure is eligible under the existing M2.7.3 event semantics;
- observation commit predates the business event transaction;
- no duplicate, conflicting or later replacement observation exists.

All reads must occur inside the same active read-only Unit of Work and stable snapshot as the already approved Launch predicate read set: Task, Attempt, Evidence, authoritative Audit Event ledger, ledger head/hash metadata and transaction-group metadata. The new observation repository joins that same snapshot; it does not replace any existing reader. The F03 exclusion of TaskRevision, revision bindings and projection cursors remains unchanged.

The observation record is not itself Evidence bytes. Evidence remains metadata-only and storage_ref remains NULL. No observation ID is added to the existing Evidence manifest or execution.start_failed payload; the approved exact task/attempt/session association and unique-per-attempt rule provide the binding. Any future need to change those schemas requires a separate versioned contract and migration decision.

## 6. Append-only, integrity and retention rules

The physical representation must enforce immutable insert-only semantics, uniqueness by attempt, and prohibition of update/delete through the ordinary Host data path. The record digest is domain-separated and covers the exact canonical observation envelope. The verifier must reject malformed, unsupported, duplicated or contradictory records; it must not repair them.

A digest proves that the stored observation bytes match the stored digest under the selected format. It does not prove that a malicious or compromised adapter told the truth. The trust boundary is the production adapter implementation, its version identity, the OS API contract, and the verified capture path. Stronger protection against same-user tampering would require a privileged broker/service and a separate threat-model decision; it is not silently claimed here.

Retention, backup and restore must preserve observations with their associated task/attempt history. A restore that omits, changes or cannot reconcile an observation blocks admission for affected Launch verification. No arbitrary retention duration is introduced here.

## 7. Failure mapping

| Condition | Observation state | Launch Evidence / event consequence |
|---|---|---|
| Exact supported native failure, policy-eligible, observation commit succeeds | DEFINITE_NOT_CREATED | Existing event may be emitted in its separate UoW |
| Native failure is explicitly excluded by existing event semantics (including permission-denied-only) | DEFINITE_NOT_CREATED | No execution.start_failed; remain UNKNOWN/RECOVERY_REQUIRED |
| API result ambiguous or error capture incomplete | INDETERMINATE | No execution.start_failed |
| Host crashes before observation commit | No durable observation | UNKNOWN/RECOVERY_REQUIRED; no event |
| Observation commit outcome uncertain | Unverified durability | UNKNOWN/RECOVERY_REQUIRED; no event |
| Observation committed; business event transaction fails | Durable observation only | UNKNOWN/RECOVERY_REQUIRED; recovery does not synthesize event |
| Event exists but observation missing, duplicated or mismatched | Contradictory/incomplete proof | Launch verification fails or is unverifiable under existing taxonomy; never accept event alone |
| Observation and event both match; complete same-snapshot predicate passes | Verified observation | Existing Launch Evidence special case may pass |

No new status, ReasonCode or Audit Event is introduced by this contract.

## 8. Compatibility with existing decisions

- M2.7.3 §5.2.4 remains the normative event trigger and payload contract.
- AUTH-28.4's EvidenceType=launch scope remains unchanged; no new Evidence source tuple, verification profile or byte store is created here.
- AUTH-31.2.1 A31.2.1-07 remains honored: execution.start_failed alone is not independent corroboration.
- F03 Launch predicate association remains task_id + execution_attempt_id; host_session_id remains event-envelope context and is additionally checked against the observation record.
- F03's same-snapshot RO-UoW requirement remains; the observation reader is an additional required reader for this predicate.
- M2.9.7 ProcessObservation remains a distinct later process-state observation contract.
- C-02 TaskRevision exact-read behavior is unchanged and remains excluded from this Launch predicate.
- F08/F20 C1 lineage rules govern any future physical schema/migration. Original v1–v6 artifacts remain immutable.
- execution_enabled=false; all Executors and Production Credential Issuer remain disabled.

## 9. Closure and remaining evidence

**Closed at design level:** observation identity and authority, capture boundary, outcome classification, pre-event independent durability, transaction ordering, association, same-snapshot read contract, failure handling and compatibility boundaries.

**Still open:** physical schema and migration artifact; exact Windows adapter/API mapping and supported native failure eligibility matrix; implementation; immutable adapter registry; repository/UoW implementation; golden vectors; positive/negative/boundary tests; crash/fault-injection tests; exact runtime compatibility; backup/restore evidence; and end-to-end read-side adapter evidence.

The Windows failure eligibility matrix must be derived from the exact selected API's documented return/error contract. This document does not invent a Win32 error allowlist. Until that matrix is defined and implemented, no concrete failure result may be treated as eligible merely because it is nonzero or commonly associated with a failed launch.

No runtime code, DDL, migration, process operation, database access, test or CI run is performed or claimed by this decision.
## 10. Windows API baseline clarification — 2026-12-16

For the first Windows adapter implementation, select the Unicode Win32 CreateProcessW API as the normative process-creation boundary. Do not treat a high-level wrapper exception, ShellExecute result, later PID lookup or process enumeration as equivalent API evidence.

Microsoft's CreateProcessW contract states:
- nonzero return means the function succeeded;
- zero return means the function failed;
- GetLastError supplies extended failure information;
- on success, PROCESS_INFORMATION receives the process and primary-thread identities;
- the function returns before process initialization completes, so successful creation does not prove application initialization or continued execution.

Normative source: https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw

Accordingly, for a completed CreateProcessW call, capture the BOOL return value and, only on FALSE, capture GetLastError immediately on the same calling thread before any other OS call. A completed FALSE return is the direct API failure observation; the exact error value is retained without reinterpretation. A TRUE return is CREATED, not proof of initialization. A Host/thread crash before the call result is captured is INDETERMINATE and cannot be converted into DEFINITE_NOT_CREATED.

The exact error-code eligibility policy for execution.start_failed remains a separate bounded rule: all permission/access/privilege-denial classes excluded by M2.7.3 remain ineligible, and no error allowlist is invented here. Before implementation, define the exact supported Windows error classification from the documented API and existing event policy. If an error cannot be classified unambiguously, do not emit execution.start_failed.

This baseline does not authorize process creation. execution_enabled remains false.
## 11. Closed CreateProcessW error eligibility matrix — 2026-12-16

The exact first-version error eligibility matrix is now closed and normative in M2.7.3 §5.2.5. The allowlist is limited to exact CreateProcessW FALSE/GetLastError values 2 (ERROR_FILE_NOT_FOUND), 3 (ERROR_PATH_NOT_FOUND), 193 (ERROR_BAD_EXE_FORMAT), 206 (ERROR_FILENAME_EXCED_RANGE) and 216 (ERROR_EXE_MACHINE_TYPE_MISMATCH). These are eligible only after complete call-boundary capture, immutable observation persistence and all existing event predicates pass.

Explicit exclusions are 5, 65, 740, 577, 786, 1259, 1260, 1275, 1277, 1278, 1314, 191, 192, 225 and 226, representing access/network denial, elevation/privilege, policy, signature, malware or related enforcement blocks. All other codes are not event-eligible in version 1. Preserve the exact raw DWORD; no message-text mapping or generic nonzero fallback.

This closes the policy decision, not implementation evidence. The adapter, physical schema/migration, golden vectors, tests and runtime acceptance remain open. No process operation is authorized.

## 12. Physical SQLite schema — adopted design

This section closes the logical-to-physical mapping for LA-01. It is subordinate to the adopted C1 lineage/bootstrap contract and M2.9.2 SQLite rules. It defines the target schema, not an executable migration artifact. No migration ordinal, baseline fingerprint, DDL file checksum or accepted runtime database fingerprint is asserted here.

### 12.1 Table and canonical record

Add the dedicated STRICT table `process_creation_observations`, keyed by a new random `observation_id`, with exactly one row permitted per `execution_attempt_id`. The table is authoritative for the captured API observation; it is not an Audit Event, Evidence row, projection or RecoveryObservation.

The canonical observation envelope is RFC 8785 JCS UTF-8 without BOM, with exact schema identifier `clea-process-creation-observation/1`. Its digest is lowercase SHA-256 over:

```text
b"CLEA-PROCESS-CREATION-OBSERVATION\\x00v1\\x00" || canonical_observation_utf8
```

The digest field itself is excluded from the canonical envelope. No Unicode normalization, payload repair, alternate serialization, digest alias or re-hashing of reconstructed non-canonical JSON is allowed. `canonical_observation_json` stores the exact canonical envelope text. Indexed relational columns are a query projection of that envelope; the verifier must parse strictly, reconstruct the expected relational values and reject any mismatch. Neither representation silently overrides the other.

### 12.2 Normative table shape

The following is the adopted column/constraint contract. The eventual C1 migration must express it in SQLite 3.37.0-compatible STRICT DDL and install the listed triggers. The SQL is a schema specification, not an instruction to execute now.

```sql
CREATE TABLE process_creation_observation_state (
    singleton       INTEGER PRIMARY KEY CHECK (singleton = 1),
    last_sequence   INTEGER NOT NULL CHECK (last_sequence >= 0)
) STRICT;

-- The C1 migration seeds exactly (1, 0) and validates that singleton.
CREATE TABLE process_creation_observations (
    observation_id              TEXT PRIMARY KEY,
    observation_sequence        INTEGER NOT NULL UNIQUE CHECK (observation_sequence > 0),
    task_id                     TEXT NOT NULL,
    execution_attempt_id        TEXT NOT NULL UNIQUE,
    host_installation_id        TEXT NOT NULL,
    host_session_id             TEXT NOT NULL,
    api_family                  TEXT NOT NULL CHECK (api_family = 'WIN32_CREATE_PROCESS_W'),
    adapter_id                  TEXT NOT NULL,
    adapter_version             TEXT NOT NULL,
    call_started_at_utc         TEXT NOT NULL,
    call_returned_at_utc        TEXT,
    api_returned_success        INTEGER CHECK (api_returned_success IN (0, 1)),
    native_error_domain         TEXT,
    native_error_code           INTEGER CHECK (
        native_error_code BETWEEN 0 AND 4294967295
    ),
    process_id                  INTEGER CHECK (process_id BETWEEN 0 AND 4294967295),
    thread_id                   INTEGER CHECK (thread_id BETWEEN 0 AND 4294967295),
    outcome                     TEXT NOT NULL CHECK (
        outcome IN ('CREATED', 'DEFINITE_NOT_CREATED', 'INDETERMINATE')
    ),
    record_format_version       TEXT NOT NULL CHECK (
        record_format_version = 'clea-process-creation-observation/1'
    ),
    canonical_observation_json  TEXT NOT NULL,
    digest_sha256               TEXT NOT NULL CHECK (
        length(digest_sha256) = 64
        AND digest_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    recorded_at_utc             TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id) ON DELETE RESTRICT,
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id) ON DELETE RESTRICT,
    CHECK (
        (call_returned_at_utc IS NULL AND api_returned_success IS NULL)
        OR
        (call_returned_at_utc IS NOT NULL AND api_returned_success IS NOT NULL)
    ),
    CHECK (
        (
            api_returned_success = 1
            AND outcome = 'CREATED'
            AND native_error_domain IS NULL
            AND native_error_code IS NULL
            AND process_id IS NOT NULL
            AND thread_id IS NOT NULL
        )
        OR
        (
            api_returned_success = 0
            AND outcome = 'DEFINITE_NOT_CREATED'
            AND native_error_domain = 'WIN32'
            AND native_error_code IS NOT NULL
            AND process_id IS NULL
            AND thread_id IS NULL
        )
        OR
        (
            outcome = 'INDETERMINATE'
            AND process_id IS NULL
            AND thread_id IS NULL
            AND (
                (api_returned_success = 0 AND native_error_domain IS NULL
                    AND native_error_code IS NULL)
                OR
                (api_returned_success IS NULL AND call_returned_at_utc IS NULL
                    AND native_error_domain IS NULL AND native_error_code IS NULL)
            )
        )
    )
) STRICT;

CREATE INDEX idx_process_creation_observations_task_attempt
    ON process_creation_observations(task_id, execution_attempt_id);
```

The exact `execution_attempt_id` uniqueness is the database-level one-call/one-observation fence. Both task and attempt foreign keys are RESTRICT; no cascade is permitted. The repository must additionally verify that the referenced attempt's `task_id` equals the observation's `task_id`; the two independent FKs alone do not prove this composite association.

### 12.3 Typed result and indeterminate boundary

For the selected `CreateProcessW` adapter:

- BOOL TRUE requires `CREATED`, null error fields, and the returned process/thread IDs. Process and thread handles are transient adapter resources and are never persisted.
- BOOL FALSE requires immediate same-thread GetLastError capture. A captured DWORD (including zero or an unlisted value) is stored exactly as `WIN32` and yields `DEFINITE_NOT_CREATED`; event eligibility remains a separate policy decision under §11.
- BOOL FALSE with unavailable/incomplete error capture may be stored as `INDETERMINATE` with the exact observed FALSE return and null error fields. It can never authorize `execution.start_failed`.
- If the adapter cannot establish whether the API returned, it may persist an `INDETERMINATE` row only if it can safely establish the attempt binding and commit that row. A crash before any durable observation leaves no row; absence is not an observation and the attempt remains UNKNOWN/RECOVERY_REQUIRED.
- No fabricated row is created after restart from PID absence, logs, exceptions or process enumeration.

The adapter registry is immutable and versioned outside mutable observation rows. The verifier accepts only exact registered `adapter_id + adapter_version + api_family + record_format_version` tuples. Unknown tuples fail closed.

### 12.4 Commit-order proof

A timestamp is not accepted as proof of SQLite commit order. Use a durable per-database observation sequence:

1. In the observation's independent `BEGIN IMMEDIATE` transaction, increment `process_creation_observation_state.last_sequence`, read the resulting value, insert the observation with that `observation_sequence`, and commit both atomically.
2. Add nullable `process_creation_observation_sequence INTEGER REFERENCES process_creation_observations(observation_sequence)` to the C1 physical form of `audit_transactions`. Existing non-LA-01 transaction rows use NULL.
3. The separate business transaction for an eligible `execution.start_failed` event must set that field to the exact observation sequence. The foreign key requires the observation to have committed and be visible before the event transaction can commit.
4. The verifier checks that the event transaction's sequence identifies the unique observation for the same task/attempt/session and that the event group contains the expected event type. It also verifies that the observation sequence is no greater than the durable state counter.

The sequence is physical transaction-order evidence, not an event payload field and not a substitute for exact task/attempt/session matching. The existing event payload, Evidence manifest, Evidence association, ReasonCode and F03 read-set exclusions remain unchanged. The observation insert and event transaction remain separate commits.

### 12.5 Append-only triggers, indexes and repository boundaries

Install `BEFORE UPDATE` and `BEFORE DELETE` triggers on `process_creation_observations`, each raising ABORT. The mutable singleton sequence row is updated only inside the observation repository's write transaction; it is not itself an observation record. No ordinary application API may update/delete an observation.

Write-side interface: `ProcessCreationObservationRepository.add_and_commit(observation)` owns the dedicated observation transaction boundary; it must not be callable from the event UoW and must return success only after COMMIT is confirmed. A commit exception/uncertain outcome is treated as unverified durability, not retried and not followed by an event.

Read-side interface: `ProcessCreationObservationRepository.get_by_attempt(execution_attempt_id)` is read-only and participates in the caller-owned Launch RO-UoW. It never opens/commits a separate connection or snapshot. A missing row for an event claiming a qualifying failure is a failed predicate, not normal absence.

The observation repository is separate from `AuditEventRepository`, `EvidenceRepository`, `RecoveryRepository` and the ordinary business write UoW. The table is retained with task/attempt/audit history; no automatic TTL or deletion is allowed. Online Backup/restore must include the table, sequence singleton, foreign-key relationships, triggers and relevant audit transaction sequence references. Missing or mismatched components block admission and verification.

### 12.6 C1 migration and recovery constraints

The C1 lineage creates the table, singleton, index, immutability triggers and the `audit_transactions` sequence reference as one immutable migration artifact with an exact manifest checksum and postconditions. It must run only after C1 bootstrap has established an admitted baseline and the WP11 old-runner compatibility fence is implemented and accepted. It must not alter original v1–v6 artifacts or their ledger.

Migration postflight must verify: exact sqlite_schema object inventory; exact STRICT table columns/checks/FKs/indexes/triggers; singleton row count/value; zero duplicate attempt associations; canonical envelope/digest validation for every row; `PRAGMA foreign_key_check`; `PRAGMA quick_check`; audit transaction references; and the expected C1 lineage ledger/checksum/user_version state. Until a concrete artifact and fixture produce a frozen fingerprint, the baseline remains unmaterialized and blocked.

Recovery never synthesizes observations or events. A missing singleton, sequence regression, duplicate attempt, invalid digest, foreign-key failure, unrecognized adapter, missing observation referenced by an audit transaction, or uncertain commit state is fail-closed (`RECOVERY_BLOCKED` / Launch unverifiable as applicable). Do not rebuild a missing observation from logs or infer it from process state.

## 13. Physical design closure and remaining evidence

**Physical schema design: CLOSED.** The table shape, typed CreateProcessW result, uniqueness, FK policy, canonical envelope/digest, append-only enforcement, commit-order proof, repository/UoW boundaries, C1 migration placement and recovery behavior are now selected.

Still open: concrete C1 migration artifact/checksum/fingerprint, adapter and repository implementation, immutable adapter registry materialization, golden vectors, exact-runtime SQLite 3.37.0 acceptance, positive/negative/boundary tests, crash/fault injection, backup/restore evidence and cross-document implementation verification. No DDL was executed, no runtime code or test was generated or run, and no process operation is authorized.
