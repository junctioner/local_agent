from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from host.clea_host.infrastructure.c1_ordinal1_runner import (
    Ordinal1Rejected,
    _baseline_fingerprint,
    _require_exact_sqlite_runtime,
    apply_ordinal1,
    parse_ordinal1_statements,
)

ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = ROOT / "migrations" / "c1" / "0001_lineage_bootstrap_v1.sql"


class C1Ordinal1RunnerTests(unittest.TestCase):
    def test_parser_accepts_exact_frozen_21_statement_artifact(self):
        raw = SQL_PATH.read_bytes()
        sections = parse_ordinal1_statements(raw)
        self.assertEqual(len(sections), 21)
        self.assertEqual([item[0] for item in sections], list(range(1, 22)))
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(),
            "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
        )

    def test_parser_rejects_missing_or_reordered_sections(self):
        raw = SQL_PATH.read_bytes()
        with self.assertRaisesRegex(Ordinal1Rejected, "consecutive and ordered"):
            parse_ordinal1_statements(raw.replace(
                b"CLEA-STATEMENT 02 BEGIN",
                b"CLEA-STATEMENT 03 BEGIN",
                1,
            ))

    def test_parser_rejects_non_ascii_sql(self):
        with self.assertRaisesRegex(Ordinal1Rejected, "ASCII"):
            parse_ordinal1_statements(b"-- \xc3\xa9\n")

    def test_baseline_verifier_accepts_empty_utf8_database(self):
        connection = sqlite3.connect(":memory:")
        try:
            self.assertEqual(
                _baseline_fingerprint(connection),
                "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db",
            )
        finally:
            connection.close()

    def test_baseline_verifier_rejects_any_user_object(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE unexpected(id INTEGER)")
            with self.assertRaisesRegex(Ordinal1Rejected, "fresh-empty baseline"):
                _baseline_fingerprint(connection)
        finally:
            connection.close()

    def test_exact_runtime_guard_rejects_host_sqlite_when_not_337(self):
        if sqlite3.sqlite_version_info == (3, 37, 0):
            self.skipTest("Host already provides the exact required runtime")
        with self.assertRaisesRegex(Ordinal1Rejected, "Exact SQLite 3.37.0 is required"):
            _require_exact_sqlite_runtime()

    def test_existing_database_path_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "existing.sqlite"
            path.write_bytes(b"do-not-touch")
            with patch(
                "host.clea_host.infrastructure.c1_ordinal1_runner._require_exact_sqlite_runtime",
                return_value={"sqlite_version": "3.37.0", "sqlite_source_id": "test", "compile_options": []},
            ):
                with self.assertRaisesRegex(Ordinal1Rejected, "overwrite"):
                    apply_ordinal1(
                        path,
                        manifest_bytes=b"invalid",
                        sql_artifact_bytes=b"invalid",
                        disposable_acceptance=True,
                    )
            self.assertEqual(path.read_bytes(), b"do-not-touch")

    def test_wrong_sql_artifact_is_rejected_before_database_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new.sqlite"
            with patch(
                "host.clea_host.infrastructure.c1_ordinal1_runner._require_exact_sqlite_runtime",
                return_value={"sqlite_version": "3.37.0", "sqlite_source_id": "test", "compile_options": []},
            ):
                with self.assertRaisesRegex(Ordinal1Rejected, "frozen ordinal-1 artifact"):
                    apply_ordinal1(
                        path,
                        manifest_bytes=b"invalid",
                        sql_artifact_bytes=b"not-the-artifact",
                        disposable_acceptance=True,
                    )
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
