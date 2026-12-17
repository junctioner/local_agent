"""Versioned deterministic audit-event hash framing (M2.9.6 §5)."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Mapping

from ...domain.immutable_json import ImmutableJsonObject
from ..jcs_canonicalizer import Rfc8785Canonicalizer

CANONICALIZATION_VERSION = "clea-event-jcs-v1"
HASH_ALGORITHM_VERSION = "clea-event-hash-v1"
DOMAIN_SEPARATOR = b"CLEA-AUDIT-EVENT-HASH-V1\x00"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"
_HEX_256 = re.compile(r"[0-9a-f]{64}\\Z")

_EVENT_FIELDS = (
    "event_id", "event_type", "event_schema_version", "occurred_at_utc",
    "recorded_at_utc", "host_session_id", "sequence_no", "transaction_id",
    "transaction_ordinal", "task_id", "request_revision",
    "authorization_request_id", "execution_attempt_id", "actor_type",
    "actor_id", "source", "outcome", "reason_code", "payload_json",
    "previous_event_hash",
)


class AuditEventHashError(ValueError):
    """An event cannot be deterministically hashed under the requested profile."""


@dataclass(frozen=True, slots=True)
class AuditTransactionMetadata:
    purpose: str
    expected_event_count: int
    first_sequence: int
    last_sequence: int
    recorded_at_utc: str

    def as_hash_fields(self) -> dict[str, Any]:
        return {
            "transaction_purpose": self.purpose,
            "transaction_expected_event_count": self.expected_event_count,
            "transaction_first_sequence": self.first_sequence,
            "transaction_last_sequence": self.last_sequence,
            "transaction_recorded_at_utc": self.recorded_at_utc,
        }


class AuditEventHashV1:
    """Build canonical_event and its SHA-256 hash using the fixed V1 framing."""

    canonicalization_version = CANONICALIZATION_VERSION
    hash_algorithm_version = HASH_ALGORITHM_VERSION

    def __init__(self, canonicalizer: Rfc8785Canonicalizer | None = None) -> None:
        self._canonicalizer = canonicalizer or Rfc8785Canonicalizer()

    @staticmethod
    def _frame(value: bytes) -> bytes:
        if type(value) is not bytes:
            raise TypeError("hash frame input must be bytes")
        return len(value).to_bytes(8, byteorder="big", signed=False) + value

    def canonical_event(
        self,
        event: Mapping[str, Any],
        transaction: AuditTransactionMetadata,
    ) -> bytes:
        if not isinstance(event, Mapping) or set(event) != set(_EVENT_FIELDS):
            raise AuditEventHashError("event envelope fields do not match the canonical contract")
        if not isinstance(transaction, AuditTransactionMetadata):
            raise TypeError("transaction metadata is required")
        if event["recorded_at_utc"] != transaction.recorded_at_utc:
            raise AuditEventHashError("event and transaction recorded_at_utc differ")
        if type(event["payload_json"]) is not dict:
            raise AuditEventHashError("payload_json must be an object")
        if type(event["sequence_no"]) is not int or event["sequence_no"] <= 0:
            raise AuditEventHashError("sequence_no must be a positive integer")
        if type(event["transaction_ordinal"]) is not int or event["transaction_ordinal"] <= 0:
            raise AuditEventHashError("transaction_ordinal must be a positive integer")
        previous_hash = event["previous_event_hash"]
        if not isinstance(previous_hash, str) or not _HEX_256.fullmatch(previous_hash):
            raise AuditEventHashError("previous_event_hash must be lowercase SHA-256 hex")
        if type(event["event_schema_version"]) is not int or event["event_schema_version"] <= 0:
            raise AuditEventHashError("event_schema_version must be a positive integer")
        canonical_value = dict(event)
        canonical_value["canonicalization_version"] = self.canonicalization_version
        canonical_value.update(transaction.as_hash_fields())
        try:
            return self._canonicalizer.canonicalize(ImmutableJsonObject(canonical_value))
        except (TypeError, ValueError) as exc:
            raise AuditEventHashError("event is outside the canonical JSON domain") from exc

    def calculate(
        self,
        event: Mapping[str, Any],
        transaction: AuditTransactionMetadata,
    ) -> str:
        canonical = self.canonical_event(event, transaction)
        previous_hash = event["previous_event_hash"]
        previous_hash_bytes = bytes.fromhex(previous_hash)
        digest = hashlib.sha256(
            self._frame(DOMAIN_SEPARATOR)
            + self._frame(canonical)
            + self._frame(previous_hash_bytes)
        ).hexdigest()
        return digest
