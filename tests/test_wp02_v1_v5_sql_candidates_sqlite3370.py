"""Isolated integration tests for current WP02 SQL candidates v1/v3/v4/v5.

v2 import and v6 Results guard migrations have separate exact-runtime suites.
"""
from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs" / "design" / "clea-v1" / "sql-candidate"
CANDIDATES = (
    ROOT / "v0001_baseline_core_schema.sql",
    ROOT / "v0003_authorization_and_confirmation_schema.sql",
    ROOT / "v0004_attempt_idempotency_and_audit_schema.sql",
    ROOT / "v0005_state_projection_and_recovery_schema.sql",
)
TS = "2026-12-15T00:00:00.000Z"
INIT_PARAMS = {
    "installation_id": "inst_test_0001",
    "database_created_at_utc": TS,
    "applied_at_utc": TS,
}
DIGEST = "a" * 64


def execute_sql_file_in_transaction(
    db: sqlite3.Connection, path: Path, parameters: dict[str, str] | None = None
) -> None:
    """Execute complete SQL statements without executescript's implicit COMMIT."""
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


class Wp02V1V5SqlCandidateIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("BEGIN IMMEDIATE")
        for path in CANDIDATES:
            params = INIT_PARAMS if path.name == "v0001_baseline_core_schema.sql" else None
            execute_sql_file_in_transaction(self.db, path, params)
        self.db.commit()

    def tearDown(self) -> None:
        self.db.close()

    def _seed_full_graph(self) -> None:
        c = self.db
        c.execute("BEGIN")
        c.execute(
            "INSERT INTO tasks VALUES(?,?,?,?)",
            ("task-1", 1, TS, TS),
        )
        c.execute(
            "INSERT INTO task_revisions VALUES(?,?,?,?,?,?,?)",
            ("task-1", 1, DIGEST, "{}", "v1", "extension_request", TS),
        )
        c.execute(
            "INSERT INTO task_conflicts VALUES(?,?,?,?,?,?,?,?)",
            ("conflict-1", "task-1", None, None, DIGEST, "b" * 64, TS, "test"),
        )
        c.execute(
            "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
            ("auth-1", "task-1", 1, DIGEST, "policy-v1", "R1", "single", TS, None),
        )
        c.execute(
            "INSERT INTO risk_notice_snapshots VALUES(?,?,?,?,?,?,?,?,?)",
            ("risk-1", "auth-1", "challenge-1", "schema-v1", "template-v1",
             "en-US", "{}", DIGEST, TS),
        )
        c.execute(
            "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("view-1", "auth-1", "challenge-1", "risk-1", "schema-v1",
             "template-v1", "en-US", "{}", DIGEST, TS),
        )
        c.execute(
            "INSERT INTO capability_tokens VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("token-1", "auth-1", DIGEST, "ISSUED", DIGEST, DIGEST,
             "policy-v1", TS, "2026-12-16T00:00:00.000Z", None),
        )
        c.execute(
            "INSERT INTO execution_attempts VALUES(?,?,?,?,?,?,?,?)",
            ("attempt-1", "task-1", 1, "auth-1", "token-1", None, 1, TS),
        )
        c.execute(
            "INSERT INTO idempotency_keys VALUES(?,?,?,?,?,?,?)",
            ("idem-1", "installation-1", DIGEST, DIGEST, "task-1", "attempt-1", TS),
        )
        c.execute(
            "INSERT INTO audit_transactions VALUES(?,?,?,?,?,?)",
            ("tx-1", "test", 1, 1, 1, TS),
        )
        c.execute(
            """INSERT INTO audit_events(
                event_id,event_type,event_schema_version,occurred_at_utc,
                recorded_at_utc,host_session_id,sequence_no,transaction_id,
                transaction_ordinal,task_id,request_revision,
                authorization_request_id,execution_attempt_id,actor_type,
                actor_id,source,outcome,reason_code,payload_json,
                previous_event_hash,event_hash
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("event-1", "test.event", 1, TS, TS, "host-1", 1, "tx-1", 1,
             "task-1", 1, "auth-1", "attempt-1", "system", "test", "host",
             "ok", None, "{}", DIGEST, "b" * 64),
        )
        c.execute(
            "INSERT INTO results VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("result-1", "task-1", "attempt-1", "host_internal", "test",
             "{}", DIGEST, 0, 0, TS),
        )
        c.execute(
            "INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?)",
            ("evidence-1", "task-1", "attempt-1", "result-1",
             "runtime", "native_host", DIGEST, None, TS),
        )
        c.execute(
            "INSERT INTO task_state_projection VALUES(?,?,?,?,?,?)",
            ("task-1", 1, "RECEIVED", "event-1", 1, TS),
        )
        c.execute(
            "INSERT INTO authorization_state_projection VALUES(?,?,?,?,?,?)",
            ("auth-1", "CONFIRMED", "ISSUED", "event-1", 1, TS),
        )
        c.execute(
            "INSERT INTO attempt_state_projection VALUES(?,?,?,?,?)",
            ("attempt-1", "CREATED", "event-1", 1, TS),
        )
        c.execute(
            "INSERT INTO result_state_projection VALUES(?,?,?,?,?)",
            ("result-1", "unverified", "event-1", 1, TS),
        )
        c.execute(
            "INSERT INTO evidence_state_projection VALUES(?,?,?,?,?)",
            ("evidence-1", "unverified", "event-1", 1, TS),
        )
        c.execute(
            "INSERT INTO recovery_sessions VALUES(?,?,?,?,?,?,?)",
            ("recovery-1", "host-1", "manual_request", "CREATED", TS, None, None),
        )
        c.execute(
            "INSERT INTO recovery_observations VALUES(?,?,?,?,?,?,?,?)",
            ("observation-1", "recovery-1", "task-1", "attempt-1",
             "evidence-1", "RESULT_VERIFIED", "{}", TS),
        )
        c.commit()

    def test_candidate_ddl_transaction_rolls_back_all_schema_objects(self) -> None:
        db = sqlite3.connect(":memory:")
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            execute_sql_file_in_transaction(db, CANDIDATES[0], INIT_PARAMS)
            with self.assertRaises(sqlite3.OperationalError):
                db.execute("CREATE TABLE tasks(duplicate_column TEXT) STRICT")
            db.rollback()
            remaining = db.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type IN ('table','index','trigger') "
                "AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            self.assertEqual(remaining, [])
        finally:
            db.close()

    def test_candidate_schema_has_22_canonical_tables(self) -> None:
        tables = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        self.assertEqual(
            tables,
            {
                "schema_migrations", "installation_metadata", "tasks",
                "task_revisions", "task_conflicts", "results", "evidence",
                "authorization_requests", "risk_notice_snapshots",
                "confirmation_views", "capability_tokens",
                "execution_attempts", "idempotency_keys",
                "audit_transactions", "audit_events",
                "task_state_projection", "authorization_state_projection",
                "attempt_state_projection", "result_state_projection",
                "evidence_state_projection", "recovery_sessions",
                "recovery_observations",
            },
        )

    def test_all_22_tables_are_strict(self) -> None:
        rows = self.db.execute("PRAGMA table_list").fetchall()
        strict_flags = {
            row[1]: row[5]
            for row in rows
            if row[2] == "table" and row[1] in {
                "schema_migrations", "installation_metadata", "tasks",
                "task_revisions", "task_conflicts", "results", "evidence",
                "authorization_requests", "risk_notice_snapshots",
                "confirmation_views", "capability_tokens",
                "execution_attempts", "idempotency_keys",
                "audit_transactions", "audit_events",
                "task_state_projection", "authorization_state_projection",
                "attempt_state_projection", "result_state_projection",
                "evidence_state_projection", "recovery_sessions",
                "recovery_observations",
            }
        }
        self.assertEqual(len(strict_flags), 22)
        self.assertTrue(all(flag == 1 for flag in strict_flags.values()))

    def test_source_explicit_index_and_audit_trigger_inventory(self) -> None:
        indexes = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"
            )
        }
        self.assertEqual(
            indexes,
            {
                "idx_results_task_recorded",
                "idx_audit_events_task_sequence",
                "idx_audit_events_auth_sequence",
                "idx_audit_events_attempt_sequence",
                "idx_audit_events_type_sequence",
            },
        )
        triggers = {
            row[0] for row in self.db.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger'"
            )
        }
        self.assertEqual(len(triggers), 28)
        self.assertEqual(
            triggers,
            {
                "audit_events_no_update",
                "audit_events_no_delete",
                "audit_transactions_no_update",
                "audit_transactions_no_delete",
                "clea_installation_metadata_profile_no_update",
                "clea_installation_metadata_profile_no_delete",
                "clea_task_revisions_no_update",
                "clea_task_revisions_no_delete",
                "clea_task_conflicts_no_update",
                "clea_task_conflicts_no_delete",
                "clea_results_no_update_v1",
                "clea_results_no_delete_v1",
                "clea_evidence_no_update",
                "clea_evidence_no_delete",
                "clea_risk_notice_snapshots_no_update",
                "clea_risk_notice_snapshots_no_delete",
                "clea_confirmation_views_no_update",
                "clea_confirmation_views_no_delete",
                "clea_confirmation_views_snapshot_binding_guard",
                "clea_capability_tokens_identity_immutable",
                "clea_capability_tokens_state_transition",
                "clea_capability_tokens_no_delete",
                "clea_capability_tokens_r5_denied",
                "clea_recovery_observations_no_update",
                "clea_recovery_observations_no_delete",
                "clea_recovery_sessions_identity_immutable",
                "clea_recovery_sessions_state_transition",
                "clea_recovery_sessions_no_delete",
            },
        )

    def test_candidate_immutable_fact_guards_reject_mutation(self) -> None:
        self._seed_full_graph()
        mutations = (
            "UPDATE task_revisions SET task_digest=? WHERE task_id='task-1'",
            "DELETE FROM task_conflicts WHERE conflict_id='conflict-1'",
            "UPDATE results SET result_kind='changed' WHERE result_id='result-1'",
            "DELETE FROM evidence WHERE evidence_id='evidence-1'",
            "UPDATE risk_notice_snapshots SET locale='fr-FR' WHERE risk_notice_snapshot_id='risk-1'",
            "DELETE FROM confirmation_views WHERE confirmation_view_id='view-1'",
            "UPDATE recovery_observations SET observation_json='{}' WHERE observation_id='observation-1'",
        )
        for sql in mutations:
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                if "task_digest=?" in sql:
                    self.db.execute(sql, ("c" * 64,))
                else:
                    self.db.execute(sql)

    def test_capability_token_identity_is_immutable(self) -> None:
        self._seed_full_graph()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET policy_version='policy-v2' WHERE token_id='token-1'"
            )

    def test_capability_token_allows_issued_to_consumed_once_only(self) -> None:
        self._seed_full_graph()
        self.db.execute(
            "UPDATE capability_tokens SET token_state='CONSUMED', "
            "consumed_at_utc=? WHERE token_id='token-1'",
            (TS,),
        )
        self.db.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE capability_tokens SET token_state='EXPIRED', "
                "consumed_at_utc=NULL WHERE token_id='token-1'"
            )

    def test_capability_token_cannot_be_deleted(self) -> None:
        self._seed_full_graph()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM capability_tokens WHERE token_id='token-1'")

    def test_all_declared_foreign_keys_resolve_and_schema_is_consistent(self) -> None:
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_valid_cross_version_parent_graph_and_observation_evidence(self) -> None:
        self._seed_full_graph()
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(
            self.db.execute("SELECT evidence_id FROM recovery_observations").fetchone()[0],
            "evidence-1",
        )

    def _seed_second_task(self) -> None:
        self.db.execute(
            "INSERT INTO tasks VALUES(?,?,?,?)",
            ("task-2", 1, TS, TS),
        )
        self.db.execute(
            "INSERT INTO task_revisions VALUES(?,?,?,?,?,?,?)",
            ("task-2", 1, "c" * 64, "{}", "v1", "extension_request", TS),
        )

    def test_composite_foreign_keys_reject_cross_task_bindings(self) -> None:
        self._seed_full_graph()
        self._seed_second_task()
        mutations = (
            "UPDATE idempotency_keys SET task_id='task-2' WHERE idempotency_key_id='idem-1'",
            "UPDATE results SET task_id='task-2' WHERE result_id='result-1'",
            "UPDATE recovery_observations SET task_id='task-2' WHERE observation_id='observation-1'",
        )
        for sql in mutations:
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_confirmation_view_rejects_snapshot_from_other_authorization(self) -> None:
        self._seed_full_graph()
        self.db.execute(
            "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
            ("auth-2", "task-1", 1, DIGEST, "policy-v1", "R1", "single", TS, None),
        )
        self.db.execute(
            "INSERT INTO risk_notice_snapshots VALUES(?,?,?,?,?,?,?,?,?)",
            ("risk-2", "auth-2", "challenge-2", "schema-v1", "template-v1",
             "en-US", "{}", DIGEST, TS),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("view-2", "auth-1", "challenge-2", "risk-2", "schema-v1",
                 "template-v1", "en-US", "{}", DIGEST, TS),
            )

    def test_authorization_requires_exact_task_revision_digest(self) -> None:
        self._seed_full_graph()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
                ("auth-bad", "task-1", 1, "d" * 64, "policy-v1", "R1", "single", TS, None),
            )

    def test_task_projection_checkpoint_rejects_event_for_another_task(self) -> None:
        self._seed_full_graph()
        self._seed_second_task()
        self.db.execute(
            "INSERT INTO audit_transactions VALUES(?,?,?,?,?,?)",
            ("tx-2", "test", 1, 2, 2, TS),
        )
        self.db.execute(
            """INSERT INTO audit_events(
                event_id,event_type,event_schema_version,occurred_at_utc,
                recorded_at_utc,host_session_id,sequence_no,transaction_id,
                transaction_ordinal,task_id,request_revision,
                authorization_request_id,execution_attempt_id,actor_type,
                actor_id,source,outcome,reason_code,payload_json,
                previous_event_hash,event_hash
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            ("event-2", "test.event", 1, TS, TS, "host-1", 2, "tx-2", 1,
             "task-2", 1, None, None, "system", "test", "host", "ok",
             None, "{}", "b" * 64, "c" * 64),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE task_state_projection SET last_event_id='event-2', "
                "last_sequence_no=2 WHERE task_id='task-1'"
            )

    def _insert_recovery_session(
        self,
        recovery_id: str,
        status: str = "CREATED",
        completed_at: str | None = None,
        classification_digest: str | None = None,
        trigger: str = "manual_request",
    ) -> None:
        self.db.execute(
            "INSERT INTO recovery_sessions VALUES(?,?,?,?,?,?,?)",
            (recovery_id, "host-1", trigger, status, TS, completed_at, classification_digest),
        )

    def test_recovery_session_allows_exact_nine_state_edges(self) -> None:
        cases = (
            ("CREATED", "SCANNING", None, None),
            ("CREATED", "BLOCKED", TS, None),
            ("CREATED", "ABANDONED", TS, None),
            ("SCANNING", "CLASSIFYING", None, None),
            ("SCANNING", "BLOCKED", TS, None),
            ("SCANNING", "ABANDONED", TS, None),
            ("CLASSIFYING", "COMPLETED", TS, DIGEST),
            ("CLASSIFYING", "BLOCKED", TS, None),
            ("CLASSIFYING", "ABANDONED", TS, None),
        )
        for index, (old, new, completed, digest) in enumerate(cases, start=1):
            with self.subTest(old=old, new=new):
                recovery_id = f"recovery-edge-{index}"
                self._insert_recovery_session(recovery_id, old)
                self.db.execute(
                    "UPDATE recovery_sessions SET status=?, completed_at_utc=?, "
                    "classification_digest=? WHERE recovery_session_id=?",
                    (new, completed, digest, recovery_id),
                )
                actual = self.db.execute(
                    "SELECT status FROM recovery_sessions WHERE recovery_session_id=?",
                    (recovery_id,),
                ).fetchone()[0]
                self.assertEqual(actual, new)

    def test_recovery_session_rejects_unknown_status_trigger_and_invalid_field_pairs(self) -> None:
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_recovery_session("recovery-bad-status", "UNKNOWN")
        with self.assertRaises(sqlite3.IntegrityError):
            self._insert_recovery_session("recovery-bad-trigger", trigger="DATABASE_RESTORE")
        invalid_pairs = (
            ("CREATED", TS, None),
            ("COMPLETED", None, DIGEST),
            ("COMPLETED", TS, None),
            ("BLOCKED", TS, DIGEST),
            ("ABANDONED", TS, DIGEST),
        )
        for index, (status, completed, digest) in enumerate(invalid_pairs, start=1):
            with self.subTest(status=status, completed=completed, digest=digest):
                with self.assertRaises(sqlite3.IntegrityError):
                    self._insert_recovery_session(
                        f"recovery-invalid-pair-{index}", status, completed, digest
                    )

    def test_recovery_session_rejects_invalid_edges_and_identity_mutation(self) -> None:
        invalid_cases = (
            ("CREATED", "COMPLETED", None, None),
            ("SCANNING", "CREATED", None, None),
            ("CLASSIFYING", "SCANNING", None, None),
            ("COMPLETED", "BLOCKED", TS, DIGEST),
            ("BLOCKED", "SCANNING", TS, None),
            ("ABANDONED", "COMPLETED", TS, None),
        )
        for index, (old, new, completed, digest) in enumerate(invalid_cases, start=1):
            with self.subTest(old=old, new=new):
                self._insert_recovery_session(
                    f"recovery-invalid-edge-{index}", old, completed, digest
                )
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute(
                        "UPDATE recovery_sessions SET status=? WHERE recovery_session_id=?",
                        (new, f"recovery-invalid-edge-{index}"),
                    )
        self._insert_recovery_session("recovery-identity")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET host_session_id='other-host' "
                "WHERE recovery_session_id='recovery-identity'"
            )
        self._insert_recovery_session("recovery-terminal", "COMPLETED", TS, DIGEST)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE recovery_sessions SET completed_at_utc='2026-12-16T00:00:00.000Z' "
                "WHERE recovery_session_id='recovery-terminal'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "DELETE FROM recovery_sessions WHERE recovery_session_id='recovery-terminal'"
            )

    def test_r3_r4_confirmation_requires_same_authorization_and_challenge_snapshot(self) -> None:
        self._seed_full_graph()
        self.db.execute(
            "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
            ("auth-r3", "task-1", 1, DIGEST, "policy-v1", "R3", "double", TS, None),
        )
        self.db.execute(
            "INSERT INTO risk_notice_snapshots VALUES(?,?,?,?,?,?,?,?,?)",
            ("risk-r3", "auth-r3", "challenge-r3", "schema-v1", "template-v1",
             "en-US", "{}", DIGEST, TS),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("view-r3-missing", "auth-r3", "challenge-r3", None, "schema-v1",
                 "template-v1", "en-US", "{}", DIGEST, TS),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("view-r3-wrong-challenge", "auth-r3", "other-challenge", "risk-r3",
                 "schema-v1", "template-v1", "en-US", "{}", DIGEST, TS),
            )
        self.db.execute(
            "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("view-r3-valid", "auth-r3", "challenge-r3", "risk-r3", "schema-v1",
             "template-v1", "en-US", "{}", DIGEST, TS),
        )
        self.db.execute(
            "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
            ("view-r1-no-risk-required", "auth-1", "challenge-r1-no-snapshot", None,
             "schema-v1", "template-v1", "en-US", "{}", DIGEST, TS),
        )

    def test_r5_is_denied_from_confirmation_and_token_issuance(self) -> None:
        self._seed_full_graph()
        self.db.execute(
            "INSERT INTO authorization_requests VALUES(?,?,?,?,?,?,?,?,?)",
            ("auth-r5", "task-1", 1, DIGEST, "policy-v1", "R5", "single", TS, None),
        )
        with self.assertRaises(sqlite3.IntegrityError) as confirmation_error:
            self.db.execute(
                "INSERT INTO confirmation_views VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("view-r5", "auth-r5", "challenge-r5", None, "schema-v1",
                 "template-v1", "en-US", "{}", DIGEST, TS),
            )
        self.assertIn("CLEA_DB_CONFIRMATION_001", str(confirmation_error.exception))
        with self.assertRaises(sqlite3.IntegrityError) as token_error:
            self.db.execute(
                "INSERT INTO capability_tokens VALUES(?,?,?,?,?,?,?,?,?,?)",
                ("token-r5", "auth-r5", "e" * 64, "ISSUED", DIGEST, DIGEST,
                 "policy-v1", TS, "2026-12-16T00:00:00.000Z", None),
            )
        self.assertIn("CLEA_DB_TOKEN_004", str(token_error.exception))

    def test_recovery_observation_requires_registered_evidence(self) -> None:
        self.db.execute(
            "INSERT INTO recovery_sessions VALUES(?,?,?,?,?,?,?)",
            ("recovery-2", "host-1", "manual_request", "CREATED", TS, None, None),
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO recovery_observations VALUES(?,?,?,?,?,?,?,?)",
                ("observation-2", "recovery-2", None, None, None,
                 "RESULT_VERIFIED", "{}", TS),
            )

    def test_audit_facts_are_append_only(self) -> None:
        self._seed_full_graph()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "UPDATE audit_events SET outcome='changed' WHERE event_id='event-1'"
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "DELETE FROM audit_transactions WHERE transaction_id='tx-1'"
            )


if __name__ == "__main__":
    unittest.main()
