import unittest

from host.clea_host.infrastructure.schema.draft202012 import Draft202012SchemaValidator


class Draft202012SchemaValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = Draft202012SchemaValidator()
        self.schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "minLength": 1},
                "enabled": {"type": "boolean"},
            },
            "required": ["task_id"],
            "additionalProperties": False,
        }

    def test_accepts_valid_payload(self):
        self.validator(self.schema, {"task_id": "task-1", "enabled": False})

    def test_rejects_missing_required_property(self):
        with self.assertRaisesRegex(ValueError, "payload violates"):
            self.validator(self.schema, {})

    def test_rejects_wrong_type_and_unknown_properties(self):
        with self.assertRaises(ValueError):
            self.validator(self.schema, {"task_id": 123})
        with self.assertRaises(ValueError):
            self.validator(self.schema, {"task_id": "task-1", "extra": True})

    def test_rejects_invalid_schema(self):
        with self.assertRaisesRegex(ValueError, "registered JSON Schema is invalid"):
            self.validator({"type": "not-a-json-schema-type"}, {})

    def test_does_not_echo_payload_values_in_error(self):
        secret = "do-not-leak-this-value"
        with self.assertRaises(ValueError) as caught:
            self.validator(self.schema, {"task_id": secret, "unknown": secret})
        self.assertNotIn(secret, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
