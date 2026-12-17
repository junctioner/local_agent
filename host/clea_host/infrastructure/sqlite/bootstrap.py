"""Fresh-install-only SQLite schema bootstrap; no upgrade or migration path."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid
from importlib import resources

from .connection_factory import SQLiteConnectionError, SQLiteConnectionFactory

GENESIS_VERSION = "clea-audit-genesis-v1"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"
CANONICALIZATION_VERSION = "clea-event-jcs-v1"
HASH_ALGORITHM_VERSION = "clea-event-hash-v1"
SCHEMA_FORMAT_VERSION = "clea-current-v1"
HASH_PROFILE_KEY = "audit_hash_profile_range:00000000000000000001"


class SQLiteBootstrapError(RuntimeError):
    """Raised when a new database cannot be initialized safely."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _statements(script: str):
    statement = ""
    for line in script.splitlines():
        statement += line + "\n"
        if sqlite3.complete_statement(statement):
            candidate = statement.strip()
            if candidate:
                yield candidate
            statement = ""
    if statement.strip():
        raise SQLiteBootstrapError("current schema SQL contains an incomplete statement")


class SQLiteFreshInstallBootstrap:
    """Create the complete current schema in a database file that does not yet exist."""

    def __init__(
        self,
        connection_factory: SQLiteConnectionFactory | None = None,
        *,
        schema_sql: str | None = None,
    ):
        self._factory = connection_factory or SQLiteConnectionFactory()
        self._schema_sql = schema_sql

    def _load_schema(self) -> str:
        if self._schema_sql is not None:
            return self._schema_sql
        return (
            resources.files("host.clea_host.infrastructure.sqlite")
            .joinpath("current_schema.sql")
            .read_text(encoding="utf-8")
        )

    def initialize(self, path: str | Path) -> dict[str, str]:
        target = Path(path).expanduser()
        if target.exists() or target.is_symlink():
            raise SQLiteBootstrapError("fresh-install target already exists")
        now = _utc_now()
        installation_id = "inst_" + uuid.uuid4().hex
        profile = json.dumps(
            {
                "start_sequence": 1,
                "canonicalization_version": CANONICALIZATION_VERSION,
                "hash_algorithm_version": HASH_ALGORITHM_VERSION,
            },
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        metadata = {
            "installation_id": installation_id,
            "database_created_at_utc": now,
            "schema_format_version": SCHEMA_FORMAT_VERSION,
            "last_event_sequence": "0",
            "last_event_hash": GENESIS_HASH,
            "genesis_version": GENESIS_VERSION,
            "canonicalization_version": CANONICALIZATION_VERSION,
            "hash_algorithm_version": HASH_ALGORITHM_VERSION,
            HASH_PROFILE_KEY: profile,
        }
        connection = None
        try:
            connection = self._factory.create_new_for_initialization(target)
            connection.execute("BEGIN IMMEDIATE")
            for statement in _statements(self._load_schema()):
                connection.execute(statement)
            connection.executemany(
                "INSERT INTO installation_metadata(key, value, updated_at_utc) VALUES (?, ?, ?)",
                [(key, value, now) for key, value in metadata.items()],
            )
            violations = connection.execute("PRAGMA foreign_key_check").fetchall()
            if violations:
                raise SQLiteBootstrapError("fresh schema foreign-key check failed")
            integrity = connection.execute("PRAGMA quick_check").fetchone()[0]
            if integrity != "ok":
                raise SQLiteBootstrapError("fresh schema integrity check failed")
            connection.commit()
            return metadata
        except Exception as exc:
            if connection is not None:
                try:
                    if connection.in_transaction:
                        connection.rollback()
                finally:
                    connection.close()
            for suffix in ("", "-wal", "-shm"):
                try:
                    Path(str(target) + suffix).unlink(missing_ok=True)
                except OSError:
                    pass
            if isinstance(exc, (SQLiteBootstrapError, SQLiteConnectionError)):
                raise
            raise SQLiteBootstrapError("fresh-install initialization failed") from exc
        finally:
            if connection is not None:
                try:
                    connection.close()
                except sqlite3.Error:
                    pass
