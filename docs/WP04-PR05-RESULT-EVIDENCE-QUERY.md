# WP04-PR05 — Read-only Result and Evidence Query

## Status

Implementation committed for Windows validation. Acceptance remains pending until targeted tests, the full Windows suite, and matching GitHub Windows CI pass.

## Scope and boundaries

- Adds an application query service for registered Result and Evidence records.
- Uses the existing SQLite read-only Unit of Work factory; query methods cannot commit or mutate.
- Exposes internal runtime methods only. No Native Messaging v1 message type, capability, or payload is added.
- Result payload is returned as parsed JSON with its immutable digest and projection verification state.
- Evidence queries return metadata only. Raw evidence bytes and storage references are not returned.
- Every result explicitly reports execution_verified=false and execution_enabled=false.
- Evidence reads validate the stored Task / Execution Attempt / Result relationship chain.
- Optional task_id, execution_attempt_id, and result_id filters are exact scope constraints; mismatches fail closed.
- Missing records return found=false; scope mismatches raise a query error.
- Reads do not append audit events, update projections, or change verification state.
- Digest verification remains a separate audited operation and does not establish execution verification.
- No authorization, token issuance, attempt creation, executor, shell, or process execution is introduced.

## Windows validation

\`\`\`powershell
py -3.12 -m unittest tests.test_wp04_result_evidence_query_service tests.test_wp04_native_host_task_intake_runtime -v
py -3.12 -m unittest discover -s tests -p "test_*.py" -v *> .\\artifacts\\unittest-wp04-result-evidence-query.log
Get-Content .\\artifacts\\unittest-wp04-result-evidence-query.log -Tail 30
\`\`\`
