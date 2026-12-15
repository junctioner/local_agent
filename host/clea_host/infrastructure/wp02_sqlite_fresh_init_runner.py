"""Atomic whole-database Fresh Init for the separate WP02 schema family."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.staged_fresh_init_lifecycle import (
    CommitState,
    StagedBuildNotCommitted,
    StagedBuildOutcome,
    StagedCommitOutcomeUnknown,
    StagedDatabasePublisherFactory,
    StagedFreshInitLifecycle,
    StagedLifecycleError,
    StagedPublicationError,
)
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.wp02_migration_manifest import (
    WP02MigrationEntry,
    WP02MigrationManifest,
    WP02SourceProfile,
)
from host.clea_host.ports.clock import Clock


class WP02FreshInitError(RuntimeError):
    """Base class for WP02 Fresh Init failures."""


class WP02FreshInitRefusedError(WP02FreshInitError):
    """Raised when Fresh Init is attempted on a non-empty or unsupported database."""


class WP02FreshInitCommitOutcomeUnknown(WP02FreshInitError):
    """Raised when a COMMIT error cannot be classified after read-only inspection."""


class WP02FreshInitCommitNotCommitted(WP02FreshInitError):
    """Raised when read-only inspection proves Fresh Init did not persist."""


@dataclass(frozen=True, slots=True)
class WP02FreshInitResult:
    profile_id: str
    current_version: int
    schema_fingerprint: str
    installation_id: str


class WP02SQLiteFreshInitRunner:
    """Apply all fresh WP02 migrations and Genesis metadata in one SQLite UoW."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        manifest: WP02MigrationManifest,
        id_generator: object,
        clock: Clock,
        publisher_factory: StagedDatabasePublisherFactory,
    ) -> None:
        if not isinstance(connection_factory, SQLiteConnectionFactory):
            raise TypeError("connection_factory must be SQLiteConnectionFactory")
        if not isinstance(manifest, WP02MigrationManifest):
            raise TypeError("manifest must be WP02MigrationManifest")
        if not callable(getattr(id_generator, "new_installation_id", None)):
            raise TypeError("id_generator must provide new_installation_id")
        if not callable(getattr(clock, "utc_now", None)) or not callable(
            getattr(clock, "monotonic_ns", None)
        ):
            raise TypeError("clock must provide utc_now and monotonic_ns")
        if tuple(sqlite3.sqlite_version_info) < manifest.minimum_sqlite_version:
            raise WP02FreshInitError("linked SQLite runtime is below WP02 Manifest minimum")
        self._connection_factory = connection_factory
        self._manifest = manifest
        self._id_generator = id_generator
        if not isinstance(publisher_factory, StagedDatabasePublisherFactory):
            raise TypeError("publisher_factory must implement StagedDatabasePublisherFactory")
        self._clock = clock
        self._publisher_factory = publisher_factory
        self._lifecycle = StagedFreshInitLifecycle()

    def initialize(self, database_path: str | Path) -> WP02FreshInitResult:
        target = Path(database_path)
        try:
            publisher = self._publisher_factory.create(target)
        except WP02FreshInitError:
            raise
        except Exception as exc:
            raise WP02FreshInitRefusedError(
                f"unable to prepare a private staging database for {target}: {exc}"
            ) from exc

        def build(staging_path: Path) -> StagedBuildOutcome[WP02FreshInitResult]:
            try:
                result = self._initialize_in_place(staging_path)
            except WP02FreshInitCommitNotCommitted as exc:
                return StagedBuildOutcome(
                    CommitState.NOT_COMMITTED, value=exc, rollback_verified_empty=True
                )
            self._finalize_staging_database(staging_path)
            return StagedBuildOutcome(CommitState.COMMITTED, value=result)

        try:
            staged = self._lifecycle.initialize(publisher=publisher, build=build)
        except StagedBuildNotCommitted as exc:
            outcome = exc.__cause__
            if isinstance(outcome, WP02FreshInitCommitNotCommitted):
                raise outcome
            raise WP02FreshInitCommitNotCommitted(str(exc)) from exc
        except StagedCommitOutcomeUnknown as exc:
            raise WP02FreshInitCommitOutcomeUnknown(str(exc)) from exc
        except StagedPublicationError as exc:
            raise WP02FreshInitError(str(exc)) from exc
        except StagedLifecycleError as exc:
            raise WP02FreshInitError(str(exc)) from exc
        except Exception as exc:
            raise WP02FreshInitError(f"WP02 staged Fresh Init failed: {exc}") from exc
        if not isinstance(staged.value, WP02FreshInitResult):
            raise WP02FreshInitError("staged Fresh Init publisher returned an invalid result")
        return staged.value

    def _finalize_staging_database(self, staging_path: Path) -> None:
        """Checkpoint WAL and leave a single-file DELETE-journal database.

        Reopen through the infrastructure factory so finalization receives the
        same verified connection PRAGMAs as every other Host database access.
        """
        connection = self._connection_factory.open_rw(staging_path, enable_wal=False)
        try:
            checkpoint = connection.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
            if checkpoint is None or checkpoint[0] != 0:
                raise WP02FreshInitError("WAL checkpoint could not complete without busy readers")
            mode = str(connection.execute("PRAGMA journal_mode=DELETE").fetchone()[0]).lower()
            if mode != "delete":
                raise WP02FreshInitError(
                    f"unable to switch staging database to DELETE journal mode: {mode}"
                )
        finally:
            connection.close()
        for suffix in ("-wal", "-shm", "-journal"):
            if Path(str(staging_path) + suffix).exists():
                raise WP02FreshInitError(f"staging database sidecar remains after finalization: {suffix}")

    def _initialize_in_place(self, database_path: str | Path) -> WP02FreshInitResult:
        profiles = [
            profile for profile in self._manifest.profiles
            if profile.source_schema_kind == "empty/v0"
        ]
        if len(profiles) != 1:
            raise WP02FreshInitRefusedError(
                "WP02 Manifest must contain exactly one empty/v0 Fresh Init profile"
            )
        profile = profiles[0]
        path = Path(database_path)
        try:
            connection = self._connection_factory.open_rw(path, enable_wal=True)
        except Exception as exc:
            raise WP02FreshInitError(f"unable to open WP02 Fresh Init database: {exc}") from exc

        connection_closed = False
        try:
            self._assert_empty(connection)
            connection.execute("BEGIN IMMEDIATE")
            self._assert_empty(connection)

            source_fingerprint = fingerprint_connection(connection)
            if source_fingerprint != profile.source_schema_fingerprint:
                raise WP02FreshInitRefusedError("empty database fingerprint does not match WP02 Manifest")

            installation_id_value = self._id_generator.new_installation_id()
            installation_id = getattr(installation_id_value, "value", None)
            if not isinstance(installation_id, str) or not installation_id:
                raise WP02FreshInitError("IdGenerator returned an invalid InstallationId")
            database_created_at = self._clock.utc_now().value

            current_fingerprint = source_fingerprint
            for version in range(1, len(profile.migrations) + 1):
                entry = profile.migration(version)
                if entry.source_schema_fingerprint != current_fingerprint:
                    raise WP02FreshInitError(
                        f"WP02 v{version:04d} source fingerprint does not match current schema"
                    )
                started_ns = self._clock.monotonic_ns().value
                parameters = {}
                if version == 1:
                    parameters = {
                        "installation_id": installation_id,
                        "database_created_at_utc": database_created_at,
                        "applied_at_utc": self._clock.utc_now().value,
                    }
                elif entry.parameter_names:
                    raise WP02FreshInitError(
                        f"unexpected bound parameters on WP02 Fresh Init v{version:04d}"
                    )
                if set(parameters) != set(entry.parameter_names):
                    raise WP02FreshInitError(
                        f"WP02 v{version:04d} Host parameter contract does not match Manifest"
                    )

                self._execute_artifact(connection, entry, parameters)
                elapsed_ns = self._clock.monotonic_ns().value - started_ns
                if elapsed_ns < 0:
                    raise WP02FreshInitError("monotonic clock moved backwards during Fresh Init")
                applied_at = self._clock.utc_now().value
                self._insert_ledger(
                    connection, entry, current_fingerprint, applied_at, elapsed_ns // 1_000_000
                )
                self._set_user_version(connection, version)
                self._set_schema_format_version(connection, version, applied_at)

                measured_fingerprint = fingerprint_connection(connection)
                if measured_fingerprint != entry.target_schema_fingerprint:
                    raise WP02FreshInitError(
                        f"WP02 v{version:04d} target fingerprint does not match Manifest"
                    )
                self._postflight(connection, profile, version)
                current_fingerprint = measured_fingerprint

            final_version = len(profile.migrations)
            final_fingerprint = profile.migration(final_version).target_schema_fingerprint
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
                    raise WP02FreshInitCommitOutcomeUnknown(
                        "WP02 Fresh Init COMMIT outcome is unknown; read-only inspection could not open database"
                    ) from inspect_error
                try:
                    if self._is_committed_state(inspection, profile, final_version, final_fingerprint):
                        return WP02FreshInitResult(
                            profile.profile_id, final_version, final_fingerprint, installation_id
                        )
                    if self._is_empty_state(inspection, profile):
                        raise WP02FreshInitCommitNotCommitted(
                            "WP02 Fresh Init COMMIT did not persist; database remains empty"
                        ) from commit_error
                    raise WP02FreshInitCommitOutcomeUnknown(
                        "WP02 Fresh Init COMMIT outcome is neither empty nor complete target state"
                    ) from commit_error
                finally:
                    inspection.close()

            return WP02FreshInitResult(
                profile_id=profile.profile_id,
                current_version=final_version,
                schema_fingerprint=final_fingerprint,
                installation_id=installation_id,
            )
        except (WP02FreshInitCommitOutcomeUnknown, WP02FreshInitCommitNotCommitted):
            raise
        except Exception as exc:
            if connection.in_transaction:
                try:
                    connection.execute("ROLLBACK")
                except sqlite3.Error as rollback_error:
                    raise WP02FreshInitError(
                        "WP02 Fresh Init failed and rollback could not be confirmed; preserve database for inspection"
                    ) from rollback_error
            if isinstance(exc, WP02FreshInitError):
                raise
            raise WP02FreshInitError("WP02 Fresh Init failed; whole-database transaction rolled back") from exc
        finally:
            if not connection_closed:
                connection.close()

    @staticmethod
    def _assert_empty(connection: sqlite3.Connection) -> None:
        objects = connection.execute(
            "SELECT type,name FROM sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"
        ).fetchall()
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        if objects or user_version != 0:
            raise WP02FreshInitRefusedError(
                "WP02 Fresh Init only accepts an empty database with user_version=0"
            )

    @staticmethod
    def _execute_artifact(
        connection: sqlite3.Connection,
        entry: WP02MigrationEntry,
        parameters: dict[str, str],
    ) -> None:
        script = entry.artifact_bytes.decode("utf-8", errors="strict")
        pending = ""
        for line in script.splitlines(keepends=True):
            pending += line
            if sqlite3.complete_statement(pending):
                statement = pending.strip()
                if statement:
                    connection.execute(statement, parameters)
                pending = ""
        if pending.strip() and any(
            line.strip() and not line.lstrip().startswith("--")
            for line in pending.splitlines()
        ):
            raise WP02FreshInitError(
                f"WP02 migration v{entry.version:04d} ends with an incomplete SQL statement"
            )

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
            raise WP02FreshInitError("WP02 schema_format_version metadata row is missing or not unique")

    @staticmethod
    def _postflight(
        connection: sqlite3.Connection, profile: WP02SourceProfile, version: int
    ) -> None:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise WP02FreshInitError(f"WP02 integrity_check failed after v{version:04d}: {integrity}")
        quick = connection.execute("PRAGMA quick_check").fetchone()
        if quick != ("ok",):
            raise WP02FreshInitError(f"WP02 quick_check failed after v{version:04d}: {quick}")
        if version >= profile.foreign_key_check_valid_from_version:
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            if violations:
                raise WP02FreshInitError(
                    f"WP02 foreign_key_check returned {len(violations)} violation(s) after v{version:04d}"
                )

    @staticmethod
    def _is_empty_state(connection: sqlite3.Connection, profile: WP02SourceProfile) -> bool:
        objects = connection.execute(
            "SELECT 1 FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL LIMIT 1"
        ).fetchone()
        return (
            objects is None
            and connection.execute("PRAGMA user_version").fetchone()[0] == 0
            and fingerprint_connection(connection) == profile.source_schema_fingerprint
        )

    @staticmethod
    def _is_committed_state(
        connection: sqlite3.Connection,
        profile: WP02SourceProfile,
        final_version: int,
        final_fingerprint: str,
    ) -> bool:
        try:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            ledger = connection.execute(
                "SELECT version,name,checksum_sha256,source_schema FROM schema_migrations ORDER BY version"
            ).fetchall()
            schema_format = connection.execute(
                "SELECT value FROM installation_metadata WHERE key='schema_format_version'"
            ).fetchone()
            integrity = connection.execute("PRAGMA integrity_check").fetchone()
            quick = connection.execute("PRAGMA quick_check").fetchone()
            fk = connection.execute("PRAGMA foreign_key_check").fetchall()
            return (
                version == final_version
                and len(ledger) == final_version
                and all(
                    row[0] == i
                    and row[1] == profile.migration(i).name
                    and row[2] == profile.migration(i).checksum_sha256
                    and row[3] == profile.migration(i).source_schema_fingerprint
                    for i, row in enumerate(ledger, start=1)
                )
                and schema_format == (str(final_version),)
                and fingerprint_connection(connection) == final_fingerprint
                and integrity == ("ok",)
                and quick == ("ok",)
                and not fk
            )
        except sqlite3.Error:
            return False
