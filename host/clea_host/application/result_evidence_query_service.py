"""Read-only queries for registered Result and Evidence records."""
from __future__ import annotations

import hashlib
import json

import rfc8785

from ..contracts.catalog import build_default_event_schema_registry
from ..domain.enums import EvidenceSourceType, ResultSourceType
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
    _UNTRUSTED_EVIDENCE_SOURCES = {
        EvidenceSourceType.FIREFOX_EXTENSION.value,
        EvidenceSourceType.USER_INTERACTION.value,
        EvidenceSourceType.IMPORTED.value,
        EvidenceSourceType.MOCK.value,
        EvidenceSourceType.CHATGPT_DOM.value,
    }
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
            db.execute("SELECT json_valid('{}'), json_extract('{}', '$')").fetchone()
            json1_available = True
        except Exception:
            json1_available = False

        where = f"event_type IN ({placeholders})"
        params = list(event_types)
        if json1_available:
            where += (
                " AND (CASE WHEN json_valid(payload_json) "
                "THEN json_extract(payload_json, ?) ELSE NULL END = ? "
                "OR (task_id IS ? AND json_valid(payload_json)=0))"
            )
            params.extend(("$." + id_field, record_id, task_id))
        rows = db.execute(
            f"""SELECT event_id,event_type,event_schema_version,task_id,
                       execution_attempt_id,transaction_id,transaction_ordinal,outcome,reason_code,sequence_no,payload_json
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
                    registry.validate_payload(row["event_type"], row["event_schema_version"], payload)
                except Exception as exc:
                    raise ResultEvidenceQueryError("authoritative audit event failed schema validation") from exc
                continue
            try:
                registry.validate_payload(row["event_type"], row["event_schema_version"], payload)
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
    def _assert_transaction_group(db, events, expected_purpose):
        if not events:
            raise ResultEvidenceQueryError("audit transaction group is empty")
        transaction_ids = {event["transaction_id"] for event in events}
        if len(transaction_ids) != 1 or not next(iter(transaction_ids)):
            raise ResultEvidenceQueryError("audit lifecycle events do not share one transaction")
        transaction_id = next(iter(transaction_ids))
        transaction = db.execute(
            """SELECT purpose,expected_event_count,first_sequence,last_sequence
               FROM audit_transactions WHERE transaction_id=?""",
            (transaction_id,),
        ).fetchone()
        if transaction is None or transaction["purpose"] != expected_purpose:
            raise ResultEvidenceQueryError("audit transaction purpose or metadata is missing")
        rows = db.execute(
            """SELECT event_id,transaction_ordinal,sequence_no
               FROM audit_events WHERE transaction_id=?
               ORDER BY transaction_ordinal ASC""",
            (transaction_id,),
        ).fetchall()
        expected_ids = [event["event_id"] for event in events]
        if (len(rows) != transaction["expected_event_count"]
                or len(rows) != len(events)
                or [row["event_id"] for row in rows] != expected_ids
                or [row["transaction_ordinal"] for row in rows] != list(range(1, len(rows) + 1))
                or not rows
                or rows[0]["sequence_no"] != transaction["first_sequence"]
                or rows[-1]["sequence_no"] != transaction["last_sequence"]
                or any(rows[index]["sequence_no"] + 1 != rows[index + 1]["sequence_no"]
                       for index in range(len(rows) - 1))):
            raise ResultEvidenceQueryError("audit transaction group is incomplete or inconsistent")

    @staticmethod
    def _assert_lifecycle_transaction_groups(db, events, expected_purpose):
        groups = {}
        for event in events:
            transaction_id = event["transaction_id"]
            groups.setdefault(transaction_id, []).append(event)
        if not groups:
            raise ResultEvidenceQueryError("audit lifecycle has no transaction groups")
        for group in groups.values():
            ResultEvidenceQueryService._assert_transaction_group(
                db, group, expected_purpose
            )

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
        ResultEvidenceQueryService._assert_lifecycle_transaction_groups(
            db, events, "result_ingestion"
        )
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
            if event["event_type"] == "result.verification_passed":
                ResultEvidenceQueryService._assert_result_verification_evidence(
                    db, event, row, registry
                )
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
    def _assert_conflict_evidence_scope(db, event, evidence_row, registry=None):
        """Require conflict peers to have both a projection and a matching registration event."""
        registry = registry or build_default_event_schema_registry()
        conflicting_ids = event["payload"].get("conflicting_evidence_ids")
        if not isinstance(conflicting_ids, list) or not conflicting_ids:
            raise ResultEvidenceQueryError(
                "evidence conflict must reference at least one distinct conflicting record"
            )
        normalized_ids = []
        for conflicting_id in conflicting_ids:
            normalized_ids.append(
                ResultEvidenceQueryService._required_id(
                    conflicting_id, "conflicting_evidence_id"
                )
            )
        if evidence_row["evidence_id"] in normalized_ids:
            raise ResultEvidenceQueryError(
                "evidence conflict must reference at least one distinct conflicting record"
            )
        if len(normalized_ids) != len(set(normalized_ids)):
            raise ResultEvidenceQueryError(
                "evidence conflict contains duplicates in conflicting evidence references"
            )
        for conflicting_id in normalized_ids:
            other = db.execute(
                """SELECT e.task_id,e.execution_attempt_id,e.result_id,
                          e.evidence_type,e.source_type,e.content_digest,
                          p.evidence_id AS projected_evidence_id
                   FROM evidence e
                   LEFT JOIN evidence_state_projection p ON p.evidence_id=e.evidence_id
                   WHERE e.evidence_id=?""",
                (conflicting_id,),
            ).fetchone()
            if (other is None or other["projected_evidence_id"] is None
                    or other["task_id"] != evidence_row["task_id"]
                    or other["execution_attempt_id"] != evidence_row["execution_attempt_id"]
                    or other["result_id"] != evidence_row["result_id"]):
                raise ResultEvidenceQueryError(
                    "conflicting evidence reference is missing, unregistered, or outside evidence scope"
                )
            peer_events = ResultEvidenceQueryService._events_for_record(
                db, ResultEvidenceQueryService._EVIDENCE_EVENT_TYPES,
                "evidence_id", conflicting_id, other["task_id"], registry
            )
            ResultEvidenceQueryService._assert_evidence_lifecycle(peer_events)
            ResultEvidenceQueryService._assert_evidence_source_trust(
                peer_events, other["source_type"]
            )
            ResultEvidenceQueryService._assert_lifecycle_transaction_groups(
                db, peer_events, "evidence_verification"
            )
            registrations = [
                peer_event for peer_event in peer_events
                if peer_event["event_type"] == "evidence.registered"
            ]
            if len(registrations) != 1:
                raise ResultEvidenceQueryError(
                    "conflicting evidence reference lacks exactly one authoritative registration event"
                )
            registration_row = registrations[0]
            registration_payload = registration_row["payload"]
            if (registration_row["task_id"] != other["task_id"]
                    or registration_row["execution_attempt_id"] != other["execution_attempt_id"]
                    or registration_row["outcome"] != "accepted"
                    or registration_payload.get("evidence_type") != other["evidence_type"]
                    or registration_payload.get("source_type") != other["source_type"]
                    or registration_payload.get("evidence_digest") != other["content_digest"]
                    or ("result_id" in registration_payload
                        and registration_payload["result_id"] != other["result_id"])):
                raise ResultEvidenceQueryError(
                    "conflicting evidence registration audit event disagrees with immutable metadata"
                )

    @staticmethod
    def _assert_evidence_source_trust(events, source_type):
        try:
            source = EvidenceSourceType(source_type).value
        except (TypeError, ValueError) as exc:
            raise ResultEvidenceQueryError("stored evidence source type is unsupported") from exc
        trust_events = [
            event for event in events
            if event["event_type"] == "evidence.source_untrusted"
        ]
        untrusted = source in ResultEvidenceQueryService._UNTRUSTED_EVIDENCE_SOURCES
        if untrusted:
            if len(trust_events) != 1:
                raise ResultEvidenceQueryError(
                    "untrusted evidence must have exactly one source-untrusted audit event"
                )
            registration, trust_event = events[0], trust_events[0]
            if (len(events) < 2 or events[1] is not trust_event
                    or trust_event["sequence_no"] != registration["sequence_no"] + 1
                    or trust_event["transaction_id"] != registration["transaction_id"]):
                raise ResultEvidenceQueryError(
                    "source-untrusted audit event must immediately follow registration in the same transaction"
                )
            if (trust_event["payload"].get("trust_reason") != "SOURCE_NOT_HOST_ATTESTED"
                    or trust_event["reason_code"] != "SOURCE_NOT_HOST_ATTESTED"
                    or trust_event["outcome"] != "unverified"):
                raise ResultEvidenceQueryError(
                    "source-untrusted audit event has an invalid trust assertion"
                )
            if any(event["event_type"] == "evidence.digest_verified" for event in events):
                raise ResultEvidenceQueryError(
                    "untrusted evidence cannot have a digest-verification audit event"
                )
        elif trust_events:
            raise ResultEvidenceQueryError(
                "trusted evidence cannot carry a source-untrusted audit event"
            )

    @staticmethod
    def _assert_evidence_audit_consistency(db, row, registry):
        events = ResultEvidenceQueryService._events_for_record(
            db, ResultEvidenceQueryService._EVIDENCE_EVENT_TYPES,
            "evidence_id", row["evidence_id"], row["task_id"], registry
        )
        ResultEvidenceQueryService._assert_evidence_lifecycle(events)
        ResultEvidenceQueryService._assert_evidence_source_trust(events, row["source_type"])
        registered = [event for event in events if event["event_type"] == "evidence.registered"]
        registration = registered[0]
        ResultEvidenceQueryService._assert_lifecycle_transaction_groups(
            db, events, "evidence_verification"
        )
        payload = registration["payload"]
        if (registration["task_id"] != row["task_id"]
                or registration["execution_attempt_id"] != row["execution_attempt_id"]
                or payload["evidence_type"] != row["evidence_type"]
                or payload["source_type"] != row["source_type"]
                or payload["evidence_digest"] != row["content_digest"]
                or "result_id" not in payload
                or payload["result_id"] != row["result_id"]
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
                ResultEvidenceQueryService._assert_conflict_evidence_scope(
                    db, event, row, registry
                )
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

    @staticmethod
    def _assert_result_verification_evidence(db, event, result_row, registry):
        evidence_ids = event["payload"].get("evidence_ids")
        if not isinstance(evidence_ids, list) or not evidence_ids:
            raise ResultEvidenceQueryError("verified result must reference at least one evidence record")
        for evidence_id in evidence_ids:
            evidence = db.execute(
                """SELECT e.evidence_id, e.task_id, e.execution_attempt_id, e.result_id,
                          e.evidence_type, e.source_type, e.content_digest, e.recorded_at_utc,
                          p.verification_state, p.last_event_id, p.last_sequence_no
                   FROM evidence e
                   LEFT JOIN evidence_state_projection p ON p.evidence_id=e.evidence_id
                   WHERE e.evidence_id=?""",
                (evidence_id,),
            ).fetchone()
            if (evidence is None
                    or evidence["task_id"] != result_row["task_id"]
                    or evidence["execution_attempt_id"] != result_row["execution_attempt_id"]
                    or evidence["result_id"] != result_row["result_id"]):
                raise ResultEvidenceQueryError(
                    "result verification evidence is missing or not explicitly bound to this result, task, and attempt"
                )
            projection = db.execute(
                "SELECT verification_state FROM evidence_state_projection WHERE evidence_id=?",
                (evidence_id,),
            ).fetchone()
            if projection is None or projection["verification_state"] != "verified":
                raise ResultEvidenceQueryError("result verification evidence is not verified")
            ResultEvidenceQueryService._assert_evidence_audit_consistency(
                db, evidence, registry
            )

    @staticmethod
    def _assert_result_record_invariants(row):
        try:
            source = ResultSourceType(row["source_type"]).value
        except (TypeError, ValueError) as exc:
            raise ResultEvidenceQueryError("stored result source type is unsupported") from exc
        expected_mock_only = int(source == ResultSourceType.MOCK.value)
        if row["mock_only"] != expected_mock_only:
            raise ResultEvidenceQueryError("result mock_only flag disagrees with its source type")
        if source == ResultSourceType.MOCK.value and row["execution_attempt_id"] is not None:
            raise ResultEvidenceQueryError("mock result cannot reference an execution attempt")
        if source == ResultSourceType.EXECUTOR_OBSERVATION.value and row["execution_attempt_id"] is None:
            raise ResultEvidenceQueryError("executor observation requires an execution attempt")
        if row["execution_verified"] != 0:
            raise ResultEvidenceQueryError("stored result carries an unsupported execution-verification assertion")

    @staticmethod
    def _assert_linked_result_integrity(db, result_id, registry):
        row = db.execute(
            """SELECT r.result_id, r.task_id, r.execution_attempt_id, r.source_type,
                      r.payload_json, r.payload_digest, r.execution_verified,
                      r.mock_only, p.verification_state, p.last_event_id,
                      p.last_sequence_no, a.task_id AS attempt_task_id
               FROM results r
               LEFT JOIN result_state_projection p ON p.result_id=r.result_id
               LEFT JOIN execution_attempts a ON a.execution_attempt_id=r.execution_attempt_id
               WHERE r.result_id=?""",
            (result_id,),
        ).fetchone()
        if row is None:
            raise ResultEvidenceQueryError("linked evidence result is missing")
        if row["execution_attempt_id"] is not None and row["attempt_task_id"] != row["task_id"]:
            raise ResultEvidenceQueryError("linked result attempt is missing or outside its task scope")
        ResultEvidenceQueryService._assert_result_record_invariants(row)
        try:
            payload = json.loads(row["payload_json"])
            if type(payload) is not dict:
                raise ValueError("payload must be an object")
            canonical_payload = rfc8785.dumps(ImmutableJsonObject(payload).to_dict())
        except Exception as exc:
            raise ResultEvidenceQueryError("linked result payload is invalid") from exc
        if hashlib.sha256(canonical_payload).hexdigest() != row["payload_digest"]:
            raise ResultEvidenceQueryError("linked result payload digest disagrees with immutable record")
        ResultEvidenceQueryService._assert_result_audit_consistency(db, row, registry)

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
            self._assert_result_record_invariants(row)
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
                self._assert_linked_result_integrity(db, row["result_id"], self._registry)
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
