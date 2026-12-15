-- CLEA WP02 v5 candidate: state_projection_and_recovery_schema
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.16-3.22.
-- Status: CANDIDATE / NOT RELEASED / PARTIAL.
-- Recovery Session status CHECK/transition rules are intentionally absent
-- because BLOCKED/ABANDONED field semantics are not reconciled. Recovery
-- Observation append-only candidate guards TRG-025..026 are included.
-- Task/auth/attempt Projection checkpoints bind event, sequence and object via
-- composite FKs. Result/Evidence payload object identity remains Reducer work.
-- Migration ledger row and PRAGMA user_version=5 belong to the Runner transaction.

CREATE TABLE task_state_projection (
    task_id          TEXT PRIMARY KEY,
    request_revision INTEGER NOT NULL,
    task_state       TEXT NOT NULL,
    last_event_id    TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc   TEXT NOT NULL,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (last_event_id, last_sequence_no, task_id, request_revision)
        REFERENCES audit_events(event_id, sequence_no, task_id, request_revision)
) STRICT;

CREATE TABLE authorization_state_projection (
    authorization_request_id TEXT PRIMARY KEY,
    authorization_state      TEXT NOT NULL,
    token_state              TEXT,
    last_event_id            TEXT NOT NULL,
    last_sequence_no         INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc           TEXT NOT NULL,
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (last_event_id, last_sequence_no, authorization_request_id)
        REFERENCES audit_events(event_id, sequence_no, authorization_request_id)
) STRICT;

CREATE TABLE attempt_state_projection (
    execution_attempt_id TEXT PRIMARY KEY,
    attempt_state         TEXT NOT NULL,
    last_event_id         TEXT NOT NULL,
    last_sequence_no      INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc        TEXT NOT NULL,
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (last_event_id, last_sequence_no, execution_attempt_id)
        REFERENCES audit_events(event_id, sequence_no, execution_attempt_id)
) STRICT;

CREATE TABLE result_state_projection (
    result_id          TEXT PRIMARY KEY,
    verification_state TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id      TEXT NOT NULL,
    last_sequence_no   INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc     TEXT NOT NULL,
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    FOREIGN KEY (last_event_id, last_sequence_no)
        REFERENCES audit_events(event_id, sequence_no)
) STRICT;

CREATE TABLE evidence_state_projection (
    evidence_id        TEXT PRIMARY KEY,
    verification_state TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id      TEXT NOT NULL,
    last_sequence_no   INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc     TEXT NOT NULL,
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id),
    FOREIGN KEY (last_event_id, last_sequence_no)
        REFERENCES audit_events(event_id, sequence_no)
) STRICT;

CREATE TABLE recovery_sessions (
    recovery_session_id TEXT PRIMARY KEY,
    host_session_id     TEXT NOT NULL,
    trigger             TEXT NOT NULL,
    status              TEXT NOT NULL,
    started_at_utc      TEXT NOT NULL,
    completed_at_utc    TEXT,
    classification_digest TEXT
) STRICT;

CREATE TABLE recovery_observations (
    observation_id       TEXT PRIMARY KEY,
    recovery_session_id  TEXT NOT NULL,
    task_id              TEXT,
    execution_attempt_id TEXT,
    evidence_id          TEXT NOT NULL,
    observation_type     TEXT NOT NULL,
    observation_json     TEXT NOT NULL,
    recorded_at_utc      TEXT NOT NULL,
    FOREIGN KEY (recovery_session_id)
        REFERENCES recovery_sessions(recovery_session_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id),
    FOREIGN KEY (evidence_id, task_id)
        REFERENCES evidence(evidence_id, task_id)
) STRICT;


-- Candidate trigger bodies follow WP02 trigger catalog TRG-025..026.
CREATE TRIGGER clea_recovery_observations_no_update
BEFORE UPDATE ON recovery_observations
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_recovery_observations_no_delete
BEFORE DELETE ON recovery_observations
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;
