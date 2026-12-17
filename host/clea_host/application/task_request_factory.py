"""Strict CLEA Task Protocol 1.0 validation and immutable Domain mapping."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from typing import Protocol

from ..domain.identifiers import TaskId
from ..domain.immutable_json import ImmutableJsonObject
from ..domain.task import TaskDigest, TaskRequest
from ..domain.value_objects import HexDigest, SchemaFieldPath
from ..ports.canonicalizer import Canonicalizer, DigestProvider


TASK_REVISION_SCHEMA_VERSION = (
    "task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1"
)
TASK_REVISION_DIGEST_PROFILE = "clea-task-revision-jcs-sha256-v1"
TASK_REVISION_DOMAIN_SEPARATOR = b"CLEA-TASK-REVISION-DIGEST\\x00v1\\x00"


class TaskValidationError(ValueError):
    """Stable, redacted task validation failure."""

    def __init__(self, code: str, field_path: SchemaFieldPath, message: str):
        super().__init__(message)
        self.code = code
        self.field_path = field_path
        self.message = message


@dataclass(frozen=True, slots=True)
class CanonicalizedTaskPayload:
    canonical_bytes: bytes
    digest: HexDigest
    canonicalization_version: str

    def __post_init__(self) -> None:
        if type(self.canonical_bytes) is not bytes or not self.canonical_bytes:
            raise ValueError("canonical_bytes must be non-empty bytes")
        if not isinstance(self.digest, HexDigest):
            raise TypeError("digest must be HexDigest")
        if not isinstance(self.canonicalization_version, str) or not 1 <= len(self.canonicalization_version) <= 64:
            raise ValueError("canonicalization_version must contain 1-64 characters")


class TaskPayloadCanonicalizer(Protocol):
    """Injected canonicalization and version-bound TaskRevision digest boundary."""

    def canonicalize_task_payload(self, payload: ImmutableJsonObject) -> CanonicalizedTaskPayload:
        ...

    def calculate_task_revision_digest(
        self, payload: ImmutableJsonObject, *, task_protocol_schema_version: str
    ) -> HexDigest:
        ...


class DefaultTaskPayloadCanonicalizer:
    """Compose JCS, payload digest, and version-bound TaskRevision digest ports."""

    def __init__(self, canonicalizer: Canonicalizer, digest_provider: DigestProvider):
        if not isinstance(getattr(canonicalizer, "version", None), str) or not canonicalizer.version:
            raise TypeError("Canonicalizer must expose a non-empty version")
        if not callable(getattr(canonicalizer, "canonicalize", None)):
            raise TypeError("Canonicalizer port is incomplete")
        if not callable(getattr(digest_provider, "digest", None)):
            raise TypeError("DigestProvider port is incomplete")
        if getattr(digest_provider, "algorithm", None) != "sha256":
            raise ValueError("Task digest provider must use SHA-256")
        self._canonicalizer = canonicalizer
        self._digest_provider = digest_provider

    def canonicalize_task_payload(self, payload: ImmutableJsonObject) -> CanonicalizedTaskPayload:
        canonical_bytes = self._canonicalizer.canonicalize(payload)
        digest = self._digest_provider.digest(canonical_bytes)
        return CanonicalizedTaskPayload(
            canonical_bytes=canonical_bytes,
            digest=digest,
            canonicalization_version=self._canonicalizer.version,
        )

    def calculate_task_revision_digest(
        self, payload: ImmutableJsonObject, *, task_protocol_schema_version: str
    ) -> HexDigest:
        if not isinstance(payload, ImmutableJsonObject):
            raise TypeError("TaskRevision digest requires ImmutableJsonObject")
        if type(task_protocol_schema_version) is not str or not task_protocol_schema_version:
            raise ValueError("Task Protocol schema version is required")
        if self._canonicalizer.version != "rfc8785/1":
            raise ValueError("unsupported TaskRevision canonicalization profile")
        envelope = ImmutableJsonObject({
            "task_protocol_schema_version": task_protocol_schema_version,
            "canonicalization_profile": self._canonicalizer.version,
            "digest_profile": TASK_REVISION_DIGEST_PROFILE,
            "payload": payload.to_dict(),
        })
        envelope_bytes = self._canonicalizer.canonicalize(envelope)
        return self._digest_provider.digest(TASK_REVISION_DOMAIN_SEPARATOR + envelope_bytes)


class TaskRequestFactory:
    REQUIRED_FIELDS = frozenset({
        "protocol", "version", "task_id", "task_type", "title",
        "executor", "action", "parameters",
    })
    OPTIONAL_FIELDS = frozenset({
        "description", "confirmation", "result_mode", "timeout_seconds",
        "depends_on", "metadata",
    })
    TASK_TYPES = frozenset({"command", "file", "code", "git", "data", "workflow", "python"})
    EXECUTORS = frozenset({"powershell", "git", "python", "file", "data", "workflow"})
    CONFIRMATIONS = frozenset({"required", "recommended", "none"})
    MAX_TASK_BYTES = 64 * 1024
    MAX_DEPTH = 16
    MAX_NODES = 10_000
    MAX_ARRAY_ITEMS = 256
    MAX_STRING_BYTES = 8 * 1024

    def __init__(self, canonicalizer: TaskPayloadCanonicalizer):
        if (canonicalizer is None
                or not callable(getattr(canonicalizer, "canonicalize_task_payload", None))
                or not callable(getattr(canonicalizer, "calculate_task_revision_digest", None))):
            raise TypeError("TaskRequestFactory requires payload and TaskRevision canonicalization")
        self._canonicalizer = canonicalizer

    @staticmethod
    def _fail(code: str, path: tuple[str | int, ...], message: str) -> None:
        raise TaskValidationError(code, SchemaFieldPath.from_segments(*path), message)

    def from_untrusted_json(self, task: dict) -> TaskRequest:
        if type(task) is not dict:
            self._fail("TASK_INVALID", (), "Task must be a JSON object")

        keys = set(task)
        missing = self.REQUIRED_FIELDS - keys
        unknown = keys - self.REQUIRED_FIELDS - self.OPTIONAL_FIELDS
        if missing:
            field = sorted(missing)[0]
            self._fail("TASK_FIELDS_INVALID", (field,), "Required task field is missing")
        if unknown:
            self._fail("TASK_FIELDS_INVALID", ("*",), "Task contains an unknown field")

        if type(task["protocol"]) is not str or task["protocol"] != "CLEA":
            self._fail("TASK_VERSION_UNSUPPORTED", ("protocol",), "Only CLEA task protocol 1.0 is accepted")
        if type(task["version"]) is not str or task["version"] != "1.0":
            self._fail("TASK_VERSION_UNSUPPORTED", ("version",), "Only CLEA task protocol 1.0 is accepted")

        try:
            task_id = TaskId(task["task_id"])
        except (TypeError, ValueError):
            self._fail("TASK_ID_INVALID", ("task_id",), "Task ID format is invalid")

        task_type = task["task_type"]
        if type(task_type) is not str or task_type not in self.TASK_TYPES:
            self._fail("TASK_TYPE_INVALID", ("task_type",), "Task type is not supported")

        title = task["title"]
        if type(title) is not str or not title.strip() or len(title) > 160:
            self._fail("TASK_TITLE_INVALID", ("title",), "Task title must contain 1-160 characters")

        executor = task["executor"]
        if type(executor) is not str or executor not in self.EXECUTORS:
            self._fail("TASK_EXECUTOR_INVALID", ("executor",), "Executor is not supported")

        action = task["action"]
        if type(action) is not str or not action.strip() or len(action) > 80:
            self._fail("TASK_ACTION_INVALID", ("action",), "Action must contain 1-80 characters")

        if task_type == "git" and executor != "git":
            self._fail("TASK_EXECUTOR_MISMATCH", ("executor",), "Git tasks must use the git executor")
        if task_type == "python" and executor != "python":
            self._fail("TASK_EXECUTOR_MISMATCH", ("executor",), "Python tasks must use the python executor")

        parameters = task["parameters"]
        if type(parameters) is not dict:
            self._fail("TASK_PARAMETERS_INVALID", ("parameters",), "Parameters must be an object")

        description = task.get("description")
        if "description" in task and (type(description) is not str or len(description) > 2000):
            self._fail("TASK_DESCRIPTION_INVALID", ("description",), "Description is invalid")

        confirmation = task.get("confirmation")
        if "confirmation" in task and (type(confirmation) is not str or confirmation not in self.CONFIRMATIONS):
            self._fail("TASK_CONFIRMATION_INVALID", ("confirmation",), "Confirmation value is invalid")

        result_mode = task.get("result_mode")
        if "result_mode" in task and (type(result_mode) is not str or result_mode != "draft"):
            self._fail("TASK_RESULT_MODE_INVALID", ("result_mode",), "Only draft result mode is accepted")

        timeout_seconds = task.get("timeout_seconds")
        if "timeout_seconds" in task and (
            type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 600
        ):
            self._fail("TASK_TIMEOUT_INVALID", ("timeout_seconds",), "Timeout must be an integer from 1 to 600")

        depends_on = task.get("depends_on")
        if "depends_on" in task:
            if (type(depends_on) is not list or len(depends_on) > 100
                    or any(type(item) is not str or len(item) > 128 for item in depends_on)
                    or len(set(depends_on)) != len(depends_on)):
                self._fail("TASK_DEPENDENCIES_INVALID", ("depends_on",),
                           "Dependencies must be unique task ID strings")

        metadata = task.get("metadata")
        if "metadata" in task and type(metadata) is not dict:
            self._fail("TASK_METADATA_INVALID", ("metadata",), "Metadata must be an object")

        self._check_json_tree(task)

        try:
            compact_size = len(json.dumps(
                task, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode("utf-8"))
        except (TypeError, ValueError, UnicodeEncodeError):
            self._fail("TASK_JSON_INVALID", (), "Task contains a value that is not valid JSON")
        if compact_size > self.MAX_TASK_BYTES:
            self._fail("TASK_TOO_LARGE", (), "Task exceeds the 64 KiB task limit")

        try:
            immutable_payload = ImmutableJsonObject(task)
            canonicalized = self._canonicalizer.canonicalize_task_payload(immutable_payload)
            task_digest = self._canonicalizer.calculate_task_revision_digest(
                immutable_payload, task_protocol_schema_version=task["version"]
            )
        except TaskValidationError:
            raise
        except Exception:
            self._fail("TASK_JSON_INVALID", (), "Task canonicalization failed")
        if not isinstance(canonicalized, CanonicalizedTaskPayload) or not isinstance(task_digest, HexDigest):
            self._fail("TASK_JSON_INVALID", (), "Canonicalizer returned an invalid result")
        if len(canonicalized.canonical_bytes) > self.MAX_TASK_BYTES:
            self._fail("TASK_TOO_LARGE", (), "Canonical task exceeds the 64 KiB task limit")

        return TaskRequest(
            protocol="CLEA",
            version="1.0",
            task_id=task_id,
            task_type=task_type,
            title=title,
            executor=executor,
            action=action,
            parameters=ImmutableJsonObject(parameters),
            description=description,
            confirmation=confirmation,
            result_mode=result_mode,
            timeout_seconds=timeout_seconds,
            depends_on=tuple(depends_on) if depends_on is not None else None,
            metadata=ImmutableJsonObject(metadata) if metadata is not None else None,
            validated_payload=immutable_payload,
            canonical_payload_bytes=canonicalized.canonical_bytes,
            payload_digest=canonicalized.digest,
            task_digest=TaskDigest(task_digest),
            schema_version=TASK_REVISION_SCHEMA_VERSION,
            canonicalization_version=canonicalized.canonicalization_version,
        )

    def _check_json_tree(self, root: dict) -> None:
        nodes = 0

        def visit(value, depth: int, path: tuple[str | int, ...]) -> None:
            nonlocal nodes
            nodes += 1
            if nodes > self.MAX_NODES:
                self._fail("TASK_COMPLEXITY_LIMIT", path, "Task contains too many JSON values")
            if depth > self.MAX_DEPTH:
                self._fail("TASK_COMPLEXITY_LIMIT", path, "Task nesting exceeds the supported depth")
            if value is None or type(value) in (bool, int):
                return
            if type(value) is float:
                if not math.isfinite(value):
                    self._fail("TASK_JSON_INVALID", path, "Task contains a non-finite number")
                return
            if type(value) is str:
                try:
                    size = len(value.encode("utf-8"))
                except UnicodeEncodeError:
                    self._fail("TASK_JSON_INVALID", path, "Task contains invalid Unicode")
                if size > self.MAX_STRING_BYTES:
                    self._fail("TASK_COMPLEXITY_LIMIT", path, "Task string exceeds the supported byte limit")
                return
            if type(value) is list:
                if len(value) > self.MAX_ARRAY_ITEMS:
                    self._fail("TASK_COMPLEXITY_LIMIT", path, "Task array exceeds the supported item limit")
                for index, child in enumerate(value):
                    visit(child, depth + 1, path + (index,))
                return
            if type(value) is dict:
                for key, child in value.items():
                    if type(key) is not str:
                        self._fail("TASK_JSON_INVALID", path, "Task object key is invalid")
                    try:
                        key_size = len(key.encode("utf-8"))
                    except UnicodeEncodeError:
                        self._fail("TASK_JSON_INVALID", path, "Task object key contains invalid Unicode")
                    if key_size > self.MAX_STRING_BYTES:
                        self._fail("TASK_COMPLEXITY_LIMIT", path, "Task object key exceeds the supported byte limit")
                    # Do not echo arbitrary user-defined key names in SchemaFieldPath.
                    visit(child, depth + 1, path + ("*",))
                return
            self._fail("TASK_JSON_INVALID", path, "Task contains a non-JSON value")

        visit(root, 0, ())
