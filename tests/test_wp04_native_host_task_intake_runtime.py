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


if __name__ == "__main__":
    unittest.main()
