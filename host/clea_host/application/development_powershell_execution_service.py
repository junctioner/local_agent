"""Development-only, one-shot PowerShell execution permit service.

The Firefox review is an explicitly temporary development permit, not proof of a
trusted OS gesture and not a formal authorization.confirmed event.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Callable

from .powershell_execution_eligibility import inspect_powershell_execution_eligibility

MAX_OUTPUT_CHARS = 24 * 1024
DEFAULT_TIMEOUT_SECONDS = 30
MAX_TIMEOUT_SECONDS = 120


class PowerShellExecutionError(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class DevelopmentPowerShellExecutionService:
    """Validate Host-owned receipts, atomically consume a permit, then run once."""

    def __init__(self, *, uow_factory, runner: Callable | None = None, session_manager=None):
        self._uow_factory = uow_factory
        self._runner = runner or self._run_process
        self._session_manager = session_manager
        # Additive, Host-owned runtime table. It is separate from formal attempts,
        # which require a capability token and authorization.confirmed.
        with self._uow_factory() as uow:
            uow.connection.execute("""
                CREATE TABLE IF NOT EXISTS development_execution_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    request_revision INTEGER NOT NULL,
                    execution_intent_id TEXT NOT NULL UNIQUE,
                    authorization_record_id TEXT NOT NULL,
                    task_digest TEXT NOT NULL,
                    script_sha256 TEXT NOT NULL,
                    permit_kind TEXT NOT NULL CHECK (permit_kind='development_temporary'),
                    status TEXT NOT NULL CHECK (status IN ('running','completed','failed','timed_out')),
                    exit_code INTEGER,
                    stdout TEXT NOT NULL DEFAULT '',
                    stderr TEXT NOT NULL DEFAULT '',
                    started_at_utc TEXT NOT NULL,
                    finished_at_utc TEXT,
                    duration_ms INTEGER,
                    host_pid INTEGER,
                    host_creation_time INTEGER,
                    execution_phase TEXT NOT NULL DEFAULT 'running' CHECK (execution_phase IN ('starting','running','finished')),
                    queue_release_safe INTEGER NOT NULL DEFAULT 0 CHECK (queue_release_safe IN (0,1))
                ) STRICT
            """)
            columns = {row["name"] for row in uow.connection.execute(
                "PRAGMA table_info(development_execution_attempts)"
            ).fetchall()}
            if "execution_phase" not in columns:
                # Historical rows predate phase tracking; preserve their legacy
                # running interpretation and let Host/session correlation decide.
                uow.connection.execute(
                    "ALTER TABLE development_execution_attempts ADD COLUMN execution_phase TEXT NOT NULL DEFAULT 'running'"
                )
            if "duration_ms" not in columns:
                uow.connection.execute(
                    "ALTER TABLE development_execution_attempts ADD COLUMN duration_ms INTEGER"
                )
            if "host_pid" not in columns:
                uow.connection.execute(
                    "ALTER TABLE development_execution_attempts ADD COLUMN host_pid INTEGER"
                )
            if "host_creation_time" not in columns:
                uow.connection.execute(
                    "ALTER TABLE development_execution_attempts ADD COLUMN host_creation_time INTEGER"
                )
            if "queue_release_safe" not in columns:
                uow.connection.execute(
                    "ALTER TABLE development_execution_attempts ADD COLUMN queue_release_safe INTEGER NOT NULL DEFAULT 0"
                )
            uow.commit()

    @staticmethod
    def _run_process(script: str, timeout_seconds: int, working_directory: str) -> dict:
        candidates = [shutil.which("powershell.exe"), shutil.which("pwsh.exe"),
                      shutil.which("powershell"), shutil.which("pwsh")]
        executable = next((item for item in candidates if item), None)
        if not executable:
            raise PowerShellExecutionError("POWERSHELL_EXECUTABLE_NOT_FOUND")
        temp_path = None
        started = time.monotonic()
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", suffix=".ps1",
                delete=False, newline="\n"
            ) as handle:
                # Windows PowerShell 5.1 inherits the active Windows code page
                # (for example GB2312) unless the script changes its console
                # output encoding. Set UTF-8 before running user code so the
                # redirected stdout/stderr bytes match the Host decoder below.
                handle.write(
                    "$__cleaUtf8 = New-Object System.Text.UTF8Encoding($false)\n"
                    "[Console]::OutputEncoding = $__cleaUtf8\n"
                    "$OutputEncoding = $__cleaUtf8\n"
                    "Remove-Variable __cleaUtf8\n"
                    + script
                )
                temp_path = handle.name
            completed = subprocess.run(
                [executable, "-NoLogo", "-NoProfile", "-NonInteractive",
                 "-ExecutionPolicy", "Bypass", "-File", temp_path],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=timeout_seconds, check=False, shell=False,
                cwd=working_directory,
                creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0),
            )
            return {
                "status": "completed" if completed.returncode == 0 else "failed",
                "exit_code": completed.returncode,
                "stdout": completed.stdout[-MAX_OUTPUT_CHARS:],
                "stderr": completed.stderr[-MAX_OUTPUT_CHARS:],
                "duration_ms": int((time.monotonic() - started) * 1000),
            }
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode("utf-8", errors="replace")
            return {
                "status": "timed_out", "exit_code": None,
                "stdout": str(stdout)[-MAX_OUTPUT_CHARS:],
                "stderr": str(stderr)[-MAX_OUTPUT_CHARS:],
                "duration_ms": int((time.monotonic() - started) * 1000),
            }
        finally:
            if temp_path:
                try:
                    Path(temp_path).unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def _host_process_creation_time() -> int | None:
        from .powershell_session_manager import _process_creation_time
        return _process_creation_time(os.getpid())

    def execute(self, *, task_id: str, request_revision: int, task_digest: str,
                script_sha256: str, review_authorization_record_id: str,
                execution_intent_id: str, timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
                session_context: dict | None = None) -> dict:
        if type(request_revision) is not int or request_revision < 1:
            raise PowerShellExecutionError("TASK_REVISION_INVALID")
        if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= MAX_TIMEOUT_SECONDS:
            raise PowerShellExecutionError("EXECUTION_TIMEOUT_INVALID")
        now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        attempt_id = "clea-dev-attempt-" + uuid.uuid4().hex
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT t.current_revision, r.task_digest, r.canonical_payload_json,
                          r.source_type
                   FROM tasks t JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   WHERE t.task_id=?""", (task_id,)
            ).fetchone()
            if row is None:
                raise PowerShellExecutionError("TASK_NOT_FOUND")
            if row["current_revision"] != request_revision:
                raise PowerShellExecutionError("TASK_REVISION_STALE")
            if row["task_digest"] != task_digest:
                raise PowerShellExecutionError("TASK_DIGEST_MISMATCH")
            if session_context is not None:
                if (not isinstance(session_context, dict) or
                        set(session_context) != {"task_group_id", "code_block_id", "block_sequence"} or
                        not isinstance(session_context.get("task_group_id"), str) or
                        not re.fullmatch(r"clea-ps-group-[A-Za-z0-9._-]{8,120}", session_context["task_group_id"]) or
                        not isinstance(session_context.get("code_block_id"), str) or
                        not re.fullmatch(r"clea-ps-block-[A-Za-z0-9._-]{8,120}", session_context["code_block_id"]) or
                        type(session_context.get("block_sequence")) is not int or
                        session_context["block_sequence"] < 0):
                    raise PowerShellExecutionError("SESSION_CONTEXT_INVALID")
                canonical_task = json.loads(row["canonical_payload_json"])
                metadata = canonical_task.get("metadata") if isinstance(canonical_task, dict) else None
                if (not isinstance(metadata, dict) or
                        metadata.get("task_group_id") != session_context["task_group_id"] or
                        metadata.get("code_block_id") != session_context["code_block_id"] or
                        metadata.get("block_sequence") != session_context["block_sequence"]):
                    raise PowerShellExecutionError("SESSION_CONTEXT_TASK_MISMATCH")
            eligibility = inspect_powershell_execution_eligibility(
                canonical_payload_json=row["canonical_payload_json"],
                stored_task_digest=row["task_digest"],
                expected_task_digest=task_digest,
                source_type=row["source_type"],
                expected_script_sha256=script_sha256,
            )
            if not eligibility.eligible:
                raise PowerShellExecutionError(eligibility.code)
            review_row = db.execute(
                """SELECT actor_id, payload_json FROM audit_events
                   WHERE event_type='authorization.extension_review_recorded'
                     AND task_id=? AND request_revision=?
                   ORDER BY sequence_no DESC LIMIT 1""", (task_id, request_revision)
            ).fetchone()
            if review_row is None:
                raise PowerShellExecutionError("HOST_REVIEW_RECEIPT_NOT_FOUND")
            review = json.loads(review_row["payload_json"])
            if (review.get("authorization_record_id") != review_authorization_record_id
                    or review.get("review_decision") != "approve"
                    or review.get("interaction_verification") != "unverified_extension_assertion"
                    or review.get("task_digest") != task_digest
                    or review.get("script_sha256") != script_sha256):
                raise PowerShellExecutionError("HOST_REVIEW_RECEIPT_MISMATCH")
            intent_row = db.execute(
                """SELECT actor_id, payload_json FROM audit_events
                   WHERE event_type='authorization.execution_intent_recorded'
                     AND task_id=? AND request_revision=?
                   ORDER BY sequence_no DESC LIMIT 1""", (task_id, request_revision)
            ).fetchone()
            if intent_row is None:
                raise PowerShellExecutionError("EXECUTION_INTENT_NOT_FOUND")
            intent = json.loads(intent_row["payload_json"])
            if (intent.get("execution_intent_id") != execution_intent_id
                    or intent.get("review_authorization_record_id") != review_authorization_record_id
                    or intent.get("script_sha256") != script_sha256
                    or intent.get("task_digest") != task_digest
                    or intent_row["actor_id"] != review_row["actor_id"]):
                raise PowerShellExecutionError("EXECUTION_INTENT_MISMATCH")
            prior = db.execute(
                "SELECT attempt_id FROM development_execution_attempts WHERE execution_intent_id=?",
                (execution_intent_id,)
            ).fetchone()
            if prior:
                raise PowerShellExecutionError("TEMPORARY_PERMIT_ALREADY_CONSUMED")
            task = json.loads(row["canonical_payload_json"])
            script = task["parameters"]["script"]
            working_directory = task["parameters"].get("working_directory")
            if (not isinstance(working_directory, str) or not working_directory.strip()
                    or not os.path.isabs(working_directory)
                    or not os.path.isdir(working_directory)):
                raise PowerShellExecutionError("WORKING_DIRECTORY_INVALID")
            if hashlib.sha256(script.encode("utf-8")).hexdigest() != script_sha256:
                raise PowerShellExecutionError("SCRIPT_DIGEST_MISMATCH")
            db.execute(
                """INSERT INTO development_execution_attempts
                   (attempt_id,task_id,request_revision,execution_intent_id,
                    authorization_record_id,task_digest,script_sha256,permit_kind,
                    status,started_at_utc,host_pid,host_creation_time,execution_phase)
                   VALUES (?,?,?,?,?,?,?,'development_temporary','running',?,?,?,'starting')""",
                (attempt_id, task_id, request_revision, execution_intent_id,
                 review_authorization_record_id, task_digest, script_sha256, now,
                 os.getpid(), self._host_process_creation_time())
            )
            uow.commit()

        # The permit is consumed before execution, but the attempt remains
        # STARTING until the session manager confirms the execution boundary.
        def mark_execution_started() -> None:
            with self._uow_factory() as phase_uow:
                cursor = phase_uow.connection.execute(
                    """UPDATE development_execution_attempts
                       SET execution_phase='running'
                       WHERE attempt_id=? AND status='running'
                         AND execution_phase='starting'""",
                    (attempt_id,),
                )
                if cursor.rowcount != 1:
                    raise PowerShellExecutionError("EXECUTION_PHASE_START_PERSIST_FAILED")
                phase_uow.commit()

        try:
            if self._session_manager is not None:
                try:
                    if session_context is not None:
                        result = self._session_manager.execute_block(
                            task_group_id=session_context["task_group_id"],
                            block_sequence=session_context["block_sequence"],
                            execution_attempt_id=attempt_id,
                            on_execution_started=mark_execution_started,
                            script=script, working_directory=working_directory,
                            timeout_seconds=timeout_seconds,
                        )
                    else:
                        # Legacy single-block tasks also use the one global
                        # interpreter; task_id is only a one-command queue unit.
                        result = self._session_manager.execute_block(
                            task_id=task_id, execution_attempt_id=attempt_id,
                            on_execution_started=mark_execution_started,
                            script=script, working_directory=working_directory,
                            timeout_seconds=timeout_seconds,
                        )
                except Exception as exc:
                    code = getattr(exc, "code", None) or "POWERSHELL_SESSION_EXECUTION_FAILED"
                    raise PowerShellExecutionError(code) from exc
            else:
                # Injectable one-shot runner remains a test seam only. The
                # Native Host production runtime always supplies the manager.
                mark_execution_started()
                result = self._runner(script, timeout_seconds, working_directory)
        except PowerShellExecutionError:
            self._finish(attempt_id, "failed", None, "", "PowerShell process could not be started")
            raise
        except Exception as exc:
            self._finish(attempt_id, "failed", None, "", type(exc).__name__)
            raise PowerShellExecutionError("POWERSHELL_EXECUTION_FAILED") from exc
        if result.get("status") == "unknown":
            # The command crossed the dispatch boundary but no trustworthy
            # completion result exists. Preserve the durable attempt as running;
            # only a positively restarted/contained session may release the
            # queue after explicit user acknowledgement.
            queue_release_safe = bool(result.get("queue_release_safe"))
            if queue_release_safe:
                with self._uow_factory() as recovery_uow:
                    recovery_uow.connection.execute(
                        """UPDATE development_execution_attempts
                           SET queue_release_safe=1
                           WHERE attempt_id=? AND status='running'
                             AND execution_phase='running'""",
                        (attempt_id,),
                    )
                    recovery_uow.commit()
            return {
                "task_id": task_id, "attempt_id": attempt_id,
                "status": "unknown", "exit_code": None,
                "stdout": result.get("stdout", ""), "stderr": result.get("stderr", ""),
                "duration_ms": result.get("duration_ms", 0),
                "permit_kind": "development_temporary",
                "execution_verified": False, "execution_enabled": False,
                "outcome_unknown": True,
                "queue_release_safe": queue_release_safe,
                **({"session_context": session_context} if session_context is not None else {}),
                **({key: result[key] for key in ("session_reused", "blocks_executed", "session_alive", "block_sequence", "session_restarted", "interrupt_attempted", "session_scope", "session_context_lost") if key in result}),
            }
        self._finish(attempt_id, result["status"], result.get("exit_code"),
                     result.get("stdout", ""), result.get("stderr", ""),
                     result.get("duration_ms"))
        return {
            "task_id": task_id, "attempt_id": attempt_id,
            "status": result["status"], "exit_code": result.get("exit_code"),
            "stdout": result.get("stdout", ""), "stderr": result.get("stderr", ""),
            "duration_ms": result.get("duration_ms", 0),
            "permit_kind": "development_temporary",
            "execution_verified": True, "execution_enabled": False,
            **({"session_context": session_context} if session_context is not None else {}),
            **({key: result[key] for key in ("session_reused", "blocks_executed", "session_alive", "block_sequence", "session_restarted", "interrupt_attempted", "session_scope") if key in result}),
        }

    def _finish(self, attempt_id: str, status: str, exit_code: int | None,
                stdout: str, stderr: str, duration_ms: int | None = None) -> None:
        finished = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime())
        with self._uow_factory() as uow:
            uow.connection.execute(
                """UPDATE development_execution_attempts
                   SET status=?,execution_phase='finished',exit_code=?,stdout=?,stderr=?,finished_at_utc=?,duration_ms=?
                   WHERE attempt_id=? AND status='running'""",
                (status, exit_code, stdout[-MAX_OUTPUT_CHARS:],
                 stderr[-MAX_OUTPUT_CHARS:], finished, duration_ms, attempt_id)
            )
            uow.commit()
