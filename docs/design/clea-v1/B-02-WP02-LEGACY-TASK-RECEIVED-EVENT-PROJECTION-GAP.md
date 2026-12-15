# WP02 Legacy task.received Event / RECEIVED Projection Contract Gap

- Status: `UPSTREAM_CONTRACT_GAP`
- Scope: v5 semantic import for legacy TaskStore tasks
- Related: `B-02-WP02-RUNNER-AND-MANIFEST-V2-INTEGRATION-SPEC.md`
- Current schema-only test: `tests/test_wp02_full_candidate_migration_sqlite3370.py::test_legacy_taskstore_schema_only_v1_v6_path_executes_all_ddl`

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
