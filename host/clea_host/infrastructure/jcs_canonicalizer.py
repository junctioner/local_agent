"""RFC 8785 canonicalization and SHA-256 digest adapters."""
from __future__ import annotations

import hashlib

import rfc8785

from ..domain.errors import CanonicalizationFailure
from ..domain.immutable_json import ImmutableJsonObject
from ..domain.value_objects import HexDigest

CANONICALIZATION_VERSION = "rfc8785/1"


class Rfc8785Canonicalizer:
    version = CANONICALIZATION_VERSION

    def canonicalize(self, value: ImmutableJsonObject) -> bytes:
        if not isinstance(value, ImmutableJsonObject):
            raise TypeError("Rfc8785Canonicalizer requires ImmutableJsonObject")
        try:
            return rfc8785.dumps(value.to_dict())
        except rfc8785.CanonicalizationError as exc:
            raise CanonicalizationFailure("JCS input is outside the supported I-JSON domain") from exc


class Sha256DigestProvider:
    algorithm = "sha256"

    def digest(self, canonical_bytes: bytes) -> HexDigest:
        if type(canonical_bytes) is not bytes or not canonical_bytes:
            raise TypeError("SHA-256 input must be non-empty canonical bytes")
        return HexDigest(hashlib.sha256(canonical_bytes).hexdigest())
