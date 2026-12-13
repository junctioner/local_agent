# WP01 PR01 — C05-F09 Path C / TaskRevision Exact-Read Cross-Contract Audit

- Status: **AUTHOR-SIDE CROSS-CONTRACT AUDIT COMPLETE WITH OWNER-DECISION BLOCKERS**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Related records: C05-F06, C05-F07, C05-F08; C-02 exact-read candidate; TR-READ reconciliation; C05-F03; C05-F04
- Scope: conditional audit of the recommended Path C/C1 snapshot-only deferral against TaskRevision exact-read, RO-UoW, absence/error semantics, and Host operating mode
- Independent review: **NOT APPOINTED / NOT PERFORMED**
- Implementation authorization: **NOT GRANTED**

## 1. Audit question and scope

If the technical owners approve Path C/C1, can a legacy task preserved only in immutable legacy tables ever be mistaken for an active immutable TaskRevision, or can its absence from the active TaskRevision table be misreported as a valid `MISSING` result?

This audit compares:
- C-02 proposed exact reader keyed by `(task_id, request_revision)`;
- M2.9.2 active task / TaskRevision graph and deferred FK;
- M2.9.3 `TaskReadRepository.get(task_id)` and G-06 exact-read responsibility;
- AUTH-31.2.4 / AUTH-31.2.7 same-RO-UoW and exact-read semantics;
- C05-F03 binding read-set boundary;
- C05-F04 absence, failure and UNVERIFIABLE distinctions;
- F07/F08 Path C deferred-import and Host maintenance recommendations.

This is a design audit only. Path C/C1 remains a recommendation pending M2.9.2 and TR-DIGEST owner decisions. No normative contract is amended.

## 2. Controlling contract facts

1. M2.9.2 defines immutable TaskRevision identity by the composite key `(task_id, request_revision)`; it is not equivalent to a mutable TaskRecord or its current pointer.
2. C-02 candidate proposes exact lookup by the requested composite key and returns the seven M2.9.2 TaskRevision facts. It prohibits fallback to a newer revision.
3. M2.9.3's existing `TaskReadRepository.get(task_id)` returns a TaskRecord and does not itself prove that the exact immutable revision or predicate-required binding facts were read.
4. AUTH-31.2.7 requires exact immutable revision and predicate-required references through authoritative readers in one stable RO-UoW snapshot; it prohibits inferring the revision from `current_revision`, projection, timestamp, sequence or cache.
5. C05-F03 prohibits inventing a generic BindingRepository or inferred binding relationship; any required predicate reference must be named by its owning contract and read in the same RO-UoW.
6. C05-F04 says valid absence is only established after a complete authoritative lookup in a valid stable snapshot. Read failure, unsupported/incomplete read, unavailable reader or invalidated snapshot is not absence and must not map to `MISSING`.
7. F08 recommends C1: legacy snapshots are not active tasks or TaskRevision records; no active task/revision/conflict/event/projection graph is created for deferred rows; a legacy-present/deferred installation enters a fail-closed maintenance/migration-blocked mode for operations requiring active TaskRevision state.

## 3. Primary finding — legacy snapshot is not an exact-read source

**Finding F09-01 (BLOCKER):** Under C1, the legacy snapshot must never be queried as a fallback source for `TaskRevisionReadRepository.get_revision`.

The exact reader's authority is the active TaskRevision contract. A legacy `tasks` row or `payload_json` / `payload_sha256` field is not an immutable TaskRevision and lacks authoritative revision/digest-profile provenance. A compatibility/history view may expose it only under a separately approved, visibly non-authoritative legacy-history contract; it must not implement the exact TaskRevision reader or return a structurally fabricated TaskRevisionReadRecord.

Prohibited:
- map legacy task ID to request_revision=1 by assumption;
- synthesize `TaskRevisionReadRecord` from legacy `payload_json`, `payload_sha256`, timestamps or status;
- substitute legacy `current_revision` or a compatibility projection;
- assign `source_type='legacy_migration'` without an approved import contract and an actual imported revision;
- treat a legacy result snapshot as normative Result/Evidence/Attempt;
- fallback from an active exact-read miss to a legacy table, cache, projection or independently opened connection.

## 4. Exact-read outcomes while C1 is deferred

The exact-read outcome must be interpreted together with the authoritative migration/operating state, not merely the row count returned by one SQL query.

| Operating state | Exact-read behavior | Permitted interpretation |
|---|---|---|
| `NO_LEGACY_SOURCE` / normal active operation, complete valid RO-UoW | Exact composite-key lookup completes and finds no row | Candidate valid exact-revision absence; map only through the approved owner taxonomy |
| Normal active operation, complete valid RO-UoW | Exact composite-key lookup returns matching row | Return that exact immutable revision, subject to digest/version and association verification |
| `LEGACY_IMPORT_DEFERRED` | Host maintenance gate should prevent normal TaskRevision-dependent operation | Do not execute normal predicate verification; return/propagate maintenance-unavailable or incomplete gate outcome, never valid `MISSING` |
| `LEGACY_IMPORT_DEFERRED`, but a reader is invoked despite gate | Active lookup may return no row, but authoritative migration state says source history is not represented in active graph | Treat as UNAVAILABLE/INCOMPLETE/UNVERIFIABLE according to owner taxonomy; not `MISSING`, not FAIL, and never legacy fallback |
| Migration state missing, contradictory, corrupt, or not read in the required snapshot | Cannot establish the operating state or completeness of the active read set | Fail closed as UNAVAILABLE/INCOMPLETE/UNVERIFIABLE; not absence |
| RO-UoW invalidated, reader missing, storage error, unsupported query or partial read set | Read did not complete authoritatively | UNAVAILABLE/INCOMPLETE/UNVERIFIABLE; discard attempt and retry only with a new complete RO-UoW if policy allows |
| Exact row found but key, digest, version, payload bytes or authoritative association contradicts persisted integrity rules | Positive integrity contradiction | FAIL only under the existing owning integrity taxonomy |

Important nuance: C1 does not mean every absent active row is automatically UNVERIFIABLE forever. In a normal, fully migrated operating state, a complete authoritative lookup may establish exact-revision absence. The special deferred state invalidates that ordinary inference because the active graph is deliberately incomplete relative to preserved legacy source history and the Host should be gated.

## 5. Required state/read-set relationship

The F08 package requires durable distinction between no legacy source and legacy-present/deferred import, but does not prescribe the physical representation. Before implementation, M2.9.2 and M2.9.3 owners must specify:

1. the authoritative source of migration operating state;
2. how the state is read consistently with Task, TaskRevision and all predicate-required records;
3. whether the migration state belongs in the same RO-UoW snapshot or is enforced as a host-level admission gate before any RO-UoW begins;
4. how state changes are serialized against active reads and writes;
5. what happens if the state changes or is invalidated during a read;
6. how startup validates that the durable state matches the actual legacy snapshot inventory;
7. how backup/restore preserves both the state and the source inventory.

**Recommended boundary:** enforce the deferred-import gate before exposing normal TaskRevision-dependent operations, and fail closed if the state cannot be established. If any verifier is nevertheless allowed to run, its complete read set must include the authoritative operating-state fact in the same stable snapshot or rely on a formally specified immutable admission token/generation contract. Do not invent such a token or field in this audit.

A host-level check from a separate connection followed by a TaskRevision read in another snapshot is not sufficient unless an owner-approved synchronization contract proves that no relevant state transition can race between them.

## 6. C-02 / TR-READ exact reader requirements retained

The C-02 candidate remains a candidate only. If approved, the exact reader must:

- query only the exact `(task_id, request_revision)` identity;
- never infer revision from TaskRecord.current_revision;
- never select latest/newest revision as fallback;
- return the seven existing TaskRevision facts, not legacy snapshots;
- verify returned `task_id` and `request_revision` equal the request exactly;
- distinguish a complete authoritative absence from an incomplete/unavailable read;
- enlist in the same RO-UoW and stable snapshot as every predicate-required reader;
- reject unsupported/incomplete read sets rather than quietly omitting required references;
- leave binding reference identity and cardinality to the owning Task/Policy/Authorization contract;
- verify digest/version/byte facts under the eventually approved C-01 digest contract, not under an inferred legacy rule.

No new repository, method signature, table, field, digest, error identifier or status is introduced here.

## 7. Host maintenance and compatibility-view boundary

Under the F08 recommended C1 operating policy:

- Normal TaskRevision exact reads, Launch predicate evaluation, state-changing task APIs and business writes are gated while legacy import is deferred.
- The safest default remains blocking all business writes. Allowing unrelated fresh submissions requires a separately approved isolation and API contract.
- A legacy-history view, if later approved, must use an explicitly distinct type/route/label and read-only semantics. It must state that the record is historical, non-authoritative for TaskRevision verification, and not execution evidence.
- No legacy-history result may satisfy a TaskRevision, Task, Evidence, Attempt, Result or binding read requirement merely because identifiers or field names look similar.
- Maintenance state corruption or mismatch with source inventory must prevent normal operation; no automatic import, downgrade or silent fallback.

This audit does not authorize the compatibility view or define its API.

## 8. Cross-contract consistency matrix

| Contract area | C1 compatibility result | Remaining owner work |
|---|---|---|
| TaskRevision composite identity | CONSISTENT if exact active reader only | M2.9.3 owner approves exact-reader signature/record |
| Legacy source and active TaskRevision separation | CONSISTENT; fallback prohibited | M2.9.2 defines durable deferred state |
| Exact absence vs deferred history | BLOCKER until state-aware admission/outcome contract exists | M2.9.2 + M2.9.3 + taxonomy owner |
| Same RO-UoW | CONSISTENT in principle | Define state fact/admission synchronization |
| Binding facts | CONSISTENT with C05-F03 no-invention rule | M2.9.3 owner completes predicate-to-reference map |
| Read errors / outcomes | CONSISTENT with C05-F04 | Owner maps maintenance and incomplete states to existing identifiers/dispositions; no new IDs assumed |
| Legacy compatibility read | OPEN | Separate non-authoritative contract, if required |
| Host write/read gate | OPEN | Host/M2.9.2 owner specifies gate, startup and recovery |
| Digest verification | OPEN | TR-DIGEST approval and historical mapping/contract |
| Implementation evidence | NOT AVAILABLE | Requires separate implementation authorization |

## 9. Required owner decisions before implementation readiness

1. **M2.9.2 owner:** define durable `LEGACY_IMPORT_DEFERRED` semantics, source-inventory reconciliation and startup gate.
2. **M2.9.3 owner:** define how exact-read admission observes the operating state and how it prevents legacy fallback; provide exact reader contract and same-snapshot proof requirements.
3. **Outcome taxonomy owner:** map deferred maintenance, missing state, read failure and incomplete read set to existing authoritative outcomes/reason identifiers and retry/terminal dispositions. Do not mint identifiers in this audit.
4. **TR-DIGEST owner:** define the approved digest/version contract for active TaskRevision rows and keep legacy digest semantics separate.
5. **Host contract owner:** specify whether all business writes are blocked during deferral and whether any legacy-history read-only surface is allowed.
6. **Independent reviewer:** after appointment and owner decisions, review the combined migration + exact-read + Host gate contract, not merely each document in isolation.

## 10. Acceptance-test requirements (not executed)

After approvals and separate implementation authorization, tests must demonstrate:

- Deferred legacy task identifiers are never returned as TaskRevision records.
- Exact reader never queries legacy tables as fallback.
- Deferred state blocks normal exact-read/predicate execution or yields the approved maintenance/unavailable outcome.
- An active exact-read miss in deferred state never maps to valid `MISSING`.
- A complete exact-key miss in normal fully migrated state can map to absence only under the approved taxonomy.
- Missing/corrupt/contradictory migration state fails closed.
- State/read synchronization cannot race with a deferred-to-active transition to produce a false absence or mixed snapshot.
- Same RO-UoW snapshot contains all required Task, exact TaskRevision, binding, Evidence, Attempt, event/projection and state facts as defined by the owning predicate.
- No newer revision, current_revision, projection, cache, independent connection or legacy snapshot fallback.
- Legacy compatibility views, if approved, are type-separated, read-only and visibly non-authoritative.
- Legacy result reports remain unverified and cannot satisfy normative Result/Evidence/Attempt predicates.
- Retry starts a new complete RO-UoW and repeats the entire read set; no partial read-set reuse.
- Host startup/write gate remains enforced across restart and backup/restore.

No test, migration, runtime access or implementation was performed.

## 11. Gate disposition

| Gate | Status |
|---|---|
| Author-side C1 / exact-read cross-contract audit | COMPLETE |
| Legacy snapshot excluded from TaskRevision reader | RECOMMENDED HARD BOUNDARY |
| Deferred-state exact-read admission semantics | OPEN — BLOCKER |
| M2.9.2 durable deferred state / startup gate | OPEN |
| M2.9.3 exact-read owner contract | OPEN |
| Error/outcome taxonomy mapping | OPEN |
| TR-DIGEST profile and historical compatibility | OPEN |
| Independent review | NOT APPOINTED / NOT PERFORMED |
| Adapter / same-snapshot evidence | NOT AVAILABLE |
| Implementation authorization | NOT GRANTED |

## 12. Non-authorization

This audit does not approve C1 as a technical-owner decision, amend M2.9.2/M2.9.3/AUTH-31.2.7, create a legacy compatibility API, add fields/tables/statuses/error identifiers, change exact-read Protocol signatures, modify code/schema/DDL/migration/API/Ports/Repository/UoW/storage/runtime, run tests or migrations, access or modify a database, authorize TaskRevision implementation, appoint/contact a reviewer, activate Executors, issue production credentials, enable process execution, merge PR #102, or change Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.
