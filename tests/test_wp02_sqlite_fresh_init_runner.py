"""File-backed tests for the WP02 whole-database Fresh Init runner."""
from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId, InstallationId
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.wp02_migration_manifest import WP02MigrationManifest
from host.clea_host.infrastructure.wp02_sqlite_fresh_init_runner import (
    WP02FreshInitError,
    WP02FreshInitRefusedError,
    WP02SQLiteFreshInitRunner,
)


class _TestStagedPublisher:
    def __init__(self, target: Path, staging: Path) -> None:
        self.target = target
        self.staging_path = staging

    def publish(self) -> Path:
        os.link(self.staging_path, self.target)
        self.staging_path.unlink()
        return self.target

    def preserve_for_inspection(self) -> Path:
        return self.staging_path

    def abort(self) -> None:
        self.staging_path.unlink(missing_ok=True)


class _TestStagedPublisherFactory:
    def create(self, target_path: Path) -> _TestStagedPublisher:
        target = Path(target_path)
        if target.exists():
            raise FileExistsError(target)
        fd, name = tempfile.mkstemp(prefix=".clea-stage-", suffix=".sqlite3", dir=target.parent)
        os.close(fd)
        return _TestStagedPublisher(target, Path(name))


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json"


class FixedIdGenerator:
    def new_installation_id(self) -> InstallationId:
        return InstallationId("inst_wp02_fresh_init_test_0001")


class WP02SQLiteFreshInitRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = WP02MigrationManifest.load(
            MANIFEST_PATH,
            repository_root=ROOT,
        )
        cls.profile = next(
            profile for profile in cls.manifest.profiles
            if profile.source_schema_kind == "empty/v0"
        )

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "wp02-fresh.sqlite3"
        self.connection_factory = SQLiteConnectionFactory()
        self.runner = WP02SQLiteFreshInitRunner(
            connection_factory=self.connection_factory,
            manifest=self.manifest,
            id_generator=FixedIdGenerator(),
            clock=SystemClock(HostSessionId("host-session-wp02-fresh-test")),
            publisher_factory=_TestStagedPublisherFactory(),
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_fresh_init_applies_all_six_versions_in_one_file_backed_uow(self) -> None:
        result = self.runner.initialize(self.database_path)
        self.assertEqual(result.profile_id, self.profile.profile_id)
        self.assertEqual(result.current_version, 6)
        self.assertEqual(result.installation_id, "inst_wp02_fresh_init_test_0001")
        self.assertEqual(
            result.schema_fingerprint,
            self.profile.migration(6).target_schema_fingerprint,
        )

        connection = self.connection_factory.open_ro(self.database_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 6)
            self.assertEqual(
                str(connection.execute("PRAGMA journal_mode").fetchone()[0]).lower(),
                "delete",
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(connection.execute("PRAGMA quick_check").fetchone(), ("ok",))
            self.assertEqual(
                connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                ).fetchall(),
                [(1,), (2,), (3,), (4,), (5,), (6,)],
            )
            metadata = dict(
                connection.execute("SELECT key,value FROM installation_metadata").fetchall()
            )
            self.assertEqual(metadata["installation_id"], result.installation_id)
            self.assertEqual(metadata["schema_format_version"], "6")
            self.assertEqual(metadata["last_event_sequence"], "0")
            self.assertEqual(
                metadata["last_event_hash"],
                "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
            )
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM audit_events"
                ).fetchone()[0],
                0,
            )
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchone()[0],
                22,
            )
            self.assertEqual(
                connection.execute(
                    "SELECT COUNT(*) FROM sqlite_schema WHERE type='trigger'"
                ).fetchone()[0],
                29,
            )
        finally:
            connection.close()
        for suffix in ("-wal", "-shm", "-journal"):
            self.assertFalse(
                Path(str(self.database_path) + suffix).exists(),
                f"published database must not retain {suffix} sidecar",
            )

    def test_failure_after_each_version_rolls_the_whole_database_back_to_empty(self) -> None:
        original_execute = self.runner._execute_artifact
        for fail_version in range(1, 7):
            with self.subTest(fail_version=fail_version):
                path = Path(self.temp_dir.name) / f"rollback-v{fail_version}.sqlite3"
                runner = WP02SQLiteFreshInitRunner(
                    connection_factory=self.connection_factory,
                    manifest=self.manifest,
                    id_generator=FixedIdGenerator(),
                    clock=SystemClock(HostSessionId(f"host-session-wp02-fresh-{fail_version}")),
                    publisher_factory=_TestStagedPublisherFactory(),
                )

                def execute_then_fail(
                    connection: sqlite3.Connection,
                    entry: object,
                    parameters: dict[str, str],
                    *,
                    target: int = fail_version,
                ) -> None:
                    original_execute(connection, entry, parameters)
                    if entry.version == target:  # type: ignore[attr-defined]
                        raise RuntimeError("injected WP02 Fresh Init failure")

                runner._execute_artifact = execute_then_fail  # type: ignore[method-assign]
                with self.assertRaises(WP02FreshInitError):
                    runner.initialize(path)

                self.assertFalse(path.exists(), "failed staging build must never publish target")
                preserved = list(Path(self.temp_dir.name).glob(".clea-stage-*.sqlite3"))
                self.assertTrue(preserved, "failed staging database must be preserved for inspection")

    def test_nonempty_database_is_refused_without_mutation(self) -> None:
        connection = sqlite3.connect(self.database_path)
        try:
            connection.execute("CREATE TABLE user_data(id INTEGER PRIMARY KEY)")
            connection.commit()
        finally:
            connection.close()

        with self.assertRaises(WP02FreshInitRefusedError):
            self.runner.initialize(self.database_path)

        check = sqlite3.connect(self.database_path)
        try:
            self.assertIsNotNone(
                check.execute(
                    "SELECT 1 FROM sqlite_schema WHERE type='table' AND name='user_data'"
                ).fetchone()
            )
            self.assertEqual(check.execute("PRAGMA user_version").fetchone()[0], 0)
        finally:
            check.close()


if __name__ == "__main__":
    unittest.main()
