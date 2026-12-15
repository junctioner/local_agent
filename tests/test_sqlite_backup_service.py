"""Online backup and new-path restore tests for CLEA SQLite databases."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.infrastructure.backup_service import (
    SQLiteBackupError,
    SQLiteBackupPublishedCleanupUnconfirmed,
    SQLiteBackupPublishedDurabilityUnconfirmed,
    SQLiteBackupService,
)
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.migration_manifest import MigrationManifest
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import SQLiteFreshInitRunner
from host.clea_host.infrastructure.sqlite_migration_runner import SQLiteMigrationRunner


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"


class FailingAfterCopyBackupService(SQLiteBackupService):
    def _validate(self, path: Path, label: str):
        if label == "created backup":
            raise SQLiteBackupError("injected post-copy validation failure")
        return super()._validate(path, label)


class FailingDirectoryFlushBackupService(SQLiteBackupService):
    @staticmethod
    def _fsync_directory(path: Path) -> None:
        raise OSError("injected directory fsync failure")


class FailingFileFlushBackupService(SQLiteBackupService):
    @staticmethod
    def _fsync_file(path: Path) -> None:
        raise OSError("injected file fsync failure")


class FailingTemporaryCleanupBackupService(SQLiteBackupService):
    @staticmethod
    def _unlink_temporary_after_publication(temporary: Path) -> None:
        raise OSError("injected temporary cleanup failure")


class RacingRestoreDestinationBackupService(SQLiteBackupService):
    def _publish_without_replace(self, temporary: Path, destination: Path) -> None:
        destination.write_bytes(b"created concurrently")
        SQLiteBackupService._publish_without_replace(self, temporary, destination)


class SQLiteBackupServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-backup-service-")
        self.root = Path(self.temp_dir.name)
        self.source = self.root / "source.sqlite3"
        self.backup = self.root / "backup.sqlite3"
        self.restored = self.root / "restored.sqlite3"
        self.factory = SQLiteConnectionFactory()
        self.manifest = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
        self.clock = SystemClock(HostSessionId("backup-service-test"))
        self.generator = SecureIdGenerator()
        SQLiteFreshInitRunner(
            connection_factory=self.factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        ).initialize(self.source)
        self.validator = SQLiteMigrationRunner(
            connection_factory=self.factory,
            manifest=self.manifest,
            clock=self.clock,
        )
        self.service = SQLiteBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_bs_01_online_backup_preserves_validated_manifest_state(self) -> None:
        result = self.service.create_backup(self.source, self.backup)
        self.assertTrue(self.backup.is_file())
        self.assertEqual(result.current_version, 1)
        source_state = self.validator.validate_database(self.source)
        backup_state = self.validator.validate_database(self.backup)
        self.assertEqual(source_state.current_version, backup_state.current_version)
        self.assertEqual(source_state.schema_fingerprint, backup_state.schema_fingerprint)
        connection = self.factory.open_ro(self.backup)
        try:
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM installation_metadata").fetchone()[0], 1)
        finally:
            connection.close()

    def test_bs_02_existing_backup_requires_explicit_overwrite(self) -> None:
        self.backup.write_bytes(b"previous backup")
        with self.assertRaisesRegex(SQLiteBackupError, "overwrite must be explicit"):
            self.service.create_backup(self.source, self.backup)
        self.assertEqual(self.backup.read_bytes(), b"previous backup")

    def test_bs_03_explicit_overwrite_replaces_backup_atomically(self) -> None:
        self.backup.write_bytes(b"previous backup")
        result = self.service.create_backup(self.source, self.backup, overwrite=True)
        self.assertEqual(result.current_version, 1)
        self.assertEqual(self.validator.validate_database(self.backup).current_version, 1)

    def test_bs_04_source_and_backup_cannot_be_same_path(self) -> None:
        with self.assertRaisesRegex(SQLiteBackupError, "different"):
            self.service.create_backup(self.source, self.source)

    def test_bs_05_non_clea_source_is_rejected(self) -> None:
        unknown = self.root / "unknown.sqlite3"
        connection = sqlite3.connect(unknown, isolation_level=None)
        connection.execute("CREATE TABLE unknown_table(id INTEGER PRIMARY KEY)")
        connection.close()
        with self.assertRaisesRegex(SQLiteBackupError, "Manifest/Ledger validation"):
            self.service.create_backup(unknown, self.backup)
        self.assertFalse(self.backup.exists())

    def test_bs_06_restore_creates_a_valid_new_database_path(self) -> None:
        self.service.create_backup(self.source, self.backup)
        result = self.service.restore_backup(self.backup, self.restored)
        self.assertTrue(self.restored.is_file())
        self.assertEqual(result.current_version, 1)
        restored_state = self.validator.validate_database(self.restored)
        source_state = self.validator.validate_database(self.source)
        self.assertEqual(restored_state.schema_fingerprint, source_state.schema_fingerprint)
        connection = self.factory.open_ro(self.restored)
        try:
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        finally:
            connection.close()

    def test_bs_07_restore_refuses_existing_target(self) -> None:
        self.service.create_backup(self.source, self.backup)
        self.restored.write_bytes(b"do not overwrite")
        with self.assertRaisesRegex(SQLiteBackupError, "must not exist"):
            self.service.restore_backup(self.backup, self.restored)
        self.assertEqual(self.restored.read_bytes(), b"do not overwrite")

    def test_bs_08_corrupt_backup_is_rejected_before_restore(self) -> None:
        self.backup.write_bytes(b"not a SQLite database")
        with self.assertRaisesRegex(SQLiteBackupError, "Manifest/Ledger validation"):
            self.service.restore_backup(self.backup, self.restored)
        self.assertFalse(self.restored.exists())

    def test_bs_09_restore_source_and_target_cannot_be_same_path(self) -> None:
        self.service.create_backup(self.source, self.backup)
        with self.assertRaisesRegex(SQLiteBackupError, "different"):
            self.service.restore_backup(self.backup, self.backup)

    def test_bs_10_failed_post_copy_validation_cleans_temporary_artifacts(self) -> None:
        failing_service = FailingAfterCopyBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaisesRegex(SQLiteBackupError, "post-copy validation"):
            failing_service.create_backup(self.source, self.backup)
        self.assertFalse(self.backup.exists())
        self.assertEqual(list(self.root.glob(".clea-backup-*.sqlite3")), [])

    def test_bs_11_directory_flush_failure_reports_backup_already_published(self) -> None:
        failing_service = FailingDirectoryFlushBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaises(SQLiteBackupPublishedDurabilityUnconfirmed) as raised:
            failing_service.create_backup(self.source, self.backup)
        self.assertEqual(raised.exception.operation, "backup")
        self.assertEqual(raised.exception.destination, self.backup.resolve())
        self.assertTrue(self.backup.is_file())
        self.assertEqual(self.validator.validate_database(self.backup).current_version, 1)
        self.assertEqual(list(self.root.glob(".clea-backup-*.sqlite3")), [])

    def test_bs_12_directory_flush_failure_reports_restore_already_published(self) -> None:
        self.service.create_backup(self.source, self.backup)
        failing_service = FailingDirectoryFlushBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaises(SQLiteBackupPublishedDurabilityUnconfirmed) as raised:
            failing_service.restore_backup(self.backup, self.restored)
        self.assertEqual(raised.exception.operation, "restore")
        self.assertEqual(raised.exception.destination, self.restored.resolve())
        self.assertTrue(self.restored.is_file())
        self.assertEqual(self.validator.validate_database(self.restored).current_version, 1)
        self.assertEqual(list(self.root.glob(".clea-restore-*.sqlite3")), [])

    def test_bs_13_backup_file_flush_failure_does_not_publish_destination(self) -> None:
        failing_service = FailingFileFlushBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaisesRegex(SQLiteBackupError, "online backup failed"):
            failing_service.create_backup(self.source, self.backup)
        self.assertFalse(self.backup.exists())
        self.assertEqual(list(self.root.glob(".clea-backup-*.sqlite3")), [])

    def test_bs_14_restore_file_flush_failure_does_not_publish_destination(self) -> None:
        self.service.create_backup(self.source, self.backup)
        failing_service = FailingFileFlushBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaisesRegex(SQLiteBackupError, "backup restore failed"):
            failing_service.restore_backup(self.backup, self.restored)
        self.assertFalse(self.restored.exists())
        self.assertEqual(list(self.root.glob(".clea-restore-*.sqlite3")), [])

    def test_bs_16_backup_publication_cleanup_failure_reports_already_published(self) -> None:
        failing_service = FailingTemporaryCleanupBackupService(connection_factory=self.factory, validator=self.validator)
        with self.assertRaises(SQLiteBackupPublishedCleanupUnconfirmed) as raised:
            failing_service.create_backup(self.source, self.backup)
        self.assertEqual(raised.exception.operation, "backup")
        self.assertEqual(raised.exception.destination, self.backup.resolve())
        self.assertTrue(self.backup.is_file())
        self.assertEqual(self.validator.validate_database(self.backup).current_version, 1)
        self.assertEqual(list(self.root.glob(".clea-backup-*.sqlite3")), [])

    def test_bs_17_restore_publication_cleanup_failure_reports_already_published(self) -> None:
        self.service.create_backup(self.source, self.backup)
        failing_service = FailingTemporaryCleanupBackupService(connection_factory=self.factory, validator=self.validator)
        with self.assertRaises(SQLiteBackupPublishedCleanupUnconfirmed) as raised:
            failing_service.restore_backup(self.backup, self.restored)
        self.assertEqual(raised.exception.operation, "restore")
        self.assertEqual(raised.exception.destination, self.restored.resolve())
        self.assertTrue(self.restored.is_file())
        self.assertEqual(self.validator.validate_database(self.restored).current_version, 1)
        self.assertEqual(list(self.root.glob(".clea-restore-*.sqlite3")), [])

    def test_bs_15_restore_refuses_destination_created_during_publication(self) -> None:
        self.service.create_backup(self.source, self.backup)
        racing_service = RacingRestoreDestinationBackupService(
            connection_factory=self.factory,
            validator=self.validator,
        )
        with self.assertRaisesRegex(SQLiteBackupError, "destination appeared"):
            racing_service.restore_backup(self.backup, self.restored)
        self.assertEqual(self.restored.read_bytes(), b"created concurrently")
        self.assertEqual(list(self.root.glob(".clea-restore-*.sqlite3")), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
