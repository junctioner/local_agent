from __future__ import annotations

import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_ordinal1_runner import (
    _require_exact_sqlite_runtime,
)


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "requires the dedicated SQLite 3.37.0 acceptance runtime",
)
class SQLite337RuntimeTests(unittest.TestCase):
    def test_python_binding_and_sql_runtime_are_exactly_3370(self):
        self.assertEqual(sqlite3.sqlite_version_info, (3, 37, 0))
        runtime = _require_exact_sqlite_runtime()
        self.assertEqual(runtime["sqlite_version"], "3.37.0")
        self.assertTrue(runtime["sqlite_source_id"])
        self.assertIsInstance(runtime["compile_options"], list)

    def test_query_only_can_be_enabled_before_commit(self):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("CREATE TABLE sample(value INTEGER)")
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("INSERT INTO sample(value) VALUES (7)")
            connection.execute("PRAGMA query_only=ON")
            self.assertEqual(
                connection.execute("SELECT value FROM sample").fetchall(),
                [(7,)],
            )
            connection.commit()
            self.assertEqual(
                connection.execute("SELECT value FROM sample").fetchall(),
                [(7,)],
            )
        finally:
            connection.close()



    def test_ordinal3_sql_artifact_executes_individually_on_sqlite_337(self):
        artifact = (
            Path(__file__).resolve().parents[1]
            / "migrations" / "c1" / "0003_process_creation_observation_v1.sql"
        )
        raw = artifact.read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        source = raw.decode("utf-8", errors="strict")
        statements = re.findall(
            r"(?ms)^-- CLEA-STATEMENT ([0-9]{3}) BEGIN: [^\n]+\n(.*?)"
            r"^-- CLEA-STATEMENT \1 END$",
            source,
        )
        self.assertEqual(
            [number for number, _ in statements],
            [f"{number:03d}" for number in range(1, 10)],
        )

        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            connection.execute("CREATE TABLE tasks(task_id TEXT PRIMARY KEY) STRICT")
            connection.execute(
                "CREATE TABLE execution_attempts(execution_attempt_id TEXT PRIMARY KEY) STRICT"
            )
            connection.execute("CREATE TABLE audit_transactions(transaction_id TEXT PRIMARY KEY) STRICT")
            connection.execute("""
                CREATE TABLE c1_migration_ledger (
                    lineage_id TEXT NOT NULL,
                    ordinal INTEGER NOT NULL,
                    artifact_id TEXT NOT NULL,
                    artifact_sha256 TEXT NOT NULL,
                    predecessor_ordinal INTEGER,
                    predecessor_artifact_id TEXT,
                    predecessor_artifact_sha256 TEXT,
                    pre_fingerprint_sha256 TEXT NOT NULL,
                    post_fingerprint_sha256 TEXT NOT NULL,
                    applied_at_utc TEXT NOT NULL,
                    manifest_digest_sha256 TEXT NOT NULL,
                    PRIMARY KEY(lineage_id, ordinal)
                ) STRICT
            """)
            connection.execute(
                "INSERT INTO audit_transactions(transaction_id) VALUES ('existing')"
            )
            connection.execute("BEGIN IMMEDIATE")
            for number, statement in statements:
                sql = statement.strip()
                if number == "008":
                    connection.execute(sql, (
                        "lineage", 3, "c1_0003_process_creation_observation_v1",
                        "a" * 64, 2, "c1_0002_core_schema_baseline_v1",
                        "b" * 64, "c" * 64, "d" * 64,
                        "2026-12-16T00:00:00Z", "e" * 64,
                    ))
                else:
                    connection.execute(sql)
            connection.commit()

            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 3)
            self.assertEqual(
                connection.execute(
                    "SELECT process_creation_observation_sequence "
                    "FROM audit_transactions WHERE transaction_id='existing'"
                ).fetchone(),
                (None,),
            )
            strict_tables = {
                row[1]: row[5]
                for row in connection.execute("PRAGMA table_list").fetchall()
                if row[0] == "main"
            }
            self.assertEqual(strict_tables["process_creation_observations"], 1)
            self.assertEqual(strict_tables["process_creation_observation_state"], 1)
            observation_columns = [
                row[1] for row in connection.execute(
                    "PRAGMA table_xinfo(process_creation_observations)"
                ).fetchall()
            ]
            self.assertEqual(observation_columns, [
                "observation_id", "observation_sequence", "task_id",
                "execution_attempt_id", "host_installation_id", "host_session_id",
                "api_family", "adapter_id", "adapter_version", "call_started_at_utc",
                "call_returned_at_utc", "api_returned_success", "native_error_domain",
                "native_error_code", "process_id", "thread_id", "outcome",
                "record_format_version", "canonical_observation_json", "digest_sha256",
                "recorded_at_utc",
            ])
            observation_fks = connection.execute(
                "PRAGMA foreign_key_list(process_creation_observations)"
            ).fetchall()
            self.assertEqual(len(observation_fks), 2)
            self.assertTrue(all(row[6] == "RESTRICT" for row in observation_fks))
            audit_fks = connection.execute(
                "PRAGMA foreign_key_list(audit_transactions)"
            ).fetchall()
            self.assertTrue(any(
                row[2] == "process_creation_observations"
                and row[3] == "process_creation_observation_sequence"
                and row[4] == "observation_sequence"
                and row[6] == "RESTRICT"
                for row in audit_fks
            ))
            explicit_indexes = {
                row[1] for row in connection.execute(
                    "PRAGMA index_list(process_creation_observations)"
                ).fetchall()
            }
            self.assertIn(
                "idx_process_creation_observations_task_attempt",
                explicit_indexes,
            )
            trigger_names = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type='trigger'"
                ).fetchall()
            }
            self.assertEqual(trigger_names, {
                "process_creation_observations_no_update",
                "process_creation_observations_no_delete",
            })
            self.assertEqual(
                connection.execute(
                    "SELECT singleton, last_sequence FROM process_creation_observation_state"
                ).fetchall(),
                [(1, 0)],
            )
            self.assertEqual(
                connection.execute(
                    "SELECT ordinal, artifact_id FROM c1_migration_ledger"
                ).fetchall(),
                [(3, "c1_0003_process_creation_observation_v1")],
            )

            connection.execute("INSERT INTO tasks(task_id) VALUES ('task-1')")
            connection.execute(
                "INSERT INTO execution_attempts(execution_attempt_id) VALUES ('attempt-1')"
            )
            connection.execute(
                "UPDATE process_creation_observation_state SET last_sequence=1 WHERE singleton=1"
            )
            observation = (
                "obs-1", 1, "task-1", "attempt-1", "install-1", "session-1",
                "WIN32_CREATE_PROCESS_W", "adapter-1", "1.0",
                "2026-12-16T00:00:00Z", "2026-12-16T00:00:01Z", 1,
                None, None, 123, 456, "CREATED",
                "clea-process-creation-observation/1", "{}", "f" * 64,
                "2026-12-16T00:00:01Z",
            )
            connection.execute("""
                INSERT INTO process_creation_observations (
                    observation_id, observation_sequence, task_id, execution_attempt_id,
                    host_installation_id, host_session_id, api_family, adapter_id,
                    adapter_version, call_started_at_utc, call_returned_at_utc,
                    api_returned_success, native_error_domain, native_error_code,
                    process_id, thread_id, outcome, record_format_version,
                    canonical_observation_json, digest_sha256, recorded_at_utc
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, observation)
            connection.execute(
                "INSERT INTO audit_transactions(transaction_id, process_creation_observation_sequence) "
                "VALUES ('bound', 1)"
            )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO audit_transactions(transaction_id, process_creation_observation_sequence) "
                    "VALUES ('bad-reference', 99)"
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "UPDATE process_creation_observations SET outcome='INDETERMINATE' "
                    "WHERE observation_id='obs-1'"
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "DELETE FROM process_creation_observations WHERE observation_id='obs-1'"
                )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            connection.close()

    def test_nullable_fk_column_can_be_added_to_strict_ledger_table(self):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("""
                CREATE TABLE process_creation_observations (
                    observation_sequence INTEGER NOT NULL UNIQUE CHECK (observation_sequence > 0)
                ) STRICT
            """)
            connection.execute("""
                CREATE TABLE audit_transactions (
                    transaction_id TEXT PRIMARY KEY
                ) STRICT
            """)
            connection.execute(
                "INSERT INTO audit_transactions(transaction_id) VALUES ('existing')"
            )
            connection.execute("""
                ALTER TABLE audit_transactions
                ADD COLUMN process_creation_observation_sequence INTEGER
                REFERENCES process_creation_observations(observation_sequence)
            """)
            self.assertEqual(
                connection.execute(
                    "SELECT process_creation_observation_sequence "
                    "FROM audit_transactions WHERE transaction_id='existing'"
                ).fetchone(),
                (None,),
            )
            self.assertEqual(
                connection.execute("PRAGMA table_list('audit_transactions')").fetchone()[5],
                1,
            )
            connection.commit()
            connection.execute(
                "INSERT INTO audit_transactions(transaction_id, process_creation_observation_sequence) "
                "VALUES ('bound', NULL)"
            )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "INSERT INTO audit_transactions(transaction_id, process_creation_observation_sequence) "
                    "VALUES ('invalid', 99)"
                )
            connection.execute(
                "INSERT INTO process_creation_observations(observation_sequence) VALUES (7)"
            )
            connection.execute(
                "INSERT INTO audit_transactions(transaction_id, process_creation_observation_sequence) "
                "VALUES ('valid', 7)"
            )
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            connection.close()

    def test_read_only_uri_and_query_only_are_compatible(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "readonly.sqlite"
            writer = sqlite3.connect(path)
            try:
                writer.execute("CREATE TABLE sample(value INTEGER)")
                writer.execute("INSERT INTO sample(value) VALUES (11)")
                writer.commit()
            finally:
                writer.close()

            reader = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
            try:
                reader.execute("PRAGMA query_only=ON")
                self.assertEqual(
                    reader.execute("SELECT value FROM sample").fetchall(),
                    [(11,)],
                )
                with self.assertRaises(sqlite3.OperationalError):
                    reader.execute("INSERT INTO sample(value) VALUES (12)")
            finally:
                reader.close()


if __name__ == "__main__":
    unittest.main()
