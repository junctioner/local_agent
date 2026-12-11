"""Typed domain errors for contract and state validation."""

class DomainError(Exception):
    """Base class for deterministic domain validation failures."""

class InvalidStateTransitionError(DomainError, ValueError):
    """Raised when a transition is not present in the closed transition map."""

class UnknownReasonCodeError(DomainError, ValueError):
    """Raised when a reason code is not in the closed registry."""

class ReasonCodeEventMismatchError(DomainError, ValueError):
    """Raised when a registered reason code is used by an unsupported event."""


class CanonicalizationFailure(DomainError, ValueError):
    """Raised when a JSON value is outside the supported canonicalization domain."""

    code = "JCS_INPUT_INVALID"
