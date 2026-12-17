"""Strict JSON Schema Draft 2020-12 validation adapter for CLEA contracts."""
from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError


class Draft202012SchemaValidator:
    """Validate payloads against registered Draft 2020-12 schemas."""

    def __init__(self) -> None:
        self._format_checker = FormatChecker()

    def __call__(self, schema: dict[str, Any], payload: dict[str, Any]) -> None:
        if type(schema) is not dict or type(payload) is not dict:
            raise TypeError("schema and payload must be JSON objects")
        try:
            Draft202012Validator.check_schema(schema)
            Draft202012Validator(schema, format_checker=self._format_checker).validate(payload)
        except SchemaError as exc:
            raise ValueError("registered JSON Schema is invalid") from exc
        except ValidationError as exc:
            location = "/".join(str(part) for part in exc.absolute_path)
            suffix = f" at {location}" if location else ""
            raise ValueError(f"payload violates registered JSON Schema{suffix}") from exc
