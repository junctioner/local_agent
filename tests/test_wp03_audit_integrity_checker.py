import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.contracts.catalog import build_default_event_schema_registry
from host.clea_host.infrastructure.audit import (
    AuditEventRepository,
    AuditIntegrityChecker,
    IntegrityStatus,
    PendingAuditEvent,
)
from host.clea_host.infrastructure.sqlite.bootstrap import SQLiteFreshInstallBootstrap
from host.clea_host.infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkFactory,
)


class AuditIntegrityCheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "clea.db"
        SQLiteFreshInstallBootstrap().initialize(self.database)
        self.registry = build_default_event_schema_registry()
        self._open_uows = []

    def tearDown(self):
        for uow in self._open_uows:
            uow.__exit__(None, None, None)
        self._open_uows.clear()
        self.temp.cleanup()

    def _event(self, event_id="evt_integrity_0001", transaction_id="txn_integrity_0001"):
        return PendingAuditEvent(
            event_id=event_id,
            transaction_id=transaction_id,
            transaction_purpose="host_session",
            event_type="host.session_started",
            event_schema_version=1,
            occurred_at_utc="2026-12-10T00:00:00.000Z",
            host_session_id="host_integrity_0001",
            actor_type="host",
            actor_id="native_host",
            source="native_host",
            outcome="accepted",
            payload_json={"host_version": "0.1.0", "installation_id": "inst_test_1"},
        )

    def _checker(self):
        uow = SQLiteReadOnlyUnitOfWorkFactory(self.database)()
        uow.__enter__()
        self._open_uows.append(uow)
        return AuditIntegrityChecker(uow, self.registry)

    def test_empty_fresh_install_ledger_passes(self):
        report = self._checker().check()
        self.assertEqual(report.status, IntegrityStatus.PASS)
        self.assertEqual(report.checked_event_count, 0)
        self.assertEqual(report.chain_head_sequence, 0)

    def test_valid_event_and_transaction_group_pass(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            AuditEventRepository(
                uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
            ).append((self._event(),))
            uow.commit()

        report = self._checker().check()
        self.assertEqual(report.status, IntegrityStatus.PASS)
        self.assertEqual(report.checked_event_count, 1)
        self.assertEqual(report.checked_transaction_count, 1)
        self.assertEqual(report.chain_head_sequence, 1)

    def test_hash_chain_corruption_fails_closed(self):
        connection = sqlite3.connect(self.database)
        try:
            triggers = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='audit_events'"
            ).fetchall()
            for (name,) in triggers:
                connection.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
            connection.commit()
            with SQLiteUnitOfWorkFactory(self.database)() as uow:
                AuditEventRepository(
                    uow, self.registry, clock=lambda: "2026-12-10T00:00:00.000Z"
                ).append((self._event(),))
                uow.commit()
            connection.execute(
                "UPDATE audit_events SET event_hash=? WHERE sequence_no=1",
                ("0" * 64,),
            )
            connection.commit()
        finally:
            connection.close()

        report = self._checker().check()
        self.assertEqual(report.status, IntegrityStatus.FAIL)

    def test_checker_requires_read_only_uow(self):
        with SQLiteUnitOfWorkFactory(self.database)() as uow:
            with self.assertRaises(TypeError):
                AuditIntegrityChecker(uow, self.registry)


if __name__ == "__main__":
    unittest.main()
