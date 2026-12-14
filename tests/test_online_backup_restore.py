"""Isolated SQLite Online Backup / Restore verification.

All files are created under per-test temporary directories. This is a
test-only harness, not production backup or restore infrastructure.
"""
from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from typing import Callable

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection


class BackupVerificationError(RuntimeError):
    pass


def verify_database(
    connection: sqlite3.Connection,
    *,
    expected_fingerprint: str | None = None,
) -> None:
    integrity = connection.execute("PRAGMA integrity_check").fetchall()
    if integrity != [("ok",)]:
        raise BackupVerificationError(f"integrity_check failed: {integrity!r}")
    foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_key_errors:
        raise BackupVerificationError(
            f"foreign_key_check failed: {foreign_key_errors!r}"
        )
    if expected_fingerprint is not None:
        actual = fingerprint_connection(connection)
        if actual != expected_fingerprint:
            raise BackupVerificationError(
                f"schema fingerprint mismatch: expected {expected_fingerprint}, got {actual}"
            )


def _remove_sqlite_family(path: Path) -> None:
    for candidate in (
        path,
        Path(str(path) + "-wal"),
        Path(str(path) + "-shm"),
        Path(str(path) + "-journal"),
    ):
        try:
            candidate.unlink()
        except FileNotFoundError:
            pass


def publish_verified_backup(
    source: sqlite3.Connection,
    target_path: Path,
    *,
    expected_fingerprint: str | None = None,
    before_publish: Callable[[sqlite3.Connection], None] | None = None,
) -> None:
    """Create, verify, then atomically publish a backup via a sibling staging DB."""
    target_path = target_path.resolve()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, staging_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.staging-",
        suffix=".sqlite3",
        dir=str(target_path.parent),
    )
    os.close(fd)
    staging_path = Path(staging_name)
    destination: sqlite3.Connection | None = None
    try:
        destination = sqlite3.connect(str(staging_path), isolation_level=None)
        source.backup(destination, pages=32)
        destination.close()
        destination = None

        check = sqlite3.connect(str(staging_path), isolation_level=None)
        try:
            verify_database(check, expected_fingerprint=expected_fingerprint)
            if before_publish is not None:
                before_publish(check)
        finally:
            check.close()

        # Ensure the staged database is no longer held open before promotion.
        os.replace(staging_path, target_path)
    except BaseException:
        if destination is not None:
            destination.close()
        _remove_sqlite_family(staging_path)
        raise


def restore_verified_backup(
    backup_path: Path,
    target_path: Path,
    *,
    expected_fingerprint: str | None = None,
    before_publish: Callable[[sqlite3.Connection], None] | None = None,
) -> None:
    """Restore from a backup file into a staged DB and publish only if verified."""
    source = sqlite3.connect(
        f"{backup_path.resolve().as_uri()}?mode=ro",
        uri=True,
        isolation_level=None,
    )
    try:
        publish_verified_backup(
            source,
            target_path,
            expected_fingerprint=expected_fingerprint,
            before_publish=before_publish,
        )
    finally:
        source.close()


class OnlineBackupRestoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-online-backup-")
        self.root = Path(self.temp_dir.name)
        self.source_path = self.root / "source.sqlite3"
        self.backup_path = self.root / "backup.sqlite3"
        self.restore_path = self.root / "restored.sqlite3"

        self.source = sqlite3.connect(str(self.source_path), isolation_level=None)
        self.source.execute("PRAGMA foreign_keys=ON")
        self.source.execute("PRAGMA journal_mode=WAL")
        self.source.execute("PRAGMA synchronous=FULL")
        self.source.executescript(
            """
            CREATE TABLE parent(
                id INTEGER PRIMARY KEY,
                label TEXT NOT NULL
            ) STRICT;
            CREATE TABLE child(
                id INTEGER PRIMARY KEY,
                parent_id INTEGER NOT NULL REFERENCES parent(id),
                value TEXT NOT NULL
            ) STRICT;
            CREATE TABLE schema_migrations(
                version INTEGER PRIMARY KEY,
                checksum TEXT NOT NULL
            ) STRICT;
            CREATE INDEX ix_child_parent ON child(parent_id);
            CREATE TRIGGER child_value_guard
            BEFORE INSERT ON child
            WHEN length(NEW.value) = 0
            BEGIN
                SELECT RAISE(ABORT, 'empty value');
            END;
            """
        )
        self.source.execute("INSERT INTO parent VALUES (1, 'parent-one')")
        self.source.execute("INSERT INTO child VALUES (1, 1, 'initial')")
        self.source.execute("INSERT INTO schema_migrations VALUES (1, 'a' || printf('%064d', 0))")
        self.source.execute("PRAGMA user_version=1")
        self.expected_fingerprint = fingerprint_connection(self.source)

    def tearDown(self) -> None:
        if self.source is not None:
            self.source.close()
        self.temp_dir.cleanup()

    def _open(self, path: Path) -> sqlite3.Connection:
        return sqlite3.connect(str(path), isolation_level=None)

    def test_ob_01_backup_preserves_schema_data_and_fingerprint(self) -> None:
        publish_verified_backup(
            self.source,
            self.backup_path,
            expected_fingerprint=self.expected_fingerprint,
        )
        backup = self._open(self.backup_path)
        try:
            self.assertEqual(fingerprint_connection(backup), self.expected_fingerprint)
            self.assertEqual(
                backup.execute("SELECT value FROM child WHERE id=1").fetchone()[0],
                "initial",
            )
        finally:
            backup.close()

    def test_ob_02_wal_committed_rows_are_included_without_manual_copy(self) -> None:
        self.source.execute("INSERT INTO parent VALUES (2, 'wal-parent')")
        self.source.execute("INSERT INTO child VALUES (2, 2, 'wal-committed')")
        self.assertEqual(
            self.source.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal"
        )
        publish_verified_backup(self.source, self.backup_path)
        backup = self._open(self.backup_path)
        try:
            self.assertEqual(
                backup.execute("SELECT value FROM child WHERE id=2").fetchone()[0],
                "wal-committed",
            )
        finally:
            backup.close()

    def test_ob_03_backup_integrity_and_foreign_keys_are_verified(self) -> None:
        publish_verified_backup(
            self.source,
            self.backup_path,
            expected_fingerprint=self.expected_fingerprint,
        )
        backup = self._open(self.backup_path)
        try:
            verify_database(backup, expected_fingerprint=self.expected_fingerprint)
            self.assertEqual(backup.execute("PRAGMA user_version").fetchone()[0], 1)
        finally:
            backup.close()

    def test_ob_04_restore_round_trip_preserves_database(self) -> None:
        publish_verified_backup(
            self.source,
            self.backup_path,
            expected_fingerprint=self.expected_fingerprint,
        )
        restore_verified_backup(
            self.backup_path,
            self.restore_path,
            expected_fingerprint=self.expected_fingerprint,
        )
        restored = self._open(self.restore_path)
        try:
            verify_database(restored, expected_fingerprint=self.expected_fingerprint)
            self.assertEqual(
                restored.execute("SELECT COUNT(*) FROM child").fetchone()[0], 1
            )
            self.assertEqual(restored.execute("PRAGMA user_version").fetchone()[0], 1)
        finally:
            restored.close()

    def test_ob_05_failed_verification_does_not_replace_existing_target(self) -> None:
        existing = sqlite3.connect(str(self.backup_path), isolation_level=None)
        existing.execute("CREATE TABLE sentinel(value TEXT)")
        existing.execute("INSERT INTO sentinel VALUES ('keep-existing')")
        existing.close()

        def reject(_connection: sqlite3.Connection) -> None:
            raise BackupVerificationError("injected verification rejection")

        with self.assertRaisesRegex(BackupVerificationError, "injected"):
            publish_verified_backup(
                self.source, self.backup_path, before_publish=reject
            )

        preserved = self._open(self.backup_path)
        try:
            self.assertEqual(
                preserved.execute("SELECT value FROM sentinel").fetchone()[0],
                "keep-existing",
            )
        finally:
            preserved.close()

    def test_ob_06_backup_failure_leaves_no_target_or_staging_residue(self) -> None:
        def reject(_connection: sqlite3.Connection) -> None:
            raise BackupVerificationError("injected pre-publish failure")

        with self.assertRaises(BackupVerificationError):
            publish_verified_backup(
                self.source, self.backup_path, before_publish=reject
            )
        self.assertFalse(self.backup_path.exists())
        self.assertEqual(
            list(self.root.glob(f".{self.backup_path.name}.staging-*")), []
        )

    def test_ob_07_ledger_rows_and_user_version_are_copied(self) -> None:
        publish_verified_backup(self.source, self.backup_path)
        backup = self._open(self.backup_path)
        try:
            self.assertEqual(backup.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(
                backup.execute("SELECT version, checksum FROM schema_migrations").fetchone(),
                (1, "a" + "0" * 64),
            )
        finally:
            backup.close()

    def test_ob_08_backup_is_independent_of_later_source_changes(self) -> None:
        publish_verified_backup(self.source, self.backup_path)
        self.source.execute("UPDATE child SET value='changed-after-backup' WHERE id=1")
        backup = self._open(self.backup_path)
        try:
            self.assertEqual(
                backup.execute("SELECT value FROM child WHERE id=1").fetchone()[0],
                "initial",
            )
        finally:
            backup.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
