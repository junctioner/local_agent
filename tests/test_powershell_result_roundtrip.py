"""End-to-end Native Host PowerShell execution and durable result recovery."""
from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from host.clea_native_host import Session, handle_message
from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
from host.clea_host.application.powershell_session_manager import PowerShellSessionManager


def envelope(message_type, request_id, payload):
    return {
        "protocol": "CLEA-NM",
        "version": 1,
        "message_type": message_type,
        "request_id": request_id,
        "payload": payload,
    }


class FakeGlobalPowerShellSessionManager:
    """Deterministic stand-in for the single prewarmed global interpreter."""

    def __init__(self):
        self.calls = []

    def execute_block(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "status": "completed",
            "exit_code": 0,
            "stdout": "CLEA_REAL_RESULT_MARKER",
            "stderr": "",
            "duration_ms": 17,
        }

    def close_all(self, reason):
        return 1


class PowerShellResultRoundTripTests(unittest.TestCase):
    def test_native_host_executes_once_persists_and_recovers_same_result(self):
        with tempfile.TemporaryDirectory() as directory:
            working_directory = str(Path(directory).resolve())
            # The Windows CI job exercises the actual long-lived PowerShell process;
            # non-Windows developer runs retain the deterministic protocol seam.
            manager = PowerShellSessionManager() if os.name == "nt" else FakeGlobalPowerShellSessionManager()
            runtime = NativeHostTaskIntakeRuntime(
                Path(directory) / "state-v2.sqlite3",
                powershell_session_manager=manager,
            )
            session = Session(task_intake_runtime=runtime)
            script = 'Write-Output "CLEA_REAL_RESULT_MARKER"'
            task = {
                "protocol": "CLEA",
                "version": "1.0",
                "task_id": "clea-ps-roundtrip-0001",
                "task_type": "command",
                "title": "PowerShell result round trip",
                "executor": "powershell",
                "action": "run_script",
                "parameters": {
                    "script": script,
                    "working_directory": working_directory,
                },
                "confirmation": "required",
                "result_mode": "draft",
                "metadata": {"source_kind": "powershell_code_block"},
            }
            script_hash = hashlib.sha256(script.encode("utf-8")).hexdigest()

            hello = handle_message(envelope("hello", "roundtrip-hello", {
                "supported_versions": [1],
                "extension_build": "integration-test",
                "requested_capabilities": [
                    "task_submit", "extension_review_record",
                    "execution_intent_record", "powershell_execution",
                    "powershell_execution_result_query",
                ],
            }), session)
            self.assertEqual(hello["message_type"], "hello_ack")
            self.assertEqual(set(hello["payload"]["capabilities"]), {
                "task_submit", "extension_review_record", "execution_intent_record",
                "powershell_execution", "powershell_execution_result_query",
            })

            submitted = handle_message(envelope("task_submit", "roundtrip-submit", {
                "task": task,
            }), session)
            self.assertEqual(submitted["message_type"], "task_ack")
            self.assertTrue(submitted["payload"]["accepted"])
            revision = submitted["payload"]["request_revision"]
            digest = submitted["payload"]["task_digest"]

            reviewed = handle_message(envelope("extension_review_approve", "roundtrip-review", {
                "task_id": task["task_id"],
                "request_revision": revision,
                "task_digest": digest,
                "script_sha256": script_hash,
                "reviewer_id": "roundtrip-test-reviewer",
                "reviewed_at_utc": "2026-12-22T00:00:00.000Z",
            }), session)
            self.assertEqual(reviewed["message_type"], "extension_review_ack")
            self.assertTrue(reviewed["payload"]["recorded"])

            intent = handle_message(envelope("execution_intent_request", "roundtrip-intent", {
                "task_id": task["task_id"],
                "request_revision": revision,
                "task_digest": digest,
                "script_sha256": script_hash,
                "review_authorization_record_id": reviewed["payload"]["authorization_record_id"],
                "reviewer_id": "roundtrip-test-reviewer",
                "requested_at_utc": "2026-12-22T00:00:01.000Z",
            }), session)
            self.assertEqual(intent["message_type"], "execution_intent_ack")
            self.assertTrue(intent["payload"]["recorded"])

            executed = handle_message(envelope("powershell_execution_request", "roundtrip-execute", {
                "task_id": task["task_id"],
                "request_revision": revision,
                "task_digest": digest,
                "script_sha256": script_hash,
                "review_authorization_record_id": reviewed["payload"]["authorization_record_id"],
                "execution_intent_id": intent["payload"]["execution_intent_id"],
                "timeout_seconds": 30,
            }), session)
            self.assertEqual(executed["message_type"], "powershell_execution_result")
            self.assertEqual(executed["payload"]["status"], "completed")
            self.assertEqual(executed["payload"]["stdout"].rstrip("\r\n"), "CLEA_REAL_RESULT_MARKER")
            self.assertFalse(executed["payload"]["execution_enabled"])
            self.assertTrue(executed["payload"]["execution_verified"])
            if isinstance(manager, FakeGlobalPowerShellSessionManager):
                self.assertEqual(len(manager.calls), 1)

            recovered = handle_message(envelope(
                "powershell_execution_result_get", "roundtrip-query",
                {"task_id": task["task_id"]},
            ), session)
            self.assertEqual(recovered["message_type"], "powershell_execution_result_query_ack")
            self.assertTrue(recovered["payload"]["found"])
            self.assertEqual(
                recovered["payload"]["result"]["attempt_id"],
                executed["payload"]["attempt_id"],
            )
            self.assertEqual(
                recovered["payload"]["result"]["stdout"],
                executed["payload"]["stdout"],
            )
            self.assertEqual(
                recovered["payload"]["result"]["exit_code"],
                executed["payload"]["exit_code"],
            )
            self.assertTrue(recovered["payload"]["execution_verified"])
            self.assertFalse(recovered["payload"]["execution_enabled"])
            if isinstance(manager, FakeGlobalPowerShellSessionManager):
                self.assertEqual(len(manager.calls), 1)

            duplicate = handle_message(envelope(
                "powershell_execution_request", "roundtrip-replay",
                {
                    "task_id": task["task_id"],
                    "request_revision": revision,
                    "task_digest": digest,
                    "script_sha256": script_hash,
                    "review_authorization_record_id": reviewed["payload"]["authorization_record_id"],
                    "execution_intent_id": intent["payload"]["execution_intent_id"],
                    "timeout_seconds": 30,
                },
            ), session)
            self.assertEqual(duplicate["message_type"], "host_error")
            self.assertEqual(duplicate["payload"]["code"], "TEMPORARY_PERMIT_ALREADY_CONSUMED")
            if isinstance(manager, FakeGlobalPowerShellSessionManager):
                self.assertEqual(len(manager.calls), 1)
            manager.close_all("test_complete")


if __name__ == "__main__":
    unittest.main()
