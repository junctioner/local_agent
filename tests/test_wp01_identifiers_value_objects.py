import dataclasses
import unittest

from host.clea_host.domain.identifiers import (
    DatabaseId, EventId, HostSessionId, InstallationId, OpaqueId, RequestId, TaskId,
)
from host.clea_host.domain.value_objects import (
    HexDigest, Int32, MonotonicDeadline, PositiveInt, PrefixedDigest,
    UInt32, UInt63, UtcTimestamp,
)
from host.clea_host.infrastructure.clock import SystemClock
from host.clea_host.infrastructure.id_generator import SecureIdGenerator


class IdentifierTests(unittest.TestCase):
    def test_opaque_id_boundaries(self):
        self.assertEqual(OpaqueId("A" * 128).value, "A" * 128)
        for value in ("", "A" * 129, "with space", "line\nfeed", "é"):
            with self.subTest(value=value), self.assertRaises((TypeError, ValueError)):
                OpaqueId(value)

    def test_task_id_preserves_protocol_10_constraints(self):
        self.assertEqual(TaskId("task-1234").value, "task-1234")
        for value in ("short", "bad id!!", "a" * 129):
            with self.subTest(value=value), self.assertRaises(ValueError):
                TaskId(value)

    def test_identifier_types_are_not_interchangeable(self):
        self.assertNotEqual(RequestId("same-value"), EventId("same-value"))
        with self.assertRaises((dataclasses.FrozenInstanceError, AttributeError)):
            EventId("event-1").value = "changed"

    def test_secure_id_generator_returns_typed_values(self):
        generator = SecureIdGenerator()
        generated = [generator.new_event_id() for _ in range(32)]
        self.assertTrue(all(isinstance(item, EventId) for item in generated))
        self.assertEqual(len({item.value for item in generated}), len(generated))
        database_id = generator.new_database_id()
        installation_id = generator.new_installation_id()
        self.assertIsInstance(database_id, DatabaseId)
        self.assertIsInstance(installation_id, InstallationId)
        self.assertNotEqual(database_id, installation_id)


class ValueObjectTests(unittest.TestCase):
    def test_digest_formats(self):
        digest = "a" * 64
        self.assertEqual(HexDigest(digest).value, digest)
        self.assertEqual(PrefixedDigest("sha256:" + digest).value, "sha256:" + digest)
        for value in ("A" * 64, "a" * 63, "sha256:" + "A" * 64):
            with self.subTest(value=value), self.assertRaises(ValueError):
                HexDigest(value)
        with self.assertRaises(ValueError):
            PrefixedDigest(digest)

    def test_utc_timestamp_requires_exact_milliseconds_and_valid_date(self):
        self.assertEqual(UtcTimestamp("2026-12-11T12:30:45.123Z").value,
                         "2026-12-11T12:30:45.123Z")
        for value in ("2026-12-11T12:30:45Z", "2026-12-11T12:30:45.12Z",
                      "2026-02-30T12:30:45.123Z", "2026-12-11T12:30:45.123+00:00"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                UtcTimestamp(value)

    def test_integer_wrappers_reject_bool_and_out_of_range(self):
        self.assertEqual(PositiveInt(1).value, 1)
        self.assertEqual(UInt32(2**32 - 1).value, 2**32 - 1)
        self.assertEqual(UInt63(2**63 - 1).value, 2**63 - 1)
        self.assertEqual(Int32(-(2**31)).value, -(2**31))
        for factory, value in ((PositiveInt, True), (UInt32, True), (UInt63, True),
                               (Int32, False), (UInt32, -1), (UInt63, 2**63),
                               (Int32, 2**31)):
            with self.subTest(factory=factory.__name__, value=value), self.assertRaises(ValueError):
                factory(value)

    def test_monotonic_deadline_is_bound_to_host_session(self):
        session = HostSessionId("host-session-1")
        deadline = MonotonicDeadline(UInt63(123), session)
        self.assertEqual(deadline.host_session_id, session)
        with self.assertRaises(TypeError):
            MonotonicDeadline(123, session)

    def test_system_clock_separates_wall_and_monotonic_time(self):
        session = HostSessionId("host-session-1")
        clock = SystemClock(session)
        self.assertTrue(UtcTimestamp(clock.utc_now().value))
        self.assertGreaterEqual(clock.monotonic_ns().value, 0)
        self.assertEqual(clock.host_session_id(), session)


if __name__ == "__main__":
    unittest.main()
