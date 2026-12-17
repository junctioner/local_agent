import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.native_host_task_intake import (
    NativeHostTaskIntakeRuntime,
    NativeHostTaskIntakeUnavailable,
)
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
)


class NativeHostTaskIntakeRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "CLEA" / "state-v2.sqlite3"
        self.runtime = NativeHostTaskIntakeRuntime(self.database)

    @staticmethod
    def task(**overrides):
        value = {
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": "clea-task-0001",
            "task_type": "git",
            "title": "Inspect repository",
            "executor": "git",
            "action": "status",
            "parameters": {"working_directory": "D:\\\\workspace\\\\repo"},
            "confirmation": "required",
            "result_mode": "draft",
        }
        value.update(overrides)
        return value

    def read(self, sql, parameters=()):
        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            return uow.connection.execute(sql, parameters).fetchall()

    def test_first_submit_creates_current_database_and_audited_received_task(self):
        result = self.runtime.submit(self.task())
        self.assertTrue(result["accepted"])
        self.assertFalse(result["duplicate"])
        self.assertEqual(result["status"], "received")
        self.assertEqual(result["request_revision"], 1)
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(self.database.is_file())

        task = self.read("SELECT current_revision FROM tasks")[0]
        revision = self.read("SELECT task_digest, source_type FROM task_revisions")[0]
        projection = self.read("SELECT task_state FROM task_state_projection")[0]
        events = self.read("SELECT event_type FROM audit_events ORDER BY sequence_no")
        self.assertEqual(task["current_revision"], 1)
        self.assertEqual(len(revision["task_digest"]), 64)
        self.assertEqual(revision["source_type"], "extension_request")
        self.assertEqual(projection["task_state"], "RECEIVED")
        self.assertEqual(
            [row["event_type"] for row in events],
            ["task.received", "task.schema_validated"],
        )

    def test_exact_replay_is_idempotent_and_does_not_add_revision(self):
        first = self.runtime.submit(self.task())
        replay = self.runtime.submit(self.task())
        self.assertTrue(first["accepted"])
        self.assertTrue(replay["accepted"])
        self.assertTrue(replay["duplicate"])
        self.assertEqual(first["task_digest"], replay["task_digest"])
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 1)
        self.assertEqual(
            len(self.read("SELECT * FROM audit_events WHERE event_type='task.received'")),
            2,
        )

    def test_task_id_conflict_is_rejected_and_audited(self):
        self.runtime.submit(self.task())
        conflict = self.runtime.submit(self.task(title="Changed title"))
        self.assertFalse(conflict["accepted"])
        self.assertEqual(conflict["code"], "TASK_ID_CONFLICT")
        self.assertEqual(len(self.read("SELECT * FROM task_revisions")), 1)
        self.assertEqual(len(self.read("SELECT * FROM task_conflicts")), 1)

    def test_query_returns_metadata_only(self):
        self.runtime.submit(self.task())
        found = self.runtime.get("clea-task-0001")
        missing = self.runtime.get("clea-task-9999")
        self.assertTrue(found["found"])
        self.assertEqual(found["status"], "received")
        self.assertIn("task_digest", found)
        self.assertNotIn("payload_json", found)
        self.assertIsNone(found["result"])
        self.assertFalse(found["execution_enabled"])
        self.assertFalse(missing["found"])

    def test_invalid_task_is_rejected_without_task_record(self):
        result = self.runtime.submit(self.task(title=""))
        self.assertFalse(result["accepted"])
        self.assertEqual(result["code"], "TASK_TITLE_INVALID")
        self.assertEqual(len(self.read("SELECT * FROM tasks")), 0)
        self.assertEqual(
            self.read("SELECT event_type FROM audit_events")[0]["event_type"],
            "task.validation_failed",
        )

    def test_host_result_registration_uses_audit_backed_store_and_stays_unverified(self):
        self.runtime.submit(self.task())
        result = self.runtime.register_result(
            task_id="clea-task-0001",
            payload={"observation": "host received report"},
            result_kind="host_observation",
        )
        self.assertTrue(result["registered"])
        self.assertFalse(result["execution_verified"])
        self.assertFalse(result["execution_enabled"])
        row = self.read(
            "SELECT source_type, execution_verified FROM results WHERE result_id=?",
            (result["result_id"],),
        )[0]
        self.assertEqual(row["source_type"], "host_internal")
        self.assertEqual(row["execution_verified"], 0)
        events = self.read(
            "SELECT event_type FROM audit_events WHERE event_type LIKE 'result.%' ORDER BY sequence_no"
        )
        self.assertEqual(
            [item["event_type"] for item in events],
            ["result.received", "result.normalized"],
        )

    def test_host_evidence_registration_and_digest_verification_do_not_prove_execution(self):
        self.runtime.submit(self.task())
        content = b"native-host-observed-bytes"
        evidence = self.runtime.register_evidence(
            content=content, evidence_type="result", task_id="clea-task-0001",
        )
        self.assertTrue(evidence["registered"])
        self.assertFalse(evidence["execution_verified"])
        row = self.read(
            "SELECT source_type, content_digest FROM evidence WHERE evidence_id=?",
            (evidence["evidence_id"],),
        )[0]
        self.assertEqual(row["source_type"], "native_host")
        self.assertEqual(row["content_digest"], evidence["digest"])

        verified = self.runtime.verify_evidence_digest(
            evidence_id=evidence["evidence_id"],
            content=content,
            expected_digest=evidence["digest"],
        )
        self.assertTrue(verified["verified"])
        self.assertEqual(verified["verification_status"], "verified")
        self.assertFalse(verified["execution_verified"])
        self.assertFalse(verified["execution_enabled"])
        projection = self.read(
            "SELECT verification_state FROM evidence_state_projection WHERE evidence_id=?",
            (evidence["evidence_id"],),
        )[0]
        self.assertEqual(projection["verification_state"], "verified")

    def test_host_result_registration_rejects_unknown_task_without_partial_write(self):
        with self.assertRaises(Exception):
            self.runtime.register_result(
                task_id="clea-task-9999",
                payload={"observation": "orphan"},
            )
        self.assertEqual(len(self.read("SELECT * FROM results")), 0)
        self.assertEqual(len(self.read("SELECT * FROM audit_events")), 0)

    def test_existing_non_clea_database_is_never_overwritten(self):
        other = Path(self.temp.name) / "existing.sqlite3"
        connection = sqlite3.connect(other)
        connection.execute("CREATE TABLE preserve_me(value TEXT)")
        connection.execute("INSERT INTO preserve_me VALUES ('keep')")
        connection.commit()
        connection.close()

        with self.assertRaises(NativeHostTaskIntakeUnavailable):
            NativeHostTaskIntakeRuntime(other)

        connection = sqlite3.connect(other)
        try:
            self.assertEqual(
                connection.execute("SELECT value FROM preserve_me").fetchone()[0],
                "keep",
            )
        finally:
            connection.close()

    def test_database_path_symlink_is_rejected(self):
        target = Path(self.temp.name) / "target.sqlite3"
        target.write_bytes(b"not a database")
        link = Path(self.temp.name) / "linked.sqlite3"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Windows symlink privilege is unavailable")
        with self.assertRaises(NativeHostTaskIntakeUnavailable):
            NativeHostTaskIntakeRuntime(link)


    def test_runtime_result_query_returns_registered_payload_without_audit_write(self):
        self.runtime.submit(self.task())
        registered = self.runtime.register_result(
            task_id="clea-task-0001",
            payload={"observation": "runtime query", "exit_code": 0},
            result_kind="host_observation",
        )
        before = self.read("SELECT COUNT(*) AS count FROM audit_events")[0]["count"]

        found = self.runtime.get_result(registered["result_id"])
        missing = self.runtime.get_result("clea-result-missing-0001")

        self.assertTrue(found["found"])
        self.assertEqual(found["payload"], {"observation": "runtime query", "exit_code": 0})
        self.assertEqual(found["payload_digest"], registered["digest"])
        self.assertEqual(found["source_type"], "host_internal")
        self.assertFalse(found["execution_verified"])
        self.assertFalse(found["execution_enabled"])
        self.assertFalse(missing["found"])
        after = self.read("SELECT COUNT(*) AS count FROM audit_events")[0]["count"]
        self.assertEqual(after, before)

    def test_runtime_evidence_query_returns_metadata_and_enforces_scope(self):
        self.runtime.submit(self.task())
        registered_result = self.runtime.register_result(
            task_id="clea-task-0001",
            payload={"observation": "evidence parent"},
        )
        content = b"runtime-query-evidence"
        registered_evidence = self.runtime.register_evidence(
            content=content,
            evidence_type="result",
            task_id="clea-task-0001",
            result_id=registered_result["result_id"],
            storage_ref="private://evidence/location",
        )
        before = self.read("SELECT COUNT(*) AS count FROM audit_events")[0]["count"]

        found = self.runtime.get_evidence(
            registered_evidence["evidence_id"],
            task_id="clea-task-0001",
            result_id=registered_result["result_id"],
        )
        missing = self.runtime.get_evidence("clea-evidence-missing-0001")

        self.assertTrue(found["found"])
        self.assertEqual(found["content_digest"], registered_evidence["digest"])
        self.assertEqual(found["source_type"], "native_host")
        self.assertNotIn("content", found)
        self.assertNotIn("storage_ref", found)
        self.assertFalse(found["execution_verified"])
        self.assertFalse(found["execution_enabled"])
        self.assertFalse(missing["found"])
        with self.assertRaises(Exception):
            self.runtime.get_evidence(
                registered_evidence["evidence_id"],
                task_id="clea-task-other-0001",
            )
        with self.assertRaises(Exception):
            self.runtime.get_evidence(
                registered_evidence["evidence_id"],
                result_id="clea-result-other-0001",
            )
        after = self.read("SELECT COUNT(*) AS count FROM audit_events")[0]["count"]
        self.assertEqual(after, before)

    def test_runtime_result_and_evidence_query_reject_invalid_identifiers(self):
        for value in ("", None, 123):
            with self.subTest(value=value):
                with self.assertRaises(Exception):
                    self.runtime.get_result(value)
                with self.assertRaises(Exception):
                    self.runtime.get_evidence(value)


if __name__ == "__main__":
    unittest.main()
