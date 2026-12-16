"""Tests for strict audit JSON decoding."""
import unittest

from host.clea_host.infrastructure.audit.strict_json import (
    DuplicateJsonKeyError,
    parse_strict_json_object,
)


class StrictJsonTests(unittest.TestCase):
    def test_valid_object_and_utf8_bytes(self):
        self.assertEqual(parse_strict_json_object('{"a":1,"b":{"c":"雪"}}'), {"a": 1, "b": {"c": "雪"}})
        self.assertEqual(parse_strict_json_object('{"a":1}'.encode("utf-8")), {"a": 1})

    def test_duplicate_keys_rejected_at_every_object_depth(self):
        for source in ('{"a":1,"a":2}', '{"outer":{"x":1,"x":2}}'):
            with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
                parse_strict_json_object(source)

    def test_non_json_numeric_constants_rejected(self):
        for source in ('{"n":NaN}', '{"n":Infinity}', '{"n":-Infinity}', '{"n":1e999}'):
            with self.assertRaises(ValueError):
                parse_strict_json_object(source)

    def test_non_object_root_rejected(self):
        for source in ("[]", "null", "1", '"text"'):
            with self.assertRaisesRegex(ValueError, "root must be an object"):
                parse_strict_json_object(source)

    def test_invalid_utf8_and_wrong_input_type_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            parse_strict_json_object(b'{"x":"\\xff"}'[:0] + b'\xff')
        with self.assertRaises(TypeError):
            parse_strict_json_object(123)

    def test_byte_depth_and_node_limits(self):
        with self.assertRaisesRegex(ValueError, "byte length"):
            parse_strict_json_object('{"x":"long"}', max_bytes=4)
        with self.assertRaisesRegex(ValueError, "nesting depth"):
            parse_strict_json_object('{"a":{"b":1}}', max_depth=2)
        with self.assertRaisesRegex(ValueError, "node count"):
            parse_strict_json_object('{"a":1,"b":2}', max_nodes=2)

    def test_boolean_and_null_remain_json_values(self):
        self.assertEqual(parse_strict_json_object('{"enabled":true,"value":null}'), {"enabled": True, "value": None})


if __name__ == "__main__":
    unittest.main()
