"""Canonical audit-event envelope construction (M2.9.6 Canonical Event V1)."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ...domain.immutable_json import ImmutableJsonObject
from ..jcs_canonicalizer import Rfc8785Canonicalizer

CANONICALIZATION_VERSION = "clea-event-jcs-v1"

_EVENT_FIELDS = (
    "event_id",
    "event_type",
    "event_schema_version",
    "occurred_at_utc",
    "recorded_at_utc",
    "host_session_id",
    "sequence_no",
    "transaction_id",
    "transaction_ordinal",
    "task_id",
    "request_revision",
    "authorization_request_id",
    "execution_attempt_id",
    "actor_type",
    "actor_id",
    "source",
    "outcome",
    "reason_code",
    "payload_json",
    "previous_event_hash",
)


def build_canonical_event_object(
    event: Mapping[str, Any],
    transaction: Mapping[str, Any],
    *,
    canonicalization_version: str = CANONICALIZATION_VERSION,
) -> dict[str, Any]:
    """Build the exact stable JSON envelope; SQL NULL values remain JSON null."""
    if not isinstance(event, Mapping) or not isinstance(transaction, Mapping):
        raise TypeError("event and transaction must be mappings")
    if canonicalization_version != CANONICALIZATION_VERSION:
        raise ValueError("unsupported canonicalization version")
    missing_event = set(_EVENT_FIELDS).difference(event)
    if missing_event:
        raise ValueError(f"event is missing fields: {','.join(sorted(missing_event))}")
    transaction_fields = {
        "purpose": "transaction_purpose",
        "expected_event_count": "transaction_expected_event_count",
        "first_sequence": "transaction_first_sequence",
        "last_sequence": "transaction_last_sequence",
        "recorded_at_utc": "transaction_recorded_at_utc",
    }
    missing_transaction = set(transaction_fields).difference(transaction)
    if missing_transaction:
        raise ValueError(
            "transaction is missing fields: " + ",".join(sorted(missing_transaction))
        )
    if type(event["payload_json"]) is not dict:
        raise TypeError("payload_json must be a JSON object")
    if event["transaction_id"] != transaction.get("transaction_id"):
        raise ValueError("event transaction_id does not match transaction row")
    if event["recorded_at_utc"] != transaction["recorded_at_utc"]:
        raise ValueError("event recorded_at_utc does not match transaction row")
    result = {key: event[key] for key in _EVENT_FIELDS}
    result["canonicalization_version"] = canonicalization_version
    for source, target in transaction_fields.items():
        result[target] = transaction[source]
    return result


def canonicalize_event(
    event: Mapping[str, Any],
    transaction: Mapping[str, Any],
    *,
    canonicalizer: Rfc8785Canonicalizer | None = None,
) -> bytes:
    """Return the exact RFC 8785 UTF-8 bytes for a validated event envelope."""
    value = build_canonical_event_object(event, transaction)
    return (canonicalizer or Rfc8785Canonicalizer()).canonicalize(
        ImmutableJsonObject(value)
    )
