"""End-to-end Fresh Init → Migration → Backup → Restore → Startup validation."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from host.clea_host.domain.identifiers import HostSessionId
from host.clea_host.infrastructure.backup_service import SQLiteBackupService
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.database_lifecycle import SQLiteDatabaseLifecycle
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.migration_manifest import MigrationEntry, MigrationManifest
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import SQLiteFreshInitRunner
from host.clea_host.infrastructure.sqlite_migration_runner import SQLiteMigrationRunner


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"
V2_SQL = b"CREATE TABLE lifecycle_integration_v2(id INTEGER PRIMARY KEY, marker TEXT NOT NULL) STRICT;\n"


class DatabaseLifecycleIntegrationTests(unittest.TestCase):
    def test_full_fresh_migrate_backup_restore_startup_path(self) -> None:
        with tempfile.TemporaryDirectory(prefix="clea-lifecycle-integration-") as directory:
            root = Path(directory)
            source = root / "source.sqlite3"
            scratch = root / "scratch.sqlite3"
            backup = root / "backup.sqlite3"
            restored = root / "restored.sqlite3"

            factory = SQLiteConnectionFactory()
            manifest_v1 = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
            clock = SystemClock(HostSessionId("lifecycle-integration-test"))
            generator = SecureIdGenerator()

            fresh = SQLiteDatabaseLifecycle(
                connection_factory=factory,
                manifest=manifest_v1,
                id_generator=generator,
                clock=clock,
            ).initialize_or_upgrade(source)
            self.assertEqual(fresh.action, "fresh_initialized")
            self.assertEqual(fresh.current_version, 1)

            SQLiteFreshInitRunner(
                connection_factory=factory,
                manifest=manifest_v1,
                id_generator=generator,
                clock=clock,
            ).initialize(scratch)
            scratch_connection = factory.open_rw(scratch)
            try:
                scratch_connection.execute(V2_SQL.decode("utf-8"))
                target_fingerprint = fingerprint_connection(scratch_connection)
            finally:
                scratch_connection.close()

            first = manifest_v1.migration(1)
            second = MigrationEntry(
                version=2,
                name="v0002",
                artifact_path="tests/fixtures/lifecycle-integration-v0002.sql",
                checksum_sha256=hashlib.sha256(V2_SQL).hexdigest(),
                source_schema_kind="clea/v1",
                source_schema_fingerprint=first.target_schema_fingerprint,
                target_schema_kind="clea/v2",
                target_schema_fingerprint=target_fingerprint,
                artifact_bytes=V2_SQL,
            )
            manifest_v2 = replace(manifest_v1, migrations=(first, second))

            lifecycle_v2 = SQLiteDatabaseLifecycle(
                connection_factory=factory,
                manifest=manifest_v2,
                id_generator=generator,
                clock=clock,
            )
            upgraded = lifecycle_v2.initialize_or_upgrade(source)
            self.assertEqual(upgraded.action, "upgraded")
            self.assertEqual(upgraded.current_version, 2)
            self.assertEqual(upgraded.applied_versions, (2,))

            validator = SQLiteMigrationRunner(
                connection_factory=factory,
                manifest=manifest_v2,
                clock=clock,
            )
            backup_service = SQLiteBackupService(
                connection_factory=factory,
                validator=validator,
            )
            backup_result = backup_service.create_backup(source, backup)
            self.assertEqual(backup_result.current_version, 2)
            restore_result = backup_service.restore_backup(backup, restored)
            self.assertEqual(restore_result.current_version, 2)

            restarted = lifecycle_v2.initialize_or_upgrade(restored)
            self.assertEqual(restarted.action, "already_current")
            self.assertEqual(restarted.current_version, 2)
            self.assertEqual(restarted.schema_fingerprint, target_fingerprint)

            connection = factory.open_ro(restored)
            try:
                self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(
                    connection.execute(
                        "SELECT count(*) FROM sqlite_schema WHERE name='lifecycle_integration_v2'"
                    ).fetchone()[0],
                    1,
                )
                self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
                self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 2)
                self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            finally:
                connection.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
