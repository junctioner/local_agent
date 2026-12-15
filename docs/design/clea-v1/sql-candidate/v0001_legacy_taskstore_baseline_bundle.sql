-- CLEA WP02 v1 legacy TaskStore v0 bundle.
-- Execute only after the MigrationRunner has verified the exact legacy source
-- fingerprint a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5.
-- The rename operations and WP02 v1 baseline/Genesis-profile initialization
-- are one artifact and must run in one BEGIN IMMEDIATE transaction.
-- Unknown or partial source schemas fail closed before this artifact is opened.

-- CLEA WP02 v1 legacy-source preparation candidate.
-- Run ONLY after MigrationRunner proves the exact supported legacy TaskStore
-- source fingerprint: a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5.
-- This file is not valid for empty/v0 or unknown schemas.
-- PRAGMA foreign_keys=ON must be set before BEGIN IMMEDIATE.
-- All three renames are part of the same v1 transaction as v1 baseline DDL,
-- ledger insertion, user_version update and target fingerprint verification.
-- The legacy task_results FK must follow tasks -> legacy_tasks after rename.

ALTER TABLE tasks RENAME TO legacy_tasks;
ALTER TABLE task_conflicts RENAME TO legacy_task_conflicts;
ALTER TABLE task_results RENAME TO legacy_task_results;


-- End legacy source preparation; begin the shared WP02 v1 baseline.
-- CLEA WP02 v1 candidate: baseline_core_schema
-- Schema family: CLEA WP02 22-table model (not the historical Fresh-only schema family).
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.1-3.7, 4.1.
-- Status: CANDIDATE / NOT RELEASED / NOT COMPLETE.
-- SQLite target: >= 3.37.0; exact 3.37.0 full migration execution is pending.
--
-- This file contains source-explicit v1 tables/index, candidate guards
-- TRG-001..008 and TRG-031..032, plus Host-bound Fresh Init Genesis/profile
-- metadata. Diagnostic identifiers remain proposal-level, not a released API.
--
-- Execution:
--   ConnectionFactory MUST enable PRAGMA foreign_keys=ON before BEGIN IMMEDIATE.
--   MigrationRunner executes statements individually in one transaction.
--   Do not use sqlite3.executescript() inside an already-open transaction.
--   Migration ledger row and PRAGMA user_version=1 are Runner responsibilities
--   and MUST be committed atomically with this DDL.
--
-- Known forward reference:
--   results/evidence reference execution_attempts, which is created in v4.
--   v1-v3 MUST NOT open canonical result/evidence write paths. The behavior
--   is deliberately tested on exact SQLite 3.37.0 after v4 creates the parent.
--
-- Deliberately application-layer:
--   JSON/JCS, UUID syntax, UTC calendar validity, digest cryptographic validity,
--   evidence trust and semantic payload validation.

CREATE TABLE schema_migrations (
    version          INTEGER PRIMARY KEY CHECK (version > 0),
    name             TEXT NOT NULL UNIQUE,
    checksum_sha256  TEXT NOT NULL CHECK (length(checksum_sha256) = 64),
    applied_at_utc   TEXT NOT NULL,
    execution_ms     INTEGER NOT NULL CHECK (execution_ms >= 0),
    source_schema    TEXT NOT NULL
) STRICT;

CREATE TABLE installation_metadata (
    key             TEXT PRIMARY KEY,
    value           TEXT NOT NULL,
    updated_at_utc  TEXT NOT NULL
) STRICT;

CREATE TABLE tasks (
    task_id          TEXT PRIMARY KEY,
    current_revision INTEGER NOT NULL CHECK (current_revision > 0),
    created_at_utc   TEXT NOT NULL,
    updated_at_utc   TEXT NOT NULL,
    FOREIGN KEY (task_id, current_revision)
        REFERENCES task_revisions(task_id, request_revision)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;

CREATE TABLE task_revisions (
    task_id               TEXT NOT NULL,
    request_revision      INTEGER NOT NULL CHECK (request_revision > 0),
    task_digest           TEXT NOT NULL CHECK (length(task_digest) = 64),
    canonical_payload_json TEXT NOT NULL,
    schema_version        TEXT NOT NULL,
    source_type           TEXT NOT NULL CHECK (
        source_type IN ('extension_request', 'host_import', 'legacy_migration')
    ),
    created_at_utc        TEXT NOT NULL,
    PRIMARY KEY (task_id, request_revision),
    UNIQUE (task_id, task_digest),
    UNIQUE (task_id, request_revision, task_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;

CREATE TABLE task_conflicts (
    conflict_id        TEXT PRIMARY KEY,
    task_id            TEXT NOT NULL,
    request_id         TEXT,
    legacy_conflict_key TEXT UNIQUE,
    existing_digest    TEXT NOT NULL CHECK (length(existing_digest) = 64),
    incoming_digest    TEXT NOT NULL CHECK (length(incoming_digest) = 64),
    detected_at_utc    TEXT NOT NULL,
    reason_code        TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;

CREATE TABLE results (
    result_id          TEXT PRIMARY KEY,
    task_id            TEXT NOT NULL,
    execution_attempt_id TEXT,
    source_type        TEXT NOT NULL CHECK (
        source_type IN ('host_internal', 'mock', 'executor_observation', 'imported', 'unknown')
    ),
    result_kind        TEXT NOT NULL,
    payload_json       TEXT NOT NULL,
    payload_digest     TEXT NOT NULL CHECK (length(payload_digest) = 64),
    execution_verified INTEGER NOT NULL CHECK (execution_verified IN (0, 1)),
    mock_only          INTEGER NOT NULL CHECK (mock_only IN (0, 1)),
    recorded_at_utc    TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    CHECK (
        source_type NOT IN ('mock', 'imported', 'host_internal', 'unknown')
        OR execution_verified = 0
    ),
    CHECK (
        (source_type = 'mock' AND mock_only = 1)
        OR (source_type <> 'mock' AND mock_only = 0)
    ),
    CHECK (
        (source_type = 'executor_observation' AND execution_attempt_id IS NOT NULL)
        OR (source_type <> 'executor_observation')
    ),
    CHECK (
        (source_type = 'mock' AND execution_attempt_id IS NULL)
        OR (source_type <> 'mock')
    )
) STRICT;

CREATE TABLE evidence (
    evidence_id          TEXT PRIMARY KEY,
    task_id              TEXT,
    execution_attempt_id TEXT,
    result_id            TEXT,
    evidence_type        TEXT NOT NULL,
    source_type          TEXT NOT NULL,
    content_digest       TEXT NOT NULL CHECK (length(content_digest) = 64),
    storage_ref          TEXT,
    recorded_at_utc      TEXT NOT NULL,
    UNIQUE (evidence_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    FOREIGN KEY (result_id) REFERENCES results(result_id)
) STRICT;

CREATE INDEX idx_results_task_recorded
    ON results(task_id, recorded_at_utc);


-- Candidate trigger bodies follow the WP02 trigger catalog TRG-001..008.
-- Error identifiers are proposed stable diagnostics, not a released API.
CREATE TRIGGER clea_task_revisions_no_update
BEFORE UPDATE ON task_revisions
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_task_revisions_no_delete
BEFORE DELETE ON task_revisions
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_task_conflicts_no_update
BEFORE UPDATE ON task_conflicts
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_task_conflicts_no_delete
BEFORE DELETE ON task_conflicts
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

-- Temporary v1 UPDATE guard; v6 must atomically replace this exact trigger
-- with results_attempt_binding_update_guard after its binding preflight.
CREATE TRIGGER clea_results_no_update_v1
BEFORE UPDATE ON results
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_results_no_delete_v1
BEFORE DELETE ON results
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_evidence_no_update
BEFORE UPDATE ON evidence
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_evidence_no_delete
BEFORE DELETE ON evidence
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;


-- Fresh installation metadata initialization. The trusted MigrationRunner
-- supplies installation_id and UTC timestamps as bound parameters in the same
-- v1 transaction as schema DDL, ledger insertion and user_version update.
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES
    ('installation_id', :installation_id, :applied_at_utc),
    ('database_created_at_utc', :database_created_at_utc, :applied_at_utc),
    ('schema_format_version', '1', :applied_at_utc),
    ('genesis_version', 'clea-audit-genesis-v1', :applied_at_utc),
    ('last_event_sequence', '0', :applied_at_utc),
    ('last_event_hash', '6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8', :applied_at_utc),
    ('canonicalization_version', 'clea-event-jcs-v1', :applied_at_utc),
    ('hash_algorithm_version', 'clea-event-hash-v1', :applied_at_utc),
    ('audit_hash_profile_range:0000000000000000001',
     '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
     :applied_at_utc);

-- Genesis identity and hash-profile range rows are append-only. The current
-- profile pointer and ledger head remain updateable by the controlled Runner/
-- EventStore UoW according to WP03.
CREATE TRIGGER clea_installation_metadata_profile_no_update
BEFORE UPDATE ON installation_metadata
WHEN
       OLD.key = 'genesis_version'
    OR NEW.key = 'genesis_version'
    OR OLD.key GLOB 'audit_hash_profile_range:*'
    OR NEW.key GLOB 'audit_hash_profile_range:*'
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_METADATA_001');
END;

CREATE TRIGGER clea_installation_metadata_profile_no_delete
BEFORE DELETE ON installation_metadata
WHEN
       OLD.key = 'genesis_version'
    OR OLD.key GLOB 'audit_hash_profile_range:*'
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_METADATA_002');
END;

