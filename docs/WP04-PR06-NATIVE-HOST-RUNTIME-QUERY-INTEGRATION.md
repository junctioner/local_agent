# WP04-PR06 — Native Host Runtime Query Integration

## Status

Implementation committed for Windows validation. Acceptance remains pending until focused tests, the full Windows suite, and matching GitHub Windows CI pass.

## Scope

- Adds integration coverage for the internal Native Host Runtime `get_result` and `get_evidence` methods.
- Exercises the full path from task intake and Host-owned registration to read-only query.
- Confirms Result queries return the registered payload and immutable digest.
- Confirms Evidence queries return metadata only and do not expose raw bytes or storage references.
- Confirms missing records return `found=false`.
- Confirms invalid identifiers and mismatched association scopes fail closed.
- Confirms read operations do not append audit events.
- Confirms query responses never set `execution_verified` or `execution_enabled` to true.

## Security boundary

- Query methods remain internal Runtime methods; no Native Messaging wire message, capability, or payload is added.
- Query service continues to use the SQLite read-only Unit of Work factory.
- No authorization, token issuance, execution attempt creation, executor, shell, or process execution is introduced.
- SQLite C1 migration work remains abandoned; the current fresh-install schema is unchanged.

## Windows validation

Run the focused Runtime and query-service tests first, then the complete Windows test suite. The PowerShell validation script is supplied separately for this change.
