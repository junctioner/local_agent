"""Transactional production MigrationRunner tests using isolated temporary databases."""
from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from dataclasses import replace
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.migration_manifest import (
    MigrationEntry,
    MigrationManifest,
)
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import SQLiteFreshInitRunner
from host.clea_host.infrastructure.sqlite_migration_runner import (
    DatabaseStateMismatchError,
    FreshInitRequiredError,
    MigrationCommitNotCommitted,
    MigrationCommitOutcomeUnknown,
    MigrationRunnerError,
    SQLiteMigrationRunner,
)


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"
V2_SQL = (
    b"CREATE TABLE migration_v2_probe ("
    b"id INTEGER PRIMARY KEY, value TEXT NOT NULL) STRICT;\n"
)



class CommitFaultConnection(sqlite3.Connection):
    mode = "after"
    database_path: Path

    def execute(self, sql, parameters=()):
        if sql == "COMMIT":
            if self.mode == "before":
                raise sqlite3.OperationalError("simulated lost COMMIT before persistence")
            super().execute(sql, parameters)
            if self.mode == "inconsistent":
                tamper = sqlite3.connect(self.database_path, isolation_level=None)
                tamper.execute("PRAGMA user_version=9")
                tamper.close()
            raise sqlite3.OperationalError("simulated lost COMMIT acknowledgement")
        return super().execute(sql, parameters)


class CommitFaultFactory(SQLiteConnectionFactory):
    def __init__(self, *, mode: str, database_path: Path):
        super().__init__()
        self.mode = mode
        self.database_path = database_path

    def open_rw(self, path, *, enable_wal: bool = False):
        self._assert_supported_runtime()
        connection = sqlite3.connect(
            str(path),
            timeout=self._busy_timeout_ms / 1000,
            isolation_level=None,
            factory=CommitFaultConnection,
        )
        connection.mode = self.mode
        connection.database_path = self.database_path
        return self._configure_and_verify(connection, enable_wal=enable_wal)


class BarrierMigrationRunner(SQLiteMigrationRunner):
    """Synchronize competing migrators after both read the same preflight state."""

    def __init__(self, *, preflight_barrier: Barrier, **kwargs):
        super().__init__(**kwargs)
        self._preflight_barrier = preflight_barrier
        self._preflight_checks = 0

    def _read_current_state(self, connection):
        state = super()._read_current_state(connection)
        self._preflight_checks += 1
        if self._preflight_checks == 1:
            self._preflight_barrier.wait(timeout=10)
        return state


class MigrationRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-migration-runner-")
        self.root = Path(self.temp_dir.name)
        self.db_path = self.root / "clea.sqlite3"
        self.scratch_path = self.root / "scratch.sqlite3"
        self.factory = SQLiteConnectionFactory()
        self.manifest_v1 = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
        self.generator = SecureIdGenerator()
        self.clock = SystemClock(HostSessionId("migration-runner-test"))
        self._fresh_init(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _fresh_init(self, path: Path) -> None:
        SQLiteFreshInitRunner(
            connection_factory=self.factory,
            manifest=self.manifest_v1,
            id_generator=self.generator,
            clock=self.clock,
        ).initialize(path)

    def _manifest_v2(self, *, sql: bytes = V2_SQL, target_fingerprint: str | None = None):
        self._fresh_init(self.scratch_path)
        if target_fingerprint is None:
            scratch = self.factory.open_rw(self.scratch_path)
            try:
                scratch.execute(sql.decode("utf-8"))
                calculated_target = fingerprint_connection(scratch)
            finally:
                scratch.close()
        else:
            calculated_target = target_fingerprint

        first = self.manifest_v1.migration(1)
        second = MigrationEntry(
            version=2,
            name="v0002",
            artifact_path="tests/fixtures/v0002.sql",
            checksum_sha256=hashlib.sha256(sql).hexdigest(),
            source_schema_kind="clea/v1",
            source_schema_fingerprint=first.target_schema_fingerprint,
            target_schema_kind="clea/v2",
            target_schema_fingerprint=target_fingerprint or calculated_target,
            artifact_bytes=sql,
        )
        return replace(self.manifest_v1, migrations=(first, second))

    def _runner(self, manifest=None) -> SQLiteMigrationRunner:
        return SQLiteMigrationRunner(
            connection_factory=self.factory,
            manifest=manifest or self.manifest_v1,
            clock=self.clock,
        )

    def _assert_still_v1(self) -> None:
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
            self.assertEqual(
                connection.execute(
                    "SELECT count(*) FROM sqlite_schema WHERE name='migration_v2_probe'"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        finally:
            connection.close()

    def test_mr_14_concurrent_migrators_apply_a_version_exactly_once(self) -> None:
        manifest = self._manifest_v2()
        barrier = Barrier(2)

        def migrate_once():
            runner = BarrierMigrationRunner(
                connection_factory=self.factory,
                manifest=manifest,
                clock=self.clock,
                preflight_barrier=barrier,
            )
            try:
                return ("success", runner.migrate_to_latest(self.db_path))
            except DatabaseStateMismatchError as exc:
                return ("refused", exc)

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: migrate_once(), range(2)))

        self.assertEqual([kind for kind, _ in outcomes].count("success"), 1)
        self.assertEqual([kind for kind, _ in outcomes].count("refused"), 1)

        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 2)
            self.assertEqual(
                connection.execute(
                    "SELECT count(*) FROM sqlite_schema WHERE name='migration_v2_probe'"
                ).fetchone()[0],
                1,
            )
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            connection.close()

    def test_mr_01_applies_next_migration_atomically(self) -> None:
        manifest = self._manifest_v2()
        result = self._runner(manifest).migrate_to_latest(self.db_path)
        self.assertEqual(result.current_version, 2)
        self.assertEqual(result.applied_versions, (2,))
        self.assertEqual(
            result.schema_fingerprint,
            manifest.migration(2).target_schema_fingerprint,
        )
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 2)
            self.assertEqual(
                connection.execute(
                    "SELECT count(*) FROM sqlite_schema WHERE name='migration_v2_probe'"
                ).fetchone()[0],
                1,
            )
        finally:
            connection.close()

    def test_mr_02_no_pending_migrations_is_read_only_noop(self) -> None:
        result = self._runner().migrate_to_latest(self.db_path)
        self.assertEqual(result.current_version, 1)
        self.assertEqual(result.applied_versions, ())
        self.assertEqual(self._runner().validate_database(self.db_path).current_version, 1)

    def test_mr_03_empty_database_requires_fresh_init(self) -> None:
        empty = self.root / "empty.sqlite3"
        empty.touch()
        with self.assertRaises(FreshInitRequiredError):
            self._runner().migrate_to_latest(empty)

    def test_mr_04_unknown_non_empty_database_without_ledger_is_rejected(self) -> None:
        unknown = self.root / "unknown.sqlite3"
        connection = sqlite3.connect(unknown, isolation_level=None)
        connection.execute("CREATE TABLE unknown_table(id INTEGER PRIMARY KEY)")
        connection.close()
        with self.assertRaises(DatabaseStateMismatchError):
            self._runner().migrate_to_latest(unknown)

    def test_mr_05_user_version_mismatch_is_rejected_without_schema_mutation(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("PRAGMA user_version=9")
        connection.close()
        with self.assertRaises(DatabaseStateMismatchError):
            self._runner().validate_database(self.db_path)
        connection = sqlite3.connect(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 9)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
        finally:
            connection.close()

    def test_mr_06_wrong_target_fingerprint_rolls_back_migration(self) -> None:
        manifest = self._manifest_v2(target_fingerprint="a" * 64)
        with self.assertRaises(DatabaseStateMismatchError):
            self._runner(manifest).migrate_to_latest(self.db_path)
        self._assert_still_v1()

    def test_mr_07_sql_execution_failure_rolls_back_migration(self) -> None:
        bad_sql = b"CREATE TABLE transient_v2(id INTEGER PRIMARY KEY) STRICT;\nINSERT INTO missing_table VALUES (1);\n"
        manifest = self._manifest_v2(sql=bad_sql, target_fingerprint="b" * 64)
        with self.assertRaises(MigrationRunnerError):
            self._runner(manifest).migrate_to_latest(self.db_path)
        self._assert_still_v1()

    def test_mr_08_source_fingerprint_mismatch_is_rejected_before_migration(self) -> None:
        manifest = self._manifest_v2()
        second = replace(
            manifest.migration(2),
            source_schema_fingerprint="c" * 64,
        )
        invalid = replace(manifest, migrations=(manifest.migration(1), second))
        with self.assertRaises(MigrationRunnerError):
            self._runner(invalid)

    def test_mr_09_manifest_artifact_checksum_mismatch_is_rejected(self) -> None:
        manifest = self._manifest_v2()
        second = replace(manifest.migration(2), checksum_sha256="d" * 64)
        invalid = replace(manifest, migrations=(manifest.migration(1), second))
        with self.assertRaises(MigrationRunnerError):
            self._runner(invalid)

    def test_mr_10_commit_error_after_durable_commit_is_classified_as_success(self) -> None:
        manifest = self._manifest_v2()
        factory = CommitFaultFactory(mode="after", database_path=self.db_path)
        runner = SQLiteMigrationRunner(
            connection_factory=factory,
            manifest=manifest,
            clock=self.clock,
        )
        result = runner.migrate_to_latest(self.db_path)
        self.assertEqual(result.current_version, 2)
        self.assertEqual(result.applied_versions, (2,))

    def test_mr_11_commit_error_before_durable_commit_is_classified_not_committed(self) -> None:
        manifest = self._manifest_v2()
        factory = CommitFaultFactory(mode="before", database_path=self.db_path)
        runner = SQLiteMigrationRunner(
            connection_factory=factory,
            manifest=manifest,
            clock=self.clock,
        )
        with self.assertRaises(MigrationCommitNotCommitted):
            runner.migrate_to_latest(self.db_path)
        self._assert_still_v1()
        retry = self._runner(manifest).migrate_to_latest(self.db_path)
        self.assertEqual(retry.current_version, 2)
        self.assertEqual(retry.applied_versions, (2,))

    def test_mr_12_commit_error_with_inconsistent_persisted_state_is_unknown(self) -> None:
        manifest = self._manifest_v2()
        factory = CommitFaultFactory(mode="inconsistent", database_path=self.db_path)
        runner = SQLiteMigrationRunner(
            connection_factory=factory,
            manifest=manifest,
            clock=self.clock,
        )
        with self.assertRaises(MigrationCommitOutcomeUnknown):
            runner.migrate_to_latest(self.db_path)
        connection = sqlite3.connect(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 9)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 2)
        finally:
            connection.close()

    def test_mr_13_manifest_version_gap_is_rejected(self) -> None:
        manifest = self._manifest_v2()
        second = replace(
            manifest.migration(2),
            version=3,
            name="v0003",
            source_schema_kind="clea/v2",
        )
        invalid = replace(manifest, migrations=(manifest.migration(1), second))
        with self.assertRaises(MigrationRunnerError):
            self._runner(invalid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
