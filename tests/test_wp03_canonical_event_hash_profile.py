"""Frozen M2.9.6 canonical-event and hash-profile contracts."""
import json
import unittest

from host.clea_host.infrastructure.audit.canonical_event import (
    CANONICALIZATION_VERSION,
    build_canonical_event_object,
    canonicalize_event,
)
from host.clea_host.infrastructure.audit.event_hash import event_hash
from host.clea_host.infrastructure.audit.hash_profile import (
    CANONICALIZATION_VERSION as PROFILE_CANONICALIZATION_VERSION,
    GENESIS_HASH,
    HASH_ALGORITHM_VERSION,
    HashProfile,
    parse_profile_row,
    profile_for_sequence,
    profile_key,
    validate_profile_ranges,
)


def fixed_event():
    return {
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
        "payload_json": {"host_version": "0.1.0", "installation_id": "inst_test_1"},
        "previous_event_hash": GENESIS_HASH,
    }


def fixed_transaction():
    return {
        "transaction_id": "txn_test_0001",
        "purpose": "host_session",
        "expected_event_count": 1,
        "first_sequence": 1,
        "last_sequence": 1,
        "recorded_at_utc": "2026-12-10T00:00:00.000Z",
    }


EXPECTED_CANONICAL = (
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


class CanonicalEventTests(unittest.TestCase):
    def test_exact_m296_canonical_event_bytes_and_hash_vector(self):
        actual = canonicalize_event(fixed_event(), fixed_transaction())
        self.assertEqual(CANONICALIZATION_VERSION, "clea-event-jcs-v1")
        self.assertEqual(len(actual), 894)
        self.assertEqual(actual.decode("utf-8"), EXPECTED_CANONICAL)
        self.assertEqual(
            event_hash(actual, GENESIS_HASH),
            "529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5",
        )

    def test_sql_null_fields_are_explicit_json_null(self):
        value = build_canonical_event_object(fixed_event(), fixed_transaction())
        for field in (
            "task_id", "request_revision", "authorization_request_id",
            "execution_attempt_id", "reason_code",
        ):
            self.assertIsNone(value[field])

    def test_transaction_identity_and_recorded_time_must_match(self):
        transaction = fixed_transaction()
        transaction["transaction_id"] = "txn_other"
        with self.assertRaises(ValueError):
            canonicalize_event(fixed_event(), transaction)
        transaction = fixed_transaction()
        transaction["recorded_at_utc"] = "2026-12-10T00:00:01.000Z"
        with self.assertRaises(ValueError):
            canonicalize_event(fixed_event(), transaction)

    def test_payload_must_be_json_object(self):
        event = fixed_event()
        event["payload_json"] = []
        with self.assertRaises(TypeError):
            canonicalize_event(event, fixed_transaction())

    def test_required_envelope_fields_are_not_silently_omitted(self):
        event = fixed_event()
        del event["reason_code"]
        with self.assertRaises(ValueError):
            canonicalize_event(event, fixed_transaction())


class HashProfileTests(unittest.TestCase):
    def test_profile_key_and_canonical_value(self):
        key = profile_key(1)
        self.assertEqual(key, "audit_hash_profile_range:0000000000000000001")
        value = (
            '{"canonicalization_version":"clea-event-jcs-v1",'
            '"hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}'
        )
        profile = parse_profile_row(key, value)
        self.assertEqual(profile, HashProfile(1, "clea-event-jcs-v1", "clea-event-hash-v1"))

    def test_profile_history_must_start_at_one_and_match_latest_metadata(self):
        key = profile_key(1)
        value = (
            '{"canonicalization_version":"clea-event-jcs-v1",'
            '"hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}'
        )
        profiles = validate_profile_ranges(
            [(key, value)],
            canonicalization_metadata=PROFILE_CANONICALIZATION_VERSION,
            hash_algorithm_metadata=HASH_ALGORITHM_VERSION,
        )
        self.assertEqual(profile_for_sequence(profiles, 1), profiles[0])
        with self.assertRaises(ValueError):
            validate_profile_ranges(
                [(profile_key(2), value.replace('"start_sequence":1', '"start_sequence":2'))],
                canonicalization_metadata=PROFILE_CANONICALIZATION_VERSION,
                hash_algorithm_metadata=HASH_ALGORITHM_VERSION,
            )
        with self.assertRaises(ValueError):
            validate_profile_ranges(
                [(key, value)],
                canonicalization_metadata="unsupported",
                hash_algorithm_metadata=HASH_ALGORITHM_VERSION,
            )

    def test_profile_rejects_noncanonical_json_and_unknown_version(self):
        key = profile_key(1)
        canonical = (
            '{"canonicalization_version":"clea-event-jcs-v1",'
            '"hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}'
        )
        with self.assertRaises(ValueError):
            parse_profile_row(key, json.dumps(json.loads(canonical), indent=2))
        unknown = canonical.replace("clea-event-hash-v1", "sha512")
        with self.assertRaises(ValueError):
            parse_profile_row(key, unknown)

    def test_profile_for_sequence_selects_latest_start_not_future_profile(self):
        first = HashProfile(1, "clea-event-jcs-v1", "clea-event-hash-v1")
        second = HashProfile(25, "clea-event-jcs-v1", "clea-event-hash-v1")
        self.assertEqual(profile_for_sequence((first, second), 24), first)
        self.assertEqual(profile_for_sequence((first, second), 25), second)


if __name__ == "__main__":
    unittest.main()
