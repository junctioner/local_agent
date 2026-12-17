"""Windows-safe subprocess smoke test for the real Native Messaging Host entrypoint.

This test launches the host as a child process and exercises the framed stdio
protocol. It deliberately negotiates health_check only, so it cannot create
the task database or submit/execute a task.
"""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "host" / "clea_native_host.py"


def encode_frame(message: dict) -> bytes:
    payload = json.dumps(
        message, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return struct.pack("<I", len(payload)) + payload


def decode_frames(data: bytes) -> list[dict]:
    messages: list[dict] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError("Host emitted an incomplete frame header")
        size = struct.unpack("<I", data[offset:offset + 4])[0]
        offset += 4
        if size <= 0 or len(data) - offset < size:
            raise AssertionError("Host emitted an incomplete frame payload")
        messages.append(json.loads(data[offset:offset + size].decode("utf-8")))
        offset += size
    return messages


class NativeHostProcessSmokeTests(unittest.TestCase):
    def test_real_process_handshake_and_ping_are_receive_only(self):
        with tempfile.TemporaryDirectory(prefix="clea-host-smoke-") as data_root:
            env = os.environ.copy()
            env["LOCALAPPDATA"] = data_root
            env.pop("XDG_DATA_HOME", None)

            requests = b"".join(
                [
                    encode_frame(
                        {
                            "protocol": "CLEA-NM",
                            "version": 1,
                            "message_type": "hello",
                            "request_id": "smoke-hello-001",
                            "payload": {
                                "supported_versions": [1],
                                "extension_build": "windows-process-smoke",
                                "requested_capabilities": ["health_check"],
                            },
                        }
                    ),
                    encode_frame(
                        {
                            "protocol": "CLEA-NM",
                            "version": 1,
                            "message_type": "ping",
                            "request_id": "smoke-ping-001",
                            "payload": {},
                        }
                    ),
                ]
            )

            completed = subprocess.run(
                [sys.executable, str(HOST)],
                input=requests,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(ROOT),
                env=env,
                timeout=15,
                check=False,
            )

            self.assertEqual(
                completed.returncode,
                0,
                msg=completed.stderr.decode("utf-8", errors="replace"),
            )
            self.assertEqual(completed.stderr, b"", "Host must keep diagnostics off stderr on success")
            responses = decode_frames(completed.stdout)
            self.assertEqual(len(responses), 2)

            hello_ack, pong = responses
            self.assertEqual(hello_ack["message_type"], "hello_ack")
            self.assertEqual(hello_ack["request_id"], "smoke-hello-001")
            self.assertEqual(hello_ack["payload"]["capabilities"], ["health_check"])
            self.assertIs(hello_ack["payload"]["execution_enabled"], False)

            self.assertEqual(pong["message_type"], "pong")
            self.assertEqual(pong["request_id"], "smoke-ping-001")
            self.assertIs(pong["payload"]["execution_enabled"], False)
            self.assertGreaterEqual(pong["payload"]["host_uptime_seconds"], 0)

            database_path = Path(data_root) / "CLEA" / "state.sqlite3"
            self.assertFalse(
                database_path.exists(),
                "A health-only process smoke test must not initialize the task database",
            )


if __name__ == "__main__":
    unittest.main()
