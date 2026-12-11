"""Pure, fail-closed state transition validators."""
from __future__ import annotations

from enum import Enum

from .enums import AttemptState, AuthorizationState, RiskLevel, TaskState, TokenState
from .errors import InvalidStateTransitionError


def _parse(enum_type, value, field: str):
    if isinstance(value, Enum) and not isinstance(value, enum_type):
        raise InvalidStateTransitionError(f"{field} uses the wrong enum type: {type(value).__name__}")
    try:
        return value if isinstance(value, enum_type) else enum_type(value)
    except (TypeError, ValueError) as exc:
        raise InvalidStateTransitionError(f"unknown {field}: {value!r}") from exc


_TASK_TRANSITIONS = {
    (TaskState.RECEIVED, TaskState.DENIED): {"task.validation_failed", "policy.denied"},
    (TaskState.RECEIVED, TaskState.ELIGIBLE): {"policy.candidate_eligible"},
    (TaskState.ELIGIBLE, TaskState.AWAITING_AUTHORIZATION): {"authorization.requested"},
    (TaskState.AWAITING_AUTHORIZATION, TaskState.DENIED): {"authorization.denied"},
    (TaskState.AWAITING_AUTHORIZATION, TaskState.CANCELLED): {"authorization.cancelled"},
    (TaskState.AWAITING_AUTHORIZATION, TaskState.AUTHORIZATION_EXPIRED): {"authorization.expired"},
    (TaskState.AWAITING_AUTHORIZATION, TaskState.AUTHORIZED): {"authorization.issued"},
    (TaskState.AUTHORIZED, TaskState.CREDENTIAL_EXPIRED): {"authorization.expired"},
    (TaskState.AUTHORIZED, TaskState.AUTHORIZATION_REVOKED): {"authorization.revoked"},
    (TaskState.AUTHORIZED, TaskState.EXECUTION_PENDING): {"execution.start_requested"},
    (TaskState.EXECUTION_PENDING, TaskState.FAILED): {"execution.start_failed"},
    (TaskState.EXECUTION_PENDING, TaskState.RUNNING): {"execution.started"},
    (TaskState.RUNNING, TaskState.SUCCEEDED): {"execution.finished"},
    (TaskState.RUNNING, TaskState.FAILED): {"execution.finished"},
    (TaskState.RUNNING, TaskState.CANCELLED): {"execution.stop_confirmed"},
    (TaskState.RUNNING, TaskState.TIMED_OUT): {"execution.timed_out"},
    (TaskState.RUNNING, TaskState.INTERRUPTED): {"execution.interrupted"},
    (TaskState.RUNNING, TaskState.UNKNOWN): {"execution.state_unknown"},
    (TaskState.UNKNOWN, TaskState.RECOVERY_REQUIRED): {"task.recovery_blocked", "execution.recovery_blocked"},
    (TaskState.UNKNOWN, TaskState.SUCCEEDED): {"task.recovered"},
    (TaskState.UNKNOWN, TaskState.FAILED): {"task.recovered"},
    (TaskState.UNKNOWN, TaskState.CANCELLED): {"task.recovered"},
    (TaskState.UNKNOWN, TaskState.TIMED_OUT): {"task.recovered"},
    (TaskState.UNKNOWN, TaskState.INTERRUPTED): {"task.recovered"},
    (TaskState.RECOVERY_REQUIRED, TaskState.SUCCEEDED): {"task.recovered"},
    (TaskState.RECOVERY_REQUIRED, TaskState.FAILED): {"task.recovered"},
    (TaskState.RECOVERY_REQUIRED, TaskState.CANCELLED): {"task.recovered"},
    (TaskState.RECOVERY_REQUIRED, TaskState.TIMED_OUT): {"task.recovered"},
    (TaskState.RECOVERY_REQUIRED, TaskState.INTERRUPTED): {"task.recovered"},
}

_AUTHORIZATION_TRANSITIONS = {
    (AuthorizationState.ELIGIBLE, AuthorizationState.AWAITING_CONFIRMATION): {"authorization.requested"},
    (AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.CONFIRMED): {"authorization.confirmed"},
    (AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.RISK_ACKNOWLEDGED): {"authorization.risk_acknowledged"},
    (AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.CANCELLED): {"authorization.cancelled"},
    (AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.EXPIRED): {"authorization.expired"},
    (AuthorizationState.RISK_ACKNOWLEDGED, AuthorizationState.AWAITING_FINAL_CONFIRMATION): {"authorization.prompted"},
    (AuthorizationState.RISK_ACKNOWLEDGED, AuthorizationState.CANCELLED): {"authorization.cancelled"},
    (AuthorizationState.RISK_ACKNOWLEDGED, AuthorizationState.EXPIRED): {"authorization.expired"},
    (AuthorizationState.AWAITING_FINAL_CONFIRMATION, AuthorizationState.CONFIRMED): {"authorization.confirmed"},
    (AuthorizationState.AWAITING_FINAL_CONFIRMATION, AuthorizationState.CANCELLED): {"authorization.cancelled"},
    (AuthorizationState.AWAITING_FINAL_CONFIRMATION, AuthorizationState.EXPIRED): {"authorization.expired"},
    (AuthorizationState.CONFIRMED, AuthorizationState.TOKEN_ISSUED): {"authorization.issued"},
    (AuthorizationState.CONFIRMED, AuthorizationState.DENIED): {"authorization.denied"},
    (AuthorizationState.TOKEN_ISSUED, AuthorizationState.CONSUMED): {"authorization.consumed"},
    (AuthorizationState.TOKEN_ISSUED, AuthorizationState.EXPIRED): {"authorization.expired"},
    (AuthorizationState.TOKEN_ISSUED, AuthorizationState.REVOKED): {"authorization.revoked"},
}

_TOKEN_TRANSITIONS = {
    (TokenState.ISSUED, TokenState.CONSUMED): {"authorization.consumed"},
    (TokenState.ISSUED, TokenState.EXPIRED): {"authorization.expired"},
    (TokenState.ISSUED, TokenState.REVOKED): {"authorization.revoked"},
}

_ATTEMPT_TRANSITIONS = {
    (AttemptState.CREATED, AttemptState.PRECHECKED): {"execution.precheck_passed"},
    (AttemptState.CREATED, AttemptState.FAILED): {"execution.precheck_failed"},
    (AttemptState.PRECHECKED, AttemptState.START_REQUESTED): {"execution.start_requested"},
    (AttemptState.PRECHECKED, AttemptState.FAILED): {"execution.precheck_failed"},
    (AttemptState.START_REQUESTED, AttemptState.STARTED): {"execution.started"},
    (AttemptState.START_REQUESTED, AttemptState.FAILED): {"execution.start_failed"},
    (AttemptState.STARTED, AttemptState.RESULT_RECEIVED): {"execution.finished", "result.received"},
    (AttemptState.STARTED, AttemptState.CANCEL_REQUESTED): {"execution.cancel_requested"},
    (AttemptState.STARTED, AttemptState.TIMED_OUT): {"execution.timed_out"},
    (AttemptState.STARTED, AttemptState.INTERRUPTED): {"execution.interrupted"},
    (AttemptState.STARTED, AttemptState.UNKNOWN): {"execution.state_unknown"},
    (AttemptState.RESULT_RECEIVED, AttemptState.VERIFYING): {"result.normalized"},
    (AttemptState.VERIFYING, AttemptState.SUCCEEDED): {"result.verification_passed"},
    (AttemptState.VERIFYING, AttemptState.FAILED): {"result.verification_failed"},
    (AttemptState.VERIFYING, AttemptState.UNKNOWN): {"execution.state_unknown"},
    (AttemptState.CANCEL_REQUESTED, AttemptState.CANCELLED): {"execution.stop_confirmed"},
    (AttemptState.CANCEL_REQUESTED, AttemptState.INTERRUPTED): {"execution.interrupted"},
    (AttemptState.CANCEL_REQUESTED, AttemptState.UNKNOWN): {"execution.state_unknown"},
}


def _validate_transition(table, from_state, to_state, event_type, enum_type, label):
    source = _parse(enum_type, from_state, f"{label} source state")
    target = _parse(enum_type, to_state, f"{label} target state")
    if not isinstance(event_type, str) or not event_type:
        raise InvalidStateTransitionError("causing_event_type must be a non-empty string")
    allowed_events = table.get((source, target))
    if allowed_events is None or event_type not in allowed_events:
        raise InvalidStateTransitionError(
            f"invalid {label} transition {source.value} -> {target.value} caused by {event_type!r}"
        )


def validate_task_transition(from_state: TaskState | str, to_state: TaskState | str,
                             causing_event_type: str) -> None:
    """Validate a task projection transition against its authoritative event."""
    _validate_transition(_TASK_TRANSITIONS, from_state, to_state, causing_event_type,
                         TaskState, "task")


def validate_authorization_transition(
    from_state: AuthorizationState | str, to_state: AuthorizationState | str,
    causing_event_type: str, risk_level: RiskLevel | str | None = None,
) -> None:
    """Validate authorization flow, including risk-specific confirmation branches."""
    source = _parse(AuthorizationState, from_state, "authorization source state")
    target = _parse(AuthorizationState, to_state, "authorization target state")
    _validate_transition(_AUTHORIZATION_TRANSITIONS, source, target, causing_event_type,
                         AuthorizationState, "authorization")
    confirmation_states = {
        AuthorizationState.ELIGIBLE,
        AuthorizationState.AWAITING_CONFIRMATION,
        AuthorizationState.RISK_ACKNOWLEDGED,
        AuthorizationState.AWAITING_FINAL_CONFIRMATION,
        AuthorizationState.CONFIRMED,
    }
    if source in confirmation_states:
        if risk_level is None:
            raise InvalidStateTransitionError("risk_level is required for authorization flow transitions")
        level = _parse(RiskLevel, risk_level, "risk level")
        if level not in {RiskLevel.R1, RiskLevel.R2, RiskLevel.R3, RiskLevel.R4}:
            raise InvalidStateTransitionError("R0 and R5 cannot enter an authorization flow")
        if source is AuthorizationState.AWAITING_CONFIRMATION:
            if target is AuthorizationState.CONFIRMED and level not in {RiskLevel.R1, RiskLevel.R2}:
                raise InvalidStateTransitionError("direct confirmation is permitted only for R1/R2")
            if target is AuthorizationState.RISK_ACKNOWLEDGED and level not in {RiskLevel.R3, RiskLevel.R4}:
                raise InvalidStateTransitionError("risk acknowledgement is permitted only for R3/R4")
        if source in {AuthorizationState.RISK_ACKNOWLEDGED,
                      AuthorizationState.AWAITING_FINAL_CONFIRMATION} and level not in {
                          RiskLevel.R3, RiskLevel.R4
                      }:
            raise InvalidStateTransitionError("two-stage confirmation is restricted to R3/R4")


def validate_token_transition(from_state: TokenState | str, to_state: TokenState | str,
                              causing_event_type: str) -> None:
    """Validate one-way token lifecycle; terminal token states cannot be reopened."""
    _validate_transition(_TOKEN_TRANSITIONS, from_state, to_state, causing_event_type,
                         TokenState, "token")


def validate_attempt_transition(from_state: AttemptState | str, to_state: AttemptState | str,
                                causing_event_type: str) -> None:
    """Validate one attempt lifecycle; start failure requires the exact event."""
    source = _parse(AttemptState, from_state, "attempt source state")
    target = _parse(AttemptState, to_state, "attempt target state")
    _validate_transition(_ATTEMPT_TRANSITIONS, source, target, causing_event_type,
                         AttemptState, "attempt")
    if source is AttemptState.START_REQUESTED and target is AttemptState.FAILED and causing_event_type != "execution.start_failed":
        raise InvalidStateTransitionError("START_REQUESTED -> FAILED requires execution.start_failed")
