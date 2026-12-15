"""Fixed-vector and validation tests for CLEA v1 SQLite event hashing."""
from __future__ import annotations

import unittest

from host.clea_host.domain.identifiers import DatabaseId, EventId, InstallationId
from host.clea_host.domain.value_objects import UtcTimestamp
from host.clea_host.infrastructure.event_hash import (
    EVENT_HASH_DOMAIN,
    EventHashError,
    ZERO_EVENT_HASH,
    calculate_event_hash,
    canonical_event_bytes,
    create_genesis_event,
)


class EventHashTests(unittest.TestCase):
    def test_eh_01_genesis_fixed_vector_matches_exact_bytes_and_hashes(self) -> None:
        genesis = create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        )
        self.assertEqual(
            genesis.payload_json,
            '{"baseline_id":"clea-v1","database_id":"db_test_1","installation_id":"inst_test_1","schema_version":1}',
        )
        self.assertEqual(
            genesis.payload_sha256,
            "b47d257d11cf6afd65a51bce4b7a7b2d33d5217efa9d8d17c5845e96061c1a02",
        )
        self.assertEqual(
            genesis.event_hash,
            "0462d7b734c0fb37f3a2478959cffb58ad6966542f7e3d870e6a7c4f617db264",
        )
        self.assertEqual(genesis.previous_hash, ZERO_EVENT_HASH)
        self.assertEqual(len(EVENT_HASH_DOMAIN), 26)
        self.assertEqual(len(canonical_event_bytes(_event_from_genesis(genesis))), 613)

    def test_eh_02_insert_values_match_v0001_events_column_order(self) -> None:
        genesis = create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        )
        values = genesis.insert_values()
        self.assertEqual(len(values), 16)
        self.assertEqual(values[2], "SYSTEM_GENESIS")
        self.assertEqual(values[14], ZERO_EVENT_HASH)
        self.assertEqual(values[15], genesis.event_hash)

    def test_eh_03_payload_change_changes_event_hash(self) -> None:
        genesis = create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        )
        event = _event_from_genesis(genesis)
        event["payload"] = {**event["payload"], "schema_version": 2}
        from host.clea_host.infrastructure.event_hash import payload_digest
        event["payload_sha256"] = payload_digest(event["payload"])[1]
        self.assertNotEqual(calculate_event_hash(event), genesis.event_hash)

    def test_eh_04_rejects_payload_digest_mismatch(self) -> None:
        event = _event_from_genesis(create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        ))
        event["payload_sha256"] = "a" * 64
        with self.assertRaisesRegex(EventHashError, "does not match"):
            calculate_event_hash(event)

    def test_eh_05_rejects_uppercase_previous_hash(self) -> None:
        event = _event_from_genesis(create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        ))
        event["previous_hash"] = "A" * 64
        with self.assertRaisesRegex(EventHashError, "lowercase"):
            calculate_event_hash(event)

    def test_eh_06_rejects_invalid_calendar_timestamp(self) -> None:
        with self.assertRaises(ValueError):
            create_genesis_event(
                event_id=EventId("evt_genesis_0001"),
                installation_id=InstallationId("inst_test_1"),
                database_id=DatabaseId("db_test_1"),
                timestamp_utc=UtcTimestamp("2026-02-30T00:00:00.000Z"),
            )

    def test_eh_07_rejects_non_object_payload(self) -> None:
        event = _event_from_genesis(create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        ))
        event["payload"] = ["not", "an", "object"]
        with self.assertRaisesRegex(EventHashError, "JSON object"):
            calculate_event_hash(event)

    def test_eh_08_rejects_extra_event_envelope_field(self) -> None:
        event = _event_from_genesis(create_genesis_event(
            event_id=EventId("evt_genesis_0001"),
            installation_id=InstallationId("inst_test_1"),
            database_id=DatabaseId("db_test_1"),
            timestamp_utc=UtcTimestamp("2026-12-15T00:00:00.000Z"),
        ))
        event["unexpected"] = "field"
        with self.assertRaisesRegex(EventHashError, "fields"):
            calculate_event_hash(event)


def _event_from_genesis(genesis) -> dict:
    from host.clea_host.infrastructure.event_hash import payload_digest
    import json

    payload = json.loads(genesis.payload_json)
    return {
        "event_sequence": genesis.event_sequence,
        "event_id": genesis.event_id,
        "event_type": genesis.event_type,
        "event_version": genesis.event_version,
        "aggregate_type": genesis.aggregate_type,
        "aggregate_id": genesis.aggregate_id,
        "task_id": genesis.task_id,
        "attempt_id": genesis.attempt_id,
        "correlation_id": genesis.correlation_id,
        "causation_event_id": genesis.causation_event_id,
        "occurred_at_utc": genesis.occurred_at_utc,
        "recorded_at_utc": genesis.recorded_at_utc,
        "payload": payload,
        "payload_sha256": genesis.payload_sha256,
        "previous_hash": genesis.previous_hash,
    }


if __name__ == "__main__":
    unittest.main(verbosity=2)
