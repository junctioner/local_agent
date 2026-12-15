"""Atomic Fresh Init runner for the CLEA v1 candidate database."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from host.clea_host.infrastructure.event_hash import GenesisEvent, create_genesis_event
from host.clea_host.infrastructure.migration_manifest import MigrationEntry, MigrationManifest
from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection
from host.clea_host.infrastructure.sqlite_connection_factory import (
    SQLiteConnectionFactory,
    UnsupportedSQLiteVersionError,
)
from host.clea_host.ports.clock import Clock
from host.clea_host.ports.id_generator import IdGenerator


class FreshInitError(RuntimeError):
    """Base class for Fresh Init failures."""


class FreshInitRefusedError(FreshInitError):
    """Raised when the target database is not a Fresh Empty database."""


class FreshInitCommitOutcomeUnknown(FreshInitError):
    """Raised when persisted state cannot be classified after a COMMIT error."""


class FreshInitCommitNotCommitted(FreshInitError):
    """Raised when post-COMMIT inspection proves the transaction did not persist."""


@dataclass(frozen=True, slots=True)
class FreshInitResult:
    migration_version: int
    schema_fingerprint: str
    installation_id: str
    database_id: str
    genesis_event_id: str


class SQLiteFreshInitRunner:
    """Initialize only an empty database; never import, repair, or overwrite."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        manifest: MigrationManifest,
        id_generator: IdGenerator,
        clock: Clock,
    ) -> None:
        if not isinstance(connection_factory, SQLiteConnectionFactory):
            raise TypeError("connection_factory must be SQLiteConnectionFactory")
        if not isinstance(manifest, MigrationManifest):
            raise TypeError("manifest must be MigrationManifest")
        for method in ("new_event_id", "new_installation_id", "new_database_id"):
            if not callable(getattr(id_generator, method, None)):
                raise TypeError(f"id_generator is missing {method}")
        for method in ("utc_now", "monotonic_ns"):
            if not callable(getattr(clock, method, None)):
                raise TypeError(f"clock is missing {method}")
        self._connection_factory = connection_factory
        self._manifest = manifest
        self._id_generator = id_generator
        self._clock = clock

    def initialize(self, database_path: str | Path) -> FreshInitResult:
        entry = self._manifest.migration(1)
        if (
            entry.name != "v0001"
            or entry.source_schema_kind != "empty/v0"
            or entry.target_schema_kind != "clea/v1"
        ):
            raise FreshInitError("Manifest v1 entry does not match the CLEA Fresh Init contract")
        if tuple(sqlite3.sqlite_version_info) < self._manifest.minimum_sqlite_version:
            raise UnsupportedSQLiteVersionError(
                "linked SQLite runtime is below the Manifest minimum version"
            )

        try:
            connection = self._connection_factory.open_rw(database_path, enable_wal=True)
        except Exception as exc:
            if isinstance(exc, UnsupportedSQLiteVersionError):
                raise
            raise FreshInitError(f"unable to open Fresh Init database: {exc}") from exc

        transaction_started = False
        connection_closed = False
        try:
            self._assert_fresh_empty(connection)
            source_fingerprint = fingerprint_connection(connection)
            if source_fingerprint != entry.source_schema_fingerprint:
                raise FreshInitRefusedError("Fresh Empty source fingerprint does not match Manifest")

            connection.execute("BEGIN IMMEDIATE")
            transaction_started = True

            # Recheck under the writer reservation to close the preflight race.
            self._assert_fresh_empty(connection)
            locked_source_fingerprint = fingerprint_connection(connection)
            if locked_source_fingerprint != source_fingerprint:
                raise FreshInitRefusedError("database changed between Fresh Init preflight and lock")
            if locked_source_fingerprint != entry.source_schema_fingerprint:
                raise FreshInitRefusedError("locked source fingerprint does not match Manifest")

            started_ns = self._clock.monotonic_ns().value
            self._execute_ddl(connection, entry)
            self._after_ddl(connection)

            genesis_timestamp = self._clock.utc_now()
            genesis = create_genesis_event(
                event_id=self._id_generator.new_event_id(),
                installation_id=self._id_generator.new_installation_id(),
                database_id=self._id_generator.new_database_id(),
                timestamp_utc=genesis_timestamp,
            )
            self._insert_genesis(connection, genesis)
            self._after_genesis(connection, genesis)

            self._insert_metadata(connection, genesis)
            self._after_metadata(connection, genesis)

            elapsed_ns = self._clock.monotonic_ns().value - started_ns
            if elapsed_ns < 0:
                raise FreshInitError("monotonic clock moved backwards during Fresh Init")
            execution_ms = elapsed_ns // 1_000_000
            applied_at = self._clock.utc_now().value
            self._insert_ledger(connection, entry, source_fingerprint, applied_at, execution_ms)
            self._after_ledger(connection)

            self._set_user_version(connection, entry.version)
            self._after_user_version(connection)

            self._verify_precommit(connection, entry, genesis, source_fingerprint)
            self._before_commit(connection)

            try:
                connection.execute("COMMIT")
                transaction_started = False
            except sqlite3.Error as exc:
                try:
                    connection.close()
                finally:
                    connection_closed = True
                try:
                    inspection = self._connection_factory.open_ro(database_path)
                except Exception as inspect_error:
                    raise FreshInitCommitOutcomeUnknown(
                        "Fresh Init COMMIT outcome is unknown; read-only inspection could not open the database"
                    ) from inspect_error
                try:
                    if self._is_fresh_empty(inspection):
                        raise FreshInitCommitNotCommitted(
                            "Fresh Init COMMIT did not persist; database remains Fresh Empty and may be retried explicitly"
                        ) from exc
                    try:
                        self._verify_precommit(
                            inspection, entry, genesis, source_fingerprint
                        )
                    except Exception as verify_error:
                        raise FreshInitCommitOutcomeUnknown(
                            "Fresh Init COMMIT outcome is unknown; persisted database is neither Fresh Empty nor fully initialized"
                        ) from verify_error
                    transaction_started = False
                    return FreshInitResult(
                        migration_version=entry.version,
                        schema_fingerprint=entry.target_schema_fingerprint,
                        installation_id=self._id_generator_value(genesis, "installation_id"),
                        database_id=self._id_generator_value(genesis, "database_id"),
                        genesis_event_id=genesis.event_id,
                    )
                finally:
                    inspection.close()

            return FreshInitResult(
                migration_version=entry.version,
                schema_fingerprint=entry.target_schema_fingerprint,
                installation_id=self._id_generator_value(genesis, "installation_id"),
                database_id=self._id_generator_value(genesis, "database_id"),
                genesis_event_id=genesis.event_id,
            )
        except (FreshInitCommitOutcomeUnknown, FreshInitCommitNotCommitted):
            raise
        except FreshInitRefusedError:
            raise
        except Exception as exc:
            if transaction_started and connection.in_transaction:
                try:
                    connection.execute("ROLLBACK")
                except sqlite3.Error as rollback_error:
                    raise FreshInitError(
                        "Fresh Init failed and rollback could not be confirmed; preserve database for inspection"
                    ) from rollback_error
            if isinstance(exc, FreshInitError):
                raise
            raise FreshInitError("Fresh Init failed; transaction rolled back") from exc
        finally:
            if not connection_closed:
                connection.close()

    @staticmethod
    def _id_generator_value(genesis: GenesisEvent, field: str) -> str:
        # IDs are embedded in the Genesis payload; decode the canonical payload
        # rather than maintaining a second mutable copy of generated identity.
        import json

        payload = json.loads(genesis.payload_json)
        return payload[field]

    @staticmethod
    def _is_fresh_empty(connection: sqlite3.Connection) -> bool:
        user_objects = connection.execute(
            "SELECT type, name FROM sqlite_schema "
            "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL "
            "ORDER BY type, name"
        ).fetchall()
        user_version = connection.execute("PRAGMA user_version").fetchone()[0]
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        return (
            not user_objects
            and user_version == 0
            and integrity == ("ok",)
            and not foreign_key_violations
        )

    @staticmethod
    def _assert_fresh_empty(connection: sqlite3.Connection) -> None:
        if not SQLiteFreshInitRunner._is_fresh_empty(connection):
            raise FreshInitRefusedError(
                "Fresh Init accepts only an empty database with no user schema objects and user_version=0"
            )

    @staticmethod
    def _execute_ddl(connection: sqlite3.Connection, entry: MigrationEntry) -> None:
        try:
            script = entry.artifact_bytes.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise FreshInitError("Manifest migration artifact is not valid UTF-8") from exc
        pending = ""
        for line in script.splitlines(keepends=True):
            pending += line
            if sqlite3.complete_statement(pending):
                statement = pending.strip()
                if statement:
                    connection.execute(statement)
                pending = ""
        if pending.strip():
            raise FreshInitError("candidate v0001.sql ends with an incomplete SQL statement")

    @staticmethod
    def _insert_genesis(connection: sqlite3.Connection, genesis: GenesisEvent) -> None:
        connection.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,
                aggregate_type,aggregate_id,task_id,attempt_id,
                correlation_id,causation_event_id,occurred_at_utc,
                recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            genesis.insert_values(),
        )

    @staticmethod
    def _insert_metadata(connection: sqlite3.Connection, genesis: GenesisEvent) -> None:
        payload = json.loads(genesis.payload_json)
        connection.execute(
            """INSERT INTO installation_metadata (
                singleton_id,installation_id,database_id,created_at_utc,
                last_event_sequence,last_event_hash,baseline_id,metadata_version
            ) VALUES (1,?,?,?,?,?,?,1)""",
            (
                payload["installation_id"],
                payload["database_id"],
                genesis.occurred_at_utc,
                1,
                genesis.event_hash,
                "clea-v1",
            ),
        )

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
        if type(version) is not int or version < 1:
            raise FreshInitError("user_version must be a positive integer")
        connection.execute(f"PRAGMA user_version={version}")

    @staticmethod
    def _verify_precommit(
        connection: sqlite3.Connection,
        entry: MigrationEntry,
        genesis: GenesisEvent,
        source_fingerprint: str,
    ) -> None:
        if fingerprint_connection(connection) != entry.target_schema_fingerprint:
            raise FreshInitError("target Schema Fingerprint does not match Manifest")
        if connection.execute("PRAGMA user_version").fetchone()[0] != entry.version:
            raise FreshInitError("user_version does not match Fresh Init Manifest version")

        ledger = connection.execute(
            "SELECT version,name,checksum_sha256,source_schema FROM schema_migrations"
        ).fetchall()
        if ledger != [(
            entry.version,
            entry.name,
            entry.checksum_sha256,
            source_fingerprint,
        )]:
            raise FreshInitError("Fresh Init Ledger row does not match Manifest")

        event = connection.execute(
            "SELECT event_sequence,event_id,event_type,event_hash FROM events"
        ).fetchall()
        if event != [(1, genesis.event_id, "SYSTEM_GENESIS", genesis.event_hash)]:
            raise FreshInitError("Genesis event row does not match the generated event")

        metadata = connection.execute(
            "SELECT installation_id,database_id,created_at_utc,last_event_sequence,"
            "last_event_hash,baseline_id,metadata_version FROM installation_metadata"
        ).fetchall()
        payload = json.loads(genesis.payload_json)
        expected_metadata = [(
            payload["installation_id"],
            payload["database_id"],
            genesis.occurred_at_utc,
            1,
            genesis.event_hash,
            "clea-v1",
            1,
        )]
        if metadata != expected_metadata:
            raise FreshInitError("installation_metadata does not match Genesis checkpoint")

        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if integrity != ("ok",):
            raise FreshInitError(f"integrity_check failed: {integrity}")
        foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_violations:
            raise FreshInitError(
                f"foreign_key_check failed with {len(foreign_key_violations)} violation(s)"
            )

    @staticmethod
    def _after_ddl(connection: sqlite3.Connection) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""

    @staticmethod
    def _after_genesis(connection: sqlite3.Connection, genesis: GenesisEvent) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""

    @staticmethod
    def _after_metadata(connection: sqlite3.Connection, genesis: GenesisEvent) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""

    @staticmethod
    def _after_ledger(connection: sqlite3.Connection) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""

    @staticmethod
    def _after_user_version(connection: sqlite3.Connection) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""

    @staticmethod
    def _before_commit(connection: sqlite3.Connection) -> None:
        """Protected stage boundary for deterministic failure-injection tests."""
