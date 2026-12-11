# PR01-E AUTH-21 — 70-Event Field-Level Machine-Review Matrix

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: staged source-traceability matrix; **not a closed wire-contract catalog**
- Date: 2026-12-11
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Scope: design-only; current write catalog 70 events / 77 version entries
- Authority: M2.7.3 §5.1–§5.2.1; M2.9.6 §§3–4; M2.10.6 §§3–5; AUTH-13/14/15/16/17/18/19/20
- Safety: `execution_enabled=false`; every executor remains disabled

## 1. Purpose and interpretation

AUTH-21 establishes a reviewable field inventory between the normative event catalog and the future PR01-E schema/fixture work. It does not invent wire types, enum values, privacy classes, retention periods, or fixtures.

The event rows below preserve the authoritative required-payload wording from AUTH-19 §3, which is traced to M2.7.3 §5.2.1. They are intentionally **field-contract baseline rows**, not a claim that every named field has a fully closed JSON type. A field becomes implementation-ready only after its primitive/shape, requiredness predicate, bounds, enum source, privacy/export/retention disposition, validation owner, and version-specific fixtures are all evidenced.

## 2. Catalog and version partition

| Set | Count | Read | Write |
|---|---:|---:|---:|
| Current v1 | 63 | yes | yes |
| Current v2 | 7 | yes | yes |
| Historical v1 for current-v2 events | 7 | yes | no |
| **Total entries** | **77** | **77** | **70** |

Current v2: `policy.evaluated`, `policy.denied`, `policy.candidate_eligible`, `result.received`, `result.normalized`, `result.verification_passed`, `result.verification_failed`. The seven matching v1 validators are historical read-only. All other 63 event types write v1.

## 3. Shared persisted envelope matrix

The persisted event envelope has exactly 21 fields. `transaction_id` and `transaction_ordinal` are required on every persisted event. Task/request/authorization/attempt associations remain event-specific. This table is a traceability baseline; it does not replace the authoritative Value Object definitions.

| Field | Type / authority baseline | Source | Field-level disposition |
|---|---|---|---|
| `event_id` | OpaqueId / typed EventId | M2.10.6 §4.1; AUTH-13 §2 | 格式/包装类型核对 |
| `event_type` | 70-event closed catalog | M2.7.3 §5.2.1 | 精确 allowlist |
| `event_schema_version` | Positive integer SchemaVersion | M2.10.6 §4.4; AUTH-16 B | 拒绝 string/bool/float/0/负数 |
| `occurred_at_utc` | UtcTimestamp | M2.10.6 §4.2 | RFC3339 UTC 固定毫秒 Z |
| `recorded_at_utc` | UtcTimestamp | M2.10.6 §4.2 | RFC3339 UTC 固定毫秒 Z |
| `host_session_id` | OpaqueId / HostSessionId | M2.10.6 §3.3 | 格式与会话归属分层 |
| `sequence_no` | PositiveInt / UInt* per authority | M2.9.6 §4.1; AUTH-13 §2 | 精确整数域及 bool 排除 |
| `transaction_id` | OpaqueId / TransactionId | M2.9.6 §4.1; AUTH-13 §2 | 每条持久化事件必需 |
| `transaction_ordinal` | PositiveInt / UInt* per authority | M2.9.6 §4.1; AUTH-13 §2 | 每条持久化事件必需；事务内排序由 Domain/UoW 校验 |
| `task_id` | TaskId | M2.10.6 §4.4; AUTH-15 | 精确 TaskId grammar 未闭合 |
| `request_revision` | PositiveInt / revision type | M2.7.3 §5.2.1; AUTH-13 §2 | 适用性由事件契约决定 |
| `authorization_request_id` | OpaqueId / AuthorizationRequestId | M2.10.6 §3.3 | 事件适用性与归属校验 |
| `execution_attempt_id` | OpaqueId / ExecutionAttemptId | M2.10.6 §3.3 | 事件适用性与归属校验 |
| `actor_type` | ActorType closed enum | M2.10.6 §5.1 | 精确 enum 已在基础设计列出；逐事件 allowlist 待核 |
| `actor_id` | string 1–128 chars | M2.9.6 §4.3; AUTH-20 §4 | 不得承载秘密；敏感性/可见性待字段级确认 |
| `source` | EventSource closed enum | M2.10.6 §5.1 | 不得与 Result/Evidence SourceType 混用 |
| `outcome` | EventOutcome closed enum | M2.10.6 §5.1 | 逐事件允许值与语义需保留 |
| `reason_code` | ReasonCode 1–64 ASCII | M2.9.6 §4.3; PR01-B registry | 仅复用 44 项注册表并按事件限制 |
| `payload_json` | strict JSON object | M2.9.6 §4.3; AUTH-20 §4 | 64 KiB；depth 8；nodes 2048；arrays 256；未知字段拒绝 |
| `previous_event_hash` | HexDigest | M2.10.6 §4.1 | 64 lowercase hex；链连续性在 Audit 层 |
| `event_hash` | HexDigest | M2.10.6 §4.1 | 64 lowercase hex；JCS/RFC8785 canonicalization |

## 4. Per-event payload and association matrix

The association column refers to envelope-level associations, not duplicate payload properties. Conditional text is preserved as written; “适用时” or “若已分配” must later become an explicit predicate. It must not be flattened into nullable or unconstrained optional fields.

| Event type | Family | Current write version | Envelope associations | Required payload / outcome baseline | Authority | Closure status |
|---|---|---|---|---|---|---|
| `task.received` | task | v1 | task_id, request_revision | request_id, task_digest, source_type；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `task.schema_validated` | task | v1 | task_id, request_revision | schema_version, validation_summary；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `task.validation_failed` | task | v1 | task_id（若已分配）, request_revision | reason_code, 脱敏 field_path；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `policy.evaluated` | policy | v2；历史 v1 只读 | task_id, request_revision | evaluation_id, policy_id, reason_code, request_digest, policy_version, risk_level, decision, confirmation_level, execution_blockers；policy_digest 在策略快照可验证时必需，POLICY_UNAVAILABLE 时省略；effective_parameters_digest 在参数规范化成功时必需；resource_digest、resource_summary 在资源身份成功解析时成组必需；policy_binding_digest 在 policy_digest、resource_digest 与 effective_parameters_digest 均可用时必需；accepted/rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `policy.denied` | policy | v2；历史 v1 只读 | task_id, request_revision | evaluation_id, policy_id, reason_code, risk_level；policy_binding_digest 在对应评估已生成时必需；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `policy.candidate_eligible` | policy | v2；历史 v1 只读 | task_id, request_revision | evaluation_id, policy_id, reason_code, risk_level, allow_candidate=true, policy_binding_digest, execution_blockers；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `task.revision_created` | task | v1 | task_id, request_revision | previous_revision, new_digest；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `task.duplicate_received` | task | v1 | task_id, request_revision | request_id, existing_event_id, digest_match；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `task.state_changed` | task | v1 | task_id, request_revision | from_state, to_state, causing_event_id；消费事务中的该事件另含 transaction_id | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.requested` | authorization | v1 | task_id, authorization_request_id | risk_level, confirmation_level, task_digest；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.prompted` | authorization | v1 | task_id, authorization_request_id, challenge_id | prompt_stage, ui_session_id, observed_at_utc；prompt_stage=risk_notice 时需 risk_notice_snapshot_id、risk_notice_schema_version、template_version、locale、risk_notice_digest；prompt_stage=confirmation 时需 confirmation_view_id、confirmation_view_schema_version、template_version、locale、confirmation_view_digest；R3/R4 最终确认另需 source_risk_notice_snapshot_id、source_risk_notice_digest；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.risk_acknowledged` | authorization | v1 | task_id, authorization_request_id, challenge_id | risk_level, task_digest, prompt_event_id, risk_notice_snapshot_id, risk_notice_schema_version, template_version, locale, risk_notice_digest, ui_session_id, challenge_result；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.confirmed` | authorization | v1 | task_id, authorization_request_id, challenge_id | confirmation_level, task_digest, policy_version, prompt_event_id, confirmation_view_id, confirmation_view_schema_version, template_version, locale, confirmation_view_digest, ui_session_id；R3/R4 另需 source_risk_notice_snapshot_id、source_risk_notice_digest；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.cancelled` | authorization | v1 | task_id, authorization_request_id | cancel_stage, reason_code；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.expired` | authorization | v1 | task_id, authorization_request_id；credential 阶段另需 token_id | expiration_stage, expired_at_utc, deadline_utc；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.issued` | authorization | v1 | task_id, authorization_request_id, token_id | task_digest, resource_digest, policy_version, expires_at_utc, max_uses=1；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.consumed` | authorization | v1 | task_id, authorization_request_id, token_id, execution_attempt_id | idempotency_key_digest, attempt_created_event_id, idempotency_key_event_id, start_intent_event_id, task_state_changed_event_id, transaction_id；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.revoked` | authorization | v1 | task_id, authorization_request_id, token_id | reason_code, revoked_at_utc；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.denied` | authorization | v1 | task_id, authorization_request_id | reason_code, policy_version；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `authorization.replay_rejected` | authorization | v1 | authorization_request_id；适用时 token_id/challenge_id | replay_type, reason_code；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.precheck_started` | execution | v1 | task_id, execution_attempt_id | policy_version, resource_scope_digest；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.precheck_passed` | execution | v1 | task_id, execution_attempt_id | check_set_digest, resource_scope_digest；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.precheck_failed` | execution | v1 | task_id, execution_attempt_id | reason_code, failed_check；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.attempt_created` | execution | v1 | task_id, execution_attempt_id, authorization_request_id, token_id | previous_attempt_id, attempt_no, transaction_id；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.start_requested` | execution | v1 | task_id, execution_attempt_id, token_id | executor, action, resource_scope_digest, idempotency_key_digest, transaction_id；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.start_failed` | execution | v1 | task_id, execution_attempt_id, host_session_id | evidence_id, reason_code=PROCESS_CREATE_FAILED, side_effect_status=not_started, observed_at_utc；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.started` | execution | v1 | task_id, execution_attempt_id, host_session_id | process_identity_evidence, started_at_utc；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.progress_observed` | execution | v1 | task_id, execution_attempt_id | progress_type, sequence, source_type；observed/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.cancel_requested` | execution | v1 | task_id, execution_attempt_id | request_id, reason_code；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.interrupted` | execution | v1 | task_id, execution_attempt_id | stop_evidence_id, side_effect_status；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.timed_out` | execution | v1 | task_id, execution_attempt_id | timeout_type, deadline_id, stop_evidence_id；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.finished` | execution | v1 | task_id, execution_attempt_id, result_id | exit_status, completion_evidence_id；verified/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.state_unknown` | execution | v1 | task_id, execution_attempt_id | unknown_reason, last_verified_event_id；unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.deadline_assigned` | execution | v1 | task_id, execution_attempt_id | deadline_id, timeout_type, clock_source, deadline_value；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.timeout_detected` | execution | v1 | task_id, execution_attempt_id | timeout_type, deadline_id, observed_at_utc；observed/verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.cancel_signal_sent` | execution | v1 | task_id, execution_attempt_id | signal_type, sent_at_utc；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.stop_confirmed` | execution | v1 | task_id, execution_attempt_id | stop_evidence_id, process_identity, observed_at_utc；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.stop_confirmation_failed` | execution | v1 | task_id, execution_attempt_id | failure_reason, last_observation；unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.idempotency_key_assigned` | execution | v1 | task_id, execution_attempt_id | idempotency_key_digest, scope_digest, transaction_id；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.duplicate_dispatch_blocked` | execution | v1 | task_id, execution_attempt_id | request_id, existing_attempt_id；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.idempotency_conflict_detected` | execution | v1 | task_id；适用时 execution_attempt_id | key_digest, existing_digest, incoming_digest, conflict_type；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.recovery_started` | execution | v1 | host_session_id；适用时 task_id/execution_attempt_id | recovery_session_id, trigger；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.recovery_observation_recorded` | execution | v1 | recovery_session_id；适用时 task_id/execution_attempt_id | observation_type, evidence_id；observed/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.recovery_completed` | execution | v1 | recovery_session_id | scanned_count, classified_count, unresolved_count=0, classification_digest；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.recovery_blocked` | execution | v1 | recovery_session_id；适用时 task_id/execution_attempt_id | reason_code, unresolved_count；rejected/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.retry_requested` | execution | v1 | task_id, previous_attempt_id（如有） | retry_request_id, reason_code；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.retry_approved` | execution | v1 | task_id, previous_attempt_id, authorization_request_id | new_attempt_eligibility, policy_version；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.compensation_planned` | execution | v1 | task_id, execution_attempt_id | compensation_plan_id, scope_digest, approval_ref；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.compensation_started` | execution | v1 | task_id, execution_attempt_id（补偿 attempt）, previous_attempt_id（原始 attempt） | compensation_plan_id；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.compensation_finished` | execution | v1 | task_id, execution_attempt_id（补偿 attempt）, previous_attempt_id（原始 attempt） | compensation_result_id, side_effect_status；verified/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.compensation_failed` | execution | v1 | task_id, execution_attempt_id（补偿 attempt）, previous_attempt_id（原始 attempt） | reason_code, side_effect_status；rejected/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.rollback_verified` | execution | v1 | task_id, execution_attempt_id | recovery_point_id, verification_digest；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `execution.rollback_rejected` | execution | v1 | task_id, execution_attempt_id | reason_code, recovery_point_id（如有）；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `result.received` | result | v2；历史 v1 只读 | task_id, result_id；executor_observation 必须另含 execution_attempt_id | source_type, payload_digest；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `result.normalized` | result | v2；历史 v1 只读 | task_id, result_id；executor_observation 必须另含 execution_attempt_id | source_type, schema_version, result_digest；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `result.verification_passed` | result | v2；历史 v1 只读 | task_id, result_id；executor_observation 必须另含 execution_attempt_id | source_type, verification_profile, evidence_ids；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `result.verification_failed` | result | v2；历史 v1 只读 | task_id, result_id；executor_observation 必须另含 execution_attempt_id | source_type, reason_code, failed_checks；rejected/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `evidence.registered` | evidence | v1 | evidence_id；适用时 task_id/execution_attempt_id/result_id | evidence_type, source_type, evidence_digest；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `evidence.digest_verified` | evidence | v1 | evidence_id | algorithm, expected_digest, actual_digest；verified/rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `evidence.source_untrusted` | evidence | v1 | evidence_id | source_type, trust_reason；unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `evidence.conflict_detected` | evidence | v1 | evidence_id；适用时 task_id/execution_attempt_id/result_id | conflicting_evidence_ids, conflict_type；rejected/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `host.session_started` | host | v1 | host_session_id | host_version, installation_id；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `host.session_ended` | host | v1 | host_session_id | shutdown_reason, pending_attempt_count；observed | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.integrity_check_started` | audit | v1 | host_session_id | check_id, range_start, range_end；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.integrity_check_passed` | audit | v1 | host_session_id | check_id, checked_count, chain_head；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.integrity_check_failed` | audit | v1 | host_session_id | check_id, failure_type, first_invalid_sequence；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.sequence_gap_detected` | audit | v1 | host_session_id | expected_sequence, observed_sequence；rejected | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.correction_recorded` | audit | v1 | original_event_id；适用时 task_id | correction_event_id, reason_code, replacement_interpretation；accepted | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.export_created` | audit | v1 | export_id, host_session_id | export_digest, event_range, redaction_profile；verified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |
| `audit.anchor_created` | audit | v1 | anchor_id, host_session_id | anchor_provider, anchor_digest, receipt_digest；verified/unverified | M2.7.3 §5.2.1；AUTH-19 §3 | 名称/条件有来源；逐字段 JSON 形状、精确约束与 fixture 仍需闭合 |

## 5. Global limits and closed shared primitives

Apply the shared bounds from M2.9.6 §4.3 unless a stricter owning contract applies:

- `payload_json`: at most 64 KiB UTF-8; complete canonical event at most 128 KiB UTF-8.
- Ordinary string: at most 4096 UTF-8 bytes; display summary/rationale recommendation at most 1024 bytes.
- Arrays: at most 256 items; nesting depth at most 8; total nodes at most 2048.
- `SchemaFieldPath`: 1–256 ASCII bytes; `actor_id`: 1–128 chars; `SourceId`: 1–64 ASCII bytes; `reason_code`: 1–64 ASCII bytes.
- `replacement_interpretation`: at most 1024 UTF-8 bytes; `failed_checks`: at most 64 items; policy v2 `execution_blockers`: exactly 3 entries.
- Integer validators must reject bool, floats, NaN/Infinity and out-of-range values. SchemaVersion is a positive JSON integer; no coercion.

Shared enum/type authorities include ActorType, EventSource, EventOutcome, ResultSourceType, EvidenceSourceType, SideEffectStatus, EvidenceType, RiskLevel, ConfirmationLevel and the other closed enums enumerated by AUTH-20. ResultSourceType, EvidenceSourceType, ActorType and EventSource are distinct types. A field's appearance in this list does not automatically prove its per-event allowed subset.

## 6. Field closure ledger

| ID | Field / field family | Current evidence | Required closure before schema authoring | Status |
|---|---|---|---|---|
| F21-01 | `TaskId` | AUTH-20 F20-02 | Exact grammar, case/length/character set and positive/negative fixtures | Open |
| F21-02 | `validation_summary` | M2.9.6 §4.4.1; AUTH-16 B; AUTH-22 §2.2 | Exact object keys and count rules are source-defined; event is task.schema_validated | Structural portion closed; WP06 integer sync, privacy and fixtures open |
| F21-03 | `execution_blockers` | AUTH-20 policy v2 rules | Exact item schema and fixed three-value registry linkage | Partially established |
| F21-04 | `resource_summary` | AUTH-20 §8 / WP05 | Exact object shape, resource-type allowlist, redaction and bounds | Open |
| F21-05 | `failed_check` / `failed_checks` | M2.9.6 §§3–4.4.1; WP07 §5.2; AUTH-22 §§3–4 | Singular `failed_check` belongs to `execution.precheck_failed@1` and is a stable ReasonCode or corresponding controlled enum; exact controlled catalog remains unresolved. Plural `failed_checks` belongs to `result.verification_failed@2` and is ReasonCode[] max 64, deduplicated and dictionary-sorted; PR01-B event-scope validation applies, but the current registry has no code scoped to `result.verification_failed` | Partially closed; singular catalog, admissible plural subset and event fixtures remain open; result event currently has no admissible registry value |

**AUTH-21 F21-05 clarification:** PR01-B currently scopes 11 ReasonCodes to `execution.precheck_failed` (five policy/parameter codes and six resource codes: `RESOURCE_SCOPE_MISSING`, `RESOURCE_SCOPE_INVALID`, `PATH_OUTSIDE_AUTHORIZED_ROOT`, `RESOURCE_REPARSE_POINT_DENIED`, `RESOURCE_IDENTITY_CHANGED`, `RESOURCE_UNAVAILABLE`). This is the event-scoped ReasonCode subset, not an approved `failed_check` value list. The sources do not establish whether singular `failed_check` mirrors `reason_code` or uses a distinct controlled enum. No value assignment is made; free text remains prohibited.
| F21-06 | `process_identity` / `process_identity_evidence` | M2.9.6 §4.4.1; AUTH-22 §§2.3–2.4 | Exact keys and core types are source-defined | Structural portion closed; provenance/privacy/fixtures open |
| F21-07 | `last_observation` | M2.9.6 §4.4.1; AUTH-22 §2.5 | Exact keys and no-arbitrary-log-text rule are source-defined | Structural portion closed; observation enum/applicability/privacy open |
| F21-08 | `event_range` | M2.9.6 §4.4.1; AUTH-22 §2.1 | Exact two-key UInt63 object and range ordering are source-defined | Structural portion closed; event mapping/fixtures open |
| F21-09 | `source_type` | M2.10.6 §5.1; AUTH-20 | Separate Result/Evidence/Progress event-scoped enums and exact per-event allowlists | Open |
| F21-10 | `trust_reason`, `unknown_reason`, `failure_reason` | AUTH-20 F20-09; AUTH-22 §4; PR01-B ReasonCode Registry | PR01-B's 44 codes have event-scoped allowlists. None is currently allowed for `evidence.source_untrusted`, `execution.state_unknown` or `execution.stop_confirmation_failed`; each ReasonCode-backed slot therefore has no admissible current value. `execution.precheck_failed` does have registered policy/resource ReasonCodes in scope, but its singular `failed_check` is a separate unresolved controlled-value slot. `result.verification_failed` likewise has no currently scoped ReasonCode for its plural `failed_checks` | Partially closed for registry/scope facts; mappings and any owner-approved registry changes remain blocked; no free-form substitute or scope inference |
| F21-11 | `executor`, `action`, `anchor_provider` | AUTH-20 F20-10; M2.7.1 §4; M2.9.4 §§4.2, 12.2; M2.10.10 WP05 §§4.2, 12.2; M2.10.17 WP12 §1; TaskRequestFactory and Native Host intake validators | Protocol intake executor set is `powershell`, `git`, `python`, `file`, `data`, `workflow`, but this is not execution authorization; intake `action` is only bounded non-empty text, not a global enum. WP05 defines six Host v1 candidate pairs: `git/status`, `git/diff`, `git/log`, `git/branch_list`, `data/json_validate`, `data/csv_inspect`; all executors/global execution remain disabled. WP12 scopes its single-executor design to `git/status` and uses distinct implementation ID `git_status_executor_v1`. M2.7.3 names `anchor_provider` for a future verified receipt but supplies no provider values, registry, grammar, or receipt contract; zero provider values are currently approved. | Partially source-mapped; exact event-specific schema/identifier grammar and all anchor provider values/receipt semantics remain open. No enum inference or execution enablement |
| F21-12 | EvidenceCatalog metadata | WP07 §§2.3, 7.2–7.6; AUTH-22 §5; AUTH-24 §§5, 9.1–9.6, 9.2.1, 15; M2.7.3 §§5.2.1, 8.2; PR01-B ReasonCode Registry | EvidenceType taxonomy, fail-closed source admission, event-level association constraints and approved Evidence metadata retention relationships are recorded; no EvidenceType has an assigned verification_profile; byte-backed digest consistency is distinct from source trust; no PR01-B ReasonCode is currently scoped to evidence.source_untrusted; per-type association combinations/cardinality, verification status transitions, trust/size/media values and fixtures remain incomplete | Partially closed; not closed |
| F21-13 | Per-field privacy/export/retention | M2.7.3 §§10–11; AUTH-20 F20-11; AUTH-23 §§3–9, §15; AUTH-24 §§8–9, §15 | Common envelope and payload field-family baseline recorded; RET-01..05 close only specified Evidence metadata retention relationships and cleanup safeguards. Exact per-event/version redaction, UI/log/export visibility, non-Evidence lifecycle decisions, deletion/reset semantics and fixtures remain open | Partial baseline; not closed |
| F21-14 | Historical v1 fixtures | AUTH-20 F20-12 | Seven exact historical snapshots from authoritative historical source; no v2 subtraction | Open |
| F21-15 | 70-event field/source/fixture mapping | AUTH-20 F20-13 | One normalized field record per event/version/field, source clause and fixture ID | Open |
| F21-16 | WP06 SchemaVersion annotation | AUTH-20 F20-14; AUTH-16 B | Update authoritative design annotation to positive integer and synchronize references | Open |
| F21-17 | Validator dependency | AUTH-18 B | Single Draft 2020-12 validator version, hash, license and supply-chain review | Open |

## 7. Required normalized record shape for future machine review

The future machine-review export must have one row per `event_type@schema_version + field_path`. The following columns are required; blank values are not implicit permission and must carry an explicit status.

| Column | Meaning |
|---|---|
| `event_type`, `schema_version`, `write_allowed`, `historical_read_only` | Exact Registry version role |
| `field_path`, `field_scope` | Payload path or shared envelope field |
| `requiredness`, `applicability_predicate`, `forbidden_when` | Required/conditional/forbidden behavior |
| `json_type`, `domain_type`, `enum_source`, `allowed_values_ref` | Exact wire and Domain typing |
| `min_length`, `max_length`, `min_items`, `max_items`, `numeric_bounds`, `format` | Explicit constraints and units |
| `privacy_class`, `export_visibility`, `log_policy`, `retention_authority` | Field-level information handling |
| `schema_owner`, `domain_owner`, `source_document`, `source_clause` | Traceable authority |
| `positive_fixture_id`, `negative_fixture_id`, `conditional_fixture_ids` | Version-specific tests |
| `closure_status`, `open_issue_id`, `review_note` | Explicit disposition |

Allowed closure statuses: `SOURCE_NAMED_ONLY`, `TYPE_ESTABLISHED`, `CONDITION_ESTABLISHED`, `PRIVACY_ESTABLISHED`, `FIXTURE_ESTABLISHED`, `CLOSED_FOR_SCHEMA`, `DOMAIN_ONLY`, `OPEN_SOURCE_GAP`. A field is `CLOSED_FOR_SCHEMA` only when all schema-relevant columns have cited authority and fixtures; cross-event invariants may remain `DOMAIN_ONLY`.

## 8. Privacy and validation ownership rules

- Never persist token secrets, nonce plaintext, HMAC keys, full credential material, raw task content, unrestricted filesystem paths, or unredacted evidence payloads in audit event fields.
- Redacted `field_path` does not authorize echoing rejected values. Contract errors and diagnostics must not expose raw payloads or original exceptions.
- Schema/strict parser owns local key allowlists, primitive JSON types, closed enums when authoritative, bounds, formats and local conditional presence.
- Domain/Application owns same-task/same-attempt/same-request ownership, state transitions, challenge/token lifecycle, replay classification, event causality, idempotency and cross-field provenance.
- TransactionCoordinator owns atomic transaction membership and ordinal/order guarantees. Audit verifier owns hash-chain continuity and sequence integrity.
- Schema-valid means structurally valid only; it is not proof of event truth, authoritative producer or authorization.

## 9. Historical version and compatibility rules

- Preserve 63 current v1 + 7 current v2 + 7 historical read-only v1 = 77 entries.
- Historical v1 schemas and fixtures must be recovered as exact historical artifacts. Never synthesize them by deleting fields from v2.
- New writes use only the one current write version for each event type. Unknown or unsupported versions fail closed.
- AUTH-16/17/18 owner-approved decisions apply: typed version families, exact Manifest binding, no implicit compatibility/fallback, no automatic migration, and explicit migration gates. These approvals do not close unspecified payload field contracts.

## 10. Closure and acceptance checklist

- [x] Revalidated 70 unique event rows and family counts 6/3/11/33/4/4/2/7 from AUTH-19's catalog index.
- [x] Preserved exact 77-entry version partition and current write set.
- [x] Recorded shared 21-field persisted envelope baseline.
- [x] Preserved source wording for each event's associations and required payload/outcome.
- [x] Recorded global payload/string/array/depth/node bounds and integer strictness.
- [x] Distinguished Schema-local validation from Domain/Application/UoW invariants.
- [ ] Complete one normalized row per event-version-field with explicit wire type and source clause.
- [x] Close source-defined nested object shapes and failed_checks item type/bound/order; remaining applicability and fixtures tracked in AUTH-22.
- [ ] Close all event-scoped enum allowlists and conditional predicates.
- [ ] Complete per-field privacy/export/retention disposition (AUTH-22 §7).
- [ ] Recover seven exact historical v1 fixtures.
- [ ] Synchronize WP06 SchemaVersion annotation and all authoritative references.
- [ ] Approve one pinned Draft 2020-12 validator dependency with hash/license review.
- [ ] Complete positive, negative and conditional fixtures for all 77 version entries.
- [ ] Complete WP00 E1 Windows 11 + Python 3.12 local acceptance before any implementation.

## 11. Safety gate

This is design-only. No Schema JSON, Manifest, Registry code, validator dependency, package metadata, runtime code, database migration, Host/Extension behavior or executor capability is changed. No process execution, Executor activation, production credential issuance/consumption or automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 remains a hard prerequisite to PR01-E code implementation.


## 12. AUTH-22 authority reconciliation

AUTH-22 corrected the earlier open-status transcription for nested structures already defined by M2.9.6 §4.4.1. Structural closure does not close event applicability, Domain invariants, privacy/export/retention, or version-specific fixtures. See `PR01-E-AUTH-22-NESTED-OBJECT-AND-ARRAY-CONTRACT-CLOSURE-AUDIT.md` for field-by-field dispositions.


## 13. AUTH-23 privacy handling reconciliation

AUTH-23 provides review-only P0–P3 handling labels, a disposition for all 21 common envelope fields, and a payload field-family matrix traced to the 70-event inventory. These labels are not production enums. F21-13 remains open until every event/version/field has exact RedactionProfile, UI/log visibility, retention authority and fixture evidence. See `PR01-E-AUTH-23-70-EVENT-FIELD-PRIVACY-EXPORT-LOGGING-AND-RETENTION-AUDIT.md`.


## 9. AUTH-24 EvidenceCatalog reconciliation

AUTH-24 (`docs/PR01-E-AUTH-24-EVIDENCE-CATALOG-V1-PER-TYPE-AUTHORITY-AUDIT.md`) supplies the source-backed EvidenceType inventory and identifies the unresolved per-type source, association, size, media, verification-profile and retention fields. Evidence-related rows in the machine-review matrix remain partial until the owner approves the eight-by-seven source matrix, association rules, numeric/media boundaries, profile assignments and fixtures. The M2.9.6 eight-value EvidenceType enum and seven-value EvidenceSourceType enum remain distinct; WP07 candidate labels are not implicitly accepted as wire enum values. AUTH-24 owner decision directions are approved (A24-01..09 = B; A24-10..11 = A; A24-12 = B); concrete per-type matrices and field-level privacy/export/retention mapping remain incomplete, so F21-13 remains open.


## AUTH-24 owner decision reconciliation — 2026-12-11

The owner approved all AUTH-24 recommendations: A24-01..09 = B; A24-10..11 = A; A24-12 = B. Evidence-related AUTH-21 rows must therefore remain fail-closed for unapproved source/association combinations and incomplete per-type byte/media/profile/retention values. The approved fixture policy requires positive, negative and boundary coverage once each concrete matrix is specified. F21-13 and evidence-row completeness remain open where exact field-level privacy/export/retention dispositions and fixtures are still absent. This approval does not invent per-field values or change event schemas.


## AUTH-24 value-level matrix reconciliation

AUTH-24 §9.1 now records the effective 8×7 EvidenceType × EvidenceSourceType admission matrix: only launch + native_host is admitted, and only for execution.start_failed@1; every other pair is rejected under the current contract unless separately approved. §9.2 records the partial association rules; §9.3 confirms no Evidence attachment bytes/media are admitted under the current metadata-only storage boundary; §9.4–§9.6 leave per-type profiles, retention values and trust ReasonCode mappings unassigned. Evidence-related rows in this matrix may be marked closed only for these exact negative/positive admission facts; field-level privacy/export mapping and concrete future-value fixtures remain open. No Result source_type rules are transferred to Evidence.


## AUTH-24 approved Evidence retention reconciliation — 2026-12-11

The owner-approved RET-01..05 decisions in AUTH-24 §§8–9 and §15 are reflected here with a deliberately limited closure scope:

- `request`, `policy`, `authorization`, `launch`, `runtime`: Evidence metadata retained at least as long as referencing audit event(s), with no numeric duration inferred.
- `result`: Evidence metadata follows the associated Result lifecycle; the Result duration remains unresolved.
- `mock`: 30 days after the associated task reaches terminal state; cleanup-review candidate only.
- `import`: 90 days after import; cleanup-review candidate only.
- Expiry is not deletion. Reference checks are mandatory; any retained event, Result or other live-object reference blocks cleanup. Audit history remains append-only. `evidence.storage_ref=NULL` and no binary Evidence storage/cleanup is authorized.
- Backup/restore/legal hold/database reset/user clear remain unapproved; diagnostics, audit events, Result payloads, exports, authorization snapshots and imported packages retain separate lifecycle decisions.

Accordingly, F21-12 is partially closed for the approved Evidence metadata decisions, not fully closed. F21-13 remains open because field-level privacy classes, RedactionProfile assignments, UI/log/export visibility, broader lifecycle periods, deletion/reset semantics and version-specific fixtures are not complete. No automatic expiry/deletion behavior, schema change or runtime implementation is authorized.


## AUTH-24 Evidence association reconciliation — 2026-12-11

The event-level association rules in AUTH-24 §9.2.1 are reflected as partial closure only. `evidence.registered@1`, `evidence.digest_verified@1`, `evidence.source_untrusted@1`, `evidence.conflict_detected@1`, and `execution.start_failed@1` retain their distinct owning-event association requirements. The only explicitly admitted EvidenceType/source/event tuple remains `launch + native_host` for `execution.start_failed@1`.

Manifest `task_id`, `execution_attempt_id`, and `result_id` remain applicable references rather than universal requirements. Attempt ownership must be same-task; Result references must identify the corresponding Result and cannot cross task boundaries. The Mock Result no-attempt rule is not generalized to Evidence. Event-envelope associations do not implicitly populate or authorize manifest associations. No unspecified per-type tuple, cardinality, global/taskless scope, or multi-object sharing is accepted. F21-12 remains partial; F21-13 remains open for complete field-level privacy/export/logging/retention mapping and fixtures.


## F21-05 follow-up — WP12 precheck semantics (2026-12-11)

Source trace: `docs/M2.10.17-WP12-GIT-STATUS-EXECUTOR-SECURITY-DESIGN.md` §7.1 enumerates ten ordered checks for the Git Status pre-consumption path: authorized task/request/credential state; unchanged task revision and request/policy binding digests; valid unexpired single-use ISSUED token; exact token claim binding; current Settings/root identity; Git runtime signature/hash/version; ProcessSupervisor/Job Object readiness; global and executor enablement; complete output/time/environment limits; and duplicate attempt/idempotency absence.

The source provides procedural conditions, not stable machine IDs. It does not state that `failed_check` equals `reason_code`, nor define a reusable cross-executor check catalog. These ten prose conditions are therefore not approved enum values. The currently disabled execution switches make the enablement check fail under the present baseline, but do not establish a new field value.

F21-05 remains open: no free text; no inferred enum; no automatic mapping from the 11 event-scoped PR01-B ReasonCodes. Owner approval must define the `failed_check`/ `reason_code` relationship, stable identifier catalog and scope, and fixtures before Schema closure. No code or Schema implementation was started.


## F21-13 follow-up — precise privacy/export/logging/retention closure boundary (2026-12-11)

AUTH-23 §§3–9 and AUTH-20 §19 have now been reconciled against M2.7.3 §§10–11, M2.9.6 §4.4.1, AUTH-22 §7 and the owner-approved AUTH-24 RET-01..05 decisions.

Established: all 21 envelope fields and the AUTH-21 payload field families have a review baseline; prohibited secrets/raw material and minimization rules are source-backed; external export defaults to redacted, raw export requires explicit selection and notice, and no automatic upload is allowed; the existing `default_v1`/`strict_v1` profiles must be verified as actually applied; baseline log exclusions and nested-object structural prohibitions are recorded; Evidence metadata retention is closed only for the exact RET-01..05 subset.

Still open: P0–P3 are not production privacy classes; no complete event/version/field-to-profile map exists; export pseudonymization and key lifecycle, raw-export controls, UI/log visibility and rotation, non-Evidence retention durations, deletion/reset/backup/restore/legal-hold semantics, and version-specific privacy fixtures remain unapproved or incomplete. A field's persistence or P0/P1 review label does not grant unrestricted export or logging visibility.

F21-13 remains **PARTIAL / NOT CLOSED**. No new privacy enum, RedactionProfile, export behavior, retention period or deletion behavior is approved. No implementation is authorized.
