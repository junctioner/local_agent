"""Read-only verification of the authoritative SQLite audit ledger."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
import sqlite3
from typing import Any

from ..audit_event_hash import (
    AuditEventHashV1,
    AuditTransactionMetadata,
    CANONICALIZATION_VERSION,
    GENESIS_HASH,
    HASH_ALGORITHM_VERSION,
)
from ..sqlite.bootstrap import (
    GENESIS_VERSION,
    HASH_PROFILE_KEY,
    SCHEMA_FORMAT_VERSION,
)
from ..sqlite.unit_of_work import SQLiteReadOnlyUnitOfWork
from ..schema.registry import EventSchemaRegistry


class IntegrityStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNVERIFIABLE = "UNVERIFIABLE"


@dataclass(frozen=True, slots=True)
class IntegrityCheckReport:
    status: IntegrityStatus
    checked_event_count: int
    checked_transaction_count: int
    chain_head_sequence: int | None
    chain_head_hash: str | None
    reason: str


class _IntegrityViolation(Exception):
    pass


class AuditIntegrityChecker:
    """Verify schema metadata, SQLite integrity, transaction groups and hash chain.

    The checker accepts only a read-only UoW and never appends audit events or
    mutates projections. A PASS is scoped to the complete ledger snapshot.
    """

    def __init__(
        self,
        uow: SQLiteReadOnlyUnitOfWork,
        registry: EventSchemaRegistry,
        *,
        hasher: AuditEventHashV1 | None = None,
    ) -> None:
        self._uow = uow
        self._registry = registry
        self._hasher = hasher or AuditEventHashV1()

    def check(self) -> IntegrityCheckReport:
        if not isinstance(self._uow, SQLiteReadOnlyUnitOfWork):
            raise TypeError("integrity checking requires a read-only UnitOfWork")
        try:
            return self._check_snapshot()
        except _IntegrityViolation as exc:
            return IntegrityCheckReport(
                IntegrityStatus.FAIL, 0, 0, None, None, str(exc)
            )
        except Exception:
            # Missing tables, unsupported schemas, unavailable registry resources,
            # and SQLite read failures are not evidence of integrity.
            return IntegrityCheckReport(
                IntegrityStatus.UNVERIFIABLE, 0, 0, None, None,
                "integrity could not be fully verified",
            )

    def _check_snapshot(self) -> IntegrityCheckReport:
        db = self._uow.connection
        if db.execute("PRAGMA user_version").fetchone()[0] != 0:
            raise _IntegrityViolation("unexpected SQLite user_version")
        quick = db.execute("PRAGMA integrity_check").fetchall()
        if len(quick) != 1 or quick[0][0] != "ok":
            raise _IntegrityViolation("SQLite integrity_check failed")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise _IntegrityViolation("SQLite foreign_key_check failed")

        metadata_rows = db.execute(
            "SELECT key,value FROM installation_metadata"
        ).fetchall()
        metadata = {row["key"]: row["value"] for row in metadata_rows}
        required = {
            "schema_format_version": SCHEMA_FORMAT_VERSION,
            "genesis_version": GENESIS_VERSION,
            "canonicalization_version": CANONICALIZATION_VERSION,
            "hash_algorithm_version": HASH_ALGORITHM_VERSION,
        }
        for key, expected in required.items():
            if metadata.get(key) != expected:
                raise _IntegrityViolation("audit installation metadata does not match the active profile")
        if metadata.get("last_event_sequence") is None or metadata.get("last_event_hash") is None:
            raise _IntegrityViolation("audit ledger head metadata is incomplete")
        try:
            declared_sequence = int(metadata["last_event_sequence"])
        except (TypeError, ValueError) as exc:
            raise _IntegrityViolation("audit ledger head sequence is invalid") from exc
        declared_hash = metadata["last_event_hash"]
        if declared_sequence < 0 or not isinstance(declared_hash, str):
            raise _IntegrityViolation("audit ledger head metadata is invalid")

        profile_raw = metadata.get(HASH_PROFILE_KEY)
        if not isinstance(profile_raw, str):
            raise _IntegrityViolation("audit hash profile range is missing")
        try:
            profile = json.loads(profile_raw)
        except json.JSONDecodeError as exc:
            raise _IntegrityViolation("audit hash profile range is invalid") from exc
        if profile != {
            "start_sequence": 1,
            "canonicalization_version": CANONICALIZATION_VERSION,
            "hash_algorithm_version": HASH_ALGORITHM_VERSION,
        }:
            raise _IntegrityViolation("audit hash profile range is unsupported")

        rows = db.execute(
            """SELECT e.*, t.purpose AS tx_purpose,
                      t.expected_event_count AS tx_expected_count,
                      t.first_sequence AS tx_first_sequence,
                      t.last_sequence AS tx_last_sequence,
                      t.recorded_at_utc AS tx_recorded_at_utc
               FROM audit_events e
               LEFT JOIN audit_transactions t ON t.transaction_id=e.transaction_id
               ORDER BY e.sequence_no ASC"""
        ).fetchall()

        expected_sequence = 1
        previous_hash = GENESIS_HASH
        transaction_count = 0
        index = 0
        while index < len(rows):
            first = rows[index]
            if first["tx_purpose"] is None:
                raise _IntegrityViolation("event has no transaction metadata")
            transaction_id = first["transaction_id"]
            tx_count = first["tx_expected_count"]
            tx_first = first["tx_first_sequence"]
            tx_last = first["tx_last_sequence"]
            tx_recorded = first["tx_recorded_at_utc"]
            if type(tx_count) is not int or tx_count < 1:
                raise _IntegrityViolation("transaction expected event count is invalid")
            if tx_first != expected_sequence or tx_last != tx_first + tx_count - 1:
                raise _IntegrityViolation("transaction sequence range is invalid")
            if first["sequence_no"] != tx_first:
                raise _IntegrityViolation("transaction group does not begin at its first sequence")
            tx = AuditTransactionMetadata(
                first["tx_purpose"], tx_count, tx_first, tx_last, tx_recorded
            )
            transaction_count += 1

            for ordinal in range(1, tx_count + 1):
                row_index = index + ordinal - 1
                if row_index >= len(rows):
                    raise _IntegrityViolation("audit transaction group is incomplete")
                row = rows[row_index]
                if (row["transaction_id"] != transaction_id
                    or row["tx_purpose"] != tx.purpose
                    or row["tx_expected_count"] != tx_count
                    or row["tx_first_sequence"] != tx_first
                    or row["tx_last_sequence"] != tx_last
                    or row["tx_recorded_at_utc"] != tx_recorded):
                    raise _IntegrityViolation("audit transaction metadata is inconsistent")
                if row["sequence_no"] != expected_sequence or row["transaction_ordinal"] != ordinal:
                    raise _IntegrityViolation("audit event sequence or transaction ordinal is discontinuous")
                try:
                    payload = json.loads(row["payload_json"])
                except (TypeError, json.JSONDecodeError) as exc:
                    raise _IntegrityViolation("stored event payload is invalid JSON") from exc
                if type(payload) is not dict:
                    raise _IntegrityViolation("stored event payload is not an object")
                try:
                    self._registry.validate_payload(
                        row["event_type"], row["event_schema_version"], payload
                    )
                except Exception as exc:
                    raise _IntegrityViolation("event payload does not match a readable registered schema") from exc

                event = {
                    "event_id": row["event_id"],
                    "event_type": row["event_type"],
                    "event_schema_version": row["event_schema_version"],
                    "occurred_at_utc": row["occurred_at_utc"],
                    "recorded_at_utc": row["recorded_at_utc"],
                    "host_session_id": row["host_session_id"],
                    "sequence_no": row["sequence_no"],
                    "transaction_id": row["transaction_id"],
                    "transaction_ordinal": row["transaction_ordinal"],
                    "task_id": row["task_id"],
                    "request_revision": row["request_revision"],
                    "authorization_request_id": row["authorization_request_id"],
                    "execution_attempt_id": row["execution_attempt_id"],
                    "actor_type": row["actor_type"],
                    "actor_id": row["actor_id"],
                    "source": row["source"],
                    "outcome": row["outcome"],
                    "reason_code": row["reason_code"],
                    "payload_json": payload,
                    "previous_event_hash": row["previous_event_hash"],
                }
                if row["recorded_at_utc"] != tx_recorded:
                    raise _IntegrityViolation("event and transaction timestamps differ")
                if row["previous_event_hash"] != previous_hash:
                    raise _IntegrityViolation("audit hash chain previous hash mismatch")
                try:
                    canonical = self._hasher.canonical_event(event, tx)
                    if len(canonical) > 128 * 1024:
                        raise _IntegrityViolation("canonical audit event exceeds 128 KiB")
                    calculated = self._hasher.calculate(event, tx)
                except _IntegrityViolation:
                    raise
                except Exception as exc:
                    raise _IntegrityViolation("audit event cannot be canonically hashed") from exc
                if calculated != row["event_hash"]:
                    raise _IntegrityViolation("audit event hash mismatch")
                previous_hash = calculated
                expected_sequence += 1

            index += tx_count

        actual_sequence = expected_sequence - 1
        if declared_sequence != actual_sequence or declared_hash != previous_hash:
            raise _IntegrityViolation("installation metadata head does not match the verified ledger")
        if actual_sequence == 0 and previous_hash != GENESIS_HASH:
            raise _IntegrityViolation("empty audit ledger does not match genesis")

        return IntegrityCheckReport(
            IntegrityStatus.PASS,
            actual_sequence,
            transaction_count,
            actual_sequence,
            previous_hash,
            "complete audit ledger snapshot verified",
        )
