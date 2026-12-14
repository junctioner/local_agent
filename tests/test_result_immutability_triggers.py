"""Result append-only trigger behavior tests against candidate v0001.sql."""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"
NOW = "2026-01-02T03:04:05.006Z"
HASH_A = "a" * 64
HASH_B = "b" * 64
ZERO_HASH = "0" * 64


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


class ResultImmutabilityTriggerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        execute_sql_file(self.db, DDL_PATH)
        self.db.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,aggregate_type,
                aggregate_id,task_id,attempt_id,correlation_id,causation_event_id,
                occurred_at_utc,recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (1,'genesis','SYSTEM_GENESIS',1,'SYSTEM','system',
                NULL,NULL,'correlation-1',NULL,?,?, '{}',?,?,?)""",
            (NOW, NOW, HASH_A, ZERO_HASH, HASH_A),
        )
        self.db.execute(
            """INSERT INTO tasks (
                task_id,request_id,payload_sha256,operation_id,status,priority,
                created_at_utc,updated_at_utc,last_event_sequence
            ) VALUES ('task-1','request-1',?,'operation-1','RECEIVED',0,?,?,1)""",
            (HASH_A, NOW, NOW),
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
            """INSERT INTO results (
                result_id,task_id,attempt_id,result_type,content_json,
                content_sha256,created_at_utc
            ) VALUES ('result-1','task-1','attempt-1','text','{"value":1}',?,?)""",
            (HASH_A, NOW),
        )

    def tearDown(self) -> None:
        self.db.close()

    def test_result_update_is_rejected(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE results SET content_json=? WHERE result_id='result-1'",
                ('{"value":2}',),
            )

    def test_result_delete_is_rejected(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM results WHERE result_id='result-1'")

    def test_result_remains_unchanged_after_rejected_mutations(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE results SET content_sha256=? WHERE result_id='result-1'",
                (HASH_B,),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM results WHERE result_id='result-1'")
        self.assertEqual(
            self.db.execute(
                "SELECT content_json,content_sha256 FROM results WHERE result_id='result-1'"
            ).fetchone(),
            ('{"value":1}', HASH_A),
        )


if __name__ == "__main__":
    unittest.main()
