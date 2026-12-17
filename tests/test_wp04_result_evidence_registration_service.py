import tempfile
import unittest
from contextlib import closing
from pathlib import Path
import sqlite3

from host.clea_host.application.task_intake_service import TaskIntakeService
from host.clea_host.application.task_request_factory import (
    DefaultTaskPayloadCanonicalizer, TaskRequestFactory,
)
from host.clea_host.application.result_evidence_registration_service import (
    ResultEvidenceRegistrationError, ResultEvidenceRegistrationService,
)
from host.clea_host.application.result_evidence_query_service import ResultEvidenceQueryService
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.jcs_canonicalizer import (
    Rfc8785Canonicalizer, Sha256DigestProvider,
)
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory, SQLiteUnitOfWorkFactory,
)


class ResultEvidenceRegistrationServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.ids = SecureIdGenerator()
        self.clock = SystemClock(self.ids.new_host_session_id())
        factory = TaskRequestFactory(DefaultTaskPayloadCanonicalizer(
            Rfc8785Canonicalizer(), Sha256DigestProvider()
        ))
        self.task_intake = TaskIntakeService(
            uow_factory=SQLiteUnitOfWorkFactory(self.database),
            task_request_factory=factory, id_generator=self.ids, clock=self.clock,
        )
        self.task_id = "wp04-result-task-001"
        self.task_intake.submit({
            "protocol": "CLEA", "version": "1.0", "task_id": self.task_id,
            "task_type": "git", "title": "Inspect repository", "executor": "git",
            "action": "status", "parameters": {},
        })
        self.service = ResultEvidenceRegistrationService(
            uow_factory=SQLiteUnitOfWorkFactory(self.database),
            id_generator=self.ids, clock=self.clock,
        )

    def read(self, sql, parameters=()):
        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            return uow.connection.execute(sql, parameters).fetchall()

    def test_result_registration_is_atomic_and_never_claims_execution_verification(self):
        registered = self.service.register_result(
            task_id=self.task_id, payload={"exit_code": 0, "stdout": "clean"},
            result_kind="git_status",
        )
        row = self.read("SELECT * FROM results WHERE result_id=?", (registered.record_id,))[0]
        projection = self.read(
            "SELECT verification_state FROM result_state_projection WHERE result_id=?",
            (registered.record_id,),
        )[0]
        events = self.read(
            "SELECT event_type FROM audit_events WHERE event_type LIKE 'result.%' ORDER BY sequence_no"
        )
        self.assertEqual(row["payload_digest"], registered.digest)
        self.assertEqual(row["execution_verified"], 0)
        self.assertFalse(registered.execution_verified)
        self.assertEqual(projection["verification_state"], "unverified")
        self.assertEqual([item["event_type"] for item in events],
                         ["result.received", "result.normalized"])

    def test_evidence_registration_and_digest_verification_are_distinct_from_execution_proof(self):
        evidence = self.service.register_evidence(
            content=b"host-observed-evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        projection = self.read(
            "SELECT verification_state FROM evidence_state_projection WHERE evidence_id=?",
            (evidence.record_id,),
        )[0]
        self.assertEqual(projection["verification_state"], "unverified")
        audit_payload = self.read(
            "SELECT event_schema_version,payload_json FROM audit_events WHERE event_type='evidence.registered' AND payload_json LIKE ?",
            ("%" + evidence.record_id + "%",),
        )[0]
        import json
        self.assertEqual(audit_payload["event_schema_version"], 2)
        self.assertIsNone(json.loads(audit_payload["payload_json"])["result_id"])

        verified = self.service.verify_evidence_digest(
            evidence_id=evidence.record_id, content=b"host-observed-evidence", expected_digest=evidence.digest,
        )
        projection = self.read(
            "SELECT verification_state FROM evidence_state_projection WHERE evidence_id=?",
            (evidence.record_id,),
        )[0]
        self.assertEqual(verified.status, "verified")
        self.assertEqual(projection["verification_state"], "verified")
        self.assertEqual(len(self.read("SELECT * FROM audit_events WHERE event_type='evidence.digest_verified'")), 1)

    def test_untrusted_source_is_marked_and_cannot_be_promoted_by_digest_match(self):
        evidence = self.service.register_evidence(
            content=b"extension supplied", evidence_type="result",
            source_type="firefox_extension", task_id=self.task_id,
        )
        events = self.read(
            "SELECT event_type FROM audit_events WHERE event_type LIKE 'evidence.%' ORDER BY sequence_no"
        )
        self.assertEqual([row["event_type"] for row in events],
                         ["evidence.registered", "evidence.source_untrusted"])
        with self.assertRaises(ResultEvidenceRegistrationError):
            self.service.verify_evidence_digest(
                evidence_id=evidence.record_id, content=b"extension supplied", expected_digest=evidence.digest,
            )
        self.assertEqual(len(self.read(
            "SELECT * FROM audit_events WHERE event_type='evidence.digest_verified'"
        )), 0)

    def test_linked_evidence_registration_audit_attests_result_id(self):
        result = self.service.register_result(
            task_id=self.task_id, payload={"ok": True}, result_kind="observation",
        )
        evidence = self.service.register_evidence(
            content=b"linked evidence", evidence_type="result",
            source_type="native_host", task_id=self.task_id, result_id=result.record_id,
        )
        row = self.read(
            "SELECT event_schema_version,payload_json FROM audit_events "
            "WHERE event_type='evidence.registered' AND payload_json LIKE ?",
            ("%" + evidence.record_id + "%",),
        )[0]
        import json
        self.assertEqual(row["event_schema_version"], 2)
        self.assertEqual(json.loads(row["payload_json"])["result_id"], result.record_id)

    def test_missing_task_is_rejected_without_audit_write(self):
        with self.assertRaises(ResultEvidenceRegistrationError):
            self.service.register_result(
                task_id="missing-task-0001", payload={"ok": True},
                result_kind="test", execution_attempt_id="missing-attempt",
            )
        self.assertEqual(len(self.read("SELECT * FROM results")), 0)
        self.assertEqual(len(self.read("SELECT * FROM audit_events")), 2)

    def test_projection_failure_rolls_back_result_and_audit_group(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            uow.connection.execute(
                """CREATE TRIGGER reject_result_projection
                   BEFORE INSERT ON result_state_projection
                   BEGIN SELECT RAISE(ABORT, 'injected projection failure'); END"""
            )
            uow.commit()
        with self.assertRaises(Exception):
            self.service.register_result(
                task_id=self.task_id, payload={"ok": True}, result_kind="test",
            )
        self.assertEqual(len(self.read("SELECT * FROM results")), 0)
        self.assertEqual(len(self.read("SELECT * FROM audit_events WHERE event_type LIKE 'result.%'")), 0)


    def test_evidence_conflict_registration_is_atomic_and_updates_projection(self):
        primary = self.service.register_evidence(
            content=b"primary conflict record", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        peer = self.service.register_evidence(
            content=b"peer conflict record", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        recorded = self.service.record_evidence_conflict(
            evidence_id=primary.record_id,
            conflicting_evidence_ids=[peer.record_id],
            conflict_type="evidence_conflict",
        )
        self.assertEqual(recorded.record_id, primary.record_id)
        self.assertEqual(recorded.digest, primary.digest)
        self.assertEqual(recorded.status, "conflict_recorded")
        event = self.read(
            """SELECT event_schema_version,outcome,reason_code,payload_json
               FROM audit_events WHERE event_type='evidence.conflict_detected'
               AND payload_json LIKE ?""",
            ("%" + primary.record_id + "%",),
        )[0]
        import json
        self.assertEqual(event["event_schema_version"], 1)
        self.assertEqual(event["outcome"], "unverified")
        self.assertEqual(event["reason_code"], "EVIDENCE_CONFLICT")
        payload = json.loads(event["payload_json"])
        self.assertEqual(payload["evidence_id"], primary.record_id)
        self.assertEqual(payload["conflicting_evidence_ids"], [peer.record_id])
        self.assertEqual(payload["conflict_type"], "evidence_conflict")
        projection = self.read(
            """SELECT verification_state,last_event_id FROM evidence_state_projection
               WHERE evidence_id=?""",
            (primary.record_id,),
        )[0]
        self.assertEqual(projection["verification_state"], "unverified")
        self.assertTrue(projection["last_event_id"])
        query = ResultEvidenceQueryService(
            uow_factory=SQLiteReadOnlyUnitOfWorkFactory(self.database)
        )
        queried = query.get_evidence(evidence_id=primary.record_id)
        self.assertTrue(queried["found"])
        self.assertEqual(queried["verification_state"], "unverified")

    def test_digest_verification_rejects_projection_cursor_anchored_to_another_evidence(self):
        primary = self.service.register_evidence(
            content=b"cursor anchor primary", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        other = self.service.register_evidence(
            content=b"cursor anchor other", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        other_event = self.read(
            """SELECT event_id,sequence_no FROM audit_events
               WHERE event_type='evidence.registered' AND payload_json LIKE ?""",
            ("%" + other.record_id + "%",),
        )[0]
        with closing(sqlite3.connect(self.database)) as db:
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
                (other_event["event_id"], other_event["sequence_no"], primary.record_id),
            )
            db.commit()

        before = self.read(
            "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.digest_verified'"
        )[0]["count"]
        with self.assertRaisesRegex(
            Exception, "projection cursor disagrees with its authoritative lifecycle event"
        ):
            self.service.verify_evidence_digest(
                evidence_id=primary.record_id,
                content=b"cursor anchor primary",
                expected_digest=primary.digest,
            )
        after = self.read(
            "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.digest_verified'"
        )[0]["count"]
        self.assertEqual(after, before)
        projection = self.read(
            """SELECT verification_state,last_event_id,last_sequence_no
               FROM evidence_state_projection WHERE evidence_id=?""",
            (primary.record_id,),
        )[0]
        self.assertEqual(projection["last_event_id"], other_event["event_id"])
        self.assertEqual(projection["verification_state"], "unverified")

    def test_rejected_conflict_is_terminal_and_later_verification_attempts_roll_back(self):
        primary = self.service.register_evidence(
            content=b"terminal conflict primary", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        peer = self.service.register_evidence(
            content=b"terminal conflict peer", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        conflict = self.service.record_evidence_conflict(
            evidence_id=primary.record_id,
            conflicting_evidence_ids=[peer.record_id],
            conflict_type="evidence_conflict",
            outcome="rejected",
        )
        self.assertEqual(conflict.status, "conflict_recorded")
        projection = self.read(
            """SELECT verification_state,last_event_id,last_sequence_no
               FROM evidence_state_projection WHERE evidence_id=?""",
            (primary.record_id,),
        )[0]
        self.assertEqual(projection["verification_state"], "rejected")
        event_counts_before = (
            self.read(
                "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.digest_verified'"
            )[0]["count"],
            self.read(
                "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.conflict_detected'"
            )[0]["count"],
        )

        with self.assertRaisesRegex(Exception, "terminal"):
            self.service.verify_evidence_digest(
                evidence_id=primary.record_id,
                content=b"terminal conflict primary",
                expected_digest=primary.digest,
            )
        with self.assertRaisesRegex(Exception, "terminal"):
            self.service.record_evidence_conflict(
                evidence_id=primary.record_id,
                conflicting_evidence_ids=[peer.record_id],
                conflict_type="state_transition_conflict",
                outcome="unverified",
            )

        event_counts_after = (
            self.read(
                "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.digest_verified'"
            )[0]["count"],
            self.read(
                "SELECT COUNT(*) AS count FROM audit_events WHERE event_type='evidence.conflict_detected'"
            )[0]["count"],
        )
        self.assertEqual(event_counts_after, event_counts_before)
        final_projection = self.read(
            """SELECT verification_state,last_event_id,last_sequence_no
               FROM evidence_state_projection WHERE evidence_id=?""",
            (primary.record_id,),
        )[0]
        self.assertEqual(tuple(final_projection), tuple(projection))
        queried = ResultEvidenceQueryService(
            uow_factory=SQLiteReadOnlyUnitOfWorkFactory(self.database)
        ).get_evidence(evidence_id=primary.record_id)
        self.assertTrue(queried["found"])
        self.assertEqual(queried["verification_state"], "rejected")

    def test_evidence_conflict_registration_rejects_self_duplicate_and_malformed_peers(self):
        evidence = self.service.register_evidence(
            content=b"conflict validation primary", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        invalid_calls = (
            {"conflicting_evidence_ids": [evidence.record_id], "conflict_type": "evidence_conflict"},
            {"conflicting_evidence_ids": ["peer-1", "peer-1"], "conflict_type": "evidence_conflict"},
            {"conflicting_evidence_ids": [" padded "], "conflict_type": "evidence_conflict"},
            {"conflicting_evidence_ids": ["peer-1"], "conflict_type": "unknown"},
        )
        for kwargs in invalid_calls:
            with self.subTest(kwargs=kwargs), self.assertRaises(ResultEvidenceRegistrationError):
                self.service.record_evidence_conflict(evidence_id=evidence.record_id, **kwargs)
        self.assertEqual(
            len(self.read("SELECT * FROM audit_events WHERE event_type='evidence.conflict_detected'")),
            0,
        )

    def test_evidence_conflict_registration_rejects_cross_scope_peer_atomically(self):
        primary = self.service.register_evidence(
            content=b"primary scoped conflict", evidence_type="result",
            source_type="native_host", task_id=self.task_id,
        )
        other_task_id = "wp04-result-task-002"
        self.task_intake.submit({
            "protocol": "CLEA", "version": "1.0", "task_id": other_task_id,
            "task_type": "git", "title": "Inspect another repository", "executor": "git",
            "action": "status", "parameters": {},
        })
        peer = self.service.register_evidence(
            content=b"cross scope peer", evidence_type="result",
            source_type="native_host", task_id=other_task_id,
        )
        with self.assertRaises(Exception):
            self.service.record_evidence_conflict(
                evidence_id=primary.record_id,
                conflicting_evidence_ids=[peer.record_id],
                conflict_type="evidence_conflict",
            )
        self.assertEqual(
            len(self.read("SELECT * FROM audit_events WHERE event_type='evidence.conflict_detected'")),
            0,
        )

    def test_conflict_registration_rejects_incomplete_peer_registration_transaction_atomically(self):
        primary = self.service.register_evidence(
            content=b"primary evidence for transaction integrity",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        peer = self.service.register_evidence(
            content=b"peer evidence for transaction integrity",
            evidence_type="result", source_type="native_host", task_id=self.task_id,
        )
        with closing(sqlite3.connect(self.database)) as db:
            db.row_factory = sqlite3.Row
            peer_tx = db.execute(
                "SELECT transaction_id FROM audit_events "
                "WHERE event_type='evidence.registered' AND payload_json LIKE ?",
                ("%" + peer.record_id + "%",),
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
            db.commit()

        with self.assertRaisesRegex(Exception, "transaction group"):
            self.service.record_evidence_conflict(
                evidence_id=primary.record_id,
                conflicting_evidence_ids=[peer.record_id],
                conflict_type="evidence_conflict",
            )
        self.assertEqual(
            len(self.read(
                "SELECT * FROM audit_events WHERE event_type='evidence.conflict_detected'"
            )),
            0,
        )
        primary_projection = self.read(
            "SELECT verification_state FROM evidence_state_projection WHERE evidence_id=?",
            (primary.record_id,),
        )[0]
        self.assertEqual(primary_projection["verification_state"], "unverified")


if __name__ == "__main__":
    unittest.main()
