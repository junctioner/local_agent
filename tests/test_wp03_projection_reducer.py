import json
import tempfile
import unittest
from pathlib import Path

from host.clea_host.contracts.catalog import build_default_event_schema_registry
from host.clea_host.infrastructure.audit import AuditProjectionReducer, ProjectionReducerError
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import SQLiteUnitOfWorkFactory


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
