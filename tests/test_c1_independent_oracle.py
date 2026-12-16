from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.migrations.c1_independent_oracle import (
    admit_ordinal1_schema, admit_ordinal2_schema, counted, digest, frame,
    inspect_database, inspect_ordinal3_database, record, row, u64, value_bytes,
)


class IndependentOracleCodecTests(unittest.TestCase):
    def test_u64_frame_and_counted_are_big_endian_and_length_prefixed(self):
        self.assertEqual(u64(1).hex(), "0000000000000001")
        self.assertEqual(frame(b"x").hex(), "000000000000000178")
        self.assertEqual(counted([b"x", b"yz"]).hex(),
                         "00000000000000020000000000000001780000000000000002797a")

    def test_value_codec_preserves_storage_classes_and_signed_zero(self):
        self.assertEqual(value_bytes(None).hex(), "000000000000000000")
        self.assertEqual(value_bytes(1).hex(), "0100000000000000080000000000000001")
        self.assertNotEqual(value_bytes(0.0), value_bytes(-0.0))
        self.assertNotEqual(value_bytes(1), value_bytes("1"))
        self.assertEqual(value_bytes(b"x")[0], 4)

    def test_record_and_row_have_distinct_markers_and_ordinals(self):
        self.assertTrue(record((("a", 1),)).startswith(b"CRD1"))
        self.assertTrue(row((1,)).startswith(b"ROW1"))
        self.assertNotEqual(record((("a", 1),)), row((1,)))

    def test_domain_digest_is_stable_and_domain_separated(self):
        self.assertNotEqual(digest("DOMAIN-A", b"x"), digest("DOMAIN-B", b"x"))

    def test_read_only_database_inventory_emits_intermediate_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oracle.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, value TEXT) STRICT")
            db.execute("INSERT INTO sample VALUES (1, 'one')")
            db.commit()
            db.close()
            result = inspect_database(path, sqlite3.sqlite_version_info)
            self.assertEqual(result["encoding"], "UTF-8")
            self.assertEqual(result["schema_object_count"], 1)
            self.assertGreater(result["introspection_group_count"], 0)
            self.assertTrue(result["schema_inventory_sha256"])
            self.assertTrue(all("record_count" in group for group in result["introspection_groups"]))
            self.assertEqual(
                result["schema_object_stream"]["byte_length"],
                len(bytes.fromhex(result["schema_object_stream"]["hex"])),
            )
            self.assertEqual(result["database_file_sha256_before"], result["database_file_sha256_after"])

    def test_ordinal3_inspector_fails_closed_and_preserves_fixture_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not-c1.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE unrelated (value TEXT)")
            db.commit()
            db.close()
            before = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
            if sqlite3.sqlite_version_info != (3, 37, 0):
                with self.assertRaisesRegex(RuntimeError, "exact SQLite 3.37.0"):
                    inspect_ordinal3_database(path, {})
            else:
                with self.assertRaises((RuntimeError, ValueError)):
                    inspect_ordinal3_database(path, {})
            after = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
            self.assertEqual(before, after)

    def test_ordinal2_schema_admission_rejects_unrelated_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not-c1.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY) STRICT")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "application table inventory mismatch"):
                    admit_ordinal1_schema(connection)
            finally:
                connection.close()

    def test_runtime_mismatch_is_rejected_before_reading_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "empty.sqlite"
            sqlite3.connect(path).close()
            wrong = (0, 0, 0)
            with self.assertRaisesRegex(RuntimeError, "runtime mismatch"):
                inspect_database(path, wrong)


if __name__ == "__main__":
    unittest.main()


class IndependentInventoryProjectionTests(unittest.TestCase):
    def test_ledger_projection_excludes_operational_fields_and_retains_identity(self):
        from scripts.migrations.c1_independent_oracle import build_ledger_projection
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ledger.sqlite"
            db = sqlite3.connect(path)
            db.execute("""CREATE TABLE c1_migration_ledger (
                lineage_id TEXT, ordinal INTEGER, artifact_id TEXT, artifact_sha256 TEXT,
                predecessor_ordinal INTEGER, predecessor_artifact_id TEXT,
                predecessor_artifact_sha256 TEXT, pre_fingerprint_sha256 TEXT,
                post_fingerprint_sha256 TEXT, applied_at_utc TEXT,
                manifest_digest_sha256 TEXT
            )""")
            values = ("lineage", 1, "artifact", "a" * 64, None, None, None,
                      "b" * 64, "c" * 64, "2026-01-01T00:00:00Z", "d" * 64)
            db.execute("INSERT INTO c1_migration_ledger VALUES (?,?,?,?,?,?,?,?,?,?,?)", values)
            db.commit()
            first = build_ledger_projection(db)
            db.execute("""UPDATE c1_migration_ledger
                SET pre_fingerprint_sha256=?, post_fingerprint_sha256=?,
                    applied_at_utc=?, manifest_digest_sha256=?""",
                ("e" * 64, "f" * 64, "2026-02-01T00:00:00Z", "0" * 64))
            second = build_ledger_projection(db)
            self.assertEqual(first["row_count"], 1)
            self.assertEqual(first["digest"], second["digest"])
            db.execute("UPDATE c1_migration_ledger SET artifact_id='changed'")
            third = build_ledger_projection(db)
            self.assertNotEqual(second["digest"], third["digest"])
            db.close()

    def test_metadata_inventory_binds_exact_scope_and_ledger_child(self):
        from scripts.migrations.c1_independent_oracle import (
            build_metadata_inventory, build_ledger_projection,
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "metadata.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE c1_lineage_state (state_id INTEGER, lineage_id TEXT, lineage_contract_version TEXT, manifest_format_version TEXT, bootstrap_artifact_id TEXT, baseline_id TEXT, status TEXT, manifest_digest_sha256 TEXT, pre_bootstrap_fingerprint_sha256 TEXT, post_bootstrap_fingerprint_sha256 TEXT, created_at_utc TEXT)")
            db.execute("CREATE TABLE c1_migration_ledger (lineage_id TEXT, ordinal INTEGER, artifact_id TEXT, artifact_sha256 TEXT, predecessor_ordinal INTEGER, predecessor_artifact_id TEXT, predecessor_artifact_sha256 TEXT, pre_fingerprint_sha256 TEXT, post_fingerprint_sha256 TEXT, applied_at_utc TEXT, manifest_digest_sha256 TEXT)")
            db.execute("CREATE TABLE c1_source_disposition (state_id INTEGER, disposition TEXT, inventory_digest_sha256 TEXT, baseline_id TEXT, contract_version TEXT, classified_at_utc TEXT)")
            db.execute("CREATE TABLE c1_source_disposition_history (transition_id TEXT, from_disposition TEXT, to_disposition TEXT, inventory_digest_sha256 TEXT, contract_id TEXT, operation_id TEXT, occurred_at_utc TEXT)")
            db.execute("CREATE TABLE c1_source_inventory (inventory_id INTEGER, source_object_name TEXT, source_object_type TEXT, source_schema_sql_sha256 TEXT, row_count INTEGER, typed_content_digest_sha256 TEXT, inventory_format_version TEXT, inventory_digest_sha256 TEXT)")
            db.execute("CREATE TABLE installation_metadata (key TEXT, value TEXT, updated_at_utc TEXT)")
            db.execute("INSERT INTO c1_migration_ledger VALUES ('L',1,'A','" + "a"*64 + "',NULL,NULL,NULL,'" + "b"*64 + "','" + "c"*64 + "','t','" + "d"*64 + "')")
            db.commit()
            inventory = build_metadata_inventory(db, "ORDINAL_1_PRE")
            ledger = build_ledger_projection(db)
            self.assertEqual(inventory["pair_count"], 5)
            self.assertEqual(inventory["ledger_projection_digest"], ledger["digest"])
            self.assertEqual(inventory["digest"], build_metadata_inventory(db, "ORDINAL_1_PRE")["digest"])
            with self.assertRaisesRegex(ValueError, "unknown fingerprint scope"):
                build_metadata_inventory(db, "ORDINAL_3")
            db.close()

    def test_ordinal1_active_inventory_is_explicit_zero_pair_digest(self):
        from scripts.migrations.c1_independent_oracle import build_active_inventory
        with tempfile.TemporaryDirectory() as directory:
            db = sqlite3.connect(Path(directory) / "empty.sqlite")
            result = build_active_inventory(db, "ORDINAL_1_PRE")
            self.assertEqual(result["pair_count"], 0)
            self.assertEqual(result["payload"], counted([]))
            self.assertEqual(result["digest"], digest("CLEA-SQLITE-ACTIVE-INVENTORY", counted([])))
            db.close()

    def test_semantic_envelope_has_exact_fifteen_key_jcs_shape(self):
        import json
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, fingerprint = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
            source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
            source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
            ledger_digest=b"e"*32, active_business_table_count=0,
        )
        envelope = json.loads(raw)
        self.assertEqual(len(envelope), 15)
        self.assertEqual(envelope["profile_id"], "clea-sqlite-semantic-fingerprint/2")
        self.assertEqual(raw, json.dumps(envelope, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")).encode("utf-8"))
        self.assertEqual(len(fingerprint), 32)




class IndependentRuntimeMetadataProjectionTests(unittest.TestCase):
    def _metadata_db(self, installation_id, created_at):
        db = sqlite3.connect(":memory:")
        db.execute(
            "CREATE TABLE installation_metadata (key TEXT, value TEXT, updated_at_utc TEXT)"
        )
        rows = [
            ("installation_id", installation_id, created_at),
            ("database_created_at_utc", created_at, created_at),
            ("last_event_sequence", "0", created_at),
            ("last_event_hash", "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8", created_at),
            ("genesis_version", "clea-audit-genesis-v1", created_at),
            ("canonicalization_version", "clea-event-jcs-v1", created_at),
            ("hash_algorithm_version", "clea-event-hash-v1", created_at),
            ("audit_hash_profile_range:0000000000000000001",
             '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}',
             created_at),
            ("schema_format_version", "c1/clea-c1-lineage-v1/2", created_at),
        ]
        db.executemany("INSERT INTO installation_metadata VALUES (?,?,?)", rows)
        return db

    def test_runtime_id_and_creation_time_are_validated_but_normalized(self):
        from scripts.migrations.c1_independent_oracle import _normalized_installation_metadata_rows
        first = self._metadata_db(
            "00000000-0000-4000-8000-000000000001",
            "2026-12-16T00:00:00.000Z",
        )
        second = self._metadata_db(
            "00000000-0000-4000-8000-000000000002",
            "2026-12-17T01:02:03.004Z",
        )
        try:
            first_rows, first_runtime = _normalized_installation_metadata_rows(first)
            second_rows, second_runtime = _normalized_installation_metadata_rows(second)
            self.assertEqual(first_rows, second_rows)
            self.assertNotEqual(first_runtime["installation_id"], second_runtime["installation_id"])
            self.assertNotEqual(
                first_runtime["database_created_at_utc"],
                second_runtime["database_created_at_utc"],
            )
        finally:
            first.close()
            second.close()

    def test_fixed_genesis_metadata_remains_strictly_admitted(self):
        from scripts.migrations.c1_independent_oracle import _normalized_installation_metadata_rows
        db = self._metadata_db(
            "00000000-0000-4000-8000-000000000001",
            "2026-12-16T00:00:00.000Z",
        )
        try:
            db.execute(
                "UPDATE installation_metadata SET value='1' WHERE key='last_event_sequence'"
            )
            with self.assertRaisesRegex(ValueError, "fixed seed value mismatch"):
                _normalized_installation_metadata_rows(db)
        finally:
            db.close()


class OrdinalSchemaBoundaryTests(unittest.TestCase):
    def test_ordinal2_admission_requires_physical_user_version_two(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ordinal1.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "physical user_version mismatch"):
                    admit_ordinal2_schema(connection)
            finally:
                connection.close()

    def test_ordinal1_admission_rejects_unexpected_explicit_index(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unexpected.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.execute("CREATE TABLE c1_lineage_state (id INTEGER) STRICT")
            db.execute("CREATE INDEX unexpected_idx ON c1_lineage_state(id)")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "application table inventory mismatch"):
                    admit_ordinal1_schema(connection)
            finally:
                connection.close()


class IndependentFailClosedProfileTests(unittest.TestCase):
    def test_nonempty_source_inventory_is_not_misrepresented_as_verified(self):
        from scripts.migrations.c1_independent_oracle import build_source_inventory
        with tempfile.TemporaryDirectory() as directory:
            db = sqlite3.connect(Path(directory) / "source.sqlite")
            db.execute("""CREATE TABLE c1_source_inventory (
                inventory_id INTEGER, source_object_name TEXT, source_object_type TEXT,
                source_schema_sql_sha256 TEXT, row_count INTEGER,
                typed_content_digest_sha256 TEXT, inventory_format_version TEXT,
                inventory_digest_sha256 TEXT
            )""")
            db.execute("""INSERT INTO c1_source_inventory VALUES
                (1, 'legacy_items', 'table', ?, 0, ?, 'source-v1', ?)""",
                ("a" * 64, "b" * 64, "c" * 64))
            with self.assertRaisesRegex(RuntimeError, "outside the admitted fresh-baseline profile"):
                build_source_inventory(db)
            db.close()

    def test_envelope_rejects_wrong_ordinal_for_scope(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "ordinal and user_version"):
            build_semantic_envelope(
                scope="ORDINAL_1_PRE", lineage_id="L", ordinal=2, user_version=1,
                source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
                source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
                ledger_digest=b"e"*32, active_business_table_count=0,
            )

    def test_envelope_rejects_non_sha256_component_width(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "raw 32-byte SHA-256"):
            build_semantic_envelope(
                scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
                source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*31,
                source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
                ledger_digest=b"e"*32, active_business_table_count=0,
            )


class HierarchicalDigestNodeTests(unittest.TestCase):
    def test_table_descriptor_and_table_nodes_use_normative_domains(self):
        from scripts.migrations.c1_independent_oracle import build_table_digest_nodes
        descriptor = record((("table_name", "sample"), ("column_count", 1)))
        data_digest = b"z" * 32
        nodes = build_table_digest_nodes(descriptor, data_digest)
        self.assertEqual(nodes["descriptor_digest"], digest(
            "CLEA-SQLITE-TABLE-DESCRIPTOR", descriptor
        ))
        expected_payload = counted((descriptor, data_digest))
        self.assertEqual(nodes["table_payload"], expected_payload)
        self.assertEqual(nodes["table_digest"], digest("CLEA-SQLITE-TABLE", expected_payload))

    def test_table_node_rejects_non_sha256_child(self):
        from scripts.migrations.c1_independent_oracle import build_table_digest_nodes
        with self.assertRaisesRegex(ValueError, "raw 32-byte SHA-256"):
            build_table_digest_nodes(b"descriptor", b"short")



class JcsEnvelopeCanonicalizationTests(unittest.TestCase):
    def test_envelope_string_escaping_matches_rfc8785_scalar_rules(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, _ = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id='A"\\\n\t\x01€😀', ordinal=1,
            user_version=1, source_disposition="NO_LEGACY_SOURCE",
            schema_digest=b"a"*32, source_digest=b"b"*32, active_digest=b"c"*32,
            metadata_digest=b"d"*32, ledger_digest=b"e"*32,
            active_business_table_count=0,
        )
        self.assertIn(b'"lineage_id":"A\\\"\\\\\\n\\t\\u0001\xe2\x82\xac\xf0\x9f\x98\x80"', raw)
        self.assertEqual(raw, raw.decode("utf-8").encode("utf-8"))

    def test_envelope_properties_are_sorted_and_integrity_object_is_canonical(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, _ = build_semantic_envelope(
            scope="ORDINAL_1_PRE", lineage_id="L", ordinal=1, user_version=1,
            source_disposition="NO_LEGACY_SOURCE", schema_digest=b"a"*32,
            source_digest=b"b"*32, active_digest=b"c"*32, metadata_digest=b"d"*32,
            ledger_digest=b"e"*32, active_business_table_count=0,
        )
        self.assertTrue(raw.startswith(b'{"active_business_table_count_decimal":'))
        self.assertIn(b'"integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"}', raw)


class IndependentJcsStringVectorTests(unittest.TestCase):
    def test_rfc8785_escaped_string_vector_without_production_imports(self):
        from scripts.migrations.c1_independent_oracle import _jcs_quote_string
        value = "\b\t\n\f\r\x00\"\\/"
        self.assertEqual(
            _jcs_quote_string(value),
            r'"\b\t\n\f\r\u0000\"\\/"',
        )

    def test_rfc8785_unicode_scalar_string_vector(self):
        from scripts.migrations.c1_independent_oracle import _jcs_quote_string
        self.assertEqual(_jcs_quote_string("€😀"), '"€😀"')
        with self.assertRaisesRegex(ValueError, "Unicode scalar"):
            _jcs_quote_string(chr(0xD800))

    def test_jcs_string_object_requires_ascii_keys_and_string_values(self):
        from scripts.migrations.c1_independent_oracle import _jcs_serialize_string_object
        self.assertEqual(
            _jcs_serialize_string_object({"z": "last", "a": "first"}),
            '{"a":"first","z":"last"}',
        )
        with self.assertRaisesRegex(ValueError, "ASCII"):
            _jcs_serialize_string_object({"é": "value"})
        with self.assertRaisesRegex(ValueError, "string"):
            _jcs_serialize_string_object({"a": 1})


class DigestPreimageEvidenceTests(unittest.TestCase):
    def test_domain_separated_preimage_is_exact_and_digest_uses_it(self):
        import hashlib
        from scripts.migrations.c1_independent_oracle import digest, digest_preimage, u64
        payload = b"abc"
        expected = b"TEST-DOMAIN\x00v1\x00" + u64(3) + payload
        self.assertEqual(
            expected.hex(),
            "544553542d444f4d41494e007631000000000000000003616263",
        )
        self.assertEqual(digest_preimage("TEST-DOMAIN", payload), expected)
        self.assertEqual(digest("TEST-DOMAIN", payload), hashlib.sha256(expected).digest())


class RowDigestPreimageTests(unittest.TestCase):
    def test_projected_row_stream_exposes_exact_row_preimages(self):
        import hashlib
        from scripts.migrations.c1_independent_oracle import (
            digest_preimage, _projected_row_stream_evidence,
        )
        import sqlite3
        connection = sqlite3.connect(":memory:")
        try:
            connection.execute("CREATE TABLE sample (value TEXT) STRICT")
            connection.execute("INSERT INTO sample VALUES ('x')")
            evidence = _projected_row_stream_evidence(connection, "sample", ("value",))
            self.assertEqual(len(evidence["row_preimages"]), 1)
            self.assertEqual(
                hashlib.sha256(evidence["row_preimages"][0]).digest(),
                evidence["row_digests"][0],
            )
            self.assertEqual(
                evidence["row_preimages"][0],
                digest_preimage("CLEA-SQLITE-ROW", evidence["rows"][0]),
            )
        finally:
            connection.close()


class JsonEvidenceEncodingTests(unittest.TestCase):
    def test_byte_values_are_lossless_hex_with_exact_lengths(self):
        from scripts.migrations.c1_independent_oracle import encode_evidence_tree
        source = {
            "payload": b"\x00abc",
            "nested": [b"", {"preimage": b"\xff\x00"}],
            "count": 2,
            "ok": True,
        }
        encoded = encode_evidence_tree(source)
        self.assertEqual(encoded["payload"], {"hex": "00616263", "byte_length": 4})
        self.assertEqual(encoded["nested"][0], {"hex": "", "byte_length": 0})
        self.assertEqual(encoded["nested"][1]["preimage"],
                         {"hex": "ff00", "byte_length": 2})
        self.assertEqual(encoded["count"], 2)
        self.assertIs(encoded["ok"], True)
        self.assertEqual(source["payload"], b"\x00abc")
        reverse = {
            "ok": True,
            "count": 2,
            "nested": [b"", {"preimage": b"\xff\x00"}],
            "payload": b"\x00abc",
        }
        self.assertEqual(
            list(encode_evidence_tree(reverse)),
            ["count", "nested", "ok", "payload"],
        )

    def test_unsupported_evidence_types_fail_closed(self):
        from scripts.migrations.c1_independent_oracle import encode_evidence_tree
        with self.assertRaisesRegex(TypeError, "unsupported oracle evidence"):
            encode_evidence_tree(object())
        with self.assertRaisesRegex(TypeError, "mapping keys must be strings"):
            encode_evidence_tree({1: "not a JSON object key"})



class Ordinal3IndependentOracleBoundaryTests(unittest.TestCase):
    def test_ordinal3_schema_admission_rejects_wrong_physical_version(self):
        from scripts.migrations.c1_independent_oracle import admit_ordinal3_schema
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "not_ordinal3.sqlite"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=2")
            db.commit()
            db.close()
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("PRAGMA query_only=ON")
                with self.assertRaisesRegex(RuntimeError, "physical user_version mismatch"):
                    admit_ordinal3_schema(connection)
            finally:
                connection.close()

    def test_ordinal3_envelope_has_profile_three_and_exact_scope(self):
        import json
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        raw, fingerprint = build_semantic_envelope(
            scope="ORDINAL_3_POST", lineage_id="clea-c1-lineage-v1",
            ordinal=3, user_version=3, source_disposition="NO_LEGACY_SOURCE",
            schema_digest=b"a" * 32, source_digest=b"b" * 32,
            active_digest=b"c" * 32, metadata_digest=b"d" * 32,
            ledger_digest=b"e" * 32, active_business_table_count=21,
        )
        envelope = json.loads(raw)
        self.assertEqual(len(envelope), 15)
        self.assertEqual(envelope["profile_id"], "clea-sqlite-semantic-fingerprint/3")
        self.assertEqual(envelope["scope"], "ORDINAL_3_POST")
        self.assertEqual(envelope["ordinal_decimal"], "3")
        self.assertEqual(envelope["user_version_decimal"], "3")
        self.assertEqual(envelope["active_business_table_count_decimal"], "21")
        self.assertEqual(len(fingerprint), 32)

    def test_ordinal3_envelope_rejects_wrong_active_table_count(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "active business table count"):
            build_semantic_envelope(
                scope="ORDINAL_3_POST", lineage_id="clea-c1-lineage-v1",
                ordinal=3, user_version=3, source_disposition="NO_LEGACY_SOURCE",
                schema_digest=b"a" * 32, source_digest=b"b" * 32,
                active_digest=b"c" * 32, metadata_digest=b"d" * 32,
                ledger_digest=b"e" * 32, active_business_table_count=20,
            )

    def test_ordinal3_scope_rejects_wrong_ordinal_and_user_version(self):
        from scripts.migrations.c1_independent_oracle import build_semantic_envelope
        with self.assertRaisesRegex(ValueError, "ordinal and user_version"):
            build_semantic_envelope(
                scope="ORDINAL_3_POST", lineage_id="clea-c1-lineage-v1",
                ordinal=2, user_version=3, source_disposition="NO_LEGACY_SOURCE",
                schema_digest=b"a" * 32, source_digest=b"b" * 32,
                active_digest=b"c" * 32, metadata_digest=b"d" * 32,
                ledger_digest=b"e" * 32, active_business_table_count=21,
            )


class Ordinal3IndependentMetadataProjectionTests(unittest.TestCase):
    def test_seven_table_metadata_projection_binds_three_ledger_rows_and_singleton(self):
        from scripts.migrations.c1_independent_oracle import (
            CONTROL_PROJECTIONS, build_metadata_inventory,
        )
        db = sqlite3.connect(":memory:")
        created = "2026-12-16T00:00:00.000Z"
        try:
            for table, columns in CONTROL_PROJECTIONS.items():
                declarations = []
                for column in columns:
                    kind = "INTEGER" if column == "ordinal" else "TEXT"
                    declarations.append('"' + column + '" ' + kind)
                db.execute(
                    'CREATE TABLE "' + table + '" (' + ", ".join(declarations) + ')'
                )
            db.execute(
                "CREATE TABLE installation_metadata (key TEXT, value TEXT, updated_at_utc TEXT)"
            )
            db.execute(
                "ALTER TABLE process_creation_observation_state ADD COLUMN last_sequence INTEGER"
            )
            db.execute(
                "INSERT INTO process_creation_observation_state (singleton, last_sequence) VALUES (1, 0)"
            )
            db.execute(
                "INSERT INTO c1_migration_ledger VALUES "
                "('L',1,'c1_0001_lineage_bootstrap_v1',?,NULL,NULL,NULL),"
                "('L',2,'c1_0002_core_schema_baseline_v1',?,1,'c1_0001_lineage_bootstrap_v1',?),"
                "('L',3,'c1_0003_process_creation_observation_v1',?,2,'c1_0002_core_schema_baseline_v1',?)",
                ("a" * 64, "b" * 64, "a" * 64, "c" * 64, "b" * 64),
            )
            metadata = [
                ("installation_id", "00000000-0000-4000-8000-000000000001", created),
                ("database_created_at_utc", created, created),
                ("last_event_sequence", "0", created),
                ("last_event_hash", "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8", created),
                ("genesis_version", "clea-audit-genesis-v1", created),
                ("canonicalization_version", "clea-event-jcs-v1", created),
                ("hash_algorithm_version", "clea-event-hash-v1", created),
                ("audit_hash_profile_range:0000000000000000001",
                 '{"canonicalization_version":"clea-event-jcs-v1","hash_algorithm_version":"clea-event-hash-v1","start_sequence":1}', created),
                ("schema_format_version", "c1/clea-c1-lineage-v1/2", created),
            ]
            db.executemany("INSERT INTO installation_metadata VALUES (?,?,?)", metadata)
            first = build_metadata_inventory(db, "ORDINAL_3_POST")
            self.assertEqual(first["pair_count"], 7)
            self.assertEqual(first["table_streams"]["c1_migration_ledger"]["row_count"], 3)
            self.assertEqual(
                first["table_streams"]["process_creation_observation_state"]["row_count"], 1
            )
            db.execute(
                "UPDATE process_creation_observation_state SET last_sequence=7"
            )
            second = build_metadata_inventory(db, "ORDINAL_3_POST")
            self.assertEqual(first["digest"], second["digest"])
            self.assertEqual(
                first["ledger_projection_digest"], second["ledger_projection_digest"]
            )
        finally:
            db.close()
