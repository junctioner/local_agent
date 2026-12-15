# WP02 Legacy task.received Event / RECEIVED Projection Contract Gap

> **Retired historical note:** This document records an abandoned prior-schema import design. WP02 now supports fresh/empty database creation only. Nothing in this document is a current requirement, supported behavior, runnable migration, or release acceptance criterion. See `B-02-WP02-FRESH-ONLY-SCHEMA-DECISION.md`.

- Status: `RETIRED / HISTORICAL ONLY / NOT IMPLEMENTED`
- Scope: v5 semantic import for legacy TaskStore tasks
- Related: `B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md`

## 1. Authoritative requirements already established

### M2.9.2 §6.4

For each imported legacy task:
- preserve task_id, payload JSON, payload SHA-256, created/updated time semantics and received state semantics;
- create revision 1 with `source_type=legacy_migration`;
- when v5 creates `task_state_projection`, append a `task.received` migration event and backfill the projection to `RECEIVED`;
- event `occurred_at_utc` uses migration time;
- payload retains the old `created_at_utc`;
- `request_id` is a separately generated migration request ID, not a fabricated legacy request ID;
- the imported task must not be advanced to candidate or authorization state.

### M2.9.6 event catalog / payload rules

- `task.received@1` envelope associates `task_id` and `request_revision`.
- Its catalogued payload fields are `request_id`, `task_digest`, and `source_type`; outcome is `accepted`.
- `source_type` for `task.received` allows `extension_request`, `host_import`, and `legacy_migration`.
- `task_digest` on `task.received` is the TaskRevision request digest, not the authorization_task_digest.
- Event envelope `source` allowlist includes `migration`; actor type is Host for `task.received`.
- `request_id + digest` is the duplicate-delivery key.

## 2. Exact unresolved items

The sources establish the intent, but do not provide a complete conditional payload schema or deterministic event transaction recipe for the legacy migration case.

| Gap | Missing authoritative detail | Why it matters |
|---|---|---|
| LEG-01 | Exact payload property name and JSON type for preserved legacy `created_at_utc`; whether it is required only when `source_type=legacy_migration` | Strict `task.received@1` schemas reject undeclared extra fields |
| LEG-02 | Scope and cardinality of the generated migration `request_id`: one per legacy task, one per migration batch, or another defined scope | Must be unique and stable for idempotency; cannot be invented |
| LEG-03 | Exact `actor_id` and `source` values for a Host-authored migration event | Event envelope identity and audit semantics must be deterministic |
| LEG-04 | Event transaction grouping: one transaction per imported task, one group for all legacy tasks, or another defined grouping | Determines `audit_transactions`, sequence allocation, ordinal and failure atomicity |
| LEG-05 | Whether all legacy task events share one migration timestamp or each gets its own UTC timestamp | Must produce deterministic occurred/recorded ordering and replay behavior |
| LEG-06 | Whether v5 migration writes the event and projection per task in a single v5 transaction or uses bounded batches | Must ensure a task cannot be marked RECEIVED without its authoritative event |
| LEG-07 | Exact projection `updated_at_utc` source and whether it equals event occurred time or recorded time | Avoids silently conflating two timestamp meanings |

The field `task_state_projection` already has the required columns to point at the `task.received` event and its sequence. No additional projection table or invented event column is needed.

## 3. Safe implementation boundary

Once the missing event schema/transaction details are fixed, the v5 legacy import can be implemented without changing the current 22-table DDL:
1. read each imported task and its revision-1 request digest;
2. allocate a trusted migration request ID according to the frozen ID scope;
3. construct a strict `task.received@1` event with `source_type=legacy_migration`;
4. append it through EventStore with WP03 canonicalization/hash profile and transaction metadata;
5. insert/update the corresponding `task_state_projection` row to `RECEIVED`, referencing the exact event ID/sequence;
6. verify one-to-one task/event/projection coverage and ledger/hash-head consistency before committing v5.

The v5 DDL already creates the necessary `audit_transactions`, `audit_events`, and `task_state_projection` structures in earlier versions. This is a migration data-transform/EventStore integration requirement, not a reason to add speculative columns to the SQL schema.

## 4. Current verification status

The exact SQLite 3.37.0 schema-only legacy path has executed:
- the combined v1 legacy rename + baseline bundle;
- v2 canonical task/revision/conflict import and read-only legacy Results snapshot;
- v3, v4, v5 and v6 DDL;
- 25-table / 35-trigger final schema;
- `foreign_key_check`, `integrity_check` and `quick_check`.

Its final schema-only fingerprint is:

`759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`

The test intentionally confirms that `audit_events` and `task_state_projection` contain no legacy task receipt rows yet. It is a schema-path test, not a complete legacy semantic migration. The legacy source profile must remain absent from the runnable WP02 Manifest until LEG-01 through LEG-07 are resolved and the full event/projection import is tested.

## 5. Prohibited shortcuts

- Do not fabricate a historical request_id.
- Do not copy legacy created_at_utc into event occurred_at_utc; M2.9.2 explicitly says occurred_at_utc is migration time.
- Do not change the task's received state into candidate/authorized.
- Do not emit `result.received` for legacy task_results; they remain read-only, unverified snapshots.
- Do not create a synthetic Genesis or historical execution event.
- Do not mark the legacy profile runnable based only on the schema-only test.


## 6. WP03 authoritative reconciliation addendum (2026-12-15)

The later M2.10.8 WP03 EventStore design §12 and M2.9.6 §3.2.1 resolve several earlier gaps. The original table above is retained as history; the current disposition is:

| Gap | Current disposition | Authoritative resolution / remaining issue |
|---|---|---|
| LEG-01 | **OPEN — source conflict** | M2.9.2 §6.4 says the legacy `created_at_utc` is also retained in the task.received event payload. M2.9.6 task.received@1 currently enumerates only `request_id`, `task_digest`, `source_type`, with strict schemas rejecting undeclared properties. M2.10.8 §12 repeats the ordinary event contract but does not add a conditional legacy property. Do not add an unregistered property or silently drop the M2.9.2 requirement. Resolve by either a versioned event-schema amendment (preferred if payload retention is truly required) or an explicit authoritative correction that task/revision storage alone satisfies retention. |
| LEG-02 | **RESOLVED** | One Host-generated typed RequestId per imported task via `IdGenerator.new_request_id()`; it is a migration-observation identity, not the historical transport request ID. |
| LEG-03 | **PARTIALLY RESOLVED** | Event actor is Host and envelope `source='migration'`; `actor_id` must be a Host component/session identifier, never user input. The canonical component value for this migration still needs to be frozen explicitly (the existing envelope example uses `native_host`, but the migration-specific mapping is not stated as a normative literal). |
| LEG-04 | **RESOLVED** | All task.received events for one v5 legacy-import migration share one Host-generated `transaction_id` and `transaction_purpose='schema_migration'`; Coordinator derives expected count, ordinal and sequence range. |
| LEG-05 | **PARTIALLY RESOLVED** | Event occurred time is Host migration time, not the legacy created time. All events in a transaction share Coordinator-assigned `recorded_at_utc`; occurred times may differ by event under M2.9.6 §5.1. Whether the migration captures one batch timestamp or one timestamp per task remains unspecified. |
| LEG-06 | **RESOLVED** | The event batch, task-state Projection, Audit Transaction, ledger-head metadata and v5 migration Ledger row commit in the same v5 SQLite UoW on the active connection. No nested transaction/commit. |
| LEG-07 | **OPEN** | No authoritative rule defines `task_state_projection.updated_at_utc` for this backfill: event `occurred_at_utc`, transaction `recorded_at_utc`, or a separate projection-write timestamp. Do not choose one by inference. |

### 6.1 Required payload contract decision

The migration event cannot currently be implemented in strict mode without resolving the conflict between M2.9.2 §6.4 and M2.9.6 task.received@1. The candidate must not:
- add `legacy_created_at_utc` (or any other field) to the event payload without a versioned registry entry;
- place legacy created time in an unvalidated side channel;
- omit the old time from all persisted canonical task/revision data;
- rewrite `occurred_at_utc` to the old time.

The imported `tasks.created_at_utc` and revision provenance remain authoritative persisted fields. If the event itself must also carry the value, define a versioned conditional schema and update the registry, event validator, canonical vector and compatibility rules before coding.

### 6.2 Implementation boundary

The RequestId Port, one-transaction grouping, active-UoW integration, event source and semantic no-fabrication boundary are now design-resolved. The legacy Manifest profile nevertheless remains non-runnable until LEG-01 and LEG-07 are resolved, actor_id/time cardinality is made explicit, and the EventStore/Reducer implementation is authorized by WP03's stage gate.

The WP03 stage gate remains binding: WP03 code implementation cannot start until WP00 E1, WP01 E1 and WP02 E1 pass. This addendum is design reconciliation only; it does not claim EventStore or legacy semantic import has been implemented.



### 6.3 Exact-runtime evidence update (2026-12-15)

Exact SQLite 3.37.0 run [49465432126](https://github.com/junctioner/local_agent/actions/runs/49465432126) passed 301 B-01 tests and 99 WP02 tests. The two Host RequestId generation tests passed; the additive `IdGenerator.new_request_id()` contract is therefore implemented and exact-runtime verified.

The schema-only legacy v1→v6 path also passed in this run. Its final fingerprint remains `759731669ac5e28800e42338438192160a06326a7feec76a643b312cd1d16585`. This does not close LEG-01, LEG-03, LEG-05 or LEG-07 and does not make the legacy profile runnable.

No EventStore implementation has been started: the WP03 stage gate remains binding until WP00 E1, WP01 E1 and WP02 E1 pass.


## 7. Contract closure (supersedes §6 open items)

M2.9.6 §3.2.2 and M2.10.8 §12.1 now close LEG-01 through LEG-07. The earlier §6 table remains as the historical gap assessment; the following is the current contract:

| Item | Frozen contract |
|---|---|
| Payload legacy timestamp | Current writer is `task.received@2`; `legacy_created_at_utc` is required iff `source_type=legacy_migration`, forbidden for `extension_request` and `host_import`; v1 remains historical read-only. |
| RequestId | One Host-generated typed RequestId per imported task; identifies migration observation only. |
| Actor/source | `actor_type=host`, `actor_id=native_host`, `source=migration`; use the actual current `host_session_id`. |
| Transaction grouping | One shared Host-generated transaction_id for all task.received events in one v5 batch; `transaction_purpose=schema_migration`. |
| Occurrence time | One Host Clock-captured `migration_occurred_at_utc` per batch, used for all task.received events in that batch. |
| Recorded time | Coordinator reads `recorded_at_utc` once in the UoW; all events and the Audit Transaction share it. |
| Projection updated time | `task_state_projection.updated_at_utc = causative event.occurred_at_utc`; deterministic on rebuild. |
| Atomicity | Events, Audit Transaction, Projection rows, ledger head and v5 migration Ledger row commit on the same active connection/UoW. |
| Empty source | Zero imported tasks means no append call, no empty transaction group, no dummy event and no Projection. |

The event registry grows from 77 to 78 event_type@version entries. Current writer set becomes 62@v1 + 8@v2; `task.received@1` remains readable but is no longer the current write version.

**Status distinction:** the design contract is closed. Implementation remains BLOCKED by the WP03 stage gate until WP00 E1, WP01 E1 and WP02 E1 pass. The legacy Manifest profile remains non-runnable until EventStore/Reducer integration, one-to-one event/Projection reconciliation, and exact SQLite 3.37.0 file-backed tests pass. No SQL-only event inserts are permitted.
