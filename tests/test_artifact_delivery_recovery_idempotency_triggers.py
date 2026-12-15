"""Behavior tests for CLEA v1 artifact, delivery, recovery and idempotency triggers.

All tests use the candidate v0001.sql in isolated in-memory SQLite databases.
They do not exercise production services or storage/delivery implementations.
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


class ArtifactDeliveryRecoveryIdempotencyTests(unittest.TestCase):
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
            ) VALUES ('result-1','task-1','attempt-1','text','{}',?,?)""",
            (HASH_A, NOW),
        )

    def tearDown(self) -> None:
        self.db.close()

    def insert_artifact(self, status: str = "STAGING") -> None:
        self.db.execute(
            """INSERT INTO artifacts (
                artifact_id,result_id,artifact_type,display_name,storage_key,
                sha256,size_bytes,media_type,status,created_at_utc
            ) VALUES ('artifact-1','result-1','FILE','output.txt','key-1',
                ?,12,'text/plain',?,?)""",
            (HASH_A, status, NOW),
        )

    def insert_delivery(self, status: str = "PENDING") -> None:
        self.db.execute(
            """INSERT INTO deliveries (
                delivery_id,result_id,destination_id,delivery_key,status,
                payload_sha256,attempt_count,created_at_utc,updated_at_utc
            ) VALUES ('delivery-1','result-1','destination-1','key-1',?,
                ?,0,?,?)""",
            (status, HASH_A, NOW, NOW),
        )

    def insert_recovery(self, status: str = "CREATED") -> None:
        self.db.execute(
            """INSERT INTO recovery_sessions (
                recovery_session_id,recovery_type,status,host_instance_id,
                started_at_utc,scope_json,observations_count,last_event_sequence
            ) VALUES ('recovery-1','RECONCILE',?,'host-1',?,'{}',0,1)""",
            (status, NOW),
        )

    def insert_observation(self) -> None:
        self.db.execute(
            """INSERT INTO recovery_observations (
                observation_id,recovery_session_id,subject_type,subject_id,
                observation_type,observed_at_utc,outcome,evidence_json,
                evidence_sha256,source
            ) VALUES ('observation-1','recovery-1','ATTEMPT','attempt-1',
                'STATUS_CHECK',?,'FOUND','{}',?,'test')""",
            (NOW, HASH_A),
        )

    def insert_idempotency(self, status: str = "PENDING") -> None:
        self.db.execute(
            """INSERT INTO operation_idempotency (
                idempotency_id,attempt_id,operation_key,operation_id,
                parameter_digest,status,created_at_utc,updated_at_utc
            ) VALUES ('idem-1','attempt-1','operation-key-1','operation-1',
                ?,?,?,?)""",
            (HASH_B, status, NOW, NOW),
        )

    def test_artifact_must_start_staging(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_artifact("AVAILABLE")

    def test_artifact_available_requires_publish_timestamp(self) -> None:
        self.insert_artifact()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE artifacts SET status='AVAILABLE' WHERE artifact_id='artifact-1'")

    def test_artifact_lifecycle_and_terminal_timestamps(self) -> None:
        self.insert_artifact()
        self.db.execute("UPDATE artifacts SET status='AVAILABLE',published_at_utc=? WHERE artifact_id='artifact-1'", (NOW,))
        self.db.execute("UPDATE artifacts SET status='EXPIRED',expires_at_utc=? WHERE artifact_id='artifact-1'", (LATER,))
        self.db.execute("UPDATE artifacts SET status='REVOKED' WHERE artifact_id='artifact-1'")
        self.db.execute("UPDATE artifacts SET status='DELETED',deleted_at_utc=? WHERE artifact_id='artifact-1'", (LATER,))
        self.assertEqual(self.db.execute("SELECT status FROM artifacts").fetchone()[0], "DELETED")

    def test_expiry_timestamp_cannot_be_cleared_after_expiration(self) -> None:
        self.insert_artifact()
        self.db.execute(
            "UPDATE artifacts SET status='AVAILABLE',published_at_utc=? WHERE artifact_id='artifact-1'",
            (NOW,),
        )
        self.db.execute(
            "UPDATE artifacts SET status='EXPIRED',expires_at_utc=? WHERE artifact_id='artifact-1'",
            (LATER,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "expiry timestamp"):
            self.db.execute(
                "UPDATE artifacts SET expires_at_utc=NULL WHERE artifact_id='artifact-1'"
            )

    def test_deletion_timestamp_cannot_be_cleared_after_deletion(self) -> None:
        self.insert_artifact()
        self.db.execute(
            "UPDATE artifacts SET status='REVOKED' WHERE artifact_id='artifact-1'"
        )
        self.db.execute(
            "UPDATE artifacts SET status='DELETED',deleted_at_utc=? WHERE artifact_id='artifact-1'",
            (LATER,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "deletion timestamp"):
            self.db.execute(
                "UPDATE artifacts SET deleted_at_utc=NULL WHERE artifact_id='artifact-1'"
            )

    def test_artifact_invalid_transition_is_rejected(self) -> None:
        self.insert_artifact()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE artifacts SET status='EXPIRED',expires_at_utc=? WHERE artifact_id='artifact-1'", (NOW,))

    def test_artifact_identity_is_immutable(self) -> None:
        self.insert_artifact()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE artifacts SET storage_key='other' WHERE artifact_id='artifact-1'")

    def test_delivery_must_start_pending(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_delivery("SENDING")

    def test_delivery_sending_requires_exactly_one_attempt_increment(self) -> None:
        self.insert_delivery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE deliveries SET status='SENDING' WHERE delivery_id='delivery-1'")
        self.db.execute("UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'")
        self.assertEqual(self.db.execute("SELECT attempt_count FROM deliveries").fetchone()[0], 1)

    def test_delivery_attempt_count_cannot_decrease(self) -> None:
        self.insert_delivery()
        self.db.execute("UPDATE deliveries SET attempt_count=2 WHERE delivery_id='delivery-1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE deliveries SET attempt_count=1 WHERE delivery_id='delivery-1'")

    def test_delivery_retry_cycle_increments_each_send(self) -> None:
        self.insert_delivery()
        self.db.execute("UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'")
        self.db.execute("UPDATE deliveries SET status='RETRYABLE_FAILURE',last_error_code='TEMP' WHERE delivery_id='delivery-1'")
        self.db.execute("UPDATE deliveries SET status='SENDING',attempt_count=2 WHERE delivery_id='delivery-1'")
        self.assertEqual(self.db.execute("SELECT status,attempt_count FROM deliveries").fetchone(), ("SENDING", 2))

    def test_delivered_requires_timestamp_and_receipt(self) -> None:
        self.insert_delivery()
        self.db.execute("UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE deliveries SET status='DELIVERED',delivered_at_utc=? WHERE delivery_id='delivery-1'", (NOW,))
        self.db.execute("UPDATE deliveries SET status='DELIVERED',delivered_at_utc=?,receipt_json='{}' WHERE delivery_id='delivery-1'", (NOW,))
        self.assertEqual(self.db.execute("SELECT status FROM deliveries").fetchone()[0], "DELIVERED")

    def test_delivery_invalid_state_transitions_are_rejected(self) -> None:
        self.insert_delivery()

        # PENDING -> DELIVERED is not an allowed edge. Supply terminal fields
        # so the receipt invariant cannot be the reason for rejection.
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE deliveries
                   SET status='DELIVERED',delivered_at_utc=?,receipt_json='{}'
                   WHERE delivery_id='delivery-1'""",
                (NOW,),
            )

        # PENDING -> SENDING is valid only with exactly one attempt increment.
        self.db.execute(
            "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
        )
        # SENDING -> PENDING is forbidden.
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE deliveries SET status='PENDING' WHERE delivery_id='delivery-1'"
            )

        self.db.execute(
            "UPDATE deliveries SET status='RETRYABLE_FAILURE',last_error_code='TEMP' WHERE delivery_id='delivery-1'"
        )
        # RETRYABLE_FAILURE -> DELIVERED is forbidden; required receipt data
        # is present so the state-transition guard is independently exercised.
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """UPDATE deliveries
                   SET status='DELIVERED',delivered_at_utc=?,receipt_json='{}'
                   WHERE delivery_id='delivery-1'""",
                (LATER,),
            )

    def test_delivery_identity_is_immutable(self) -> None:
        self.insert_delivery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE deliveries SET delivery_key='other' WHERE delivery_id='delivery-1'")

    def test_delivered_receipt_cannot_be_cleared(self) -> None:
        self.insert_delivery()
        self.db.execute(
            "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
        )
        self.db.execute(
            "UPDATE deliveries SET status='DELIVERED',delivered_at_utc=?,receipt_json='{}' WHERE delivery_id='delivery-1'",
            (LATER,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "timestamp and receipt"):
            self.db.execute(
                "UPDATE deliveries SET receipt_json=NULL WHERE delivery_id='delivery-1'"
            )

    def test_recovery_session_must_start_created_at_event_tip(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_recovery("RUNNING")
        self.insert_recovery()
        self.assertEqual(self.db.execute("SELECT status,last_event_sequence FROM recovery_sessions").fetchone(), ("CREATED", 1))

    def test_recovery_session_lifecycle(self) -> None:
        self.insert_recovery()
        self.db.execute("UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'")
        self.db.execute("UPDATE recovery_sessions SET status='COMPLETED',finished_at_utc=? WHERE recovery_session_id='recovery-1'", (LATER,))
        self.assertEqual(self.db.execute("SELECT status FROM recovery_sessions").fetchone()[0], "COMPLETED")

    def test_recovery_invalid_transition_is_rejected(self) -> None:
        self.insert_recovery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE recovery_sessions SET status='COMPLETED',finished_at_utc=? WHERE recovery_session_id='recovery-1'", (LATER,))

    def test_recovery_identity_is_immutable(self) -> None:
        self.insert_recovery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE recovery_sessions SET scope_json=? WHERE recovery_session_id='recovery-1'", ('{"changed":true}',))

    def test_observation_requires_running_recovery(self) -> None:
        self.insert_recovery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_observation()

    def test_observation_increments_count_and_is_immutable(self) -> None:
        self.insert_recovery()
        self.db.execute("UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'")
        self.insert_observation()
        self.assertEqual(self.db.execute("SELECT observations_count FROM recovery_sessions").fetchone()[0], 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE recovery_observations SET outcome='CHANGED' WHERE observation_id='observation-1'")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM recovery_observations WHERE observation_id='observation-1'")

    def test_observation_count_cannot_be_manually_diverged(self) -> None:
        self.insert_recovery()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE recovery_sessions SET observations_count=1 WHERE recovery_session_id='recovery-1'")

    def test_idempotency_must_start_pending(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.insert_idempotency("COMPLETED")

    def test_idempotency_pending_can_become_outcome_unknown_then_completed(self) -> None:
        self.insert_idempotency()
        self.db.execute("UPDATE operation_idempotency SET status='OUTCOME_UNKNOWN' WHERE idempotency_id='idem-1'")
        self.db.execute("UPDATE operation_idempotency SET status='COMPLETED',completed_at_utc=?,result_digest=? WHERE idempotency_id='idem-1'", (LATER, HASH_A))
        self.assertEqual(self.db.execute("SELECT status FROM operation_idempotency").fetchone()[0], "COMPLETED")

    def test_completed_idempotency_timestamp_cannot_be_cleared(self) -> None:
        self.insert_idempotency()
        self.db.execute(
            "UPDATE operation_idempotency SET status='COMPLETED',completed_at_utc=?,result_digest=? WHERE idempotency_id='idem-1'",
            (LATER, HASH_A),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "completion and result digest"):
            self.db.execute(
                "UPDATE operation_idempotency SET completed_at_utc=NULL WHERE idempotency_id='idem-1'"
            )

    def test_idempotency_completed_requires_terminal_fields(self) -> None:
        self.insert_idempotency()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE operation_idempotency SET status='COMPLETED' WHERE idempotency_id='idem-1'")

    def test_idempotency_failed_requires_terminal_fields(self) -> None:
        self.insert_idempotency()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE operation_idempotency SET status='FAILED' WHERE idempotency_id='idem-1'")

    def test_idempotency_terminal_state_cannot_be_reopened(self) -> None:
        self.insert_idempotency()
        self.db.execute("UPDATE operation_idempotency SET status='COMPLETED',completed_at_utc=?,result_digest=? WHERE idempotency_id='idem-1'", (LATER, HASH_A))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE operation_idempotency SET status='PENDING',completed_at_utc=NULL,result_digest=NULL WHERE idempotency_id='idem-1'")

    def test_idempotency_identity_is_immutable(self) -> None:
        self.insert_idempotency()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE operation_idempotency SET operation_key='other' WHERE idempotency_id='idem-1'")


    def test_deleted_artifact_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_artifact()
        self.db.execute(
            "UPDATE artifacts SET status='AVAILABLE',published_at_utc=? WHERE artifact_id='artifact-1'",
            (NOW,),
        )
        self.db.execute(
            "UPDATE artifacts SET status='DELETED',deleted_at_utc=? WHERE artifact_id='artifact-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE artifacts SET status='AVAILABLE' WHERE artifact_id='artifact-1'"
            )

    def test_delivery_can_enter_permanent_failure_and_cannot_be_reopened(self) -> None:
        self.insert_delivery()
        self.db.execute(
            "UPDATE deliveries SET status='PERMANENT_FAILURE',last_error_code='PERM' WHERE delivery_id='delivery-1'"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
            )

    def test_recovery_can_finish_blocked_and_is_terminal(self) -> None:
        self.insert_recovery()
        self.db.execute(
            "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
        )
        self.db.execute(
            "UPDATE recovery_sessions SET status='BLOCKED',finished_at_utc=? WHERE recovery_session_id='recovery-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM recovery_sessions").fetchone()[0],
            "BLOCKED",
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
            )

    def test_recovery_can_finish_failed_and_is_terminal(self) -> None:
        self.insert_recovery()
        self.db.execute(
            "UPDATE recovery_sessions SET status='FAILED',finished_at_utc=? WHERE recovery_session_id='recovery-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM recovery_sessions").fetchone()[0],
            "FAILED",
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
            )


    def test_sending_delivery_can_enter_permanent_failure(self) -> None:
        self.insert_delivery()
        self.db.execute(
            "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
        )
        self.db.execute(
            "UPDATE deliveries SET status='PERMANENT_FAILURE',last_error_code='PERM' WHERE delivery_id='delivery-1'"
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM deliveries").fetchone()[0],
            "PERMANENT_FAILURE",
        )

    def test_retryable_delivery_can_enter_permanent_failure(self) -> None:
        self.insert_delivery()
        self.db.execute(
            "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
        )
        self.db.execute(
            "UPDATE deliveries SET status='RETRYABLE_FAILURE',last_error_code='TEMP' WHERE delivery_id='delivery-1'"
        )
        self.db.execute(
            "UPDATE deliveries SET status='PERMANENT_FAILURE',last_error_code='PERM' WHERE delivery_id='delivery-1'"
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM deliveries").fetchone()[0],
            "PERMANENT_FAILURE",
        )

    def test_delivered_delivery_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_delivery()
        self.db.execute(
            "UPDATE deliveries SET status='SENDING',attempt_count=1 WHERE delivery_id='delivery-1'"
        )
        self.db.execute(
            "UPDATE deliveries SET status='DELIVERED',delivered_at_utc=?,receipt_json='{}' WHERE delivery_id='delivery-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE deliveries SET status='SENDING',attempt_count=2 WHERE delivery_id='delivery-1'"
            )

    def test_running_recovery_can_finish_failed(self) -> None:
        self.insert_recovery()
        self.db.execute(
            "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
        )
        self.db.execute(
            "UPDATE recovery_sessions SET status='FAILED',finished_at_utc=? WHERE recovery_session_id='recovery-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status,finished_at_utc FROM recovery_sessions").fetchone(),
            ("FAILED", LATER),
        )

    def test_idempotency_pending_can_complete_directly(self) -> None:
        self.insert_idempotency()
        self.db.execute(
            "UPDATE operation_idempotency SET status='COMPLETED',completed_at_utc=?,result_digest=? WHERE idempotency_id='idem-1'",
            (LATER, HASH_A),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM operation_idempotency").fetchone()[0],
            "COMPLETED",
        )

    def test_idempotency_pending_can_fail_directly(self) -> None:
        self.insert_idempotency()
        self.db.execute(
            "UPDATE operation_idempotency SET status='FAILED',completed_at_utc=?,failure_code='FAILED' WHERE idempotency_id='idem-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM operation_idempotency").fetchone()[0],
            "FAILED",
        )

    def test_idempotency_outcome_unknown_can_fail(self) -> None:
        self.insert_idempotency()
        self.db.execute(
            "UPDATE operation_idempotency SET status='OUTCOME_UNKNOWN' WHERE idempotency_id='idem-1'"
        )
        self.db.execute(
            "UPDATE operation_idempotency SET status='FAILED',completed_at_utc=?,failure_code='FAILED' WHERE idempotency_id='idem-1'",
            (LATER,),
        )
        self.assertEqual(
            self.db.execute("SELECT status FROM operation_idempotency").fetchone()[0],
            "FAILED",
        )

    def test_failed_idempotency_record_is_terminal(self) -> None:
        self.insert_idempotency()
        self.db.execute(
            "UPDATE operation_idempotency SET status='FAILED',completed_at_utc=?,failure_code='FAILED' WHERE idempotency_id='idem-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE operation_idempotency SET status='PENDING',completed_at_utc=NULL,failure_code=NULL WHERE idempotency_id='idem-1'"
            )


    def test_completed_recovery_is_terminal_and_cannot_be_reopened(self) -> None:
        self.insert_recovery()
        self.db.execute(
            "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
        )
        self.db.execute(
            "UPDATE recovery_sessions SET status='COMPLETED',finished_at_utc=? WHERE recovery_session_id='recovery-1'",
            (LATER,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET status='RUNNING' WHERE recovery_session_id='recovery-1'"
            )


if __name__ == "__main__":
    unittest.main()
