"""Exact SQLite 3.37.0 experiment for WP02 v1-child/v4-parent FK ordering.

This validates the documented v1 results/evidence -> v4 execution_attempts
dependency without creating or claiming to test production migration SQL.
"""
from __future__ import annotations

import sqlite3
import unittest


V1_DDL = """
CREATE TABLE tasks (
    task_id TEXT PRIMARY KEY
) STRICT;

CREATE TABLE results (
    result_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    execution_attempt_id TEXT,
    source_type TEXT NOT NULL CHECK (
        source_type IN ('host_internal','mock','executor_observation','imported','unknown')
    ),
    UNIQUE (result_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    CHECK (
        (source_type = 'executor_observation' AND execution_attempt_id IS NOT NULL)
        OR (source_type = 'mock' AND execution_attempt_id IS NULL)
        OR source_type NOT IN ('executor_observation', 'mock')
    )
) STRICT;

CREATE TABLE evidence (
    evidence_id TEXT PRIMARY KEY,
    task_id TEXT,
    execution_attempt_id TEXT,
    result_id TEXT,
    evidence_type TEXT NOT NULL,
    source_type TEXT NOT NULL,
    UNIQUE (evidence_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    FOREIGN KEY (result_id) REFERENCES results(result_id)
) STRICT;
"""

V4_DDL = """
CREATE TABLE execution_attempts (
    execution_attempt_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    UNIQUE (execution_attempt_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;
"""

V5_DDL = """
CREATE TABLE recovery_sessions (
    recovery_session_id TEXT PRIMARY KEY
) STRICT;

CREATE TABLE recovery_observations (
    observation_id TEXT PRIMARY KEY,
    recovery_session_id TEXT NOT NULL,
    task_id TEXT,
    execution_attempt_id TEXT,
    evidence_id TEXT NOT NULL,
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
"""


class V1ChildV4ParentSQLite3370Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def tearDown(self) -> None:
        self.db.close()

    def create_v1(self) -> None:
        self.db.executescript(V1_DDL)
        self.db.execute("INSERT INTO tasks VALUES ('task-a')")
        self.db.execute("INSERT INTO tasks VALUES ('task-b')")

    def create_v4(self) -> None:
        self.db.executescript(V4_DDL)

    def test_runtime_is_exact_sqlite_3370(self) -> None:
        self.assertEqual(sqlite3.sqlite_version_info, (3, 37, 0))

    def test_v1_child_tables_can_reference_v4_parent_not_yet_created(self) -> None:
        self.create_v1()
        names = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_schema WHERE type='table'"
            )
        }
        self.assertTrue({"tasks", "results", "evidence"}.issubset(names))
        self.assertNotIn("execution_attempts", names)
        # v1-v3 do not expose canonical result/evidence writes. Do not perform
        # FK-dependent writes while the referenced v4 parent is absent.

    def test_v4_parent_creation_activates_single_and_composite_foreign_keys(self) -> None:
        self.create_v1()
        self.create_v4()
        self.db.execute("INSERT INTO execution_attempts VALUES ('attempt-a','task-a')")
        self.db.execute(
            "INSERT INTO results VALUES ('result-a','task-a','attempt-a','executor_observation')"
        )
        self.db.execute(
            """INSERT INTO evidence(
                evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type
            ) VALUES ('evidence-a','task-a','attempt-a','result-a','runtime','native_host')"""
        )
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_mock_result_can_keep_attempt_null_after_v4_parent_exists(self) -> None:
        self.create_v1()
        self.create_v4()
        self.db.execute(
            "INSERT INTO results VALUES ('mock-result','task-a',NULL,'mock')"
        )
        self.assertEqual(
            self.db.execute(
                "SELECT execution_attempt_id FROM results WHERE result_id='mock-result'"
            ).fetchone()[0],
            None,
        )

    def test_nonexistent_attempt_is_rejected_after_v4_parent_creation(self) -> None:
        self.create_v1()
        self.create_v4()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO results VALUES ('bad-result','task-a','missing','executor_observation')"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO evidence(
                    evidence_id,task_id,execution_attempt_id,evidence_type,source_type
                ) VALUES ('bad-evidence','task-a','missing','runtime','native_host')"""
            )

    def test_evidence_composite_attempt_fk_rejects_cross_task_binding(self) -> None:
        self.create_v1()
        self.create_v4()
        self.db.execute("INSERT INTO execution_attempts VALUES ('attempt-b','task-b')")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO evidence(
                    evidence_id,task_id,execution_attempt_id,evidence_type,source_type
                ) VALUES ('cross-evidence','task-a','attempt-b','runtime','native_host')"""
            )

    def test_v5_observation_can_reference_v1_evidence_and_v4_attempt(self) -> None:
        self.create_v1()
        self.create_v4()
        self.db.executescript(V5_DDL)
        self.db.execute("INSERT INTO execution_attempts VALUES ('attempt-a','task-a')")
        self.db.execute(
            """INSERT INTO evidence(
                evidence_id,task_id,execution_attempt_id,evidence_type,source_type
            ) VALUES ('evidence-a','task-a','attempt-a','runtime','native_host')"""
        )
        self.db.execute("INSERT INTO recovery_sessions VALUES ('session-a')")
        self.db.execute(
            """INSERT INTO recovery_observations(
                observation_id,recovery_session_id,task_id,execution_attempt_id,evidence_id
            ) VALUES ('observation-a','session-a','task-a','attempt-a','evidence-a')"""
        )
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_full_version_dependency_chain_has_clean_integrity_and_fk_checks(self) -> None:
        self.create_v1()
        self.create_v4()
        self.db.executescript(V5_DDL)
        self.db.execute("INSERT INTO execution_attempts VALUES ('attempt-a','task-a')")
        self.db.execute(
            "INSERT INTO results VALUES ('result-a','task-a','attempt-a','executor_observation')"
        )
        self.db.execute(
            """INSERT INTO evidence(
                evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type
            ) VALUES ('evidence-a','task-a','attempt-a','result-a','runtime','native_host')"""
        )
        self.db.execute("INSERT INTO recovery_sessions VALUES ('session-a')")
        self.db.execute(
            """INSERT INTO recovery_observations(
                observation_id,recovery_session_id,task_id,execution_attempt_id,evidence_id
            ) VALUES ('observation-a','session-a','task-a','attempt-a','evidence-a')"""
        )
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])


class AuditEventCompositeParentKeySQLite3370Tests(unittest.TestCase):
    """Isolated SQLite 3.37.0 proof for the audit event projection parent key."""

    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.db.executescript("""
            CREATE TABLE audit_events (
                event_id TEXT PRIMARY KEY,
                sequence_no INTEGER NOT NULL UNIQUE,
                task_id TEXT,
                request_revision INTEGER,
                UNIQUE (event_id, sequence_no)
            ) STRICT;
            CREATE TABLE event_projection (
                projection_id TEXT PRIMARY KEY,
                last_event_id TEXT NOT NULL,
                last_sequence_no INTEGER NOT NULL,
                FOREIGN KEY (last_event_id, last_sequence_no)
                    REFERENCES audit_events(event_id, sequence_no)
                    ON UPDATE RESTRICT ON DELETE RESTRICT
            ) STRICT;
        """)

    def tearDown(self) -> None:
        self.db.close()

    def test_runtime_is_exact_sqlite_3370(self) -> None:
        self.assertEqual(sqlite3.sqlite_version_info, (3, 37, 0))

    def test_matching_event_id_and_sequence_is_accepted(self) -> None:
        self.db.execute("INSERT INTO audit_events VALUES ('event-a', 1, 'task-a', 1)")
        self.db.execute("INSERT INTO event_projection VALUES ('projection-a','event-a',1)")
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_existing_event_id_with_wrong_sequence_is_rejected(self) -> None:
        self.db.execute("INSERT INTO audit_events VALUES ('event-a', 1, 'task-a', 1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO event_projection VALUES ('projection-a','event-a',2)")

    def test_existing_sequence_with_wrong_event_id_is_rejected(self) -> None:
        self.db.execute("INSERT INTO audit_events VALUES ('event-a', 1, 'task-a', 1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO event_projection VALUES ('projection-a','missing-event',1)")

    def test_projection_cannot_reference_nonexistent_event(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO event_projection VALUES ('projection-a','missing-event',99)")

    def test_parent_event_identity_is_append_only_for_referenced_projection(self) -> None:
        self.db.execute("INSERT INTO audit_events VALUES ('event-a', 1, 'task-a', 1)")
        self.db.execute("INSERT INTO event_projection VALUES ('projection-a','event-a',1)")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE audit_events SET sequence_no=2 WHERE event_id='event-a'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM audit_events WHERE event_id='event-a'")


if __name__ == "__main__":
    unittest.main(verbosity=2)
