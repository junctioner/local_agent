"""SQLite 3.37.0 tests for the WP02 v6 Results final guard candidate."""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs" / "design" / "clea-v1" / "sql-candidate"
MIGRATIONS = (
    ROOT / "v0001_baseline_core_schema.sql",
    ROOT / "v0003_authorization_and_confirmation_schema.sql",
    ROOT / "v0004_attempt_idempotency_and_audit_schema.sql",
    ROOT / "v0005_state_projection_and_recovery_schema.sql",
)
V6 = ROOT / "v0006_results_final_guards.sql"
TS = "2026-12-15T00:00:00.000Z"
DIGEST = "a" * 64
INIT_PARAMS = {
    "installation_id": "inst_test_v6_0001",
    "database_created_at_utc": TS,
    "applied_at_utc": TS,
}


def execute_sql_file(
    db: sqlite3.Connection, path: Path, parameters: dict[str, str] | None = None
) -> None:
    pending = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        pending += line
        if sqlite3.complete_statement(pending):
            meaningful = [
                item for item in pending.splitlines()
                if item.strip() and not item.lstrip().startswith("--")
            ]
            if meaningful:
                db.execute(pending, parameters or {})
            pending = ""
    if pending.strip() and any(
        item.strip() and not item.lstrip().startswith("--")
        for item in pending.splitlines()
    ):
        raise AssertionError(f"incomplete SQL statement at end of {path}")


class WP02V6ResultsGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("BEGIN IMMEDIATE")
        for path in MIGRATIONS:
            params = INIT_PARAMS if path.name == "v0001_baseline_core_schema.sql" else None
            execute_sql_file(self.db, path, params)
        self.db.commit()
        self._seed_parent_graph()

    def _apply_v6(self) -> None:
        self.db.execute("BEGIN IMMEDIATE")
        execute_sql_file(self.db, V6)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()

    def _seed_parent_graph(self) -> None:
        self.db.execute("BEGIN IMMEDIATE")
        self.db.execute(
            "INSERT INTO tasks VALUES(?,?,?,?)",
            ("task-1", 1, TS, TS),
        )
        self.db.execute(
            "INSERT INTO task_revisions VALUES(?,?,?,?,?,?,?)",
            ("task-1", 1, DIGEST, "{}", "v1", "extension_request", TS),
        )
        self.db.execute(
            "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
            ("auth-1", "task-1", 1, DIGEST, "policy-v1", "R1", "single", TS, None),
        )
        self.db.execute(
            "INSERT INTO capability_tokens VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("token-1", "auth-1", DIGEST, "ISSUED", DIGEST, DIGEST,
             "policy-v1", TS, "2026-12-16T00:00:00.000Z", None),
        )
        self.db.execute(
            "INSERT INTO execution_attempts VALUES(?,?,?,?,?,?,?,?)",
            ("attempt-1", "task-1", 1, "auth-1", "token-1", None, 1, TS),
        )
        self.db.commit()

    def _insert_result(
        self,
        result_id: str,
        source_type: str,
        attempt_id: str | None,
        mock_only: int,
    ) -> None:
        self.db.execute(
            "INSERT INTO results VALUES(?,?,?,?,?,?,?,?,?,?)",
            (result_id, "task-1", attempt_id, source_type, "report", "{}",
             DIGEST, 0, mock_only, TS),
        )

    def test_valid_preexisting_result_passes_v6_preflight(self) -> None:
        self._insert_result("result-preexisting", "host_internal", "attempt-1", 0)
        self.db.commit()
        self._apply_v6()
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM results").fetchone()[0],
            1,
        )

    def test_v6_replaces_v1_update_guard_with_exact_three_result_guards(self) -> None:
        self._apply_v6()
        names = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='results'"
            )
        }
        self.assertEqual(
            names,
            {
                "results_attempt_binding_insert_guard",
                "results_attempt_binding_update_guard",
                "results_no_delete",
            },
        )

    def test_valid_mock_and_executor_observation_inserts(self) -> None:
        self._apply_v6()
        self._insert_result("result-mock", "mock", None, 1)
        self._insert_result("result-executor", "executor_observation", "attempt-1", 0)
        self.db.commit()
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM results").fetchone()[0],
            2,
        )

    def test_insert_binding_errors_are_checked_before_foreign_key_errors(self) -> None:
        self._apply_v6()
        cases = (
            ("result-bad-mock", "mock", "attempt-1", 1),
            ("result-bad-executor", "executor_observation", None, 0),
            ("result-bad-missing", "host_internal", "missing-attempt", 0),
        )
        for args in cases:
            with self.subTest(args=args), self.assertRaises(sqlite3.IntegrityError) as ctx:
                self._insert_result(*args)
            self.assertIn("CLEA_DB_RESULT_001", str(ctx.exception))

    def test_update_binding_error_precedes_immutable_error(self) -> None:
        self._apply_v6()
        self._insert_result("result-update", "host_internal", None, 0)
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError) as ctx:
            self.db.execute(
                "UPDATE results SET execution_attempt_id='missing-attempt' "
                "WHERE result_id='result-update'"
            )
        self.assertIn("CLEA_DB_RESULT_001", str(ctx.exception))

    def test_validly_bound_update_is_rejected_as_immutable(self) -> None:
        self._apply_v6()
        self._insert_result("result-immutable", "host_internal", None, 0)
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError) as ctx:
            self.db.execute(
                "UPDATE results SET result_kind='changed' WHERE result_id='result-immutable'"
            )
        self.assertIn("CLEA_DB_RESULT_002", str(ctx.exception))

    def test_result_delete_is_rejected(self) -> None:
        self._apply_v6()
        self._insert_result("result-delete", "mock", None, 1)
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError) as ctx:
            self.db.execute("DELETE FROM results WHERE result_id='result-delete'")
        self.assertIn("CLEA_DB_RESULT_003", str(ctx.exception))

    def test_failed_preflight_rolls_back_v1_guard_replacement(self) -> None:
        self.db.execute("PRAGMA foreign_keys=OFF")
        self.db.execute("PRAGMA ignore_check_constraints=ON")
        self.db.execute(
            "INSERT INTO results VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("result-invalid", "task-1", "attempt-1", "mock", "report",
             "{}", DIGEST, 0, 1, TS),
        )
        self.db.commit()
        self.db.execute("PRAGMA ignore_check_constraints=OFF")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("BEGIN IMMEDIATE")
        with self.assertRaises(sqlite3.IntegrityError):
            execute_sql_file(self.db, V6)
        self.db.rollback()
        names = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='results'"
            )
        }
        self.assertIn("clea_results_no_update_v1", names)
        self.assertIn("clea_results_no_delete_v1", names)
        self.assertNotIn("results_attempt_binding_update_guard", names)


if __name__ == "__main__":
    unittest.main()
