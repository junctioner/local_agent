"""Production SQLite connection initialization for CLEA.

The factory configures and verifies every connection before returning it. It
never initializes schema or runs migrations.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import TypeAlias

PathLike: TypeAlias = str | Path

MINIMUM_SQLITE_VERSION = (3, 37, 0)
DEFAULT_BUSY_TIMEOUT_MS = 5000

_EXPECTED_PRAGMAS = {
    "foreign_keys": 1,
    "busy_timeout": DEFAULT_BUSY_TIMEOUT_MS,
    "trusted_schema": 0,
    "recursive_triggers": 1,
    "synchronous": 2,  # SQLite's numeric value for FULL.
}


class SQLiteInfrastructureError(RuntimeError):
    """Base class for deterministic SQLite infrastructure failures."""


class UnsupportedSQLiteVersionError(SQLiteInfrastructureError):
    """Raised when the linked SQLite runtime is below the supported minimum."""


class ConnectionConfigurationError(SQLiteInfrastructureError):
    """Raised when a connection cannot be configured and verified safely."""


class SQLiteConnectionFactory:
    """Open configured SQLite connections; no schema or migration side effects."""

    def __init__(
        self,
        *,
        busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
        minimum_sqlite_version: tuple[int, int, int] = MINIMUM_SQLITE_VERSION,
    ) -> None:
        if type(busy_timeout_ms) is not int or busy_timeout_ms < 0:
            raise ValueError("busy_timeout_ms must be a non-negative integer")
        if (
            type(minimum_sqlite_version) is not tuple
            or len(minimum_sqlite_version) != 3
            or any(type(part) is not int or part < 0 for part in minimum_sqlite_version)
        ):
            raise ValueError("minimum_sqlite_version must be a three-part non-negative tuple")
        self._busy_timeout_ms = busy_timeout_ms
        self._minimum_sqlite_version = minimum_sqlite_version

    def _assert_supported_runtime(self) -> None:
        actual = tuple(sqlite3.sqlite_version_info)
        if actual < self._minimum_sqlite_version:
            minimum = ".".join(str(part) for part in self._minimum_sqlite_version)
            found = sqlite3.sqlite_version
            raise UnsupportedSQLiteVersionError(
                f"SQLite >= {minimum} is required; linked runtime is {found}"
            )

    @staticmethod
    def _pragma_scalar(connection: sqlite3.Connection, name: str) -> int | str:
        # Names are private constants at call sites, never caller-supplied SQL.
        row = connection.execute(f"PRAGMA {name}").fetchone()
        if row is None:
            raise ConnectionConfigurationError(f"PRAGMA {name} returned no row")
        return row[0]

    def open_rw(self, path: PathLike, *, enable_wal: bool = False) -> sqlite3.Connection:
        """Open a read/write connection and optionally initialize persistent WAL mode."""
        self._assert_supported_runtime()
        try:
            connection = sqlite3.connect(
                str(Path(path)),
                timeout=self._busy_timeout_ms / 1000,
                isolation_level=None,
            )
        except sqlite3.Error as exc:
            raise ConnectionConfigurationError(f"unable to open read/write database: {exc}") from exc
        return self._configure_and_verify(connection, enable_wal=enable_wal)

    def open_ro(self, path: PathLike) -> sqlite3.Connection:
        """Open an existing database in SQLite URI read-only mode."""
        self._assert_supported_runtime()
        database_uri = Path(path).resolve().as_uri() + "?mode=ro"
        try:
            connection = sqlite3.connect(
                database_uri,
                uri=True,
                timeout=self._busy_timeout_ms / 1000,
                isolation_level=None,
            )
        except sqlite3.Error as exc:
            raise ConnectionConfigurationError(f"unable to open read-only database: {exc}") from exc
        return self._configure_and_verify(connection, enable_wal=False)

    def _configure_and_verify(
        self,
        connection: sqlite3.Connection,
        *,
        enable_wal: bool,
    ) -> sqlite3.Connection:
        try:
            if connection.in_transaction:
                raise ConnectionConfigurationError(
                    "connection configuration must complete before any transaction"
                )

            if enable_wal:
                mode = str(
                    connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
                ).lower()
                if mode != "wal":
                    raise ConnectionConfigurationError(
                        f"journal_mode verification failed: expected wal, got {mode}"
                    )

            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute(f"PRAGMA busy_timeout={self._busy_timeout_ms}")
            connection.execute("PRAGMA trusted_schema=OFF")
            connection.execute("PRAGMA recursive_triggers=ON")
            connection.execute("PRAGMA synchronous=FULL")

            expected = dict(_EXPECTED_PRAGMAS)
            expected["busy_timeout"] = self._busy_timeout_ms
            for name, wanted in expected.items():
                actual = self._pragma_scalar(connection, name)
                if actual != wanted:
                    raise ConnectionConfigurationError(
                        f"PRAGMA {name} mismatch: expected {wanted}, got {actual}"
                    )

            if enable_wal:
                mode = str(self._pragma_scalar(connection, "journal_mode")).lower()
                if mode != "wal":
                    raise ConnectionConfigurationError(
                        f"journal_mode did not remain WAL: got {mode}"
                    )
            return connection
        except Exception as exc:
            try:
                connection.close()
            except Exception:
                pass
            if isinstance(exc, ConnectionConfigurationError):
                raise
            raise ConnectionConfigurationError(
                f"connection configuration failed closed: {exc}"
            ) from exc
