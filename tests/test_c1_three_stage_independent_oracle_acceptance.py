from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_ordinal1_runner import apply_ordinal1
from host.clea_host.infrastructure.c1_ordinal2_runner import apply_ordinal2
from host.clea_host.infrastructure.c1_ordinal3_runner import apply_ordinal3
from scripts.migrations.c1_independent_oracle import inspect_ordinal3_database
import test_c1_ordinal2_runner as ordinal2_support


SQL1 = ordinal2_support.SQL1
SQL2 = ordinal2_support.SQL2
SQL3 = ordinal2_support.SQL3
LINEAGE_ID = "clea-c1-lineage-v1"
ORDINAL1_ARTIFACT_ID = "c1_0001_lineage_bootstrap_v1"
ORDINAL2_ARTIFACT_ID = "c1_0002_core_schema_baseline_v1"
ORDINAL3_ARTIFACT_ID = "c1_0003_process_creation_observation_v1"
EMPTY_INVENTORY_SHA256 = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"
GENESIS_HASH = "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8"


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "Three-stage independent Oracle acceptance requires exact SQLite 3.37.0",
)
class ThreeStageIndependentOracleAcceptanceTests(unittest.TestCase):
    def _replay_and_expected(self, directory: str):
        manifest_bytes = ordinal2_support.Ordinal2RunnerAcceptanceTests()._build_manifest()
        database_path = Path(directory) / "three-stage-independent-oracle.sqlite"

        ordinal1 = apply_ordinal1(
            database_path,
            manifest_bytes=manifest_bytes,
            sql_artifact_bytes=SQL1,
            ordinal2_artifact_bytes=SQL2,
            ordinal3_artifact_bytes=SQL3,
            disposable_acceptance=True,
        )
        ordinal2 = apply_ordinal2(
            database_path,
            ordinal1_result=ordinal1,
            manifest_bytes=manifest_bytes,
            ordinal1_artifact_bytes=SQL1,
            sql_artifact_bytes=SQL2,
            ordinal3_artifact_bytes=SQL3,
            disposable_acceptance=True,
        )
        ordinal3 = apply_ordinal3(
            database_path,
            ordinal2_result=ordinal2,
            manifest_bytes=manifest_bytes,
            ordinal1_artifact_bytes=SQL1,
            ordinal2_artifact_bytes=SQL2,
            sql_artifact_bytes=SQL3,
            disposable_acceptance=True,
        )

        admission = ordinal1["ordinal1_admission"]
        ordinal2_fields = ordinal2["ordinal2_operational_fields"]
        ordinal3_fields = ordinal3["ordinal3_operational_fields"]
        timestamp1 = ordinal1["operation_timestamp_utc"]
        timestamp2 = ordinal2_fields["operation_timestamp_utc"]

        # Every expected value below is derived from the frozen Manifest,
        # immutable artifact identities, and the three runner operation records.
        # No value is queried from the target database to build expected evidence.
        expected = {
            "lineage_state_row": [
                1, LINEAGE_ID, "clea-migration-lineage/1",
                "clea-migration-manifest-jcs/1",
                ordinal1["manifest_digest_sha256"], ORDINAL1_ARTIFACT_ID,
                "c1-fresh-empty-sqlite-utf8-v1",
                admission["pre_fingerprint_sha256"],
                admission["post_fingerprint_sha256"], "ACTIVE", timestamp1,
            ],
            "source_disposition_row": [
                1, "NO_LEGACY_SOURCE", EMPTY_INVENTORY_SHA256,
                "c1-fresh-empty-sqlite-utf8-v1", timestamp1,
                "clea-source-disposition/1",
            ],
            "source_disposition_history_row": [
                ordinal1["transition_id"], None, "NO_LEGACY_SOURCE",
                EMPTY_INVENTORY_SHA256, "clea-source-disposition/1",
                ordinal1["operation_id"], timestamp1,
            ],
            "ledger_rows": [
                [
                    LINEAGE_ID, 1, ORDINAL1_ARTIFACT_ID, ordinal1["artifact_sha256"],
                    None, None, None, ordinal1["pre_fingerprint_sha256"],
                    ordinal1["post_fingerprint_sha256"], timestamp1,
                    ordinal1["manifest_digest_sha256"],
                ],
                [
                    LINEAGE_ID, 2, ORDINAL2_ARTIFACT_ID, ordinal2["artifact_sha256"],
                    1, ORDINAL1_ARTIFACT_ID, ordinal1["artifact_sha256"],
                    ordinal2_fields["pre_fingerprint_sha256"],
                    ordinal2_fields["post_fingerprint_sha256"], timestamp2,
                    ordinal2_fields["manifest_digest_sha256"],
                ],
                [
                    LINEAGE_ID, 3, ORDINAL3_ARTIFACT_ID, ordinal3_fields["artifact_sha256"],
                    2, ORDINAL2_ARTIFACT_ID, ordinal2["artifact_sha256"],
                    ordinal3_fields["pre_fingerprint_sha256"],
                    ordinal3_fields["post_fingerprint_sha256"],
                    ordinal3_fields["operation_timestamp_utc"],
                    ordinal3_fields["manifest_digest_sha256"],
                ],
            ],
            "installation_metadata_rows": [
                ["audit_hash_profile_range:0000000000000000001",
                 '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}', timestamp2],
                ["canonicalization_version", "clea-event-jcs-v1", timestamp2],
                ["database_created_at_utc", ordinal2["database_created_at_utc"], timestamp2],
                ["genesis_version", "clea-audit-genesis-v1", timestamp2],
                ["hash_algorithm_version", "clea-event-hash-v1", timestamp2],
                ["installation_id", ordinal2["installation_id"], timestamp2],
                ["last_event_hash", GENESIS_HASH, timestamp2],
                ["last_event_sequence", "0", timestamp2],
                ["schema_format_version", "c1/clea-c1-lineage-v1/2", timestamp2],
            ],
        }
        return database_path, ordinal3, expected

    def test_three_stage_replay_matches_independent_read_only_oracle(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, ordinal3, expected = self._replay_and_expected(directory)
            oracle = inspect_ordinal3_database(database_path, expected)
            independent_fingerprint = oracle["fingerprint_evidence"]["fingerprint_sha256"]
            self.assertTrue(oracle["complete_c1_fingerprint"])
            self.assertTrue(oracle["read_only"])
            self.assertTrue(oracle["transaction_snapshot"])
            self.assertEqual(
                independent_fingerprint, ordinal3["post_fingerprint_sha256"]
            )
            self.assertEqual(
                independent_fingerprint,
                ordinal3["phase_a_candidate"]["fingerprint_sha256"],
            )
            self.assertEqual(
                independent_fingerprint,
                ordinal3["phase_b_result"]["fingerprint_sha256"],
            )
            self.assertEqual(
                oracle["database_file_sha256_before"],
                oracle["database_file_sha256_after"],
            )

    def test_three_stage_oracle_rejects_tampered_independent_operation_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path, _ordinal3, expected = self._replay_and_expected(directory)
            tampered = json.loads(json.dumps(expected))
            tampered["source_disposition_history_row"][5] = "00000000-0000-4000-8000-000000000000"
            with self.assertRaisesRegex(RuntimeError, "disposition history evidence mismatch"):
                inspect_ordinal3_database(database_path, tampered)


if __name__ == "__main__":
    unittest.main()
