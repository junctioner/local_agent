"""Strict Draft 2020-12 payload validation for audit events.

Schema acquisition is injected so callers can only validate against a loader
whose trust boundary is explicit. Production package loading and the complete
77-entry manifest gate are wired separately once all immutable resources exist.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError


@dataclass(frozen=True, slots=True)
class PayloadValidationIssue:
    instance_path: str
    schema_path: str
    message: str


class EventPayloadSchemaError(ValueError):
    """Raised when an event payload violates its registered JSON Schema."""

    def __init__(self, event_type: str, schema_version: int, issues: tuple[PayloadValidationIssue, ...]):
        self.event_type = event_type
        self.schema_version = schema_version
        self.issues = issues
        summary = "; ".join(
            f"{issue.instance_path or '#'}: {issue.message}" for issue in issues
        )
        super().__init__(f"invalid payload for {event_type}@{schema_version}: {summary}")


class JsonSchemaEventPayloadValidator:
    """Validates payload objects against Draft 2020-12 schemas supplied by a trusted loader."""

    def __init__(self, schema_loader: Callable[[str, int], Mapping[str, Any]]) -> None:
        if not callable(schema_loader):
            raise TypeError("schema_loader must be callable")
        self._schema_loader = schema_loader
        self._compiled: dict[tuple[str, int], Draft202012Validator] = {}

    def _validator(self, event_type: str, schema_version: int) -> Draft202012Validator:
        key = (event_type, schema_version)
        cached = self._compiled.get(key)
        if cached is not None:
            return cached
        schema = self._schema_loader(event_type, schema_version)
        if not isinstance(schema, Mapping):
            raise TypeError(f"schema resource must be an object: {key}")
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            raise ValueError(f"unsupported JSON Schema dialect: {key}")
        if schema.get("event_type") != event_type:
            raise ValueError(f"schema event_type mismatch: {key}")
        if type(schema.get("event_schema_version")) is not int or schema["event_schema_version"] != schema_version:
            raise ValueError(f"schema version mismatch: {key}")
        payload_schema = schema.get("properties", {}).get("payload")
        if not isinstance(payload_schema, Mapping):
            raise ValueError(f"schema must define a payload object schema: {key}")
        try:
            Draft202012Validator.check_schema(payload_schema)
        except SchemaError as exc:
            raise ValueError(f"invalid packaged payload schema: {key}: {exc.message}") from exc
        validator = Draft202012Validator(payload_schema)
        self._compiled[key] = validator
        return validator

    def validate(
        self,
        event_type: str,
        schema_version: int,
        envelope: Mapping[str, Any],
        payload: Mapping[str, Any],
    ) -> None:
        if not isinstance(envelope, Mapping) or not isinstance(payload, Mapping):
            raise TypeError("event envelope and payload must be mappings")
        validator = self._validator(event_type, schema_version)
        errors = sorted(
            validator.iter_errors(dict(payload)),
            key=lambda error: (
                tuple(str(part) for part in error.absolute_path),
                tuple(str(part) for part in error.absolute_schema_path),
                error.message,
            ),
        )
        if errors:
            issues = tuple(
                PayloadValidationIssue(
                    instance_path="#" + "".join(
                        f"/{str(part).replace('~', '~0').replace('/', '~1')}"
                        for part in error.absolute_path
                    ),
                    schema_path="#" + "".join(
                        f"/{str(part).replace('~', '~0').replace('/', '~1')}"
                        for part in error.absolute_schema_path
                    ),
                    message=error.message,
                )
                for error in errors
            )
            raise EventPayloadSchemaError(event_type, schema_version, issues)
