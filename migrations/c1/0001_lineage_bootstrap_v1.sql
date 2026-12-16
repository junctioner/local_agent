-- CLEA C1 ordinal 1 bootstrap SQL artifact
-- Artifact ID: c1_0001_lineage_bootstrap_v1
-- Baseline: c1-fresh-empty-sqlite-utf8-v1
-- Contract: clea-c1-bootstrap/1
-- Encoding: UTF-8, no BOM; LF line endings; final LF required.
-- Execution contract:
--   * Execute each numbered section exactly once and in ascending order.
--   * The caller MUST execute PRAGMA foreign_keys=ON before BEGIN IMMEDIATE.
--   * The caller MUST open one transaction and revalidate the baseline after BEGIN.
--   * Bind every :named parameter; no SQL interpolation is permitted.
--   * Do NOT pass this file to sqlite3.executescript() or an equivalent script API.
--   * Sections 1-16 create schema; 17-20 insert bound metadata; 21 sets user_version.
--   * The admitted fresh baseline has zero source inventory rows; do not fabricate rows.
--   * Commit only after all postconditions and fingerprint checks pass.
--   * Artifact SHA-256 is computed over these exact bytes; it is supplied as :artifact_sha256.
--   * Manifest digest is supplied as :manifest_digest_sha256; neither is embedded in this file.

-- CLEA-STATEMENT 01 BEGIN: CREATE TABLE c1_lineage_state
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
-- CLEA-STATEMENT 01 END

-- CLEA-STATEMENT 02 BEGIN: CREATE TABLE c1_migration_ledger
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
-- CLEA-STATEMENT 02 END

-- CLEA-STATEMENT 03 BEGIN: CREATE TABLE c1_source_inventory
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
-- CLEA-STATEMENT 03 END

-- CLEA-STATEMENT 04 BEGIN: CREATE TABLE c1_source_disposition
CREATE TABLE c1_source_disposition (
    state_id INTEGER NOT NULL PRIMARY KEY CHECK (state_id = 1),
    disposition TEXT NOT NULL CHECK (disposition IN ('NO_LEGACY_SOURCE', 'LEGACY_IMPORT_DEFERRED')),
    inventory_digest_sha256 TEXT NOT NULL CHECK (length(inventory_digest_sha256) = 64),
    baseline_id TEXT NOT NULL,
    classified_at_utc TEXT NOT NULL,
    contract_version TEXT NOT NULL
) STRICT;
-- CLEA-STATEMENT 04 END

-- CLEA-STATEMENT 05 BEGIN: CREATE TABLE c1_source_disposition_history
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
-- CLEA-STATEMENT 05 END

-- CLEA-STATEMENT 06 BEGIN: CREATE TRIGGER c1_lineage_state_immutable_fields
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
-- CLEA-STATEMENT 06 END

-- CLEA-STATEMENT 07 BEGIN: CREATE TRIGGER c1_lineage_state_status_monotonic
CREATE TRIGGER c1_lineage_state_status_monotonic
BEFORE UPDATE OF status ON c1_lineage_state
WHEN NOT (
    OLD.status = NEW.status
    OR (OLD.status = 'ACTIVE' AND NEW.status IN ('BLOCKED', 'RECOVERY_REQUIRED'))
)
BEGIN
    SELECT RAISE(ABORT, 'C1_LINEAGE_STATUS_TRANSITION_INVALID');
END;
-- CLEA-STATEMENT 07 END

-- CLEA-STATEMENT 08 BEGIN: CREATE TRIGGER c1_lineage_state_no_delete
CREATE TRIGGER c1_lineage_state_no_delete
BEFORE DELETE ON c1_lineage_state
BEGIN
    SELECT RAISE(ABORT, 'C1_LINEAGE_DELETE_FORBIDDEN');
END;
-- CLEA-STATEMENT 08 END

-- CLEA-STATEMENT 09 BEGIN: CREATE TRIGGER c1_migration_ledger_no_update
CREATE TRIGGER c1_migration_ledger_no_update
BEFORE UPDATE ON c1_migration_ledger
BEGIN
    SELECT RAISE(ABORT, 'C1_LEDGER_UPDATE_FORBIDDEN');
END;
-- CLEA-STATEMENT 09 END

-- CLEA-STATEMENT 10 BEGIN: CREATE TRIGGER c1_migration_ledger_no_delete
CREATE TRIGGER c1_migration_ledger_no_delete
BEFORE DELETE ON c1_migration_ledger
BEGIN
    SELECT RAISE(ABORT, 'C1_LEDGER_DELETE_FORBIDDEN');
END;
-- CLEA-STATEMENT 10 END

-- CLEA-STATEMENT 11 BEGIN: CREATE TRIGGER c1_source_inventory_no_update
CREATE TRIGGER c1_source_inventory_no_update
BEFORE UPDATE ON c1_source_inventory
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_INVENTORY_UPDATE_FORBIDDEN');
END;
-- CLEA-STATEMENT 11 END

-- CLEA-STATEMENT 12 BEGIN: CREATE TRIGGER c1_source_inventory_no_delete
CREATE TRIGGER c1_source_inventory_no_delete
BEFORE DELETE ON c1_source_inventory
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_INVENTORY_DELETE_FORBIDDEN');
END;
-- CLEA-STATEMENT 12 END

-- CLEA-STATEMENT 13 BEGIN: CREATE TRIGGER c1_source_disposition_no_update
CREATE TRIGGER c1_source_disposition_no_update
BEFORE UPDATE ON c1_source_disposition
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_DISPOSITION_UPDATE_FORBIDDEN');
END;
-- CLEA-STATEMENT 13 END

-- CLEA-STATEMENT 14 BEGIN: CREATE TRIGGER c1_source_disposition_no_delete
CREATE TRIGGER c1_source_disposition_no_delete
BEFORE DELETE ON c1_source_disposition
BEGIN
    SELECT RAISE(ABORT, 'C1_SOURCE_DISPOSITION_DELETE_FORBIDDEN');
END;
-- CLEA-STATEMENT 14 END

-- CLEA-STATEMENT 15 BEGIN: CREATE TRIGGER c1_source_disposition_history_no_update
CREATE TRIGGER c1_source_disposition_history_no_update
BEFORE UPDATE ON c1_source_disposition_history
BEGIN
    SELECT RAISE(ABORT, 'C1_DISPOSITION_HISTORY_UPDATE_FORBIDDEN');
END;
-- CLEA-STATEMENT 15 END

-- CLEA-STATEMENT 16 BEGIN: CREATE TRIGGER c1_source_disposition_history_no_delete
CREATE TRIGGER c1_source_disposition_history_no_delete
BEFORE DELETE ON c1_source_disposition_history
BEGIN
    SELECT RAISE(ABORT, 'C1_DISPOSITION_HISTORY_DELETE_FORBIDDEN');
END;
-- CLEA-STATEMENT 16 END

-- CLEA-STATEMENT 17 BEGIN: INSERT c1_lineage_state
INSERT INTO c1_lineage_state (
    state_id, lineage_id, lineage_contract_version, manifest_format_version,
    manifest_digest_sha256, bootstrap_artifact_id, baseline_id,
    pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256,
    status, created_at_utc
) VALUES (
    1, :lineage_id, :lineage_contract_version, :manifest_format_version,
    :manifest_digest_sha256, :bootstrap_artifact_id, :baseline_id,
    :pre_bootstrap_fingerprint_sha256, :post_bootstrap_fingerprint_sha256,
    'ACTIVE', :created_at_utc
);
-- CLEA-STATEMENT 17 END

-- CLEA-STATEMENT 18 BEGIN: INSERT c1_source_disposition
INSERT INTO c1_source_disposition (
    state_id, disposition, inventory_digest_sha256, baseline_id,
    classified_at_utc, contract_version
) VALUES (
    1, 'NO_LEGACY_SOURCE', :inventory_digest_sha256, :baseline_id,
    :classified_at_utc, 'clea-source-disposition/1'
);
-- CLEA-STATEMENT 18 END

-- CLEA-STATEMENT 19 BEGIN: INSERT c1_source_disposition_history
INSERT INTO c1_source_disposition_history (
    transition_id, from_disposition, to_disposition, inventory_digest_sha256,
    contract_id, operation_id, occurred_at_utc
) VALUES (
    :transition_id, NULL, 'NO_LEGACY_SOURCE', :inventory_digest_sha256,
    'clea-source-disposition/1', :operation_id, :occurred_at_utc
);
-- CLEA-STATEMENT 19 END

-- CLEA-STATEMENT 20 BEGIN: INSERT c1_migration_ledger
INSERT INTO c1_migration_ledger (
    lineage_id, ordinal, artifact_id, artifact_sha256,
    predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256,
    pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc,
    manifest_digest_sha256
) VALUES (
    :lineage_id, 1, :artifact_id, :artifact_sha256,
    NULL, NULL, NULL,
    :pre_fingerprint_sha256, :post_fingerprint_sha256, :applied_at_utc,
    :manifest_digest_sha256
);
-- CLEA-STATEMENT 20 END

-- CLEA-STATEMENT 21 BEGIN: SET PRAGMA user_version
PRAGMA user_version = 1;
-- CLEA-STATEMENT 21 END
