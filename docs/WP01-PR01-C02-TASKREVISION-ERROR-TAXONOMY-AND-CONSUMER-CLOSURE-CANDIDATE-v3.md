# WP01 PR01 C-02 — TaskRevision Read Error Taxonomy and Consumer Closure Candidate v3

- Status: AUTHOR-SIDE CONSOLIDATED CANDIDATE; NOT M2.9.3 TECHNICAL-OWNER-ADOPTED; NOT IMPLEMENTATION-AUTHORIZED
- Branch: `design/clea-v1-b01-ddl`
- Inputs: M2.9.3 §§6.1, 7.1–7.2, 11; C-02 exact-read Port/UoW candidate v3; C-02 error taxonomy audit v2; consumer predicate/read-set audit v1; WP06 M2.10.11 §§2.1, 5.1–5.3, 12.
- Purpose: propose a closed Application-level error vocabulary and explicit consumer outcome map without reusing DomainError, event ReasonCodes, or M2.9.6 verification dispositions as interchangeable identifiers.

## 1. Controlling distinctions

M2.9.3 currently defines only the generic Application result shape:

```python
@dataclass(frozen=True, slots=True)
class ApplicationError:
    code: str
    safe_message: str
    retryable: bool = False
```

It does not currently define TaskRevision read error identifiers. The Domain error hierarchy and closed event-scoped ReasonCode registry are not generic Infrastructure/Application read-error catalogues. M2.9.6 `PASS | FAIL | UNVERIFIABLE` are integrity-verification dispositions, not Application error codes.

This candidate therefore proposes a small, closed Application error vocabulary to be adopted in M2.9.3. It does not claim these identifiers already exist.

## 2. Proposed closed Application error identifiers

| Proposed stable code | Exact condition | M2.9.6 / semantic disposition | Retryable |
|---|---|---|---:|
| `TASK_REVISION_READ_UNAVAILABLE` | SQLite/connection/transaction/snapshot cannot complete or snapshot validity cannot be established | UNVERIFIABLE / UNAVAILABLE | false |
| `TASK_REVISION_READ_INCOMPLETE` | Required read capability not defined/executed; required read-set member missing without enough evidence to establish an integrity contradiction; result/row cannot be completely inspected | UNVERIFIABLE / INCOMPLETE | false |
| `TASK_REVISION_VERSION_UNSUPPORTED` | Persisted selector is unknown, partial, ambiguous, case-mutated, or maps to no supported complete ContractVersion | UNVERIFIABLE / UNSUPPORTED | false |
| `TASK_REVISION_CONTENT_UNVERIFIABLE` | Required canonical TEXT decode/byte-round-trip proof or supported digest profile implementation is unavailable or cannot complete, without a proven contradictory byte value | UNVERIFIABLE / INCOMPLETE | false |
| `TASK_REVISION_ASSOCIATION_BROKEN` | A complete valid snapshot positively establishes that an authoritative Task/current_revision or other owner-defined mandatory association points to no exact revision or to a mismatching identity | FAIL / integrity contradiction | false |
| `TASK_REVISION_INTEGRITY_FAILED` | A complete supported verification positively establishes malformed persisted invariant, non-TEXT storage where TEXT is required, exact byte mismatch, digest mismatch, duplicate row against an authoritative unique key, or other persisted identity/content contradiction | FAIL / integrity contradiction | false |

The codes above are proposed additions to the M2.9.3 Application contract only. They are not ReasonCodes, Domain exceptions, database status values, or transport protocol codes.

### 2.1 Safe-message contract

Each code maps to one fixed, non-sensitive safe message owned by M2.9.3. The message may state that the TaskRevision could not be read, is unsupported, cannot be verified, or failed an integrity check. It must not include SQL, SQLite exception text, database paths, raw payload, canonical JSON, digest input bytes, tokens, secrets, or user file paths.

Infrastructure preserves the original exception only in an internal chained diagnostic/log record with correlation identifiers and redaction. Transport receives only the stable Application error code and safe message under the existing error envelope mapping.

### 2.2 No automatic retry

All proposed codes set `retryable=False`. The flag is descriptive metadata and does not itself schedule or authorize a retry. No automatic read retry is permitted under the current contracts.

If a future transaction policy explicitly authorizes a particular transient class, it must define a separate bounded policy. A retry must exit the failed UoW, create a new UoW and snapshot, and repeat the entire predicate read-set. No facts from different snapshots may be combined.

## 3. Deterministic classification rules

Classification follows evidence strength, not exception-name heuristics:

1. **Unavailable**: the query/snapshot did not complete or the active snapshot cannot be trusted. Do not infer absence.
2. **Incomplete**: the required Port/read-set was not fully executed, or required evidence cannot be obtained. Do not infer absence or contradiction.
3. **Unsupported**: exact stored selector does not resolve to a supported complete ContractVersion. Fail closed; do not fall back.
4. **Content unverifiable**: required canonical bytes or digest cannot be proven because the adapter/profile/proof is unavailable. Do not call this a digest mismatch.
5. **Association broken**: only when a complete valid snapshot establishes a required owner-defined association contradiction.
6. **Integrity failed**: only when all relevant inputs/profile/adapter stages completed and positively established a persisted invariant contradiction.

Specific boundary cases:

- Successful exact query + zero rows returns Repository `None`; it is not itself an Application error.
- A Task row whose current_revision points to a missing exact TaskRevision is ASSOCIATION_BROKEN only when the complete valid snapshot proves the condition.
- A missing PolicyEvaluation/other binding fact is INCOMPLETE until its owning predicate and authoritative reader establish whether it is optional, missing, or contradictory.
- Unsupported ContractVersion is not a digest mismatch.
- TEXT decode failure is CONTENT_UNVERIFIABLE unless separate evidence proves stored bytes violate an invariant.
- A directly observed non-TEXT SQLite storage class violates the required storage invariant and maps to INTEGRITY_FAILED.
- Digest mismatch maps to INTEGRITY_FAILED only after ContractVersion resolution, canonical byte proof, and correct C-01 digest recomputation all succeeded.
- A Phase A to Phase B change of current revision or request digest is a stale-input/business revalidation result, not by itself database corruption. The owning WP05/WP06 service must abort the stale operation using its existing business outcome/ReasonCode contract; do not map it to TASK_REVISION_INTEGRITY_FAILED.

## 4. Consumer closure matrix

| Consumer / path | Required reads and predicate | UoW / snapshot | Absence and mismatch semantics |
|---|---|---|---|
| WP05 PolicyEvaluation Phase A | Task anchor/current_revision; exact TaskRevision; Task Projection; validate current RECEIVED state; exact revision identity and request_digest association | One RO-UoW snapshot for all database facts; close before external Catalog/Settings/ResourceResolver work | Task absent follows WP05's Task-not-found semantics. Task exists but its current_revision target is absent/mismatched in a complete snapshot -> ASSOCIATION_BROKEN. Incomplete snapshot/read -> READ_INCOMPLETE or READ_UNAVAILABLE. |
| WP05 PolicyEvaluation Phase B | Re-read Task anchor, exact TaskRevision and Task Projection; compare current revision, digest and immutable inputs with Phase A calculation; revalidate external Catalog/Settings/Resource facts per WP05 | One new Write UoW; all DB reads and writes share the same connection/transaction | A valid changed revision/digest is stale input and must abort/re-evaluate under WP05's owning business contract; it is not an integrity failure. Required read unavailable/incomplete fails closed. |
| WP06 Authorization admission | Task/current_revision; exact TaskRevision; Task Projection; eligible PolicyEvaluation; policy/resource/settings/catalog/executor facts; production-disabled gate | Actual admission Write UoW; all database-owned facts re-read in the same transaction; no Phase A snapshot reuse | Task revision/digest mismatch with a valid current state -> existing AUTHORIZATION_TASK_STALE / not eligible path, not digest-integrity failure. A positively broken persisted Task-to-TaskRevision association -> ASSOCIATION_BROKEN. No authorization write on incomplete/unavailable facts. Production credential issuance remains disabled. |
| WP04 TaskIntake / F02 duplicate detection | Existing TaskId-prefix scan and complete duplicate predicate | Existing Write UoW after BEGIN IMMEDIATE; not this exact-read Port | Preserve F02's exact duplicate predicate and uniqueness behavior. Do not replace its scan with one exact revision lookup. |
| WP04 task_get / task_result_get | Existing TaskView / Result / LegacyResult read contracts | Existing owning query/UoW | Not TaskRevision consumers. Do not silently add latest-revision or payload reads. |
| WP08 startup recovery | Bounded cross-table recovery/integrity read-set | Separate WP08 recovery consistency contract | Do not implement recovery by repeatedly calling business exact-read and assuming whole-database integrity. Preserve PASS/FAIL/UNVERIFIABLE evidence boundary. |

## 5. WP06 PolicyEvaluation authority gap

M2.10.11 §2.1 assigns PolicyEvaluation/risk/resource-scope authority to Host PolicyEvaluationService. §5.1 requires a still-eligible `allow_candidate`, but the currently inspected M2.9.3 ProjectionReadRepository does not expose a PolicyEvaluation read capability or identify an authoritative persisted event-query method for WP06 admission.

This candidate does not invent a PolicyEvaluation table, projection, Repository, or query API. To close the consumer contract, the WP05/WP06 technical owners must specify one of:

1. the exact existing authoritative EventStore query/read capability, including identity, event set, causal association and same-Write-UoW snapshot; or
2. a formally adopted projection/reader design with explicit ownership, rebuild semantics, event provenance and schema impact.

Until this is specified, WP06 admission is blocked as READ_INCOMPLETE. No AuthorizationRequest may be committed based on an unverified or client-supplied `allow_candidate`.

## 6. Binding read-set boundary

For each additional WP05/WP06 predicate fact, the owning contract must name:

- authoritative aggregate/entity and exact identity key;
- owning Application service and existing/approved read capability;
- exact fields required;
- association predicate and expected cardinality;
- same-UoW/snapshot rule;
- absence semantics;
- stable Application/Domain outcome.

No generic BindingRepository, inferred foreign key, new TaskRevision column, binding digest, or schema relation is introduced by this candidate.

## 7. Required M2.9.3 contract amendment

The M2.9.3 technical owner should adopt or revise the following together, not piecemeal:

1. the six-code Application error vocabulary in §2, or an owner-defined equivalent closed set;
2. safe-message and redacted diagnostic boundary;
3. exact Infrastructure exception-to-Application mapping;
4. the distinction between Repository `None`, valid optional absence, broken required association, and unavailable/incomplete proof;
5. retry=false default and whole-read-set/new-snapshot rule;
6. dual-UoW TaskRevision read Port candidate v3;
7. WP05 Phase A/Phase B and WP06 admission read-set contracts;
8. explicit PolicyEvaluation authoritative read source for WP06.

No event ReasonCode is added or repurposed here. WP06's existing `AUTHORIZATION_TASK_STALE`, `AUTHORIZATION_NOT_ELIGIBLE`, and other event-scoped ReasonCodes remain governed by the WP01 ReasonCode Registry and their owning event contracts.

## 8. Acceptance tests after adoption and implementation authorization

- each proposed code maps from the exact specified condition and has retryable=false;
- no SQLite exception text, SQL, database path, payload, digest input or secret leaks to Transport;
- exact zero-row lookup returns None only after a completed valid snapshot;
- Task/current_revision pointing to missing exact revision maps to ASSOCIATION_BROKEN only with complete evidence;
- unsupported ContractVersion maps to VERSION_UNSUPPORTED, never digest mismatch;
- unavailable adapter/byte proof maps to CONTENT_UNVERIFIABLE, never INTEGRITY_FAILED;
- proven byte/digest/identity contradiction maps to INTEGRITY_FAILED;
- WP05 Phase A reads Task/TaskRevision/Projection on one RO connection/snapshot;
- WP05 Phase B re-reads all mutable DB facts in one Write UoW and rejects stale Phase A inputs;
- WP06 admission reads Task/TaskRevision/Projection/PolicyEvaluation from authoritative sources in the same Write UoW;
- missing PolicyEvaluation reader blocks admission and is not replaced by client input;
- F02 duplicate scan remains in its existing BEGIN IMMEDIATE Write UoW;
- no automatic retry or cross-snapshot read-set mixing;
- WP08 recovery remains a separate complete-recovery verification path.

No tests have been run or are claimed by this candidate.

## 9. Status and blockers

- Error semantics and candidate identifiers: **specified at author-candidate level**.
- M2.9.3 technical-owner adoption: **PENDING**.
- WP05 consumer sequence: **specified at candidate level; owning contract confirmation pending**.
- WP06 PolicyEvaluation authoritative read source: **OPEN / BLOCKING**.
- Predicate-to-reference/read-capability/association matrix: **OPEN / BLOCKING**.
- C-02: **OPEN** until the M2.9.3/WP05/WP06 owners adopt the contracts and the unresolved reader/binding facts are closed.
- F05 byte-round-trip evidence: **OPEN**.
- C-03 schema alignment: **OPEN**.
- Formal independent review: **PENDING**.
- Runtime code, DDL, migration and tests: **NOT AUTHORIZED**.
- TaskRevision implementation authorization: **NOT GRANTED**.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
