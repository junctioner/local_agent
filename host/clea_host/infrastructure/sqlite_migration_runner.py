"""Fail-closed, transactional SQLite migration runner for CLEA."""
from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from host.clea_host.infrastructure.migration_manifest import MigrationEntry, MigrationManifest
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.ports.clock import Clock


_HEX_256 = re.compile(r"^[0-9a-f]{64}$")


class MigrationRunnerError(RuntimeError):
    """Base class for migration runner failures."""


class FreshInitRequiredError(MigrationRunnerError):
    """Raised when a database has not been initialized by the Fresh Init runner."""


class DatabaseStateMismatchError(MigrationRunnerError):
    """Raised when database state disagrees with the trusted Manifest or Ledger."""


class MigrationCommitOutcomeUnknown(MigrationRunnerError):
    """Raised when persisted state cannot be classified after a COMMIT error."""


class MigrationCommitNotCommitted(MigrationRunnerError):
    """Raised when post-COMMIT inspection proves the migration did not persist."""


@dataclass(frozen=True, slots=True)
class MigrationRunResult:
    current_version: int
    applied_versions: tuple[int, ...]
    schema_fingerprint: str


class SQLiteMigrationRunner:
    """Validate existing CLEA state and apply only contiguous forward migrations."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        manifest: MigrationManifest,
        clock: Clock,
    ) -> None:
        if not isinstance(connection_factory, SQLiteConnectionFactory):
            raise TypeError("connection_factory must be SQLiteConnectionFactory")
        if not isinstance(manifest, MigrationManifest):
            raise TypeError("manifest must be MigrationManifest")
        if not callable(getattr(clock, "utc_now", None)) or not callable(
            getattr(clock, "monotonic_ns", None)
        ):
            raise TypeError("clock must provide utc_now and monotonic_ns")
        self._connection_factory = connection_factory
        self._manifest = manifest
        self._clock = clock
        self._validate_manifest_object()

    def validate_database(self, database_path: str | Path) -> MigrationRunResult:
        path = Path(database_path)
        if not path.is_file():
            raise FreshInitRequiredError("database file does not exist; Fresh Init is required")
        connection = self._connection_factory.open_ro(path)
        try:
            current_version, fingerprint = self._read_current_state(connection)
            return MigrationRunResult(
                current_version=current_version,
                applied_versions=(),
                schema_fingerprint=fingerprint,
            )
        finally:
            if not connection_closed:
                connection.close()

    def migrate_to_latest(self, database_path: str | Path) -> MigrationRunResult:
        path = Path(database_path)
        if not path.is_file():
            raise FreshInitRequiredError("database file does not exist; Fresh Init is required")
        connection = self._connection_factory.open_rw(path)
        connection_closed = False
        applied: list[int] = []
        try:
            current_version, current_fingerprint = self._read_current_state(connection)
            while current_version < len(self._manifest.migrations):
                if connection_closed:
                    connection = self._connection_factory.open_rw(path)
                    connection_closed = False
                entry = self._manifest.migration(current_version + 1)
                if entry.source_schema_fingerprint != current_fingerprint:
                    raise DatabaseStateMismatchError(
                        "next migration source fingerprint does not match current schema"
                    )

                connection.execute("BEGIN IMMEDIATE")
                try:
                    locked_version, locked_fingerprint = self._read_current_state(connection)
                    if (
                        locked_version != current_version
                        or locked_fingerprint != current_fingerprint
                    ):
                        raise DatabaseStateMismatchError(
                            "database state changed between migration preflight and writer lock"
                        )
                    if locked_fingerprint != entry.source_schema_fingerprint:
                        raise DatabaseStateMismatchError(
                            "locked source fingerprint does not match migration Manifest"
                        )

                    started_ns = self._clock.monotonic_ns().value
                    self._execute_artifact(connection, entry)
                    elapsed_ns = self._clock.monotonic_ns().value - started_ns
                    if elapsed_ns < 0:
                        raise MigrationRunnerError("monotonic clock moved backwards during migration")
                    execution_ms = elapsed_ns // 1_000_000
                    applied_at = self._clock.utc_now().value

                    self._insert_ledger(
                        connection,
                        entry,
                        locked_fingerprint,
                        applied_at,
                        execution_ms,
                    )
                    self._set_user_version(connection, entry.version)

                    verified_version, verified_fingerprint = self._read_current_state(connection)
                    if (
                        verified_version != entry.version
                        or verified_fingerprint != entry.target_schema_fingerprint
                    ):
                        raise DatabaseStateMismatchError(
                            "post-migration Ledger, user_version, or target fingerprint mismatch"
                        )
                    try:
                        connection.execute("COMMIT")
                    except sqlite3.Error as exc:
                        try:
                            connection.close()
                        finally:
                            connection_closed = True
                        try:
                            inspection = self._connection_factory.open_ro(path)
                        except Exception as inspect_error:
                            raise MigrationCommitOutcomeUnknown(
                                "migration COMMIT outcome is unknown; read-only inspection could not open the database"
                            ) from inspect_error
                        try:
                            try:
                                inspected_version, inspected_fingerprint = self._read_current_state(inspection)
                            except Exception as verify_error:
                                raise MigrationCommitOutcomeUnknown(
                                    "migration COMMIT outcome is unknown; persisted database state is inconsistent"
                                ) from verify_error
                            if (
                                inspected_version == entry.version
                                and inspected_fingerprint == entry.target_schema_fingerprint
                            ):
                                # Durable commit confirmed; continue from the verified state.
                                pass
                            elif (
                                inspected_version == locked_version
                                and inspected_fingerprint == locked_fingerprint
                            ):
                                raise MigrationCommitNotCommitted(
                                    "migration COMMIT did not persist; previous version remains intact"
                                ) from exc
                            else:
                                raise MigrationCommitOutcomeUnknown(
                                    "migration COMMIT outcome is unknown; database is neither the prior nor target state"
                                ) from exc
                        finally:
                            inspection.close()
                except (MigrationCommitOutcomeUnknown, MigrationCommitNotCommitted):
                    raise
                except Exception as exc:
                    if connection.in_transaction:
                        try:
                            connection.execute("ROLLBACK")
                        except sqlite3.Error as rollback_error:
                            raise MigrationRunnerError(
                                "migration failed and rollback could not be confirmed; preserve database for inspection"
                            ) from rollback_error
                    if isinstance(exc, MigrationRunnerError):
                        raise
                    raise MigrationRunnerError(
                        f"migration v{entry.version:04d} failed; transaction rolled back"
                    ) from exc

                current_version = entry.version
                current_fingerprint = entry.target_schema_fingerprint
                applied.append(entry.version)

            return MigrationRunResult(
                current_version=current_version,
                applied_versions=tuple(applied),
                schema_fingerprint=current_fingerprint,
            )
        finally:
            connection.close()

    def _validate_manifest_object(self) -> None:
        if self._manifest.baseline_id != "clea-v1" or not self._manifest.migrations:
            raise MigrationRunnerError("invalid CLEA migration Manifest")
        if tuple(sqlite3.sqlite_version_info) < self._manifest.minimum_sqlite_version:
            raise MigrationRunnerError("linked SQLite runtime is below Manifest minimum")

        previous_target: str | None = None
        for version, entry in enumerate(self._manifest.migrations, start=1):
            if entry.version != version:
                raise MigrationRunnerError("Manifest versions must be contiguous from 1")
            if not entry.name or not _HEX_256.fullmatch(entry.checksum_sha256):
                raise MigrationRunnerError("Manifest entry name or checksum is invalid")
            if hashlib.sha256(entry.artifact_bytes).hexdigest() != entry.checksum_sha256:
                raise MigrationRunnerError(f"Manifest artifact checksum mismatch for v{version:04d}")
            if not _HEX_256.fullmatch(entry.source_schema_fingerprint):
                raise MigrationRunnerError("Manifest source fingerprint is invalid")
            if not _HEX_256.fullmatch(entry.target_schema_fingerprint):
                raise MigrationRunnerError("Manifest target fingerprint is invalid")
            expected_source_kind = "empty/v0" if version == 1 else f"clea/v{version - 1}"
            if (
                entry.source_schema_kind != expected_source_kind
                or entry.target_schema_kind != f"clea/v{version}"
            ):
                raise MigrationRunnerError("Manifest schema-kind chain is not contiguous")
            if previous_target is not None and entry.source_schema_fingerprint != previous_target:
                raise MigrationRunnerError("Manifest source fingerprint does not match previous target")
            previous_target = entry.target_schema_fingerprint

    def _read_current_state(self, connection: sqlite3.Connection) -> tuple[int, str]:
        objects = connection.execute(
            "SELECT type,name FROM sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL "
            "ORDER BY type,name"
        ).fetchall()
        has_ledger = any(kind == "table" and name == "schema_migrations" for kind, name in objects)
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]

        if not has_ledger:
            if not objects and user_version == 0:
                raise FreshInitRequiredError("database is Fresh Empty; Fresh Init is required")
            raise DatabaseStateMismatchError("non-empty database has no CLEA migration Ledger")

        rows = connection.execute(
            "SELECT version,name,checksum_sha256,source_schema "
            "FROM schema_migrations ORDER BY version"
        ).fetchall()
        if not rows:
            raise DatabaseStateMismatchError("CLEA migration Ledger is empty")
        if len(rows) > len(self._manifest.migrations):
            raise DatabaseStateMismatchError("database Ledger contains an unknown migration version")

        for expected_version, row in enumerate(rows, start=1):
            version, name, checksum, source_schema = row
            if version != expected_version:
                raise DatabaseStateMismatchError("database Ledger versions are not contiguous")
            entry = self._manifest.migration(expected_version)
            if (
                name != entry.name
                or checksum != entry.checksum_sha256
                or source_schema != entry.source_schema_fingerprint
            ):
                raise DatabaseStateMismatchError(
                    f"database Ledger row v{version:04d} does not match trusted Manifest"
                )

        current_version = rows[-1][0]
        if user_version != current_version:
            raise DatabaseStateMismatchError("PRAGMA user_version does not match Ledger tip")
        fingerprint = fingerprint_connection(connection)
        expected_target = self._manifest.migration(current_version).target_schema_fingerprint
        if fingerprint != expected_target:
            raise DatabaseStateMismatchError("live Schema Fingerprint does not match Manifest target")

        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise DatabaseStateMismatchError(f"integrity_check failed: {integrity}")
        foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_violations:
            raise DatabaseStateMismatchError(
                f"foreign_key_check returned {len(foreign_key_violations)} violation(s)"
            )
        return current_version, fingerprint

    @staticmethod
    def _execute_artifact(connection: sqlite3.Connection, entry: MigrationEntry) -> None:
        script = entry.artifact_bytes.decode("utf-8", errors="strict")
        pending = ""
        for line in script.splitlines(keepends=True):
            pending += line
            if sqlite3.complete_statement(pending):
                statement = pending.strip()
                if statement:
                    connection.execute(statement)
                pending = ""
        if pending.strip():
            raise MigrationRunnerError("migration artifact ends with an incomplete SQL statement")

    @staticmethod
    def _insert_ledger(
        connection: sqlite3.Connection,
        entry: MigrationEntry,
        source_fingerprint: str,
        applied_at_utc: str,
        execution_ms: int,
    ) -> None:
        connection.execute(
            """INSERT INTO schema_migrations (
                version,name,checksum_sha256,applied_at_utc,execution_ms,source_schema
            ) VALUES (?,?,?,?,?,?)""",
            (
                entry.version,
                entry.name,
                entry.checksum_sha256,
                applied_at_utc,
                execution_ms,
                source_fingerprint,
            ),
        )

    @staticmethod
    def _set_user_version(connection: sqlite3.Connection, version: int) -> None:
        connection.execute(f"PRAGMA user_version={version}")
