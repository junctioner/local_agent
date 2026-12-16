from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import rfc8785

from host.clea_host.infrastructure.c1_manifest import (
    BASELINE_FINGERPRINT_SHA256,
    LINEAGE_ID,
)
from host.clea_host.infrastructure.c1_ordinal1_runner import apply_ordinal1
from host.clea_host.infrastructure.c1_ordinal2_runner import (
    Ordinal2Rejected,
    apply_ordinal2,
)
from host.clea_host.infrastructure.c1_semantic_fingerprint_sqlite import (
    ORDINAL_1_ARTIFACT_ID,
    ORDINAL_1_ARTIFACT_SHA256,
    ORDINAL_2_ARTIFACT_ID,
    ORDINAL_2_ARTIFACT_SHA256,
    fingerprint_ordinal2_post_candidate,
    fingerprint_ordinal3_post_candidate,
    fingerprint_ordinal3_post_committed,
    ORDINAL_3_ARTIFACT_ID,
)
from host.clea_host.infrastructure.c1_sql_artifact import parse_statement_artifact
from test_c1_manifest import manifest_object
from test_c1_semantic_fingerprint_sqlite import (
    C1Ordinal1FingerprintCollectorTests,
    FIXTURE_INSTALLATION_ID,
    FIXTURE_OPERATION_TIMESTAMP_UTC,
)


ROOT = Path(__file__).resolve().parents[1]
SQL1 = (ROOT / "migrations" / "c1" / "0001_lineage_bootstrap_v1.sql").read_bytes()
SQL2 = (ROOT / "migrations" / "c1" / "0002_core_schema_baseline_v1.sql").read_bytes()
SQL3 = (ROOT / "migrations" / "c1" / "0003_process_creation_observation_v1.sql").read_bytes()
ORDINAL_3_ARTIFACT_SHA256 = hashlib.sha256(SQL3).hexdigest()


@unittest.skipUnless(
    sqlite3.sqlite_version_info == (3, 37, 0),
    "End-to-end ordinal-2 runner acceptance requires exact SQLite 3.37.0",
)
class Ordinal2RunnerAcceptanceTests(unittest.TestCase):
    def _build_manifest(self) -> bytes:
        scratch, ordinal1_admission = C1Ordinal1FingerprintCollectorTests()._database()
        installation_id = FIXTURE_INSTALLATION_ID
        database_created_at_utc = FIXTURE_OPERATION_TIMESTAMP_UTC
        sections = parse_statement_artifact(
            SQL2, expected_count=79, marker_width=3, artifact_label="ordinal-2-test-fixture"
        )
        bindings = {
            69: (installation_id, database_created_at_utc),
            70: (database_created_at_utc, database_created_at_utc),
            71: (database_created_at_utc,),
            72: (database_created_at_utc,),
            73: (database_created_at_utc,),
            74: (database_created_at_utc,),
            75: (database_created_at_utc,),
            76: (database_created_at_utc,),
            77: (f"c1/{LINEAGE_ID}/2", database_created_at_utc),
        }
        pending = {
            "lineage_id": LINEAGE_ID,
            "ordinal": 2,
            "artifact_id": ORDINAL_2_ARTIFACT_ID,
            "artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
            "predecessor_ordinal": 1,
            "predecessor_artifact_id": ORDINAL_1_ARTIFACT_ID,
            "predecessor_artifact_sha256": ORDINAL_1_ARTIFACT_SHA256,
        }
        try:
            scratch.execute("BEGIN IMMEDIATE")
            for number, _label, statement in sections:
                if number > 77:
                    break
                scratch.execute(statement, bindings[number]) if number in bindings else scratch.execute(statement)
            candidate = fingerprint_ordinal2_post_candidate(
                scratch,
                pending_ledger_projection=pending,
                expected_final_user_version=2,
                expected_installation_id=installation_id,
                expected_database_created_at_utc=database_created_at_utc,
            )
            ordinal2_timestamp = FIXTURE_OPERATION_TIMESTAMP_UTC
            scratch.execute(sections[77][2], (
                LINEAGE_ID, 2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
                1, ORDINAL_1_ARTIFACT_ID, ORDINAL_1_ARTIFACT_SHA256,
                ordinal1_admission.fingerprint_sha256, candidate["fingerprint_sha256"],
                ordinal2_timestamp, "0" * 64,
            ))
            scratch.execute(sections[78][2])
            ordinal3_sections = parse_statement_artifact(
                SQL3, expected_count=9, marker_width=3,
                artifact_label="ordinal-3-test-fixture",
            )
            for number, _label, statement in ordinal3_sections:
                if number > 7:
                    break
                scratch.execute(statement)
            pending_ordinal3 = {
                "lineage_id": LINEAGE_ID,
                "ordinal": 3,
                "artifact_id": ORDINAL_3_ARTIFACT_ID,
                "artifact_sha256": ORDINAL_3_ARTIFACT_SHA256,
                "predecessor_ordinal": 2,
                "predecessor_artifact_id": ORDINAL_2_ARTIFACT_ID,
                "predecessor_artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
            }
            candidate3 = fingerprint_ordinal3_post_candidate(
                scratch,
                pending_ledger_projection=pending_ordinal3,
                expected_ordinal3_artifact_sha256=ORDINAL_3_ARTIFACT_SHA256,
                expected_installation_id=installation_id,
                expected_database_created_at_utc=database_created_at_utc,
            )
        finally:
            try:
                scratch.rollback()
            except sqlite3.Error:
                pass
            scratch.close()

        value = manifest_object()
        artifacts = value["artifacts"]
        hashes = [
            hashlib.sha256(SQL1).hexdigest(),
            hashlib.sha256(SQL2).hexdigest(),
            hashlib.sha256(SQL3).hexdigest(),
        ]
        for index, artifact in enumerate(artifacts):
            artifact["artifact_sha256"] = hashes[index]
        ordinal1_post = ordinal1_admission.fingerprint_sha256
        ordinal2_post = candidate["fingerprint_sha256"]
        artifacts[0]["pre_fingerprint_sha256"] = BASELINE_FINGERPRINT_SHA256
        artifacts[0]["post_fingerprint_sha256"] = ordinal1_post
        artifacts[1]["predecessor_artifact_sha256"] = hashes[0]
        artifacts[1]["pre_fingerprint_sha256"] = ordinal1_post
        artifacts[1]["post_fingerprint_sha256"] = ordinal2_post
        artifacts[2]["predecessor_artifact_sha256"] = hashes[1]
        artifacts[2]["pre_fingerprint_sha256"] = ordinal2_post
        artifacts[2]["post_fingerprint_sha256"] = candidate3["fingerprint_sha256"]
        return rfc8785.dumps(value)

    def test_executes_ordinal1_then_ordinal2_and_reconciles_phase_b(self):
        manifest_bytes = self._build_manifest()
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "clea.sqlite"
            ordinal1_result = apply_ordinal1(
                database_path,
                manifest_bytes=manifest_bytes,
                sql_artifact_bytes=SQL1,
                ordinal2_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3,
                disposable_acceptance=True,
            )
            result = apply_ordinal2(
                database_path,
                ordinal1_result=ordinal1_result,
                manifest_bytes=manifest_bytes,
                ordinal1_artifact_bytes=SQL1,
                sql_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3,
                disposable_acceptance=True,
            )
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(
                result["post_fingerprint_sha256"],
                result["phase_a_candidate"]["fingerprint_sha256"],
            )
            self.assertEqual(result["commit_outcome"], "positive_acknowledgement")
            self.assertEqual(
                result["ordinal2_operational_fields"]["post_fingerprint_sha256"],
                result["post_fingerprint_sha256"],
            )
            self.assertEqual(
                result["ordinal1_admission"]["manifest_digest_sha256"],
                result["ordinal1_manifest_digest_sha256"],
            )
            self.assertEqual(len(result["installation_id"]), 36)
            self.assertEqual(result["phase_b_result"]["envelope"]["scope"], "ORDINAL_2_POST")
            connection = sqlite3.connect(database_path)
            try:
                self.assertEqual(connection.execute("PRAGMA user_version").fetchone()[0], 2)
                self.assertEqual(
                    connection.execute("SELECT count(*) FROM c1_migration_ledger").fetchone()[0],
                    2,
                )
                metadata = dict(connection.execute(
                    "SELECT key, value FROM installation_metadata"
                ).fetchall())
                self.assertEqual(metadata["installation_id"], result["installation_id"])
                self.assertEqual(
                    metadata["database_created_at_utc"],
                    result["database_created_at_utc"],
                )
            finally:
                connection.close()

    def test_executes_ordinal3_sql_and_reconciles_fresh_readonly_phase_b(self):
        manifest_bytes = self._build_manifest()
        manifest = json.loads(manifest_bytes.decode("utf-8"))
        expected_ordinal3_post = manifest["artifacts"][2]["post_fingerprint_sha256"]
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "clea.sqlite"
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
            operation_timestamp = FIXTURE_OPERATION_TIMESTAMP_UTC
            pending = {
                "lineage_id": LINEAGE_ID,
                "ordinal": 3,
                "artifact_id": ORDINAL_3_ARTIFACT_ID,
                "artifact_sha256": ORDINAL_3_ARTIFACT_SHA256,
                "predecessor_ordinal": 2,
                "predecessor_artifact_id": ORDINAL_2_ARTIFACT_ID,
                "predecessor_artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
            }
            connection = sqlite3.connect(database_path, isolation_level=None)
            try:
                connection.execute("PRAGMA foreign_keys=ON")
                self.assertEqual(connection.execute("PRAGMA foreign_keys").fetchone()[0], 1)
                connection.execute("BEGIN IMMEDIATE")
                sections = parse_statement_artifact(
                    SQL3, expected_count=9, marker_width=3,
                    artifact_label="ordinal-3-end-to-end-fixture",
                )
                for number, _label, statement in sections:
                    if number > 7:
                        break
                    connection.execute(statement)
                phase_a = fingerprint_ordinal3_post_candidate(
                    connection,
                    pending_ledger_projection=pending,
                    expected_ordinal3_artifact_sha256=ORDINAL_3_ARTIFACT_SHA256,
                    expected_installation_id=ordinal2_result["installation_id"],
                    expected_database_created_at_utc=ordinal2_result["database_created_at_utc"],
                )
                self.assertEqual(phase_a["fingerprint_sha256"], expected_ordinal3_post)
                self.assertEqual(phase_a["envelope"]["scope"], "ORDINAL_3_POST")
                connection.execute(sections[7][2], (
                    LINEAGE_ID, 3, ORDINAL_3_ARTIFACT_ID, ORDINAL_3_ARTIFACT_SHA256,
                    2, ORDINAL_2_ARTIFACT_ID, ORDINAL_2_ARTIFACT_SHA256,
                    ordinal2_result["post_fingerprint_sha256"],
                    phase_a["fingerprint_sha256"],
                    operation_timestamp,
                    ordinal2_result["manifest_digest_sha256"],
                ))
                connection.execute(sections[8][2])
                connection.commit()
            except Exception:
                if connection.in_transaction:
                    connection.rollback()
                raise
            finally:
                connection.close()

            readonly = sqlite3.connect(
                f"{database_path.resolve().as_uri()}?mode=ro", uri=True
            )
            try:
                readonly.execute("PRAGMA query_only=ON")
                readonly.execute("BEGIN")
                phase_b = fingerprint_ordinal3_post_committed(
                    readonly,
                    phase_a_candidate=phase_a,
                    ordinal1_operational_fields=ordinal2_result["ordinal1_admission"],
                    ordinal2_operational_fields=ordinal2_result["ordinal2_operational_fields"],
                    ordinal3_operational_fields={
                        "pre_fingerprint_sha256": ordinal2_result["post_fingerprint_sha256"],
                        "post_fingerprint_sha256": phase_a["fingerprint_sha256"],
                        "manifest_digest_sha256": ordinal2_result["manifest_digest_sha256"],
                        "operation_timestamp_utc": operation_timestamp,
                    },
                    admitted_ordinal1_manifest_digest_sha256=ordinal2_result["ordinal1_manifest_digest_sha256"],
                    admitted_ordinal1_operation_timestamp_utc=ordinal2_result["ordinal1_operation_timestamp_utc"],
                    admitted_ordinal2_manifest_digest_sha256=ordinal2_result["manifest_digest_sha256"],
                    admitted_ordinal2_operation_timestamp_utc=ordinal2_result["ordinal2_operational_fields"]["operation_timestamp_utc"],
                    admitted_ordinal3_artifact_sha256=ORDINAL_3_ARTIFACT_SHA256,
                    admitted_final_manifest_digest_sha256=ordinal2_result["manifest_digest_sha256"],
                    admitted_operation_timestamp_utc=operation_timestamp,
                    admitted_installation_id=ordinal2_result["installation_id"],
                    admitted_database_created_at_utc=ordinal2_result["database_created_at_utc"],
                )
                self.assertEqual(phase_b["fingerprint_sha256"], expected_ordinal3_post)
                self.assertEqual(phase_b["fingerprint_sha256"], phase_a["fingerprint_sha256"])
                self.assertEqual(readonly.execute("PRAGMA user_version").fetchone()[0], 3)
                self.assertEqual(
                    readonly.execute("SELECT count(*) FROM c1_migration_ledger").fetchone()[0],
                    3,
                )
                from scripts.migrations.c1_independent_oracle import (
                    fingerprint_ordinal3_independent,
                )
                ordinal1_op = ordinal2_result["ordinal1_operation_timestamp_utc"]
                ordinal2_op = ordinal2_result["ordinal2_operational_fields"]["operation_timestamp_utc"]
                manifest_digest = ordinal2_result["manifest_digest_sha256"]
                empty_inventory = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"
                ordinal1_descriptor, ordinal2_descriptor, ordinal3_descriptor = manifest["artifacts"]
                expected = {
                    "lineage_state_row": (
                        1, LINEAGE_ID, "clea-migration-lineage/1",
                        "clea-migration-manifest-jcs/1", manifest_digest,
                        ORDINAL_1_ARTIFACT_ID, "c1-fresh-empty-sqlite-utf8-v1",
                        BASELINE_FINGERPRINT_SHA256,
                        ordinal1_descriptor["post_fingerprint_sha256"],
                        "ACTIVE", ordinal1_op,
                    ),
                    "source_disposition_row": (
                        1, "NO_LEGACY_SOURCE", empty_inventory,
                        "c1-fresh-empty-sqlite-utf8-v1", ordinal1_op,
                        "clea-source-disposition/1",
                    ),
                    "source_disposition_history_row": (
                        ordinal1_result["transition_id"], None, "NO_LEGACY_SOURCE",
                        empty_inventory, "clea-source-disposition/1",
                        ordinal1_result["operation_id"], ordinal1_op,
                    ),
                    "ledger_rows": [
                        (
                            LINEAGE_ID, 1, ordinal1_descriptor["artifact_id"],
                            ordinal1_descriptor["artifact_sha256"], None, None, None,
                            ordinal1_descriptor["pre_fingerprint_sha256"],
                            ordinal1_descriptor["post_fingerprint_sha256"],
                            ordinal1_op, manifest_digest,
                        ),
                        (
                            LINEAGE_ID, 2, ordinal2_descriptor["artifact_id"],
                            ordinal2_descriptor["artifact_sha256"], 1,
                            ordinal1_descriptor["artifact_id"],
                            ordinal1_descriptor["artifact_sha256"],
                            ordinal2_result["ordinal2_operational_fields"]["pre_fingerprint_sha256"],
                            ordinal2_result["ordinal2_operational_fields"]["post_fingerprint_sha256"],
                            ordinal2_op, manifest_digest,
                        ),
                        (
                            LINEAGE_ID, 3, ordinal3_descriptor["artifact_id"],
                            ordinal3_descriptor["artifact_sha256"], 2,
                            ordinal2_descriptor["artifact_id"],
                            ordinal2_descriptor["artifact_sha256"],
                            ordinal2_result["post_fingerprint_sha256"],
                            phase_a["fingerprint_sha256"],
                            operation_timestamp, manifest_digest,
                        ),
                    ],
                    "installation_metadata_rows": [
                        ("audit_hash_profile_range:0000000000000000001",
                         '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
                         ordinal2_result["database_created_at_utc"]),
                        ("canonicalization_version", "clea-event-jcs-v1",
                         ordinal2_result["database_created_at_utc"]),
                        ("database_created_at_utc", ordinal2_result["database_created_at_utc"],
                         ordinal2_result["database_created_at_utc"]),
                        ("genesis_version", "clea-audit-genesis-v1",
                         ordinal2_result["database_created_at_utc"]),
                        ("hash_algorithm_version", "clea-event-hash-v1",
                         ordinal2_result["database_created_at_utc"]),
                        ("installation_id", ordinal2_result["installation_id"],
                         ordinal2_result["database_created_at_utc"]),
                        ("last_event_hash", "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
                         ordinal2_result["database_created_at_utc"]),
                        ("last_event_sequence", "0", ordinal2_result["database_created_at_utc"]),
                        ("schema_format_version", "c1/clea-c1-lineage-v1/2",
                         ordinal2_result["database_created_at_utc"]),
                    ],
                }
                oracle = fingerprint_ordinal3_independent(readonly, expected)
                oracle_component_digests = {
                    "schema_inventory_sha256": oracle["components"]["schema_inventory"]["digest"].hex(),
                    "source_inventory_sha256": oracle["components"]["source_inventory"]["digest"].hex(),
                    "active_inventory_sha256": oracle["components"]["active_inventory"]["digest"].hex(),
                    "metadata_inventory_sha256": oracle["components"]["metadata_inventory"]["digest"].hex(),
                    "ledger_projection_sha256": oracle["components"]["ledger_projection"]["digest"].hex(),
                }
                for component_name, oracle_digest in oracle_component_digests.items():
                    self.assertEqual(
                        oracle_digest,
                        phase_a["component_digests"][component_name],
                        msg=f"Independent Oracle component mismatch: {component_name}",
                    )
                self.assertEqual(
                    oracle["canonical_envelope_bytes"],
                    phase_a["canonical_envelope_bytes"],
                    msg="Independent Oracle canonical envelope mismatch",
                )
                self.assertEqual(
                    oracle["fingerprint_sha256"], phase_b["fingerprint_sha256"]
                )
            finally:
                readonly.close()

    def test_production_migration_remains_disabled(self):
        with self.assertRaisesRegex(Ordinal2Rejected, "Production migration is disabled"):
            apply_ordinal2(
                "not-created.sqlite",
                ordinal1_result={},
                manifest_bytes=b"",
                ordinal1_artifact_bytes=SQL1,
                sql_artifact_bytes=SQL2,
                ordinal3_artifact_bytes=SQL3,
                disposable_acceptance=False,
            )


if __name__ == "__main__":
    unittest.main()
