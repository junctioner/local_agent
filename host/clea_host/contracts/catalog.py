"""Canonical packaged event schema catalog."""
from __future__ import annotations
from ..infrastructure.schema.registry import EventSchemaRegistry
MANIFEST_RESOURCE = "events/manifest.json"
EXPECTED_MANIFEST_SHA256 = "9911ccccf358d1fce741f87650ce3726d40388fa0902ae3c536a4d66c283d50e"
def build_default_event_schema_registry(*, load: bool = True) -> EventSchemaRegistry:
    registry = EventSchemaRegistry(package="host.clea_host.contracts", manifest_resource=MANIFEST_RESOURCE, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256)
    if load: registry.load()
    return registry
