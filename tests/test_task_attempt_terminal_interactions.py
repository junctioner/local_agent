"""Cross-aggregate Task/Attempt terminal invariant tests for CLEA v1.

Runs candidate v0001.sql in isolated in-memory SQLite. This is not a
production TaskStore, AttemptStore, or event orchestration integration test.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"
NOW = "2026-01-02T03:04:05.006Z"
LATER = "2026-01-02T03:05:05.006Z"
ZERO_HASH = "0" * 64
HASH_A = "a" * 64
HASH_B = "b" * 64


def execute_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    statement = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            if statement.strip():
                connection.execute(statement)
            statement = ""
    if statement.strip():
        raise AssertionError("DDL ends with an incomplete SQL statement")


class TaskAttemptTerminalInteractionTests(unittest.TestCase):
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
        self.db.execute(
            """INSERT INTO tasks (
                task_id,request_id,payload_sha256,operation_id,status,priority,
                created_at_utc,updated_at_utc,authorized_at_utc,started_at_utc,
                completed_at_utc,last_event_sequence,failure_code
            ) VALUES ('task-1','request-1',?,'operation-1','RECEIVED',0,?,?,NULL,NULL,NULL,1,NULL)""",
            (HASH_A, NOW, NOW),
        )
        self.db.execute(
            """INSERT INTO authorization_decisions (
                authorization_id,task_id,decision,policy_id,policy_version,
                operation_id,resource_scope_json,request_digest,decided_at_utc,
                expires_at_utc,reason_code,created_at_utc
            ) VALUES ('auth-1','task-1','ALLOWED','policy-1',1,'operation-1',
                '{}',?,?,NULL,NULL,?)""",
            (HASH_A, NOW, NOW),
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_attempt(self) -> None:
        self.db.execute(
            """INSERT INTO attempts (
                attempt_id,task_id,attempt_number,authorization_id,status,
                executor_type,executor_instance_id,execution_nonce,input_digest,
                created_at_utc,prepared_at_utc,started_at_utc,heartbeat_at_utc,
                finished_at_utc,process_id,process_created_at_utc,exit_code,
                failure_code,last_event_sequence
            ) VALUES ('attempt-1','task-1',1,'auth-1','CREATED','local',NULL,
                'nonce-1',?,?,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,1)""",
            (HASH_B, NOW),
        )

    def prepare_and_start_attempt(self) -> None:
        self.insert_attempt()
        self.db.execute(
            """UPDATE attempts SET status='PREPARED',prepared_at_utc=?,
                executor_instance_id='executor-1' WHERE attempt_id='attempt-1'""",
            (NOW,),
        )
        self.db.execute(
            """INSERT INTO capability_tokens (
                capability_token_id,task_id,attempt_id,authorization_id,
                token_sha256,executor_type,executor_instance_id,operation_id,
                resource_scope_json,parameter_digest,status,issued_at_utc,
                expires_at_utc,consumed_at_utc,revoked_at_utc
            ) VALUES ('cap-1','task-1','attempt-1','auth-1',?,
                'local','executor-1','operation-1','{}',?,'ACTIVE',?,?,NULL,NULL)""",
            (HASH_A, HASH_B, NOW, LATER),
        )
        self.db.execute(
            "UPDATE attempts SET status='STARTING',started_at_utc=? WHERE attempt_id='attempt-1'",
            (NOW,),
        )

    def authorize_and_queue_task(self) -> None:
        self.db.execute(
            "UPDATE tasks SET status='PENDING_AUTHORIZATION',updated_at_utc=? WHERE task_id='task-1'",
            (NOW,),
        )
        self.db.execute(
            """UPDATE tasks SET status='AUTHORIZED',authorized_at_utc=?,
                updated_at_utc=? WHERE task_id='task-1'""",
            (NOW, NOW),
        )
        self.db.execute(
            "UPDATE tasks SET status='QUEUED',updated_at_utc=? WHERE task_id='task-1'",
            (NOW,),
        )

    def start_task(self) -> None:
        self.db.execute(
            """UPDATE tasks SET status='RUNNING',started_at_utc=?,
                updated_at_utc=? WHERE task_id='task-1'""",
            (NOW, NOW),
        )

    def start_task_with_active_attempt(self) -> None:
        self.prepare_and_start_attempt()
        self.authorize_and_queue_task()
        self.start_task()

    def finish_attempt(self, status: str) -> None:
        if status == "SUCCEEDED":
            self.db.execute(
                """INSERT INTO results (
                    result_id,task_id,attempt_id,result_type,content_json,
                    content_sha256,created_at_utc
                ) VALUES ('result-1','task-1','attempt-1','text','{}',?,?)""",
                (HASH_A, NOW),
            )
        self.db.execute(
            """UPDATE attempts SET status=?,finished_at_utc=?
                WHERE attempt_id='attempt-1'""",
            (status, LATER),
        )

    def finish_task(self, status: str) -> None:
        self.db.execute(
            """UPDATE tasks SET status=?,completed_at_utc=?,updated_at_utc=?
                WHERE task_id='task-1'""",
            (status, LATER, LATER),
        )

    def test_running_task_requires_active_or_unresolved_attempt(self) -> None:
        self.authorize_and_queue_task()
        with self.assertRaises(sqlite3.IntegrityError):
            self.start_task()
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "QUEUED"
        )

    def test_running_task_is_allowed_with_starting_attempt(self) -> None:
        self.prepare_and_start_attempt()
        self.authorize_and_queue_task()
        self.start_task()
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "RUNNING"
        )

    def test_task_succeeded_requires_successful_attempt_and_result(self) -> None:
        self.prepare_and_start_attempt()
        self.authorize_and_queue_task()
        self.start_task()
        with self.assertRaises(sqlite3.IntegrityError):
            self.finish_task("SUCCEEDED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "RUNNING"
        )

    def test_task_succeeded_is_allowed_after_successful_attempt_and_result(self) -> None:
        self.prepare_and_start_attempt()
        self.authorize_and_queue_task()
        self.start_task()
        self.db.execute(
            "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
        )
        self.finish_attempt("SUCCEEDED")
        self.finish_task("SUCCEEDED")
        self.assertEqual(
            self.db.execute("SELECT status,completed_at_utc FROM tasks").fetchone(),
            ("SUCCEEDED", LATER),
        )

    def test_task_failed_rejects_active_attempt(self) -> None:
        self.start_task_with_active_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.finish_task("FAILED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "RUNNING"
        )

    def test_task_failed_is_allowed_after_attempt_failed(self) -> None:
        self.start_task_with_active_attempt()
        self.finish_attempt("FAILED")
        self.finish_task("FAILED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "FAILED"
        )

    def test_task_cancelled_rejects_unresolved_attempt(self) -> None:
        self.start_task_with_active_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.finish_task("CANCELLED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "RUNNING"
        )

    def test_task_cancelled_is_allowed_after_attempt_cancelled(self) -> None:
        self.start_task_with_active_attempt()
        self.finish_attempt("CANCELLED")
        self.finish_task("CANCELLED")
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0], "CANCELLED"
        )


    def test_running_task_can_request_cancellation(self) -> None:
        self.start_task_with_active_attempt()
        self.db.execute(
            "UPDATE tasks SET status='CANCEL_REQUESTED',updated_at_utc=? WHERE task_id='task-1'",
            (NOW,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0],
            "CANCEL_REQUESTED",
        )

    def test_failed_task_is_terminal_and_cannot_be_reopened(self) -> None:
        self.start_task_with_active_attempt()
        self.finish_attempt("FAILED")
        self.finish_task("FAILED")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE tasks SET status='RECEIVED' WHERE task_id='task-1'"
            )

    def test_cancelled_task_is_terminal_and_cannot_be_reopened(self) -> None:
        self.start_task_with_active_attempt()
        self.finish_attempt("CANCELLED")
        self.finish_task("CANCELLED")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE tasks SET status='RECEIVED' WHERE task_id='task-1'"
            )

    def test_succeeded_task_is_terminal_and_cannot_be_reopened(self) -> None:
        self.start_task_with_active_attempt()
        self.db.execute(
            "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
        )
        self.finish_attempt("SUCCEEDED")
        self.finish_task("SUCCEEDED")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE tasks SET status='RECEIVED' WHERE task_id='task-1'"
            )


    def test_recovery_required_task_can_resume_running_with_unresolved_attempt(self) -> None:
        self.start_task_with_active_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'")
        self.db.execute(
            "UPDATE tasks SET status='RECOVERY_REQUIRED',updated_at_utc=? WHERE task_id='task-1'",
            (NOW,),
        )
        self.db.execute(
            "UPDATE tasks SET status='RUNNING',updated_at_utc=? WHERE task_id='task-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM tasks").fetchone()[0],
            "RUNNING",
        )


if __name__ == "__main__":
    unittest.main()
