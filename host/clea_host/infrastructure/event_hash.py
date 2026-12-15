"""Canonical CLEA v1 SQLite event payload and hash construction."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Mapping

import rfc8785

from host.clea_host.domain.identifiers import DatabaseId, EventId, InstallationId
from host.clea_host.domain.value_objects import UtcTimestamp


EVENT_HASH_DOMAIN = b"CLEA-SQLITE-EVENT-HASH-V1\x00"
ZERO_EVENT_HASH = "0" * 64
_EVENT_FIELDS = frozenset({
    "event_sequence",
    "event_id",
    "event_type",
    "event_version",
    "aggregate_type",
    "aggregate_id",
    "task_id",
    "attempt_id",
    "correlation_id",
    "causation_event_id",
    "occurred_at_utc",
    "recorded_at_utc",
    "payload",
    "payload_sha256",
    "previous_hash",
})
_HEX_256 = re.compile(r"^[0-9a-f]{64}$")


class EventHashError(ValueError):
    """Raised when an event envelope cannot be canonicalized or hashed."""


@dataclass(frozen=True, slots=True)
class GenesisEvent:
    event_sequence: int
    event_id: str
    event_type: str
    event_version: int
    aggregate_type: str
    aggregate_id: str
    task_id: str | None
    attempt_id: str | None
    correlation_id: str
    causation_event_id: str | None
    occurred_at_utc: str
    recorded_at_utc: str
    payload_json: str
    payload_sha256: str
    previous_hash: str
    event_hash: str

    def insert_values(self) -> tuple[Any, ...]:
        """Values in the exact column order used by the v0001 events table."""
        return (
            self.event_sequence,
            self.event_id,
            self.event_type,
            self.event_version,
            self.aggregate_type,
            self.aggregate_id,
            self.task_id,
            self.attempt_id,
            self.correlation_id,
            self.causation_event_id,
            self.occurred_at_utc,
            self.recorded_at_utc,
            self.payload_json,
            self.payload_sha256,
            self.previous_hash,
            self.event_hash,
        )


def canonical_payload_bytes(payload: Mapping[str, Any]) -> bytes:
    if type(payload) is not dict:
        raise EventHashError("event payload must be a JSON object")
    try:
        return rfc8785.dumps(payload)
    except (TypeError, ValueError, OverflowError) as exc:
        raise EventHashError(f"event payload is outside the JCS domain: {exc}") from exc


def payload_digest(payload: Mapping[str, Any]) -> tuple[str, str]:
    canonical = canonical_payload_bytes(payload)
    return canonical.decode("utf-8"), hashlib.sha256(canonical).hexdigest()


def canonical_event_bytes(event: Mapping[str, Any]) -> bytes:
    """Return JCS bytes for the fixed event envelope, excluding event_hash."""
    if type(event) is not dict or set(event) != _EVENT_FIELDS:
        raise EventHashError("event envelope fields do not match the CLEA SQLite v1 contract")

    _positive_integer(event["event_sequence"], "event_sequence")
    _positive_integer(event["event_version"], "event_version")
    for field in ("event_id", "event_type", "aggregate_type", "aggregate_id", "correlation_id"):
        _non_empty_string(event[field], field)
    for field in ("task_id", "attempt_id", "causation_event_id"):
        if event[field] is not None:
            _non_empty_string(event[field], field)
    UtcTimestamp(event["occurred_at_utc"])
    UtcTimestamp(event["recorded_at_utc"])

    payload = event["payload"]
    payload_bytes = canonical_payload_bytes(payload)
    digest = _digest(event["payload_sha256"], "payload_sha256")
    if hashlib.sha256(payload_bytes).hexdigest() != digest:
        raise EventHashError("payload_sha256 does not match canonical payload bytes")
    previous_hash = _digest(event["previous_hash"], "previous_hash")

    canonical = {
        "event_sequence": event["event_sequence"],
        "event_id": event["event_id"],
        "event_type": event["event_type"],
        "event_version": event["event_version"],
        "aggregate_type": event["aggregate_type"],
        "aggregate_id": event["aggregate_id"],
        "task_id": event["task_id"],
        "attempt_id": event["attempt_id"],
        "correlation_id": event["correlation_id"],
        "causation_event_id": event["causation_event_id"],
        "occurred_at_utc": event["occurred_at_utc"],
        "recorded_at_utc": event["recorded_at_utc"],
        "payload": payload,
        "payload_sha256": digest,
        "previous_hash": previous_hash,
    }
    try:
        return rfc8785.dumps(canonical)
    except (TypeError, ValueError, OverflowError) as exc:
        raise EventHashError(f"event envelope is outside the JCS domain: {exc}") from exc


def calculate_event_hash(event: Mapping[str, Any]) -> str:
    canonical = canonical_event_bytes(event)
    previous_hash = bytes.fromhex(event["previous_hash"])
    framed = (
        _frame(EVENT_HASH_DOMAIN)
        + _frame(canonical)
        + _frame(previous_hash)
    )
    return hashlib.sha256(framed).hexdigest()


def create_genesis_event(
    *,
    event_id: EventId,
    installation_id: InstallationId,
    database_id: DatabaseId,
    timestamp_utc: UtcTimestamp,
) -> GenesisEvent:
    """Create the fixed SYSTEM_GENESIS envelope for a fresh CLEA v1 database."""
    if not isinstance(event_id, EventId):
        raise TypeError("event_id must be EventId")
    if not isinstance(installation_id, InstallationId):
        raise TypeError("installation_id must be InstallationId")
    if not isinstance(database_id, DatabaseId):
        raise TypeError("database_id must be DatabaseId")
    if not isinstance(timestamp_utc, UtcTimestamp):
        raise TypeError("timestamp_utc must be UtcTimestamp")

    event_id_value = event_id.value
    installation_id_value = installation_id.value
    database_id_value = database_id.value
    timestamp_value = timestamp_utc.value
    payload = {
        "baseline_id": "clea-v1",
        "database_id": database_id_value,
        "installation_id": installation_id_value,
        "schema_version": 1,
    }
    payload_json, payload_sha = payload_digest(payload)
    event = {
        "event_sequence": 1,
        "event_id": event_id_value,
        "event_type": "SYSTEM_GENESIS",
        "event_version": 1,
        "aggregate_type": "SYSTEM",
        "aggregate_id": "system",
        "task_id": None,
        "attempt_id": None,
        "correlation_id": event_id_value,
        "causation_event_id": None,
        "occurred_at_utc": timestamp_value,
        "recorded_at_utc": timestamp_value,
        "payload": payload,
        "payload_sha256": payload_sha,
        "previous_hash": ZERO_EVENT_HASH,
    }
    event_hash = calculate_event_hash(event)
    return GenesisEvent(
        event_sequence=1,
        event_id=event_id_value,
        event_type="SYSTEM_GENESIS",
        event_version=1,
        aggregate_type="SYSTEM",
        aggregate_id="system",
        task_id=None,
        attempt_id=None,
        correlation_id=event_id_value,
        causation_event_id=None,
        occurred_at_utc=timestamp_value,
        recorded_at_utc=timestamp_value,
        payload_json=payload_json,
        payload_sha256=payload_sha,
        previous_hash=ZERO_EVENT_HASH,
        event_hash=event_hash,
    )


def _frame(value: bytes) -> bytes:
    return len(value).to_bytes(8, byteorder="big", signed=False) + value


def _positive_integer(value: Any, label: str) -> int:
    if type(value) is not int or value <= 0:
        raise EventHashError(f"{label} must be a positive integer")
    return value


def _non_empty_string(value: Any, label: str) -> str:
    if type(value) is not str or not value:
        raise EventHashError(f"{label} must be a non-empty string")
    return value


def _digest(value: Any, label: str) -> str:
    if type(value) is not str or not _HEX_256.fullmatch(value):
        raise EventHashError(f"{label} must be 64 lowercase hexadecimal characters")
    return value
