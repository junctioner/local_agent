"""Tests for task-scoped persistent PowerShell session ownership."""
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
        if script.startswith("$name = "):
            self.variables["name"] = script.split("=", 1)[1].strip()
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


class WindowsJobObjectIntegrationTests(unittest.TestCase):
    @unittest.skipUnless(
        os.name == "nt" and shutil.which("powershell.exe"),
        "Requires Windows PowerShell and Windows Job Objects",
    )
    def test_closing_job_terminates_powershell_and_its_child_process(self):
        with tempfile.TemporaryDirectory() as temp:
            pid_file = os.path.join(temp, "child.pid")
            escaped_pid = pid_file.replace("'", "''")
            command = (
                "$child = Start-Process -FilePath 'ping.exe' "
                "-ArgumentList @('127.0.0.1','-t') -PassThru; "
                f"Set-Content -LiteralPath '{escaped_pid}' -Value $child.Id; "
                "Wait-Process -Id $child.Id"
            )
            process = subprocess.Popen(
                [shutil.which("powershell.exe"), "-NoLogo", "-NoProfile",
                 "-NonInteractive", "-Command", command],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, shell=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            job_handle = None
            try:
                job_handle = _create_windows_kill_job(process)
                deadline = time.monotonic() + 10
                child_pid = None
                while time.monotonic() < deadline:
                    if os.path.exists(pid_file):
                        try:
                            with open(pid_file, encoding="ascii") as handle:
                                child_pid = int(handle.read().strip())
                            break
                        except (OSError, ValueError):
                            pass
                    if process.poll() is not None:
                        self.fail("PowerShell exited before creating its child process")
                    time.sleep(0.05)
                self.assertIsNotNone(child_pid, "PowerShell child PID was not recorded")
                self.assertTrue(_process_is_alive(child_pid))
            finally:
                _close_windows_kill_job(job_handle)
                if process.poll() is None:
                    if job_handle is None:
                        process.kill()
                    process.wait(timeout=5)
            self.assertIsNotNone(process.poll(), "PowerShell survived Job Object closure")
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

    def test_blocks_in_same_task_reuse_one_session_in_order(self):
        first = self.execute("clea-task-session-01", "$name = CLEA")
        second = self.execute("clea-task-session-01", "Write-Output $name")

        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.created[0].calls, ["$name = CLEA", "Write-Output $name"])
        self.assertFalse(first["session_reused"])
        self.assertTrue(second["session_reused"])
        self.assertEqual(second["blocks_executed"], 2)
        self.assertEqual(second["stdout"], "CLEA")

    def test_different_tasks_never_share_a_session(self):
        self.execute("clea-task-session-02", "$name = FIRST")
        self.execute("clea-task-session-03", "$name = SECOND")

        self.assertEqual(len(self.created), 2)
        self.assertIsNot(self.created[0], self.created[1])

    def test_blocks_in_same_task_group_reuse_session_and_enforce_sequence(self):
        group = "clea-ps-group-response-12345678"
        first = self.manager.execute_block(
            task_group_id=group, block_sequence=0, script="$name = SHARED",
            working_directory=self.temp.name, timeout_seconds=10,
        )
        second = self.manager.execute_block(
            task_group_id=group, block_sequence=1, script="Write-Output $name",
            working_directory=self.temp.name, timeout_seconds=10,
        )

        self.assertEqual(len(self.created), 1)
        self.assertFalse(first["session_reused"])
        self.assertTrue(second["session_reused"])
        self.assertEqual(second["stdout"], "SHARED")
        self.assertEqual(second["task_group_id"], group)
        self.assertEqual(second["block_sequence"], 2)

    def test_task_groups_never_share_a_session(self):
        self.manager.execute_block(
            task_group_id="clea-ps-group-response-aaaaaaaa", block_sequence=0,
            script="Write-Output A", working_directory=self.temp.name,
        )
        self.manager.execute_block(
            task_group_id="clea-ps-group-response-bbbbbbbb", block_sequence=0,
            script="Write-Output B", working_directory=self.temp.name,
        )
        self.assertEqual(len(self.created), 2)
        self.assertIsNot(self.created[0], self.created[1])

    def test_task_group_rejects_out_of_order_block(self):
        group = "clea-ps-group-response-cccccccc"
        with self.assertRaises(PowerShellSessionError) as raised:
            self.manager.execute_block(
                task_group_id=group, block_sequence=1, script="Write-Output late",
                working_directory=self.temp.name,
            )
        self.assertEqual(raised.exception.code, "POWERSHELL_BLOCK_SEQUENCE_MISMATCH")
        self.assertEqual(self.created[0].calls, [])

    def test_working_directory_cannot_change_inside_a_task_session(self):
        self.execute("clea-task-session-04", "Write-Output one")
        with self.assertRaises(PowerShellSessionError) as raised:
            self.manager.execute_block(
                task_id="clea-task-session-04", script="Write-Output two",
                working_directory=os.path.dirname(self.temp.name), timeout_seconds=10,
            )
        self.assertEqual(
            raised.exception.code, "POWERSHELL_SESSION_WORKING_DIRECTORY_MISMATCH"
        )

    def test_close_task_destroys_only_that_tasks_session(self):
        self.execute("clea-task-session-05", "Write-Output one")
        self.execute("clea-task-session-06", "Write-Output two")

        result = self.manager.close_task("clea-task-session-05")
        self.assertTrue(result["closed"])
        self.assertTrue(self.created[0].closed)
        self.assertFalse(self.created[1].closed)
        self.assertEqual([item["task_id"] for item in self.manager.snapshot()],
                         ["clea-task-session-06"])

    def test_close_group_destroys_only_that_groups_session(self):
        first_group = "clea-ps-group-response-dddddddd"
        second_group = "clea-ps-group-response-eeeeeeee"
        self.manager.execute_block(
            task_group_id=first_group, block_sequence=0, script="Write-Output one",
            working_directory=self.temp.name, timeout_seconds=10,
        )
        self.manager.execute_block(
            task_group_id=second_group, block_sequence=0, script="Write-Output two",
            working_directory=self.temp.name, timeout_seconds=10,
        )

        result = self.manager.close_group(first_group, "final_block_completed")
        self.assertTrue(result["closed"])
        self.assertEqual(result["task_group_id"], first_group)
        self.assertEqual(result["reason"], "final_block_completed")
        self.assertTrue(self.created[0].closed)
        self.assertFalse(self.created[1].closed)
        self.assertEqual([item["task_id"] for item in self.manager.snapshot()],
                         [second_group])

    def test_idle_session_is_expired(self):
        self.execute("clea-task-session-07", "Write-Output one")
        self.manager._sessions["clea-task-session-07"]["last_used"] = time.monotonic() - 120

        self.assertEqual(self.manager.snapshot(), [])
        self.assertTrue(self.created[0].closed)

    def test_idle_expiry_does_not_close_a_session_while_a_block_is_running(self):
        started = threading.Event()
        release = threading.Event()

        class BlockingSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                started.set()
                if not release.wait(5):
                    raise RuntimeError("test execution release timed out")
                return super(BlockingSession, inner_self).execute(script, timeout_seconds)

        session = BlockingSession(self.temp.name)
        manager = PowerShellSessionManager(
            session_factory=lambda working_directory: session,
            idle_seconds=1, max_sessions=2,
        )
        errors = []

        worker = threading.Thread(target=lambda: self._capture_thread_error(
            errors, lambda: manager.execute_block(
                task_id="clea-task-session-busy",
                script="Write-Output busy",
                working_directory=self.temp.name,
                timeout_seconds=10,
            )
        ))
        worker.start()
        self.assertTrue(started.wait(2))
        manager._sessions["clea-task-session-busy"]["last_used"] = time.monotonic() - 5

        snapshot = manager.snapshot()
        self.assertEqual(len(snapshot), 1)
        self.assertFalse(session.closed)

        release.set()
        worker.join(3)
        self.assertFalse(worker.is_alive())
        self.assertEqual(errors, [])
        manager.close_all()
        self.assertTrue(session.closed)

    def test_close_group_blocks_new_session_creation_until_inflight_block_finishes(self):
        started = threading.Event()
        release = threading.Event()

        class BlockingSession(FakePowerShellSession):
            def execute(inner_self, script, timeout_seconds):
                started.set()
                if not release.wait(5):
                    raise RuntimeError("test execution release timed out")
                return super(BlockingSession, inner_self).execute(script, timeout_seconds)

        created = []
        def factory(working_directory):
            session = BlockingSession(working_directory)
            created.append(session)
            return session

        manager = PowerShellSessionManager(session_factory=factory, idle_seconds=60)
        group = "clea-ps-group-closing-12345678"
        errors = []
        worker = threading.Thread(target=lambda: self._capture_thread_error(
            errors, lambda: manager.execute_block(
                task_group_id=group, block_sequence=0, script="Write-Output first",
                working_directory=self.temp.name, timeout_seconds=10,
            )
        ))
        worker.start()
        self.assertTrue(started.wait(2))

        close_result = []
        closer = threading.Thread(target=lambda: close_result.append(
            manager.close_group(group, "task_group_completed")
        ))
        closer.start()
        deadline = time.monotonic() + 2
        while group not in manager._closing_sessions and time.monotonic() < deadline:
            time.sleep(0.001)
        self.assertIn(group, manager._closing_sessions)

        with self.assertRaises(PowerShellSessionError) as raised:
            manager.execute_block(
                task_group_id=group, block_sequence=0, script="Write-Output replacement",
                working_directory=self.temp.name, timeout_seconds=10,
            )
        self.assertEqual(raised.exception.code, "POWERSHELL_SESSION_CLOSED")

        release.set()
        worker.join(3)
        closer.join(3)
        self.assertFalse(worker.is_alive())
        self.assertFalse(closer.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(len(created), 1)
        self.assertTrue(created[0].closed)
        self.assertEqual(close_result[0]["closed"], True)

    @staticmethod
    def _capture_thread_error(errors, callback):
        try:
            callback()
        except Exception as exc:
            errors.append(exc)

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

    def test_session_capacity_is_bounded(self):
        for index in range(4):
            self.execute(f"clea-task-session-{index:02d}", "Write-Output ok")
        with self.assertRaises(PowerShellSessionError) as raised:
            self.execute("clea-task-session-overflow", "Write-Output no")
        self.assertEqual(raised.exception.code, "POWERSHELL_SESSION_LIMIT_REACHED")


    @unittest.skipUnless(
        os.name == "nt" and (__import__("shutil").which("powershell.exe") or __import__("shutil").which("powershell")),
        "Requires Windows PowerShell",
    )
    def test_real_process_preserves_variables_functions_and_location_between_blocks(self):
        nested = os.path.join(self.temp.name, "nested")
        os.mkdir(nested)
        session = _PowerShellProcessSession(self.temp.name)
        self.addCleanup(session.close)

        first = session.execute(
            "$CLEA_SHARED_VALUE = 'persisted-value'\n"
            "function Get-CleaSharedValue { return $CLEA_SHARED_VALUE }\n"
            f"Set-Location -LiteralPath '{nested}'\n",
            20,
        )
        self.assertEqual(first["status"], "completed", first)
        self.assertTrue(first["session_alive"])

        second = session.execute(
            "Write-Output (Get-CleaSharedValue)\n"
            "Write-Output (Get-Location).Path\n",
            20,
        )
        self.assertEqual(second["status"], "completed", second)
        self.assertIn("persisted-value", second["stdout"])
        # Windows may report the same directory using an 8.3 short path or a long path.
        # Compare normalized absolute paths instead of their display spelling.
        expected_location = os.path.normcase(os.path.realpath(nested))
        reported_locations = [
            os.path.normcase(os.path.realpath(line.strip()))
            for line in second["stdout"].splitlines()
            if line.strip()
        ]
        self.assertIn(expected_location, reported_locations)
        self.assertEqual(second["block_sequence"], 2)

    @unittest.skipUnless(
        os.name == "nt" and (__import__("shutil").which("powershell.exe") or __import__("shutil").which("powershell")),
        "Requires Windows PowerShell",
    )
    def test_real_manager_preserves_group_state_and_isolates_other_groups(self):
        nested = os.path.join(self.temp.name, "nested")
        os.mkdir(nested)
        manager = PowerShellSessionManager(idle_seconds=60, max_sessions=4)
        self.addCleanup(manager.close_all)
        shared_group = "clea-ps-group-real-shared-12345678"
        isolated_group = "clea-ps-group-real-isolated-12345678"

        first = manager.execute_block(
            task_group_id=shared_group, block_sequence=0,
            script=(
                "$global:CLEA_SHARED_VALUE = 'group-state-preserved'\n"
                "function Get-CleaGroupValue { return $global:CLEA_SHARED_VALUE }\n"
                f"Set-Location -LiteralPath '{nested}'\n"
            ),
            working_directory=self.temp.name, timeout_seconds=20,
        )
        self.assertEqual(first["status"], "completed", first)
        self.assertFalse(first["session_reused"])

        second = manager.execute_block(
            task_group_id=shared_group, block_sequence=1,
            script=(
                "Write-Output (Get-CleaGroupValue)\n"
                "Write-Output (Get-Location).Path\n"
            ),
            working_directory=self.temp.name, timeout_seconds=20,
        )
        self.assertEqual(second["status"], "completed", second)
        self.assertTrue(second["session_reused"])
        self.assertIn("group-state-preserved", second["stdout"])
        self.assertIn(os.path.normcase(os.path.realpath(nested)),
                      os.path.normcase(os.path.realpath(second["stdout"])))
        self.assertEqual(second["blocks_executed"], 2)

        isolated = manager.execute_block(
            task_group_id=isolated_group, block_sequence=0,
            script=(
                "$variableExists = Test-Path variable:global:CLEA_SHARED_VALUE\n"
                "$functionExists = [bool](Get-Command Get-CleaGroupValue -ErrorAction SilentlyContinue)\n"
                "Write-Output \"VARIABLE=$variableExists\"\n"
                "Write-Output \"FUNCTION=$functionExists\"\n"
            ),
            working_directory=self.temp.name, timeout_seconds=20,
        )
        self.assertEqual(isolated["status"], "completed", isolated)
        self.assertFalse(isolated["session_reused"])
        self.assertIn("VARIABLE=False", isolated["stdout"])
        self.assertIn("FUNCTION=False", isolated["stdout"])
        self.assertEqual(isolated["task_group_id"], isolated_group)

    def test_host_shutdown_closes_all_sessions(self):
        self.execute("clea-task-session-08", "Write-Output one")
        self.execute("clea-task-session-09", "Write-Output two")

        self.assertEqual(self.manager.close_all(), 2)
        self.assertTrue(all(session.closed for session in self.created))
        self.assertEqual(self.manager.snapshot(), [])

    def test_host_shutdown_rejects_new_sessions_after_cleanup_snapshot(self):
        self.execute("clea-task-session-shutdown", "Write-Output existing")

        self.assertEqual(self.manager.close_all("host_shutdown"), 1)
        self.assertTrue(self.created[0].closed)
        with self.assertRaises(PowerShellSessionError) as raised:
            self.execute("clea-task-session-new", "Write-Output must-not-start")
        self.assertEqual(
            raised.exception.code, "POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN"
        )
        self.assertEqual(len(self.created), 1)
        self.assertEqual(self.manager.snapshot(), [])

    def test_queued_group_block_rechecks_closing_state_after_lock_acquisition(self):
        group = "clea-ps-group-queued-close-1234"
        self.manager.execute_block(
            task_group_id=group, block_sequence=0, script="Write-Output first",
            working_directory=self.temp.name, timeout_seconds=10,
        )
        entry = self.manager._sessions[group]
        original_lock = entry["execution_lock"]

        class ObservedLock:
            def __init__(self):
                self.waiting = threading.Event()
            def acquire(self, *args, **kwargs):
                if threading.current_thread().name == "queued-block":
                    self.waiting.set()
                return original_lock.acquire(*args, **kwargs)
            def release(self):
                return original_lock.release()
            def __enter__(self):
                self.acquire()
                return self
            def __exit__(self, exc_type, exc, traceback):
                self.release()

        observed = ObservedLock()
        entry["execution_lock"] = observed
        observed.acquire()
        errors = []
        worker = threading.Thread(name="queued-block", target=lambda: self._capture_thread_error(
            errors, lambda: self.manager.execute_block(
                task_group_id=group, block_sequence=1, script="Write-Output queued",
                working_directory=self.temp.name, timeout_seconds=10,
            )
        ))
        worker.start()
        self.assertTrue(observed.waiting.wait(2))
        with self.manager._lock:
            self.manager._closing_sessions.add(group)
        observed.release()
        worker.join(3)

        self.assertFalse(worker.is_alive())
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], PowerShellSessionError)
        self.assertEqual(errors[0].code, "POWERSHELL_SESSION_CLOSED")
        self.assertEqual(self.created[0].calls, ["Write-Output first"])
        with self.manager._lock:
            self.manager._closing_sessions.discard(group)
        entry["execution_lock"] = original_lock
        self.manager.close_all()


if __name__ == "__main__":
    unittest.main()
