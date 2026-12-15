"""Fail-closed reconciliation for the WP02 legacy TaskStore v0 v2 import.

This module verifies the SQL data transform only. It does not emit Audit Events,
create Projections, or make the legacy source profile runnable.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime


class WP02LegacyReconciliationError(RuntimeError):
    """Raised when legacy source rows do not reconcile with imported rows."""


@dataclass(frozen=True, slots=True)
class WP02LegacyReconciliationSummary:
    task_count: int
    conflict_count: int
    legacy_result_snapshot_count: int


_SECONDS_UTC = re.compile(r"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z$")
_MILLIS_UTC = re.compile(r"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _normalized_legacy_utc(value: object, *, field: str) -> str:
    if type(value) is not str:
        raise WP02LegacyReconciliationError(f"{field} must be a UTC RFC 3339 string")
    if _SECONDS_UTC.fullmatch(value):
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError as exc:
            raise WP02LegacyReconciliationError(f"{field} is not a valid UTC timestamp") from exc
        return value[:-1] + ".000Z"
    if _MILLIS_UTC.fullmatch(value):
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M.%fZ")
        except ValueError as exc:
            raise WP02LegacyReconciliationError(f"{field} is not a valid UTC timestamp") from exc
        return value
    raise WP02LegacyReconciliationError(
        f"{field} must use UTC seconds or fixed three-digit milliseconds with Z"
    )


def _digest(value: object, *, field: str) -> str:
    if type(value) is not str or not _SHA256.fullmatch(value):
        raise WP02LegacyReconciliationError(f"{field} must be lowercase SHA-256 hex")
    return value


def _sha256_text(value: object, *, field: str) -> str:
    if type(value) is not str:
        raise WP02LegacyReconciliationError(f"{field} must be text")
    return hashlib.sha256(value.encode("utf-8", errors="strict")).hexdigest()


def _rows(connection: sqlite3.Connection, sql: str) -> list[tuple]:
    try:
        return connection.execute(sql).fetchall()
    except sqlite3.Error as exc:
        raise WP02LegacyReconciliationError(
            "legacy v2 reconciliation requires the complete v1/v2 schema"
        ) from exc


def _require_same_keys(
    source_keys: set[object], target_keys: set[object], *, label: str
) -> None:
    if source_keys != target_keys:
        missing = len(source_keys - target_keys)
        unexpected = len(target_keys - source_keys)
        raise WP02LegacyReconciliationError(
            f"{label} primary-key set mismatch (missing={missing}, unexpected={unexpected})"
        )


def reconcile_legacy_taskstore_import(
    connection: sqlite3.Connection,
) -> WP02LegacyReconciliationSummary:
    """Verify v2 imported tasks/revisions/conflicts and retained result snapshots.

    SHA-256 is recomputed over the exact UTF-8 bytes of the persisted legacy
    JSON text. The SQL import must preserve that text byte-for-byte. Legacy
    second-precision UTC timestamps are normalized by appending .000Z; no
    timezone guessing or lossy timestamp conversion is allowed.
    """
    source_tasks = _rows(
        connection,
        "SELECT task_id,payload_json,payload_sha256,status,created_at,updated_at "
        "FROM legacy_tasks ORDER BY task_id",
    )
    target_tasks = _rows(
        connection,
        "SELECT task_id,current_revision,created_at_utc,updated_at_utc "
        "FROM tasks ORDER BY task_id",
    )
    target_revisions = _rows(
        connection,
        "SELECT task_id,request_revision,task_digest,canonical_payload_json,"
        "schema_version,source_type,created_at_utc "
        "FROM task_revisions WHERE source_type='legacy_migration' ORDER BY task_id,request_revision",
    )

    source_task_ids: set[str] = set()
    expected_tasks: dict[str, tuple[str, str, str, str]] = {}
    expected_revisions: dict[str, tuple[str, str]] = {}
    for task_id, payload_json, payload_sha256, status, created_at, updated_at in source_tasks:
        if type(task_id) is not str or not task_id:
            raise WP02LegacyReconciliationError("legacy task_id must be non-empty text")
        if task_id in source_task_ids:
            raise WP02LegacyReconciliationError("duplicate legacy task_id")
        source_task_ids.add(task_id)
        if status != "received":
            raise WP02LegacyReconciliationError(f"legacy task {task_id!r} is not in received state")
        declared_digest = _digest(payload_sha256, field=f"legacy task {task_id} payload_sha256")
        actual_digest = _sha256_text(payload_json, field=f"legacy task {task_id} payload_json")
        if actual_digest != declared_digest:
            raise WP02LegacyReconciliationError(
                f"legacy task {task_id!r} payload digest does not match stored JSON bytes"
            )
        normalized_created = _normalized_legacy_utc(created_at, field=f"legacy task {task_id} created_at")
        normalized_updated = _normalized_legacy_utc(updated_at, field=f"legacy task {task_id} updated_at")
        expected_tasks[task_id] = (normalized_created, normalized_updated, payload_json, declared_digest)
        expected_revisions[task_id] = (payload_json, declared_digest)

    target_task_ids = {row[0] for row in target_tasks}
    _require_same_keys(source_task_ids, target_task_ids, label="tasks")
    actual_tasks = {row[0]: row[1:] for row in target_tasks}
    for task_id, (created_at, updated_at, _payload, _digest_value) in expected_tasks.items():
        if actual_tasks[task_id] != (1, created_at, updated_at):
            raise WP02LegacyReconciliationError(f"legacy task {task_id!r} target anchor row mismatch")

    expected_revision_keys = {(task_id, 1) for task_id in source_task_ids}
    actual_revision_keys = {(row[0], row[1]) for row in target_revisions}
    _require_same_keys(expected_revision_keys, actual_revision_keys, label="task_revisions")
    for task_id, revision, task_digest, payload_json, schema_version, source_type, created_at in target_revisions:
        expected_payload, expected_digest = expected_revisions[task_id]
        source_created = next(row[4] for row in source_tasks if row[0] == task_id)
        normalized_created = _normalized_legacy_utc(
            source_created, field=f"legacy task {task_id} created_at"
        )
        if (
            task_digest != expected_digest
            or payload_json != expected_payload
            or schema_version != "legacy-taskstore-v0"
            or source_type != "legacy_migration"
            or created_at != normalized_created
        ):
            raise WP02LegacyReconciliationError(
                f"legacy task {task_id!r} revision 1 does not preserve source payload/digest/provenance"
            )

    source_conflicts = _rows(
        connection,
        "SELECT conflict_key,task_id,attempted_sha256,detected_at "
        "FROM legacy_task_conflicts ORDER BY conflict_key",
    )
    target_conflicts = _rows(
        connection,
        "SELECT conflict_id,task_id,request_id,legacy_conflict_key,existing_digest,"
        "incoming_digest,detected_at_utc,reason_code "
        "FROM task_conflicts WHERE legacy_conflict_key IS NOT NULL ORDER BY legacy_conflict_key",
    )
    expected_conflicts: dict[str, tuple] = {}
    for conflict_key, task_id, attempted_digest, detected_at in source_conflicts:
        if task_id not in expected_revisions:
            raise WP02LegacyReconciliationError(
                f"legacy conflict {conflict_key!r} references an unknown task"
            )
        _digest(attempted_digest, field=f"legacy conflict {conflict_key} attempted_sha256")
        expected_conflicts[conflict_key] = (
            f"legacy-conflict:{conflict_key}",
            task_id,
            None,
            conflict_key,
            expected_revisions[task_id][1],
            attempted_digest,
            _normalized_legacy_utc(detected_at, field=f"legacy conflict {conflict_key} detected_at"),
            "legacy_task_conflict_imported",
        )
    actual_conflicts = {row[3]: row for row in target_conflicts}
    _require_same_keys(set(expected_conflicts), set(actual_conflicts), label="task_conflicts")
    for conflict_key, expected in expected_conflicts.items():
        if actual_conflicts[conflict_key] != expected:
            raise WP02LegacyReconciliationError(
                f"legacy conflict {conflict_key!r} target mapping mismatch"
            )

    result_rows = _rows(
        connection,
        "SELECT task_id,result_id,result_json,result_sha256,recorded_at "
        "FROM legacy_task_results ORDER BY task_id",
    )
    for task_id, result_id, result_json, result_sha256, _recorded_at in result_rows:
        if task_id not in source_task_ids:
            raise WP02LegacyReconciliationError(
                f"legacy result snapshot {result_id!r} references an unknown task"
            )
        declared = _digest(result_sha256, field=f"legacy result {result_id} result_sha256")
        if _sha256_text(result_json, field=f"legacy result {result_id} result_json") != declared:
            raise WP02LegacyReconciliationError(
                f"legacy result snapshot {result_id!r} digest does not match stored JSON bytes"
            )

    canonical_result_count = _rows(connection, "SELECT COUNT(*) FROM results")[0][0]
    if canonical_result_count != 0:
        raise WP02LegacyReconciliationError(
            "legacy result snapshots must not be promoted into canonical Results"
        )

    return WP02LegacyReconciliationSummary(
        task_count=len(source_task_ids),
        conflict_count=len(expected_conflicts),
        legacy_result_snapshot_count=len(result_rows),
    )
