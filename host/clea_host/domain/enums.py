"""Closed domain enum catalog derived from approved CLEA design contracts."""
from enum import Enum

class StringEnum(str, Enum):
    """String-valued enum; Enum(value) rejects unknown values."""

class TaskState(StringEnum):
    RECEIVED="RECEIVED"; DENIED="DENIED"; ELIGIBLE="ELIGIBLE"
    AWAITING_AUTHORIZATION="AWAITING_AUTHORIZATION"; AUTHORIZED="AUTHORIZED"
    CREDENTIAL_EXPIRED="CREDENTIAL_EXPIRED"; EXECUTION_PENDING="EXECUTION_PENDING"
    RUNNING="RUNNING"; SUCCEEDED="SUCCEEDED"; FAILED="FAILED"; CANCELLED="CANCELLED"
    TIMED_OUT="TIMED_OUT"; INTERRUPTED="INTERRUPTED"; AUTHORIZATION_EXPIRED="AUTHORIZATION_EXPIRED"
    AUTHORIZATION_REVOKED="AUTHORIZATION_REVOKED"; UNKNOWN="UNKNOWN"; RECOVERY_REQUIRED="RECOVERY_REQUIRED"

class AuthorizationState(StringEnum):
    ELIGIBLE="ELIGIBLE"; AWAITING_CONFIRMATION="AWAITING_CONFIRMATION"
    RISK_ACKNOWLEDGED="RISK_ACKNOWLEDGED"; AWAITING_FINAL_CONFIRMATION="AWAITING_FINAL_CONFIRMATION"
    CONFIRMED="CONFIRMED"; TOKEN_ISSUED="TOKEN_ISSUED"; CONSUMED="CONSUMED"
    DENIED="DENIED"; CANCELLED="CANCELLED"; EXPIRED="EXPIRED"; REVOKED="REVOKED"

class TokenState(StringEnum):
    ISSUED="ISSUED"; CONSUMED="CONSUMED"; EXPIRED="EXPIRED"; REVOKED="REVOKED"

class AttemptState(StringEnum):
    CREATED="CREATED"; PRECHECKED="PRECHECKED"; START_REQUESTED="START_REQUESTED"
    STARTED="STARTED"; RESULT_RECEIVED="RESULT_RECEIVED"; VERIFYING="VERIFYING"
    SUCCEEDED="SUCCEEDED"; FAILED="FAILED"; CANCEL_REQUESTED="CANCEL_REQUESTED"
    CANCELLED="CANCELLED"; TIMED_OUT="TIMED_OUT"; INTERRUPTED="INTERRUPTED"; UNKNOWN="UNKNOWN"

class RecoveryClassification(StringEnum):
    CONFIRMED_NO_ATTEMPT="CONFIRMED_NO_ATTEMPT"
    START_FAILURE_CONFIRMED="START_FAILURE_CONFIRMED"
    PROCESS_RUNNING_CONFIRMED="PROCESS_RUNNING_CONFIRMED"
    PROCESS_STOPPED_CONFIRMED="PROCESS_STOPPED_CONFIRMED"
    COMPLETION_CONFIRMED="COMPLETION_CONFIRMED"
    FAILURE_CONFIRMED="FAILURE_CONFIRMED"
    PARTIAL_EFFECTS_CONFIRMED="PARTIAL_EFFECTS_CONFIRMED"
    RESULT_UNVERIFIED="RESULT_UNVERIFIED"
    EVIDENCE_CONFLICT="EVIDENCE_CONFLICT"
    AUDIT_OR_DATABASE_BLOCKED="AUDIT_OR_DATABASE_BLOCKED"
    INSUFFICIENT_EVIDENCE="INSUFFICIENT_EVIDENCE"

class HostRecoveryState(StringEnum):
    CLEAN_SHUTDOWN="CLEAN_SHUTDOWN"; UNCLEAN_SHUTDOWN="UNCLEAN_SHUTDOWN"
    RECOVERY_SCANNING="RECOVERY_SCANNING"; RECOVERY_BLOCKED="RECOVERY_BLOCKED"
    RECOVERY_COMPLETE="RECOVERY_COMPLETE"

class RiskLevel(StringEnum):
    R0="R0"; R1="R1"; R2="R2"; R3="R3"; R4="R4"; R5="R5"

class ConfirmationLevel(StringEnum):
    NONE="none"; SINGLE="single"; DOUBLE="double"

class PolicyDecision(StringEnum):
    DENY="deny"; ALLOW_CANDIDATE="allow_candidate"

class EventOutcome(StringEnum):
    ACCEPTED="accepted"; REJECTED="rejected"; OBSERVED="observed"
    VERIFIED="verified"; UNVERIFIED="unverified"

class TaskRequestSourceType(StringEnum):
    EXTENSION_REQUEST="extension_request"
    HOST_IMPORT="host_import"
    LEGACY_MIGRATION="legacy_migration"

class ExecutionProgressSourceType(StringEnum):
    EXECUTOR_OBSERVATION="executor_observation"

class ResultSourceType(StringEnum):
    HOST_INTERNAL="host_internal"; MOCK="mock"; EXECUTOR_OBSERVATION="executor_observation"
    IMPORTED="imported"; UNKNOWN="unknown"

class EvidenceSourceType(StringEnum):
    NATIVE_HOST="native_host"; FIREFOX_EXTENSION="firefox_extension"
    USER_INTERACTION="user_interaction"; EXECUTOR_OBSERVATION="executor_observation"
    IMPORTED="imported"; MOCK="mock"; CHATGPT_DOM="chatgpt_dom"

class ActorType(StringEnum):
    HOST="host"; EXTENSION="extension"; USER_INTERACTION="user_interaction"
    EXECUTOR="executor"; IMPORTED="imported"; SYSTEM="system"

class EventSource(StringEnum):
    NATIVE_HOST="native_host"; FIREFOX_EXTENSION="firefox_extension"
    EXECUTOR_ADAPTER="executor_adapter"; MOCK_ADAPTER="mock_adapter"
    IMPORTER="importer"; MIGRATION="migration"; SYSTEM="system"

class SideEffectStatus(StringEnum):
    NOT_STARTED="not_started"; NONE_OBSERVED="none_observed"; POSSIBLE="possible"
    PARTIAL="partial"; COMPLETE="complete"; UNKNOWN="unknown"

class EvidenceType(StringEnum):
    REQUEST="request"; POLICY="policy"; AUTHORIZATION="authorization"; LAUNCH="launch"
    RUNTIME="runtime"; RESULT="result"; MOCK="mock"; IMPORT="import"

class ExecutionBlocker(StringEnum):
    GLOBAL_EXECUTION_DISABLED="GLOBAL_EXECUTION_DISABLED"
    EXECUTOR_DISABLED="EXECUTOR_DISABLED"
    EXECUTION_PHASE_NOT_APPROVED="EXECUTION_PHASE_NOT_APPROVED"

class PromptStage(StringEnum):
    RISK_NOTICE="risk_notice"; CONFIRMATION="confirmation"

class CancelStage(StringEnum):
    AUTHORIZATION_REQUEST="authorization_request"; RISK_NOTICE="risk_notice"
    CONFIRMATION="confirmation"

class ExpirationStage(StringEnum):
    REQUEST="request"; CREDENTIAL="credential"

class ReplayType(StringEnum):
    DUPLICATE_CONSUMPTION="duplicate_consumption"; CHALLENGE_REPLAY="challenge_replay"
    CREDENTIAL_REPLAY="credential_replay"

class TimeoutType(StringEnum):
    AUTHORIZATION_REQUEST_TIMEOUT="authorization_request_timeout"
    CREDENTIAL_EXPIRATION="credential_expiration"; PREFLIGHT_TIMEOUT="preflight_timeout"
    DISPATCH_START_TIMEOUT="dispatch_start_timeout"; EXECUTION_DEADLINE="execution_deadline"
    INACTIVITY_TIMEOUT="inactivity_timeout"; CANCELLATION_GRACE_TIMEOUT="cancellation_grace_timeout"
    SHUTDOWN_GRACE_TIMEOUT="shutdown_grace_timeout"

class ClockSource(StringEnum):
    MONOTONIC_NS="monotonic_ns"

class ProgressType(StringEnum):
    HEARTBEAT="heartbeat"; PHASE_STARTED="phase_started"; PHASE_COMPLETED="phase_completed"
    ITEM_COMPLETED="item_completed"; CHECKPOINT="checkpoint"; OUTPUT_AVAILABLE="output_available"

class RecoveryTrigger(StringEnum):
    HOST_STARTUP="host_startup"; SESSION_RESTART="session_restart"
    COMMIT_UNCERTAIN="commit_uncertain"; INTEGRITY_CHECK_FAILURE="integrity_check_failure"
    MANUAL_REQUEST="manual_request"; UNKNOWN_ATTEMPT="unknown_attempt"

class ShutdownReason(StringEnum):
    NORMAL="normal"; USER_REQUESTED="user_requested"; HOST_ERROR="host_error"
    SYSTEM_SHUTDOWN="system_shutdown"; FORCED_TERMINATION="forced_termination"; UNKNOWN="unknown"

class FailureType(StringEnum):
    HASH_MISMATCH="hash_mismatch"; SEQUENCE_GAP="sequence_gap"; SCHEMA_INVALID="schema_invalid"
    TRANSACTION_INCOMPLETE="transaction_incomplete"; PROJECTION_MISMATCH="projection_mismatch"
    DATABASE_ERROR="database_error"; FOREIGN_KEY_VIOLATION="foreign_key_violation"

class ConflictType(StringEnum):
    TASK_DIGEST_MISMATCH="task_digest_mismatch"; IDEMPOTENCY_SCOPE_MISMATCH="idempotency_scope_mismatch"
    EVIDENCE_CONFLICT="evidence_conflict"; IDENTITY_MISMATCH="identity_mismatch"
    STATE_TRANSITION_CONFLICT="state_transition_conflict"

class SignalType(StringEnum):
    SOFT_INTERRUPT="soft_interrupt"; TERMINATE="terminate"; JOB_CLOSE="job_close"

class VerificationProfile(StringEnum):
    RESULT_V1="result_v1"; EVIDENCE_V1="evidence_v1"; ROLLBACK_V1="rollback_v1"

class RedactionProfile(StringEnum):
    DEFAULT_V1="default_v1"; STRICT_V1="strict_v1"

class HashAlgorithm(StringEnum):
    SHA256="sha256"

class NewAttemptEligibility(StringEnum):
    ELIGIBLE="eligible"; INELIGIBLE="ineligible"; MANUAL_REVIEW_REQUIRED="manual_review_required"

class ResourceType(StringEnum):
    GIT_REPOSITORY="git_repository"; DATA_FILE_ROOT="data_file_root"

class ObjectKind(StringEnum):
    DIRECTORY="directory"; REGULAR_FILE="regular_file"

class ChallengeResult(StringEnum):
    VERIFIED="verified"

def parse_enum(enum_type: type[StringEnum], value: str) -> StringEnum:
    """Parse a closed enum; unknown values raise ValueError without fallback."""
    if not isinstance(value, str):
        raise TypeError("enum value must be a string")
    return enum_type(value)
