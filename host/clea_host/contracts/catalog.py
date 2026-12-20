"""Canonical packaged event schema catalog."""
from __future__ import annotations
from ..infrastructure.schema.registry import EventSchemaRegistry
MANIFEST_RESOURCE = "events/manifest.json"
EXPECTED_MANIFEST_SHA256 = "f6de99d982f0e530f867605aaaf2df25b726d81ee914eaa62375b62d89f2b628"
def build_default_event_schema_registry(*, load: bool = True) -> EventSchemaRegistry:
    registry = EventSchemaRegistry(package="host.clea_host.contracts", manifest_resource=MANIFEST_RESOURCE, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256)
    if load: registry.load()
    return registry
