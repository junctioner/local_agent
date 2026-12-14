"""Isolated SQLite transaction tests for the CLEA migration contract.

This is a test-only harness, not the production MigrationRunner.
"""
from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from typing import Callable

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection


MIN_SQLITE = (3, 37, 0)
NOW = "2026-12-15T00:00:00.000Z"
LEDGER_DDL = """
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    name TEXT NOT NULL UNIQUE,
    checksum_sha256 TEXT NOT NULL CHECK (
        length(checksum_sha256) = 64 AND checksum_sha256 NOT GLOB '*[^0-9a-f]*'
    ),
    applied_at_utc TEXT NOT NULL,
    execution_ms INTEGER NOT NULL CHECK (execution_ms >= 0),
    source_schema TEXT NOT NULL CHECK (
        length(source_schema) = 64 AND source_schema NOT GLOB '*[^0-9a-f]*'
    )
) STRICT
"""
V1_STATEMENTS = (
    "CREATE TABLE sample_v1 (id INTEGER PRIMARY KEY, value TEXT NOT NULL) STRICT",
    "CREATE INDEX ix_sample_v1_value ON sample_v1(value)",
)
V2_STATEMENTS = (
    "CREATE TABLE sample_v2 (id INTEGER PRIMARY KEY, note TEXT NOT NULL) STRICT",
)
V3_STATEMENTS = (
    "CREATE TABLE sample_v3 (id INTEGER PRIMARY KEY) STRICT",
)


class InjectedFailure(RuntimeError):
    pass


class TestOnlyMigrationHarness:
    """Small explicit-transaction executor used only by this test module."""

    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    @staticmethod
    def checksum(statements: tuple[str, ...]) -> str:
        payload = "\n".join(statement.strip() for statement in statements).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def snapshot(self) -> tuple[str, int, tuple[tuple, ...]]:
        ledger = tuple(self.connection.execute(
            "SELECT version, name, checksum_sha256, applied_at_utc, "
            "execution_ms, source_schema FROM schema_migrations ORDER BY version"
        ).fetchall())
        return (
            fingerprint_connection(self.connection),
            self.connection.execute("PRAGMA user_version").fetchone()[0],
            ledger,
        )

    def apply(
        self,
        *,
        version: int,
        name: str,
        statements: tuple[str, ...],
        expected_source: str | None = None,
        expected_checksum: str | None = None,
        before_commit: Callable[[sqlite3.Connection], None] | None = None,
        after_statement: Callable[[int, sqlite3.Connection], None] | None = None,
    ) -> str:
        db = self.connection
        if sqlite3.sqlite_version_info < MIN_SQLITE:
            raise RuntimeError(f"SQLite >= 3.37.0 required; found {sqlite3.sqlite_version}")
        if db.in_transaction:
            raise RuntimeError("test harness requires a connection outside a transaction")
        if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("foreign_keys must be enabled and verified before transaction")

        current_version = db.execute("PRAGMA user_version").fetchone()[0]
        latest = db.execute(
            "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
        ).fetchone()[0]
        if current_version != latest or version != latest + 1:
            raise ValueError("migration version is not the next contiguous version")

        actual_checksum = self.checksum(statements)
        if expected_checksum is not None and actual_checksum != expected_checksum:
            raise ValueError("migration checksum mismatch")

        source = fingerprint_connection(db)
        if expected_source is not None and source != expected_source:
            raise ValueError("source schema fingerprint mismatch")

        db.execute("BEGIN IMMEDIATE")
        try:
            for index, statement in enumerate(statements):
                db.execute(statement)
                if after_statement is not None:
                    after_statement(index, db)

            db.execute(
                "INSERT INTO schema_migrations "
                "(version, name, checksum_sha256, applied_at_utc, execution_ms, source_schema) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (version, name, actual_checksum, NOW, 0, source),
            )
            db.execute(f"PRAGMA user_version = {version}")

            if before_commit is not None:
                before_commit(db)

            if db.execute("PRAGMA user_version").fetchone()[0] != version:
                raise AssertionError("user_version did not advance")
            if db.execute(
                "SELECT COUNT(*) FROM schema_migrations WHERE version=?", (version,)
            ).fetchone()[0] != 1:
                raise AssertionError("expected exactly one ledger row")
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise AssertionError("integrity_check failed")
            if db.execute("PRAGMA foreign_key_check").fetchall():
                raise AssertionError("foreign_key_check failed")

            db.commit()
            return source
        except BaseException:
            if db.in_transaction:
                db.rollback()
            raise


class MigrationAtomicityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sqlite3.sqlite_version_info < MIN_SQLITE:
            raise unittest.SkipTest(
                f"SQLite >= 3.37.0 required; found {sqlite3.sqlite_version}"
            )

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-migration-atomicity-")
        self.db_path = Path(self.temp_dir.name) / "isolated.sqlite"
        self.db = sqlite3.connect(
            self.db_path, timeout=0, isolation_level=None
        )
        self.db.execute("PRAGMA foreign_keys=ON")
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.db.execute(LEDGER_DDL)
        self.harness = TestOnlyMigrationHarness(self.db)

    def tearDown(self):
        if self.db is not None:
            self.db.close()
        self.temp_dir.cleanup()

    def apply_v1(self):
        return self.harness.apply(
            version=1, name="v0001-test", statements=V1_STATEMENTS
        )

    def assert_unchanged(self, before):
        self.assertEqual(self.harness.snapshot(), before)

    def test_ma_01_success_commits_schema_ledger_and_user_version(self):
        source = self.apply_v1()
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 1)
        row = self.db.execute(
            "SELECT version, checksum_sha256, source_schema FROM schema_migrations"
        ).fetchone()
        self.assertEqual(row, (1, self.harness.checksum(V1_STATEMENTS), source))
        self.assertIsNotNone(self.db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='sample_v1'"
        ).fetchone())

    def test_ma_02_ddl_midway_failure_rolls_back_everything(self):
        before = self.harness.snapshot()

        def fail_after_first(index, _db):
            if index == 0:
                raise InjectedFailure("injected after first DDL")

        with self.assertRaises(InjectedFailure):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                after_statement=fail_after_first,
            )
        self.assert_unchanged(before)

    def test_ma_03_ledger_insert_failure_rolls_back_ddl(self):
        before = self.harness.snapshot()
        self.db.execute(
            "INSERT INTO schema_migrations VALUES (1, 'occupied', ?, ?, 0, ?)",
            ("a" * 64, NOW, fingerprint_connection(self.db)),
        )
        before = self.harness.snapshot()

        with self.assertRaises(sqlite3.IntegrityError):
            self.harness.apply(
                version=1, name="occupied", statements=V1_STATEMENTS
            )
        self.assert_unchanged(before)

    def test_ma_04_failure_after_user_version_rolls_back_version_and_schema(self):
        before = self.harness.snapshot()

        def fail(_db):
            raise InjectedFailure("injected after user_version assignment")

        with self.assertRaises(InjectedFailure):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                before_commit=fail,
            )
        self.assert_unchanged(before)

    def test_ma_05_precommit_invariant_failure_rolls_back(self):
        before = self.harness.snapshot()

        def fail_on_invariant(_db):
            raise sqlite3.IntegrityError("injected invariant failure")

        with self.assertRaises(sqlite3.IntegrityError):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                before_commit=fail_on_invariant,
            )
        self.assert_unchanged(before)

    def test_ma_06_contiguous_v2_uses_pre_migration_fingerprint(self):
        self.apply_v1()
        pre_v2 = fingerprint_connection(self.db)
        recorded_source = self.harness.apply(
            version=2, name="v0002-test", statements=V2_STATEMENTS,
            expected_source=pre_v2,
        )
        self.assertEqual(recorded_source, pre_v2)
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 2)
        self.assertEqual(
            self.db.execute(
                "SELECT source_schema FROM schema_migrations WHERE version=2"
            ).fetchone()[0],
            pre_v2,
        )

    def test_ma_07_version_jump_is_rejected_without_mutation(self):
        before = self.harness.snapshot()
        with self.assertRaisesRegex(ValueError, "contiguous"):
            self.harness.apply(version=3, name="v0003-test", statements=V3_STATEMENTS)
        self.assert_unchanged(before)

    def test_ma_08_checksum_mismatch_is_rejected_without_mutation(self):
        before = self.harness.snapshot()
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                expected_checksum="0" * 64,
            )
        self.assert_unchanged(before)

    def test_ma_09_source_fingerprint_mismatch_is_rejected_without_mutation(self):
        before = self.harness.snapshot()
        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                expected_source="f" * 64,
            )
        self.assert_unchanged(before)

    def test_ma_10_begin_immediate_enforces_competing_writer_lock(self):
        first = self.db
        second = sqlite3.connect(self.db_path, timeout=0, isolation_level=None)
        second.execute("PRAGMA foreign_keys=ON")
        try:
            first.execute("BEGIN IMMEDIATE")
            with self.assertRaises(sqlite3.OperationalError) as caught:
                second.execute("BEGIN IMMEDIATE")
            self.assertIn("locked", str(caught.exception).lower())
            first.rollback()
            second.execute("BEGIN IMMEDIATE")
            second.rollback()
        finally:
            if first.in_transaction:
                first.rollback()
            second.close()

    def test_ma_11_rollback_can_be_retried_without_residue(self):
        before = self.harness.snapshot()

        def fail(_db):
            raise InjectedFailure("first attempt fails")

        with self.assertRaises(InjectedFailure):
            self.harness.apply(
                version=1, name="v0001-test", statements=V1_STATEMENTS,
                before_commit=fail,
            )
        self.assert_unchanged(before)
        self.apply_v1()
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 1)
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 1
        )

    def test_ma_12_foreign_keys_must_be_enabled_before_transaction(self):
        self.assertEqual(self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("PRAGMA foreign_keys=OFF")
            self.assertEqual(
                self.db.execute("PRAGMA foreign_keys").fetchone()[0], 1,
                "foreign_keys cannot be toggled inside an active transaction",
            )
        finally:
            self.db.rollback()


if __name__ == "__main__":
    print(f"Python SQLite runtime: {sqlite3.sqlite_version}")
    unittest.main(verbosity=2)
