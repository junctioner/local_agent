"""Read-only queries for registered Result and Evidence records."""
from __future__ import annotations

import hashlib
import json

import rfc8785

from ..contracts.catalog import build_default_event_schema_registry
from ..domain.immutable_json import ImmutableJsonObject


class ResultEvidenceQueryError(ValueError):
    """A query is invalid or its requested association scope does not match."""


class ResultEvidenceQueryService:
    """Read immutable registration data against authoritative audit events."""

    _RESULT_EVENT_TYPES = (
        "result.received",
        "result.normalized",
        "result.verification_passed",
        "result.verification_failed",
    )
    _EVIDENCE_EVENT_TYPES = (
        "evidence.registered",
        "evidence.digest_verified",
        "evidence.source_untrusted",
        "evidence.conflict_detected",
    )

    def __init__(self, *, uow_factory, event_schema_registry=None):
        if not callable(uow_factory):
            raise TypeError("uow_factory must be callable")
        self._uow_factory = uow_factory
        self._registry = event_schema_registry or build_default_event_schema_registry()

    @staticmethod
    def _required_id(value: str, field: str) -> str:
        if not isinstance(value, str) or not 1 <= len(value) <= 128 or value != value.strip():
            raise ResultEvidenceQueryError(f"{field} must contain 1-128 non-padding characters")
        return value

    @staticmethod
    def _events_for_record(db, event_types, id_field, record_id, task_id, registry):
        placeholders = ",".join("?" for _ in event_types)
        try:
            # SQLite 3.37 permits builds without JSON1; probe rather than assume.
            db.execute("SELECT json_valid('{}'), json_extract('{}', '

    @staticmethod
    def _assert_projection_cursor(row, events, state_by_event_type, label):
        if row["verification_state"] is None:
            return
        if not events:
            raise ResultEvidenceQueryError(f"{label} projection exists without authoritative events")
        latest = events[-1]
        expected_state = state_by_event_type.get(latest["event_type"])
        if isinstance(expected_state, dict):
            expected_state = expected_state.get(latest["outcome"])
        if expected_state is None:
            raise ResultEvidenceQueryError(f"{label} latest event has no projection state for its outcome")
        if (row["last_event_id"] != latest["event_id"]
                or row["last_sequence_no"] != latest["sequence_no"]
                or row["verification_state"] != expected_state):
            raise ResultEvidenceQueryError(f"{label} projection disagrees with authoritative audit events")

    @staticmethod
    def _assert_result_lifecycle(events):
        received = [event for event in events if event["event_type"] == "result.received"]
        normalized = [event for event in events if event["event_type"] == "result.normalized"]
        if len(received) != 1 or len(normalized) != 1:
            raise ResultEvidenceQueryError("result registration audit events are missing or duplicated")
        received_event, normalized_event = received[0], normalized[0]
        if received_event["sequence_no"] >= normalized_event["sequence_no"]:
            raise ResultEvidenceQueryError("result registration event order is invalid")
        terminal = [
            event for event in events
            if event["event_type"] in ("result.verification_passed", "result.verification_failed")
        ]
        if len(terminal) > 1:
            raise ResultEvidenceQueryError("result has duplicated terminal verification events")
        if terminal and terminal[0] is not events[-1]:
            raise ResultEvidenceQueryError("result lifecycle contains events after terminal verification")

    @staticmethod
    def _assert_evidence_lifecycle(events):
        registered = [event for event in events if event["event_type"] == "evidence.registered"]
        if len(registered) != 1:
            raise ResultEvidenceQueryError("evidence registration audit event is missing or duplicated")
        if events[0] is not registered[0]:
            raise ResultEvidenceQueryError("evidence lifecycle event precedes registration")
        terminal = [
            event for event in events
            if (event["event_type"] == "evidence.digest_verified"
                and event["outcome"] in ("verified", "rejected"))
            or (event["event_type"] == "evidence.conflict_detected"
                and event["outcome"] == "rejected")
        ]
        if len(terminal) > 1:
            raise ResultEvidenceQueryError("evidence has duplicated terminal verification events")
        if terminal and terminal[0] is not events[-1]:
            raise ResultEvidenceQueryError("evidence lifecycle contains events after terminal verification")

    @staticmethod
    def _assert_result_audit_consistency(db, row, registry):
        events = ResultEvidenceQueryService._events_for_record(
            db, ResultEvidenceQueryService._RESULT_EVENT_TYPES,
            "result_id", row["result_id"], row["task_id"], registry
        )
        ResultEvidenceQueryService._assert_result_lifecycle(events)
        received = [event for event in events if event["event_type"] == "result.received"]
        normalized = [event for event in events if event["event_type"] == "result.normalized"]
        received_event, normalized_event = received[0], normalized[0]
        for event in (received_event, normalized_event):
            if (event["task_id"] != row["task_id"]
                    or event["execution_attempt_id"] != row["execution_attempt_id"]
                    or event["payload"]["source_type"] != row["source_type"]):
                raise ResultEvidenceQueryError("result audit event scope or source disagrees with immutable record")
        if (received_event["payload"]["payload_digest"] != row["payload_digest"]
                or normalized_event["payload"]["result_digest"] != row["payload_digest"]):
            raise ResultEvidenceQueryError("result audit digest disagrees with immutable record")
        if (received_event["outcome"] != "observed"
                or normalized_event["outcome"] != "verified"
                or received_event["sequence_no"] >= normalized_event["sequence_no"]):
            raise ResultEvidenceQueryError("result registration event order or outcome is invalid")
        for event in events:
            if event["task_id"] != row["task_id"] or event["execution_attempt_id"] != row["execution_attempt_id"]:
                raise ResultEvidenceQueryError("result lifecycle event scope disagrees with immutable record")
            if event["event_type"] == "result.verification_passed" and event["outcome"] != "verified":
                raise ResultEvidenceQueryError("result verification event outcome is invalid")
            if event["event_type"] == "result.verification_failed" and event["outcome"] != "rejected":
                raise ResultEvidenceQueryError("result verification event outcome is invalid")
        ResultEvidenceQueryService._assert_projection_cursor(
            row, events,
            {
                "result.received": "unverified",
                "result.normalized": "unverified",
                "result.verification_passed": "verified",
                "result.verification_failed": "rejected",
            },
            "result",
        )

    @staticmethod
    def _assert_evidence_audit_consistency(db, row, registry):
        events = ResultEvidenceQueryService._events_for_record(
            db, ResultEvidenceQueryService._EVIDENCE_EVENT_TYPES,
            "evidence_id", row["evidence_id"], row["task_id"], registry
        )
        ResultEvidenceQueryService._assert_evidence_lifecycle(events)
        registered = [event for event in events if event["event_type"] == "evidence.registered"]
        registration = registered[0]
        payload = registration["payload"]
        if (registration["task_id"] != row["task_id"]
                or registration["execution_attempt_id"] != row["execution_attempt_id"]
                or payload["evidence_type"] != row["evidence_type"]
                or payload["source_type"] != row["source_type"]
                or payload["evidence_digest"] != row["content_digest"]
                or registration["outcome"] != "accepted"):
            raise ResultEvidenceQueryError("evidence registration audit event disagrees with immutable metadata")
        for event in events:
            if (event["task_id"] != row["task_id"]
                    or event["execution_attempt_id"] != row["execution_attempt_id"]):
                raise ResultEvidenceQueryError("evidence lifecycle event scope disagrees with immutable metadata")
            event_payload = event["payload"]
            if event["event_type"] == "evidence.source_untrusted":
                if event_payload["source_type"] != row["source_type"] or event["outcome"] != "unverified":
                    raise ResultEvidenceQueryError("evidence trust event disagrees with immutable source")
            elif event["event_type"] == "evidence.digest_verified":
                matched = (event_payload["expected_digest"] == event_payload["actual_digest"]
                           == row["content_digest"])
                if event["outcome"] != ("verified" if matched else "rejected"):
                    raise ResultEvidenceQueryError("evidence digest event disagrees with immutable content digest")
            elif event["event_type"] == "evidence.conflict_detected":
                if event["outcome"] not in ("rejected", "unverified"):
                    raise ResultEvidenceQueryError("evidence conflict event outcome is invalid")
        ResultEvidenceQueryService._assert_projection_cursor(
            row, events,
            {
                "evidence.registered": "unverified",
                "evidence.digest_verified": {"verified": "verified", "rejected": "rejected"},
                "evidence.source_untrusted": "unverified",
                "evidence.conflict_detected": {"rejected": "rejected", "unverified": "unverified"},
            },
            "evidence",
        )

    def get_result(self, *, result_id: str) -> dict:
        result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT r.result_id, r.task_id, r.execution_attempt_id, r.source_type,
                          r.result_kind, r.payload_json, r.payload_digest, r.execution_verified,
                          r.mock_only, r.recorded_at_utc,
                          p.verification_state, p.last_event_id, p.last_sequence_no,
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
            try:
                canonical_payload = rfc8785.dumps(ImmutableJsonObject(payload).to_dict())
            except Exception as exc:
                raise ResultEvidenceQueryError("stored result payload cannot be canonically encoded") from exc
            if hashlib.sha256(canonical_payload).hexdigest() != row["payload_digest"]:
                raise ResultEvidenceQueryError("stored result payload digest disagrees with immutable record")
            self._assert_result_audit_consistency(db, row, self._registry)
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
        if task_id is not None:
            task_id = self._required_id(task_id, "task_id")
        if execution_attempt_id is not None:
            execution_attempt_id = self._required_id(execution_attempt_id, "execution_attempt_id")
        if result_id is not None:
            result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT e.evidence_id, e.task_id, e.execution_attempt_id, e.result_id,
                          e.evidence_type, e.source_type, e.content_digest, e.recorded_at_utc,
                          ep.verification_state, ep.last_event_id, ep.last_sequence_no,
                          a.task_id AS attempt_task_id,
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
            self._assert_evidence_audit_consistency(db, row, self._registry)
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
)").fetchone()
            json1_available = True
        except Exception:
            json1_available = False

        where = f"event_type IN ({placeholders})"
        params = list(event_types)
        if json1_available:
            # Match the record ID across tasks to retain detection of foreign-scope
            # events. Keep malformed rows from the record's task fail-closed.
            where += (
                " AND (CASE WHEN json_valid(payload_json) "
                "THEN json_extract(payload_json, ?) ELSE NULL END = ? "
                "OR (task_id IS ? AND json_valid(payload_json)=0))"
            )
            params.extend(("$." + id_field, record_id, task_id))
        # Without JSON1, keep the conservative global scan.
        rows = db.execute(
            f"""SELECT event_id,event_type,event_schema_version,task_id,
                       execution_attempt_id,outcome,sequence_no,payload_json
                FROM audit_events
                WHERE {where}
                ORDER BY sequence_no ASC""",
            tuple(params),
        ).fetchall()
        matched = []
        for row in rows:
            try:
                payload = json.loads(row["payload_json"])
            except (TypeError, ValueError) as exc:
                raise ResultEvidenceQueryError("authoritative audit event payload is invalid") from exc
            if type(payload) is not dict:
                raise ResultEvidenceQueryError("authoritative audit event payload is not an object")
            if payload.get(id_field) != record_id:
                if json1_available:
                    continue
                try:
                    registry.validate_payload(
                        row["event_type"], row["event_schema_version"], payload
                    )
                except Exception as exc:
                    raise ResultEvidenceQueryError("authoritative audit event failed schema validation") from exc
                continue
            try:
                registry.validate_payload(
                    row["event_type"], row["event_schema_version"], payload
                )
            except Exception as exc:
                raise ResultEvidenceQueryError("authoritative audit event failed schema validation") from exc
            item = dict(row)
            item["payload"] = payload
            matched.append(item)
        return matched

    @staticmethod
    def _assert_projection_cursor(row, events, state_by_event_type, label):
        if row["verification_state"] is None:
            return
        if not events:
            raise ResultEvidenceQueryError(f"{label} projection exists without authoritative events")
        latest = events[-1]
        expected_state = state_by_event_type.get(latest["event_type"])
        if isinstance(expected_state, dict):
            expected_state = expected_state.get(latest["outcome"])
        if expected_state is None:
            raise ResultEvidenceQueryError(f"{label} latest event has no projection state for its outcome")
        if (row["last_event_id"] != latest["event_id"]
                or row["last_sequence_no"] != latest["sequence_no"]
                or row["verification_state"] != expected_state):
            raise ResultEvidenceQueryError(f"{label} projection disagrees with authoritative audit events")

    @staticmethod
    def _assert_result_lifecycle(events):
        received = [event for event in events if event["event_type"] == "result.received"]
        normalized = [event for event in events if event["event_type"] == "result.normalized"]
        if len(received) != 1 or len(normalized) != 1:
            raise ResultEvidenceQueryError("result registration audit events are missing or duplicated")
        received_event, normalized_event = received[0], normalized[0]
        if received_event["sequence_no"] >= normalized_event["sequence_no"]:
            raise ResultEvidenceQueryError("result registration event order is invalid")
        terminal = [
            event for event in events
            if event["event_type"] in ("result.verification_passed", "result.verification_failed")
        ]
        if len(terminal) > 1:
            raise ResultEvidenceQueryError("result has duplicated terminal verification events")
        if terminal and terminal[0] is not events[-1]:
            raise ResultEvidenceQueryError("result lifecycle contains events after terminal verification")

    @staticmethod
    def _assert_evidence_lifecycle(events):
        registered = [event for event in events if event["event_type"] == "evidence.registered"]
        if len(registered) != 1:
            raise ResultEvidenceQueryError("evidence registration audit event is missing or duplicated")
        if events[0] is not registered[0]:
            raise ResultEvidenceQueryError("evidence lifecycle event precedes registration")
        terminal = [
            event for event in events
            if (event["event_type"] == "evidence.digest_verified"
                and event["outcome"] in ("verified", "rejected"))
            or (event["event_type"] == "evidence.conflict_detected"
                and event["outcome"] == "rejected")
        ]
        if len(terminal) > 1:
            raise ResultEvidenceQueryError("evidence has duplicated terminal verification events")
        if terminal and terminal[0] is not events[-1]:
            raise ResultEvidenceQueryError("evidence lifecycle contains events after terminal verification")

    @staticmethod
    def _assert_result_audit_consistency(db, row, registry):
        events = ResultEvidenceQueryService._events_for_record(
            db, ResultEvidenceQueryService._RESULT_EVENT_TYPES,
            "result_id", row["result_id"], registry
        )
        ResultEvidenceQueryService._assert_result_lifecycle(events)
        received = [event for event in events if event["event_type"] == "result.received"]
        normalized = [event for event in events if event["event_type"] == "result.normalized"]
        received_event, normalized_event = received[0], normalized[0]
        for event in (received_event, normalized_event):
            if (event["task_id"] != row["task_id"]
                    or event["execution_attempt_id"] != row["execution_attempt_id"]
                    or event["payload"]["source_type"] != row["source_type"]):
                raise ResultEvidenceQueryError("result audit event scope or source disagrees with immutable record")
        if (received_event["payload"]["payload_digest"] != row["payload_digest"]
                or normalized_event["payload"]["result_digest"] != row["payload_digest"]):
            raise ResultEvidenceQueryError("result audit digest disagrees with immutable record")
        if (received_event["outcome"] != "observed"
                or normalized_event["outcome"] != "verified"
                or received_event["sequence_no"] >= normalized_event["sequence_no"]):
            raise ResultEvidenceQueryError("result registration event order or outcome is invalid")
        for event in events:
            if event["task_id"] != row["task_id"] or event["execution_attempt_id"] != row["execution_attempt_id"]:
                raise ResultEvidenceQueryError("result lifecycle event scope disagrees with immutable record")
            if event["event_type"] == "result.verification_passed" and event["outcome"] != "verified":
                raise ResultEvidenceQueryError("result verification event outcome is invalid")
            if event["event_type"] == "result.verification_failed" and event["outcome"] != "rejected":
                raise ResultEvidenceQueryError("result verification event outcome is invalid")
        ResultEvidenceQueryService._assert_projection_cursor(
            row, events,
            {
                "result.received": "unverified",
                "result.normalized": "unverified",
                "result.verification_passed": "verified",
                "result.verification_failed": "rejected",
            },
            "result",
        )

    @staticmethod
    def _assert_evidence_audit_consistency(db, row, registry):
        events = ResultEvidenceQueryService._events_for_record(
            db, ResultEvidenceQueryService._EVIDENCE_EVENT_TYPES,
            "evidence_id", row["evidence_id"], registry
        )
        ResultEvidenceQueryService._assert_evidence_lifecycle(events)
        registered = [event for event in events if event["event_type"] == "evidence.registered"]
        registration = registered[0]
        payload = registration["payload"]
        if (registration["task_id"] != row["task_id"]
                or registration["execution_attempt_id"] != row["execution_attempt_id"]
                or payload["evidence_type"] != row["evidence_type"]
                or payload["source_type"] != row["source_type"]
                or payload["evidence_digest"] != row["content_digest"]
                or registration["outcome"] != "accepted"):
            raise ResultEvidenceQueryError("evidence registration audit event disagrees with immutable metadata")
        for event in events:
            if (event["task_id"] != row["task_id"]
                    or event["execution_attempt_id"] != row["execution_attempt_id"]):
                raise ResultEvidenceQueryError("evidence lifecycle event scope disagrees with immutable metadata")
            event_payload = event["payload"]
            if event["event_type"] == "evidence.source_untrusted":
                if event_payload["source_type"] != row["source_type"] or event["outcome"] != "unverified":
                    raise ResultEvidenceQueryError("evidence trust event disagrees with immutable source")
            elif event["event_type"] == "evidence.digest_verified":
                matched = (event_payload["expected_digest"] == event_payload["actual_digest"]
                           == row["content_digest"])
                if event["outcome"] != ("verified" if matched else "rejected"):
                    raise ResultEvidenceQueryError("evidence digest event disagrees with immutable content digest")
            elif event["event_type"] == "evidence.conflict_detected":
                if event["outcome"] not in ("rejected", "unverified"):
                    raise ResultEvidenceQueryError("evidence conflict event outcome is invalid")
        ResultEvidenceQueryService._assert_projection_cursor(
            row, events,
            {
                "evidence.registered": "unverified",
                "evidence.digest_verified": {"verified": "verified", "rejected": "rejected"},
                "evidence.source_untrusted": "unverified",
                "evidence.conflict_detected": {"rejected": "rejected", "unverified": "unverified"},
            },
            "evidence",
        )

    def get_result(self, *, result_id: str) -> dict:
        result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT r.result_id, r.task_id, r.execution_attempt_id, r.source_type,
                          r.result_kind, r.payload_json, r.payload_digest, r.execution_verified,
                          r.mock_only, r.recorded_at_utc,
                          p.verification_state, p.last_event_id, p.last_sequence_no,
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
            try:
                canonical_payload = rfc8785.dumps(ImmutableJsonObject(payload).to_dict())
            except Exception as exc:
                raise ResultEvidenceQueryError("stored result payload cannot be canonically encoded") from exc
            if hashlib.sha256(canonical_payload).hexdigest() != row["payload_digest"]:
                raise ResultEvidenceQueryError("stored result payload digest disagrees with immutable record")
            self._assert_result_audit_consistency(db, row, self._registry)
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
        if task_id is not None:
            task_id = self._required_id(task_id, "task_id")
        if execution_attempt_id is not None:
            execution_attempt_id = self._required_id(execution_attempt_id, "execution_attempt_id")
        if result_id is not None:
            result_id = self._required_id(result_id, "result_id")
        with self._uow_factory() as uow:
            db = uow.connection
            row = db.execute(
                """SELECT e.evidence_id, e.task_id, e.execution_attempt_id, e.result_id,
                          e.evidence_type, e.source_type, e.content_digest, e.recorded_at_utc,
                          ep.verification_state, ep.last_event_id, ep.last_sequence_no,
                          a.task_id AS attempt_task_id,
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
            self._assert_evidence_audit_consistency(db, row, self._registry)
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
