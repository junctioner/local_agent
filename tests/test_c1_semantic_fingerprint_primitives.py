from __future__ import annotations

import math
import unittest

from host.clea_host.infrastructure.c1_semantic_fingerprint import (
    counted, domain_digest_hex, frame, record, row, sqlite_value, u64be,
)


class C1SemanticFingerprintPrimitiveTests(unittest.TestCase):
    def test_u64_frame_and_typed_values(self) -> None:
        self.assertEqual(frame(b"abc").hex(), "0000000000000003616263")
        self.assertEqual(sqlite_value(None).hex(), "000000000000000000")
        self.assertEqual(
            sqlite_value(-2).hex(),
            "010000000000000008fffffffffffffffe",
        )
        self.assertEqual(
            sqlite_value("a\\x00b").hex(),
            "030000000000000003610062",
        )
        self.assertEqual(sqlite_value(b"\\x00").hex(), "04000000000000000100")

    def test_record_row_and_domain_digest_golden_vector(self) -> None:
        values = [None, -2, "a\\x00b"]
        encoded_record = record([("n", None), ("i", -2), ("t", "a\\x00b")])
        encoded_row = row(values)
        self.assertEqual(
            encoded_record.hex(),
            "43524431000000000000000300000000000000016e000000000000000000000000000000000169010000000000000008fffffffffffffffe000000000000000174030000000000000003610062",
        )
        self.assertEqual(
            encoded_row.hex(),
            "524f5731000000000000000300000000000000000000000000000000000000000000000001010000000000000008fffffffffffffffe0000000000000002030000000000000003610062",
        )
        self.assertEqual(
            domain_digest_hex("CLEA-SQLITE-ROW", encoded_row),
            "598dd33e6ce7e59c6ee554a078635d285a5348c45e4c943a54dcd44a11440d13",
        )

    def test_rejects_invalid_inputs_and_preserves_signed_zero(self) -> None:
        with self.assertRaises(ValueError):
            u64be(-1)
        with self.assertRaises(ValueError):
            sqlite_value(1 << 63)
        with self.assertRaises(ValueError):
            sqlite_value(math.inf)
        with self.assertRaises(ValueError):
            record([("x", 1), ("x", 2)])
        self.assertNotEqual(sqlite_value(0.0), sqlite_value(-0.0))
        self.assertEqual(counted([]), b"\\x00" * 8)


if __name__ == "__main__":
    unittest.main()
