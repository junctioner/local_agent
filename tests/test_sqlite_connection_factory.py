"""Production SQLiteConnectionFactory tests using isolated temporary databases."""
from __future__ import annotations

import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from host.clea_host.infrastructure.sqlite_connection_factory import (
    ConnectionConfigurationError,
    SQLiteConnectionFactory,
    UnsupportedSQLiteVersionError,
)


class SQLiteConnectionFactoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-production-connection-")
        self.db_path = Path(self.temp_dir.name) / "clea.sqlite3"
        seed = sqlite3.connect(self.db_path, isolation_level=None)
        seed.execute("CREATE TABLE seed(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
        seed.execute("INSERT INTO seed(value) VALUES ('seed')")
        seed.close()
        self.factory = SQLiteConnectionFactory()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_cf_01_read_write_connection_enables_and_enforces_foreign_keys(self) -> None:
        connection = self.factory.open_rw(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            connection.execute("CREATE TABLE parent(id INTEGER PRIMARY KEY)")
            connection.execute(
                "CREATE TABLE child(parent_id INTEGER REFERENCES parent(id))"
            )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO child(parent_id) VALUES (999)")
        finally:
            connection.close()

    def test_cf_02_connection_pragmas_are_set_and_verified(self) -> None:
        connection = self.factory.open_rw(self.db_path)
        try:
            expected = {
                "foreign_keys": 1,
                "busy_timeout": 5000,
                "trusted_schema": 0,
                "recursive_triggers": 1,
                "synchronous": 2,
            }
            for name, wanted in expected.items():
                self.assertEqual(
                    connection.execute(f"PRAGMA {name}").fetchone()[0], wanted
                )
        finally:
            connection.close()

    def test_cf_03_wal_is_initialized_and_persists_after_reopen(self) -> None:
        connection = self.factory.open_rw(self.db_path, enable_wal=True)
        try:
            self.assertEqual(
                str(connection.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "wal",
            )
        finally:
            connection.close()

        reopened = self.factory.open_rw(self.db_path)
        try:
            self.assertEqual(
                str(reopened.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "wal",
            )
        finally:
            reopened.close()

    def test_cf_04_synchronous_full_is_reapplied_to_each_new_connection(self) -> None:
        first = self.factory.open_rw(self.db_path)
        first.close()
        second = self.factory.open_rw(self.db_path)
        try:
            self.assertEqual(second.execute("PRAGMA synchronous").fetchone()[0], 2)
        finally:
            second.close()

    def test_cf_05_read_only_connection_reads_and_rejects_writes(self) -> None:
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(
                connection.execute("SELECT value FROM seed").fetchone()[0], "seed"
            )
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            with self.assertRaises(sqlite3.OperationalError):
                connection.execute("INSERT INTO seed(value) VALUES ('forbidden')")
        finally:
            connection.close()

    def test_cf_06_read_only_open_does_not_create_missing_database(self) -> None:
        missing = Path(self.temp_dir.name) / "missing.sqlite3"
        with self.assertRaises(ConnectionConfigurationError):
            self.factory.open_ro(missing)
        self.assertFalse(missing.exists())

    def test_cf_07_configuration_failure_closes_connection(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("BEGIN")
        with self.assertRaises(ConnectionConfigurationError):
            self.factory._configure_and_verify(connection, enable_wal=False)
        with self.assertRaises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")

    def test_cf_08_unsupported_sqlite_version_fails_before_open(self) -> None:
        factory = SQLiteConnectionFactory()
        with patch(
            "host.clea_host.infrastructure.sqlite_connection_factory.sqlite3.sqlite_version_info",
            (3, 36, 0),
        ), patch(
            "host.clea_host.infrastructure.sqlite_connection_factory.sqlite3.connect"
        ) as connect:
            with self.assertRaises(UnsupportedSQLiteVersionError):
                factory.open_rw(self.db_path)
            connect.assert_not_called()

    def test_cf_09_read_write_connection_does_not_change_journal_mode_unless_requested(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.close()

        configured = self.factory.open_rw(self.db_path, enable_wal=False)
        try:
            self.assertEqual(
                str(configured.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "delete",
            )
        finally:
            configured.close()

    def test_cf_12_busy_timeout_waits_for_writer_then_acquires_lock(self) -> None:
        lock_acquired = threading.Event()
        release_lock = threading.Event()
        worker_errors: list[BaseException] = []

        def hold_writer_lock() -> None:
            connection = self.factory.open_rw(self.db_path)
            try:
                connection.execute("BEGIN IMMEDIATE")
                lock_acquired.set()
                if not release_lock.wait(timeout=3):
                    raise TimeoutError("test did not release writer lock")
                connection.execute("COMMIT")
            except BaseException as exc:
                worker_errors.append(exc)
            finally:
                connection.close()

        worker = threading.Thread(target=hold_writer_lock, daemon=True)
        worker.start()
        self.assertTrue(lock_acquired.wait(timeout=2), "writer thread did not acquire lock")

        waiting = self.factory.open_rw(self.db_path)
        try:
            releaser = threading.Timer(0.15, release_lock.set)
            releaser.start()
            started = time.monotonic()
            waiting.execute("BEGIN IMMEDIATE")
            elapsed = time.monotonic() - started
            waiting.execute("ROLLBACK")
            releaser.join(timeout=2)
        finally:
            release_lock.set()
            waiting.close()
            worker.join(timeout=2)

        self.assertFalse(worker.is_alive(), "writer thread did not terminate")
        self.assertEqual(worker_errors, [])
        self.assertGreaterEqual(elapsed, 0.05, "writer lock was not actually waited on")

    def test_cf_11_uncommitted_wal_transaction_is_rolled_back_after_abrupt_process_exit(self) -> None:
        initialized = self.factory.open_rw(self.db_path, enable_wal=True)
        try:
            self.assertEqual(
                str(initialized.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "wal",
            )
            self.assertEqual(initialized.execute("PRAGMA synchronous").fetchone()[0], 2)
        finally:
            initialized.close()

        child = """
import os
import sys
sys.path.insert(0, sys.argv[2])
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
factory = SQLiteConnectionFactory()
connection = factory.open_rw(sys.argv[1])
connection.execute("BEGIN IMMEDIATE")
connection.execute("INSERT INTO seed(value) VALUES ('must-rollback')")
os._exit(0)
"""
        project_root = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [sys.executable, "-c", child, str(self.db_path), str(project_root)],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

        reopened = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(
                reopened.execute(
                    "SELECT count(*) FROM seed WHERE value='must-rollback'"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(reopened.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(reopened.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            reopened.close()

    def test_cf_10_committed_wal_transaction_survives_abrupt_process_exit(self) -> None:
        initialized = self.factory.open_rw(self.db_path, enable_wal=True)
        try:
            self.assertEqual(
                str(initialized.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "wal",
            )
            self.assertEqual(initialized.execute("PRAGMA synchronous").fetchone()[0], 2)
        finally:
            initialized.close()

        child = """
import os
import sys
sys.path.insert(0, sys.argv[2])
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
factory = SQLiteConnectionFactory()
connection = factory.open_rw(sys.argv[1])
connection.execute("BEGIN IMMEDIATE")
connection.execute("INSERT INTO seed(value) VALUES ('crash-durable')")
connection.execute("COMMIT")
os._exit(0)
"""
        project_root = Path(__file__).resolve().parents[1]
        completed = subprocess.run(
            [sys.executable, "-c", child, str(self.db_path), str(project_root)],
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

        reopened = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(
                reopened.execute(
                    "SELECT count(*) FROM seed WHERE value='crash-durable'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(reopened.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(reopened.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            reopened.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
