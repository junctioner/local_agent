"""Canonical packaged event schema catalog."""
from __future__ import annotations
from ..infrastructure.schema.registry import EventSchemaRegistry
MANIFEST_RESOURCE = "events/manifest.json"
EXPECTED_MANIFEST_SHA256 = "b95eac017dea9ec443966822aa1778f4360cfe5ad1f41cd968328b47ca355433"
def build_default_event_schema_registry(*, load: bool = True) -> EventSchemaRegistry:
    registry = EventSchemaRegistry(package="host.clea_host.contracts", manifest_resource=MANIFEST_RESOURCE, expected_manifest_sha256=EXPECTED_MANIFEST_SHA256)
    if load: registry.load()
    return registry
