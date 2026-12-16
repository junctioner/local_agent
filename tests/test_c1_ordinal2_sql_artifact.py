from __future__ import annotations

import hashlib
import re
import sqlite3
import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_ordinal1_runner import parse_ordinal1_statements

ROOT = Path(__file__).resolve().parents[1]
ORDINAL1_SQL = ROOT / "migrations" / "c1" / "0001_lineage_bootstrap_v1.sql"
ORDINAL2_SQL = ROOT / "migrations" / "c1" / "0002_core_schema_baseline_v1.sql"

BEGIN = re.compile(r"-- CLEA-STATEMENT ([0-9]{3}) BEGIN: (.+)")
END = re.compile(r"-- CLEA-STATEMENT ([0-9]{3}) END")


def parse_ordinal2_statements(raw: bytes) -> list[tuple[int, str, str]]:
    if not raw or raw.startswith(b"\xef\xbb\xbf") or b"\r" in raw or not raw.endswith(b"\n"):
        raise ValueError("ordinal-2 artifact must be non-empty BOM-free LF bytes with final LF")
    source = raw.decode("ascii", errors="strict")
    lines = source.splitlines()
    sections: list[tuple[int, str, str]] = []
    index = 0
    while index < len(lines):
        match = BEGIN.fullmatch(lines[index])
        if match is None:
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise ValueError("malformed ordinal-2 statement marker")
            index += 1
            continue
        number, label = int(match.group(1)), match.group(2)
        if number != len(sections) + 1:
            raise ValueError("ordinal-2 statement markers must be consecutive and ordered")
        index += 1
        statement_lines = []
        while index < len(lines) and END.fullmatch(lines[index]) is None:
            if lines[index].startswith("-- CLEA-STATEMENT"):
                raise ValueError("nested or malformed ordinal-2 statement marker")
            statement_lines.append(lines[index])
            index += 1
        if index >= len(lines):
            raise ValueError(f"missing end marker for statement {number}")
        end = END.fullmatch(lines[index])
        if int(end.group(1)) != number:
            raise ValueError("ordinal-2 statement end marker mismatch")
        statement = "\n".join(statement_lines).strip()
        if not statement.endswith(";"):
            raise ValueError(f"statement {number} lacks a final semicolon")
        sections.append((number, label, statement))
        index += 1
    if len(sections) != 79:
        raise ValueError(f"expected exactly 79 statements, found {len(sections)}")
    return sections


class C1Ordinal2SqlArtifactTests(unittest.TestCase):
    def setUp(self):
        self.raw = ORDINAL2_SQL.read_bytes()
        self.sections = parse_ordinal2_statements(self.raw)

    def test_artifact_is_ascii_lf_and_has_exact_79_statement_catalog(self):
        self.assertTrue(self.raw.endswith(b"\n"))
        self.assertNotIn(b"\r", self.raw)
        self.assertEqual([item[0] for item in self.sections], list(range(1, 80)))
        self.assertEqual(len(self.sections[:21]), 21)
        self.assertEqual(len(self.sections[21:34]), 13)
        self.assertEqual(len(self.sections[34:68]), 34)
        self.assertEqual(len(self.sections[68:77]), 9)
        self.assertIn("c1_migration_ledger", self.sections[77][2])
        self.assertEqual(self.sections[78][2], "PRAGMA user_version=2;")
        self.assertTrue(all("executescript" not in statement.lower() for _, _, statement in self.sections))

    def test_artifact_raw_sha256_is_stable_for_review(self):
        digest = hashlib.sha256(self.raw).hexdigest()
        self.assertEqual(digest, "26c09f7377a4a45c214ccc9a16af6e865e24b87149adcf35c12af47b3c17fd8a")

    def test_full_ddl_and_seed_sequence_executes_on_sqlite_runtime(self):
        connection = sqlite3.connect(":memory:", isolation_level=None)
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            ordinal1 = parse_ordinal1_statements(ORDINAL1_SQL.read_bytes())
            connection.execute("BEGIN IMMEDIATE")
            for number, _label, statement in ordinal1[:16]:
                connection.execute(statement)
            connection.execute("PRAGMA user_version=1")
            for number, _label, statement in self.sections[:68]:
                connection.execute(statement)

            timestamp = "2026-12-16T00:00:00.000Z"
            values = {
                69: ("fixture-installation-id", timestamp),
                70: ("2026-12-16T00:00:00.000Z", timestamp),
                71: (timestamp,),
                72: (timestamp,),
                73: (timestamp,),
                74: (timestamp,),
                75: (timestamp,),
                76: (timestamp,),
                77: ("c1/clea-c1-lineage-v1/2", timestamp),
            }
            for number, _label, statement in self.sections[68:77]:
                connection.execute(statement, values[number])

            connection.execute(
                "INSERT INTO c1_lineage_state (state_id, lineage_id, lineage_contract_version, "
                "manifest_format_version, manifest_digest_sha256, bootstrap_artifact_id, "
                "baseline_id, pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, "
                "status, created_at_utc) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVE', ?)",
                (
                    "clea-c1-lineage-v1", "clea-migration-lineage/1",
                    "clea-migration-manifest-jcs/1", "e" * 64,
                    "c1_0001_lineage_bootstrap_v1", "c1-fresh-empty-sqlite-utf8-v1",
                    "f" * 64, "0" * 64, timestamp,
                ),
            )
            connection.execute(
                self.sections[77][2],
                (
                    "clea-c1-lineage-v1", 2, "c1_0002_core_schema_baseline_v1",
                    "a" * 64, 1, "c1_0001_lineage_bootstrap_v1", "b" * 64,
                    "c" * 64, "d" * 64, timestamp, "e" * 64,
                ),
            )
            connection.execute(self.sections[78][2])

            table_rows = connection.execute(
                "SELECT name, strict FROM pragma_table_list "
                "WHERE schema='main' AND type='table' AND name NOT LIKE 'sqlite_%' "
                "ORDER BY name"
            ).fetchall()
            ordinal2_tables = {
                "installation_metadata", "tasks", "task_revisions", "task_conflicts",
                "authorization_requests", "risk_notice_snapshots", "confirmation_views",
                "capability_tokens", "execution_attempts", "idempotency_keys",
                "audit_transactions", "audit_events", "results", "evidence",
                "task_state_projection", "authorization_state_projection",
                "attempt_state_projection", "result_state_projection",
                "evidence_state_projection", "recovery_sessions", "recovery_observations",
            }
            self.assertTrue(ordinal2_tables.issubset({row[0] for row in table_rows}))
            for name, strict in table_rows:
                if name in ordinal2_tables:
                    self.assertEqual(strict, 1, name)

            explicit_indexes = connection.execute(
                "SELECT name FROM sqlite_schema WHERE type='index' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            self.assertEqual(len(explicit_indexes), 13)
            triggers = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_schema WHERE type='trigger' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            }
            ordinal2_trigger_names = {
                re.search(r"CREATE TRIGGER\\s+([A-Za-z0-9_]+)", statement, re.IGNORECASE).group(1)
                for _, _, statement in self.sections[34:68]
            }
            self.assertEqual(len(ordinal2_trigger_names), 34)
            self.assertTrue(ordinal2_trigger_names.issubset(triggers))
            self.assertEqual(len(triggers), 45)  # 11 ordinal-1 + 34 ordinal-2
            metadata = connection.execute(
                "SELECT key, value FROM installation_metadata ORDER BY key"
            ).fetchall()
            self.assertEqual(len(metadata), 9)
            self.assertEqual(
                dict(metadata)["last_event_hash"],
                "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
            )
            self.assertEqual(
                dict(metadata)["audit_hash_profile_range:0000000000000000001"],
                '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
            )
            for table in sorted(ordinal2_tables - {"installation_metadata"}):
                count = connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
                self.assertEqual(count, 0, table)
            self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(connection.execute("PRAGMA quick_check").fetchall(), [("ok",)])
            connection.rollback()
        finally:
            connection.close()

    def test_hash_profile_and_metadata_delete_guards_are_enforced(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("PRAGMA foreign_keys=ON")
            ordinal1 = parse_ordinal1_statements(ORDINAL1_SQL.read_bytes())
            for _, _, statement in ordinal1[:16]:
                connection.execute(statement)
            for _, _, statement in self.sections[:68]:
                connection.execute(statement)
            timestamp = "2026-12-16T00:00:00.000Z"
            for number, _label, statement in self.sections[68:77]:
                value = {
                    69: ("fixture-installation-id", timestamp),
                    70: ("2026-12-16T00:00:00.000Z", timestamp), 71: (timestamp,), 72: (timestamp,),
                    73: (timestamp,), 74: (timestamp,), 75: (timestamp,),
                    76: (timestamp,), 77: ("c1/clea-c1-lineage-v1/2", timestamp),
                }[number]
                connection.execute(statement, value)
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute(
                    "UPDATE installation_metadata SET value='{}' "
                    "WHERE key='audit_hash_profile_range:0000000000000000001'"
                )
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("DELETE FROM installation_metadata")
            connection.execute(
                "UPDATE installation_metadata SET value='1' WHERE key='last_event_sequence'"
            )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
