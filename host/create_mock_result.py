#!/usr/bin/env python3
"""Create a bounded synthetic result for one explicitly marked CLEA test task.

This utility is invoked manually by the local user. It is not exposed through
Native Messaging, the extension, a webpage, or the task protocol.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

try:
    from .clea_native_host import TaskStore, default_database_path, validate_task
except ImportError:  # Direct execution: py -3 host/create_mock_result.py
    from clea_native_host import TaskStore, default_database_path, validate_task


MOCK_TASK_PREFIX = "clea-mock-"
MOCK_TITLE = "[MOCK ONLY] CLEA M2.6 controlled result test"
MOCK_PARAMETERS = {"scenario": "completed"}


class MockResultError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _read_registered_task(database_path: Path, task_id: str) -> dict[str, Any]:
    if not database_path.is_file():
        raise MockResultError("TASK_DATABASE_NOT_FOUND", "CLEA task database does not exist")
    uri = database_path.resolve().as_uri() + "?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True, timeout=5)
        try:
            row = connection.execute(
                "SELECT payload_json FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
        finally:
            connection.close()
    except sqlite3.Error:
        raise MockResultError("TASK_DATABASE_UNAVAILABLE", "CLEA task database could not be read")
    if row is None:
        raise MockResultError("TASK_NOT_FOUND", "The specified task is not registered in CLEA")
    try:
        task = json.loads(row[0])
    except (TypeError, json.JSONDecodeError):
        raise MockResultError("TASK_RECORD_INVALID", "The stored task record is invalid")
    if not isinstance(task, dict):
        raise MockResultError("TASK_RECORD_INVALID", "The stored task record is invalid")
    return task


def create_mock_result(task_id: str, database_path: str | Path | None = None) -> dict[str, Any]:
    """Record a deterministic mock result for a narrowly defined registered task."""
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
        raise MockResultError("TASK_ID_INVALID", "Task ID format is invalid")
    if not task_id.startswith(MOCK_TASK_PREFIX):
        raise MockResultError("MOCK_TASK_ID_REQUIRED", "Only clea-mock-* task IDs are eligible")

    path = Path(database_path) if database_path is not None else default_database_path()
    task = _read_registered_task(path, task_id)
    valid, _, _ = validate_task(task)
    expected_fields = {
        "protocol", "version", "task_id", "task_type", "title", "executor",
        "action", "parameters", "confirmation", "result_mode",
    }
    eligible = (
        valid
        and set(task) == expected_fields
        and task.get("protocol") == "CLEA"
        and task.get("version") == "1.0"
        and task.get("task_id") == task_id
        and task.get("task_type") == "data"
        and task.get("executor") == "data"
        and task.get("title") == MOCK_TITLE
        and task.get("action") == "mock_result_test"
        and task.get("parameters") == MOCK_PARAMETERS
        and task.get("confirmation") == "required"
        and task.get("result_mode") == "draft"
    )
    if not eligible:
        raise MockResultError(
            "MOCK_TASK_NOT_ELIGIBLE",
            "Task does not match the exact CLEA M2.6 mock-only test shape",
        )

    result_id = "clea-mock-result-" + hashlib.sha256(task_id.encode("utf-8")).hexdigest()[:16]
    report = {
        "task_id": task_id,
        "result_id": result_id,
        "outcome": "completed",
        "summary": "[MOCK ONLY] Synthetic completion; no local command was executed.",
        "output": (
            "[MOCK ONLY] CLEA M2.6 result pipeline test.\n"
            f"Task ID: {task_id}\n"
            "No Git, Shell, PowerShell, filesystem, or network action was executed."
        ),
        "error": "",
        "result_kind": "mock",
    }

    store = TaskStore.__new__(TaskStore)
    store.database_path = path
    recorded = store.record_result(report)
    if not recorded.get("accepted"):
        raise MockResultError(recorded.get("code", "MOCK_RESULT_REJECTED"),
                              "The Host rejected the synthetic result")
    snapshot = store.get_result(task_id)
    return {
        "accepted": True,
        "mock_only": True,
        "duplicate": bool(recorded.get("duplicate")),
        "task_id": task_id,
        "result_id": result_id,
        "recorded_at": recorded.get("recorded_at"),
        "result_sha256": snapshot.get("result_sha256"),
        "execution_verified": False,
        "execution_enabled": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create a synthetic CLEA result for one explicitly marked test task."
    )
    parser.add_argument("--task-id", required=True, help="Registered clea-mock-* task ID")
    args = parser.parse_args(argv)
    try:
        result = create_mock_result(args.task_id)
    except MockResultError as error:
        print(json.dumps({"accepted": False, "code": error.code, "message": str(error)},
                         ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
