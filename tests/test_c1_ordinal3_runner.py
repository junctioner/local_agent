from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import rfc8785

from host.clea_host.infrastructure.c1_ordinal1_runner import apply_ordinal1
from host.clea_host.infrastructure.c1_ordinal2_runner import apply_ordinal2
from host.clea_host.infrastructure.c1_ordinal3_runner import (
    Ordinal3Rejected,
    apply_ordinal3,
    parse_ordinal3_statements,
)
import test_c1_ordinal2_runner as ordinal2_test_support

SQL1 = ordinal2_test_support.SQL1
SQL2 = ordinal2_test_support.SQL2
SQL3 = ordinal2_test_support.SQL3


class Ordinal3RunnerParserAndSafetyTests(unittest.TestCase):
    def test_parser_accepts_exact_frozen_nine_statement_artifact(self):
        sections = parse_ordinal3_statements(SQL3)
        self.assertEqual([item[0] for item in sections], list(range(1, 10)))

    def test_parser_rejects_crlf_artifact_bytes(self):
        with self.assertRaises(Ordinal3Rejected):
            parse_ordinal3_statements(SQL3.replace(b"\n", b"\r\n", 1))

    def test_production_migration_remains_disabled(self):
        with self.assertRaisesRegex(Ordinal3Rejected, "Production migration is disabled"):
            apply_ordinal3(
                "not-created.sqlite",
                ordinal2_result={},
                manifest_bytes=b"",
                ordinal1_artifact_bytes=SQL1,
                ordinal2_artifact_bytes=SQL2,
                sql_artifact_bytes=SQL3,
                disposable_acceptance=False,
            )


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "Ordinal-3 runner acceptance requires exact SQLite 3.37.0",
)
class Ordinal3RunnerAcceptanceTests(unittest.TestCase):
    def _manifest_and_ordinal2_database(self, directory: str, *, mutate_ordinal3_post=False):
        manifest_bytes = ordinal2_test_support.Ordinal2RunnerAcceptanceTests()._build_manifest()
        if mutate_ordinal3_post:
            manifest = json.loads(manifest_bytes.decode("utf-8"))
            manifest["artifacts"][2]["post_fingerprint_sha256"] = "0123456789abcdef" * 4
            manifest_bytes = rfc8785.dumps(manifest)

        database_path = Path(directory) / "clea-ordinal3.sqlite"
        ordinal1_result = apply_ordinal1(
            database_path,
            manifest_bytes=manifest_bytes,
            sql_artifact_bytes=SQL1,
            ordinal2_artifact_bytes=SQL2,
            ordinal3_artifact_bytes=SQL3,
            disposable_acceptance=True,
        )
        ordinal2_result = apply_ordinal2(
            database_path,
            ordinal1_result=ordinal1_result,
            manifest_bytes=manifest_bytes,
            ordinal1_artifact_bytes=SQL1,
            sql_artifact_bytes=SQL2,
            ordinal3_artifact_bytes=SQL3,
            disposable_acceptance=True,
        )
        return database_path, manifest_bytes, ordinal2_result

    def test_executes_ordinal3_and_reconciles_phase_b(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, manifest_bytes, ordinal2_result = self._manifest_and_ordinal2_database(directory)
            result = apply_ordinal3(
                database_path,
                ordinal2_result=ordinal2_result,
                manifest_bytes=manifest_bytes,
                ordinal1_artifact_bytes=SQL1,
                ordinal2_artifact_bytes=SQL2,
                sql_artifact_bytes=SQL3,
                disposable_acceptance=True,
            )
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["commit_outcome"], "positive_acknowledgement")
            self.assertEqual(
                result["post_fingerprint_sha256"],
                result["phase_a_candidate"]["fingerprint_sha256"],
            )
            self.assertEqual(
                result["post_fingerprint_sha256"],
                result["phase_b_result"]["fingerprint_sha256"],
            )
            self.assertEqual(result["phase_b_result"]["acceptance"], "PHASE_B_REPRODUCED")
            connection = sqlite3.connect(database_path)
            try:
                self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 3)
                self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 0)
                self.assertEqual(
                    connection.execute("SELECT count(*) FROM c1_migration_ledger").fetchone()[0],
                    3,
                )
                self.assertEqual(
                    connection.execute("SELECT singleton, last_sequence FROM process_creation_observation_state").fetchall(),
                    [(1, 0)],
                )
                self.assertEqual(
                    connection.execute("SELECT count(*) FROM process_creation_observations").fetchone()[0],
                    0,
                )
            finally:
                connection.close()

    def test_commit_acknowledgement_error_is_reconciled_by_fresh_phase_b(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, manifest_bytes, ordinal2_result = self._manifest_and_ordinal2_database(directory)

            def commit_then_lose_ack(connection):
                connection.commit()
                raise OSError("injected lost commit acknowledgement")

            with patch(
                "host.clea_host.infrastructure.c1_ordinal3_runner._commit",
                side_effect=commit_then_lose_ack,
            ):
                result = apply_ordinal3(
                    database_path,
                    ordinal2_result=ordinal2_result,
                    manifest_bytes=manifest_bytes,
                    ordinal1_artifact_bytes=SQL1,
                    ordinal2_artifact_bytes=SQL2,
                    sql_artifact_bytes=SQL3,
                    disposable_acceptance=True,
                )
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["commit_outcome"], "reconciled_after_error")
            self.assertEqual(
                result["post_fingerprint_sha256"],
                result["phase_b_result"]["fingerprint_sha256"],
            )

    def test_commit_acknowledgement_error_without_phase_b_proof_is_indeterminate(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, manifest_bytes, ordinal2_result = self._manifest_and_ordinal2_database(directory)

            def commit_then_lose_ack(connection):
                connection.commit()
                raise OSError("injected lost commit acknowledgement")

            with patch(
                "host.clea_host.infrastructure.c1_ordinal3_runner._commit",
                side_effect=commit_then_lose_ack,
            ), patch(
                "host.clea_host.infrastructure.c1_ordinal3_runner.fingerprint_ordinal3_post_committed",
                side_effect=RuntimeError("injected Phase-B evidence failure"),
            ):
                with self.assertRaisesRegex(Ordinal3Rejected, "Commit outcome is indeterminate"):
                    apply_ordinal3(
                        database_path,
                        ordinal2_result=ordinal2_result,
                        manifest_bytes=manifest_bytes,
                        ordinal1_artifact_bytes=SQL1,
                        ordinal2_artifact_bytes=SQL2,
                        sql_artifact_bytes=SQL3,
                        disposable_acceptance=True,
                    )
            connection = sqlite3.connect(database_path)
            try:
                self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 3)
            finally:
                connection.close()

    def test_phase_a_manifest_mismatch_rolls_back_all_ordinal3_statements(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, manifest_bytes, ordinal2_result = self._manifest_and_ordinal2_database(
                directory, mutate_ordinal3_post=True
            )
            with self.assertRaisesRegex(Ordinal3Rejected, "Phase-A candidate differs from Manifest"):
                apply_ordinal3(
                    database_path,
                    ordinal2_result=ordinal2_result,
                    manifest_bytes=manifest_bytes,
                    ordinal1_artifact_bytes=SQL1,
                    ordinal2_artifact_bytes=SQL2,
                    sql_artifact_bytes=SQL3,
                    disposable_acceptance=True,
                )
            connection = sqlite3.connect(database_path)
            try:
                self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(
                    connection.execute("SELECT count(*) FROM c1_migration_ledger").fetchone()[0],
                    2,
                )
                names = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_schema WHERE type='table'"
                    ).fetchall()
                }
                self.assertNotIn("process_creation_observation_state", names)
                self.assertNotIn("process_creation_observations", names)
                columns = {
                    row[1] for row in connection.execute(
                        "PRAGMA table_xinfo('audit_transactions')"
                    ).fetchall()
                }
                self.assertNotIn("process_creation_observation_sequence", columns)
            finally:
                connection.close()

    def test_rejects_ordinal2_result_for_another_database_path(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, manifest_bytes, ordinal2_result = self._manifest_and_ordinal2_database(directory)
            other_path = Path(directory) / "other.sqlite"
            other_path.write_bytes(database_path.read_bytes())
            ordinal2_result = dict(ordinal2_result)
            ordinal2_result["database_path"] = str(other_path)
            with self.assertRaisesRegex(Ordinal3Rejected, "different database path"):
                apply_ordinal3(
                    database_path,
                    ordinal2_result=ordinal2_result,
                    manifest_bytes=manifest_bytes,
                    ordinal1_artifact_bytes=SQL1,
                    ordinal2_artifact_bytes=SQL2,
                    sql_artifact_bytes=SQL3,
                    disposable_acceptance=True,
                )


if __name__ == "__main__":
    unittest.main()
