"""Tests for Result v2, historical Result v1, Evidence, Host and Audit schemas."""
import unittest

from host.clea_host.infrastructure.audit.event_schema_registry import EventSchemaRegistryAdapter
from host.clea_host.infrastructure.audit.json_schema_payload_validator import (
    EventPayloadSchemaError,
    JsonSchemaEventPayloadValidator,
)
from host.clea_host.infrastructure.audit.packaged_schema_loader import PackagedEventSchemaLoader


CURRENT_EVENTS = (
    "result.received", "result.normalized", "result.verification_passed",
    "result.verification_failed", "evidence.registered", "evidence.digest_verified",
    "evidence.source_untrusted", "evidence.conflict_detected",
    "host.session_started", "host.session_ended",
    "audit.integrity_check_started", "audit.integrity_check_passed",
    "audit.integrity_check_failed", "audit.sequence_gap_detected",
    "audit.correction_recorded", "audit.export_created", "audit.anchor_created",
)
HISTORICAL_RESULT_EVENTS = (
    "result.received", "result.normalized",
    "result.verification_passed", "result.verification_failed",
)


def _sample(schema):
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    if "oneOf" in schema:
        return _sample(schema["oneOf"][0])
    kind = schema.get("type")
    if kind == "string":
        if schema.get("format") == "date-time":
            return "2026-12-16T12:00:00Z"
        pattern = schema.get("pattern", "")
        if "a-f" in pattern:
            return "a" * 64
        if "!" in pattern:
            return "sample_id"
        return "sample"
    if kind == "integer":
        return schema.get("minimum", 1)
    if kind == "number":
        return 1
    if kind == "boolean":
        return True
    if kind == "object":
        return {
            name: _sample(prop)
            for name, prop in schema.get("properties", {}).items()
            if name in schema.get("required", [])
        }
    if kind == "array":
        count = schema.get("minItems", 0)
        return [(_sample(schema["items"]) + "_" + str(i)) if schema["items"].get("type") == "string" and "pattern" not in schema["items"] else _sample(schema["items"]) for i in range(count)]
    raise AssertionError("Unsupported schema fixture: " + repr(schema))


class ResultEvidenceHostAuditSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = PackagedEventSchemaLoader()
        cls.validator = JsonSchemaEventPayloadValidator(cls.loader.load)
        cls.registry = EventSchemaRegistryAdapter(cls.validator)
        cls.envelope = {"task_id": "task_schema_test_01", "request_revision": 1}

    def test_all_17_current_event_schemas_are_packaged_and_writable(self):
        self.assertEqual(len(CURRENT_EVENTS), 17)
        for event_type in CURRENT_EVENTS:
            with self.subTest(event_type=event_type):
                schema = self.loader.load(event_type, 2 if event_type.startswith("result.") else 1)
                self.assertEqual(schema["event_type"], event_type)
                version = schema["event_schema_version"]
                payload_schema = schema["properties"]["payload"]
                payload = {
                    name: _sample(payload_schema["properties"][name])
                    for name in payload_schema.get("required", [])
                }
                self.assertIsNone(self.registry.validate(
                    event_type, version, self.envelope, payload, for_write=True
                ))

    def test_result_v2_mock_is_task_scoped_and_executor_observation_requires_attempt(self):
        valid = {
            "task_id": "task_01", "result_id": "result_01",
            "source_type": "mock", "payload_digest": "a" * 64,
        }
        self.assertIsNone(self.validator.validate(
            "result.received", 2, self.envelope, valid
        ))
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate(
                "result.received", 2, self.envelope,
                {**valid, "execution_attempt_id": "attempt_01"}
            )
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate(
                "result.received", 2, self.envelope,
                {**valid, "source_type": "executor_observation"}
            )
        self.assertIsNone(self.validator.validate(
            "result.received", 2, self.envelope,
            {**valid, "source_type": "executor_observation",
             "execution_attempt_id": "attempt_01"}
        ))

    def test_unknown_fields_are_rejected_for_new_event_schemas(self):
        for event_type in CURRENT_EVENTS:
            with self.subTest(event_type=event_type):
                version = 2 if event_type.startswith("result.") else 1
                schema = self.loader.load(event_type, version)
                props = schema["properties"]["payload"]["properties"]
                payload = {
                    name: _sample(props[name])
                    for name in schema["properties"]["payload"].get("required", [])
                }
                with self.assertRaises(EventPayloadSchemaError):
                    self.validator.validate(
                        event_type, version, self.envelope,
                        {**payload, "unexpected_field": True}
                    )

    def test_historical_result_v1_is_readable_but_never_writable(self):
        self.assertEqual(len(HISTORICAL_RESULT_EVENTS), 4)
        for event_type in HISTORICAL_RESULT_EVENTS:
            with self.subTest(event_type=event_type):
                schema = self.loader.load(event_type, 1)
                payload_schema = schema["properties"]["payload"]
                payload = {
                    name: _sample(payload_schema["properties"][name])
                    for name in payload_schema.get("required", [])
                }
                self.assertIsNone(self.registry.validate(
                    event_type, 1, self.envelope, payload, for_write=False
                ))
                with self.assertRaises(ValueError):
                    self.registry.validate(
                        event_type, 1, self.envelope, payload, for_write=True
                    )


if __name__ == "__main__":
    unittest.main()
