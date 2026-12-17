import tempfile
import unittest
from pathlib import Path

from host.clea_host.application.task_intake_service import TaskIntakeService
from host.clea_host.application.task_request_factory import (
    DefaultTaskPayloadCanonicalizer, TaskRequestFactory,
)
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.jcs_canonicalizer import (
    Rfc8785Canonicalizer, Sha256DigestProvider,
)
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory, SQLiteUnitOfWorkFactory,
)


class TaskIntakeServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.ids = SecureIdGenerator()
        self.clock = SystemClock(self.ids.new_host_session_id())
        canonicalizer = DefaultTaskPayloadCanonicalizer(
            Rfc8785Canonicalizer(), Sha256DigestProvider()
        )
        self.factory = TaskRequestFactory(canonicalizer)
        self.service = TaskIntakeService(
            uow_factory=SQLiteUnitOfWorkFactory(self.database),
            task_request_factory=self.factory,
            id_generator=self.ids,
            clock=self.clock,
        )

    @staticmethod
    def payload(**overrides):
        value = {
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": "task-intake-0001",
            "task_type": "git",
            "title": "Inspect repository",
            "executor": "git",
            "action": "status",
            "parameters": {},
        }
        value.update(overrides)
        return value

    def read(self, sql, parameters=()):
        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            return uow.connection.execute(sql, parameters).fetchall()

    def test_new_task_persists_revision_audit_and_received_projection_atomically(self):
        result = self.service.submit(self.payload())
        self.assertEqual(result.status, "accepted")
        self.assertEqual(result.request_revision, 1)
        self.assertEqual(len(result.task_digest), 64)

        tasks = self.read("SELECT * FROM tasks")
        revisions = self.read("SELECT * FROM task_revisions")
        projection = self.read("SELECT * FROM task_state_projection")
        events = self.read(
            "SELECT event_type, task_id, request_revision FROM audit_events ORDER BY sequence_no"
        )
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["current_revision"], 1)
        self.assertEqual(len(revisions), 1)
        self.assertEqual(revisions[0]["task_digest"], result.task_digest)
        self.assertEqual(
            revisions[0]["schema_version"],
            "task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1",
        )
        self.assertEqual(revisions[0]["source_type"], "extension_request")
        expected_payload = self.factory.from_untrusted_json(self.payload()).canonical_payload_bytes.decode("utf-8")
        self.assertEqual(revisions[0]["canonical_payload_json"], expected_payload)
        self.assertEqual(projection[0]["task_state"], "RECEIVED")
        self.assertEqual(
            [row["event_type"] for row in events],
            ["task.received", "task.schema_validated"],
        )
        self.assertTrue(all(row["task_id"] == result.task_id for row in events))

    def test_exact_replay_is_idempotent_and_audited_without_new_revision(self):
        first = self.service.submit(self.payload())
        replay = self.service.submit(self.payload())
        self.assertEqual(replay.status, "duplicate")
        self.assertEqual(replay.task_digest, first.task_digest)
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 1)
        duplicate_events = self.read(
            "SELECT payload_json FROM audit_events WHERE event_type='task.duplicate_received'"
        )
        self.assertEqual(len(duplicate_events), 1)
        self.assertIn('"digest_match":true', duplicate_events[0]["payload_json"])

    def test_same_task_id_with_different_digest_records_conflict_and_preserves_original(self):
        first = self.service.submit(self.payload())
        conflict = self.service.submit(self.payload(title="Different request"))
        self.assertEqual(conflict.status, "conflict")
        self.assertEqual(conflict.reason_code, "TASK_ID_CONFLICT")
        self.assertNotEqual(conflict.task_digest, first.task_digest)
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 1)
        conflicts = self.read("SELECT * FROM task_conflicts")
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]["existing_digest"], first.task_digest)
        self.assertEqual(conflicts[0]["incoming_digest"], conflict.task_digest)
        self.assertEqual(
            self.read("SELECT current_revision FROM tasks")[0]["current_revision"], 1
        )
        event = self.read(
            "SELECT outcome, reason_code, payload_json FROM audit_events "
            "WHERE event_type='task.duplicate_received'"
        )[0]
        self.assertEqual(event["outcome"], "rejected")
        self.assertEqual(event["reason_code"], "TASK_ID_CONFLICT")
        self.assertIn('"digest_match":false', event["payload_json"])

    def test_invalid_payload_is_audited_without_creating_task_records(self):
        result = self.service.submit(self.payload(title=""))
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason_code, "TASK_TITLE_INVALID")
        self.assertEqual(len(self.read("SELECT * FROM tasks")), 0)
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 0)
        event = self.read(
            "SELECT event_type, outcome, payload_json FROM audit_events"
        )[0]
        self.assertEqual(event["event_type"], "task.validation_failed")
        self.assertEqual(event["outcome"], "rejected")
        self.assertIn('"field_path":"#/title"', event["payload_json"])

    def test_projection_failure_rolls_back_revision_and_audit_group(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            uow.connection.execute(
                """CREATE TRIGGER reject_initial_task_projection
                   BEFORE INSERT ON task_state_projection
                   BEGIN SELECT RAISE(ABORT, 'injected projection failure'); END"""
            )
            uow.commit()

        with self.assertRaises(Exception):
            self.service.submit(self.payload())

        self.assertEqual(len(self.read("SELECT * FROM tasks")), 0)
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 0)
        self.assertEqual(len(self.read("SELECT * FROM audit_events")), 0)
        self.assertEqual(len(self.read("SELECT * FROM audit_transactions")), 0)
        metadata = self.read(
            "SELECT value FROM installation_metadata WHERE key='last_event_sequence'"
        )
        self.assertEqual(metadata[0]["value"], "0")

    def test_unsupported_source_type_is_rejected_before_database_write(self):
        with self.assertRaises(Exception):
            self.service.submit(self.payload(), source_type="untrusted")
        self.assertEqual(len(self.read("SELECT * FROM audit_events")), 0)


if __name__ == "__main__":
    unittest.main()
