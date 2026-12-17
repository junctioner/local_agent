"""Atomic registration of result and evidence records.

This service records observations only. It never authorizes or executes tasks,
and digest verification is deliberately distinct from execution verification.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any

from ..contracts.catalog import build_default_event_schema_registry
from ..domain.enums import (
    ActorType, EventOutcome, EventSource, EvidenceSourceType, EvidenceType,
    ResultSourceType,
)
from ..domain.immutable_json import ImmutableJsonObject
from ..infrastructure.audit.event_store import AuditEventRepository, PendingAuditEvent
from ..infrastructure.audit.result_evidence_projection_reducer import (
    AuditResultEvidenceProjectionReducer,
)


class ResultEvidenceRegistrationError(RuntimeError):
    """A result/evidence registration could not be completed safely."""


@dataclass(frozen=True, slots=True)
class RegistrationResult:
    record_id: str
    digest: str
    status: str = "registered"
    execution_verified: bool = False


class ResultEvidenceRegistrationService:
    """Persist immutable result/evidence metadata and audit projections atomically."""

    _UNTRUSTED_EVIDENCE_SOURCES = {
        EvidenceSourceType.FIREFOX_EXTENSION.value,
        EvidenceSourceType.USER_INTERACTION.value,
        EvidenceSourceType.IMPORTED.value,
        EvidenceSourceType.MOCK.value,
        EvidenceSourceType.CHATGPT_DOM.value,
    }

    def __init__(self, *, uow_factory, id_generator, clock, event_schema_registry=None):
        if not callable(uow_factory):
            raise TypeError("uow_factory must be callable")
        for method in ("new_event_id", "new_transaction_id", "new_result_id", "new_evidence_id"):
            if not callable(getattr(id_generator, method, None)):
                raise TypeError(f"id_generator must implement {method}")
        for method in ("utc_now", "host_session_id"):
            if not callable(getattr(clock, method, None)):
                raise TypeError(f"clock must implement {method}")
        self._uow_factory = uow_factory
        self._ids = id_generator
        self._clock = clock
        self._registry = event_schema_registry or build_default_event_schema_registry()

    @staticmethod
    def _id(value) -> str:
        raw = getattr(value, "value", None)
        if not isinstance(raw, str) or not raw:
            raise ResultEvidenceRegistrationError("Host identifier generator returned an invalid identifier")
        return raw

    @staticmethod
    def _canonical_object(value: dict[str, Any]) -> tuple[str, str]:
        if type(value) is not dict:
            raise ValueError("payload must be a JSON object")
        try:
            canonical = __import__("rfc8785").dumps(ImmutableJsonObject(value).to_dict())
        except Exception as exc:
            raise ValueError("payload is outside the supported canonical JSON domain") from exc
        if not canonical or len(canonical) > 1024 * 1024:
            raise ValueError("payload exceeds the 1 MiB registration limit")
        return canonical.decode("utf-8"), hashlib.sha256(canonical).hexdigest()

    def _event(self, *, event_type, version, event_id, transaction_id, occurred_at,
               host_session_id, outcome, payload, task_id=None, attempt_id=None,
               reason_code=None):
        return PendingAuditEvent(
            event_id=event_id, transaction_id=transaction_id,
            transaction_purpose=("result_ingestion" if event_type.startswith("result.")
                                  else "evidence_verification"),
            event_type=event_type, event_schema_version=version,
            occurred_at_utc=occurred_at, host_session_id=host_session_id,
            actor_type=ActorType.HOST.value, actor_id="native_host",
            source=EventSource.NATIVE_HOST.value, outcome=outcome,
            payload_json=payload, task_id=task_id,
            execution_attempt_id=attempt_id, reason_code=reason_code,
        )

    def register_result(self, *, task_id: str, payload: dict[str, Any],
                        result_kind: str, source_type: str = ResultSourceType.HOST_INTERNAL.value,
                        execution_attempt_id: str | None = None) -> RegistrationResult:
        try:
            source = ResultSourceType(source_type).value
            canonical_json, digest = self._canonical_object(payload)
        except (TypeError, ValueError) as exc:
            raise ResultEvidenceRegistrationError(str(exc)) from exc
        if not isinstance(task_id, str) or not task_id:
            raise ResultEvidenceRegistrationError("task_id is required")
        if not isinstance(result_kind, str) or not 1 <= len(result_kind) <= 64:
            raise ResultEvidenceRegistrationError("result_kind must contain 1-64 characters")
        if source == ResultSourceType.EXECUTOR_OBSERVATION.value and not execution_attempt_id:
            raise ResultEvidenceRegistrationError("executor observations require an execution attempt")
        if source == ResultSourceType.MOCK.value and execution_attempt_id is not None:
            raise ResultEvidenceRegistrationError("mock results cannot reference an execution attempt")

        result_id = self._id(self._ids.new_result_id())
        transaction_id = self._id(self._ids.new_transaction_id())
        event_ids = (self._id(self._ids.new_event_id()), self._id(self._ids.new_event_id()))
        occurred_at = self._clock.utc_now().value
        session_id = self._clock.host_session_id().value
        with self._uow_factory() as uow:
            db = uow.connection
            task = db.execute("SELECT task_id FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if task is None:
                raise ResultEvidenceRegistrationError("task does not exist")
            if execution_attempt_id is not None:
                attempt = db.execute(
                    "SELECT task_id FROM execution_attempts WHERE execution_attempt_id=?",
                    (execution_attempt_id,),
                ).fetchone()
                if attempt is None or attempt["task_id"] != task_id:
                    raise ResultEvidenceRegistrationError("execution attempt is missing or belongs to another task")
            db.execute(
                """INSERT INTO results
                   (result_id,task_id,execution_attempt_id,source_type,result_kind,payload_json,
                    payload_digest,execution_verified,mock_only,recorded_at_utc)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (result_id, task_id, execution_attempt_id, source, result_kind, canonical_json,
                 digest, 0, int(source == ResultSourceType.MOCK.value), occurred_at),
            )
            audit = AuditEventRepository(uow, self._registry,
                                         clock=lambda: self._clock.utc_now().value)
            events = (
                self._event(
                    event_type="result.received", version=2, event_id=event_ids[0],
                    transaction_id=transaction_id, occurred_at=occurred_at,
                    host_session_id=session_id, outcome=EventOutcome.OBSERVED.value,
                    payload={"result_id": result_id, "source_type": source, "payload_digest": digest},
                    task_id=task_id, attempt_id=execution_attempt_id,
                ),
                self._event(
                    event_type="result.normalized", version=2, event_id=event_ids[1],
                    transaction_id=transaction_id, occurred_at=occurred_at,
                    host_session_id=session_id, outcome=EventOutcome.VERIFIED.value,
                    payload={"result_id": result_id, "source_type": source,
                             "schema_version": 1, "result_digest": digest},
                    task_id=task_id, attempt_id=execution_attempt_id,
                ),
            )
            appended = audit.append(events)
            reducer = AuditResultEvidenceProjectionReducer(uow, self._registry)
            for event in appended:
                reducer.apply_event(event["event_id"])
            uow.commit()
        return RegistrationResult(result_id, digest)

    def register_evidence(self, *, content: bytes, evidence_type: str,
                          source_type: str, task_id: str | None = None,
                          execution_attempt_id: str | None = None,
                          result_id: str | None = None,
                          storage_ref: str | None = None) -> RegistrationResult:
        if type(content) is not bytes or not content or len(content) > 1024 * 1024:
            raise ResultEvidenceRegistrationError("evidence content must be 1 byte to 1 MiB")
        try:
            kind = EvidenceType(evidence_type).value
            source = EvidenceSourceType(source_type).value
        except (TypeError, ValueError) as exc:
            raise ResultEvidenceRegistrationError("evidence type or source type is unsupported") from exc
        if task_id is None and (execution_attempt_id is not None or result_id is not None):
            raise ResultEvidenceRegistrationError("related evidence requires task_id")
        if storage_ref is not None and (not isinstance(storage_ref, str) or not 1 <= len(storage_ref) <= 2048):
            raise ResultEvidenceRegistrationError("storage_ref must contain 1-2048 characters")
        digest = hashlib.sha256(content).hexdigest()
        evidence_id = self._id(self._ids.new_evidence_id())
        transaction_id = self._id(self._ids.new_transaction_id())
        event_ids = [self._id(self._ids.new_event_id())]
        untrusted = source in self._UNTRUSTED_EVIDENCE_SOURCES
        if untrusted:
            event_ids.append(self._id(self._ids.new_event_id()))
        occurred_at = self._clock.utc_now().value
        session_id = self._clock.host_session_id().value
        with self._uow_factory() as uow:
            db = uow.connection
            if task_id is not None and db.execute(
                "SELECT 1 FROM tasks WHERE task_id=?", (task_id,)
            ).fetchone() is None:
                raise ResultEvidenceRegistrationError("task does not exist")
            if execution_attempt_id is not None:
                row = db.execute(
                    "SELECT task_id FROM execution_attempts WHERE execution_attempt_id=?",
                    (execution_attempt_id,),
                ).fetchone()
                if row is None or row["task_id"] != task_id:
                    raise ResultEvidenceRegistrationError("execution attempt is missing or outside evidence task scope")
            if result_id is not None:
                row = db.execute("SELECT task_id,execution_attempt_id FROM results WHERE result_id=?",
                                 (result_id,)).fetchone()
                if row is None or row["task_id"] != task_id:
                    raise ResultEvidenceRegistrationError("result is missing or outside evidence task scope")
                if execution_attempt_id != row["execution_attempt_id"]:
                    raise ResultEvidenceRegistrationError("evidence attempt must match its result attempt")
            db.execute(
                """INSERT INTO evidence
                   (evidence_id,task_id,execution_attempt_id,result_id,evidence_type,source_type,
                    content_digest,storage_ref,recorded_at_utc)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (evidence_id, task_id, execution_attempt_id, result_id, kind, source,
                 digest, storage_ref, occurred_at),
            )
            audit = AuditEventRepository(uow, self._registry,
                                         clock=lambda: self._clock.utc_now().value)
            events = [self._event(
                event_type="evidence.registered", version=2, event_id=event_ids[0],
                transaction_id=transaction_id, occurred_at=occurred_at,
                host_session_id=session_id, outcome=EventOutcome.ACCEPTED.value,
                payload={"evidence_id": evidence_id, "evidence_type": kind,
                         "source_type": source, "evidence_digest": digest, "result_id": result_id},
                task_id=task_id, attempt_id=execution_attempt_id,
            )]
            if untrusted:
                events.append(self._event(
                    event_type="evidence.source_untrusted", version=1, event_id=event_ids[1],
                    transaction_id=transaction_id, occurred_at=occurred_at,
                    host_session_id=session_id, outcome=EventOutcome.UNVERIFIED.value,
                    payload={"evidence_id": evidence_id, "source_type": source,
                             "trust_reason": "SOURCE_NOT_HOST_ATTESTED"},
                    task_id=task_id, attempt_id=execution_attempt_id,
                    reason_code="SOURCE_NOT_HOST_ATTESTED",
                ))
            appended = audit.append(tuple(events))
            reducer = AuditResultEvidenceProjectionReducer(uow, self._registry)
            for event in appended:
                reducer.apply_event(event["event_id"])
            uow.commit()
        return RegistrationResult(evidence_id, digest)

    def verify_evidence_digest(self, *, evidence_id: str, content: bytes, expected_digest: str) -> RegistrationResult:
        if type(content) is not bytes or not content or len(content) > 1024 * 1024:
            raise ResultEvidenceRegistrationError("verification content must be 1 byte to 1 MiB")
        if not isinstance(expected_digest, str) or len(expected_digest) != 64:
            raise ResultEvidenceRegistrationError("expected_digest must be a SHA-256 hex digest")
        try:
            int(expected_digest, 16)
        except ValueError as exc:
            raise ResultEvidenceRegistrationError("expected_digest must be lowercase SHA-256 hex") from exc
        if expected_digest.lower() != expected_digest:
            raise ResultEvidenceRegistrationError("expected_digest must be lowercase")
        transaction_id = self._id(self._ids.new_transaction_id())
        event_id = self._id(self._ids.new_event_id())
        occurred_at = self._clock.utc_now().value
        session_id = self._clock.host_session_id().value
        with self._uow_factory() as uow:
            row = uow.connection.execute(
                "SELECT task_id,execution_attempt_id,content_digest,source_type FROM evidence WHERE evidence_id=?",
                (evidence_id,),
            ).fetchone()
            if row is None:
                raise ResultEvidenceRegistrationError("evidence does not exist")
            if row["source_type"] in self._UNTRUSTED_EVIDENCE_SOURCES:
                raise ResultEvidenceRegistrationError("untrusted-source evidence cannot be promoted by digest verification")
            actual = hashlib.sha256(content).hexdigest()
            matched = expected_digest == actual == row["content_digest"]
            outcome = EventOutcome.VERIFIED.value if matched else EventOutcome.REJECTED.value
            event = self._event(
                event_type="evidence.digest_verified", version=1, event_id=event_id,
                transaction_id=transaction_id, occurred_at=occurred_at,
                host_session_id=session_id, outcome=outcome,
                payload={"evidence_id": evidence_id, "algorithm": "sha256",
                         "expected_digest": expected_digest, "actual_digest": actual},
                task_id=row["task_id"], attempt_id=row["execution_attempt_id"],
                reason_code=None if matched else "EVIDENCE_DIGEST_MISMATCH",
            )
            audit = AuditEventRepository(uow, self._registry,
                                         clock=lambda: self._clock.utc_now().value)
            appended = audit.append((event,))
            AuditResultEvidenceProjectionReducer(uow, self._registry).apply_event(appended[0]["event_id"])
            uow.commit()
        return RegistrationResult(evidence_id, actual, "verified" if matched else "rejected")

    def record_evidence_conflict(
        self, *, evidence_id: str, conflicting_evidence_ids: list[str],
        conflict_type: str, outcome: str = EventOutcome.UNVERIFIED.value,
    ) -> RegistrationResult:
        """Atomically record a conflict between evidence records in the same scope."""
        if not isinstance(evidence_id, str) or not 1 <= len(evidence_id) <= 128 or evidence_id != evidence_id.strip():
            raise ResultEvidenceRegistrationError("evidence_id must contain 1-128 non-padding characters")
        if type(conflicting_evidence_ids) is not list or not 1 <= len(conflicting_evidence_ids) <= 256:
            raise ResultEvidenceRegistrationError("conflicting_evidence_ids must contain 1-256 identifiers")
        normalized_ids = []
        for peer_id in conflicting_evidence_ids:
            if not isinstance(peer_id, str) or not 1 <= len(peer_id) <= 128 or peer_id != peer_id.strip():
                raise ResultEvidenceRegistrationError(
                    "conflicting_evidence_ids must contain 1-128 non-padding identifiers"
                )
            normalized_ids.append(peer_id)
        if evidence_id in normalized_ids:
            raise ResultEvidenceRegistrationError(
                "evidence conflict must reference at least one distinct conflicting record"
            )
        if len(normalized_ids) != len(set(normalized_ids)):
            raise ResultEvidenceRegistrationError(
                "evidence conflict contains duplicates in conflicting evidence references"
            )
        allowed_conflict_types = {
            "task_digest_mismatch", "idempotency_scope_mismatch", "evidence_conflict",
            "identity_mismatch", "state_transition_conflict",
        }
        if not isinstance(conflict_type, str) or conflict_type not in allowed_conflict_types:
            raise ResultEvidenceRegistrationError("conflict_type is unsupported")
        if not isinstance(outcome, str) or outcome not in (
            EventOutcome.REJECTED.value, EventOutcome.UNVERIFIED.value
        ):
            raise ResultEvidenceRegistrationError("evidence conflict outcome must be rejected or unverified")

        transaction_id = self._id(self._ids.new_transaction_id())
        event_id = self._id(self._ids.new_event_id())
        occurred_at = self._clock.utc_now().value
        session_id = self._clock.host_session_id().value
        with self._uow_factory() as uow:
            db = uow.connection
            evidence = db.execute(
                """SELECT task_id,execution_attempt_id,content_digest
                   FROM evidence WHERE evidence_id=?""",
                (evidence_id,),
            ).fetchone()
            if evidence is None:
                raise ResultEvidenceRegistrationError("evidence does not exist")
            event = self._event(
                event_type="evidence.conflict_detected", version=1, event_id=event_id,
                transaction_id=transaction_id, occurred_at=occurred_at,
                host_session_id=session_id, outcome=outcome,
                payload={
                    "evidence_id": evidence_id,
                    "conflicting_evidence_ids": normalized_ids,
                    "conflict_type": conflict_type,
                },
                task_id=evidence["task_id"], attempt_id=evidence["execution_attempt_id"],
                reason_code="EVIDENCE_CONFLICT",
            )
            audit = AuditEventRepository(
                uow, self._registry, clock=lambda: self._clock.utc_now().value
            )
            appended = audit.append((event,))
            AuditResultEvidenceProjectionReducer(uow, self._registry).apply_event(
                appended[0]["event_id"]
            )
            uow.commit()
        return RegistrationResult(
            evidence_id, evidence["content_digest"], "conflict_recorded"
        )

