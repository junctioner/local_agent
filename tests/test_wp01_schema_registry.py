import hashlib
import json
import unittest

from host.clea_host.domain.immutable_json import ImmutableJsonObject
from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer
from host.clea_host.infrastructure.schema.registry import (
    EventSchemaRegistry, EventSchemaRegistryError,
)


class EventSchemaRegistryTests(unittest.TestCase):
    def setUp(self):
        self.canonicalizer = Rfc8785Canonicalizer()
        self.schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "https://clea.invalid/events/task.received.v1",
            "title": "task.received@1",
            "type": "object",
            "event_type": "task.received",
            "event_schema_version": 1,
            "properties": {"task_id": {"type": "string"}},
            "required": ["task_id"],
            "additionalProperties": False,
        }
        self.schema_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(self.schema))
        self.entry = {
            "event_type": "task.received",
            "schema_version": 1,
            "schema_resource_path": "events/task.received.v1.schema.json",
            "schema_sha256": hashlib.sha256(self.schema_bytes).hexdigest(),
            "read_allowed": True,
            "write_allowed": True,
            "introduced_in": "M2.7.3",
        }
        self.manifest = {"manifest_version": 1, "entries": [self.entry]}
        manifest_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(self.manifest))
        self.manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
        self.resources = {
            "events/manifest.json": manifest_bytes,
            self.entry["schema_resource_path"]: self.schema_bytes,
        }

    def make_registry(self, *, enforce_counts=False, resources=None):
        source = self.resources if resources is None else resources
        return EventSchemaRegistry(
            package="unused.package",
            manifest_resource="events/manifest.json",
            expected_manifest_sha256=self.manifest_digest,
            resource_reader=lambda name: source[name],
            enforce_canonical_counts=enforce_counts,
        )

    def test_load_and_lookup_registered_schema(self):
        registry = self.make_registry()
        registry.load()
        result = registry.get("task.received", 1, for_write=True)
        self.assertEqual(result.entry.event_type, "task.received")
        self.assertEqual(result.schema["event_schema_version"], 1)

    def test_unknown_event_or_version_fails_closed(self):
        registry = self.make_registry()
        registry.load()
        with self.assertRaises(EventSchemaRegistryError):
            registry.get("task.unknown", 1)
        with self.assertRaises(EventSchemaRegistryError):
            registry.get("task.received", 2)

    def test_historical_version_is_read_only(self):
        historical = dict(self.entry, write_allowed=False)
        manifest = {"manifest_version": 1, "entries": [historical]}
        manifest_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(manifest))
        digest = hashlib.sha256(manifest_bytes).hexdigest()
        resources = dict(self.resources, **{"events/manifest.json": manifest_bytes})
        registry = EventSchemaRegistry(
            package="unused.package", manifest_resource="events/manifest.json",
            expected_manifest_sha256=digest, resource_reader=lambda name: resources[name],
            enforce_canonical_counts=False,
        )
        registry.load()
        registry.get("task.received", 1)
        with self.assertRaises(EventSchemaRegistryError):
            registry.get("task.received", 1, for_write=True)

    def test_invalid_draft_2020_12_schema_is_rejected_during_load(self):
        invalid_schema = dict(self.schema, type="not-a-valid-json-schema-type")
        schema_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(invalid_schema))
        entry = dict(self.entry, schema_sha256=hashlib.sha256(schema_bytes).hexdigest())
        manifest = {"manifest_version": 1, "entries": [entry]}
        manifest_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(manifest))
        resources = {
            "events/manifest.json": manifest_bytes,
            entry["schema_resource_path"]: schema_bytes,
        }
        registry = EventSchemaRegistry(
            package="unused.package",
            manifest_resource="events/manifest.json",
            expected_manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
            resource_reader=lambda name: resources[name],
            enforce_canonical_counts=False,
        )
        with self.assertRaisesRegex(EventSchemaRegistryError, "Draft 2020-12"):
            registry.load()

    def test_schema_digest_mismatch_fails_closed(self):
        resources = dict(self.resources)
        resources[self.entry["schema_resource_path"]] = b'{"type":"object"}'
        with self.assertRaises(EventSchemaRegistryError):
            self.make_registry(resources=resources).load()

    def test_manifest_digest_mismatch_fails_closed(self):
        registry = EventSchemaRegistry(
            package="unused.package", manifest_resource="events/manifest.json",
            expected_manifest_sha256="0" * 64,
            resource_reader=lambda name: self.resources[name],
            enforce_canonical_counts=False,
        )
        with self.assertRaises(EventSchemaRegistryError):
            registry.load()

    def test_duplicate_manifest_keys_are_rejected(self):
        resources = dict(self.resources)
        resources["events/manifest.json"] = b'{"manifest_version":1,"manifest_version":1,"entries":[]}'
        registry = EventSchemaRegistry(
            package="unused.package", manifest_resource="events/manifest.json",
            expected_manifest_sha256="0" * 64,
            resource_reader=lambda name: resources[name],
            enforce_canonical_counts=False,
        )
        with self.assertRaises(EventSchemaRegistryError):
            registry.load()

    def test_duplicate_event_version_and_unsorted_entries_are_rejected(self):
        duplicate = {"manifest_version": 1, "entries": [self.entry, self.entry]}
        duplicate_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(duplicate))
        resources = dict(self.resources, **{"events/manifest.json": duplicate_bytes})
        digest = hashlib.sha256(duplicate_bytes).hexdigest()
        registry = EventSchemaRegistry(
            package="unused.package", manifest_resource="events/manifest.json",
            expected_manifest_sha256=digest, resource_reader=lambda name: resources[name],
            enforce_canonical_counts=False,
        )
        with self.assertRaises(EventSchemaRegistryError):
            registry.load()


    def test_validate_payload_uses_real_draft_2020_12_engine(self):
        registry = self.make_registry()
        registry.load()
        registry.validate_payload("task.received", 1, {"task_id": "task-1"}, for_write=True)
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate_payload("task.received", 1, {"unexpected": "field"}, for_write=True)

    def test_validator_is_required_and_validation_errors_are_wrapped(self):
        registry = self.make_registry()
        registry.load()
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate("task.received", 1, {"task_id": "t"}, None)
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate("task.received", 1, {"task_id": "t"},
                              lambda schema, payload: (_ for _ in ()).throw(ValueError("bad")))


if __name__ == "__main__":
    unittest.main()
