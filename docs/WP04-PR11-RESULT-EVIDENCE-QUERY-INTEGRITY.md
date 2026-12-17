# WP04-PR11 — Result / Evidence Query Integrity Hardening

## Scope

Narrow audit-event candidate selection to the requested record identity when SQLite JSON1 is available, while preserving cross-task association detection and fail-closed behavior.

## Implementation

- Probe JSON1 at query time; supported SQLite builds without JSON1 retain the conservative full-scan fallback.
- Match record IDs across tasks, so target events with a foreign task scope remain visible to association checks.
- Retain malformed JSON rows from the record's own task so corruption there fails closed.
- Malformed JSON from unrelated tasks no longer blocks the requested query.
- Continue validating target events against registered schemas and lifecycle/projection rules.
- No writes, projection repair, schema migration, execution capability, or C1 work is introduced.

## Validation

Windows focused tests, full suite, and GitHub CI must pass before acceptance.
