"""WP03 Genesis and canonical-event hash fixed vectors used by WP02 Fresh Init."""
from __future__ import annotations

import hashlib
import unittest

import rfc8785

GENESIS_VERSION = "clea-audit-genesis-v1"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"
EVENT_HASH = "529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5"
PREVIOUS_HASH = GENESIS_HASH

EVENT = {
    "actor_id": "native_host",
    "actor_type": "host",
    "authorization_request_id": None,
    "canonicalization_version": "clea-event-jcs-v1",
    "event_id": "evt_test_0001",
    "event_schema_version": 1,
    "event_type": "host.session_started",
    "execution_attempt_id": None,
    "host_session_id": "host_test_0001",
    "occurred_at_utc": "2026-12-10T00:00:00.000Z",
    "outcome": "accepted",
    "payload_json": {"host_version": "0.1.0", "installation_id": "inst_test_1"},
    "previous_event_hash": PREVIOUS_HASH,
    "reason_code": None,
    "recorded_at_utc": "2026-12-10T00:00:00.000Z",
    "request_revision": None,
    "sequence_no": 1,
    "source": "native_host",
    "task_id": None,
    "transaction_expected_event_count": 1,
    "transaction_first_sequence": 1,
    "transaction_id": "txn_test_0001",
    "transaction_last_sequence": 1,
    "transaction_ordinal": 1,
    "transaction_purpose": "host_session",
    "transaction_recorded_at_utc": "2026-12-10T00:00:00.000Z",
}

EXPECTED_CANONICAL_EVENT = (
    '{"actor_id":"native_host","actor_type":"host","authorization_request_id":null,'
    '"canonicalization_version":"clea-event-jcs-v1","event_id":"evt_test_0001",'
    '"event_schema_version":1,"event_type":"host.session_started",'
    '"execution_attempt_id":null,"host_session_id":"host_test_0001",'
    '"occurred_at_utc":"2026-12-10T00:00:00.000Z","outcome":"accepted",'
    '"payload_json":{"host_version":"0.1.0","installation_id":"inst_test_1"},'
    '"previous_event_hash":"6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",'
    '"reason_code":null,"recorded_at_utc":"2026-12-10T00:00:00.000Z",'
    '"request_revision":null,"sequence_no":1,"source":"native_host","task_id":null,'
    '"transaction_expected_event_count":1,"transaction_first_sequence":1,'
    '"transaction_id":"txn_test_0001","transaction_last_sequence":1,'
    '"transaction_ordinal":1,"transaction_purpose":"host_session",'
    '"transaction_recorded_at_utc":"2026-12-10T00:00:00.000Z"}'
)


def frame(value: bytes) -> bytes:
    return len(value).to_bytes(8, "big", signed=False) + value


class WP03GenesisHashVectorTests(unittest.TestCase):
    def test_genesis_sha256_fixed_vector(self) -> None:
        self.assertEqual(
            hashlib.sha256(b"CLEA-AUDIT-GENESIS-V1").hexdigest(),
            GENESIS_HASH,
        )
        self.assertEqual(GENESIS_VERSION, "clea-audit-genesis-v1")

    def test_rfc8785_canonical_event_and_length_framed_hash_fixed_vector(self) -> None:
        canonical = rfc8785.dumps(EVENT)
        self.assertEqual(canonical.decode("utf-8"), EXPECTED_CANONICAL_EVENT)
        self.assertEqual(len(canonical), 894)
        domain = b"CLEA-AUDIT-EVENT-HASH-V1\x00"
        self.assertEqual(len(domain), 25)
        previous_hash_bytes = bytes.fromhex(PREVIOUS_HASH)
        self.assertEqual(len(previous_hash_bytes), 32)
        digest = hashlib.sha256(
            frame(domain) + frame(canonical) + frame(previous_hash_bytes)
        ).hexdigest()
        self.assertEqual(digest, EVENT_HASH)


if __name__ == "__main__":
    unittest.main()
