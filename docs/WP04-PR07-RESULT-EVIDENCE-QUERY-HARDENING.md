# WP04-PR07 — Result / Evidence Query Boundary Hardening

## Scope

- Validate Result-to-Task and Result-to-Execution-Attempt relationships before returning a Result.
- Reject missing or mismatched Evidence Task, Execution Attempt, and Result relationships, including dangling references caused by database corruption.
- Reject malformed or non-object stored Result payload JSON and padded identifiers.
- Report projection availability explicitly; missing projections return verification_state=unavailable and projection_available=false.
- Reject persisted positive execution_verified values rather than silently masking an unexpected assertion.
- Test read-only CREATE, INSERT, UPDATE, and DELETE rejection.
- Keep raw Evidence bytes and storage references out of query responses. Reads do not append audit events or mutate projections.

## Safety boundary

No Native Messaging wire message, extension capability, authorization, token issuance, execution attempt creation, executor, shell, or process execution is added. SQLite C1 migration work remains abandoned. Validation is Windows-only.

## Windows validation

Use the shared run-clea-validation.ps1 script with the focused query-service and Native Host Runtime test modules, then the full Windows test suite.
