# WP01 PR01 — C05-F04 Read Outcome and Error Taxonomy Mapping Decision

- Status: **PROJECT-OWNER SEMANTIC MAPPING ADOPTED — EXACT APPLICATION ERROR IDENTIFIERS / OWNER CONTRACT MAPPING OPEN**
- Date: 2026-12-13
- PR: #102
- Decision authority: Project Owner, under standing instruction to proceed with recommended values
- Technical decision holder: M2.9.3 / TR-READ role (`bjw`, per project-owner role allocation); M2.9.6 retains ledger FAIL/UNVERIFIABLE ownership
- Independent reviewer: NOT APPOINTED
- Implementation authorization: NOT GRANTED

## 1. Decision boundary

The project owner adopts the semantic disposition matrix in §3. This is not represented as a personal technical approval by `bjw`. Existing contracts already distinguish valid absence, ledger integrity FAIL, and inability to complete proof (UNVERIFIABLE/UNAVAILABLE/INCOMPLETE). They also explicitly prohibit inventing global ReasonCodes or converting read failures to absence.

The current repository evidence does **not** define a complete set of stable Application-layer error identifiers or typed exceptions for TaskRevision exact-read failures. The existing Domain ReasonCode registry is event-scoped and describes domain/event reasons, not infrastructure read outcomes. The existing `DomainError` base class and `CanonicalizationFailure(code="JCS_INPUT_INVALID")` do not establish a read-side taxonomy. Therefore this decision does not assign any existing ReasonCode to these conditions and does not mint new identifiers.

## 2. Adopted principles

1. **Valid absence is narrow:** `None` / MISSING is permitted only for a fully completed authoritative lookup against an active, valid, stable snapshot, where the owning predicate defines absence as meaningful.
2. **Failure is not absence:** connection/read/page/snapshot failure, missing required reader, incomplete result, unsupported format, and invalidated UoW never become `None`, empty collections, zero matches, successful pagination termination, or MISSING.
3. **FAIL versus UNVERIFIABLE:** FAIL requires a positively established persisted integrity contradiction. UNVERIFIABLE means required proof could not be completed or interpreted. Neither may become PASS.
4. **UNAVAILABLE / INCOMPLETE / UNVERIFIABLE** remain operation-level dispositions already named in AUTH-31.2.3/31.2.4/31.2.7; they are not new ReasonCodes, Evidence statuses, event types, or persisted projection states.
5. **No retry permission is implied:** a disposition is not authorization to retry. Any retry policy must be explicitly owned; a new snapshot retry repeats the entire read set and discards all prior partial state.
6. **No Evidence status mutation:** these read outcomes do not directly write `Evidence.verification_status` or map Evidence to failed/rejected.

## 3. Adopted semantic mapping matrix

| Condition | Semantic disposition | Required behavior / boundary |
|---|---|---|
| Exact TaskRevision key absent after a complete valid exact lookup | Valid absence (`None`); predicate-specific MISSING only if defined | Never infer from TaskRecord/current_revision; no fallback |
| Exact row returned but `task_id` or `request_revision` contradicts requested key | Persisted identity/integrity contradiction; FAIL-closed | Do not return as a match; preserve evidence of contradiction |
| Stored ContractVersion/profile is unknown, unsupported, ambiguous, or not mapped | UNVERIFIABLE | Fail closed; never use Host defaults or aliases |
| Stored canonical payload is positively shown malformed/non-canonical or inconsistent with its persisted contract | FAIL-closed integrity contradiction | Do not repair/recanonicalize in place |
| Payload cannot be read/decoded due I/O, truncation, adapter error, or incomplete result | UNAVAILABLE / INCOMPLETE / UNVERIFIABLE according to owning boundary | Do not classify as corrupt merely because bytes could not be obtained |
| RO-UoW cannot be entered or required reader is unavailable/not enlisted | UNAVAILABLE or UNVERIFIABLE | No empty result; no partial verification |
| Snapshot cannot be established, is invalidated, or connection is lost | UNAVAILABLE / UNVERIFIABLE | Discard entire attempt read set; any approved retry starts a new UoW and repeats all reads |
| UoW closes before result consumption / repository used outside active UoW | Lifecycle contract violation; fail closed, normally UNVERIFIABLE at verification boundary | No lazy fetch or independent connection |
| Required binding fact is undefined, unresolved, ambiguous, or missing its authoritative reader | UNVERIFIABLE / incomplete required read | No inference, optional-by-default treatment, or projection fallback |
| Required authoritative records have positively contradictory associations | INVALID_ASSOCIATION where AUTH-31.2.3 defines it; otherwise owning explicit integrity disposition | Do not repair or search for another candidate |
| Ledger sequence/hash/group contradiction is positively established | M2.9.6 FAIL | Preserve FAIL versus UNVERIFIABLE distinction |
| Ledger integrity/profile/transaction proof cannot be completed | M2.9.6 UNVERIFIABLE | No MISSING or uniqueness classification |
| Complete valid ledger scan has zero exact event matches | AUTH-31.2.3 MISSING | Does not by itself prove Evidence failure |
| Complete valid scan has multiple exact event matches | AUTH-31.2.3 AMBIGUOUS_DUPLICATE | Integrity/uniqueness violation; do not select one |
| Scan stops before captured head | AUTH-31.2.3 INCOMPLETE | No authoritative lookup conclusion |
| Snapshot/database/read capability unavailable | AUTH-31.2.3 UNAVAILABLE | No authoritative lookup conclusion |

### FAIL versus UNVERIFIABLE qualification

The matrix does not collapse all malformed data into FAIL. FAIL is used only when the owning contract's checks positively establish a persisted contradiction (for example, exact identity mismatch, broken sequence/hash chain, or invalid transaction group). If the verifier cannot obtain or interpret the data sufficiently to establish that contradiction, the result remains UNVERIFIABLE/UNAVAILABLE/INCOMPLETE. Unsupported TaskRevision ContractVersion is UNVERIFIABLE under C-02; it is not silently interpreted as a current profile.

## 4. Existing taxonomy audit

Reviewed authoritative evidence:

- AUTH-31.2.3 defines operation-level event-resolution dispositions: `UNIQUE_CANDIDATE`, `MISSING`, `AMBIGUOUS_DUPLICATE`, `INCOMPLETE`, `UNAVAILABLE`, `UNVERIFIABLE`, and `INVALID_ASSOCIATION`.
- AUTH-31.2.4 §9 defines RO-UoW outcome mapping and explicitly says these are not global ReasonCodes or Evidence status values.
- AUTH-31.2.6 §9 owns ledger `FAIL` versus `UNVERIFIABLE` and gives condition-level classification.
- AUTH-31.2.7 §§9.1–9.4 defines valid absence, read failure is not absence, FAIL versus UNVERIFIABLE, and new-snapshot retry semantics.
- C-02 exact-revision candidate §7 explicitly defers exact public/internal error identifiers to the existing Domain/Application catalogue and does not invent them.
- `host/clea_host/domain/reason_codes.py` is a closed event-scoped registry. Its codes have owning domains and allowed event types; the registry's `retryable` metadata is false for current entries and does not authorize retry.
- `host/clea_host/domain/errors.py` contains generic `DomainError`, validation-specific exceptions, and `CanonicalizationFailure(code="JCS_INPUT_INVALID")`; it does not define the required TaskRevision/RO-UoW read-outcome exception taxonomy.

## 5. Required owner-authored closure

M2.9.3 / TR-READ owner must:
1. accept or revise the semantic matrix for TaskRevision, binding and RO-UoW reads;
2. map each outcome to an existing Domain/Application error type/identifier, or explicitly propose a new owner-scoped Application read error contract through the normal approval process;
3. define how underlying adapter exceptions are wrapped without losing the distinction between valid absence, persisted contradiction, unsupported contract, incomplete read, and unavailable snapshot;
4. specify which layer owns conversion from internal read errors to operation-level dispositions;
5. define retry eligibility separately from error classification, preserving the rule that retry always starts a new RO-UoW and repeats the full read set;
6. preserve AUTH-31.2.3 event-resolution dispositions and M2.9.6 ledger FAIL/UNVERIFIABLE semantics without reusing event ReasonCodes for infrastructure failures.

M2.9.6 owner remains authoritative for ledger-specific FAIL versus UNVERIFIABLE. Predicate/Evidence owner remains responsible for mapping valid absence and association outcomes to the approved Launch predicate. Independent review must verify the combined mapping.

## 6. Gate disposition

| Gate | Status |
|---|---|
| Project-owner semantic outcome matrix | ADOPTED |
| Existing operation-level dispositions preserved | ADOPTED |
| Existing event ReasonCodes reused for read failures | PROHIBITED |
| Exact Application error identifiers / typed exceptions | OPEN |
| M2.9.3 owner-authored mapping | OPEN |
| M2.9.6 ledger mapping conformance review | OPEN |
| Predicate/Evidence outcome mapping | OPEN |
| Independent review | NOT PERFORMED |
| TaskRevision implementation authorization | NOT GRANTED |

## 7. Explicit non-authorization

No ReasonCode, Evidence status, event type, persisted projection value, Domain exception, Application error identifier, retry policy, API, repository method, schema, migration, SQL, adapter, or runtime behavior is added or changed by this decision. No tests are run or claimed. No reviewer is appointed or contacted. No implementation, Executor activation, credential issuance, or process execution is authorized.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.
