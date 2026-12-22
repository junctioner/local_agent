#!/usr/bin/env python3
"""CLEA Native Messaging Host: task intake and development-permitted PowerShell execution."""
from __future__ import annotations

import hashlib
from contextlib import contextmanager
import json
import os
import re
import secrets
import sqlite3
import struct
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from host.clea_host.legacy_result_reader import LegacyTaskResultReader, LegacyResultReadError

PROTOCOL = "CLEA-NM"
VERSION = 1
MAX_FRAME_BYTES = 256 * 1024
MAX_TASK_BYTES = 64 * 1024
MAX_STORED_TASKS = 500
MAX_RESULT_BYTES = 48 * 1024
MAX_RESULT_OUTPUT_CHARS = 32 * 1024
HOST_VERSION = "0.4.0"
ALLOWED_CAPABILITIES = frozenset({"health_check", "task_submit", "task_query", "task_result_query", "extension_review_record", "execution_intent_record", "powershell_execution", "powershell_execution_result_query", "powershell_session_close"})
ALLOWED_TOP_LEVEL = frozenset({"protocol", "version", "message_type", "request_id", "payload"})
TASK_REQUIRED = {"protocol", "version", "task_id", "task_type", "title", "executor", "action", "parameters"}
TASK_OPTIONAL = {"description", "confirmation", "result_mode", "timeout_seconds", "depends_on", "metadata"}
TASK_TYPES = {"command", "file", "code", "git", "data", "workflow", "python"}
EXECUTORS = {"powershell", "git", "python", "file", "data", "workflow"}


class ProtocolError(Exception):
    """A safe, non-sensitive protocol error."""

    def __init__(self, code: str, message: str, *, close: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.close = close


def default_database_path() -> Path:
    """Return a dedicated CLEA-owned state path, never a task-supplied path."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            raise RuntimeError("LOCALAPPDATA is unavailable")
        return Path(base) / "CLEA" / "state-v2.sqlite3"
    base = os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else Path.home() / ".local" / "share") / "CLEA" / "state-v2.sqlite3"


def legacy_result_database_path() -> Path:
    """Read-only compatibility location for result reports written by the legacy host."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            raise RuntimeError("LOCALAPPDATA is unavailable")
        return Path(base) / "CLEA" / "state.sqlite3"
    base = os.environ.get("XDG_DATA_HOME")
    return (Path(base) if base else Path.home() / ".local" / "share") / "CLEA" / "state.sqlite3"


def validate_task(task: Any) -> tuple[bool, str | None, str | None]:
    if not isinstance(task, dict):
        return False, "TASK_INVALID", "Task must be a JSON object"
    keys = set(task)
    if not TASK_REQUIRED.issubset(keys) or keys - TASK_REQUIRED - TASK_OPTIONAL:
        return False, "TASK_FIELDS_INVALID", "Task fields are missing or unknown"
    if task.get("protocol") != "CLEA" or task.get("version") != "1.0":
        return False, "TASK_VERSION_UNSUPPORTED", "Only CLEA task protocol 1.0 is accepted"
    task_id = task.get("task_id")
    if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
        return False, "TASK_ID_INVALID", "Task ID format is invalid"
    if not isinstance(task.get("task_type"), str) or task.get("task_type") not in TASK_TYPES:
        return False, "TASK_TYPE_INVALID", "Task type is not supported"
    title = task.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > 160:
        return False, "TASK_TITLE_INVALID", "Task title must contain 1-160 characters"
    executor = task.get("executor")
    if not isinstance(executor, str) or executor not in EXECUTORS:
        return False, "TASK_EXECUTOR_INVALID", "Executor is not supported"
    action = task.get("action")
    if not isinstance(action, str) or not action.strip() or len(action) > 80:
        return False, "TASK_ACTION_INVALID", "Action must contain 1-80 characters"
    if task.get("task_type") == "git" and executor != "git":
        return False, "TASK_EXECUTOR_MISMATCH", "Git tasks must use the git executor"
    if task.get("task_type") == "python" and executor != "python":
        return False, "TASK_EXECUTOR_MISMATCH", "Python tasks must use the python executor"
    if not isinstance(task.get("parameters"), dict):
        return False, "TASK_PARAMETERS_INVALID", "Parameters must be an object"
    if "description" in task and (not isinstance(task["description"], str) or len(task["description"]) > 2000):
        return False, "TASK_DESCRIPTION_INVALID", "Description is invalid"
    if "confirmation" in task and (not isinstance(task["confirmation"], str) or task["confirmation"] not in {"required", "recommended", "none"}):
        return False, "TASK_CONFIRMATION_INVALID", "Confirmation value is invalid"
    if "result_mode" in task and task["result_mode"] != "draft":
        return False, "TASK_RESULT_MODE_INVALID", "Only draft result mode is accepted"
    if "timeout_seconds" in task:
        value = task["timeout_seconds"]
        if type(value) is not int or not 1 <= value <= 600:
            return False, "TASK_TIMEOUT_INVALID", "Timeout must be an integer from 1 to 600"
    if "depends_on" in task:
        values = task["depends_on"]
        if (not isinstance(values, list) or len(values) > 100 or
                any(not isinstance(item, str) or len(item) > 128 for item in values) or
                len(set(values)) != len(values)):
            return False, "TASK_DEPENDENCIES_INVALID", "Dependencies must be unique task ID strings"
    if "metadata" in task and not isinstance(task["metadata"], dict):
        return False, "TASK_METADATA_INVALID", "Metadata must be an object"

    nodes = 0
    def inspect(value: Any, depth: int = 0) -> bool:
        nonlocal nodes
        nodes += 1
        if nodes > 10000 or depth > 16:
            return False
        if isinstance(value, dict):
            return all(isinstance(key, str) and inspect(child, depth + 1) for key, child in value.items())
        if isinstance(value, list):
            return all(inspect(child, depth + 1) for child in value)
        return value is None or isinstance(value, (str, bool, int, float))
    try:
        if not inspect(task):
            return False, "TASK_COMPLEXITY_LIMIT", "Task nesting or item count exceeds limits"
        canonical = json.dumps(task, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return False, "TASK_JSON_INVALID", "Task contains values that cannot be represented as JSON"
    if len(canonical.encode("utf-8")) > MAX_TASK_BYTES:
        return False, "TASK_TOO_LARGE", "Task exceeds the 64 KiB task limit"
    return True, None, canonical


class TaskStore:
    """Persistent, bounded registry for received tasks; it never executes them."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status = 'received'),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS task_conflicts (
                    conflict_key TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    attempted_sha256 TEXT NOT NULL,
                    detected_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS task_results (
                    task_id TEXT PRIMARY KEY,
                    result_id TEXT NOT NULL UNIQUE,
                    result_json TEXT NOT NULL,
                    result_sha256 TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                )
            """)

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=5)
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    @contextmanager
    def _connection(self):
        """Commit or roll back a connection scope, then always close the handle."""
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def get(self, task_id: str) -> dict[str, Any]:
        """Return task metadata only; never returns or executes the task payload."""
        uri = self.database_path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=5)
        try:
            row = connection.execute(
                "SELECT task_id, payload_sha256, status, created_at, updated_at FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return {"found": False, "task_id": task_id, "execution_enabled": False}
        return {
            "found": True, "task_id": row[0], "payload_sha256": row[1],
            "status": row[2], "created_at": row[3], "updated_at": row[4],
            "result": None, "execution_enabled": False,
        }

    def record_result(self, report: dict[str, Any]) -> dict[str, Any]:
        """Persist one immutable, explicitly unverified result report for a known task.

        This is an internal Host API for a future trusted producer. No Native
        Messaging request exposes result creation in this milestone.
        """
        if not isinstance(report, dict) or set(report) - {"task_id", "result_id", "outcome", "summary", "output", "error", "result_kind"}:
            return {"accepted": False, "code": "RESULT_FIELDS_INVALID"}
        task_id = report.get("task_id")
        result_id = report.get("result_id")
        outcome = report.get("outcome")
        summary = report.get("summary")
        output = report.get("output", "")
        error = report.get("error", "")
        result_kind = report.get("result_kind", "report")
        if not isinstance(result_kind, str) or result_kind not in {"report", "mock"}:
            return {"accepted": False, "code": "RESULT_KIND_INVALID"}
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
            return {"accepted": False, "code": "TASK_ID_INVALID"}
        if not isinstance(result_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", result_id):
            return {"accepted": False, "code": "RESULT_ID_INVALID"}
        if not isinstance(outcome, str) or outcome not in {"completed", "failed", "partial"}:
            return {"accepted": False, "code": "RESULT_OUTCOME_INVALID"}
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 1000:
            return {"accepted": False, "code": "RESULT_SUMMARY_INVALID"}
        if not isinstance(output, str) or len(output) > MAX_RESULT_OUTPUT_CHARS:
            return {"accepted": False, "code": "RESULT_OUTPUT_INVALID"}
        if not isinstance(error, str) or len(error) > 2000:
            return {"accepted": False, "code": "RESULT_ERROR_INVALID"}
        canonical = json.dumps({
            "task_id": task_id, "result_id": result_id, "outcome": outcome,
            "summary": summary, "output": output, "error": error,
            "result_kind": result_kind, "source": "host_internal", "execution_verified": False,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if len(canonical.encode("utf-8")) > MAX_RESULT_BYTES:
            return {"accepted": False, "code": "RESULT_TOO_LARGE"}
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self._connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS task_results (
                    task_id TEXT PRIMARY KEY,
                    result_id TEXT NOT NULL UNIQUE,
                    result_json TEXT NOT NULL,
                    result_sha256 TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                )
            """)
            connection.execute("BEGIN IMMEDIATE")
            exists = connection.execute("SELECT 1 FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
            if not exists:
                return {"accepted": False, "code": "TASK_NOT_FOUND"}
            existing = connection.execute(
                "SELECT result_sha256, result_id, recorded_at FROM task_results WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if existing:
                if secrets.compare_digest(existing[0], digest):
                    return {"accepted": True, "duplicate": True, "task_id": task_id,
                            "result_id": existing[1], "recorded_at": existing[2],
                            "execution_verified": False}
                return {"accepted": False, "code": "RESULT_CONFLICT"}
            result_id_owner = connection.execute(
                "SELECT task_id FROM task_results WHERE result_id = ?", (result_id,)
            ).fetchone()
            if result_id_owner:
                return {"accepted": False, "code": "RESULT_ID_CONFLICT"}
            connection.execute(
                "INSERT INTO task_results(task_id, result_id, result_json, result_sha256, recorded_at) VALUES (?, ?, ?, ?, ?)",
                (task_id, result_id, canonical, digest, now),
            )
        return {"accepted": True, "duplicate": False, "task_id": task_id,
                "result_id": result_id, "recorded_at": now, "execution_verified": False}

    def get_result(self, task_id: str) -> dict[str, Any]:
        """Read a bounded result snapshot; never changes task lifecycle state."""
        uri = self.database_path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True, timeout=5)
        try:
            table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='task_results'"
            ).fetchone()
            if not table:
                return {"found": False, "task_id": task_id, "execution_enabled": False}
            row = connection.execute(
                "SELECT result_json, result_sha256, recorded_at FROM task_results WHERE task_id = ?",
                (task_id,),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return {"found": False, "task_id": task_id, "execution_enabled": False}
        result = json.loads(row[0])
        return {
            "found": True, "task_id": task_id, "result": result,
            "result_sha256": row[1], "recorded_at": row[2],
            "execution_verified": False, "execution_enabled": False,
        }

    def submit(self, task: dict[str, Any]) -> dict[str, Any]:
        valid, code, canonical = validate_task(task)
        if not valid:
            return {"accepted": False, "status": "rejected", "code": code, "message": canonical}
        assert canonical is not None
        task_id = task["task_id"]
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with self._connection() as connection:
            existing = connection.execute(
                "SELECT payload_sha256, status, created_at FROM tasks WHERE task_id = ?",
                (task_id,),
            ).fetchone()
            if existing:
                if secrets.compare_digest(existing[0], digest):
                    return {
                        "accepted": True, "duplicate": True, "task_id": task_id,
                        "status": existing[1], "created_at": existing[2],
                        "execution_enabled": False,
                    }
                conflict_key = task_id + ":" + digest
                connection.execute(
                    "INSERT OR IGNORE INTO task_conflicts(conflict_key, task_id, attempted_sha256, detected_at) VALUES (?, ?, ?, ?)",
                    (conflict_key, task_id, digest, now),
                )
                return {
                    "accepted": False, "duplicate": False, "task_id": task_id,
                    "status": "rejected", "code": "TASK_ID_CONFLICT",
                    "message": "The task ID already exists with a different payload",
                    "execution_enabled": False,
                }
            count = connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
            if count >= MAX_STORED_TASKS:
                return {
                    "accepted": False, "status": "rejected", "code": "TASK_QUEUE_FULL",
                    "message": "The local received-task registry is full",
                    "execution_enabled": False,
                }
            connection.execute(
                "INSERT INTO tasks(task_id, payload_json, payload_sha256, status, created_at, updated_at) VALUES (?, ?, ?, 'received', ?, ?)",
                (task_id, canonical, digest, now, now),
            )
        return {
            "accepted": True, "duplicate": False, "task_id": task_id,
            "status": "received", "created_at": now, "execution_enabled": False,
        }


@dataclass
class Session:
    started_at: float = field(default_factory=time.monotonic)
    instance_id: str = field(default_factory=lambda: secrets.token_hex(16))
    ready: bool = False
    capabilities: set[str] = field(default_factory=set)
    seen_request_ids: set[str] = field(default_factory=set)
    task_store: TaskStore | None = None
    task_intake_runtime: Any = None
    powershell_session_manager: Any = None
    legacy_result_reader: Any = None
    create_task_store: bool = False
    create_task_intake_runtime: bool = False


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def read_exact(stream: Any, count: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < count:
        part = stream.read(count - len(chunks))
        if not part:
            raise ProtocolError("INVALID_FRAME", "Unexpected end of frame", close=True)
        chunks.extend(part)
    return bytes(chunks)


def read_frame(stream: Any) -> dict[str, Any] | None:
    first = stream.read(4)
    if first == b"":
        return None
    if len(first) != 4:
        raise ProtocolError("INVALID_FRAME", "Incomplete frame header", close=True)
    length = struct.unpack("<I", first)[0]
    if length == 0:
        raise ProtocolError("INVALID_FRAME", "Empty frame", close=True)
    if length > MAX_FRAME_BYTES:
        raise ProtocolError("MESSAGE_TOO_LARGE", "Frame exceeds CLEA size limit", close=True)
    raw = read_exact(stream, length)
    try:
        message = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise ProtocolError("INVALID_JSON", "Frame is not valid UTF-8 JSON", close=True)
    if not isinstance(message, dict):
        raise ProtocolError("INVALID_ENVELOPE", "Message must be a JSON object", close=True)
    return message


def write_frame(stream: Any, message: dict[str, Any]) -> None:
    raw = json.dumps(message, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if not raw or len(raw) > MAX_FRAME_BYTES:
        raise ProtocolError("MESSAGE_TOO_LARGE", "Response exceeds CLEA size limit", close=True)
    stream.write(struct.pack("<I", len(raw)))
    stream.write(raw)
    stream.flush()


def _error(request_id: str, code: str, message: str, *, retryable: bool = False) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL, "version": VERSION, "message_type": "host_error",
        "request_id": request_id,
        "payload": {"code": code, "message": message, "retryable": retryable},
    }


def _response(message_type: str, request_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL, "version": VERSION, "message_type": message_type,
        "request_id": request_id, "payload": payload,
    }


def _validate_envelope(message: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    if set(message) != ALLOWED_TOP_LEVEL:
        raise ProtocolError("INVALID_ENVELOPE", "Envelope fields are missing or unknown", close=True)
    if message.get("protocol") != PROTOCOL:
        raise ProtocolError("INVALID_ENVELOPE", "Protocol identifier is invalid", close=True)
    version = message.get("version")
    if type(version) is not int or version != VERSION:
        raise ProtocolError("UNSUPPORTED_VERSION", "Protocol version is not supported", close=True)
    message_type, request_id, payload = message.get("message_type"), message.get("request_id"), message.get("payload")
    if not isinstance(message_type, str):
        raise ProtocolError("INVALID_ENVELOPE", "Message type must be a string", close=True)
    if not isinstance(request_id, str) or not 1 <= len(request_id) <= 128 or any(ord(ch) < 0x21 or ord(ch) > 0x7E for ch in request_id):
        raise ProtocolError("REQUEST_ID_INVALID", "Request ID is invalid", close=True)
    if not isinstance(payload, dict):
        raise ProtocolError("INVALID_ENVELOPE", "Payload must be an object", close=True)
    return message_type, request_id, payload


def handle_message(message: dict[str, Any], session: Session) -> dict[str, Any]:
    message_type, request_id, payload = _validate_envelope(message)
    if request_id in session.seen_request_ids:
        return _error(request_id, "REQUEST_ID_INVALID", "Request ID was already used")
    session.seen_request_ids.add(request_id)

    if message_type == "hello":
        if session.ready:
            return _error(request_id, "HANDSHAKE_REQUIRED", "Handshake has already completed")
        if set(payload) != {"supported_versions", "extension_build", "requested_capabilities"}:
            return _error(request_id, "INVALID_ENVELOPE", "Hello payload fields are invalid")
        versions, build, requested = payload["supported_versions"], payload["extension_build"], payload["requested_capabilities"]
        if (not isinstance(versions, list) or not versions or any(type(item) is not int for item in versions)
                or not isinstance(build, str) or not 1 <= len(build) <= 64
                or not isinstance(requested, list) or any(not isinstance(item, str) for item in requested)
                or len(set(requested)) != len(requested) or not set(requested).issubset(ALLOWED_CAPABILITIES)):
            return _error(request_id, "INVALID_ENVELOPE", "Hello payload values are invalid")
        if VERSION not in versions:
            return _error(request_id, "UNSUPPORTED_VERSION", "No mutually supported protocol version")
        session.ready = True
        session.capabilities = set(requested)
        return _response("hello_ack", request_id, {
            "selected_version": VERSION, "host_version": HOST_VERSION,
            "host_instance_id": session.instance_id,
            "capabilities": [name for name in ("health_check", "task_submit", "task_query", "task_result_query", "extension_review_record", "execution_intent_record", "powershell_execution", "powershell_execution_result_query", "powershell_session_close") if name in session.capabilities],
            "execution_enabled": False,
        })

    if message_type == "ping":
        if not session.ready or "health_check" not in session.capabilities:
            return _error(request_id, "HANDSHAKE_REQUIRED", "Health-check capability was not negotiated")
        if set(payload) - {"client_timestamp"}:
            return _error(request_id, "INVALID_ENVELOPE", "Ping payload fields are invalid")
        if "client_timestamp" in payload and type(payload["client_timestamp"]) not in (int, float):
            return _error(request_id, "INVALID_ENVELOPE", "Client timestamp must be numeric")
        return _response("pong", request_id, {
            "host_uptime_seconds": round(max(0.0, time.monotonic() - session.started_at), 3),
            "execution_enabled": False,
        })

    if message_type == "task_submit":
        if not session.ready or "task_submit" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "Task submission capability was not negotiated")
        if set(payload) != {"task"}:
            return _error(request_id, "INVALID_ENVELOPE", "Task submission payload must contain only task")
        if session.task_store is not None:
            # Explicit TaskStore injection remains only as a legacy test seam.
            result = session.task_store.submit(payload["task"])
        else:
            if session.task_intake_runtime is None and session.create_task_intake_runtime:
                try:
                    from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
                    session.task_intake_runtime = NativeHostTaskIntakeRuntime(default_database_path(), powershell_session_manager=session.powershell_session_manager)
                except Exception:
                    return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not be initialized")
            if session.task_intake_runtime is None:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
            try:
                result = session.task_intake_runtime.submit(payload["task"])
            except Exception:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not accept the task")
        if not result.get("accepted"):
            return _error(request_id, result.get("code", "TASK_REJECTED"), result.get("message", "Task rejected"))
        return _response("task_ack", request_id, result)

    if message_type == "extension_review_approve":
        if not session.ready or "extension_review_record" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "Extension-review recording capability was not negotiated")
        required = {"task_id", "request_revision", "task_digest", "script_sha256", "reviewer_id", "reviewed_at_utc"}
        if set(payload) != required:
            return _error(request_id, "INVALID_ENVELOPE", "Extension-review payload fields are invalid")
        if not isinstance(payload.get("task_id"), str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", payload["task_id"]):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if type(payload.get("request_revision")) is not int or payload["request_revision"] < 1:
            return _error(request_id, "TASK_REVISION_INVALID", "Task revision is invalid")
        for field_name in ("task_digest", "script_sha256"):
            if not isinstance(payload.get(field_name), str) or not re.fullmatch(r"[a-f0-9]{64}", payload[field_name]):
                return _error(request_id, "INVALID_ENVELOPE", "Extension-review digest is invalid")
        if (not isinstance(payload.get("reviewer_id"), str) or not payload["reviewer_id"].strip()
                or len(payload["reviewer_id"]) > 128
                or not isinstance(payload.get("reviewed_at_utc"), str)
                or len(payload["reviewed_at_utc"]) > 64):
            return _error(request_id, "INVALID_ENVELOPE", "Extension-review metadata is invalid")
        if session.task_intake_runtime is None:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
        try:
            result = session.task_intake_runtime.record_extension_review_approval(**payload)
        except Exception as exc:
            code = getattr(exc, "code", None) or "EXTENSION_REVIEW_REJECTED"
            if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", code):
                code = "EXTENSION_REVIEW_REJECTED"
            return _error(request_id, code, "Host could not validate or persist the extension review")
        return _response("extension_review_ack", request_id, result)

    if message_type == "execution_intent_request":
        if not session.ready or "execution_intent_record" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "Execution-intent recording capability was not negotiated")
        required = {
            "task_id", "request_revision", "task_digest", "script_sha256",
            "review_authorization_record_id", "reviewer_id", "requested_at_utc",
        }
        if set(payload) != required:
            return _error(request_id, "INVALID_ENVELOPE", "Execution-intent payload fields are invalid")
        if not isinstance(payload.get("task_id"), str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", payload["task_id"]):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if type(payload.get("request_revision")) is not int or payload["request_revision"] < 1:
            return _error(request_id, "TASK_REVISION_INVALID", "Task revision is invalid")
        for field_name in ("task_digest", "script_sha256"):
            if not isinstance(payload.get(field_name), str) or not re.fullmatch(r"[a-f0-9]{64}", payload[field_name]):
                return _error(request_id, "INVALID_ENVELOPE", "Execution-intent digest is invalid")
        for field_name in ("review_authorization_record_id", "reviewer_id", "requested_at_utc"):
            value = payload.get(field_name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                return _error(request_id, "INVALID_ENVELOPE", "Execution-intent metadata is invalid")
        if session.task_intake_runtime is None and session.create_task_intake_runtime:
            try:
                from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
                session.task_intake_runtime = NativeHostTaskIntakeRuntime(default_database_path(), powershell_session_manager=session.powershell_session_manager)
            except Exception:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not be initialized")
        if session.task_intake_runtime is None:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
        try:
            result = session.task_intake_runtime.request_execution_intent(**payload)
        except Exception as exc:
            code = getattr(exc, "code", None) or "EXECUTION_INTENT_REJECTED"
            if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", code):
                code = "EXECUTION_INTENT_REJECTED"
            return _error(request_id, code, "Host could not validate or persist the execution-intent request")
        return _response("execution_intent_ack", request_id, result)

    if message_type == "powershell_execution_request":
        if not session.ready or "powershell_execution" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "PowerShell execution capability was not negotiated")
        required = {
            "task_id", "request_revision", "task_digest", "script_sha256",
            "review_authorization_record_id", "execution_intent_id", "timeout_seconds",
        }
        if set(payload) not in (required, required | {"session_context"}):
            return _error(request_id, "INVALID_ENVELOPE", "PowerShell execution payload fields are invalid")
        if "session_context" in payload:
            context = payload["session_context"]
            if (not isinstance(context, dict) or
                    set(context) != {"task_group_id", "code_block_id", "block_sequence"} or
                    not isinstance(context.get("task_group_id"), str) or
                    not re.fullmatch(r"clea-ps-group-[A-Za-z0-9._-]{8,120}", context["task_group_id"]) or
                    not isinstance(context.get("code_block_id"), str) or
                    not re.fullmatch(r"clea-ps-block-[A-Za-z0-9._-]{8,120}", context["code_block_id"]) or
                    type(context.get("block_sequence")) is not int or context["block_sequence"] < 0):
                return _error(request_id, "SESSION_CONTEXT_INVALID", "PowerShell session context is invalid")
        if not isinstance(payload.get("task_id"), str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", payload["task_id"]):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if type(payload.get("request_revision")) is not int or payload["request_revision"] < 1:
            return _error(request_id, "TASK_REVISION_INVALID", "Task revision is invalid")
        for field_name in ("task_digest", "script_sha256"):
            if not isinstance(payload.get(field_name), str) or not re.fullmatch(r"[a-f0-9]{64}", payload[field_name]):
                return _error(request_id, "INVALID_ENVELOPE", "Execution digest is invalid")
        for field_name in ("review_authorization_record_id", "execution_intent_id"):
            value = payload.get(field_name)
            if not isinstance(value, str) or not value.strip() or len(value) > 128:
                return _error(request_id, "INVALID_ENVELOPE", "Execution receipt identifier is invalid")
        timeout_seconds = payload.get("timeout_seconds")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
            return _error(request_id, "EXECUTION_TIMEOUT_INVALID", "Execution timeout must be 1-120 seconds")
        if session.powershell_session_manager is None:
            try:
                from host.clea_host.application.powershell_session_manager import PowerShellSessionManager
                session.powershell_session_manager = PowerShellSessionManager()
            except Exception:
                return _error(request_id, "POWERSHELL_SESSION_UNAVAILABLE", "Global PowerShell session could not be initialized")
        if session.task_intake_runtime is None and session.create_task_intake_runtime:
            try:
                from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
                session.task_intake_runtime = NativeHostTaskIntakeRuntime(default_database_path(), powershell_session_manager=session.powershell_session_manager)
            except Exception:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not be initialized")
        if session.task_intake_runtime is None:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
        try:
            result = session.task_intake_runtime.execute_development_powershell(**payload)
        except Exception as exc:
            code = getattr(exc, "code", None) or "POWERSHELL_EXECUTION_REJECTED"
            if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9_]{1,64}", code):
                code = "POWERSHELL_EXECUTION_REJECTED"
            return _error(request_id, code, "Host rejected or could not complete the development PowerShell execution")
        return _response("powershell_execution_result", request_id, result)

    if message_type == "powershell_session_close":
        if not session.ready or "powershell_session_close" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "PowerShell session-close capability was not negotiated")
        if set(payload) != {"task_group_id", "reason"}:
            return _error(request_id, "INVALID_ENVELOPE", "PowerShell session-close payload fields are invalid")
        task_group_id = payload.get("task_group_id")
        reason = payload.get("reason")
        if not isinstance(task_group_id, str) or not re.fullmatch(r"clea-ps-group-[A-Za-z0-9._-]{8,120}", task_group_id):
            return _error(request_id, "SESSION_GROUP_ID_INVALID", "PowerShell session group ID is invalid")
        if reason not in {"task_group_completed", "execution_failed", "task_group_cancelled"}:
            return _error(request_id, "SESSION_CLOSE_REASON_INVALID", "PowerShell session-close reason is invalid")
        if session.task_intake_runtime is None:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "PowerShell session runtime is unavailable")
        try:
            result = session.task_intake_runtime.close_powershell_group_session(
                task_group_id=task_group_id, reason=reason
            )
        except Exception:
            return _error(request_id, "POWERSHELL_SESSION_CLOSE_FAILED", "PowerShell session could not be closed")
        return _response("powershell_session_close_ack", request_id, {
            **result, "execution_enabled": False,
        })

    if message_type == "task_get":
        if not session.ready or "task_query" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "Task-query capability was not negotiated")
        if set(payload) != {"task_id"}:
            return _error(request_id, "INVALID_ENVELOPE", "Task query payload must contain only task_id")
        task_id = payload.get("task_id")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if session.task_store is not None:
            try:
                result = session.task_store.get(task_id)
            except sqlite3.Error:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Local task registry could not be queried")
            return _response("task_query_ack", request_id, result)
        if session.task_intake_runtime is None:
            database = default_database_path()
            if not database.is_file():
                return _response("task_query_ack", request_id, {
                    "found": False, "task_id": task_id, "execution_enabled": False,
                })
            try:
                from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
                session.task_intake_runtime = NativeHostTaskIntakeRuntime(database, powershell_session_manager=session.powershell_session_manager)
            except Exception:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
        try:
            result = session.task_intake_runtime.get(task_id)
        except Exception:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not be queried")
        return _response("task_query_ack", request_id, result)

    if message_type == "powershell_execution_result_get":
        if not session.ready or "powershell_execution_result_query" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "PowerShell execution-result query capability was not negotiated")
        if set(payload) != {"task_id"}:
            return _error(request_id, "INVALID_ENVELOPE", "PowerShell execution-result query payload must contain only task_id")
        task_id = payload.get("task_id")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if session.task_intake_runtime is None and session.create_task_intake_runtime:
            try:
                from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
                session.task_intake_runtime = NativeHostTaskIntakeRuntime(default_database_path(), powershell_session_manager=session.powershell_session_manager)
            except Exception:
                return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry could not be initialized")
        if session.task_intake_runtime is None:
            return _error(request_id, "TASK_STORE_UNAVAILABLE", "Current task registry is unavailable")
        try:
            result = session.task_intake_runtime.get_development_powershell_execution_result(task_id)
        except Exception:
            return _error(request_id, "TASK_RESULT_STORE_UNAVAILABLE", "PowerShell execution result could not be queried")
        return _response("powershell_execution_result_query_ack", request_id, result)

    if message_type == "task_result_get":
        if not session.ready or "task_result_query" not in session.capabilities:
            return _error(request_id, "CAPABILITY_NOT_NEGOTIATED", "Task-result query capability was not negotiated")
        if set(payload) != {"task_id"}:
            return _error(request_id, "INVALID_ENVELOPE", "Task-result query payload must contain only task_id")
        task_id = payload.get("task_id")
        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
            return _error(request_id, "TASK_ID_INVALID", "Task ID format is invalid")
        if session.task_store is not None:
            # Explicit TaskStore injection remains a legacy unit-test seam only.
            try:
                result = session.task_store.get_result(task_id)
            except (sqlite3.Error, ValueError):
                return _error(request_id, "TASK_RESULT_STORE_UNAVAILABLE", "Local task result registry could not be queried")
            return _response("task_result_query_ack", request_id, result)
        if session.legacy_result_reader is None:
            session.legacy_result_reader = LegacyTaskResultReader(legacy_result_database_path())
        try:
            result = session.legacy_result_reader.get_result(task_id)
        except LegacyResultReadError:
            return _error(request_id, "TASK_RESULT_STORE_UNAVAILABLE", "Local task result registry could not be queried")
        return _response("task_result_query_ack", request_id, result)

    return _error(request_id, "MESSAGE_TYPE_NOT_ALLOWED", "Message type is not allowed")


def serve(
    input_stream: Any = None,
    output_stream: Any = None,
    error_stream: Any = None,
    task_store: TaskStore | None = None,
    task_intake_runtime: Any = None,
) -> int:
    input_stream = input_stream or sys.stdin.buffer
    output_stream = output_stream or sys.stdout.buffer
    error_stream = error_stream or sys.stderr
    # Health checks and queries do not create the database. First submission
    # lazily bootstraps the current schema; injected TaskStore is legacy test-only.
    session = Session(
        task_store=task_store,
        task_intake_runtime=task_intake_runtime,
        create_task_store=task_store is None,
        create_task_intake_runtime=task_store is None and task_intake_runtime is None,
    )
    # PowerShell is initialized only by the persistent execution Host on its
    # first execution request. Short-lived Hosts used for review/query do not
    # create unused interpreter processes.
    try:
        while True:
            try:
                message = read_frame(input_stream)
                if message is None:
                    return 0
                write_frame(output_stream, handle_message(message, session))
            except ProtocolError as exc:
                print(f"CLEA Native Host: {exc.code}: {exc.message}", file=error_stream)
                return 1
            except Exception:
                print("CLEA Native Host: INTERNAL_ERROR", file=error_stream)
                return 1
    finally:
        runtime = session.task_intake_runtime
        if runtime is not None:
            close_sessions = getattr(runtime, "close_all_powershell_sessions", None)
            if callable(close_sessions):
                try:
                    close_sessions("host_shutdown")
                except Exception:
                    print("CLEA Native Host: POWERSHELL_SESSION_CLEANUP_FAILED", file=error_stream)
        manager = session.powershell_session_manager
        if manager is not None:
            try:
                manager.close_all("host_shutdown")
            except Exception:
                print("CLEA Native Host: POWERSHELL_SESSION_CLEANUP_FAILED", file=error_stream)


if __name__ == "__main__":
    raise SystemExit(serve())
