# WP01 PR01-A — Identifiers, Value Objects, Clock and IdGenerator

- Work package: WP01 E1
- Slice: PR01-A
- Base: WP00 E1 accepted main
- Scope: introduce immutable shared primitive contracts only; do not migrate existing Host flows.

## Delivered

- Strongly typed opaque IDs for Task, Request, AuthorizationRequest, Challenge, Token, ExecutionAttempt, Result, Evidence, Event, Transaction, HostSession, Installation, RecoverySession, IdempotencyKey and PolicyEvaluation.
- TaskId keeps the existing Task Protocol 1.0 lexical rule; other opaque IDs enforce visible non-whitespace ASCII and a 1–128 byte bound.
- Immutable digest, UTC timestamp, integer-range and session-bound monotonic-deadline value objects.
- Clock and IdGenerator ports with SystemClock and SecureIdGenerator adapters.
- SecureIdGenerator creates Host-owned identifiers from 24 random bytes (192 bits) and returns the corresponding typed wrapper.
- Focused unit tests for type separation, immutability, boundary rejection, bool-not-int, timestamp strictness, and generated-ID uniqueness.

## Explicit non-goals

- No replacement of existing TaskStore or Native Messaging parsing.
- No TaskRequestFactory, Strict JSON, ReasonCode registry, State machine, Schema Registry or JCS implementation in this slice.
- No database, filesystem, registry, ACL, DPAPI, Native Host registration, token, attempt or process operation.
- No executor behavior or security switch changes.

## Acceptance for this slice

- Python 3.12 CI on Ubuntu and Windows Server 2022.
- New tests pass with existing Native Host test suite.
- Existing runtime behavior remains unchanged.
- All Executor and production credential switches remain disabled.

PR01-A is one incremental WP01 slice; it does not close WP01 E1. PR01-B through PR01-G and the independent WP01 exit review remain required.
