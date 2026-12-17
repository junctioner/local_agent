"""Read-only compatibility reader for result reports in the legacy host database.

This adapter is intentionally separate from TaskStore: it cannot create tables,
write reports, submit tasks, or access the current-schema database.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any
from urllib.parse import quote

MAX_LEGACY_RESULT_BYTES = 48 * 1024


class LegacyResultReadError(RuntimeError):
    """A legacy result report could not be read safely."""


class LegacyTaskResultReader:
    """Read bounded, explicitly unverified reports from a legacy SQLite file."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path).expanduser()

    def get_result(self, task_id: str) -> dict[str, Any]:
        path = self.database_path
        if path.is_symlink():
            raise LegacyResultReadError("legacy result database path must not be a symbolic link")
        if not path.is_file():
            return {"found": False, "task_id": task_id, "execution_enabled": False}

        uri = "file:" + quote(str(path.resolve()).replace("\\", "/"), safe="/:") + "?mode=ro"
        connection = None
        try:
            connection = sqlite3.connect(uri, uri=True, timeout=5)
            connection.execute("PRAGMA query_only = ON")
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='task_results'"
            ).fetchone()
            if table is None:
                return {"found": False, "task_id": task_id, "execution_enabled": False}
            row = connection.execute(
                "SELECT result_json, result_sha256, recorded_at FROM task_results WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        except sqlite3.Error as exc:
            raise LegacyResultReadError("legacy result database could not be queried") from exc
        finally:
            if connection is not None:
                connection.close()

        if row is None:
            return {"found": False, "task_id": task_id, "execution_enabled": False}
        raw = row[0]
        if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_LEGACY_RESULT_BYTES:
            raise LegacyResultReadError("legacy result report exceeds the read limit")
        try:
            result = json.loads(raw)
        except (TypeError, ValueError, UnicodeError) as exc:
            raise LegacyResultReadError("legacy result report is invalid JSON") from exc
        if not isinstance(result, dict):
            raise LegacyResultReadError("legacy result report must be a JSON object")
        return {
            "found": True,
            "task_id": task_id,
            "result": result,
            "result_sha256": row[1],
            "recorded_at": row[2],
            "execution_verified": False,
            "execution_enabled": False,
        }
