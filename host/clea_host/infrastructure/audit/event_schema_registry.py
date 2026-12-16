"""Fail-closed adapter for the frozen audit event schema registry.

The adapter owns version admission only. Concrete payload validation is delegated
to the packaged JSON-Schema registry implementation; no permissive fallback exists.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol


CURRENT_WRITE_VERSIONS = {
    "task.received": 1,
    "task.schema_validated": 1,
    "task.validation_failed": 1,
    "policy.evaluated": 2,
    "policy.denied": 2,
    "policy.candidate_eligible": 2,
    "task.revision_created": 1,
    "task.duplicate_received": 1,
    "task.state_changed": 1,
    "authorization.requested": 1,
    "authorization.prompted": 1,
    "authorization.risk_acknowledged": 1,
    "authorization.confirmed": 1,
    "authorization.cancelled": 1,
    "authorization.expired": 1,
    "authorization.issued": 1,
    "authorization.consumed": 1,
    "authorization.revoked": 1,
    "authorization.denied": 1,
    "authorization.replay_rejected": 1,
    "execution.precheck_started": 1,
    "execution.precheck_passed": 1,
    "execution.precheck_failed": 1,
    "execution.attempt_created": 1,
    "execution.start_requested": 1,
    "execution.start_failed": 1,
    "execution.started": 1,
    "execution.progress_observed": 1,
    "execution.cancel_requested": 1,
    "execution.interrupted": 1,
    "execution.timed_out": 1,
    "execution.finished": 1,
    "execution.state_unknown": 1,
    "execution.deadline_assigned": 1,
    "execution.timeout_detected": 1,
    "execution.cancel_signal_sent": 1,
    "execution.stop_confirmed": 1,
    "execution.stop_confirmation_failed": 1,
    "execution.idempotency_key_assigned": 1,
    "execution.duplicate_dispatch_blocked": 1,
    "execution.idempotency_conflict_detected": 1,
    "execution.recovery_started": 1,
    "execution.recovery_observation_recorded": 1,
    "execution.recovery_completed": 1,
    "execution.recovery_blocked": 1,
    "execution.retry_requested": 1,
    "execution.retry_approved": 1,
    "execution.compensation_planned": 1,
    "execution.compensation_started": 1,
    "execution.compensation_finished": 1,
    "execution.compensation_failed": 1,
    "execution.rollback_verified": 1,
    "execution.rollback_rejected": 1,
    "result.received": 2,
    "result.normalized": 2,
    "result.verification_passed": 2,
    "result.verification_failed": 2,
    "evidence.registered": 1,
    "evidence.digest_verified": 1,
    "evidence.source_untrusted": 1,
    "evidence.conflict_detected": 1,
    "host.session_started": 1,
    "host.session_ended": 1,
    "audit.integrity_check_started": 1,
    "audit.integrity_check_passed": 1,
    "audit.integrity_check_failed": 1,
    "audit.sequence_gap_detected": 1,
    "audit.correction_recorded": 1,
    "audit.export_created": 1,
    "audit.anchor_created": 1,
}

HISTORICAL_READ_ONLY_VERSIONS = {
    "policy.evaluated": frozenset({1}),
    "policy.denied": frozenset({1}),
    "policy.candidate_eligible": frozenset({1}),
    "result.received": frozenset({1}),
    "result.normalized": frozenset({1}),
    "result.verification_passed": frozenset({1}),
    "result.verification_failed": frozenset({1}),
}


class EventPayloadValidator(Protocol):
    def validate(
        self,
        event_type: str,
        schema_version: int,
        envelope: Mapping[str, Any],
        payload: Mapping[str, Any],
    ) -> Any: ...


@dataclass(frozen=True, slots=True)
class EventSchemaSelection:
    event_type: str
    schema_version: int
    write_allowed: bool


class EventSchemaRegistryAdapter:
    """Selects only frozen versions and delegates payload checks to a real validator."""

    def __init__(self, validator: EventPayloadValidator):
        if validator is None or not callable(getattr(validator, "validate", None)):
            raise TypeError("a packaged event payload validator is required")
        self._validator = validator

    @property
    def event_type_count(self) -> int:
        return len(CURRENT_WRITE_VERSIONS)

    @property
    def current_write_entry_count(self) -> int:
        return len(CURRENT_WRITE_VERSIONS)

    @property
    def historical_read_only_entry_count(self) -> int:
        return sum(len(versions) for versions in HISTORICAL_READ_ONLY_VERSIONS.values())

    @property
    def total_entry_count(self) -> int:
        return self.current_write_entry_count + self.historical_read_only_entry_count

    def select(
        self, event_type: str, schema_version: int, *, for_write: bool
    ) -> EventSchemaSelection:
        if type(event_type) is not str or event_type not in CURRENT_WRITE_VERSIONS:
            raise ValueError("unknown event type")
        if type(schema_version) is not int or schema_version <= 0:
            raise ValueError("schema version must be a positive integer")
        current = CURRENT_WRITE_VERSIONS[event_type]
        if schema_version == current:
            return EventSchemaSelection(event_type, schema_version, True)
        historical = HISTORICAL_READ_ONLY_VERSIONS.get(event_type, frozenset())
        if schema_version in historical:
            if for_write:
                raise ValueError("historical event schema version is read-only")
            return EventSchemaSelection(event_type, schema_version, False)
        raise ValueError("unsupported event schema version")

    def validate(
        self,
        event_type: str,
        schema_version: int,
        envelope: Mapping[str, Any],
        payload: Mapping[str, Any],
        *,
        for_write: bool,
    ) -> Any:
        self.select(event_type, schema_version, for_write=for_write)
        if not isinstance(envelope, Mapping) or not isinstance(payload, Mapping):
            raise TypeError("event envelope and payload must be mappings")
        if type(payload) is not dict:
            payload = dict(payload)
        return self._validator.validate(event_type, schema_version, envelope, payload)
