import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.sqlite import (
    SQLiteBootstrapError,
    SQLiteFreshInstallBootstrap,
)


class SQLiteFreshInstallBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.bootstrap = SQLiteFreshInstallBootstrap()

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_complete_current_schema_and_initial_metadata(self):
        path = self.root / "fresh.sqlite3"
        metadata = self.bootstrap.initialize(path)
        connection = sqlite3.connect(path)
        try:
            tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            expected = {
                "installation_metadata", "tasks", "task_revisions", "task_conflicts",
                "authorization_requests", "risk_notice_snapshots", "confirmation_views",
                "capability_tokens", "execution_attempts", "idempotency_keys",
                "audit_transactions", "audit_events", "task_state_projection",
                "authorization_state_projection", "attempt_state_projection",
                "result_state_projection", "evidence_state_projection", "results",
                "evidence", "recovery_sessions", "recovery_observations",
            }
            self.assertEqual(tables, expected)
            self.assertNotIn("schema_migrations", tables)
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 0)
            stored = dict(connection.execute(
                "SELECT key, value FROM installation_metadata"
            ).fetchall())
            self.assertEqual(stored, metadata)
            self.assertEqual(stored["last_event_sequence"], "0")
            self.assertEqual(
                stored["last_event_hash"],
                "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(connection.execute("PRAGMA quick_check").fetchone()[0], "ok")
        finally:
            connection.close()

    def test_all_tables_are_strict(self):
        path = self.root / "strict.sqlite3"
        self.bootstrap.initialize(path)
        connection = sqlite3.connect(path)
        try:
            rows = connection.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            self.assertEqual(len(rows), 21)
            self.assertTrue(all("STRICT" in sql.upper() for _, sql in rows))
        finally:
            connection.close()

    def test_refuses_existing_database_without_modifying_it(self):
        path = self.root / "existing.sqlite3"
        connection = sqlite3.connect(path)
        connection.execute("CREATE TABLE sentinel(value TEXT)")
        connection.commit()
        connection.close()
        with self.assertRaisesRegex(SQLiteBootstrapError, "already exists"):
            self.bootstrap.initialize(path)
        connection = sqlite3.connect(path)
        try:
            self.assertIsNotNone(connection.execute(
                "SELECT name FROM sqlite_master WHERE name='sentinel'"
            ).fetchone())
        finally:
            connection.close()

    def test_refuses_missing_parent_directory_without_creating_it(self):
        path = self.root / "absent" / "fresh.sqlite3"
        with self.assertRaises(Exception):
            self.bootstrap.initialize(path)
        self.assertFalse(path.parent.exists())

    def test_schema_failure_rolls_back_and_removes_new_database_and_sidecars(self):
        path = self.root / "failed.sqlite3"
        bootstrap = SQLiteFreshInstallBootstrap(schema_sql="CREATE TABLE partial(id INTEGER); INVALID SQL;")
        with self.assertRaises(SQLiteBootstrapError):
            bootstrap.initialize(path)
        self.assertFalse(path.exists())
        self.assertFalse(Path(str(path) + "-wal").exists())
        self.assertFalse(Path(str(path) + "-shm").exists())


if __name__ == "__main__":
    unittest.main()
