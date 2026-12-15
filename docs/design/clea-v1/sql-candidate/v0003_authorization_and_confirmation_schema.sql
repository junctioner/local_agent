-- CLEA WP02 v3 candidate: authorization_and_confirmation_schema
-- Source: B-02-WP02-V1-V6-FIELD-LEVEL-DDL-SPECIFICATION.md §§3.8-3.11.
-- Status: CANDIDATE / NOT RELEASED / PARTIAL.
-- Explicit table fields, PK/UNIQUE, basic CHECK and source-explicit FKs only.
-- Same-authorization confirmation snapshot guard and token transition trigger
-- remain pending their upstream contract/decision; they are not guessed here.
-- Migration ledger row and PRAGMA user_version=3 belong to the Runner transaction.

CREATE TABLE authorization_requests (
    authorization_request_id TEXT PRIMARY KEY,
    task_id                  TEXT NOT NULL,
    request_revision         INTEGER NOT NULL,
    task_digest              TEXT NOT NULL CHECK (length(task_digest) = 64),
    policy_version           TEXT NOT NULL,
    risk_level               TEXT NOT NULL,
    confirmation_level       TEXT NOT NULL,
    created_at_utc           TEXT NOT NULL,
    expires_at_utc            TEXT,
    FOREIGN KEY (task_id, request_revision)
        REFERENCES task_revisions(task_id, request_revision)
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
    FOREIGN KEY (authorization_request_id)
        REFERENCES authorization_requests(authorization_request_id),
    CHECK (
        (token_state = 'CONSUMED' AND consumed_at_utc IS NOT NULL)
        OR (token_state <> 'CONSUMED' AND consumed_at_utc IS NULL)
    )
) STRICT;
