from __future__ import annotations

import hashlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SQL_PATH = ROOT / "migrations" / "c1" / "0001_lineage_bootstrap_v1.sql"
EXPECTED_ARTIFACT_SHA256 = (
    "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f"
)
EXPECTED_TRIGGER_NAMES = {
    "c1_lineage_state_immutable_fields",
    "c1_lineage_state_status_monotonic",
    "c1_lineage_state_no_delete",
    "c1_migration_ledger_no_update",
    "c1_migration_ledger_no_delete",
    "c1_source_inventory_no_update",
    "c1_source_inventory_no_delete",
    "c1_source_disposition_no_update",
    "c1_source_disposition_no_delete",
    "c1_source_disposition_history_no_update",
    "c1_source_disposition_history_no_delete",
}


def load_statement_sections() -> list[tuple[int, str, str]]:
    source = SQL_PATH.read_text(encoding="utf-8")
    lines = source.splitlines()
    sections: list[tuple[int, str, str]] = []
    index = 0
    while index < len(lines):
        match = re.fullmatch(
            r"-- CLEA-STATEMENT (\d{2}) BEGIN: (.+)", lines[index]
        )
        if match is None:
            index += 1
            continue
        number = int(match.group(1))
        label = match.group(2)
        end_marker = f"-- CLEA-STATEMENT {number:02d} END"
        index += 1
        statement_lines: list[str] = []
        while index < len(lines) and lines[index] != end_marker:
            statement_lines.append(lines[index])
            index += 1
        if index >= len(lines):
            raise AssertionError(f"Missing end marker for statement {number}")
        statement = "\n".join(statement_lines).strip()
        if not statement.endswith(";"):
            raise AssertionError(f"Statement {number} lacks final semicolon")
        sections.append((number, label, statement))
        index += 1

    return sections


class C1Ordinal1SqlArtifactTests(unittest.TestCase):
    def test_frozen_empty_baseline_and_source_inventory_digests(self) -> None:
        baseline = (
            b'{"baseline_id":"c1-fresh-empty-sqlite-utf8-v1",'
            b'"database_encoding":"UTF-8","foreign_key_check":[],'
            b'"format_version":"clea-c1-empty-baseline-fingerprint/1",'
            b'"pragma_application_id":0,"pragma_user_version":0,'
            b'"quick_check":["ok"],"schema_objects":[]}'
        )
        self.assertEqual(len(baseline), 245)
        baseline_input = (
            b"CLEA-C1-EMPTY-BASELINE\\x00v1\\x00"
            + len(baseline).to_bytes(8, "big")
            + baseline
        )
        self.assertEqual(
            hashlib.sha256(baseline_input).hexdigest(),
            "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db",
        )

        empty_inventory = (
            b'{"format_version":"clea-legacy-source-inventory-jcs/1",'
            b'"source_objects":[]}'
        )
        self.assertEqual(len(empty_inventory), 75)
        self.assertEqual(
            hashlib.sha256(
                b"CLEA-LEGACY-SOURCE-INVENTORY\\x00v1\\x00" + empty_inventory
            ).hexdigest(),
            "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce",
        )

    def test_artifact_bytes_and_statement_catalogue_are_frozen(self) -> None:
        raw = SQL_PATH.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"))
        self.assertTrue(raw.endswith(b"\n"))
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED_ARTIFACT_SHA256)

        sections = load_statement_sections()
        self.assertEqual([item[0] for item in sections], list(range(1, 22)))
        self.assertEqual(len(sections), 21)
        self.assertEqual(
            sum(label.startswith("CREATE TABLE ") for _, label, _ in sections), 5
        )
        self.assertEqual(
            sum(label.startswith("CREATE TRIGGER ") for _, label, _ in sections),
            11,
        )

    def test_fixture_creator_fails_closed_without_exact_sqlite_runtime(self) -> None:
        script = ROOT / "scripts" / "migrations" / "create_c1_fresh_empty_fixture.py"
        with tempfile.TemporaryDirectory() as temporary_directory:
            fixture = Path(temporary_directory) / "must-not-be-created.sqlite"
            result = subprocess.run(
                [sys.executable, str(script), str(fixture)],
                check=False,
                capture_output=True,
                text=True,
            )
            if sqlite3.sqlite_version_info == (3, 37, 0):
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(fixture.exists())
            else:
                self.assertEqual(result.returncode, 2)
                self.assertIn("Exact SQLite 3.37.0 is required", result.stderr)
                self.assertFalse(fixture.exists())

    def test_all_sections_execute_atomically_on_disposable_database(self) -> None:
        sections = load_statement_sections()
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            connection.execute("BEGIN IMMEDIATE")

            params = {
                "lineage_id": "clea-c1-lineage-v1",
                "lineage_contract_version": "clea-migration-lineage/1",
                "manifest_format_version": "clea-migration-manifest-jcs/1",
                "manifest_digest_sha256": "1" * 64,
                "bootstrap_artifact_id": "c1_0001_lineage_bootstrap_v1",
                "baseline_id": "c1-fresh-empty-sqlite-utf8-v1",
                "pre_bootstrap_fingerprint_sha256": (
                    "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
                ),
                "post_bootstrap_fingerprint_sha256": "2" * 64,
                "created_at_utc": "2026-12-16T00:00:00.000Z",
                "inventory_digest_sha256": (\n                    "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"\n                ),
                "classified_at_utc": "2026-12-16T00:00:00.000Z",
                "transition_id": "00000000-0000-4000-8000-000000000001",
                "operation_id": "00000000-0000-4000-8000-000000000002",
                "occurred_at_utc": "2026-12-16T00:00:00.000Z",
                "artifact_id": "c1_0001_lineage_bootstrap_v1",
                "artifact_sha256": EXPECTED_ARTIFACT_SHA256,
                "pre_fingerprint_sha256": (
                    "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
                ),
                "post_fingerprint_sha256": "2" * 64,
                "applied_at_utc": "2026-12-16T00:00:00.000Z",
            }

            for number, _label, statement in sections:
                if number == 17:
                    connection.execute(statement, params)
                elif number in (18, 19, 20):
                    connection.execute(statement, params)
                else:
                    connection.execute(statement)

            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type='table' "
                    "AND name NOT LIKE 'sqlite_%'"
                )
            }
            self.assertEqual(
                tables,
                {
                    "c1_lineage_state",
                    "c1_migration_ledger",
                    "c1_source_inventory",
                    "c1_source_disposition",
                    "c1_source_disposition_history",
                },
            )

            triggers = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type='trigger'"
                )
            }
            self.assertEqual(triggers, EXPECTED_TRIGGER_NAMES)

            strict_tables = {
                row[1]
                for row in connection.execute("PRAGMA table_list")
                if row[0] == "main" and row[2] == "table" and row[5] == 1
            }
            self.assertEqual(strict_tables, tables)
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(connection.execute("PRAGMA quick_check").fetchall(), [("ok",)])
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM c1_migration_ledger").fetchone()[0],
                1,
            )
            self.assertEqual(
                connection.execute("SELECT COUNT(*) FROM c1_source_inventory").fetchone()[0],
                0,
            )
            self.assertEqual(
                connection.execute(
                    "SELECT disposition FROM c1_source_disposition WHERE state_id=1"
                ).fetchone()[0],
                "NO_LEGACY_SOURCE",
            )

            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "UPDATE c1_migration_ledger SET artifact_id='tampered' "
                    "WHERE lineage_id='clea-c1-lineage-v1' AND ordinal=1"
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM c1_source_disposition")
            connection.rollback()
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
