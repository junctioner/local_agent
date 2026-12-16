"""Tests for the WP03 audit event hash-chain primitives."""
import unittest

from host.clea_host.infrastructure.audit.event_hash import (
    GENESIS_HASH,
    HASH_ALGORITHM_VERSION,
    event_hash,
    frame,
    genesis_hash,
)


class EventHashPrimitiveTests(unittest.TestCase):
    def test_genesis_hash_matches_frozen_vector(self):
        self.assertEqual(HASH_ALGORITHM_VERSION, "clea-event-hash-v1")
        self.assertEqual(genesis_hash(), GENESIS_HASH)
        self.assertEqual(
            GENESIS_HASH,
            "6d9cb4fa7959fa1ea1c5a233224cc403366e8362eb9bdce12f3577f77286d7f8",
        )

    def test_frame_uses_unsigned_64_bit_big_endian_length(self):
        self.assertEqual(frame(b""), b"\\x00" * 8)
        self.assertEqual(frame(b"abc"), b"\\x00" * 7 + b"\\x03abc")

    def test_event_hash_matches_independent_fixed_vector(self):
        self.assertEqual(
            event_hash(
                b'{"a":1}',
                GENESIS_HASH,
            ),
            "a961d1cf7c6210936da8263d07db0c9debd23705e896375d71db406bf1887abc",
        )

    def test_rejects_non_bytes_or_empty_canonical_event(self):
        for value in ("{}", bytearray(b"{}"), b""):
            with self.subTest(value=value), self.assertRaises(TypeError):
                event_hash(value, GENESIS_HASH)

    def test_rejects_noncanonical_hash_text(self):
        for value in ("A" * 64, "0" * 63, "g" * 64, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                event_hash(b"{}", value)

    def test_frame_rejects_non_bytes(self):
        with self.assertRaises(TypeError):
            frame("abc")


if __name__ == "__main__":
    unittest.main()
