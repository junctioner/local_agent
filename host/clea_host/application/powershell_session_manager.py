"""Task-group-scoped persistent PowerShell sessions for sequential code-block execution.

A grouped session is owned by one CLEA task_group_id; legacy task_id sessions remain
supported for compatibility. Sessions are in-memory and are never restored after
Native Host restart. Every block must pass its own Host-side review/intent checks.
"""
from __future__ import annotations

import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Callable

MAX_OUTPUT_CHARS = 24 * 1024
DEFAULT_IDLE_SECONDS = 15 * 60
MAX_SESSIONS = 32


class PowerShellSessionError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _decode_powershell_file(path: Path) -> str:
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return ""
    if data.startswith(b"\xff\xfe"):
        return data.decode("utf-16", errors="replace")[-MAX_OUTPUT_CHARS:]
    if data.startswith(b"\xfe\xff"):
        return data.decode("utf-16-be", errors="replace")[-MAX_OUTPUT_CHARS:]
    return data.decode("utf-8-sig", errors="replace")[-MAX_OUTPUT_CHARS:]


def _ps_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"



def _process_creation_time(pid: int) -> int | None:
    """Return the Windows process creation FILETIME, or None when unavailable."""
    if os.name != "nt" or type(pid) is not int or pid <= 0:
        return None
    import ctypes
    from ctypes import wintypes

    class FILETIME(ctypes.Structure):
        _fields_ = [("dwLowDateTime", wintypes.DWORD),
                    ("dwHighDateTime", wintypes.DWORD)]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetProcessTimes.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
        ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
    ]
    kernel32.GetProcessTimes.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return None
    try:
        creation, exit_time, kernel_time, user_time = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        if not kernel32.GetProcessTimes(
            handle, ctypes.byref(creation), ctypes.byref(exit_time),
            ctypes.byref(kernel_time), ctypes.byref(user_time)
        ):
            return None
        return (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
    finally:
        kernel32.CloseHandle(handle)


def _process_is_alive(pid: int, expected_creation_time: int | None = None) -> bool:
    if type(pid) is not int or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class FILETIME(ctypes.Structure):
            _fields_ = [("dwLowDateTime", wintypes.DWORD),
                        ("dwHighDateTime", wintypes.DWORD)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.WaitForSingleObject.restype = wintypes.DWORD
        kernel32.GetProcessTimes.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
            ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME),
        ]
        kernel32.GetProcessTimes.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL

        access = 0x00100000  # SYNCHRONIZE
        if expected_creation_time is not None:
            access |= 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION
        handle = kernel32.OpenProcess(access, False, pid)
        if not handle:
            # Access denied is treated conservatively as alive; never delete an
            # owner's directory when its identity cannot be verified.
            return ctypes.get_last_error() == 5 or expected_creation_time is not None
        try:
            if kernel32.WaitForSingleObject(handle, 0) != 0x00000102:
                return False
            if expected_creation_time is None:
                return True
            creation, exit_time, kernel_time, user_time = FILETIME(), FILETIME(), FILETIME(), FILETIME()
            if not kernel32.GetProcessTimes(
                handle, ctypes.byref(creation), ctypes.byref(exit_time),
                ctypes.byref(kernel_time), ctypes.byref(user_time)
            ):
                return True
            actual = (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
            return actual == expected_creation_time
        finally:
            kernel32.CloseHandle(handle)

    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return False

def _cleanup_stale_session_directories(temp_root: str | Path | None = None) -> int:
    """Remove only CLEA session folders whose recorded owning Host PID is gone."""
    root = Path(temp_root) if temp_root is not None else Path(tempfile.gettempdir())
    removed = 0
    try:
        candidates = root.glob("clea-ps-session-*")
        for directory in candidates:
            if not directory.is_dir():
                continue
            try:
                pid = int((directory / "owner.pid").read_text(encoding="ascii").strip())
                identity_path = directory / "owner.creation_time"
                expected_creation_time = (
                    int(identity_path.read_text(encoding="ascii").strip())
                    if identity_path.exists() else None
                )
            except (OSError, ValueError):
                # Unmarked folders may belong to an older or concurrently starting Host.
                continue
            if _process_is_alive(pid, expected_creation_time):
                continue
            shutil.rmtree(directory, ignore_errors=True)
            if not directory.exists():
                removed += 1
    except OSError:
        return removed
    return removed

def _create_windows_kill_job(process: subprocess.Popen) -> int | None:
    """Attach PowerShell to a kill-on-close Job Object so Host crashes reap descendants."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class BasicLimitInformation(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class IoCounters(ctypes.Structure):
        _fields_ = [(name, ctypes.c_ulonglong) for name in (
            "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
            "ReadTransferCount", "WriteTransferCount", "OtherTransferCount",
        )]

    class ExtendedLimitInformation(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", BasicLimitInformation),
            ("IoInfo", IoCounters),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
    ]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        raise PowerShellSessionError("POWERSHELL_PROCESS_CONTAINMENT_FAILED")
    limits = ExtendedLimitInformation()
    limits.BasicLimitInformation.LimitFlags = 0x00002000
    configured = kernel32.SetInformationJobObject(
        job, 9, ctypes.byref(limits), ctypes.sizeof(limits)
    )
    assigned = configured and kernel32.AssignProcessToJobObject(
        job, wintypes.HANDLE(int(process._handle))
    )
    if not assigned:
        kernel32.CloseHandle(job)
        raise PowerShellSessionError("POWERSHELL_PROCESS_CONTAINMENT_FAILED")
    return int(job)


def _close_windows_kill_job(job_handle: int | None) -> None:
    if job_handle is None or os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle(wintypes.HANDLE(job_handle))


class _PowerShellProcessSession:
    """One long-lived PowerShell process with a line-oriented Host control channel."""

    def __init__(self, working_directory: str):
        candidates = [shutil.which("powershell.exe"), shutil.which("pwsh.exe"),
                      shutil.which("powershell"), shutil.which("pwsh")]
        executable = next((item for item in candidates if item), None)
        if not executable:
            raise PowerShellSessionError("POWERSHELL_EXECUTABLE_NOT_FOUND")
        if not os.path.isabs(working_directory) or not os.path.isdir(working_directory):
            raise PowerShellSessionError("WORKING_DIRECTORY_INVALID")

        self._temp_dir = Path(tempfile.mkdtemp(prefix="clea-ps-session-"))
        try:
            owner_pid = os.getpid()
            (self._temp_dir / "owner.pid").write_text(str(owner_pid), encoding="ascii")
            creation_time = _process_creation_time(owner_pid)
            if creation_time is not None:
                (self._temp_dir / "owner.creation_time").write_text(
                    str(creation_time), encoding="ascii"
                )
        except Exception:
            shutil.rmtree(self._temp_dir, ignore_errors=True)
            raise
        self._stdout_lines: queue.Queue[str | None] = queue.Queue()
        self._stderr_lines: queue.Queue[str | None] = queue.Queue()
        self._closed = False
        self._job_handle = None
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            control_loop = (
                "$global:ErrorActionPreference = 'Continue'; "
                "$__cleaUtf8 = New-Object System.Text.UTF8Encoding($false); "
                "[Console]::OutputEncoding = $__cleaUtf8; "
                "while (($__cleaLine = [Console]::In.ReadLine()) -ne $null) { "
                "try { $__cleaCommand = [Text.Encoding]::UTF8.GetString("
                "[Convert]::FromBase64String($__cleaLine)); "
                "Invoke-Expression $__cleaCommand } "
                "catch { [Console]::Error.WriteLine($_.ToString()) } }"
            )
            self._process = subprocess.Popen(
                [executable, "-NoLogo", "-NoProfile", "-NonInteractive",
                 "-Command", control_loop],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="ascii", errors="strict", bufsize=1,
                shell=False, cwd=working_directory, creationflags=flags,
                start_new_session=(os.name != "nt"),
            )
            self._job_handle = _create_windows_kill_job(self._process)
        except Exception:
            process = getattr(self, "_process", None)
            if process is not None and process.poll() is None:
                try:
                    process.kill()
                    process.wait(timeout=2)
                except Exception:
                    pass
            try:
                _close_windows_kill_job(self._job_handle)
            except Exception:
                pass
            finally:
                self._job_handle = None
                shutil.rmtree(self._temp_dir, ignore_errors=True)
            raise

        self._stdout_thread = threading.Thread(
            target=self._read_lines, args=(self._process.stdout, self._stdout_lines),
            daemon=True, name="clea-powershell-stdout",
        )
        self._stderr_thread = threading.Thread(
            target=self._read_lines, args=(self._process.stderr, self._stderr_lines),
            daemon=True, name="clea-powershell-stderr",
        )
        self._stdout_thread.start()
        self._stderr_thread.start()
        self._sequence = 0
        self._lock = threading.Lock()
        try:
            self._write_control("$__cleaSessionReady = $true; [Console]::Out.WriteLine('CLEA_SESSION_READY')")
            self._wait_for_marker("CLEA_SESSION_READY", 10)
        except Exception:
            self.close()
            raise

    @staticmethod
    def _read_lines(stream, target: queue.Queue) -> None:
        try:
            for line in iter(stream.readline, ""):
                target.put(line.rstrip("\r\n"))
        finally:
            target.put(None)

    def _write_control(self, command: str) -> None:
        if self._closed or self._process.poll() is not None or self._process.stdin is None:
            raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")
        import base64
        encoded = base64.b64encode(command.encode("utf-8")).decode("ascii")
        try:
            self._process.stdin.write(encoded + "\n")
            self._process.stdin.flush()
        except (BrokenPipeError, OSError):
            raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")

    def _wait_for_marker(self, marker: str, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PowerShellSessionError("POWERSHELL_SESSION_START_TIMEOUT")
            try:
                line = self._stdout_lines.get(timeout=remaining)
            except queue.Empty:
                raise PowerShellSessionError("POWERSHELL_SESSION_START_TIMEOUT")
            if line is None:
                raise PowerShellSessionError("POWERSHELL_SESSION_EXITED")
            if line == marker:
                return

    def _timed_out_result(self, output_path: Path, error_path: Path,
                          started: float, sequence: int) -> dict:
        # Terminate the whole Job Object before reading files so descendants cannot
        # keep writing to the session output after the timeout snapshot is taken.
        try:
            job_handle = self._job_handle
            self._job_handle = None
            if job_handle is not None:
                try:
                    _close_windows_kill_job(job_handle)
                except Exception:
                    # Fall back to terminating the interpreter if Job closure fails.
                    try:
                        self._process.kill()
                    except Exception:
                        pass
            else:
                try:
                    self._process.kill()
                except Exception:
                    pass
            try:
                self._process.wait(timeout=2)
            except Exception:
                pass
        finally:
            self._closed = True
            if self._job_handle is not None:
                _close_windows_kill_job(self._job_handle)
                self._job_handle = None
            stdout = _decode_powershell_file(output_path)
            stderr = _decode_powershell_file(error_path)
            shutil.rmtree(self._temp_dir, ignore_errors=True)
        return {
            "status": "timed_out", "exit_code": None,
            "stdout": stdout, "stderr": stderr,
            "duration_ms": int((time.monotonic() - started) * 1000),
            "block_sequence": sequence, "session_alive": False,
        }

    def execute(self, script: str, timeout_seconds: int) -> dict:
        if not isinstance(script, str) or not script.strip():
            raise PowerShellSessionError("SCRIPT_INVALID")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
            raise PowerShellSessionError("EXECUTION_TIMEOUT_INVALID")

        with self._lock:
            if self._closed or self._process.poll() is not None:
                raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")
            self._sequence += 1
            sequence = self._sequence
            token = "CLEA_BLOCK_" + uuid.uuid4().hex
            script_path = self._temp_dir / f"block-{sequence}.ps1"
            output_path = self._temp_dir / f"block-{sequence}.out"
            error_path = self._temp_dir / f"block-{sequence}.err"
            script_path.write_text(
                "$__cleaUtf8 = New-Object System.Text.UTF8Encoding($false)\n"
                "[Console]::OutputEncoding = $__cleaUtf8\n"
                "$OutputEncoding = $__cleaUtf8\n"
                "Remove-Variable __cleaUtf8\n" + script,
                encoding="utf-8-sig",
            )
            command = (
                f"$__cleaSuccess = $true; try {{ . {_ps_literal(str(script_path))} "
                f"3>&1 4>&1 5>&1 6>&1 "
                f"1> {_ps_literal(str(output_path))} 2> {_ps_literal(str(error_path))}; "
                "$__cleaSuccess = $? } catch { "
                f"$_ | Out-File -FilePath {_ps_literal(str(error_path))} -Append; "
                "$__cleaSuccess = $false }; "
                f"[Console]::Out.WriteLine('{token}|' + [int]$__cleaSuccess)\n"
            )
            started = time.monotonic()
            try:
                self._write_control(command)
                deadline = started + timeout_seconds
                marker_value = None
                while marker_value is None:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return self._timed_out_result(output_path, error_path, started, sequence)
                    try:
                        line = self._stdout_lines.get(timeout=remaining)
                    except queue.Empty:
                        return self._timed_out_result(output_path, error_path, started, sequence)
                    if line is None:
                        stdout = _decode_powershell_file(output_path)
                        stderr = _decode_powershell_file(error_path)
                        exit_code = self._process.poll()
                        return {
                            "status": "failed", "exit_code": exit_code if exit_code not in (None, 0) else 1,
                            "stdout": stdout, "stderr": stderr,
                            "duration_ms": int((time.monotonic() - started) * 1000),
                            "block_sequence": sequence, "session_alive": False,
                        }
                    if line.startswith(token + "|"):
                        marker_value = line.rsplit("|", 1)[-1]
                success = marker_value == "1"
                return {
                    "status": "completed" if success else "failed",
                    "exit_code": 0 if success else 1,
                    "stdout": _decode_powershell_file(output_path),
                    "stderr": _decode_powershell_file(error_path),
                    "duration_ms": int((time.monotonic() - started) * 1000),
                    "block_sequence": sequence, "session_alive": self._process.poll() is None,
                }
            finally:
                script_path.unlink(missing_ok=True)
                output_path.unlink(missing_ok=True)
                error_path.unlink(missing_ok=True)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        process = getattr(self, "_process", None)
        try:
            if process is not None and process.poll() is None:
                try:
                    if process.stdin:
                        import base64
                        process.stdin.write(base64.b64encode(b"exit").decode("ascii") + "\n")
                        process.stdin.flush()
                    process.wait(timeout=2)
                except Exception:
                    try:
                        process.kill()
                    except Exception:
                        pass
                    try:
                        process.wait(timeout=2)
                    except Exception:
                        pass
        finally:
            # A Job Object close failure must not prevent stream and disk cleanup.
            job_handle = getattr(self, "_job_handle", None)
            self._job_handle = None
            try:
                _close_windows_kill_job(job_handle)
            except Exception:
                pass
            finally:
                try:
                    if process is not None:
                        for stream_name in ("stdin", "stdout", "stderr"):
                            stream = getattr(process, stream_name, None)
                            if stream is not None:
                                try:
                                    stream.close()
                                except Exception:
                                    pass
                finally:
                    shutil.rmtree(self._temp_dir, ignore_errors=True)


class PowerShellSessionManager:
    """Own at most one persistent interpreter per task_id; never share across tasks."""

    def __init__(self, *, session_factory: Callable | None = None,
                 idle_seconds: int = DEFAULT_IDLE_SECONDS,
                 max_sessions: int = MAX_SESSIONS):
        if type(idle_seconds) is not int or idle_seconds < 1:
            raise ValueError("idle_seconds must be a positive integer")
        if type(max_sessions) is not int or not 1 <= max_sessions <= MAX_SESSIONS:
            raise ValueError("max_sessions is outside the supported range")
        self._factory = session_factory or _PowerShellProcessSession
        self._idle_seconds = idle_seconds
        self._max_sessions = max_sessions
        _cleanup_stale_session_directories()
        self._sessions: dict[str, dict] = {}
        self._closing_sessions: set[str] = set()
        self._shutting_down = False
        self._lock = threading.RLock()

    def execute_block(self, *, task_id: str | None = None, task_group_id: str | None = None,
                      block_sequence: int | None = None, script: str,
                      working_directory: str, timeout_seconds: int = 30) -> dict:
        session_id = task_group_id if task_group_id is not None else task_id
        if not isinstance(session_id, str) or not 8 <= len(session_id) <= 128:
            raise PowerShellSessionError("SESSION_ID_INVALID")
        if task_group_id is not None and (type(block_sequence) is not int or block_sequence < 0):
            raise PowerShellSessionError("BLOCK_SEQUENCE_INVALID")
        task_id = session_id
        if not isinstance(working_directory, str) or not os.path.isabs(working_directory):
            raise PowerShellSessionError("WORKING_DIRECTORY_INVALID")
        normalized_cwd = os.path.normcase(os.path.abspath(working_directory))
        with self._lock:
            if self._shutting_down:
                raise PowerShellSessionError("POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN")
            self._expire_idle_locked()
            if task_id in self._closing_sessions:
                raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
            entry = self._sessions.get(task_id)
            if entry is None:
                if len(self._sessions) >= self._max_sessions:
                    raise PowerShellSessionError("POWERSHELL_SESSION_LIMIT_REACHED")
                session = self._factory(working_directory)
                entry = {"session": session, "working_directory": normalized_cwd,
                         "last_used": time.monotonic(), "blocks_executed": 0,
                         "next_block_sequence": 0, "execution_lock": threading.Lock()}
                self._sessions[task_id] = entry
            elif entry["working_directory"] != normalized_cwd:
                raise PowerShellSessionError("POWERSHELL_SESSION_WORKING_DIRECTORY_MISMATCH")
            entry["last_used"] = time.monotonic()

        # Serialize blocks within one task, but do not block unrelated task sessions.
        with entry["execution_lock"]:
            with self._lock:
                if self._shutting_down or task_id in self._closing_sessions:
                    raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
                if self._sessions.get(task_id) is not entry:
                    raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
                if task_group_id is not None and block_sequence != entry["next_block_sequence"]:
                    raise PowerShellSessionError("POWERSHELL_BLOCK_SEQUENCE_MISMATCH")
            try:
                result = entry["session"].execute(script, timeout_seconds)
            except Exception:
                with self._lock:
                    if self._sessions.get(task_id) is entry:
                        self._close_locked(task_id, "process_error")
                raise
            with self._lock:
                if self._sessions.get(task_id) is entry:
                    entry["last_used"] = time.monotonic()
                    entry["blocks_executed"] += 1
                    if task_group_id is not None:
                        entry["next_block_sequence"] += 1
                    result.update({
                        ("task_group_id" if task_group_id is not None else "task_id"): task_id,
                        "session_reused": entry["blocks_executed"] > 1,
                        "blocks_executed": entry["blocks_executed"],
                    })
                    if not result.get("session_alive", True):
                        self._close_locked(task_id, "process_exited")
            return result

    def close_group(self, task_group_id: str, reason: str = "task_group_completed") -> dict:
        """Close exactly one response/task-group session after its final block."""
        with self._lock:
            entry = self._sessions.get(task_group_id)
            if entry is None:
                return {"closed": False, "task_group_id": task_group_id, "reason": reason}
            self._closing_sessions.add(task_group_id)
        try:
            # Keep the group marked as closing while waiting for an in-flight block.
            # New blocks must not create a replacement session during this window.
            with entry["execution_lock"]:
                with self._lock:
                    if self._sessions.get(task_group_id) is entry:
                        self._sessions.pop(task_group_id, None)
                entry["session"].close()
            return {"closed": True, "task_group_id": task_group_id, "reason": reason}
        finally:
            with self._lock:
                self._closing_sessions.discard(task_group_id)

    def close_task(self, task_id: str, reason: str = "task_completed") -> dict:
        """Backward-compatible alias for legacy task-scoped sessions."""
        result = self.close_group(task_id, reason)
        return {"closed": result["closed"], "task_id": task_id, "reason": reason}

    def _close_locked(self, task_id: str, reason: str) -> bool:
        entry = self._sessions.pop(task_id, None)
        if entry is None:
            return False
        try:
            entry["session"].close()
        finally:
            return True

    def _expire_idle_locked(self) -> None:
        now = time.monotonic()
        expired = [task_id for task_id, entry in self._sessions.items()
                   if now - entry["last_used"] >= self._idle_seconds]
        for task_id in expired:
            entry = self._sessions.get(task_id)
            if entry is None:
                continue
            # Never wait for an execution lock while holding the manager lock:
            # an executing block needs that manager lock to publish its result.
            # A busy session is checked again on the next manager operation.
            if not entry["execution_lock"].acquire(blocking=False):
                continue
            try:
                if (self._sessions.get(task_id) is entry and
                        now - entry["last_used"] >= self._idle_seconds):
                    self._sessions.pop(task_id, None)
                    entry["session"].close()
            finally:
                entry["execution_lock"].release()

    def close_all(self, reason: str = "host_shutdown") -> int:
        with self._lock:
            self._shutting_down = True
            entries = list(self._sessions.items())
            self._closing_sessions.update(task_id for task_id, _ in entries)
        closed = 0
        try:
            for task_id, entry in entries:
                with entry["execution_lock"]:
                    with self._lock:
                        if self._sessions.get(task_id) is entry:
                            self._sessions.pop(task_id, None)
                    entry["session"].close()
                    closed += 1
        finally:
            with self._lock:
                self._closing_sessions.difference_update(task_id for task_id, _ in entries)
        return closed

    def snapshot(self) -> list[dict]:
        with self._lock:
            self._expire_idle_locked()
            return [{
                "task_id": task_id,
                "working_directory": entry["working_directory"],
                "blocks_executed": entry["blocks_executed"],
                "idle_seconds": round(time.monotonic() - entry["last_used"], 3),
                "session_alive": True,
            } for task_id, entry in self._sessions.items()]
