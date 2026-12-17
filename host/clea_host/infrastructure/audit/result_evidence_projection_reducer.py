"""Fail-closed result and evidence projection reducers."""
from __future__ import annotations

import json
from dataclasses import dataclass

from ..schema.registry import EventSchemaRegistry
from ..sqlite.unit_of_work import SQLiteUnitOfWork
from .projection_reducer import ProjectionCursor, ProjectionReducerError


class AuditResultEvidenceProjectionReducer:
    """Project one result/evidence event inside the caller's active write UoW.

    Audit events remain authoritative. This reducer never commits and never
    upgrades execution_verified; digest verification is not execution proof.
    """

    RESULT_EVENTS = {
        "result.received": (2, "unverified"),
        "result.normalized": (2, "unverified"),
        "result.verification_passed": (2, "verified"),
        "result.verification_failed": (2, "rejected"),
    }
    EVIDENCE_EVENTS = {
        "evidence.registered": (2, "unverified"),
        "evidence.digest_verified": (1, None),
        "evidence.source_untrusted": (1, "unverified"),
        "evidence.conflict_detected": (1, None),
    }

    def __init__(self, uow: SQLiteUnitOfWork, registry: EventSchemaRegistry) -> None:
        if not isinstance(uow, SQLiteUnitOfWork):
            raise TypeError("result/evidence projection requires a write UnitOfWork")
        self._uow = uow
        self._registry = registry

    def apply_event(self, event_id: str) -> ProjectionCursor:
        if not isinstance(event_id, str) or not event_id:
            raise ProjectionReducerError("event_id is required")
        db = self._uow.connection
        if not db.in_transaction:
            raise ProjectionReducerError("an active write transaction is required")
        row = db.execute("SELECT * FROM audit_events WHERE event_id=?", (event_id,)).fetchone()
        if row is None:
            raise ProjectionReducerError("authoritative audit event is missing")
        event = dict(row)
        event_type = event["event_type"]
        try:
            payload = json.loads(event["payload_json"])
        except (TypeError, ValueError) as exc:
            raise ProjectionReducerError("event payload JSON is invalid") from exc
        try:
            # Projection consumes already-persisted authoritative audit events.
            # Historical schemas remain readable for replay, but the registry still
            # rejects them on every new write path.
            self._registry.validate_payload(
                event_type, event["event_schema_version"], payload, for_write=False
            )
        except Exception as exc:
            raise ProjectionReducerError("event payload failed registered schema validation") from exc
        if not isinstance(payload, dict):
            raise ProjectionReducerError("event payload must be an object")

        if event_type in self.RESULT_EVENTS:
            expected_version, target_state = self.RESULT_EVENTS[event_type]
            if event["event_schema_version"] != expected_version:
                raise ProjectionReducerError("result event version is not current")
            return self._apply_result(db, event, payload, target_state)
        if event_type in self.EVIDENCE_EVENTS:
            expected_version, target_state = self.EVIDENCE_EVENTS[event_type]
            actual_version = event["event_schema_version"]
            # Registration v1 remains readable for historical projection replay;
            # all new registrations are emitted as v2 and attested with result_id.
            supported_versions = (1, 2) if event_type == "evidence.registered" else (expected_version,)
            if actual_version not in supported_versions:
                raise ProjectionReducerError("evidence event version is unsupported")
            return self._apply_evidence(db, event, payload, target_state)
        raise ProjectionReducerError("event type is not a result/evidence projection event")

    @staticmethod
    def _cursor(event: dict) -> ProjectionCursor:
        return ProjectionCursor(event["event_id"], event["sequence_no"])

    @staticmethod
    def _replay_or_conflict(current, event: dict, target_state: str) -> bool:
        if current is None:
            return False
        if (current["verification_state"] == target_state
                and current["last_event_id"] == event["event_id"]
                and current["last_sequence_no"] == event["sequence_no"]):
            return True
        if current["last_sequence_no"] >= event["sequence_no"]:
            raise ProjectionReducerError("projection cursor conflicts with event replay")
        raise ProjectionReducerError("projection already exists before an initial event")

    def _apply_result(self, db, event: dict, payload: dict, target_state: str) -> ProjectionCursor:
        result_id = payload["result_id"]
        if not result_id or not event["task_id"]:
            raise ProjectionReducerError("result event lacks result/task references")
        result = db.execute(
            """SELECT task_id, execution_attempt_id, source_type, payload_digest,
                      execution_verified, mock_only
               FROM results WHERE result_id=?""", (result_id,)
        ).fetchone()
        if result is None or result["task_id"] != event["task_id"]:
            raise ProjectionReducerError("result base record is missing or belongs to another task")
        if (result["source_type"] != payload["source_type"]
                or (result["source_type"] == "mock"
                    and (result["execution_attempt_id"] is not None
                         or result["mock_only"] != 1 or result["execution_verified"] != 0))
                or (result["source_type"] == "executor_observation"
                    and result["execution_attempt_id"] is None)):
            raise ProjectionReducerError("result source/attempt constraints are inconsistent")
        if result["execution_attempt_id"] != event["execution_attempt_id"]:
            raise ProjectionReducerError("result event attempt reference disagrees with base record")
        if event["execution_attempt_id"] is not None:
            attempt = db.execute(
                "SELECT task_id FROM execution_attempts WHERE execution_attempt_id=?",
                (event["execution_attempt_id"],),
            ).fetchone()
            if attempt is None or attempt["task_id"] != event["task_id"]:
                raise ProjectionReducerError("result attempt does not belong to the same task")
        if event["outcome"] != {
            "result.received": "observed",
            "result.normalized": "verified",
            "result.verification_passed": "verified",
            "result.verification_failed": "rejected",
        }[event["event_type"]]:
            raise ProjectionReducerError("result event outcome is inconsistent")
        if event["event_type"] == "result.received" and payload["payload_digest"] != result["payload_digest"]:
            raise ProjectionReducerError("received result digest disagrees with immutable result")
        if event["event_type"] == "result.verification_passed":
            evidence_ids = payload["evidence_ids"]
            if not evidence_ids:
                raise ProjectionReducerError(
                    "result verification requires at least one verified evidence record"
                )
            for evidence_id in evidence_ids:
                evidence = db.execute(
                    """SELECT task_id,execution_attempt_id,result_id FROM evidence
                       WHERE evidence_id=?""",
                    (evidence_id,),
                ).fetchone()
                if (evidence is None
                        or evidence["task_id"] != event["task_id"]
                        or evidence["execution_attempt_id"] != result["execution_attempt_id"]
                        or evidence["result_id"] != result_id):
                    raise ProjectionReducerError(
                        "verification evidence must be explicitly bound to this result, task, and attempt"
                    )
                evidence_projection = db.execute(
                    """SELECT verification_state FROM evidence_state_projection
                       WHERE evidence_id=?""",
                    (evidence_id,),
                ).fetchone()
                if evidence_projection is None or evidence_projection["verification_state"] != "verified":
                    raise ProjectionReducerError("result verification requires verified evidence")
        current = db.execute(
            """SELECT p.verification_state,p.last_event_id,p.last_sequence_no,
                      a.event_type AS last_event_type
               FROM result_state_projection p
               LEFT JOIN audit_events a ON a.event_id=p.last_event_id
               WHERE p.result_id=?""",
            (result_id,),
        ).fetchone()
        if current is not None and current["last_event_id"] == event["event_id"] and current["last_sequence_no"] == event["sequence_no"] and current["verification_state"] == target_state:
            return self._cursor(event)
        if (event["event_type"] in (
                "result.verification_passed", "result.verification_failed"
            ) and current is not None
                and current["last_event_type"] != "result.normalized"):
            raise ProjectionReducerError(
                "terminal result verification requires a preceding result.normalized event"
            )
        if current is None:
            if event["event_type"] != "result.received":
                raise ProjectionReducerError("result projection must begin with result.received")
            db.execute(
                """INSERT INTO result_state_projection
                   (result_id,verification_state,last_event_id,last_sequence_no,updated_at_utc)
                   VALUES(?,?,?,?,?)""",
                (result_id, target_state, event["event_id"], event["sequence_no"], event["recorded_at_utc"]),
            )
        else:
            if current["last_sequence_no"] >= event["sequence_no"]:
                raise ProjectionReducerError("result projection cursor conflicts with event replay")
            if current["verification_state"] != "unverified":
                raise ProjectionReducerError("illegal result verification transition")
            db.execute(
                """UPDATE result_state_projection SET verification_state=?,last_event_id=?,
                   last_sequence_no=?,updated_at_utc=? WHERE result_id=?
                   AND verification_state='unverified' AND last_sequence_no=?""",
                (target_state,event["event_id"],event["sequence_no"],event["recorded_at_utc"],
                 result_id,current["last_sequence_no"]),
            )
            if db.execute("SELECT changes()").fetchone()[0] != 1:
                raise ProjectionReducerError("result projection changed concurrently")
        return self._cursor(event)

    def _apply_evidence(self, db, event: dict, payload: dict, target_state: str) -> ProjectionCursor:
        evidence_id = payload["evidence_id"]
        if not evidence_id:
            raise ProjectionReducerError("evidence event lacks evidence_id")
        evidence = db.execute(
            """SELECT task_id,execution_attempt_id,result_id,evidence_type,source_type,content_digest
               FROM evidence WHERE evidence_id=?""", (evidence_id,)
        ).fetchone()
        if evidence is None:
            raise ProjectionReducerError("evidence base record is missing")
        event_task = event["task_id"]
        if evidence["task_id"] != event_task:
            raise ProjectionReducerError("evidence task reference disagrees with base record")
        if event["execution_attempt_id"] != evidence["execution_attempt_id"]:
            raise ProjectionReducerError("evidence related-object references disagree with base record")
        if event["event_type"] == "evidence.registered":
            if (payload["evidence_type"] != evidence["evidence_type"]
                    or payload["source_type"] != evidence["source_type"]
                    or payload["evidence_digest"] != evidence["content_digest"]
                    or (event["event_schema_version"] >= 2
                        and payload.get("result_id") != evidence["result_id"])
                    or event["outcome"] != "accepted"):
                raise ProjectionReducerError("evidence registration disagrees with immutable metadata")
            # v2 explicitly attests the Evidence -> Result association. Validate
            # the referenced Result's existence and task/attempt scope before
            # allowing its registration event to advance the projection.
            if event["event_schema_version"] >= 2 and evidence["result_id"] is not None:
                linked_result = db.execute(
                    """SELECT task_id, execution_attempt_id FROM results
                       WHERE result_id=?""",
                    (evidence["result_id"],),
                ).fetchone()
                if (linked_result is None
                        or linked_result["task_id"] != evidence["task_id"]
                        or linked_result["execution_attempt_id"] != evidence["execution_attempt_id"]):
                    raise ProjectionReducerError(
                        "evidence registration links a missing or cross-scope result"
                    )
        elif event["event_type"] == "evidence.digest_verified":
            matched = payload["expected_digest"] == payload["actual_digest"] == evidence["content_digest"]
            target_state = "verified" if matched else "rejected"
            if event["outcome"] != ("verified" if matched else "rejected"):
                raise ProjectionReducerError("evidence digest outcome is inconsistent")
        elif event["event_type"] == "evidence.source_untrusted":
            if payload["source_type"] != evidence["source_type"] or event["outcome"] != "unverified":
                raise ProjectionReducerError("evidence trust event disagrees with source metadata")
        elif event["event_type"] == "evidence.conflict_detected":
            if event["outcome"] not in ("rejected", "unverified"):
                raise ProjectionReducerError("evidence conflict outcome is invalid")
            target_state = "rejected" if event["outcome"] == "rejected" else "unverified"
            conflicting_ids = payload["conflicting_evidence_ids"]
            if not conflicting_ids or evidence_id in conflicting_ids:
                raise ProjectionReducerError(
                    "evidence conflict must reference at least one distinct conflicting record"
                )
            for other_id in conflicting_ids:
                other = db.execute(
                    """SELECT e.task_id,e.execution_attempt_id,e.result_id,
                              e.evidence_type,e.source_type,e.content_digest,
                              p.evidence_id AS projected_evidence_id
                       FROM evidence e
                       LEFT JOIN evidence_state_projection p ON p.evidence_id=e.evidence_id
                       WHERE e.evidence_id=?""",
                    (other_id,),
                ).fetchone()
                if (other is None or other["projected_evidence_id"] is None
                        or other["task_id"] != evidence["task_id"]
                        or other["execution_attempt_id"] != evidence["execution_attempt_id"]
                        or other["result_id"] != evidence["result_id"]):
                    raise ProjectionReducerError("conflicting evidence reference is missing, unregistered, or cross-scope")
                registration_rows = db.execute(
                    """SELECT event_schema_version,task_id,execution_attempt_id,outcome,
                              payload_json,transaction_id
                       FROM audit_events WHERE event_type='evidence.registered'
                       ORDER BY sequence_no ASC"""
                ).fetchall()
                registrations = []
                for registration_row in registration_rows:
                    try:
                        registration_payload = json.loads(registration_row["payload_json"])
                    except (TypeError, ValueError) as exc:
                        raise ProjectionReducerError(
                            "conflicting evidence registration audit payload is invalid"
                        ) from exc
                    if (type(registration_payload) is dict
                            and registration_payload.get("evidence_id") == other_id):
                        registrations.append((registration_row, registration_payload))
                if len(registrations) != 1:
                    raise ProjectionReducerError(
                        "conflicting evidence reference lacks exactly one authoritative registration event"
                    )
                registration_row, registration_payload = registrations[0]
                transaction = db.execute(
                    """SELECT purpose,expected_event_count,first_sequence,last_sequence
                       FROM audit_transactions WHERE transaction_id=?""",
                    (registration_row["transaction_id"],),
                ).fetchone()
                transaction_rows = db.execute(
                    """SELECT event_id,transaction_ordinal,sequence_no
                       FROM audit_events WHERE transaction_id=?
                       ORDER BY transaction_ordinal ASC""",
                    (registration_row["transaction_id"],),
                ).fetchall()
                if (
                    transaction is None
                    or transaction["purpose"] != "evidence_verification"
                    or not transaction_rows
                    or len(transaction_rows) != transaction["expected_event_count"]
                    or [row["transaction_ordinal"] for row in transaction_rows]
                       != list(range(1, len(transaction_rows) + 1))
                    or transaction_rows[0]["sequence_no"] != transaction["first_sequence"]
                    or transaction_rows[-1]["sequence_no"] != transaction["last_sequence"]
                    or any(
                        transaction_rows[index]["sequence_no"] + 1
                        != transaction_rows[index + 1]["sequence_no"]
                        for index in range(len(transaction_rows) - 1)
                    )
                ):
                    raise ProjectionReducerError(
                        "conflicting evidence registration transaction group is incomplete or inconsistent"
                    )
                try:
                    self._registry.validate_payload(
                        "evidence.registered",
                        registration_row["event_schema_version"],
                        registration_payload,
                    )
                except Exception as exc:
                    raise ProjectionReducerError(
                        "conflicting evidence registration audit event failed schema validation"
                    ) from exc
                if (registration_row["task_id"] != other["task_id"]
                        or registration_row["execution_attempt_id"] != other["execution_attempt_id"]
                        or registration_row["outcome"] != "accepted"
                        or registration_payload.get("evidence_type") != other["evidence_type"]
                        or registration_payload.get("source_type") != other["source_type"]
                        or registration_payload.get("evidence_digest") != other["content_digest"]
                        or ("result_id" in registration_payload
                            and registration_payload["result_id"] != other["result_id"])):
                    raise ProjectionReducerError(
                        "conflicting evidence registration audit event disagrees with immutable metadata"
                    )
        current = db.execute(
            """SELECT p.verification_state,p.last_event_id,p.last_sequence_no,
                      a.event_id AS anchor_event_id,a.event_type AS anchor_event_type,
                      a.payload_json AS anchor_payload_json,a.sequence_no AS anchor_sequence_no,
                      a.task_id AS anchor_task_id,a.execution_attempt_id AS anchor_attempt_id,
                      a.outcome AS anchor_outcome
               FROM evidence_state_projection p
               LEFT JOIN audit_events a ON a.event_id=p.last_event_id
               WHERE p.evidence_id=?""",
            (evidence_id,),
        ).fetchone()
        if current is not None:
            try:
                anchor_payload = json.loads(current["anchor_payload_json"])
            except (TypeError, ValueError) as exc:
                raise ProjectionReducerError(
                    "evidence projection cursor has no valid authoritative lifecycle event"
                ) from exc
            anchor_state_by_event = {
                "evidence.registered": {"accepted": "unverified"},
                "evidence.digest_verified": {"verified": "verified", "rejected": "rejected"},
                "evidence.source_untrusted": {"unverified": "unverified"},
                "evidence.conflict_detected": {"rejected": "rejected", "unverified": "unverified"},
            }
            anchor_state = anchor_state_by_event.get(
                current["anchor_event_type"], {}
            ).get(current["anchor_outcome"])
            if (
                current["anchor_event_id"] != current["last_event_id"]
                or current["anchor_sequence_no"] != current["last_sequence_no"]
                or current["anchor_task_id"] != evidence["task_id"]
                or current["anchor_attempt_id"] != evidence["execution_attempt_id"]
                or type(anchor_payload) is not dict
                or anchor_payload.get("evidence_id") != evidence_id
                or anchor_state != current["verification_state"]
            ):
                raise ProjectionReducerError(
                    "evidence projection cursor disagrees with its authoritative lifecycle event"
                )
        if current is not None and current["last_event_id"] == event["event_id"] and current["last_sequence_no"] == event["sequence_no"] and current["verification_state"] == target_state:
            return self._cursor(event)
        if current is None:
            if event["event_type"] != "evidence.registered":
                raise ProjectionReducerError("evidence projection must begin with evidence.registered")
            db.execute(
                """INSERT INTO evidence_state_projection
                   (evidence_id,verification_state,last_event_id,last_sequence_no,updated_at_utc)
                   VALUES(?,?,?,?,?)""",
                (evidence_id,target_state,event["event_id"],event["sequence_no"],event["recorded_at_utc"]),
            )
        else:
            if current["last_sequence_no"] >= event["sequence_no"]:
                raise ProjectionReducerError("evidence projection cursor conflicts with event replay")
            if current["verification_state"] in ("verified","rejected"):
                raise ProjectionReducerError("terminal evidence verification state cannot be changed")
            db.execute(
                """UPDATE evidence_state_projection SET verification_state=?,last_event_id=?,
                   last_sequence_no=?,updated_at_utc=? WHERE evidence_id=?
                   AND verification_state='unverified' AND last_sequence_no=?""",
                (target_state,event["event_id"],event["sequence_no"],event["recorded_at_utc"],
                 evidence_id,current["last_sequence_no"]),
            )
            if db.execute("SELECT changes()").fetchone()[0] != 1:
                raise ProjectionReducerError("evidence projection changed concurrently")
        return self._cursor(event)
