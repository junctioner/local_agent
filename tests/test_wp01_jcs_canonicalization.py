import hashlib
import json
import unittest
from pathlib import Path

import rfc8785

from host.clea_host.application.task_request_factory import (
    DefaultTaskPayloadCanonicalizer, TaskRequestFactory, TaskValidationError,
)
from host.clea_host.domain.errors import CanonicalizationFailure
from host.clea_host.domain.immutable_json import ImmutableJsonObject
from host.clea_host.domain.value_objects import HexDigest
from host.clea_host.infrastructure.jcs_canonicalizer import (
    CANONICALIZATION_VERSION, Rfc8785Canonicalizer, Sha256DigestProvider,
)


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "jcs-vectors.json"


class Rfc8785VectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vectors = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["vectors"]
        cls.canonicalizer = Rfc8785Canonicalizer()

    def test_all_shared_vectors_match_rfc8785(self):
        for vector in self.vectors:
            with self.subTest(vector=vector["name"]):
                actual = rfc8785.dumps(vector["input"]).decode("utf-8")
                self.assertEqual(actual, vector["canonical"])
                if type(vector["input"]) is dict:
                    wrapped = self.canonicalizer.canonicalize(ImmutableJsonObject(vector["input"]))
                    self.assertEqual(wrapped.decode("utf-8"), vector["canonical"])

    def test_canonicalization_is_deterministic_and_does_not_mutate_input(self):
        source = {"z": [3, {"b": 2, "a": 1}], "a": "value"}
        frozen = ImmutableJsonObject(source)
        first = self.canonicalizer.canonicalize(frozen)
        second = self.canonicalizer.canonicalize(frozen)
        self.assertEqual(first, second)
        self.assertEqual(source, {"z": [3, {"b": 2, "a": 1}], "a": "value"})

    def test_safe_integer_boundary_is_supported(self):
        self.assertEqual(
            self.canonicalizer.canonicalize(ImmutableJsonObject({"n": 2**53 - 1})),
            b'{"n":9007199254740991}',
        )
        self.assertEqual(
            self.canonicalizer.canonicalize(ImmutableJsonObject({"n": -(2**53 - 1)})),
            b'{"n":-9007199254740991}',
        )

    def test_unsafe_integer_and_invalid_surrogate_fail_closed(self):
        with self.assertRaises(CanonicalizationFailure) as caught:
            self.canonicalizer.canonicalize(ImmutableJsonObject({"n": 2**53}))
        self.assertEqual(caught.exception.code, "JCS_INPUT_INVALID")
        # Construct an actual lone UTF-16 surrogate, not the six-character
        # escape sequence "\\ud800".
        with self.assertRaises(CanonicalizationFailure):
            self.canonicalizer.canonicalize(ImmutableJsonObject({"s": chr(0xD800)}))

    def test_version_and_digest_are_fixed(self):
        self.assertEqual(CANONICALIZATION_VERSION, "rfc8785/1")
        digest = Sha256DigestProvider().digest(b'{"a":2,"b":1}')
        self.assertEqual(digest, HexDigest("d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772"))

    def test_digest_provider_rejects_non_bytes_and_empty_input(self):
        provider = Sha256DigestProvider()
        with self.assertRaises(TypeError):
            provider.digest(bytearray(b"{}"))
        with self.assertRaises(TypeError):
            provider.digest(b"")


class TaskRequestCanonicalizationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.factory = TaskRequestFactory(DefaultTaskPayloadCanonicalizer(
            Rfc8785Canonicalizer(), Sha256DigestProvider()
        ))
        self.task = {
            "protocol": "CLEA", "version": "1.0", "task_id": "task-1234",
            "task_type": "git", "title": "Canonicalize request", "executor": "git",
            "action": "status", "parameters": {"z": 2, "a": 1},
        }

    def test_task_request_uses_rfc8785_bytes_and_sha256(self):
        request = self.factory.from_untrusted_json(self.task)
        expected = b'{"action":"status","executor":"git","parameters":{"a":1,"z":2},"protocol":"CLEA","task_id":"task-1234","task_type":"git","title":"Canonicalize request","version":"1.0"}'
        self.assertEqual(request.canonical_payload_bytes, expected)
        self.assertEqual(request.payload_digest.value, hashlib.sha256(expected).hexdigest())
        self.assertNotEqual(request.task_digest.value, request.payload_digest)
        self.assertEqual(request.canonicalization_version, "rfc8785/1")

    def test_unsafe_json_integer_is_rejected_by_factory(self):
        source = dict(self.task, parameters={"unsafe": 2**53})
        with self.assertRaises(TaskValidationError) as caught:
            self.factory.from_untrusted_json(source)
        self.assertEqual(caught.exception.code, "TASK_JSON_INVALID")


if __name__ == "__main__":
    unittest.main()
