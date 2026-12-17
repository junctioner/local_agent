"""Coordinates atomic audit transaction groups and hash-chain allocation."""
from __future__ import annotations

import json
import re
from typing import Any

from ..audit_event_hash import AuditEventHashV1, AuditTransactionMetadata, GENESIS_HASH
from ..sqlite.unit_of_work import SQLiteUnitOfWork

_HEX_256 = re.compile(r"[0-9a-f]{64}\\Z")


class TransactionCoordinatorError(RuntimeError):
    """An audit transaction group could not be coordinated safely."""


class TransactionCoordinator:
    """Infrastructure-only writer operating inside the caller's active write UoW."""

    def __init__(self, uow: SQLiteUnitOfWork, hasher: AuditEventHashV1) -> None:
        self._uow = uow
        self._hasher = hasher

    def append_batch(self, *, transaction_id: str, purpose: str,
                     envelopes: tuple[dict[str, Any], ...],
                     recorded_at_utc: str) -> tuple[dict[str, Any], ...]:
        if not isinstance(self._uow, SQLiteUnitOfWork):
            raise TransactionCoordinatorError("transaction coordination requires a write UnitOfWork")
        db = self._uow.connection
        if not db.in_transaction:
            raise TransactionCoordinatorError("transaction coordination requires an active transaction")
        if not envelopes:
            raise TransactionCoordinatorError("an audit transaction cannot be empty")

        metadata = self._read_metadata(db)
        try:
            sequence = int(metadata["last_event_sequence"])
        except (TypeError, ValueError) as exc:
            raise TransactionCoordinatorError("stored audit sequence is invalid") from exc
        previous_hash = metadata["last_event_hash"]
        if sequence < 0 or not isinstance(previous_hash, str) or not _HEX_256.fullmatch(previous_hash):
            raise TransactionCoordinatorError("stored audit hash head is invalid")
        if sequence == 0 and previous_hash != GENESIS_HASH:
            raise TransactionCoordinatorError("empty audit ledger does not match the genesis hash")

        first_sequence, last_sequence = sequence + 1, sequence + len(envelopes)
        tx = AuditTransactionMetadata(purpose, len(envelopes), first_sequence,
                                      last_sequence, recorded_at_utc)
        db.execute(
            """INSERT INTO audit_transactions
               (transaction_id, purpose, expected_event_count, first_sequence, last_sequence, recorded_at_utc)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (transaction_id, purpose, len(envelopes), first_sequence, last_sequence, recorded_at_utc),
        )

        written = []
        for ordinal, envelope in enumerate(envelopes, 1):
            event = {
                **envelope,
                "recorded_at_utc": recorded_at_utc,
                "sequence_no": first_sequence + ordinal - 1,
                "transaction_id": transaction_id,
                "transaction_ordinal": ordinal,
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
                (
                    event["event_id"], event["event_type"], event["event_schema_version"],
                    event["occurred_at_utc"], recorded_at_utc, event["host_session_id"],
                    first_sequence + ordinal - 1, transaction_id, ordinal, event["task_id"],
                    event["request_revision"], event["authorization_request_id"],
                    event["execution_attempt_id"], event["actor_type"], event["actor_id"],
                    event["source"], event["outcome"], event["reason_code"],
                    json.dumps(event["payload_json"], ensure_ascii=False, separators=(",", ":")),
                    previous_hash, event_hash,
                ),
            )
            written.append({**event, "event_hash": event_hash})
            previous_hash = event_hash

        self._write_metadata(db, "last_event_sequence", str(last_sequence), recorded_at_utc)
        self._write_metadata(db, "last_event_hash", previous_hash, recorded_at_utc)
        return tuple(written)

    @staticmethod
    def _read_metadata(db) -> dict[str, str]:
        rows = db.execute(
            "SELECT key,value FROM installation_metadata "
            "WHERE key IN ('last_event_sequence','last_event_hash')"
        ).fetchall()
        result = {row["key"]: row["value"] for row in rows}
        if set(result) != {"last_event_sequence", "last_event_hash"}:
            raise TransactionCoordinatorError("audit hash-head metadata is incomplete")
        return result

    @staticmethod
    def _write_metadata(db, key: str, value: str, updated_at_utc: str) -> None:
        cursor = db.execute(
            "UPDATE installation_metadata SET value=?,updated_at_utc=? WHERE key=?",
            (value, updated_at_utc, key),
        )
        if cursor.rowcount != 1:
            raise TransactionCoordinatorError("audit hash-head metadata update failed")
