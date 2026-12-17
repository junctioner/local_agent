import json
import tempfile
from dataclasses import replace
import unittest
from pathlib import Path

from host.clea_host.contracts.catalog import build_default_event_schema_registry
from host.clea_host.infrastructure.audit.event_store import (
    AuditEventRepository,
    AuditEventStoreError,
    PendingAuditEvent,
)
from host.clea_host.infrastructure.audit_event_hash import GENESIS_HASH
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkFactory,
)


class AuditEventRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.registry = build_default_event_schema_registry()

    def tearDown(self):
        self.temp.cleanup()

    def event(self, event_id="evt_test_0001", transaction_id="txn_test_0001"):
        return PendingAuditEvent(
            event_id=event_id,
            transaction_id=transaction_id,
            transaction_purpose="host_session",
            event_type="host.session_started",
            event_schema_version=1,
            occurred_at_utc="2026-12-10T00:00:00.000Z",
            host_session_id="host_test_0001",
            actor_type="host",
            actor_id="native_host",
            source="native_host",
            outcome="accepted",
            payload_json={"host_version": "0.1.0", "installation_id": "inst_test_1"},
        )

    def test_append_commits_event_group_and_golden_hash(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            )
            written = repository.append((self.event(),))
            self.assertEqual(written[0]["previous_event_hash"], GENESIS_HASH)
            self.assertEqual(
                written[0]["event_hash"],
                "529e20056d281f5c9c50828f5de2cc745a1a021e8f97f37ab055adc71f0068a5",
            )
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            rows = AuditEventRepository(uow, self.registry).read_after(0, 10)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["sequence_no"], 1)
            self.assertEqual(rows[0]["transaction_expected_event_count"], 1)
            self.assertEqual(rows[0]["payload_json"]["host_version"], "0.1.0")

    def test_uncommitted_append_is_rolled_back_with_uow(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            ).append((self.event(),))
        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            self.assertEqual(
                uow.connection.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 0
            )
            metadata = dict(uow.connection.execute(
                "SELECT key, value FROM installation_metadata "
                "WHERE key IN ('last_event_sequence', 'last_event_hash')"
            ).fetchall())
            self.assertEqual(metadata["last_event_sequence"], "0")
            self.assertEqual(metadata["last_event_hash"], GENESIS_HASH)

    def test_append_rejects_empty_or_mixed_transaction_batches(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(uow, self.registry)
            with self.assertRaises(AuditEventStoreError):
                repository.append(())
            second = self.event("evt_test_0002", "txn_other")
            with self.assertRaises(AuditEventStoreError):
                repository.append((self.event(), second))

    def test_append_rejects_historical_or_invalid_schema_payload(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(uow, self.registry)
            invalid = self.event()
            invalid.payload_json["unexpected"] = "not-allowed"
            with self.assertRaises(AuditEventStoreError):
                repository.append((invalid,))


    def test_multi_event_transaction_has_contiguous_sequence_ordinals_and_hashes(self):
        first = self.event("evt_test_0001", "txn_batch_0001")
        second = self.event("evt_test_0002", "txn_batch_0001")
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            )
            written = repository.append((first, second))
            self.assertEqual([item["sequence_no"] for item in written], [1, 2])
            self.assertEqual([item["transaction_ordinal"] for item in written], [1, 2])
            self.assertEqual(written[1]["previous_event_hash"], written[0]["event_hash"])
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(uow, self.registry)
            rows = repository.read_after(0, 10)
            self.assertEqual(len(rows), 2)
            self.assertEqual([row["transaction_ordinal"] for row in rows], [1, 2])
            self.assertEqual(
                [row["transaction_expected_event_count"] for row in rows], [2, 2]
            )

    def test_transaction_coordinator_reads_clock_once_per_group(self):
        calls = []
        def clock():
            calls.append(True)
            return "2026-12-10T00:00:00.000Z"

        first = self.event("evt_clock_0001", "txn_clock_0001")
        second = self.event("evt_clock_0002", "txn_clock_0001")
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            written = AuditEventRepository(uow, self.registry, clock=clock).append((first, second))
            self.assertEqual(len(calls), 1)
            self.assertEqual(
                {item["recorded_at_utc"] for item in written},
                {"2026-12-10T00:00:00.000Z"},
            )
            uow.commit()

    def test_read_page_refuses_to_split_a_transaction_group(self):
        first = self.event("evt_test_0001", "txn_batch_0001")
        second = self.event("evt_test_0002", "txn_batch_0001")
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            ).append((first, second))
            uow.commit()

        with SQLiteReadOnlyUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(uow, self.registry)
            with self.assertRaises(AuditEventStoreError):
                repository.read_after(0, 1)


    def test_append_rejects_noncanonical_or_invalid_utc_timestamps(self):
        invalid = replace(self.event(), occurred_at_utc="2026-12-10T00:00:00Z")
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            )
            with self.assertRaises(AuditEventStoreError):
                repository.append((invalid,))

    def test_append_rejects_invalid_recorded_timestamp_from_clock(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            repository = AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00+00:00"
            )
            with self.assertRaises(AuditEventStoreError):
                repository.append((self.event(),))


if __name__ == "__main__":
    unittest.main()
