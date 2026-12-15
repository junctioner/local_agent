-- CLEA WP02 v2 candidate: legacy_taskstore_import
-- Source schema: exact legacy TaskStore v0 tables from the supported Host
-- TaskStore implementation: tasks, task_conflicts, task_results.
-- Source fingerprint MUST be checked by MigrationRunner before v1 rename.
-- Status: CANDIDATE / NOT RELEASED / REQUIRES EXACT SOURCE FINGERPRINT.
-- This migration imports tasks/conflicts only. Legacy results remain in the
-- read-only legacy_task_results snapshot and are NEVER inserted into results.
-- All DML, snapshot guards, v2 ledger row and PRAGMA user_version=2 are one UoW.
--
-- Runner preflight MUST fail closed unless:
-- 1. exactly the supported three legacy tables were fingerprint-identified;
-- 2. every legacy conflict references a legacy task;
-- 3. every payload_sha256 and attempted_sha256 is lowercase 64-char SHA-256;
-- 4. every payload digest is independently recomputed and matches payload_json;
-- 5. source row counts and PK sets are captured before migration.
--
-- SQL-enforced preflight: reject orphan conflict rows and malformed digest
-- strings before any canonical target row is written. Cryptographic digest
-- recomputation and row/PK-set reconciliation remain Runner responsibilities.
CREATE TEMP TABLE _wp02_v2_preflight (
    ok INTEGER NOT NULL CHECK (ok = 1)
) STRICT;

INSERT INTO _wp02_v2_preflight(ok)
SELECT CASE
    WHEN EXISTS (
        SELECT 1 FROM legacy_task_conflicts AS lc
        LEFT JOIN legacy_tasks AS lt ON lt.task_id = lc.task_id
        WHERE lt.task_id IS NULL
    ) THEN 0
    WHEN EXISTS (
        SELECT 1 FROM legacy_tasks
        WHERE length(payload_sha256) <> 64
           OR payload_sha256 GLOB '*[^0-9a-f]*'
    ) THEN 0
    WHEN EXISTS (
        SELECT 1 FROM legacy_task_conflicts
        WHERE length(attempted_sha256) <> 64
           OR attempted_sha256 GLOB '*[^0-9a-f]*'
    ) THEN 0
    WHEN EXISTS (
        SELECT 1 FROM legacy_task_results
        WHERE length(result_sha256) <> 64
           OR result_sha256 GLOB '*[^0-9a-f]*'
    ) THEN 0
    ELSE 1
END;

DROP TABLE _wp02_v2_preflight;

-- schema_version 'legacy-taskstore-v0' and reason_code
-- 'legacy_task_conflict_imported' are candidate import labels; they are not
-- application protocol enums.

INSERT INTO tasks (
    task_id, current_revision, created_at_utc, updated_at_utc
)
SELECT
    task_id, 1,
    CASE
        WHEN length(created_at) = 20 AND substr(created_at, 20, 1) = 'Z'
            THEN substr(created_at, 1, 19) || '.000Z'
        ELSE created_at
    END,
    CASE
        WHEN length(updated_at) = 20 AND substr(updated_at, 20, 1) = 'Z'
            THEN substr(updated_at, 1, 19) || '.000Z'
        ELSE updated_at
    END
FROM legacy_tasks
ORDER BY task_id;

INSERT INTO task_revisions (
    task_id, request_revision, task_digest, canonical_payload_json,
    schema_version, source_type, created_at_utc
)
SELECT
    task_id, 1, payload_sha256, payload_json,
    'legacy-taskstore-v0', 'legacy_migration',
    CASE
        WHEN length(created_at) = 20 AND substr(created_at, 20, 1) = 'Z'
            THEN substr(created_at, 1, 19) || '.000Z'
        ELSE created_at
    END
FROM legacy_tasks
ORDER BY task_id;

INSERT INTO task_conflicts (
    conflict_id, task_id, request_id, legacy_conflict_key,
    existing_digest, incoming_digest, detected_at_utc, reason_code
)
SELECT
    'legacy-conflict:' || conflict_key,
    lc.task_id,
    NULL,
    lc.conflict_key,
    lt.payload_sha256,
    lc.attempted_sha256,
    CASE
        WHEN length(lc.detected_at) = 20 AND substr(lc.detected_at, 20, 1) = 'Z'
            THEN substr(lc.detected_at, 1, 19) || '.000Z'
        ELSE lc.detected_at
    END,
    'legacy_task_conflict_imported'
FROM legacy_task_conflicts AS lc
JOIN legacy_tasks AS lt ON lt.task_id = lc.task_id
ORDER BY lc.conflict_key;

-- Legacy task_results are retained as a read-only forensic snapshot only.
CREATE TRIGGER clea_legacy_tasks_no_update
BEFORE UPDATE ON legacy_tasks
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_legacy_tasks_no_delete
BEFORE DELETE ON legacy_tasks
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_legacy_task_conflicts_no_update
BEFORE UPDATE ON legacy_task_conflicts
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_legacy_task_conflicts_no_delete
BEFORE DELETE ON legacy_task_conflicts
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;

CREATE TRIGGER clea_legacy_task_results_no_update
BEFORE UPDATE ON legacy_task_results
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_001');
END;

CREATE TRIGGER clea_legacy_task_results_no_delete
BEFORE DELETE ON legacy_task_results
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_IMMUTABLE_002');
END;
