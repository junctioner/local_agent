-- CLEA current schema, fresh-install only.
-- Derived from docs/M2.9.2 §4 and §5; no migration ledger or upgrade path.
CREATE TABLE installation_metadata (
    key                 TEXT PRIMARY KEY,
    value               TEXT NOT NULL,
    updated_at_utc      TEXT NOT NULL
) STRICT;

CREATE TABLE tasks (
    task_id                 TEXT PRIMARY KEY,
    current_revision        INTEGER NOT NULL CHECK (current_revision > 0),
    created_at_utc          TEXT NOT NULL,
    updated_at_utc          TEXT NOT NULL,
    FOREIGN KEY (task_id, current_revision)
        REFERENCES task_revisions(task_id, request_revision)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;

CREATE TABLE task_revisions (
    task_id                 TEXT NOT NULL,
    request_revision        INTEGER NOT NULL CHECK (request_revision > 0),
    task_digest             TEXT NOT NULL CHECK (length(task_digest) = 64),
    canonical_payload_json  TEXT NOT NULL,
    schema_version          TEXT NOT NULL,
    source_type             TEXT NOT NULL CHECK (
        source_type IN ('extension_request', 'host_import', 'legacy_migration')
    ),
    created_at_utc          TEXT NOT NULL,
    PRIMARY KEY (task_id, request_revision),
    UNIQUE (task_id, task_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;

CREATE TABLE task_conflicts (
    conflict_id             TEXT PRIMARY KEY,
    task_id                 TEXT NOT NULL,
    request_id              TEXT,
    legacy_conflict_key     TEXT UNIQUE,
    existing_digest         TEXT NOT NULL CHECK (length(existing_digest) = 64),
    incoming_digest         TEXT NOT NULL CHECK (length(incoming_digest) = 64),
    detected_at_utc         TEXT NOT NULL,
    reason_code             TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;

CREATE TABLE authorization_requests (
    authorization_request_id TEXT PRIMARY KEY,
    task_id                  TEXT NOT NULL,
    request_revision         INTEGER NOT NULL,
    task_digest              TEXT NOT NULL CHECK (length(task_digest) = 64),
    policy_version           TEXT NOT NULL,
    risk_level               TEXT NOT NULL,
    confirmation_level       TEXT NOT NULL,
    created_at_utc           TEXT NOT NULL,
    expires_at_utc           TEXT,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision)
) STRICT;

CREATE TABLE risk_notice_snapshots (
    risk_notice_snapshot_id  TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL,
    challenge_id             TEXT NOT NULL,
    schema_version           TEXT NOT NULL,
    template_version         TEXT NOT NULL,
    locale                   TEXT NOT NULL,
    canonical_json           TEXT NOT NULL,
    digest_sha256            TEXT NOT NULL CHECK (length(digest_sha256) = 64),
    created_at_utc           TEXT NOT NULL,
    UNIQUE (authorization_request_id, challenge_id),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id)
) STRICT;

CREATE TABLE confirmation_views (
    confirmation_view_id     TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL,
    challenge_id             TEXT NOT NULL,
    source_risk_snapshot_id  TEXT,
    schema_version           TEXT NOT NULL,
    template_version         TEXT NOT NULL,
    locale                   TEXT NOT NULL,
    canonical_json           TEXT NOT NULL,
    digest_sha256            TEXT NOT NULL CHECK (length(digest_sha256) = 64),
    created_at_utc           TEXT NOT NULL,
    UNIQUE (authorization_request_id, challenge_id),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (source_risk_snapshot_id)
        REFERENCES risk_notice_snapshots(risk_notice_snapshot_id)
) STRICT;

CREATE TABLE capability_tokens (
    token_id                  TEXT PRIMARY KEY,
    authorization_request_id  TEXT NOT NULL UNIQUE,
    token_hash                TEXT NOT NULL UNIQUE CHECK (length(token_hash) = 64),
    token_state               TEXT NOT NULL CHECK (
        token_state IN ('ISSUED', 'CONSUMED', 'EXPIRED', 'REVOKED')
    ),
    task_digest               TEXT NOT NULL CHECK (length(task_digest) = 64),
    resource_digest           TEXT NOT NULL CHECK (length(resource_digest) = 64),
    policy_version            TEXT NOT NULL,
    issued_at_utc             TEXT NOT NULL,
    expires_at_utc            TEXT NOT NULL,
    consumed_at_utc           TEXT,
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    CHECK (
        (token_state = 'CONSUMED' AND consumed_at_utc IS NOT NULL)
        OR (token_state <> 'CONSUMED' AND consumed_at_utc IS NULL)
    )
) STRICT;

CREATE TABLE execution_attempts (
    execution_attempt_id      TEXT PRIMARY KEY,
    task_id                   TEXT NOT NULL,
    request_revision          INTEGER NOT NULL,
    authorization_request_id  TEXT NOT NULL,
    token_id                  TEXT NOT NULL UNIQUE,
    previous_attempt_id       TEXT,
    attempt_no                INTEGER NOT NULL CHECK (attempt_no > 0),
    created_at_utc             TEXT NOT NULL,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (token_id) REFERENCES capability_tokens(token_id),
    FOREIGN KEY (previous_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    UNIQUE (task_id, attempt_no)
) STRICT;

CREATE TABLE idempotency_keys (
    idempotency_key_id        TEXT PRIMARY KEY,
    installation_id           TEXT NOT NULL,
    key_digest                TEXT NOT NULL CHECK (length(key_digest) = 64),
    scope_digest              TEXT NOT NULL CHECK (length(scope_digest) = 64),
    task_id                   TEXT NOT NULL,
    execution_attempt_id      TEXT NOT NULL UNIQUE,
    created_at_utc             TEXT NOT NULL,
    UNIQUE (installation_id, key_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id)
) STRICT;

CREATE TABLE audit_transactions (
    transaction_id           TEXT PRIMARY KEY,
    purpose                  TEXT NOT NULL,
    expected_event_count     INTEGER NOT NULL CHECK (expected_event_count > 0),
    first_sequence           INTEGER NOT NULL CHECK (first_sequence > 0),
    last_sequence            INTEGER NOT NULL CHECK (last_sequence >= first_sequence),
    recorded_at_utc          TEXT NOT NULL,
    CHECK (expected_event_count = last_sequence - first_sequence + 1)
) STRICT;

CREATE TABLE audit_events (
    event_id                  TEXT PRIMARY KEY,
    event_type                TEXT NOT NULL,
    event_schema_version      INTEGER NOT NULL CHECK (event_schema_version > 0),
    occurred_at_utc           TEXT NOT NULL,
    recorded_at_utc           TEXT NOT NULL,
    host_session_id           TEXT NOT NULL,
    sequence_no               INTEGER NOT NULL UNIQUE CHECK (sequence_no > 0),
    transaction_id            TEXT NOT NULL,
    transaction_ordinal       INTEGER NOT NULL CHECK (transaction_ordinal > 0),
    task_id                   TEXT,
    request_revision          INTEGER,
    authorization_request_id  TEXT,
    execution_attempt_id      TEXT,
    actor_type                TEXT NOT NULL,
    actor_id                  TEXT NOT NULL,
    source                    TEXT NOT NULL,
    outcome                   TEXT NOT NULL,
    reason_code               TEXT,
    payload_json              TEXT NOT NULL,
    previous_event_hash       TEXT NOT NULL CHECK (length(previous_event_hash) = 64),
    event_hash                TEXT NOT NULL CHECK (length(event_hash) = 64),
    UNIQUE (transaction_id, transaction_ordinal),
    FOREIGN KEY (transaction_id)
        REFERENCES audit_transactions(transaction_id),
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id)
) STRICT;

CREATE INDEX idx_audit_events_task_sequence
    ON audit_events(task_id, sequence_no);
CREATE INDEX idx_audit_events_auth_sequence
    ON audit_events(authorization_request_id, sequence_no);
CREATE INDEX idx_audit_events_attempt_sequence
    ON audit_events(execution_attempt_id, sequence_no);
CREATE INDEX idx_audit_events_type_sequence
    ON audit_events(event_type, sequence_no);

CREATE TRIGGER audit_events_no_update
BEFORE UPDATE ON audit_events BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;
CREATE TRIGGER audit_events_no_delete
BEFORE DELETE ON audit_events BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;
CREATE TRIGGER audit_transactions_no_update
BEFORE UPDATE ON audit_transactions BEGIN
    SELECT RAISE(ABORT, 'audit_transactions are immutable');
END;
CREATE TRIGGER audit_transactions_no_delete
BEFORE DELETE ON audit_transactions BEGIN
    SELECT RAISE(ABORT, 'audit_transactions are immutable');
END;

CREATE TABLE task_state_projection (
    task_id                  TEXT PRIMARY KEY,
    request_revision         INTEGER NOT NULL,
    task_state               TEXT NOT NULL,
    last_event_id            TEXT NOT NULL,
    last_sequence_no         INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc           TEXT NOT NULL,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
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
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;

CREATE TABLE attempt_state_projection (
    execution_attempt_id     TEXT PRIMARY KEY,
    attempt_state            TEXT NOT NULL,
    last_event_id            TEXT NOT NULL,
    last_sequence_no         INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc           TEXT NOT NULL,
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;

CREATE TABLE result_state_projection (
    result_id                 TEXT PRIMARY KEY,
    verification_state        TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id             TEXT NOT NULL,
    last_sequence_no          INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc            TEXT NOT NULL,
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;

CREATE TABLE evidence_state_projection (
    evidence_id               TEXT PRIMARY KEY,
    verification_state        TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id             TEXT NOT NULL,
    last_sequence_no          INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc            TEXT NOT NULL,
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;

CREATE TABLE results (
    result_id                 TEXT PRIMARY KEY,
    task_id                   TEXT NOT NULL,
    execution_attempt_id      TEXT,
    source_type               TEXT NOT NULL CHECK (
        source_type IN ('host_internal', 'mock', 'executor_observation', 'imported', 'unknown')
    ),
    result_kind               TEXT NOT NULL,
    payload_json              TEXT NOT NULL,
    payload_digest            TEXT NOT NULL CHECK (length(payload_digest) = 64),
    execution_verified        INTEGER NOT NULL CHECK (execution_verified IN (0, 1)),
    mock_only                 INTEGER NOT NULL CHECK (mock_only IN (0, 1)),
    recorded_at_utc           TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    CHECK (
        (source_type IN ('mock', 'imported', 'host_internal', 'unknown')
            AND execution_verified = 0)
        OR source_type = 'executor_observation'
    ),
    CHECK (
        (source_type = 'mock' AND mock_only = 1)
        OR (source_type <> 'mock' AND mock_only = 0)
    ),
    CHECK (source_type <> 'executor_observation' OR execution_attempt_id IS NOT NULL),
    CHECK (source_type <> 'mock' OR execution_attempt_id IS NULL)
) STRICT;

CREATE INDEX idx_results_task_recorded
    ON results(task_id, recorded_at_utc);

CREATE TABLE evidence (
    evidence_id               TEXT PRIMARY KEY,
    task_id                   TEXT,
    execution_attempt_id      TEXT,
    result_id                 TEXT,
    evidence_type             TEXT NOT NULL,
    source_type               TEXT NOT NULL,
    content_digest            TEXT NOT NULL CHECK (length(content_digest) = 64),
    storage_ref               TEXT,
    recorded_at_utc           TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (result_id) REFERENCES results(result_id)
) STRICT;

CREATE TABLE recovery_sessions (
    recovery_session_id       TEXT PRIMARY KEY,
    host_session_id           TEXT NOT NULL,
    trigger                   TEXT NOT NULL,
    status                    TEXT NOT NULL,
    started_at_utc            TEXT NOT NULL,
    completed_at_utc          TEXT,
    classification_digest     TEXT
) STRICT;

CREATE TABLE recovery_observations (
    observation_id             TEXT PRIMARY KEY,
    recovery_session_id        TEXT NOT NULL,
    task_id                    TEXT,
    execution_attempt_id       TEXT,
    evidence_id                TEXT,
    observation_type           TEXT NOT NULL,
    observation_json           TEXT NOT NULL,
    recorded_at_utc            TEXT NOT NULL,
    FOREIGN KEY (recovery_session_id)
        REFERENCES recovery_sessions(recovery_session_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id)
) STRICT;

CREATE INDEX idx_task_revisions_task_revision
    ON task_revisions(task_id, request_revision DESC);
CREATE INDEX idx_authorization_requests_task_created
    ON authorization_requests(task_id, created_at_utc);
CREATE INDEX idx_capability_tokens_state_expiry
    ON capability_tokens(token_state, expires_at_utc);
CREATE INDEX idx_execution_attempts_task_attempt
    ON execution_attempts(task_id, attempt_no);
CREATE INDEX idx_execution_attempts_authorization
    ON execution_attempts(authorization_request_id);
CREATE INDEX idx_idempotency_keys_task_created
    ON idempotency_keys(task_id, created_at_utc);
CREATE INDEX idx_evidence_attempt_recorded
    ON evidence(execution_attempt_id, recorded_at_utc);
CREATE INDEX idx_recovery_observations_session_recorded
    ON recovery_observations(recovery_session_id, recorded_at_utc);

CREATE TRIGGER task_revisions_no_update BEFORE UPDATE ON task_revisions BEGIN SELECT RAISE(ABORT, 'task_revisions are immutable'); END;
CREATE TRIGGER task_revisions_no_delete BEFORE DELETE ON task_revisions BEGIN SELECT RAISE(ABORT, 'task_revisions are immutable'); END;

CREATE TRIGGER task_conflicts_no_update BEFORE UPDATE ON task_conflicts BEGIN SELECT RAISE(ABORT, 'task_conflicts are immutable'); END;
CREATE TRIGGER task_conflicts_no_delete BEFORE DELETE ON task_conflicts BEGIN SELECT RAISE(ABORT, 'task_conflicts are immutable'); END;

CREATE TRIGGER risk_notice_snapshots_no_update BEFORE UPDATE ON risk_notice_snapshots BEGIN SELECT RAISE(ABORT, 'risk_notice_snapshots are immutable'); END;
CREATE TRIGGER risk_notice_snapshots_no_delete BEFORE DELETE ON risk_notice_snapshots BEGIN SELECT RAISE(ABORT, 'risk_notice_snapshots are immutable'); END;

CREATE TRIGGER confirmation_views_no_update BEFORE UPDATE ON confirmation_views BEGIN SELECT RAISE(ABORT, 'confirmation_views are immutable'); END;
CREATE TRIGGER confirmation_views_no_delete BEFORE DELETE ON confirmation_views BEGIN SELECT RAISE(ABORT, 'confirmation_views are immutable'); END;

CREATE TRIGGER execution_attempts_no_update BEFORE UPDATE ON execution_attempts BEGIN SELECT RAISE(ABORT, 'execution_attempts are immutable'); END;
CREATE TRIGGER execution_attempts_no_delete BEFORE DELETE ON execution_attempts BEGIN SELECT RAISE(ABORT, 'execution_attempts are immutable'); END;

CREATE TRIGGER idempotency_keys_no_update BEFORE UPDATE ON idempotency_keys BEGIN SELECT RAISE(ABORT, 'idempotency_keys are immutable'); END;
CREATE TRIGGER idempotency_keys_no_delete BEFORE DELETE ON idempotency_keys BEGIN SELECT RAISE(ABORT, 'idempotency_keys are immutable'); END;

CREATE TRIGGER results_no_update BEFORE UPDATE ON results BEGIN SELECT RAISE(ABORT, 'results are immutable'); END;
CREATE TRIGGER results_no_delete BEFORE DELETE ON results BEGIN SELECT RAISE(ABORT, 'results are immutable'); END;

CREATE TRIGGER evidence_no_update BEFORE UPDATE ON evidence BEGIN SELECT RAISE(ABORT, 'evidence are immutable'); END;
CREATE TRIGGER evidence_no_delete BEFORE DELETE ON evidence BEGIN SELECT RAISE(ABORT, 'evidence are immutable'); END;

CREATE TRIGGER recovery_observations_no_update BEFORE UPDATE ON recovery_observations BEGIN SELECT RAISE(ABORT, 'recovery_observations are immutable'); END;
CREATE TRIGGER recovery_observations_no_delete BEFORE DELETE ON recovery_observations BEGIN SELECT RAISE(ABORT, 'recovery_observations are immutable'); END;

CREATE TRIGGER capability_tokens_no_delete
BEFORE DELETE ON capability_tokens BEGIN
    SELECT RAISE(ABORT, 'capability_tokens cannot be deleted');
END;
CREATE TRIGGER capability_tokens_immutable_fields
BEFORE UPDATE OF token_id, authorization_request_id, token_hash, task_digest,
                 resource_digest, policy_version, issued_at_utc, expires_at_utc
ON capability_tokens BEGIN
    SELECT RAISE(ABORT, 'capability token identity fields are immutable');
END;
