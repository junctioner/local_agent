"""Persist an extension-reported review decision after Host revalidation.

This record is an audit receipt for an extension assertion, not a cryptographic
proof of a user gesture and not a formal authorization.confirmed event.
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
_UTC_MILLIS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")


class ExtensionReviewAuthorizationError(RuntimeError):
    """A review assertion could not be safely recorded."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ExtensionReviewAuthorizationResult:
    authorization_record_id: str
    task_id: str
    request_revision: int
    task_digest: str
    script_sha256: str
    reviewed_at_utc: str
    authorization_received_at_utc: str


class ExtensionReviewAuthorizationService:
    """Revalidate the current immutable task revision and append one audit receipt."""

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
            raise ExtensionReviewAuthorizationError("HOST_IDENTIFIER_INVALID")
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

    def record_approval(
        self, *, task_id: str, request_revision: int, task_digest: str,
        script_sha256: str, reviewer_id: str, reviewed_at_utc: str,
    ) -> ExtensionReviewAuthorizationResult:
        try:
            checked_task_id = TaskId(task_id).value
        except (TypeError, ValueError) as exc:
            raise ExtensionReviewAuthorizationError("TASK_ID_INVALID") from exc
        if type(request_revision) is not int or request_revision < 1:
            raise ExtensionReviewAuthorizationError("TASK_REVISION_INVALID")
        if not isinstance(task_digest, str) or not _SHA256.fullmatch(task_digest):
            raise ExtensionReviewAuthorizationError("TASK_DIGEST_INVALID")
        if not isinstance(script_sha256, str) or not _SHA256.fullmatch(script_sha256):
            raise ExtensionReviewAuthorizationError("SCRIPT_DIGEST_INVALID")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip() or len(reviewer_id) > 128:
            raise ExtensionReviewAuthorizationError("REVIEWER_ID_INVALID")
        if not self._timestamp(reviewed_at_utc):
            raise ExtensionReviewAuthorizationError("REVIEW_TIMESTAMP_INVALID")

        # BEGIN IMMEDIATE serializes competing approvals, so the duplicate
        # lookup and append are one atomic decision.
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT t.current_revision, r.request_revision, r.task_digest,
                          r.canonical_payload_json, r.source_type
                   FROM tasks t JOIN task_revisions r
                     ON r.task_id=t.task_id AND r.request_revision=t.current_revision
                   WHERE t.task_id=?""",
                (checked_task_id,),
            ).fetchone()
            if row is None:
                raise ExtensionReviewAuthorizationError("TASK_NOT_FOUND")
            if row["current_revision"] != request_revision:
                raise ExtensionReviewAuthorizationError("TASK_REVISION_STALE")
            if row["task_digest"] != task_digest:
                raise ExtensionReviewAuthorizationError("TASK_DIGEST_MISMATCH")

            eligibility = inspect_powershell_execution_eligibility(
                canonical_payload_json=row["canonical_payload_json"],
                stored_task_digest=row["task_digest"],
                expected_task_digest=task_digest,
                source_type=row["source_type"],
                expected_script_sha256=script_sha256,
            )
            if not eligibility.eligible:
                raise ExtensionReviewAuthorizationError(eligibility.code)

            duplicate = db.execute(
                """SELECT actor_id, payload_json FROM audit_events
                   WHERE event_type='authorization.extension_review_recorded'
                     AND task_id=? AND request_revision=?
                   LIMIT 1""",
                (checked_task_id, request_revision),
            ).fetchone()
            if duplicate is not None:
                # A retry after a local extension-storage failure must recover
                # the original Host receipt rather than create a second event.
                try:
                    prior = json.loads(duplicate["payload_json"])
                except (TypeError, ValueError):
                    prior = {}
                if (duplicate["actor_id"] != reviewer_id.strip()
                        or prior.get("script_sha256") != eligibility.script_sha256
                        or prior.get("task_digest") != eligibility.task_digest
                        or prior.get("review_decision") != "approve"):
                    raise ExtensionReviewAuthorizationError("REVIEW_ALREADY_RECORDED")
                return ExtensionReviewAuthorizationResult(
                    authorization_record_id=prior["authorization_record_id"],
                    task_id=checked_task_id,
                    request_revision=request_revision,
                    task_digest=eligibility.task_digest,
                    script_sha256=eligibility.script_sha256,
                    reviewed_at_utc=prior["reviewed_at_utc"],
                    authorization_received_at_utc=prior["authorization_received_at_utc"],
                )

            authorization_record_id = self._id(self._ids.new_authorization_request_id())
            event_id = self._id(self._ids.new_event_id())
            transaction_id = self._id(self._ids.new_transaction_id())
            received_at = self._clock.utc_now().value
            host_session_id = self._clock.host_session_id().value
            event = PendingAuditEvent(
                event_id=event_id,
                transaction_id=transaction_id,
                transaction_purpose="authorization_extension_review",
                event_type="authorization.extension_review_recorded",
                event_schema_version=1,
                occurred_at_utc=received_at,
                host_session_id=host_session_id,
                actor_type=ActorType.EXTENSION.value,
                actor_id=reviewer_id.strip(),
                source=EventSource.FIREFOX_EXTENSION.value,
                outcome=EventOutcome.ACCEPTED.value,
                payload_json={
                    "authorization_record_id": authorization_record_id,
                    "review_decision": "approve",
                    "reviewer_id": reviewer_id.strip(),
                    "reviewed_at_utc": reviewed_at_utc,
                    "authorization_received_at_utc": received_at,
                    "review_evidence_source": "firefox_extension",
                    "interaction_verification": "unverified_extension_assertion",
                    "source_kind": "powershell_code_block",
                    "script_sha256": eligibility.script_sha256,
                    "task_digest": eligibility.task_digest,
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
            return ExtensionReviewAuthorizationResult(
                authorization_record_id=authorization_record_id,
                task_id=checked_task_id,
                request_revision=request_revision,
                task_digest=eligibility.task_digest,
                script_sha256=eligibility.script_sha256,
                reviewed_at_utc=reviewed_at_utc,
                authorization_received_at_utc=received_at,
            )
