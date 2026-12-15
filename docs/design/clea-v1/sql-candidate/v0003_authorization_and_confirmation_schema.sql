-- CLEA WP02 v3 candidate: authorization_and_confirmation_schema
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.8-3.11.
-- Status: CANDIDATE / NOT RELEASED / PARTIAL.
-- Explicit table fields, PK/UNIQUE, basic CHECK, FKs, and candidate trigger
-- guards TRG-011..017. Same-authorization snapshot ownership is enforced by
-- the candidate composite FK; R3/R4 mandatory-snapshot rule remains unresolved.
-- Migration ledger row and PRAGMA user_version=3 belong to the Runner transaction.

CREATE TABLE authorization_requests (
    authorization_request_id TEXT PRIMARY KEY,
    task_id                  TEXT NOT NULL,
    request_revision         INTEGER NOT NULL,
    task_digest              TEXT NOT NULL CHECK (length(task_digest) = 64),
    policy_version           TEXT NOT NULL,
    risk_level               TEXT NOT NULL CHECK (
        risk_level IN ('R0', 'R1', 'R2', 'R3', 'R4', 'R5')
    ),
    confirmation_level       TEXT NOT NULL CHECK (
        confirmation_level IN ('single', 'double')
    ),
    created_at_utc           TEXT NOT NULL,
    expires_at_utc            TEXT,
    UNIQUE (authorization_request_id, task_id, request_revision),
    CHECK (
        (risk_level IN ('R1', 'R2') AND confirmation_level = 'single')
        OR (risk_level IN ('R3', 'R4') AND confirmation_level = 'double')
        OR risk_level IN ('R0', 'R5')
    ),
    FOREIGN KEY (task_id, request_revision, task_digest)
        REFERENCES task_revisions(task_id, request_revision, task_digest)
) STRICT;

CREATE TABLE risk_notice_snapshots (
    risk_notice_snapshot_id TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL,
    challenge_id             TEXT NOT NULL,
    schema_version           TEXT NOT NULL,
    template_version         TEXT NOT NULL,
    locale                   TEXT NOT NULL,
    canonical_json           TEXT NOT NULL,
    digest_sha256            TEXT NOT NULL CHECK (length(digest_sha256) = 64),
    created_at_utc           TEXT NOT NULL,
    UNIQUE (authorization_request_id, challenge_id),
    UNIQUE (risk_notice_snapshot_id, authorization_request_id),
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
    FOREIGN KEY (source_risk_snapshot_id, authorization_request_id)
        REFERENCES risk_notice_snapshots(risk_notice_snapshot_id, authorization_request_id)
) STRICT;

CREATE TABLE capability_tokens (
    token_id                 TEXT PRIMARY KEY,
    authorization_request_id TEXT NOT NULL UNIQUE,
    token_hash               TEXT NOT NULL UNIQUE CHECK (length(token_hash) = 64),
    token_state              TEXT NOT NULL CHECK (
        token_state IN ('ISSUED', 'CONSUMED', 'EXPIRED', 'REVOKED')
    ),
    task_digest              TEXT NOT NULL CHECK (length(task_digest) = 64),
    resource_digest          TEXT NOT NULL CHECK (length(resource_digest) = 64),
    policy_version           TEXT NOT NULL,
    issued_at_utc            TEXT NOT NULL,
    expires_at_utc           TEXT NOT NULL,
    consumed_at_utc          TEXT,
    UNIQUE (token_id, authorization_request_id),
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    CHECK (
        (token_state = 'CONSUMED' AND consumed_at_utc IS NOT NULL)
        OR (token_state <> 'CONSUMED' AND consumed_at_utc IS NULL)
    )
) STRICT;


-- Candidate trigger bodies follow WP02 trigger catalog TRG-011..017.
-- Error identifiers are proposed stable diagnostics, not a released API.
CREATE TRIGGER clea_risk_notice_snapshots_no_update
BEFORE UPDATE ON risk_notice_snapshots
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_risk_notice_snapshots_no_delete
BEFORE DELETE ON risk_notice_snapshots
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_confirmation_views_no_update
BEFORE UPDATE ON confirmation_views
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_confirmation_views_no_delete
BEFORE DELETE ON confirmation_views
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_capability_tokens_identity_immutable
BEFORE UPDATE ON capability_tokens
WHEN
       NEW.token_id IS NOT OLD.token_id
    OR NEW.authorization_request_id IS NOT OLD.authorization_request_id
    OR NEW.token_hash IS NOT OLD.token_hash
    OR NEW.task_digest IS NOT OLD.task_digest
    OR NEW.resource_digest IS NOT OLD.resource_digest
    OR NEW.policy_version IS NOT OLD.policy_version
    OR NEW.issued_at_utc IS NOT OLD.issued_at_utc
    OR NEW.expires_at_utc IS NOT OLD.expires_at_utc
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_TOKEN_001');
END;

-- Only ISSUED may transition, and only to one of the three terminal states.
-- Terminal states cannot roll back, switch to one another, or be re-consumed.
CREATE TRIGGER clea_capability_tokens_state_transition
BEFORE UPDATE ON capability_tokens
WHEN NEW.token_state <> OLD.token_state
 AND NOT (
     OLD.token_state = 'ISSUED'
     AND NEW.token_state IN ('CONSUMED', 'EXPIRED', 'REVOKED')
 )
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_TOKEN_002');
END;

CREATE TRIGGER clea_capability_tokens_no_delete
BEFORE DELETE ON capability_tokens
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_TOKEN_003');
END;


-- R3/R4 require an immutable risk snapshot for the same authorization and
-- challenge. The composite FK proves same authorization; this guard also
-- proves challenge equality and mandatory snapshot presence for R3/R4.
CREATE TRIGGER clea_confirmation_views_snapshot_binding_guard
BEFORE INSERT ON confirmation_views
WHEN EXISTS (
        SELECT 1 FROM authorization_requests AS a
        WHERE a.authorization_request_id = NEW.authorization_request_id
          AND a.risk_level = 'R5'
    )
    OR (
        NEW.source_risk_snapshot_id IS NULL
        AND EXISTS (
            SELECT 1 FROM authorization_requests AS a
            WHERE a.authorization_request_id = NEW.authorization_request_id
              AND a.risk_level IN ('R3', 'R4')
        )
    )
    OR (
        NEW.source_risk_snapshot_id IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM risk_notice_snapshots AS r
            WHERE r.risk_notice_snapshot_id = NEW.source_risk_snapshot_id
              AND r.authorization_request_id = NEW.authorization_request_id
              AND r.challenge_id = NEW.challenge_id
        )
    )
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_CONFIRMATION_001');
END;


-- R5 is a denied risk class: it cannot enter confirmation or receive a token.
CREATE TRIGGER clea_capability_tokens_r5_denied
BEFORE INSERT ON capability_tokens
WHEN EXISTS (
    SELECT 1 FROM authorization_requests AS a
    WHERE a.authorization_request_id = NEW.authorization_request_id
      AND a.risk_level = 'R5'
)
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_TOKEN_004');
END;
