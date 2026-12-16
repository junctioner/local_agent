"""Append-only, sequence-ranged audit hash profile validation."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Iterable

from ..jcs_canonicalizer import Rfc8785Canonicalizer

PROFILE_KEY_PREFIX = "audit_hash_profile_range:"
PROFILE_KEY_WIDTH = 19
GENESIS_VERSION = "clea-audit-genesis-v1"
CANONICALIZATION_VERSION = "clea-event-jcs-v1"
HASH_ALGORITHM_VERSION = "clea-event-hash-v1"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"
_PROFILE_VALUE_KEYS = {
    "start_sequence",
    "canonicalization_version",
    "hash_algorithm_version",
}


@dataclass(frozen=True, slots=True)
class HashProfile:
    start_sequence: int
    canonicalization_version: str
    hash_algorithm_version: str

    def __post_init__(self) -> None:
        if type(self.start_sequence) is not int or self.start_sequence < 1:
            raise ValueError("profile start_sequence must be a positive integer")
        if self.canonicalization_version != CANONICALIZATION_VERSION:
            raise ValueError("unsupported canonicalization profile")
        if self.hash_algorithm_version != HASH_ALGORITHM_VERSION:
            raise ValueError("unsupported hash algorithm profile")


def profile_key(start_sequence: int) -> str:
    if type(start_sequence) is not int or start_sequence < 1:
        raise ValueError("start_sequence must be a positive integer")
    return PROFILE_KEY_PREFIX + str(start_sequence).zfill(PROFILE_KEY_WIDTH)


def parse_profile_row(key: str, value: str) -> HashProfile:
    if not isinstance(key, str) or not isinstance(value, str):
        raise TypeError("profile key and value must be strings")
    match = re.fullmatch(
        re.escape(PROFILE_KEY_PREFIX) + r"([0-9]{19})", key
    )
    if match is None:
        raise ValueError("invalid hash profile metadata key")
    start = int(match.group(1))
    try:
        parsed: Any = json.loads(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("hash profile value is not valid JSON") from exc
    if type(parsed) is not dict or set(parsed) != _PROFILE_VALUE_KEYS:
        raise ValueError("hash profile value has an invalid shape")
    if type(parsed["start_sequence"]) is not int or parsed["start_sequence"] != start:
        raise ValueError("hash profile key/value sequence mismatch")
    # Require canonical JCS bytes, not merely semantically equivalent JSON.
    canonical = Rfc8785Canonicalizer().canonicalize(
        __import__("host.clea_host.domain.immutable_json", fromlist=["ImmutableJsonObject"])
        .ImmutableJsonObject(parsed)
    )
    if canonical.decode("utf-8") != value:
        raise ValueError("hash profile value is not canonical JCS")
    return HashProfile(
        start_sequence=start,
        canonicalization_version=parsed["canonicalization_version"],
        hash_algorithm_version=parsed["hash_algorithm_version"],
    )


def validate_profile_ranges(
    rows: Iterable[tuple[str, str]],
    *,
    canonicalization_metadata: str,
    hash_algorithm_metadata: str,
) -> tuple[HashProfile, ...]:
    """Validate a complete non-overlapping profile history beginning at sequence 1."""
    profiles = tuple(sorted((parse_profile_row(k, v) for k, v in rows),
                            key=lambda item: item.start_sequence))
    if not profiles or profiles[0].start_sequence != 1:
        raise ValueError("hash profile history must begin at sequence 1")
    if len({item.start_sequence for item in profiles}) != len(profiles):
        raise ValueError("duplicate hash profile start sequence")
    if profiles[-1].canonicalization_version != canonicalization_metadata:
        raise ValueError("latest canonicalization metadata does not match profile history")
    if profiles[-1].hash_algorithm_version != hash_algorithm_metadata:
        raise ValueError("latest hash algorithm metadata does not match profile history")
    return profiles


def profile_for_sequence(
    profiles: tuple[HashProfile, ...], sequence_no: int
) -> HashProfile:
    if type(sequence_no) is not int or sequence_no < 1 or not profiles:
        raise ValueError("a positive sequence and non-empty profile history are required")
    selected = None
    for profile in profiles:
        if profile.start_sequence > sequence_no:
            break
        selected = profile
    if selected is None:
        raise ValueError("no hash profile covers the requested sequence")
    return selected
