"""Versioned, length-framed SHA-256 hash-chain primitives for audit events."""
from __future__ import annotations

import hashlib
import re


HASH_ALGORITHM_VERSION = "clea-event-hash-v1"
HASH_DOMAIN_SEPARATOR = b"CLEA-AUDIT-EVENT-HASH-V1\\x00"
GENESIS_VERSION = "clea-audit-genesis-v1"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"
_HEX_256 = re.compile(r"[0-9a-f]{64}\\Z")
_U64_MAX = (1 << 64) - 1


def frame(value: bytes) -> bytes:
    """Encode bytes as an unsigned-64-bit big-endian length followed by bytes."""
    if type(value) is not bytes:
        raise TypeError("frame value must be bytes")
    if len(value) > _U64_MAX:
        raise ValueError("frame value exceeds uint64 length")
    return len(value).to_bytes(8, "big") + value


def genesis_hash() -> str:
    """Return the fixed v1 chain genesis hash."""
    return hashlib.sha256(b"CLEA-AUDIT-GENESIS-V1").hexdigest()


def event_hash(canonical_event_utf8: bytes, previous_event_hash: str) -> str:
    """Hash canonical event bytes and the decoded previous hash using v1 framing.

    Canonicalization and event-schema validation intentionally happen upstream.
    This function never parses or rewrites the supplied canonical bytes.
    """
    if type(canonical_event_utf8) is not bytes or not canonical_event_utf8:
        raise TypeError("canonical event must be non-empty bytes")
    if not isinstance(previous_event_hash, str) or not _HEX_256.fullmatch(previous_event_hash):
        raise ValueError("previous event hash must be 64 lowercase hexadecimal characters")
    previous_hash_bytes = bytes.fromhex(previous_event_hash)
    preimage = (
        frame(HASH_DOMAIN_SEPARATOR)
        + frame(canonical_event_utf8)
        + frame(previous_hash_bytes)
    )
    return hashlib.sha256(preimage).hexdigest()
