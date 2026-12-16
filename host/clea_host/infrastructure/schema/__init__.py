"""Local, integrity-checked schema registry infrastructure."""
from .registry import EventSchemaRegistry, EventSchemaRegistryError, SchemaEntry, ValidatedSchema

__all__ = ["EventSchemaRegistry", "EventSchemaRegistryError", "SchemaEntry", "ValidatedSchema"]
