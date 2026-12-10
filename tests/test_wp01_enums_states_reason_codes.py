import unittest

from host.clea_host.domain.enums import (
    ActorType, AttemptState, AuthorizationState, CancelStage, ClockSource,
    ConfirmationLevel, EvidenceSourceType, EvidenceType, EventOutcome, EventSource,
    ExecutionBlocker, ExecutionProgressSourceType, ExpirationStage, FailureType, HostRecoveryState, ObjectKind,
    PolicyDecision, PromptStage, RecoveryClassification, ReplayType, ResultSourceType,
    RiskLevel, SideEffectStatus, ShutdownReason, SignalType, TaskRequestSourceType,
    TaskState, TimeoutType, TokenState,
)
from host.clea_host.domain.errors import (
    InvalidStateTransitionError, ReasonCodeEventMismatchError, UnknownReasonCodeError,
)
from host.clea_host.domain.reason_codes import REASON_CODE_REGISTRY, ReasonCode, parse_reason_code
from host.clea_host.domain.states import (
    validate_attempt_transition, validate_authorization_transition,
    validate_task_transition, validate_token_transition,
)


class EnumCatalogTests(unittest.TestCase):
    def test_core_enum_values_are_closed_and_exact(self):
        self.assertEqual({x.value for x in RiskLevel}, {"R0", "R1", "R2", "R3", "R4", "R5"})
        self.assertEqual({x.value for x in ConfirmationLevel}, {"none", "single", "double"})
        self.assertEqual({x.value for x in PolicyDecision}, {"deny", "allow_candidate"})
        self.assertEqual({x.value for x in EventOutcome},
                         {"accepted", "rejected", "observed", "verified", "unverified"})
        self.assertEqual({x.value for x in ExecutionBlocker},
                         {"GLOBAL_EXECUTION_DISABLED", "EXECUTOR_DISABLED", "EXECUTION_PHASE_NOT_APPROVED"})
        self.assertEqual({x.value for x in SideEffectStatus},
                         {"not_started", "none_observed", "possible", "partial", "complete", "unknown"})

    def test_source_concepts_are_distinct(self):
        self.assertNotEqual(ActorType.HOST, EvidenceSourceType.NATIVE_HOST)
        self.assertIsNot(type(EventSource.NATIVE_HOST), type(EvidenceSourceType.NATIVE_HOST))
        self.assertIsNot(type(ResultSourceType.MOCK), type(EvidenceSourceType.MOCK))
        self.assertIn("chatgpt_dom", {x.value for x in EvidenceSourceType})

    def test_v1_enum_catalog_values_are_present(self):
        self.assertEqual({x.value for x in PromptStage}, {"risk_notice", "confirmation"})
        self.assertEqual({x.value for x in CancelStage},
                         {"authorization_request", "risk_notice", "confirmation"})
        self.assertEqual({x.value for x in ExpirationStage}, {"request", "credential"})
        self.assertEqual({x.value for x in ReplayType},
                         {"duplicate_consumption", "challenge_replay", "credential_replay"})
        self.assertEqual(len(list(TimeoutType)), 8)
        self.assertEqual({x.value for x in ClockSource}, {"monotonic_ns"})
        self.assertEqual(len(list(RecoveryClassification)), 11)
        self.assertEqual(len(list(HostRecoveryState)), 5)
        self.assertEqual(len(list(FailureType)), 7)
        self.assertEqual(len(list(SignalType)), 3)
        self.assertEqual(len(list(ShutdownReason)), 6)
        self.assertEqual(len(list(EvidenceType)), 8)
        self.assertEqual(len(list(EvidenceSourceType)), 7)
        self.assertEqual(len(list(ResultSourceType)), 5)
        self.assertEqual({x.value for x in TaskRequestSourceType},
                         {"extension_request", "host_import", "legacy_migration"})
        self.assertEqual({x.value for x in ExecutionProgressSourceType}, {"executor_observation"})
        self.assertEqual(len(list(ObjectKind)), 2)

    def test_unknown_enum_value_is_rejected(self):
        with self.assertRaises(ValueError):
            TaskState("NOT_A_STATE")
        with self.assertRaises(ValueError):
            EventOutcome("success")


class TaskStateMachineTests(unittest.TestCase):
    def test_task_happy_path(self):
        validate_task_transition(TaskState.RECEIVED, TaskState.ELIGIBLE, "policy.candidate_eligible")
        validate_task_transition(TaskState.ELIGIBLE, TaskState.AWAITING_AUTHORIZATION, "authorization.requested")
        validate_task_transition(TaskState.AWAITING_AUTHORIZATION, TaskState.AUTHORIZED, "authorization.issued")
        validate_task_transition(TaskState.AUTHORIZED, TaskState.EXECUTION_PENDING, "execution.start_requested")
        validate_task_transition(TaskState.EXECUTION_PENDING, TaskState.RUNNING, "execution.started")

    def test_start_failure_requires_authoritative_event(self):
        validate_task_transition(TaskState.EXECUTION_PENDING, TaskState.FAILED, "execution.start_failed")
        with self.assertRaises(InvalidStateTransitionError):
            validate_task_transition(TaskState.EXECUTION_PENDING, TaskState.FAILED, "execution.finished")

    def test_terminal_task_states_cannot_be_overwritten(self):
        terminals = (
            TaskState.DENIED, TaskState.SUCCEEDED, TaskState.FAILED, TaskState.CANCELLED,
            TaskState.TIMED_OUT, TaskState.INTERRUPTED, TaskState.AUTHORIZATION_EXPIRED,
            TaskState.CREDENTIAL_EXPIRED, TaskState.AUTHORIZATION_REVOKED,
        )
        for state in terminals:
            with self.subTest(state=state), self.assertRaises(InvalidStateTransitionError):
                validate_task_transition(state, TaskState.RUNNING, "execution.started")

    def test_unknown_requires_recovery_event(self):
        validate_task_transition(TaskState.UNKNOWN, TaskState.RECOVERY_REQUIRED, "execution.recovery_blocked")
        validate_task_transition(TaskState.RECOVERY_REQUIRED, TaskState.SUCCEEDED, "task.recovered")
        with self.assertRaises(InvalidStateTransitionError):
            validate_task_transition(TaskState.UNKNOWN, TaskState.SUCCEEDED, "execution.finished")

    def test_unknown_state_wrong_enum_type_and_illegal_edge_fail_closed(self):
        with self.assertRaises(InvalidStateTransitionError):
            validate_task_transition("FUTURE_STATE", TaskState.RUNNING, "execution.started")
        with self.assertRaises(InvalidStateTransitionError):
            validate_task_transition(AttemptState.FAILED, TaskState.RUNNING, "execution.started")
        with self.assertRaises(InvalidStateTransitionError):
            validate_task_transition(TaskState.RECEIVED, TaskState.RUNNING, "execution.started")


class AuthorizationStateMachineTests(unittest.TestCase):
    def test_r1_r2_single_confirmation(self):
        validate_authorization_transition(AuthorizationState.ELIGIBLE, AuthorizationState.AWAITING_CONFIRMATION,
                                          "authorization.requested", RiskLevel.R1)
        validate_authorization_transition(AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.CONFIRMED,
                                          "authorization.confirmed", RiskLevel.R2)
        validate_authorization_transition(AuthorizationState.CONFIRMED, AuthorizationState.TOKEN_ISSUED,
                                          "authorization.issued", RiskLevel.R2)

    def test_r3_r4_two_stage_confirmation(self):
        validate_authorization_transition(AuthorizationState.AWAITING_CONFIRMATION, AuthorizationState.RISK_ACKNOWLEDGED,
                                          "authorization.risk_acknowledged", RiskLevel.R3)
        validate_authorization_transition(AuthorizationState.RISK_ACKNOWLEDGED,
                                          AuthorizationState.AWAITING_FINAL_CONFIRMATION,
                                          "authorization.prompted", RiskLevel.R3)
        validate_authorization_transition(AuthorizationState.AWAITING_FINAL_CONFIRMATION,
                                          AuthorizationState.CONFIRMED, "authorization.confirmed", RiskLevel.R3)

    def test_r5_and_missing_risk_level_cannot_enter_authorization(self):
        with self.assertRaises(InvalidStateTransitionError):
            validate_authorization_transition(AuthorizationState.ELIGIBLE,
                                              AuthorizationState.AWAITING_CONFIRMATION,
                                              "authorization.requested", RiskLevel.R5)
        with self.assertRaises(InvalidStateTransitionError):
            validate_authorization_transition(AuthorizationState.ELIGIBLE,
                                              AuthorizationState.AWAITING_CONFIRMATION,
                                              "authorization.requested")
        with self.assertRaises(InvalidStateTransitionError):
            validate_authorization_transition(AuthorizationState.AWAITING_CONFIRMATION,
                                              AuthorizationState.CONFIRMED, "authorization.confirmed", RiskLevel.R3)
        with self.assertRaises(InvalidStateTransitionError):
            validate_authorization_transition(AuthorizationState.AWAITING_CONFIRMATION,
                                              AuthorizationState.RISK_ACKNOWLEDGED,
                                              "authorization.risk_acknowledged", RiskLevel.R1)

    def test_authorization_terminal_states_do_not_reopen(self):
        terminals = (AuthorizationState.CONSUMED, AuthorizationState.DENIED, AuthorizationState.CANCELLED,
                     AuthorizationState.EXPIRED, AuthorizationState.REVOKED)
        for state in terminals:
            with self.subTest(state=state), self.assertRaises(InvalidStateTransitionError):
                validate_authorization_transition(state, AuthorizationState.TOKEN_ISSUED, "authorization.issued")


class TokenAndAttemptStateMachineTests(unittest.TestCase):
    def test_token_is_one_way(self):
        validate_token_transition(TokenState.ISSUED, TokenState.CONSUMED, "authorization.consumed")
        validate_token_transition(TokenState.ISSUED, TokenState.EXPIRED, "authorization.expired")
        validate_token_transition(TokenState.ISSUED, TokenState.REVOKED, "authorization.revoked")
        for state in (TokenState.CONSUMED, TokenState.EXPIRED, TokenState.REVOKED):
            with self.subTest(state=state), self.assertRaises(InvalidStateTransitionError):
                validate_token_transition(state, TokenState.ISSUED, "authorization.issued")

    def test_attempt_start_failure_requires_exact_event(self):
        validate_attempt_transition(AttemptState.START_REQUESTED, AttemptState.FAILED, "execution.start_failed")
        with self.assertRaises(InvalidStateTransitionError):
            validate_attempt_transition(AttemptState.START_REQUESTED, AttemptState.FAILED, "execution.finished")

    def test_attempt_success_requires_result_verification(self):
        validate_attempt_transition(AttemptState.VERIFYING, AttemptState.SUCCEEDED, "result.verification_passed")
        with self.assertRaises(InvalidStateTransitionError):
            validate_attempt_transition(AttemptState.VERIFYING, AttemptState.SUCCEEDED, "execution.started")


class ReasonCodeRegistryTests(unittest.TestCase):
    def test_registry_matches_explicit_named_codes_in_reviewed_sources(self):
        expected = {
            "EXECUTOR_NOT_ALLOWED", "ACTION_NOT_ALLOWED", "UNKNOWN_PARAMETERS",
            "PARAMETER_TYPE_INVALID", "PARAMETER_OUT_OF_RANGE", "RESOURCE_SCOPE_MISSING",
            "RESOURCE_SCOPE_INVALID", "PATH_OUTSIDE_AUTHORIZED_ROOT", "RESOURCE_REPARSE_POINT_DENIED",
            "RISK_LEVEL_NOT_ALLOWED", "GLOBAL_EXECUTION_DISABLED", "POLICY_UNAVAILABLE",
            "POLICY_VERSION_UNSUPPORTED", "PROCESS_CREATE_FAILED", "HOST_SESSION_RESTARTED",
            "USER_CANCELLED_AFTER_ISSUANCE", "AUTHORIZATION_NOT_ELIGIBLE", "AUTHORIZATION_ALREADY_ACTIVE",
            "AUTHORIZATION_TASK_STALE", "AUTHORIZATION_POLICY_STALE", "AUTHORIZATION_RESOURCE_STALE",
            "AUTHORIZATION_SESSION_LOST", "CONFIRMATION_VIEW_INVALID", "CONFIRMATION_VIEW_INCOMPLETE",
            "CONFIRMATION_RENDERER_UNAVAILABLE", "CHALLENGE_INVALID", "CHALLENGE_EXPIRED",
            "CHALLENGE_REPLAYED", "UI_SESSION_MISMATCH", "HOST_SESSION_MISMATCH",
            "CONFIRMATION_STAGE_INVALID", "CONFIRMATION_INTERACTION_INVALID", "SECRET_UNAVAILABLE",
            "SECRET_CORRUPT", "SECRET_CONTEXT_MISMATCH", "SECRET_VERSION_UNSUPPORTED", "TOKEN_INVALID",
            "TOKEN_EXPIRED", "TOKEN_REVOKED", "TOKEN_ALREADY_CONSUMED", "TOKEN_BINDING_MISMATCH",
            "EXECUTION_DISABLED", "RESOURCE_IDENTITY_CHANGED", "RESOURCE_UNAVAILABLE",
        }
        self.assertEqual({x.value for x in ReasonCode}, expected)
        self.assertEqual(set(REASON_CODE_REGISTRY), set(ReasonCode))
        self.assertEqual(len(REASON_CODE_REGISTRY), len(ReasonCode))

    def test_registry_metadata_and_code_shape(self):
        for code, spec in REASON_CODE_REGISTRY.items():
            with self.subTest(code=code):
                self.assertRegex(code.value, r"^[A-Z][A-Z0-9_]{0,63}$")
                self.assertTrue(spec.owning_domain)
                self.assertTrue(spec.allowed_event_types)
                self.assertTrue(spec.safe_message_key.startswith("reason."))
                self.assertFalse(spec.retryable)
                self.assertEqual(spec.introduced_schema_version, 1)

    def test_unknown_code_and_event_scope_mismatch_fail_closed(self):
        with self.assertRaises(UnknownReasonCodeError):
            parse_reason_code("UNREVIEWED_CODE")
        self.assertEqual(parse_reason_code("PROCESS_CREATE_FAILED", "execution.start_failed"),
                         ReasonCode.PROCESS_CREATE_FAILED)
        with self.assertRaises(ReasonCodeEventMismatchError):
            parse_reason_code("PROCESS_CREATE_FAILED", "authorization.denied")

    def test_free_text_is_not_a_reason_code(self):
        with self.assertRaises(UnknownReasonCodeError):
            parse_reason_code("failure: C:\\private\\secret.txt")


if __name__ == "__main__":
    unittest.main()
