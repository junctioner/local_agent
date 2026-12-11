"""Closed event-scoped ReasonCode registry; registration never grants retry permission."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from .errors import ReasonCodeEventMismatchError, UnknownReasonCodeError

class ReasonCode(str, Enum):
    EXECUTOR_NOT_ALLOWED="EXECUTOR_NOT_ALLOWED"
    ACTION_NOT_ALLOWED="ACTION_NOT_ALLOWED"
    UNKNOWN_PARAMETERS="UNKNOWN_PARAMETERS"
    PARAMETER_TYPE_INVALID="PARAMETER_TYPE_INVALID"
    PARAMETER_OUT_OF_RANGE="PARAMETER_OUT_OF_RANGE"
    RESOURCE_SCOPE_MISSING="RESOURCE_SCOPE_MISSING"
    RESOURCE_SCOPE_INVALID="RESOURCE_SCOPE_INVALID"
    PATH_OUTSIDE_AUTHORIZED_ROOT="PATH_OUTSIDE_AUTHORIZED_ROOT"
    RESOURCE_REPARSE_POINT_DENIED="RESOURCE_REPARSE_POINT_DENIED"
    RISK_LEVEL_NOT_ALLOWED="RISK_LEVEL_NOT_ALLOWED"
    GLOBAL_EXECUTION_DISABLED="GLOBAL_EXECUTION_DISABLED"
    POLICY_UNAVAILABLE="POLICY_UNAVAILABLE"
    POLICY_VERSION_UNSUPPORTED="POLICY_VERSION_UNSUPPORTED"
    PROCESS_CREATE_FAILED="PROCESS_CREATE_FAILED"
    HOST_SESSION_RESTARTED="HOST_SESSION_RESTARTED"
    USER_CANCELLED_AFTER_ISSUANCE="USER_CANCELLED_AFTER_ISSUANCE"
    AUTHORIZATION_NOT_ELIGIBLE="AUTHORIZATION_NOT_ELIGIBLE"
    AUTHORIZATION_ALREADY_ACTIVE="AUTHORIZATION_ALREADY_ACTIVE"
    AUTHORIZATION_TASK_STALE="AUTHORIZATION_TASK_STALE"
    AUTHORIZATION_POLICY_STALE="AUTHORIZATION_POLICY_STALE"
    AUTHORIZATION_RESOURCE_STALE="AUTHORIZATION_RESOURCE_STALE"
    AUTHORIZATION_SESSION_LOST="AUTHORIZATION_SESSION_LOST"
    CONFIRMATION_VIEW_INVALID="CONFIRMATION_VIEW_INVALID"
    CONFIRMATION_VIEW_INCOMPLETE="CONFIRMATION_VIEW_INCOMPLETE"
    CONFIRMATION_RENDERER_UNAVAILABLE="CONFIRMATION_RENDERER_UNAVAILABLE"
    CHALLENGE_INVALID="CHALLENGE_INVALID"
    CHALLENGE_EXPIRED="CHALLENGE_EXPIRED"
    CHALLENGE_REPLAYED="CHALLENGE_REPLAYED"
    UI_SESSION_MISMATCH="UI_SESSION_MISMATCH"
    HOST_SESSION_MISMATCH="HOST_SESSION_MISMATCH"
    CONFIRMATION_STAGE_INVALID="CONFIRMATION_STAGE_INVALID"
    CONFIRMATION_INTERACTION_INVALID="CONFIRMATION_INTERACTION_INVALID"
    SECRET_UNAVAILABLE="SECRET_UNAVAILABLE"
    SECRET_CORRUPT="SECRET_CORRUPT"
    SECRET_CONTEXT_MISMATCH="SECRET_CONTEXT_MISMATCH"
    SECRET_VERSION_UNSUPPORTED="SECRET_VERSION_UNSUPPORTED"
    TOKEN_INVALID="TOKEN_INVALID"
    TOKEN_EXPIRED="TOKEN_EXPIRED"
    TOKEN_REVOKED="TOKEN_REVOKED"
    TOKEN_ALREADY_CONSUMED="TOKEN_ALREADY_CONSUMED"
    TOKEN_BINDING_MISMATCH="TOKEN_BINDING_MISMATCH"
    EXECUTION_DISABLED="EXECUTION_DISABLED"
    RESOURCE_IDENTITY_CHANGED="RESOURCE_IDENTITY_CHANGED"
    RESOURCE_UNAVAILABLE="RESOURCE_UNAVAILABLE"

@dataclass(frozen=True, slots=True)
class ReasonCodeSpec:
    code: ReasonCode
    owning_domain: str
    allowed_event_types: frozenset[str]
    safe_message_key: str
    retryable: bool
    sensitivity: str = "internal"
    introduced_schema_version: int = 1
    deprecated: bool = False
    replacement: ReasonCode | None = None

def _spec(code: ReasonCode, domain: str, events: str, *, sensitivity: str = "internal") -> ReasonCodeSpec:
    return ReasonCodeSpec(code, domain, frozenset(events.split()),
                         f"reason.{code.value.lower()}", False, sensitivity)

_specs = [
    _spec(ReasonCode.EXECUTOR_NOT_ALLOWED, "policy", "policy.evaluated policy.denied policy.candidate_eligible execution.precheck_failed"),
    _spec(ReasonCode.ACTION_NOT_ALLOWED, "policy", "policy.evaluated policy.denied policy.candidate_eligible execution.precheck_failed"),
    _spec(ReasonCode.UNKNOWN_PARAMETERS, "policy", "task.validation_failed policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.PARAMETER_TYPE_INVALID, "policy", "task.validation_failed policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.PARAMETER_OUT_OF_RANGE, "policy", "task.validation_failed policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.RESOURCE_SCOPE_MISSING, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.RESOURCE_SCOPE_INVALID, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.PATH_OUTSIDE_AUTHORIZED_ROOT, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.RESOURCE_REPARSE_POINT_DENIED, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.RISK_LEVEL_NOT_ALLOWED, "policy", "policy.evaluated policy.denied authorization.denied"),
    _spec(ReasonCode.GLOBAL_EXECUTION_DISABLED, "policy", "policy.evaluated policy.denied"),
    _spec(ReasonCode.POLICY_UNAVAILABLE, "policy", "policy.evaluated policy.denied"),
    _spec(ReasonCode.POLICY_VERSION_UNSUPPORTED, "policy", "policy.evaluated policy.denied"),
    _spec(ReasonCode.PROCESS_CREATE_FAILED, "execution", "execution.start_failed"),
    _spec(ReasonCode.HOST_SESSION_RESTARTED, "authorization", "authorization.revoked"),
    _spec(ReasonCode.USER_CANCELLED_AFTER_ISSUANCE, "authorization", "authorization.revoked"),
    _spec(ReasonCode.AUTHORIZATION_NOT_ELIGIBLE, "authorization", "authorization.denied"),
    _spec(ReasonCode.AUTHORIZATION_ALREADY_ACTIVE, "authorization", "authorization.denied"),
    _spec(ReasonCode.AUTHORIZATION_TASK_STALE, "authorization", "authorization.denied"),
    _spec(ReasonCode.AUTHORIZATION_POLICY_STALE, "authorization", "authorization.denied"),
    _spec(ReasonCode.AUTHORIZATION_RESOURCE_STALE, "authorization", "authorization.denied"),
    _spec(ReasonCode.AUTHORIZATION_SESSION_LOST, "authorization", "authorization.denied"),
    _spec(ReasonCode.CONFIRMATION_VIEW_INVALID, "authorization", "authorization.denied"),
    _spec(ReasonCode.CONFIRMATION_VIEW_INCOMPLETE, "authorization", "authorization.denied"),
    _spec(ReasonCode.CONFIRMATION_RENDERER_UNAVAILABLE, "authorization", "authorization.denied"),
    _spec(ReasonCode.CHALLENGE_INVALID, "authorization", "authorization.denied authorization.replay_rejected"),
    _spec(ReasonCode.CHALLENGE_EXPIRED, "authorization", "authorization.denied authorization.replay_rejected"),
    _spec(ReasonCode.CHALLENGE_REPLAYED, "authorization", "authorization.replay_rejected"),
    _spec(ReasonCode.UI_SESSION_MISMATCH, "authorization", "authorization.denied authorization.replay_rejected"),
    _spec(ReasonCode.HOST_SESSION_MISMATCH, "authorization", "authorization.denied authorization.replay_rejected"),
    _spec(ReasonCode.CONFIRMATION_STAGE_INVALID, "authorization", "authorization.denied"),
    _spec(ReasonCode.CONFIRMATION_INTERACTION_INVALID, "authorization", "authorization.denied"),
    _spec(ReasonCode.SECRET_UNAVAILABLE, "credential", "authorization.denied", sensitivity="restricted"),
    _spec(ReasonCode.SECRET_CORRUPT, "credential", "authorization.denied", sensitivity="restricted"),
    _spec(ReasonCode.SECRET_CONTEXT_MISMATCH, "credential", "authorization.denied", sensitivity="restricted"),
    _spec(ReasonCode.SECRET_VERSION_UNSUPPORTED, "credential", "authorization.denied", sensitivity="restricted"),
    _spec(ReasonCode.TOKEN_INVALID, "credential", "authorization.denied authorization.replay_rejected", sensitivity="restricted"),
    _spec(ReasonCode.TOKEN_EXPIRED, "credential", "authorization.denied authorization.replay_rejected", sensitivity="restricted"),
    _spec(ReasonCode.TOKEN_REVOKED, "credential", "authorization.denied authorization.replay_rejected", sensitivity="restricted"),
    _spec(ReasonCode.TOKEN_ALREADY_CONSUMED, "credential", "authorization.denied authorization.replay_rejected", sensitivity="restricted"),
    _spec(ReasonCode.TOKEN_BINDING_MISMATCH, "credential", "authorization.denied authorization.replay_rejected", sensitivity="restricted"),
    _spec(ReasonCode.EXECUTION_DISABLED, "authorization", "authorization.denied"),
    _spec(ReasonCode.RESOURCE_IDENTITY_CHANGED, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
    _spec(ReasonCode.RESOURCE_UNAVAILABLE, "resource", "policy.evaluated policy.denied execution.precheck_failed"),
]

REASON_CODE_REGISTRY: dict[ReasonCode, ReasonCodeSpec] = {entry.code: entry for entry in _specs}

def parse_reason_code(value: ReasonCode | str, event_type: str | None = None) -> ReasonCode:
    """Parse a registered code and optionally enforce its event scope."""
    try:
        code = value if isinstance(value, ReasonCode) else ReasonCode(value)
    except (TypeError, ValueError) as exc:
        raise UnknownReasonCodeError(f"unknown ReasonCode: {value!r}") from exc
    if event_type is not None and event_type not in REASON_CODE_REGISTRY[code].allowed_event_types:
        raise ReasonCodeEventMismatchError(f"{code.value} is not allowed for event type {event_type!r}")
    return code

def get_reason_code_spec(value: ReasonCode | str) -> ReasonCodeSpec:
    return REASON_CODE_REGISTRY[parse_reason_code(value)]
