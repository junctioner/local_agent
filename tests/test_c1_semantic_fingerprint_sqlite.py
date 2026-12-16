from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from host.clea_host.infrastructure.c1_semantic_fingerprint_sqlite import (
    FingerprintRejected,
    fingerprint_ordinal1_pre,
    _column_inventory_sha256,
    _counted,
    _record_rows,
    _table_data_digest,
    _digest,
    frame,
    u64be,
    row,
    GROUP_COLUMNS,
    build_ordinal2_pending_ledger_projection,
    ordinal2_candidate_metadata_inventory,
    ordinal2_candidate_schema_and_active_inventory,
    fingerprint_ordinal2_post_candidate,
    fingerprint_ordinal2_post_committed,
    ORDINAL_2_PENDING_PROJECTION_FIELDS,
    ORDINAL_2_ARTIFACT_ID,
    ORDINAL_2_ARTIFACT_SHA256,
    ordinal3_candidate_schema_and_active_inventory,
    ORDINAL_3_APPLICATION_TABLES,
    ORDINAL_3_ACTIVE_TABLES,
    ORDINAL_3_EXPLICIT_INDEXES,
    ORDINAL_3_TRIGGERS,
    ORDINAL_3_METADATA_TABLES,
    EXPECTED_TRIGGERS,
    build_ordinal3_pending_ledger_projection,
    fingerprint_ordinal3_post_candidate,
    fingerprint_ordinal3_post_committed,
    ORDINAL_3_ARTIFACT_ID,
    ORDINAL_3_PENDING_PROJECTION_FIELDS,
)
from test_c1_ordinal1_sql_artifact import load_statement_sections, EXPECTED_ARTIFACT_SHA256
from test_c1_ordinal2_sql_artifact import parse_ordinal2_statements, ORDINAL2_SQL

FIXTURE_INSTALLATION_ID = "00000000-0000-4000-8000-000000000001"
FIXTURE_OPERATION_TIMESTAMP_UTC = "2026-12-16T00:00:00.000Z"


class C1ColumnInventoryDigestTests(unittest.TestCase):
    def test_column_inventory_digest_is_raw_sha256_of_counted_ordered_records(self) -> None:
        columns = [(0, "id", "INTEGER", 1, None, 1, 0), (1, "label", "TEXT", 0, "'x'", 0, 0)]
        records = _record_rows(GROUP_COLUMNS["table_xinfo"], columns)
        expected = hashlib.sha256(_counted(records)).hexdigest()
        self.assertEqual(_column_inventory_sha256(columns), expected)

    def test_column_inventory_digest_binds_order_and_metadata(self) -> None:
        columns = [(0, "id", "INTEGER", 1, None, 1, 0), (1, "label", "TEXT", 0, None, 0, 0)]
        baseline = _column_inventory_sha256(columns)
        self.assertNotEqual(_column_inventory_sha256(list(reversed(columns))), baseline)
        changed = list(columns)
        changed[1] = (1, "label", "BLOB", 0, None, 0, 0)
        self.assertNotEqual(_column_inventory_sha256(changed), baseline)



class C1Ordinal2PendingLedgerProjectionTests(unittest.TestCase):
    def _connection(self):
        connection, _ = C1Ordinal1FingerprintCollectorTests()._database()
        return connection

    def _pending(self):
        return {
            "lineage_id": "clea-c1-lineage-v1",
            "ordinal": 2,
            "artifact_id": ORDINAL_2_ARTIFACT_ID,
            "artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
            "predecessor_ordinal": 1,
            "predecessor_artifact_id": "c1_0001_lineage_bootstrap_v1",
            "predecessor_artifact_sha256": "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
        }

    def test_explicit_pending_projection_is_appended_to_actual_ordinal1_row(self):
        connection = self._connection()
        try:
            result = build_ordinal2_pending_ledger_projection(
                connection, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
            )
            self.assertEqual(len(result["ledger_rows"]), 2)
            self.assertEqual(result["ledger_rows"][1], [
                self._pending()[name] for name in ORDINAL_2_PENDING_PROJECTION_FIELDS
            ])
            self.assertEqual(result["physical_user_version"], "1")
            self.assertEqual(result["expected_final_user_version"], "2")
        finally:
            connection.close()

    def test_each_pending_identity_field_is_binding(self):
        for field in ORDINAL_2_PENDING_PROJECTION_FIELDS:
            with self.subTest(field=field):
                connection = self._connection()
                pending = self._pending()
                pending[field] = "tampered" if field not in {"ordinal", "predecessor_ordinal"} else 9
                try:
                    with self.assertRaises(FingerprintRejected):
                        build_ordinal2_pending_ledger_projection(
                            connection, pending_ledger_projection=pending,
                            expected_final_user_version=2,
                        )
                finally:
                    connection.close()

    def test_each_pending_identity_field_changes_metadata_and_final_digest(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            candidate = fingerprint_ordinal2_post_candidate(
                connection, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=FIXTURE_INSTALLATION_ID,
                expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
            )
            baseline_metadata = candidate["metadata_inventory"]
            baseline_rows = baseline_metadata["candidate_ledger_rows"]

            def recompute(rows):
                ledger_count, ledger_digest = _table_data_digest(row(values) for values in rows)
                pairs = []
                for table_name in baseline_metadata["metadata_tables"]:
                    name_bytes = table_name.encode("utf-8")
                    count = (
                        ledger_count if table_name == "c1_migration_ledger"
                        else int(baseline_metadata["row_counts"][table_name])
                    )
                    component_digest = (
                        ledger_digest
                        if table_name == "c1_migration_ledger"
                        else bytes.fromhex(baseline_metadata["component_table_digests"][table_name])
                    )
                    pairs.append((
                        name_bytes,
                        frame(name_bytes) + u64be(count) + component_digest,
                    ))
                metadata_digest = _digest(
                    "CLEA-SQLITE-METADATA-INVENTORY",
                    _counted(item[1] for item in sorted(pairs, key=lambda item: item[0])),
                )
                envelope = dict(candidate["envelope"])
                envelope["metadata_inventory_sha256"] = metadata_digest.hex()
                canonical = __import__("rfc8785").dumps(envelope)
                final_digest = _digest("CLEA-SQLITE-SEMANTIC-FINGERPRINT", canonical)
                return ledger_digest.hex(), metadata_digest.hex(), final_digest.hex()

            baseline = recompute(baseline_rows)
            for index, field in enumerate(ORDINAL_2_PENDING_PROJECTION_FIELDS):
                with self.subTest(field=field):
                    changed_rows = [list(values) for values in baseline_rows]
                    changed = changed_rows[1][index]
                    changed_rows[1][index] = (
                        changed + 1 if type(changed) is int else changed + "-changed"
                    )
                    changed_digests = recompute(changed_rows)
                    self.assertNotEqual(changed_digests[0], baseline[0])
                    self.assertNotEqual(changed_digests[1], baseline[1])
                    self.assertNotEqual(changed_digests[2], baseline[2])
        finally:
            connection.close()

    def _ordinal2_phase_a_connection(
        self, installation_id=FIXTURE_INSTALLATION_ID,
        timestamp=FIXTURE_OPERATION_TIMESTAMP_UTC,
    ):
        connection, _expected = C1Ordinal1FingerprintCollectorTests()._database()
        sections = parse_ordinal2_statements(ORDINAL2_SQL.read_bytes())
        for number, _label, statement in sections[:68]:
            connection.execute(statement)
        values = {
            69: (installation_id, timestamp),
            70: (timestamp, timestamp),
            71: (timestamp,), 72: (timestamp,), 73: (timestamp,),
            74: (timestamp,), 75: (timestamp,), 76: (timestamp,),
            77: ("c1/clea-c1-lineage-v1/2", timestamp),
        }
        for number, _label, statement in sections[68:77]:
            connection.execute(statement, values[number])
        return connection

    def test_candidate_metadata_inventory_uses_pending_ordinal2_row_and_six_tables(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            result = ordinal2_candidate_metadata_inventory(
                connection, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=FIXTURE_INSTALLATION_ID,
                expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
            )
            self.assertEqual(result["physical_user_version"], "1")
            self.assertEqual(result["expected_final_user_version"], "2")
            self.assertEqual(result["row_counts"]["c1_migration_ledger"], "2")
            self.assertEqual(result["row_counts"]["installation_metadata"], "9")
            self.assertEqual(len(result["metadata_tables"]), 6)
            self.assertEqual(len(result["metadata_inventory_sha256"]), 64)
            self.assertEqual(result["ledger_projection_sha256"],
                             result["component_table_digests"]["c1_migration_ledger"])
        finally:
            connection.close()

    def test_ordinal2_schema_and_active_inventory_covers_exact_objects_and_empty_tables(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            result = ordinal2_candidate_schema_and_active_inventory(connection)
            self.assertEqual(result["application_table_count"], "26")
            self.assertEqual(result["trigger_count"], "45")
            self.assertEqual(result["explicit_index_count"], "13")
            self.assertEqual(result["active_business_table_count_decimal"], "20")
            self.assertEqual(len(result["active_table_row_counts"]), 20)
            self.assertTrue(all(value == "0" for value in result["active_table_row_counts"].values()))
            self.assertEqual(len(result["schema_inventory_sha256"]), 64)
            self.assertEqual(len(result["active_inventory_sha256"]), 64)
        finally:
            connection.close()

    def test_complete_ordinal2_post_candidate_builds_exact_jcs_envelope(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            result = fingerprint_ordinal2_post_candidate(
                connection, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=FIXTURE_INSTALLATION_ID,
                expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
            )
            self.assertEqual(set(result["envelope"]), {
                "active_inventory_sha256", "database_encoding", "envelope_version",
                "integrity_results", "ledger_projection_sha256", "lineage_id",
                "metadata_inventory_sha256", "ordinal_decimal", "profile_id",
                "schema_inventory_sha256", "scope", "source_disposition",
                "source_inventory_sha256", "user_version_decimal",
                "active_business_table_count_decimal",
            })
            self.assertEqual(result["envelope"]["scope"], "ORDINAL_2_POST")
            self.assertEqual(result["envelope"]["ordinal_decimal"], "2")
            self.assertEqual(result["envelope"]["user_version_decimal"], "2")
            self.assertEqual(result["envelope"]["active_business_table_count_decimal"], "20")
            self.assertEqual(
                result["envelope"]["source_inventory_sha256"],
                "4d9c5af5146a8eb1f027a3884d0db417532d38126a84b364efe6e79285536c88",
            )
            self.assertNotEqual(
                result["envelope"]["source_inventory_sha256"],
                "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce",
            )
            self.assertEqual(
                result["envelope"]["ledger_projection_sha256"],
                result["metadata_inventory"]["component_table_digests"]["c1_migration_ledger"],
            )
            self.assertEqual(result["fingerprint_sha256"], hashlib.sha256(
                b"CLEA-SQLITE-SEMANTIC-FINGERPRINT\x00v1\x00"
                + len(result["canonical_envelope_bytes"]).to_bytes(8, "big")
                + result["canonical_envelope_bytes"]
            ).hexdigest())
            self.assertEqual(result["physical_user_version"], "1")
            self.assertEqual(result["expected_final_user_version"], "2")
        finally:
            connection.close()


    def test_phase_b_reproduces_committed_read_only_database_byte_for_byte(self):
        bootstrap, ordinal1_evidence = C1Ordinal1FingerprintCollectorTests()._database()
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "phase-b.sqlite"
            try:
                bootstrap.commit()
                destination = sqlite3.connect(database_path)
                try:
                    bootstrap.backup(destination)
                finally:
                    destination.close()
            finally:
                bootstrap.close()

            migration = sqlite3.connect(database_path)
            migration.execute("PRAGMA foreign_keys=ON")
            migration.execute("BEGIN IMMEDIATE")
            sections = parse_ordinal2_statements(ORDINAL2_SQL.read_bytes())
            phase_b_timestamp = FIXTURE_OPERATION_TIMESTAMP_UTC
            values = {
                69: (FIXTURE_INSTALLATION_ID, phase_b_timestamp),
                70: (phase_b_timestamp, phase_b_timestamp),
                71: (phase_b_timestamp,),
                72: (phase_b_timestamp,),
                73: (phase_b_timestamp,),
                74: (phase_b_timestamp,),
                75: (phase_b_timestamp,),
                76: (phase_b_timestamp,),
                77: ("c1/clea-c1-lineage-v1/2", phase_b_timestamp),
            }
            for number, _label, statement in sections[:77]:
                if number >= 69:
                    migration.execute(statement, values[number])
                else:
                    migration.execute(statement)
            operation_timestamp = "2026-12-16T00:01:00.000Z"
            ordinal2_evidence = {
                "pre_fingerprint_sha256": ordinal1_evidence["post_fingerprint_sha256"],
                "post_fingerprint_sha256": "0" * 64,
                "manifest_digest_sha256": "3" * 64,
                "operation_timestamp_utc": operation_timestamp,
            }
            candidate = fingerprint_ordinal2_post_candidate(
                migration,
                pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=FIXTURE_INSTALLATION_ID,
                expected_database_created_at_utc=phase_b_timestamp,
            )
            ordinal2_evidence["post_fingerprint_sha256"] = candidate["fingerprint_sha256"]
            s078 = next(statement for number, _label, statement in sections if number == 78)
            s079 = next(statement for number, _label, statement in sections if number == 79)
            migration.execute(s078, (
                "clea-c1-lineage-v1", 2, ORDINAL_2_ARTIFACT_ID,
                ORDINAL_2_ARTIFACT_SHA256, 1,
                "c1_0001_lineage_bootstrap_v1",
                "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
                ordinal2_evidence["pre_fingerprint_sha256"],
                ordinal2_evidence["post_fingerprint_sha256"],
                operation_timestamp, ordinal2_evidence["manifest_digest_sha256"],
            ))
            migration.execute(s079)
            migration.commit()
            migration.close()

            committed = sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True)
            try:
                committed.execute("PRAGMA query_only=ON")
                reproduced = fingerprint_ordinal2_post_committed(
                    committed,
                    phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1_evidence,
                    ordinal2_operational_fields=ordinal2_evidence,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
                self.assertEqual(reproduced["acceptance"], "PHASE_B_REPRODUCED")
                self.assertEqual(reproduced["physical_user_version"], "2")
                self.assertEqual(reproduced["canonical_envelope_bytes"], candidate["canonical_envelope_bytes"])
                self.assertEqual(reproduced["fingerprint_sha256"], candidate["fingerprint_sha256"])
                self.assertEqual(
                    reproduced["component_digests"], candidate["component_digests"]
                )
            finally:
                committed.close()

    def test_ordinal2_schema_inventory_rejects_missing_trigger_and_nonempty_active_table(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            connection.execute("DROP TRIGGER tasks_no_delete")
            with self.assertRaises(FingerprintRejected):
                ordinal2_candidate_schema_and_active_inventory(connection)
        finally:
            connection.close()

        connection = self._ordinal2_phase_a_connection()
        try:
            connection.execute(
                "INSERT INTO tasks (task_id, current_revision, created_at_utc, updated_at_utc) "
                "VALUES ('task-1', 1, '2026-12-16T00:00:00.000Z', '2026-12-16T00:00:00.000Z')"
            )
            connection.execute(
                "INSERT INTO task_revisions "
                "(task_id, request_revision, task_digest, canonical_payload_json, schema_version, source_type, created_at_utc) "
                "VALUES ('task-1', 1, ?, '{}', 'test/1', 'extension_request', '2026-12-16T00:00:00.000Z')",
                ("a" * 64,),
            )
            with self.assertRaises(FingerprintRejected):
                ordinal2_candidate_schema_and_active_inventory(connection)
        finally:
            connection.close()

    def test_candidate_metadata_inventory_normalizes_runtime_installation_values(self):
        first_id = FIXTURE_INSTALLATION_ID
        second_id = "00000000-0000-4000-8000-000000000002"
        first_time = FIXTURE_OPERATION_TIMESTAMP_UTC
        second_time = "2026-12-17T01:02:03.004Z"
        first = self._ordinal2_phase_a_connection(first_id, first_time)
        second = self._ordinal2_phase_a_connection(second_id, second_time)
        try:
            first_result = ordinal2_candidate_metadata_inventory(
                first, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=first_id,
                expected_database_created_at_utc=first_time,
            )
            second_result = ordinal2_candidate_metadata_inventory(
                second, pending_ledger_projection=self._pending(),
                expected_final_user_version=2,
                expected_installation_id=second_id,
                expected_database_created_at_utc=second_time,
            )
            self.assertEqual(
                first_result["metadata_inventory_sha256"],
                second_result["metadata_inventory_sha256"],
            )
        finally:
            first.close()
            second.close()

    def test_candidate_metadata_inventory_rejects_unadmitted_runtime_values(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            with self.assertRaisesRegex(FingerprintRejected, "installation_id differs"):
                ordinal2_candidate_metadata_inventory(
                    connection, pending_ledger_projection=self._pending(),
                    expected_final_user_version=2,
                    expected_installation_id="00000000-0000-4000-8000-000000000002",
                    expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()

    def test_candidate_metadata_inventory_rejects_tampered_fixed_seed_value(self):
        connection = self._ordinal2_phase_a_connection()
        try:
            connection.execute(
                "UPDATE installation_metadata SET value='2' "
                "WHERE key='last_event_sequence'"
            )
            with self.assertRaisesRegex(
                FingerprintRejected,
                "fixed seed value mismatch: last_event_sequence",
            ):
                ordinal2_candidate_metadata_inventory(
                    connection, pending_ledger_projection=self._pending(),
                    expected_final_user_version=2,
                    expected_installation_id=FIXTURE_INSTALLATION_ID,
                    expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()

    def test_rejects_missing_projection_field_and_wrong_final_user_version(self):
        connection = self._connection()
        try:
            pending = self._pending()
            del pending["artifact_sha256"]
            with self.assertRaises(FingerprintRejected):
                build_ordinal2_pending_ledger_projection(
                    connection, pending_ledger_projection=pending,
                    expected_final_user_version=2,
                )
            with self.assertRaises(FingerprintRejected):
                build_ordinal2_pending_ledger_projection(
                    connection, pending_ledger_projection=self._pending(),
                    expected_final_user_version=1,
                )
        finally:
            connection.close()


class C1Ordinal2PhaseBNegativeTests(unittest.TestCase):
    def _committed_fixture(self):
        bootstrap, ordinal1_evidence = C1Ordinal1FingerprintCollectorTests()._database()
        temporary = tempfile.TemporaryDirectory()
        database_path = Path(temporary.name) / "phase-b-negative.sqlite"
        bootstrap.commit()
        destination = sqlite3.connect(database_path)
        try:
            bootstrap.backup(destination)
        finally:
            destination.close()
            bootstrap.close()

        migration = sqlite3.connect(database_path)
        migration.execute("PRAGMA foreign_keys=ON")
        migration.execute("BEGIN IMMEDIATE")
        sections = parse_ordinal2_statements(ORDINAL2_SQL.read_bytes())
        timestamp = FIXTURE_OPERATION_TIMESTAMP_UTC
        values = {
            69: (FIXTURE_INSTALLATION_ID, timestamp),
            70: (timestamp, timestamp),
            71: (timestamp,), 72: (timestamp,), 73: (timestamp,),
            74: (timestamp,), 75: (timestamp,), 76: (timestamp,),
            77: ("c1/clea-c1-lineage-v1/2", timestamp),
        }
        for number, _label, statement in sections[:77]:
            migration.execute(statement, values[number] if number >= 69 else ())
        operation_timestamp = "2026-12-16T00:01:00.000Z"
        ordinal2_evidence = {
            "pre_fingerprint_sha256": ordinal1_evidence["post_fingerprint_sha256"],
            "post_fingerprint_sha256": "0" * 64,
            "manifest_digest_sha256": "3" * 64,
            "operation_timestamp_utc": operation_timestamp,
        }
        pending = {
            "lineage_id": "clea-c1-lineage-v1", "ordinal": 2,
            "artifact_id": ORDINAL_2_ARTIFACT_ID,
            "artifact_sha256": ORDINAL_2_ARTIFACT_SHA256,
            "predecessor_ordinal": 1,
            "predecessor_artifact_id": "c1_0001_lineage_bootstrap_v1",
            "predecessor_artifact_sha256": "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
        }
        candidate = fingerprint_ordinal2_post_candidate(
            migration, pending_ledger_projection=pending,
            expected_final_user_version=2,
                expected_installation_id=FIXTURE_INSTALLATION_ID,
                expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
        )
        ordinal2_evidence["post_fingerprint_sha256"] = candidate["fingerprint_sha256"]
        statements = {number: statement for number, _label, statement in sections}
        migration.execute(statements[78], (
            "clea-c1-lineage-v1", 2, ORDINAL_2_ARTIFACT_ID,
            ORDINAL_2_ARTIFACT_SHA256, 1, "c1_0001_lineage_bootstrap_v1",
            "1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f",
            ordinal2_evidence["pre_fingerprint_sha256"],
            ordinal2_evidence["post_fingerprint_sha256"], operation_timestamp,
            ordinal2_evidence["manifest_digest_sha256"],
        ))
        migration.execute(statements[79])
        migration.commit()
        migration.close()
        committed = sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True)
        committed.execute("PRAGMA query_only=ON")
        return temporary, database_path, committed, candidate, ordinal1_evidence, ordinal2_evidence

    def test_each_ordinal2_excluded_evidence_field_is_mandatory_and_bound_to_physical_ledger(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            for field in (
                "pre_fingerprint_sha256", "post_fingerprint_sha256",
                "manifest_digest_sha256", "operation_timestamp_utc",
            ):
                with self.subTest(field=field):
                    tampered = dict(ordinal2)
                    tampered[field] = (
                        "2026-12-16T00:02:00.000Z"
                        if field == "operation_timestamp_utc" else "f" * 64
                    )
                    with self.assertRaises(FingerprintRejected):
                        fingerprint_ordinal2_post_committed(
                            connection, phase_a_candidate=candidate,
                            ordinal1_operational_fields=ordinal1,
                            ordinal2_operational_fields=tampered,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                        )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_rejects_caller_constructed_ordinal1_evidence(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    connection, phase_a_candidate=candidate,
                    ordinal1_operational_fields=dict(ordinal1),
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_requires_separately_admitted_operation_timestamp(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    connection, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:02:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_rejects_mismatched_ordinal1_manifest_admission(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    connection, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="9" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_rejects_mismatched_ordinal1_operation_timestamp_admission(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    connection, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:02:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_requires_separately_admitted_final_manifest_digest(self):
        temporary, _path, connection, candidate, ordinal1, ordinal2 = self._committed_fixture()
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    connection,
                    phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="4" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
            temporary.cleanup()

    def test_phase_b_rejects_connection_without_query_only(self):
        temporary, path, _readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
        writable = sqlite3.connect(path)
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    writable, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            writable.close()
            _readonly.close()
            temporary.cleanup()

    def test_phase_b_rejects_missing_physical_ordinal2_ledger_row(self):
        temporary, path, _readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
        writable = sqlite3.connect(path)
        try:
            triggers = writable.execute(
                "SELECT name FROM sqlite_schema WHERE type='trigger' "
                "AND tbl_name='c1_migration_ledger'"
            ).fetchall()
            for (name,) in triggers:
                writable.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
            writable.execute("DELETE FROM c1_migration_ledger WHERE ordinal=2")
            writable.commit()
        finally:
            writable.close()
            _readonly.close()
        altered = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        altered.execute("PRAGMA query_only=ON")
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    altered, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            altered.close()
            temporary.cleanup()


    def test_phase_b_rejects_altered_physical_ordinal2_stable_identity(self):
        temporary, path, readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
        readonly.close()
        writable = sqlite3.connect(path)
        try:
            triggers = writable.execute(
                "SELECT name FROM sqlite_schema WHERE type='trigger' "
                "AND tbl_name='c1_migration_ledger'"
            ).fetchall()
            for (name,) in triggers:
                writable.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
            writable.execute(
                "UPDATE c1_migration_ledger SET artifact_id=artifact_id || '-tampered' "
                "WHERE ordinal=2"
            )
            writable.commit()
        finally:
            writable.close()
        altered = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        altered.execute("PRAGMA query_only=ON")
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    altered, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            altered.close()
            temporary.cleanup()

    def test_phase_b_rejects_wrong_physical_user_version(self):
        temporary, path, readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
        readonly.close()
        writable = sqlite3.connect(path)
        try:
            writable.execute("PRAGMA user_version=1")
            writable.commit()
        finally:
            writable.close()
        altered = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        altered.execute("PRAGMA query_only=ON")
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    altered, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            altered.close()
            temporary.cleanup()

    def test_phase_b_rejects_each_mutated_physical_ordinal2_excluded_field(self):
        mutations = (
            ("pre_fingerprint_sha256", "f" * 64),
            ("post_fingerprint_sha256", "e" * 64),
            ("manifest_digest_sha256", "d" * 64),
            ("applied_at_utc", "2026-12-16T00:02:00.000Z"),
        )
        for column, replacement in mutations:
            with self.subTest(column=column):
                temporary, path, readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
                readonly.close()
                writable = sqlite3.connect(path)
                try:
                    triggers = writable.execute(
                        "SELECT name FROM sqlite_schema WHERE type='trigger' "
                        "AND tbl_name='c1_migration_ledger'"
                    ).fetchall()
                    for (name,) in triggers:
                        writable.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
                    writable.execute(
                        f"UPDATE c1_migration_ledger SET {column}=? WHERE ordinal=2",
                        (replacement,),
                    )
                    writable.commit()
                finally:
                    writable.close()
                altered = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
                altered.execute("PRAGMA query_only=ON")
                try:
                    with self.assertRaises(FingerprintRejected):
                        fingerprint_ordinal2_post_committed(
                            altered, phase_a_candidate=candidate,
                            ordinal1_operational_fields=ordinal1,
                            ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                        )
                finally:
                    altered.close()
                    temporary.cleanup()

    def test_phase_b_rejects_extra_physical_ledger_row(self):
        temporary, path, readonly, candidate, ordinal1, ordinal2 = self._committed_fixture()
        readonly.close()
        writable = sqlite3.connect(path)
        try:
            triggers = writable.execute(
                "SELECT name FROM sqlite_schema WHERE type='trigger' "
                "AND tbl_name='c1_migration_ledger'"
            ).fetchall()
            for (name,) in triggers:
                writable.execute('DROP TRIGGER "' + name.replace('"', '""') + '"')
            writable.execute("PRAGMA ignore_check_constraints=ON")
            writable.execute(
                "INSERT INTO c1_migration_ledger "
                "(lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, "
                "predecessor_artifact_id, predecessor_artifact_sha256, pre_fingerprint_sha256, "
                "post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256) "
                "SELECT lineage_id, 3, artifact_id || '-extra', artifact_sha256, 2, artifact_id, "
                "artifact_sha256, pre_fingerprint_sha256, post_fingerprint_sha256, "
                "applied_at_utc, manifest_digest_sha256 FROM c1_migration_ledger WHERE ordinal=2"
            )
            writable.commit()
        finally:
            writable.close()
        altered = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        altered.execute("PRAGMA query_only=ON")
        try:
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal2_post_committed(
                    altered, phase_a_candidate=candidate,
                    ordinal1_operational_fields=ordinal1,
                    ordinal2_operational_fields=ordinal2,
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc="2026-12-16T00:00:00.000Z",
                    admitted_final_manifest_digest_sha256="3" * 64,
                    admitted_operation_timestamp_utc="2026-12-16T00:01:00.000Z",
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            altered.close()
            temporary.cleanup()


class C1Ordinal1FingerprintCollectorTests(unittest.TestCase):
    def _database(self, post_digest: str | None = None) -> tuple[sqlite3.Connection, dict[str, str]]:
        connection = sqlite3.connect(":memory:")
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("BEGIN IMMEDIATE")
        timestamp = "2026-12-16T00:00:00.000Z"
        pre = "8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db"
        post = post_digest or ("2" * 64)
        manifest = "1" * 64
        inventory = "bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce"
        params = {
            "lineage_id": "clea-c1-lineage-v1",
            "lineage_contract_version": "clea-migration-lineage/1",
            "manifest_format_version": "clea-migration-manifest-jcs/1",
            "manifest_digest_sha256": manifest,
            "bootstrap_artifact_id": "c1_0001_lineage_bootstrap_v1",
            "baseline_id": "c1-fresh-empty-sqlite-utf8-v1",
            "pre_bootstrap_fingerprint_sha256": pre,
            "post_bootstrap_fingerprint_sha256": post,
            "created_at_utc": timestamp,
            "inventory_digest_sha256": inventory,
            "classified_at_utc": timestamp,
            "transition_id": "00000000-0000-4000-8000-000000000001",
            "operation_id": "00000000-0000-4000-8000-000000000002",
            "occurred_at_utc": timestamp,
            "artifact_id": "c1_0001_lineage_bootstrap_v1",
            "artifact_sha256": EXPECTED_ARTIFACT_SHA256,
            "pre_fingerprint_sha256": pre,
            "post_fingerprint_sha256": post,
            "applied_at_utc": timestamp,
        }
        root = Path(__file__).resolve().parents[1]
        sql = (root / "migrations/c1/0001_lineage_bootstrap_v1.sql").read_text(encoding="utf-8")
        lines = sql.splitlines()
        sections = []
        i = 0
        while i < len(lines):
            if lines[i].startswith("-- CLEA-STATEMENT ") and " BEGIN: " in lines[i]:
                number = int(lines[i].split()[2])
                end = f"-- CLEA-STATEMENT {number:02d} END"
                i += 1
                body = []
                while i < len(lines) and lines[i] != end:
                    body.append(lines[i]); i += 1
                sections.append((number, "\n".join(body).strip()))
            i += 1
        for number, statement in sections:
            if number in (17, 18, 19, 20):
                connection.execute(statement, params)
            else:
                connection.execute(statement)
        expected = {
            "manifest_digest_sha256": manifest,
            "pre_fingerprint_sha256": pre,
            "post_fingerprint_sha256": post,
            "operation_timestamp_utc": timestamp,
            "inventory_digest_sha256": inventory,
            "transition_id": "00000000-0000-4000-8000-000000000001",
            "operation_id": "00000000-0000-4000-8000-000000000002",
        }
        if post_digest is None:
            try:
                computed = fingerprint_ordinal1_pre(
                    connection, expected_operational_fields=expected,
                    _verify_post_fingerprint=False,
                )["fingerprint_sha256"]
            finally:
                connection.close()
            return self._database(computed)
        connection.commit()
        admitted_connection = sqlite3.connect(":memory:")
        try:
            connection.backup(admitted_connection)
            admission = fingerprint_ordinal1_pre(
                admitted_connection, expected_operational_fields=expected
            )["admission"]
        finally:
            admitted_connection.close()
        return connection, admission

    def test_collects_canonical_ordinal1_envelope(self) -> None:
        connection, expected = self._database()
        try:
            result = fingerprint_ordinal1_pre(
                connection, expected_operational_fields=expected
            )
            self.assertEqual(result["envelope"]["scope"], "ORDINAL_1_PRE")
            self.assertEqual(result["envelope"]["ordinal_decimal"], "1")
            self.assertEqual(result["envelope"]["active_business_table_count_decimal"], "0")
            self.assertEqual(len(result["fingerprint_sha256"]), 64)
            self.assertEqual(result["admission"].fingerprint_sha256, result["fingerprint_sha256"])
            with self.assertRaises(TypeError):
                result["admission"]["post_fingerprint_sha256"] = "f" * 64
            self.assertTrue(result["canonical_envelope_bytes"].startswith(b"{"))
            self.assertEqual(result["inventory_manifest"]["source_object_count"], "0")
            self.assertGreaterEqual(len(result["inventory_manifest"]["introspection_groups"]), 20)
            self.assertEqual(
                sum(g["group_kind"] == "index_xinfo" for g in result["inventory_manifest"]["introspection_groups"]),
                5,
            )
        finally:
            connection.close()

    def test_rejects_mutated_excluded_ledger_field(self) -> None:
        connection, expected = self._database()
        try:
            wrong_operation_evidence = dict(expected)
            wrong_operation_evidence["operation_timestamp_utc"] = "2026-12-17T00:00:00.000Z"
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal1_pre(
                    connection, expected_operational_fields=wrong_operation_evidence
                )
        finally:
            connection.close()


    def test_rejects_each_mutated_excluded_physical_field(self) -> None:
        mutations = (
            ("c1_lineage_state_immutable_fields",
             "UPDATE c1_lineage_state SET manifest_digest_sha256 = ?",
             ("f" * 64,)),
            ("c1_lineage_state_immutable_fields",
             "UPDATE c1_lineage_state SET pre_bootstrap_fingerprint_sha256 = ?",
             ("f" * 64,)),
            ("c1_lineage_state_immutable_fields",
             "UPDATE c1_lineage_state SET post_bootstrap_fingerprint_sha256 = ?",
             ("f" * 64,)),
            ("c1_lineage_state_immutable_fields",
             "UPDATE c1_lineage_state SET created_at_utc = ?",
             ("2026-12-17T00:00:00.000Z",)),
            ("c1_migration_ledger_no_update",
             "UPDATE c1_migration_ledger SET pre_fingerprint_sha256 = ?",
             ("f" * 64,)),
            ("c1_migration_ledger_no_update",
             "UPDATE c1_migration_ledger SET post_fingerprint_sha256 = ?",
             ("f" * 64,)),
            ("c1_migration_ledger_no_update",
             "UPDATE c1_migration_ledger SET manifest_digest_sha256 = ?",
             ("f" * 64,)),
            ("c1_migration_ledger_no_update",
             "UPDATE c1_migration_ledger SET applied_at_utc = ?",
             ("2026-12-17T00:00:00.000Z",)),
            ("c1_source_disposition_no_update",
             "UPDATE c1_source_disposition SET classified_at_utc = ?",
             ("2026-12-17T00:00:00.000Z",)),
            ("c1_source_disposition_history_no_update",
             "UPDATE c1_source_disposition_history SET transition_id = ?",
             ("00000000-0000-4000-8000-000000000003",)),
            ("c1_source_disposition_history_no_update",
             "UPDATE c1_source_disposition_history SET operation_id = ?",
             ("00000000-0000-4000-8000-000000000004",)),
            ("c1_source_disposition_history_no_update",
             "UPDATE c1_source_disposition_history SET occurred_at_utc = ?",
             ("2026-12-17T00:00:00.000Z",)),
        )
        for trigger_name, statement, values in mutations:
            with self.subTest(statement=statement):
                connection, expected = self._database()
                try:
                    connection.execute(f'DROP TRIGGER "{trigger_name}"')
                    connection.execute(statement, values)
                    with self.assertRaises(FingerprintRejected):
                        fingerprint_ordinal1_pre(
                            connection, expected_operational_fields=expected
                        )
                finally:
                    connection.close()

    def test_rejects_schema_ddl_mutation_without_matching_post_fingerprint(self) -> None:
        baseline_connection, baseline_expected = self._database()
        try:
            baseline = fingerprint_ordinal1_pre(
                baseline_connection, expected_operational_fields=baseline_expected
            )
        finally:
            baseline_connection.close()

        mutated_connection, mutated_expected = self._database()
        try:
            # Mutate the disposable database before the collector makes its
            # connection query-only. The production collector remains read-only.
            mutated_connection.execute("DROP TRIGGER c1_source_inventory_no_update")
            mutated_connection.execute("""
                CREATE TRIGGER c1_source_inventory_no_update
                BEFORE UPDATE ON c1_source_inventory
                WHEN 1
                BEGIN
                    SELECT RAISE(ABORT, 'C1_SOURCE_INVENTORY_UPDATE_FORBIDDEN');
                END
            """)
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal1_pre(
                    mutated_connection, expected_operational_fields=mutated_expected
                )
        finally:
            mutated_connection.close()

    def test_rejects_unexpected_schema_object(self) -> None:
        connection, expected = self._database()
        try:
            connection.execute("CREATE TABLE unexpected (id INTEGER) STRICT")
            with self.assertRaises(FingerprintRejected):
                fingerprint_ordinal1_pre(
                    connection, expected_operational_fields=expected
                )
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()


class C1Ordinal3SchemaInventoryAdmissionTests(unittest.TestCase):
    def test_ordinal3_scope_inventory_constants_are_exact_extensions(self):
        self.assertEqual(len(ORDINAL_3_APPLICATION_TABLES), 28)
        self.assertEqual(len(ORDINAL_3_ACTIVE_TABLES), 21)
        self.assertEqual(len(set(ORDINAL_3_ACTIVE_TABLES)), 21)
        self.assertEqual(len(ORDINAL_3_EXPLICIT_INDEXES), 14)
        self.assertEqual(len(ORDINAL_3_TRIGGERS), 36)
        self.assertEqual(len(EXPECTED_TRIGGERS | ORDINAL_3_TRIGGERS), 47)
        self.assertEqual(len(ORDINAL_3_METADATA_TABLES), 7)
        self.assertIn("process_creation_observation_state", ORDINAL_3_METADATA_TABLES)
        self.assertIn("process_creation_observations", ORDINAL_3_ACTIVE_TABLES)

    def test_candidate_schema_collector_rejects_non_ordinal2_database_before_inventory(self):
        connection = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(FingerprintRejected, "physical user_version mismatch"):
                ordinal3_candidate_schema_and_active_inventory(connection)
        finally:
            connection.close()

    def test_candidate_schema_collector_rejects_wrong_declared_physical_version(self):
        connection = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(FingerprintRejected, "only physical user_version 2 or 3"):
                ordinal3_candidate_schema_and_active_inventory(
                    connection, expected_physical_user_version=1,
                )
        finally:
            connection.close()


class C1Ordinal3PhaseACandidateBoundaryTests(unittest.TestCase):
    def test_pending_ordinal3_projection_rejects_wrong_physical_version(self):
        connection = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(FingerprintRejected, "physical user_version=2"):
                build_ordinal3_pending_ledger_projection(
                    connection,
                    pending_ledger_projection={},
                    expected_final_user_version=3,
                    expected_ordinal3_artifact_sha256="a" * 64,
                )
        finally:
            connection.close()

    def test_pending_ordinal3_projection_rejects_invalid_artifact_digest(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("PRAGMA user_version=2")
            with self.assertRaisesRegex(FingerprintRejected, "Invalid exact Ordinal-3 artifact SHA-256"):
                build_ordinal3_pending_ledger_projection(
                    connection,
                    pending_ledger_projection={},
                    expected_final_user_version=3,
                    expected_ordinal3_artifact_sha256="not-a-digest",
                )
        finally:
            connection.close()

    def test_ordinal3_candidate_requires_ordinal2_pre_state(self):
        connection = sqlite3.connect(":memory:")
        try:
            with self.assertRaisesRegex(FingerprintRejected, "physical user_version=2"):
                fingerprint_ordinal3_post_candidate(
                    connection,
                    pending_ledger_projection={},
                    expected_ordinal3_artifact_sha256="a" * 64,
                    expected_installation_id=FIXTURE_INSTALLATION_ID,
                    expected_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()



class C1Ordinal3PhaseBAdmissionBoundaryTests(unittest.TestCase):
    def _phase_a_placeholder(self):
        return {
            "canonical_envelope_bytes": b"{}",
            "fingerprint_sha256": "a" * 64,
            "envelope": {},
        }

    def test_phase_b_rejects_connection_without_query_only(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("BEGIN")
            with self.assertRaisesRegex(FingerprintRejected, "query_only read-only"):
                fingerprint_ordinal3_post_committed(
                    connection,
                    phase_a_candidate=self._phase_a_placeholder(),
                    ordinal1_operational_fields={},
                    ordinal2_operational_fields={},
                    ordinal3_operational_fields={},
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal2_manifest_digest_sha256="2" * 64,
                    admitted_ordinal2_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal3_artifact_sha256="3" * 64,
                    admitted_final_manifest_digest_sha256="4" * 64,
                    admitted_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                    admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()

    def test_phase_b_rejects_missing_read_transaction(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("PRAGMA query_only=ON")
            with self.assertRaisesRegex(FingerprintRejected, "active read transaction"):
                fingerprint_ordinal3_post_committed(
                    connection,
                    phase_a_candidate=self._phase_a_placeholder(),
                    ordinal1_operational_fields={},
                    ordinal2_operational_fields={},
                    ordinal3_operational_fields={},
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal2_manifest_digest_sha256="2" * 64,
                    admitted_ordinal2_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal3_artifact_sha256="3" * 64,
                    admitted_final_manifest_digest_sha256="4" * 64,
                    admitted_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                    admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()

    def test_phase_b_rejects_non_ordinal3_physical_version(self):
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("PRAGMA query_only=ON")
            connection.execute("BEGIN")
            with self.assertRaisesRegex(FingerprintRejected, "physical user_version=3"):
                fingerprint_ordinal3_post_committed(
                    connection,
                    phase_a_candidate=self._phase_a_placeholder(),
                    ordinal1_operational_fields={},
                    ordinal2_operational_fields={},
                    ordinal3_operational_fields={},
                    admitted_ordinal1_manifest_digest_sha256="1" * 64,
                    admitted_ordinal1_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal2_manifest_digest_sha256="2" * 64,
                    admitted_ordinal2_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_ordinal3_artifact_sha256="3" * 64,
                    admitted_final_manifest_digest_sha256="4" * 64,
                    admitted_operation_timestamp_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                    admitted_installation_id=FIXTURE_INSTALLATION_ID,
                    admitted_database_created_at_utc=FIXTURE_OPERATION_TIMESTAMP_UTC,
                )
        finally:
            connection.close()
