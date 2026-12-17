"""Atomic Task Intake application service.

Validation, immutable revision persistence, conflict recording, audit append,
and initial task projection all share one caller-owned SQLite write UoW.
This service records requests only; it never authorizes or executes tasks.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import uuid
from typing import Any

from .task_request_factory import TaskRequestFactory, TaskValidationError
from ..contracts.catalog import build_default_event_schema_registry
from ..domain.enums import ActorType, EventOutcome, EventSource, TaskRequestSourceType, TaskState
from ..infrastructure.audit.event_store import (
    AuditEventRepository,
    PendingAuditEvent,
)
from ..infrastructure.sqlite.unit_of_work import (
    SQLiteUnitOfWorkError,
)


class TaskIntakeError(RuntimeError):
    """A task intake operation could not be completed safely."""


@dataclass(frozen=True, slots=True)
class TaskIntakeResult:
    status: str
    request_id: str
    task_id: str | None = None
    request_revision: int | None = None
    task_digest: str | None = None
    conflict_id: str | None = None
    reason_code: str | None = None


class TaskIntakeService:
    """Validate and atomically register immutable Task Protocol revisions."""

    def __init__(self, *, uow_factory, task_request_factory: TaskRequestFactory,
                 id_generator, clock, event_schema_registry=None) -> None:
        if not callable(uow_factory):
            raise TypeError("uow_factory must be callable")
        if not isinstance(task_request_factory, TaskRequestFactory):
            raise TypeError("task_request_factory must be TaskRequestFactory")
        for method in ("new_event_id", "new_transaction_id"):
            if not callable(getattr(id_generator, method, None)):
                raise TypeError(f"id_generator must implement {method}")
        for method in ("utc_now", "host_session_id"):
            if not callable(getattr(clock, method, None)):
                raise TypeError(f"clock must implement {method}")
        self._uow_factory = uow_factory
        self._factory = task_request_factory
        self._ids = id_generator
        self._clock = clock
        self._registry = event_schema_registry or build_default_event_schema_registry()

    @staticmethod
    def _id(value) -> str:
        raw = getattr(value, "value", None)
        if not isinstance(raw, str) or not raw:
            raise TaskIntakeError("host identifier generator returned an invalid identifier")
        return raw

    def _event(self, *, event_type: str, event_id: str, transaction_id: str,
               occurred_at: str, host_session_id: str, outcome: str,
               payload: dict[str, Any], task_id: str | None = None,
               request_revision: int | None = None, reason_code: str | None = None):
        return PendingAuditEvent(
            event_id=event_id,
            transaction_id=transaction_id,
            transaction_purpose="task_intake",
            event_type=event_type,
            event_schema_version=1,
            occurred_at_utc=occurred_at,
            host_session_id=host_session_id,
            actor_type=ActorType.HOST.value,
            actor_id="native_host",
            source=EventSource.NATIVE_HOST.value,
            outcome=outcome,
            payload_json=payload,
            task_id=task_id,
            request_revision=request_revision,
            reason_code=reason_code,
        )

    def submit(self, untrusted_payload: dict[str, Any], *,
               source_type: str = TaskRequestSourceType.EXTENSION_REQUEST.value) -> TaskIntakeResult:
        try:
            source = TaskRequestSourceType(source_type).value
        except (TypeError, ValueError) as exc:
            raise TaskIntakeError("task source type is unsupported") from exc

        request = None
        validation_error = None
        try:
            request = self._factory.from_untrusted_json(untrusted_payload)
        except TaskValidationError as exc:
            validation_error = exc

        transaction_id = self._id(self._ids.new_transaction_id())
        request_id = transaction_id
        event_id = self._id(self._ids.new_event_id())
        occurred_at = self._clock.utc_now().value
        host_session_id = self._clock.host_session_id().value

        with self._uow_factory() as uow:
            audit = AuditEventRepository(
                uow, self._registry, clock=lambda: self._clock.utc_now().value
            )
            if validation_error is not None:
                audit.append((self._event(
                    event_type="task.validation_failed",
                    event_id=event_id,
                    transaction_id=transaction_id,
                    occurred_at=occurred_at,
                    host_session_id=host_session_id,
                    outcome=EventOutcome.REJECTED.value,
                    payload={
                        "reason_code": validation_error.code,
                        "field_path": validation_error.field_path.value,
                    },
                    reason_code=validation_error.code,
                ),))
                uow.commit()
                return TaskIntakeResult(
                    status="rejected", request_id=request_id,
                    reason_code=validation_error.code,
                )

            assert request is not None
            task_id = request.task_id.value
            task_digest = request.task_digest.value.value
            canonical_payload = request.canonical_payload_bytes.decode("utf-8")
            now = occurred_at
            db = uow.connection
            existing = db.execute(
                """SELECT t.current_revision, r.task_digest, r.schema_version,
                          r.canonical_payload_json
                   FROM tasks t JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   WHERE t.task_id=?""",
                (task_id,),
            ).fetchone()

            received = self._event(
                event_type="task.received", event_id=event_id,
                transaction_id=transaction_id, occurred_at=occurred_at,
                host_session_id=host_session_id,
                outcome=EventOutcome.ACCEPTED.value,
                payload={
                    "request_id": request_id,
                    "task_digest": task_digest,
                    "source_type": source,
                },
                task_id=task_id,
            )

            if existing is not None:
                revision = existing["current_revision"]
                digest_matches = existing["task_digest"] == task_digest
                exact_match = (
                    digest_matches
                    and existing["schema_version"] == request.schema_version
                    and existing["canonical_payload_json"] == canonical_payload
                )
                conflict_id = None
                reason = None
                status = "duplicate" if exact_match else "conflict"
                outcome = EventOutcome.ACCEPTED.value if exact_match else EventOutcome.REJECTED.value
                if not exact_match:
                    reason = "TASK_ID_CONFLICT" if not digest_matches else "TASK_DIGEST_COLLISION"
                    conflict_id = "conflict_" + uuid.uuid4().hex
                    db.execute(
                        """INSERT INTO task_conflicts
                           (conflict_id, task_id, request_id, existing_digest,
                            incoming_digest, detected_at_utc, reason_code)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (conflict_id, task_id, request_id, existing["task_digest"],
                         task_digest, now, reason),
                    )
                duplicate_event = self._event(
                    event_type="task.duplicate_received",
                    event_id=self._id(self._ids.new_event_id()),
                    transaction_id=transaction_id,
                    occurred_at=occurred_at,
                    host_session_id=host_session_id,
                    outcome=outcome,
                    payload={
                        "request_id": request_id,
                        "existing_event_id": self._existing_received_event_id(db, task_id),
                        "digest_match": bool(digest_matches),
                    },
                    task_id=task_id,
                    request_revision=revision,
                    reason_code=reason,
                )
                audit.append((received, duplicate_event))
                uow.commit()
                return TaskIntakeResult(
                    status=status, request_id=request_id, task_id=task_id,
                    request_revision=revision, task_digest=task_digest,
                    conflict_id=conflict_id, reason_code=reason,
                )

            db.execute(
                """INSERT INTO tasks
                   (task_id, current_revision, created_at_utc, updated_at_utc)
                   VALUES (?, 1, ?, ?)""",
                (task_id, now, now),
            )
            db.execute(
                """INSERT INTO task_revisions
                   (task_id, request_revision, task_digest, canonical_payload_json,
                    schema_version, source_type, created_at_utc)
                   VALUES (?, 1, ?, ?, ?, ?, ?)""",
                (task_id, task_digest, canonical_payload, request.schema_version, source, now),
            )
            validated_event = self._event(
                event_type="task.schema_validated",
                event_id=self._id(self._ids.new_event_id()),
                transaction_id=transaction_id,
                occurred_at=occurred_at,
                host_session_id=host_session_id,
                outcome=EventOutcome.ACCEPTED.value,
                payload={
                    "schema_version": 1,
                    "validation_summary": {
                        "schema_version": 1,
                        "checked_field_count": len(request.validated_payload),
                        "invalid_field_count": 0,
                        "canonicalization_version": request.canonicalization_version,
                    },
                },
                task_id=task_id,
                request_revision=1,
            )
            written = audit.append((received, validated_event))
            db.execute(
                """INSERT INTO task_state_projection
                   (task_id, request_revision, task_state, last_event_id,
                    last_sequence_no, updated_at_utc)
                   VALUES (?, 1, ?, ?, ?, ?)""",
                (task_id, TaskState.RECEIVED.value, written[0]["event_id"],
                 written[0]["sequence_no"], now),
            )
            uow.commit()
            return TaskIntakeResult(
                status="accepted", request_id=request_id, task_id=task_id,
                request_revision=1, task_digest=task_digest,
            )

    @staticmethod
    def _existing_received_event_id(db, task_id: str) -> str:
        row = db.execute(
            """SELECT event_id FROM audit_events
               WHERE task_id=? AND event_type='task.received'
               ORDER BY sequence_no ASC LIMIT 1""",
            (task_id,),
        ).fetchone()
        if row is None:
            raise TaskIntakeError("existing task has no authoritative task.received event")
        return row["event_id"]
