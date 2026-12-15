"""Exact SQLite 3.37.0 tests for WP02 legacy TaskStore v2 reconciliation."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unittest
from pathlib import Path

from host.clea_host.infrastructure.wp02_legacy_taskstore_reconciler import (
    WP02LegacyReconciliationError,
    reconcile_legacy_taskstore_import,
)

ROOT = Path(__file__).resolve().parents[1] / "docs" / "design" / "clea-v1" / "sql-candidate"
V1 = ROOT / "v0001_legacy_taskstore_baseline_bundle.sql"
V2 = ROOT / "v0002_legacy_taskstore_import.sql"
TS = "2026-12-15T00:00:00Z"
INIT_PARAMS = {
    "installation_id": "inst_reconciler_test_0001",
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
            if any(
                item.strip() and not item.lstrip().startswith("--")
                for item in pending.splitlines()
            ):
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


class WP02LegacyTaskStoreReconcilerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        create_legacy_source(self.db)
        self._seed_source()
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()

    def _seed_source(self) -> None:
        payloads = [
            ("legacy-task-0001", '{"task_id":"legacy-task-0001","prompt":"one"}'),
            ("legacy-task-0002", '{"task_id":"legacy-task-0002","prompt":"two"}'),
        ]
        for task_id, payload in payloads:
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            self.db.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
                (task_id, payload, digest, "received", TS, TS),
            )
        self.db.execute(
            "INSERT INTO task_conflicts VALUES(?,?,?,?)",
            ("conflict-0001", "legacy-task-0001", "b" * 64, TS),
        )
        result_json = '{"outcome":"completed","summary":"old result"}'
        self.db.execute(
            "INSERT INTO task_results VALUES(?,?,?,?,?)",
            (
                "legacy-task-0001",
                "legacy-result-0001",
                result_json,
                hashlib.sha256(result_json.encode("utf-8")).hexdigest(),
                TS,
            ),
        )

    def _apply_v1(self) -> None:
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V1, INIT_PARAMS)
        self.db.commit()

    def _apply_v2_and_reconcile(self):
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        return reconcile_legacy_taskstore_import(self.db)

    def test_valid_import_reconciles_rows_keys_digests_and_normalized_times(self) -> None:
        self._apply_v1()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        summary = reconcile_legacy_taskstore_import(self.db)
        self.db.commit()
        self.assertEqual((summary.task_count, summary.conflict_count, summary.legacy_result_snapshot_count), (2, 1, 1))
        self.assertEqual(
            self.db.execute(
                "SELECT created_at_utc,updated_at_utc FROM tasks WHERE task_id='legacy-task-0001'"
            ).fetchone(),
            ("2026-12-15T00:00:00.000Z", "2026-12-15T00:00:00.000Z"),
        )
        self.assertEqual(
            self.db.execute(
                "SELECT created_at_utc FROM task_revisions WHERE task_id='legacy-task-0001'"
            ).fetchone()[0],
            "2026-12-15T00:00:00.000Z",
        )
        self.assertEqual(
            self.db.execute(
                "SELECT detected_at_utc FROM task_conflicts WHERE legacy_conflict_key='conflict-0001'"
            ).fetchone()[0],
            "2026-12-15T00:00:00.000Z",
        )
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)

    def test_payload_digest_is_recomputed_not_trusted_from_source_column(self) -> None:
        self._apply_v1()
        self.db.execute(
            "UPDATE legacy_tasks SET payload_sha256=? WHERE task_id=?",
            ("f" * 64, "legacy-task-0001"),
        )
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        with self.assertRaisesRegex(WP02LegacyReconciliationError, "payload digest"):
            reconcile_legacy_taskstore_import(self.db)
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)

    def test_noncanonical_legacy_timestamp_fails_closed_and_rolls_back(self) -> None:
        self._apply_v1()
        self.db.execute(
            "UPDATE legacy_tasks SET created_at='2026-12-15T00:00:00+00:00' "
            "WHERE task_id='legacy-task-0001'"
        )
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        with self.assertRaisesRegex(WP02LegacyReconciliationError, "UTC seconds or fixed"):
            reconcile_legacy_taskstore_import(self.db)
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)

    def test_target_revision_extra_row_fails_primary_key_reconciliation(self) -> None:
        self._apply_v1()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        self.db.execute(
            "INSERT INTO task_revisions VALUES(?,?,?,?,?,?,?)",
            (
                "legacy-task-0001", 2, "c" * 64, '{"revision":2}',
                "legacy-taskstore-v0", "legacy_migration", "2026-12-15T00:00:00.000Z",
            ),
        )
        with self.assertRaisesRegex(WP02LegacyReconciliationError, "task_revisions primary-key set mismatch"):
            reconcile_legacy_taskstore_import(self.db)
        self.db.rollback()

    def test_extra_legacy_conflict_target_fails_primary_key_reconciliation(self) -> None:
        self._apply_v1()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        self.db.execute(
            "INSERT INTO task_conflicts VALUES(?,?,?,?,?,?,?,?)",
            (
                "legacy-conflict:extra", "legacy-task-0001", None, "extra",
                "a" * 64, "b" * 64, "2026-12-15T00:00:00.000Z",
                "legacy_task_conflict_imported",
            ),
        )
        with self.assertRaisesRegex(WP02LegacyReconciliationError, "task_conflicts primary-key set mismatch"):
            reconcile_legacy_taskstore_import(self.db)
        self.db.rollback()

    def test_legacy_result_digest_is_recomputed_and_never_promoted(self) -> None:
        self._apply_v1()
        self.db.execute(
            "UPDATE legacy_task_results SET result_json='{}' WHERE result_id='legacy-result-0001'"
        )
        self.db.commit()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        with self.assertRaisesRegex(WP02LegacyReconciliationError, "result snapshot.*digest"):
            reconcile_legacy_taskstore_import(self.db)
        self.db.rollback()
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)

    def test_empty_legacy_source_has_no_synthetic_import_rows(self) -> None:
        self.db.execute("DELETE FROM task_results")
        self.db.execute("DELETE FROM task_conflicts")
        self.db.execute("DELETE FROM tasks")
        self.db.commit()
        self._apply_v1()
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V2)
        summary = reconcile_legacy_taskstore_import(self.db)
        self.db.commit()
        self.assertEqual((summary.task_count, summary.conflict_count, summary.legacy_result_snapshot_count), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
