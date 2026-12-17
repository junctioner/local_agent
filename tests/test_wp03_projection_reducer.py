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
                          1,?,1,'host','test','test','observed',NULL,?,?,?)""",
                (recorded, recorded, "host_projection_test", task_id,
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
                (recorded, recorded, "host_projection_test", task_id,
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

    def _insert_projection_event(self, db, *, event_id, event_type, schema_version,
                                 payload, sequence_no, task_id, outcome):
        recorded = "2026-12-17T00:00:00.000Z"
        transaction_id = "txn_" + event_id
        purpose = "result_ingestion" if event_type.startswith("result.") else "evidence_verification"
        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id,purpose,expected_event_count,first_sequence,last_sequence,recorded_at_utc)
               VALUES(?,?,1,?,?,?)""",
            (transaction_id, purpose, sequence_no, sequence_no, recorded),
        )
        db.execute(
            """INSERT INTO audit_events
               (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                request_revision,authorization_request_id,execution_attempt_id,actor_type,
                actor_id,source,outcome,reason_code,payload_json,previous_event_hash,event_hash)
               VALUES(?,?,?,?,?,?,?, ?,1,?,1,NULL,NULL,'host','test','test',?,NULL,?,?,?)""",
            (event_id,event_type,schema_version,recorded,recorded,"host_projection_test",
             sequence_no,transaction_id,task_id,outcome,
             json.dumps(payload,separators=(",",":")), "7"*64, "8"*64),
        )

    def test_result_normalization_verification_and_exact_replay(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            result_id = "result_projection_transitions"
            digest = "a" * 64
            uow.connection.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,NULL,'mock','mock','{}',?,0,1,?)""",
                (result_id,task_id,digest,recorded),
            )
            events = [
                ("evt_result_received_transition","result.received",
                 {"result_id":result_id,"source_type":"mock","payload_digest":digest},7,"observed"),
                ("evt_result_normalized_transition","result.normalized",
                 {"result_id":result_id,"source_type":"mock","schema_version":1,"result_digest":"b"*64},8,"verified"),
                ("evt_result_passed_transition","result.verification_passed",
                 {"result_id":result_id,"source_type":"mock","verification_profile":"result_v1","evidence_ids":[]},9,"verified"),
            ]
            for event_id,event_type,payload,sequence_no,outcome in events:
                self._insert_projection_event(
                    uow.connection,event_id=event_id,event_type=event_type,schema_version=2,
                    payload=payload,sequence_no=sequence_no,task_id=task_id,outcome=outcome,
                )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            first = reducer.apply_event(events[0][0])
            self.assertEqual(reducer.apply_event(events[0][0]),first)
            normalized = reducer.apply_event(events[1][0])
            self.assertEqual(normalized.last_sequence_no,8)
            with self.assertRaisesRegex(
                ProjectionReducerError, "at least one verified evidence record"
            ):
                reducer.apply_event(events[2][0])
            projection = uow.connection.execute(
                "SELECT verification_state,last_event_id,last_sequence_no FROM result_state_projection WHERE result_id=?",
                (result_id,),
            ).fetchone()
            self.assertEqual(
                tuple(projection),
                ("unverified","evt_result_normalized_transition",8),
            )
            uow.rollback()

    def test_result_verification_rejects_unbound_evidence_reference(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            result_id = "result_requires_bound_evidence"
            evidence_id = "evidence_unbound_to_result"
            digest = "e" * 64
            uow.connection.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,NULL,'mock','mock','{}',?,0,1,?)""",
                (result_id,task_id,digest,recorded),
            )
            # Evidence exists but has no task/result association. It must not be
            # accepted as proof for a Result merely because its digest is valid.
            uow.connection.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,NULL,NULL,NULL,'mock','mock',?,NULL,?)""",
                (evidence_id,digest,recorded),
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_received_unbound_evidence",
                event_type="result.received",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock","payload_digest":digest},
                sequence_no=7,task_id=task_id,outcome="observed",
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_normalized_unbound_evidence",
                event_type="result.normalized",schema_version=2,
                payload={"result_id":"result_requires_bound_evidence","source_type":"mock",
                         "schema_version":1,"result_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
                sequence_no=8,task_id=task_id,outcome="verified",
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_passed_unbound_evidence",
                event_type="result.verification_passed",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock",
                         "verification_profile":"evidence_v1","evidence_ids":[evidence_id]},
                sequence_no=9,task_id=task_id,outcome="verified",
            )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            reducer.apply_event("evt_result_received_unbound_evidence")
            reducer.apply_event("evt_result_normalized_unbound_evidence")
            with self.assertRaisesRegex(ProjectionReducerError,"explicitly bound"):
                reducer.apply_event("evt_result_passed_unbound_evidence")
            projection = uow.connection.execute(
                "SELECT verification_state,last_event_id FROM result_state_projection WHERE result_id=?",
                (result_id,),
            ).fetchone()
            self.assertEqual(tuple(projection),("unverified","evt_result_normalized_unbound_evidence"))
            uow.rollback()

    def test_result_verification_rejects_unverified_evidence_reference(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            result_id = "result_requires_verified_evidence"
            evidence_id = "evidence_not_yet_verified"
            digest = "f" * 64
            uow.connection.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,NULL,'mock','mock','{}',?,0,1,?)""",
                (result_id,task_id,digest,recorded),
            )
            uow.connection.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,NULL,?,'mock','mock',?,NULL,?)""",
                (evidence_id,task_id,result_id,digest,recorded),
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_received_evidence_gate",
                event_type="result.received",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock","payload_digest":digest},
                sequence_no=7,task_id=task_id,outcome="observed",
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_normalized_unverified_evidence",
                event_type="result.normalized",schema_version=2,
                payload={"result_id":"result_requires_verified_evidence","source_type":"mock",
                         "schema_version":1,"result_digest":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
                sequence_no=8,task_id=task_id,outcome="verified",
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_passed_unverified_evidence",
                event_type="result.verification_passed",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock",
                         "verification_profile":"evidence_v1","evidence_ids":[evidence_id]},
                sequence_no=9,task_id=task_id,outcome="verified",
            )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            reducer.apply_event("evt_result_received_evidence_gate")
            reducer.apply_event("evt_result_normalized_unverified_evidence")
            with self.assertRaisesRegex(ProjectionReducerError,"requires verified evidence"):
                reducer.apply_event("evt_result_passed_unverified_evidence")
            uow.rollback()

    def test_result_verification_failure_requires_normalization_and_is_terminal(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            result_id = "result_projection_rejected"
            digest = "c" * 64
            uow.connection.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,NULL,'mock','mock','{}',?,0,1,?)""",
                (result_id,task_id,digest,recorded),
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_received_rejected",event_type="result.received",
                schema_version=2,payload={"result_id":result_id,"source_type":"mock","payload_digest":digest},
                sequence_no=7,task_id=task_id,outcome="observed",
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_failed_without_normalization",
                event_type="result.verification_failed",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock",
                    "reason_code":"RESULT_INVALID","failed_checks":["RESULT_SCHEMA"]},
                sequence_no=10,task_id=task_id,outcome="rejected",
            )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            reducer.apply_event("evt_result_received_rejected")
            with self.assertRaisesRegex(
                ProjectionReducerError, "preceding result.normalized"
            ):
                reducer.apply_event("evt_result_failed_without_normalization")
            projection = uow.connection.execute(
                "SELECT verification_state,last_event_id FROM result_state_projection WHERE result_id=?",
                (result_id,),
            ).fetchone()
            self.assertEqual(
                tuple(projection),("unverified","evt_result_received_rejected")
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_result_normalized_rejected",
                event_type="result.normalized",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock","schema_version":1,
                         "result_digest":"d"*64},
                sequence_no=9,task_id=task_id,outcome="verified",
            )
            normalized = reducer.apply_event("evt_result_normalized_rejected")
            self.assertEqual(normalized.last_sequence_no,9)
            failed = reducer.apply_event("evt_result_failed_without_normalization")
            self.assertEqual(failed.last_sequence_no,10)
            self._insert_projection_event(
                uow.connection,event_id="evt_result_normalized_after_failure",
                event_type="result.normalized",schema_version=2,
                payload={"result_id":result_id,"source_type":"mock","schema_version":1,
                         "result_digest":"e"*64},
                sequence_no=11,task_id=task_id,outcome="verified",
            )
            with self.assertRaisesRegex(
                ProjectionReducerError,"illegal result verification transition"
            ):
                reducer.apply_event("evt_result_normalized_after_failure")
            uow.rollback()

    def test_v2_evidence_registration_rejects_missing_linked_result(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            evidence_id = "evidence_link_missing_result"
            result_id = "result_link_missing"
            digest = "a" * 64
            # Defer the FK until commit so the reducer itself must reject the
            # missing link; the test rolls the transaction back after assertion.
            uow.connection.execute("PRAGMA defer_foreign_keys=ON")
            uow.connection.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,NULL,?,'mock','mock',?,NULL,?)""",
                (evidence_id,task_id,result_id,digest,recorded),
            )
            self._insert_projection_event(
                uow.connection,event_id="evt_evidence_v2_missing_result",
                event_type="evidence.registered",schema_version=2,
                payload={"evidence_id":evidence_id,"evidence_type":"mock","source_type":"mock",
                         "evidence_digest":digest,"result_id":result_id},
                sequence_no=7,task_id=task_id,outcome="accepted",
            )
            with self.assertRaisesRegex(ProjectionReducerError,"missing or cross-scope result"):
                AuditResultEvidenceProjectionReducer(uow,self.registry).apply_event(
                    "evt_evidence_v2_missing_result"
                )
            self.assertEqual(
                uow.connection.execute(
                    "SELECT COUNT(*) FROM evidence_state_projection WHERE evidence_id=?",
                    (evidence_id,),
                ).fetchone()[0],
                0,
            )
            uow.rollback()

    def test_evidence_digest_match_and_mismatch_transitions_replay_exactly(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            matching_id, mismatching_id = "evidence_digest_match","evidence_digest_mismatch"
            matching_digest, actual_digest = "b"*64,"c"*64
            for evidence_id,digest in ((matching_id,matching_digest),(mismatching_id,matching_digest)):
                uow.connection.execute(
                    """INSERT INTO evidence
                       (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                        content_digest,storage_ref,recorded_at_utc)
                       VALUES(?,?,NULL,NULL,'mock','mock',?,NULL,?)""",
                    (evidence_id,task_id,digest,recorded),
                )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            for evidence_id,registered_id,verify_id,verify_actual,expected_state,start in (
                (matching_id,"evt_evidence_match_registered","evt_evidence_match_verified",matching_digest,"verified",7),
                (mismatching_id,"evt_evidence_mismatch_registered","evt_evidence_mismatch_rejected",actual_digest,"rejected",9),
            ):
                self._insert_projection_event(
                    uow.connection,event_id=registered_id,event_type="evidence.registered",schema_version=1,
                    payload={"evidence_id":evidence_id,"evidence_type":"mock","source_type":"mock",
                             "evidence_digest":matching_digest},
                    sequence_no=start,task_id=task_id,outcome="accepted",
                )
                self._insert_projection_event(
                    uow.connection,event_id=verify_id,event_type="evidence.digest_verified",schema_version=1,
                    payload={"evidence_id":evidence_id,"algorithm":"sha256",
                             "expected_digest":matching_digest,"actual_digest":verify_actual},
                    sequence_no=start+1,task_id=task_id,
                    outcome="verified" if expected_state=="verified" else "rejected",
                )
                reducer.apply_event(registered_id)
                verified = reducer.apply_event(verify_id)
                self.assertEqual(reducer.apply_event(verify_id),verified)
                row = uow.connection.execute(
                    "SELECT verification_state,last_event_id,last_sequence_no FROM evidence_state_projection WHERE evidence_id=?",
                    (evidence_id,),
                ).fetchone()
                self.assertEqual(tuple(row),(expected_state,verify_id,start+1))
            uow.commit()

    def test_evidence_source_untrusted_and_conflict_transitions(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            evidence_ids = ("evidence_conflict_primary","evidence_conflict_peer",
                            "evidence_source_untrusted")
            digest = "e" * 64
            for evidence_id in evidence_ids:
                uow.connection.execute(
                    """INSERT INTO evidence
                       (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                        content_digest,storage_ref,recorded_at_utc)
                       VALUES(?,?,NULL,NULL,'mock','mock',?,NULL,?)""",
                    (evidence_id,task_id,digest,recorded),
                )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            for sequence_no,evidence_id,event_id in (
                (7,evidence_ids[0],"evt_conflict_primary_registered"),
                (8,evidence_ids[1],"evt_conflict_peer_registered"),
            ):
                self._insert_projection_event(
                    uow.connection,event_id=event_id,event_type="evidence.registered",
                    schema_version=1,
                    payload={"evidence_id":evidence_id,"evidence_type":"mock","source_type":"mock",
                             "evidence_digest":digest},
                    sequence_no=sequence_no,task_id=task_id,outcome="accepted",
                )
                reducer.apply_event(event_id)
            self._insert_projection_event(
                uow.connection,event_id="evt_evidence_conflict",event_type="evidence.conflict_detected",
                schema_version=1,
                payload={"evidence_id":evidence_ids[0],
                         "conflicting_evidence_ids":[evidence_ids[1]],
                         "conflict_type":"evidence_conflict"},
                sequence_no=9,task_id=task_id,outcome="rejected",
            )
            conflict = reducer.apply_event("evt_evidence_conflict")
            self.assertEqual(conflict.last_sequence_no,9)
            self._insert_projection_event(
                uow.connection,event_id="evt_untrusted_registered",event_type="evidence.registered",
                schema_version=1,
                payload={"evidence_id":evidence_ids[2],"evidence_type":"mock","source_type":"mock",
                         "evidence_digest":digest},
                sequence_no=10,task_id=task_id,outcome="accepted",
            )
            reducer.apply_event("evt_untrusted_registered")
            self._insert_projection_event(
                uow.connection,event_id="evt_evidence_source_untrusted",
                event_type="evidence.source_untrusted",schema_version=1,
                payload={"evidence_id":evidence_ids[2],"source_type":"mock",
                         "trust_reason":"SOURCE_NOT_VERIFIED"},
                sequence_no=11,task_id=task_id,outcome="unverified",
            )
            untrusted = reducer.apply_event("evt_evidence_source_untrusted")
            self.assertEqual(untrusted.last_sequence_no,11)
            with self.assertRaisesRegex(ProjectionReducerError,"terminal"):
                self._insert_projection_event(
                    uow.connection,event_id="evt_evidence_conflict_after_terminal",
                    event_type="evidence.source_untrusted",schema_version=1,
                    payload={"evidence_id":evidence_ids[0],"source_type":"mock",
                             "trust_reason":"SOURCE_NOT_VERIFIED"},
                    sequence_no=12,task_id=task_id,outcome="unverified",
                )
                reducer.apply_event("evt_evidence_conflict_after_terminal")
            uow.rollback()

    def test_conflict_event_rejects_existing_but_unprojected_evidence_reference(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            primary = "evidence_conflict_primary_unprojected"
            orphan = "evidence_conflict_orphan_unprojected"
            for evidence_id in (primary, orphan):
                uow.connection.execute(
                    """INSERT INTO evidence
                       (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                        content_digest,storage_ref,recorded_at_utc)
                       VALUES(?,?,NULL,NULL,'mock','mock',?,NULL,?)""",
                    (evidence_id,task_id,"a"*64,recorded),
                )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            self._insert_projection_event(
                uow.connection,event_id="evt_conflict_primary_registered_unprojected",
                event_type="evidence.registered",schema_version=1,
                payload={"evidence_id":primary,"evidence_type":"mock",
                         "source_type":"mock","evidence_digest":"a"*64},
                sequence_no=7,task_id=task_id,outcome="accepted",
            )
            reducer.apply_event("evt_conflict_primary_registered_unprojected")
            self._insert_projection_event(
                uow.connection,event_id="evt_conflict_orphan_reference",
                event_type="evidence.conflict_detected",schema_version=1,
                payload={"evidence_id":primary,"conflicting_evidence_ids":[orphan],
                         "conflict_type":"evidence_conflict"},
                sequence_no=8,task_id=task_id,outcome="rejected",
            )
            with self.assertRaisesRegex(ProjectionReducerError,"unregistered"):
                reducer.apply_event("evt_conflict_orphan_reference")
            uow.rollback()

    def test_conflict_event_rejects_empty_and_self_references(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            _, task_id, _, _, _, _ = self._seed_complete_consumption_group(uow)
            recorded = "2026-12-17T00:00:00.000Z"
            evidence_id = "evidence_conflict_self"
            uow.connection.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,NULL,NULL,'mock','mock',?,NULL,?)""",
                (evidence_id,task_id,"f"*64,recorded),
            )
            reducer = AuditResultEvidenceProjectionReducer(uow,self.registry)
            self._insert_projection_event(
                uow.connection,event_id="evt_conflict_self_registered",
                event_type="evidence.registered",schema_version=1,
                payload={"evidence_id":evidence_id,"evidence_type":"mock",
                         "source_type":"mock","evidence_digest":"f"*64},
                sequence_no=7,task_id=task_id,outcome="accepted",
            )
            reducer.apply_event("evt_conflict_self_registered")
            for suffix, ids in (("empty", []), ("self", [evidence_id])):
                with self.subTest(ids=ids):
                    self._insert_projection_event(
                        uow.connection,event_id="evt_conflict_"+suffix,
                        event_type="evidence.conflict_detected",schema_version=1,
                        payload={"evidence_id":evidence_id,
                                 "conflicting_evidence_ids":ids,
                                 "conflict_type":"evidence_conflict"},
                        sequence_no=8 if suffix == "empty" else 9,
                        task_id=task_id,outcome="rejected",
                    )
                    if ids:
                        # A self-reference passes the schema's non-empty-list
                        # constraint and must be rejected by the reducer's
                        # distinct-reference business rule.
                        expected = self.assertRaisesRegex(
                            ProjectionReducerError, "at least one distinct"
                        )
                    else:
                        # Empty lists are rejected earlier by the registered
                        # event schema (minItems: 1), before reducer semantics.
                        expected = self.assertRaises(ProjectionReducerError)
                    with expected:
                        reducer.apply_event("evt_conflict_"+suffix)
            uow.rollback()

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
