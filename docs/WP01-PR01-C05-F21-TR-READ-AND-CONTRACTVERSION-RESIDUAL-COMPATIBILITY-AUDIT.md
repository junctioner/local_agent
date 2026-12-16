# WP01 PR01 — C05-F21 TR-READ and ContractVersion Residual Compatibility Audit

- Status: **DESIGN EVIDENCE AUDIT COMPLETE — APPLICATION READ-ERROR IDENTIFIERS AND CONTRACTVERSION REGISTRY COMPATIBILITY OPEN**
- Date: 2026-12-16
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Related: C05-F03, C05-F04, C05-F01, C-02 TR-READ, C-03 TaskRevision schema alignment, AUTH-31.2.9, AUTH-31.2.10, AUTH-31.2.7
- Change class: documentation-only residual compatibility audit
- Runtime code, DDL, migrations, adapters, tests: **NOT AUTHORIZED / NOT PERFORMED**
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive determination

This audit separates three decisions that must not be conflated:

1. The project-owner TR-READ exact-revision interface design is adopted.
2. The current admitted Launch Evidence predicate does not require TaskRevision or binding reads.
3. The repository does not currently provide a complete stable Application error-identifier registry for TaskRevision/RO-UoW read failures, and the existing runtime Domain types do not demonstrate acceptance of the adopted three-component ContractVersion key.

Accordingly:

- **C-02 interface design:** CLOSED at project-design level.
- **Launch TaskRevision/binding read-set:** CLOSED as NOT REQUIRED for the current admitted Launch predicate.
- **C05-F04 Application error identifier crosswalk:** OPEN / BLOCKED by missing authoritative identifiers.
- **C-03 logical field alignment:** CLOSED at project-design level.
- **F01 ContractVersion runtime validator/registry compatibility:** OPEN / NOT DEMONSTRATED.
- No implementation-readiness or implementation authorization is implied.

## 2. Exact-revision reader and Launch predicate scope

The adopted TR-READ candidate defines:

- `TaskRevisionReadRepository.get_revision(task_id, request_revision)`;
- exact composite lookup by `(task_id, request_revision)`;
- an immutable seven-field read record using existing M2.9.2 TaskRevision fields;
- `None` only for absence established by a complete read in an active valid snapshot;
- typed internal failure for contradictory identity, unsupported contract, corrupt payload, incomplete/unavailable read, invalid snapshot, or closed-UoW use;
- enlistment through the same active RO-UoW connection/snapshot;
- no current-revision, projection, newer-revision, legacy-row, or cache fallback.

This remains the general exact-revision Port design. It does not make that Port mandatory in every Evidence predicate.

AUTH-31.2.9 P-05 makes exact TaskRevision/binding reads conditional on an already-approved Launch predicate clause. AUTH-31.2.10 §3.1 resolves the current case: the admitted Launch association is based on task and execution-attempt identities; it does not require `request_revision`, `current_revision`, `request_digest`, or Policy Binding. The cross-owner decision register marks XCR-01 CLOSED.

Therefore the current Launch read set MUST NOT add TaskRevision or binding readers merely because those records or ports exist. A future Launch clause may add them only after it identifies the authoritative source, exact comparison, same-snapshot rule, and failure disposition.

## 3. Application read-error identifier crosswalk — evidence result

### 3.1 Existing runtime evidence

The inspected default-branch source contains:

- `host/clea_host/domain/errors.py`: generic `DomainError`, domain validation exceptions, and `CanonicalizationFailure(code="JCS_INPUT_INVALID")`. No TaskRevision or RO-UoW read-side exception taxonomy is defined there.
- `host/clea_host/domain/reason_codes.py`: a closed event-scoped ReasonCode registry. Each entry has an owning domain and allowed event types; the registry is not a general infrastructure-read error catalogue.
- `host/clea_host/domain/value_objects.py`: digest, timestamp, integer, and schema-field-path value objects; no read-error identifier registry.
- M2.9.3 §4.4: lists stable domain error types and requires Infrastructure/Application translation of underlying exceptions.
- M2.9.3 §8: defines the Host error envelope shape `ApplicationError(code, safe_message, retryable=False)`, but the reviewed contract does not enumerate stable identifiers for TaskRevision/RO-UoW read outcomes.

### 3.2 Non-mappings explicitly rejected

The following are not valid substitutions:

| Existing item | Why it cannot represent a generic read outcome |
|---|---|
| `JCS_INPUT_INVALID` | Describes invalid canonicalization input, not storage/read failure or unsupported persisted contract |
| Event-scoped ReasonCodes | Their event ownership and allowed-event constraints prohibit repurposing them as infrastructure error identifiers |
| Generic `DomainError` | Provides a type boundary but no stable read-specific identifier or disposition |
| Generic `ApplicationError` envelope | Defines output shape, not an authoritative identifier catalogue |
| SQLite exception names/messages | Adapter-specific, unstable, and may expose implementation details; not transport identifiers |

### 3.3 Required closure

No stable identifier is assigned by this audit. Before implementation, the responsible Application/M2.9.3 authority must either:

1. identify existing, documented Application error identifiers whose semantics exactly cover each read outcome; or
2. submit a separately reviewed, owner-authorized Application read-error catalogue amendment.

The crosswalk must distinguish at least:
- valid exact-key absence;
- persisted identity/integrity contradiction;
- unsupported or ambiguous persisted ContractVersion;
- incomplete/interrupted read;
- unavailable connection/reader/snapshot;
- invalidated snapshot;
- UoW lifecycle misuse.

Retry eligibility must remain separate from classification. No error identifier may itself authorize retry. A retry, if separately authorized, starts a new RO-UoW and repeats the complete read set.

Until this is resolved, the Application mapping is a design blocker. Do not invent identifiers, reuse event ReasonCodes, or collapse all failures into a single code while claiming semantic distinction has been preserved.

## 4. F01 / C-03 ContractVersion compatibility — source evidence result

The adopted project design uses the exact opaque registry key:

`task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

It selects the complete tuple:
- Task Protocol schema: `task-schema/1.0`;
- canonicalization profile: `rfc8785/1`;
- TaskRevision digest profile: `clea-task-revision-jcs-sha256-v1`.

The key must be resolved by exact registry lookup; aliases, loose parsing, and current-default fallback are prohibited.

The inspected default-branch runtime evidence does not demonstrate compatibility:

- `host/clea_host/domain/value_objects.py` contains no `ContractVersion` value object or composite-version validator.
- `host/clea_host/domain/identifiers.py` defines generic opaque IDs and TaskId validation, not ContractVersion parsing or registry resolution.
- `host/clea_host/domain/task.py` stores `TaskRequest.canonicalization_version` as a non-empty string; this is not validation of the persisted three-component ContractVersion.
- The inspected Domain package contains no TaskRevision type implementing the proposed exact three-part registry resolution.

This establishes **NOT DEMONSTRATED**, not proof that no validator exists anywhere in every branch or external artifact. The current inspected runtime surface is insufficient to claim the adopted key is accepted by an authoritative ContractVersion validator/registry.

### Required closure

Before implementation:
1. locate and identify the authoritative ContractVersion validator/registry, if one exists;
2. verify that the exact adopted key is accepted without normalization or aliasing;
3. verify that unknown, partial, legacy, and malformed keys fail closed;
4. verify one-to-one resolution to the exact three envelope members;
5. if no suitable validator/registry exists, resolve the required design amendment before implementation authorization.

No code change or new parser is proposed by this audit.

## 5. Consolidated residual gate

| Item | Determination | Status |
|---|---|---|
| Exact TaskRevision read Port design | Adopted project design baseline | CLOSED — DESIGN |
| Current Launch TaskRevision/binding read-set | Not required under current admitted predicate | CLOSED — XCR-01 |
| Read failure semantic distinctions | Adopted by C05-F04 | CLOSED — SEMANTICS |
| Stable Application read-error identifiers | No suitable authoritative crosswalk found | OPEN / BLOCKED |
| Three-component ContractVersion value | Adopted project design baseline | CLOSED — DESIGN |
| Runtime ContractVersion validator compatibility | Not demonstrated by inspected source | OPEN |
| Adapter / SQLite snapshot evidence | Future implementation evidence | NOT AVAILABLE |
| Implementation authorization | Not granted | NOT GRANTED |

## 6. Safety and non-authorization

This audit does not:
- create or approve new Application error identifiers;
- add Domain exceptions, ReasonCodes, Protocol methods, DTO fields, or schema fields;
- make TaskRevision/binding reads mandatory for Launch Evidence;
- change the approved Launch predicate;
- modify runtime code, DDL, migrations, adapters, or tests;
- claim ContractVersion runtime compatibility or adapter conformance;
- authorize implementation, Executor activation, production credential issuance, or real process execution.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 7. Addendum — expanded branch inventory and version-authority reconciliation

Date: 2026-12-16

This addendum records a second, branch-scoped source census using the GitHub Contents/Git Trees API. It refines the earlier limited path inspection; it does not convert absence from the inspected tree into a claim about external artifacts or other branches.

### 7.1 Application error mapping inventory

The complete `host/clea_host/application` directory on this design branch contains only:
- `__init__.py`;
- `task_request_factory.py`.

There is no checked-in `application/errors.py`, `application/error_mapping.py`, or `application/contract_mapping.py` in that directory at this branch revision.

The existing `TaskValidationError` in `task_request_factory.py` does expose stable validation codes for untrusted Task Protocol intake (for example, task shape, identifier, type, executor, timeout, and JSON validation failures). Those codes belong to request construction/validation. They do not classify exact TaskRevision reads, RO-UoW lifecycle failures, snapshot availability, persisted identity contradictions, or unsupported persisted ContractVersion values. They therefore cannot be reused as the C05-F04 read-error crosswalk without an authoritative semantic mapping.

The complete `host/clea_host/domain` directory at this branch revision contains:
`__init__.py`, `enums.py`, `errors.py`, `identifiers.py`, `immutable_json.py`, `reason_codes.py`, `states.py`, `task.py`, and `value_objects.py`.
The inspected `errors.py` remains limited to generic/domain-validation errors and `CanonicalizationFailure(code="JCS_INPUT_INVALID")`; the inspected `value_objects.py` and `identifiers.py` do not define ContractVersion.

**Refined determination:** the branch's checked-in Application/Domain implementation surface has no authoritative read-error mapping module or TaskRevision/RO-UoW read taxonomy. C05-F04 remains OPEN / BLOCKED pending an owner-authored mapping or separately authorized catalogue amendment. No identifiers are proposed by this addendum.

### 7.2 ContractVersion authority reconciliation

The source documents distinguish three separate facts:

1. M2.10.6 §4.4 calls ContractVersion a controlled/fixed-format string and gives `task-schema/1.0+canonical-json/1` as an example. M2.10.6 §2 explicitly describes its directory layout as a target structure, not proof that the modules exist in the current repository.
2. AUTH-16 §2's owner-approved version taxonomy enumerates EventSchemaVersion, SchemaVersion, PolicyVersion, TemplateVersion, RendererVersion, ResolverVersion, AuthorizationFlowVersion, CanonicalizationVersion, and HostVersion. It does not define a TaskRevision three-component ContractVersion grammar or a validator/registry for it. AUTH-16 §1 and §8 also state that synchronization into M2.10.6 and PR01-A remains pending.
3. C05-F01 proposes the exact three-component TaskRevision selector `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`, explicitly extending the earlier illustrative two-component example and requiring a dedicated exact-match registry. This is a project-owner design baseline, not evidence that such a registry has been implemented or owner-approved at the technical clause level.

The branch's checked-in Application and Domain inventories contain no ContractVersion validator, parser, registry, or TaskRevision contract-mapping module. The M2.10.6 example and AUTH-16 typed-version taxonomy must not be treated as an implementation of the C05-F01 three-component selector.

**Refined determination:** F01 compatibility remains OPEN / NOT DEMONSTRATED. The required design closure is to identify or authorize the exact owner-controlled ContractVersion grammar/registry and reconcile its normative definition across C05-F01, C-01/C-03, M2.9.2/M2.9.3, M2.10.6, AUTH-16/AUTH-17, and PR01-A before implementation. Do not silently interpret the earlier two-component examples as aliases or accepted legacy mappings.

### 7.3 Updated residual status

| Item | Updated evidence | Status |
|---|---|---|
| C05-F04 stable read-error identifiers | Full checked-in Application/Domain directory inventory; intake validation codes are not read-error codes | OPEN / BLOCKED |
| F01 three-component ContractVersion runtime compatibility | No implementation in inspected Application/Domain tree; normative version-document synchronization remains pending | OPEN / NOT DEMONSTRATED |
| F01 cross-document grammar authority | C05-F01 proposal extends earlier illustrative two-component examples; exact owner-controlled registry contract still requires reconciliation | OPEN |
| Implementation authorization | No change | NOT GRANTED |

No runtime code, DDL, migration, adapter, test, credential, or Executor state was changed by this addendum. `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 8. C05-F04 closure addendum — Application read-error identifiers
Date: 2026-12-16

The earlier F21 determination that C05-F04 stable Application read-error identifiers were OPEN / BLOCKED is superseded by the project design decision in `docs/WP01-PR01-C05-F04-APPLICATION-READ-ERROR-CATALOGUE-AND-CONSUMER-SEMANTICS.md`.

The selected seven-code catalogue is:
`TASK_REVISION_READ_IDENTITY_CONFLICT`,
`TASK_REVISION_READ_CONTRACT_UNSUPPORTED`,
`TASK_REVISION_READ_PAYLOAD_CORRUPT`,
`TASK_REVISION_READ_INCOMPLETE`,
`TASK_REVISION_READ_UNAVAILABLE`,
`TASK_REVISION_READ_SNAPSHOT_INVALID`,
`TASK_REVISION_READ_UOW_CLOSED`.

It maps typed internal failures through the existing ApplicationError envelope, keeps valid exact-key absence as `None`, and defines safe messages and retryability. Event-scoped ReasonCodes, `JCS_INPUT_INVALID`, generic DomainError and raw SQLite exceptions remain rejected as substitutions.

**Updated status:** C05-F04 Application read-error identifier and consumer-semantics design: CLOSED — DESIGN. Runtime mapping, exception implementation and tests: NOT YET IMPLEMENTED / REQUIRED ENGINEERING EVIDENCE.

F01 three-component ContractVersion registry/grammar compatibility remains OPEN and is not affected by this addendum. No runtime code, DDL, migration, adapter, test, credential or Executor state was changed.


## 9. C-03 / F01 ContractVersion registry design closure — 2026-12-16

**Status: F01 CLOSED — DESIGN; runtime compatibility NOT DEMONSTRATED.**

Authoritative decision: `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`. The generic ContractVersion is a lexical-only controlled string. TaskRevision uses an immutable Application-level exact-key registry with one initial v1 descriptor. The exact selector maps to the Task Protocol schema, canonicalization profile and digest profile as a single tuple. No split parsing, aliases, normalization, inferred defaults or historical remapping are allowed. Two-part values and the illustrative `canonical-json/1` example remain unsupported.

The existing C-02 error `TASK_REVISION_READ_CONTRACT_UNSUPPORTED` handles an unsupported persisted selector. C-02 valid absence semantics are unchanged. Registry implementation, golden vectors, exact-version tests and adapter evidence remain implementation acceptance work.
