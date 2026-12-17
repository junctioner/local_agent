# WP04-PR08 — Result / Evidence Audit Consistency

## Scope

This work hardens read-only Result and Evidence queries by checking each immutable base record against its authoritative audit registration events.

### Result checks

- Require exactly one `result.received` and one `result.normalized` event for the Result.
- Require the event Task and Execution Attempt references to match the immutable Result row.
- Require source type and payload digest in both event payloads to match the immutable Result row.
- Require the normalized event to follow the received event.
- When a projection exists, require its event cursor and verification state to match the latest relevant authoritative event.

### Evidence checks

- Require exactly one `evidence.registered` event for the Evidence.
- Require Task and Execution Attempt references, evidence type, source type, and content digest to match the immutable Evidence row.
- Validate related trust, digest-verification, and conflict events against their recorded outcomes.
- When a projection exists, require its event cursor and verification state to match the latest relevant authoritative event.

## Read and failure semantics

- Queries use the caller-provided read-only Unit of Work.
- Audit event payloads are parsed and validated against the registered event schemas before use.
- Missing or inconsistent authoritative registration events fail closed.
- A missing projection remains explicitly unavailable; queries do not rebuild it.
- A present but stale or inconsistent projection fails closed.
- Query operations do not append audit events, update projections, or repair records.
- Raw Evidence bytes and storage references remain excluded from query responses.
- This query-level consistency check is not a substitute for a complete AuditIntegrityChecker run over the entire ledger.

## Safety boundary

No Native Messaging wire message, extension capability, authorization, token issuance, execution attempt creation, executor, shell, or process execution is added. SQLite C1 migration work remains abandoned. Validation is Windows-only.

## Validation

Use the shared `ps1/run-clea-validation.ps1` script with:

- `tests.test_wp04_result_evidence_query_service`
- `tests.test_wp04_native_host_task_intake_runtime`

Then run the full Windows test suite and verify the GitHub Windows CI run for the validated commit.


## WP04-PR09 — Result payload digest revalidation

Result queries now re-canonicalize the stored JSON payload using the same RFC 8785/JCS representation as registration and recompute SHA-256. A payload whose stored bytes decode as valid JSON but no longer match the immutable `payload_digest` is rejected before the query returns data. This check is independent of audit-event digest agreement and does not mutate or repair the record.

The focused regression test tampers with a valid stored JSON payload after disabling the immutability trigger in the test fixture, while leaving the immutable digest and audit events unchanged; the read must fail closed.


## WP04-PR10 — Lifecycle terminal-state consistency

Result and Evidence queries now validate lifecycle ordering against the result/evidence projection reducer contract. Result registration must precede normalization, and no lifecycle event may follow a terminal result verification event. Evidence registration must be the first event; a successful/failed digest verification or rejected conflict is terminal, while untrusted-source and unverified-conflict outcomes remain non-terminal. Duplicate terminal events fail closed. This is read-only validation and does not rebuild projections or mutate the audit ledger.
