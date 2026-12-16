from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.migrations.c1_independent_oracle import (
    admit_ordinal2_schema, counted, digest, frame, inspect_database, record, row, u64, value_bytes,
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
            self.assertEqual(
                result["schema_object_stream"]["byte_length"],
                len(bytes.fromhex(result["schema_object_stream"]["hex"])),
            )
            self.assertEqual(result["database_file_sha256_before"], result["database_file_sha256_after"])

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
                    admit_ordinal2_schema(connection, expected_user_version=1)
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
