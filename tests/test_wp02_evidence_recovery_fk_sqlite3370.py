"""Isolated WP02 composite-FK experiment for exact SQLite 3.37.0.

This is a contract experiment only. It does not load WP02 migration SQL,
does not modify the B-01 database, and is not a production schema test.
"""
from __future__ import annotations

import sqlite3
import unittest


DDL = """
CREATE TABLE tasks (
    task_id TEXT PRIMARY KEY
) STRICT;

CREATE TABLE execution_attempts (
    execution_attempt_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    UNIQUE (execution_attempt_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;

CREATE TABLE results (
    result_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    UNIQUE (result_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
) STRICT;

CREATE TABLE evidence (
    evidence_id TEXT PRIMARY KEY,
    task_id TEXT,
    execution_attempt_id TEXT,
    result_id TEXT,
    UNIQUE (evidence_id, task_id),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id),
    FOREIGN KEY (execution_attempt_id)
        REFERENCES execution_attempts(execution_attempt_id),
    FOREIGN KEY (result_id) REFERENCES results(result_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    FOREIGN KEY (result_id, task_id)
        REFERENCES results(result_id, task_id)
) STRICT;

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
    FOREIGN KEY (evidence_id) REFERENCES evidence(evidence_id),
    FOREIGN KEY (execution_attempt_id, task_id)
        REFERENCES execution_attempts(execution_attempt_id, task_id),
    FOREIGN KEY (evidence_id, task_id)
        REFERENCES evidence(evidence_id, task_id)
) STRICT;
"""


class WP02EvidenceRecoveryForeignKey3370Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(DDL)
        self.assertEqual(
            self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1
        )
        self.db.executemany(
            "INSERT INTO tasks(task_id) VALUES (?)",
            [("task-a",), ("task-b",)],
        )
        self.db.executemany(
            "INSERT INTO execution_attempts VALUES (?,?)",
            [("attempt-a", "task-a"), ("attempt-b", "task-b")],
        )
        self.db.executemany(
            "INSERT INTO results VALUES (?,?)",
            [("result-a", "task-a"), ("result-b", "task-b")],
        )
        self.db.execute(
            "INSERT INTO recovery_sessions VALUES ('session-1')"
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_evidence(
        self, evidence_id: str, task_id=None, attempt_id=None, result_id=None
    ) -> None:
        self.db.execute(
            """INSERT INTO evidence(
                evidence_id, task_id, execution_attempt_id, result_id
            ) VALUES (?,?,?,?)""",
            (evidence_id, task_id, attempt_id, result_id),
        )

    def test_runtime_is_exact_sqlite_3370(self) -> None:
        self.assertEqual(sqlite3.sqlite_version_info, (3, 37, 0))

    def test_foreign_keys_are_enabled_and_schema_is_strict(self) -> None:
        strict_tables = {
            row[0]
            for row in self.db.execute(
                "SELECT name FROM pragma_table_list WHERE strict=1"
            )
        }
        self.assertTrue(
            {
                "tasks", "execution_attempts", "results", "evidence",
                "recovery_sessions", "recovery_observations",
            }.issubset(strict_tables)
        )
        self.assertEqual(
            self.db.execute("PRAGMA foreign_key_check").fetchall(), []
        )

    def test_evidence_nullable_reference_columns_are_independent(self) -> None:
        cases = [
            ("ev-000", None, None, None),
            ("ev-100", "task-a", None, None),
            ("ev-010", None, "attempt-a", None),
            ("ev-001", None, None, "result-a"),
            ("ev-110", "task-a", "attempt-a", None),
            ("ev-101", "task-a", None, "result-a"),
            # Attempt and Result need only exist when task_id is NULL;
            # no unsupported relationship between them is inferred.
            ("ev-011", None, "attempt-a", "result-b"),
            ("ev-111", "task-a", "attempt-a", "result-a"),
        ]
        for row in cases:
            with self.subTest(evidence=row[0]):
                self.insert_evidence(*row)
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM evidence").fetchone()[0],
            len(cases),
        )

    def test_evidence_attempt_must_match_task_when_both_are_present(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_evidence("ev-cross-attempt", "task-a", "attempt-b")

    def test_evidence_result_must_match_task_when_both_are_present(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_evidence("ev-cross-result", "task-a", None, "result-b")

    def test_single_attempt_and_result_foreign_keys_still_apply(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_evidence("ev-missing-attempt", None, "missing", None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_evidence("ev-missing-result", None, None, "missing")

    def insert_observation(
        self, observation_id: str, task_id, attempt_id, evidence_id: str
    ) -> None:
        self.db.execute(
            """INSERT INTO recovery_observations(
                observation_id, recovery_session_id, task_id,
                execution_attempt_id, evidence_id
            ) VALUES (?,'session-1',?,?,?)""",
            (observation_id, task_id, attempt_id, evidence_id),
        )

    def test_persisted_observation_requires_registered_evidence(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO recovery_observations(
                    observation_id,recovery_session_id,evidence_id
                ) VALUES ('obs-null','session-1',NULL)"""
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_observation("obs-missing", None, None, "missing-evidence")

    def test_observation_task_and_attempt_are_optional_but_consistent(self) -> None:
        self.insert_evidence("ev-session", None, None, None)
        self.insert_evidence("ev-task-a", "task-a", None, None)
        self.insert_observation("obs-session", None, None, "ev-session")
        self.insert_observation("obs-task", "task-a", None, "ev-task-a")
        self.insert_observation("obs-attempt", None, "attempt-a", "ev-session")
        self.insert_observation("obs-task-attempt", "task-a", "attempt-a", "ev-task-a")
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_observation(
                "obs-cross-attempt", "task-a", "attempt-b", "ev-task-a"
            )

    def test_observation_task_evidence_pair_requires_same_task(self) -> None:
        self.insert_evidence("ev-task-b", "task-b", None, None)
        self.insert_evidence("ev-unscoped", None, None, None)
        self.insert_observation("obs-same-task", "task-b", None, "ev-task-b")
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_observation("obs-cross-evidence", "task-a", None, "ev-task-b")
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_observation("obs-unscoped-evidence", "task-a", None, "ev-unscoped")

    def test_attempt_and_evidence_are_not_assumed_to_be_the_same_task(self) -> None:
        self.insert_evidence("ev-task-b", "task-b", None, None)
        # With no task_id on the observation, independent single-column FKs
        # prove existence; no unsupported attempt/evidence equivalence is added.
        self.insert_observation("obs-independent", None, "attempt-a", "ev-task-b")

    def test_all_foreign_keys_pass_after_valid_cases(self) -> None:
        self.insert_evidence("ev-valid", "task-a", "attempt-a", "result-a")
        self.insert_observation("obs-valid", "task-a", "attempt-a", "ev-valid")
        self.assertEqual(
            self.db.execute("PRAGMA foreign_key_check").fetchall(), []
        )


if __name__ == "__main__":
    unittest.main()
