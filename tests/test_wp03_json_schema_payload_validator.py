"""Tests for strict Draft 2020-12 audit payload validation."""
import unittest

from host.clea_host.infrastructure.audit.json_schema_payload_validator import (
    EventPayloadSchemaError,
    JsonSchemaEventPayloadValidator,
)
from host.clea_host.infrastructure.audit.packaged_schema_loader import PackagedEventSchemaLoader
from host.clea_host.infrastructure.audit.event_schema_registry import EventSchemaRegistryAdapter


_SCHEMA_LOADER = PackagedEventSchemaLoader()


class JsonSchemaPayloadValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = JsonSchemaEventPayloadValidator(_SCHEMA_LOADER.load)
        self.envelope = {"task_id": "task_00000001", "request_revision": 1}

    def test_task_received_accepts_valid_payload(self):
        self.assertIsNone(self.validator.validate(
            "task.received", 1, self.envelope,
            {
                "request_id": "req_00000001",
                "task_digest": "a" * 64,
                "source_type": "extension_request",
            },
        ))

    def test_task_received_rejects_unknown_fields_and_bad_digest(self):
        for payload in (
            {"request_id": "req_00000001", "task_digest": "A" * 64, "source_type": "extension_request"},
            {"request_id": "req_00000001", "task_digest": "a" * 64, "source_type": "extension_request", "extra": True},
        ):
            with self.subTest(payload=payload), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("task.received", 1, self.envelope, payload)

    def test_task_schema_validated_enforces_zero_invalid_fields(self):
        valid = {
            "schema_version": 1,
            "validation_summary": {
                "schema_version": 1,
                "checked_field_count": 8,
                "invalid_field_count": 0,
                "canonicalization_version": "clea-event-jcs-v1",
            },
        }
        self.assertIsNone(self.validator.validate(
            "task.schema_validated", 1, self.envelope, valid
        ))
        invalid = {
            **valid,
            "validation_summary": {**valid["validation_summary"], "invalid_field_count": 1},
        }
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate("task.schema_validated", 1, self.envelope, invalid)

    def test_task_validation_failed_uses_event_scoped_reason_codes_and_redacted_path(self):
        valid = {"reason_code": "UNKNOWN_PARAMETERS", "field_path": "#/parameters"}
        self.assertIsNone(self.validator.validate(
            "task.validation_failed", 1, self.envelope, valid
        ))
        for payload in (
            {"reason_code": "TOKEN_INVALID", "field_path": "#/parameters"},
            {"reason_code": "UNKNOWN_PARAMETERS", "field_path": "C:\\Users\\secret"},
            {"reason_code": "UNKNOWN_PARAMETERS", "field_path": "#/parameters", "extra": "raw"},
        ):
            with self.subTest(payload=payload), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("task.validation_failed", 1, self.envelope, payload)


    def test_task_revision_created_requires_monotonic_revision_and_digest(self):
        self.assertIsNone(self.validator.validate(
            "task.revision_created", 1, self.envelope,
            {"previous_revision": 1, "new_digest": "b" * 64},
        ))
        for payload in (
            {"previous_revision": 0, "new_digest": "b" * 64},
            {"previous_revision": 1, "new_digest": "B" * 64},
        ):
            with self.subTest(payload=payload), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("task.revision_created", 1, self.envelope, payload)

    def test_task_duplicate_received_requires_explicit_digest_match_boolean(self):
        valid = {"request_id": "req_00000002", "existing_event_id": "evt_00000001", "digest_match": False}
        self.assertIsNone(self.validator.validate(
            "task.duplicate_received", 1, self.envelope, valid
        ))
        invalid = {**valid, "digest_match": "false"}
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate("task.duplicate_received", 1, self.envelope, invalid)

    def test_task_state_changed_uses_closed_task_state_enum(self):
        valid = {"from_state": "RECEIVED", "to_state": "ELIGIBLE", "causing_event_id": "evt_00000001"}
        self.assertIsNone(self.validator.validate(
            "task.state_changed", 1, self.envelope, valid
        ))
        invalid = {**valid, "to_state": "MAGIC"}
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate("task.state_changed", 1, self.envelope, invalid)

    def test_schema_identity_and_dialect_are_checked(self):
        def wrong_loader(event_type, version):
            schema = dict(_SCHEMA_LOADER.load(event_type, version))
            schema["event_type"] = "wrong.event"
            return schema
        validator = JsonSchemaEventPayloadValidator(wrong_loader)
        with self.assertRaisesRegex(ValueError, "event_type mismatch"):
            validator.validate("task.received", 1, self.envelope, {})


    def test_registry_adapter_delegates_to_packaged_schema_validator(self):
        adapter = EventSchemaRegistryAdapter(
            JsonSchemaEventPayloadValidator(_SCHEMA_LOADER.load)
        )
        payload = {
            "request_id": "req_00000001",
            "task_digest": "a" * 64,
            "source_type": "extension_request",
        }
        self.assertIsNone(adapter.validate(
            "task.received", 1, self.envelope, payload, for_write=True
        ))
        with self.assertRaises(EventPayloadSchemaError):
            adapter.validate(
                "task.received", 1, self.envelope,
                {**payload, "unrecognized": "reject"},
                for_write=True,
            )
        with self.assertRaisesRegex(ValueError, "unknown event type"):
            adapter.validate("task.not_registered", 1, self.envelope, {}, for_write=True)

    def test_package_loader_rejects_missing_schema_and_manifest(self):
        with self.assertRaisesRegex(ValueError, "schema is missing"):
            _SCHEMA_LOADER.load("task.not_packaged", 1)
        with self.assertRaisesRegex(ValueError, "manifest is missing"):
            _SCHEMA_LOADER.load_manifest()

    def test_unknown_schema_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "schema is missing"):
            self.validator.validate("task.unknown", 1, self.envelope, {})


    def test_policy_evaluated_v2_enforces_conditional_digest_and_resource_contract(self):
        base = {
            "evaluation_id": "eval_00000001",
            "policy_id": "host.git.status.r1.v1",
            "reason_code": "CANDIDATE_POLICY_MATCH",
            "request_digest": "a" * 64,
            "policy_version": "1.0",
            "risk_level": "R1",
            "decision": "allow_candidate",
            "confirmation_level": "single",
            "execution_blockers": [
                "EXECUTION_PHASE_NOT_APPROVED",
                "EXECUTOR_DISABLED",
                "GLOBAL_EXECUTION_DISABLED",
            ],
            "policy_digest": "b" * 64,
            "effective_parameters_digest": "c" * 64,
            "resource_digest": "d" * 64,
            "resource_summary": {
                "root_id": "root_00000001",
                "resource_type": "git_repository",
                "object_kind": "directory",
                "resolver_version": "win-resource-v1",
            },
            "policy_binding_digest": "e" * 64,
        }
        self.assertIsNone(self.validator.validate(
            "policy.evaluated", 2, self.envelope, base
        ))
        unavailable = {
            **{k: v for k, v in base.items() if k not in {
                "policy_digest", "effective_parameters_digest", "resource_digest",
                "resource_summary", "policy_binding_digest",
            }},
            "policy_id": "host.system.policy_unavailable.v1",
            "reason_code": "POLICY_UNAVAILABLE",
            "risk_level": "R5",
            "decision": "deny",
            "confirmation_level": "none",
            "execution_blockers": [],
        }
        self.assertIsNone(self.validator.validate(
            "policy.evaluated", 2, self.envelope, unavailable
        ))
        invalid_payloads = (
            {**base, "resource_summary": None},
            {key: value for key, value in base.items() if key != "effective_parameters_digest"},
            {**base, "extra": "must reject"},
            {**unavailable, "policy_digest": "b" * 64},
            {**unavailable, "policy_binding_digest": "f" * 64},
            {**base, "policy_digest": None},
            {**base, "policy_id": "host.unknown.rule.v1"},
            {**base, "risk_level": "R5"},
            {**unavailable, "policy_id": "host.policy.default_deny.v1"},
        )
        for payload in invalid_payloads:
            with self.subTest(payload=payload), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("policy.evaluated", 2, self.envelope, payload)

    def test_policy_denied_v2_accepts_optional_binding_digest_only(self):
        valid = {
            "evaluation_id": "eval_00000002",
            "policy_id": "host.policy.default_deny.v1",
            "reason_code": "ACTION_NOT_ALLOWED",
            "risk_level": "R5",
            "policy_binding_digest": "a" * 64,
        }
        self.assertIsNone(self.validator.validate(
            "policy.denied", 2, self.envelope, valid
        ))
        invalid = {**valid, "policy_binding_digest": "A" * 64, "unexpected": True}
        with self.assertRaises(EventPayloadSchemaError):
            self.validator.validate("policy.denied", 2, self.envelope, invalid)

    def test_policy_candidate_eligible_v2_requires_full_blockers_and_binding(self):
        valid = {
            "evaluation_id": "eval_00000003",
            "policy_id": "host.git.status.r1.v1",
            "reason_code": "CANDIDATE_POLICY_MATCH",
            "risk_level": "R1",
            "allow_candidate": True,
            "policy_binding_digest": "a" * 64,
            "execution_blockers": [
                "EXECUTION_PHASE_NOT_APPROVED",
                "EXECUTOR_DISABLED",
                "GLOBAL_EXECUTION_DISABLED",
            ],
        }
        self.assertIsNone(self.validator.validate(
            "policy.candidate_eligible", 2, self.envelope, valid
        ))
        for payload in (
            {**valid, "allow_candidate": False},
            {**valid, "execution_blockers": ["GLOBAL_EXECUTION_DISABLED"]},
            {**valid, "policy_binding_digest": None},
        ):
            with self.subTest(payload=payload), self.assertRaises(EventPayloadSchemaError):
                self.validator.validate("policy.candidate_eligible", 2, self.envelope, payload)


    def test_policy_historical_v1_schemas_are_read_only_and_validate_old_shapes(self):
        adapter = EventSchemaRegistryAdapter(self.validator)
        historical = (
            ("policy.evaluated", {"policy_version": "1.0", "risk_level": "R1", "decision": "allow_candidate"}),
            ("policy.denied", {"policy_id": "host.policy.default_deny.v1", "reason_code": "ACTION_NOT_ALLOWED", "risk_level": "R5"}),
            ("policy.candidate_eligible", {"policy_id": "host.git.status.r1.v1", "risk_level": "R1", "allow_candidate": True}),
        )
        for event_type, payload in historical:
            with self.subTest(event_type=event_type):
                self.assertIsNone(self.validator.validate(
                    event_type, 1, self.envelope, payload
                ))
                self.assertIsNone(adapter.validate(
                    event_type, 1, self.envelope, payload, for_write=False
                ))
                with self.assertRaisesRegex(ValueError, "read-only"):
                    adapter.validate(
                        event_type, 1, self.envelope, payload, for_write=True
                    )

if __name__ == "__main__":
    unittest.main()
