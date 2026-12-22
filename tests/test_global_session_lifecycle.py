"""Host lifecycle contract for the single global PowerShell interpreter."""
from __future__ import annotations

import io
import unittest
from unittest.mock import patch

from host.clea_native_host import Session, handle_message, serve


def envelope(message_type: str, request_id: str, payload: dict) -> dict:
    return {
        "protocol": "CLEA-NM",
        "version": 1,
        "message_type": message_type,
        "request_id": request_id,
        "payload": payload,
    }


class FakeGlobalPowerShellManager:
    def __init__(self):
        self.close_calls = []
        self.closed = False

    def close_all(self, reason="host_shutdown"):
        self.close_calls.append(reason)
        self.closed = True
        return 1

    def execute_block(self, **kwargs):
        raise AssertionError("A lifecycle test must never dispatch a command")


class GlobalHostSessionLifecycleTests(unittest.TestCase):
    def test_host_shutdown_closes_global_interpreter_and_restart_creates_a_new_one(self):
        managers = []

        def manager_factory():
            manager = FakeGlobalPowerShellManager()
            managers.append(manager)
            return manager

        with patch(
            "host.clea_host.application.powershell_session_manager.PowerShellSessionManager",
            side_effect=manager_factory,
        ):
            self.assertEqual(serve(io.BytesIO(b""), io.BytesIO(), io.StringIO()), 0)
            self.assertEqual(serve(io.BytesIO(b""), io.BytesIO(), io.StringIO()), 0)

        self.assertEqual(len(managers), 2)
        self.assertIsNot(managers[0], managers[1])
        self.assertTrue(all(manager.closed for manager in managers))
        self.assertEqual(
            [manager.close_calls for manager in managers],
            [["host_shutdown"], ["host_shutdown"]],
        )

    def test_host_restart_changes_instance_identity_and_does_not_reuse_old_session(self):
        first_session = Session()
        second_session = Session()
        self.assertNotEqual(first_session.instance_id, second_session.instance_id)

        request = envelope("hello", "host-generation-hello", {
            "supported_versions": [1],
            "extension_build": "lifecycle-test",
            "requested_capabilities": ["health_check"],
        })
        first = handle_message(request, first_session)
        second = handle_message(request, second_session)

        self.assertEqual(first["payload"]["host_instance_id"], first_session.instance_id)
        self.assertEqual(second["payload"]["host_instance_id"], second_session.instance_id)
        self.assertNotEqual(
            first["payload"]["host_instance_id"],
            second["payload"]["host_instance_id"],
        )
        self.assertIsNone(first_session.powershell_session_manager)
        self.assertIsNone(second_session.powershell_session_manager)


if __name__ == "__main__":
    unittest.main()
