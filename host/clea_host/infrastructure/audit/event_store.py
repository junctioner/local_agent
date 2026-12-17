"""Append-only SQLite audit event repository for the active write UoW."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import copy
import json
import math
import re
from typing import Any, Callable

from ..audit_event_hash import AuditEventHashV1, AuditTransactionMetadata, GENESIS_HASH
from ..schema.registry import EventSchemaRegistry
from ..sqlite.unit_of_work import SQLiteReadOnlyUnitOfWork, SQLiteUnitOfWork

_HEX_256 = re.compile(r"[0-9a-f]{64}\Z")
_UTC_MILLIS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\Z")
_PURPOSES = frozenset({
    "task_intake", "policy_evaluation", "authorization_request",
    "authorization_prompt", "authorization_confirmation",
    "authorization_credential_issue", "authorization_expiry", "token_consumption",
    "execution_lifecycle", "result_ingestion", "evidence_verification",
    "integrity_check", "projection_rebuild", "recovery", "audit_export",
    "host_session", "schema_migration",
})


class AuditEventStoreError(RuntimeError):
    """An audit event batch could not be safely appended or read."""


@dataclass(frozen=True, slots=True)
class PendingAuditEvent:
    """Host-created event input; sequence and hash-chain fields are infrastructure-owned."""
    event_id: str
    transaction_id: str
    transaction_purpose: str
    event_type: str
    event_schema_version: int
    occurred_at_utc: str
    host_session_id: str
    actor_type: str
    actor_id: str
    source: str
    outcome: str
    payload_json: dict[str, Any]
    task_id: str | None = None
    request_revision: int | None = None
    authorization_request_id: str | None = None
    execution_attempt_id: str | None = None
    reason_code: str | None = None


def _validate_utc_timestamp(value: Any, field: str) -> None:
    if not isinstance(value, str) or not _UTC_MILLIS.fullmatch(value):
        raise AuditEventStoreError(f"{field} must be RFC 3339 UTC with millisecond precision")
    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    except ValueError as exc:
        raise AuditEventStoreError(f"{field} is not a valid UTC timestamp") from exc


def _validate_payload_limits(value: Any) -> None:
    nodes = 0

    def visit(item: Any, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > 2048 or depth > 8:
            raise AuditEventStoreError("payload_json exceeds structural limits")
        if item is None or type(item) is bool or type(item) is int:
            return
        if type(item) is float:
            if not math.isfinite(item):
                raise AuditEventStoreError("payload_json contains a non-finite number")
            raise AuditEventStoreError("payload_json does not permit floating-point numbers")
        if isinstance(item, str):
            try:
                size = len(item.encode("utf-8"))
            except UnicodeEncodeError as exc:
                raise AuditEventStoreError("payload_json contains invalid Unicode") from exc
            if size > 4096:
                raise AuditEventStoreError("payload_json string exceeds 4096 UTF-8 bytes")
            return
        if type(item) is list:
            if len(item) > 256:
                raise AuditEventStoreError("payload_json array exceeds 256 items")
            for child in item:
                visit(child, depth + 1)
            return
        if type(item) is dict:
            for key, child in item.items():
                if not isinstance(key, str):
                    raise AuditEventStoreError("payload_json object keys must be strings")
                visit(key, depth + 1)
                visit(child, depth + 1)
            return
        raise AuditEventStoreError("payload_json contains a non-JSON value")

    visit(value, 1)
    try:
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise AuditEventStoreError("payload_json is not a valid JSON object") from exc
    if len(encoded) > 64 * 1024:
        raise AuditEventStoreError("payload_json exceeds 64 KiB")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class AuditEventRepository:
    """Implements append/read against the caller-owned UoW; never commits."""

    def __init__(self, uow, registry: EventSchemaRegistry, *,
                 hasher: AuditEventHashV1 | None = None,
                 clock: Callable[[], str] = _utc_now) -> None:
        self._uow = uow
        self._registry = registry
        self._hasher = hasher or AuditEventHashV1()
        self._clock = clock

    def append(self, events: tuple[PendingAuditEvent, ...]) -> tuple[dict[str, Any], ...]:
        if not isinstance(self._uow, SQLiteUnitOfWork):
            raise AuditEventStoreError("append requires an active write UnitOfWork")
        if not isinstance(events, tuple) or not events:
            raise AuditEventStoreError("append requires a non-empty event tuple")
        db = self._uow.connection
        if not db.in_transaction:
            raise AuditEventStoreError("append requires an active SQLite transaction")
        if any(not isinstance(item, PendingAuditEvent) for item in events):
            raise AuditEventStoreError("append accepts only PendingAuditEvent values")
        if len({item.transaction_id for item in events}) != 1 or len({item.transaction_purpose for item in events}) != 1:
            raise AuditEventStoreError("all events must share transaction_id and purpose")
        transaction_id, purpose = events[0].transaction_id, events[0].transaction_purpose
        if not isinstance(transaction_id, str) or not transaction_id or purpose not in _PURPOSES:
            raise AuditEventStoreError("transaction identity or purpose is invalid")
        if len({item.event_id for item in events}) != len(events):
            raise AuditEventStoreError("event_id values must be unique within the batch")
        payload_snapshots = []
        for item in events:
            if not isinstance(item.event_id, str) or not item.event_id:
                raise AuditEventStoreError("event_id is required")
            if type(item.event_schema_version) is not int or item.event_schema_version <= 0:
                raise AuditEventStoreError("event_schema_version must be positive")
            if type(item.payload_json) is not dict:
                raise AuditEventStoreError("payload_json must be an object")
            _validate_utc_timestamp(item.occurred_at_utc, "occurred_at_utc")
            try:
                payload_snapshot = copy.deepcopy(item.payload_json)
                _validate_payload_limits(payload_snapshot)
                self._registry.validate_payload(item.event_type, item.event_schema_version,
                                                payload_snapshot, for_write=True)
            except AuditEventStoreError:
                raise
            except Exception as exc:
                raise AuditEventStoreError("event payload failed registered schema validation") from exc
            payload_snapshots.append(payload_snapshot)

        recorded_at = self._clock()
        _validate_utc_timestamp(recorded_at, "recorded_at_utc")
        metadata = self._read_metadata(db)
        sequence = int(metadata["last_event_sequence"])
        previous_hash = metadata["last_event_hash"]
        if sequence < 0 or not _HEX_256.fullmatch(previous_hash):
            raise AuditEventStoreError("stored audit hash head is invalid")
        if sequence == 0 and previous_hash != GENESIS_HASH:
            raise AuditEventStoreError("empty audit ledger does not match the genesis hash")
        first_sequence, last_sequence = sequence + 1, sequence + len(events)
        tx = AuditTransactionMetadata(purpose, len(events), first_sequence, last_sequence, recorded_at)
        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id, purpose, expected_event_count, first_sequence, last_sequence, recorded_at_utc)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (transaction_id, purpose, len(events), first_sequence, last_sequence, recorded_at),
        )
        written = []
        for ordinal, item in enumerate(events, 1):
            event = {
                "event_id": item.event_id, "event_type": item.event_type,
                "event_schema_version": item.event_schema_version,
                "occurred_at_utc": item.occurred_at_utc, "recorded_at_utc": recorded_at,
                "host_session_id": item.host_session_id, "sequence_no": first_sequence + ordinal - 1,
                "transaction_id": transaction_id, "transaction_ordinal": ordinal,
                "task_id": item.task_id, "request_revision": item.request_revision,
                "authorization_request_id": item.authorization_request_id,
                "execution_attempt_id": item.execution_attempt_id, "actor_type": item.actor_type,
                "actor_id": item.actor_id, "source": item.source, "outcome": item.outcome,
                "reason_code": item.reason_code, "payload_json": payload_snapshots[ordinal - 1],
                "previous_event_hash": previous_hash,
            }
            event_hash = self._hasher.calculate(event, tx)
            db.execute(
                """INSERT INTO audit_events
                   (event_id,event_type,event_schema_version,occurred_at_utc,recorded_at_utc,
                    host_session_id,sequence_no,transaction_id,transaction_ordinal,task_id,
                    request_revision,authorization_request_id,execution_attempt_id,actor_type,
                    actor_id,source,outcome,reason_code,payload_json,previous_event_hash,event_hash)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (item.event_id,item.event_type,item.event_schema_version,item.occurred_at_utc,
                 recorded_at,item.host_session_id,first_sequence+ordinal-1,transaction_id,ordinal,
                 item.task_id,item.request_revision,item.authorization_request_id,
                 item.execution_attempt_id,item.actor_type,item.actor_id,item.source,item.outcome,
                 item.reason_code,json.dumps(item.payload_json,ensure_ascii=False,separators=(",",":")),
                 previous_hash,event_hash),
            )
            written.append({**event, "event_hash": event_hash})
            previous_hash = event_hash
        self._write_metadata(db, "last_event_sequence", str(last_sequence), recorded_at)
        self._write_metadata(db, "last_event_hash", previous_hash, recorded_at)
        return tuple(written)

    def read_after(self, sequence_no: int, limit: int) -> tuple[dict[str, Any], ...]:
        if not isinstance(self._uow, SQLiteReadOnlyUnitOfWork):
            raise AuditEventStoreError("read_after requires a read-only UnitOfWork")
        if type(sequence_no) is not int or sequence_no < 0:
            raise ValueError("sequence_no must be a non-negative integer")
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        db = self._uow.connection
        rows = db.execute(
            """SELECT e.*, t.purpose AS transaction_purpose,
                      t.expected_event_count AS transaction_expected_event_count,
                      t.first_sequence AS transaction_first_sequence,
                      t.last_sequence AS transaction_last_sequence,
                      t.recorded_at_utc AS transaction_recorded_at_utc
               FROM audit_events e LEFT JOIN audit_transactions t ON t.transaction_id=e.transaction_id
               WHERE e.sequence_no > ? ORDER BY e.sequence_no ASC LIMIT ?""",
            (sequence_no, limit),
        ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            if item["transaction_purpose"] is None:
                raise AuditEventStoreError("audit event has no verifiable transaction metadata")
            try:
                item["payload_json"] = json.loads(item["payload_json"])
            except (TypeError, json.JSONDecodeError) as exc:
                raise AuditEventStoreError("stored event payload is not valid JSON") from exc
            result.append(item)
        for item in result:
            group = db.execute(
                "SELECT COUNT(*) n, MIN(sequence_no) first_seq, MAX(sequence_no) last_seq "
                "FROM audit_events WHERE transaction_id=?", (item["transaction_id"],)
            ).fetchone()
            if (group["n"] != item["transaction_expected_event_count"]
                or group["first_seq"] != item["transaction_first_sequence"]
                or group["last_seq"] != item["transaction_last_sequence"]):
                raise AuditEventStoreError("audit transaction group is incomplete")
        if result and result[0]["transaction_ordinal"] != 1:
            raise AuditEventStoreError("read page starts inside an audit transaction group")
        if result and len(result) == limit:
            last = result[-1]
            if last["transaction_ordinal"] != last["transaction_expected_event_count"]:
                raise AuditEventStoreError("read page ends inside an audit transaction group")
        return tuple(result)

    @staticmethod
    def _read_metadata(db) -> dict[str, str]:
        rows = db.execute(
            "SELECT key,value FROM installation_metadata WHERE key IN ('last_event_sequence','last_event_hash')"
        ).fetchall()
        result = {row["key"]: row["value"] for row in rows}
        if set(result) != {"last_event_sequence", "last_event_hash"}:
            raise AuditEventStoreError("audit hash-head metadata is incomplete")
        return result

    @staticmethod
    def _write_metadata(db, key: str, value: str, updated_at: str) -> None:
        cursor = db.execute(
            "UPDATE installation_metadata SET value=?,updated_at_utc=? WHERE key=?",
            (value, updated_at, key),
        )
        if cursor.rowcount != 1:
            raise AuditEventStoreError("audit hash-head metadata update failed")
