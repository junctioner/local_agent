"""End-to-end startup classification tests for CLEA SQLite lifecycle."""
from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.database_lifecycle import (
    DatabaseLifecycleError,
    SQLiteDatabaseLifecycle,
)
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.migration_manifest import MigrationEntry, MigrationManifest
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import SQLiteFreshInitRunner
from host.clea_host.infrastructure.sqlite_migration_runner import SQLiteMigrationRunner


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"
V2_SQL = b"CREATE TABLE lifecycle_v2_probe(id INTEGER PRIMARY KEY) STRICT;\n"



class RacingConnection(sqlite3.Connection):
    def execute(self, sql, parameters=()):
        if sql == "BEGIN IMMEDIATE" and not self.racing_factory.race_triggered:
            self.racing_factory.race_triggered = True
            self.racing_factory.race_action(self.database_path)
        return super().execute(sql, parameters)


class RacingFactory(SQLiteConnectionFactory):
    def __init__(self, *, race_action):
        super().__init__()
        self.race_action = race_action
        self.race_triggered = False

    def open_rw(self, path, *, enable_wal: bool = False):
        self._assert_supported_runtime()
        connection = sqlite3.connect(
            str(path),
            timeout=self._busy_timeout_ms / 1000,
            isolation_level=None,
            factory=RacingConnection,
        )
        connection.racing_factory = self
        connection.database_path = Path(path)
        return self._configure_and_verify(connection, enable_wal=enable_wal)


class SQLiteDatabaseLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-database-lifecycle-")
        self.root = Path(self.temp_dir.name)
        self.db_path = self.root / "clea.sqlite3"
        self.scratch_path = self.root / "scratch.sqlite3"
        self.factory = SQLiteConnectionFactory()
        self.manifest = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
        self.clock = SystemClock(HostSessionId("database-lifecycle-test"))
        self.generator = SecureIdGenerator()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _lifecycle(self, manifest=None) -> SQLiteDatabaseLifecycle:
        return SQLiteDatabaseLifecycle(
            connection_factory=self.factory,
            manifest=manifest or self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        )

    def _manifest_v2(self):
        SQLiteFreshInitRunner(
            connection_factory=self.factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        ).initialize(self.scratch_path)
        scratch = self.factory.open_rw(self.scratch_path)
        try:
            scratch.execute(V2_SQL.decode("utf-8"))
            target = fingerprint_connection(scratch)
        finally:
            scratch.close()
        first = self.manifest.migration(1)
        second = MigrationEntry(
            version=2,
            name="v0002",
            artifact_path="tests/fixtures/lifecycle-v0002.sql",
            checksum_sha256=hashlib.sha256(V2_SQL).hexdigest(),
            source_schema_kind="clea/v1",
            source_schema_fingerprint=first.target_schema_fingerprint,
            target_schema_kind="clea/v2",
            target_schema_fingerprint=target,
            artifact_bytes=V2_SQL,
        )
        return replace(self.manifest, migrations=(first, second))

    def test_dl_01_missing_database_runs_fresh_init(self) -> None:
        result = self._lifecycle().initialize_or_upgrade(self.db_path)
        self.assertEqual(result.action, "fresh_initialized")
        self.assertEqual(result.current_version, 1)
        self.assertTrue(result.installation_id)
        self.assertTrue(result.database_id)
        self.assertTrue(result.genesis_event_id)

    def test_dl_02_existing_empty_file_runs_fresh_init(self) -> None:
        self.db_path.touch()
        result = self._lifecycle().initialize_or_upgrade(self.db_path)
        self.assertEqual(result.action, "fresh_initialized")
        self.assertEqual(result.current_version, 1)

    def test_dl_03_initialized_database_is_validated_without_reinitialization(self) -> None:
        first = self._lifecycle().initialize_or_upgrade(self.db_path)
        second = self._lifecycle().initialize_or_upgrade(self.db_path)
        self.assertEqual(first.action, "fresh_initialized")
        self.assertEqual(second.action, "already_current")
        self.assertEqual(second.current_version, 1)
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        finally:
            connection.close()

    def test_dl_04_known_upgrade_is_applied_by_migration_runner(self) -> None:
        self._lifecycle().initialize_or_upgrade(self.db_path)
        result = self._lifecycle(self._manifest_v2()).initialize_or_upgrade(self.db_path)
        self.assertEqual(result.action, "upgraded")
        self.assertEqual(result.current_version, 2)
        self.assertEqual(result.applied_versions, (2,))

    def test_dl_05_unknown_non_empty_database_is_rejected(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("CREATE TABLE unknown_table(id INTEGER PRIMARY KEY)")
        connection.close()
        with self.assertRaisesRegex(DatabaseLifecycleError, "no CLEA migration Ledger"):
            self._lifecycle().initialize_or_upgrade(self.db_path)

    def test_dl_06_empty_schema_with_nonzero_user_version_is_rejected(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("PRAGMA user_version=3")
        connection.close()
        with self.assertRaises(DatabaseLifecycleError):
            self._lifecycle().initialize_or_upgrade(self.db_path)

    def test_dl_07_corrupt_database_is_rejected_without_recreation(self) -> None:
        self.db_path.write_bytes(b"not a SQLite database")
        before = self.db_path.read_bytes()
        with self.assertRaisesRegex(DatabaseLifecycleError, "cannot be opened safely"):
            self._lifecycle().initialize_or_upgrade(self.db_path)
        self.assertEqual(self.db_path.read_bytes(), before)

    def test_dl_08_empty_migration_ledger_is_rejected(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute(
            "CREATE TABLE schema_migrations("
            "version INTEGER,name TEXT,checksum_sha256 TEXT,source_schema TEXT)"
        )
        connection.close()
        with self.assertRaises(Exception):
            self._lifecycle().initialize_or_upgrade(self.db_path)

    def test_dl_09_competing_fresh_initializer_is_reclassified_safely(self) -> None:
        def competing_initializer(path: Path) -> None:
            SQLiteFreshInitRunner(
                connection_factory=self.factory,
                manifest=self.manifest,
                id_generator=self.generator,
                clock=self.clock,
            ).initialize(path)

        racing_factory = RacingFactory(race_action=competing_initializer)
        lifecycle = SQLiteDatabaseLifecycle(
            connection_factory=racing_factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        )
        result = lifecycle.initialize_or_upgrade(self.db_path)
        self.assertTrue(racing_factory.race_triggered)
        self.assertEqual(result.action, "already_current")
        self.assertEqual(result.current_version, 1)
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        finally:
            connection.close()

    def test_dl_10_competing_migrator_is_reclassified_safely(self) -> None:
        self._lifecycle().initialize_or_upgrade(self.db_path)
        manifest_v2 = self._manifest_v2()

        def competing_migrator(path: Path) -> None:
            SQLiteMigrationRunner(
                connection_factory=self.factory,
                manifest=manifest_v2,
                clock=self.clock,
            ).migrate_to_latest(path)

        racing_factory = RacingFactory(race_action=competing_migrator)
        lifecycle = SQLiteDatabaseLifecycle(
            connection_factory=racing_factory,
            manifest=manifest_v2,
            id_generator=self.generator,
            clock=self.clock,
        )
        result = lifecycle.initialize_or_upgrade(self.db_path)
        self.assertTrue(racing_factory.race_triggered)
        self.assertEqual(result.action, "already_current")
        self.assertEqual(result.current_version, 2)
        self.assertEqual(result.applied_versions, ())


if __name__ == "__main__":
    unittest.main(verbosity=2)
