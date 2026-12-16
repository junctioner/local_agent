"""Primitive byte codec for CLEA SQLite semantic fingerprint v1.

This module intentionally contains no SQLite discovery or policy.  It implements
only the normative byte primitives; admission and inventory construction live in
a separate layer.
"""
from __future__ import annotations

import hashlib
import math
import struct
from typing import Iterable, Sequence

PROFILE_ID = "clea-sqlite-semantic-fingerprint/1"
ENVELOPE_VERSION = "clea-sqlite-semantic-fingerprint-envelope/1"
VALUE_CODEC_ID = "clea-sqlite-value-record/1"


def u64be(value: int) -> bytes:
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFFFFFFFFFF:
        raise ValueError("U64BE value outside unsigned 64-bit range")
    return value.to_bytes(8, "big", signed=False)


def frame(value: bytes) -> bytes:
    if type(value) is not bytes:
        raise TypeError("FRAME requires bytes")
    return u64be(len(value)) + value


def counted(items: Iterable[bytes]) -> bytes:
    values = tuple(items)
    if any(type(item) is not bytes for item in values):
        raise TypeError("COUNTED items must be bytes")
    return u64be(len(values)) + b"".join(frame(item) for item in values)


def sqlite_value(value: object) -> bytes:
    """Encode a Python SQLite scalar without JSON or locale conversion."""
    if value is None:
        tag, payload = 0x00, b""
    elif type(value) is int:
        if not -(1 << 63) <= value < (1 << 63):
            raise ValueError("SQLite INTEGER outside signed 64-bit range")
        tag, payload = 0x01, value.to_bytes(8, "big", signed=True)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("NaN and infinity are not admitted")
        tag, payload = 0x02, struct.pack(">d", value)
    elif type(value) is str:
        tag, payload = 0x03, value.encode("utf-8", errors="strict")
    elif type(value) is bytes:
        tag, payload = 0x04, value
    else:
        raise TypeError(f"Unsupported SQLite storage value: {type(value).__name__}")
    return bytes((tag,)) + u64be(len(payload)) + payload


def record(fields: Sequence[tuple[str, object]]) -> bytes:
    encoded = []
    seen: set[str] = set()
    for name, value in fields:
        if type(name) is not str or not name or not name.isascii():
            raise ValueError("RECORD field names must be non-empty ASCII")
        if name in seen:
            raise ValueError(f"Duplicate RECORD field: {name}")
        seen.add(name)
        encoded.append(frame(name.encode("ascii")) + sqlite_value(value))
    return b"CRD1" + u64be(len(encoded)) + b"".join(encoded)


def row(values: Sequence[object]) -> bytes:
    encoded = tuple(sqlite_value(value) for value in values)
    return b"ROW1" + u64be(len(encoded)) + b"".join(
        u64be(index) + value for index, value in enumerate(encoded)
    )


def domain_digest(domain: str, payload: bytes) -> bytes:
    if type(domain) is not str or not domain or not domain.isascii():
        raise ValueError("Digest domain must be non-empty ASCII")
    if type(payload) is not bytes:
        raise TypeError("Digest payload must be bytes")
    material = domain.encode("ascii") + b"\\x00v1\\x00" + u64be(len(payload)) + payload
    return hashlib.sha256(material).digest()


def domain_digest_hex(domain: str, payload: bytes) -> str:
    return domain_digest(domain, payload).hex()


def table_data_digest(rows: Iterable[bytes]) -> bytes:
    ordered = sorted(rows)
    row_digests = [domain_digest("CLEA-SQLITE-ROW", item) for item in ordered]
    return domain_digest("CLEA-SQLITE-TABLE-DATA", counted(row_digests))
