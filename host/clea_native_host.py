#!/usr/bin/env python3
"""CLEA Native Messaging Host: protocol handshake and health check only.

This process deliberately has no executor, filesystem task API, shell access,
network listener, or task-dispatch implementation.
"""
from __future__ import annotations

import json
import secrets
import struct
import sys
import time
from dataclasses import dataclass, field
from typing import Any

PROTOCOL = "CLEA-NM"
VERSION = 1
MAX_FRAME_BYTES = 256 * 1024
HOST_VERSION = "0.1.0"
ALLOWED_CAPABILITIES = frozenset({"health_check"})
ALLOWED_TOP_LEVEL = frozenset(
    {"protocol", "version", "message_type", "request_id", "payload"}
)


class ProtocolError(Exception):
    """A safe, non-sensitive protocol error."""

    def __init__(self, code: str, message: str, *, close: bool = False):
        super().__init__(message)
        self.code = code
        self.message = message
        self.close = close


@dataclass
class Session:
    started_at: float = field(default_factory=time.monotonic)
    instance_id: str = field(default_factory=lambda: secrets.token_hex(16))
    ready: bool = False
    seen_request_ids: set[str] = field(default_factory=set)


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key")
        result[key] = value
    return result


def read_exact(stream: Any, count: int) -> bytes:
    chunks = bytearray()
    while len(chunks) < count:
        part = stream.read(count - len(chunks))
        if not part:
            if not chunks:
                raise EOFError
            raise ProtocolError("INVALID_FRAME", "Unexpected end of frame", close=True)
        chunks.extend(part)
    return bytes(chunks)


def read_frame(stream: Any) -> dict[str, Any] | None:
    """Read one Native Messaging frame; None means clean EOF between frames."""
    first = stream.read(4)
    if first == b"":
        return None
    if len(first) != 4:
        raise ProtocolError("INVALID_FRAME", "Incomplete frame header", close=True)

    length = struct.unpack("<I", first)[0]
    if length == 0:
        raise ProtocolError("INVALID_FRAME", "Empty frame", close=True)
    if length > MAX_FRAME_BYTES:
        raise ProtocolError("MESSAGE_TOO_LARGE", "Frame exceeds CLEA size limit", close=True)

    raw = read_exact(stream, length)
    try:
        decoded = raw.decode("utf-8", errors="strict")
        message = json.loads(
            decoded,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise ProtocolError("INVALID_JSON", "Frame is not valid UTF-8 JSON", close=True)

    if not isinstance(message, dict):
        raise ProtocolError("INVALID_ENVELOPE", "Message must be a JSON object", close=True)
    return message


def write_frame(stream: Any, message: dict[str, Any]) -> None:
    raw = json.dumps(
        message, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    if not raw or len(raw) > MAX_FRAME_BYTES:
        raise ProtocolError("MESSAGE_TOO_LARGE", "Response exceeds CLEA size limit", close=True)
    stream.write(struct.pack("<I", len(raw)))
    stream.write(raw)
    stream.flush()


def _error(request_id: str, code: str, message: str, *, retryable: bool = False) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL,
        "version": VERSION,
        "message_type": "host_error",
        "request_id": request_id,
        "payload": {
            "code": code,
            "message": message,
            "retryable": retryable,
        },
    }


def _validate_envelope(message: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    if set(message) != ALLOWED_TOP_LEVEL:
        raise ProtocolError("INVALID_ENVELOPE", "Envelope fields are missing or unknown", close=True)
    if message.get("protocol") != PROTOCOL:
        raise ProtocolError("INVALID_ENVELOPE", "Protocol identifier is invalid", close=True)

    version = message.get("version")
    if type(version) is not int or version != VERSION:
        raise ProtocolError("UNSUPPORTED_VERSION", "Protocol version is not supported", close=True)

    message_type = message.get("message_type")
    request_id = message.get("request_id")
    payload = message.get("payload")
    if not isinstance(message_type, str):
        raise ProtocolError("INVALID_ENVELOPE", "Message type must be a string", close=True)
    if (
        not isinstance(request_id, str)
        or not 1 <= len(request_id) <= 128
        or any(ord(ch) < 0x21 or ord(ch) > 0x7E for ch in request_id)
    ):
        raise ProtocolError("REQUEST_ID_INVALID", "Request ID is invalid", close=True)
    if not isinstance(payload, dict):
        raise ProtocolError("INVALID_ENVELOPE", "Payload must be an object", close=True)
    return message_type, request_id, payload


def handle_message(message: dict[str, Any], session: Session) -> dict[str, Any]:
    """Process exactly one message. This function never dispatches a task."""
    message_type, request_id, payload = _validate_envelope(message)

    if request_id in session.seen_request_ids:
        return _error(request_id, "REQUEST_ID_INVALID", "Request ID was already used")
    session.seen_request_ids.add(request_id)

    if message_type == "hello":
        if session.ready:
            return _error(request_id, "HANDSHAKE_REQUIRED", "Handshake has already completed")

        if set(payload) != {
            "supported_versions", "extension_build", "requested_capabilities"
        }:
            return _error(request_id, "INVALID_ENVELOPE", "Hello payload fields are invalid")

        versions = payload["supported_versions"]
        build = payload["extension_build"]
        capabilities = payload["requested_capabilities"]
        if (
            not isinstance(versions, list)
            or not versions
            or any(type(item) is not int for item in versions)
            or not isinstance(build, str)
            or not 1 <= len(build) <= 64
            or not isinstance(capabilities, list)
            or any(not isinstance(item, str) for item in capabilities)
            or len(set(capabilities)) != len(capabilities)
            or not set(capabilities).issubset(ALLOWED_CAPABILITIES)
        ):
            return _error(request_id, "INVALID_ENVELOPE", "Hello payload values are invalid")

        if VERSION not in versions:
            return _error(request_id, "UNSUPPORTED_VERSION", "No mutually supported protocol version")

        session.ready = True
        return {
            "protocol": PROTOCOL,
            "version": VERSION,
            "message_type": "hello_ack",
            "request_id": request_id,
            "payload": {
                "selected_version": VERSION,
                "host_version": HOST_VERSION,
                "host_instance_id": session.instance_id,
                "capabilities": ["health_check"],
                "execution_enabled": False,
            },
        }

    if message_type == "ping":
        if not session.ready:
            return _error(request_id, "HANDSHAKE_REQUIRED", "Handshake is required")
        if set(payload) - {"client_timestamp"}:
            return _error(request_id, "INVALID_ENVELOPE", "Ping payload fields are invalid")
        if "client_timestamp" in payload and type(payload["client_timestamp"]) not in (int, float):
            return _error(request_id, "INVALID_ENVELOPE", "Client timestamp must be numeric")

        return {
            "protocol": PROTOCOL,
            "version": VERSION,
            "message_type": "pong",
            "request_id": request_id,
            "payload": {
                "host_uptime_seconds": round(max(0.0, time.monotonic() - session.started_at), 3),
                "execution_enabled": False,
            },
        }

    return _error(request_id, "MESSAGE_TYPE_NOT_ALLOWED", "Message type is not allowed")


def serve(input_stream: Any = None, output_stream: Any = None, error_stream: Any = None) -> int:
    input_stream = input_stream or sys.stdin.buffer
    output_stream = output_stream or sys.stdout.buffer
    error_stream = error_stream or sys.stderr
    session = Session()

    while True:
        try:
            message = read_frame(input_stream)
            if message is None:
                return 0
            response = handle_message(message, session)
            write_frame(output_stream, response)
        except EOFError:
            return 0
        except ProtocolError as exc:
            # Never write diagnostics to stdout: it is the framed protocol channel.
            print(f"CLEA Native Host: {exc.code}: {exc.message}", file=error_stream)
            return 1
        except Exception:
            print("CLEA Native Host: INTERNAL_ERROR", file=error_stream)
            return 1


if __name__ == "__main__":
    raise SystemExit(serve())
