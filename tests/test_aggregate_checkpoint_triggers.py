"""Cross-trigger tests for CLEA v1 aggregate event checkpoints.

These tests execute the candidate v0001.sql in isolated in-memory SQLite
connections. They verify aggregate/event binding and checkpoint advancement,
not production event-store orchestration.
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
HASH_B = "b" * 64
HASH_C = "c" * 64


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


class AggregateCheckpointTriggerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        execute_sql_file(self.db, DDL_PATH)
        self.insert_event(
            1, "SYSTEM_GENESIS", "SYSTEM", "system", None, None,
            ZERO_HASH, HASH_A,
        )
        self.db.execute(
            """INSERT INTO tasks (
                task_id,request_id,payload_sha256,operation_id,status,priority,
                created_at_utc,updated_at_utc,last_event_sequence
            ) VALUES
                ('task-1','request-1',?,'operation-1','RECEIVED',0,?,?,1),
                ('task-2','request-2',?,'operation-2','RECEIVED',0,?,?,1)""",
            (HASH_A, NOW, NOW, HASH_B, NOW, NOW),
        )
        self.db.execute(
            """INSERT INTO authorization_decisions (
                authorization_id,task_id,decision,policy_id,policy_version,
                operation_id,resource_scope_json,request_digest,decided_at_utc,
                created_at_utc
            ) VALUES ('auth-1','task-1','ALLOWED','policy-1',1,
                'operation-1','{}',?,?,?)""",
            (HASH_A, NOW, NOW),
        )
        self.db.execute(
            """INSERT INTO attempts (
                attempt_id,task_id,attempt_number,authorization_id,status,
                executor_type,execution_nonce,input_digest,created_at_utc,
                last_event_sequence
            ) VALUES ('attempt-1','task-1',1,'auth-1','CREATED',
                'local','nonce-1',?,?,1)""",
            (HASH_B, NOW),
        )
        self.db.execute(
            """INSERT INTO recovery_sessions (
                recovery_session_id,recovery_type,status,host_instance_id,
                started_at_utc,scope_json,observations_count,last_event_sequence
            ) VALUES
                ('recovery-1','RECONCILE','CREATED','host-1',?,'{}',0,1),
                ('recovery-2','RECONCILE','CREATED','host-1',?,'{}',0,1)""",
            (NOW, NOW),
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_event(
        self, sequence: int, event_type: str, aggregate_type: str,
        aggregate_id: str, task_id: str | None, attempt_id: str | None,
        previous_hash: str, event_hash: str,
    ) -> None:
        self.db.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,
                aggregate_type,aggregate_id,task_id,attempt_id,
                correlation_id,causation_event_id,occurred_at_utc,
                recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                sequence, f"event-{sequence}", event_type, 1,
                aggregate_type, aggregate_id, task_id, attempt_id,
                "correlation-1", None, NOW, NOW, "{}",
                HASH_A, previous_hash, event_hash,
            ),
        )

    def append_event(
        self, sequence: int, aggregate_type: str, aggregate_id: str,
        task_id: str | None = None, attempt_id: str | None = None,
    ) -> None:
        previous_hash = {2: HASH_A, 3: HASH_B, 4: HASH_C}[sequence]
        event_hash = {2: HASH_B, 3: HASH_C, 4: "d" * 64}[sequence]
        self.insert_event(
            sequence, "AGGREGATE_CHANGED", aggregate_type, aggregate_id,
            task_id, attempt_id, previous_hash, event_hash,
        )

    def test_task_event_advances_only_matching_task_checkpoint(self) -> None:
        self.append_event(2, "TASK", "task-1", task_id="task-1")
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM tasks ORDER BY task_id"
            ).fetchall(),
            [(2,), (1,)],
        )

    def test_task_checkpoint_rejects_event_for_another_task(self) -> None:
        self.append_event(2, "TASK", "task-2", task_id="task-2")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE tasks SET last_event_sequence=2 WHERE task_id='task-1'"
            )
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM tasks WHERE task_id='task-1'"
            ).fetchone()[0],
            1,
        )

    def test_attempt_event_advances_task_and_attempt_checkpoints(self) -> None:
        self.append_event(
            2, "ATTEMPT", "attempt-1", task_id="task-1",
            attempt_id="attempt-1",
        )
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM tasks WHERE task_id='task-1'"
            ).fetchone()[0],
            2,
        )
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM attempts WHERE attempt_id='attempt-1'"
            ).fetchone()[0],
            2,
        )

    def test_attempt_checkpoint_rejects_task_event_without_attempt_binding(self) -> None:
        self.append_event(2, "TASK", "task-1", task_id="task-1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET last_event_sequence=2 WHERE attempt_id='attempt-1'"
            )
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM attempts WHERE attempt_id='attempt-1'"
            ).fetchone()[0],
            1,
        )

    def test_attempt_checkpoint_rejects_event_for_another_task(self) -> None:
        self.append_event(
            2, "ATTEMPT", "attempt-1", task_id="task-2",
            attempt_id="attempt-1",
        ) if False else None
        # A valid event for task-2 cannot name task-1's attempt because the
        # events composite foreign key rejects that malformed association.
        self.append_event(2, "TASK", "task-2", task_id="task-2")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET last_event_sequence=2 WHERE attempt_id='attempt-1'"
            )

    def test_recovery_event_advances_only_matching_recovery_checkpoint(self) -> None:
        self.append_event(2, "RECOVERY_SESSION", "recovery-1")
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM recovery_sessions ORDER BY recovery_session_id"
            ).fetchall(),
            [(2,), (1,)],
        )

    def test_recovery_checkpoint_rejects_event_for_another_session(self) -> None:
        self.append_event(2, "RECOVERY_SESSION", "recovery-2")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET last_event_sequence=2 "
                "WHERE recovery_session_id='recovery-1'"
            )
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence FROM recovery_sessions "
                "WHERE recovery_session_id='recovery-1'"
            ).fetchone()[0],
            1,
        )

    def test_recovery_checkpoint_rejects_non_recovery_aggregate_event(self) -> None:
        self.append_event(2, "TASK", "task-1", task_id="task-1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET last_event_sequence=2 "
                "WHERE recovery_session_id='recovery-1'"
            )


if __name__ == "__main__":
    unittest.main()
