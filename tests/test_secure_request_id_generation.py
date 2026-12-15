"""Host RequestId generation used for legacy migration observations.

Registered explicitly in the protected B-01 verification orchestrator.
"""
from __future__ import annotations

import unittest

from host.clea_host.domain.identifiers import RequestId
from host.clea_host.infrastructure.id_generator import SecureIdGenerator


class SecureRequestIdGenerationTests(unittest.TestCase):
    def test_request_id_is_host_generated_typed_and_unique(self) -> None:
        generator = SecureIdGenerator()
        first = generator.new_request_id()
        second = generator.new_request_id()

        self.assertIsInstance(first, RequestId)
        self.assertIsInstance(second, RequestId)
        self.assertTrue(first.value)
        self.assertNotEqual(first, second)

    def test_request_id_namespace_is_not_an_event_or_transaction_id(self) -> None:
        generator = SecureIdGenerator()
        request_id = generator.new_request_id()
        event_id = generator.new_event_id()
        transaction_id = generator.new_transaction_id()

        self.assertIsInstance(request_id, RequestId)
        self.assertNotEqual(request_id.value, event_id.value)
        self.assertNotEqual(request_id.value, transaction_id.value)


if __name__ == "__main__":
    unittest.main()
