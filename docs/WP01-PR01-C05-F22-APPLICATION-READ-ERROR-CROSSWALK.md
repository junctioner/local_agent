# WP01 PR01 — Application Read-Side Error Identifier Crosswalk

- Status: **PROJECT-OWNER DESIGN DIRECTION — APPLICATION-SCOPED CROSSWALK**
- Date: 2026-12-14
- Related: C-02 TR-READ; C05-F04; AUTH-31.2.3; AUTH-31.2.4; AUTH-31.2.6; AUTH-31.2.7
- Scope: internal Domain/Application read-side errors for TaskRevision and RO-UoW; not a transport protocol or event ReasonCode registry.
- Implementation: not authorized by this document.

## 1. Decision

Use a closed Application-layer error identifier set for read-side failures. Do not reuse the event-scoped Domain ReasonCode registry. Do not create new Evidence statuses, event types, persisted projection states, or Native Messaging transport codes.

A valid exact TaskRevision absence remains the `None` result of a completed authoritative lookup in an active valid snapshot. It is not an exception. Read failure is never absence.

## 2. Identifier crosswalk

| Internal Application error code | Trigger condition | Semantic disposition | Retry default |
|---|---|---|---|
| `TASK_REVISION_IDENTITY_MISMATCH` | Returned row identity differs from requested `(task_id, request_revision)` | FAIL / INVALID_ASSOCIATION, according to owning predicate | No |
| `TASK_REVISION_CONTRACT_UNSUPPORTED` | Persisted complete ContractVersion is unknown, unsupported or unmapped | UNVERIFIABLE | No |
| `TASK_REVISION_PAYLOAD_INVALID` | Payload is positively shown invalid/non-canonical under a supported persisted contract | FAIL | No |
| `READ_UOW_UNAVAILABLE` | Connection, UoW entry or required read capability is unavailable | UNAVAILABLE | No |
| `READ_UOW_INVALIDATED` | Connection/read transaction/snapshot loses validity during the attempt | UNAVAILABLE / UNVERIFIABLE | No |
| `READ_SET_INCOMPLETE` | A required reader, page, association or proof is absent/incomplete | INCOMPLETE / UNVERIFIABLE | No |
| `READ_UOW_LIFECYCLE_VIOLATION` | Repository is used outside its owning active UoW, or a forbidden nested/escaped context is detected | UNVERIFIABLE; integrity incident if escape is positively established | No |
| `READ_ADAPTER_FAILURE` | Adapter failure cannot be classified more specifically | UNAVAILABLE / UNVERIFIABLE | No |

The semantic disposition is still owned by the relevant predicate and ledger contract. In particular, M2.9.6 owns ledger FAIL versus UNVERIFIABLE; AUTH-31.2.3 owns event-resolution dispositions; the Application layer must preserve those distinctions.

## 3. Exception boundary

1. Infrastructure catches SQLite/adapter exceptions and converts them to an internal typed read failure without exposing SQL, filesystem paths, raw exception text, payloads or credentials.
2. Application maps the typed failure to the stable identifier above and the operation-level disposition.
3. Transport, if later exposed, maps only an approved safe Application result to an existing transport error contract. This document adds no transport code.
4. A positively established persisted contradiction is not downgraded to an adapter failure. Failure to obtain sufficient data to establish a contradiction is not upgraded to FAIL.

The identifiers are stable internal Application codes. They are not Domain ReasonCodes and must not be inserted into event payloads or persisted as Evidence verification status.

## 4. Retry policy

Automatic retry is disabled by default. Error classification does not grant retry permission.

If a later owner-defined caller policy explicitly permits a retry for a known transient infrastructure condition:
- terminate and close the previous RO-UoW;
- discard all records, pages, head values, cursors, candidates and integrity results;
- create a new RO-UoW and establish a new snapshot;
- repeat the complete read set from the beginning;
- never resume a page or reuse an object from the failed attempt.

A retry failure returns its own classified error. There is no unbounded retry loop and no retry while retaining the previous snapshot.

## 5. Acceptance criteria

- [x] Valid exact absence is represented only by `None` after a complete valid lookup.
- [x] Read failures cannot become absence, empty pages, zero matches or PASS.
- [x] Event ReasonCodes are not reused for infrastructure read failures.
- [x] Application errors remain separate from Evidence statuses and transport codes.
- [x] FAIL and UNVERIFIABLE remain distinct.
- [x] Retry is not implied by error classification; default is no automatic retry.
- [ ] Implement typed exceptions and Application mapping when implementation is separately authorized.
- [ ] Verify all mapped outcomes against the concrete adapters and predicate integration tests.

## 6. Non-authorization

No source code, Domain ReasonCode, public transport code, schema, migration, repository method, retry loop, adapter or runtime behavior is added by this document. No tests or database operations are claimed. `execution_enabled=false`; all Executors remain disabled.
