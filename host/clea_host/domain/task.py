"""Immutable task request entity produced by the TaskRequestFactory."""
from __future__ import annotations

from dataclasses import dataclass

from .identifiers import TaskId
from .immutable_json import ImmutableJsonObject
from .value_objects import HexDigest


@dataclass(frozen=True, slots=True)
class TaskDigest:
    """Version-bound immutable TaskRevision digest."""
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
    payload_digest: HexDigest
    task_digest: TaskDigest
    schema_version: str
    canonicalization_version: str

    def __post_init__(self) -> None:
        if self.protocol != "CLEA" or self.version != "1.0":
            raise ValueError("TaskRequest protocol/version is invalid")
        if not isinstance(self.task_id, TaskId):
            raise TypeError("TaskRequest task_id must be TaskId")
        if not isinstance(self.parameters, ImmutableJsonObject):
            raise TypeError("TaskRequest parameters must be ImmutableJsonObject")
        if self.metadata is not None and not isinstance(self.metadata, ImmutableJsonObject):
            raise TypeError("TaskRequest metadata must be ImmutableJsonObject or None")
        if self.depends_on is not None and (
            type(self.depends_on) is not tuple or any(type(item) is not str for item in self.depends_on)
        ):
            raise TypeError("TaskRequest depends_on must be a tuple of strings or None")
        if not isinstance(self.validated_payload, ImmutableJsonObject):
            raise TypeError("TaskRequest validated_payload must be ImmutableJsonObject")
        if type(self.canonical_payload_bytes) is not bytes or not self.canonical_payload_bytes:
            raise ValueError("TaskRequest canonical payload must be non-empty bytes")
        if not isinstance(self.payload_digest, HexDigest):
            raise TypeError("TaskRequest payload_digest must be HexDigest")
        if not isinstance(self.task_digest, TaskDigest):
            raise TypeError("TaskRequest task_digest must be TaskDigest")
        if not isinstance(self.schema_version, str) or not self.schema_version:
            raise ValueError("TaskRequest schema_version is required")
        if not isinstance(self.canonicalization_version, str) or not self.canonicalization_version:
            raise ValueError("TaskRequest canonicalization_version is required")
