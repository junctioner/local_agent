import hashlib
import json
import unittest

from host.clea_host.application.task_request_factory import (
    CanonicalizedTaskPayload, TaskRequestFactory, TaskValidationError,
)
from host.clea_host.domain.immutable_json import ImmutableJsonObject
from host.clea_host.domain.identifiers import HostSessionId, RequestId, TaskId
from host.clea_host.domain.task import TaskRequest
from host.clea_host.domain.value_objects import HexDigest, SchemaFieldPath, UtcTimestamp
from host.clea_host.transport.dto import (
    Capability, HelloAckPayload, HostErrorPayload, NativeRequestFactory,
    NativeResponseFactory, NativeResponseType, PongPayload, TaskAckPayload,
    TaskQueryAckPayload, TaskResultQueryAckPayload,
)
from host.clea_host.transport.strict_json import StrictJsonError, StrictJsonLimits, StrictJsonParser


class StrictJsonParserTests(unittest.TestCase):
    def test_valid_object_and_nested_values(self):
        parsed = StrictJsonParser().parse(b'{"name":"CLEA","items":[1,true,null,{"ok":false}]}')
        self.assertEqual(parsed["name"], "CLEA")
        self.assertEqual(parsed["items"][3]["ok"], False)

    def test_duplicate_keys_are_rejected(self):
        with self.assertRaises(StrictJsonError) as caught:
            StrictJsonParser().parse(b'{"task_id":"first","task_id":"second"}')
        self.assertEqual(caught.exception.code, "DUPLICATE_JSON_KEY")

    def test_nan_infinity_and_overflow_float_are_rejected(self):
        for raw in (b'{"v":NaN}', b'{"v":Infinity}', b'{"v":-Infinity}', b'{"v":1e999}'):
            with self.subTest(raw=raw), self.assertRaises(StrictJsonError):
                StrictJsonParser().parse(raw)

    def test_invalid_utf8_and_unpaired_surrogate_are_rejected(self):
        with self.assertRaises(StrictJsonError):
            StrictJsonParser().parse(b'{"x":"\xff"}')
        with self.assertRaises(StrictJsonError):
            StrictJsonParser().parse(b'{"x":"\\ud800"}')

    def test_byte_depth_node_array_and_string_limits(self):
        cases = [
            (b'{"x":"12345"}', StrictJsonLimits(max_string_bytes=4), "STRING_TOO_LARGE"),
            (b'{"x":[1,2,3]}', StrictJsonLimits(max_array_items=2), "ARRAY_TOO_LARGE"),
            (b'{"x":{"y":{"z":1}}}', StrictJsonLimits(max_depth=1), "JSON_DEPTH_LIMIT"),
            (b'{"x":1,"y":2}', StrictJsonLimits(max_nodes=2), "JSON_COMPLEXITY_LIMIT"),
            (b'{"x":1}', StrictJsonLimits(max_bytes=2), "MESSAGE_TOO_LARGE"),
        ]
        for raw, limits, code in cases:
            with self.subTest(code=code), self.assertRaises(StrictJsonError) as caught:
                StrictJsonParser(limits).parse(raw)
            self.assertEqual(caught.exception.code, code)

    def test_top_level_must_be_object_by_default(self):
        with self.assertRaises(StrictJsonError) as caught:
            StrictJsonParser().parse(b'[1,2]')
        self.assertEqual(caught.exception.code, "TOP_LEVEL_TYPE_INVALID")


class ImmutableJsonTests(unittest.TestCase):
    def test_freeze_is_recursive_and_detached_from_input(self):
        original = {"nested": {"items": [1, {"enabled": True}]}}
        frozen = ImmutableJsonObject(original)
        original["nested"]["items"][1]["enabled"] = False
        self.assertTrue(frozen["nested"]["items"][1]["enabled"])
        with self.assertRaises(TypeError):
            frozen["nested"]["items"][1]["enabled"] = False
        with self.assertRaises(AttributeError):
            frozen["nested"]["items"].append(3)
        mutable_copy = frozen.to_dict()
        mutable_copy["nested"]["items"].append(3)
        self.assertEqual(len(frozen["nested"]["items"]), 2)

    def test_non_json_objects_are_rejected(self):
        with self.assertRaises(TypeError):
            ImmutableJsonObject({"bad": {1, 2}})
        with self.assertRaises(ValueError):
            ImmutableJsonObject({"bad": float("inf")})

    def test_schema_field_path_uses_rfc6901_escaping_and_ascii_fragment(self):
        self.assertEqual(SchemaFieldPath.from_segments("parameters", "a/b~c").value,
                         "#/parameters/a~1b~0c")
        self.assertEqual(SchemaFieldPath.from_segments("metadata", "名").value,
                         "#/metadata/%E5%90%8D")
        with self.assertRaises(ValueError):
            SchemaFieldPath("not-a-pointer")


class NativeRequestDtoTests(unittest.TestCase):
    def request(self, message_type="ping", payload=None, **extra):
        value = {
            "protocol": "CLEA-NM", "version": 1, "message_type": message_type,
            "request_id": "request-0001", "payload": payload or {},
        }
        value.update(extra)
        return NativeRequestFactory.from_mapping(value)

    def test_strict_parser_is_used_for_wire_bytes(self):
        raw = b'{"protocol":"CLEA-NM","version":1,"message_type":"ping","request_id":"request-0001","payload":{}}'
        request = NativeRequestFactory.from_bytes(raw)
        self.assertEqual(request.message_type.value, "ping")
        with self.assertRaises(Exception):
            NativeRequestFactory.from_bytes(
                b'{"protocol":"CLEA-NM","version":1,"message_type":"ping","request_id":"request-0001","payload":{},"payload":{}}'
            )

    def test_envelope_exact_fields_and_bool_version_rejection(self):
        with self.assertRaises(Exception):
            NativeRequestFactory.from_mapping({
                "protocol": "CLEA-NM", "version": 1, "message_type": "ping",
                "request_id": "request-0001", "payload": {}, "extra": False,
            })
        with self.assertRaises(Exception):
            NativeRequestFactory.from_mapping({
                "protocol": "CLEA-NM", "version": True, "message_type": "ping",
                "request_id": "request-0001", "payload": {},
            })

    def test_request_id_is_strict_visible_ascii(self):
        value = {"protocol": "CLEA-NM", "version": 1, "message_type": "ping",
                 "request_id": "request with space", "payload": {}}
        with self.assertRaises(Exception):
            NativeRequestFactory.from_mapping(value)

    def test_hello_payload_is_allowlisted_and_unique(self):
        request = self.request("hello", {
            "supported_versions": [1], "extension_build": "dev-1",
            "requested_capabilities": ["health_check", "task_query"],
        })
        payload = NativeRequestFactory.parse_payload(request)
        self.assertEqual(payload.supported_versions, (1,))
        self.assertEqual(payload.requested_capabilities, (Capability.HEALTH_CHECK, Capability.TASK_QUERY))
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("hello", {
                "supported_versions": [1, 1], "extension_build": "dev",
                "requested_capabilities": ["health_check"],
            }))
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("hello", {
                "supported_versions": [True], "extension_build": "dev",
                "requested_capabilities": ["health_check"],
            }))
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("hello", {
                "supported_versions": [1], "extension_build": "dev",
                "requested_capabilities": ["execute"],
            }))

    def test_ping_rejects_bool_timestamp_and_unknown_fields(self):
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("ping", {"client_timestamp": True}))
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("ping", {"extra": 1}))
        self.assertIsNone(NativeRequestFactory.parse_payload(self.request("ping", {})).client_timestamp)

    def test_task_submit_and_query_payloads_are_typed(self):
        task = {"protocol": "CLEA", "version": "1.0", "task_id": "task-1234"}
        payload = NativeRequestFactory.parse_payload(self.request("task_submit", {"task": task}))
        self.assertEqual(payload.task["task_id"], "task-1234")
        query = NativeRequestFactory.parse_payload(self.request("task_get", {"task_id": "task-1234"}))
        self.assertEqual(query.task_id, TaskId("task-1234"))
        with self.assertRaises(Exception):
            NativeRequestFactory.parse_payload(self.request("task_get", {"task_id": "bad id"}))

    def test_native_response_dtos_are_typed_and_keep_execution_disabled(self):
        request = self.request()
        hello = HelloAckPayload(
            1, "0.4.0", HostSessionId("host-session-1"),
            (Capability.HEALTH_CHECK,), False,
        )
        response = NativeResponseFactory.create(request, hello)
        self.assertEqual(response.message_type, NativeResponseType.HELLO_ACK)
        self.assertFalse(response.to_mapping()["payload"]["execution_enabled"])

        pong = NativeResponseFactory.create(request, PongPayload(1.25))
        self.assertEqual(pong.to_mapping()["message_type"], "pong")

        task_ack = TaskAckPayload(
            True, False, TaskId("task-1234"), "received",
            UtcTimestamp("2026-12-11T07:00:00.000Z"),
        )
        self.assertFalse(NativeResponseFactory.create(request, task_ack).to_mapping()["payload"]["execution_enabled"])

        missing_task = TaskQueryAckPayload(False, TaskId("task-1234"))
        self.assertFalse(NativeResponseFactory.create(request, missing_task).to_mapping()["payload"]["execution_enabled"])

        missing_result = TaskResultQueryAckPayload(False, TaskId("task-1234"))
        result_mapping = NativeResponseFactory.create(request, missing_result).to_mapping()
        self.assertFalse(result_mapping["payload"]["execution_verified"])
        self.assertFalse(result_mapping["payload"]["execution_enabled"])

        error = NativeResponseFactory.create(request, HostErrorPayload("INVALID_JSON", "Request is invalid"))
        self.assertEqual(error.to_mapping()["payload"]["code"], "INVALID_JSON")

    def test_response_dtos_reject_execution_flag_escalation_and_incomplete_found_records(self):
        with self.assertRaises(ValueError):
            PongPayload(0.0, True)
        with self.assertRaises(ValueError):
            HelloAckPayload(1, "0.4.0", HostSessionId("host-session-1"),
                            (Capability.HEALTH_CHECK,), True)
        with self.assertRaises(ValueError):
            HelloAckPayload(1, "0.4.0", HostSessionId("host-session-1"),
                            (Capability.TASK_QUERY, Capability.HEALTH_CHECK), False)
        with self.assertRaises(ValueError):
            TaskQueryAckPayload(True, TaskId("task-1234"))
        with self.assertRaises(ValueError):
            TaskResultQueryAckPayload(True, TaskId("task-1234"))


class _FakeCanonicalizer:
    def canonicalize_task_payload(self, payload):
        # Test-only deterministic stand-in. Production JCS is supplied by PR01-D.
        raw = json.dumps(payload.to_dict(), ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
        return CanonicalizedTaskPayload(raw, HexDigest(hashlib.sha256(raw).hexdigest()), "test-only-v1")


class TaskRequestFactoryTests(unittest.TestCase):
    def setUp(self):
        self.factory = TaskRequestFactory(_FakeCanonicalizer())
        self.sample = {
            "protocol": "CLEA", "version": "1.0", "task_id": "task-1234",
            "task_type": "git", "title": "Inspect repository", "executor": "git",
            "action": "status", "parameters": {"working_directory": "D:\\workspace\\repo",
                                                 "options": ["short", {"safe": True}]},
            "confirmation": "required", "result_mode": "draft",
        }

    def test_builds_immutable_task_request_without_enabling_execution(self):
        task = self.factory.from_untrusted_json(self.sample)
        self.assertIsInstance(task, TaskRequest)
        self.assertEqual(task.task_id, TaskId("task-1234"))
        self.assertEqual(task.parameters["options"][1]["safe"], True)
        self.assertTrue(task.task_digest.value.value)
        self.assertEqual(task.canonicalization_version, "test-only-v1")
        with self.assertRaises(TypeError):
            task.parameters["options"][1]["safe"] = False
        with self.assertRaises(Exception):
            task.title = "changed"

    def test_factory_detaches_from_mutable_caller_input(self):
        source = dict(self.sample)
        source["parameters"] = {"nested": {"items": [1]}}
        task = self.factory.from_untrusted_json(source)
        source["parameters"]["nested"]["items"].append(2)
        self.assertEqual(task.parameters["nested"]["items"], (1,))

    def test_missing_and_unknown_fields_fail_closed_even_when_false(self):
        source = dict(self.sample)
        source["approved"] = False
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_FIELDS_INVALID")
        self.assertEqual(caught.exception.field_path.value, "#/%2A")
        source = dict(self.sample)
        del source["action"]
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.field_path.value, "#/action")

    def test_task_protocol_and_field_ranges_are_preserved(self):
        source = dict(self.sample, timeout_seconds=True)
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_TIMEOUT_INVALID")
        source = dict(self.sample, task_type="git", executor="python")
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_EXECUTOR_MISMATCH")
        source = dict(self.sample, depends_on=["task-1234", "task-1234"])
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_DEPENDENCIES_INVALID")

    def test_parameters_metadata_and_json_complexity_are_bounded(self):
        source = dict(self.sample, parameters=[])
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_PARAMETERS_INVALID")
        source = dict(self.sample, metadata="not-an-object")
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_METADATA_INVALID")
        source = dict(self.sample, parameters={"huge": "x" * 8193})
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_COMPLEXITY_LIMIT")

    def test_no_implicit_defaults_are_added(self):
        task = self.factory.from_untrusted_json(self.sample)
        self.assertIsNone(task.description)
        self.assertIsNone(task.timeout_seconds)
        self.assertIsNone(task.depends_on)
        self.assertIsNone(task.metadata)
        self.assertNotIn("description", task.validated_payload)


if __name__ == "__main__":
    unittest.main()
