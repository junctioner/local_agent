-- CLEA C1 ordinal 2 core schema baseline SQL artifact
-- Artifact ID: c1_0002_core_schema_baseline_v1
-- Predecessor: c1_0001_lineage_bootstrap_v1
-- Encoding: UTF-8, no BOM; LF line endings; final LF required.
-- Execution contract:
--   * Execute each numbered section exactly once, S001 through S079.
--   * One BEGIN IMMEDIATE transaction; no executescript() or SQL interpolation.
--   * Bind all positional parameters exactly as specified by the materialization contract.
--   * S001-S021 create 21 STRICT tables; S022-S034 create 13 indexes.
--   * S035-S068 create 34 triggers; S069-S077 seed nine metadata rows.
--   * S078 inserts the C1 ordinal-2 ledger row with eleven positional parameters.
--   * S079 sets PRAGMA user_version=2.
--   * All pre/postconditions must pass before the single COMMIT.
--   * Artifact SHA-256 is over these exact raw bytes; it is bound only in S078.

-- CLEA-STATEMENT 001 BEGIN: CREATE TABLE installation_metadata
CREATE TABLE installation_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL
) STRICT;
-- CLEA-STATEMENT 001 END

-- CLEA-STATEMENT 002 BEGIN: CREATE TABLE tasks
CREATE TABLE tasks (
    task_id TEXT PRIMARY KEY,
    current_revision INTEGER NOT NULL CHECK (current_revision > 0),
    created_at_utc TEXT NOT NULL,
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (task_id, current_revision)
        REFERENCES task_revisions(task_id, request_revision)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;
-- CLEA-STATEMENT 002 END

-- CLEA-STATEMENT 003 BEGIN: CREATE TABLE task_revisions
CREATE TABLE task_revisions (
    task_id TEXT NOT NULL,
    request_revision INTEGER NOT NULL CHECK (request_revision > 0),
    task_digest TEXT NOT NULL CHECK (length(task_digest) = 64),
    canonical_payload_json TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK (
        source_type IN ('extension_request', 'host_import', 'legacy_migration')
    ),
    created_at_utc TEXT NOT NULL,
    PRIMARY KEY (task_id, request_revision),
    UNIQUE (task_id, task_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;
-- CLEA-STATEMENT 003 END

-- CLEA-STATEMENT 004 BEGIN: CREATE TABLE task_conflicts
CREATE TABLE task_conflicts (
    conflict_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    request_id TEXT,
    existing_digest TEXT NOT NULL CHECK (length(existing_digest) = 64),
    incoming_digest TEXT NOT NULL CHECK (length(incoming_digest) = 64),
    detected_at_utc TEXT NOT NULL,
    reason_code TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;
-- CLEA-STATEMENT 004 END

-- CLEA-STATEMENT 005 BEGIN: CREATE TABLE authorization_requests
CREATE TABLE authorization_requests (
    authorization_request_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    request_revision INTEGER NOT NULL,
    task_digest TEXT NOT NULL CHECK (length(task_digest) = 64),
    policy_version TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    confirmation_level TEXT NOT NULL,
    created_at_utc TEXT NOT NULL,
    expires_at_utc TEXT,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision)
) STRICT;
-- CLEA-STATEMENT 005 END

-- CLEA-STATEMENT 006 BEGIN: CREATE TABLE risk_notice_snapshots
CREATE TABLE risk_notice_snapshots (
    risk_notice_snapshot_id TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL,
    challenge_id TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    template_version TEXT NOT NULL,
    locale TEXT NOT NULL,
    canonical_json TEXT NOT NULL,
    digest_sha256 TEXT NOT NULL CHECK (length(digest_sha256) = 64),
    created_at_utc TEXT NOT NULL,
    UNIQUE (authorization_request_id, challenge_id),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id)
) STRICT;
-- CLEA-STATEMENT 006 END

-- CLEA-STATEMENT 007 BEGIN: CREATE TABLE confirmation_views
CREATE TABLE confirmation_views (
    confirmation_view_id TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL,
    challenge_id TEXT NOT NULL,
    source_risk_snapshot_id TEXT,
    schema_version TEXT NOT NULL,
    template_version TEXT NOT NULL,
    locale TEXT NOT NULL,
    canonical_json TEXT NOT NULL,
    digest_sha256 TEXT NOT NULL CHECK (length(digest_sha256) = 64),
    created_at_utc TEXT NOT NULL,
    UNIQUE (authorization_request_id, challenge_id),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (source_risk_snapshot_id)
        REFERENCES risk_notice_snapshots(risk_notice_snapshot_id)
) STRICT;
-- CLEA-STATEMENT 007 END

-- CLEA-STATEMENT 008 BEGIN: CREATE TABLE capability_tokens
CREATE TABLE capability_tokens (
    token_id TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL UNIQUE,
    token_hash TEXT NOT NULL UNIQUE CHECK (length(token_hash) = 64),
    token_state TEXT NOT NULL CHECK (
        token_state IN ('ISSUED', 'CONSUMED', 'EXPIRED', 'REVOKED')
    ),
    task_digest TEXT NOT NULL CHECK (length(task_digest) = 64),
    resource_digest TEXT NOT NULL CHECK (length(resource_digest) = 64),
    policy_version TEXT NOT NULL,
    issued_at_utc TEXT NOT NULL,
    expires_at_utc TEXT NOT NULL,
    consumed_at_utc TEXT,
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    CHECK (
        (token_state = 'CONSUMED' AND consumed_at_utc IS NOT NULL)
        OR (token_state <> 'CONSUMED' AND consumed_at_utc IS NULL)
    )
) STRICT;
-- CLEA-STATEMENT 008 END

-- CLEA-STATEMENT 009 BEGIN: CREATE TABLE execution_attempts
CREATE TABLE execution_attempts (
    execution_attempt_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    request_revision INTEGER NOT NULL,
    authorization_request_id TEXT NOT NULL,
    token_id TEXT NOT NULL UNIQUE,
    previous_attempt_id TEXT,
    attempt_no INTEGER NOT NULL CHECK (attempt_no > 0),
    created_at_utc TEXT NOT NULL,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (token_id) REFERENCES capability_tokens(token_id),
    FOREIGN KEY (previous_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    UNIQUE (task_id, attempt_no)
) STRICT;
-- CLEA-STATEMENT 009 END

-- CLEA-STATEMENT 010 BEGIN: CREATE TABLE idempotency_keys
CREATE TABLE idempotency_keys (
    idempotency_key_id TEXT PRIMARY KEY,
    installation_id TEXT NOT NULL,
    key_digest TEXT NOT NULL CHECK (length(key_digest) = 64),
    scope_digest TEXT NOT NULL CHECK (length(scope_digest) = 64),
    task_id TEXT NOT NULL,
    execution_attempt_id TEXT NOT NULL UNIQUE,
    created_at_utc TEXT NOT NULL,
    UNIQUE (installation_id, key_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id)
) STRICT;
-- CLEA-STATEMENT 010 END

-- CLEA-STATEMENT 011 BEGIN: CREATE TABLE audit_transactions
CREATE TABLE audit_transactions (
    transaction_id TEXT PRIMARY KEY,
    purpose TEXT NOT NULL,
    expected_event_count INTEGER NOT NULL CHECK (expected_event_count > 0),
    first_sequence INTEGER NOT NULL CHECK (first_sequence > 0),
    last_sequence INTEGER NOT NULL CHECK (last_sequence >= first_sequence),
    recorded_at_utc TEXT NOT NULL,
    CHECK (expected_event_count = last_sequence - first_sequence + 1)
) STRICT;
-- CLEA-STATEMENT 011 END

-- CLEA-STATEMENT 012 BEGIN: CREATE TABLE audit_events
CREATE TABLE audit_events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    event_schema_version INTEGER NOT NULL CHECK (event_schema_version > 0),
    occurred_at_utc TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL,
    host_session_id TEXT NOT NULL,
    sequence_no INTEGER NOT NULL UNIQUE CHECK (sequence_no > 0),
    transaction_id TEXT NOT NULL,
    transaction_ordinal INTEGER NOT NULL CHECK (transaction_ordinal > 0),
    task_id TEXT,
    request_revision INTEGER,
    authorization_request_id TEXT,
    execution_attempt_id TEXT,
    actor_type TEXT NOT NULL,
    actor_id TEXT NOT NULL,
    source TEXT NOT NULL,
    outcome TEXT NOT NULL,
    reason_code TEXT,
    payload_json TEXT NOT NULL,
    previous_event_hash TEXT NOT NULL CHECK (length(previous_event_hash) = 64),
    event_hash TEXT NOT NULL CHECK (length(event_hash) = 64),
    UNIQUE (transaction_id, transaction_ordinal),
    FOREIGN KEY (transaction_id)
        REFERENCES audit_transactions(transaction_id),
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    CHECK ((task_id IS NULL) = (request_revision IS NULL))
) STRICT;
-- CLEA-STATEMENT 012 END

-- CLEA-STATEMENT 013 BEGIN: CREATE TABLE results
CREATE TABLE results (
    result_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    execution_attempt_id TEXT,
    source_type TEXT NOT NULL CHECK (
        source_type IN ('host_internal', 'mock', 'executor_observation', 'imported', 'unknown')
    ),
    result_kind TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_digest TEXT NOT NULL CHECK (length(payload_digest) = 64),
    execution_verified INTEGER NOT NULL CHECK (execution_verified IN (0, 1)),
    mock_only INTEGER NOT NULL CHECK (mock_only IN (0, 1)),
    recorded_at_utc TEXT NOT NULL,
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
-- CLEA-STATEMENT 013 END

-- CLEA-STATEMENT 014 BEGIN: CREATE TABLE evidence
CREATE TABLE evidence (
    evidence_id TEXT PRIMARY KEY,
    task_id TEXT,
    execution_attempt_id TEXT,
    result_id TEXT,
    evidence_type TEXT NOT NULL,
    source_type TEXT NOT NULL,
    content_digest TEXT NOT NULL CHECK (length(content_digest) = 64),
    storage_ref TEXT,
    recorded_at_utc TEXT NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (result_id) REFERENCES results(result_id)
) STRICT;
-- CLEA-STATEMENT 014 END

-- CLEA-STATEMENT 015 BEGIN: CREATE TABLE task_state_projection
CREATE TABLE task_state_projection (
    task_id TEXT PRIMARY KEY,
    request_revision INTEGER NOT NULL,
    task_state TEXT NOT NULL,
    last_event_id TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;
-- CLEA-STATEMENT 015 END

-- CLEA-STATEMENT 016 BEGIN: CREATE TABLE authorization_state_projection
CREATE TABLE authorization_state_projection (
    authorization_request_id TEXT PRIMARY KEY,
    authorization_state TEXT NOT NULL,
    token_state TEXT,
    last_event_id TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;
-- CLEA-STATEMENT 016 END

-- CLEA-STATEMENT 017 BEGIN: CREATE TABLE attempt_state_projection
CREATE TABLE attempt_state_projection (
    execution_attempt_id TEXT PRIMARY KEY,
    attempt_state TEXT NOT NULL,
    last_event_id TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;
-- CLEA-STATEMENT 017 END

-- CLEA-STATEMENT 018 BEGIN: CREATE TABLE result_state_projection
CREATE TABLE result_state_projection (
    result_id TEXT PRIMARY KEY,
    verification_state TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;
-- CLEA-STATEMENT 018 END

-- CLEA-STATEMENT 019 BEGIN: CREATE TABLE evidence_state_projection
CREATE TABLE evidence_state_projection (
    evidence_id TEXT PRIMARY KEY,
    verification_state TEXT NOT NULL CHECK (
        verification_state IN ('unverified', 'verified', 'rejected')
    ),
    last_event_id TEXT NOT NULL,
    last_sequence_no INTEGER NOT NULL CHECK (last_sequence_no > 0),
    updated_at_utc TEXT NOT NULL,
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id),
    FOREIGN KEY (last_event_id) REFERENCES audit_events(event_id)
) STRICT;
-- CLEA-STATEMENT 019 END

-- CLEA-STATEMENT 020 BEGIN: CREATE TABLE recovery_sessions
CREATE TABLE recovery_sessions (
    recovery_session_id TEXT PRIMARY KEY,
    host_session_id TEXT NOT NULL,
    trigger TEXT NOT NULL,
    status TEXT NOT NULL,
    started_at_utc TEXT NOT NULL,
    completed_at_utc TEXT,
    classification_digest TEXT
) STRICT;
-- CLEA-STATEMENT 020 END

-- CLEA-STATEMENT 021 BEGIN: CREATE TABLE recovery_observations
CREATE TABLE recovery_observations (
    observation_id TEXT PRIMARY KEY,
    recovery_session_id TEXT NOT NULL,
    task_id TEXT,
    execution_attempt_id TEXT,
    evidence_id TEXT,
    observation_type TEXT NOT NULL,
    observation_json TEXT NOT NULL,
    recorded_at_utc TEXT NOT NULL,
    FOREIGN KEY (recovery_session_id)
        REFERENCES recovery_sessions(recovery_session_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id)
) STRICT;
-- CLEA-STATEMENT 021 END

-- CLEA-STATEMENT 022 BEGIN: CREATE INDEX idx_task_revisions_task_revision_desc
CREATE INDEX idx_task_revisions_task_revision_desc ON task_revisions(task_id, request_revision DESC);
-- CLEA-STATEMENT 022 END

-- CLEA-STATEMENT 023 BEGIN: CREATE INDEX idx_authorization_requests_task_created
CREATE INDEX idx_authorization_requests_task_created ON authorization_requests(task_id, created_at_utc);
-- CLEA-STATEMENT 023 END

-- CLEA-STATEMENT 024 BEGIN: CREATE INDEX idx_capability_tokens_state_expiry
CREATE INDEX idx_capability_tokens_state_expiry ON capability_tokens(token_state, expires_at_utc);
-- CLEA-STATEMENT 024 END

-- CLEA-STATEMENT 025 BEGIN: CREATE INDEX idx_execution_attempts_task_no
CREATE INDEX idx_execution_attempts_task_no ON execution_attempts(task_id, attempt_no);
-- CLEA-STATEMENT 025 END

-- CLEA-STATEMENT 026 BEGIN: CREATE INDEX idx_execution_attempts_authorization
CREATE INDEX idx_execution_attempts_authorization ON execution_attempts(authorization_request_id);
-- CLEA-STATEMENT 026 END

-- CLEA-STATEMENT 027 BEGIN: CREATE INDEX idx_idempotency_keys_task_created
CREATE INDEX idx_idempotency_keys_task_created ON idempotency_keys(task_id, created_at_utc);
-- CLEA-STATEMENT 027 END

-- CLEA-STATEMENT 028 BEGIN: CREATE INDEX idx_audit_events_task_sequence
CREATE INDEX idx_audit_events_task_sequence ON audit_events(task_id, sequence_no);
-- CLEA-STATEMENT 028 END

-- CLEA-STATEMENT 029 BEGIN: CREATE INDEX idx_audit_events_auth_sequence
CREATE INDEX idx_audit_events_auth_sequence ON audit_events(authorization_request_id, sequence_no);
-- CLEA-STATEMENT 029 END

-- CLEA-STATEMENT 030 BEGIN: CREATE INDEX idx_audit_events_attempt_sequence
CREATE INDEX idx_audit_events_attempt_sequence ON audit_events(execution_attempt_id, sequence_no);
-- CLEA-STATEMENT 030 END

-- CLEA-STATEMENT 031 BEGIN: CREATE INDEX idx_audit_events_type_sequence
CREATE INDEX idx_audit_events_type_sequence ON audit_events(event_type, sequence_no);
-- CLEA-STATEMENT 031 END

-- CLEA-STATEMENT 032 BEGIN: CREATE INDEX idx_results_task_recorded
CREATE INDEX idx_results_task_recorded ON results(task_id, recorded_at_utc);
-- CLEA-STATEMENT 032 END

-- CLEA-STATEMENT 033 BEGIN: CREATE INDEX idx_evidence_attempt_recorded
CREATE INDEX idx_evidence_attempt_recorded ON evidence(execution_attempt_id, recorded_at_utc);
-- CLEA-STATEMENT 033 END

-- CLEA-STATEMENT 034 BEGIN: CREATE INDEX idx_recovery_observations_session_recorded
CREATE INDEX idx_recovery_observations_session_recorded ON recovery_observations(recovery_session_id, recorded_at_utc);
-- CLEA-STATEMENT 034 END

-- CLEA-STATEMENT 035 BEGIN: CREATE TRIGGER tasks_identity_immutable
CREATE TRIGGER tasks_identity_immutable BEFORE UPDATE ON tasks
WHEN NEW.task_id IS NOT OLD.task_id OR NEW.created_at_utc IS NOT OLD.created_at_utc
BEGIN SELECT RAISE(ABORT, 'tasks identity is immutable'); END;
-- CLEA-STATEMENT 035 END

-- CLEA-STATEMENT 036 BEGIN: CREATE TRIGGER tasks_no_delete
CREATE TRIGGER tasks_no_delete BEFORE DELETE ON tasks
BEGIN SELECT RAISE(ABORT, 'tasks cannot be deleted'); END;
-- CLEA-STATEMENT 036 END

-- CLEA-STATEMENT 037 BEGIN: CREATE TRIGGER task_revisions_no_update
CREATE TRIGGER task_revisions_no_update BEFORE UPDATE ON task_revisions
BEGIN SELECT RAISE(ABORT, 'task_revisions are immutable'); END;
-- CLEA-STATEMENT 037 END

-- CLEA-STATEMENT 038 BEGIN: CREATE TRIGGER task_revisions_no_delete
CREATE TRIGGER task_revisions_no_delete BEFORE DELETE ON task_revisions
BEGIN SELECT RAISE(ABORT, 'task_revisions cannot be deleted'); END;
-- CLEA-STATEMENT 038 END

-- CLEA-STATEMENT 039 BEGIN: CREATE TRIGGER task_conflicts_no_update
CREATE TRIGGER task_conflicts_no_update BEFORE UPDATE ON task_conflicts
BEGIN SELECT RAISE(ABORT, 'task_conflicts are immutable'); END;
-- CLEA-STATEMENT 039 END

-- CLEA-STATEMENT 040 BEGIN: CREATE TRIGGER task_conflicts_no_delete
CREATE TRIGGER task_conflicts_no_delete BEFORE DELETE ON task_conflicts
BEGIN SELECT RAISE(ABORT, 'task_conflicts cannot be deleted'); END;
-- CLEA-STATEMENT 040 END

-- CLEA-STATEMENT 041 BEGIN: CREATE TRIGGER authorization_requests_no_update
CREATE TRIGGER authorization_requests_no_update BEFORE UPDATE ON authorization_requests
BEGIN SELECT RAISE(ABORT, 'authorization_requests are immutable'); END;
-- CLEA-STATEMENT 041 END

-- CLEA-STATEMENT 042 BEGIN: CREATE TRIGGER authorization_requests_no_delete
CREATE TRIGGER authorization_requests_no_delete BEFORE DELETE ON authorization_requests
BEGIN SELECT RAISE(ABORT, 'authorization_requests cannot be deleted'); END;
-- CLEA-STATEMENT 042 END

-- CLEA-STATEMENT 043 BEGIN: CREATE TRIGGER risk_notice_snapshots_no_update
CREATE TRIGGER risk_notice_snapshots_no_update BEFORE UPDATE ON risk_notice_snapshots
BEGIN SELECT RAISE(ABORT, 'risk_notice_snapshots are immutable'); END;
-- CLEA-STATEMENT 043 END

-- CLEA-STATEMENT 044 BEGIN: CREATE TRIGGER risk_notice_snapshots_no_delete
CREATE TRIGGER risk_notice_snapshots_no_delete BEFORE DELETE ON risk_notice_snapshots
BEGIN SELECT RAISE(ABORT, 'risk_notice_snapshots cannot be deleted'); END;
-- CLEA-STATEMENT 044 END

-- CLEA-STATEMENT 045 BEGIN: CREATE TRIGGER confirmation_views_no_update
CREATE TRIGGER confirmation_views_no_update BEFORE UPDATE ON confirmation_views
BEGIN SELECT RAISE(ABORT, 'confirmation_views are immutable'); END;
-- CLEA-STATEMENT 045 END

-- CLEA-STATEMENT 046 BEGIN: CREATE TRIGGER confirmation_views_no_delete
CREATE TRIGGER confirmation_views_no_delete BEFORE DELETE ON confirmation_views
BEGIN SELECT RAISE(ABORT, 'confirmation_views cannot be deleted'); END;
-- CLEA-STATEMENT 046 END

-- CLEA-STATEMENT 047 BEGIN: CREATE TRIGGER capability_tokens_identity_immutable
CREATE TRIGGER capability_tokens_identity_immutable BEFORE UPDATE ON capability_tokens
WHEN NEW.token_id IS NOT OLD.token_id
  OR NEW.authorization_request_id IS NOT OLD.authorization_request_id
  OR NEW.token_hash IS NOT OLD.token_hash
  OR NEW.task_digest IS NOT OLD.task_digest
  OR NEW.resource_digest IS NOT OLD.resource_digest
  OR NEW.policy_version IS NOT OLD.policy_version
  OR NEW.issued_at_utc IS NOT OLD.issued_at_utc
  OR NEW.expires_at_utc IS NOT OLD.expires_at_utc
BEGIN SELECT RAISE(ABORT, 'capability token identity is immutable'); END;
-- CLEA-STATEMENT 047 END

-- CLEA-STATEMENT 048 BEGIN: CREATE TRIGGER capability_tokens_transition_guard
CREATE TRIGGER capability_tokens_transition_guard BEFORE UPDATE ON capability_tokens
WHEN NOT (
    OLD.token_state = 'ISSUED'
    AND NEW.token_state IN ('CONSUMED', 'EXPIRED', 'REVOKED')
    AND (
        (NEW.token_state = 'CONSUMED' AND NEW.consumed_at_utc IS NOT NULL)
        OR (NEW.token_state IN ('EXPIRED', 'REVOKED') AND NEW.consumed_at_utc IS NULL)
    )
)
BEGIN SELECT RAISE(ABORT, 'invalid capability token state transition'); END;
-- CLEA-STATEMENT 048 END

-- CLEA-STATEMENT 049 BEGIN: CREATE TRIGGER capability_tokens_no_delete
CREATE TRIGGER capability_tokens_no_delete BEFORE DELETE ON capability_tokens
BEGIN SELECT RAISE(ABORT, 'capability tokens cannot be deleted'); END;
-- CLEA-STATEMENT 049 END

-- CLEA-STATEMENT 050 BEGIN: CREATE TRIGGER execution_attempts_no_update
CREATE TRIGGER execution_attempts_no_update BEFORE UPDATE ON execution_attempts
BEGIN SELECT RAISE(ABORT, 'execution_attempts are immutable'); END;
-- CLEA-STATEMENT 050 END

-- CLEA-STATEMENT 051 BEGIN: CREATE TRIGGER execution_attempts_no_delete
CREATE TRIGGER execution_attempts_no_delete BEFORE DELETE ON execution_attempts
BEGIN SELECT RAISE(ABORT, 'execution_attempts cannot be deleted'); END;
-- CLEA-STATEMENT 051 END

-- CLEA-STATEMENT 052 BEGIN: CREATE TRIGGER idempotency_keys_no_update
CREATE TRIGGER idempotency_keys_no_update BEFORE UPDATE ON idempotency_keys
BEGIN SELECT RAISE(ABORT, 'idempotency_keys are immutable'); END;
-- CLEA-STATEMENT 052 END

-- CLEA-STATEMENT 053 BEGIN: CREATE TRIGGER idempotency_keys_no_delete
CREATE TRIGGER idempotency_keys_no_delete BEFORE DELETE ON idempotency_keys
BEGIN SELECT RAISE(ABORT, 'idempotency_keys cannot be deleted'); END;
-- CLEA-STATEMENT 053 END

-- CLEA-STATEMENT 054 BEGIN: CREATE TRIGGER audit_events_no_update
CREATE TRIGGER audit_events_no_update BEFORE UPDATE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit_events are immutable'); END;
-- CLEA-STATEMENT 054 END

-- CLEA-STATEMENT 055 BEGIN: CREATE TRIGGER audit_events_no_delete
CREATE TRIGGER audit_events_no_delete BEFORE DELETE ON audit_events
BEGIN SELECT RAISE(ABORT, 'audit_events cannot be deleted'); END;
-- CLEA-STATEMENT 055 END

-- CLEA-STATEMENT 056 BEGIN: CREATE TRIGGER audit_transactions_no_update
CREATE TRIGGER audit_transactions_no_update BEFORE UPDATE ON audit_transactions
BEGIN SELECT RAISE(ABORT, 'audit_transactions are immutable'); END;
-- CLEA-STATEMENT 056 END

-- CLEA-STATEMENT 057 BEGIN: CREATE TRIGGER audit_transactions_no_delete
CREATE TRIGGER audit_transactions_no_delete BEFORE DELETE ON audit_transactions
BEGIN SELECT RAISE(ABORT, 'audit_transactions cannot be deleted'); END;
-- CLEA-STATEMENT 057 END

-- CLEA-STATEMENT 058 BEGIN: CREATE TRIGGER results_no_update
CREATE TRIGGER results_no_update BEFORE UPDATE ON results
BEGIN SELECT RAISE(ABORT, 'results are immutable'); END;
-- CLEA-STATEMENT 058 END

-- CLEA-STATEMENT 059 BEGIN: CREATE TRIGGER results_no_delete
CREATE TRIGGER results_no_delete BEFORE DELETE ON results
BEGIN SELECT RAISE(ABORT, 'results cannot be deleted'); END;
-- CLEA-STATEMENT 059 END

-- CLEA-STATEMENT 060 BEGIN: CREATE TRIGGER evidence_no_update
CREATE TRIGGER evidence_no_update BEFORE UPDATE ON evidence
BEGIN SELECT RAISE(ABORT, 'evidence are immutable'); END;
-- CLEA-STATEMENT 060 END

-- CLEA-STATEMENT 061 BEGIN: CREATE TRIGGER evidence_no_delete
CREATE TRIGGER evidence_no_delete BEFORE DELETE ON evidence
BEGIN SELECT RAISE(ABORT, 'evidence cannot be deleted'); END;
-- CLEA-STATEMENT 061 END

-- CLEA-STATEMENT 062 BEGIN: CREATE TRIGGER recovery_observations_no_update
CREATE TRIGGER recovery_observations_no_update BEFORE UPDATE ON recovery_observations
BEGIN SELECT RAISE(ABORT, 'recovery_observations are immutable'); END;
-- CLEA-STATEMENT 062 END

-- CLEA-STATEMENT 063 BEGIN: CREATE TRIGGER recovery_observations_no_delete
CREATE TRIGGER recovery_observations_no_delete BEFORE DELETE ON recovery_observations
BEGIN SELECT RAISE(ABORT, 'recovery_observations cannot be deleted'); END;
-- CLEA-STATEMENT 063 END

-- CLEA-STATEMENT 064 BEGIN: CREATE TRIGGER recovery_sessions_identity_immutable
CREATE TRIGGER recovery_sessions_identity_immutable BEFORE UPDATE ON recovery_sessions
WHEN NEW.recovery_session_id IS NOT OLD.recovery_session_id
  OR NEW.host_session_id IS NOT OLD.host_session_id
  OR NEW.trigger IS NOT OLD.trigger
  OR NEW.started_at_utc IS NOT OLD.started_at_utc
BEGIN SELECT RAISE(ABORT, 'recovery session identity is immutable'); END;
-- CLEA-STATEMENT 064 END

-- CLEA-STATEMENT 065 BEGIN: CREATE TRIGGER recovery_sessions_no_delete
CREATE TRIGGER recovery_sessions_no_delete BEFORE DELETE ON recovery_sessions
BEGIN SELECT RAISE(ABORT, 'recovery sessions cannot be deleted'); END;
-- CLEA-STATEMENT 065 END

-- CLEA-STATEMENT 066 BEGIN: CREATE TRIGGER installation_metadata_key_immutable
CREATE TRIGGER installation_metadata_key_immutable BEFORE UPDATE ON installation_metadata
WHEN NEW.key IS NOT OLD.key
BEGIN SELECT RAISE(ABORT, 'installation metadata key is immutable'); END;
-- CLEA-STATEMENT 066 END

-- CLEA-STATEMENT 067 BEGIN: CREATE TRIGGER installation_metadata_no_delete
CREATE TRIGGER installation_metadata_no_delete BEFORE DELETE ON installation_metadata
BEGIN SELECT RAISE(ABORT, 'installation metadata cannot be deleted'); END;
-- CLEA-STATEMENT 067 END

-- CLEA-STATEMENT 068 BEGIN: CREATE TRIGGER installation_metadata_hash_profile_no_update
CREATE TRIGGER installation_metadata_hash_profile_no_update BEFORE UPDATE ON installation_metadata
WHEN OLD.key GLOB 'audit_hash_profile_range:*'
BEGIN SELECT RAISE(ABORT, 'audit hash profile ranges are immutable'); END;
-- CLEA-STATEMENT 068 END

-- CLEA-STATEMENT 069 BEGIN: INSERT installation_metadata installation_id
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('installation_id', ?, ?);
-- CLEA-STATEMENT 069 END

-- CLEA-STATEMENT 070 BEGIN: INSERT installation_metadata database_created_at_utc
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('database_created_at_utc', ?, ?);
-- CLEA-STATEMENT 070 END

-- CLEA-STATEMENT 071 BEGIN: INSERT installation_metadata last_event_sequence
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('last_event_sequence', '0', ?);
-- CLEA-STATEMENT 071 END

-- CLEA-STATEMENT 072 BEGIN: INSERT installation_metadata last_event_hash
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('last_event_hash', '6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8', ?);
-- CLEA-STATEMENT 072 END

-- CLEA-STATEMENT 073 BEGIN: INSERT installation_metadata genesis_version
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('genesis_version', 'clea-audit-genesis-v1', ?);
-- CLEA-STATEMENT 073 END

-- CLEA-STATEMENT 074 BEGIN: INSERT installation_metadata canonicalization_version
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('canonicalization_version', 'clea-event-jcs-v1', ?);
-- CLEA-STATEMENT 074 END

-- CLEA-STATEMENT 075 BEGIN: INSERT installation_metadata hash_algorithm_version
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('hash_algorithm_version', 'clea-event-hash-v1', ?);
-- CLEA-STATEMENT 075 END

-- CLEA-STATEMENT 076 BEGIN: INSERT installation_metadata audit_hash_profile_range:0000000000000000001
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('audit_hash_profile_range:0000000000000000001', ' {"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}', ?);
-- CLEA-STATEMENT 076 END

-- CLEA-STATEMENT 077 BEGIN: INSERT installation_metadata schema_format_version
INSERT INTO installation_metadata (key, value, updated_at_utc) VALUES ('schema_format_version', ?, ?);
-- CLEA-STATEMENT 077 END

-- CLEA-STATEMENT 078 BEGIN: INSERT c1_migration_ledger ordinal 2
INSERT INTO c1_migration_ledger (
    lineage_id, ordinal, artifact_id, artifact_sha256,
    predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256,
    pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc,
    manifest_digest_sha256
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
-- CLEA-STATEMENT 078 END

-- CLEA-STATEMENT 079 BEGIN: PRAGMA user_version=2
PRAGMA user_version=2;
-- CLEA-STATEMENT 079 END

