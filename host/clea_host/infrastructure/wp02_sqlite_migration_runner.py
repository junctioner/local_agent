"""WP02-only transactional migration runner.

This module deliberately does not alter or subclass the protected B-01 runner.
Fresh Init remains a separate whole-database UoW; this runner advances an
already initialized WP02 database one migration version per transaction.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.wp02_legacy_taskstore_reconciler import (
    reconcile_legacy_taskstore_import,
)
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.wp02_migration_manifest import (
    WP02MigrationEntry,
    WP02MigrationManifest,
    WP02MigrationManifestError,
    WP02SourceProfile,
)
from host.clea_host.ports.clock import Clock


class WP02MigrationRunnerError(RuntimeError):
    """Base class for WP02 migration failures."""


class WP02FreshInitRequiredError(WP02MigrationRunnerError):
    """Raised when the database is empty and requires WP02 Fresh Init."""


class WP02DatabaseStateMismatchError(WP02MigrationRunnerError):
    """Raised when the database does not match one trusted WP02 source profile."""


class WP02MigrationCommitOutcomeUnknown(WP02MigrationRunnerError):
    """Raised when a COMMIT error cannot be classified by read-only inspection."""


class WP02MigrationCommitNotCommitted(WP02MigrationRunnerError):
    """Raised when inspection proves the migration did not persist."""


@dataclass(frozen=True, slots=True)
class WP02MigrationRunResult:
    profile_id: str
    current_version: int
    applied_versions: tuple[int, ...]
    schema_fingerprint: str


class WP02SQLiteMigrationRunner:
    """Apply contiguous WP02 upgrades without weakening B-01 guarantees."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        manifest: WP02MigrationManifest,
        clock: Clock,
    ) -> None:
        if not isinstance(connection_factory, SQLiteConnectionFactory):
            raise TypeError("connection_factory must be SQLiteConnectionFactory")
        if not isinstance(manifest, WP02MigrationManifest):
            raise TypeError("manifest must be WP02MigrationManifest")
        if not callable(getattr(clock, "utc_now", None)) or not callable(
            getattr(clock, "monotonic_ns", None)
        ):
            raise TypeError("clock must provide utc_now and monotonic_ns")
        if tuple(sqlite3.sqlite_version_info) < manifest.minimum_sqlite_version:
            raise WP02MigrationRunnerError("linked SQLite runtime is below WP02 Manifest minimum")
        self._connection_factory = connection_factory
        self._manifest = manifest
        self._clock = clock

    def validate_database(self, database_path: str | Path) -> WP02MigrationRunResult:
        path = Path(database_path)
        if not path.is_file():
            raise WP02FreshInitRequiredError("database file does not exist; WP02 Fresh Init is required")
        connection = self._connection_factory.open_ro(path)
        try:
            profile, version, fingerprint = self._read_current_state(connection)
            return WP02MigrationRunResult(profile.profile_id, version, (), fingerprint)
        finally:
            connection.close()

    def migrate_to_latest(self, database_path: str | Path) -> WP02MigrationRunResult:
        path = Path(database_path)
        if not path.is_file():
            raise WP02FreshInitRequiredError("database file does not exist; WP02 Fresh Init is required")
        connection = self._connection_factory.open_rw(path)
        connection_closed = False
        applied: list[int] = []
        try:
            profile, current_version, current_fingerprint = self._read_current_state(connection)
            while current_version < len(profile.migrations):
                if connection_closed:
                    connection = self._connection_factory.open_rw(path)
                    connection_closed = False
                entry = profile.migration(current_version + 1)
                if entry.source_schema_fingerprint != current_fingerprint:
                    raise WP02DatabaseStateMismatchError(
                        "next WP02 migration source fingerprint does not match current schema"
                    )
                if entry.parameter_names:
                    raise WP02MigrationRunnerError(
                        "parameterized WP02 migration cannot run as an upgrade; use the dedicated Fresh/Legacy Init path"
                    )

                connection.execute("BEGIN IMMEDIATE")
                try:
                    locked_profile, locked_version, locked_fingerprint = self._read_current_state(connection)
                    if (
                        locked_profile.profile_id != profile.profile_id
                        or locked_version != current_version
                        or locked_fingerprint != current_fingerprint
                    ):
                        raise WP02DatabaseStateMismatchError(
                            "WP02 database changed between preflight and writer lock"
                        )
                    if locked_fingerprint != entry.source_schema_fingerprint:
                        raise WP02DatabaseStateMismatchError(
                            "locked WP02 source fingerprint does not match Manifest"
                        )

                    started_ns = self._clock.monotonic_ns().value
                    self._execute_artifact(connection, entry)
                    if profile.source_schema_kind == "legacy_taskstore/v0" and entry.version == 2:
                        reconcile_legacy_taskstore_import(connection)
                    elapsed_ns = self._clock.monotonic_ns().value - started_ns
                    if elapsed_ns < 0:
                        raise WP02MigrationRunnerError("monotonic clock moved backwards during migration")
                    applied_at = self._clock.utc_now().value

                    self._insert_ledger(
                        connection, entry, locked_fingerprint, applied_at, elapsed_ns // 1_000_000
                    )
                    self._set_user_version(connection, entry.version)
                    self._set_schema_format_version(connection, entry.version, applied_at)

                    verified_profile, verified_version, verified_fingerprint = self._read_current_state(
                        connection, expected_profile=profile
                    )
                    if (
                        verified_profile.profile_id != profile.profile_id
                        or verified_version != entry.version
                        or verified_fingerprint != entry.target_schema_fingerprint
                    ):
                        raise WP02DatabaseStateMismatchError(
                            "post-migration WP02 Ledger, user_version, schema_format_version, or fingerprint mismatch"
                        )

                    try:
                        connection.execute("COMMIT")
                    except sqlite3.Error as commit_error:
                        try:
                            connection.close()
                        finally:
                            connection_closed = True
                        try:
                            inspection = self._connection_factory.open_ro(path)
                        except Exception as inspect_error:
                            raise WP02MigrationCommitOutcomeUnknown(
                                "WP02 migration COMMIT outcome is unknown; read-only inspection could not open database"
                            ) from inspect_error
                        try:
                            try:
                                inspected_profile, inspected_version, inspected_fingerprint = (
                                    self._read_current_state(inspection, expected_profile=profile)
                                )
                            except Exception as verify_error:
                                raise WP02MigrationCommitOutcomeUnknown(
                                    "WP02 migration COMMIT outcome is unknown; persisted database state is inconsistent"
                                ) from verify_error
                            if (
                                inspected_profile.profile_id == profile.profile_id
                                and inspected_version == entry.version
                                and inspected_fingerprint == entry.target_schema_fingerprint
                            ):
                                pass
                            elif (
                                inspected_profile.profile_id == profile.profile_id
                                and inspected_version == locked_version
                                and inspected_fingerprint == locked_fingerprint
                            ):
                                raise WP02MigrationCommitNotCommitted(
                                    "WP02 migration COMMIT did not persist; prior version remains intact"
                                ) from commit_error
                            else:
                                raise WP02MigrationCommitOutcomeUnknown(
                                    "WP02 migration COMMIT outcome is neither prior nor target state"
                                ) from commit_error
                        finally:
                            inspection.close()
                except (WP02MigrationCommitOutcomeUnknown, WP02MigrationCommitNotCommitted):
                    raise
                except Exception as exc:
                    if connection.in_transaction:
                        try:
                            connection.execute("ROLLBACK")
                        except sqlite3.Error as rollback_error:
                            raise WP02MigrationRunnerError(
                                "WP02 migration failed and rollback could not be confirmed; preserve database for inspection"
                            ) from rollback_error
                    if isinstance(exc, WP02MigrationRunnerError):
                        raise
                    raise WP02MigrationRunnerError(
                        f"WP02 migration v{entry.version:04d} failed; transaction rolled back"
                    ) from exc

                current_version = entry.version
                current_fingerprint = entry.target_schema_fingerprint
                applied.append(entry.version)

            return WP02MigrationRunResult(
                profile_id=profile.profile_id,
                current_version=current_version,
                applied_versions=tuple(applied),
                schema_fingerprint=current_fingerprint,
            )
        finally:
            if not connection_closed:
                connection.close()

    def _read_current_state(
        self,
        connection: sqlite3.Connection,
        *,
        expected_profile: WP02SourceProfile | None = None,
    ) -> tuple[WP02SourceProfile, int, str]:
        objects = connection.execute(
            "SELECT type,name FROM sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL ORDER BY type,name"
        ).fetchall()
        has_ledger = any(kind == "table" and name == "schema_migrations" for kind, name in objects)
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        if not has_ledger:
            if not objects and user_version == 0:
                raise WP02FreshInitRequiredError("database is Fresh Empty; WP02 Fresh Init is required")
            raise WP02DatabaseStateMismatchError("non-empty database has no WP02 migration Ledger")

        try:
            rows = connection.execute(
                "SELECT version,name,checksum_sha256,source_schema FROM schema_migrations ORDER BY version"
            ).fetchall()
        except sqlite3.Error as exc:
            raise WP02DatabaseStateMismatchError("WP02 migration Ledger has an unexpected shape") from exc
        if not rows:
            raise WP02DatabaseStateMismatchError("WP02 migration Ledger is empty")

        initial_source_fingerprint = rows[0][3]
        matches = [
            profile for profile in self._manifest.profiles
            if profile.source_schema_fingerprint == initial_source_fingerprint
        ]
        if len(matches) != 1:
            raise WP02DatabaseStateMismatchError(
                "database Ledger does not identify exactly one trusted WP02 source profile"
            )
        profile = matches[0]
        if expected_profile is not None and profile.profile_id != expected_profile.profile_id:
            raise WP02DatabaseStateMismatchError("WP02 source profile changed during migration")

        if len(rows) > len(profile.migrations):
            raise WP02DatabaseStateMismatchError("WP02 Ledger contains an unknown migration version")
        for expected_version, row in enumerate(rows, start=1):
            version, name, checksum, source_schema = row
            if version != expected_version:
                raise WP02DatabaseStateMismatchError("WP02 Ledger versions are not contiguous")
            entry = profile.migration(expected_version)
            if (
                name != entry.name
                or checksum != entry.checksum_sha256
                or source_schema != entry.source_schema_fingerprint
            ):
                raise WP02DatabaseStateMismatchError(
                    f"WP02 Ledger row v{version:04d} does not match trusted Manifest"
                )

        current_version = rows[-1][0]
        if user_version != current_version:
            raise WP02DatabaseStateMismatchError("PRAGMA user_version does not match WP02 Ledger tip")
        try:
            schema_format_version = connection.execute(
                "SELECT value FROM installation_metadata WHERE key='schema_format_version'"
            ).fetchone()
        except sqlite3.Error as exc:
            raise WP02DatabaseStateMismatchError("WP02 installation_metadata has an unexpected shape") from exc
        if schema_format_version is None or schema_format_version[0] != str(current_version):
            raise WP02DatabaseStateMismatchError("WP02 schema_format_version does not match Ledger tip")

        fingerprint = fingerprint_connection(connection)
        expected_target = profile.migration(current_version).target_schema_fingerprint
        if fingerprint != expected_target:
            raise WP02DatabaseStateMismatchError("live WP02 Schema Fingerprint does not match Manifest target")

        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise WP02DatabaseStateMismatchError(f"integrity_check failed: {integrity}")
        quick = connection.execute("PRAGMA quick_check").fetchone()
        if quick != ("ok",):
            raise WP02DatabaseStateMismatchError(f"quick_check failed: {quick}")
        if current_version >= profile.foreign_key_check_valid_from_version:
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            if violations:
                raise WP02DatabaseStateMismatchError(
                    f"foreign_key_check returned {len(violations)} WP02 violation(s)"
                )
        return profile, current_version, fingerprint

    @staticmethod
    def _execute_artifact(connection: sqlite3.Connection, entry: WP02MigrationEntry) -> None:
        script = entry.artifact_bytes.decode("utf-8", errors="strict")
        pending = ""
        for line in script.splitlines(keepends=True):
            pending += line
            if sqlite3.complete_statement(pending):
                statement = pending.strip()
                if statement:
                    connection.execute(statement, {})
                pending = ""
        if pending.strip() and any(
            line.strip() and not line.lstrip().startswith("--")
            for line in pending.splitlines()
        ):
            raise WP02MigrationRunnerError("WP02 migration artifact ends with an incomplete SQL statement")

    @staticmethod
    def _insert_ledger(
        connection: sqlite3.Connection,
        entry: WP02MigrationEntry,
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

    @staticmethod
    def _set_schema_format_version(
        connection: sqlite3.Connection, version: int, applied_at_utc: str
    ) -> None:
        cursor = connection.execute(
            "UPDATE installation_metadata SET value=?, updated_at_utc=? WHERE key='schema_format_version'",
            (str(version), applied_at_utc),
        )
        if cursor.rowcount != 1:
            raise WP02DatabaseStateMismatchError(
                "WP02 schema_format_version metadata row is missing or not unique"
            )
