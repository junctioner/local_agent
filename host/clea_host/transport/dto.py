"""Frozen Native Messaging v1 DTOs and strict envelope/payload factories."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from typing import Literal

from ..domain.identifiers import HostSessionId, RequestId, TaskId
from ..domain.immutable_json import ImmutableJsonObject
from ..domain.value_objects import HexDigest, UtcTimestamp
from .strict_json import StrictJsonError, StrictJsonParser


class DtoValidationError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class NativeRequestType(str, Enum):
    HELLO = "hello"
    PING = "ping"
    TASK_SUBMIT = "task_submit"
    TASK_GET = "task_get"
    TASK_RESULT_GET = "task_result_get"


class NativeResponseType(str, Enum):
    HELLO_ACK = "hello_ack"
    PONG = "pong"
    TASK_ACK = "task_ack"
    TASK_QUERY_ACK = "task_query_ack"
    TASK_RESULT_QUERY_ACK = "task_result_query_ack"
    HOST_ERROR = "host_error"


class Capability(str, Enum):
    HEALTH_CHECK = "health_check"
    TASK_SUBMIT = "task_submit"
    TASK_QUERY = "task_query"
    TASK_RESULT_QUERY = "task_result_query"


@dataclass(frozen=True, slots=True)
class NativeRequest:
    protocol: Literal["CLEA-NM"]
    version: Literal[1]
    message_type: NativeRequestType
    request_id: RequestId
    payload: ImmutableJsonObject

    def __post_init__(self) -> None:
        if self.protocol != "CLEA-NM" or type(self.version) is not int or self.version != 1:
            raise ValueError("Native request protocol/version is invalid")
        if not isinstance(self.message_type, NativeRequestType):
            raise TypeError("Native request message_type must be NativeRequestType")
        if not isinstance(self.request_id, RequestId):
            raise TypeError("Native request request_id must be RequestId")
        if not isinstance(self.payload, ImmutableJsonObject):
            raise TypeError("Native request payload must be ImmutableJsonObject")


@dataclass(frozen=True, slots=True)
class HelloPayload:
    supported_versions: tuple[int, ...]
    extension_build: str
    requested_capabilities: tuple[Capability, ...]

    def __post_init__(self) -> None:
        if type(self.supported_versions) is not tuple or not self.supported_versions:
            raise TypeError("supported_versions must be a non-empty tuple")
        if any(type(item) is not int or item <= 0 for item in self.supported_versions):
            raise ValueError("supported_versions must contain positive integers")
        if len(set(self.supported_versions)) != len(self.supported_versions):
            raise ValueError("supported_versions must be unique")
        if type(self.extension_build) is not str or not 1 <= len(self.extension_build) <= 64:
            raise ValueError("extension_build must contain 1-64 characters")
        if type(self.requested_capabilities) is not tuple or any(
            not isinstance(item, Capability) for item in self.requested_capabilities
        ):
            raise TypeError("requested_capabilities must be a tuple of Capability values")
        if len(set(self.requested_capabilities)) != len(self.requested_capabilities):
            raise ValueError("requested_capabilities must be unique")


@dataclass(frozen=True, slots=True)
class PingPayload:
    client_timestamp: int | float | None = None

    def __post_init__(self) -> None:
        if self.client_timestamp is not None:
            if type(self.client_timestamp) not in (int, float):
                raise TypeError("client_timestamp must be numeric")
            if type(self.client_timestamp) is float and not math.isfinite(self.client_timestamp):
                raise ValueError("client_timestamp must be finite")


@dataclass(frozen=True, slots=True)
class TaskSubmitPayload:
    task: ImmutableJsonObject

    def __post_init__(self) -> None:
        if not isinstance(self.task, ImmutableJsonObject):
            raise TypeError("task must be ImmutableJsonObject")


@dataclass(frozen=True, slots=True)
class TaskQueryPayload:
    task_id: TaskId

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, TaskId):
            raise TypeError("task_id must be TaskId")


@dataclass(frozen=True, slots=True)
class TaskResultQueryPayload:
    task_id: TaskId

    def __post_init__(self) -> None:
        if not isinstance(self.task_id, TaskId):
            raise TypeError("task_id must be TaskId")


RequestPayload = HelloPayload | PingPayload | TaskSubmitPayload | TaskQueryPayload | TaskResultQueryPayload


class NativeRequestFactory:
    TOP_LEVEL_FIELDS = frozenset({"protocol", "version", "message_type", "request_id", "payload"})
    CAPABILITY_ORDER = (
        Capability.HEALTH_CHECK,
        Capability.TASK_SUBMIT,
        Capability.TASK_QUERY,
        Capability.TASK_RESULT_QUERY,
    )

    @classmethod
    def from_bytes(cls, raw: bytes, parser: StrictJsonParser | None = None) -> NativeRequest:
        try:
            message = (parser or StrictJsonParser()).parse(raw, require_object=True)
        except StrictJsonError as exc:
            code = "MESSAGE_TOO_LARGE" if exc.code == "MESSAGE_TOO_LARGE" else "INVALID_JSON"
            raise DtoValidationError(code, "Native Messaging frame is not valid strict JSON") from exc
        return cls.from_mapping(message)

    @classmethod
    def from_mapping(cls, message: dict) -> NativeRequest:
        if type(message) is not dict or set(message) != cls.TOP_LEVEL_FIELDS:
            raise DtoValidationError("INVALID_ENVELOPE", "Envelope fields are missing or unknown")
        if message["protocol"] != "CLEA-NM":
            raise DtoValidationError("INVALID_ENVELOPE", "Protocol identifier is invalid")
        version = message["version"]
        if type(version) is not int or version != 1:
            raise DtoValidationError("UNSUPPORTED_VERSION", "Protocol version is not supported")
        try:
            message_type = NativeRequestType(message["message_type"])
        except (TypeError, ValueError) as exc:
            raise DtoValidationError("MESSAGE_TYPE_NOT_ALLOWED", "Message type is not allowed") from exc
        try:
            request_id = RequestId(message["request_id"])
        except (TypeError, ValueError) as exc:
            raise DtoValidationError("REQUEST_ID_INVALID", "Request ID is invalid") from exc
        if type(message["payload"]) is not dict:
            raise DtoValidationError("INVALID_ENVELOPE", "Payload must be a JSON object")
        return NativeRequest(
            protocol="CLEA-NM",
            version=1,
            message_type=message_type,
            request_id=request_id,
            payload=ImmutableJsonObject(message["payload"]),
        )

    @classmethod
    def parse_payload(cls, request: NativeRequest) -> RequestPayload:
        payload = request.payload.to_dict()
        if request.message_type is NativeRequestType.HELLO:
            return cls._hello(payload)
        if request.message_type is NativeRequestType.PING:
            return cls._ping(payload)
        if request.message_type is NativeRequestType.TASK_SUBMIT:
            if set(payload) != {"task"} or type(payload["task"]) is not dict:
                raise DtoValidationError("INVALID_ENVELOPE", "Task submission payload must contain only an object task")
            return TaskSubmitPayload(ImmutableJsonObject(payload["task"]))
        if request.message_type in {NativeRequestType.TASK_GET, NativeRequestType.TASK_RESULT_GET}:
            if set(payload) != {"task_id"}:
                raise DtoValidationError("INVALID_ENVELOPE", "Task query payload must contain only task_id")
            try:
                task_id = TaskId(payload["task_id"])
            except (TypeError, ValueError) as exc:
                raise DtoValidationError("TASK_ID_INVALID", "Task ID format is invalid") from exc
            if request.message_type is NativeRequestType.TASK_GET:
                return TaskQueryPayload(task_id)
            return TaskResultQueryPayload(task_id)
        raise DtoValidationError("MESSAGE_TYPE_NOT_ALLOWED", "Message type is not allowed")

    @classmethod
    def _hello(cls, payload: dict) -> HelloPayload:
        if set(payload) != {"supported_versions", "extension_build", "requested_capabilities"}:
            raise DtoValidationError("INVALID_ENVELOPE", "Hello payload fields are invalid")
        versions = payload["supported_versions"]
        build = payload["extension_build"]
        requested = payload["requested_capabilities"]
        if (type(versions) is not list or not versions
                or any(type(item) is not int or item <= 0 for item in versions)
                or len(set(versions)) != len(versions)):
            raise DtoValidationError("INVALID_ENVELOPE", "Supported versions must be unique positive integers")
        if (type(build) is not str or not 1 <= len(build) <= 64
                or any(ord(ch) < 0x21 or ord(ch) > 0x7E for ch in build)):
            raise DtoValidationError("INVALID_ENVELOPE", "Extension build identifier is invalid")
        if (type(requested) is not list or any(type(item) is not str for item in requested)
                or len(set(requested)) != len(requested)):
            raise DtoValidationError("INVALID_ENVELOPE", "Requested capabilities must be unique strings")
        try:
            capabilities = tuple(Capability(item) for item in requested)
        except ValueError as exc:
            raise DtoValidationError("INVALID_ENVELOPE", "Requested capability is not allowed") from exc
        return HelloPayload(tuple(versions), build, capabilities)

    @staticmethod
    def _ping(payload: dict) -> PingPayload:
        if set(payload) - {"client_timestamp"}:
            raise DtoValidationError("INVALID_ENVELOPE", "Ping payload fields are invalid")
        timestamp = payload.get("client_timestamp")
        if timestamp is not None:
            if type(timestamp) not in (int, float) or (type(timestamp) is float and not math.isfinite(timestamp)):
                raise DtoValidationError("INVALID_ENVELOPE", "Client timestamp must be a finite JSON number")
        return PingPayload(timestamp)


@dataclass(frozen=True, slots=True)
class HelloAckPayload:
    selected_version: Literal[1]
    host_version: str
    host_instance_id: HostSessionId
    capabilities: tuple[Capability, ...]
    execution_enabled: Literal[False] = False

    def __post_init__(self) -> None:
        if type(self.selected_version) is not int or self.selected_version != 1:
            raise ValueError("selected_version must be integer 1")
        if type(self.host_version) is not str or not 1 <= len(self.host_version) <= 64:
            raise ValueError("host_version must contain 1-64 characters")
        if not isinstance(self.host_instance_id, HostSessionId):
            raise TypeError("host_instance_id must be HostSessionId")
        if type(self.capabilities) is not tuple or any(not isinstance(x, Capability) for x in self.capabilities):
            raise TypeError("capabilities must be a tuple of Capability values")
        ordered = tuple(capability for capability in NativeRequestFactory.CAPABILITY_ORDER
                        if capability in self.capabilities)
        if (len(set(self.capabilities)) != len(self.capabilities)
                or ordered != self.capabilities or self.execution_enabled is not False):
            raise ValueError("hello_ack capabilities or execution flag is invalid")


@dataclass(frozen=True, slots=True)
class PongPayload:
    host_uptime_seconds: int | float
    execution_enabled: Literal[False] = False

    def __post_init__(self) -> None:
        if type(self.host_uptime_seconds) not in (int, float):
            raise TypeError("host_uptime_seconds must be numeric")
        if not math.isfinite(self.host_uptime_seconds) or self.host_uptime_seconds < 0:
            raise ValueError("host_uptime_seconds must be finite and non-negative")
        if self.execution_enabled is not False:
            raise ValueError("execution_enabled must remain false")


@dataclass(frozen=True, slots=True)
class TaskAckPayload:
    accepted: Literal[True]
    duplicate: bool
    task_id: TaskId
    status: Literal["received"]
    created_at: UtcTimestamp
    execution_enabled: Literal[False] = False

    def __post_init__(self) -> None:
        if self.accepted is not True or type(self.duplicate) is not bool:
            raise ValueError("task_ack acceptance fields are invalid")
        if not isinstance(self.task_id, TaskId) or self.status != "received":
            raise ValueError("task_ack task identity or status is invalid")
        if not isinstance(self.created_at, UtcTimestamp) or self.execution_enabled is not False:
            raise ValueError("task_ack timestamp or execution flag is invalid")


@dataclass(frozen=True, slots=True)
class TaskQueryAckPayload:
    found: bool
    task_id: TaskId
    payload_sha256: HexDigest | None = None
    status: Literal["received"] | None = None
    created_at: UtcTimestamp | None = None
    updated_at: UtcTimestamp | None = None
    result: None = None
    execution_enabled: Literal[False] = False

    def __post_init__(self) -> None:
        if type(self.found) is not bool or not isinstance(self.task_id, TaskId):
            raise ValueError("task_query_ack identity fields are invalid")
        if self.found:
            if (not isinstance(self.payload_sha256, HexDigest) or self.status != "received"
                    or not isinstance(self.created_at, UtcTimestamp)
                    or not isinstance(self.updated_at, UtcTimestamp)):
                raise ValueError("found task_query_ack requires its complete metadata")
        elif any(x is not None for x in (self.payload_sha256, self.status, self.created_at, self.updated_at, self.result)):
            raise ValueError("not-found task_query_ack must not contain task metadata")
        if self.result is not None or self.execution_enabled is not False:
            raise ValueError("task_query_ack result or execution flag is invalid")


@dataclass(frozen=True, slots=True)
class TaskResultQueryAckPayload:
    found: bool
    task_id: TaskId
    result: ImmutableJsonObject | None = None
    result_sha256: HexDigest | None = None
    recorded_at: UtcTimestamp | None = None
    execution_verified: Literal[False] = False
    execution_enabled: Literal[False] = False

    def __post_init__(self) -> None:
        if type(self.found) is not bool or not isinstance(self.task_id, TaskId):
            raise ValueError("task_result_query_ack identity fields are invalid")
        if self.found:
            if (not isinstance(self.result, ImmutableJsonObject)
                    or not isinstance(self.result_sha256, HexDigest)
                    or not isinstance(self.recorded_at, UtcTimestamp)):
                raise ValueError("found task_result_query_ack requires its result metadata")
        elif any(x is not None for x in (self.result, self.result_sha256, self.recorded_at)):
            raise ValueError("not-found task_result_query_ack must not contain result metadata")
        if self.execution_verified is not False or self.execution_enabled is not False:
            raise ValueError("task_result_query_ack execution flags must remain false")


@dataclass(frozen=True, slots=True)
class HostErrorPayload:
    code: str
    message: str
    retryable: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.code, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", self.code):
            raise ValueError("Host error code must be a stable uppercase identifier")
        if not isinstance(self.message, str) or not 1 <= len(self.message) <= 512:
            raise ValueError("Host error message must contain 1-512 characters")
        if type(self.retryable) is not bool:
            raise TypeError("retryable must be a boolean")


ResponsePayload = (
    HelloAckPayload | PongPayload | TaskAckPayload | TaskQueryAckPayload
    | TaskResultQueryAckPayload | HostErrorPayload
)


@dataclass(frozen=True, slots=True)
class NativeResponse:
    protocol: Literal["CLEA-NM"]
    version: Literal[1]
    message_type: NativeResponseType
    request_id: RequestId
    payload: ResponsePayload

    def __post_init__(self) -> None:
        expected = {
            NativeResponseType.HELLO_ACK: HelloAckPayload,
            NativeResponseType.PONG: PongPayload,
            NativeResponseType.TASK_ACK: TaskAckPayload,
            NativeResponseType.TASK_QUERY_ACK: TaskQueryAckPayload,
            NativeResponseType.TASK_RESULT_QUERY_ACK: TaskResultQueryAckPayload,
            NativeResponseType.HOST_ERROR: HostErrorPayload,
        }
        if self.protocol != "CLEA-NM" or type(self.version) is not int or self.version != 1:
            raise ValueError("Native response protocol/version is invalid")
        if not isinstance(self.message_type, NativeResponseType):
            raise TypeError("Native response message_type must be NativeResponseType")
        if not isinstance(self.request_id, RequestId):
            raise TypeError("Native response request_id must be RequestId")
        if not isinstance(self.payload, expected[self.message_type]):
            raise TypeError("Native response payload does not match message_type")

    def to_mapping(self) -> dict:
        return {
            "protocol": self.protocol,
            "version": self.version,
            "message_type": self.message_type.value,
            "request_id": self.request_id.value,
            "payload": _payload_mapping(self.payload),
        }


class NativeResponseFactory:
    @staticmethod
    def create(request: NativeRequest, payload: ResponsePayload) -> NativeResponse:
        response_types = {
            HelloAckPayload: NativeResponseType.HELLO_ACK,
            PongPayload: NativeResponseType.PONG,
            TaskAckPayload: NativeResponseType.TASK_ACK,
            TaskQueryAckPayload: NativeResponseType.TASK_QUERY_ACK,
            TaskResultQueryAckPayload: NativeResponseType.TASK_RESULT_QUERY_ACK,
            HostErrorPayload: NativeResponseType.HOST_ERROR,
        }
        response_type = response_types.get(type(payload))
        if response_type is None:
            raise TypeError("Unsupported Native Messaging response payload")
        return NativeResponse("CLEA-NM", 1, response_type, request.request_id, payload)


def _payload_mapping(value):
    if isinstance(value, (TaskId, RequestId, HostSessionId, HexDigest, UtcTimestamp)):
        return value.value
    if isinstance(value, ImmutableJsonObject):
        return value.to_dict()
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {item.name: _payload_mapping(getattr(value, item.name)) for item in fields(value)}
    if isinstance(value, tuple):
        return [_payload_mapping(item) for item in value]
    if isinstance(value, list):
        return [_payload_mapping(item) for item in value]
    if isinstance(value, dict):
        return {key: _payload_mapping(item) for key, item in value.items()}
    return value
