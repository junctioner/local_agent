"""Read-only loader for immutable audit JSON Schema package resources."""
from __future__ import annotations

from importlib.resources import files
from typing import Any

from .strict_json import parse_strict_json_object


_SCHEMA_PACKAGE = "host.clea_host.infrastructure.audit.schemas"
_MANIFEST_NAME = "manifest.v1.json"
_MAX_SCHEMA_BYTES = 262_144


class PackagedEventSchemaLoader:
    """Loads only named package resources; no filesystem or network fallback."""

    def __init__(self, package: str = _SCHEMA_PACKAGE) -> None:
        if type(package) is not str or not package:
            raise ValueError("schema package name is required")
        self._package = package
        self._cache: dict[tuple[str, int], dict[str, Any]] = {}

    def load(self, event_type: str, schema_version: int) -> dict[str, Any]:
        if type(event_type) is not str or not event_type or any(
            part in event_type for part in ("/", "\\", "..")
        ):
            raise ValueError("invalid event type resource key")
        if type(schema_version) is not int or schema_version <= 0:
            raise ValueError("schema version must be a positive integer")
        key = (event_type, schema_version)
        cached = self._cache.get(key)
        if cached is not None:
            return dict(cached)
        name = f"{event_type}.v{schema_version}.schema.json"
        try:
            raw = files(self._package).joinpath(name).read_bytes()
        except (FileNotFoundError, ModuleNotFoundError, OSError) as exc:
            raise ValueError(f"packaged event schema is missing: {key}") from exc
        schema = parse_strict_json_object(
            raw, max_bytes=_MAX_SCHEMA_BYTES, max_depth=32, max_nodes=20_000
        )
        self._cache[key] = schema
        return dict(schema)

    def load_manifest(self) -> dict[str, Any]:
        try:
            raw = files(self._package).joinpath(_MANIFEST_NAME).read_bytes()
        except (FileNotFoundError, ModuleNotFoundError, OSError) as exc:
            raise ValueError("packaged event schema manifest is missing") from exc
        return parse_strict_json_object(
            raw, max_bytes=_MAX_SCHEMA_BYTES, max_depth=16, max_nodes=20_000
        )
