"""Read-only queries for registered Result and Evidence records."""
from __future__ import annotations
import json

class ResultEvidenceQueryError(ValueError):
    """A query is invalid or its requested association scope does not match."""

class ResultEvidenceQueryService:
    """Read immutable registration data through a read-only Unit of Work."""
    def __init__(self, *, uow_factory):
        if not callable(uow_factory):
            raise TypeError("uow_factory must be callable")
        self._uow_factory = uow_factory

    @staticmethod
    def _required_id(value: str, field: str) -> str:
        if not isinstance(value, str) or not 1 <= len(value) <= 128 or value != value.strip():
            raise ResultEvidenceQueryError(f"{field} must contain 1-128 non-padding characters")
        return value

    def get_result(self, *, result_id: str) -> dict:
        result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            row = uow.connection.execute(
                """SELECT r.result_id, r.task_id, r.execution_attempt_id, r.source_type,
                          r.result_kind, r.payload_json, r.payload_digest, r.execution_verified,
                          r.mock_only, r.recorded_at_utc, p.verification_state,
                          a.task_id AS attempt_task_id
                   FROM results r
                   LEFT JOIN result_state_projection p ON p.result_id=r.result_id
                   LEFT JOIN execution_attempts a ON a.execution_attempt_id=r.execution_attempt_id
                   WHERE r.result_id=?""", (result_id,)
            ).fetchone()
        if row is None:
            return {"found": False, "result_id": result_id}
        if row["execution_attempt_id"] is not None and row["attempt_task_id"] != row["task_id"]:
            raise ResultEvidenceQueryError("stored result attempt is missing or outside its task scope")
        if row["execution_verified"] != 0:
            raise ResultEvidenceQueryError("stored result carries an unsupported execution-verification assertion")
        try:
            payload = json.loads(row["payload_json"])
        except (TypeError, ValueError) as exc:
            raise ResultEvidenceQueryError("stored result payload is invalid") from exc
        if type(payload) is not dict:
            raise ResultEvidenceQueryError("stored result payload is not an object")
        projection_available = row["verification_state"] is not None
        return {
            "found": True, "result_id": row["result_id"], "task_id": row["task_id"],
            "execution_attempt_id": row["execution_attempt_id"], "source_type": row["source_type"],
            "result_kind": row["result_kind"], "payload": payload, "payload_digest": row["payload_digest"],
            "execution_verified": False, "mock_only": bool(row["mock_only"]),
            "recorded_at_utc": row["recorded_at_utc"],
            "verification_state": row["verification_state"] if projection_available else "unavailable",
            "projection_available": projection_available, "execution_enabled": False,
        }

    def get_evidence(self, *, evidence_id: str, task_id: str | None = None,
                     execution_attempt_id: str | None = None, result_id: str | None = None) -> dict:
        evidence_id = self._required_id(evidence_id, "evidence_id")
        if task_id is not None: task_id = self._required_id(task_id, "task_id")
        if execution_attempt_id is not None:
            execution_attempt_id = self._required_id(execution_attempt_id, "execution_attempt_id")
        if result_id is not None: result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            row = uow.connection.execute(
                """SELECT e.evidence_id, e.task_id, e.execution_attempt_id, e.result_id,
                          e.evidence_type, e.source_type, e.content_digest, e.recorded_at_utc,
                          ep.verification_state, a.task_id AS attempt_task_id,
                          r.task_id AS result_task_id, r.execution_attempt_id AS result_attempt_id
                   FROM evidence e
                   LEFT JOIN execution_attempts a ON a.execution_attempt_id=e.execution_attempt_id
                   LEFT JOIN results r ON r.result_id=e.result_id
                   LEFT JOIN evidence_state_projection ep ON ep.evidence_id=e.evidence_id
                   WHERE e.evidence_id=?""", (evidence_id,)
            ).fetchone()
        if row is None:
            return {"found": False, "evidence_id": evidence_id}
        if row["execution_attempt_id"] is not None:
            if row["task_id"] is None or row["attempt_task_id"] is None or row["attempt_task_id"] != row["task_id"]:
                raise ResultEvidenceQueryError("stored evidence attempt is missing or outside its task scope")
        if row["result_id"] is not None:
            if row["task_id"] is None or row["result_task_id"] is None or row["result_task_id"] != row["task_id"]:
                raise ResultEvidenceQueryError("stored evidence result is missing or outside its task scope")
            if row["result_attempt_id"] != row["execution_attempt_id"]:
                raise ResultEvidenceQueryError("stored evidence attempt does not match its result")
        for field, requested in (("task_id", task_id), ("execution_attempt_id", execution_attempt_id), ("result_id", result_id)):
            if requested is not None and row[field] != requested:
                raise ResultEvidenceQueryError(f"evidence does not belong to requested {field} scope")
        projection_available = row["verification_state"] is not None
        return {
            "found": True, "evidence_id": row["evidence_id"], "task_id": row["task_id"],
            "execution_attempt_id": row["execution_attempt_id"], "result_id": row["result_id"],
            "evidence_type": row["evidence_type"], "source_type": row["source_type"],
            "content_digest": row["content_digest"], "recorded_at_utc": row["recorded_at_utc"],
            "verification_state": row["verification_state"] if projection_available else "unavailable",
            "projection_available": projection_available, "execution_verified": False,
            "execution_enabled": False,
        }
