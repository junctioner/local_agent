"""Fail-closed reducers for transaction-scoped audit projections."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any

from ..schema.registry import EventSchemaRegistry
from ..sqlite.unit_of_work import SQLiteUnitOfWork


class ProjectionReducerError(RuntimeError):
    """An audit transaction cannot be projected without violating its contract."""


@dataclass(frozen=True, slots=True)
class ProjectionCursor:
    last_event_id: str
    last_sequence_no: int


class AuditProjectionReducer:
    """Apply a complete, authoritative five-event token-consumption group.

    Base records and the token-consumption write are owned by the caller's
    business transaction. This reducer updates only the three corresponding
    projections and never commits the caller's UnitOfWork.
    """

    CONSUMPTION_EVENT_TYPES = (
        "execution.attempt_created",
        "execution.idempotency_key_assigned",
        "execution.start_requested",
        "authorization.consumed",
        "task.state_changed",
    )

    def __init__(self, uow: SQLiteUnitOfWork, registry: EventSchemaRegistry) -> None:
        if not isinstance(uow, SQLiteUnitOfWork):
            raise TypeError("projection reduction requires a write UnitOfWork")
        self._uow = uow
        self._registry = registry

    def apply_transaction(self, transaction_id: str) -> ProjectionCursor:
        if not isinstance(transaction_id, str) or not transaction_id:
            raise ProjectionReducerError("transaction_id is required")
        db = self._uow.connection
        if not db.in_transaction:
            raise ProjectionReducerError("an active write transaction is required")

        tx = db.execute(
            """SELECT purpose, expected_event_count, first_sequence, last_sequence, recorded_at_utc
               FROM audit_transactions WHERE transaction_id=?""",
            (transaction_id,),
        ).fetchone()
        if tx is None or tx["purpose"] != "token_consumption" or tx["expected_event_count"] != 5:
            raise ProjectionReducerError("transaction is not a complete five-event group")
        rows = db.execute(
            """SELECT * FROM audit_events WHERE transaction_id=?
               ORDER BY sequence_no ASC""",
            (transaction_id,),
        ).fetchall()
        if len(rows) != 5:
            raise ProjectionReducerError("five-event transaction group is incomplete")
        events = [dict(row) for row in rows]
        if tuple(event["event_type"] for event in events) != self.CONSUMPTION_EVENT_TYPES:
            raise ProjectionReducerError("five-event transaction order is invalid")
        if ([event["transaction_ordinal"] for event in events] != [1, 2, 3, 4, 5]
                or events[0]["sequence_no"] != tx["first_sequence"]
                or events[-1]["sequence_no"] != tx["last_sequence"]
                or tx["last_sequence"] - tx["first_sequence"] != 4):
            raise ProjectionReducerError("transaction sequence metadata is inconsistent")
        if any(event["transaction_id"] != transaction_id for event in events):
            raise ProjectionReducerError("transaction identity mismatch")

        for event in events:
            try:
                payload = json.loads(event["payload_json"])
                self._registry.validate_payload(
                    event["event_type"], event["event_schema_version"],
                    payload, for_write=True,
                )
            except Exception as exc:
                raise ProjectionReducerError("event payload failed registered schema validation") from exc
            if not isinstance(payload, dict):
                raise ProjectionReducerError("event payload must be an object")
            event["payload"] = payload

        attempt_created, idempotency_assigned, start_requested, authorization_consumed, task_changed = events
        attempt_id = attempt_created["execution_attempt_id"]
        authorization_id = attempt_created["authorization_request_id"]
        task_id = attempt_created["task_id"]
        revision = attempt_created["request_revision"]
        if not all((attempt_id, authorization_id, task_id)) or type(revision) is not int:
            raise ProjectionReducerError("consumption events lack required object references")
        for event in events:
            if (event["execution_attempt_id"] != attempt_id
                    or event["authorization_request_id"] != authorization_id
                    or event["task_id"] != task_id
                    or event["request_revision"] != revision):
                raise ProjectionReducerError("consumption event object references disagree")
            if event["recorded_at_utc"] != tx["recorded_at_utc"]:
                raise ProjectionReducerError("transaction recorded_at_utc is inconsistent")

        payloads = [event["payload"] for event in events]
        if any(payload.get("transaction_id") != transaction_id for payload in payloads[:4]):
            raise ProjectionReducerError("consumption payload transaction references disagree")
        if payloads[4].get("transaction_id") not in (None, transaction_id):
            raise ProjectionReducerError("task state event transaction reference disagrees")
        if (payloads[3].get("attempt_created_event_id") != attempt_created["event_id"]
                or payloads[3].get("idempotency_key_event_id") != idempotency_assigned["event_id"]
                or payloads[3].get("start_intent_event_id") != start_requested["event_id"]
                or payloads[3].get("task_state_changed_event_id") != task_changed["event_id"]
                or payloads[3].get("transaction_id") != transaction_id):
            raise ProjectionReducerError("authorization.consumed causal references are invalid")
        if (payloads[3].get("idempotency_key_digest")
                != payloads[1].get("idempotency_key_digest")
                or payloads[2].get("idempotency_key_digest")
                != payloads[1].get("idempotency_key_digest")):
            raise ProjectionReducerError("idempotency digest references disagree")
        if (payloads[4].get("from_state") != "AUTHORIZED"
                or payloads[4].get("to_state") != "EXECUTION_PENDING"
                or payloads[4].get("causing_event_id") != start_requested["event_id"]):
            raise ProjectionReducerError("task state transition or causal event is invalid")

        attempt = db.execute(
            """SELECT task_id, request_revision, authorization_request_id, token_id,
                      previous_attempt_id, attempt_no
               FROM execution_attempts WHERE execution_attempt_id=?""",
            (attempt_id,),
        ).fetchone()
        if (attempt is None or attempt["task_id"] != task_id
                or attempt["request_revision"] != revision
                or attempt["authorization_request_id"] != authorization_id
                or attempt["previous_attempt_id"] != payloads[0].get("previous_attempt_id")
                or attempt["attempt_no"] != payloads[0]["attempt_no"]):
            raise ProjectionReducerError("execution attempt base record is missing or inconsistent")
        authorization = db.execute(
            """SELECT task_id, request_revision FROM authorization_requests
               WHERE authorization_request_id=?""", (authorization_id,)
        ).fetchone()
        if (authorization is None or authorization["task_id"] != task_id
                or authorization["request_revision"] != revision):
            raise ProjectionReducerError("authorization base record is missing or inconsistent")
        revision_row = db.execute(
            """SELECT 1 FROM task_revisions WHERE task_id=? AND request_revision=?""",
            (task_id, revision),
        ).fetchone()
        if revision_row is None:
            raise ProjectionReducerError("task revision base record is missing")
        token = db.execute(
            """SELECT token_state FROM capability_tokens
               WHERE token_id=? AND authorization_request_id=?""",
            (attempt["token_id"], authorization_id),
        ).fetchone()
        if token is None or token["token_state"] != "CONSUMED":
            raise ProjectionReducerError("capability token is not authoritatively consumed")
        key = db.execute(
            """SELECT key_digest, scope_digest, task_id
               FROM idempotency_keys WHERE execution_attempt_id=?""",
            (attempt_id,),
        ).fetchone()
        if (key is None or key["key_digest"] != payloads[1]["idempotency_key_digest"]
                or key["scope_digest"] != payloads[1]["scope_digest"]
                or key["task_id"] != task_id):
            raise ProjectionReducerError("idempotency base record is missing or inconsistent")

        # A transaction may be replayed after its original atomic commit. Treat
        # it as applied only when all three projections have advanced through
        # their respective terminal event positions; partial application fails closed.
        current_task = db.execute(
            """SELECT task_state, last_event_id, last_sequence_no
               FROM task_state_projection WHERE task_id=?""", (task_id,)
        ).fetchone()
        current_auth = db.execute(
            """SELECT authorization_state, token_state, last_event_id, last_sequence_no
               FROM authorization_state_projection WHERE authorization_request_id=?""", (authorization_id,)
        ).fetchone()
        current_attempt = db.execute(
            """SELECT attempt_state, last_event_id, last_sequence_no
               FROM attempt_state_projection WHERE execution_attempt_id=?""", (attempt_id,)
        ).fetchone()
        replay_matches = (
            current_task is not None
            and current_task["task_state"] == "EXECUTION_PENDING"
            and current_task["last_event_id"] == task_changed["event_id"]
            and current_task["last_sequence_no"] == task_changed["sequence_no"],
            current_auth is not None
            and current_auth["authorization_state"] == "CONSUMED"
            and current_auth["token_state"] == "CONSUMED"
            and current_auth["last_event_id"] == authorization_consumed["event_id"]
            and current_auth["last_sequence_no"] == authorization_consumed["sequence_no"],
            current_attempt is not None
            and current_attempt["attempt_state"] == "START_REQUESTED"
            and current_attempt["last_event_id"] == start_requested["event_id"]
            and current_attempt["last_sequence_no"] == start_requested["sequence_no"],
        )
        if all(replay_matches):
            return ProjectionCursor(task_changed["event_id"], task_changed["sequence_no"])
        if any(replay_matches):
            raise ProjectionReducerError("projection replay state is only partially applied")
        if any(row is not None for row in (current_task, current_auth, current_attempt)):
            if (current_task is not None and current_task["last_sequence_no"] >= events[0]["sequence_no"]
                    or current_auth is not None and current_auth["last_sequence_no"] >= events[0]["sequence_no"]
                    or current_attempt is not None):
                raise ProjectionReducerError("projection state conflicts with transaction replay")

        task_projection = db.execute(
            """SELECT request_revision, task_state, last_sequence_no
               FROM task_state_projection WHERE task_id=?""",
            (task_id,),
        ).fetchone()
        authorization_projection = db.execute(
            """SELECT authorization_state, token_state, last_sequence_no
               FROM authorization_state_projection WHERE authorization_request_id=?""",
            (authorization_id,),
        ).fetchone()
        if (task_projection is None or task_projection["request_revision"] != revision
                or task_projection["task_state"] != "AUTHORIZED"
                or task_projection["last_sequence_no"] >= events[0]["sequence_no"]):
            raise ProjectionReducerError("task projection is missing or not in AUTHORIZED state")
        if (authorization_projection is None
                or authorization_projection["authorization_state"] != "TOKEN_ISSUED"
                or authorization_projection["token_state"] != "ISSUED"
                or authorization_projection["last_sequence_no"] >= events[0]["sequence_no"]):
            raise ProjectionReducerError("authorization projection is missing or not in TOKEN_ISSUED state")
        if db.execute(
            "SELECT 1 FROM attempt_state_projection WHERE execution_attempt_id=?",
            (attempt_id,),
        ).fetchone() is not None:
            raise ProjectionReducerError("attempt projection already exists for a new attempt")

        recorded_at = tx["recorded_at_utc"]
        db.execute(
            """UPDATE task_state_projection
               SET task_state='EXECUTION_PENDING', last_event_id=?, last_sequence_no=?, updated_at_utc=?
               WHERE task_id=? AND task_state='AUTHORIZED'""",
            (task_changed["event_id"], task_changed["sequence_no"], recorded_at, task_id),
        )
        if db.execute("SELECT changes()").fetchone()[0] != 1:
            raise ProjectionReducerError("task projection changed concurrently")
        db.execute(
            """UPDATE authorization_state_projection
               SET authorization_state='CONSUMED', token_state='CONSUMED',
                   last_event_id=?, last_sequence_no=?, updated_at_utc=?
               WHERE authorization_request_id=?
                 AND authorization_state='TOKEN_ISSUED' AND token_state='ISSUED'""",
            (authorization_consumed["event_id"], authorization_consumed["sequence_no"],
             recorded_at, authorization_id),
        )
        if db.execute("SELECT changes()").fetchone()[0] != 1:
            raise ProjectionReducerError("authorization projection changed concurrently")
        db.execute(
            """INSERT INTO attempt_state_projection
               (execution_attempt_id, attempt_state, last_event_id, last_sequence_no, updated_at_utc)
               VALUES (?, 'START_REQUESTED', ?, ?, ?)""",
            (attempt_id, start_requested["event_id"], start_requested["sequence_no"], recorded_at),
        )
        return ProjectionCursor(task_changed["event_id"], task_changed["sequence_no"])
