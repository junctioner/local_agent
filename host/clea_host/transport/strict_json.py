"""Bounded UTF-8 JSON parser that rejects duplicate keys and non-finite numbers."""
from __future__ import annotations

import json
from dataclasses import dataclass
from math import isfinite
from typing import Any


class StrictJsonError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class StrictJsonLimits:
    max_bytes: int = 256 * 1024
    max_depth: int = 16
    max_nodes: int = 10_000
    max_array_items: int = 256
    max_string_bytes: int = 8 * 1024

    def __post_init__(self) -> None:
        for name in ("max_bytes", "max_depth", "max_nodes", "max_array_items", "max_string_bytes"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")


class _DuplicateKeyError(ValueError):
    pass


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise StrictJsonError("NON_FINITE_NUMBER", "JSON constants must be finite numbers")


def _finite_float(value: str) -> float:
    parsed = float(value)
    if not isfinite(parsed):
        raise StrictJsonError("NON_FINITE_NUMBER", "JSON numbers must be finite")
    return parsed


def _utf8_length(value: str) -> int:
    try:
        return len(value.encode("utf-8"))
    except UnicodeEncodeError as exc:
        raise StrictJsonError("INVALID_JSON", "JSON string contains invalid Unicode") from exc


class StrictJsonParser:
    def __init__(self, limits: StrictJsonLimits | None = None):
        self.limits = limits or StrictJsonLimits()

    def parse(self, raw: bytes, *, require_object: bool = True) -> Any:
        if type(raw) is not bytes:
            raise TypeError("StrictJsonParser accepts UTF-8 bytes only")
        if len(raw) > self.limits.max_bytes:
            raise StrictJsonError("MESSAGE_TOO_LARGE", "JSON input exceeds the configured byte limit")
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise StrictJsonError("INVALID_UTF8", "JSON input is not valid UTF-8") from exc
        try:
            value = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
                parse_float=_finite_float,
            )
        except StrictJsonError:
            raise
        except _DuplicateKeyError as exc:
            raise StrictJsonError("DUPLICATE_JSON_KEY", "JSON object contains a duplicate key") from exc
        except (json.JSONDecodeError, RecursionError, ValueError) as exc:
            raise StrictJsonError("INVALID_JSON", "Input is not valid strict JSON") from exc

        if require_object and type(value) is not dict:
            raise StrictJsonError("TOP_LEVEL_TYPE_INVALID", "Top-level JSON value must be an object")
        self._check_limits(value)
        return value

    def _check_limits(self, root: Any) -> None:
        nodes = 0

        def visit(value: Any, depth: int) -> None:
            nonlocal nodes
            nodes += 1
            if nodes > self.limits.max_nodes:
                raise StrictJsonError("JSON_COMPLEXITY_LIMIT", "JSON node count exceeds the configured limit")
            if depth > self.limits.max_depth:
                raise StrictJsonError("JSON_DEPTH_LIMIT", "JSON nesting exceeds the configured depth limit")
            if value is None or type(value) in (bool, int):
                return
            if type(value) is float:
                if not isfinite(value):
                    raise StrictJsonError("NON_FINITE_NUMBER", "JSON numbers must be finite")
                return
            if type(value) is str:
                if _utf8_length(value) > self.limits.max_string_bytes:
                    raise StrictJsonError("STRING_TOO_LARGE", "JSON string exceeds the configured byte limit")
                return
            if type(value) is list:
                if len(value) > self.limits.max_array_items:
                    raise StrictJsonError("ARRAY_TOO_LARGE", "JSON array exceeds the configured item limit")
                for child in value:
                    visit(child, depth + 1)
                return
            if type(value) is dict:
                for key, child in value.items():
                    if type(key) is not str:
                        raise StrictJsonError("INVALID_JSON", "JSON object keys must be strings")
                    if _utf8_length(key) > self.limits.max_string_bytes:
                        raise StrictJsonError("STRING_TOO_LARGE", "JSON object key exceeds the configured byte limit")
                    visit(child, depth + 1)
                return
            raise StrictJsonError("INVALID_JSON", "Input contains a non-JSON value")

        visit(root, 0)
