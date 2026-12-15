"""Top-level CLEA SQLite database state classification and bootstrap orchestration."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from host.clea_host.infrastructure.migration_manifest import MigrationManifest
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import (
    FreshInitRefusedError,
    SQLiteFreshInitRunner,
)
from host.clea_host.infrastructure.sqlite_migration_runner import (
    DatabaseStateMismatchError,
    MigrationRunResult,
    SQLiteMigrationRunner,
)
from host.clea_host.ports.clock import Clock
from host.clea_host.ports.id_generator import IdGenerator


class DatabaseLifecycleError(RuntimeError):
    """Raised when a database cannot be safely classified for startup."""


@dataclass(frozen=True, slots=True)
class DatabaseLifecycleResult:
    action: Literal["fresh_initialized", "upgraded", "already_current"]
    current_version: int
    applied_versions: tuple[int, ...]
    schema_fingerprint: str
    installation_id: str | None = None
    database_id: str | None = None
    genesis_event_id: str | None = None


class SQLiteDatabaseLifecycle:
    """Select Fresh Init or MigrationRunner from a fail-closed state inspection."""

    def __init__(
        self,
        *,
        connection_factory: SQLiteConnectionFactory,
        manifest: MigrationManifest,
        id_generator: IdGenerator,
        clock: Clock,
    ) -> None:
        self._factory = connection_factory
        self._fresh_init = SQLiteFreshInitRunner(
            connection_factory=connection_factory,
            manifest=manifest,
            id_generator=id_generator,
            clock=clock,
        )
        self._migrations = SQLiteMigrationRunner(
            connection_factory=connection_factory,
            manifest=manifest,
            clock=clock,
        )

    def initialize_or_upgrade(self, database_path: str | Path) -> DatabaseLifecycleResult:
        path = Path(database_path)
        # A single reclassification is permitted for a competing initializer or
        # migrator. It is not a repair/replay loop.
        for attempt in range(2):
            state = self._classify(path)
            if state == "fresh":
                try:
                    result = self._fresh_init.initialize(path)
                    return DatabaseLifecycleResult(
                        action="fresh_initialized",
                        current_version=result.migration_version,
                        applied_versions=(result.migration_version,),
                        schema_fingerprint=result.schema_fingerprint,
                        installation_id=result.installation_id,
                        database_id=result.database_id,
                        genesis_event_id=result.genesis_event_id,
                    )
                except FreshInitRefusedError:
                    if attempt == 0:
                        continue
                    raise
            try:
                result = self._migrations.migrate_to_latest(path)
            except DatabaseStateMismatchError:
                if attempt == 0:
                    continue
                raise
            return DatabaseLifecycleResult(
                action="upgraded" if result.applied_versions else "already_current",
                current_version=result.current_version,
                applied_versions=result.applied_versions,
                schema_fingerprint=result.schema_fingerprint,
            )
        raise DatabaseLifecycleError("database state changed repeatedly during startup classification")

    def _classify(self, path: Path) -> Literal["fresh", "initialized"]:
        if path.is_symlink():
            raise DatabaseLifecycleError("database path must not be a symbolic link")
        if not path.exists():
            return "fresh"
        if not path.is_file():
            raise DatabaseLifecycleError("database path must be a regular file, not a symlink or directory")
        try:
            if path.stat().st_size == 0:
                return "fresh"
        except OSError as exc:
            raise DatabaseLifecycleError(f"unable to inspect database file: {exc}") from exc

        try:
            connection = self._factory.open_ro(path)
        except Exception as exc:
            raise DatabaseLifecycleError("existing database cannot be opened safely") from exc
        try:
            objects = connection.execute(
                "SELECT type,name FROM sqlite_schema "
                "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL "
                "ORDER BY type,name"
            ).fetchall()
            user_version = connection.execute("PRAGMA user_version").fetchone()[0]
            has_ledger = any(
                kind == "table" and name == "schema_migrations"
                for kind, name in objects
            )
            if not objects and user_version == 0:
                integrity = connection.execute("PRAGMA integrity_check").fetchone()
                foreign_key_violations = connection.execute("PRAGMA foreign_key_check").fetchall()
                if integrity != ("ok",) or foreign_key_violations:
                    raise DatabaseLifecycleError(
                        "empty-looking database failed integrity/foreign-key checks"
                    )
                return "fresh"
            if has_ledger:
                return "initialized"
            raise DatabaseLifecycleError(
                "non-empty database has no CLEA migration Ledger; refusing initialization or import"
            )
        except sqlite3.Error as exc:
            raise DatabaseLifecycleError("database schema state cannot be read safely") from exc
        finally:
            connection.close()
