-- CLEA WP02 v6 candidate: final Results attempt-binding and immutability guards.
-- Status: CANDIDATE / NOT RELEASED / NOT COMPLETE.
-- Must execute in one MigrationRunner transaction after v1-v5 and after
-- preflight confirms the exact v1 Results guards are installed.
-- Migration ledger v6, user_version=6, target fingerprint and this DDL commit
-- atomically. Any failure must roll back both DROP and CREATE operations.
--
-- Candidate diagnostics:
--   CLEA_DB_RESULT_001 = invalid source/attempt/task binding
--   CLEA_DB_RESULT_002 = validly bound Result UPDATE is forbidden
--   CLEA_DB_RESULT_003 = Result DELETE is forbidden
-- These are proposed identifiers pending final error-catalog acceptance.
--
-- The preflight is intentionally first. It detects any historical row that
-- violates the final source_type / attempt binding matrix before replacing
-- the temporary v1 guards. It does not repair, delete or synthesize records.

CREATE TEMP TABLE _wp02_v6_results_preflight (
    ok INTEGER NOT NULL CHECK (ok = 1)
) STRICT;

INSERT INTO _wp02_v6_results_preflight(ok)
SELECT CASE
    WHEN EXISTS (
        SELECT 1
        FROM results AS r
        LEFT JOIN execution_attempts AS a
          ON a.execution_attempt_id = r.execution_attempt_id
        WHERE r.source_type NOT IN (
            'host_internal', 'mock', 'executor_observation', 'imported', 'unknown'
        )
        OR (r.source_type = 'mock' AND r.execution_attempt_id IS NOT NULL)
        OR (r.source_type = 'executor_observation' AND r.execution_attempt_id IS NULL)
        OR (
            r.execution_attempt_id IS NOT NULL
            AND (
                a.execution_attempt_id IS NULL
                OR a.task_id <> r.task_id
            )
        )
    ) THEN 0
    ELSE 1
END;

DROP TABLE _wp02_v6_results_preflight;

-- Replace the temporary v1 guards only after preflight has passed.
DROP TRIGGER clea_results_no_update_v1;
DROP TRIGGER clea_results_no_delete_v1;

CREATE TRIGGER results_attempt_binding_insert_guard
BEFORE INSERT ON results
BEGIN
    SELECT CASE
        WHEN NEW.source_type NOT IN (
            'host_internal', 'mock', 'executor_observation', 'imported', 'unknown'
        ) THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.source_type = 'mock'
         AND NEW.execution_attempt_id IS NOT NULL
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.source_type = 'executor_observation'
         AND NEW.execution_attempt_id IS NULL
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.execution_attempt_id IS NOT NULL
         AND NOT EXISTS (
             SELECT 1 FROM execution_attempts AS a
             WHERE a.execution_attempt_id = NEW.execution_attempt_id
               AND a.task_id = NEW.task_id
         )
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
END;

-- One UPDATE trigger deliberately performs binding checks before immutable
-- rejection; correctness does not depend on same-timing trigger order.
CREATE TRIGGER results_attempt_binding_update_guard
BEFORE UPDATE ON results
BEGIN
    SELECT CASE
        WHEN NEW.source_type NOT IN (
            'host_internal', 'mock', 'executor_observation', 'imported', 'unknown'
        ) THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.source_type = 'mock'
         AND NEW.execution_attempt_id IS NOT NULL
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.source_type = 'executor_observation'
         AND NEW.execution_attempt_id IS NULL
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT CASE
        WHEN NEW.execution_attempt_id IS NOT NULL
         AND NOT EXISTS (
             SELECT 1 FROM execution_attempts AS a
             WHERE a.execution_attempt_id = NEW.execution_attempt_id
               AND a.task_id = NEW.task_id
         )
        THEN RAISE(ABORT, 'CLEA_DB_RESULT_001')
    END;
    SELECT RAISE(ABORT, 'CLEA_DB_RESULT_002');
END;

CREATE TRIGGER results_no_delete
BEFORE DELETE ON results
BEGIN
    SELECT RAISE(ABORT, 'CLEA_DB_RESULT_003');
END;
