"""Tests for one global shared PowerShell session and task-group queue ordering."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import MagicMock, patch

from host.clea_host.application.powershell_session_manager import (
    PowerShellSessionError,
    PowerShellSessionManager,
    _PowerShellProcessSession,
    _create_windows_kill_job,
    _resume_suspended_windows_process,
    _close_windows_kill_job,
    _process_is_alive,
    _cleanup_stale_session_directories,
)


class FakePowerShellSession:
    def __init__(self, working_directory):
        self.working_directory = working_directory
        self.variables = {}
        self.calls = []
        self.closed = False

    def execute(self, script, timeout_seconds):
        if self.closed:
            raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")
        self.calls.append(script)
        # Tiny deterministic state simulation for manager lifecycle tests.
        for line in script.splitlines():
            if line.startswith("$name = "):
                self.variables["name"] = line.split("=", 1)[1].strip()
        return {
            "status": "completed", "exit_code": 0,
            "stdout": self.variables.get("name", ""),
            "stderr": "", "duration_ms": 1,
            "block_sequence": len(self.calls), "session_alive": True,
        }

    def close(self):
        self.closed = True


class WindowsJobObjectTests(unittest.TestCase):
    @patch("os.name", "nt")
    @patch("ctypes.WinDLL", create=True)
    def test_kill_job_is_configured_and_assigned_to_powershell_process(self, win_dll):
        kernel32 = MagicMock()
        win_dll.return_value = kernel32
        kernel32.CreateJobObjectW.return_value = 456
        kernel32.SetInformationJobObject.return_value = 1
        kernel32.AssignProcessToJobObject.return_value = 1
        process = type("Process", (), {"_handle": 123})()

        handle = _create_windows_kill_job(process)

        self.assertEqual(handle, 456)
        kernel32.CreateJobObjectW.assert_called_once_with(None, None)
        kernel32.SetInformationJobObject.assert_called_once()
        args = kernel32.SetInformationJobObject.call_args.args
        self.assertEqual(args[0], 456)
        self.assertEqual(args[1], 9)  # JobObjectExtendedLimitInformation
        kernel32.AssignProcessToJobObject.assert_called_once()
        assigned_args = kernel32.AssignProcessToJobObject.call_args.args
        self.assertEqual(assigned_args[0], 456)
        self.assertEqual(assigned_args[1].value, 123)
        kernel32.CloseHandle.assert_not_called()

    @patch("os.name", "nt")
    @patch("ctypes.WinDLL", create=True)
    def test_suspended_process_primary_thread_is_resumed(self, win_dll):
        import ctypes
        from ctypes import wintypes

        kernel32 = MagicMock()
        win_dll.return_value = kernel32
        kernel32.CreateToolhelp32Snapshot.return_value = 100
        kernel32.OpenThread.return_value = 200
        kernel32.ResumeThread.return_value = 1

        def first_thread(snapshot, entry_pointer):
            entry = ctypes.cast(
                entry_pointer,
                ctypes.POINTER(type("THREADENTRY32", (ctypes.Structure,), {
                    "_fields_": [
                        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ThreadID", wintypes.DWORD),
                        ("th32OwnerProcessID", wintypes.DWORD),
                        ("tpBasePri", wintypes.LONG), ("tpDeltaPri", wintypes.LONG),
                        ("dwFlags", wintypes.DWORD),
                    ]
                })),
            ).contents
            entry.th32ThreadID = 456
            entry.th32OwnerProcessID = 123
            return 1

        kernel32.Thread32First.side_effect = first_thread
        kernel32.Thread32Next.return_value = 0
        process = type("Process", (), {"pid": 123})()

        _resume_suspended_windows_process(process)

        kernel32.CreateToolhelp32Snapshot.assert_called_once_with(4, 0)
        kernel32.OpenThread.assert_called_once_with(2, False, 456)
        kernel32.ResumeThread.assert_called_once()
        self.assertEqual(kernel32.CloseHandle.call_count, 2)

    @patch("os.name", "nt")
    @patch("ctypes.WinDLL", create=True)
    def test_suspended_process_fails_closed_when_primary_thread_is_ambiguous(self, win_dll):
        kernel32 = MagicMock()
        win_dll.return_value = kernel32
        kernel32.CreateToolhelp32Snapshot.return_value = 100
        kernel32.Thread32First.return_value = 0

        process = type("Process", (), {"pid": 123})()
        with self.assertRaises(PowerShellSessionError) as raised:
            _resume_suspended_windows_process(process)

        self.assertEqual(
            raised.exception.code, "POWERSHELL_PROCESS_RESUME_FAILED"
        )
        kernel32.OpenThread.assert_not_called()
        kernel32.CloseHandle.assert_called_once_with(100)

    @patch("os.name", "nt")
    @patch("ctypes.WinDLL", create=True)
    def test_kill_job_closes_handle_and_fails_closed_when_assignment_fails(self, win_dll):
        kernel32 = MagicMock()
        win_dll.return_value = kernel32
        kernel32.CreateJobObjectW.return_value = 456
        kernel32.SetInformationJobObject.return_value = 1
        kernel32.AssignProcessToJobObject.return_value = 0
        process = type("Process", (), {"_handle": 123})()

        with self.assertRaises(PowerShellSessionError) as raised:
            _create_windows_kill_job(process)

        self.assertEqual(raised.exception.code, "POWERSHELL_PROCESS_CONTAINMENT_FAILED")
        kernel32.AssignProcessToJobObject.assert_called_once()
        kernel32.CloseHandle.assert_called_once_with(456)

    @patch("os.name", "nt")
    @patch("ctypes.WinDLL", create=True)
    def test_kill_job_closes_handle_when_job_configuration_fails(self, win_dll):
        kernel32 = MagicMock()
        win_dll.return_value = kernel32
        kernel32.CreateJobObjectW.return_value = 456
        kernel32.SetInformationJobObject.return_value = 0
        process = type("Process", (), {"_handle": 123})()

        with self.assertRaises(PowerShellSessionError) as raised:
            _create_windows_kill_job(process)

        self.assertEqual(raised.exception.code, "POWERSHELL_PROCESS_CONTAINMENT_FAILED")
        kernel32.AssignProcessToJobObject.assert_not_called()
        kernel32.CloseHandle.assert_called_once_with(456)


    def test_powershell_is_created_suspended_assigned_then_resumed(self):
        import io

        events = []

        class Process:
            pid = 123
            _handle = 456
            stdin = io.StringIO()
            stdout = io.StringIO()
            stderr = io.StringIO()

            def poll(self):
                return None

        process = Process()

        def create_process(*args, **kwargs):
            events.append("create")
            return process

        def assign_job(child):
            self.assertIs(child, process)
            events.append("assign")
            return 789

        def resume_process(child):
            self.assertIs(child, process)
            events.append("resume")

        from contextlib import ExitStack

        with tempfile.TemporaryDirectory() as working_directory:
            with ExitStack() as stack:
                stack.enter_context(patch("shutil.which", return_value="powershell.exe"))
                popen = stack.enter_context(
                    patch("subprocess.Popen", side_effect=create_process)
                )
                stack.enter_context(patch(
                    "host.clea_host.application.powershell_session_manager._create_windows_kill_job",
                    side_effect=assign_job,
                ))
                stack.enter_context(patch(
                    "host.clea_host.application.powershell_session_manager._resume_suspended_windows_process",
                    side_effect=resume_process,
                ))
                stack.enter_context(patch("threading.Thread"))
                stack.enter_context(
                    patch.object(_PowerShellProcessSession, "_write_control")
                )
                stack.enter_context(
                    patch.object(_PowerShellProcessSession, "_wait_for_marker")
                )
                session = _PowerShellProcessSession(working_directory)
    
                self.addCleanup(shutil.rmtree, session._temp_dir, True)
                creationflags = popen.call_args.kwargs["creationflags"]
                self.assertTrue(
                    creationflags & 0x00000004,
                    "PowerShell must be created suspended on Windows",
                )
                self.assertEqual(events, ["create", "assign", "resume"])


class WindowsJobObjectIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(
        os.name == "nt" and shutil.which("powershell.exe"),
        "Requires Windows PowerShell and Windows Job Objects",
    )
    def test_closing_job_terminates_powershell_and_its_child_process(self):
        # Exercise the production session constructor: it creates PowerShell
        # suspended, assigns it to the kill-on-close Job Object, then resumes it.
        # Starting an unsuspended Popen here would reintroduce the very race this
        # test is intended to guard against (the child could spawn before assign).
        with tempfile.TemporaryDirectory() as temp:
            pid_file = os.path.join(temp, "child.pid")
            escaped_pid = pid_file.replace("'", "''")
            command = (
                "$child = Start-Process -FilePath 'ping.exe' "
                "-ArgumentList @('127.0.0.1','-t') -PassThru; "
                f"Set-Content -LiteralPath '{escaped_pid}' -Value $child.Id"
            )
            session = _PowerShellProcessSession(temp)
            child_pid = None
            try:
                result = session.execute(command, timeout_seconds=10)
                self.assertEqual(result["status"], "completed", result["stderr"])
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    if os.path.exists(pid_file):
                        try:
                            with open(pid_file, encoding="ascii") as handle:
                                child_pid = int(handle.read().strip())
                            break
                        except (OSError, ValueError):
                            pass
                    time.sleep(0.05)
                self.assertIsNotNone(child_pid, "PowerShell child PID was not recorded")
                self.assertTrue(_process_is_alive(child_pid))
            finally:
                session.close()

            self.assertIsNotNone(session._process.poll(), "PowerShell survived session closure")
            deadline = time.monotonic() + 5
            while child_pid is not None and _process_is_alive(child_pid) and time.monotonic() < deadline:
                time.sleep(0.05)
            self.assertFalse(
                _process_is_alive(child_pid),
                "Child process survived Job Object closure",
            )


class PowerShellSessionManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.created = []

        def factory(working_directory):
            session = FakePowerShellSession(working_directory)
            self.created.append(session)
            return session

        self.manager = PowerShellSessionManager(
            session_factory=factory, idle_seconds=60, max_sessions=4
        )

    def execute(self, task_id, script):
        return self.manager.execute_block(
            task_id=task_id, script=script,
            working_directory=self.temp.name, timeout_seconds=10,
        )

    def test_snapshot_correlates_running_command_to_exact_execution_attempt(self):
        entered = threading.Event()
        release = threading.Event()

        class BlockingSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                inner_self.calls.append(script)
                entered.set()
                if not release.wait(3):
                    raise PowerShellSessionError("TEST_EXECUTION_RELEASE_TIMEOUT")
                return {
                    "status": "completed", "exit_code": 0, "stdout": "done",
                    "stderr": "", "duration_ms": 1,
                    "block_sequence": 1, "session_alive": True,
                }

        created = []
        def factory(working_directory):
            session = BlockingSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory)
        self.addCleanup(manager.close_all)
        attempt_id = "clea-dev-attempt-active-observation-12345678"
        errors = []

        def run():
            try:
                manager.execute_block(
                    task_id="clea-task-active-observation",
                    execution_attempt_id=attempt_id,
                    script="Write-Output running",
                    working_directory=self.temp.name,
                    timeout_seconds=10,
                )
            except Exception as exc:
                errors.append(exc)

        worker = threading.Thread(target=run)
        worker.start()
        self.assertTrue(entered.wait(2), "PowerShell execution did not start")
        snapshot = manager.snapshot()
        self.assertEqual(snapshot[0]["active_execution_attempt_id"], attempt_id)

        release.set()
        worker.join(3)
        self.assertFalse(worker.is_alive(), "PowerShell execution worker did not finish")
        self.assertEqual(errors, [])
        self.assertIsNone(manager.snapshot()[0]["active_execution_attempt_id"])

    def test_execution_start_callback_failure_fails_closed_before_script_dispatch(self):
        attempt_id = "clea-dev-attempt-callback-failure-12345678"
        def fail_callback():
            raise RuntimeError("phase persistence failed")
        with self.assertRaises(PowerShellSessionError) as raised:
            self.manager.execute_block(
                task_id="clea-task-callback-failure", execution_attempt_id=attempt_id,
                on_execution_started=fail_callback, script="Write-Output MUST_NOT_RUN",
                working_directory=self.temp.name, timeout_seconds=10,
            )
        self.assertEqual(raised.exception.code, "EXECUTION_PHASE_START_PERSIST_FAILED")
        self.assertEqual(self.created[0].calls, [])
        self.assertIsNone(self.manager.snapshot()[0]["active_execution_attempt_id"])

    def test_manager_prewarms_exactly_one_global_session(self):
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0].working_directory, os.path.abspath(os.getcwd()))
        self.assertFalse(self.created[0].closed)

    def test_different_tasks_share_one_global_session_and_context(self):
        first = self.execute("clea-task-session-02", "$name = FIRST")
        second = self.execute("clea-task-session-03", "Write-Output $name")

        self.assertEqual(len(self.created), 1)
        self.assertIs(self.created[0], self.manager._session)
        self.assertFalse(first["session_reused"])
        self.assertTrue(second["session_reused"])
        self.assertEqual(second["stdout"], "FIRST")
        self.assertEqual(second["session_scope"], "global")

    def test_task_groups_share_one_session_and_keep_independent_block_sequences(self):
        first_group = "clea-ps-group-response-12345678"
        second_group = "clea-ps-group-response-abcdefgh"
        first = self.manager.execute_block(
            task_group_id=first_group, block_sequence=0, script="$name = SHARED",
            working_directory=self.temp.name, timeout_seconds=10,
        )
        self.manager.close_group(first_group, "task_group_completed")
        second = self.manager.execute_block(
            task_group_id=second_group, block_sequence=0, script="Write-Output $name",
            working_directory=self.temp.name, timeout_seconds=10,
        )

        self.assertEqual(len(self.created), 1)
        self.assertFalse(first["session_reused"])
        self.assertTrue(second["session_reused"])
        self.assertEqual(second["stdout"], "SHARED")
        self.assertEqual(second["task_group_id"], second_group)
        self.assertEqual(second["block_sequence"], 2)

    def test_task_group_rejects_out_of_order_block(self):
        group = "clea-ps-group-response-cccccccc"
        with self.assertRaises(PowerShellSessionError) as raised:
            self.manager.execute_block(
                task_group_id=group, block_sequence=1, script="Write-Output late",
                working_directory=self.temp.name,
            )
        self.assertEqual(raised.exception.code, "POWERSHELL_BLOCK_SEQUENCE_MISMATCH")
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0].calls, [])

    def test_task_group_commands_remain_contiguous_before_waiting_groups(self):
        first_group = "clea-ps-group-response-aaaaaaaa"
        second_group = "clea-ps-group-response-bbbbbbbb"
        self.manager.execute_block(
            task_group_id=first_group, block_sequence=0, script="Write-Output A0",
            working_directory=self.temp.name,
        )

        errors = []
        result = []
        worker = threading.Thread(target=lambda: self._capture_thread_error(
            errors, lambda: result.append(self.manager.execute_block(
                task_group_id=second_group, block_sequence=0, script="Write-Output B0",
                working_directory=self.temp.name,
            ))
        ))
        worker.start()
        deadline = time.monotonic() + 2
        while second_group not in self.manager._waiting_groups and time.monotonic() < deadline:
            time.sleep(0.005)
        self.assertIn(second_group, self.manager._waiting_groups)

        self.manager.execute_block(
            task_group_id=first_group, block_sequence=1, script="Write-Output A1",
            working_directory=self.temp.name,
        )
        self.manager.close_group(first_group, "task_group_completed")
        worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(result[0]["task_group_id"], second_group)
        self.assertEqual(
            self.created[0].calls,
            [
                "Set-Location -LiteralPath " + "'" + self.temp.name.replace("'", "''") + "'\nWrite-Output A0",
                "Write-Output A1", "Write-Output B0",
            ],
        )
        self.manager.close_group(second_group)
        self.assertFalse(self.created[0].closed)

    def test_closing_task_group_releases_reservation_without_closing_session(self):
        group = "clea-ps-group-response-dddddddd"
        self.manager.execute_block(
            task_group_id=group, block_sequence=0, script="Write-Output one",
            working_directory=self.temp.name,
        )
        result = self.manager.close_group(group, "final_block_completed")
        self.assertTrue(result["closed"])
        self.assertFalse(result["session_closed"])
        self.assertFalse(self.created[0].closed)
        self.assertEqual(len(self.manager.snapshot()), 1)

    def test_cancelling_waiting_group_unblocks_it_with_closed_error(self):
        active = "clea-ps-group-active-12345678"
        waiting = "clea-ps-group-waiting-12345678"
        self.manager.execute_block(
            task_group_id=active, block_sequence=0, script="Write-Output active",
            working_directory=self.temp.name,
        )
        errors = []
        worker = threading.Thread(target=lambda: self._capture_thread_error(
            errors, lambda: self.manager.execute_block(
                task_group_id=waiting, block_sequence=0, script="Write-Output waiting",
                working_directory=self.temp.name,
            )
        ))
        worker.start()
        deadline = time.monotonic() + 2
        while waiting not in self.manager._waiting_groups and time.monotonic() < deadline:
            time.sleep(0.005)
        self.assertIn(waiting, self.manager._waiting_groups)

        self.manager.close_group(waiting, "task_group_cancelled")
        worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], PowerShellSessionError)
        self.assertEqual(errors[0].code, "POWERSHELL_SESSION_CLOSED")
        self.manager.close_group(active)

    def test_working_directory_is_selected_once_and_then_context_is_preserved(self):
        self.execute("clea-task-session-04", "Set-Location .")
        other_directory = os.path.dirname(self.temp.name)
        result = self.manager.execute_block(
            task_id="clea-task-session-04", script="Write-Output $PWD",
            working_directory=other_directory, timeout_seconds=10,
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(len(self.created), 1)
        self.assertEqual(len(self.created[0].calls), 2)

    def test_process_error_is_unknown_and_retires_group_after_restart(self):
        class CrashingSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                inner_self.calls.append(script)
                raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")

        created = []
        def factory(working_directory):
            session = CrashingSession(working_directory) if not created else FakePowerShellSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory)
        group = "clea-ps-group-process-error-12345678"
        first = manager.execute_block(
            task_group_id=group, block_sequence=0, script="Write-Output first",
            working_directory=self.temp.name,
        )
        self.assertEqual(first["status"], "unknown")
        self.assertTrue(first["session_restarted"])
        self.assertTrue(first["session_context_lost"])
        self.assertTrue(first["queue_release_safe"])
        self.assertIsNone(first["exit_code"])
        self.assertEqual(first["stderr"], "POWERSHELL_SESSION_NOT_RUNNING")

        # A restarted interpreter cannot safely continue the old group's
        # in-memory context. Later blocks in that group must not be dispatched.
        with self.assertRaises(PowerShellSessionError) as raised:
            manager.execute_block(
                task_group_id=group, block_sequence=1, script="Write-Output second",
                working_directory=self.temp.name,
            )
        self.assertEqual(raised.exception.code, "POWERSHELL_SESSION_CLOSED")
        self.assertEqual(len(created), 2)
        manager.close_all()

    def test_failed_command_result_advances_group_sequence_without_restarting_session(self):
        class FailedCommandSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                inner_self.calls.append(script)
                if len(inner_self.calls) == 1:
                    return {
                        "status": "failed", "exit_code": 1, "stdout": "",
                        "stderr": "command failed", "duration_ms": 1,
                        "block_sequence": 1, "session_alive": True,
                    }
                return {
                    "status": "completed", "exit_code": 0, "stdout": "next command",
                    "stderr": "", "duration_ms": 1,
                    "block_sequence": 2, "session_alive": True,
                }

        created = []

        def factory(working_directory):
            session = FailedCommandSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory)
        group = "clea-ps-group-command-failure-12345678"
        first = manager.execute_block(
            task_group_id=group, block_sequence=0, script="Write-Error expected",
            working_directory=self.temp.name,
        )
        self.assertEqual(first["status"], "failed")
        self.assertEqual(first["stderr"], "command failed")
        self.assertFalse(first.get("session_restarted", False))

        second = manager.execute_block(
            task_group_id=group, block_sequence=1, script="Write-Output next",
            working_directory=self.temp.name,
        )
        self.assertEqual(second["status"], "completed")
        self.assertEqual(second["stdout"], "next command")
        self.assertEqual(len(created), 1)
        self.assertEqual(
            created[0].calls,
            [
                "Set-Location -LiteralPath " + "'" + self.temp.name.replace("'", "''") + "'\nWrite-Error expected",
                "Write-Output next",
            ],
        )
        manager.close_group(group)
        manager.close_all()

    def test_timeout_restarts_global_session_without_replaying_command(self):
        class TimedOutSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                inner_self.calls.append(script)
                return {
                    "status": "timed_out", "exit_code": None, "stdout": "partial",
                    "stderr": "", "duration_ms": 10,
                    "block_sequence": 1, "session_alive": False,
                }

        created = []
        def factory(working_directory):
            session = TimedOutSession(working_directory) if not created else FakePowerShellSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory)
        timed = manager.execute_block(
            task_group_id="clea-ps-group-timeout-12345678", block_sequence=0,
            script="Start-Sleep -Seconds 20", working_directory=self.temp.name,
            timeout_seconds=1,
        )
        self.assertEqual(timed["status"], "timed_out")
        self.assertTrue(timed["session_restarted"])
        self.assertEqual(len(created), 2)
        self.assertEqual(len(created[0].calls), 1)
        self.assertEqual(created[1].calls, [])
        manager.close_group("clea-ps-group-timeout-12345678")
        manager.close_all()

    def test_close_task_releases_legacy_reservation_but_keeps_global_session(self):
        self.execute("clea-task-session-05", "Write-Output one")
        result = self.manager.close_task("clea-task-session-05")
        self.assertFalse(result["session_closed"])
        self.assertFalse(self.created[0].closed)
        self.execute("clea-task-session-06", "Write-Output two")
        self.assertEqual(len(self.created), 1)

    def test_host_shutdown_closes_exactly_one_global_session(self):
        self.execute("clea-task-session-08", "Write-Output one")
        self.execute("clea-task-session-09", "Write-Output two")

        self.assertEqual(self.manager.close_all(), 1)
        self.assertTrue(self.created[0].closed)
        self.assertEqual(self.manager.snapshot(), [])

    def test_host_shutdown_rejects_waiting_and_new_commands(self):
        self.execute("clea-task-session-shutdown", "Write-Output existing")
        self.assertEqual(self.manager.close_all("host_shutdown"), 1)
        with self.assertRaises(PowerShellSessionError) as raised:
            self.execute("clea-task-session-new", "Write-Output must-not-start")
        self.assertEqual(
            raised.exception.code, "POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN"
        )
        self.assertEqual(len(self.created), 1)

    def test_global_session_is_restarted_after_unexpected_process_exit(self):
        class ExitedSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                inner_self.calls.append(script)
                return {
                    "status": "failed", "exit_code": 1, "stdout": "",
                    "stderr": "process exited", "duration_ms": 1,
                    "block_sequence": 1, "session_alive": False,
                }

        created = []
        def factory(working_directory):
            session = ExitedSession(working_directory) if not created else FakePowerShellSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory)
        first = manager.execute_block(
            task_id="clea-task-exited-01", script="exit",
            working_directory=self.temp.name,
        )
        self.assertTrue(first["session_restarted"])
        second = manager.execute_block(
            task_id="clea-task-exited-02", script="Write-Output ready",
            working_directory=self.temp.name,
        )
        self.assertEqual(second["status"], "completed")
        self.assertEqual(len(created), 2)
        manager.close_all()

    def test_startup_cleanup_removes_only_session_dirs_with_dead_owner_pids(self):
        with tempfile.TemporaryDirectory() as root:
            stale = os.path.join(root, "clea-ps-session-stale")
            active = os.path.join(root, "clea-ps-session-active")
            os.mkdir(stale)
            os.mkdir(active)
            with open(os.path.join(stale, "owner.pid"), "w", encoding="ascii") as handle:
                handle.write("2000000000")
            with open(os.path.join(active, "owner.pid"), "w", encoding="ascii") as handle:
                handle.write(str(os.getpid()))

            removed = _cleanup_stale_session_directories(root)

            self.assertEqual(removed, 1)
            self.assertFalse(os.path.exists(stale))
            self.assertTrue(os.path.isdir(active))

    def test_startup_cleanup_uses_process_creation_time_to_detect_pid_reuse(self):
        with tempfile.TemporaryDirectory() as root:
            stale = os.path.join(root, "clea-ps-session-reused-pid")
            os.mkdir(stale)
            with open(os.path.join(stale, "owner.pid"), "w", encoding="ascii") as handle:
                handle.write("4321")
            with open(os.path.join(stale, "owner.creation_time"), "w", encoding="ascii") as handle:
                handle.write("987654321")

            with patch(
                "host.clea_host.application.powershell_session_manager._process_is_alive",
                return_value=False,
            ) as is_alive:
                removed = _cleanup_stale_session_directories(root)

            is_alive.assert_called_once_with(4321, 987654321)
            self.assertEqual(removed, 1)
            self.assertFalse(os.path.exists(stale))

    def test_session_close_removes_temp_directory_even_when_process_shutdown_fails(self):
        class BrokenInput:
            def write(self, value):
                raise BrokenPipeError("stdin already closed")
            def flush(self):
                raise BrokenPipeError("stdin already closed")

        class BrokenProcess:
            stdin = BrokenInput()
            stdout = None
            stderr = None
            def poll(self):
                return None
            def wait(self, timeout=None):
                raise TimeoutError("process did not exit")
            def kill(self):
                raise OSError("process handle unavailable")

        temp_dir = tempfile.TemporaryDirectory(prefix="clea-ps-session-test-")
        session = object.__new__(_PowerShellProcessSession)
        session._closed = False
        session._job_handle = None
        session._process = BrokenProcess()
        session._temp_dir = __import__("pathlib").Path(temp_dir.name)
        session.close()

        self.assertTrue(session._closed)
        self.assertFalse(session._temp_dir.exists())
        temp_dir.cleanup()

    def test_timeout_stops_job_before_reading_partial_output(self):
        events = []

        class TimedOutProcess:
            def kill(self):
                events.append("kill")
            def wait(self, timeout=None):
                events.append("wait")

        session = object.__new__(_PowerShellProcessSession)
        session._closed = False
        session._job_handle = 789
        session._process = TimedOutProcess()
        session._temp_dir = __import__("pathlib").Path("unused-timeout-session-dir")

        def close_job(handle):
            self.assertEqual(handle, 789)
            events.append("close_job")

        def read_output(path):
            events.append("read_output")
            return "partial"

        with patch(
            "host.clea_host.application.powershell_session_manager._close_windows_kill_job",
            side_effect=close_job,
        ), patch(
            "host.clea_host.application.powershell_session_manager._decode_powershell_file",
            side_effect=read_output,
        ), patch(
            "host.clea_host.application.powershell_session_manager.shutil.rmtree"
        ):
            result = session._timed_out_result(
                __import__("pathlib").Path("out"),
                __import__("pathlib").Path("err"),
                time.monotonic(),
                1,
            )

        self.assertLess(events.index("close_job"), events.index("read_output"))
        self.assertEqual(events.count("read_output"), 2)
        self.assertEqual(result["stdout"], "partial")
        self.assertEqual(result["stderr"], "partial")
        self.assertTrue(session._closed)
        self.assertIsNone(session._job_handle)

    def test_session_close_removes_temp_directory_when_job_close_raises(self):
        temp_dir = tempfile.TemporaryDirectory(prefix="clea-ps-session-job-close-")
        session = object.__new__(_PowerShellProcessSession)
        session._closed = False
        session._job_handle = 456
        session._process = None
        session._temp_dir = __import__("pathlib").Path(temp_dir.name)

        with patch(
            "host.clea_host.application.powershell_session_manager._close_windows_kill_job",
            side_effect=OSError("CloseHandle failed"),
        ):
            session.close()

        self.assertTrue(session._closed)
        self.assertFalse(session._temp_dir.exists())
        self.assertIsNone(session._job_handle)
        temp_dir.cleanup()

    @unittest.skipUnless(
        os.name == "nt" and (shutil.which("powershell.exe") or shutil.which("pwsh.exe")),
        "Requires Windows PowerShell",
    )
    def test_real_manager_preserves_context_across_task_groups(self):
        nested = os.path.join(self.temp.name, "nested")
        os.mkdir(nested)
        manager = PowerShellSessionManager()
        self.addCleanup(manager.close_all)
        first_group = "clea-ps-group-real-first-12345678"
        second_group = "clea-ps-group-real-second-12345678"

        first = manager.execute_block(
            task_group_id=first_group, block_sequence=0,
            script=(
                "$global:CLEA_SHARED_VALUE = 'global-state-preserved'\n"
                "function Get-CleaGlobalValue { return $global:CLEA_SHARED_VALUE }\n"
                f"Set-Location -LiteralPath '{nested}'\n"
            ),
            working_directory=self.temp.name, timeout_seconds=20,
        )
        self.assertEqual(first["status"], "completed", first)
        manager.close_group(first_group, "task_group_completed")

        second = manager.execute_block(
            task_group_id=second_group, block_sequence=0,
            script=(
                "Write-Output (Get-CleaGlobalValue)\n"
                "Write-Output (Get-Location).Path\n"
            ),
            working_directory=self.temp.name, timeout_seconds=20,
        )
        self.assertEqual(second["status"], "completed", second)
        self.assertTrue(second["session_reused"])
        self.assertIn("global-state-preserved", second["stdout"])
        self.assertIn(os.path.normcase(os.path.realpath(nested)),
                      os.path.normcase(os.path.realpath(second["stdout"])))
        self.assertEqual(len(manager.snapshot()), 1)

    @staticmethod
    def _capture_thread_error(errors, callback):
        try:
            callback()
        except Exception as exc:
            errors.append(exc)


if __name__ == "__main__":
    unittest.main()
