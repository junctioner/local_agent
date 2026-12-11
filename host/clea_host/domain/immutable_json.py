"""Deeply immutable JSON values for transport and domain boundaries."""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Any, TypeAlias

JsonScalar: TypeAlias = None | bool | int | float | str
FrozenJsonValue: TypeAlias = JsonScalar | tuple["FrozenJsonValue", ...] | Mapping[str, "FrozenJsonValue"]


def freeze_json_value(value: Any) -> FrozenJsonValue:
    """Copy a standard JSON value into recursively immutable containers."""
    if value is None or type(value) in (bool, int, str):
        return value
    if type(value) is float:
        if not isfinite(value):
            raise ValueError("JSON numbers must be finite")
        return value
    if type(value) is list:
        return tuple(freeze_json_value(item) for item in value)
    if type(value) is dict:
        frozen: dict[str, FrozenJsonValue] = {}
        for key, child in value.items():
            if type(key) is not str:
                raise TypeError("JSON object keys must be strings")
            frozen[key] = freeze_json_value(child)
        return MappingProxyType(frozen)
    raise TypeError("value is not a standard JSON value")


def thaw_json_value(value: FrozenJsonValue) -> Any:
    """Return a fresh mutable JSON tree; internal containers never escape."""
    if isinstance(value, Mapping):
        return {key: thaw_json_value(child) for key, child in value.items()}
    if isinstance(value, tuple):
        return [thaw_json_value(child) for child in value]
    return value


@dataclass(frozen=True, slots=True, init=False)
class ImmutableJsonObject(Mapping[str, FrozenJsonValue]):
    _data: Mapping[str, FrozenJsonValue]

    def __init__(self, value: Mapping[str, Any]):
        if not isinstance(value, Mapping):
            raise TypeError("ImmutableJsonObject requires a mapping")
        copied: dict[str, FrozenJsonValue] = {}
        for key, child in value.items():
            if type(key) is not str:
                raise TypeError("JSON object keys must be strings")
            copied[key] = freeze_json_value(child)
        object.__setattr__(self, "_data", MappingProxyType(copied))

    def __getitem__(self, key: str) -> FrozenJsonValue:
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict[str, Any]:
        """Return a deep mutable copy suitable for serialization."""
        return {key: thaw_json_value(value) for key, value in self._data.items()}
