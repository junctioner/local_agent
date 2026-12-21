"""Record an explicit execution-intent request without authorizing or dispatching execution.

The event is deliberately weaker than authorization.confirmed: it proves only
that the extension requested the next step after a Host-persisted review receipt.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import re

from .powershell_execution_eligibility import inspect_powershell_execution_eligibility
from ..domain.enums import ActorType, EventOutcome, EventSource
from ..domain.identifiers import TaskId
from ..infrastructure.audit.event_store import AuditEventRepository, PendingAuditEvent

_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_UTC_MILLIS = re.compile(r"^\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}\\.\\d{3}Z$")


class ExecutionIntentError(RuntimeError):
    """An execution-intent request could not be safely recorded."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ExecutionIntentResult:
    execution_intent_id: str
    task_id: str
    request_revision: int
    task_digest: str
    script_sha256: str
    review_authorization_record_id: str
    requested_at_utc: str
    host_recorded_at_utc: str


class ExecutionIntentService:
    """Revalidate review and current task state, then append one Host-owned intent event."""

    def __init__(self, *, uow_factory, id_generator, clock, event_schema_registry=None):
        if not callable(uow_factory):
            raise TypeError("uow_factory must be callable")
        for method in ("new_authorization_request_id", "new_event_id", "new_transaction_id"):
            if not callable(getattr(id_generator, method, None)):
                raise TypeError(f"id_generator must implement {method}")
        for method in ("utc_now", "host_session_id"):
            if not callable(getattr(clock, method, None)):
                raise TypeError(f"clock must implement {method}")
        self._uow_factory = uow_factory
        self._ids = id_generator
        self._clock = clock
        if event_schema_registry is None:
            from ..contracts.catalog import build_default_event_schema_registry
            event_schema_registry = build_default_event_schema_registry()
        self._registry = event_schema_registry

    @staticmethod
    def _id(value) -> str:
        result = getattr(value, "value", None)
        if not isinstance(result, str) or not result:
            raise ExecutionIntentError("HOST_IDENTIFIER_INVALID")
        return result

    @staticmethod
    def _timestamp(value: str) -> bool:
        if not isinstance(value, str) or not _UTC_MILLIS.fullmatch(value):
            return False
        try:
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
            return True
        except ValueError:
            return False

    def request_execution(
        self, *, task_id: str, request_revision: int, task_digest: str,
        script_sha256: str, review_authorization_record_id: str,
        reviewer_id: str, requested_at_utc: str,
    ) -> ExecutionIntentResult:
        try:
            checked_task_id = TaskId(task_id).value
        except (TypeError, ValueError) as exc:
            raise ExecutionIntentError("TASK_ID_INVALID") from exc
        if type(request_revision) is not int or request_revision < 1:
            raise ExecutionIntentError("TASK_REVISION_INVALID")
        if not isinstance(task_digest, str) or not _SHA256.fullmatch(task_digest):
            raise ExecutionIntentError("TASK_DIGEST_INVALID")
        if not isinstance(script_sha256, str) or not _SHA256.fullmatch(script_sha256):
            raise ExecutionIntentError("SCRIPT_DIGEST_INVALID")
        if not isinstance(review_authorization_record_id, str) or not 16 <= len(review_authorization_record_id) <= 128:
            raise ExecutionIntentError("REVIEW_RECEIPT_ID_INVALID")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip() or len(reviewer_id) > 128:
            raise ExecutionIntentError("REVIEWER_ID_INVALID")
        if not self._timestamp(requested_at_utc):
            raise ExecutionIntentError("REQUEST_TIMESTAMP_INVALID")

        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT t.current_revision, r.task_digest, r.canonical_payload_json,
                          r.source_type
                   FROM tasks t JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   WHERE t.task_id=?""",
                (checked_task_id,),
            ).fetchone()
            if row is None:
                raise ExecutionIntentError("TASK_NOT_FOUND")
            if row["current_revision"] != request_revision:
                raise ExecutionIntentError("TASK_REVISION_STALE")
            if row["task_digest"] != task_digest:
                raise ExecutionIntentError("TASK_DIGEST_MISMATCH")

            eligibility = inspect_powershell_execution_eligibility(
                canonical_payload_json=row["canonical_payload_json"],
                stored_task_digest=row["task_digest"],
                expected_task_digest=task_digest,
                source_type=row["source_type"],
                expected_script_sha256=script_sha256,
            )
            if not eligibility.eligible:
                raise ExecutionIntentError(eligibility.code)

            review_row = db.execute(
                """SELECT actor_id, payload_json FROM audit_events
                   WHERE event_type='authorization.extension_review_recorded'
                     AND task_id=? AND request_revision=?
                   ORDER BY sequence_no DESC LIMIT 1""",
                (checked_task_id, request_revision),
            ).fetchone()
            if review_row is None:
                raise ExecutionIntentError("HOST_REVIEW_RECEIPT_NOT_FOUND")
            try:
                review = json.loads(review_row["payload_json"])
            except (TypeError, ValueError) as exc:
                raise ExecutionIntentError("HOST_REVIEW_RECEIPT_INVALID") from exc
            if (review.get("authorization_record_id") != review_authorization_record_id
                    or review.get("review_decision") != "approve"
                    or review.get("script_sha256") != eligibility.script_sha256
                    or review.get("task_digest") != eligibility.task_digest
                    or review_row["actor_id"] != reviewer_id.strip()):
                raise ExecutionIntentError("HOST_REVIEW_RECEIPT_MISMATCH")

            duplicate = db.execute(
                """SELECT actor_id, payload_json FROM audit_events
                   WHERE event_type='authorization.execution_intent_recorded'
                     AND task_id=? AND request_revision=?
                   ORDER BY sequence_no DESC LIMIT 1""",
                (checked_task_id, request_revision),
            ).fetchone()
            if duplicate is not None:
                try:
                    prior = json.loads(duplicate["payload_json"])
                except (TypeError, ValueError) as exc:
                    raise ExecutionIntentError("EXECUTION_INTENT_RECORD_INVALID") from exc
                if (duplicate["actor_id"] != reviewer_id.strip()
                        or prior.get("review_authorization_record_id") != review_authorization_record_id
                        or prior.get("script_sha256") != eligibility.script_sha256
                        or prior.get("task_digest") != eligibility.task_digest):
                    raise ExecutionIntentError("EXECUTION_INTENT_ALREADY_RECORDED")
                return ExecutionIntentResult(
                    execution_intent_id=prior["execution_intent_id"],
                    task_id=checked_task_id,
                    request_revision=request_revision,
                    task_digest=eligibility.task_digest,
                    script_sha256=eligibility.script_sha256,
                    review_authorization_record_id=review_authorization_record_id,
                    requested_at_utc=prior["requested_at_utc"],
                    host_recorded_at_utc=prior["host_recorded_at_utc"],
                )

            intent_id = self._id(self._ids.new_authorization_request_id())
            event_id = self._id(self._ids.new_event_id())
            transaction_id = self._id(self._ids.new_transaction_id())
            recorded_at = self._clock.utc_now().value
            event = PendingAuditEvent(
                event_id=event_id,
                transaction_id=transaction_id,
                transaction_purpose="authorization_request",
                event_type="authorization.execution_intent_recorded",
                event_schema_version=1,
                occurred_at_utc=recorded_at,
                host_session_id=self._clock.host_session_id().value,
                actor_type=ActorType.EXTENSION.value,
                actor_id=reviewer_id.strip(),
                source=EventSource.FIREFOX_EXTENSION.value,
                outcome=EventOutcome.ACCEPTED.value,
                payload_json={
                    "execution_intent_id": intent_id,
                    "review_authorization_record_id": review_authorization_record_id,
                    "intent_decision": "request_execution",
                    "reviewer_id": reviewer_id.strip(),
                    "requested_at_utc": requested_at_utc,
                    "host_recorded_at_utc": recorded_at,
                    "source_kind": "powershell_code_block",
                    "script_sha256": eligibility.script_sha256,
                    "task_digest": eligibility.task_digest,
                    "execution_authorized": False,
                    "execution_started": False,
                    "execution_enabled": False,
                },
                task_id=checked_task_id,
                request_revision=request_revision,
                authorization_request_id=None,
            )
            AuditEventRepository(
                uow, self._registry, clock=lambda: self._clock.utc_now().value
            ).append((event,))
            uow.commit()
            return ExecutionIntentResult(
                execution_intent_id=intent_id,
                task_id=checked_task_id,
                request_revision=request_revision,
                task_digest=eligibility.task_digest,
                script_sha256=eligibility.script_sha256,
                review_authorization_record_id=review_authorization_record_id,
                requested_at_utc=requested_at_utc,
                host_recorded_at_utc=recorded_at,
            )
