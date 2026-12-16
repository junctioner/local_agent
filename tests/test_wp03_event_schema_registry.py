"""Tests for the frozen event schema registry admission adapter."""
import unittest

from host.clea_host.infrastructure.audit.event_schema_registry import (
    CURRENT_WRITE_VERSIONS,
    HISTORICAL_READ_ONLY_VERSIONS,
    EventSchemaRegistryAdapter,
)


class RecordingValidator:
    def __init__(self):
        self.calls = []

    def validate(self, event_type, schema_version, envelope, payload):
        self.calls.append((event_type, schema_version, envelope, payload))
        return (event_type, schema_version)


class EventSchemaRegistryAdapterTests(unittest.TestCase):
    def setUp(self):
        self.validator = RecordingValidator()
        self.registry = EventSchemaRegistryAdapter(self.validator)

    def test_frozen_inventory_counts(self):
        self.assertEqual(len(CURRENT_WRITE_VERSIONS), 70)
        self.assertEqual(sum(map(len, HISTORICAL_READ_ONLY_VERSIONS.values())), 7)
        self.assertEqual(self.registry.event_type_count, 70)
        self.assertEqual(self.registry.current_write_entry_count, 70)
        self.assertEqual(self.registry.historical_read_only_entry_count, 7)
        self.assertEqual(self.registry.total_entry_count, 77)

    def test_all_current_versions_are_writeable_and_readable(self):
        for event_type, version in CURRENT_WRITE_VERSIONS.items():
            self.assertTrue(self.registry.select(event_type, version, for_write=True).write_allowed)
            self.registry.validate(event_type, version, {}, {}, for_write=True)
        self.assertEqual(len(self.validator.calls), 70)

    def test_only_seven_historical_versions_are_read_only(self):
        for event_type, versions in HISTORICAL_READ_ONLY_VERSIONS.items():
            for version in versions:
                selected = self.registry.select(event_type, version, for_write=False)
                self.assertFalse(selected.write_allowed)
                with self.assertRaisesRegex(ValueError, "read-only"):
                    self.registry.select(event_type, version, for_write=True)
        self.assertEqual(self.registry.historical_read_only_entry_count, 7)

    def test_unknown_event_and_version_fail_closed(self):
        for args in (
            ("unknown.event", 1),
            ("task.received", 2),
            ("policy.evaluated", 3),
            ("policy.evaluated", True),
        ):
            with self.assertRaises(ValueError):
                self.registry.select(args[0], args[1], for_write=False)

    def test_validator_is_mandatory(self):
        with self.assertRaises(TypeError):
            EventSchemaRegistryAdapter(None)

    def test_payload_validation_is_delegated_without_mutating_input(self):
        payload = {"nested": {"items": [1, 2]}}
        envelope = {"event_type": "task.received"}
        self.registry.validate("task.received", 1, envelope, payload, for_write=True)
        self.assertEqual(payload, {"nested": {"items": [1, 2]}})
        self.assertIs(self.validator.calls[0][2], envelope)

    def test_invalid_envelope_or_payload_rejected(self):
        with self.assertRaises(TypeError):
            self.registry.validate("task.received", 1, [], {}, for_write=True)
        with self.assertRaises(TypeError):
            self.registry.validate("task.received", 1, {}, [], for_write=True)


if __name__ == "__main__":
    unittest.main()
