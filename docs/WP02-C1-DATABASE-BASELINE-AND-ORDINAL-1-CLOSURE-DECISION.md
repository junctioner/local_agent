# WP02 — C1 Database Baseline and Ordinal-1 Closure Decision

- Status: **NORMATIVE TECHNICAL DECISION — DESIGN FROZEN; RUNTIME ARTIFACT EVIDENCE PENDING**
- Applies to: C1 lineage ordinals 1–3 and all subsequent WP02 materialization.
- Supersedes: open-choice wording in the C1 ordinal-1 readiness audit and earlier proposals wherever they conflict with this decision.
- Execution posture: `execution_enabled=false`; Executors and Production Credential Issuer remain disabled.

## 1. Final database architecture

The project uses one new SQLite database schema under one independent C1 lineage. The database is installed through exactly three ordered, immutable artifacts:

| Ordinal | Artifact ID | Fixed responsibility |
|---:|---|---|
| 1 | `c1_0001_lineage_bootstrap_v1` | Establish C1 lineage, fresh-baseline proof, immutable source inventory and source disposition |
| 2 | `c1_0002_core_schema_baseline_v1` | Create the complete application/core schema and its fixed metadata |
| 3 | `c1_0003_process_creation_observation_v1` | Add LA-01 durable process-creation observation and audit-transaction binding |

There is no parallel schema, compatibility table set, optional migration path, or runtime schema inference. Original v1–v6 artifacts and their checksums remain historical and immutable; they are not part of the C1 execution sequence.

All ordinals execute one statement at a time, in declared order, inside one explicit `BEGIN IMMEDIATE` transaction per ordinal. `executescript()`, implicit transaction splitting, conditional DDL, `IF NOT EXISTS`, repair-on-startup and migration SQL derived from database content are prohibited. Each ordinal has a single commit point and fresh-connection postflight.

## 2. Fixed lineage and contract identities

The following identifiers are frozen and are not generated per installation:

| Key | Exact value |
|---|---|
| `lineage_id` | `clea-c1-lineage-v1` |
| `lineage_contract_version` | `clea-migration-lineage/1` |
| `manifest_format_version` | `clea-migration-manifest-jcs/1` |
| `bootstrap_contract_version` | `clea-c1-bootstrap/1` |
| `source_inventory_format_version` | `clea-legacy-source-inventory-jcs/1` |
| `source_disposition_contract_version` | `clea-source-disposition/1` |
| `fingerprint_format_version` | `clea-semantic-fingerprint/1` |
| `bootstrap` | `c1_0001_lineage_bootstrap_v1` |
| `core schema` | `c1_0002_core_schema_baseline_v1` |
| `LA-01` | `c1_0003_process_creation_observation_v1` |

Manifest canonical bytes are RFC 8785 JCS encoded as UTF-8 without BOM. Manifest digest is SHA-256 over:
`b"CLEA-MIGRATION-LINEAGE-MANIFEST\\x00v1\\x00" || canonical_manifest_utf8`.
The digest is external to the manifest object and is never included in its own preimage.

Source-inventory canonical bytes use RFC 8785 JCS UTF-8 without BOM. Its digest is SHA-256 over:
`b"CLEA-LEGACY-SOURCE-INVENTORY\\x00v1\\x00" || canonical_inventory_utf8`.
SQLite value storage classes are preserved: NULL marker; exact signed INTEGER; IEEE-754 binary64 bits for REAL; strict UTF-8 bytes without Unicode normalization for TEXT; raw bytes for BLOB. Rows and columns have deterministic byte ordering. No payload parsing or reserialization is allowed.

The manifest has exactly these top-level keys:
`format_version`, `lineage_id`, `lineage_contract_version`, `bootstrap_contract_version`, `source_inventory_format_version`, `source_disposition_contract_version`, `fingerprint_format_version`, `sqlite_compatibility`, `accepted_baselines`, `artifacts`.
Unknown keys are rejected. Each artifact entry has exactly `ordinal`, `artifact_id`, `artifact_sha256`, `predecessor_ordinal`, `predecessor_artifact_id`, `predecessor_artifact_sha256`, `pre_fingerprint_sha256`, `post_fingerprint_sha256`, `schema_object_names`. Ordinal 1 predecessor fields are JSON null. Ordinals 2 and 3 bind exactly to the preceding artifact. Hashes are 64 lowercase hexadecimal characters. No placeholder, null hash, self-reference or unrecognized key is accepted in a released manifest.

## 3. Supported bootstrap baseline — deliberately one

Only one baseline is admitted by this first C1 release:

- Baseline ID: `c1-fresh-empty-sqlite-utf8-v1`.
- Database encoding: UTF-8.
- `PRAGMA user_version = 0`.
- `PRAGMA application_id = 0`.
- `PRAGMA foreign_keys = 1` on the migration connection.
- `sqlite_schema` contains zero user objects; no tables, indexes, triggers or views.
- No `sqlite_sequence`, original `schema_migrations`, C1 object, legacy source object, active business object, or recovery marker exists.
- `PRAGMA quick_check` returns exactly `ok`; `PRAGMA foreign_key_check` returns zero rows.
- The exact pre-bootstrap fingerprint is computed from the disposable canonical fixture using the frozen semantic-fingerprint algorithm and independently reproduced.

No existing or previously used user database is admitted by this baseline. No v1-only, v2-, v5-, v6-applied, partially migrated, unknown, mixed or legacy-present database is admitted. Such databases remain blocked pending a separately versioned and evidenced baseline addition; they are never treated as fresh by fallback.

The fresh-empty fixture is a test input, not permission to replace or initialize a user's database. The production installer must create a new database at a new path and must not silently overwrite an existing file. The ordinal-1 pre-bootstrap fingerprint uses the separate exact profile and digest frozen in [WP02-C1-ORDINAL-1-SQL-ARTIFACT-BINDING-AND-BASELINE-FINGERPRINT.md](WP02-C1-ORDINAL-1-SQL-ARTIFACT-BINDING-AND-BASELINE-FINGERPRINT.md); it must not be confused with the `ORDINAL_1_PRE` scope of the ordinal-2 semantic fingerprint profile, which represents the already bootstrapped C1 state.

## 4. Ordinal-1 exact physical schema

Ordinal 1 creates exactly five STRICT tables in this order:

1. `c1_lineage_state`
2. `c1_migration_ledger`
3. `c1_source_inventory`
4. `c1_source_disposition`
5. `c1_source_disposition_history`

The following DDL is normative. It is executed statement-by-statement; no conditional clauses are permitted.

```sql
CREATE TABLE c1_lineage_state (
    state_id INTEGER NOT NULL PRIMARY KEY CHECK (state_id = 1),
    lineage_id TEXT NOT NULL UNIQUE,
    lineage_contract_version TEXT NOT NULL,
    manifest_format_version TEXT NOT NULL,
    manifest_digest_sha256 TEXT NOT NULL CHECK (length(manifest_digest_sha256) = 64),
    bootstrap_artifact_id TEXT NOT NULL,
    baseline_id TEXT NOT NULL,
    pre_bootstrap_fingerprint_sha256 TEXT NOT NULL CHECK (length(pre_bootstrap_fingerprint_sha256) = 64),
    post_bootstrap_fingerprint_sha256 TEXT NOT NULL CHECK (length(post_bootstrap_fingerprint_sha256) = 64),
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'BLOCKED', 'RECOVERY_REQUIRED')),
    created_at_utc TEXT NOT NULL
) STRICT;

CREATE TABLE c1_migration_ledger (
    lineage_id TEXT NOT NULL,
    ordinal INTEGER NOT NULL CHECK (ordinal > 0),
    artifact_id TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL CHECK (length(artifact_sha256) = 64),
    predecessor_ordinal INTEGER,
    predecessor_artifact_id TEXT,
    predecessor_artifact_sha256 TEXT,
    pre_fingerprint_sha256 TEXT NOT NULL CHECK (length(pre_fingerprint_sha256) = 64),
    post_fingerprint_sha256 TEXT NOT NULL CHECK (length(post_fingerprint_sha256) = 64),
    applied_at_utc TEXT NOT NULL,
    manifest_digest_sha256 TEXT NOT NULL CHECK (length(manifest_digest_sha256) = 64),
    PRIMARY KEY (lineage_id, ordinal),
    UNIQUE (lineage_id, artifact_id),
    FOREIGN KEY (lineage_id) REFERENCES c1_lineage_state(lineage_id)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CHECK (
        (ordinal = 1 AND predecessor_ordinal IS NULL
            AND predecessor_artifact_id IS NULL AND predecessor_artifact_sha256 IS NULL)
        OR
        (ordinal > 1 AND predecessor_ordinal = ordinal - 1
            AND predecessor_artifact_id IS NOT NULL
            AND predecessor_artifact_sha256 IS NOT NULL
            AND length(predecessor_artifact_sha256) = 64)
    )
) STRICT;

CREATE TABLE c1_source_inventory (
    inventory_id INTEGER NOT NULL PRIMARY KEY CHECK (inventory_id > 0),
    source_object_name TEXT NOT NULL,
    source_object_type TEXT NOT NULL CHECK (source_object_type IN ('table', 'index', 'trigger', 'view')),
    source_schema_sql_sha256 TEXT NOT NULL CHECK (length(source_schema_sql_sha256) = 64),
    row_count INTEGER,
    typed_content_digest_sha256 TEXT,
    inventory_format_version TEXT NOT NULL,
    inventory_digest_sha256 TEXT NOT NULL CHECK (length(inventory_digest_sha256) = 64),
    UNIQUE (source_object_type, source_object_name),
    CHECK (
        (source_object_type = 'table' AND row_count IS NOT NULL AND row_count >= 0
            AND typed_content_digest_sha256 IS NOT NULL
            AND length(typed_content_digest_sha256) = 64)
        OR
        (source_object_type <> 'table' AND row_count IS NULL
            AND typed_content_digest_sha256 IS NULL)
    )
) STRICT;

CREATE TABLE c1_source_disposition (
    state_id INTEGER NOT NULL PRIMARY KEY CHECK (state_id = 1),
    disposition TEXT NOT NULL CHECK (disposition IN ('NO_LEGACY_SOURCE', 'LEGACY_IMPORT_DEFERRED')),
    inventory_digest_sha256 TEXT NOT NULL CHECK (length(inventory_digest_sha256) = 64),
    baseline_id TEXT NOT NULL,
    classified_at_utc TEXT NOT NULL,
    contract_version TEXT NOT NULL
) STRICT;

CREATE TABLE c1_source_disposition_history (
    transition_id TEXT NOT NULL PRIMARY KEY,
    from_disposition TEXT,
    to_disposition TEXT NOT NULL CHECK (to_disposition IN ('NO_LEGACY_SOURCE', 'LEGACY_IMPORT_DEFERRED')),
    inventory_digest_sha256 TEXT NOT NULL CHECK (length(inventory_digest_sha256) = 64),
    contract_id TEXT NOT NULL,
    operation_id TEXT NOT NULL,
    occurred_at_utc TEXT NOT NULL,
    CHECK (from_disposition IS NULL)
) STRICT;
```

The fresh baseline produces zero source-inventory rows and exactly one initial `NO_LEGACY_SOURCE` disposition plus one history row whose `from_disposition` is NULL. The legacy-present disposition remains in the contract for a future exact baseline; it is not admitted by this release.

## 5. Exact trigger inventory and SQL

Triggers are created after the five tables, in this exact order:

1. `c1_lineage_state_immutable_fields`
2. `c1_lineage_state_status_monotonic`
3. `c1_lineage_state_no_delete`
4. `c1_migration_ledger_no_update`
5. `c1_migration_ledger_no_delete`
6. `c1_source_inventory_no_update`
7. `c1_source_inventory_no_delete`
8. `c1_source_disposition_no_update`
9. `c1_source_disposition_no_delete`
10. `c1_source_disposition_history_no_update`
11. `c1_source_disposition_history_no_delete`

```sql
CREATE TRIGGER c1_lineage_state_immutable_fields
BEFORE UPDATE ON c1_lineage_state
WHEN NEW.state_id IS NOT OLD.state_id
  OR NEW.lineage_id IS NOT OLD.lineage_id
  OR NEW.lineage_contract_version IS NOT OLD.lineage_contract_version
  OR NEW.manifest_format_version IS NOT OLD.manifest_format_version
  OR NEW.manifest_digest_sha256 IS NOT OLD.manifest_digest_sha256
  OR NEW.bootstrap_artifact_id IS NOT OLD.bootstrap_artifact_id
  OR NEW.baseline_id IS NOT OLD.baseline_id
  OR NEW.pre_bootstrap_fingerprint_sha256 IS NOT OLD.pre_bootstrap_fingerprint_sha256
  OR NEW.post_bootstrap_fingerprint_sha256 IS NOT OLD.post_bootstrap_fingerprint_sha256
  OR NEW.created_at_utc IS NOT OLD.created_at_utc
BEGIN
    SELECT RAISE(ABORT, 'C1_LINEAGE_IMMUTABLE_FIELD');
END;

CREATE TRIGGER c1_lineage_state_status_monotonic
BEFORE UPDATE OF status ON c1_lineage_state
WHEN NOT (
    OLD.status = NEW.status
    OR (OLD.status = 'ACTIVE' AND NEW.status IN ('BLOCKED', 'RECOVERY_REQUIRED'))
)
BEGIN
    SELECT RAISE(ABORT, 'C1_LINEAGE_STATUS_TRANSITION_INVALID');
END;

CREATE TRIGGER c1_lineage_state_no_delete
BEFORE DELETE ON c1_lineage_state
BEGIN
    SELECT RAISE(ABORT, 'C1_LINEAGE_DELETE_FORBIDDEN');
END;

CREATE TRIGGER c1_migration_ledger_no_update
BEFORE UPDATE ON c1_migration_ledger
BEGIN
    SELECT RAISE(ABORT, 'C1_LEDGER_UPDATE_FORBIDDEN');
END;

CREATE TRIGGER c1_migration_ledger_no_delete
BEFORE DELETE ON c1_migration_ledger
BEGIN
    SELECT RAISE(ABORT, 'C1_LEDGER_DELETE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_inventory_no_update
BEFORE UPDATE ON c1_source_inventory
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_INVENTORY_UPDATE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_inventory_no_delete
BEFORE DELETE ON c1_source_inventory
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_INVENTORY_DELETE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_disposition_no_update
BEFORE UPDATE ON c1_source_disposition
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_DISPOSITION_UPDATE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_disposition_no_delete
BEFORE DELETE ON c1_source_disposition
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_DISPOSITION_DELETE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_disposition_history_no_update
BEFORE UPDATE ON c1_source_disposition_history
BEGIN
    SELECT RAISE(ABORT, 'C1_DISPOSITION_HISTORY_UPDATE_FORBIDDEN');
END;

CREATE TRIGGER c1_source_disposition_history_no_delete
BEFORE DELETE ON c1_source_disposition_history
BEGIN
    SELECT RAISE(ABORT, 'C1_DISPOSITION_HISTORY_DELETE_FORBIDDEN');
END;
```

There are exactly 11 triggers. Their names, SQL text and creation order are fingerprinted. The lineage state may only move from ACTIVE to BLOCKED or RECOVERY_REQUIRED; it can never be reactivated. Source disposition, inventory, history and migration ledger are immutable after insertion. Future disposition transitions require a new versioned artifact that replaces this v1 contract; this artifact is never edited.

## 6. Ordinal-1 transaction values and insertion order

The runtime binds values using prepared statements; values are not interpolated into SQL. Within the single transaction, after creating all tables and triggers, insert in this order:

1. All inventory rows in canonical `(source_object_type, source_object_name)` byte order. For the sole admitted fresh baseline this is an empty set.
2. One lineage-state row with the fixed lineage/contract IDs, exact manifest digest, ordinal-1 artifact ID, fixed baseline ID, computed pre/post fingerprints, status ACTIVE and UTC timestamp.
3. One source-disposition row: `NO_LEGACY_SOURCE`, the canonical empty-inventory digest, baseline ID, UTC timestamp and fixed disposition contract version.
4. One history row: new random UUIDv4 `transition_id`, NULL `from_disposition`, `NO_LEGACY_SOURCE` `to_disposition`, matching inventory digest, `contract_id=clea-source-disposition/1`, operation UUIDv4 and UTC timestamp.
5. One ordinal-1 ledger row with NULL predecessor fields and exact artifact/checksum/manifest/pre/post fingerprints.
6. Set `PRAGMA user_version=1`.

The migration connection enables foreign keys before BEGIN. All schema/data writes and the user_version update occur in the same transaction. Postflight runs on a fresh read-only connection and requires exact table/trigger inventory, one lineage row, one disposition row, one history row, one ledger row, zero inventory rows for this baseline, user_version 1, quick_check=ok and empty foreign_key_check.

## 7. Ordinal 2 and 3 are part of this same frozen database plan

Ordinal 2 is the complete core schema, not a partial prototype. Its authoritative catalogue remains the frozen S001–S079 materialization specification: 21 STRICT tables, 13 explicit indexes, 34 triggers, nine metadata seed statements, one ledger statement and user_version=2. Its exact SQL bytes must be emitted in the frozen statement order, with no schema redesign or omission. Ordinal 3 is the already frozen LA-01 design: durable process-creation observation, dedicated append-only table, exact adapter registry and audit transaction sequence binding. It executes only after ordinal 2 passes its complete postflight.

No ordinal 2 or 3 SQL is allowed to be guessed from summaries. The existing normative statement catalogue and LA-01 design are the source inputs for their deterministic materialization.

## 8. Fingerprint and release evidence rules

- Raw artifact SHA-256 is computed over exact UTF-8 SQL artifact bytes, including the declared final newline policy. The first ordinal-1 SQL artifact and its bound parameters are frozen in [WP02-C1-ORDINAL-1-SQL-ARTIFACT-BINDING-AND-BASELINE-FINGERPRINT.md](WP02-C1-ORDINAL-1-SQL-ARTIFACT-BINDING-AND-BASELINE-FINGERPRINT.md). Repository `.gitattributes` enforces LF checkout for SQL files so Windows does not silently change canonical artifact bytes.
- Manifest digest is computed only after artifact hashes and all manifest fields are final.
- Semantic pre/post fingerprints are computed from disposable fixture databases and independently reproduced by an oracle that does not import production canonicalization, migration or fingerprint code.
- Fingerprints use the exact per-table stable projections frozen in §15 of [the semantic fingerprint v1 byte grammar](WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md). Self-referential fingerprint/Manifest fields, random operation IDs and nondeterministic timestamps are excluded from the hashed projection but independently validated against the exact Manifest and operation record. This breaks the Manifest-digest/post-fingerprint cycle without ignoring any physical predicate.
- The canonical fresh-empty fixture is immutable, with raw file SHA-256 recorded.
- Exact SQLite 3.37.0 runtime evidence is mandatory; record `sqlite_version()`, `sqlite_source_id()`, compile options, encoding, journal mode, foreign_keys and relevant PRAGMAs.
- CI on a newer SQLite version is useful but does not substitute for 3.37.0.
- No checksum, fingerprint, fixture hash or runtime result may be filled with a placeholder or derived from a synthetic vector.

## 9. Frozen decisions versus remaining verification

The following are now fixed and are not reopened as design questions: one C1 database lineage; exact ordinal sequence and artifact IDs; lineage and contract identifiers; manifest key schema and canonicalization; the only initially admitted baseline; ordinal-1 five-table DDL; exact 11-trigger inventory and SQL; immutable ledger/inventory/disposition semantics; transaction and insertion order; fail-closed compatibility behavior; and the requirement for exact SQLite 3.37.0 acceptance.

Remaining work is materialization and verification, not further architecture debate:
1. Produce the canonical fixture and independent pre-fingerprint.
2. Emit the ordinal-1 SQL artifact from §4–§5, compute its raw checksum and complete manifest bytes.
3. Execute against disposable fixture copies on exact SQLite 3.37.0 and independently reproduce the post-fingerprint.
4. Materialize the frozen ordinal-2 S001–S079 catalogue and its canonical fixture/oracle.
5. Materialize ordinal 3 from the frozen LA-01 contract.
6. Implement the runner and acceptance suite; keep production execution disabled.

Any defect discovered by executable tests is fixed with a documented, versioned correction. It does not trigger another round of open-ended schema design. No existing user database is accessed, migrated, replaced or initialized by these steps.
