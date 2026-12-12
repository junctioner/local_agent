# PR01-E AUTH-25 — Evidence Association Matrix Closure Audit

**Status:** Design review / owner decision pending  
**Scope:** EvidenceCatalog v1 association semantics only  
**Target:** PR #102 draft branch  
**Implementation:** Not authorized

## 1. Purpose

Close the association dimension left partial by AUTH-22 and AUTH-24 without inventing per-EvidenceType permissions. This audit distinguishes (a) Evidence-manifest references, (b) event-envelope associations, and (c) domain ownership checks. They are separate contracts and must not be copied between one another by inference.

## 2. Normative inputs already established

1. M2.7.3 §8.2 and WP07 §2.3 describe `task_id`, `execution_attempt_id`, and `result_id` as applicable Evidence-manifest references, not universally required fields.
2. Any supplied `execution_attempt_id` must resolve to an existing attempt and belong to the same `task_id`. A missing task binding must not be inferred from an attempt.
3. A supplied `result_id` must identify the corresponding Result and must not cross task boundaries. A Result may be referenced rather than duplicating bytes already stored in `results.payload_json`.
4. A24-03 was approved: the owning event/domain contract determines required, optional, and forbidden associations; no generic wildcard is allowed.
5. The WP07 single-UoW requirement governs atomic persistence of the applicable Evidence object, event, and projections. It does not create association permissions.
6. Event-envelope associations and Evidence-manifest associations are separate representations. An event field does not automatically authorize the same field on the Evidence object, or vice versa.

## 3. EvidenceType association matrix — effective current disposition

The authoritative EvidenceType enum remains the eight M2.9.6 values. The table below records only what current sources establish. “Not authorized” means fail closed unless an owning event/domain contract explicitly supplies the association; it does not mean that a new universal prohibition or schema field is being introduced.

| EvidenceType | task_id | execution_attempt_id | result_id | Current effective rule |
|---|---|---|---|---|
| request | No per-type permission established | No per-type permission established | No per-type permission established | Only an owning event/domain contract may authorize a tuple |
| policy | No per-type permission established | No per-type permission established | No per-type permission established | Only an owning event/domain contract may authorize a tuple |
| authorization | No per-type permission established | No per-type permission established | No per-type permission established | Only an owning event/domain contract may authorize a tuple |
| launch | No general per-type permission established | No general per-type permission established | No general per-type permission established | Exact `execution.start_failed@1` case below is authorized; no general launch allowlist |
| runtime | No per-type permission established | No per-type permission established | No per-type permission established | Only an owning event/domain contract may authorize a tuple |
| result | No general per-type permission established | No general per-type permission established | May reference the corresponding Result where the owning Result contract permits | Same-task consistency; no cross-task Result reference |
| mock | Mock Result is task-scoped/no-attempt; this alone does not authorize all Mock Evidence tuples | No general permission established | No general permission established | Do not generalize Mock Result scope to EvidenceCatalog |
| import | Imported provenance does not imply task/attempt/result permission | No general permission established | No general permission established | Import association remains unassigned; fail closed |

### 3.1 Explicit event-level cases

| Owning event | Event-level association | Evidence association constraint |
|---|---|---|
| `evidence.registered@1` | Requires `evidence_id` | Task/attempt/result references only when applicable under the owning domain contract; registration does not authorize every tuple |
| `evidence.digest_verified@1` | Requires `evidence_id` | No additional task/attempt/result association is established by this event |
| `evidence.source_untrusted@1` | Requires `evidence_id` | No additional task/attempt/result association is established by this event |
| `evidence.conflict_detected@1` | Requires `evidence_id`; payload identifies conflicting Evidence IDs | Task/attempt/result references only when applicable; ownership remains a Domain check |
| `execution.start_failed@1` | Requires `task_id`, `execution_attempt_id`, `host_session_id` | `evidence_id` must identify Host-generated `launch` Evidence with `source_type=native_host`; this is the one explicit type/source/event tuple |

## 4. Required validation invariants

The following are already supported by the current authority and are recorded as invariants, not new owner decisions:

- Every supplied attempt reference resolves to an existing attempt.
- An attempt belongs to the same task as the Evidence object; no cross-task attempt binding.
- A task binding is not inferred from an attempt when `task_id` is absent.
- Every supplied Result reference resolves to the corresponding Result.
- A Result reference cannot cross task boundaries.
- No association wildcard, taskless/global scope, cross-task sharing, or multi-result/multi-attempt permission is inferred.
- Manifest references are not automatically copied into event envelopes.
- Event-envelope references are not automatically copied into Evidence manifests.
- Any association tuple not admitted by its owning contract is rejected.
- Atomic persistence does not broaden association scope.

## 5. Gaps and non-decisions

The following values remain unsupported by current authority and must not be guessed:

1. Complete required/optional/forbidden tuple for each of the eight EvidenceTypes.
2. Whether any type permits multiple attempts or multiple Results.
3. Whether any EvidenceType may be taskless, session-scoped, or global.
4. Whether imported Evidence may be linked to a local task or Result.
5. Whether Mock Evidence may carry attempt or Result references independently of Mock Result rules.
6. Exact event-to-manifest association propagation rules beyond the event-specific cases above.

No new enum, ReasonCode, payload field, SQLite column, manifest field, or schema migration is proposed.

## 6. Owner decisions requested

The recommendations below preserve the approved A24-03 boundary and do not grant new association permissions.

| ID | Decision requested | Recommendation | Alternatives |
|---|---|---|---|
| A25-01 | Default for an association tuple not expressly admitted by an owning contract | **B — reject/fail closed** | A — accept optional references by default |
| A25-02 | Source of required/optional/forbidden association semantics | **B — owning event/domain contract only** | A — create independent per-EvidenceType allowlists now |
| A25-03 | Attempt reference validation | **B — require existence and same-task ownership; never infer task from attempt** | A — permit attempt-only association |
| A25-04 | Result reference validation | **B — require corresponding Result and same-task ownership** | A — permit cross-task Result references |
| A25-05 | Import Evidence association | **B — no implicit local task/attempt/result linkage** | A — allow linkage based on import metadata |
| A25-06 | Mock Evidence association | **B — do not derive permissions from Mock Result scope** | A — inherit Mock Result task/no-attempt scope |
| A25-07 | Event/manifest association propagation | **B — keep representations independent; explicit owning-contract mapping only** | A — automatically copy matching references |

**Approval record:** The owner explicitly approved **B for A25-01 through A25-07**, all seven decisions, on 2026-12-11. These decisions are approved and recorded below. Existing A24-03 and source-backed invariants remain in force. No association permission is broadened.

## 7. Required fixtures after approval

No fixture IDs or implementation tests are created in this design-only audit. Once the owner closes the relevant matrix cells, require positive, negative, and boundary fixtures for:

- each accepted and rejected EvidenceType × association tuple;
- missing task with supplied attempt;
- nonexistent attempt and attempt belonging to another task;
- nonexistent Result and Result belonging to another task;
- cross-task, cross-attempt, and cross-result combinations;
- taskless/global/session-scoped association attempts;
- imported and Mock provenance with attempted local association;
- event-envelope association present while manifest association is absent, and the inverse;
- explicit `execution.start_failed@1` launch/native_host positive case and wrong type/source negative cases;
- atomic persistence failure without partial Evidence/event/projection state.

## 8. Closure status

| Item | Status |
|---|---|
| Existing eight-value EvidenceType enum | Closed by AUTH-24 owner approval |
| A24-03 decision direction | Approved |
| Attempt same-task invariant | Source-backed / closed |
| Result same-task invariant | Source-backed / closed |
| Exact launch + native_host + execution.start_failed case | Source-backed / closed for that exact case only |
| Complete eight-type association matrix | Partially closed: unapproved tuples remain rejected; no per-type permission is inferred |
| Import and Mock association details | Closed to fail-closed default: no implicit local linkage or inherited Mock Result scope |
| Event/manifest propagation policy | Closed: independent representations; explicit owning-contract mapping only |
| Fixtures | Pending any future source-backed expansion; positive/negative/boundary fixture policy approved by A24-12 |

AUTH-20 F20-08, AUTH-22 A22-11, and AUTH-23 A23-05 remain open to the extent that the complete EvidenceCatalog association matrix and fixtures are not closed. This audit does not claim those parent items are fully resolved.

## 9. Safety and implementation gate

Documentation-only. No runtime code, tests, Schema JSON, Manifest, Registry, SQLite DDL, ReasonCode, event payload, EvidenceType enum, migration, association permission, or cleanup behavior is changed. No historical asset search is performed. No process is launched; no Executor is activated; no production credential is issued or consumed; no automatic migration is authorized. `execution_enabled=false`; all executors remain disabled. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.


## 10. Owner approval — A25-01 through A25-07

**Approval date:** 2026-12-11  
**Owner decision:** All seven items selected **B**.  
**Decision status:** Approved; no implementation authorization implied.

| ID | Approved choice | Binding disposition |
|---|---|---|
| A25-01 | **B** | Any association tuple not expressly admitted by its owning contract is rejected (fail closed). |
| A25-02 | **B** | Required, optional, and forbidden association semantics come only from the owning event/domain contract; no independent permissive per-type allowlist is created by inference. |
| A25-03 | **B** | A supplied attempt must exist and belong to the same task; task identity is never inferred from an attempt-only reference. |
| A25-04 | **B** | A supplied Result must exist, correspond to the Evidence association, and belong to the same task; cross-task Result references are rejected. |
| A25-05 | **B** | Imported provenance does not implicitly authorize local task, attempt, or Result linkage. |
| A25-06 | **B** | Mock Evidence does not inherit association permissions from Mock Result's task-scoped/no-attempt behavior. |
| A25-07 | **B** | Event-envelope and Evidence-manifest associations remain independent; propagation occurs only when an owning contract explicitly maps it. |

### 10.1 Effective rules after approval

- The approved choices establish conservative defaults and validation boundaries; they do not populate unsupported per-type tuples with invented values.
- The exact `launch + native_host + execution.start_failed@1` case remains the only explicit special association tuple identified by current authority.
- Existing source-backed same-task attempt and Result constraints remain binding.
- Every unspecified tuple remains rejected until an owning contract is amended and the owner explicitly approves the change.
- A24-12 fixture requirements remain applicable: any subsequently approved combination requires positive, negative, and boundary fixtures before implementation acceptance.

### 10.2 Remaining open work

The seven decisions are closed. The complete eight-type association matrix is **not** declared fully populated: it remains intentionally restrictive wherever an owning contract has not defined a tuple. Future expansion requires source-backed contract amendments, owner approval, and fixtures. No new enum, ReasonCode, payload field, SQLite column, manifest field, schema migration, or runtime behavior is authorized by this approval.

