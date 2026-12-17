"""Native Host adapter for the current, audit-backed Task Intake runtime.

The runtime owns only safe registration and metadata lookup. It has no
executor, authorization, token issuance, or task execution capability.
"""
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


class NativeHostTaskIntakeRuntime:
    """Production adapter exposing submit and metadata-only query operations."""

    def __init__(self, database_path: str | Path):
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

    def _created_at(self, task_id: str | None) -> str | None:
        if task_id is None:
            return None
        with self._read_uow_factory() as uow:
            row = uow.connection.execute(
                "SELECT created_at_utc FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone()
        return row["created_at_utc"] if row is not None else None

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
