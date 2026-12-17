"""SQLite connection factory with explicit open modes and fail-closed PRAGMA checks."""
from pathlib import Path
import sqlite3

MINIMUM_SQLITE_VERSION = (3, 37, 0)


class SQLiteConnectionError(RuntimeError):
    """Raised when a SQLite database cannot be opened safely."""


class SQLiteConnectionFactory:
    """Create SQLite connections; never silently create a missing existing database."""

    def __init__(self, *, timeout_seconds: float = 5.0):
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self._timeout_seconds = float(timeout_seconds)

    @staticmethod
    def _check_runtime() -> None:
        if sqlite3.sqlite_version_info < MINIMUM_SQLITE_VERSION:
            raise SQLiteConnectionError(
                "SQLite runtime 3.37.0 or newer is required"
            )

    @staticmethod
    def _checked_path(path: str | Path, *, must_exist: bool) -> Path:
        candidate = Path(path).expanduser()
        if candidate.is_symlink():
            raise SQLiteConnectionError("database path must not be a symbolic link")
        if must_exist:
            try:
                resolved = candidate.resolve(strict=True)
            except OSError as exc:
                raise SQLiteConnectionError("database file does not exist") from exc
            if not resolved.is_file():
                raise SQLiteConnectionError("database path is not a regular file")
            return resolved
        try:
            parent = candidate.parent.resolve(strict=True)
        except OSError as exc:
            raise SQLiteConnectionError("database parent directory does not exist") from exc
        if not parent.is_dir():
            raise SQLiteConnectionError("database parent is not a directory")
        candidate = parent / candidate.name
        if candidate.exists():
            raise SQLiteConnectionError("database already exists; refusing overwrite")
        return candidate

    def _connect(self, path: Path, mode: str) -> sqlite3.Connection:
        uri = path.as_uri() + "?mode=" + mode
        try:
            connection = sqlite3.connect(
                uri,
                uri=True,
                timeout=self._timeout_seconds,
                isolation_level=None,
                check_same_thread=True,
            )
            connection.row_factory = sqlite3.Row
            return connection
        except (OSError, sqlite3.Error) as exc:
            raise SQLiteConnectionError("unable to open SQLite database") from exc

    @staticmethod
    def _configure_common(connection: sqlite3.Connection) -> None:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA trusted_schema = OFF")
        connection.execute("PRAGMA recursive_triggers = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        connection.execute("PRAGMA synchronous = FULL")
        checks = {
            "foreign_keys": 1,
            "trusted_schema": 0,
            "recursive_triggers": 1,
            "busy_timeout": 5000,
            "synchronous": 2,
        }
        for pragma, expected in checks.items():
            actual = connection.execute(f"PRAGMA {pragma}").fetchone()[0]
            if actual != expected:
                raise SQLiteConnectionError(f"SQLite PRAGMA check failed: {pragma}")

    @staticmethod
    def _require_wal(connection: sqlite3.Connection) -> None:
        mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
        if str(mode).lower() != "wal":
            raise SQLiteConnectionError("database journal_mode must be WAL")

    def create_new_for_initialization(self, path: str | Path) -> sqlite3.Connection:
        """Create a database only when explicitly requested by fresh-install bootstrap."""
        self._check_runtime()
        target = self._checked_path(path, must_exist=False)
        connection = self._connect(target, "rwc")
        try:
            mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise SQLiteConnectionError("SQLite WAL mode is unavailable")
            connection.execute("PRAGMA wal_autocheckpoint = 1000")
            self._configure_common(connection)
            self._require_wal(connection)
            return connection
        except Exception:
            connection.close()
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def open_read_write_existing(self, path: str | Path) -> sqlite3.Connection:
        """Open an existing database; mode=rw prevents accidental empty-file creation."""
        self._check_runtime()
        target = self._checked_path(path, must_exist=True)
        connection = self._connect(target, "rw")
        try:
            connection.execute("PRAGMA wal_autocheckpoint = 1000")
            self._configure_common(connection)
            self._require_wal(connection)
            return connection
        except Exception:
            connection.close()
            raise

    def open_read_only(self, path: str | Path) -> sqlite3.Connection:
        """Open an existing database read-only and enable SQLite query_only mode."""
        self._check_runtime()
        target = self._checked_path(path, must_exist=True)
        connection = self._connect(target, "ro")
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA trusted_schema = OFF")
            connection.execute("PRAGMA recursive_triggers = ON")
            connection.execute("PRAGMA busy_timeout = 5000")
            connection.execute("PRAGMA query_only = ON")
            self._require_wal(connection)
            if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
                raise SQLiteConnectionError("read-only query_only check failed")
            if connection.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
                raise SQLiteConnectionError("read-only foreign_keys check failed")
            return connection
        except Exception:
            connection.close()
            raise
