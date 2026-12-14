"""Behavior tests for foundational CLEA v1 SQLite triggers.

These tests execute the candidate v0001.sql against isolated in-memory databases.
They are test-only verification, not a production FreshInit or MigrationRunner.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = ROOT / "docs" / "design" / "clea-v1" / "database" / "v0001.sql"
NOW = "2026-01-02T03:04:05.006Z"
ZERO_HASH = "0" * 64
HASH_A = "a" * 64
HASH_B = "b" * 64


def execute_sql_file(connection: sqlite3.Connection, path: Path) -> None:
    """Execute complete SQL statements individually; never use executescript."""
    sql = path.read_text(encoding="utf-8")
    statement = ""
    for line in sql.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            candidate = statement.strip()
            if candidate:
                connection.execute(candidate)
            statement = ""
    if statement.strip():
        raise AssertionError("DDL ends with an incomplete SQL statement")


def event_values(
    sequence: int,
    event_type: str,
    previous_hash: str,
    event_hash: str,
) -> tuple:
    return (
        sequence,
        f"event-{sequence}",
        event_type,
        1,
        "SYSTEM",
        "system",
        None,
        None,
        "correlation-1",
        None,
        NOW,
        NOW,
        "{}",
        HASH_A,
        previous_hash,
        event_hash,
    )


class TriggerBehaviorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        execute_sql_file(self.db, DDL_PATH)

    def tearDown(self) -> None:
        self.db.close()

    def insert_genesis(self) -> None:
        self.db.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,
                aggregate_type,aggregate_id,task_id,attempt_id,
                correlation_id,causation_event_id,occurred_at_utc,
                recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            event_values(1, "SYSTEM_GENESIS", ZERO_HASH, HASH_A),
        )

    def insert_metadata(self) -> None:
        self.db.execute(
            """INSERT INTO installation_metadata (
                singleton_id,installation_id,database_id,created_at_utc,
                last_event_sequence,last_event_hash,baseline_id,metadata_version
            ) VALUES (1,'installation-1','database-1',?,1,?,'baseline-v1',1)""",
            (NOW, HASH_A),
        )

    def insert_ledger_v1(self) -> None:
        self.db.execute(
            """INSERT INTO schema_migrations (
                version,name,checksum_sha256,applied_at_utc,execution_ms,source_schema
            ) VALUES (1,'v0001',?,?,1,?)""",
            (HASH_A, NOW, ZERO_HASH),
        )

    def insert_event_2(self) -> None:
        self.db.execute(
            """INSERT INTO events (
                event_sequence,event_id,event_type,event_version,
                aggregate_type,aggregate_id,task_id,attempt_id,
                correlation_id,causation_event_id,occurred_at_utc,
                recorded_at_utc,payload_json,payload_sha256,
                previous_hash,event_hash
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            event_values(2, "SYSTEM_HEARTBEAT", HASH_A, HASH_B),
        )

    def test_ledger_accepts_first_version(self) -> None:
        self.insert_ledger_v1()
        self.assertEqual(self.db.execute(
            "SELECT version FROM schema_migrations"
        ).fetchone()[0], 1)

    def test_ledger_rejects_version_gap(self) -> None:
        with self.assertRaisesRegex(sqlite3.IntegrityError, "contiguous"):
            self.db.execute(
                """INSERT INTO schema_migrations VALUES
                (2,'v0002',?,?,1,?)""",
                (HASH_A, NOW, ZERO_HASH),
            )

    def test_ledger_rejects_update(self) -> None:
        self.insert_ledger_v1()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("UPDATE schema_migrations SET execution_ms=2 WHERE version=1")

    def test_ledger_rejects_delete(self) -> None:
        self.insert_ledger_v1()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "append-only"):
            self.db.execute("DELETE FROM schema_migrations WHERE version=1")

    def test_first_event_must_be_genesis(self) -> None:
        values = list(event_values(1, "TASK_CREATED", ZERO_HASH, HASH_A))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "SYSTEM_GENESIS"):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )

    def test_genesis_requires_zero_previous_hash(self) -> None:
        with self.assertRaisesRegex(sqlite3.IntegrityError, "SYSTEM_GENESIS"):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                event_values(1, "SYSTEM_GENESIS", HASH_B, HASH_A),
            )

    def test_event_sequence_must_be_contiguous(self) -> None:
        self.insert_genesis()
        values = list(event_values(3, "SYSTEM_HEARTBEAT", HASH_A, HASH_B))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "contiguous"):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )

    def test_event_previous_hash_must_match_chain_tip(self) -> None:
        self.insert_genesis()
        values = list(event_values(2, "SYSTEM_HEARTBEAT", HASH_B, HASH_B))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "previous hash"):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )

    def test_second_genesis_is_rejected(self) -> None:
        self.insert_genesis()
        values = list(event_values(2, "SYSTEM_GENESIS", HASH_A, HASH_B))
        # Multiple BEFORE INSERT guards can reject this row; SQLite does not
        # promise trigger execution order, so assert rejection, not message.
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                values,
            )

    def test_event_update_is_rejected(self) -> None:
        self.insert_genesis()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            self.db.execute("UPDATE events SET payload_json='{}' WHERE event_sequence=1")

    def test_event_delete_is_rejected(self) -> None:
        self.insert_genesis()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable"):
            self.db.execute("DELETE FROM events WHERE event_sequence=1")

    def test_metadata_requires_exact_genesis_checkpoint(self) -> None:
        with self.assertRaisesRegex(sqlite3.IntegrityError, "unique genesis"):
            self.insert_metadata()

    def test_metadata_accepts_matching_genesis(self) -> None:
        self.insert_genesis()
        self.insert_metadata()
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence,last_event_hash FROM installation_metadata"
            ).fetchone(),
            (1, HASH_A),
        )

    def test_metadata_identity_is_immutable(self) -> None:
        self.insert_genesis()
        self.insert_metadata()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "identity is immutable"):
            self.db.execute(
                "UPDATE installation_metadata SET installation_id='other' WHERE singleton_id=1"
            )

    def test_metadata_cannot_be_deleted(self) -> None:
        self.insert_genesis()
        self.insert_metadata()
        with self.assertRaisesRegex(sqlite3.IntegrityError, "cannot be deleted"):
            self.db.execute("DELETE FROM installation_metadata WHERE singleton_id=1")

    def test_event_insert_advances_metadata_checkpoint_atomically(self) -> None:
        self.insert_genesis()
        self.insert_metadata()
        self.insert_event_2()
        self.assertEqual(
            self.db.execute(
                "SELECT last_event_sequence,last_event_hash FROM installation_metadata"
            ).fetchone(),
            (2, HASH_B),
        )

    def test_event_insert_requires_metadata_checkpoint_at_chain_tip(self) -> None:
        self.insert_genesis()
        self.insert_metadata()
        # Simulate out-of-band corruption by disabling only the checkpoint
        # update guard in this isolated test database. The event precondition
        # must still fail closed when it detects a stale hash.
        self.db.execute("DROP TRIGGER trg_installation_checkpoint_valid")
        self.db.execute(
            "UPDATE installation_metadata SET last_event_hash=? WHERE singleton_id=1",
            (HASH_B,),
        )
        with self.assertRaisesRegex(sqlite3.IntegrityError, "current chain tip"):
            self.db.execute(
                """INSERT INTO events (
                    event_sequence,event_id,event_type,event_version,
                    aggregate_type,aggregate_id,task_id,attempt_id,
                    correlation_id,causation_event_id,occurred_at_utc,
                    recorded_at_utc,payload_json,payload_sha256,
                    previous_hash,event_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                event_values(2, "SYSTEM_HEARTBEAT", HASH_A, HASH_B),
            )


if __name__ == "__main__":
    unittest.main()
