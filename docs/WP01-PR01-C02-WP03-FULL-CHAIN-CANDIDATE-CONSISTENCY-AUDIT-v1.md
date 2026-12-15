# WP01 PR01 C-02 — WP03 Full-Chain Verification Candidate Consistency Audit v1

- Status: AUTHOR-SIDE CONSISTENCY AUDIT; **NO ADOPTION; NO IMPLEMENTATION AUTHORIZATION**
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Scope: compare the Global Audit Chain Complete Verification Candidate v1 against the authoritative M2.10.8 WP03 design, M2.9.3 Host Layering and Interface Contracts, and M2.9.6 EventStore/Transaction Coordinator design.
- Decision boundary: this report does not amend the source designs, owner adoption record, schema, runtime, or test suite.
- Safety baseline: fresh-only; no historical import; `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.

## 1. Executive result

The candidate's central choice—verify the complete event ledger from the trusted genesis value through the current metadata head, in sequence order and on one active UoW connection—is consistent with the M2.10.8 hash-chain and integrity-checking requirements.

The candidate is **not yet ready for adoption**. The review found:
1. a scope distinction that must be made explicit between the reusable read-only full-chain verifier and the broader WP03 IntegrityChecker/orchestration;
2. an unresolved Port-to-Write-UoW exposure contract;
3. an unproven bounded-memory claim for transaction-group causal-reference validation;
4. an internal FAIL versus UNVERIFIABLE classification inconsistency;
5. several WP03 integrity dimensions that must remain outside the narrow full-chain verifier, but must not be accidentally represented as covered by it.

No contradiction was found in the candidate's reuse of the genesis value, JCS/hash formula, sequence ordering, transaction metadata inclusion, or prohibition on checkpoint shortcuts.

## 2. Source revisions examined

| Source | Revision examined | Purpose |
|---|---|---|
| `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md` | blob `4a6a8c9774e10d71ce2400971f8a8667faecfe43` | Authoritative WP03 design |
| `docs/M2.10.8-DESIGN-EXIT-REVIEW.md` | blob `438656306f5f41eeea8373bc1874fc3d7f8a9926` | WP03 design exit review |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | blob `93b6963fbdd7d2ef993ad332c583842d45b29365` | UoW and Repository Port contracts |
| `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md` | blob `917a18f4c170c78abb52d4abfed5e9819cfadc7f` | Event hash, transaction group, integrity semantics |
| `docs/WP01-PR01-C02-GLOBAL-AUDIT-CHAIN-COMPLETE-VERIFICATION-CANDIDATE-v1.md` | blob `7a7f766112ef4ae038be5500750047b9050314ff` | Candidate under review |

The source files were fetched from the project branch named above. This is a document-level comparison; no code or test execution was performed.

## 3. Consistency matrix

| Topic | Authoritative baseline | Candidate v1 | Finding |
|---|---|---|---|
| Genesis | `clea-audit-genesis-v1`; fixed SHA-256 value | Same version and value | CONSISTENT |
| Event canonicalization | RFC 8785/JCS UTF-8; no extra normalization | Same | CONSISTENT |
| Event hash | M2.9.6/M2.10.8 domain separator, 8-byte U64BE framing, previous hash as JSON field and 32-byte frame | Reuses the exact formula without redefining it | CONSISTENT |
| Event order | Strict `sequence_no ASC`; timestamps are not ordering keys | Same | CONSISTENT |
| Transaction metadata | Hash input includes purpose/count/first/last/recorded_at from `audit_transactions` | Same | CONSISTENT |
| Profile ranges | Append-only metadata; start at sequence 1; strictly increasing; ranges cover extant events; current profile keys agree with last profile | Requires complete profile coverage and metadata consistency | CONSISTENT IN PRINCIPLE |
| Transaction groups | Count, ordinal, sequence continuity, first/last, purpose, recorded_at, complete group | Validates the same invariants, including page-boundary groups | CONSISTENT; resource proof incomplete |
| Hash head | Metadata head must equal the actual final event/hash | Captures and rechecks same-connection head; rejects rows above head | CONSISTENT |
| UoW | One connection; write transaction owns serialization; no repository-owned commit | Requires active Write UoW connection and forbids verifier mutation/commit | CONSISTENT AS A READ-ONLY CAPABILITY |
| IntegrityChecker scope | Includes schema, PRAGMAs, FK, projections, five-event semantics, result/evidence relations and payload safety in addition to the chain | Focuses on complete chain and transaction groups | SCOPE MUST BE DISTINGUISHED |
| Error result | PASS/FAIL/UNVERIFIABLE; incomplete proof cannot PASS | Defines all three, but unsupported schema appears in both FAIL and UNVERIFIABLE | INTERNAL CONTRADICTION |
| Port placement | WP03 lists AuditIntegrityVerifier; M2.9.3 does not define a corresponding Write-UoW member/injection shape | Proposes `verify_current_ledger()` and UoW-bound instance | OPEN CONTRACT; NOT AN EXISTING SIGNATURE |

## 4. Required scope separation: chain verifier versus WP03 IntegrityChecker

M2.10.8 §10.1 defines a broad IntegrityChecker inventory. It includes:
- schema migration/user-version/schema-format consistency;
- genesis, hash-profile and algorithm metadata;
- SQLite `integrity_check` and `foreign_key_check`;
- complete sequence and event-hash verification;
- event schema support;
- transaction count/ordinal/range validation;
- metadata head consistency;
- projection last-event consistency;
- five-event transaction ordering, causal references and related records;
- result/evidence source constraints;
- payload secret/size constraints.

Candidate v1 §5 specifies the global event-chain and transaction-group verification core. It does not fully specify the broader checks above, and it should not claim that it does.

**Required disposition:** preserve the existing WP03 IntegrityChecker as the broader application/infrastructure capability. Define the candidate's full-ledger scan as a reusable, read-only chain-verification operation within that architecture. The result returned by this operation must not be presented as proof that projections, business base records, all foreign keys, all five-event semantics, or payload safety have also passed unless those checks are separately executed and included in the enclosing result.

The Port name `AuditIntegrityVerifier` is already mentioned in M2.10.8 §3.1. This audit does not rename it. The contract must, however, explicitly state whether it verifies the chain only or the entire WP03 integrity inventory. Candidate v1 currently reads as a chain-only contract; that scope must be normative rather than implicit.

## 5. Integrity-check lifecycle must remain distinct from WP06 admission

M2.10.8 §10.1 and M2.9.6 define a special IntegrityChecker lifecycle:
1. complete a read-only preflight and capture `snapshot_head`;
2. acquire a new `BEGIN IMMEDIATE` Write UoW;
3. re-read and compare the current head;
4. append `audit.integrity_check_started` only after the preflight/head recheck succeeds;
5. validate the closed range including the started event;
6. append a passed assertion only when the checked range is valid;
7. if the chain is already damaged, rollback the entire integrity-check UoW and fail closed rather than appending an assertion to an untrusted chain.

Candidate v1's WP06 use is different: it invokes a read-only verifier inside the already active admission Write UoW, before the admission writes, and the verifier itself must not append events or mutate anything.

These are not inherently conflicting behaviors, but they are two different orchestration paths. The reusable verifier must be a side-effect-free operation. WP03 IntegrityChecker owns its own preflight/lock/event orchestration; WP06 admission owns its admission UoW and must not trigger the standalone integrity-check event lifecycle.

**Required disposition:** specify the pure verification core separately from the WP03 integrity-check workflow. Do not put `integrity_check_started` or `integrity_check_passed` side effects inside `verify_current_ledger()`.

## 6. Port and UoW exposure gap

M2.10.8 §3.1 lists `AuditIntegrityVerifier` among Ports, but its §3.2 enumerates the existing AuditEventRepository signatures and says that Canonicalizer, Clock, IdGenerator and UoW use WP01/WP02 Ports. M2.9.3's published UoW contracts define repository members, but do not define an `audit_integrity_verifier` member or a verifier factory bound to the Write UoW connection.

Therefore:
- `verify_current_ledger()` is a candidate method signature, not an existing M2.9.3 signature;
- candidate v1 correctly prohibits a second connection, cached result, cursor escape, commit, rollback, mutation, or cross-UoW reuse;
- the missing contract is how Application obtains a verifier bound to the current Write UoW without importing Infrastructure or creating a hidden connection.

**Required disposition:** the M2.9.3 owner must choose and specify one explicit dependency shape. It may be a UoW-scoped capability/factory or an Application-injected verifier adapter whose connection is supplied by the active UoW. Whichever is chosen must preserve M2.9.3 dependency direction and single-connection ownership. Do not silently add a repository member or claim the interface is already approved.

No concrete signature is adopted by this report.

## 7. Transaction-group memory claim is not yet proven

Candidate v1 §5.1/§8 claims bounded-memory streaming, described as O(P + G), where P is page size and G is the current transaction group's bounded metadata. It also correctly says no maximum transaction-group size may be assumed when the authoritative contract does not define one.

However, candidate v1 §5.3 additionally requires validating event foreign-key and causal references, including references that may point to other events in the same transaction group. To prove that a referenced event exists and has the correct type, a one-pass validator may need to retain a map/set of event IDs and event types for the current group. Since no authoritative maximum group size is established, this retained state is not proven to be bounded.

**Required disposition:** choose and specify a deterministic validation strategy before claiming bounded memory. Acceptable design directions for further analysis include:
- a two-pass, same-connection group validation that avoids retaining all event identities, if all causal checks can be expressed with bounded queries and the same snapshot;
- a bounded per-group identity index with an explicit authoritative group-size limit, but only if the limit is adopted in the owning contract and enforced at append time;
- a different proven streaming algorithm with an explicit memory bound.

Do not add a guessed maximum group size. Until the strategy is specified, describe memory as O(P + G) with G potentially proportional to the largest transaction group, not as an established fixed bound. Resource exhaustion must remain UNVERIFIABLE, never partial PASS.

## 8. Candidate-internal FAIL / UNVERIFIABLE inconsistency

Candidate v1 §5.2 requires event schema validation. §7 then lists an unsupported event schema as a conclusive FAIL example, but also lists an unsupported schema/profile version among UNVERIFIABLE cases.

These dispositions cannot both govern the same condition without a finer rule.

M2.10.8 uses FAIL for an established violation and UNVERIFIABLE for an inability to complete verification, and it allows unsupported/unknown profile or version conditions to fail closed as UNVERIFIABLE/FAIL depending on what is known. The candidate must define the distinction by evidence:
- FAIL when the persisted event declares a version that the authoritative supported-version contract conclusively forbids for this ledger and that fact is positively established;
- UNVERIFIABLE when the verifier cannot determine the applicable historical validator/profile or cannot load the authoritative registry needed to decide.
  
This is a proposed semantic distinction for the next candidate revision, not a new owner-adopted error taxonomy. Exact stable Application error identifiers remain open under C-02.

## 9. Additional completeness points

The following points should be made explicit in the next revision:

1. **Schema and runtime compatibility:** distinguish an event version known to be invalid from a verifier runtime that lacks a required historical validator. The latter cannot be silently interpreted as an invalid persisted event.
2. **Transaction metadata source:** all canonical fields must be built from the joined transaction row on the same UoW connection. Never reconstruct missing transaction metadata from neighboring events.
3. **Profile range boundaries:** apply the authoritative implicit interval rule: each profile applies from its start sequence through the sequence before the next profile; the final range is open-ended. Verify that all extant event sequences are covered and that no profile begins beyond head+1.
4. **Empty ledger:** preserve the exact empty-ledger conditions: zero sequence, genesis hash head, no event rows, no transaction rows, and internally consistent initial profile metadata.
5. **Business integrity boundary:** the chain verifier does not prove that an event's business assertion is truthful. WP06 still validates its own task/revision/policy/authorization predicates and relationships.
6. **No checkpoint:** retain the candidate's explicit prohibition on treating a task-filtered query, suffix, or mutable local checkpoint as complete chain proof.
7. **No external trust claim:** retain the explicit limitation that an actor able to rewrite the entire local database and metadata can construct a self-consistent replacement ledger absent an independent trust anchor.

## 10. Required edits before candidate adoption

A successor candidate should:
- define the verifier as a read-only full-ledger chain verification operation and distinguish it from the full WP03 IntegrityChecker;
- define the separate WP03 integrity-check orchestration versus WP06 admission invocation;
- resolve the M2.9.3 Write-UoW exposure/injection shape without silently changing existing Ports;
- provide a defensible transaction-group causal-reference algorithm and accurate memory complexity;
- resolve the unsupported-schema FAIL/UNVERIFIABLE contradiction;
- state exactly which WP03 integrity dimensions are and are not covered by the verifier result;
- retain the fixed M2.9.6/M2.10.8 genesis and event-hash vectors unchanged;
- preserve same-connection snapshot/head binding and full scan through the captured head;
- keep all implementation, DDL, migration, CI, test execution, adoption, and production-execution authorization gates unchanged.

## 11. Status and non-authorization

- Candidate v1 central full-chain approach: **CONSISTENT WITH WP03 IN PRINCIPLE**.
- Candidate v1 ready for adoption: **NO — REVISION REQUIRED**.
- M2.10.8 WP03 authoritative design: **UNCHANGED**.
- M2.9.3 UoW/Port contracts: **UNCHANGED**.
- C-02: **OPEN**.
- WP01 E1: **NOT PASSED**.
- WP03 implementation: **BLOCKED / NOT STARTED**.
- Runtime, DDL, migration, or test changes: **NONE**.
- Tests executed by this audit: **NONE**.
- Owner adoption or independent review: **NOT CLAIMED**.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 12. References

- `docs/M2.10.8-WP03-EVENTSTORE-TRANSACTION-COORDINATOR-HASHCHAIN-PROJECTIONS-DESIGN.md`
- `docs/M2.10.8-DESIGN-EXIT-REVIEW.md`
- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md`
- `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`
- `docs/WP01-PR01-C02-GLOBAL-AUDIT-CHAIN-COMPLETE-VERIFICATION-CANDIDATE-v1.md`

This report is an author-side audit artifact. It does not amend or supersede any authoritative design or adoption record.
