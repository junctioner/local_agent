"""Integrity verification for the packaged audit event JSON Schema manifest."""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from ...domain.immutable_json import ImmutableJsonObject
from ..jcs_canonicalizer import Rfc8785Canonicalizer
from .event_schema_registry import CURRENT_WRITE_VERSIONS, HISTORICAL_READ_ONLY_VERSIONS

_HEX_256 = re.compile(r"^[0-9a-f]{64}$")
_DIALECT = "https://json-schema.org/draft/2020-12/schema"


@dataclass(frozen=True, slots=True)
class SchemaManifestEntry:
    event_type: str
    event_schema_version: int
    schema_digest: str

    @property
    def key(self) -> tuple[str, int]:
        return (self.event_type, self.event_schema_version)

    @property
    def package_resource_name(self) -> str:
        return f"{self.event_type}.v{self.event_schema_version}.schema.json"


def expected_schema_keys() -> frozenset[tuple[str, int]]:
    keys = {(name, version) for name, version in CURRENT_WRITE_VERSIONS.items()}
    keys.update(
        (name, version)
        for name, versions in HISTORICAL_READ_ONLY_VERSIONS.items()
        for version in versions
    )
    return frozenset(keys)


def parse_schema_manifest(value: Mapping[str, Any]) -> tuple[SchemaManifestEntry, ...]:
    if not isinstance(value, Mapping) or set(value) != {"manifest_version", "schemas"}:
        raise ValueError("schema manifest has an invalid top-level shape")
    if type(value["manifest_version"]) is not int or value["manifest_version"] != 1:
        raise ValueError("unsupported schema manifest version")
    rows = value["schemas"]
    if type(rows) is not list:
        raise TypeError("schema manifest schemas must be an array")
    entries: list[SchemaManifestEntry] = []
    seen: set[tuple[str, int]] = set()
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != {
            "event_type", "event_schema_version", "schema_digest"
        }:
            raise ValueError("schema manifest entry has an invalid shape")
        event_type = row["event_type"]
        version = row["event_schema_version"]
        digest = row["schema_digest"]
        if type(event_type) is not str or not event_type:
            raise ValueError("manifest event_type must be a non-empty string")
        if type(version) is not int or version <= 0:
            raise ValueError("manifest event_schema_version must be a positive integer")
        if type(digest) is not str or not _HEX_256.fullmatch(digest):
            raise ValueError("manifest schema_digest must be 64 lowercase hex characters")
        entry = SchemaManifestEntry(event_type, version, digest)
        if entry.key in seen:
            raise ValueError("duplicate event_type@version in schema manifest")
        seen.add(entry.key)
        entries.append(entry)
    if tuple(e.key for e in entries) != tuple(sorted(seen)):
        raise ValueError("schema manifest entries must be sorted by event_type/version")
    if seen != expected_schema_keys():
        missing = sorted(expected_schema_keys() - seen)
        extra = sorted(seen - expected_schema_keys())
        raise ValueError(f"schema manifest inventory mismatch; missing={missing}; extra={extra}")
    return tuple(entries)


def verify_schema_manifest(
    value: Mapping[str, Any],
    schema_loader: Callable[[str, int], Mapping[str, Any]],
    *,
    canonicalizer: Rfc8785Canonicalizer | None = None,
) -> tuple[SchemaManifestEntry, ...]:
    """Verify all manifest rows against their immutable packaged schema objects."""
    entries = parse_schema_manifest(value)
    jcs = canonicalizer or Rfc8785Canonicalizer()
    for entry in entries:
        schema = schema_loader(entry.event_type, entry.event_schema_version)
        if not isinstance(schema, Mapping):
            raise TypeError(f"schema resource is not an object: {entry.key}")
        if schema.get("$schema") != _DIALECT:
            raise ValueError(f"wrong JSON Schema dialect: {entry.key}")
        if schema.get("event_type") != entry.event_type:
            raise ValueError(f"schema event_type mismatch: {entry.key}")
        if schema.get("event_schema_version") != entry.event_schema_version:
            raise ValueError(f"schema version mismatch: {entry.key}")
        canonical = jcs.canonicalize(ImmutableJsonObject(dict(schema)))
        actual = hashlib.sha256(canonical).hexdigest()
        if actual != entry.schema_digest:
            raise ValueError(f"schema digest mismatch: {entry.key}")
    return entries
