import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkError,
    SQLiteUnitOfWorkFactory,
)


class SQLiteUnitOfWorkTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.path = self.root / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.path)

    def _read(self, sql, parameters=()):
        connection = SQLiteConnectionFactory().open_read_only(self.path)
        try:
            return connection.execute(sql, parameters).fetchone()
        finally:
            connection.close()

    def test_write_uow_uses_immediate_transaction_and_explicit_commit(self):
        with SQLiteUnitOfWorkFactory(self.path)() as uow:
            self.assertTrue(uow._db.in_transaction)
            self.assertEqual(uow._db.execute("PRAGMA query_only").fetchone()[0], 0)
            uow._db.execute(
                "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                "VALUES ('test_commit', 'yes', '2026-01-01T00:00:00Z')"
            )
            uow.commit()
        self.assertEqual(
            self._read("SELECT value FROM installation_metadata WHERE key='test_commit'")[0],
            "yes",
        )

    def test_write_uow_rolls_back_when_not_explicitly_committed(self):
        with SQLiteUnitOfWorkFactory(self.path)() as uow:
            uow._db.execute(
                "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                "VALUES ('test_rollback', 'no', '2026-01-01T00:00:00Z')"
            )
        self.assertIsNone(
            self._read("SELECT 1 FROM installation_metadata WHERE key='test_rollback'")
        )

    def test_write_uow_rolls_back_on_exception(self):
        with self.assertRaises(RuntimeError):
            with SQLiteUnitOfWorkFactory(self.path)() as uow:
                uow._db.execute(
                    "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                    "VALUES ('test_exception', 'no', '2026-01-01T00:00:00Z')"
                )
                raise RuntimeError("injected")
        self.assertIsNone(
            self._read("SELECT 1 FROM installation_metadata WHERE key='test_exception'")
        )

    def test_read_only_uow_is_query_only_and_has_no_commit_api(self):
        with SQLiteReadOnlyUnitOfWorkFactory(self.path)() as uow:
            self.assertTrue(uow._db.in_transaction)
            self.assertEqual(uow._db.execute("PRAGMA query_only").fetchone()[0], 1)
            self.assertFalse(hasattr(uow, "commit"))
            with self.assertRaises(sqlite3.OperationalError):
                uow._db.execute(
                    "INSERT INTO installation_metadata(key, value, updated_at_utc) "
                    "VALUES ('forbidden', 'no', '2026-01-01T00:00:00Z')"
                )

    def test_write_uow_rejects_second_commit(self):
        with SQLiteUnitOfWorkFactory(self.path)() as uow:
            uow.commit()
            with self.assertRaises(SQLiteUnitOfWorkError):
                uow.commit()

    def test_write_uow_rejects_reentry(self):
        uow = SQLiteUnitOfWorkFactory(self.path)()
        with uow:
            pass
        with self.assertRaises(SQLiteUnitOfWorkError):
            with uow:
                pass

    def test_factories_do_not_create_missing_database(self):
        missing = self.root / "missing.db"
        with self.assertRaises(Exception):
            SQLiteUnitOfWorkFactory(missing)()
        with self.assertRaises(Exception):
            SQLiteReadOnlyUnitOfWorkFactory(missing)()
        self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()
