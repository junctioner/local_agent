"""Isolated SQLite connection-configuration tests.

This module deliberately contains a test-only connection configurator. It is
not the production ConnectionFactory and must never open a user database.
"""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote


BUSY_TIMEOUT_MS = 5000


class ConnectionConfigurationError(RuntimeError):
    pass


def _pragma_scalar(connection: sqlite3.Connection, name: str) -> int | str:
    row = connection.execute(f"PRAGMA {name}").fetchone()
    if row is None:
        raise ConnectionConfigurationError(f"PRAGMA {name} returned no row")
    return row[0]


def configure_test_connection(
    connection: sqlite3.Connection,
    *,
    read_only: bool = False,
    configure_wal: bool = False,
) -> sqlite3.Connection:
    """Apply and verify the agreed connection policy; close on any failure."""
    try:
        if connection.in_transaction:
            raise ConnectionConfigurationError(
                "connection configuration must happen before any transaction"
            )

        # journal_mode is a database-level setting and may only be changed by
        # a writable connection. It is intentionally not touched for read-only.
        if configure_wal:
            if read_only:
                raise ConnectionConfigurationError(
                    "read-only connection cannot initialize WAL mode"
                )
            mode = str(connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower()
            if mode != "wal":
                raise ConnectionConfigurationError(
                    f"journal_mode verification failed: expected wal, got {mode}"
                )

        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        connection.execute("PRAGMA trusted_schema=OFF")
        connection.execute("PRAGMA recursive_triggers=ON")
        connection.execute("PRAGMA synchronous=FULL")

        expected = {
            "foreign_keys": 1,
            "busy_timeout": BUSY_TIMEOUT_MS,
            "trusted_schema": 0,
            "recursive_triggers": 1,
            "synchronous": 2,  # SQLite numeric value for FULL
        }
        for name, wanted in expected.items():
            actual = _pragma_scalar(connection, name)
            if actual != wanted:
                raise ConnectionConfigurationError(
                    f"PRAGMA {name} mismatch: expected {wanted}, got {actual}"
                )
        if configure_wal and str(_pragma_scalar(connection, "journal_mode")).lower() != "wal":
            raise ConnectionConfigurationError("journal_mode did not remain WAL")
        return connection
    except Exception as exc:
        try:
            connection.close()
        finally:
            if isinstance(exc, ConnectionConfigurationError):
                raise
            raise ConnectionConfigurationError(
                f"connection configuration failed closed: {exc}"
            ) from exc


class TestOnlyConnectionFactory:
    """Creates isolated temporary-file connections for this test module."""

    @staticmethod
    def open_rw(path: Path, *, wal: bool = True) -> sqlite3.Connection:
        conn = sqlite3.connect(str(path), timeout=BUSY_TIMEOUT_MS / 1000, isolation_level=None)
        return configure_test_connection(conn, configure_wal=wal)

    @staticmethod
    def open_ro(path: Path) -> sqlite3.Connection:
        uri = f"file:{quote(str(path.resolve()).replace(chr(92), '/'), safe='/:')}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_MS / 1000, isolation_level=None)
        return configure_test_connection(conn, read_only=True)


class ConnectionPragmaTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-connection-pragmas-")
        self.db_path = Path(self.temp_dir.name) / "isolated.sqlite3"
        conn = sqlite3.connect(str(self.db_path), isolation_level=None)
        conn.execute("CREATE TABLE seed(id INTEGER PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO seed(value) VALUES ('seed')")
        conn.close()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_cp_01_foreign_keys_are_enabled_and_enforced(self) -> None:
        conn = TestOnlyConnectionFactory.open_rw(self.db_path)
        try:
            conn.execute("CREATE TABLE parent(id INTEGER PRIMARY KEY)")
            conn.execute(
                "CREATE TABLE child(parent_id INTEGER REFERENCES parent(id))"
            )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO child(parent_id) VALUES (999)")
            self.assertEqual(_pragma_scalar(conn, "foreign_keys"), 1)
        finally:
            conn.close()

    def test_cp_02_busy_timeout_is_set_and_verified(self) -> None:
        conn = TestOnlyConnectionFactory.open_rw(self.db_path)
        try:
            self.assertEqual(_pragma_scalar(conn, "busy_timeout"), BUSY_TIMEOUT_MS)
        finally:
            conn.close()

    def test_cp_03_wal_mode_is_database_persistent(self) -> None:
        conn = TestOnlyConnectionFactory.open_rw(self.db_path, wal=True)
        self.assertEqual(str(_pragma_scalar(conn, "journal_mode")).lower(), "wal")
        conn.close()

        reopened = sqlite3.connect(str(self.db_path), isolation_level=None)
        try:
            self.assertEqual(str(_pragma_scalar(reopened, "journal_mode")).lower(), "wal")
        finally:
            reopened.close()

    def test_cp_04_synchronous_full_is_connection_scoped_and_reapplied(self) -> None:
        first = TestOnlyConnectionFactory.open_rw(self.db_path)
        try:
            self.assertEqual(_pragma_scalar(first, "synchronous"), 2)
        finally:
            first.close()

        second = sqlite3.connect(str(self.db_path), isolation_level=None)
        try:
            # A raw new connection defaults independently; the factory must
            # reapply FULL rather than assuming it persisted with the database.
            configure_test_connection(second, configure_wal=False)
            self.assertEqual(_pragma_scalar(second, "synchronous"), 2)
        finally:
            second.close()

    def test_cp_05_trusted_schema_is_off_and_recursive_triggers_are_on(self) -> None:
        conn = TestOnlyConnectionFactory.open_rw(self.db_path)
        try:
            self.assertEqual(_pragma_scalar(conn, "trusted_schema"), 0)
            self.assertEqual(_pragma_scalar(conn, "recursive_triggers"), 1)
            conn.execute("CREATE TABLE recursion_probe(value INTEGER NOT NULL)")
            conn.execute(
                """CREATE TRIGGER recursion_probe_update
                   AFTER UPDATE ON recursion_probe
                   WHEN NEW.value < 3
                   BEGIN
                     UPDATE recursion_probe SET value = NEW.value + 1;
                   END"""
            )
            conn.execute("INSERT INTO recursion_probe(value) VALUES (0)")
            conn.execute("UPDATE recursion_probe SET value = 1")
            self.assertEqual(
                conn.execute("SELECT value FROM recursion_probe").fetchone()[0], 3
            )
        finally:
            conn.close()

    def test_cp_06_read_only_connection_allows_reads_and_rejects_writes(self) -> None:
        conn = TestOnlyConnectionFactory.open_ro(self.db_path)
        try:
            self.assertEqual(
                conn.execute("SELECT value FROM seed").fetchone()[0], "seed"
            )
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute("INSERT INTO seed(value) VALUES ('forbidden')")
        finally:
            conn.close()

    def test_cp_07_configuration_is_rejected_inside_transaction(self) -> None:
        conn = sqlite3.connect(str(self.db_path), isolation_level=None)
        conn.execute("BEGIN")
        with self.assertRaises(ConnectionConfigurationError):
            configure_test_connection(conn)
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

    def test_cp_08_foreign_key_setting_cannot_be_changed_inside_transaction(self) -> None:
        conn = TestOnlyConnectionFactory.open_rw(self.db_path)
        try:
            conn.execute("BEGIN")
            conn.execute("PRAGMA foreign_keys=OFF")
            self.assertEqual(_pragma_scalar(conn, "foreign_keys"), 1)
            conn.rollback()
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
