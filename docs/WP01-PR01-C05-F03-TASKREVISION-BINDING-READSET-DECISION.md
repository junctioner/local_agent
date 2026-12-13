# WP01 PR01 — C05-F03 TaskRevision Binding Read-Set Decision

- Status: **PROJECT-OWNER RECOMMENDED BOUNDARY ADOPTED — M2.9.3 OWNER-DEFINED RELATIONSHIP MAP STILL OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Decision authority: Project Owner, under the standing instruction to proceed with recommended values
- Assigned technical decision holder: M2.9.3 / TR-READ role (`bjw`, per project-owner role allocation)
- Independent reviewer: **NOT APPOINTED**
- Implementation authorization: **NOT GRANTED**

## 1. Decision and authority boundary

The project owner adopts the recommended boundary in this record. This is a project-level design direction, not a personal approval or authored decision by `bjw`. The M2.9.3 owner must still provide the owner-authored relationship/read-set mapping and exact contract disposition. Independent review remains pending.

The source contracts establish that the Launch Evidence verifier must read the exact immutable TaskRevision and any predicate-required binding facts through authoritative readers in the same RO-UoW snapshot. They also explicitly prohibit inferring relationships from current task state, projections, timestamps, sequence proximity, or convenient fields. The current sources do not enumerate a complete, field-level list of TaskRevision-to-binding foreign-key/reference relationships for the admitted predicate.

## 2. Adopted project-owner boundary

**Do not invent or add a separate generic BindingRepository, binding digest, binding table, TaskRevision field, or inferred relationship as part of C05-F03.**

The read set is constrained as follows:

1. **Exact TaskRevision identity:** resolve only the requested immutable `(task_id, request_revision)` key. The exact read returns the existing M2.9.2 TaskRevision facts; it does not select `TaskRecord.current_revision`.
2. **Revision-to-task identity:** verify the returned row's `task_id` and `request_revision` exactly equal the request identity. A mismatch is an integrity contradiction, not absence.
3. **Predicate-owned references only:** any additional binding fact may be read only where the approved Launch predicate and its owning Task/Policy/Authorization contract explicitly name the reference and its authoritative record type.
4. **Owner-defined reader:** resolve each such fact through the existing owning read capability, or through a read-only capability explicitly defined by that owning contract. Do not infer a repository name, method, field, foreign key, digest, or cardinality.
5. **Same snapshot:** every required record and association must be read through the same active RO-UoW connection and stable snapshot. No independent connection, projection fallback, cache, or out-of-band read is permitted.
6. **Closed read set:** the predicate owner must enumerate every required fact and its authoritative source before the verifier can claim a complete read. No extra reader may be added merely because a table or similarly named field exists.
7. **Missing/ambiguous relationship:** if the predicate requires a binding fact but no authoritative owning contract defines its identity and relationship, the read is incomplete/unverifiable and the gate remains blocked. Do not treat it as optional, absent, or satisfied by inference.

## 3. Proposed read-set mapping rule

The M2.9.3 owner must complete the following table against the exact approved Launch predicate revision. Blank or unresolved rows are blockers, not implicit exclusions.

| Predicate clause / reference | Required fact | Authoritative owning contract | Existing immutable record/type | Read capability | Association check | Same RO-UoW required |
|---|---|---|---|---|---|---|
| Exact TaskRevision identity | `task_id`, `request_revision`, digest and contract version | M2.9.2 + M2.9.3 | TaskRevision | TR-READ exact-revision reader | Composite identity equality | Yes |
| Revision-specific binding reference, if explicitly required | Only fields named by the predicate/owner contract | Must be cited by M2.9.3 owner | Must be named by owner | Must be named by owner | Must be defined by owner | Yes |
| Policy/authorization binding, if explicitly required | Only fields named by the applicable Policy/Authorization contract and predicate | Must be cited by its owner | Must be named by owner | Must be named by owner | Must be defined by owner | Yes |
| Projection, if explicitly required | Derived state plus source alignment metadata | Projection owner and predicate owner | Existing projection type | Existing read-only projection reader | Must be checked against authoritative source | Yes |

This table is a closure template, not a declaration that all optional rows are required. The predicate owner must explicitly mark each optional row REQUIRED or EXCLUDED and cite the exact predicate clause/contract. Exclusion must be reasoned, not inferred from the absence of an existing reader.

## 4. Exact TaskRevision reader boundary

The existing C-02 proposal remains the candidate exact reader:

```python
class TaskRevisionReadRepository(Protocol):
    def get_revision(
        self,
        task_id: TaskId,
        request_revision: int,
    ) -> TaskRevisionReadRecord | None: ...
```

The return record contains only the seven M2.9.2 TaskRevision facts:
- `task_id`;
- `request_revision`;
- `task_digest`;
- `canonical_payload_json`;
- `schema_version`;
- `source_type`;
- `created_at_utc`.

No binding-specific property is added to this record by C05-F03. The exact reader is enlisted in the existing RO-UoW contract, and all other required readers are added only when their owning contracts and the approved predicate identify them.

## 5. Failure semantics

- Exact revision absent from a complete, valid snapshot: candidate semantic outcome is exact-revision absence.
- Exact row identity mismatch: integrity contradiction; fail closed.
- Predicate-required binding reference missing, malformed, ambiguous, or unresolved: incomplete/unverifiable read; never silently treat as optional.
- Required owner-defined reader unavailable or not enlisted: incomplete/unverifiable read.
- Snapshot invalidated or any reader fails: discard the complete attempt read set; no partial result or cached fallback.
- Projection disagrees with authoritative source: follow the owning predicate/projection mismatch disposition; never let projection override the source.
- No semantic condition above is assigned a new error identifier here. M2.9.3 owner must map it to the authoritative taxonomy and retry/terminal disposition.

## 6. Source alignment and known limitation

AUTH-31.2.5 G-06 assigns the exact Task revision/binding read capability to M2.9.3 and says the current RO TaskReadRepository exposes TaskRecord.get only. AUTH-31.2.7 §§7 and 7.1 require exact immutable revision and predicate-required binding references through authoritative readers in the same RO-UoW, and explicitly leave exact identity/relationship rules to existing owning contracts.

AUTH-31.2.7 §7.2 separately identifies Evidence and Attempt as authoritative records whose task/attempt associations must be checked from the same snapshot. Those records are not reclassified as TaskRevision binding fields by this decision.

The reviewed C-02 candidate correctly avoids speculative binding fields, but the controlling material retrieved for this decision does not provide a complete clause-to-reference mapping for the Launch predicate. Therefore this record resolves the no-invention boundary only; it does not close the exact binding relationship list.

## 7. Required M2.9.3 owner disposition

The M2.9.3 owner must provide:
1. the exact approved Launch predicate revision used for this read case;
2. a completed §3 read-set table, marking each conditional binding row REQUIRED or EXCLUDED;
3. exact citations to the owning Task/Policy/Authorization contracts for every required reference;
4. existing immutable record/type and authoritative read capability for each reference;
5. exact association/cardinality/identity checks;
6. same-RO-UoW enlistment mapping;
7. authoritative error taxonomy and retry/terminal mapping for unresolved, missing, corrupt, or mismatched binding facts.

The owner may reject or revise this project-owner recommendation. No owner response is fabricated.

## 8. Gate disposition

| Gate | Status |
|---|---|
| Project-owner no-invention boundary | ADOPTED |
| Exact TaskRevision read identity boundary | RECOMMENDED; C-02 owner approval pending |
| Complete predicate-to-binding reference map | OPEN |
| M2.9.3 owner-authored exact-read contract | OPEN |
| Error taxonomy mapping | OPEN |
| Independent review | NOT PERFORMED |
| TaskRevision implementation authorization | NOT GRANTED |

## 9. Explicit non-authorization

This record does not claim `bjw` personal approval; does not amend M2.9.2/M2.9.3/AUTH-31.2.5/AUTH-31.2.7; does not add a BindingRepository, field, table, digest, foreign key, SQL, schema, migration, Protocol signature, adapter, or runtime behavior; does not claim Launch Evidence readiness or adapter conformance; does not run tests; does not appoint/contact a reviewer; does not authorize TaskRevision implementation, Executor activation, production credential issuance, or real process execution; and does not change PR #102 state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 7. 2026-12-14 predicate-scope closure addendum

AUTH-31.2.9 §4.2 and P-05 are the controlling predicate-specific clarification. For the currently admitted Launch Evidence case (Evidence `launch/native_host`, owning event `execution.start_failed@1`), the exact associations are Evidence.task_id + Evidence.execution_attempt_id, Attempt.task_id, and the event envelope associations. No approved Launch clause currently requires a TaskRevision-specific binding or policy binding.

**Disposition for the current Launch predicate: EXCLUDED / NOT REQUIRED.** Do not add a TaskRevision binding reader, generic BindingRepository, projection reader, or inferred relationship to the Launch read set. This is a positive scope exclusion grounded in AUTH-31.2.9, not an assumption that an unavailable relationship is optional.

The standalone TaskRevision exact-read contract remains unchanged: when a caller explicitly requests a revision, resolve the exact immutable `(task_id, request_revision)` key through the TaskRevision read port. This addendum does not remove or weaken that capability.

Reopen this exclusion only if the approved Launch predicate is amended to name a specific revision/binding fact and its authoritative owning contract identifies the record, relationship, reader and association check. Until then, no extra binding read is part of Launch verifier implementation.

**Status:** current Launch predicate binding-read-set scope CLOSED; TaskRevision exact-read adapter implementation remains a separate, not-yet-authorized implementation item.
