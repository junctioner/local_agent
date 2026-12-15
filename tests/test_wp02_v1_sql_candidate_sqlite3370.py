"""SQLite 3.37.0 smoke tests for the WP02 v1 SQL candidate.

This is deliberately isolated from B-01 production schema/runner code.
The candidate is not a released migration and has no migration-ledger side effects.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import unittest
from pathlib import Path


INIT_PARAMS = {
    "installation_id": "inst_test_0001",
    "database_created_at_utc": "2026-12-15T00:00:00.000Z",
    "applied_at_utc": "2026-12-15T00:00:00.000Z",
}


def execute_sql_file(db: sqlite3.Connection, path: Path, parameters: dict[str, str]) -> None:
    pending = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            meaningful = [
                item for item in pending.splitlines()
                if item.strip() and not item.lstrip().startswith("--")
            ]
            if meaningful:
                db.execute(pending, parameters)
            pending = ""
    if pending.strip() and any(
        item.strip() and not item.lstrip().startswith("--")
        for item in pending.splitlines()
    ):
        raise AssertionError("incomplete v1 candidate SQL")


SQL_PATH = (
    Path(__file__).resolve().parents[1]
    / "docs"
    / "design"
    / "clea-v1"
    / "sql-candidate"
    / "v0001_baseline_core_schema.sql"
)


class Wp02V1SqlCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sql = SQL_PATH.read_text(encoding="utf-8")

    def setUp(self) -> None:
        self.connection = sqlite3.connect(":memory:")
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.connection, SQL_PATH, INIT_PARAMS)
        self.connection.commit()

    def tearDown(self) -> None:
        self.connection.close()

    def test_candidate_has_exact_v1_table_inventory(self) -> None:
        names = {
            row[0]
            for row in self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        self.assertEqual(
            names,
            {
                "schema_migrations",
                "installation_metadata",
                "tasks",
                "task_revisions",
                "task_conflicts",
                "results",
                "evidence",
            },
        )

    def test_tasks_and_revisions_deferred_circular_fk_commit(self) -> None:
        self.connection.execute("BEGIN")
        self.connection.execute(
            "INSERT INTO tasks(task_id,current_revision,created_at_utc,updated_at_utc) "
            "VALUES('task-1',1,'2026-12-15T00:00:00.000Z','2026-12-15T00:00:00.000Z')"
        )
        self.connection.execute(
            "INSERT INTO task_revisions(task_id,request_revision,task_digest,"
            "canonical_payload_json,schema_version,source_type,created_at_utc) "
            "VALUES('task-1',1,?, '{}','v1','extension_request','2026-12-15T00:00:00.000Z')",
            ("a" * 64,),
        )
        self.connection.commit()
        self.assertEqual(
            self.connection.execute(
                "SELECT current_revision FROM tasks WHERE task_id='task-1'"
            ).fetchone()[0],
            1,
        )

    def test_genesis_and_hash_profile_metadata_match_wp03_constants(self) -> None:
        metadata = dict(
            self.connection.execute("SELECT key, value FROM installation_metadata")
        )
        genesis_hash = hashlib.sha256(b"CLEA-AUDIT-GENESIS-V1").hexdigest()
        self.assertEqual(
            genesis_hash,
            "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
        )
        self.assertEqual(metadata["genesis_version"], "clea-audit-genesis-v1")
        self.assertEqual(metadata["last_event_sequence"], "0")
        self.assertEqual(metadata["last_event_hash"], genesis_hash)
        self.assertEqual(metadata["canonicalization_version"], "clea-event-jcs-v1")
        self.assertEqual(metadata["hash_algorithm_version"], "clea-event-hash-v1")
        profile = json.loads(metadata["audit_hash_profile_range:0000000000000000001"])
        self.assertEqual(
            profile,
            {
                "canonicalization_version": "clea-event-jcs-v1",
                "hash_algorithm_version": "clea-event-hash-v1",
                "start_sequence": 1,
            },
        )
        self.assertEqual(metadata["installation_id"], INIT_PARAMS["installation_id"])
        self.assertEqual(metadata["database_created_at_utc"], INIT_PARAMS["database_created_at_utc"])
        self.assertEqual(metadata["schema_format_version"], "1")

    def test_genesis_and_hash_profile_metadata_are_immutable(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "UPDATE installation_metadata SET value='changed' WHERE key='genesis_version'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "DELETE FROM installation_metadata "
                "WHERE key='audit_hash_profile_range:0000000000000000001'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "UPDATE installation_metadata SET key='other' "
                "WHERE key='audit_hash_profile_range:0000000000000000001'"
            )

    def test_task_revision_rejects_unknown_source_type(self) -> None:
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-2',1,'t0','t0')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO task_revisions VALUES('task-2',1,?,'{}','v1','invented','t0')",
                ("b" * 64,),
            )

    def test_task_conflict_digest_length_is_enforced(self) -> None:
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-3',1,'t0','t0')"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO task_conflicts VALUES('conflict-1','task-3',NULL,NULL,'short',?,'t0','reason')",
                ("c" * 64,),
            )

    def test_results_source_and_mock_constraints(self) -> None:
        # Simulate the v4 parent table; v1-v3 do not permit canonical result writes.
        self.connection.execute(
            "CREATE TABLE execution_attempts("
            "execution_attempt_id TEXT NOT NULL, task_id TEXT NOT NULL, "
            "PRIMARY KEY(execution_attempt_id), UNIQUE(execution_attempt_id, task_id)) STRICT"
        )
        self.connection.execute(
            "INSERT INTO tasks VALUES('task-4',1,'t0','t0')"
        )
        self.connection.execute(
            "INSERT INTO results VALUES('result-1','task-4',NULL,'mock','test','{}',?,0,1,'t0')",
            ("d" * 64,),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO results VALUES('result-2','task-4',NULL,'mock','test','{}',?,0,0,'t0')",
                ("e" * 64,),
            )

    def test_forward_fk_declarations_are_present(self) -> None:
        results_fks = list(self.connection.execute("PRAGMA foreign_key_list(results)"))
        evidence_fks = list(self.connection.execute("PRAGMA foreign_key_list(evidence)"))
        self.assertIn("execution_attempts", {row[2] for row in results_fks})
        self.assertIn("execution_attempts", {row[2] for row in evidence_fks})

    def test_results_recording_index_exists(self) -> None:
        self.assertIsNotNone(
            self.connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='index' "
                "AND name='idx_results_task_recorded'"
            ).fetchone()
        )


if __name__ == "__main__":
    unittest.main()
