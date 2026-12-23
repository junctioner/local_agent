"""Tests for the one-shot development-only PowerShell execution permit."""
from __future__ import annotations

import hashlib
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from host.clea_host.native_host_task_intake import NativeHostTaskIntakeRuntime
from host.clea_host.application.development_powershell_execution_service import (
    DevelopmentPowerShellExecutionService, PowerShellExecutionError,
)


class DevelopmentPowerShellExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = NativeHostTaskIntakeRuntime(Path(self.temp.name) / "clea.sqlite3")
        self.script = 'Write-Output "CLEA_POWERSHELL_EXECUTION_OK"\n'
        self.task = {
            "protocol": "CLEA", "version": "1.0",
            "task_id": "clea-dev-exec-task-01", "task_type": "command",
            "title": "Development PowerShell execution test", "executor": "powershell",
            "action": "run_script", "parameters": {"script": self.script, "working_directory": self.temp.name},
            "confirmation": "required", "result_mode": "draft",
            "metadata": {"source_kind": "powershell_code_block"},
        }
        self.task_receipt = self.runtime.submit(self.task)
        self.script_sha256 = hashlib.sha256(self.script.encode("utf-8")).hexdigest()
        self.reviewer_id = "clea-reviewer-test"
        self.review = self.runtime.record_extension_review_approval(
            task_id=self.task["task_id"], request_revision=1,
            task_digest=self.task_receipt["task_digest"],
            script_sha256=self.script_sha256, reviewer_id=self.reviewer_id,
            reviewed_at_utc="2026-12-21T12:00:00.000Z",
        )
        self.intent = self.runtime.request_execution_intent(
            task_id=self.task["task_id"], request_revision=1,
            task_digest=self.task_receipt["task_digest"],
            script_sha256=self.script_sha256,
            review_authorization_record_id=self.review["authorization_record_id"],
            reviewer_id=self.reviewer_id,
            requested_at_utc="2026-12-21T12:01:00.000Z",
        )

    def service(self, runner):
        return DevelopmentPowerShellExecutionService(
            uow_factory=self.runtime._write_uow_factory, runner=runner
        )

    def request(self, **overrides):
        args = {
            "task_id": self.task["task_id"], "request_revision": 1,
            "task_digest": self.task_receipt["task_digest"],
            "script_sha256": self.script_sha256,
            "review_authorization_record_id": self.review["authorization_record_id"],
            "execution_intent_id": self.intent["execution_intent_id"],
            "timeout_seconds": 30,
        }
        args.update(overrides)
        return args

    def test_executes_with_development_temporary_label_and_captures_output(self):
        seen = {}
        def runner(script, timeout, working_directory):
            seen['working_directory'] = working_directory
            seen["script"] = script
            seen["timeout"] = timeout
            return {"status": "completed", "exit_code": 0,
                    "stdout": "CLEA_POWERSHELL_EXECUTION_OK\n",
                    "stderr": "", "duration_ms": 12}
        result = self.service(runner).execute(**self.request())
        self.assertEqual(seen["script"], self.script)
        self.assertEqual(seen["working_directory"], self.temp.name)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["exit_code"], 0)
        self.assertIn("CLEA_POWERSHELL_EXECUTION_OK", result["stdout"])
        self.assertEqual(result["permit_kind"], "development_temporary")
        self.assertTrue(result["execution_verified"])
        self.assertFalse(result["execution_enabled"])

    def test_legacy_single_block_task_also_uses_global_session_manager(self):
        class RecordingSessionManager:
            def __init__(self):
                self.calls = []

            def execute_block(self, **kwargs):
                self.calls.append(kwargs)
                return {
                    "status": "completed", "exit_code": 0, "stdout": "global-session",
                    "stderr": "", "duration_ms": 1, "session_alive": True,
                    "session_reused": True, "blocks_executed": 5,
                    "session_scope": "global",
                }

        manager = RecordingSessionManager()
        service = DevelopmentPowerShellExecutionService(
            uow_factory=self.runtime._write_uow_factory,
            runner=lambda *args: self.fail("production path must not use one-shot runner"),
            session_manager=manager,
        )
        result = service.execute(**self.request())
        self.assertEqual(len(manager.calls), 1)
        self.assertEqual(manager.calls[0]["task_id"], self.task["task_id"])
        self.assertNotIn("task_group_id", manager.calls[0])
        self.assertEqual(result["stdout"], "global-session")
        self.assertEqual(result["session_scope"], "global")

    def test_session_context_is_checked_against_digest_bound_task_metadata(self):
        context = {
            "task_group_id": "clea-ps-group-response-12345678",
            "code_block_id": "clea-ps-block-task-12345678",
            "block_sequence": 2,
        }
        self.task["metadata"].update(context)
        # Re-submit under a fresh task ID so the canonical digest binds this metadata.
        task = {**self.task, "task_id": "clea-dev-session-task-01"}
        receipt = self.runtime.submit(task)
        script_hash = hashlib.sha256(self.script.encode("utf-8")).hexdigest()
        review = self.runtime.record_extension_review_approval(
            task_id=task["task_id"], request_revision=1,
            task_digest=receipt["task_digest"], script_sha256=script_hash,
            reviewer_id=self.reviewer_id, reviewed_at_utc="2026-12-21T12:00:00.000Z",
        )
        intent = self.runtime.request_execution_intent(
            task_id=task["task_id"], request_revision=1,
            task_digest=receipt["task_digest"], script_sha256=script_hash,
            review_authorization_record_id=review["authorization_record_id"],
            reviewer_id=self.reviewer_id, requested_at_utc="2026-12-21T12:01:00.000Z",
        )
        request = {
            "task_id": task["task_id"], "request_revision": 1,
            "task_digest": receipt["task_digest"], "script_sha256": script_hash,
            "review_authorization_record_id": review["authorization_record_id"],
            "execution_intent_id": intent["execution_intent_id"],
            "timeout_seconds": 30, "session_context": context,
        }
        class RecordingSessionManager:
            def __init__(self):
                self.calls = []

            def execute_block(self, **kwargs):
                self.calls.append(kwargs)
                return {
                    "status": "completed", "exit_code": 0, "stdout": "ok",
                    "stderr": "", "duration_ms": 1, "session_alive": True,
                    "session_reused": True, "blocks_executed": 3,
                    "block_sequence": 3,
                }

        manager = RecordingSessionManager()
        service = DevelopmentPowerShellExecutionService(
            uow_factory=self.runtime._write_uow_factory,
            runner=lambda *args: self.fail("one-shot runner must not be used for grouped blocks"),
            session_manager=manager,
        )
        result = service.execute(**request)
        self.assertEqual(result["session_context"], context)
        self.assertEqual(len(manager.calls), 1)
        self.assertEqual(manager.calls[0]["task_group_id"], context["task_group_id"])
        self.assertEqual(manager.calls[0]["block_sequence"], context["block_sequence"])
        self.assertEqual(result["blocks_executed"], 3)
        self.assertTrue(result["session_reused"])

    def test_rejects_session_context_not_bound_to_task_metadata(self):
        context = {
            "task_group_id": "clea-ps-group-response-87654321",
            "code_block_id": "clea-ps-block-task-12345678",
            "block_sequence": 2,
        }
        called = []
        with self.assertRaises(PowerShellExecutionError) as raised:
            self.service(lambda *args: called.append(True)).execute(
                **self.request(session_context=context)
            )
        self.assertEqual(raised.exception.code, "SESSION_CONTEXT_TASK_MISMATCH")
        self.assertEqual(called, [])

    def test_same_temporary_permit_cannot_execute_twice(self):
        service = self.service(lambda script, timeout, working_directory: {
            "status": "completed", "exit_code": 0, "stdout": "ok",
            "stderr": "", "duration_ms": 1})
        service.execute(**self.request())
        with self.assertRaises(PowerShellExecutionError) as raised:
            service.execute(**self.request())
        self.assertEqual(raised.exception.code, "TEMPORARY_PERMIT_ALREADY_CONSUMED")

    def test_rejects_digest_mismatch_before_runner(self):
        called = []
        service = self.service(lambda script, timeout, working_directory: called.append(True))
        with self.assertRaises(PowerShellExecutionError) as raised:
            service.execute(**self.request(script_sha256="0" * 64))
        self.assertEqual(raised.exception.code, "SCRIPT_DIGEST_MISMATCH")
        self.assertEqual(called, [])

    def test_rejects_unknown_intent(self):
        service = self.service(lambda script, timeout, working_directory: self.fail("runner must not be called"))
        with self.assertRaises(PowerShellExecutionError) as raised:
            service.execute(**self.request(execution_intent_id="unknown-intent-id"))
        self.assertEqual(raised.exception.code, "EXECUTION_INTENT_MISMATCH")

    def test_timeout_result_is_persisted(self):
        service = self.service(lambda script, timeout, working_directory: {
            "status": "timed_out", "exit_code": None, "stdout": "partial",
            "stderr": "", "duration_ms": 30000})
        result = service.execute(**self.request())
        self.assertEqual(result["status"], "timed_out")
        self.assertIsNone(result["exit_code"])

    @unittest.skipUnless(
        os.name == "nt" and (shutil.which("powershell.exe") or shutil.which("powershell")),
        "Windows PowerShell integration test requires Windows",
    )
    def test_windows_powershell_chinese_stdout_and_stderr_are_utf8(self):
        # Exercise the real redirected pipes, not only mocked runner output.
        script = (
            'Write-Output "中文输出测试：你好，世界！"\n'
            'Write-Output ([Console]::OutputEncoding.WebName)\n'
            'Write-Error -Message "中文错误输出测试" -ErrorAction Continue\n'
        )
        result = DevelopmentPowerShellExecutionService._run_process(
            script, 20, self.temp.name
        )
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["exit_code"], 0, result)
        self.assertIn("中文输出测试：你好，世界！", result["stdout"])
        self.assertIn("utf-8", result["stdout"].lower())
        self.assertIn("中文错误输出测试", result["stderr"])


    def test_rejects_missing_or_invalid_working_directory_before_runner(self):
        called = []
        invalid_task = {
            **self.task,
            "task_id": "clea-dev-exec-task-invalid-cwd",
            "parameters": {
                **self.task["parameters"],
                "working_directory": str(Path(self.temp.name) / "does-not-exist"),
            },
        }
        receipt = self.runtime.submit(invalid_task)
        review = self.runtime.record_extension_review_approval(
            task_id=invalid_task["task_id"], request_revision=1,
            task_digest=receipt["task_digest"],
            script_sha256=self.script_sha256, reviewer_id=self.reviewer_id,
            reviewed_at_utc="2026-12-21T12:02:00.000Z",
        )
        intent = self.runtime.request_execution_intent(
            task_id=invalid_task["task_id"], request_revision=1,
            task_digest=receipt["task_digest"],
            script_sha256=self.script_sha256,
            review_authorization_record_id=review["authorization_record_id"],
            reviewer_id=self.reviewer_id,
            requested_at_utc="2026-12-21T12:03:00.000Z",
        )
        service = self.service(lambda script, timeout, working_directory: called.append(True))
        with self.assertRaises(PowerShellExecutionError) as raised:
            service.execute(
                task_id=invalid_task["task_id"], request_revision=1,
                task_digest=receipt["task_digest"], script_sha256=self.script_sha256,
                review_authorization_record_id=review["authorization_record_id"],
                execution_intent_id=intent["execution_intent_id"],
            )
        self.assertEqual(raised.exception.code, "WORKING_DIRECTORY_INVALID")
        self.assertEqual(called, [])


    def test_execution_result_can_be_queried_after_service_instance_recreation(self):
        result = self.service(lambda script, timeout, working_directory: {
            "status": "completed", "exit_code": 0,
            "stdout": "恢复查询：成功\\n", "stderr": "", "duration_ms": 18,
        }).execute(**self.request())

        # A fresh runtime models a Native Host process restart against the same DB.
        restarted = NativeHostTaskIntakeRuntime(self.runtime.database_path)
        queried = restarted.get_development_powershell_execution_result(self.task["task_id"])

        self.assertTrue(queried["found"])
        self.assertEqual(queried["result"]["attempt_id"], result["attempt_id"])
        self.assertEqual(queried["result"]["status"], "completed")
        self.assertEqual(queried["result"]["exit_code"], 0)
        self.assertEqual(queried["result"]["duration_ms"], 18)
        self.assertIn("恢复查询：成功", queried["result"]["stdout"])
        self.assertEqual(queried["result"]["permit_kind"], "development_temporary")
        self.assertTrue(queried["execution_verified"])
        self.assertFalse(queried["execution_enabled"])

    def test_execution_result_query_returns_not_found_for_unknown_task(self):
        queried = self.runtime.get_development_powershell_execution_result("clea-unknown-task")
        self.assertFalse(queried["found"])
        self.assertFalse(queried["execution_enabled"])

    def test_running_attempt_owned_by_dead_host_is_reported_as_unknown(self):
        self.service(lambda *args: self.fail("runner must not execute"))
        with self.runtime._write_uow_factory() as uow:
            uow.connection.execute(
                """INSERT INTO development_execution_attempts
                   (attempt_id,task_id,request_revision,execution_intent_id,
                    authorization_record_id,task_digest,script_sha256,permit_kind,
                    status,started_at_utc,host_pid,host_creation_time)
                   VALUES (?,?,?,?,?,?,?,'development_temporary','running',?,?,?)""",
                ("clea-attempt-unknown-0001", self.task["task_id"], 1,
                 self.intent["execution_intent_id"], self.review["authorization_record_id"],
                 self.task_receipt["task_digest"], self.script_sha256,
                 "2026-12-22T10:00:00.000Z", os.getpid(), 123456789),
            )
            uow.commit()

        with patch(
            "host.clea_host.application.powershell_session_manager._process_is_alive",
            return_value=False,
        ):
            queried = self.runtime.get_development_powershell_execution_result(
                self.task["task_id"]
            )

        self.assertTrue(queried["found"])
        self.assertEqual(queried["result"]["status"], "unknown")
        self.assertTrue(queried["result"]["outcome_unknown"])
        self.assertIsNone(queried["result"]["exit_code"])
        self.assertFalse(queried["result"]["execution_verified"])
        self.assertEqual(queried["result"]["queue_release_safe"], os.name == "nt")

    def test_running_attempt_owned_by_live_host_without_matching_session_attempt_is_unknown(self):
        self.service(lambda *args: self.fail("runner must not execute"))
        with self.runtime._write_uow_factory() as uow:
            uow.connection.execute(
                """INSERT INTO development_execution_attempts
                   (attempt_id,task_id,request_revision,execution_intent_id,
                    authorization_record_id,task_digest,script_sha256,permit_kind,
                    status,started_at_utc,host_pid,host_creation_time)
                   VALUES (?,?,?,?,?,?,?,'development_temporary','running',?,?,?)""",
                ("clea-attempt-live-unobserved-0001", self.task["task_id"], 1,
                 self.intent["execution_intent_id"], self.review["authorization_record_id"],
                 self.task_receipt["task_digest"], self.script_sha256,
                 "2026-12-22T10:00:00.000Z", os.getpid(), None),
            )
            uow.commit()

        with patch(
            "host.clea_host.application.powershell_session_manager._process_is_alive",
            return_value=True,
        ):
            queried = self.runtime.get_development_powershell_execution_result(
                self.task["task_id"]
            )

        self.assertEqual(queried["result"]["status"], "unknown")
        self.assertTrue(queried["result"]["outcome_unknown"])
        self.assertFalse(queried["result"]["execution_verified"])

    def test_running_attempt_requires_exact_active_attempt_correlation(self):
        self.service(lambda *args: self.fail("runner must not execute"))
        attempt_id = "clea-attempt-live-correlated-0001"
        with self.runtime._write_uow_factory() as uow:
            uow.connection.execute(
                """INSERT INTO development_execution_attempts
                   (attempt_id,task_id,request_revision,execution_intent_id,
                    authorization_record_id,task_digest,script_sha256,permit_kind,
                    status,started_at_utc,host_pid,host_creation_time)
                   VALUES (?,?,?,?,?,?,?,'development_temporary','running',?,?,?)""",
                (attempt_id, self.task["task_id"], 1,
                 self.intent["execution_intent_id"], self.review["authorization_record_id"],
                 self.task_receipt["task_digest"], self.script_sha256,
                 "2026-12-22T10:00:00.000Z", os.getpid(), None),
            )
            uow.commit()

        with patch(
            "host.clea_host.application.powershell_session_manager._process_is_alive",
            return_value=True,
        ), patch.object(
            self.runtime._powershell_session_manager,
            "snapshot",
            return_value=[{"active_execution_attempt_id": attempt_id}],
        ):
            queried = self.runtime.get_development_powershell_execution_result(
                self.task["task_id"]
            )

        self.assertEqual(queried["result"]["status"], "running")
        self.assertFalse(queried["result"]["outcome_unknown"])
        self.assertFalse(queried["result"]["execution_verified"])

    def test_execution_result_query_preserves_timeout_state(self):
        self.service(lambda script, timeout, working_directory: {
            "status": "timed_out", "exit_code": None,
            "stdout": "partial output", "stderr": "", "duration_ms": 30000,
        }).execute(**self.request())
        queried = self.runtime.get_development_powershell_execution_result(self.task["task_id"])
        self.assertEqual(queried["result"]["status"], "timed_out")
        self.assertIsNone(queried["result"]["exit_code"])
        self.assertEqual(queried["result"]["stdout"], "partial output")


    def test_attempt_phase_is_running_only_inside_runner_and_finished_afterward(self):
        observed = []

        def runner(script, timeout, working_directory):
            with self.runtime._read_uow_factory() as uow:
                row = uow.connection.execute(
                    "SELECT status, execution_phase FROM development_execution_attempts"
                ).fetchone()
            observed.append((row["status"], row["execution_phase"]))
            return {"status": "completed", "exit_code": 0, "stdout": "ok",
                    "stderr": "", "duration_ms": 1}

        result = self.service(runner).execute(**self.request())
        self.assertEqual(observed, [("running", "running")])
        self.assertEqual(result["status"], "completed")
        with self.runtime._read_uow_factory() as uow:
            row = uow.connection.execute(
                "SELECT status, execution_phase FROM development_execution_attempts"
            ).fetchone()
        self.assertEqual((row["status"], row["execution_phase"]), ("completed", "finished"))

    def test_starting_attempt_is_reported_unknown_even_when_host_and_session_match(self):
        self.service(lambda *args: self.fail("runner must not execute"))
        attempt_id = "clea-attempt-starting-phase-0001"
        with self.runtime._write_uow_factory() as uow:
            uow.connection.execute(
                "INSERT INTO development_execution_attempts "
                "(attempt_id,task_id,request_revision,execution_intent_id,authorization_record_id,"
                "task_digest,script_sha256,permit_kind,status,started_at_utc,host_pid,host_creation_time,execution_phase) "
                "VALUES (?,?,?,?,?,?,?,'development_temporary','running',?,?,?,'starting')",
                (attempt_id, self.task["task_id"], 1, self.intent["execution_intent_id"],
                 self.review["authorization_record_id"], self.task_receipt["task_digest"],
                 self.script_sha256, "2026-12-22T10:00:00.000Z", os.getpid(), None),
            )
            uow.commit()
        with patch("host.clea_host.application.powershell_session_manager._process_is_alive", return_value=True), patch.object(
            self.runtime._powershell_session_manager, "snapshot",
            return_value=[{"active_execution_attempt_id": attempt_id}],
        ):
            queried = self.runtime.get_development_powershell_execution_result(self.task["task_id"])
        self.assertEqual(queried["result"]["status"], "unknown")
        self.assertTrue(queried["result"]["outcome_unknown"])
        self.assertFalse(queried["result"]["execution_verified"])



    def test_dispatched_session_failure_remains_unknown_and_can_release_queue(self):
        class UnknownSessionManager:
            def execute_block(self, **kwargs):
                kwargs["on_execution_started"]()
                return {
                    "status": "unknown", "exit_code": None,
                    "stdout": "", "stderr": "POWERSHELL_SESSION_EXECUTION_FAILED",
                    "duration_ms": 12, "session_alive": True,
                    "session_restarted": True, "session_context_lost": True,
                    "queue_release_safe": True, "session_scope": "global",
                }

        service = DevelopmentPowerShellExecutionService(
            uow_factory=self.runtime._write_uow_factory,
            runner=lambda *args: self.fail("session manager path must be used"),
            session_manager=UnknownSessionManager(),
        )
        result = service.execute(**self.request())
        self.assertEqual(result["status"], "unknown")
        self.assertTrue(result["outcome_unknown"])
        self.assertTrue(result["queue_release_safe"])
        self.assertFalse(result["execution_verified"])

        with self.runtime._read_uow_factory() as uow:
            row = uow.connection.execute(
                "SELECT status, execution_phase, queue_release_safe "
                "FROM development_execution_attempts"
            ).fetchone()
        self.assertEqual(
            (row["status"], row["execution_phase"], row["queue_release_safe"]),
            ("running", "running", 1),
        )

        queried = self.runtime.get_development_powershell_execution_result(
            self.task["task_id"]
        )
        self.assertEqual(queried["result"]["status"], "unknown")
        self.assertTrue(queried["result"]["queue_release_safe"])
        self.assertFalse(queried["result"]["execution_verified"])

if __name__ == "__main__":
    unittest.main()
