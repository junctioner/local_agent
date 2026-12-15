"""End-to-end WP02 Fresh Init integration with the Windows native publisher."""
from __future__ import annotations

import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from host.clea_host.domain.identifiers import HostSessionId, InstallationId
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.windows_staged_database_publisher import (
    WindowsStagedDatabasePublisherFactory,
)
from host.clea_host.infrastructure.wp02_migration_manifest import WP02MigrationManifest
from host.clea_host.infrastructure.wp02_sqlite_fresh_init_runner import (
    WP02FreshInitError,
    WP02FreshInitRefusedError,
    WP02SQLiteFreshInitRunner,
)


class FixedIdGenerator:
    def new_installation_id(self) -> InstallationId:
        return InstallationId("inst_wp02_windows_publisher_test_0001")


@unittest.skipUnless(os.name == "nt", "native publisher integration runs only on Windows")
class WindowsWP02StagedPublisherIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = Path(__file__).resolve().parents[1]
        cls.manifest = WP02MigrationManifest.load(
            cls.root / "host/clea_host/infrastructure/migrations/manifest-wp02-candidate-v2.json",
            repository_root=cls.root,
        )

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(dir=Path.home())
        self.target = Path(self.temp_dir.name) / "wp02-windows-fresh.sqlite3"
        self.runner = WP02SQLiteFreshInitRunner(
            connection_factory=SQLiteConnectionFactory(),
            manifest=self.manifest,
            id_generator=FixedIdGenerator(),
            clock=SystemClock(HostSessionId("wp02-windows-publisher-test")),
            publisher_factory=WindowsStagedDatabasePublisherFactory(),
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_runner_publishes_complete_database_and_removes_staging_directory(self) -> None:
        result = self.runner.initialize(self.target)
        self.assertTrue(self.target.is_file())
        self.assertEqual(result.current_version, 6)
        self.assertEqual(result.installation_id, "inst_wp02_windows_publisher_test_0001")
        self.assertEqual(list(Path(self.temp_dir.name).glob(".clea-staging-*")), [])
        for suffix in ("-wal", "-shm", "-journal"):
            self.assertFalse(Path(str(self.target) + suffix).exists())

    def test_existing_target_is_refused_without_modification(self) -> None:
        original = b"do-not-touch"
        self.target.write_bytes(original)
        with self.assertRaises(WP02FreshInitRefusedError):
            self.runner.initialize(self.target)
        self.assertEqual(self.target.read_bytes(), original)

    def test_existing_zero_byte_target_is_refused_without_modification(self) -> None:
        self.target.write_bytes(b"")
        with self.assertRaises(WP02FreshInitRefusedError):
            self.runner.initialize(self.target)
        self.assertEqual(self.target.read_bytes(), b"")

    def test_existing_target_directory_is_refused_without_modification(self) -> None:
        self.target.mkdir()
        marker = self.target / "keep.txt"
        marker.write_text("preserve", encoding="utf-8")
        with self.assertRaises(WP02FreshInitRefusedError):
            self.runner.initialize(self.target)
        self.assertTrue(self.target.is_dir())
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")

    def test_concurrent_initializers_publish_at_most_one_database(self) -> None:
        second_runner = WP02SQLiteFreshInitRunner(
            connection_factory=SQLiteConnectionFactory(),
            manifest=self.manifest,
            id_generator=FixedIdGenerator(),
            clock=SystemClock(HostSessionId("wp02-windows-publisher-race-2")),
            publisher_factory=WindowsStagedDatabasePublisherFactory(),
        )
        barrier = Barrier(2)

        def initialize(runner):
            barrier.wait(timeout=10)
            try:
                runner.initialize(self.target)
                return "published"
            except WP02FreshInitError:
                return "refused"

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(initialize, (self.runner, second_runner)))

        self.assertEqual(outcomes.count("published"), 1, outcomes)
        self.assertEqual(outcomes.count("refused"), 1, outcomes)
        self.assertTrue(self.target.is_file())
        connection = SQLiteConnectionFactory().open_ro(self.target)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 6)
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone(), ("ok",))
        finally:
            connection.close()
        for suffix in ("-wal", "-shm", "-journal"):
            self.assertFalse(Path(str(self.target) + suffix).exists())

    def test_target_created_after_factory_precheck_is_not_replaced(self) -> None:
        original_publish = None
        publisher = self.runner._publisher_factory.create(self.target)
        original_publish = publisher.publish

        def create_collision_then_publish():
            self.target.write_bytes(b"late competing writer")
            return original_publish()

        publisher.publish = create_collision_then_publish
        self.runner._publisher_factory.create = lambda _target: publisher
        with self.assertRaises(WP02FreshInitError):
            self.runner.initialize(self.target)
        self.assertEqual(self.target.read_bytes(), b"late competing writer")
        self.assertTrue(publisher.staging_path.is_file())

    def test_leftover_sidecar_refuses_publish_and_preserves_staging(self) -> None:
        publisher = self.runner._publisher_factory.create(self.target)
        original_publish = publisher.publish
        sidecar = Path(str(publisher.staging_path) + "-wal")

        def create_sidecar_then_publish():
            sidecar.write_bytes(b"injected sidecar")
            return original_publish()

        publisher.publish = create_sidecar_then_publish
        self.runner._publisher_factory.create = lambda _target: publisher
        with self.assertRaises(WP02FreshInitError):
            self.runner.initialize(self.target)
        self.assertFalse(self.target.exists())
        self.assertTrue(sidecar.is_file())
        self.assertTrue(publisher.staging_path.is_file())
    def test_migration_failure_never_publishes_and_preserves_staging(self) -> None:
        original_execute = self.runner._execute_artifact

        def fail_after_first_migration(connection, entry, parameters):
            original_execute(connection, entry, parameters)
            if entry.version == 1:
                raise RuntimeError("injected Windows publisher integration failure")

        self.runner._execute_artifact = fail_after_first_migration
        with self.assertRaises(WP02FreshInitError):
            self.runner.initialize(self.target)
        self.assertFalse(self.target.exists())
        staging_dirs = list(Path(self.temp_dir.name).glob(".clea-staging-*"))
        self.assertEqual(len(staging_dirs), 1)
        self.assertTrue((staging_dirs[0] / "database.sqlite3").is_file())


if __name__ == "__main__":
    unittest.main()
