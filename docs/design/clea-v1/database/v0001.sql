-- CLEA Fresh-only SQLite baseline schema
-- Artifact: v0001.sql
-- Authoritative design: SQLITE-AUTHORITATIVE-BASELINE.md
-- Requires SQLite >= 3.37.0 (candidate DDL execution verified on exact 3.37.0;
-- production ConnectionFactory/MigrationRunner/Fresh Init integration remains pending).
-- Status: candidate DDL; not yet a released Migration artifact.
-- Validation performed with SQLite 3.46.1 only.
-- Connection contract: ConnectionFactory MUST enable and verify foreign_keys=1
-- before any transaction. This DDL intentionally contains no connection PRAGMAs.
-- MigrationRunner executes each statement transactionally (do not use Python
-- sqlite3.executescript inside the transaction because it commits implicitly).
-- Scope: schema objects only. Fresh Init data (SYSTEM_GENESIS,
-- installation_metadata, schema_migrations v1 and PRAGMA user_version=1)
-- must be inserted by the Migration Runner in the same transaction.
-- schema_migrations.source_schema stores the pre-migration Schema Fingerprint
-- defined by SQLITE-AUTHORITATIVE-BASELINE.md; source_schema_kind belongs to
-- the Migration Manifest and is not stored in this column.
-- JSON/JCS, UUID syntax, UTC calendar validity and cryptographic digests
-- are additionally validated by the application layer.

CREATE TABLE installation_metadata (
    singleton_id          INTEGER PRIMARY KEY CHECK (singleton_id = 1),
    installation_id       TEXT NOT NULL UNIQUE,
    database_id            TEXT NOT NULL UNIQUE,
    created_at_utc         TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    last_event_sequence   INTEGER NOT NULL CHECK (last_event_sequence >= 1),
    last_event_hash       TEXT NOT NULL CHECK (
        length(last_event_hash) = 64 AND last_event_hash NOT GLOB '*[^0-9a-f]*'
    ),
    baseline_id           TEXT NOT NULL,
    metadata_version      INTEGER NOT NULL CHECK (metadata_version > 0)
) STRICT;

CREATE TABLE schema_migrations (
    version               INTEGER PRIMARY KEY CHECK (version > 0),
    name                  TEXT NOT NULL UNIQUE,
    checksum_sha256       TEXT NOT NULL CHECK (
        length(checksum_sha256) = 64 AND checksum_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    applied_at_utc        TEXT NOT NULL CHECK (
        length(applied_at_utc) = 24
        AND applied_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    execution_ms          INTEGER NOT NULL CHECK (execution_ms >= 0),
    source_schema         TEXT NOT NULL CHECK (
        length(source_schema) = 64 AND source_schema NOT GLOB '*[^0-9a-f]*'
    )
) STRICT;

CREATE TABLE tasks (
    task_id               TEXT PRIMARY KEY,
    request_id            TEXT NOT NULL UNIQUE,
    payload_sha256        TEXT NOT NULL CHECK (
        length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    operation_id          TEXT NOT NULL,
    status                TEXT NOT NULL CHECK (status IN (
        'RECEIVED','PENDING_AUTHORIZATION','AUTHORIZED','QUEUED','RUNNING',
        'CANCEL_REQUESTED','SUCCEEDED','FAILED','CANCELLED','REJECTED',
        'RECOVERY_REQUIRED'
    )),
    priority              INTEGER NOT NULL DEFAULT 0 CHECK (priority BETWEEN 0 AND 100),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    updated_at_utc        TEXT NOT NULL CHECK (
        length(updated_at_utc) = 24
        AND updated_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    authorized_at_utc     TEXT,
    started_at_utc        TEXT,
    completed_at_utc      TEXT,
    last_event_sequence   INTEGER NOT NULL CHECK (last_event_sequence >= 1),
    failure_code          TEXT,
    UNIQUE (task_id, request_id),
    CHECK (authorized_at_utc IS NULL OR (
        length(authorized_at_utc) = 24
        AND authorized_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (started_at_utc IS NULL OR (
        length(started_at_utc) = 24
        AND started_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (completed_at_utc IS NULL OR (
        length(completed_at_utc) = 24
        AND completed_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE authorization_decisions (
    authorization_id      TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    decision              TEXT NOT NULL CHECK (decision IN ('ALLOWED','DENIED')),
    policy_id             TEXT NOT NULL,
    policy_version        INTEGER NOT NULL CHECK (policy_version > 0),
    operation_id          TEXT NOT NULL,
    resource_scope_json   TEXT NOT NULL,
    request_digest        TEXT NOT NULL CHECK (
        length(request_digest) = 64 AND request_digest NOT GLOB '*[^0-9a-f]*'
    ),
    decided_at_utc        TEXT NOT NULL CHECK (
        length(decided_at_utc) = 24
        AND decided_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    expires_at_utc        TEXT,
    reason_code           TEXT,
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    UNIQUE (authorization_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    CHECK (expires_at_utc IS NULL OR (
        length(expires_at_utc) = 24
        AND expires_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE ingress_receipts (
    receipt_id            TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    request_id            TEXT NOT NULL,
    source_message_id     TEXT NOT NULL,
    protocol_block_index  INTEGER NOT NULL CHECK (protocol_block_index >= 0),
    payload_sha256        TEXT NOT NULL CHECK (
        length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    received_at_utc       TEXT NOT NULL CHECK (
        length(received_at_utc) = 24
        AND received_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    source_session_id     TEXT NOT NULL,
    receipt_status        TEXT NOT NULL CHECK (receipt_status IN (
        'ACCEPTED','DUPLICATE','REJECTED'
    )),
    UNIQUE (source_message_id, protocol_block_index),
    FOREIGN KEY (task_id, request_id) REFERENCES tasks(task_id, request_id)
) STRICT;

CREATE TABLE confirmations (
    confirmation_id       TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    authorization_id      TEXT NOT NULL UNIQUE,
    decision              TEXT NOT NULL CHECK (decision IN (
        'PENDING','APPROVED','REJECTED','EXPIRED','REVOKED'
    )),
    operation_id          TEXT NOT NULL,
    resource_scope_json   TEXT NOT NULL,
    request_digest        TEXT NOT NULL CHECK (
        length(request_digest) = 64 AND request_digest NOT GLOB '*[^0-9a-f]*'
    ),
    policy_version        INTEGER NOT NULL CHECK (policy_version > 0),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    expires_at_utc        TEXT NOT NULL CHECK (
        length(expires_at_utc) = 24
        AND expires_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    decided_at_utc        TEXT,
    confirmation_source   TEXT,
    reason_code           TEXT,
    FOREIGN KEY (authorization_id, task_id)
        REFERENCES authorization_decisions(authorization_id, task_id),
    CHECK (decided_at_utc IS NULL OR (
        length(decided_at_utc) = 24
        AND decided_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (
        (decision = 'PENDING' AND decided_at_utc IS NULL)
        OR
        (decision <> 'PENDING' AND decided_at_utc IS NOT NULL)
    )
) STRICT;

CREATE TABLE attempts (
    attempt_id            TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    attempt_number        INTEGER NOT NULL CHECK (attempt_number > 0),
    authorization_id      TEXT NOT NULL,
    status                TEXT NOT NULL CHECK (status IN (
        'CREATED','PREPARED','STARTING','RUNNING','CANCEL_REQUESTED',
        'SUCCEEDED','FAILED','CANCELLED','TIMED_OUT','OUTCOME_UNKNOWN',
        'RECOVERY_REQUIRED'
    )),
    executor_type         TEXT NOT NULL,
    executor_instance_id  TEXT,
    execution_nonce       TEXT NOT NULL UNIQUE,
    input_digest          TEXT NOT NULL CHECK (
        length(input_digest) = 64 AND input_digest NOT GLOB '*[^0-9a-f]*'
    ),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    prepared_at_utc       TEXT,
    started_at_utc        TEXT,
    heartbeat_at_utc      TEXT,
    finished_at_utc       TEXT,
    process_id            INTEGER CHECK (process_id IS NULL OR process_id > 0),
    process_created_at_utc TEXT,
    exit_code             INTEGER,
    failure_code          TEXT,
    last_event_sequence   INTEGER NOT NULL CHECK (last_event_sequence >= 1),
    UNIQUE (attempt_id, task_id),
    UNIQUE (task_id, attempt_number),
    FOREIGN KEY (authorization_id, task_id)
        REFERENCES authorization_decisions(authorization_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    CHECK (prepared_at_utc IS NULL OR (
        length(prepared_at_utc) = 24
        AND prepared_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (started_at_utc IS NULL OR (
        length(started_at_utc) = 24
        AND started_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (heartbeat_at_utc IS NULL OR (
        length(heartbeat_at_utc) = 24
        AND heartbeat_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (finished_at_utc IS NULL OR (
        length(finished_at_utc) = 24
        AND finished_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (process_created_at_utc IS NULL OR (
        length(process_created_at_utc) = 24
        AND process_created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE capability_tokens (
    capability_token_id   TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    attempt_id            TEXT NOT NULL,
    authorization_id      TEXT NOT NULL,
    token_sha256          TEXT NOT NULL UNIQUE CHECK (
        length(token_sha256) = 64 AND token_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    executor_type         TEXT NOT NULL,
    executor_instance_id  TEXT NOT NULL,
    operation_id          TEXT NOT NULL,
    resource_scope_json   TEXT NOT NULL,
    parameter_digest      TEXT NOT NULL CHECK (
        length(parameter_digest) = 64 AND parameter_digest NOT GLOB '*[^0-9a-f]*'
    ),
    status                TEXT NOT NULL CHECK (status IN (
        'ACTIVE','CONSUMED','REVOKED','EXPIRED'
    )),
    issued_at_utc         TEXT NOT NULL CHECK (
        length(issued_at_utc) = 24
        AND issued_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    expires_at_utc        TEXT NOT NULL CHECK (
        length(expires_at_utc) = 24
        AND expires_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    consumed_at_utc       TEXT CHECK (
        consumed_at_utc IS NULL OR (
            length(consumed_at_utc) = 24
            AND consumed_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
        )
    ),
    revoked_at_utc        TEXT CHECK (
        revoked_at_utc IS NULL OR (
            length(revoked_at_utc) = 24
            AND revoked_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
        )
    ),
    FOREIGN KEY (attempt_id, task_id) REFERENCES attempts(attempt_id, task_id),
    FOREIGN KEY (authorization_id, task_id)
        REFERENCES authorization_decisions(authorization_id, task_id),
    CHECK (expires_at_utc > issued_at_utc),
    CHECK ((status = 'CONSUMED' AND consumed_at_utc IS NOT NULL)
        OR (status <> 'CONSUMED' AND consumed_at_utc IS NULL)),
    CHECK ((status = 'REVOKED' AND revoked_at_utc IS NOT NULL)
        OR (status <> 'REVOKED' AND revoked_at_utc IS NULL))
) STRICT;

CREATE TABLE operation_idempotency (
    idempotency_id        TEXT PRIMARY KEY,
    attempt_id            TEXT NOT NULL,
    operation_key         TEXT NOT NULL,
    operation_id          TEXT NOT NULL,
    parameter_digest      TEXT NOT NULL CHECK (
        length(parameter_digest) = 64 AND parameter_digest NOT GLOB '*[^0-9a-f]*'
    ),
    status                TEXT NOT NULL CHECK (status IN (
        'PENDING','COMPLETED','FAILED','OUTCOME_UNKNOWN'
    )),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    updated_at_utc        TEXT NOT NULL CHECK (
        length(updated_at_utc) = 24
        AND updated_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    completed_at_utc      TEXT,
    result_digest         TEXT CHECK (
        result_digest IS NULL OR (
            length(result_digest) = 64 AND result_digest NOT GLOB '*[^0-9a-f]*'
        )
    ),
    failure_code          TEXT,
    UNIQUE (attempt_id, operation_key),
    FOREIGN KEY (attempt_id) REFERENCES attempts(attempt_id),
    CHECK (completed_at_utc IS NULL OR (
        length(completed_at_utc) = 24
        AND completed_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE events (
    event_sequence        INTEGER PRIMARY KEY CHECK (event_sequence > 0),
    event_id              TEXT NOT NULL UNIQUE,
    event_type            TEXT NOT NULL,
    event_version         INTEGER NOT NULL CHECK (event_version > 0),
    aggregate_type        TEXT NOT NULL,
    aggregate_id          TEXT NOT NULL,
    task_id               TEXT,
    attempt_id            TEXT,
    correlation_id        TEXT NOT NULL,
    causation_event_id    TEXT,
    occurred_at_utc       TEXT NOT NULL CHECK (
        length(occurred_at_utc) = 24
        AND occurred_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    recorded_at_utc       TEXT NOT NULL CHECK (
        length(recorded_at_utc) = 24
        AND recorded_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    payload_json          TEXT NOT NULL,
    payload_sha256        TEXT NOT NULL CHECK (
        length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    previous_hash         TEXT NOT NULL CHECK (
        length(previous_hash) = 64 AND previous_hash NOT GLOB '*[^0-9a-f]*'
    ),
    event_hash            TEXT NOT NULL CHECK (
        length(event_hash) = 64 AND event_hash NOT GLOB '*[^0-9a-f]*'
    ),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (attempt_id, task_id) REFERENCES attempts(attempt_id, task_id),
    FOREIGN KEY (causation_event_id) REFERENCES events(event_id),
    CHECK (attempt_id IS NULL OR task_id IS NOT NULL)
) STRICT;

CREATE TABLE results (
    result_id             TEXT PRIMARY KEY,
    task_id               TEXT NOT NULL,
    attempt_id            TEXT NOT NULL UNIQUE,
    result_type           TEXT NOT NULL,
    content_json          TEXT,
    content_sha256        TEXT CHECK (
        content_sha256 IS NULL OR (
            length(content_sha256) = 64 AND content_sha256 NOT GLOB '*[^0-9a-f]*'
        )
    ),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    FOREIGN KEY (attempt_id, task_id) REFERENCES attempts(attempt_id, task_id),
    CHECK ((content_json IS NULL AND content_sha256 IS NULL)
        OR (content_json IS NOT NULL AND content_sha256 IS NOT NULL))
) STRICT;

CREATE TABLE artifacts (
    artifact_id           TEXT PRIMARY KEY,
    result_id             TEXT NOT NULL,
    artifact_type         TEXT NOT NULL,
    display_name          TEXT NOT NULL,
    storage_key           TEXT NOT NULL UNIQUE,
    sha256                TEXT NOT NULL CHECK (
        length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    size_bytes            INTEGER NOT NULL CHECK (size_bytes >= 0),
    media_type            TEXT NOT NULL,
    status                TEXT NOT NULL CHECK (status IN (
        'STAGING','AVAILABLE','EXPIRED','REVOKED','DELETED'
    )),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    published_at_utc      TEXT,
    expires_at_utc        TEXT,
    deleted_at_utc        TEXT,
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    CHECK ((status = 'AVAILABLE' AND published_at_utc IS NOT NULL)
        OR (status <> 'AVAILABLE')),
    CHECK (published_at_utc IS NULL OR (
        length(published_at_utc) = 24
        AND published_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (expires_at_utc IS NULL OR (
        length(expires_at_utc) = 24
        AND expires_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    )),
    CHECK (deleted_at_utc IS NULL OR (
        length(deleted_at_utc) = 24
        AND deleted_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE deliveries (
    delivery_id           TEXT PRIMARY KEY,
    result_id             TEXT NOT NULL,
    destination_id        TEXT NOT NULL,
    delivery_key          TEXT NOT NULL,
    status                TEXT NOT NULL CHECK (status IN (
        'PENDING','SENDING','DELIVERED','RETRYABLE_FAILURE','PERMANENT_FAILURE'
    )),
    payload_sha256        TEXT NOT NULL CHECK (
        length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    attempt_count          INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    created_at_utc        TEXT NOT NULL CHECK (
        length(created_at_utc) = 24
        AND created_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    updated_at_utc        TEXT NOT NULL CHECK (
        length(updated_at_utc) = 24
        AND updated_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    delivered_at_utc      TEXT,
    last_error_code       TEXT,
    receipt_json          TEXT,
    UNIQUE (result_id, destination_id, delivery_key),
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    CHECK ((status = 'DELIVERED' AND delivered_at_utc IS NOT NULL)
        OR (status <> 'DELIVERED' AND delivered_at_utc IS NULL)),
    CHECK (delivered_at_utc IS NULL OR (
        length(delivered_at_utc) = 24
        AND delivered_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE recovery_sessions (
    recovery_session_id   TEXT PRIMARY KEY,
    recovery_type         TEXT NOT NULL,
    status                TEXT NOT NULL CHECK (status IN (
        'CREATED','RUNNING','COMPLETED','BLOCKED','FAILED'
    )),
    host_instance_id      TEXT NOT NULL,
    started_at_utc        TEXT NOT NULL CHECK (
        length(started_at_utc) = 24
        AND started_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    finished_at_utc       TEXT,
    scope_json            TEXT NOT NULL,
    observations_count    INTEGER NOT NULL DEFAULT 0 CHECK (observations_count >= 0),
    failure_code          TEXT,
    last_event_sequence   INTEGER NOT NULL CHECK (last_event_sequence >= 1),
    CHECK ((status IN ('CREATED','RUNNING') AND finished_at_utc IS NULL)
        OR (status IN ('COMPLETED','BLOCKED','FAILED') AND finished_at_utc IS NOT NULL)),
    CHECK (finished_at_utc IS NULL OR (
        length(finished_at_utc) = 24
        AND finished_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ))
) STRICT;

CREATE TABLE recovery_observations (
    observation_id        TEXT PRIMARY KEY,
    recovery_session_id   TEXT NOT NULL,
    subject_type          TEXT NOT NULL,
    subject_id            TEXT NOT NULL,
    observation_type      TEXT NOT NULL,
    observed_at_utc       TEXT NOT NULL CHECK (
        length(observed_at_utc) = 24
        AND observed_at_utc GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9]Z'
    ),
    outcome               TEXT NOT NULL,
    evidence_json         TEXT NOT NULL,
    evidence_sha256       TEXT NOT NULL CHECK (
        length(evidence_sha256) = 64 AND evidence_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    source                TEXT NOT NULL,
    FOREIGN KEY (recovery_session_id) REFERENCES recovery_sessions(recovery_session_id)
) STRICT;

-- Query indexes. Primary-key and UNIQUE indexes are supplied by table constraints.
CREATE INDEX ix_tasks_status_created ON tasks(status, created_at_utc);
CREATE INDEX ix_tasks_updated ON tasks(updated_at_utc);
CREATE INDEX ix_receipts_task ON ingress_receipts(task_id, received_at_utc);
CREATE INDEX ix_auth_task_created ON authorization_decisions(task_id, created_at_utc);
CREATE INDEX ix_confirmations_task_expiry ON confirmations(task_id, decision, expires_at_utc);
CREATE INDEX ix_attempts_status_created ON attempts(status, created_at_utc);
CREATE INDEX ix_attempts_executor_status ON attempts(executor_instance_id, status);
CREATE INDEX ix_capability_status_expiry ON capability_tokens(status, expires_at_utc);
CREATE INDEX ix_events_task_sequence ON events(task_id, event_sequence);
CREATE INDEX ix_events_attempt_sequence ON events(attempt_id, event_sequence);
CREATE INDEX ix_events_aggregate_sequence ON events(aggregate_type, aggregate_id, event_sequence);
CREATE INDEX ix_artifacts_result_status ON artifacts(result_id, status);
CREATE INDEX ix_deliveries_status_updated ON deliveries(status, updated_at_utc);
CREATE INDEX ix_recovery_status_started ON recovery_sessions(status, started_at_utc);
CREATE INDEX ix_observations_session_time ON recovery_observations(recovery_session_id, observed_at_utc);

-- Append-only protections.
CREATE TRIGGER trg_schema_migrations_no_update
BEFORE UPDATE ON schema_migrations BEGIN
    SELECT RAISE(ABORT, 'schema_migrations is append-only');
END;
CREATE TRIGGER trg_schema_migrations_no_delete
BEFORE DELETE ON schema_migrations BEGIN
    SELECT RAISE(ABORT, 'schema_migrations is append-only');
END;
CREATE TRIGGER trg_schema_migrations_contiguous_insert
BEFORE INSERT ON schema_migrations
WHEN NEW.version <> COALESCE((SELECT MAX(version) + 1 FROM schema_migrations), 1)
BEGIN
    SELECT RAISE(ABORT, 'migration version must be contiguous');
END;

CREATE TRIGGER trg_events_no_update
BEFORE UPDATE ON events BEGIN
    SELECT RAISE(ABORT, 'events are immutable');
END;
CREATE TRIGGER trg_events_no_delete
BEFORE DELETE ON events BEGIN
    SELECT RAISE(ABORT, 'events are immutable');
END;
CREATE TRIGGER trg_events_sequence_and_chain
BEFORE INSERT ON events
BEGIN
    SELECT CASE
      WHEN NEW.event_sequence <> COALESCE((SELECT MAX(event_sequence) + 1 FROM events), 1)
      THEN RAISE(ABORT, 'event sequence must be contiguous')
    END;
    SELECT CASE
      WHEN NOT EXISTS (SELECT 1 FROM events)
       AND (NEW.event_sequence <> 1 OR NEW.event_type <> 'SYSTEM_GENESIS'
            OR NEW.previous_hash <> printf('%064d', 0))
      THEN RAISE(ABORT, 'first event must be SYSTEM_GENESIS')
    END;
    SELECT CASE
      WHEN EXISTS (SELECT 1 FROM events)
       AND (NEW.event_type = 'SYSTEM_GENESIS'
            OR NEW.previous_hash <> (SELECT event_hash FROM events ORDER BY event_sequence DESC LIMIT 1))
      THEN RAISE(ABORT, 'invalid event genesis or previous hash')
    END;
END;

CREATE TRIGGER trg_authorization_no_update
BEFORE UPDATE ON authorization_decisions BEGIN
    SELECT RAISE(ABORT, 'authorization decisions are immutable');
END;
CREATE TRIGGER trg_authorization_no_delete
BEFORE DELETE ON authorization_decisions BEGIN
    SELECT RAISE(ABORT, 'authorization decisions are immutable');
END;

CREATE TRIGGER trg_confirmations_state_transition
BEFORE UPDATE OF decision ON confirmations
WHEN NOT (
    OLD.decision = 'PENDING'
    AND NEW.decision IN ('APPROVED','REJECTED','EXPIRED','REVOKED')
)
BEGIN
    SELECT RAISE(ABORT, 'invalid confirmation transition');
END;
CREATE TRIGGER trg_confirmations_identity_immutable
BEFORE UPDATE OF task_id, authorization_id, operation_id, resource_scope_json,
                 request_digest, policy_version, created_at_utc, expires_at_utc
ON confirmations BEGIN
    SELECT RAISE(ABORT, 'confirmation identity is immutable');
END;
CREATE TRIGGER trg_confirmations_no_delete
BEFORE DELETE ON confirmations BEGIN
    SELECT RAISE(ABORT, 'confirmations cannot be deleted');
END;

CREATE TRIGGER trg_results_no_update
BEFORE UPDATE ON results BEGIN
    SELECT RAISE(ABORT, 'results are immutable');
END;
CREATE TRIGGER trg_results_no_delete
BEFORE DELETE ON results BEGIN
    SELECT RAISE(ABORT, 'results are immutable');
END;

CREATE TRIGGER trg_recovery_observations_no_update
BEFORE UPDATE ON recovery_observations BEGIN
    SELECT RAISE(ABORT, 'recovery observations are immutable');
END;
CREATE TRIGGER trg_recovery_observations_no_delete
BEFORE DELETE ON recovery_observations BEGIN
    SELECT RAISE(ABORT, 'recovery observations are immutable');
END;

CREATE TRIGGER trg_installation_identity_immutable
BEFORE UPDATE OF singleton_id, installation_id, database_id, created_at_utc, baseline_id, metadata_version
ON installation_metadata BEGIN
    SELECT RAISE(ABORT, 'installation identity is immutable');
END;
CREATE TRIGGER trg_installation_metadata_no_delete
BEFORE DELETE ON installation_metadata BEGIN
    SELECT RAISE(ABORT, 'installation metadata cannot be deleted');
END;

-- B-01.9 hardening: FK lookup indexes, projection guards and event checkpoints.
-- These triggers enforce local database invariants; application coordinators
-- remain responsible for authorization, event payload semantics and crypto.

-- Foreign-key lookup indexes (UNIQUE/PK indexes are supplied by constraints).
CREATE INDEX ix_auth_task_fk ON authorization_decisions(task_id);
CREATE INDEX ix_confirmations_auth_task_fk ON confirmations(authorization_id, task_id);
CREATE INDEX ix_attempts_auth_task_fk ON attempts(authorization_id, task_id);
CREATE INDEX ix_capability_attempt_task_fk ON capability_tokens(attempt_id, task_id);
CREATE INDEX ix_capability_auth_task_fk ON capability_tokens(authorization_id, task_id);
CREATE INDEX ix_idempotency_attempt_fk ON operation_idempotency(attempt_id);
CREATE INDEX ix_events_causation_fk ON events(causation_event_id);
CREATE INDEX ix_results_attempt_task_fk ON results(attempt_id, task_id);
CREATE INDEX ix_deliveries_result_fk ON deliveries(result_id);
CREATE INDEX ix_observations_session_fk ON recovery_observations(recovery_session_id);

-- Fresh initialization must establish the single genesis before metadata.
CREATE TRIGGER trg_metadata_insert_requires_genesis
BEFORE INSERT ON installation_metadata
BEGIN
    SELECT CASE WHEN (SELECT COUNT(*) FROM events) <> 1
      OR NOT EXISTS (SELECT 1 FROM events WHERE event_sequence=1 AND event_type='SYSTEM_GENESIS')
      OR NEW.last_event_sequence <> 1
      OR NEW.last_event_hash <> (SELECT event_hash FROM events WHERE event_sequence=1)
      THEN RAISE(ABORT, 'metadata must bind to the unique genesis event') END;
END;
CREATE TRIGGER trg_events_no_second_genesis
BEFORE INSERT ON events
WHEN NEW.event_type='SYSTEM_GENESIS' AND EXISTS (SELECT 1 FROM events)
BEGIN SELECT RAISE(ABORT, 'only one genesis event is allowed'); END;

-- Event chain tip and projection checkpoints are advanced atomically.
CREATE TRIGGER trg_events_checkpoint_precondition
BEFORE INSERT ON events
WHEN EXISTS (SELECT 1 FROM installation_metadata)
BEGIN
    SELECT CASE WHEN (SELECT last_event_sequence FROM installation_metadata WHERE singleton_id=1)
          <> COALESCE((SELECT MAX(event_sequence) FROM events),0)
      OR (SELECT last_event_hash FROM installation_metadata WHERE singleton_id=1)
          <> COALESCE((SELECT event_hash FROM events ORDER BY event_sequence DESC LIMIT 1), printf('%064d',0))
      THEN RAISE(ABORT, 'event checkpoint is not at current chain tip') END;
END;
CREATE TRIGGER trg_events_update_checkpoints
AFTER INSERT ON events
BEGIN
    UPDATE installation_metadata
       SET last_event_sequence=NEW.event_sequence, last_event_hash=NEW.event_hash
     WHERE singleton_id=1;
    UPDATE tasks SET last_event_sequence=NEW.event_sequence
     WHERE task_id=NEW.task_id;
    UPDATE attempts SET last_event_sequence=NEW.event_sequence
     WHERE attempt_id=NEW.attempt_id AND task_id=NEW.task_id;
    UPDATE recovery_sessions SET last_event_sequence=NEW.event_sequence
     WHERE recovery_session_id=NEW.aggregate_id AND NEW.aggregate_type='RECOVERY_SESSION';
END;
CREATE TRIGGER trg_installation_checkpoint_valid
BEFORE UPDATE OF last_event_sequence,last_event_hash ON installation_metadata
WHEN NEW.last_event_sequence <> COALESCE((SELECT MAX(event_sequence) FROM events),0)
  OR NEW.last_event_hash <> COALESCE((SELECT event_hash FROM events ORDER BY event_sequence DESC LIMIT 1),printf('%064d',0))
BEGIN SELECT RAISE(ABORT, 'installation checkpoint must equal event chain tip'); END;
CREATE TRIGGER trg_task_checkpoint_valid
BEFORE UPDATE OF last_event_sequence ON tasks
WHEN NOT EXISTS (SELECT 1 FROM events e WHERE e.event_sequence=NEW.last_event_sequence AND e.task_id=NEW.task_id)
BEGIN SELECT RAISE(ABORT, 'task checkpoint must reference its event'); END;
CREATE TRIGGER trg_attempt_checkpoint_valid
BEFORE UPDATE OF last_event_sequence ON attempts
WHEN NOT EXISTS (SELECT 1 FROM events e WHERE e.event_sequence=NEW.last_event_sequence AND e.attempt_id=NEW.attempt_id AND e.task_id=NEW.task_id)
BEGIN SELECT RAISE(ABORT, 'attempt checkpoint must reference its event'); END;
CREATE TRIGGER trg_recovery_checkpoint_valid
BEFORE UPDATE OF last_event_sequence ON recovery_sessions
WHEN NOT EXISTS (SELECT 1 FROM events e WHERE e.event_sequence=NEW.last_event_sequence AND e.aggregate_type='RECOVERY_SESSION' AND e.aggregate_id=NEW.recovery_session_id)
BEGIN SELECT RAISE(ABORT, 'recovery checkpoint must reference its event'); END;

-- New projection rows must start in their declared initial state and at the tip.
CREATE TRIGGER trg_tasks_initial_state BEFORE INSERT ON tasks
WHEN NEW.status <> 'RECEIVED'
 OR NEW.last_event_sequence <> COALESCE((SELECT MAX(event_sequence) FROM events),0)
BEGIN SELECT RAISE(ABORT, 'task must start RECEIVED at current event tip'); END;
CREATE TRIGGER trg_attempts_initial_state BEFORE INSERT ON attempts
WHEN NEW.status <> 'CREATED'
 OR NEW.last_event_sequence <> COALESCE((SELECT MAX(event_sequence) FROM events),0)
BEGIN SELECT RAISE(ABORT, 'attempt must start CREATED at current event tip'); END;
CREATE TRIGGER trg_confirmations_initial_state BEFORE INSERT ON confirmations
WHEN NEW.decision <> 'PENDING'
BEGIN SELECT RAISE(ABORT, 'confirmation must start PENDING'); END;
CREATE TRIGGER trg_capabilities_initial_state BEFORE INSERT ON capability_tokens
WHEN NEW.status <> 'ACTIVE'
BEGIN SELECT RAISE(ABORT, 'capability must start ACTIVE'); END;
CREATE TRIGGER trg_artifacts_initial_state BEFORE INSERT ON artifacts
WHEN NEW.status <> 'STAGING'
BEGIN SELECT RAISE(ABORT, 'artifact must start STAGING'); END;
CREATE TRIGGER trg_deliveries_initial_state BEFORE INSERT ON deliveries
WHEN NEW.status <> 'PENDING'
BEGIN SELECT RAISE(ABORT, 'delivery must start PENDING'); END;
CREATE TRIGGER trg_recovery_sessions_initial_state BEFORE INSERT ON recovery_sessions
WHEN NEW.status <> 'CREATED'
 OR NEW.last_event_sequence <> COALESCE((SELECT MAX(event_sequence) FROM events),0)
BEGIN SELECT RAISE(ABORT, 'recovery session must start CREATED at current event tip'); END;
CREATE TRIGGER trg_idempotency_initial_state BEFORE INSERT ON operation_idempotency
WHEN NEW.status <> 'PENDING'
BEGIN SELECT RAISE(ABORT, 'operation idempotency must start PENDING'); END;

-- Task identity and state machine.
CREATE TRIGGER trg_tasks_identity_immutable
BEFORE UPDATE OF task_id,request_id,payload_sha256,operation_id,created_at_utc ON tasks
BEGIN SELECT RAISE(ABORT, 'task identity is immutable'); END;
CREATE TRIGGER trg_tasks_state_transition
BEFORE UPDATE OF status ON tasks
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='RECEIVED' AND NEW.status IN ('PENDING_AUTHORIZATION','REJECTED','RECOVERY_REQUIRED')) OR
 (OLD.status='PENDING_AUTHORIZATION' AND NEW.status IN ('AUTHORIZED','REJECTED','RECOVERY_REQUIRED')) OR
 (OLD.status='AUTHORIZED' AND NEW.status IN ('QUEUED','REJECTED','RECOVERY_REQUIRED')) OR
 (OLD.status='QUEUED' AND NEW.status IN ('RUNNING','CANCEL_REQUESTED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='RUNNING' AND NEW.status IN ('CANCEL_REQUESTED','SUCCEEDED','FAILED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='CANCEL_REQUESTED' AND NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='RECOVERY_REQUIRED' AND NEW.status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED'))
)
BEGIN SELECT RAISE(ABORT, 'invalid task state transition'); END;
CREATE TRIGGER trg_tasks_terminal_invariants
BEFORE UPDATE OF status, completed_at_utc ON tasks
BEGIN
 SELECT CASE WHEN NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','REJECTED') AND NEW.completed_at_utc IS NULL
   THEN RAISE(ABORT, 'terminal task requires completed_at_utc') END;
 SELECT CASE WHEN NEW.status='SUCCEEDED' AND NOT EXISTS (
   SELECT 1 FROM attempts a JOIN results r ON r.attempt_id=a.attempt_id AND r.task_id=a.task_id
   WHERE a.task_id=NEW.task_id AND a.status='SUCCEEDED')
   THEN RAISE(ABORT, 'successful task requires successful attempt and result') END;
 SELECT CASE WHEN NEW.status IN ('FAILED','CANCELLED','REJECTED') AND EXISTS (
   SELECT 1 FROM attempts a WHERE a.task_id=NEW.task_id AND a.status IN ('CREATED','PREPARED','STARTING','RUNNING','CANCEL_REQUESTED','OUTCOME_UNKNOWN','RECOVERY_REQUIRED'))
   THEN RAISE(ABORT, 'terminal task cannot retain active or unresolved attempt') END;
 SELECT CASE WHEN NEW.status='RUNNING' AND NOT EXISTS (
   SELECT 1 FROM attempts a WHERE a.task_id=NEW.task_id AND a.status IN ('STARTING','RUNNING','CANCEL_REQUESTED','OUTCOME_UNKNOWN','RECOVERY_REQUIRED'))
   THEN RAISE(ABORT, 'running task requires an active attempt') END;
END;

-- Attempt identity, timestamps and state machine.
CREATE TRIGGER trg_attempts_identity_immutable
BEFORE UPDATE OF attempt_id,task_id,attempt_number,authorization_id,executor_type,execution_nonce,input_digest,created_at_utc ON attempts
BEGIN SELECT RAISE(ABORT, 'attempt identity is immutable'); END;
CREATE TRIGGER trg_attempts_state_transition
BEFORE UPDATE OF status ON attempts
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='CREATED' AND NEW.status IN ('PREPARED','FAILED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='PREPARED' AND NEW.status IN ('STARTING','FAILED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='STARTING' AND NEW.status IN ('RUNNING','FAILED','CANCELLED','TIMED_OUT','OUTCOME_UNKNOWN','RECOVERY_REQUIRED')) OR
 (OLD.status='RUNNING' AND NEW.status IN ('CANCEL_REQUESTED','SUCCEEDED','FAILED','CANCELLED','TIMED_OUT','OUTCOME_UNKNOWN','RECOVERY_REQUIRED')) OR
 (OLD.status='CANCEL_REQUESTED' AND NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','TIMED_OUT','OUTCOME_UNKNOWN','RECOVERY_REQUIRED')) OR
 (OLD.status='OUTCOME_UNKNOWN' AND NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','RECOVERY_REQUIRED')) OR
 (OLD.status='RECOVERY_REQUIRED' AND NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','OUTCOME_UNKNOWN'))
)
BEGIN SELECT RAISE(ABORT, 'invalid attempt state transition'); END;
CREATE TRIGGER trg_attempts_start_requires_capability
BEFORE UPDATE OF status ON attempts
WHEN NEW.status='STARTING' AND NOT EXISTS (
 SELECT 1 FROM capability_tokens c WHERE c.attempt_id=NEW.attempt_id AND c.task_id=NEW.task_id AND c.authorization_id=NEW.authorization_id AND c.status='ACTIVE')
BEGIN SELECT RAISE(ABORT, 'attempt STARTING requires matching ACTIVE capability'); END;
CREATE TRIGGER trg_attempts_confirmation_gate
BEFORE UPDATE OF status ON attempts
WHEN NEW.status='STARTING' AND EXISTS (
 SELECT 1 FROM confirmations c WHERE c.authorization_id=NEW.authorization_id AND c.task_id=NEW.task_id)
 AND NOT EXISTS (SELECT 1 FROM confirmations c WHERE c.authorization_id=NEW.authorization_id AND c.task_id=NEW.task_id AND c.decision='APPROVED')
BEGIN SELECT RAISE(ABORT, 'attempt STARTING requires approved confirmation'); END;
CREATE TRIGGER trg_attempts_timestamp_invariants
BEFORE UPDATE OF status, prepared_at_utc, started_at_utc, finished_at_utc ON attempts
BEGIN
 SELECT CASE WHEN (NEW.status IN ('PREPARED','STARTING','RUNNING','CANCEL_REQUESTED','SUCCEEDED','TIMED_OUT','OUTCOME_UNKNOWN','RECOVERY_REQUIRED') OR OLD.status IN ('PREPARED','STARTING','RUNNING','CANCEL_REQUESTED','OUTCOME_UNKNOWN','RECOVERY_REQUIRED')) AND NEW.prepared_at_utc IS NULL
   THEN RAISE(ABORT, 'prepared attempt requires prepared_at_utc') END;
 SELECT CASE WHEN (NEW.status IN ('STARTING','RUNNING','CANCEL_REQUESTED','SUCCEEDED','TIMED_OUT','OUTCOME_UNKNOWN') OR OLD.status IN ('STARTING','RUNNING','CANCEL_REQUESTED','OUTCOME_UNKNOWN')) AND NEW.started_at_utc IS NULL
   THEN RAISE(ABORT, 'started attempt requires started_at_utc') END;
 SELECT CASE WHEN NEW.status IN ('SUCCEEDED','FAILED','CANCELLED','TIMED_OUT') AND NEW.finished_at_utc IS NULL
   THEN RAISE(ABORT, 'terminal attempt requires finished_at_utc') END;
 SELECT CASE WHEN NEW.status='SUCCEEDED' AND NOT EXISTS (SELECT 1 FROM results r WHERE r.attempt_id=NEW.attempt_id AND r.task_id=NEW.task_id)
   THEN RAISE(ABORT, 'successful attempt requires result') END;
END;

-- Capability can only be consumed once by its bound STARTING attempt.
CREATE TRIGGER trg_capabilities_identity_immutable
BEFORE UPDATE OF capability_token_id,task_id,attempt_id,authorization_id,token_sha256,executor_type,executor_instance_id,operation_id,resource_scope_json,parameter_digest,issued_at_utc,expires_at_utc ON capability_tokens
BEGIN SELECT RAISE(ABORT, 'capability identity is immutable'); END;
CREATE TRIGGER trg_capabilities_state_transition
BEFORE UPDATE OF status ON capability_tokens
WHEN OLD.status <> NEW.status AND NOT (OLD.status='ACTIVE' AND NEW.status IN ('CONSUMED','REVOKED','EXPIRED'))
BEGIN SELECT RAISE(ABORT, 'invalid capability state transition'); END;
CREATE TRIGGER trg_capability_consume_requires_starting
BEFORE UPDATE OF status ON capability_tokens
WHEN NEW.status='CONSUMED' AND NOT EXISTS (SELECT 1 FROM attempts a WHERE a.attempt_id=NEW.attempt_id AND a.task_id=NEW.task_id AND a.status='STARTING')
BEGIN SELECT RAISE(ABORT, 'capability consumption requires bound STARTING attempt'); END;

-- Artifact lifecycle and immutable content identity.
CREATE TRIGGER trg_artifacts_identity_immutable
BEFORE UPDATE OF artifact_id,result_id,artifact_type,display_name,storage_key,sha256,size_bytes,media_type,created_at_utc ON artifacts
BEGIN SELECT RAISE(ABORT, 'artifact identity is immutable'); END;
CREATE TRIGGER trg_artifacts_state_transition
BEFORE UPDATE OF status ON artifacts
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='STAGING' AND NEW.status IN ('AVAILABLE','REVOKED','DELETED')) OR
 (OLD.status='AVAILABLE' AND NEW.status IN ('EXPIRED','REVOKED','DELETED')) OR
 (OLD.status='EXPIRED' AND NEW.status IN ('REVOKED','DELETED')) OR
 (OLD.status='REVOKED' AND NEW.status='DELETED'))
BEGIN SELECT RAISE(ABORT, 'invalid artifact state transition'); END;
CREATE TRIGGER trg_artifacts_lifecycle_timestamps
BEFORE UPDATE OF status, published_at_utc, expires_at_utc, deleted_at_utc ON artifacts
BEGIN
 SELECT CASE WHEN NEW.status='AVAILABLE' AND NEW.published_at_utc IS NULL THEN RAISE(ABORT, 'available artifact requires publish timestamp') END;
 SELECT CASE WHEN NEW.status='EXPIRED' AND NEW.expires_at_utc IS NULL THEN RAISE(ABORT, 'expired artifact requires expiry timestamp') END;
 SELECT CASE WHEN NEW.status='DELETED' AND NEW.deleted_at_utc IS NULL THEN RAISE(ABORT, 'deleted artifact requires deletion timestamp') END;
END;

-- Delivery lifecycle and monotonic retry counter.
CREATE TRIGGER trg_deliveries_identity_immutable
BEFORE UPDATE OF delivery_id,result_id,destination_id,delivery_key,payload_sha256,created_at_utc ON deliveries
BEGIN SELECT RAISE(ABORT, 'delivery identity is immutable'); END;
CREATE TRIGGER trg_deliveries_attempt_count_monotonic
BEFORE UPDATE OF attempt_count ON deliveries
WHEN NEW.attempt_count < OLD.attempt_count
BEGIN SELECT RAISE(ABORT, 'delivery attempt_count cannot decrease'); END;
CREATE TRIGGER trg_deliveries_state_transition
BEFORE UPDATE OF status ON deliveries
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='PENDING' AND NEW.status IN ('SENDING','PERMANENT_FAILURE')) OR
 (OLD.status='SENDING' AND NEW.status IN ('DELIVERED','RETRYABLE_FAILURE','PERMANENT_FAILURE')) OR
 (OLD.status='RETRYABLE_FAILURE' AND NEW.status IN ('SENDING','PERMANENT_FAILURE')))
BEGIN SELECT RAISE(ABORT, 'invalid delivery state transition'); END;

-- Recovery session lifecycle and append-only observations.
CREATE TRIGGER trg_recovery_identity_immutable
BEFORE UPDATE OF recovery_session_id,recovery_type,host_instance_id,started_at_utc,scope_json ON recovery_sessions
BEGIN SELECT RAISE(ABORT, 'recovery session identity is immutable'); END;
CREATE TRIGGER trg_recovery_state_transition
BEFORE UPDATE OF status ON recovery_sessions
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='CREATED' AND NEW.status IN ('RUNNING','FAILED')) OR
 (OLD.status='RUNNING' AND NEW.status IN ('COMPLETED','BLOCKED','FAILED')))
BEGIN SELECT RAISE(ABORT, 'invalid recovery session transition'); END;
CREATE TRIGGER trg_observations_only_during_recovery
BEFORE INSERT ON recovery_observations
WHEN NOT EXISTS (SELECT 1 FROM recovery_sessions s WHERE s.recovery_session_id=NEW.recovery_session_id AND s.status='RUNNING')
BEGIN SELECT RAISE(ABORT, 'observations require RUNNING recovery session'); END;
CREATE TRIGGER trg_observations_increment_count
AFTER INSERT ON recovery_observations
BEGIN UPDATE recovery_sessions SET observations_count=observations_count+1 WHERE recovery_session_id=NEW.recovery_session_id; END;
CREATE TRIGGER trg_recovery_observation_count_guard
BEFORE UPDATE OF observations_count ON recovery_sessions
WHEN NEW.observations_count <> (SELECT COUNT(*) FROM recovery_observations o WHERE o.recovery_session_id=NEW.recovery_session_id)
BEGIN SELECT RAISE(ABORT, 'recovery observation count mismatch'); END;

-- Operation-level idempotency state and immutable key.
CREATE TRIGGER trg_idempotency_identity_immutable
BEFORE UPDATE OF idempotency_id,attempt_id,operation_key,operation_id,parameter_digest,created_at_utc ON operation_idempotency
BEGIN SELECT RAISE(ABORT, 'operation idempotency identity is immutable'); END;
CREATE TRIGGER trg_idempotency_state_transition
BEFORE UPDATE OF status ON operation_idempotency
WHEN OLD.status <> NEW.status AND NOT (
 (OLD.status='PENDING' AND NEW.status IN ('COMPLETED','FAILED','OUTCOME_UNKNOWN')) OR
 (OLD.status='OUTCOME_UNKNOWN' AND NEW.status IN ('COMPLETED','FAILED')))
BEGIN SELECT RAISE(ABORT, 'invalid operation idempotency transition'); END;



-- B-01.9.1 semantic binding and terminal-field hardening.
CREATE TRIGGER trg_confirmation_matches_authorization
BEFORE INSERT ON confirmations
WHEN NOT EXISTS (
 SELECT 1 FROM authorization_decisions a
 WHERE a.authorization_id=NEW.authorization_id AND a.task_id=NEW.task_id
   AND a.decision='ALLOWED' AND a.operation_id=NEW.operation_id
   AND a.resource_scope_json=NEW.resource_scope_json
   AND a.request_digest=NEW.request_digest AND a.policy_version=NEW.policy_version)
BEGIN SELECT RAISE(ABORT, 'confirmation must match an allowed authorization'); END;
CREATE TRIGGER trg_confirmation_terminal_immutable
BEFORE UPDATE ON confirmations
WHEN OLD.decision <> 'PENDING'
BEGIN SELECT RAISE(ABORT, 'terminal confirmation is immutable'); END;
CREATE TRIGGER trg_capability_issue_binding
BEFORE INSERT ON capability_tokens
WHEN NOT EXISTS (
 SELECT 1 FROM attempts a JOIN authorization_decisions d
   ON d.authorization_id=a.authorization_id AND d.task_id=a.task_id
 WHERE a.attempt_id=NEW.attempt_id AND a.task_id=NEW.task_id
   AND a.authorization_id=NEW.authorization_id AND a.status='PREPARED'
   AND a.executor_type=NEW.executor_type AND a.input_digest=NEW.parameter_digest
   AND d.decision='ALLOWED')
 OR EXISTS (
 SELECT 1 FROM confirmations c
 WHERE c.authorization_id=NEW.authorization_id AND c.task_id=NEW.task_id
   AND c.decision <> 'APPROVED')
BEGIN SELECT RAISE(ABORT, 'capability must bind to PREPARED attempt and approved authorization'); END;
CREATE TRIGGER trg_attempt_start_capability_exact_binding
BEFORE UPDATE OF status ON attempts
WHEN NEW.status='STARTING' AND NOT EXISTS (
 SELECT 1 FROM capability_tokens c WHERE c.attempt_id=NEW.attempt_id AND c.task_id=NEW.task_id
   AND c.authorization_id=NEW.authorization_id AND c.status='ACTIVE'
   AND c.executor_type=NEW.executor_type AND c.executor_instance_id=NEW.executor_instance_id
   AND c.parameter_digest=NEW.input_digest)
BEGIN SELECT RAISE(ABORT, 'STARTING requires exact active capability binding'); END;
CREATE TRIGGER trg_task_timestamp_invariants
BEFORE UPDATE OF status, authorized_at_utc, started_at_utc ON tasks
BEGIN
 SELECT CASE WHEN NEW.status IN ('AUTHORIZED','QUEUED','RUNNING','CANCEL_REQUESTED','SUCCEEDED','FAILED','CANCELLED') AND NEW.authorized_at_utc IS NULL
   THEN RAISE(ABORT, 'authorized task requires authorized_at_utc') END;
 SELECT CASE WHEN NEW.status IN ('RUNNING','CANCEL_REQUESTED','SUCCEEDED') AND NEW.started_at_utc IS NULL
   THEN RAISE(ABORT, 'started task requires started_at_utc') END;
END;
CREATE TRIGGER trg_delivery_sending_increments_attempt
BEFORE UPDATE OF status ON deliveries
WHEN NEW.status='SENDING' AND OLD.status<>'SENDING' AND NEW.attempt_count <> OLD.attempt_count+1
BEGIN SELECT RAISE(ABORT, 'each sending transition increments attempt_count exactly once'); END;
CREATE TRIGGER trg_delivery_terminal_receipt
BEFORE UPDATE OF status, delivered_at_utc, receipt_json ON deliveries
WHEN NEW.status='DELIVERED' AND (NEW.delivered_at_utc IS NULL OR NEW.receipt_json IS NULL)
BEGIN SELECT RAISE(ABORT, 'delivered status requires timestamp and receipt'); END;
CREATE TRIGGER trg_idempotency_terminal_fields
BEFORE UPDATE OF status, completed_at_utc, result_digest, failure_code ON operation_idempotency
BEGIN
 SELECT CASE WHEN NEW.status='COMPLETED' AND (NEW.completed_at_utc IS NULL OR NEW.result_digest IS NULL)
   THEN RAISE(ABORT, 'completed idempotency record requires completion and result digest') END;
 SELECT CASE WHEN NEW.status='FAILED' AND (NEW.completed_at_utc IS NULL OR NEW.failure_code IS NULL)
   THEN RAISE(ABORT, 'failed idempotency record requires completion and failure code') END;
END;
