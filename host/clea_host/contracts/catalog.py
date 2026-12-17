"""Canonical packaged event schema catalog."""
from __future__ import annotations
from ..infrastructure.schema.registry import EventSchemaRegistry
MANIFEST_RESOURCE = "events/manifest.json"
EXPECTED_MANIFEST_SHA256 = "882a05c507bb8e157d50185a620d8294ccca6a82c63210bb48d4314cae8d1628"
def build_default_event_schema_registry(*, load: bool = True) -> EventSchemaRegistry:
    registry = EventSchemaRegistry(package="host.clea_host.contracts", manifest_resource=MANIFEST_RESOURCE, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256)
    if load: registry.load()
    return registry
