-- CLEA WP02 v4 candidate: attempt_idempotency_and_audit_schema
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.12-3.15, 4.1, 5.8.
-- Status: CANDIDATE / NOT RELEASED / PARTIAL.
-- Includes source-explicit keys, candidate composite identity FKs, indexes,
-- and four audit immutable triggers with source-specified names/messages.
-- Transaction group runtime validation, Genesis/hash profile initialization,
-- and full audit event ordering remain EventStore/Runner responsibilities.
-- Migration ledger row and PRAGMA user_version=4 belong to the Runner transaction.

CREATE TABLE execution_attempts (
    execution_attempt_id  TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    request_revision      INTEGER NOT NULL,
    authorization_request_id TEXT NOT NULL,
    token_id              TEXT NOT NULL UNIQUE,
    previous_attempt_id   TEXT,
    attempt_no            INTEGER NOT NULL CHECK (attempt_no > 0),
    created_at_utc        TEXT NOT NULL,
    UNIQUE (task_id, attempt_no),
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    UNIQUE (execution_attempt_id, task_id),
    UNIQUE (execution_attempt_id, task_id, request_revision),
    FOREIGN KEY (authorization_request_id, task_id, request_revision)
        REFERENCES authorization_requests(authorization_request_id, task_id, request_revision),
    FOREIGN KEY (token_id, authorization_request_id)
        REFERENCES capability_tokens(token_id, authorization_request_id),
    FOREIGN KEY (previous_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    CHECK (previous_attempt_id IS NULL OR previous_attempt_id <> execution_attempt_id)
) STRICT;

CREATE TABLE idempotency_keys (
    idempotency_key_id    TEXT PRIMARY KEY,
    installation_id       TEXT NOT NULL,
    key_digest            TEXT NOT NULL CHECK (length(key_digest) = 64),
    scope_digest          TEXT NOT NULL CHECK (length(scope_digest) = 64),
    task_id               TEXT NOT NULL,
    execution_attempt_id  TEXT NOT NULL UNIQUE,
    created_at_utc        TEXT NOT NULL,
    UNIQUE (installation_id, key_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id)
) STRICT;

CREATE TABLE audit_transactions (
    transaction_id       TEXT PRIMARY KEY,
    purpose              TEXT NOT NULL,
    expected_event_count INTEGER NOT NULL CHECK (expected_event_count > 0),
    first_sequence       INTEGER NOT NULL CHECK (first_sequence > 0),
    last_sequence        INTEGER NOT NULL CHECK (last_sequence >= first_sequence),
    recorded_at_utc      TEXT NOT NULL,
    CHECK (expected_event_count = last_sequence - first_sequence + 1)
) STRICT;

CREATE TABLE audit_events (
    event_id              TEXT PRIMARY KEY,
    event_type            TEXT NOT NULL,
    event_schema_version  INTEGER NOT NULL CHECK (event_schema_version > 0),
    occurred_at_utc       TEXT NOT NULL,
    recorded_at_utc       TEXT NOT NULL,
    host_session_id       TEXT NOT NULL,
    sequence_no           INTEGER NOT NULL UNIQUE CHECK (sequence_no > 0),
    transaction_id        TEXT NOT NULL,
    transaction_ordinal   INTEGER NOT NULL CHECK (transaction_ordinal > 0),
    task_id               TEXT,
    request_revision      INTEGER,
    authorization_request_id TEXT,
    execution_attempt_id  TEXT,
    actor_type            TEXT NOT NULL,
    actor_id              TEXT NOT NULL,
    source                TEXT NOT NULL,
    outcome               TEXT NOT NULL,
    reason_code           TEXT,
    payload_json          TEXT NOT NULL,
    previous_event_hash   TEXT NOT NULL CHECK (length(previous_event_hash) = 64),
    event_hash            TEXT NOT NULL CHECK (length(event_hash) = 64),
    UNIQUE (transaction_id, transaction_ordinal),
    FOREIGN KEY (transaction_id)
        REFERENCES audit_transactions(transaction_id),
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    CHECK (
        (task_id IS NULL AND request_revision IS NULL)
        OR (task_id IS NOT NULL AND request_revision IS NOT NULL)
    ),
    UNIQUE (event_id, sequence_no),
    UNIQUE (event_id, sequence_no, task_id, request_revision),
    UNIQUE (event_id, sequence_no, authorization_request_id),
    UNIQUE (event_id, sequence_no, execution_attempt_id)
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
BEFORE UPDATE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;

CREATE TRIGGER audit_events_no_delete
BEFORE DELETE ON audit_events
BEGIN
    SELECT RAISE(ABORT, 'audit_events are append-only');
END;

CREATE TRIGGER audit_transactions_no_update
BEFORE UPDATE ON audit_transactions
BEGIN
    SELECT RAISE(ABORT, 'audit_transactions are immutable');
END;

CREATE TRIGGER audit_transactions_no_delete
BEFORE DELETE ON audit_transactions
BEGIN
    SELECT RAISE(ABORT, 'audit_transactions are immutable');
END;
