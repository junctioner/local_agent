"""Ports for canonical JSON bytes and cryptographic digest calculation."""
from __future__ import annotations

from typing import Protocol

from ..domain.immutable_json import ImmutableJsonObject
from ..domain.value_objects import HexDigest


class Canonicalizer(Protocol):
    version: str

    def canonicalize(self, value: ImmutableJsonObject) -> bytes:
        """Return RFC 8785 canonical UTF-8 bytes for an immutable JSON object."""
        ...


class DigestProvider(Protocol):
    algorithm: str

    def digest(self, canonical_bytes: bytes) -> HexDigest:
        """Digest canonical bytes without parsing or rewriting them."""
        ...
