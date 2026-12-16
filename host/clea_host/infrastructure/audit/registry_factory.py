"""Fail-closed composition factory for the packaged audit event registry."""
from __future__ import annotations

from .event_schema_registry import EventSchemaRegistryAdapter
from .json_schema_payload_validator import JsonSchemaEventPayloadValidator
from .packaged_schema_loader import PackagedEventSchemaLoader
from .schema_manifest import verify_schema_manifest


def create_packaged_event_schema_registry(
    loader: PackagedEventSchemaLoader | None = None,
) -> EventSchemaRegistryAdapter:
    """Verify the complete packaged manifest before exposing a writable registry."""
    schema_loader = loader or PackagedEventSchemaLoader()
    verify_schema_manifest(schema_loader.load_manifest(), schema_loader.load)
    validator = JsonSchemaEventPayloadValidator(schema_loader.load)
    return EventSchemaRegistryAdapter(validator)
