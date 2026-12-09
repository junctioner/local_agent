import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from host.clea_native_host import TaskStore
from host.create_mock_result import (
    MOCK_TITLE,
    MockResultError,
    create_mock_result,
)


class ControlledMockResultTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "state.sqlite3"
        self.store = TaskStore(self.database)
        self.task_id = "clea-mock-m26-20261210-01"

    def tearDown(self):
        self.temp_dir.cleanup()

    def mock_task(self, task_id=None):
        return {
            "protocol": "CLEA",
            "version": "1.0",
            "task_id": task_id or self.task_id,
            "task_type": "data",
            "title": MOCK_TITLE,
            "executor": "data",
            "action": "mock_result_test",
            "parameters": {"scenario": "completed"},
            "confirmation": "required",
            "result_mode": "draft",
        }

    def register_mock_task(self):
        result = self.store.submit(self.mock_task())
        self.assertTrue(result["accepted"])
        self.assertEqual(result["status"], "received")

    def test_mock_result_is_recorded_with_explicit_unverified_markers(self):
        self.register_mock_task()
        result = create_mock_result(self.task_id, self.database)
        snapshot = self.store.get_result(self.task_id)

        self.assertTrue(result["accepted"])
        self.assertTrue(result["mock_only"])
        self.assertFalse(result["duplicate"])
        self.assertFalse(result["execution_verified"])
        self.assertFalse(result["execution_enabled"])
        self.assertTrue(snapshot["found"])
        self.assertEqual(snapshot["result"]["result_kind"], "mock")
        self.assertEqual(snapshot["result"]["source"], "host_internal")
        self.assertFalse(snapshot["result"]["execution_verified"])
        self.assertIn("No Git, Shell, PowerShell", snapshot["result"]["output"])
        canonical = json.dumps(
            snapshot["result"], ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        self.assertEqual(snapshot["result_sha256"], hashlib.sha256(canonical).hexdigest())
        self.assertEqual(result["result_sha256"], snapshot["result_sha256"])

    def test_mock_result_is_deterministic_and_idempotent(self):
        self.register_mock_task()
        first = create_mock_result(self.task_id, self.database)
        second = create_mock_result(self.task_id, self.database)
        self.assertEqual(first["result_id"], second["result_id"])
        self.assertFalse(first["duplicate"])
        self.assertTrue(second["duplicate"])
        self.assertEqual(first["result_sha256"], second["result_sha256"])

    def test_mock_result_rejects_non_mock_task_id(self):
        with self.assertRaises(MockResultError) as caught:
            create_mock_result("clea-real-task-0001", self.database)
        self.assertEqual(caught.exception.code, "MOCK_TASK_ID_REQUIRED")

    def test_mock_result_rejects_unregistered_task(self):
        with self.assertRaises(MockResultError) as caught:
            create_mock_result(self.task_id, self.database)
        self.assertEqual(caught.exception.code, "TASK_NOT_FOUND")

    def test_mock_result_rejects_task_with_wrong_action(self):
        task = self.mock_task()
        task["action"] = "status"
        self.assertTrue(self.store.submit(task)["accepted"])
        with self.assertRaises(MockResultError) as caught:
            create_mock_result(self.task_id, self.database)
        self.assertEqual(caught.exception.code, "MOCK_TASK_NOT_ELIGIBLE")
        self.assertFalse(self.store.get_result(self.task_id).get("found"))

    def test_mock_result_rejects_extra_task_fields(self):
        task = self.mock_task()
        task["metadata"] = {"mock": True}
        self.assertTrue(self.store.submit(task)["accepted"])
        with self.assertRaises(MockResultError) as caught:
            create_mock_result(self.task_id, self.database)
        self.assertEqual(caught.exception.code, "MOCK_TASK_NOT_ELIGIBLE")


if __name__ == "__main__":
    unittest.main()
