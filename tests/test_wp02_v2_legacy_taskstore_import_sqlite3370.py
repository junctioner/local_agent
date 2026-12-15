"""
# Exact-runtime CI follow-up: all v1 candidate applications bind installation metadata.
SQLite 3.37.0 candidate test for the supported legacy TaskStore v0 import."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unittest
from pathlib import Path

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection

ROOT = Path(__file__).resolve().parents[1] / "docs" / "design" / "clea-v1" / "sql-candidate"
PREPARE = ROOT / "v0001_legacy_taskstore_source_prepare.sql"
V1 = ROOT / "v0001_baseline_core_schema.sql"
V1_LEGACY_BUNDLE = ROOT / "v0001_legacy_taskstore_baseline_bundle.sql"
V2 = ROOT / "v0002_legacy_taskstore_import.sql"
FRESH_V2 = ROOT / "v0002_fresh_source_noop.sql"
TS = "2026-12-15T00:00:00Z"
INIT_PARAMS = {
    "installation_id": "inst_test_legacy_0001",
    "database_created_at_utc": TS,
    "applied_at_utc": TS,
}


def execute_sql_file(
    db: sqlite3.Connection, path: Path, parameters: dict[str, str] | None = None
) -> None:
    pending = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            meaningful = [
                item for item in pending.splitlines()
                if item.strip() and not item.lstrip().startswith("--")
            ]
            if meaningful:
                db.execute(pending, parameters or {})
            pending = ""
    if pending.strip() and any(
        item.strip() and not item.lstrip().startswith("--")
        for item in pending.splitlines()
    ):
        raise AssertionError(f"incomplete SQL statement at end of {path}")


def create_legacy_source(db: sqlite3.Connection) -> None:
    db.execute("""CREATE TABLE tasks (
        task_id TEXT PRIMARY KEY,
        payload_json TEXT NOT NULL,
        payload_sha256 TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status = 'received'),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE task_conflicts (
        conflict_key TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        attempted_sha256 TEXT NOT NULL,
        detected_at TEXT NOT NULL
    )""")
    db.execute("""CREATE TABLE task_results (
        task_id TEXT PRIMARY KEY,
        result_id TEXT NOT NULL UNIQUE,
        result_json TEXT NOT NULL,
        result_sha256 TEXT NOT NULL,
        recorded_at TEXT NOT NULL,
        FOREIGN KEY(task_id) REFERENCES tasks(task_id)
    )""")


class WP02LegacyTaskStoreImportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        create_legacy_source(self.db)
        payload1 = json.dumps({"task_id":"legacy-task-0001","prompt":"one"}, separators=(",", ":"))
        payload2 = json.dumps({"task_id":"legacy-task-0002","prompt":"two"}, separators=(",", ":"))
        digest1 = hashlib.sha256(payload1.encode()).hexdigest()
        digest2 = hashlib.sha256(payload2.encode()).hexdigest()
        self.db.executemany(
            "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
            [
                ("legacy-task-0001", payload1, digest1, "received", TS, TS),
                ("legacy-task-0002", payload2, digest2, "received", TS, TS),
            ],
        )
        self.db.execute(
            "INSERT INTO task_conflicts VALUES(?,?,?,?)",
            ("legacy-task-0001:" + "b" * 64, "legacy-task-0001", "b" * 64, TS),
        )
        result_json = '{"outcome":"completed","summary":"old result"}'
        self.db.execute(
            "INSERT INTO task_results VALUES(?,?,?,?,?)",
            ("legacy-task-0001", "legacy-result-0001", result_json,
             hashlib.sha256(result_json.encode()).hexdigest(), TS),
        )
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()

    def _apply_v1_and_v2(self) -> None:
        self.assertEqual(
            fingerprint_connection(self.db),
            "a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5",
        )
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V1_LEGACY_BUNDLE, INIT_PARAMS)
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        self.db.execute(
            "UPDATE installation_metadata SET value='2' WHERE key='schema_format_version'"
        )
        self.db.commit()

    def test_imports_tasks_revisions_and_conflicts_but_not_results(self) -> None:
        self._apply_v1_and_v2()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM task_revisions").fetchone()[0], 2)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM task_conflicts").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM legacy_task_results").fetchone()[0], 1)
        row = self.db.execute(
            "SELECT task_id, current_revision FROM tasks ORDER BY task_id LIMIT 1"
        ).fetchone()
        self.assertEqual(row, ("legacy-task-0001", 1))
        rev = self.db.execute(
            "SELECT task_digest, source_type, schema_version FROM task_revisions "
            "WHERE task_id='legacy-task-0001' AND request_revision=1"
        ).fetchone()
        self.assertEqual(rev[0], self.db.execute(
            "SELECT payload_sha256 FROM legacy_tasks WHERE task_id='legacy-task-0001'"
        ).fetchone()[0])
        self.assertEqual(rev[1:], ("legacy_migration", "legacy-taskstore-v0"))

    def test_all_three_legacy_snapshots_are_read_only(self) -> None:
        self._apply_v1_and_v2()
        trigger_count = self.db.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' "
            "AND name LIKE 'clea_legacy_%'"
        ).fetchone()[0]
        self.assertEqual(trigger_count, 6)
        mutations = (
            "UPDATE legacy_tasks SET updated_at='changed' WHERE task_id='legacy-task-0001'",
            "DELETE FROM legacy_task_conflicts",
            "UPDATE legacy_task_results SET result_json='{}' WHERE result_id='legacy-result-0001'",
            "DELETE FROM legacy_task_results",
        )
        for sql in mutations:
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_fresh_source_v2_is_noop_but_advances_runner_ledger(self) -> None:
        db = sqlite3.connect(":memory:")
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            execute_sql_file(db, V1, INIT_PARAMS)
            db.execute(
                "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                (1, "baseline_core_schema", "1" * 64, TS, 0, "0" * 64),
            )
            db.execute("PRAGMA user_version=1")
            db.commit()
            before = fingerprint_connection(db)
            db.execute("BEGIN IMMEDIATE")
            execute_sql_file(db, FRESH_V2)
            db.execute(
                "UPDATE installation_metadata SET value='2' WHERE key='schema_format_version'"
            )
            db.execute(
                "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                (2, "fresh_source_noop", "2" * 64, TS, 0, before),
            )
            db.execute("PRAGMA user_version=2")
            db.commit()
            self.assertEqual(fingerprint_connection(db), before)
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(
                db.execute("SELECT value FROM installation_metadata WHERE key='schema_format_version'").fetchone()[0],
                "2",
            )
            self.assertEqual(
                db.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall(),
                [(1,), (2,)],
            )
            self.assertIsNone(db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='legacy_tasks'"
            ).fetchone())
        finally:
            db.close()

    def test_orphan_legacy_conflict_fails_preflight_before_import(self) -> None:
        db = sqlite3.connect(":memory:")
        try:
            db.execute("PRAGMA foreign_keys=ON")
            create_legacy_source(db)
            db.execute(
                "INSERT INTO task_conflicts VALUES(?,?,?,?)",
                ("orphan-conflict", "missing-task", "b" * 64, TS),
            )
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            execute_sql_file(db, V1_LEGACY_BUNDLE, INIT_PARAMS)
            db.commit()
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(sqlite3.IntegrityError):
                execute_sql_file(db, V2)
            db.rollback()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM legacy_task_conflicts").fetchone()[0],
                1,
            )
        finally:
            db.close()

    def test_v2_replay_fails_closed_without_partial_import(self) -> None:
        self._apply_v1_and_v2()
        before = self.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
        self.db.execute("BEGIN IMMEDIATE")
        with self.assertRaises(sqlite3.IntegrityError):
            execute_sql_file(self.db, V2)
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], before)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM task_revisions").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
