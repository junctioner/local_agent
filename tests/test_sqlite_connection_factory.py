import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from host.clea_host.infrastructure.sqlite.connection_factory import (
    MINIMUM_SQLITE_VERSION,
    SQLiteConnectionError,
    SQLiteConnectionFactory,
)


class SQLiteConnectionFactoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.factory = SQLiteConnectionFactory()

    def tearDown(self):
        self.temp.cleanup()

    def test_create_new_sets_required_pragmas_and_wal(self):
        path = self.root / "fresh.sqlite3"
        connection = self.factory.create_new_for_initialization(path)
        try:
            self.assertTrue(path.is_file())
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertEqual(connection.execute("PRAGMA trusted_schema").fetchone()[0], 0)
            self.assertEqual(connection.execute("PRAGMA recursive_triggers").fetchone()[0], 1)
            self.assertEqual(connection.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
            self.assertEqual(connection.execute("PRAGMA synchronous").fetchone()[0], 2)
            self.assertEqual(connection.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            self.assertIsInstance(connection.execute("SELECT 1").fetchone(), sqlite3.Row)
        finally:
            connection.close()

    def test_existing_open_does_not_create_missing_database(self):
        missing = self.root / "missing.sqlite3"
        with self.assertRaises(SQLiteConnectionError):
            self.factory.open_read_write_existing(missing)
        self.assertFalse(missing.exists())

    def test_existing_rw_and_readonly_modes(self):
        path = self.root / "db.sqlite3"
        created = self.factory.create_new_for_initialization(path)
        created.execute("CREATE TABLE sample (value TEXT) STRICT")
        created.execute("INSERT INTO sample VALUES ('ok')")
        created.close()

        writable = self.factory.open_read_write_existing(path)
        try:
            self.assertEqual(writable.execute("SELECT value FROM sample").fetchone()[0], "ok")
        finally:
            writable.close()

        readonly = self.factory.open_read_only(path)
        try:
            self.assertEqual(readonly.execute("PRAGMA query_only").fetchone()[0], 1)
            self.assertEqual(readonly.execute("SELECT value FROM sample").fetchone()[0], "ok")
            with self.assertRaises(sqlite3.OperationalError):
                readonly.execute("INSERT INTO sample VALUES ('no')")
        finally:
            readonly.close()

    def test_create_new_refuses_to_overwrite_existing_database(self):
        path = self.root / "existing.sqlite3"
        path.touch()
        with self.assertRaisesRegex(SQLiteConnectionError, "already exists"):
            self.factory.create_new_for_initialization(path)

    def test_rejects_symbolic_link_database_path(self):
        target = self.root / "target.sqlite3"
        connection = self.factory.create_new_for_initialization(target)
        connection.close()
        link = self.root / "link.sqlite3"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symbolic links are unavailable in this environment")
        with self.assertRaisesRegex(SQLiteConnectionError, "symbolic link"):
            self.factory.open_read_only(link)

    def test_rejects_non_wal_existing_database(self):
        path = self.root / "delete-journal.sqlite3"
        connection = sqlite3.connect(path)
        connection.close()
        with self.assertRaisesRegex(SQLiteConnectionError, "journal_mode must be WAL"):
            self.factory.open_read_write_existing(path)

    def test_rejects_unsupported_sqlite_runtime(self):
        with patch("host.clea_host.infrastructure.sqlite.connection_factory.sqlite3.sqlite_version_info", (3, 36, 0)):
            with self.assertRaisesRegex(SQLiteConnectionError, "3.37.0"):
                self.factory.create_new_for_initialization(self.root / "too-old.sqlite3")

    def test_rejects_missing_parent_directory(self):
        with self.assertRaises(SQLiteConnectionError):
            self.factory.create_new_for_initialization(self.root / "absent" / "db.sqlite3")


if __name__ == "__main__":
    unittest.main()
