"""Native Host adapter for the current, audit-backed Task Intake runtime."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .application.task_intake_service import TaskIntakeService
from .application.task_request_factory import (
    DefaultTaskPayloadCanonicalizer,
    TaskRequestFactory,
)
from .domain.enums import TaskRequestSourceType
from .infrastructure.clock import SystemClock
from .infrastructure.id_generator import SecureIdGenerator
from .infrastructure.jcs_canonicalizer import (
    Rfc8785Canonicalizer,
    Sha256DigestProvider,
)
from .infrastructure.sqlite.bootstrap import (
    SCHEMA_FORMAT_VERSION,
    SQLiteFreshInstallBootstrap,
)
from .infrastructure.sqlite.unit_of_work import (
    SQLiteReadOnlyUnitOfWorkFactory,
    SQLiteUnitOfWorkFactory,
)


class NativeHostTaskIntakeUnavailable(RuntimeError):
    """The current task database is absent, invalid, or incompatible."""


class _LazyPowerShellSessionManager:
    """Use the Host-prewarmed manager, or create one only when execution is requested."""

    def __init__(self, manager=None):
        import threading
        self._manager = manager
        self._lock = threading.RLock()

    def _get(self):
        with self._lock:
            if self._manager is None:
                from .application.powershell_session_manager import PowerShellSessionManager
                self._manager = PowerShellSessionManager()
            return self._manager

    def execute_block(self, **kwargs):
        return self._get().execute_block(**kwargs)

    def close_group(self, *args, **kwargs):
        if self._manager is None:
            return {"closed": False, "session_closed": False}
        return self._manager.close_group(*args, **kwargs)

    def close_task(self, *args, **kwargs):
        if self._manager is None:
            return {"closed": False, "session_closed": False}
        return self._manager.close_task(*args, **kwargs)

    def close_all(self, *args, **kwargs):
        if self._manager is None:
            return 0
        return self._manager.close_all(*args, **kwargs)

    def snapshot(self):
        if self._manager is None:
            return []
        return self._manager.snapshot()

    def __del__(self):
        try:
            self.close_all("runtime_disposed")
        except Exception:
            pass


class NativeHostTaskIntakeRuntime:
    """Production adapter exposing submit and metadata-only query operations."""

    def __init__(self, database_path: str | Path, *, powershell_session_manager=None):
        self.database_path = Path(database_path).expanduser()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        if self.database_path.is_symlink():
            raise NativeHostTaskIntakeUnavailable("task database path must not be a symbolic link")

        if not self.database_path.exists():
            try:
                SQLiteFreshInstallBootstrap().initialize(self.database_path)
            except Exception as exc:
                # A concurrent host may have won the create race. Never accept
                # that database without validating its current schema marker.
                if not self.database_path.is_file():
                    raise NativeHostTaskIntakeUnavailable(
                        "current task database could not be initialized"
                    ) from exc

        self._write_uow_factory = SQLiteUnitOfWorkFactory(self.database_path)
        self._read_uow_factory = SQLiteReadOnlyUnitOfWorkFactory(self.database_path)
        self._verify_schema()

        self._ids = SecureIdGenerator()
        self._clock = SystemClock(self._ids.new_host_session_id())
        canonicalizer = DefaultTaskPayloadCanonicalizer(
            Rfc8785Canonicalizer(), Sha256DigestProvider()
        )
        self._service = TaskIntakeService(
            uow_factory=self._write_uow_factory,
            task_request_factory=TaskRequestFactory(canonicalizer),
            id_generator=self._ids,
            clock=self._clock,
        )

        from .application.extension_review_authorization_service import (
            ExtensionReviewAuthorizationService,
        )
        self._extension_review_authorization_service = ExtensionReviewAuthorizationService(
            uow_factory=self._write_uow_factory,
            id_generator=self._ids,
            clock=self._clock,
        )

        from .application.execution_intent_service import ExecutionIntentService
        self._execution_intent_service = ExecutionIntentService(
            uow_factory=self._write_uow_factory,
            id_generator=self._ids,
            clock=self._clock,
        )

        self._powershell_session_manager = _LazyPowerShellSessionManager(
            powershell_session_manager
        )

        from .application.development_powershell_execution_service import (
            DevelopmentPowerShellExecutionService,
        )
        self._development_powershell_execution_service = DevelopmentPowerShellExecutionService(
            uow_factory=self._write_uow_factory,
            session_manager=self._powershell_session_manager,
        )

        from .application.result_evidence_registration_service import (
            ResultEvidenceRegistrationService,
        )
        self._result_evidence_service = ResultEvidenceRegistrationService(
            uow_factory=self._write_uow_factory,
            id_generator=self._ids,
            clock=self._clock,
        )

        from .application.result_evidence_query_service import ResultEvidenceQueryService
        self._result_evidence_query_service = ResultEvidenceQueryService(
            uow_factory=self._read_uow_factory,
        )

    def _verify_schema(self) -> None:
        try:
            with self._read_uow_factory() as uow:
                row = uow.connection.execute(
                    "SELECT value FROM installation_metadata WHERE key='schema_format_version'"
                ).fetchone()
        except Exception as exc:
            raise NativeHostTaskIntakeUnavailable(
                "task database is not a readable CLEA current-schema database"
            ) from exc
        if row is None or row["value"] != SCHEMA_FORMAT_VERSION:
            raise NativeHostTaskIntakeUnavailable(
                "task database schema version is not supported"
            )

    def submit(self, task: dict[str, Any]) -> dict[str, Any]:
        result = self._service.submit(
            task,
            source_type=TaskRequestSourceType.EXTENSION_REQUEST.value,
        )
        if result.status in {"accepted", "duplicate"}:
            return {
                "accepted": True,
                "duplicate": result.status == "duplicate",
                "task_id": result.task_id,
                "status": "received",
                "request_revision": result.request_revision,
                "task_digest": result.task_digest,
                "created_at": self._created_at(result.task_id),
                "execution_enabled": False,
            }
        if result.status == "conflict":
            return {
                "accepted": False,
                "duplicate": False,
                "task_id": result.task_id,
                "status": "rejected",
                "code": result.reason_code or "TASK_ID_CONFLICT",
                "message": "The task ID already exists with a different revision",
                "execution_enabled": False,
            }
        return {
            "accepted": False,
            "status": "rejected",
            "code": result.reason_code or "TASK_REJECTED",
            "message": "Task failed CLEA Task Protocol validation",
            "execution_enabled": False,
        }

    def inspect_powershell_execution_eligibility(
        self, *, task_id: str, expected_task_digest: str,
        expected_script_sha256: str,
    ) -> dict[str, Any]:
        """Check a persisted current revision; never authorizes or executes it."""
        from .application.powershell_execution_eligibility import (
            inspect_powershell_execution_eligibility,
        )
        from .domain.identifiers import TaskId

        try:
            checked_task_id = TaskId(task_id).value
        except (TypeError, ValueError):
            return {"found": False, "eligible": False, "code": "TASK_ID_INVALID"}

        with self._read_uow_factory() as uow:
            row = uow.connection.execute(
                """SELECT r.request_revision, r.task_digest, r.canonical_payload_json,
                          r.source_type
                   FROM tasks t JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   WHERE t.task_id=?""",
                (checked_task_id,),
            ).fetchone()
        if row is None:
            return {"found": False, "eligible": False, "code": "TASK_NOT_FOUND"}

        result = inspect_powershell_execution_eligibility(
            canonical_payload_json=row["canonical_payload_json"],
            stored_task_digest=row["task_digest"],
            expected_task_digest=expected_task_digest,
            source_type=row["source_type"],
            expected_script_sha256=expected_script_sha256,
        )
        return {
            "found": True,
            "eligible": result.eligible,
            "code": result.code,
            "task_id": checked_task_id,
            "request_revision": row["request_revision"],
            "task_digest": result.task_digest,
            "script_sha256": result.script_sha256,
            "execution_enabled": False,
            "execution_started": False,
        }

    def record_extension_review_approval(
        self, *, task_id: str, request_revision: int, task_digest: str,
        script_sha256: str, reviewer_id: str, reviewed_at_utc: str,
    ) -> dict[str, Any]:
        """Persist a Host-revalidated extension review assertion; never enables execution."""
        result = self._extension_review_authorization_service.record_approval(
            task_id=task_id,
            request_revision=request_revision,
            task_digest=task_digest,
            script_sha256=script_sha256,
            reviewer_id=reviewer_id,
            reviewed_at_utc=reviewed_at_utc,
        )
        return {
            "recorded": True,
            "authorization_record_id": result.authorization_record_id,
            "task_id": result.task_id,
            "request_revision": result.request_revision,
            "task_digest": result.task_digest,
            "script_sha256": result.script_sha256,
            "reviewed_at_utc": result.reviewed_at_utc,
            "authorization_received_at_utc": result.authorization_received_at_utc,
            "execution_started": False,
            "execution_enabled": False,
        }

    def request_execution_intent(
        self, *, task_id: str, request_revision: int, task_digest: str,
        script_sha256: str, review_authorization_record_id: str,
        reviewer_id: str, requested_at_utc: str,
    ) -> dict[str, Any]:
        """Persist an explicit request only; this does not authorize or start execution."""
        result = self._execution_intent_service.request_execution(
            task_id=task_id,
            request_revision=request_revision,
            task_digest=task_digest,
            script_sha256=script_sha256,
            review_authorization_record_id=review_authorization_record_id,
            reviewer_id=reviewer_id,
            requested_at_utc=requested_at_utc,
        )
        return {
            "recorded": True,
            "execution_intent_id": result.execution_intent_id,
            "task_id": result.task_id,
            "request_revision": result.request_revision,
            "task_digest": result.task_digest,
            "script_sha256": result.script_sha256,
            "review_authorization_record_id": result.review_authorization_record_id,
            "requested_at_utc": result.requested_at_utc,
            "host_recorded_at_utc": result.host_recorded_at_utc,
            "execution_authorized": False,
            "execution_started": False,
            "execution_enabled": False,
        }

    def execute_development_powershell(
        self, *, task_id: str, request_revision: int, task_digest: str,
        script_sha256: str, review_authorization_record_id: str,
        execution_intent_id: str, timeout_seconds: int = 30,
        session_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute once under the explicit development-only temporary permit."""
        return self._development_powershell_execution_service.execute(
            task_id=task_id,
            request_revision=request_revision,
            task_digest=task_digest,
            script_sha256=script_sha256,
            review_authorization_record_id=review_authorization_record_id,
            execution_intent_id=execution_intent_id,
            timeout_seconds=timeout_seconds,
            session_context=session_context,
        )

    def execute_powershell_session_block(
        self, *, task_id: str, script: str, working_directory: str,
        timeout_seconds: int = 30,
    ) -> dict[str, Any]:
        """Run one already-authorized block in the global shared PowerShell session."""
        from .application.powershell_session_manager import PowerShellSessionError
        try:
            return self._powershell_session_manager.execute_block(
                task_id=task_id, script=script, working_directory=working_directory,
                timeout_seconds=timeout_seconds,
            )
        except PowerShellSessionError as exc:
            return {
                "task_id": task_id, "status": "rejected", "code": exc.code,
                "execution_verified": False, "execution_enabled": False,
            }

    def close_powershell_group_session(self, task_group_id: str, reason: str = "task_group_completed") -> dict[str, Any]:
        """Release a response/task-group queue reservation without closing the interpreter."""
        return self._powershell_session_manager.close_group(task_group_id, reason)

    def close_powershell_task_session(self, task_id: str, reason: str = "task_completed") -> dict[str, Any]:
        return self._powershell_session_manager.close_task(task_id, reason)

    def close_all_powershell_sessions(self, reason: str = "host_shutdown") -> int:
        return self._powershell_session_manager.close_all(reason)

    def powershell_session_snapshot(self) -> list[dict[str, Any]]:
        return self._powershell_session_manager.snapshot()

    def register_result(self, *, task_id: str, payload: dict[str, Any],
                        result_kind: str = "host_observation") -> dict[str, Any]:
        """Register a Host-originated observation; never marks execution verified."""
        result = self._result_evidence_service.register_result(
            task_id=task_id,
            payload=payload,
            result_kind=result_kind,
            source_type="host_internal",
        )
        return {
            "registered": True,
            "result_id": result.record_id,
            "digest": result.digest,
            "execution_verified": False,
            "execution_enabled": False,
        }

    def register_evidence(self, *, content: bytes, evidence_type: str,
                          task_id: str | None = None,
                          execution_attempt_id: str | None = None,
                          result_id: str | None = None,
                          storage_ref: str | None = None) -> dict[str, Any]:
        """Register bytes supplied to the Host, with Host-owned source attribution."""
        result = self._result_evidence_service.register_evidence(
            content=content,
            evidence_type=evidence_type,
            source_type="native_host",
            task_id=task_id,
            execution_attempt_id=execution_attempt_id,
            result_id=result_id,
            storage_ref=storage_ref,
        )
        return {
            "registered": True,
            "evidence_id": result.record_id,
            "digest": result.digest,
            "execution_verified": False,
            "execution_enabled": False,
        }

    def verify_evidence_digest(self, *, evidence_id: str, content: bytes,
                               expected_digest: str) -> dict[str, Any]:
        """Verify byte integrity only; this is not execution verification."""
        result = self._result_evidence_service.verify_evidence_digest(
            evidence_id=evidence_id,
            content=content,
            expected_digest=expected_digest,
        )
        return {
            "verified": result.status == "verified",
            "evidence_id": result.record_id,
            "digest": result.digest,
            "verification_status": result.status,
            "execution_verified": False,
            "execution_enabled": False,
        }

    def get_result(self, result_id: str) -> dict[str, Any]:
        """Read one registered result through the read-only database boundary."""
        return self._result_evidence_query_service.get_result(result_id=result_id)

    def get_evidence(
        self, evidence_id: str, *, task_id: str | None = None,
        execution_attempt_id: str | None = None, result_id: str | None = None,
    ) -> dict[str, Any]:
        """Read evidence metadata while enforcing association scopes."""
        return self._result_evidence_query_service.get_evidence(
            evidence_id=evidence_id, task_id=task_id,
            execution_attempt_id=execution_attempt_id, result_id=result_id,
        )

    def _created_at(self, task_id: str | None) -> str | None:
        if task_id is None:
            return None
        with self._read_uow_factory() as uow:
            row = uow.connection.execute(
                "SELECT created_at_utc FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        return row["created_at_utc"] if row is not None else None

    def get_development_powershell_execution_result(self, task_id: str) -> dict[str, Any]:
        """Read the latest Host-owned PowerShell attempt from the current database."""
        import re

        if not isinstance(task_id, str) or not re.fullmatch(r"[A-Za-z0-9._-]{8,128}", task_id):
            return {"found": False, "task_id": task_id if isinstance(task_id, str) else None,
                    "code": "TASK_ID_INVALID", "execution_enabled": False}

        with self._read_uow_factory() as uow:
            row = uow.connection.execute(
                """SELECT a.attempt_id, a.task_id, a.request_revision, a.execution_intent_id,
                          a.authorization_record_id, a.task_digest, a.script_sha256,
                          a.permit_kind, a.status, a.exit_code, a.stdout, a.stderr,
                          a.started_at_utc, a.finished_at_utc, a.duration_ms,
                          a.host_pid, a.host_creation_time, a.execution_phase, a.queue_release_safe
                   FROM development_execution_attempts a
                   JOIN tasks t ON t.task_id=a.task_id
                   JOIN task_revisions r ON r.task_id=a.task_id
                     AND r.request_revision=a.request_revision
                   WHERE a.task_id=?
                   ORDER BY a.started_at_utc DESC, a.rowid DESC LIMIT 1""",
                (task_id,),
            ).fetchone()

        if row is None:
            return {"found": False, "task_id": task_id, "execution_enabled": False}

        duration_ms = row["duration_ms"]
        outcome_unknown = False
        safe_to_advance = bool(row["queue_release_safe"])
        if row["status"] == "running":
            import os
            from .application.powershell_session_manager import _process_is_alive
            owner_pid = row["host_pid"]
            owner_creation_time = row["host_creation_time"]
            host_alive = (
                owner_pid is not None
                and _process_is_alive(owner_pid, owner_creation_time)
            )
            # A live Host PID alone does not prove this attempt is still being
            # handled by the global PowerShell interpreter. Require an exact
            # in-memory attempt correlation; otherwise retain UNKNOWN and never
            # let the caller infer that the command can be replayed.
            sessions = self._powershell_session_manager.snapshot()
            active_attempt = any(
                item.get("active_execution_attempt_id") == row["attempt_id"]
                for item in sessions
            )
            # STARTING means the durable permit exists but the execution
            # boundary has not been durably crossed. Never infer it is running.
            phase_running = row["execution_phase"] == "running"
            outcome_unknown = not (phase_running and host_alive and active_attempt)
            # Windows PowerShell children are contained by a kill-on-close Job
            # Object. A dead owning Host proves its child session was reaped.
            safe_to_advance = safe_to_advance or bool(
                os.name == "nt" and owner_pid is not None
                and not host_alive and not active_attempt
            )
        reported_status = "unknown" if outcome_unknown else row["status"]

        result = {
            "task_id": row["task_id"],
            "attempt_id": row["attempt_id"],
            "request_revision": row["request_revision"],
            "execution_intent_id": row["execution_intent_id"],
            "review_authorization_record_id": row["authorization_record_id"],
            "task_digest": row["task_digest"],
            "script_sha256": row["script_sha256"],
            "status": reported_status,
            "outcome_unknown": outcome_unknown,
            "queue_release_safe": bool(outcome_unknown and safe_to_advance),
            "exit_code": None if outcome_unknown else row["exit_code"],
            "stdout": (row["stdout"] or "")[-32 * 1024:],
            "stderr": (row["stderr"] or "")[-32 * 1024:],
            "started_at_utc": row["started_at_utc"],
            "finished_at_utc": row["finished_at_utc"],
            "duration_ms": duration_ms,
            "permit_kind": "development_temporary",
            "execution_verified": reported_status in {"completed", "failed", "timed_out"},
            "execution_enabled": False,
        }
        return {"found": True, "task_id": task_id, "result": result,
                "execution_verified": result["execution_verified"],
                "execution_enabled": False}

    def get(self, task_id: str) -> dict[str, Any]:
        with self._read_uow_factory() as uow:
            row = uow.connection.execute(
                """SELECT t.task_id, t.created_at_utc, t.updated_at_utc,
                          r.task_digest, p.task_state
                   FROM tasks t
                   JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   JOIN task_state_projection p ON p.task_id=t.task_id
                   WHERE t.task_id=?""",
                (task_id,),
            ).fetchone()
        if row is None:
            return {
                "found": False,
                "task_id": task_id,
                "execution_enabled": False,
            }
        return {
            "found": True,
            "task_id": row["task_id"],
            "task_digest": row["task_digest"],
            "status": str(row["task_state"]).lower(),
            "created_at": row["created_at_utc"],
            "updated_at": row["updated_at_utc"],
            "result": None,
            "execution_enabled": False,
        }
