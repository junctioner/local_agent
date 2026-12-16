# C1 Semantic Fingerprint v2 — Runtime Metadata Normalization

- Status: NORMATIVE PRE-ACCEPTANCE CORRECTION
- Date: 2026-12-16
- Applies to: C1 Ordinal-2 post-state metadata inventory
- Fingerprint profile: `clea-sqlite-semantic-fingerprint/2`
- Envelope schema: `clea-sqlite-semantic-fingerprint-envelope/1`
- Value/record codec: `clea-sqlite-value-record/1`
- Manifest format: `clea-migration-manifest-jcs/1`

## 1. Reason for the correction

The v1 byte grammar required the complete physical `installation_metadata` row in the Ordinal-2 post-state metadata inventory. The baseline design also requires a newly generated random `installation_id` and the actual `database_created_at_utc`. Hashing those values and their runtime timestamp makes the expected Ordinal-2 post-fingerprint differ between installations. That is incompatible with a fixed, pre-admitted three-entry Manifest.

This is corrected before any accepted canonical fixture, final Manifest, or production migration exists. No accepted v1 fingerprint or released database is reinterpreted. The C1 implementation and Manifest now use fingerprint profile v2.

## 2. Exact normalized projection

The physical table remains unchanged and still contains exactly nine rows with physical columns `key, value, updated_at_utc`.

For the Ordinal-2 metadata inventory only, each row is projected in that same three-column order. Normalize only these runtime-generated values:

| Physical key / field | Value used in the v2 fingerprint |
|---|---|
| `installation_id` / `value` | `$CLEA_RUNTIME_INSTALLATION_ID_V2$` |
| `database_created_at_utc` / `value` | `$CLEA_RUNTIME_DATABASE_CREATED_AT_UTC_V2$` |
| every row / `updated_at_utc` | `$CLEA_RUNTIME_UPDATED_AT_UTC_V2$` |

All other `key` and `value` fields remain byte-for-byte exact. Row count remains nine. Rows are encoded with the existing ROW1/value codec, sorted by complete encoded ROW bytes, and retain multiplicity. The resulting table-data digest remains a child of the six-table Ordinal-2 metadata inventory.

No schema column, SQL statement, SQL artifact checksum, ledger projection, inventory domain, row codec, or envelope member is changed by this correction. The semantic fingerprint profile identifier changes to `clea-sqlite-semantic-fingerprint/2`; the envelope shape and value/record codec remain version 1.

## 3. Independent runtime predicates

Normalization is not permission to ignore the physical values. Before computing or accepting the normalized projection, both Phase A and Phase B MUST independently validate:

1. Exactly the nine expected metadata keys exist, once each.
2. `installation_id` is the exact operation-context value and canonical lowercase UUIDv4 text.
3. `database_created_at_utc` is the exact separately admitted database-creation timestamp in canonical UTC millisecond form.
4. Every `updated_at_utc` value equals that database-creation timestamp.
5. The seven fixed genesis/profile/schema values are exact:
   - `last_event_sequence = 0`;
   - the frozen M2.10.8 genesis hash;
   - `clea-audit-genesis-v1`;
   - `clea-event-jcs-v1`;
   - `clea-event-hash-v1`;
   - the exact sequence-1 audit hash profile JSON;
   - `c1/clea-c1-lineage-v1/2`.
6. Any missing, extra, duplicate, mistyped, malformed, or mismatched value rejects the migration.

The database-creation timestamp is a separate operation-context value. It MUST NOT be conflated with the ordinal-2 ledger `applied_at_utc` timestamp bound by S078. Both are independently validated; they may differ.

## 4. Manifest and execution binding

- The Manifest's `fingerprint_format_version` is exactly `clea-sqlite-semantic-fingerprint/2`.
- The canonical envelope's `profile_id` is exactly `clea-sqlite-semantic-fingerprint/2`.
- The envelope schema version remains `clea-sqlite-semantic-fingerprint-envelope/1`.
- Phase A receives the generated installation ID and database-creation timestamp from the operation context, verifies the physical metadata rows, and computes the normalized candidate.
- Phase B receives those same values separately from the operation context, verifies the committed physical metadata rows again, and independently reproduces the same normalized candidate bytes and digest.
- The random ID and actual timestamp remain available in the physical database and external run evidence; they are not embedded in the deterministic semantic fingerprint.

## 5. Conformance tests

The production collector and independent oracle MUST prove:

- different valid UUIDv4 installation IDs and different valid database-creation timestamps produce identical normalized installation-metadata row streams when all fixed seed values match;
- a mismatched expected installation ID or creation timestamp is rejected;
- malformed UUID/timestamp, inconsistent `updated_at_utc`, missing/extra keys, or altered fixed seed values are rejected;
- changing any fixed seed value cannot be accepted merely because runtime fields normalize;
- Phase A and Phase B produce byte-identical metadata inventory and envelope outputs for the same physical committed state.

This profile correction supersedes the v1 complete-physical-row rule for `installation_metadata` in C1 Ordinal-2 post-state. It does not change the separate C1 control-table projections in §15 of the v1 byte grammar.
