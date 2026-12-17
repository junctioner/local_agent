# WP04-PR11 — Result / Evidence Query Integrity Hardening

## Scope

Narrow audit-event candidates to the requested record identity when SQLite JSON1 is available, preserving cross-task association detection and fail-closed behavior.

## Implementation

- Probe JSON1 per query; SQLite 3.37+ builds without JSON1 retain the conservative full-scan fallback.
- With JSON1, match record IDs across tasks so a matching event with a foreign task scope remains visible to existing association checks.
- Retain malformed JSON events from the record's own task so corruption there fails closed.
- Malformed JSON from unrelated tasks no longer blocks the requested query.
- Continue validating selected target events against the registered schema and lifecycle/projection rules.
- No writes, projection repair, schema migration, execution capability, or C1 work is introduced.

## Validation

Windows focused tests, full suite, and GitHub CI must pass before acceptance.
