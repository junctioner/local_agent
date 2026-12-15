"""Build the supported legacy TaskStore v0 source schema and fingerprint it."""
from __future__ import annotations

import sqlite3
import unittest

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection


LEGACY_DDL = (
    """CREATE TABLE IF NOT EXISTS tasks (
        task_id TEXT PRIMARY KEY,
        payload_json TEXT NOT NULL,
        payload_sha256 TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status = 'received'),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS task_conflicts (
        conflict_key TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        attempted_sha256 TEXT NOT NULL,
        detected_at TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS task_results (
        task_id TEXT PRIMARY KEY,
        result_id TEXT NOT NULL UNIQUE,
        result_json TEXT NOT NULL,
        result_sha256 TEXT NOT NULL,
        recorded_at TEXT NOT NULL,
        FOREIGN KEY(task_id) REFERENCES tasks(task_id)
    )""",
)


class LegacyTaskStoreFingerprintTests(unittest.TestCase):
    def test_exact_supported_legacy_taskstore_shape_and_fingerprint(self) -> None:
        db = sqlite3.connect(":memory:")
        try:
            db.execute("PRAGMA foreign_keys=ON")
            for statement in LEGACY_DDL:
                db.execute(statement)
            tables = {
                row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            self.assertEqual(tables, {"tasks", "task_conflicts", "task_results"})
            expected_columns = {
                "tasks": ["task_id", "payload_json", "payload_sha256", "status", "created_at", "updated_at"],
                "task_conflicts": ["conflict_key", "task_id", "attempted_sha256", "detected_at"],
                "task_results": ["task_id", "result_id", "result_json", "result_sha256", "recorded_at"],
            }
            for table, columns in expected_columns.items():
                actual = [
                    row[1] for row in db.execute(f"PRAGMA table_info({table})")
                ]
                self.assertEqual(actual, columns)
            fk = db.execute("PRAGMA foreign_key_list(task_results)").fetchall()
            self.assertEqual([(row[2], row[3], row[4]) for row in fk], [("tasks", "task_id", "task_id")])
            fingerprint = fingerprint_connection(db)
            print("WP02 supported legacy TaskStore v0 fingerprint:", fingerprint)
            self.assertEqual(
                fingerprint,
                "a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5",
            )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
