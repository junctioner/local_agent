import hashlib
import json
import unittest
from pathlib import Path

from host.clea_host.contracts.catalog import (
    EXPECTED_MANIFEST_SHA256,
    build_default_event_schema_registry,
)

from host.clea_host.domain.immutable_json import ImmutableJsonObject
from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer
from host.clea_host.domain.reason_codes import REASON_CODE_REGISTRY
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
            "schema_resource_path": "events/v1/task.received.v1.schema.json",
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

    def test_default_manifest_digest_pin_matches_package_resource(self):
        manifest_path = (
            Path(__file__).parents[1]
            / "host"
            / "clea_host"
            / "contracts"
            / "events"
            / "manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        canonical = self.canonicalizer.canonicalize(ImmutableJsonObject(manifest))
        actual = hashlib.sha256(canonical).hexdigest()
        self.assertEqual(actual, EXPECTED_MANIFEST_SHA256, f"actual manifest digest: {actual}")

    def test_committed_manifest_matches_authoritative_version_matrix(self):
        manifest_path = (
            Path(__file__).parents[1]
            / "host"
            / "clea_host"
            / "contracts"
            / "events"
            / "manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entries = manifest["entries"]
        self.assertEqual(len(entries), 77)

        by_event = {}
        for entry in entries:
            by_event.setdefault(entry["event_type"], []).append(entry)
            version = entry["schema_version"]
            event_type = entry["event_type"]
            self.assertEqual(
                entry["schema_resource_path"],
                f"events/v{version}/{event_type}.v{version}.schema.json",
            )
            self.assertRegex(entry["schema_sha256"], r"^[0-9a-f]{64}$")

        self.assertEqual(len(by_event), 70)
        v2_events = {
            "policy.evaluated",
            "policy.denied",
            "policy.candidate_eligible",
            "result.received",
            "result.normalized",
            "result.verification_passed",
            "result.verification_failed",
        }
        self.assertEqual(
            {event_type for event_type, versions in by_event.items()
             if any(entry["schema_version"] == 2 for entry in versions)},
            v2_events,
        )

        for event_type, versions in by_event.items():
            versions = sorted(versions, key=lambda entry: entry["schema_version"])
            if event_type in v2_events:
                self.assertEqual([entry["schema_version"] for entry in versions], [1, 2])
                self.assertFalse(versions[0]["write_allowed"])
                self.assertTrue(versions[0]["read_allowed"])
                self.assertTrue(versions[1]["write_allowed"])
                self.assertTrue(versions[1]["read_allowed"])
            else:
                self.assertEqual([entry["schema_version"] for entry in versions], [1])
                self.assertTrue(versions[0]["write_allowed"])
                self.assertTrue(versions[0]["read_allowed"])

        self.assertEqual(
            sum(entry["read_allowed"] and not entry["write_allowed"] for entry in entries),
            7,
        )

    def test_reason_code_schemas_match_event_scoped_registry(self):
        root = Path(__file__).parents[1] / "host" / "clea_host" / "contracts"
        manifest = json.loads(
            (root / "events" / "manifest.json").read_text(encoding="utf-8")
        )
        expected_by_event = {}
        for code, spec in REASON_CODE_REGISTRY.items():
            for event_type in spec.allowed_event_types:
                expected_by_event.setdefault(event_type, set()).add(code.value)

        checked = 0
        for entry in manifest["entries"]:
            schema_path = root / entry["schema_resource_path"]
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            reason_schema = schema.get("properties", {}).get("reason_code")
            if reason_schema is None or entry["event_type"] not in expected_by_event:
                continue
            expected = sorted(expected_by_event[entry["event_type"]])
            with self.subTest(event_type=entry["event_type"], version=entry["schema_version"]):
                self.assertTrue(expected, "reason_code schema has no registered event-scoped values")
                if len(expected) == 1:
                    self.assertEqual(reason_schema.get("const"), expected[0])
                else:
                    self.assertEqual(reason_schema.get("enum"), expected)
                checked += 1
        self.assertEqual(checked, 10)

    def test_policy_evaluated_schema_closes_binding_digest_and_opaque_ids(self):
        root = Path(__file__).parents[1] / "host" / "clea_host" / "contracts"
        schema = json.loads(
            (root / "events" / "v2" / "policy.evaluated.v2.schema.json").read_text(
                encoding="utf-8"
            )
        )
        opaque_id_pattern = r"^[\x21-\x7E]+$"
        self.assertEqual(schema["properties"]["evaluation_id"]["pattern"], opaque_id_pattern)
        self.assertEqual(
            schema["properties"]["resource_summary"]["properties"]["root_id"]["pattern"],
            opaque_id_pattern,
        )
        binding_rule = next(
            rule for rule in schema["allOf"]
            if set(rule.get("if", {}).get("required", [])) == {
                "policy_digest", "resource_digest", "effective_parameters_digest"
            }
        )
        self.assertEqual(binding_rule["then"]["required"], ["policy_binding_digest"])
        self.assertEqual(binding_rule["else"]["not"]["required"], ["policy_binding_digest"])

    def test_default_registry_loads_all_77_packaged_schema_resources(self):
        registry = build_default_event_schema_registry()
        manifest_path = (
            Path(__file__).parents[1]
            / "host"
            / "clea_host"
            / "contracts"
            / "events"
            / "manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["entries"]), 77)
        for entry in manifest["entries"]:
            with self.subTest(event_type=entry["event_type"], version=entry["schema_version"]):
                registered = registry.get(
                    entry["event_type"], entry["schema_version"],
                    for_write=entry["write_allowed"],
                )
                schema = registered.schema
                self.assertEqual(schema["event_type"], entry["event_type"])
                self.assertEqual(schema["event_schema_version"], entry["schema_version"])
                self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
                self.assertEqual(schema["type"], "object")
                self.assertIs(schema["additionalProperties"], False)
                self.assertIsInstance(schema["properties"], dict)
                self.assertTrue(set(schema["required"]).issubset(schema["properties"]))

    def test_load_and_lookup_registered_schema(self):
        registry = self.make_registry()
        registry.load()
        result = registry.get("task.received", 1, for_write=True)
        self.assertEqual(result.entry.event_type, "task.received")
        self.assertEqual(result.schema["event_schema_version"], 1)

    def test_noncanonical_schema_resource_path_is_rejected(self):
        bad_paths = [
            "events/task.received.v1.schema.json",
            "events/v2/task.received.v1.schema.json",
            "events/v1/../task.received.v1.schema.json",
            "events/v1/other.event.v1.schema.json",
        ]
        for path in bad_paths:
            with self.subTest(path=path):
                entry = dict(self.entry, schema_resource_path=path)
                manifest = {"manifest_version": 1, "entries": [entry]}
                manifest_bytes = self.canonicalizer.canonicalize(ImmutableJsonObject(manifest))
                digest = hashlib.sha256(manifest_bytes).hexdigest()
                resources = {
                    "events/manifest.json": manifest_bytes,
                    path: self.schema_bytes,
                }
                registry = EventSchemaRegistry(
                    package="unused.package",
                    manifest_resource="events/manifest.json",
                    expected_manifest_sha256=digest,
                    resource_reader=lambda name: resources[name],
                    enforce_canonical_counts=False,
                )
                with self.assertRaises(EventSchemaRegistryError):
                    registry.load()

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

    def test_validator_is_required_and_validation_errors_are_wrapped(self):
        registry = self.make_registry()
        registry.load()
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate("task.received", 1, {"task_id": "t"}, None)
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate("task.received", 1, {"task_id": "t"},
                              lambda schema, payload: (_ for _ in ()).throw(ValueError("bad")))


    def test_draft_2020_12_validator_accepts_valid_and_rejects_invalid_payload(self):
        registry = self.make_registry()
        registry.load()
        registry.validate_payload("task.received", 1, {"task_id": "task-1"})
        with self.assertRaises(EventSchemaRegistryError):
            registry.validate_payload(
                "task.received", 1, {"task_id": "task-1", "unexpected": True}
            )

    def test_all_packaged_schemas_are_valid_draft_2020_12(self):
        # Registry load validates each registered schema document against the meta-schema.
        registry = build_default_event_schema_registry()
        self.assertEqual(len(registry._schemas), 77)


if __name__ == "__main__":
    unittest.main()
