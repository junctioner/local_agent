"""SQLite 3.37.0 smoke tests for the WP02 v1 SQL candidate.

This is deliberately isolated from B-01 production schema/runner code.
The candidate is not a released migration and has no migration-ledger side effects.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path


SQL_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "design"
    / "clea-v1"
    / "sql-candidate"
    / "v0001_baseline_core_schema.sql"
)


class Wp02V1SqlCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sql = SQL_PATH.read_text(encoding="utf-8")
        cls.connection = sqlite3.connect(":memory:")
        cls.connection.execute("PRAGMA foreign_keys = ON")
        cls.connection.executescript(cls.sql)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.connection.close()

    def setUp(self) -> None:
        self.connection = self.__class__.connection
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("DELETE FROM evidence")
        self.connection.execute("DELETE FROM results")
        self.connection.execute("DELETE FROM task_conflicts")
        self.connection.execute("DELETE FROM task_revisions")
        self.connection.execute("DELETE FROM tasks")
        self.connection.commit()

    def tearDown(self) -> None:
        self.connection.rollback()

    def test_candidate_has_exact_v1_table_inventory(self) -> None:
        names = {
            row[0]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        self.assertEqual(
            names,
            {
                "schema_migrations",
                "installation_metadata",
                "tasks",
                "task_revisions",
                "task_conflicts",
                "results",
                "evidence",
            },
        )

    def test_tasks_and_revisions_deferred_circular_fk_commit(self) -> None:
        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO tasks(task_id,current_revision,created_at_utc,updated_at_utc) "
            "VALUES('task-1',1,'2026-12-15T00:00:00.000Z','2026-12-15T00:00:00.000Z')"
        )
        self.connection.execute(
            "INSERT INTO task_revisions(task_id,request_revision,task_digest,"
            "canonical_payload_json,schema_version,source_type,created_at_utc) "
            "VALUES('task-1',1,?, '{}','v1','extension_request','2026-12-15T00:00:00.000Z')",
            ("a" * 64,),
        )
        self.connection.commit()
        self.assertEqual(
            self.connection.execute(
                "SELECT current_revision FROM tasks WHERE task_id='task-1'"
            ).fetchone()[0],
            1,
        )

    def test_task_revision_rejects_unknown_source_type(self) -> None:
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-2',1,'t0','t0')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO task_revisions VALUES('task-2',1,?,'{}','v1','invented','t0')",
                ("b" * 64,),
            )

    def test_task_conflict_digest_length_is_enforced(self) -> None:
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-3',1,'t0','t0')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO task_conflicts VALUES('conflict-1','task-3',NULL,NULL,'short',?,'t0','reason')",
                ("c" * 64,),
            )

    def test_results_source_and_mock_constraints(self) -> None:
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-4',1,'t0','t0')"
        )
        self.connection.execute(
            "INSERT INTO results VALUES('result-1','task-4',NULL,'mock','test','{}',?,0,1,'t0')",
            ("d" * 64,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO results VALUES('result-2','task-4',NULL,'mock','test','{}',?,0,0,'t0')",
                ("e" * 64,),
            )

    def test_forward_fk_declarations_are_present(self) -> None:
        results_fks = list(self.connection.execute("PRAGMA foreign_key_list(results)"))
        evidence_fks = list(self.connection.execute("PRAGMA foreign_key_list(evidence)"))
        self.assertIn("execution_attempts", {row[2] for row in results_fks})
        self.assertIn("execution_attempts", {row[2] for row in evidence_fks})

    def test_results_recording_index_exists(self) -> None:
        self.assertIsNotNone(
            self.connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' "
                "AND name='idx_results_task_recorded'"
            ).fetchone()
        )


if __name__ == "__main__":
    unittest.main()
