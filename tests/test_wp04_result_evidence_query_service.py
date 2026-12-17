import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from host.clea_host.application.result_evidence_query_service import ResultEvidenceQueryError, ResultEvidenceQueryService
from host.clea_host.application.result_evidence_registration_service import ResultEvidenceRegistrationService
from host.clea_host.application.task_intake_service import TaskIntakeService
from host.clea_host.application.task_request_factory import DefaultTaskPayloadCanonicalizer, TaskRequestFactory
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer, Sha256DigestProvider
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import SQLiteReadOnlyUnitOfWorkFactory, SQLiteUnitOfWorkFactory

class ResultEvidenceQueryServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "state.sqlite3"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.ids = SecureIdGenerator()
        self.clock = SystemClock(self.ids.new_host_session_id())
        write_factory = SQLiteUnitOfWorkFactory(self.database)
        task_factory = TaskRequestFactory(DefaultTaskPayloadCanonicalizer(Rfc8785Canonicalizer(), Sha256DigestProvider()))
        self.intake = TaskIntakeService(uow_factory=write_factory, task_request_factory=task_factory, id_generator=self.ids, clock=self.clock)
        self.task_id = "query-task-0001"
        self.intake.submit({"protocol":"CLEA","version":"1.0","task_id":self.task_id,"task_type":"git","title":"Inspect repository","executor":"git","action":"status","parameters":{}})
        self.registration = ResultEvidenceRegistrationService(uow_factory=write_factory, id_generator=self.ids, clock=self.clock)
        self.query = ResultEvidenceQueryService(uow_factory=SQLiteReadOnlyUnitOfWorkFactory(self.database))

    def raw(self, sql, params=(), *, ignore_check_constraints=False):
        with closing(sqlite3.connect(self.database)) as db:
            if ignore_check_constraints:
                db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute(sql, params)
            db.commit()

    def test_result_query_and_missing_projection(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok":True}, result_kind="observation")
        found = self.query.get_result(result_id=result.record_id)
        self.assertTrue(found["found"])
        self.assertTrue(found["projection_available"])
        self.assertFalse(found["execution_verified"])
        self.raw("DELETE FROM result_state_projection WHERE result_id=?", (result.record_id,))
        found = self.query.get_result(result_id=result.record_id)
        self.assertFalse(found["projection_available"])
        self.assertEqual(found["verification_state"], "unavailable")

    def test_evidence_projection_loss_and_scope(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok":True}, result_kind="observation")
        evidence = self.registration.register_evidence(content=b"evidence", evidence_type="result", source_type="native_host", task_id=self.task_id, result_id=result.record_id)
        found = self.query.get_evidence(evidence_id=evidence.record_id, task_id=self.task_id, result_id=result.record_id)
        self.assertTrue(found["found"])
        self.assertNotIn("storage_ref", found)
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id, task_id="wrong-task")
        self.raw("DELETE FROM evidence_state_projection WHERE evidence_id=?", (evidence.record_id,))
        found = self.query.get_evidence(evidence_id=evidence.record_id)
        self.assertFalse(found["projection_available"])
        self.assertEqual(found["verification_state"], "unavailable")

    def test_malformed_payload_fails_closed(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok":True}, result_kind="observation")
        self.raw("DROP TRIGGER results_no_update")
        self.raw("UPDATE results SET payload_json=? WHERE result_id=?", ("{invalid", result.record_id))
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)

    def test_untrusted_evidence_requires_source_untrusted_audit_event(self):
        evidence = self.registration.register_evidence(
            content=b"imported evidence", evidence_type="import",
            source_type="imported", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '" ')
            db.execute(
                "DELETE FROM audit_events WHERE event_type='evidence.source_untrusted' "
                "AND payload_json LIKE ?",
                ("%" + evidence.record_id + "%",),
            )
            db.execute("DELETE FROM evidence_state_projection WHERE evidence_id=?", (evidence.record_id,))
            db.commit()
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_evidence_source_trust_rules_reject_untrusted_digest_event(self):
        events = [
            {"event_type": "evidence.registered", "sequence_no": 10, "transaction_id": "tx-1"},
            {
                "event_type": "evidence.source_untrusted",
                "sequence_no": 11,
                "transaction_id": "tx-1",
                "outcome": "unverified",
                "reason_code": "SOURCE_NOT_HOST_ATTESTED",
                "payload": {"trust_reason": "SOURCE_NOT_HOST_ATTESTED"},
            },
            {"event_type": "evidence.digest_verified"},
        ]
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_source_trust(events, "imported")

    def test_evidence_source_trust_rules_reject_unexpected_trust_event(self):
        events = [
            {"event_type": "evidence.registered"},
            {"event_type": "evidence.source_untrusted"},
        ]
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_source_trust(events, "native_host")

    def test_evidence_source_trust_rules_accept_native_and_untrusted_sources(self):
        ResultEvidenceQueryService._assert_evidence_source_trust(
            [{"event_type": "evidence.registered"}], "native_host"
        )
        ResultEvidenceQueryService._assert_evidence_source_trust(
            [
                {"event_type": "evidence.registered", "sequence_no": 10, "transaction_id": "tx-1"},
                {"event_type": "evidence.source_untrusted", "sequence_no": 11, "transaction_id": "tx-1", "outcome": "unverified", "reason_code": "SOURCE_NOT_HOST_ATTESTED", "payload": {"trust_reason": "SOURCE_NOT_HOST_ATTESTED"}},
                {"event_type": "evidence.conflict_detected"},
            ],
            "imported",
        )

    def test_untrusted_evidence_source_event_must_be_contiguous_and_same_transaction(self):
        base = {"event_type": "evidence.registered", "sequence_no": 10, "transaction_id": "tx-1"}
        trust = {"event_type": "evidence.source_untrusted", "sequence_no": 12, "transaction_id": "tx-1", "outcome": "unverified", "reason_code": "SOURCE_NOT_HOST_ATTESTED", "payload": {"trust_reason": "SOURCE_NOT_HOST_ATTESTED"}}
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_source_trust([base, trust], "imported")
        trust["sequence_no"] = 11
        trust["transaction_id"] = "tx-2"
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_source_trust([base, trust], "imported")

    def test_untrusted_evidence_source_event_requires_host_trust_reason(self):
        events = [
            {"event_type": "evidence.registered", "sequence_no": 1, "transaction_id": "tx-1"},
            {"event_type": "evidence.source_untrusted", "sequence_no": 2, "transaction_id": "tx-1", "outcome": "unverified", "reason_code": "OTHER", "payload": {"trust_reason": "OTHER"}},
        ]
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_source_trust(events, "imported")

    def test_result_query_requires_explicitly_bound_verified_evidence(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        evidence = self.registration.register_evidence(
            content=b"bound evidence", evidence_type="result", source_type="native_host",
            task_id=self.task_id, result_id=result.record_id,
        )
        self.registration.verify_evidence_digest(
            evidence_id=evidence.record_id, content=b"bound evidence",
            expected_digest=evidence.digest,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            result_row = db.execute(
                "SELECT result_id, task_id, execution_attempt_id FROM results WHERE result_id=?",
                (result.record_id,),
            ).fetchone()
            event = {"payload": {"evidence_ids": [evidence.record_id]}}
            ResultEvidenceQueryService._assert_result_verification_evidence(
                db, event, result_row, self.query._registry
            )

    def test_result_query_rejects_unbound_verification_evidence(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        evidence = self.registration.register_evidence(
            content=b"unbound evidence", evidence_type="result", source_type="native_host",
            task_id=self.task_id,
        )
        self.registration.verify_evidence_digest(
            evidence_id=evidence.record_id, content=b"unbound evidence",
            expected_digest=evidence.digest,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            result_row = db.execute(
                "SELECT result_id, task_id, execution_attempt_id FROM results WHERE result_id=?",
                (result.record_id,),
            ).fetchone()
            event = {"payload": {"evidence_ids": [evidence.record_id]}}
            with self.assertRaisesRegex(ResultEvidenceQueryError, "explicitly bound"):
                ResultEvidenceQueryService._assert_result_verification_evidence(
                    db, event, result_row, self.query._registry
                )

    def test_result_query_rejects_mock_only_source_disagreement(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        self.raw("DROP TRIGGER results_no_update")
        self.raw(
            "UPDATE results SET mock_only=1 WHERE result_id=?",
            (result.record_id,), ignore_check_constraints=True,
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)

    def test_evidence_query_rejects_linked_result_mock_only_source_disagreement(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        evidence = self.registration.register_evidence(
            content=b"linked evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id, result_id=result.record_id,
        )
        self.raw("DROP TRIGGER results_no_update")
        self.raw(
            "UPDATE results SET mock_only=1 WHERE result_id=?",
            (result.record_id,), ignore_check_constraints=True,
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_result_query_rejects_payload_digest_disagreement(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        self.raw("DROP TRIGGER results_no_update")
        self.raw(
            "UPDATE results SET payload_json=? WHERE result_id=?",
            ('{"ok":false}', result.record_id),
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)

    def test_evidence_query_rejects_corrupted_linked_result_audit(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        evidence = self.registration.register_evidence(
            content=b"linked evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id, result_id=result.record_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(
                "SELECT event_id FROM audit_events WHERE event_type='result.normalized' "
                "AND task_id=? ORDER BY sequence_no DESC LIMIT 1", (self.task_id,)
            ).fetchone()
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute(
                "UPDATE audit_events SET payload_json=? WHERE event_id=?",
                ('{"result_id":"forged","result_digest":"' + result.digest + '","source_type":"host_internal","schema_version":1}', row["event_id"]),
            )
            db.commit()
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_dangling_evidence_result_and_attempt_fail_closed(self):
        evidence = self.registration.register_evidence(content=b"x", evidence_type="result", source_type="native_host", task_id=self.task_id)
        self.raw("DROP TRIGGER evidence_no_update")
        self.raw("UPDATE evidence SET result_id=? WHERE evidence_id=?", ("missing-result", evidence.record_id))
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)
        evidence2 = self.registration.register_evidence(content=b"y", evidence_type="runtime", source_type="native_host", task_id=self.task_id)
        self.raw("UPDATE evidence SET execution_attempt_id=? WHERE evidence_id=?", ("missing-attempt", evidence2.record_id))
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence2.record_id)

    def test_dangling_result_attempt_fails_closed(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok":True}, result_kind="observation")
        self.raw("DROP TRIGGER results_no_update")
        self.raw("UPDATE results SET execution_attempt_id=? WHERE result_id=?", ("missing-attempt", result.record_id))
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)

    def tamper_audit_payload(self, event_type, record_id, payload_key, replacement):
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                "SELECT event_id,payload_json FROM audit_events WHERE event_type=?",
                (event_type,),
            ).fetchall()
            target = None
            for row in rows:
                payload = json.loads(row["payload_json"])
                if payload.get(payload_key) == record_id:
                    target = (row["event_id"], payload)
                    break
            self.assertIsNotNone(target)
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            event_id, payload = target
            key, value = next(iter(replacement.items()))
            payload[key] = value
            db.execute(
                "UPDATE audit_events SET payload_json=? WHERE event_id=?",
                (json.dumps(payload, separators=(",", ":")), event_id),
            )
            db.commit()

    def test_unrelated_task_malformed_audit_payload_does_not_block_result_query(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok": True}, result_kind="observation")
        other_task = "query-task-0002"
        self.intake.submit({"protocol":"CLEA","version":"1.0","task_id":other_task,"task_type":"git","title":"Other task","executor":"git","action":"status","parameters":{}})
        other_result = self.registration.register_result(task_id=other_task, payload={"other": True}, result_kind="observation")
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT event_id FROM audit_events WHERE event_type='result.received' AND task_id=? ORDER BY sequence_no DESC LIMIT 1", (other_task,)).fetchone()
            triggers = db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'").fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute("UPDATE audit_events SET payload_json=? WHERE event_id=?", ("{broken", row["event_id"]))
            db.commit()
        self.assertTrue(self.query.get_result(result_id=result.record_id)["found"])
        self.assertNotEqual(result.record_id, other_result.record_id)

    def test_cross_task_event_for_target_record_is_not_hidden_by_record_filter(self):
        result = self.registration.register_result(task_id=self.task_id, payload={"ok": True}, result_kind="observation")
        other_task = "query-task-0003"
        self.intake.submit({"protocol":"CLEA","version":"1.0","task_id":other_task,"task_type":"git","title":"Other task","executor":"git","action":"status","parameters":{}})
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT event_id FROM audit_events WHERE event_type='result.received' AND task_id=? AND payload_json LIKE ?", (self.task_id, "%" + result.record_id + "%")).fetchone()
            triggers = db.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'").fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute("UPDATE audit_events SET task_id=? WHERE event_id=?", (other_task, row["event_id"]))
            db.commit()
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)
    def test_result_query_rejects_audit_digest_disagreement(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        self.tamper_audit_payload(
            "result.received", result.record_id, "result_id",
            {"payload_digest": "f" * 64},
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_result(result_id=result.record_id)

    def test_evidence_query_rejects_audit_digest_disagreement(self):
        evidence = self.registration.register_evidence(
            content=b"evidence", evidence_type="result", source_type="native_host",
            task_id=self.task_id,
        )
        self.tamper_audit_payload(
            "evidence.registered", evidence.record_id, "evidence_id",
            {"evidence_digest": "e" * 64},
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_evidence_query_rejects_audit_result_link_disagreement(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        evidence = self.registration.register_evidence(
            content=b"linked evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id, result_id=result.record_id,
        )
        self.tamper_audit_payload(
            "evidence.registered", evidence.record_id, "evidence_id",
            {"result_id": "forged-result-reference"},
        )
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_evidence_query_rejects_registration_event_without_result_link_field(self):
        evidence = self.registration.register_evidence(
            content=b"legacy-shaped event", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(
                "SELECT event_id,payload_json FROM audit_events "
                "WHERE event_type='evidence.registered' AND payload_json LIKE ?",
                ("%" + evidence.record_id + "%",),
            ).fetchone()
            payload = json.loads(row["payload_json"])
            payload.pop("result_id")
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute(
                "UPDATE audit_events SET event_schema_version=1,payload_json=? WHERE event_id=?",
                (json.dumps(payload, separators=(",", ":")), row["event_id"]),
            )
            db.commit()
        with self.assertRaises(ResultEvidenceQueryError):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_rejected_evidence_digest_remains_queryable(self):
        evidence = self.registration.register_evidence(
            content=b"original evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        checked = self.registration.verify_evidence_digest(
            evidence_id=evidence.record_id,
            content=b"tampered evidence",
            expected_digest=evidence.digest,
        )
        self.assertEqual(checked.status, "rejected")
        found = self.query.get_evidence(evidence_id=evidence.record_id)
        self.assertTrue(found["found"])
        self.assertEqual(found["verification_state"], "rejected")
        self.assertTrue(found["projection_available"])

    def test_evidence_query_rejects_projection_cursor_behind_authoritative_conflict_event(self):
        primary = self.registration.register_evidence(
            content=b"projection cursor primary", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        peer = self.registration.register_evidence(
            content=b"projection cursor peer", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        self.registration.record_evidence_conflict(
            evidence_id=primary.record_id,
            conflicting_evidence_ids=[peer.record_id],
            conflict_type="evidence_conflict",
            outcome="unverified",
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            registered = db.execute(
                """SELECT event_id,sequence_no FROM audit_events
                   WHERE event_type='evidence.registered' AND payload_json LIKE ?""",
                ("%" + primary.record_id + "%",),
            ).fetchone()
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' "
                "AND tbl_name='evidence_state_projection'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute(
                """UPDATE evidence_state_projection
                   SET last_event_id=?,last_sequence_no=? WHERE evidence_id=?""",
                (registered["event_id"], registered["sequence_no"], primary.record_id),
            )
            db.commit()

        with self.assertRaisesRegex(
            ResultEvidenceQueryError, "projection disagrees with authoritative audit events"
        ):
            self.query.get_evidence(evidence_id=primary.record_id)

    def test_evidence_lifecycle_rejects_events_after_rejected_conflict(self):
        events = [
            {"event_type": "evidence.registered", "outcome": "accepted", "sequence_no": 1},
            {"event_type": "evidence.conflict_detected", "outcome": "rejected", "sequence_no": 2},
            {"event_type": "evidence.source_untrusted", "outcome": "unverified", "sequence_no": 3},
        ]
        with self.assertRaisesRegex(ResultEvidenceQueryError, "after terminal verification"):
            ResultEvidenceQueryService._assert_evidence_lifecycle(events)

    def test_result_query_rejects_incomplete_registration_transaction_group(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation"
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            tx = db.execute(
                "SELECT transaction_id FROM audit_events "
                "WHERE event_type='result.received' AND payload_json LIKE ?",
                ("%" + result.record_id + "%",),
            ).fetchone()
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_transactions'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute(
                "UPDATE audit_transactions SET expected_event_count=1 WHERE transaction_id=?",
                (tx["transaction_id"],),
            )
            db.commit()
        with self.assertRaisesRegex(ResultEvidenceQueryError, "transaction group"):
            self.query.get_result(result_id=result.record_id)

    def test_evidence_query_rejects_incomplete_digest_verification_transaction_group(self):
        evidence = self.registration.register_evidence(
            content=b"transaction integrity", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        self.registration.verify_evidence_digest(
            evidence_id=evidence.record_id, content=b"transaction integrity",
            expected_digest=evidence.digest,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            tx = db.execute(
                "SELECT transaction_id FROM audit_events "
                "WHERE event_type='evidence.digest_verified' AND payload_json LIKE ?",
                ("%" + evidence.record_id + "%",),
            ).fetchone()
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_transactions'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute(
                "UPDATE audit_transactions SET expected_event_count=2 WHERE transaction_id=?",
                (tx["transaction_id"],),
            )
            db.commit()
        with self.assertRaisesRegex(ResultEvidenceQueryError, "transaction group"):
            self.query.get_evidence(evidence_id=evidence.record_id)

    def test_result_lifecycle_rejects_events_after_terminal_verification(self):
        received = {"event_type":"result.received","sequence_no":1}
        normalized = {"event_type":"result.normalized","sequence_no":2}
        passed = {"event_type":"result.verification_passed","sequence_no":3}
        late_normalized = {"event_type":"result.normalized","sequence_no":4}
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_result_lifecycle(
                [received, normalized, passed, late_normalized]
            )

    def test_result_lifecycle_rejects_duplicate_terminal_events(self):
        events = [
            {"event_type":"result.received","sequence_no":1},
            {"event_type":"result.normalized","sequence_no":2},
            {"event_type":"result.verification_failed","sequence_no":3},
            {"event_type":"result.verification_passed","sequence_no":4},
        ]
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_result_lifecycle(events)

    def test_evidence_lifecycle_rejects_events_after_terminal_verification(self):
        events = [
            {"event_type":"evidence.registered","outcome":"accepted","sequence_no":1},
            {"event_type":"evidence.digest_verified","outcome":"verified","sequence_no":2},
            {"event_type":"evidence.source_untrusted","outcome":"unverified","sequence_no":3},
        ]
        with self.assertRaises(ResultEvidenceQueryError):
            ResultEvidenceQueryService._assert_evidence_lifecycle(events)

    def test_evidence_lifecycle_allows_nonterminal_untrusted_and_conflict_events(self):
        events = [
            {"event_type":"evidence.registered","outcome":"accepted","sequence_no":1},
            {"event_type":"evidence.source_untrusted","outcome":"unverified","sequence_no":2},
            {"event_type":"evidence.conflict_detected","outcome":"unverified","sequence_no":3},
        ]
        ResultEvidenceQueryService._assert_evidence_lifecycle(events)

    def test_conflict_event_rejects_missing_or_cross_result_evidence(self):
        first_result = self.registration.register_result(
            task_id=self.task_id, payload={"result": 1}, result_kind="observation"
        )
        second_result = self.registration.register_result(
            task_id=self.task_id, payload={"result": 2}, result_kind="observation"
        )
        first = self.registration.register_evidence(
            content=b"first conflict evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
            result_id=first_result.record_id,
        )
        second = self.registration.register_evidence(
            content=b"second conflict evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
            result_id=second_result.record_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            event = {"payload": {"conflicting_evidence_ids": [second.record_id]}}
            with self.assertRaisesRegex(ResultEvidenceQueryError, "outside evidence scope"):
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db, event, first_row
                )
            event["payload"]["conflicting_evidence_ids"] = ["missing-evidence-id"]
            with self.assertRaisesRegex(ResultEvidenceQueryError, "missing.*outside"):
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db, event, first_row
                )

    def test_conflict_event_rejects_existing_but_unprojected_evidence_reference(self):
        first = self.registration.register_evidence(
            content=b"registered primary", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            db.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,NULL,NULL,'result','native_host',?,NULL,?)""",
                ("evidence-orphan-reference",self.task_id,"b"*64,"2026-12-17T00:00:00.000Z"),
            )
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            with self.assertRaisesRegex(ResultEvidenceQueryError,"unregistered"):
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db,{"payload":{"conflicting_evidence_ids":["evidence-orphan-reference"]}},
                    first_row,
                )

    def test_conflict_event_rejects_empty_and_self_references(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            evidence = self.registration.register_evidence(
                content=b"conflict self reference", evidence_type="result",
                source_type="native_host", task_id=self.task_id,
            )
            row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (evidence.record_id,),
            ).fetchone()
            for ids in ([], [evidence.record_id]):
                with self.subTest(ids=ids), self.assertRaisesRegex(
                    ResultEvidenceQueryError, "at least one distinct"
                ):
                    ResultEvidenceQueryService._assert_conflict_evidence_scope(
                        db, {"payload": {"conflicting_evidence_ids": ids}}, row
                    )

    def test_conflict_event_accepts_evidence_in_exact_same_scope(self):
        result = self.registration.register_result(
            task_id=self.task_id, payload={"result": 1}, result_kind="observation"
        )
        first = self.registration.register_evidence(
            content=b"first same-scope evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
            result_id=result.record_id,
        )
        second = self.registration.register_evidence(
            content=b"second same-scope evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
            result_id=result.record_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            ResultEvidenceQueryService._assert_conflict_evidence_scope(
                db, {"payload": {"conflicting_evidence_ids": [second.record_id]}},
                first_row,
            )

    def test_conflict_event_rejects_duplicate_peer_references(self):
        first = self.registration.register_evidence(
            content=b"primary evidence for duplicate peer check",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        peer = self.registration.register_evidence(
            content=b"peer evidence for duplicate peer check",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            with self.assertRaisesRegex(ResultEvidenceQueryError, "duplicates"):
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db,
                    {"payload": {"conflicting_evidence_ids": [peer.record_id, peer.record_id]}},
                    first_row,
                )

    def test_conflict_event_rejects_malformed_peer_identifiers(self):
        first = self.registration.register_evidence(
            content=b"primary evidence for malformed peer check",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            for invalid_id in ("", " padded ", None, 123):
                with self.subTest(invalid_id=invalid_id):
                    with self.assertRaisesRegex(ResultEvidenceQueryError, "conflicting_evidence_id"):
                        ResultEvidenceQueryService._assert_conflict_evidence_scope(
                            db,
                            {"payload": {"conflicting_evidence_ids": [invalid_id]}},
                            first_row,
                        )

    def test_conflict_event_rejects_incomplete_peer_registration_transaction_group(self):
        first = self.registration.register_evidence(
            content=b"primary evidence for peer transaction check",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        peer = self.registration.register_evidence(
            content=b"peer evidence with incomplete registration transaction",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            peer_tx = db.execute(
                "SELECT transaction_id FROM audit_events "
                "WHERE event_type='evidence.registered' AND payload_json LIKE ?",
                ("%"+peer.record_id+"%",),
            ).fetchone()
            triggers = db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_transactions'"
            ).fetchall()
            for trigger in triggers:
                name = trigger["name"].replace('"', '""')
                db.execute('DROP TRIGGER "' + name + '"')
            db.execute("PRAGMA ignore_check_constraints=ON")
            db.execute(
                "UPDATE audit_transactions SET expected_event_count=2 WHERE transaction_id=?",
                (peer_tx["transaction_id"],),
            )
            first_row = db.execute(
                "SELECT evidence_id,task_id,execution_attempt_id,result_id FROM evidence WHERE evidence_id=?",
                (first.record_id,),
            ).fetchone()
            with self.assertRaisesRegex(ResultEvidenceQueryError, "transaction group"):
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db,
                    {"payload": {"conflicting_evidence_ids": [peer.record_id]}},
                    first_row,
                )

    def test_identifiers_reject_padding_and_invalid_values(self):
        for value in ("", " ", " padded ", None, 123):
            with self.assertRaises(ResultEvidenceQueryError):
                self.query.get_result(result_id=value)
            with self.assertRaises(ResultEvidenceQueryError):
                self.query.get_evidence(evidence_id=value)

    def test_readonly_connection_rejects_create_insert_update_delete(self):
        statements = (
            "CREATE TABLE forbidden(value TEXT)",
            "INSERT INTO tasks SELECT task_id,current_revision,created_at_utc,updated_at_utc FROM tasks WHERE 0",
            "UPDATE tasks SET updated_at_utc=updated_at_utc",
            "DELETE FROM tasks WHERE task_id=?",
        )
        for sql in statements:
            with self.subTest(sql=sql):
                with self.assertRaises(Exception):
                    with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
                        if "?" in sql:
                            uow.connection.execute(sql, (self.task_id,))
                        else:
                            uow.connection.execute(sql)
