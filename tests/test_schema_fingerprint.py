import hashlib
import sqlite3
import unittest
from pathlib import Path

from host.clea_host.infrastructure.schema_fingerprint import (
    ALGORITHM,
    canonical_schema_bytes,
    fingerprint_connection,
    fingerprint_objects,
    is_fingerprint,
)

ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"

EMPTY_VECTOR = "fbdbe53afdc5577e635bf2d0d308265e1ea252b0d5dba5bf31d228bb052cc14d"
SINGLE_TABLE_VECTOR = "796b2543d3b39ea7dba965ab06678064a6f8d474c547a1ebbfaebfaea81e4b49"

SINGLE_TABLE = {
    "type": "table",
    "name": "t",
    "tbl_name": "t",
    "sql": "CREATE TABLE t(x TEXT) STRICT",
}


class FingerprintFixedVectorTests(unittest.TestCase):
    def test_empty_vector(self):
        self.assertEqual(fingerprint_objects([]), EMPTY_VECTOR)

    def test_single_table_vector(self):
        self.assertEqual(fingerprint_objects([SINGLE_TABLE]), SINGLE_TABLE_VECTOR)

    def test_canonical_payload_uses_the_fixed_algorithm_identifier(self):
        self.assertEqual(
            canonical_schema_bytes([]),
            b'{"algorithm":"clea-sqlite-schema-fingerprint/v1","objects":[]}',
        )
        self.assertEqual(ALGORITHM, "clea-sqlite-schema-fingerprint/v1")


class FingerprintPropertyTests(unittest.TestCase):
    def test_01_object_input_order_does_not_matter(self):
        other = dict(SINGLE_TABLE, type="index", name="ix_t", tbl_name="t",
                     sql="CREATE INDEX ix_t ON t(x)")
        self.assertEqual(
            fingerprint_objects([SINGLE_TABLE, other]),
            fingerprint_objects([other, SINGLE_TABLE]),
        )

    def test_02_crlf_and_cr_are_normalized_to_lf(self):
        left = dict(SINGLE_TABLE, sql="CREATE TABLE t (\n x TEXT\n) STRICT")
        right = dict(SINGLE_TABLE, sql="CREATE TABLE t (\r\n x TEXT\r\n) STRICT")
        third = dict(SINGLE_TABLE, sql="CREATE TABLE t (\r x TEXT\r) STRICT")
        self.assertEqual(fingerprint_objects([left]), fingerprint_objects([right]))
        self.assertEqual(fingerprint_objects([left]), fingerprint_objects([third]))

    def test_03_outer_sql_whitespace_is_ignored(self):
        padded = dict(SINGLE_TABLE, sql="  \n CREATE TABLE t(x TEXT) STRICT \r\n ")
        self.assertEqual(fingerprint_objects([SINGLE_TABLE]), fingerprint_objects([padded]))

    def test_04_effective_table_definition_change_changes_fingerprint(self):
        changed = dict(SINGLE_TABLE, sql="CREATE TABLE t(x INTEGER) STRICT")
        self.assertNotEqual(fingerprint_objects([SINGLE_TABLE]), fingerprint_objects([changed]))

    def test_05_explicit_index_addition_changes_fingerprint(self):
        index = {"type": "index", "name": "ix_t_x", "tbl_name": "t",
                 "sql": "CREATE INDEX ix_t_x ON t(x)"}
        self.assertNotEqual(fingerprint_objects([SINGLE_TABLE]),
                            fingerprint_objects([SINGLE_TABLE, index]))

    def test_06_trigger_addition_changes_fingerprint(self):
        trigger = {"type": "trigger", "name": "tr_t", "tbl_name": "t",
                   "sql": "CREATE TRIGGER tr_t AFTER INSERT ON t BEGIN SELECT 1; END"}
        self.assertNotEqual(fingerprint_objects([SINGLE_TABLE]),
                            fingerprint_objects([SINGLE_TABLE, trigger]))

    def test_07_business_rows_are_not_fingerprint_inputs(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE business_data(value TEXT)")
            before = fingerprint_connection(db)
            db.execute("INSERT INTO business_data VALUES ('one')")
            db.commit()
            self.assertEqual(before, fingerprint_connection(db))
        finally:
            db.close()

    def test_08_migration_ledger_rows_are_not_fingerprint_inputs(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, checksum TEXT)")
            before = fingerprint_connection(db)
            db.execute("INSERT INTO schema_migrations VALUES (1, 'abc')")
            db.commit()
            self.assertEqual(before, fingerprint_connection(db))
        finally:
            db.close()

    def test_09_sqlite_internal_objects_are_excluded(self):
        internal = dict(SINGLE_TABLE, type="table", name="sqlite_shadow",
                        tbl_name="sqlite_shadow",
                        sql="CREATE TABLE sqlite_shadow(x)")
        self.assertEqual(fingerprint_objects([SINGLE_TABLE]),
                         fingerprint_objects([SINGLE_TABLE, internal]))

    def test_10_null_sql_autoindex_records_are_excluded(self):
        automatic_index = {"type": "index", "name": "sqlite_autoindex_t_1",
                           "tbl_name": "t", "sql": None}
        self.assertEqual(fingerprint_objects([SINGLE_TABLE]),
                         fingerprint_objects([SINGLE_TABLE, automatic_index]))

    def test_11_pragma_runtime_changes_do_not_change_fingerprint(self):
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE TABLE t(x TEXT)")
            before = fingerprint_connection(db)
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA recursive_triggers=ON")
            db.execute("PRAGMA busy_timeout=1234")
            self.assertEqual(before, fingerprint_connection(db))
        finally:
            db.close()

    def test_12_object_name_or_type_changes_change_fingerprint(self):
        renamed = dict(SINGLE_TABLE, name="renamed")
        retyped = dict(SINGLE_TABLE, type="view")
        self.assertNotEqual(fingerprint_objects([SINGLE_TABLE]),
                            fingerprint_objects([renamed]))
        self.assertNotEqual(fingerprint_objects([SINGLE_TABLE]),
                            fingerprint_objects([retyped]))


class FingerprintRealSqliteDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sqlite_version = sqlite3.sqlite_version_info
        if cls.sqlite_version < (3, 37, 0):
            raise unittest.SkipTest(
                "SQLite 3.37.0 or later is required for STRICT table DDL; "
                f"runtime is {sqlite3.sqlite_version}"
            )
        if not DDL_PATH.is_file():
            raise RuntimeError(f"candidate DDL not found: {DDL_PATH}")
        cls.ddl = DDL_PATH.read_text(encoding="utf-8")

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")

    def tearDown(self):
        self.db.close()

    def test_db_01_empty_database_matches_empty_vector(self):
        self.assertEqual(fingerprint_connection(self.db), EMPTY_VECTOR)

    def test_db_02_fresh_ddl_changes_fingerprint_and_catalog_is_live(self):
        before = fingerprint_connection(self.db)
        self.db.executescript(self.ddl)
        after = fingerprint_connection(self.db)
        self.assertEqual(before, EMPTY_VECTOR)
        self.assertNotEqual(after, before)
        table_count = self.db.execute(
            "SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        self.assertEqual(table_count, 15)

    def test_db_03_ledger_source_schema_is_the_pre_migration_fingerprint(self):
        source_fingerprint = fingerprint_connection(self.db)
        self.db.executescript(self.ddl)
        post_ddl_fingerprint = fingerprint_connection(self.db)
        self.db.execute(
            "INSERT INTO schema_migrations "
            "(version, name, checksum_sha256, applied_at_utc, execution_ms, source_schema) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, "v0001", "a" * 64, "2026-01-01T00:00:00.000Z", 1, source_fingerprint),
        )
        self.db.commit()
        recorded = self.db.execute(
            "SELECT source_schema FROM schema_migrations WHERE version=1"
        ).fetchone()[0]
        self.assertEqual(recorded, EMPTY_VECTOR)
        self.assertNotEqual(recorded, post_ddl_fingerprint)
        self.assertEqual(fingerprint_connection(self.db), post_ddl_fingerprint)

    def test_db_04_ledger_row_insertion_does_not_change_fingerprint(self):
        self.db.executescript(self.ddl)
        before = fingerprint_connection(self.db)
        self.db.execute(
            "INSERT INTO schema_migrations "
            "(version, name, checksum_sha256, applied_at_utc, execution_ms, source_schema) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, "v0001", "b" * 64, "2026-01-01T00:00:00.000Z", 0, EMPTY_VECTOR),
        )
        self.db.commit()
        self.assertEqual(before, fingerprint_connection(self.db))

    def test_db_05_user_schema_change_changes_fingerprint(self):
        self.db.executescript(self.ddl)
        before = fingerprint_connection(self.db)
        self.db.execute("CREATE INDEX ix_fingerprint_probe ON tasks(task_id)")
        self.assertNotEqual(before, fingerprint_connection(self.db))

    def test_db_06_repeated_fingerprint_is_stable(self):
        self.db.executescript(self.ddl)
        first = fingerprint_connection(self.db)
        for _ in range(5):
            self.assertEqual(first, fingerprint_connection(self.db))
        self.assertTrue(is_fingerprint(first))


if __name__ == "__main__":
    unittest.main(verbosity=2)
