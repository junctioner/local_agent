"""Behavior tests for CLEA v1 task lifecycle triggers.

These tests execute the candidate v0001.sql in isolated in-memory databases.
They are test-only trigger verification, not a production TaskStore.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"
NOW = "2026-01-02T03:04:05.006Z"
ZERO_HASH = "0" * 64
HASH_A = "a" * 64


def execute_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    statement = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            candidate = statement.strip()
            if candidate:
                connection.execute(candidate)
            statement = ""
    if statement.strip():
        raise AssertionError("DDL ends with an incomplete SQL statement")


class TaskLifecycleTriggerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        execute_sql_file(self.db, DDL_PATH)
        self.db.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,
                aggregate_type,aggregate_id,task_id,attempt_id,
                correlation_id,causation_event_id,occurred_at_utc,
                recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (1,'genesis','SYSTEM_GENESIS',1,'SYSTEM','system',
                NULL,NULL,'correlation-1',NULL,?,?, '{}',?,?,?)""",
            (NOW, NOW, HASH_A, ZERO_HASH, HASH_A),
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_task(self, status: str = "RECEIVED") -> None:
        self.db.execute(
            """INSERT INTO tasks (
                task_id,request_id,payload_sha256,operation_id,status,priority,
                created_at_utc,updated_at_utc,authorized_at_utc,started_at_utc,
                completed_at_utc,last_event_sequence,failure_code
            ) VALUES ('task-1','request-1',?,'operation-1',?,0,?,?,NULL,NULL,NULL,1,NULL)""",
            (HASH_A, status, NOW, NOW),
        )

    def update_status(self, status: str, *, authorized: bool = False,
                      completed: bool = False) -> None:
        self.db.execute(
            """UPDATE tasks SET status=?,updated_at_utc=?,
                authorized_at_utc=CASE WHEN ? THEN ? ELSE authorized_at_utc END,
                completed_at_utc=CASE WHEN ? THEN ? ELSE completed_at_utc END
                WHERE task_id='task-1'""",
            (status, NOW, int(authorized), NOW, int(completed), NOW),
        )

    def test_new_task_must_start_received(self) -> None:
        with self.assertRaisesRegex(sqlite3.IntegrityError, "start RECEIVED"):
            self.insert_task("PENDING_AUTHORIZATION")

    def test_new_task_accepts_received_at_current_event_tip(self) -> None:
        self.insert_task()
        self.assertEqual(
            self.db.execute("SELECT status,last_event_sequence FROM tasks").fetchone(),
            ("RECEIVED", 1),
        )

    def test_received_to_pending_authorization_is_allowed(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0],
            "PENDING_AUTHORIZATION",
        )

    def test_pending_authorization_to_authorized_requires_timestamp(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "authorized_at_utc"):
            self.update_status("AUTHORIZED")

    def test_pending_authorization_to_authorized_with_timestamp_is_allowed(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        self.update_status("AUTHORIZED", authorized=True)
        self.assertEqual(
            self.db.execute("SELECT status,authorized_at_utc FROM tasks").fetchone(),
            ("AUTHORIZED", NOW),
        )

    def test_invalid_received_to_running_transition_is_rejected(self) -> None:
        self.insert_task()
        # Several BEFORE UPDATE guards can reject this row (for example,
        # transition, authorization timestamp, or started timestamp). SQLite
        # does not guarantee trigger execution order; assert rejection only.
        with self.assertRaises(sqlite3.IntegrityError):
            self.update_status("RUNNING", authorized=True)

    def test_terminal_rejected_task_requires_completion_timestamp(self) -> None:
        self.insert_task()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "completed_at_utc"):
            self.update_status("REJECTED")

    def test_terminal_rejected_task_with_completion_timestamp_is_allowed(self) -> None:
        self.insert_task()
        self.update_status("REJECTED", completed=True)
        self.assertEqual(
            self.db.execute("SELECT status,completed_at_utc FROM tasks").fetchone(),
            ("REJECTED", NOW),
        )

    def test_authorized_timestamp_cannot_be_cleared_after_authorization(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        self.update_status("AUTHORIZED", authorized=True)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "authorized_at_utc"):
            self.db.execute(
                "UPDATE tasks SET authorized_at_utc=NULL WHERE task_id='task-1'"
            )

    def test_terminal_task_completion_timestamp_cannot_be_cleared(self) -> None:
        self.insert_task()
        self.update_status("REJECTED", completed=True)
        with self.assertRaisesRegex(sqlite3.IntegrityError, "completed_at_utc"):
            self.db.execute(
                "UPDATE tasks SET completed_at_utc=NULL WHERE task_id='task-1'"
            )

    def test_task_identity_fields_are_immutable(self) -> None:
        self.insert_task()
        mutations = {
            "task_id": "task-2",
            "request_id": "request-2",
            "payload_sha256": "b" * 64,
            "operation_id": "operation-2",
            "created_at_utc": "2026-01-03T03:04:05.006Z",
        }
        for column, value in mutations.items():
            with self.subTest(column=column):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "identity is immutable"):
                    self.db.execute(
                        f"UPDATE tasks SET {column}=? WHERE task_id='task-1'", (value,)
                    )

    def test_recovery_required_can_transition_to_queued(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        self.update_status("AUTHORIZED", authorized=True)
        self.update_status("QUEUED")
        self.update_status("RECOVERY_REQUIRED")
        self.update_status("QUEUED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "QUEUED"
        )


    def test_authorized_task_can_be_queued(self) -> None:
        self.insert_task()
        self.update_status("PENDING_AUTHORIZATION")
        self.update_status("AUTHORIZED", authorized=True)
        self.update_status("QUEUED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "QUEUED"
        )

    def test_rejected_task_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_task()
        self.update_status("REJECTED", completed=True)
        with self.assertRaises(sqlite3.IntegrityError):
            self.update_status("PENDING_AUTHORIZATION")


if __name__ == "__main__":
    unittest.main()
