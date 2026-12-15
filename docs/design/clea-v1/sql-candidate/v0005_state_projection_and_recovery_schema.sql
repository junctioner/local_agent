-- CLEA WP02 v5 candidate: state_projection_and_recovery_schema
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.16-3.22.
-- Status: CANDIDATE / NOT RELEASED / PARTIAL.
-- Recovery Session status/field CHECKs and nine-edge state guards are included
-- from the authoritative WP03 traceability plus the consolidated state-machine
-- proposal. Recovery Observation append-only guards TRG-025..026 are included.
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
    trigger             TEXT NOT NULL CHECK (
        trigger IN (
            'host_startup', 'session_restart', 'commit_uncertain',
            'integrity_check_failure', 'manual_request', 'unknown_attempt'
        )
    ),
    status              TEXT NOT NULL CHECK (
        status IN ('CREATED', 'SCANNING', 'CLASSIFYING', 'COMPLETED', 'BLOCKED', 'ABANDONED')
    ),
    started_at_utc      TEXT NOT NULL,
    completed_at_utc    TEXT,
    classification_digest TEXT,
    CHECK (
        (
            status IN ('CREATED', 'SCANNING', 'CLASSIFYING')
            AND completed_at_utc IS NULL
            AND classification_digest IS NULL
        )
        OR (
            status = 'COMPLETED'
            AND completed_at_utc IS NOT NULL
            AND classification_digest IS NOT NULL
        )
        OR (
            status IN ('BLOCKED', 'ABANDONED')
            AND completed_at_utc IS NOT NULL
            AND classification_digest IS NULL
        )
    )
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


-- Recovery Session identity/state guards follow the authoritative WP03
-- state values and the nine-edge consolidated WP02 proposal.
CREATE TRIGGER clea_recovery_sessions_identity_immutable
BEFORE UPDATE ON recovery_sessions
WHEN
       NEW.recovery_session_id IS NOT OLD.recovery_session_id
    OR NEW.host_session_id IS NOT OLD.host_session_id
    OR NEW.trigger IS NOT OLD.trigger
    OR NEW.started_at_utc IS NOT OLD.started_at_utc
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_RECOVERY_001');
END;

CREATE TRIGGER clea_recovery_sessions_state_transition
BEFORE UPDATE ON recovery_sessions
WHEN
    (
        NEW.status <> OLD.status
        AND NOT (
            (OLD.status = 'CREATED' AND NEW.status IN ('SCANNING', 'BLOCKED', 'ABANDONED'))
            OR (OLD.status = 'SCANNING' AND NEW.status IN ('CLASSIFYING', 'BLOCKED', 'ABANDONED'))
            OR (OLD.status = 'CLASSIFYING' AND NEW.status IN ('COMPLETED', 'BLOCKED', 'ABANDONED'))
        )
    )
    OR (
        OLD.completed_at_utc IS NOT NULL
        AND (
            NEW.completed_at_utc IS NOT OLD.completed_at_utc
            OR NEW.classification_digest IS NOT OLD.classification_digest
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_RECOVERY_002');
END;

CREATE TRIGGER clea_recovery_sessions_no_delete
BEFORE DELETE ON recovery_sessions
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_RECOVERY_003');
END;
