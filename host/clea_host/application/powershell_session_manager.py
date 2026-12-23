"""One prewarmed global PowerShell process shared by all CLEA task groups.

Task groups reserve contiguous queue turns but do not own or isolate interpreter
state. Every block must pass its own Host-side review and execution-intent checks.
"""
from __future__ import annotations

import os
import queue
import shutil
import signal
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



def _resume_suspended_windows_process(process: subprocess.Popen) -> None:
    """Resume the sole primary thread after the process has entered its Job Object.

    Popen does not expose the primary thread handle. CREATE_SUSPENDED guarantees
    that user code has not run, so Toolhelp must report exactly the initial
    thread. Any ambiguity fails closed and the caller terminates the process.
    """
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes

    class THREADENTRY32(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ThreadID", wintypes.DWORD),
            ("th32OwnerProcessID", wintypes.DWORD),
            ("tpBasePri", wintypes.LONG),
            ("tpDeltaPri", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.Thread32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
    kernel32.Thread32First.restype = wintypes.BOOL
    kernel32.Thread32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(THREADENTRY32)]
    kernel32.Thread32Next.restype = wintypes.BOOL
    kernel32.OpenThread.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenThread.restype = wintypes.HANDLE
    kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
    kernel32.ResumeThread.restype = wintypes.DWORD
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    snapshot = kernel32.CreateToolhelp32Snapshot(0x00000004, 0)  # TH32CS_SNAPTHREAD
    invalid_handle = ctypes.c_void_p(-1).value
    if not snapshot or snapshot == invalid_handle:
        raise PowerShellSessionError("POWERSHELL_PROCESS_RESUME_FAILED")
    thread_handle = None
    try:
        entry = THREADENTRY32()
        entry.dwSize = ctypes.sizeof(THREADENTRY32)
        thread_ids = []
        found = kernel32.Thread32First(snapshot, ctypes.byref(entry))
        while found:
            if int(entry.th32OwnerProcessID) == int(process.pid):
                thread_ids.append(int(entry.th32ThreadID))
            found = kernel32.Thread32Next(snapshot, ctypes.byref(entry))
        if len(thread_ids) != 1:
            raise PowerShellSessionError("POWERSHELL_PROCESS_RESUME_FAILED")
        thread_handle = kernel32.OpenThread(0x0002, False, thread_ids[0])
        if not thread_handle:
            raise PowerShellSessionError("POWERSHELL_PROCESS_RESUME_FAILED")
        previous_suspend_count = kernel32.ResumeThread(thread_handle)
        if previous_suspend_count != 1:
            raise PowerShellSessionError("POWERSHELL_PROCESS_RESUME_FAILED")
    finally:
        if thread_handle:
            kernel32.CloseHandle(thread_handle)
        kernel32.CloseHandle(snapshot)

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
        flags = (
            getattr(subprocess, "CREATE_NO_WINDOW", 0)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        ) if os.name == "nt" else 0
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
            creationflags = flags | (0x00000004 if os.name == "nt" else 0)  # CREATE_SUSPENDED
            self._process = subprocess.Popen(
                [executable, "-NoLogo", "-NoProfile", "-NonInteractive",
                 "-Command", control_loop],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="ascii", errors="strict", bufsize=1,
                shell=False, cwd=working_directory, creationflags=creationflags,
                start_new_session=(os.name != "nt"),
            )
            # On Windows the primary thread remains suspended until containment
            # succeeds. No PowerShell code can execute before Job assignment.
            self._job_handle = _create_windows_kill_job(self._process)
            _resume_suspended_windows_process(self._process)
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
        interrupt_attempted = True
        try:
            # Best-effort cooperative interruption before the process-tree
            # fallback. Native Messaging Hosts may have no attached console, so
            # CTRL_BREAK can fail; the Job Object remains the reliable stop path.
            if os.name == "nt":
                self._process.send_signal(getattr(signal, "CTRL_BREAK_EVENT", signal.SIGTERM))
            else:
                self._process.send_signal(signal.SIGINT)
            try:
                self._process.wait(timeout=0.25)
            except Exception:
                pass
        except Exception:
            pass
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
            "interrupt_attempted": interrupt_attempted,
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
    """Own one prewarmed PowerShell process shared by every CLEA task group.

    Task groups are scheduling reservations only. They do not own or isolate a
    process, and closing a group never destroys the shared interpreter.
    """

    def __init__(self, *, session_factory: Callable | None = None,
                 idle_seconds: int = DEFAULT_IDLE_SECONDS,
                 max_sessions: int = MAX_SESSIONS):
        # Keep the legacy keyword arguments accepted while retiring per-task
        # expiration and multi-session capacity semantics.
        if type(idle_seconds) is not int or idle_seconds < 1:
            raise ValueError("idle_seconds must be a positive integer")
        if type(max_sessions) is not int or not 1 <= max_sessions <= MAX_SESSIONS:
            raise ValueError("max_sessions is outside the supported range")
        self._factory = session_factory or _PowerShellProcessSession
        self._lock = threading.RLock()
        self._condition = threading.Condition(self._lock)
        self._execution_lock = threading.Lock()
        self._active_group: str | None = None
        self._waiting_groups: list[str] = []
        self._closed_groups: set[str] = set()
        self._group_sequences: dict[str, int] = {}
        self._shutting_down = False
        self._blocks_executed = 0
        self._active_execution_attempt_id: str | None = None
        self._has_executed = False
        self._initial_working_directory: str | None = None
        self._session_working_directory = os.path.abspath(os.getcwd())
        _cleanup_stale_session_directories()
        # Prewarm before the first user command. Startup fails closed if the
        # interpreter cannot be created and complete its ready handshake.
        self._session = self._factory(self._session_working_directory)

    def _reserve_group(self, group_id: str) -> None:
        with self._condition:
            if self._shutting_down:
                raise PowerShellSessionError("POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN")
            if group_id in self._closed_groups:
                raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
            if self._active_group == group_id:
                return
            if group_id not in self._waiting_groups:
                if self._active_group is None and not self._waiting_groups:
                    self._active_group = group_id
                    return
                self._waiting_groups.append(group_id)
            while not self._shutting_down:
                if group_id in self._closed_groups:
                    raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
                if (self._active_group is None and self._waiting_groups
                        and self._waiting_groups[0] == group_id):
                    self._waiting_groups.pop(0)
                    self._active_group = group_id
                    return
                if self._active_group == group_id:
                    return
                self._condition.wait()
            raise PowerShellSessionError("POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN")

    def _restart_session(self, working_directory: str) -> None:
        old_session = self._session
        self._session = None
        try:
            if old_session is not None:
                old_session.close()
        except Exception:
            pass
        if self._shutting_down:
            raise PowerShellSessionError("POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN")
        try:
            self._session = self._factory(self._session_working_directory)
            self._has_executed = False
            self._initial_working_directory = None
        except Exception as exc:
            self._session = None
            raise PowerShellSessionError("POWERSHELL_SESSION_RESTART_FAILED") from exc

    def execute_block(self, *, task_id: str | None = None, task_group_id: str | None = None,
                      block_sequence: int | None = None, execution_attempt_id: str | None = None,
                      on_execution_started: Callable[[], None] | None = None,
                      script: str, working_directory: str, timeout_seconds: int = 30) -> dict:
        group_id = task_group_id if task_group_id is not None else task_id
        if not isinstance(group_id, str) or not 8 <= len(group_id) <= 128:
            raise PowerShellSessionError("SESSION_ID_INVALID")
        if task_group_id is not None and (
                type(block_sequence) is not int or block_sequence < 0):
            raise PowerShellSessionError("BLOCK_SEQUENCE_INVALID")
        if not isinstance(working_directory, str) or not os.path.isabs(working_directory):
            raise PowerShellSessionError("WORKING_DIRECTORY_INVALID")
        if not os.path.isdir(working_directory):
            raise PowerShellSessionError("WORKING_DIRECTORY_INVALID")
        if not isinstance(script, str) or not script.strip():
            raise PowerShellSessionError("SCRIPT_INVALID")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 120:
            raise PowerShellSessionError("EXECUTION_TIMEOUT_INVALID")

        self._reserve_group(group_id)
        with self._execution_lock:
            with self._condition:
                if self._shutting_down:
                    raise PowerShellSessionError("POWERSHELL_SESSION_MANAGER_SHUTTING_DOWN")
                if self._active_group != group_id:
                    raise PowerShellSessionError("POWERSHELL_SESSION_CLOSED")
                if task_group_id is not None:
                    expected = self._group_sequences.get(group_id, 0)
                    if block_sequence != expected:
                        if expected == 0 and self._active_group == group_id:
                            self._active_group = None
                            self._condition.notify_all()
                        raise PowerShellSessionError("POWERSHELL_BLOCK_SEQUENCE_MISMATCH")
                session = self._session
                if session is None:
                    raise PowerShellSessionError("POWERSHELL_SESSION_NOT_RUNNING")

            # The first command chooses the initial location. Thereafter the
            # PowerShell process owns its current location and it is preserved
            # across blocks and task groups.
            command_script = script
            if not self._has_executed:
                command_script = (
                    f"Set-Location -LiteralPath {_ps_literal(os.path.abspath(working_directory))}\n"
                    + script
                )
                self._initial_working_directory = os.path.abspath(working_directory)

            execution_started = time.monotonic()
            with self._condition:
                self._active_execution_attempt_id = execution_attempt_id
            if on_execution_started is not None:
                try:
                    on_execution_started()
                except Exception as exc:
                    with self._condition:
                        self._active_execution_attempt_id = None
                        # The script was not dispatched, but this queue item
                        # has been consumed. Advance/release scheduling state
                        # without restarting or replacing the shared session.
                        if task_group_id is not None:
                            self._group_sequences[group_id] = block_sequence + 1
                        elif self._active_group == group_id:
                            self._active_group = None
                            self._condition.notify_all()
                    error_code = getattr(exc, "code", None) or "EXECUTION_PHASE_START_PERSIST_FAILED"
                    raise PowerShellSessionError(error_code) from exc
            try:
                result = session.execute(command_script, timeout_seconds)
            except Exception as exc:
                with self._condition:
                    self._active_execution_attempt_id = None
                # The command was dispatched but no trustworthy completion
                # result exists. Replace the interpreter and preserve UNKNOWN;
                # never convert uncertainty into a failed/completed assertion.
                try:
                    self._restart_session(working_directory)
                except PowerShellSessionError:
                    # The dispatched command remains UNKNOWN. A failed restart
                    # simply prevents safe queue release; it cannot make the
                    # command's outcome a trustworthy failure.
                    pass
                error_code = getattr(exc, "code", None) or "POWERSHELL_SESSION_EXECUTION_FAILED"
                with self._condition:
                    self._active_execution_attempt_id = None
                    self._blocks_executed += 1
                    if task_group_id is not None:
                        # The interpreter was replaced, so the group's in-memory
                        # PowerShell context no longer exists. Retire the whole
                        # group; later blocks must be re-submitted as a new group.
                        self._closed_groups.add(group_id)
                        self._group_sequences.pop(group_id, None)
                        self._waiting_groups = [
                            item for item in self._waiting_groups if item != group_id
                        ]
                        if self._active_group == group_id:
                            self._active_group = None
                        self._condition.notify_all()
                    session_restarted = self._session is not None
                    result = {
                        "status": "unknown", "exit_code": None,
                        "stdout": "", "stderr": error_code,
                        "duration_ms": int((time.monotonic() - execution_started) * 1000),
                        "session_alive": session_restarted,
                        "session_restarted": session_restarted,
                        "session_context_lost": session_restarted,
                        "queue_release_safe": session_restarted,
                        ("task_group_id" if task_group_id is not None else "task_id"): group_id,
                        "session_reused": self._blocks_executed > 1,
                        "blocks_executed": self._blocks_executed,
                        "session_scope": "global",
                    }
                    if task_id is not None and task_group_id is None:
                        if self._active_group == group_id:
                            self._active_group = None
                            self._condition.notify_all()
                return result

            with self._condition:
                self._active_execution_attempt_id = None
                self._blocks_executed += 1
                self._has_executed = True
                if task_group_id is not None:
                    self._group_sequences[group_id] = block_sequence + 1
                result.update({
                    ("task_group_id" if task_group_id is not None else "task_id"): group_id,
                    "session_reused": self._blocks_executed > 1,
                    "blocks_executed": self._blocks_executed,
                    "session_scope": "global",
                })

            if not result.get("session_alive", True):
                # Timeout/process exit destroys the old process tree. Start a
                # fresh empty interpreter for subsequent commands; do not replay
                # the command whose outcome was already returned.
                self._restart_session(working_directory)
                result["session_restarted"] = True
            if task_group_id is None:
                # Legacy task_id calls are one-command scheduling units. They
                # still share the global process, but cannot reserve the queue
                # indefinitely because that protocol has no group-close event.
                with self._condition:
                    if self._active_group == group_id:
                        self._active_group = None
                        self._condition.notify_all()
            return result

    def close_group(self, task_group_id: str, reason: str = "task_group_completed") -> dict:
        """Release a task-group scheduling reservation; keep the global process."""
        with self._execution_lock:
            with self._condition:
                was_active = self._active_group == task_group_id
                was_waiting = task_group_id in self._waiting_groups
                self._closed_groups.add(task_group_id)
                if was_active:
                    self._active_group = None
                    self._group_sequences.pop(task_group_id, None)
                if was_waiting:
                    self._waiting_groups = [
                        item for item in self._waiting_groups if item != task_group_id
                    ]
                    self._group_sequences.pop(task_group_id, None)
                self._condition.notify_all()
        return {
            "closed": was_active or was_waiting,
            "session_closed": False,
            "task_group_id": task_group_id,
            "reason": reason,
            "session_scope": "global",
        }

    def close_task(self, task_id: str, reason: str = "task_completed") -> dict:
        result = self.close_group(task_id, reason)
        return {
            "closed": result["closed"], "session_closed": False,
            "task_id": task_id, "reason": reason, "session_scope": "global",
        }

    def close_all(self, reason: str = "host_shutdown") -> int:
        with self._condition:
            if self._shutting_down:
                return 0
            self._shutting_down = True
            self._condition.notify_all()
        with self._execution_lock:
            session = self._session
            self._session = None
            if session is not None:
                session.close()
                return 1
        return 0

    def snapshot(self) -> list[dict]:
        with self._condition:
            session = self._session
            if session is None:
                return []
            return [{
                "session_id": "global",
                "session_scope": "global",
                "working_directory": self._initial_working_directory or self._session_working_directory,
                "blocks_executed": self._blocks_executed,
                "session_alive": not bool(
                    getattr(session, "_closed", getattr(session, "closed", False))
                ),
                "active_task_group_id": self._active_group,
                "active_execution_attempt_id": self._active_execution_attempt_id,
                "waiting_task_group_ids": list(self._waiting_groups),
            }]
