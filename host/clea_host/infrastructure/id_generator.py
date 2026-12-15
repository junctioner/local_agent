"""Cryptographically secure Host-owned identifier generator."""
import secrets

from host.clea_host.domain.identifiers import (
    AuthorizationRequestId, ChallengeId, DatabaseId, EventId, EvidenceId,
    ExecutionAttemptId, HostSessionId, IdempotencyKeyId, InstallationId,
    PolicyEvaluationId, RecoverySessionId, RequestId, ResultId, TokenId, TransactionId,
)


class SecureIdGenerator:
    """Generates 192-bit opaque IDs; never accepts task- or page-provided values."""

    @staticmethod
    def _value() -> str:
        return secrets.token_urlsafe(24)

    def new_request_id(self) -> RequestId:
        return RequestId(self._value())

    def new_authorization_request_id(self) -> AuthorizationRequestId:
        return AuthorizationRequestId(self._value())

    def new_challenge_id(self) -> ChallengeId:
        return ChallengeId(self._value())

    def new_token_id(self) -> TokenId:
        return TokenId(self._value())

    def new_execution_attempt_id(self) -> ExecutionAttemptId:
        return ExecutionAttemptId(self._value())

    def new_result_id(self) -> ResultId:
        return ResultId(self._value())

    def new_evidence_id(self) -> EvidenceId:
        return EvidenceId(self._value())

    def new_event_id(self) -> EventId:
        return EventId(self._value())

    def new_transaction_id(self) -> TransactionId:
        return TransactionId(self._value())

    def new_host_session_id(self) -> HostSessionId:
        return HostSessionId(self._value())

    def new_installation_id(self) -> InstallationId:
        return InstallationId(self._value())

    def new_database_id(self) -> DatabaseId:
        return DatabaseId(self._value())

    def new_recovery_session_id(self) -> RecoverySessionId:
        return RecoverySessionId(self._value())

    def new_idempotency_key_id(self) -> IdempotencyKeyId:
        return IdempotencyKeyId(self._value())

    def new_policy_evaluation_id(self) -> PolicyEvaluationId:
        return PolicyEvaluationId(self._value())
