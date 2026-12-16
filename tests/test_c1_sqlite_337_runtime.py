from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_ordinal1_runner import (
    _require_exact_sqlite_runtime,
)


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "requires the dedicated SQLite 3.37.0 acceptance runtime",
)
class SQLite337RuntimeTests(unittest.TestCase):
    def test_python_binding_and_sql_runtime_are_exactly_3370(self):
        self.assertEqual(sqlite3.sqlite_version_info, (3, 37, 0))
        runtime = _require_exact_sqlite_runtime()
        self.assertEqual(runtime["sqlite_version"], "3.37.0")
        self.assertTrue(runtime["sqlite_source_id"])
        self.assertIsInstance(runtime["compile_options"], list)

    def test_query_only_can_be_enabled_before_commit(self):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("CREATE TABLE sample(value INTEGER)")
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("INSERT INTO sample(value) VALUES (7)")
            connection.execute("PRAGMA query_only=ON")
            self.assertEqual(
                connection.execute("SELECT value FROM sample").fetchall(),
                [(7,)],
            )
            connection.commit()
            self.assertEqual(
                connection.execute("SELECT value FROM sample").fetchall(),
                [(7,)],
            )
        finally:
            connection.close()

    def test_read_only_uri_and_query_only_are_compatible(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "readonly.sqlite"
            writer = sqlite3.connect(path)
            try:
                writer.execute("CREATE TABLE sample(value INTEGER)")
                writer.execute("INSERT INTO sample(value) VALUES (11)")
                writer.commit()
            finally:
                writer.close()

            reader = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
            try:
                reader.execute("PRAGMA query_only=ON")
                self.assertEqual(
                    reader.execute("SELECT value FROM sample").fetchall(),
                    [(11,)],
                )
                with self.assertRaises(sqlite3.OperationalError):
                    reader.execute("INSERT INTO sample(value) VALUES (12)")
            finally:
                reader.close()


if __name__ == "__main__":
    unittest.main()
