"""Fail-closed registry for package-local event JSON Schemas."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from importlib import resources
from typing import Any, Callable

from jsonschema import Draft202012Validator, SchemaError

from ...domain.immutable_json import ImmutableJsonObject
from ..jcs_canonicalizer import Rfc8785Canonicalizer


class EventSchemaRegistryError(ValueError):
    """The local schema registry is missing, ambiguous, or corrupt."""


@dataclass(frozen=True, slots=True)
class SchemaEntry:
    event_type: str
    schema_version: int
    schema_resource_path: str
    schema_sha256: str
    read_allowed: bool
    write_allowed: bool
    introduced_in: str
    deprecated_in: str | None = None


@dataclass(frozen=True, slots=True)
class ValidatedSchema:
    entry: SchemaEntry
    schema: dict[str, Any]


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise EventSchemaRegistryError("duplicate JSON key")
        result[key] = value
    return result


def _parse_object(raw: bytes, label: str) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise EventSchemaRegistryError(f"{label} must be non-empty bytes")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(
                               EventSchemaRegistryError(f"{label} contains a non-finite number")))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EventSchemaRegistryError(f"{label} is not valid UTF-8 JSON") from exc
    if type(value) is not dict:
        raise EventSchemaRegistryError(f"{label} root must be an object")
    return value


class EventSchemaRegistry:
    """Loads and verifies all local schema resources before serving lookups.

    Manifest and schema digests are SHA-256 over RFC 8785 canonical UTF-8 JSON.
    No network lookup, implicit version fallback, or historical write is allowed.
    """

    EXPECTED_ENTRY_COUNT = 77
    EXPECTED_CURRENT_WRITE_COUNT = 70
    EXPECTED_HISTORICAL_READ_ONLY_COUNT = 7

    def __init__(self, *, package: str, manifest_resource: str,
                 expected_manifest_sha256: str,
                 resource_reader: Callable[[str], bytes] | None = None,
                 enforce_canonical_counts: bool = True) -> None:
        if not re.fullmatch(r"[0-9a-f]{64}", expected_manifest_sha256 or ""):
            raise ValueError("expected_manifest_sha256 must be a lowercase SHA-256 digest")
        self._package = package
        self._manifest_resource = manifest_resource
        self._expected_manifest_sha256 = expected_manifest_sha256
        self._reader = resource_reader or self._read_package_resource
        self._enforce_counts = enforce_canonical_counts
        self._canonicalizer = Rfc8785Canonicalizer()
        self._schemas: dict[tuple[str, int], ValidatedSchema] = {}
        self._loaded = False

    def _read_package_resource(self, resource_path: str) -> bytes:
        parts = resource_path.split("/")
        if not parts or any(part in ("", ".", "..") for part in parts):
            raise EventSchemaRegistryError("unsafe package resource path")
        target = resources.files(self._package)
        for part in parts:
            target = target.joinpath(part)
        return target.read_bytes()

    @staticmethod
    def _entry(raw: Any) -> SchemaEntry:
        required = {"event_type", "schema_version", "schema_resource_path", "schema_sha256",
                    "read_allowed", "write_allowed", "introduced_in"}
        optional = {"deprecated_in"}
        if type(raw) is not dict or not required.issubset(raw) or set(raw) - required - optional:
            raise EventSchemaRegistryError("manifest entry has missing or unknown fields")
        event_type, version, path, digest = (raw["event_type"], raw["schema_version"],
                                             raw["schema_resource_path"], raw["schema_sha256"])
        if not isinstance(event_type, str) or not re.fullmatch(
            r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+", event_type
        ):
            raise EventSchemaRegistryError("invalid event_type")
        if type(version) is not int or version <= 0:
            raise EventSchemaRegistryError("schema_version must be a positive integer")
        expected_path = f"events/v{version}/{event_type}.v{version}.schema.json"
        if not isinstance(path, str) or path != expected_path:
            raise EventSchemaRegistryError(
                "schema_resource_path must match the canonical versioned package path"
            )
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise EventSchemaRegistryError("invalid schema_sha256")
        if type(raw["read_allowed"]) is not bool or type(raw["write_allowed"]) is not bool:
            raise EventSchemaRegistryError("read_allowed/write_allowed must be booleans")
        if raw["write_allowed"] and not raw["read_allowed"]:
            raise EventSchemaRegistryError("write versions must also be readable")
        if not isinstance(raw["introduced_in"], str) or not raw["introduced_in"]:
            raise EventSchemaRegistryError("introduced_in is required")
        deprecated = raw.get("deprecated_in")
        if deprecated is not None and (not isinstance(deprecated, str) or not deprecated):
            raise EventSchemaRegistryError("deprecated_in must be a non-empty string")
        return SchemaEntry(event_type, version, path, digest, raw["read_allowed"],
                           raw["write_allowed"], raw["introduced_in"], deprecated)

    def load(self) -> None:
        self._loaded = False
        self._schemas = {}
        manifest = _parse_object(self._reader(self._manifest_resource), "manifest")
        if set(manifest) != {"manifest_version", "entries"}:
            raise EventSchemaRegistryError("manifest must contain exactly manifest_version and entries")
        if type(manifest["manifest_version"]) is not int or manifest["manifest_version"] != 1:
            raise EventSchemaRegistryError("unsupported manifest version")
        if type(manifest["entries"]) is not list:
            raise EventSchemaRegistryError("manifest entries must be an array")
        manifest_bytes = self._canonicalizer.canonicalize(ImmutableJsonObject(manifest))
        if hashlib.sha256(manifest_bytes).hexdigest() != self._expected_manifest_sha256:
            raise EventSchemaRegistryError("manifest digest mismatch")

        entries = [self._entry(item) for item in manifest["entries"]]
        keys = [(item.event_type, item.schema_version) for item in entries]
        if len(keys) != len(set(keys)):
            raise EventSchemaRegistryError("duplicate event_type@schema_version")
        if keys != sorted(keys):
            raise EventSchemaRegistryError("manifest entries are not canonically sorted")
        writes: dict[str, int] = {}
        for entry in entries:
            if entry.write_allowed:
                writes[entry.event_type] = writes.get(entry.event_type, 0) + 1
        if any(count != 1 for count in writes.values()):
            raise EventSchemaRegistryError("each writable event_type must have exactly one write version")
        if self._enforce_counts:
            read_only = sum(e.read_allowed and not e.write_allowed for e in entries)
            if (len(entries), len(writes), read_only) != (
                self.EXPECTED_ENTRY_COUNT, self.EXPECTED_CURRENT_WRITE_COUNT,
                self.EXPECTED_HISTORICAL_READ_ONLY_COUNT
            ):
                raise EventSchemaRegistryError("canonical registry must contain 77 entries: 70 write and 7 historical read-only")

        loaded: dict[tuple[str, int], ValidatedSchema] = {}
        for entry in entries:
            schema = _parse_object(self._reader(entry.schema_resource_path), "schema")
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                raise EventSchemaRegistryError("schema must declare Draft 2020-12")
            if schema.get("event_type") != entry.event_type or schema.get("event_schema_version") != entry.schema_version:
                raise EventSchemaRegistryError("schema identity does not match manifest entry")
            canonical = self._canonicalizer.canonicalize(ImmutableJsonObject(schema))
            if hashlib.sha256(canonical).hexdigest() != entry.schema_sha256:
                raise EventSchemaRegistryError("schema digest mismatch")
            try:
                Draft202012Validator.check_schema(schema)
            except SchemaError as exc:
                raise EventSchemaRegistryError(
                    "registered schema is not valid Draft 2020-12"
                ) from exc
            loaded[(entry.event_type, entry.schema_version)] = ValidatedSchema(entry, schema)
        self._schemas = loaded
        self._loaded = True

    def get(self, event_type: str, schema_version: int, *, for_write: bool = False) -> ValidatedSchema:
        if not self._loaded:
            raise EventSchemaRegistryError("schema registry has not been loaded")
        if not isinstance(event_type, str) or type(schema_version) is not int:
            raise EventSchemaRegistryError("invalid event_type/schema_version selector")
        result = self._schemas.get((event_type, schema_version))
        if result is None:
            raise EventSchemaRegistryError("unknown event_type@schema_version")
        if for_write and not result.entry.write_allowed:
            raise EventSchemaRegistryError("historical schema version is read-only")
        return result

    def validate(self, event_type: str, schema_version: int, payload: dict[str, Any],
                 validator: Callable[[dict[str, Any], dict[str, Any]], None],
                 *, for_write: bool = False) -> ValidatedSchema:
        if type(payload) is not dict:
            raise EventSchemaRegistryError("event payload must be an object")
        if not callable(validator):
            raise EventSchemaRegistryError("a schema validator is required")
        registered = self.get(event_type, schema_version, for_write=for_write)
        try:
            validator(registered.schema, payload)
        except Exception as exc:
            raise EventSchemaRegistryError("event payload does not satisfy its registered schema") from exc
        return registered

    def validate_payload(self, event_type: str, schema_version: int,
                         payload: dict[str, Any], *, for_write: bool = False) -> ValidatedSchema:
        """Validate a payload using the built-in Draft 2020-12 implementation."""
        from .draft202012 import Draft202012SchemaValidator
        return self.validate(
            event_type, schema_version, payload, Draft202012SchemaValidator(),
            for_write=for_write,
        )
