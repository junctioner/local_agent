"""Strict JSON decoding for audit payloads.

Duplicate object keys and non-JSON numeric constants are rejected before any
mapping is handed to schema validation. Resource limits are enforced after
decoding and before canonicalization.
"""
from __future__ import annotations

import json
import math
from typing import Any


class DuplicateJsonKeyError(ValueError):
    """Raised when a JSON object contains the same key more than once."""


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJsonKeyError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-JSON numeric constant is not allowed: {value}")


def _finite_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("non-finite JSON number is not allowed")
    return parsed


def _enforce_tree_limits(value: Any, *, max_depth: int, max_nodes: int) -> None:
    stack: list[tuple[Any, int]] = [(value, 1)]
    nodes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if nodes > max_nodes:
            raise ValueError("JSON document exceeds the maximum node count")
        if depth > max_depth:
            raise ValueError("JSON document exceeds the maximum nesting depth")
        if isinstance(current, dict):
            stack.extend((child, depth + 1) for child in current.values())
        elif isinstance(current, list):
            stack.extend((child, depth + 1) for child in current)


def parse_strict_json_object(
    source: str | bytes,
    *,
    max_bytes: int = 65_536,
    max_depth: int = 8,
    max_nodes: int = 2_048,
) -> dict[str, Any]:
    """Decode one bounded JSON object, rejecting duplicate keys and extensions."""
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if type(max_depth) is not int or max_depth <= 0:
        raise ValueError("max_depth must be a positive integer")
    if type(max_nodes) is not int or max_nodes <= 0:
        raise ValueError("max_nodes must be a positive integer")

    if isinstance(source, bytes):
        if len(source) > max_bytes:
            raise ValueError("JSON document exceeds the maximum byte length")
        try:
            text = source.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ValueError("JSON document must be valid UTF-8") from exc
    elif type(source) is str:
        try:
            encoded = source.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise ValueError("JSON document contains invalid Unicode") from exc
        if len(encoded) > max_bytes:
            raise ValueError("JSON document exceeds the maximum byte length")
        text = source
    else:
        raise TypeError("JSON source must be str or bytes")

    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicate_keys,
            parse_constant=_reject_constant,
            parse_float=_finite_float,
        )
    except (json.JSONDecodeError, DuplicateJsonKeyError, ValueError) as exc:
        raise ValueError(f"invalid strict JSON: {exc}") from exc

    if type(value) is not dict:
        raise ValueError("JSON document root must be an object")
    _enforce_tree_limits(value, max_depth=max_depth, max_nodes=max_nodes)
    return value
