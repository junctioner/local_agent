"""Schema-only full v1-v6 candidate migration harness on SQLite 3.37.0.

This is a test harness, not the production MigrationRunner. It executes the
actual candidate SQL files statement-by-statement inside per-version
BEGIN IMMEDIATE transactions, records checksums/ledger/user_version, and
injects a failure into every version to verify transactional DDL rollback.
The fresh-source path does not create Genesis/event rows; that WP03 contract
remains a separate production release gate.
"""
from __future__ import annotations

import hashlib
import sqlite3
import unittest
from pathlib import Path

from host.clea_host.infrastructure.schema_fingerprint import fingerprint_connection

ROOT = Path(__file__).resolve().parents[1] / "docs" / "design" / "clea-v1" / "sql-candidate"
LEGACY_V1_BUNDLE = ROOT / "v0001_legacy_taskstore_baseline_bundle.sql"
LEGACY_V2 = ROOT / "v0002_legacy_taskstore_import.sql"
MIGRATIONS = (
    (1, "baseline_core_schema", ROOT / "v0001_baseline_core_schema.sql"),
    (2, "fresh_source_noop", ROOT / "v0002_fresh_source_noop.sql"),
    (3, "authorization_and_confirmation_schema", ROOT / "v0003_authorization_and_confirmation_schema.sql"),
    (4, "attempt_idempotency_and_audit_schema", ROOT / "v0004_attempt_idempotency_and_audit_schema.sql"),
    (5, "state_projection_and_recovery_schema", ROOT / "v0005_state_projection_and_recovery_schema.sql"),
    (6, "results_final_guards", ROOT / "v0006_results_final_guards.sql"),
)
TS = "2026-12-15T00:00:00.000Z"
INIT_PARAMS = {
    "installation_id": "inst_test_full_migration_0001",
    "database_created_at_utc": TS,
    "applied_at_utc": TS,
}
EXPECTED_TABLES = {
    "schema_migrations", "installation_metadata", "tasks", "task_revisions",
    "task_conflicts", "results", "evidence", "authorization_requests",
    "risk_notice_snapshots", "confirmation_views", "capability_tokens",
    "execution_attempts", "idempotency_keys", "audit_transactions",
    "audit_events", "task_state_projection", "authorization_state_projection",
    "attempt_state_projection", "result_state_projection",
    "evidence_state_projection", "recovery_sessions", "recovery_observations",
}
EXPECTED_RESULT_TRIGGERS = {
    "results_attempt_binding_insert_guard",
    "results_attempt_binding_update_guard",
    "results_no_delete",
}


def sql_statements(path: Path) -> list[str]:
    pending = ""
    statements: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            meaningful = [
                item for item in pending.splitlines()
                if item.strip() and not item.lstrip().startswith("--")
            ]
            if meaningful:
                statements.append(pending)
            pending = ""
    if pending.strip() and any(
        item.strip() and not item.lstrip().startswith("--")
        for item in pending.splitlines()
    ):
        raise AssertionError(f"incomplete SQL statement at end of {path}")
    return statements


def apply_migration(
    db: sqlite3.Connection,
    version: int,
    name: str,
    path: Path,
    *,
    fail_after_statement: int | None = None,
    parameters: dict[str, str] | None = None,
) -> tuple[str, str]:
    source_fingerprint = fingerprint_connection(db)
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    statements = sql_statements(path)
    db.execute("BEGIN IMMEDIATE")
    try:
        for index, statement in enumerate(statements, start=1):
            db.execute(statement, parameters or {})
            if fail_after_statement == index:
                raise RuntimeError(f"injected failure after SQL statement {index}")
        db.execute(
            "UPDATE installation_metadata SET value=? WHERE key='schema_format_version'",
            (str(version),),
        )
        db.execute(
            "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
            (version, name, checksum, TS, 0, source_fingerprint),
        )
        db.execute(f"PRAGMA user_version={version}")
        if version >= 4:
            fk = db.execute("PRAGMA foreign_key_check").fetchall()
            if fk:
                raise AssertionError(f"foreign_key_check failed at v{version}: {fk}")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise AssertionError(f"integrity_check failed at v{version}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return source_fingerprint, fingerprint_connection(db)


class WP02FullCandidateMigrationTests(unittest.TestCase):
    def _new_db(self) -> sqlite3.Connection:
        db = sqlite3.connect(":memory:")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def test_fresh_source_applies_actual_v1_through_v6_candidate_sql(self) -> None:
        db = self._new_db()
        try:
            fingerprints = []
            for version, name, path in MIGRATIONS:
                params = INIT_PARAMS if version == 1 else None
                source, target = apply_migration(db, version, name, path, parameters=params)
                fingerprints.append((version, source, target))
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], version)
                self.assertEqual(
                    db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0],
                    version,
                )
            tables = {
                row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            self.assertEqual(tables, EXPECTED_TABLES)
            result_triggers = {
                row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='results'"
                )
            }
            self.assertEqual(result_triggers, EXPECTED_RESULT_TRIGGERS)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0],
                29,
            )
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA quick_check").fetchone()[0], "ok")
            metadata = dict(db.execute("SELECT key, value FROM installation_metadata"))
            genesis_hash = hashlib.sha256(b"CLEA-AUDIT-GENESIS-V1").hexdigest()
            self.assertEqual(metadata["genesis_version"], "clea-audit-genesis-v1")
            self.assertEqual(metadata["last_event_sequence"], "0")
            self.assertEqual(metadata["last_event_hash"], genesis_hash)
            self.assertEqual(metadata["canonicalization_version"], "clea-event-jcs-v1")
            self.assertEqual(metadata["hash_algorithm_version"], "clea-event-hash-v1")
            self.assertEqual(metadata["schema_format_version"], "6")
            self.assertEqual(
                metadata["audit_hash_profile_range:0000000000000000001"],
                '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
            )
            for version, name, path in MIGRATIONS:
                row = db.execute(
                    "SELECT checksum_sha256 FROM schema_migrations WHERE version=?",
                    (version,),
                ).fetchone()
                self.assertEqual(row[0], hashlib.sha256(path.read_bytes()).hexdigest())
            print("WP02 fresh v1-v6 schema fingerprint:", fingerprint_connection(db))
            print("WP02 per-version source/target fingerprints:", fingerprints)
        finally:
            db.close()

    def test_fresh_init_commits_all_six_versions_and_genesis_in_one_uow(self) -> None:
        db = self._new_db()
        try:
            db.execute("BEGIN IMMEDIATE")
            for version, name, path in MIGRATIONS:
                source_fingerprint = fingerprint_connection(db)
                checksum = hashlib.sha256(path.read_bytes()).hexdigest()
                params = INIT_PARAMS if version == 1 else {}
                for statement in sql_statements(path):
                    db.execute(statement, params)
                db.execute(
                    "UPDATE installation_metadata SET value=? WHERE key='schema_format_version'",
                    (str(version),),
                )
                db.execute(
                    "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                    (version, name, checksum, TS, 0, source_fingerprint),
                )
                db.execute(f"PRAGMA user_version={version}")
                if version >= 4:
                    self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

            metadata = dict(db.execute("SELECT key, value FROM installation_metadata"))
            self.assertEqual(metadata["schema_format_version"], "6")
            self.assertEqual(metadata["last_event_sequence"], "0")
            self.assertEqual(
                metadata["last_event_hash"],
                "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0],
                0,
            )
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 6)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 6)
            self.assertEqual(db.execute("PRAGMA quick_check").fetchone()[0], "ok")
            db.commit()
            self.assertEqual(
                fingerprint_connection(db),
                "be0cfcd131a70a47fb21d1b4d7222920ab47d25fd51d57c8ab13b046e4472779",
            )
        finally:
            db.close()

    def test_fresh_init_failure_at_each_version_rolls_back_the_entire_database(self) -> None:
        for failed_version, _failed_name, _failed_path in MIGRATIONS:
            with self.subTest(failed_version=failed_version):
                db = self._new_db()
                try:
                    db.execute("BEGIN IMMEDIATE")
                    empty_db = sqlite3.connect(":memory:")
                    empty_fingerprint = fingerprint_connection(empty_db)
                    empty_db.close()
                    with self.assertRaises(RuntimeError):
                        for version, name, path in MIGRATIONS:
                            source_fingerprint = fingerprint_connection(db)
                            params = INIT_PARAMS if version == 1 else {}
                            for statement in sql_statements(path):
                                db.execute(statement, params)
                            if version == failed_version:
                                raise RuntimeError(f"injected Fresh Init failure at v{version}")
                            db.execute(
                                "UPDATE installation_metadata SET value=? "
                                "WHERE key='schema_format_version'",
                                (str(version),),
                            )
                            checksum = hashlib.sha256(path.read_bytes()).hexdigest()
                            db.execute(
                                "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                                (version, name, checksum, TS, 0, source_fingerprint),
                            )
                            db.execute(f"PRAGMA user_version={version}")
                    db.rollback()
                    remaining = db.execute(
                        "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
                    ).fetchall()
                    self.assertEqual(remaining, [])
                    self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
                    self.assertEqual(fingerprint_connection(db), empty_fingerprint)
                finally:
                    db.close()

    def test_legacy_taskstore_schema_only_v1_v6_path_executes_all_ddl(self) -> None:
        """Schema-only path: task.received event/RECEIVED Projection import remains a separate gate."""
        db = self._new_db()
        try:
            legacy_ddl = (
                """CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    payload_json TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status = 'received'),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )""",
                """CREATE TABLE IF NOT EXISTS task_conflicts (
                    conflict_key TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    attempted_sha256 TEXT NOT NULL,
                    detected_at TEXT NOT NULL
                )""",
                """CREATE TABLE IF NOT EXISTS task_results (
                    task_id TEXT PRIMARY KEY,
                    result_id TEXT NOT NULL UNIQUE,
                    result_json TEXT NOT NULL,
                    result_sha256 TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                )""",
            )
            db.execute("BEGIN IMMEDIATE")
            for statement in legacy_ddl:
                db.execute(statement)
            payload = '{"text":"legacy task"}'
            payload_digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            db.execute(
                "INSERT INTO tasks VALUES(?,?,?,?,?,?)",
                ("legacy-task-1", payload, payload_digest, "received", TS, TS),
            )
            db.execute(
                "INSERT INTO task_conflicts VALUES(?,?,?,?)",
                ("conflict-1", "legacy-task-1", "b" * 64, TS),
            )
            result_json = '{"legacy_result":true}'
            result_digest = hashlib.sha256(result_json.encode("utf-8")).hexdigest()
            db.execute(
                "INSERT INTO task_results VALUES(?,?,?,?,?)",
                ("legacy-task-1", "legacy-result-1", result_json, result_digest, TS),
            )
            db.commit()
            self.assertEqual(
                fingerprint_connection(db),
                "a5b0c4a09348db992e56350452bfee30c4c3ae30e4722edbbac44077403038c5",
            )

            # v1: source fingerprint preflight, rename + baseline bundle, ledger.
            source = fingerprint_connection(db)
            checksum = hashlib.sha256(LEGACY_V1_BUNDLE.read_bytes()).hexdigest()
            db.execute("BEGIN IMMEDIATE")
            for statement in sql_statements(LEGACY_V1_BUNDLE):
                db.execute(statement, INIT_PARAMS)
            db.execute(
                "UPDATE installation_metadata SET value='1' WHERE key='schema_format_version'"
            )
            db.execute(
                "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                (1, "legacy_taskstore_v1_bundle", checksum, TS, 0, source),
            )
            db.execute("PRAGMA user_version=1")
            db.commit()
            v1_target = fingerprint_connection(db)

            # v2: import canonical task facts; legacy Results remain a read-only snapshot.
            source = fingerprint_connection(db)
            checksum = hashlib.sha256(LEGACY_V2.read_bytes()).hexdigest()
            db.execute("BEGIN IMMEDIATE")
            for statement in sql_statements(LEGACY_V2):
                db.execute(statement)
            db.execute(
                "UPDATE installation_metadata SET value='2' WHERE key='schema_format_version'"
            )
            db.execute(
                "INSERT INTO schema_migrations VALUES(?,?,?,?,?,?)",
                (2, "legacy_taskstore_import", checksum, TS, 0, source),
            )
            db.execute("PRAGMA user_version=2")
            db.commit()
            v2_target = fingerprint_connection(db)

            remaining = []
            for version, name, path in MIGRATIONS[2:]:
                source, target = apply_migration(db, version, name, path)
                remaining.append((version, source, target))
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 6)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 6)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA quick_check").fetchone()[0], "ok")
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
                1,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM legacy_tasks").fetchone()[0],
                1,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM legacy_task_conflicts").fetchone()[0],
                1,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM task_conflicts").fetchone()[0],
                1,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM task_revisions").fetchone()[0],
                1,
            )
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM legacy_task_results").fetchone()[0],
                1,
            )
            self.assertEqual(db.execute("SELECT COUNT(*) FROM results").fetchone()[0], 0)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM task_state_projection").fetchone()[0],
                0,
            )
            self.assertEqual(db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0], 0)
            self.assertEqual(
                db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='trigger'").fetchone()[0],
                35,
            )
            self.assertEqual(
                db.execute("SELECT value FROM installation_metadata WHERE key='schema_format_version'").fetchone()[0],
                "6",
            )
            print("WP02 legacy schema-only v1-v6 fingerprint:", fingerprint_connection(db))
            print("WP02 legacy v1 target fingerprint:", v1_target)
            print("WP02 legacy v2 target fingerprint:", v2_target)
            print("WP02 legacy v3-v6 source/target fingerprints:", remaining)
        finally:
            db.close()

    def test_each_version_rolls_back_ddl_ledger_and_user_version_on_failure(self) -> None:
        for failed_version, failed_name, failed_path in MIGRATIONS:
            with self.subTest(version=failed_version):
                db = self._new_db()
                try:
                    for version, name, path in MIGRATIONS:
                        if version >= failed_version:
                            break
                        params = INIT_PARAMS if version == 1 else None
                        apply_migration(db, version, name, path, parameters=params)
                    before_fingerprint = fingerprint_connection(db)
                    before_version = db.execute("PRAGMA user_version").fetchone()[0]
                    before_rows = db.execute(
                        "SELECT COUNT(*) FROM schema_migrations"
                    ).fetchone()[0] if before_version else 0
                    with self.assertRaises(RuntimeError):
                        apply_migration(
                            db, failed_version, failed_name, failed_path,
                            fail_after_statement=1,
                            parameters=INIT_PARAMS if failed_version == 1 else None,
                        )
                    self.assertEqual(fingerprint_connection(db), before_fingerprint)
                    self.assertEqual(
                        db.execute("PRAGMA user_version").fetchone()[0],
                        before_version,
                    )
                    after_rows = db.execute(
                        "SELECT COUNT(*) FROM schema_migrations"
                    ).fetchone()[0] if before_version else 0
                    self.assertEqual(after_rows, before_rows)
                    if failed_version == 6:
                        result_triggers = {
                            row[0] for row in db.execute(
                                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='results'"
                            )
                        }
                        self.assertIn("clea_results_no_update_v1", result_triggers)
                        self.assertNotIn("results_attempt_binding_update_guard", result_triggers)
                finally:
                    db.close()


if __name__ == "__main__":
    unittest.main()
