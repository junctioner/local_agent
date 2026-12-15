"""File-backed integration tests for the isolated WP02 MigrationRunner."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.wp02_migration_manifest import WP02MigrationManifest
from host.clea_host.infrastructure.wp02_sqlite_migration_runner import (
    WP02DatabaseStateMismatchError,
    WP02FreshInitRequiredError,
    WP02MigrationRunnerError,
    WP02SQLiteMigrationRunner,
)


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = (
    ROOT / "host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json"
)
INIT_PARAMS = {
    "installation_id": "inst_wp02_runner_test_0001",
    "database_created_at_utc": "2026-12-15T00:00:00.000Z",
    "applied_at_utc": "2026-12-15T00:00:00.000Z",
}


def execute_candidate(connection: sqlite3.Connection, artifact: bytes, parameters: dict[str, str] | None = None) -> None:
    pending = ""
    for line in artifact.decode("utf-8").splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            statement = pending.strip()
            if statement:
                connection.execute(statement, parameters or {})
            pending = ""
    if pending.strip():
        raise AssertionError("candidate SQL contains an incomplete statement")


class WP02SQLiteMigrationRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = WP02MigrationManifest.load(
            MANIFEST_PATH,
            repository_root=ROOT,
        )
        cls.profile = cls.manifest.select_profile(
            "empty/v0",
            cls.manifest.profiles[0].source_schema_fingerprint,
        )

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "wp02.sqlite3"
        self.connection_factory = SQLiteConnectionFactory()
        self.runner = WP02SQLiteMigrationRunner(
            connection_factory=self.connection_factory,
            manifest=self.manifest,
            clock=SystemClock(HostSessionId("host-session-wp02-runner-test")),
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _create_v1_database(self) -> str:
        connection = sqlite3.connect(self.database_path, isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE")
            entry = self.profile.migration(1)
            execute_candidate(connection, entry.artifact_bytes, INIT_PARAMS)
            connection.execute(
                """INSERT INTO schema_migrations (
                    version,name,checksum_sha256,applied_at_utc,execution_ms,source_schema
                ) VALUES (?,?,?,?,?,?)""",
                (
                    1,
                    entry.name,
                    entry.checksum_sha256,
                    INIT_PARAMS["applied_at_utc"],
                    0,
                    self.profile.source_schema_fingerprint,
                ),
            )
            connection.execute("PRAGMA user_version=1")
            connection.commit()
            fingerprint = fingerprint_connection(connection)
            self.assertEqual(fingerprint, entry.target_schema_fingerprint)
            return fingerprint
        finally:
            connection.close()

    def test_runner_applies_actual_v2_to_v6_artifacts_on_file_database(self) -> None:
        self._create_v1_database()
        result = self.runner.migrate_to_latest(self.database_path)
        self.assertEqual(result.profile_id, self.profile.profile_id)
        self.assertEqual(result.current_version, 6)
        self.assertEqual(result.applied_versions, (2, 3, 4, 5, 6))
        self.assertEqual(
            result.schema_fingerprint,
            self.profile.migration(6).target_schema_fingerprint,
        )

        connection = self.connection_factory.open_ro(self.database_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 6)
            self.assertEqual(
                connection.execute(
                    "SELECT value FROM installation_metadata WHERE key='schema_format_version'"
                ).fetchone()[0],
                "6",
            )
            self.assertEqual(
                connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                ).fetchall(),
                [(1,), (2,), (3,), (4,), (5,), (6,)],
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(connection.execute("PRAGMA quick_check").fetchone(), ("ok",))
        finally:
            connection.close()

    def test_failed_upgrade_rolls_back_schema_ledger_and_version(self) -> None:
        self._create_v1_database()
        connection = sqlite3.connect(self.database_path, isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("BEGIN IMMEDIATE")
            entry = self.profile.migration(2)
            execute_candidate(connection, entry.artifact_bytes)
            connection.execute(
                """INSERT INTO schema_migrations (
                    version,name,checksum_sha256,applied_at_utc,execution_ms,source_schema
                ) VALUES (?,?,?,?,?,?)""",
                (
                    2,
                    entry.name,
                    entry.checksum_sha256,
                    INIT_PARAMS["applied_at_utc"],
                    0,
                    entry.source_schema_fingerprint,
                ),
            )
            connection.execute("UPDATE installation_metadata SET value='2' WHERE key='schema_format_version'")
            connection.execute("PRAGMA user_version=2")
            connection.commit()
        finally:
            connection.close()

        original_execute = self.runner._execute_artifact

        def execute_then_fail(connection: sqlite3.Connection, entry: object) -> None:
            original_execute(connection, entry)
            raise RuntimeError("injected failure after candidate DDL")

        self.runner._execute_artifact = execute_then_fail  # type: ignore[method-assign]
        with self.assertRaises(WP02MigrationRunnerError):
            self.runner.migrate_to_latest(self.database_path)

        check = self.connection_factory.open_ro(self.database_path)
        try:
            self.assertEqual(check.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(
                check.execute(
                    "SELECT value FROM installation_metadata WHERE key='schema_format_version'"
                ).fetchone()[0],
                "2",
            )
            self.assertEqual(
                check.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall(),
                [(1,), (2,)],
            )
            self.assertIsNone(
                check.execute(
                    "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='authorization_requests'"
                ).fetchone()
            )
            self.assertEqual(check.execute("PRAGMA integrity_check").fetchone(), ("ok",))
        finally:
            check.close()

    def test_runner_is_idempotent_when_already_at_latest_version(self) -> None:
        self._create_v1_database()
        first = self.runner.migrate_to_latest(self.database_path)
        second = self.runner.migrate_to_latest(self.database_path)
        self.assertEqual(first.current_version, 6)
        self.assertEqual(second.current_version, 6)
        self.assertEqual(second.applied_versions, ())
        self.assertEqual(second.schema_fingerprint, first.schema_fingerprint)

    def test_validate_database_returns_profile_and_current_version(self) -> None:
        self._create_v1_database()
        result = self.runner.validate_database(self.database_path)
        self.assertEqual(result.profile_id, self.profile.profile_id)
        self.assertEqual(result.current_version, 1)
        self.assertEqual(
            result.schema_fingerprint,
            self.profile.migration(1).target_schema_fingerprint,
        )

    def test_empty_database_requires_dedicated_fresh_init(self) -> None:
        sqlite3.connect(self.database_path).close()
        with self.assertRaises(WP02FreshInitRequiredError):
            self.runner.validate_database(self.database_path)

    def test_unknown_nonempty_database_fails_closed(self) -> None:
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute("CREATE TABLE unrelated(id INTEGER PRIMARY KEY)")
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(WP02DatabaseStateMismatchError):
            self.runner.validate_database(self.database_path)

    def test_tampered_ledger_fails_closed(self) -> None:
        self._create_v1_database()
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute(
                "UPDATE schema_migrations SET checksum_sha256=? WHERE version=1",
                ("0" * 64,),
            )
            connection.commit()
        finally:
            connection.close()
        with self.assertRaises(WP02DatabaseStateMismatchError):
            self.runner.validate_database(self.database_path)


if __name__ == "__main__":
    unittest.main()
