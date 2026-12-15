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


class SQLiteBackupPublishedCleanupUnconfirmed(SQLiteBackupError):
    """The destination was published, but temporary-name cleanup failed."""

    def __init__(self, *, operation: str, destination: Path, temporary: Path, cause: OSError) -> None:
        self.operation = operation
        self.destination = destination
        self.temporary = temporary
        self.cause = cause
        super().__init__(
            f"{operation} was published at {destination}, but temporary artifact "
            f"cleanup could not be confirmed at {temporary}: {cause}"
        )


class SQLiteBackupPublishedDurabilityUnconfirmed(SQLiteBackupError):
    """The destination was published, but its directory flush was not confirmed."""

    def __init__(self, *, operation: str, destination: Path, cause: OSError) -> None:
        self.operation = operation
        self.destination = destination
        self.cause = cause
        super().__init__(
            f"{operation} was published at {destination}, but directory durability "
            f"could not be confirmed: {cause}"
        )


@dataclass(frozen=True, slots=True)
class SQLiteBackupResult:
    database_path: Path
    current_version: int
    schema_fingerprint: str


class _TemporaryCleanupAfterPublishError(RuntimeError):
    def __init__(self, cause: OSError) -> None:
        self.cause = cause
        super().__init__(str(cause))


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
        destination = self._destination_path(backup_path)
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
            if overwrite:
                os.replace(temporary, destination)
            else:
                try:
                    self._publish_without_replace(temporary, destination)
                except _TemporaryCleanupAfterPublishError as exc:
                    raise SQLiteBackupPublishedCleanupUnconfirmed(
                        operation="backup", destination=destination,
                        temporary=temporary, cause=exc.cause,
                    ) from exc
            try:
                self._fsync_directory(destination.parent)
            except OSError as exc:
                raise SQLiteBackupPublishedDurabilityUnconfirmed(
                    operation="backup", destination=destination, cause=exc
                ) from exc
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
        destination = self._destination_path(restored_path)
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
            try:
                self._publish_without_replace(temporary, destination)
            except _TemporaryCleanupAfterPublishError as exc:
                raise SQLiteBackupPublishedCleanupUnconfirmed(
                    operation="restore", destination=destination,
                    temporary=temporary, cause=exc.cause,
                ) from exc
            try:
                self._fsync_directory(destination.parent)
            except OSError as exc:
                raise SQLiteBackupPublishedDurabilityUnconfirmed(
                    operation="restore", destination=destination, cause=exc
                ) from exc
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
    def _destination_path(value: str | Path) -> Path:
        raw = Path(value)
        if raw.is_symlink():
            raise SQLiteBackupError("destination path must not be a symbolic link")
        if not raw.name or raw.name in {".", ".."}:
            raise SQLiteBackupError("destination must name a file")
        try:
            parent = raw.parent.resolve(strict=True)
        except OSError as exc:
            raise SQLiteBackupError("destination parent directory must already exist") from exc
        return parent / raw.name

    def _publish_without_replace(self, temporary: Path, destination: Path) -> None:
        # Both paths are in the same directory. Hard-link creation is atomic and
        # fails if the destination already exists, avoiding a check/replace race.
        try:
            os.link(temporary, destination)
        except FileExistsError as exc:
            raise SQLiteBackupError("destination appeared during operation; refusing replacement") from exc
        try:
            self._unlink_temporary_after_publication(temporary)
        except OSError as exc:
            raise _TemporaryCleanupAfterPublishError(exc) from exc

    @staticmethod
    def _unlink_temporary_after_publication(temporary: Path) -> None:
        temporary.unlink()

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
