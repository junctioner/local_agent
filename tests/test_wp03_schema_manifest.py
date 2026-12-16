"""Tests for the audit event schema manifest integrity gate."""
import hashlib
import unittest

from host.clea_host.domain.immutable_json import ImmutableJsonObject
from host.clea_host.infrastructure.jcs_canonicalizer import Rfc8785Canonicalizer
from host.clea_host.infrastructure.audit.event_schema_registry import (
    CURRENT_WRITE_VERSIONS, HISTORICAL_READ_ONLY_VERSIONS,
)
from host.clea_host.infrastructure.audit.packaged_schema_loader import PackagedEventSchemaLoader
from host.clea_host.infrastructure.audit.registry_factory import create_packaged_event_schema_registry
from host.clea_host.infrastructure.audit.schema_manifest import (
    expected_schema_keys, parse_schema_manifest, verify_schema_manifest,
)


class SchemaManifestTests(unittest.TestCase):
    def _fixtures(self):
        schemas = {}
        rows = []
        jcs = Rfc8785Canonicalizer()
        for event_type, version in sorted(expected_schema_keys()):
            schema = {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$id": f"https://clea.local/schemas/{event_type}.v{version}",
                "type": "object",
                "event_type": event_type,
                "event_schema_version": version,
                "properties": {},
                "required": [],
                "additionalProperties": False,
            }
            digest = hashlib.sha256(
                jcs.canonicalize(ImmutableJsonObject(schema))
            ).hexdigest()
            schemas[(event_type, version)] = schema
            rows.append({
                "event_type": event_type,
                "event_schema_version": version,
                "schema_digest": digest,
            })
        return {"manifest_version": 1, "schemas": rows}, schemas

    def test_packaged_manifest_verifies_all_77_real_schema_digests(self):
        loader = PackagedEventSchemaLoader()
        entries = verify_schema_manifest(loader.load_manifest(), loader.load)
        self.assertEqual(len(entries), 77)

    def test_registry_factory_verifies_manifest_before_exposing_registry(self):
        registry = create_packaged_event_schema_registry()
        self.assertEqual(registry.event_type_count, 70)
        self.assertEqual(registry.total_entry_count, 77)

        class TamperedLoader:
            def __init__(self):
                self.delegate = PackagedEventSchemaLoader()

            def load_manifest(self):
                manifest = self.delegate.load_manifest()
                manifest["schemas"][0]["schema_digest"] = "0" * 64
                return manifest

            def load(self, event_type, schema_version):
                return self.delegate.load(event_type, schema_version)

        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            create_packaged_event_schema_registry(TamperedLoader())

    def test_inventory_is_exactly_77_entries(self):
        self.assertEqual(len(CURRENT_WRITE_VERSIONS), 70)
        self.assertEqual(sum(len(v) for v in HISTORICAL_READ_ONLY_VERSIONS.values()), 7)
        self.assertEqual(len(expected_schema_keys()), 77)

    def test_manifest_and_all_schema_digests_verify(self):
        manifest, schemas = self._fixtures()
        entries = verify_schema_manifest(manifest, lambda name, version: schemas[(name, version)])
        self.assertEqual(len(entries), 77)

    def test_missing_duplicate_unsorted_and_unknown_entries_rejected(self):
        manifest, _ = self._fixtures()
        missing = dict(manifest, schemas=manifest["schemas"][:-1])
        with self.assertRaisesRegex(ValueError, "inventory mismatch"):
            parse_schema_manifest(missing)
        duplicate = dict(manifest, schemas=manifest["schemas"] + [manifest["schemas"][0]])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_schema_manifest(duplicate)
        unsorted = dict(manifest, schemas=list(reversed(manifest["schemas"])))
        with self.assertRaisesRegex(ValueError, "sorted"):
            parse_schema_manifest(unsorted)
        unknown = dict(manifest, schemas=list(manifest["schemas"]))
        unknown["schemas"][-1] = dict(unknown["schemas"][-1], event_type="unknown.event")
        with self.assertRaises(ValueError):
            parse_schema_manifest(unknown)

    def test_schema_digest_and_identity_mismatch_fail_closed(self):
        manifest, schemas = self._fixtures()
        key = (manifest["schemas"][0]["event_type"], manifest["schemas"][0]["event_schema_version"])
        altered = dict(schemas[key], title="tampered")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            verify_schema_manifest(manifest, lambda name, version: altered if (name, version) == key else schemas[(name, version)])
        wrong_identity = dict(schemas[key], event_type="wrong.event")
        with self.assertRaisesRegex(ValueError, "event_type mismatch"):
            verify_schema_manifest(manifest, lambda name, version: wrong_identity if (name, version) == key else schemas[(name, version)])

    def test_missing_or_wrong_dialect_schema_rejected(self):
        manifest, schemas = self._fixtures()
        key = (manifest["schemas"][0]["event_type"], manifest["schemas"][0]["event_schema_version"])
        wrong = dict(schemas[key], **{"$schema": "draft-07"})
        with self.assertRaisesRegex(ValueError, "dialect"):
            verify_schema_manifest(manifest, lambda name, version: wrong if (name, version) == key else schemas[(name, version)])


if __name__ == "__main__":
    unittest.main()
