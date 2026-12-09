import io
import json
import struct
import unittest

from host.clea_native_host import (
    MAX_FRAME_BYTES,
    ProtocolError,
    Session,
    handle_message,
    read_frame,
    serve,
    write_frame,
)


def envelope(message_type, request_id, payload, **extra):
    result = {
        "protocol": "CLEA-NM",
        "version": 1,
        "message_type": message_type,
        "request_id": request_id,
        "payload": payload,
    }
    result.update(extra)
    return result


def frame(message):
    raw = json.dumps(message, separators=(",", ":")).encode("utf-8")
    return struct.pack("<I", len(raw)) + raw


class NativeHostProtocolTests(unittest.TestCase):
    def hello(self, request_id="hello-1"):
        return envelope("hello", request_id, {
            "supported_versions": [1],
            "extension_build": "test",
            "requested_capabilities": ["health_check"],
        })

    def test_valid_hello_negotiates_health_check_only(self):
        session = Session()
        response = handle_message(self.hello(), session)
        self.assertEqual(response["message_type"], "hello_ack")
        self.assertEqual(response["payload"]["capabilities"], ["health_check"])
        self.assertFalse(response["payload"]["execution_enabled"])
        self.assertTrue(session.ready)

    def test_ping_requires_handshake(self):
        response = handle_message(
            envelope("ping", "ping-1", {}), Session()
        )
        self.assertEqual(response["message_type"], "host_error")
        self.assertEqual(response["payload"]["code"], "HANDSHAKE_REQUIRED")

    def test_ping_after_handshake_returns_pong(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(envelope("ping", "ping-2", {}), session)
        self.assertEqual(response["message_type"], "pong")
        self.assertFalse(response["payload"]["execution_enabled"])

    def test_unsupported_version_fails_closed(self):
        with self.assertRaises(ProtocolError) as caught:
            from host.clea_native_host import _validate_envelope
            _validate_envelope(envelope("hello", "x", {}, version=99))
        self.assertEqual(caught.exception.code, "UNSUPPORTED_VERSION")

    def test_unknown_message_type_is_rejected(self):
        response = handle_message(envelope("task_submit", "task-1", {}), Session())
        self.assertEqual(response["payload"]["code"], "MESSAGE_TYPE_NOT_ALLOWED")

    def test_unknown_envelope_field_is_rejected(self):
        with self.assertRaises(ProtocolError):
            from host.clea_native_host import _validate_envelope
            _validate_envelope(envelope("hello", "x", {}, extra="no"))

    def test_duplicate_request_id_is_rejected(self):
        session = Session()
        handle_message(self.hello(), session)
        response = handle_message(self.hello("hello-1"), session)
        self.assertEqual(response["payload"]["code"], "REQUEST_ID_INVALID")

    def test_frame_round_trip_and_little_endian_length(self):
        source = io.BytesIO()
        message = self.hello()
        write_frame(source, message)
        data = source.getvalue()
        self.assertEqual(struct.unpack("<I", data[:4])[0], len(data) - 4)
        self.assertEqual(read_frame(io.BytesIO(data)), message)

    def test_clean_eof_between_frames(self):
        self.assertIsNone(read_frame(io.BytesIO(b"")))

    def test_partial_header_is_rejected(self):
        with self.assertRaises(ProtocolError):
            read_frame(io.BytesIO(b"\x01\x00"))

    def test_oversized_frame_is_rejected_before_reading_body(self):
        data = struct.pack("<I", MAX_FRAME_BYTES + 1)
        with self.assertRaises(ProtocolError) as caught:
            read_frame(io.BytesIO(data))
        self.assertEqual(caught.exception.code, "MESSAGE_TOO_LARGE")

    def test_truncated_payload_is_not_treated_as_clean_eof(self):
        data = struct.pack("<I", 12) + b'{"x":'
        with self.assertRaises(ProtocolError) as caught:
            read_frame(io.BytesIO(data))
        self.assertEqual(caught.exception.code, "INVALID_FRAME")

    def test_invalid_utf8_or_json_is_rejected(self):
        raw = b"\xff"
        data = struct.pack("<I", len(raw)) + raw
        with self.assertRaises(ProtocolError):
            read_frame(io.BytesIO(data))

    def test_serve_handles_hello_then_ping(self):
        incoming = frame(self.hello()) + frame(envelope("ping", "ping-2", {}))
        stdout = io.BytesIO()
        stderr = io.StringIO()
        result = serve(io.BytesIO(incoming), stdout, stderr)
        self.assertEqual(result, 0)
        output = io.BytesIO(stdout.getvalue())
        first = read_frame(output)
        second = read_frame(output)
        self.assertEqual(first["message_type"], "hello_ack")
        self.assertEqual(second["message_type"], "pong")
        self.assertEqual(stderr.getvalue(), "")

    def test_no_task_execution_capability_is_advertised(self):
        session = Session()
        response = handle_message(self.hello(), session)
        self.assertNotIn("task_submit", response["payload"]["capabilities"])
        self.assertFalse(response["payload"]["execution_enabled"])


if __name__ == "__main__":
    unittest.main()
