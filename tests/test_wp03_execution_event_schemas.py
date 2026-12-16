"""Contract tests for the 33 execution lifecycle event schemas."""
import unittest

from host.clea_host.infrastructure.audit.json_schema_payload_validator import (
    EventPayloadSchemaError,
    JsonSchemaEventPayloadValidator,
)
from host.clea_host.infrastructure.audit.packaged_schema_loader import PackagedEventSchemaLoader
from host.clea_host.infrastructure.audit.event_schema_registry import EventSchemaRegistryAdapter


EXECUTION_EVENTS = (
    "execution.precheck_started", "execution.precheck_passed", "execution.precheck_failed",
    "execution.attempt_created", "execution.start_requested", "execution.start_failed",
    "execution.started", "execution.progress_observed", "execution.cancel_requested",
    "execution.interrupted", "execution.timed_out", "execution.finished",
    "execution.state_unknown", "execution.deadline_assigned", "execution.timeout_detected",
    "execution.cancel_signal_sent", "execution.stop_confirmed",
    "execution.stop_confirmation_failed", "execution.idempotency_key_assigned",
    "execution.duplicate_dispatch_blocked", "execution.idempotency_conflict_detected",
    "execution.recovery_started", "execution.recovery_observation_recorded",
    "execution.recovery_completed", "execution.recovery_blocked",
    "execution.retry_requested", "execution.retry_approved",
    "execution.compensation_planned", "execution.compensation_started",
    "execution.compensation_finished", "execution.compensation_failed",
    "execution.rollback_verified", "execution.rollback_rejected",
)


def _sample(schema):
    if "const" in schema:
        return schema["const"]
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
        return {}
    raise AssertionError("Unsupported fixture schema: " + repr(schema))


class ExecutionEventSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loader = PackagedEventSchemaLoader()
        cls.validator = JsonSchemaEventPayloadValidator(cls.loader.load)
        cls.adapter = EventSchemaRegistryAdapter(cls.validator)
        cls.envelope = {"task_id": "task_execution_01", "request_revision": 1}

    def test_all_33_execution_events_are_packaged_and_registered(self):
        self.assertEqual(len(EXECUTION_EVENTS), 33)
        for event_type in EXECUTION_EVENTS:
            with self.subTest(event_type=event_type):
                schema = self.loader.load(event_type, 1)
                self.assertEqual(schema["event_type"], event_type)
                self.assertEqual(schema["event_schema_version"], 1)
                self.assertIsNone(self.adapter.validate(
                    event_type, 1, self.envelope, {}, for_write=False
                )) if not schema["properties"]["payload"].get("required") else None

    def test_each_schema_accepts_its_declared_minimum_and_rejects_extra_and_missing_fields(self):
        for event_type in EXECUTION_EVENTS:
            with self.subTest(event_type=event_type):
                schema = self.loader.load(event_type, 1)
                payload_schema = schema["properties"]["payload"]
                properties = payload_schema["properties"]
                required = payload_schema.get("required", [])
                payload = {name: _sample(properties[name]) for name in required}
                self.assertIsNone(self.validator.validate(
                    event_type, 1, self.envelope, payload
                ))
                with self.assertRaises(EventPayloadSchemaError):
                    self.validator.validate(
                        event_type, 1, self.envelope, {**payload, "unexpected": True}
                    )
                if required:
                    missing = dict(payload)
                    missing.pop(required[0])
                    with self.assertRaises(EventPayloadSchemaError):
                        self.validator.validate(event_type, 1, self.envelope, missing)

    def test_execution_start_failed_is_narrowly_bound_to_confirmed_no_start(self):
        valid = {
            "evidence_id": "evidence_01",
            "reason_code": "PROCESS_CREATE_FAILED",
            "side_effect_status": "not_started",
            "observed_at_utc": "2026-12-16T12:00:00Z",
        }
        self.assertIsNone(self.validator.validate(
            "execution.start_failed", 1, self.envelope, valid
        ))
        for invalid in (
            {**valid, "reason_code": "PROCESS_NOT_FOUND"},
            {**valid, "side_effect_status": "unknown"},
            {**valid, "reason_code": "PROCESS_CREATE_FAILED", "extra": "reject"},
        ):
            with self.subTest(payload=invalid), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("execution.start_failed", 1, self.envelope, invalid)


if __name__ == "__main__":
    unittest.main()
