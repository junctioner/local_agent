"""Atomic production Fresh Init tests against isolated temporary databases."""
from __future__ import annotations

import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pathlib import Path

from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator
from host.clea_host.infrastructure.migration_manifest import MigrationManifest
from host.clea_host.infrastructure.sqlite_connection_factory import SQLiteConnectionFactory
from host.clea_host.infrastructure.sqlite_fresh_init_runner import (
    FreshInitCommitNotCommitted,
    FreshInitCommitOutcomeUnknown,
    FreshInitError,
    FreshInitRefusedError,
    SQLiteFreshInitRunner,
)
from host.clea_host.domain.identifiers import HostSessionId


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "host" / "clea_host" / "infrastructure" / "migrations" / "manifest-v1.json"



class CommitFaultConnection(sqlite3.Connection):
    mode = "after"
    database_path: Path

    def execute(self, sql, parameters=()):
        if sql == "COMMIT":
            if self.mode == "before":
                raise sqlite3.OperationalError("simulated lost COMMIT before persistence")
            super().execute(sql, parameters)
            if self.mode == "inconsistent":
                tamper = sqlite3.connect(self.database_path, isolation_level=None)
                tamper.execute("PRAGMA user_version=9")
                tamper.close()
            raise sqlite3.OperationalError("simulated lost COMMIT acknowledgement")
        return super().execute(sql, parameters)


class CommitFaultFactory(SQLiteConnectionFactory):
    def __init__(self, *, mode: str, database_path: Path):
        super().__init__()
        self.mode = mode
        self.database_path = database_path

    def open_rw(self, path, *, enable_wal: bool = False):
        self._assert_supported_runtime()
        connection = sqlite3.connect(
            str(path),
            timeout=self._busy_timeout_ms / 1000,
            isolation_level=None,
            factory=CommitFaultConnection,
        )
        connection.mode = self.mode
        connection.database_path = self.database_path
        return self._configure_and_verify(connection, enable_wal=enable_wal)


class FailingFreshInitRunner(SQLiteFreshInitRunner):
    def __init__(self, *, fail_stage: str, **kwargs):
        super().__init__(**kwargs)
        self.fail_stage = fail_stage

    def _fail(self, stage: str) -> None:
        if self.fail_stage == stage:
            raise RuntimeError(f"injected failure at {stage}")

    def _after_ddl(self, connection) -> None:
        self._fail("ddl")

    def _after_genesis(self, connection, genesis) -> None:
        self._fail("genesis")

    def _after_metadata(self, connection, genesis) -> None:
        self._fail("metadata")

    def _after_ledger(self, connection) -> None:
        self._fail("ledger")

    def _after_user_version(self, connection) -> None:
        self._fail("user_version")

    def _before_commit(self, connection) -> None:
        self._fail("precommit")


class BarrierFreshInitRunner(SQLiteFreshInitRunner):
    """Synchronize two callers after opening, before their first empty-state check."""

    def __init__(self, *, preflight_barrier: Barrier, **kwargs):
        super().__init__(**kwargs)
        self._preflight_barrier = preflight_barrier
        self._preflight_checks = 0

    def _assert_fresh_empty(self, connection) -> None:
        self._preflight_checks += 1
        if self._preflight_checks == 1:
            self._preflight_barrier.wait(timeout=10)
        super()._assert_fresh_empty(connection)


class FreshInitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory(prefix="clea-fresh-init-")
        self.db_path = Path(self.temp_dir.name) / "clea.sqlite3"
        self.factory = SQLiteConnectionFactory()
        self.manifest = MigrationManifest.load(MANIFEST_PATH, repository_root=ROOT)
        self.generator = SecureIdGenerator()
        self.clock = SystemClock(HostSessionId("fresh-init-test-session"))

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _runner(self, cls=SQLiteFreshInitRunner, **kwargs):
        return cls(
            connection_factory=self.factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
            **kwargs,
        )

    def _assert_empty_after_failure(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        try:
            objects = connection.execute(
                "SELECT type,name FROM sqlite_schema "
                "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"
            ).fetchall()
            self.assertEqual(objects, [])
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        finally:
            connection.close()

    def test_fi_01_fresh_init_commits_complete_v1_state(self) -> None:
        result = self._runner().initialize(self.db_path)
        self.assertEqual(result.migration_version, 1)
        self.assertEqual(
            result.schema_fingerprint,
            "11df4824759ad4cd8e0ee8078b86dc04ca52fbdb8fc15841c62940bc7c02028b",
        )

        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM installation_metadata").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT event_type FROM events").fetchone()[0], "SYSTEM_GENESIS")
            self.assertEqual(
                connection.execute("SELECT last_event_sequence FROM installation_metadata").fetchone()[0],
                1,
            )
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            connection.close()

    def test_fi_02_non_empty_unknown_database_is_rejected_without_schema_change(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("CREATE TABLE unknown_table(id INTEGER PRIMARY KEY)")
        before = connection.execute(
            "SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
        ).fetchall()
        connection.close()

        with self.assertRaises(FreshInitRefusedError):
            self._runner().initialize(self.db_path)

        check = sqlite3.connect(self.db_path)
        try:
            after = check.execute(
                "SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"
            ).fetchall()
            self.assertEqual(after, before)
            self.assertEqual(check.execute("PRAGMA user_version").fetchone()[0], 0)
        finally:
            check.close()

    def test_fi_03_empty_schema_with_nonzero_user_version_is_rejected(self) -> None:
        connection = sqlite3.connect(self.db_path, isolation_level=None)
        connection.execute("PRAGMA user_version=7")
        connection.close()
        with self.assertRaises(FreshInitRefusedError):
            self._runner().initialize(self.db_path)
        check = sqlite3.connect(self.db_path)
        try:
            self.assertEqual(check.execute("PRAGMA user_version").fetchone()[0], 7)
            self.assertEqual(
                check.execute(
                    "SELECT count(*) FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"
                ).fetchone()[0],
                0,
            )
        finally:
            check.close()

    def test_fi_04_already_initialized_database_is_not_initialized_twice(self) -> None:
        self._runner().initialize(self.db_path)
        with self.assertRaises(FreshInitRefusedError):
            self._runner().initialize(self.db_path)
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        finally:
            connection.close()

    def test_fi_14_concurrent_fresh_init_allows_exactly_one_initializer(self) -> None:
        barrier = Barrier(2)

        def initialize_once():
            runner = self._runner(
                BarrierFreshInitRunner,
                preflight_barrier=barrier,
            )
            try:
                return ("success", runner.initialize(self.db_path))
            except FreshInitRefusedError as exc:
                return ("refused", exc)

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(lambda _: initialize_once(), range(2)))

        self.assertEqual([kind for kind, _ in outcomes].count("success"), 1)
        self.assertEqual([kind for kind, _ in outcomes].count("refused"), 1)

        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
            self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            connection.close()

    def test_fi_05_rollback_after_ddl_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="ddl").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_06_rollback_after_genesis_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="genesis").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_07_rollback_after_metadata_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="metadata").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_08_rollback_after_ledger_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="ledger").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_09_rollback_after_user_version_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="user_version").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_10_rollback_after_precommit_failure(self) -> None:
        with self.assertRaises(FreshInitError):
            self._runner(FailingFreshInitRunner, fail_stage="precommit").initialize(self.db_path)
        self._assert_empty_after_failure()

    def test_fi_11_commit_error_after_durable_commit_is_classified_as_success(self) -> None:
        factory = CommitFaultFactory(mode="after", database_path=self.db_path)
        runner = SQLiteFreshInitRunner(
            connection_factory=factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        )
        result = runner.initialize(self.db_path)
        self.assertEqual(result.migration_version, 1)
        connection = self.factory.open_ro(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("SELECT count(*) FROM events").fetchone()[0], 1)
        finally:
            connection.close()

    def test_fi_12_commit_error_before_durable_commit_is_classified_not_committed(self) -> None:
        factory = CommitFaultFactory(mode="before", database_path=self.db_path)
        runner = SQLiteFreshInitRunner(
            connection_factory=factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        )
        with self.assertRaises(FreshInitCommitNotCommitted):
            runner.initialize(self.db_path)
        self._assert_empty_after_failure()
        retry = self._runner().initialize(self.db_path)
        self.assertEqual(retry.migration_version, 1)

    def test_fi_13_commit_error_with_inconsistent_persisted_state_is_unknown(self) -> None:
        factory = CommitFaultFactory(mode="inconsistent", database_path=self.db_path)
        runner = SQLiteFreshInitRunner(
            connection_factory=factory,
            manifest=self.manifest,
            id_generator=self.generator,
            clock=self.clock,
        )
        with self.assertRaises(FreshInitCommitOutcomeUnknown):
            runner.initialize(self.db_path)
        connection = sqlite3.connect(self.db_path)
        try:
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 9)
            self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 1)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
