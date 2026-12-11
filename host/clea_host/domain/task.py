"""Immutable task request entity produced by the TaskRequestFactory."""
from __future__ import annotations

from dataclasses import dataclass

from .identifiers import TaskId
from .immutable_json import ImmutableJsonObject
from .value_objects import HexDigest


@dataclass(frozen=True, slots=True)
class TaskDigest:
    value: HexDigest

    def __post_init__(self) -> None:
        if not isinstance(self.value, HexDigest):
            raise TypeError("TaskDigest must wrap HexDigest")


@dataclass(frozen=True, slots=True)
class TaskRequest:
    protocol: str
    version: str
    task_id: TaskId
    task_type: str
    title: str
    executor: str
    action: str
    parameters: ImmutableJsonObject
    description: str | None
    confirmation: str | None
    result_mode: str | None
    timeout_seconds: int | None
    depends_on: tuple[str, ...] | None
    metadata: ImmutableJsonObject | None
    validated_payload: ImmutableJsonObject
    canonical_payload_bytes: bytes
    task_digest: TaskDigest
    canonicalization_version: str
