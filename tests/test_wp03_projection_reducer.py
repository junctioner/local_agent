import json
import tempfile
import unittest
from pathlib import Path

from host.clea_host.contracts.catalog import build_default_event_schema_registry
from host.clea_host.infrastructure.audit import (
    AuditProjectionReducer, AuditResultEvidenceProjectionReducer, ProjectionReducerError,
)
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkFactory,
)


class AuditProjectionReducerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.registry = build_default_event_schema_registry()

    def tearDown(self):
        self.temp.cleanup()

    def _seed_five_event_group_without_base_records(self, uow):
        db = uow.connection
        txid = "txn_projection_0001"
        recorded = "2026-12-17T00:00:00.000Z"
        event_ids = ["evt_attempt_0001", "evt_idempotency_0001",
                     "evt_start_0001", "evt_auth_consumed_0001", "evt_task_changed_0001"]
        digest = "a" * 64
        payloads = [
            {"previous_attempt_id": "attempt_previous_0001", "attempt_no": 2,
             "transaction_id": txid},
            {"idempotency_key_digest": digest, "scope_digest": "b" * 64,
             "transaction_id": txid},
            {"executor": "disabled-test-fixture", "action": "no-execution",
             "resource_scope_digest": "c" * 64, "idempotency_key_digest": digest,
             "transaction_id": txid},
            {"idempotency_key_digest": digest, "attempt_created_event_id": event_ids[0],
             "idempotency_key_event_id": event_ids[1], "start_intent_event_id": event_ids[2],
             "task_state_changed_event_id": event_ids[4], "transaction_id": txid},
            {"from_state": "AUTHORIZED", "to_state": "EXECUTION_PENDING",
             "causing_event_id": event_ids[2]},
        ]
        event_types = AuditProjectionReducer.CONSUMPTION_EVENT_TYPES
        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
               VALUES (?, 'token_consumption', 5, 1, 5, ?)""",
            (txid, recorded),
        )
        for ordinal, (event_id, event_type, payload) in enumerate(
                zip(event_ids, event_types, payloads), 1):
            db.execute(
                """INSERT INTO audit_events
                   (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                    host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                    request_revision,authorization_request_id,execution_attempt_id,actor_type,
                    actor_id,source,outcome,reason_code,payload_json,previous_event_hash,event_hash)
                   VALUES (?,?,1,?,?,?, ?,?,?,NULL,NULL,NULL,NULL,'host','test','test',
                           'accepted',NULL,?,?,?)""",
                (event_id, event_type, recorded, recorded, "host_projection_test",
                 ordinal, txid, ordinal, json.dumps(payload, separators=(",", ":")),
                 "0" * 64, "0" * 64),
            )
        return txid

    def _seed_complete_consumption_group(self, uow):
        db = uow.connection
        txid = "txn_projection_success"
        task_id = "task_projection_success"
        revision = 1
        auth_id = "auth_projection_success"
        token_id = "token_projection_success"
        attempt_id = "attempt_projection_success"
        recorded = "2026-12-17T00:00:00.000Z"
        digest = "a" * 64
        scope_digest = "b" * 64
        resource_digest = "c" * 64
        event_ids = [
            "evt_attempt_success", "evt_idempotency_success",
            "evt_start_success", "evt_auth_success", "evt_task_success",
        ]
        baseline_event_id = "evt_authorized_baseline"

        # The task/revision FK cycle is intentionally deferred by the schema.
        db.execute(
            "INSERT INTO tasks(task_id,current_revision,created_at_utc,updated_at_utc) VALUES(?,1,?,?)",
            (task_id, recorded, recorded),
        )
        db.execute(
            """INSERT INTO task_revisions
               (task_id,request_revision,task_digest,canonical_payload_json,schema_version,source_type,created_at_utc)
               VALUES(?,1,?,'{}','task-v1','extension_request',?)""",
            (task_id, digest, recorded),
        )
        db.execute(
            """INSERT INTO authorization_requests
               (authorization_request_id,task_id,request_revision,task_digest,policy_version,
                risk_level,confirmation_level,created_at_utc,expires_at_utc)
               VALUES(?,?,1,?,'policy-test','low','explicit',?,?)""",
            (auth_id, task_id, digest, recorded, "2026-12-18T00:00:00.000Z"),
        )
        db.execute(
            """INSERT INTO capability_tokens
               (token_id,authorization_request_id,token_hash,token_state,task_digest,
                resource_digest,policy_version,issued_at_utc,expires_at_utc,consumed_at_utc)
               VALUES(?,?,?,'CONSUMED',? ,?,'policy-test',?,?,?)""",
            (token_id, auth_id, "d" * 64, digest, resource_digest, recorded,
             "2026-12-18T00:00:00.000Z", recorded),
        )
        db.execute(
            """INSERT INTO execution_attempts
               (execution_attempt_id,task_id,request_revision,authorization_request_id,
                token_id,previous_attempt_id,attempt_no,created_at_utc)
               VALUES(?,?,1,?,?,NULL,1,?)""",
            (attempt_id, task_id, auth_id, token_id, recorded),
        )
        db.execute(
            """INSERT INTO idempotency_keys
               (idempotency_key_id,installation_id,key_digest,scope_digest,task_id,
                execution_attempt_id,created_at_utc)
               VALUES('idem_projection_success','installation-test',?,?,?, ?,?)""",
            (digest, scope_digest, task_id, attempt_id, recorded),
        )

        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
               VALUES('txn_authorized_baseline','task_authorization',1,1,1,?)""",
            (recorded,),
        )
        db.execute(
            """INSERT INTO audit_events
               (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                request_revision,authorization_request_id,execution_attempt_id,actor_type,
                actor_id,source,outcome,reason_code,payload_json,previous_event_hash,event_hash)
               VALUES(?,'task.state_changed',1,?,?, 'host_projection_test',1,
                      'txn_authorized_baseline',1,?,1,?,NULL,'host','test','test',
                      'accepted',NULL,'{}',?,?)""",
            (baseline_event_id, recorded, recorded, task_id, auth_id, "0" * 64, "1" * 64),
        )
        db.execute(
            """INSERT INTO task_state_projection
               (task_id,request_revision,task_state,last_event_id,last_sequence_no,updated_at_utc)
               VALUES(?,1,'AUTHORIZED',?,1,?)""",
            (task_id, baseline_event_id, recorded),
        )
        db.execute(
            """INSERT INTO authorization_state_projection
               (authorization_request_id,authorization_state,token_state,last_event_id,last_sequence_no,updated_at_utc)
               VALUES(?,'TOKEN_ISSUED','ISSUED',?,1,?)""",
            (auth_id, baseline_event_id, recorded),
        )

        payloads = [
            {"attempt_no": 1, "transaction_id": txid},
            {"idempotency_key_digest": digest, "scope_digest": scope_digest, "transaction_id": txid},
            {"executor": "disabled-test-fixture", "action": "no-execution",
             "resource_scope_digest": resource_digest, "idempotency_key_digest": digest,
             "transaction_id": txid},
            {"idempotency_key_digest": digest, "attempt_created_event_id": event_ids[0],
             "idempotency_key_event_id": event_ids[1], "start_intent_event_id": event_ids[2],
             "task_state_changed_event_id": event_ids[4], "transaction_id": txid},
            {"from_state": "AUTHORIZED", "to_state": "EXECUTION_PENDING",
             "causing_event_id": event_ids[2], "transaction_id": txid},
        ]
        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
               VALUES(?, 'token_consumption', 5, 2, 6, ?)""",
            (txid, recorded),
        )
        for ordinal, (event_id, event_type, payload) in enumerate(
                zip(event_ids, AuditProjectionReducer.CONSUMPTION_EVENT_TYPES, payloads), 1):
            db.execute(
                """INSERT INTO audit_events
                   (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                    host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                    request_revision,authorization_request_id,execution_attempt_id,actor_type,
                    actor_id,source,outcome,reason_code,payload_json,previous_event_hash,event_hash)
                   VALUES(?,?,1,?,?,?, ?,?,?,?,1,?,?, 'host','test','test',
                          'accepted',NULL,?,?,?)""",
                (event_id, event_type, recorded, recorded, "host_projection_test",
                 ordinal + 1, txid, ordinal, task_id, auth_id, attempt_id,
                 json.dumps(payload, separators=(",", ":")), "1" * 64, "2" * 64),
            )
        return txid, task_id, auth_id, attempt_id, event_ids, baseline_event_id

    def test_complete_five_event_group_projects_and_replays_exactly(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            txid, task_id, auth_id, attempt_id, event_ids, _ = self._seed_complete_consumption_group(uow)
            reducer = AuditProjectionReducer(uow, self.registry)
            cursor = reducer.apply_transaction(txid)
            self.assertEqual(cursor.last_event_id, event_ids[4])
            self.assertEqual(cursor.last_sequence_no, 6)
            # Same-transaction replay is a no-op after exact cursor matching.
            self.assertEqual(reducer.apply_transaction(txid), cursor)
            uow.commit()

        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            self.assertEqual(AuditProjectionReducer(uow, self.registry).apply_transaction(txid), cursor)
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            task = uow.connection.execute(
                "SELECT task_state,last_event_id,last_sequence_no FROM task_state_projection WHERE task_id=?",
                (task_id,),
            ).fetchone()
            auth = uow.connection.execute(
                "SELECT authorization_state,token_state,last_event_id,last_sequence_no FROM authorization_state_projection WHERE authorization_request_id=?",
                (auth_id,),
            ).fetchone()
            attempt = uow.connection.execute(
                "SELECT attempt_state,last_event_id,last_sequence_no FROM attempt_state_projection WHERE execution_attempt_id=?",
                (attempt_id,),
            ).fetchone()
            self.assertEqual(tuple(task), ("EXECUTION_PENDING", event_ids[4], 6))
            self.assertEqual(tuple(auth), ("CONSUMED", "CONSUMED", event_ids[3], 5))
            self.assertEqual(tuple(attempt), ("START_REQUESTED", event_ids[2], 4))

    def test_partial_projection_replay_fails_closed(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            txid, task_id, _, _, event_ids, _ = self._seed_complete_consumption_group(uow)
            uow.connection.execute(
                """UPDATE task_state_projection
                   SET task_state='EXECUTION_PENDING',last_event_id=?,last_sequence_no=6
                   WHERE task_id=?""",
                (event_ids[4], task_id),
            )
            with self.assertRaisesRegex(ProjectionReducerError, "partially applied"):
                AuditProjectionReducer(uow, self.registry).apply_transaction(txid)
            # Roll back the intentionally inconsistent fixture.
            uow.rollback()

    def test_projection_cursor_at_transaction_start_conflicts(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            txid, task_id, _, _, event_ids, _ = self._seed_complete_consumption_group(uow)
            # A cursor that has reached the first event sequence but does not
            # represent the transaction's exact completed state is a conflict.
            uow.connection.execute(
                """UPDATE task_state_projection
                   SET last_event_id=?,last_sequence_no=2
                   WHERE task_id=?""",
                (event_ids[0], task_id),
            )
            with self.assertRaisesRegex(ProjectionReducerError, "conflicts with transaction replay"):
                AuditProjectionReducer(uow, self.registry).apply_transaction(txid)
            uow.rollback()

    def test_projection_updates_roll_back_with_caller_uow(self):
        # Commit the authoritative source records first. The following UoW
        # must roll back only the projection changes, not the test fixture.
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            txid, task_id, _, attempt_id, _, baseline_event_id = self._seed_complete_consumption_group(uow)
            uow.commit()

        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            AuditProjectionReducer(uow, self.registry).apply_transaction(txid)
            # Deliberately do not commit: UoW exit owns rollback.

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            task = uow.connection.execute(
                "SELECT task_state,last_event_id,last_sequence_no FROM task_state_projection WHERE task_id=?",
                (task_id,),
            ).fetchone()
            attempt = uow.connection.execute(
                "SELECT 1 FROM attempt_state_projection WHERE execution_attempt_id=?",
                (attempt_id,),
            ).fetchone()
            self.assertEqual(tuple(task), ("AUTHORIZED", baseline_event_id, 1))
            self.assertIsNone(attempt)

    def test_mock_result_received_creates_unverified_projection(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            result_id = "result_projection_mock"
            digest = "a" * 64
            uow.connection.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,NULL,'mock','mock','{}',?,0,1,?)""",
                (result_id, task_id, digest, recorded),
            )
            uow.connection.execute(
                """INSERT INTO audit_transactions
                   (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
                   VALUES('txn_result_received','result_ingestion',1,7,7,?)""", (recorded,)
            )
            uow.connection.execute(
                """INSERT INTO audit_events
                   (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                    host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                    request_revision,actor_type,actor_id,source,outcome,reason_code,
                    payload_json,previous_event_hash,event_hash)
                   VALUES('evt_result_received','result.received',2,?,?,?,7,'txn_result_received',
                          1,?,1,?,'host','test','test','observed',NULL,?,?,?)""",
                (recorded, recorded, "host_projection_test", task_id, result_id,
                 json.dumps({"result_id":result_id,"source_type":"mock","payload_digest":digest},separators=(",",":")),
                 "3" * 64, "4" * 64),
            )
            reducer = AuditResultEvidenceProjectionReducer(uow, self.registry)
            cursor = reducer.apply_event("evt_result_received")
            self.assertEqual(cursor.last_sequence_no, 7)
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            row = uow.connection.execute(
                "SELECT verification_state,last_event_id,last_sequence_no FROM result_state_projection WHERE result_id=?",
                (result_id,),
            ).fetchone()
            self.assertEqual(tuple(row), ("unverified","evt_result_received",7))

    def test_evidence_registration_creates_unverified_projection(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            evidence_id = "evidence_projection_mock"
            digest = "b" * 64
            uow.connection.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,NULL,NULL,'mock','mock',?,NULL,?)""",
                (evidence_id, task_id, digest, recorded),
            )
            uow.connection.execute(
                """INSERT INTO audit_transactions
                   (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
                   VALUES('txn_evidence_registered','evidence_verification',1,7,7,?)""", (recorded,)
            )
            uow.connection.execute(
                """INSERT INTO audit_events
                   (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                    host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                    request_revision,actor_type,actor_id,source,outcome,reason_code,
                    payload_json,previous_event_hash,event_hash)
                   VALUES('evt_evidence_registered','evidence.registered',1,?,?,?,7,
                          'txn_evidence_registered',1,?,1,'host','test','test','accepted',
                          NULL,?,?,?)""",
                (recorded, recorded, "host_projection_test", task_id, evidence_id,
                 json.dumps({"evidence_id":evidence_id,"evidence_type":"mock","source_type":"mock","evidence_digest":digest},
                            separators=(",",":")), "5" * 64, "6" * 64),
            )
            cursor = AuditResultEvidenceProjectionReducer(uow, self.registry).apply_event(
                "evt_evidence_registered"
            )
            self.assertEqual(cursor.last_sequence_no, 7)
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            row = uow.connection.execute(
                "SELECT verification_state,last_event_id,last_sequence_no FROM evidence_state_projection WHERE evidence_id=?",
                (evidence_id,),
            ).fetchone()
            self.assertEqual(tuple(row), ("unverified","evt_evidence_registered",7))

    def test_incomplete_group_is_rejected(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            uow.connection.execute(
                """INSERT INTO audit_transactions
                   (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
                   VALUES ('txn_incomplete','token_consumption',1,1,1,'2026-12-17T00:00:00.000Z')"""
            )
            with self.assertRaises(ProjectionReducerError):
                AuditProjectionReducer(uow, self.registry).apply_transaction("txn_incomplete")

    def test_valid_event_schemas_do_not_allow_missing_base_records(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            txid = self._seed_five_event_group_without_base_records(uow)
            with self.assertRaisesRegex(ProjectionReducerError, "object references"):
                AuditProjectionReducer(uow, self.registry).apply_transaction(txid)
            self.assertEqual(
                uow.connection.execute("SELECT COUNT(*) FROM task_state_projection").fetchone()[0],
                0,
            )
            # Deliberately leave uncommitted; context exit rolls the fixture back.

    def test_reducer_requires_write_uow(self):
        with self.assertRaises(TypeError):
            AuditProjectionReducer(object(), self.registry)


if __name__ == "__main__":
    unittest.main()
