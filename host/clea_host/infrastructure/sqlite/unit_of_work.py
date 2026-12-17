"""SQLite Unit of Work adapters with explicit transaction ownership."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

from .connection_factory import SQLiteConnectionError, SQLiteConnectionFactory


class SQLiteUnitOfWorkError(RuntimeError):
    """Raised when a SQLite unit-of-work lifecycle operation fails."""


class _ConnectionScope:
    def __init__(self, connection: sqlite3.Connection):
        self._connection = connection
        self._entered = False
        self._closed = False

    @property
    def _db(self) -> sqlite3.Connection:
        if not self._entered or self._closed:
            raise SQLiteUnitOfWorkError("unit of work is not active")
        return self._connection

    def _enter(self, begin_sql: str):
        if self._entered:
            raise SQLiteUnitOfWorkError("unit of work cannot be entered more than once")
        self._entered = True
        try:
            self._connection.execute(begin_sql)
        except sqlite3.Error as exc:
            self._close()
            raise SQLiteUnitOfWorkError("unable to begin SQLite transaction") from exc
        return self

    def _close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                self._connection.close()
            except sqlite3.Error as exc:
                raise SQLiteUnitOfWorkError("unable to close SQLite connection") from exc

    def _rollback_if_active(self) -> None:
        if self._closed:
            return
        try:
            if self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
        except sqlite3.Error as exc:
            raise SQLiteUnitOfWorkError("SQLite rollback failed") from exc

    def __exit__(self, exc_type, exc, traceback) -> bool:
        try:
            self._rollback_if_active()
        finally:
            self._close()
        return False


class SQLiteUnitOfWork(_ConnectionScope):
    """One write transaction and one shared connection for all repositories."""

    def __init__(self, connection: sqlite3.Connection):
        super().__init__(connection)
        self._committed = False
        self._commit_outcome_unknown = False

    def __enter__(self) -> "SQLiteUnitOfWork":
        return self._enter("BEGIN IMMEDIATE")

    def commit(self) -> None:
        if self._committed or self._commit_outcome_unknown:
            raise SQLiteUnitOfWorkError("unit of work is no longer committable")
        connection = self._db
        if not connection.in_transaction:
            raise SQLiteUnitOfWorkError("write transaction is not active")
        try:
            connection.execute("COMMIT")
        except sqlite3.Error as exc:
            # A failed COMMIT can have an uncertain durable outcome. Never retry here.
            self._commit_outcome_unknown = True
            raise SQLiteUnitOfWorkError("SQLite commit outcome is unknown") from exc
        self._committed = True

    def rollback(self) -> None:
        if self._committed or self._commit_outcome_unknown:
            raise SQLiteUnitOfWorkError("unit of work cannot be rolled back after commit attempt")
        self._rollback_if_active()


class SQLiteReadOnlyUnitOfWork(_ConnectionScope):
    """Read-only snapshot scope; deliberately exposes no commit or mutation API."""

    def __enter__(self) -> "SQLiteReadOnlyUnitOfWork":
        return self._enter("BEGIN")


class SQLiteUnitOfWorkFactory:
    def __init__(
        self,
        database_path: str | Path,
        connection_factory: Optional[SQLiteConnectionFactory] = None,
    ):
        self._database_path = Path(database_path)
        self._connections = connection_factory or SQLiteConnectionFactory()

    def __call__(self) -> SQLiteUnitOfWork:
        try:
            connection = self._connections.open_read_write_existing(self._database_path)
        except SQLiteConnectionError:
            raise
        return SQLiteUnitOfWork(connection)


class SQLiteReadOnlyUnitOfWorkFactory:
    def __init__(
        self,
        database_path: str | Path,
        connection_factory: Optional[SQLiteConnectionFactory] = None,
    ):
        self._database_path = Path(database_path)
        self._connections = connection_factory or SQLiteConnectionFactory()

    def __call__(self) -> SQLiteReadOnlyUnitOfWork:
        try:
            connection = self._connections.open_read_only(self._database_path)
        except SQLiteConnectionError:
            raise
        return SQLiteReadOnlyUnitOfWork(connection)
