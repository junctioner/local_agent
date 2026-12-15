# WP01 PR01 C-02 — TaskRevision Consumer Predicate and Read-Set Audit v1

- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE CONSUMER AUDIT; C-02 OPEN**
- Scope: identify documented TaskRevision exact-read consumers, distinguish them from unrelated query and F02 write-scan paths, and expose the precise missing read-port/snapshot decisions.
- Non-authorization: no runtime code, SQL/DDL, migration, API, Port, Repository, UoW, tests, or production behavior is changed or authorized.

## 1. Executive findings

The repository documents two direct TaskRevision-dependent application workflows:

1. **WP05 PolicyEvaluation** explicitly reads a TaskRevision and current Task Projection in phase A, then revalidates the current revision and request digest before committing the policy result in phase B.
2. **WP06 Authorization admission** explicitly requires `task_id/current_revision` to match TaskRepository and requires the selected TaskRevision's `task_digest` to equal `request_digest`.

These are real consumers of the exact immutable TaskRevision, not hypothetical generic consumers.

The audit also distinguishes three paths that must not be conflated with the RO exact-read API:

- **WP04 task intake / F02 duplicate detection:** a TaskId-prefix scan inside the existing Write UoW after `BEGIN IMMEDIATE`; it is not a RO exact-key lookup and must remain in that same write transaction.
- **WP04 task_get:** a query by TaskId returning TaskView/task metadata; it does not accept request_revision and must not silently become a latest-TaskRevision reader.
- **WP04 task_result_get:** a Result/LegacyResult query by TaskId; it is not a TaskRevision read.

A fourth path, **WP08 startup recovery**, performs broad cross-table integrity/reconciliation over tasks, task_revisions, authorization, attempts, results, evidence, and recovery records. It is not a normal application exact-read consumer and must follow its separate recovery consistency contract.

The most important new gap is that C-02 v2 currently places `task_revisions` only on `ReadOnlyUnitOfWork`. WP05 phase B and WP06 admission have write/commit boundaries that must revalidate the same authoritative TaskRevision facts without a TOCTOU gap. The owning contract must decide how the exact read capability is exposed on the active Write UoW as well. This audit does **not** unilaterally add that Port.

## 2. Evidence-backed consumer inventory

### 2.1 WP05 PolicyEvaluation — direct exact-read consumer

Source: `docs/M2.10.10-WP05-HOST-POLICY-ENGINE-RESOURCE-RESOLVER-DESIGN.md` §§8–9.

Authoritative documented facts:
- PolicyEvaluation binds `task_id / request_revision`.
- `request_digest` is the TaskRevision `task_digest`, not the policy binding digest.
- Phase A explicitly reads TaskRevision and current Task Projection.
- Phase A obtains `task_id`, `request_revision`, and `request_digest` from a read-only UoW, then closes the read connection before Catalog/Settings loading and ResourceResolver work.
- Phase B revalidates that the current Task revision and request digest have not changed and that Task Projection remains RECEIVED before writing policy events/projections in one WP02 Write UoW.
- If the revision changed, the old evaluation must not be committed; re-evaluate or return a stable stale-input outcome.

**Minimum authoritative facts implied by the predicate:**

| Fact | Required purpose | Existing owner/reader evidence | Same-snapshot requirement |
|---|---|---|---|
| Task anchor/current revision | Establish which revision is current for the Task | M2.9.3 `TaskReadRepository.get(task_id)` returns TaskRecord; TaskRepository is the write-side owner | Must be consistent with the exact revision and projection used in the same phase |
| Task state projection | Require RECEIVED and prevent evaluation of stale/non-received state | M2.9.3 `ProjectionReadRepository.get_task(task_id)` | Same RO-UoW snapshot in phase A; re-read at phase B commit boundary |
| Exact TaskRevision | Obtain immutable `request_revision`, `task_digest`, canonical payload, selector | C-02 proposed `TaskRevisionReadRepository.get_exact(task_id, request_revision)`; not yet in M2.9.3 | Same snapshot as Task anchor/projection |
| Catalog/Settings snapshot | Policy version/digest/settings revision | WP05 Catalog/Settings providers, not TaskRevision Repository | Immutable external snapshot; revalidated before phase B |
| Resource identity | Resolve resource binding | WP05 ResourceResolver | Revalidated before phase B |

**Open association detail:** WP05 states that the current revision, request digest, and Task Projection must be read/revalidated, but does not spell out a complete executable association rule mapping TaskRecord.current_revision to the exact TaskRevision key and comparing the resulting TaskRevision.task_digest to the phase-A request_digest. The rule is strongly implied by the stated fields, but the exact comparison sequence and owner-authored invariant must be written explicitly.

**Write-UoW gap:** Phase B must revalidate TaskRevision/current revision before persisting the evaluation. A read-only-only TaskRevision Port is insufficient to express this check within the committing Write UoW. M2.9.3 must decide whether the same typed exact-read Repository is exposed through both UoW interfaces, or whether an existing owner-defined write-side TaskRepository method is amended to return the immutable revision facts. Do not add a second connection or re-use a phase-A snapshot after lengthy external work.

### 2.2 WP06 Authorization admission — direct exact-read consumer

Source: `docs/M2.10.11-WP06-CONFIRMATION-RENDERER-AUTHORIZATION-DOMAIN-DESIGN.md` §§4–5.

Authoritative documented facts:
- AuthorizationRequest immutably binds `task_id / request_revision`, `request_digest`, `policy_binding_digest`, resource/policy/risk facts, and installation identity.
- Task revision, policy, resource, risk, settings, or installation binding changes invalidate the prior authorization flow.
- Before creating an authorization request, the service requires:
  1. `task_id/current_revision` to match TaskRepository;
  2. `request_digest` to match `task_revisions.task_digest`;
  3. a still-eligible PolicyEvaluation;
  4. current policy/resource/settings facts to remain consistent.
- A stale request/policy/resource/settings must be rejected.

**Minimum authoritative facts implied by the predicate:**

| Fact | Required purpose | Existing owner/reader evidence | Same-snapshot requirement |
|---|---|---|---|
| Task anchor/current revision | Confirm current Task revision | M2.9.3 TaskRepository.get / TaskReadRepository.get | Same authorization admission transaction/snapshot as revision lookup |
| Exact TaskRevision | Verify selected revision and request_digest | No exact reader in current M2.9.3; C-02 proposal only | Same snapshot as Task anchor |
| Task Projection/state | Establish ELIGIBLE admission state | M2.9.3 ProjectionReadRepository.get_task | Same admission snapshot |
| PolicyEvaluation | Verify allow_candidate and bound policy digest/version | WP05 produces immutable PolicyEvaluation and events; M2.9.3 current RO projection list does not identify a dedicated policy-evaluation reader | Authoritative reader and lookup identity not fully specified |
| Resource/Settings/Catalog | Revalidate resource and current policy context | WP05 providers/ResourceResolver | Must be revalidated as required by WP06; not TaskRevision binding fields |

**Open association detail:** WP06 says the selected TaskRevision digest must match `request_digest` and TaskRepository.current_revision must agree. It does not specify the exact read-port method or the atomic UoW sequence for these checks. A new authorization request must not be created based on a phase-A TaskRevision snapshot that may have become stale before the write. The M2.9.3 owner must define how Task, TaskRevision, Task Projection, and PolicyEvaluation facts are read/revalidated inside the actual admission UoW.

**PolicyEvaluation reader gap:** M2.9.3's listed ProjectionReadRepository includes task, authorization, attempt, result, and evidence projections, but does not name a PolicyEvaluation reader/projection. This audit does not invent one. The WP05/WP06 owners must identify the existing authoritative source/reader for the eligible evaluation and its association to the same TaskRevision.

### 2.3 WP04 TaskIntake / F02 duplicate scan — not the exact-read Port

Sources:
- `docs/M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md` §§9.2–9.3.
- `docs/WP01-PR01-C03-01-F02-DUPLICATE-LOOKUP-AND-REVISION-BOUND-DIGEST-CANDIDATE-v2.md` §§3–4.

The F02 predicate is:
`(task_id, complete ContractVersion, exact canonical payload UTF-8 bytes)`.

It scans all TaskRevision rows for one TaskId only after the existing Write UoW has successfully acquired `BEGIN IMMEDIATE`. It compares all rows required for the duplicate predicate and only then either returns the existing immutable revision or allocates a new revision.

Consequences:
- This is not `get_exact(task_id, request_revision)`.
- It must not be routed through a separate RO-UoW or a second connection.
- It must not be replaced by `UNIQUE(task_id, task_digest)` alone.
- The F02 scan and any new exact-read API may share an adapter implementation internally only if the owning Port/UoW contract explicitly permits it; this audit does not assert that such reuse is already specified.

### 2.4 WP04 task_get — not an exact TaskRevision read

Source: `docs/M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md` §10.1.

The transport request is exactly `{"task_id": "..."}`; it calls TaskQueryService using a read-only UoW and returns found/task metadata/status/digests/timestamps. It does not accept `request_revision`, does not return canonical payload, and is not authorized to substitute a latest/current revision for a caller-requested exact revision.

Therefore:
- task_get's `found=false` semantics must not be reused as TaskRevision exact-read MISSING semantics;
- TaskView/Task Projection is not a TaskRevisionStoredRecord;
- no TaskRevision exact reader is required merely to satisfy the existing task_get transport contract.

### 2.5 WP04 task_result_get — not a TaskRevision exact-read consumer

Source: `docs/M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md` §10.2.

The query calls TaskResultQueryService/LegacyResultReader and returns result facts. It does not request a TaskRevision or verify request_digest. Result-to-task/attempt integrity is governed by WP07/WP08 owner contracts, not by silently substituting a TaskRevision exact read.

### 2.6 WP08 recovery — separate integrity/reconciliation path

Source: `docs/M2.10.13-WP08-RECOVERY-RECONCILIATION-BACKUP-DESIGN.md` §§4–5.

Startup recovery performs broad cross-table integrity checks over tasks/task_revisions and authorization, attempt, idempotency, result, evidence, and recovery records. It also compares projections with event-reducer reconstruction.

This is not an ordinary one-key application query. It requires its own bounded recovery read-set and integrity classification. It must not be implemented by repeatedly invoking a business TaskRevision exact-read method and assuming that this provides full database/recovery integrity.

## 3. Consolidated predicate-to-read-set map

| Consumer | Predicate | Task anchor | Task Projection | Exact TaskRevision | Additional owner facts | UoW boundary |
|---|---|---|---|---|---|---|
| WP05 PolicyEvaluation phase A | Evaluate only current RECEIVED Task revision | Required | Required | Required | Catalog, Settings, ResourceResolver | One RO-UoW snapshot for Task/Projection/Revision; close before external resolver work |
| WP05 PolicyEvaluation phase B | Commit only if evaluated input is still current | Required re-read | Required re-read | Required re-read / digest compare | Catalog/Settings/Resource identity revalidation | Same committing Write UoW; exact reader capability currently unspecified |
| WP06 Authorization admission | Create only for current Task revision with matching digest and eligible policy/resource context | Required | Required | Required | PolicyEvaluation, Catalog/Settings, ResourceResolver | Must be revalidated atomically with authorization admission; exact Write-UoW reader unspecified |
| WP04 F02 intake | Detect same TaskId + ContractVersion + canonical bytes before allocating revision | Existing Task row / all TaskRevisions | Not the predicate | TaskId-prefix scan, not exact-key read | Contract registry, canonical UTF-8 adapter | Existing Write UoW after BEGIN IMMEDIATE |
| WP04 task_get | Return TaskView for TaskId | TaskReadRepository | Task projection as needed | Not required by current transport contract | None specified | RO-UoW |
| WP04 task_result_get | Return result for TaskId | Result owner facts | Result projection as needed | Not required by current transport contract | LegacyResultReader | RO-UoW |
| WP08 startup recovery | Reconcile database-wide object/event/projection invariants | Broad scan | Broad comparison | Broad scan | Authorization/attempt/result/evidence/recovery/event data | Recovery-specific read/maintenance workflow |

## 4. Port and snapshot implications

### 4.1 Current M2.9.3 interface is insufficient

M2.9.3 currently defines:
- `TaskReadRepository.get(task_id) -> TaskRecord | None`;
- `ProjectionReadRepository.get_task(task_id) -> TaskStateProjection | None`;
- `ReadOnlyUnitOfWork` exposing tasks, results, projections, and legacy_results.

It does not define:
- `TaskRevisionReadRepository`;
- an exact `(task_id, request_revision)` read;
- a typed immutable stored TaskRevision record;
- a PolicyEvaluation read capability;
- an explicit TaskRevision read capability on the Write UoW.

C-02 v2's RO-UoW extension is a candidate, not an adopted interface. This audit identifies a second requirement: the WP05 phase-B and WP06 admission predicates require authoritative revalidation within their write/commit boundary. The M2.9.3 owner must choose one coherent design:
- expose a typed read-only TaskRevision repository on both RO-UoW and Write UoW interfaces (the Write UoW's repository must be read-only in method surface, even though the containing UoW is writable); or
- extend an existing owner-defined TaskRepository operation to return the exact immutable revision facts required by the predicates, without conflating Task and TaskRevision identities.

Do not implement either option until the owner selects and documents it. Do not add a generic BindingRepository.

### 4.2 No mixing phase-A and phase-B snapshots

WP05 explicitly closes its phase-A read connection before Catalog/Settings loading and ResourceResolver work. Phase B must therefore perform fresh reads in its committing UoW and compare:
- Task current revision;
- exact TaskRevision identity and digest;
- Task Projection state;
- Catalog/Settings versions/digests;
- Resource identity.

No phase-A database fact may be treated as current proof at phase B. A mismatch prevents commit of the stale PolicyEvaluation.

WP06 authorization admission likewise cannot rely solely on an earlier RO snapshot if state can change before the authorization write. Its Task/TaskRevision/Projection/PolicyEvaluation association must be revalidated under the admission UoW boundary.

### 4.3 Missing and invalid association are distinct

The owning predicate, not the Repository alone, determines whether zero rows are meaningful:
- In a normal, fully initialized active profile, an exact revision requested by an authorized consumer may be validly absent only if that consumer's contract permits it.
- If the Task anchor points to a revision that is absent, the result is not ordinary MISSING; it is a persisted association contradiction when the complete valid snapshot positively establishes the broken reference.
- If the Task anchor or projection cannot be read, or the snapshot is unavailable/invalid, the result is UNAVAILABLE/INCOMPLETE/UNVERIFIABLE rather than MISSING.
- During a future approved legacy-present/deferred state, TaskRevision-dependent operations are blocked; a forced exact-reader miss is not valid MISSING (owner adoption record §2M).

This section does not create the final operation-level identifiers. AUTH-31.2.3/C05-F04 semantics and the authoritative Application mapping remain required.

## 5. Concrete closure items for M2.9.3 / consuming owners

1. For WP05, define the source of `request_revision` (TaskRecord.current_revision or another authoritative input), exact equality checks, and the TaskRecord/Projection/TaskRevision association invariant.
2. For WP05 phase B, specify the exact same-Write-UoW re-read sequence and which immutable facts are compared to the phase-A evaluation snapshot.
3. For WP06, specify the atomic admission read-set: Task anchor, current revision, exact TaskRevision digest, Task Projection, eligible PolicyEvaluation, and the relevant policy/resource/settings bindings.
4. Identify the authoritative PolicyEvaluation reader and its key/association contract; do not create a new projection or Repository by inference.
5. Decide how the exact TaskRevision read capability is available in both RO and Write UoWs without opening another connection.
6. Define which zero-row cases are valid MISSING versus broken association/INVALID_ASSOCIATION versus blocked/deferred profile.
7. Map each operation-level disposition to the authoritative Application error/result contract; preserve M2.9.6 FAIL versus UNVERIFIABLE.
8. Keep F02 TaskId-prefix duplicate scan in the existing Write UoW; do not route it through the RO exact-read Port.
9. Keep task_get and task_result_get contracts unchanged unless their owning contracts are separately revised.
10. Define retry only in the owning transaction policy; no retry is inferred from this audit.

## 6. Status

- C-02: **OPEN** — actual consumers are now identified, but exact read-set ownership, write-UoW read capability, PolicyEvaluation reader, association rules, and exact error mapping remain unresolved.
- C-01: independently OPEN; this audit does not adopt the digest envelope candidate.
- C-03: independently OPEN; schema alignment remains unresolved.
- WP01 E1: NOT PASSED.
- No API, Port, Repository, UoW, error identifier, ReasonCode, schema field, migration, or retry policy is adopted.
- No runtime code, SQL/DDL, migration, or tests were modified or run.
- `execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.

## 7. Sources inspected

- `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` §§6.1, 7.1–7.3.
- `docs/M2.10.9-WP04-NATIVE-HOST-TRANSPORT-SESSION-TASK-INTAKE-DESIGN.md` §§9–10.
- `docs/M2.10.10-WP05-HOST-POLICY-ENGINE-RESOURCE-RESOLVER-DESIGN.md` §§8–9.
- `docs/M2.10.11-WP06-CONFIRMATION-RENDERER-AUTHORIZATION-DOMAIN-DESIGN.md` §§4–5.
- `docs/M2.10.13-WP08-RECOVERY-RECONCILIATION-BACKUP-DESIGN.md` §§4–5.
- `docs/WP01-PR01-C03-01-F02-DUPLICATE-LOOKUP-AND-REVISION-BOUND-DIGEST-CANDIDATE-v2.md`.
- `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md` §§2G–2H, 2M.
- `docs/WP01-PR01-REMAINING-TECHNICAL-CLOSURE-QUEUE.md` C-02 / C05-F03 / C05-F04 / C05-F09.
