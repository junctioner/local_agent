from __future__ import annotations

import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_sql_artifact import (
    SqlArtifactRejected,
    parse_statement_artifact,
)


ROOT = Path(__file__).resolve().parents[1]
ORDINAL3 = ROOT / "migrations" / "c1" / "0003_process_creation_observation_v1.sql"


class SqlArtifactParserTests(unittest.TestCase):
    def test_parses_the_frozen_ordinal3_artifact(self):
        raw = ORDINAL3.read_bytes()
        sections = parse_statement_artifact(
            raw, expected_count=9, marker_width=3, artifact_label="ordinal-3"
        )
        self.assertEqual([item[0] for item in sections], list(range(1, 10)))
        self.assertEqual(sections[0][1], "CREATE TABLE process_creation_observation_state")
        self.assertIn("BEGIN IMMEDIATE", raw.decode("ascii").split("Execution contract:", 1)[1].split("--", 1)[0])

    def test_rejects_bom_crlf_missing_final_lf_and_non_ascii(self):
        valid = b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\nSELECT 1;\\n-- CLEA-STATEMENT 001 END\\n"
        for raw in (
            b"\\xef\\xbb\\xbf" + valid,
            valid.replace(b"\\n", b"\\r\\n"),
            valid[:-1],
            valid.replace(b"SELECT", "SÉLECT".encode("utf-8")),
        ):
            with self.subTest(raw=raw[:20]):
                with self.assertRaises(SqlArtifactRejected):
                    parse_statement_artifact(raw, expected_count=1)

    def test_rejects_nonconsecutive_or_mismatched_markers(self):
        cases = (
            b"-- CLEA-STATEMENT 002 BEGIN: SAMPLE\\nSELECT 1;\\n-- CLEA-STATEMENT 002 END\\n",
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\nSELECT 1;\\n-- CLEA-STATEMENT 002 END\\n",
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\nSELECT 1;\\n-- CLEA-STATEMENT 001 END\\n-- CLEA-STATEMENT 003 BEGIN: NEXT\\nSELECT 2;\\n-- CLEA-STATEMENT 003 END\\n",
        )
        for raw in cases:
            with self.subTest(raw=raw):
                with self.assertRaises(SqlArtifactRejected):
                    parse_statement_artifact(raw, expected_count=1)

    def test_rejects_nested_malformed_or_empty_statements(self):
        cases = (
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\n-- CLEA-STATEMENT 002 BEGIN: NESTED\\nSELECT 1;\\n-- CLEA-STATEMENT 001 END\\n",
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\nSELECT 1;\\n-- CLEA-STATEMENT 001 END extra\\n",
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\n  \\n-- CLEA-STATEMENT 001 END\\n",
            b"-- CLEA-STATEMENT 001 BEGIN: SAMPLE\\nSELECT 1\\n-- CLEA-STATEMENT 001 END\\n",
        )
        for raw in cases:
            with self.subTest(raw=raw):
                with self.assertRaises(SqlArtifactRejected):
                    parse_statement_artifact(raw, expected_count=1)


if __name__ == "__main__":
    unittest.main()
