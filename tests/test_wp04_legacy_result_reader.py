import json
import sqlite3
import tempfile
from contextlib import closing
import unittest
from pathlib import Path
from unittest.mock import patch

from host.clea_native_host import Session, TaskStore, handle_message
from host.clea_host.legacy_result_reader import (
    LegacyResultReadError,
    LegacyTaskResultReader,
)


def _valid_task(task_id="clea-task-0001"):
    return {
        "protocol": "CLEA", "version": "1.0", "task_id": task_id,
        "task_type": "git", "title": "Inspect repository", "executor": "git",
        "action": "status", "parameters": {"working_directory": "D:\\\\workspace\\\\repo"},
        "confirmation": "required", "result_mode": "draft",
    }


def _valid_result(task_id="clea-task-0001"):
    return {
        "task_id": task_id, "result_id": "clea-result-0001",
        "outcome": "completed", "summary": "Synthetic legacy report",
        "output": "No command was executed.", "error": "",
    }


def _envelope(message_type, request_id, payload):
    return {
        "protocol": "CLEA-NM", "version": 1, "message_type": message_type,
        "request_id": request_id, "payload": payload,
    }


class LegacyTaskResultReaderTests(unittest.TestCase):
    def test_reads_existing_report_without_writing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            store = TaskStore(database)
            store.submit(_valid_task())
            store.record_result(_valid_result())

            result = LegacyTaskResultReader(database).get_result("clea-task-0001")
            self.assertTrue(result["found"])
            self.assertEqual(result["result"]["result_id"], "clea-result-0001")
            self.assertFalse(result["execution_verified"])
            self.assertFalse(result["execution_enabled"])

            with closing(sqlite3.connect(database)) as connection, connection:
                tables = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
            self.assertIn("task_results", tables)

    def test_missing_database_or_result_table_returns_not_found_without_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.sqlite3"
            self.assertFalse(LegacyTaskResultReader(missing).get_result("clea-task-0001")["found"])
            self.assertFalse(missing.exists())

            empty = Path(directory) / "empty.sqlite3"
            with closing(sqlite3.connect(empty)) as connection, connection:
                connection.execute("CREATE TABLE unrelated (value TEXT)")
            self.assertFalse(LegacyTaskResultReader(empty).get_result("clea-task-0001")["found"])

    def test_oversized_or_invalid_json_report_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            with closing(sqlite3.connect(database)) as connection, connection:
                connection.execute(
                    "CREATE TABLE task_results (task_id TEXT PRIMARY KEY, result_json TEXT, result_sha256 TEXT, recorded_at TEXT)"
                )
                connection.execute(
                    "INSERT INTO task_results VALUES (?, ?, ?, ?)",
                    ("clea-task-0001", json.dumps({"output": "x" * (48 * 1024)}), "a" * 64, "now"),
                )
            with self.assertRaises(LegacyResultReadError):
                LegacyTaskResultReader(database).get_result("clea-task-0001")

            with closing(sqlite3.connect(database)) as connection, connection:
                connection.execute(
                    "UPDATE task_results SET result_json=? WHERE task_id=?",
                    ("{broken", "clea-task-0001"),
                )
            with self.assertRaises(LegacyResultReadError):
                LegacyTaskResultReader(database).get_result("clea-task-0001")

    def test_production_result_query_uses_legacy_reader_not_task_store(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "legacy.sqlite3"
            store = TaskStore(database)
            store.submit(_valid_task())
            store.record_result(_valid_result())
            session = Session(ready=True, capabilities={"task_result_query"})
            with patch("host.clea_native_host.legacy_result_database_path", return_value=database):
                response = handle_message(
                    _envelope("task_result_get", "legacy-result-query", {"task_id": "clea-task-0001"}),
                    session,
                )
            self.assertEqual(response["message_type"], "task_result_query_ack")
            self.assertTrue(response["payload"]["found"])
            self.assertIsInstance(session.legacy_result_reader, LegacyTaskResultReader)
            self.assertIsNone(session.task_store)
            self.assertFalse(response["payload"]["execution_verified"])
            self.assertFalse(response["payload"]["execution_enabled"])

    def test_symbolic_link_database_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "target.sqlite3"
            link = Path(directory) / "linked.sqlite3"
            with closing(sqlite3.connect(target)) as connection, connection:
                connection.execute("CREATE TABLE task_results (task_id TEXT, result_json TEXT, result_sha256 TEXT, recorded_at TEXT)")
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("Windows symbolic-link privilege is unavailable")
            with self.assertRaises(LegacyResultReadError):
                LegacyTaskResultReader(link).get_result("clea-task-0001")


if __name__ == "__main__":
    unittest.main()
