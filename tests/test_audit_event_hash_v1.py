import unittest

from host.clea_host.infrastructure.audit_event_hash import (
    AuditEventHashError,
    AuditEventHashV1,
    AuditTransactionMetadata,
    DOMAIN_SEPARATOR,
    GENESIS_HASH,
)


class AuditEventHashV1Tests(unittest.TestCase):
    def setUp(self):
        self.event = {
            "event_id": "evt_test_0001",
            "event_type": "host.session_started",
            "event_schema_version": 1,
            "occurred_at_utc": "2026-12-10T00:00:00.000Z",
            "recorded_at_utc": "2026-12-10T00:00:00.000Z",
            "host_session_id": "host_test_0001",
            "sequence_no": 1,
            "transaction_id": "txn_test_0001",
            "transaction_ordinal": 1,
            "task_id": None,
            "request_revision": None,
            "authorization_request_id": None,
            "execution_attempt_id": None,
            "actor_type": "host",
            "actor_id": "native_host",
            "source": "native_host",
            "outcome": "accepted",
            "reason_code": None,
            "payload_json": {
                "host_version": "0.1.0",
                "installation_id": "inst_test_1",
            },
            "previous_event_hash": GENESIS_HASH,
        }
        self.transaction = AuditTransactionMetadata(
            purpose="host_session",
            expected_event_count=1,
            first_sequence=1,
            last_sequence=1,
            recorded_at_utc="2026-12-10T00:00:00.000Z",
        )

    def test_fixed_m296_hash_vector(self):
        hasher = AuditEventHashV1()
        canonical = hasher.canonical_event(self.event, self.transaction)
        self.assertEqual(len(canonical), 894)
        self.assertEqual(len(DOMAIN_SEPARATOR), 25)
        self.assertEqual(
            hasher.calculate(self.event, self.transaction),
            "529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5",
        )

    def test_hash_is_independent_of_mapping_insertion_order(self):
        hasher = AuditEventHashV1()
        reversed_event = dict(reversed(list(self.event.items())))
        self.assertEqual(
            hasher.calculate(self.event, self.transaction),
            hasher.calculate(reversed_event, self.transaction),
        )

    def test_previous_hash_must_be_lowercase_sha256(self):
        hasher = AuditEventHashV1()
        invalid = dict(self.event, previous_event_hash=GENESIS_HASH.upper())
        with self.assertRaises(AuditEventHashError):
            hasher.calculate(invalid, self.transaction)

    def test_transaction_recorded_time_must_match_event(self):
        hasher = AuditEventHashV1()
        invalid = dict(self.event, recorded_at_utc="2026-12-11T00:00:00.000Z")
        with self.assertRaises(AuditEventHashError):
            hasher.calculate(invalid, self.transaction)

    def test_envelope_rejects_missing_or_unknown_fields(self):
        hasher = AuditEventHashV1()
        invalid = dict(self.event)
        invalid.pop("reason_code")
        with self.assertRaises(AuditEventHashError):
            hasher.calculate(invalid, self.transaction)
        invalid = dict(self.event, unexpected="value")
        with self.assertRaises(AuditEventHashError):
            hasher.calculate(invalid, self.transaction)


if __name__ == "__main__":
    unittest.main()
