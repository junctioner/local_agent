-- CLEA C1 ordinal 3 process-creation observation SQL artifact
-- Artifact ID: c1_0003_process_creation_observation_v1
-- Predecessor: c1_0002_core_schema_baseline_v1
-- Encoding: UTF-8, no BOM; LF line endings; final LF required.
-- Execution contract:
--   * Execute each numbered section exactly once, S001 through S009.
--   * One BEGIN IMMEDIATE transaction; no executescript() or SQL interpolation.
--   * The caller MUST enable and verify PRAGMA foreign_keys=ON before BEGIN IMMEDIATE.
--   * The caller MUST revalidate the exact ordinal-2 baseline after BEGIN.
--   * Bind all positional parameters exactly as specified by the migration runner.
--   * S001-S002 create the STRICT sequence and observation tables.
--   * S003 creates the required lookup index; S004-S005 install append-only triggers.
--   * S006 adds the nullable audit transaction sequence FK; existing rows remain NULL.
--   * S007 seeds the sequence singleton; S008 appends the ordinal-3 ledger row.
--   * S009 sets PRAGMA user_version=3.
--   * Commit only after exact postconditions and post-fingerprint checks pass.
--   * Artifact SHA-256 is over these exact raw bytes; it is supplied as a bound S008 parameter.
--   * Manifest digest is supplied as a bound S008 parameter; neither digest is embedded here.
--   * This artifact is materialized but NOT authorized for production execution.

-- CLEA-STATEMENT 001 BEGIN: CREATE TABLE process_creation_observation_state
CREATE TABLE process_creation_observation_state (
    singleton       INTEGER PRIMARY KEY CHECK (singleton = 1),
    last_sequence   INTEGER NOT NULL CHECK (last_sequence >= 0)
) STRICT;
-- CLEA-STATEMENT 001 END

-- CLEA-STATEMENT 002 BEGIN: CREATE TABLE process_creation_observations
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
    call_returned_at_utc        TEXT NOT NULL,
    api_returned_success        INTEGER NOT NULL CHECK (api_returned_success IN (0, 1)),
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
            AND api_returned_success = 0
            AND native_error_domain IS NULL
            AND native_error_code IS NULL
        )
    )
) STRICT;
-- CLEA-STATEMENT 002 END

-- CLEA-STATEMENT 003 BEGIN: CREATE INDEX process_creation_observations task attempt
CREATE INDEX idx_process_creation_observations_task_attempt
    ON process_creation_observations(task_id, execution_attempt_id);
-- CLEA-STATEMENT 003 END

-- CLEA-STATEMENT 004 BEGIN: CREATE TRIGGER process_creation_observations_no_update
CREATE TRIGGER process_creation_observations_no_update
BEFORE UPDATE ON process_creation_observations
BEGIN
    SELECT RAISE(ABORT, 'process_creation_observations are immutable');
END;
-- CLEA-STATEMENT 004 END

-- CLEA-STATEMENT 005 BEGIN: CREATE TRIGGER process_creation_observations_no_delete
CREATE TRIGGER process_creation_observations_no_delete
BEFORE DELETE ON process_creation_observations
BEGIN
    SELECT RAISE(ABORT, 'process_creation_observations are immutable');
END;
-- CLEA-STATEMENT 005 END

-- CLEA-STATEMENT 006 BEGIN: ALTER TABLE audit_transactions ADD observation sequence FK
ALTER TABLE audit_transactions
ADD COLUMN process_creation_observation_sequence INTEGER
REFERENCES process_creation_observations(observation_sequence) ON DELETE RESTRICT;
-- CLEA-STATEMENT 006 END

-- CLEA-STATEMENT 007 BEGIN: INSERT process creation observation sequence singleton
INSERT INTO process_creation_observation_state (singleton, last_sequence)
VALUES (1, 0);
-- CLEA-STATEMENT 007 END

-- CLEA-STATEMENT 008 BEGIN: INSERT c1_migration_ledger ordinal 3
INSERT INTO c1_migration_ledger (
    lineage_id, ordinal, artifact_id, artifact_sha256,
    predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256,
    pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc,
    manifest_digest_sha256
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
-- CLEA-STATEMENT 008 END

-- CLEA-STATEMENT 009 BEGIN: PRAGMA user_version=3
PRAGMA user_version=3;
-- CLEA-STATEMENT 009 END
