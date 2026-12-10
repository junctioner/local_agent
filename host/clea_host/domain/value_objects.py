"""Immutable, validated primitive value objects for CLEA contracts."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from .identifiers import HostSessionId


@dataclass(frozen=True, slots=True)
class HexDigest:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not re.fullmatch(r"[0-9a-f]{64}", self.value):
            raise ValueError("HexDigest must be 64 lowercase hexadecimal characters")


@dataclass(frozen=True, slots=True)
class PrefixedDigest:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", self.value):
            raise ValueError("PrefixedDigest must use sha256: followed by 64 lowercase hexadecimal characters")


@dataclass(frozen=True, slots=True)
class UtcTimestamp:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z", self.value
        ):
            raise ValueError("UtcTimestamp must be RFC 3339 UTC with exactly three fractional digits")
        try:
            datetime.strptime(self.value, "%Y-%m-%dT%H:%M:%S.%fZ")
        except ValueError as exc:
            raise ValueError("UtcTimestamp contains an invalid calendar value") from exc


@dataclass(frozen=True, slots=True)
class PositiveInt:
    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int or self.value <= 0:
            raise ValueError("PositiveInt must be a positive JSON integer")


@dataclass(frozen=True, slots=True)
class UInt32:
    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int or not 0 <= self.value <= 2**32 - 1:
            raise ValueError("UInt32 is outside its valid range")


@dataclass(frozen=True, slots=True)
class UInt63:
    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int or not 0 <= self.value <= 2**63 - 1:
            raise ValueError("UInt63 is outside its valid range")


@dataclass(frozen=True, slots=True)
class Int32:
    value: int

    def __post_init__(self) -> None:
        if type(self.value) is not int or not -(2**31) <= self.value <= 2**31 - 1:
            raise ValueError("Int32 is outside its valid range")


@dataclass(frozen=True, slots=True)
class MonotonicDeadline:
    monotonic_ns: UInt63
    host_session_id: HostSessionId

    def __post_init__(self) -> None:
        if not isinstance(self.monotonic_ns, UInt63):
            raise TypeError("monotonic_ns must be UInt63")
        if not isinstance(self.host_session_id, HostSessionId):
            raise TypeError("host_session_id must be HostSessionId")
