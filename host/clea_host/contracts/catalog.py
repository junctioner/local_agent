"""Canonical packaged event schema catalog."""
from __future__ import annotations
from ..infrastructure.schema.registry import EventSchemaRegistry
MANIFEST_RESOURCE = "events/manifest.json"
EXPECTED_MANIFEST_SHA256 = "6988ea5c45552bc3994c1fc908136824cdce54e3e855214ece1dddaa5ba2a1ee"
def build_default_event_schema_registry(*, load: bool = True) -> EventSchemaRegistry:
    registry = EventSchemaRegistry(package="host.clea_host.contracts", manifest_resource=MANIFEST_RESOURCE, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256)
    if load: registry.load()
    return registry
