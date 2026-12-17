"""Strict JSON Schema Draft 2020-12 validation adapter for CLEA contracts."""
from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError


class Draft202012SchemaValidator:
    """Validate payloads against registered Draft 2020-12 schemas.

    The registry owns schema authenticity and version policy. This adapter owns
    standards-compliant structural validation. It intentionally exposes only a
    stable, payload-free failure message to callers.
    """

    def __init__(self) -> None:
        self._format_checker = FormatChecker()

    def __call__(self, schema: dict[str, Any], payload: dict[str, Any]) -> None:
        if type(schema) is not dict or type(payload) is not dict:
            raise TypeError("schema and payload must be JSON objects")
        try:
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(
                schema,
                format_checker=self._format_checker,
            )
            validator.validate(payload)
        except SchemaError as exc:
            raise ValueError("registered JSON Schema is invalid") from exc
        except ValidationError as exc:
            # Do not include instance values or raw payload in diagnostics.
            location = "/".join(str(part) for part in exc.absolute_path)
            suffix = f" at {location}" if location else ""
            raise ValueError(f"payload violates registered JSON Schema{suffix}") from exc
