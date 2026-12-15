"""Strongly typed identifiers. Values are opaque and carry no authority."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class OpaqueId:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise TypeError("opaque identifier must be a string")
        try:
            encoded = self.value.encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError("opaque identifier must contain ASCII only") from exc
        if not 1 <= len(encoded) <= 128:
            raise ValueError("opaque identifier must be 1-128 bytes")
        if any(byte < 0x21 or byte > 0x7E for byte in encoded):
            raise ValueError("opaque identifier must contain visible non-whitespace ASCII only")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class TaskId(OpaqueId):
    def __post_init__(self) -> None:
        super(TaskId, self).__post_init__()
        if not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", self.value):
            raise ValueError("TaskId must match the CLEA Task Protocol 1.0 format")


@dataclass(frozen=True, slots=True)
class RequestId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class AuthorizationRequestId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class ChallengeId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class TokenId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class ExecutionAttemptId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class ResultId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class EvidenceId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class EventId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class TransactionId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class HostSessionId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class InstallationId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class DatabaseId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class RecoverySessionId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class IdempotencyKeyId(OpaqueId): pass
@dataclass(frozen=True, slots=True)
class PolicyEvaluationId(OpaqueId): pass
