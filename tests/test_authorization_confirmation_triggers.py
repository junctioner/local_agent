"""Behavior tests for CLEA v1 authorization and confirmation triggers.

These tests execute the candidate v0001.sql in isolated in-memory databases.
They do not exercise production services or a production database.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"
NOW = "2026-01-02T03:04:05.006Z"
LATER = "2026-01-02T03:05:05.006Z"
HASH_A = "a" * 64
HASH_B = "b" * 64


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


class AuthorizationConfirmationTriggerTests(unittest.TestCase):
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
            (NOW, NOW, HASH_A, "0" * 64, HASH_A),
        )
        self.db.execute(
            """INSERT INTO tasks (
                task_id,request_id,payload_sha256,operation_id,status,priority,
                created_at_utc,updated_at_utc,last_event_sequence
            ) VALUES ('task-1','request-1',?,'operation-1','RECEIVED',0,?,?,1)""",
            (HASH_A, NOW, NOW),
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_authorization(
        self, decision: str = "ALLOWED", operation_id: str = "operation-1",
        scope: str = "{}", digest: str = HASH_A, policy_version: int = 1,
    ) -> None:
        self.db.execute(
            """INSERT INTO authorization_decisions (
                authorization_id,task_id,decision,policy_id,policy_version,
                operation_id,resource_scope_json,request_digest,decided_at_utc,
                expires_at_utc,reason_code,created_at_utc
            ) VALUES ('auth-1','task-1',?,'policy-1',?,?,?, ?,?,NULL,NULL,?)""",
            (decision, policy_version, operation_id, scope, digest, NOW, NOW),
        )

    def insert_confirmation(
        self, decision: str = "PENDING", authorization_id: str = "auth-1",
        operation_id: str = "operation-1", scope: str = "{}",
        digest: str = HASH_A, policy_version: int = 1,
    ) -> None:
        decided_at = None if decision == "PENDING" else NOW
        self.db.execute(
            """INSERT INTO confirmations (
                confirmation_id,task_id,authorization_id,decision,operation_id,
                resource_scope_json,request_digest,policy_version,created_at_utc,
                expires_at_utc,decided_at_utc,confirmation_source,reason_code
            ) VALUES ('confirmation-1','task-1',?,?, ?,?,?, ?,?,?,?,'test',NULL)""",
            (authorization_id, decision, operation_id, scope, digest,
             policy_version, NOW, LATER, decided_at),
        )

    def test_authorization_decision_update_is_rejected(self) -> None:
        self.insert_authorization()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            self.db.execute(
                "UPDATE authorization_decisions SET decision='DENIED' WHERE authorization_id='auth-1'"
            )

    def test_authorization_decision_delete_is_rejected(self) -> None:
        self.insert_authorization()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            self.db.execute("DELETE FROM authorization_decisions WHERE authorization_id='auth-1'")

    def test_confirmation_must_start_pending(self) -> None:
        self.insert_authorization()
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_confirmation("APPROVED")

    def test_confirmation_accepts_exact_allowed_authorization_binding(self) -> None:
        self.insert_authorization()
        self.insert_confirmation()
        self.assertEqual(
            self.db.execute("SELECT decision FROM confirmations").fetchone()[0],
            "PENDING",
        )

    def test_confirmation_rejects_denied_authorization(self) -> None:
        self.insert_authorization("DENIED")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "allowed authorization"):
            self.insert_confirmation()

    def test_confirmation_rejects_mismatched_authorization_fields(self) -> None:
        mismatches = (
            {"operation_id": "operation-other"},
            {"scope": '{"resource":"other"}'},
            {"digest": HASH_B},
            {"policy_version": 2},
        )
        for index, mismatch in enumerate(mismatches):
            with self.subTest(mismatch=mismatch):
                savepoint = "mismatch_" + str(index)
                self.db.execute("SAVEPOINT " + savepoint)
                self.insert_authorization()
                with self.assertRaisesRegex(sqlite3.IntegrityError, "allowed authorization"):
                    self.insert_confirmation(**mismatch)
                self.db.execute("ROLLBACK TO " + savepoint)
                self.db.execute("RELEASE " + savepoint)

    def test_pending_confirmation_rejects_prepopulated_decision_timestamp(self) -> None:
        self.insert_authorization()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO confirmations (
                    confirmation_id,task_id,authorization_id,decision,operation_id,
                    resource_scope_json,request_digest,policy_version,created_at_utc,
                    expires_at_utc,decided_at_utc,confirmation_source,reason_code
                ) VALUES ('confirmation-1','task-1','auth-1','PENDING','operation-1',
                    '{}',?,1,?,?,?,'test',NULL)""",
                (HASH_A, NOW, LATER, NOW),
            )

    def test_pending_confirmation_can_transition_to_approved(self) -> None:
        self.insert_authorization()
        self.insert_confirmation()
        self.db.execute(
            "UPDATE confirmations SET decision='APPROVED',decided_at_utc=? WHERE confirmation_id='confirmation-1'",
            (NOW,),
        )
        self.assertEqual(
            self.db.execute("SELECT decision,decided_at_utc FROM confirmations").fetchone(),
            ("APPROVED", NOW),
        )

    def test_pending_confirmation_can_transition_to_each_terminal_decision(self) -> None:
        for index, decision in enumerate(("APPROVED", "REJECTED", "EXPIRED", "REVOKED")):
            with self.subTest(decision=decision):
                savepoint = "terminal_" + str(index)
                self.db.execute("SAVEPOINT " + savepoint)
                self.insert_authorization()
                self.insert_confirmation()
                self.db.execute(
                    "UPDATE confirmations SET decision=?,decided_at_utc=? WHERE confirmation_id='confirmation-1'",
                    (decision, NOW),
                )
                self.assertEqual(
                    self.db.execute("SELECT decision FROM confirmations").fetchone()[0],
                    decision,
                )
                self.db.execute("ROLLBACK TO " + savepoint)
                self.db.execute("RELEASE " + savepoint)

    def test_terminal_confirmation_cannot_be_reopened_or_changed(self) -> None:
        self.insert_authorization()
        self.insert_confirmation()
        self.db.execute(
            "UPDATE confirmations SET decision='APPROVED',decided_at_utc=? WHERE confirmation_id='confirmation-1'",
            (NOW,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "terminal confirmation"):
            self.db.execute(
                "UPDATE confirmations SET decision='PENDING',decided_at_utc=NULL WHERE confirmation_id='confirmation-1'"
            )

    def test_confirmation_identity_fields_are_immutable(self) -> None:
        self.insert_authorization()
        self.insert_confirmation()
        mutations = {
            "task_id": "task-other",
            "authorization_id": "auth-other",
            "operation_id": "operation-other",
            "resource_scope_json": '{"other":true}',
            "request_digest": HASH_B,
            "policy_version": 2,
            "created_at_utc": LATER,
            "expires_at_utc": "2026-01-02T03:06:05.006Z",
        }
        for column, value in mutations.items():
            with self.subTest(column=column):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "identity is immutable"):
                    self.db.execute(
                        f"UPDATE confirmations SET {column}=? WHERE confirmation_id='confirmation-1'",
                        (value,),
                    )

    def test_confirmation_cannot_be_deleted(self) -> None:
        self.insert_authorization()
        self.insert_confirmation()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "cannot be deleted"):
            self.db.execute("DELETE FROM confirmations WHERE confirmation_id='confirmation-1'")


if __name__ == "__main__":
    unittest.main()
