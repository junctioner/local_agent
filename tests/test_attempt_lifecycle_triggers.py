"""Behavior tests for CLEA v1 attempt and capability lifecycle triggers.

These tests execute the candidate v0001.sql in isolated in-memory databases.
They are test-only trigger verification, not production stores or services.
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
            candidate = statement.strip()
            if candidate:
                connection.execute(candidate)
            statement = ""
    if statement.strip():
        raise AssertionError("DDL ends with an incomplete SQL statement")


class AttemptLifecycleTriggerTests(unittest.TestCase):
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

    def insert_attempt(self, status: str = "CREATED") -> None:
        self.db.execute(
            """INSERT INTO attempts (
                attempt_id,task_id,attempt_number,authorization_id,status,
                executor_type,executor_instance_id,execution_nonce,input_digest,
                created_at_utc,prepared_at_utc,started_at_utc,heartbeat_at_utc,
                finished_at_utc,process_id,process_created_at_utc,exit_code,
                failure_code,last_event_sequence
            ) VALUES ('attempt-1','task-1',1,'auth-1',?,'local',NULL,
                'nonce-1',?,?,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,1)""",
            (status, HASH_B, NOW),
        )

    def insert_capability(
        self, *, executor_type: str = "local",
        executor_instance_id: str = "executor-1",
        parameter_digest: str = HASH_B,
    ) -> None:
        self.db.execute(
            """INSERT INTO capability_tokens (
                capability_token_id,task_id,attempt_id,authorization_id,
                token_sha256,executor_type,executor_instance_id,operation_id,
                resource_scope_json,parameter_digest,status,issued_at_utc,
                expires_at_utc,consumed_at_utc,revoked_at_utc
            ) VALUES ('cap-1','task-1','attempt-1','auth-1',?,
                ?,?,'operation-1','{}',?,'ACTIVE',?,?,NULL,NULL)""",
            (HASH_A, executor_type, executor_instance_id, parameter_digest, NOW, LATER),
        )

    def insert_confirmation(self, decision: str = "PENDING") -> None:
        decided = None if decision == "PENDING" else NOW
        self.db.execute(
            """INSERT INTO confirmations (
                confirmation_id,task_id,authorization_id,decision,operation_id,
                resource_scope_json,request_digest,policy_version,created_at_utc,
                expires_at_utc,decided_at_utc,confirmation_source,reason_code
            ) VALUES ('confirmation-1','task-1','auth-1',?,'operation-1',
                '{}',?,1,?,?,?,'test',NULL)""",
            (decision, HASH_A, NOW, LATER, decided),
        )

    def prepare_attempt(self) -> None:
        self.insert_attempt()
        self.db.execute(
            """UPDATE attempts
               SET status='PREPARED',prepared_at_utc=?,executor_instance_id='executor-1'
               WHERE attempt_id='attempt-1'""",
            (NOW,),
        )

    def start_attempt(self) -> None:
        self.db.execute(
            """UPDATE attempts SET status='STARTING',started_at_utc=?
               WHERE attempt_id='attempt-1'""",
            (NOW,),
        )

    def test_new_attempt_must_start_created(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_attempt("RUNNING")

    def test_new_attempt_must_reference_current_event_tip(self) -> None:
        self.insert_attempt()
        self.assertEqual(
            self.db.execute("SELECT status,last_event_sequence FROM attempts").fetchone(),
            ("CREATED", 1),
        )

    def test_created_to_prepared_requires_prepared_timestamp(self) -> None:
        self.insert_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE attempts SET status='PREPARED' WHERE attempt_id='attempt-1'")

    def test_created_to_prepared_with_timestamp_is_allowed(self) -> None:
        self.prepare_attempt()
        self.assertEqual(
            self.db.execute("SELECT status,prepared_at_utc FROM attempts").fetchone(),
            ("PREPARED", NOW),
        )

    def test_invalid_created_to_running_transition_is_rejected(self) -> None:
        self.insert_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE attempts SET status='RUNNING',prepared_at_utc=?,
                   started_at_utc=? WHERE attempt_id='attempt-1'""",
                (NOW, NOW),
            )

    def test_prepared_timestamp_cannot_be_cleared(self) -> None:
        self.prepare_attempt()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "prepared_at_utc"):
            self.db.execute(
                "UPDATE attempts SET prepared_at_utc=NULL WHERE attempt_id='attempt-1'"
            )

    def test_started_timestamp_cannot_be_cleared(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "started_at_utc"):
            self.db.execute(
                "UPDATE attempts SET started_at_utc=NULL WHERE attempt_id='attempt-1'"
            )

    def test_finished_timestamp_cannot_be_cleared(self) -> None:
        self.insert_attempt()
        self.db.execute(
            "UPDATE attempts SET status='FAILED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (NOW,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "finished_at_utc"):
            self.db.execute(
                "UPDATE attempts SET finished_at_utc=NULL WHERE attempt_id='attempt-1'"
            )

    def test_attempt_identity_fields_are_immutable(self) -> None:
        self.insert_attempt()
        mutations = {
            "attempt_id": "attempt-2",
            "task_id": "task-2",
            "attempt_number": 2,
            "authorization_id": "auth-2",
            "executor_type": "remote",
            "execution_nonce": "nonce-2",
            "input_digest": HASH_A,
            "created_at_utc": LATER,
        }
        for column, value in mutations.items():
            with self.subTest(column=column):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(
                        f"UPDATE attempts SET {column}=? WHERE attempt_id='attempt-1'",
                        (value,),
                    )

    def test_capability_issue_requires_prepared_attempt(self) -> None:
        self.insert_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_capability()

    def test_capability_issue_rejects_executor_type_mismatch(self) -> None:
        self.prepare_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_capability(executor_type="remote")

    def test_capability_issue_rejects_parameter_digest_mismatch(self) -> None:
        self.prepare_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_capability(parameter_digest=HASH_A)

    def test_capability_issue_is_blocked_by_pending_confirmation(self) -> None:
        self.prepare_attempt()
        self.insert_confirmation("PENDING")
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_capability()

    def test_capability_issue_is_allowed_after_confirmation_approval(self) -> None:
        self.prepare_attempt()
        self.insert_confirmation("PENDING")
        self.db.execute(
            "UPDATE confirmations SET decision='APPROVED',decided_at_utc=? WHERE confirmation_id='confirmation-1'",
            (NOW,),
        )
        self.insert_capability()
        self.assertEqual(
            self.db.execute("SELECT status FROM capability_tokens").fetchone()[0],
            "ACTIVE",
        )

    def test_starting_rejects_capability_with_mismatched_executor_instance(self) -> None:
        self.prepare_attempt()
        self.insert_capability(executor_instance_id="executor-other")
        with self.assertRaises(sqlite3.IntegrityError):
            self.start_attempt()

    def test_starting_requires_matching_active_capability(self) -> None:
        self.prepare_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.start_attempt()

    def test_starting_with_matching_active_capability_is_allowed(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.assertEqual(
            self.db.execute("SELECT status,started_at_utc FROM attempts").fetchone(),
            ("STARTING", NOW),
        )

    def test_starting_is_blocked_by_pending_confirmation(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.insert_confirmation("PENDING")
        with self.assertRaises(sqlite3.IntegrityError):
            self.start_attempt()

    def test_starting_is_allowed_after_confirmation_approval(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.insert_confirmation("PENDING")
        self.db.execute(
            "UPDATE confirmations SET decision='APPROVED',decided_at_utc=? WHERE confirmation_id='confirmation-1'",
            (NOW,),
        )
        self.start_attempt()
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0], "STARTING"
        )

    def test_capability_cannot_be_consumed_before_bound_attempt_starts(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET status='CONSUMED',consumed_at_utc=? WHERE capability_token_id='cap-1'",
                (NOW,),
            )

    def test_consumed_timestamp_requires_fixed_width_utc_format(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK constraint failed"):
            self.db.execute(
                "UPDATE capability_tokens SET status='CONSUMED',consumed_at_utc=? WHERE capability_token_id='cap-1'",
                ("2026-12-15T01:02:03Z",),
            )

    def test_revoked_timestamp_requires_fixed_width_utc_format(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK constraint failed"):
            self.db.execute(
                "UPDATE capability_tokens SET status='REVOKED',revoked_at_utc=? WHERE capability_token_id='cap-1'",
                ("not-a-utc-timestamp",),
            )

    def test_consumed_timestamp_shape_is_checked_on_insert(self) -> None:
        self.prepare_attempt()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "CHECK constraint failed"):
            self.db.execute(
                """INSERT INTO capability_tokens (
                    capability_token_id,task_id,attempt_id,authorization_id,
                    token_sha256,executor_type,executor_instance_id,operation_id,
                    resource_scope_json,parameter_digest,status,issued_at_utc,
                    expires_at_utc,consumed_at_utc,revoked_at_utc
                ) VALUES ('cap-bad','task-1','attempt-1','auth-1',?,
                    'local','executor-1','operation-1','{}',?,'ACTIVE',?,?,?,NULL)""",
                (HASH_A, HASH_B, NOW, LATER, "bad"),
            )

    def test_capability_identity_fields_are_immutable(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        mutations = {
            "capability_token_id": "cap-2",
            "task_id": "task-2",
            "attempt_id": "attempt-2",
            "authorization_id": "auth-2",
            "token_sha256": HASH_B,
            "executor_type": "remote",
            "executor_instance_id": "executor-2",
            "operation_id": "operation-2",
            "resource_scope_json": '{"changed":true}',
            "parameter_digest": HASH_A,
            "issued_at_utc": LATER,
            "expires_at_utc": "2026-01-02T04:05:05.006Z",
        }
        for column, value in mutations.items():
            with self.subTest(column=column):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(
                        f"UPDATE capability_tokens SET {column}=? WHERE capability_token_id='cap-1'",
                        (value,),
                    )

    def test_capability_can_be_consumed_by_bound_starting_attempt(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute(
            "UPDATE capability_tokens SET status='CONSUMED',consumed_at_utc=? WHERE capability_token_id='cap-1'",
            (NOW,),
        )
        self.assertEqual(
            self.db.execute("SELECT status,consumed_at_utc FROM capability_tokens").fetchone(),
            ("CONSUMED", NOW),
        )

    def test_terminal_attempt_requires_finished_timestamp(self) -> None:
        self.insert_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE attempts SET status='FAILED' WHERE attempt_id='attempt-1'")

    def test_successful_attempt_requires_result(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE attempts SET status='SUCCEEDED',finished_at_utc=?
                   WHERE attempt_id='attempt-1'""",
                (LATER,),
            )

    def test_successful_attempt_with_result_is_allowed(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute(
            "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
        )
        self.db.execute(
            """INSERT INTO results (
                result_id,task_id,attempt_id,result_type,content_json,
                content_sha256,created_at_utc
            ) VALUES ('result-1','task-1','attempt-1','text','{}',?,?)""",
            (HASH_A, NOW),
        )
        self.db.execute(
            """UPDATE attempts SET status='SUCCEEDED',finished_at_utc=?
               WHERE attempt_id='attempt-1'""",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0], "SUCCEEDED"
        )


    def test_running_attempt_can_enter_outcome_unknown_then_recovery_required(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute(
            "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
        )
        self.db.execute(
            "UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'"
        )
        self.db.execute(
            "UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'"
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0],
            "RECOVERY_REQUIRED",
        )

    def test_failed_attempt_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_attempt()
        self.db.execute(
            "UPDATE attempts SET status='FAILED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET status='CREATED' WHERE attempt_id='attempt-1'"
            )

    def test_active_capability_can_be_revoked(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.db.execute(
            "UPDATE capability_tokens SET status='REVOKED',revoked_at_utc=? WHERE capability_token_id='cap-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM capability_tokens").fetchone()[0],
            "REVOKED",
        )

    def test_active_capability_can_expire(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.db.execute(
            "UPDATE capability_tokens SET status='EXPIRED' WHERE capability_token_id='cap-1'"
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM capability_tokens").fetchone()[0],
            "EXPIRED",
        )


    def test_recovery_required_attempt_can_finish_failed(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'")
        self.db.execute(
            "UPDATE attempts SET status='FAILED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status,finished_at_utc FROM attempts").fetchone(),
            ("FAILED", LATER),
        )

    def test_running_attempt_can_request_cancellation(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='CANCEL_REQUESTED' WHERE attempt_id='attempt-1'")
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0],
            "CANCEL_REQUESTED",
        )

    def test_cancelled_attempt_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_attempt()
        self.db.execute(
            "UPDATE attempts SET status='CANCELLED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET status='CREATED' WHERE attempt_id='attempt-1'"
            )

    def test_timed_out_attempt_is_terminal_and_cannot_be_reopened(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute(
            "UPDATE attempts SET status='TIMED_OUT',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
            )

    def test_consumed_capability_is_terminal(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute(
            "UPDATE capability_tokens SET status='CONSUMED',consumed_at_utc=? WHERE capability_token_id='cap-1'",
            (NOW,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET status='ACTIVE' WHERE capability_token_id='cap-1'"
            )

    def test_revoked_capability_is_terminal(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.db.execute(
            "UPDATE capability_tokens SET status='REVOKED',revoked_at_utc=? WHERE capability_token_id='cap-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET status='ACTIVE' WHERE capability_token_id='cap-1'"
            )

    def test_expired_capability_is_terminal(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.db.execute(
            "UPDATE capability_tokens SET status='EXPIRED' WHERE capability_token_id='cap-1'"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET status='ACTIVE' WHERE capability_token_id='cap-1'"
            )


    def test_recovery_required_attempt_can_return_to_outcome_unknown(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0],
            "OUTCOME_UNKNOWN",
        )

    def test_recovery_required_attempt_can_finish_cancelled(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'")
        self.db.execute(
            "UPDATE attempts SET status='CANCELLED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM attempts").fetchone()[0],
            "CANCELLED",
        )

    def test_recovery_required_attempt_can_succeed_and_is_terminal(self) -> None:
        self.prepare_attempt()
        self.insert_capability()
        self.start_attempt()
        self.db.execute("UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='OUTCOME_UNKNOWN' WHERE attempt_id='attempt-1'")
        self.db.execute("UPDATE attempts SET status='RECOVERY_REQUIRED' WHERE attempt_id='attempt-1'")
        self.db.execute(
            """INSERT INTO results (
                result_id,task_id,attempt_id,result_type,content_json,
                content_sha256,created_at_utc
            ) VALUES ('result-1','task-1','attempt-1','text','{}',?,?)""",
            (HASH_A, NOW),
        )
        self.db.execute(
            "UPDATE attempts SET status='SUCCEEDED',finished_at_utc=? WHERE attempt_id='attempt-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE attempts SET status='RUNNING' WHERE attempt_id='attempt-1'"
            )


if __name__ == "__main__":
    unittest.main()
