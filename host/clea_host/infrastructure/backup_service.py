"""Validated SQLite online backup and safe new-path restore service."""
from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_migration_runner import (
    MigrationRunResult,
    SQLiteMigrationRunner,
)


class SQLiteBackupError(RuntimeError):
    """Raised when a validated backup or restore cannot be completed safely."""


@dataclass(frozen=True, slots=True)
class SQLiteBackupResult:
    database_path: Path
    current_version: int
    schema_fingerprint: str


class SQLiteBackupService:
    """Create verified online backups and restore only into a new target path."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        validator: SQLiteMigrationRunner,
        pages_per_step: int = 128,
        sleep_seconds: float = 0.01,
    ) -> None:
        if not isinstance(connection_factory, SQLiteConnectionFactory):
            raise TypeError("connection_factory must be SQLiteConnectionFactory")
        if not isinstance(validator, SQLiteMigrationRunner):
            raise TypeError("validator must be SQLiteMigrationRunner")
        if type(pages_per_step) is not int or pages_per_step <= 0:
            raise ValueError("pages_per_step must be a positive integer")
        if type(sleep_seconds) not in (int, float) or sleep_seconds < 0:
            raise ValueError("sleep_seconds must be a non-negative number")
        self._factory = connection_factory
        self._validator = validator
        self._pages_per_step = pages_per_step
        self._sleep_seconds = float(sleep_seconds)

    def create_backup(
        self,
        source_path: str | Path,
        backup_path: str | Path,
        *,
        overwrite: bool = False,
    ) -> SQLiteBackupResult:
        source = Path(source_path).resolve(strict=True)
        destination = Path(backup_path).resolve(strict=False)
        self._assert_distinct_paths(source, destination)
        self._assert_destination_parent(destination)
        if destination.exists() and not overwrite:
            raise SQLiteBackupError("backup destination already exists; overwrite must be explicit")
        if destination.is_dir():
            raise SQLiteBackupError("backup destination must be a file path")

        source_state = self._validate(source, "source database")
        temporary = self._new_temporary_path(destination.parent, ".clea-backup-")
        try:
            self._copy_database(source, temporary)
            backup_state = self._validate(temporary, "created backup")
            self._assert_same_state(source_state, backup_state)
            self._fsync_file(temporary)
            os.replace(temporary, destination)
            self._fsync_directory(destination.parent)
            return SQLiteBackupResult(
                database_path=destination,
                current_version=backup_state.current_version,
                schema_fingerprint=backup_state.schema_fingerprint,
            )
        except SQLiteBackupError:
            raise
        except Exception as exc:
            raise SQLiteBackupError(f"online backup failed: {exc}") from exc
        finally:
            self._remove_if_exists(temporary)

    def restore_backup(
        self,
        backup_path: str | Path,
        restored_path: str | Path,
    ) -> SQLiteBackupResult:
        backup = Path(backup_path).resolve(strict=True)
        destination = Path(restored_path).resolve(strict=False)
        self._assert_distinct_paths(backup, destination)
        self._assert_destination_parent(destination)
        if destination.exists() or destination.is_symlink():
            raise SQLiteBackupError(
                "restore target must not exist; restore to a new path and swap only after shutdown"
            )

        backup_state = self._validate(backup, "backup source")
        temporary = self._new_temporary_path(destination.parent, ".clea-restore-")
        try:
            self._copy_database(backup, temporary)
            restored_state = self._validate(temporary, "restored database")
            self._assert_same_state(backup_state, restored_state)
            self._fsync_file(temporary)
            # Recheck immediately before atomic publication; restore never overwrites.
            if destination.exists() or destination.is_symlink():
                raise SQLiteBackupError("restore target appeared during operation; refusing replacement")
            os.replace(temporary, destination)
            self._fsync_directory(destination.parent)
            return SQLiteBackupResult(
                database_path=destination,
                current_version=restored_state.current_version,
                schema_fingerprint=restored_state.schema_fingerprint,
            )
        except SQLiteBackupError:
            raise
        except Exception as exc:
            raise SQLiteBackupError(f"backup restore failed: {exc}") from exc
        finally:
            self._remove_if_exists(temporary)

    def _validate(self, path: Path, label: str) -> MigrationRunResult:
        try:
            return self._validator.validate_database(path)
        except Exception as exc:
            raise SQLiteBackupError(f"{label} failed CLEA Manifest/Ledger validation") from exc

    def _copy_database(self, source_path: Path, target_path: Path) -> None:
        source = self._factory.open_ro(source_path)
        target = None
        try:
            target = self._factory.open_rw(target_path)
            source.backup(
                target,
                pages=self._pages_per_step,
                sleep=self._sleep_seconds,
            )
        finally:
            if target is not None:
                target.close()
            source.close()

    @staticmethod
    def _assert_same_state(
        expected: MigrationRunResult,
        actual: MigrationRunResult,
    ) -> None:
        if (
            expected.current_version != actual.current_version
            or expected.schema_fingerprint != actual.schema_fingerprint
        ):
            raise SQLiteBackupError(
                "backup/restore validation does not match the source version and Schema Fingerprint"
            )

    @staticmethod
    def _assert_distinct_paths(source: Path, destination: Path) -> None:
        if source == destination:
            raise SQLiteBackupError("source and destination paths must be different")
        try:
            if destination.exists() and os.path.samefile(source, destination):
                raise SQLiteBackupError("source and destination refer to the same file")
        except OSError:
            pass

    @staticmethod
    def _assert_destination_parent(destination: Path) -> None:
        if not destination.parent.exists() or not destination.parent.is_dir():
            raise SQLiteBackupError("destination parent directory must already exist")

    @staticmethod
    def _new_temporary_path(parent: Path, prefix: str) -> Path:
        descriptor, name = tempfile.mkstemp(prefix=prefix, suffix=".sqlite3", dir=parent)
        os.close(descriptor)
        return Path(name)

    @staticmethod
    def _fsync_file(path: Path) -> None:
        descriptor = os.open(path, os.O_RDWR)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        if os.name == "nt" or not hasattr(os, "O_DIRECTORY"):
            return
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    @staticmethod
    def _remove_if_exists(path: Path) -> None:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
