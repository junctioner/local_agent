# WP01 PR01-D — TaskRevision Exact Read Contract Reconciliation

- Status: **SEMANTIC REQUIREMENT ESTABLISHED; CONCRETE READ PORT AND IMPLEMENTATION EVIDENCE OPEN**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- Branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure`
- Nature: documentation-only contract reconciliation
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive decision

The repository already contains an authoritative semantic requirement for exact TaskRevision reads in AUTH-31.2.7. It requires the verifier to obtain the exact immutable revision and required binding facts through the same ReadOnlyUnitOfWork (RO-UoW), and prohibits inferring a revision from `TaskRecord.current_revision`, a projection, or a newer substitute.

M2.9.2 defines the durable identity as `(task_id, request_revision)`. M2.9.3 currently exposes only `TaskReadRepository.get(task_id) -> TaskRecord | None` in the RO-UoW, which is insufficient by itself to return the exact immutable revision. AUTH-31.2.7 explicitly leaves the exact Protocol name and signature to the owning contract revision; this reconciliation does not invent either.

**Disposition:** semantic requirement and ownership role are established; concrete TaskRevision read capability, its owner-authored Protocol/signature, adapter implementation, and adapter-level evidence remain OPEN. This is a contract/implementation gap, not a reason to add a second independent snapshot or to broaden the verifier's write capabilities.

## 2. Controlling sources

| Source | Blob SHA | Relevant authority |
|---|---|---|
| `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md` | `31440375e405d1468b1ae852e7fb210ad26b4f09` | `task_revisions` composite primary key `(task_id, request_revision)`; persisted canonical payload, digest, schema version and source; immutable revision rule. |
| `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md` | `609df3545d13d8a7520f126a952f880d0e1c11e8` | Task aggregate; writable `TaskRepository`; RO `TaskReadRepository.get(task_id)`; RO-UoW composition. |
| `docs/PR01-E-AUTH-31-2-5-M2-9-3-M2-9-6-READ-SIDE-GAP-REGISTER-AND-OWNERSHIP.md` | `00ecd7b722f4bdf6cd09a2b8a32faabb1e44df01` | G-06 exact Task revision/binding read capability; M2.9.3 owner accountable. |
| `docs/PR01-E-AUTH-31-2-4-READONLY-UOW-SNAPSHOT-AND-CONSISTENCY-CONTRACT-CLOSURE.md` | `3e5302134409be38bdee8f6d6c47944e7f6d51f3` | One stable snapshot for the complete predicate read set; no mixed snapshots. |
| `docs/PR01-E-AUTH-31-2-7-M2-9-3-READONLY-UOW-READ-SIDE-INTEGRATION-CONTRACT-CLOSURE.md` | `06430276611bdb9fa37254ca327e13c335419631` | Exact revision/binding must be exposed read-only and enlisted in one RO-UoW; no inferred revision or substitute. |
| `docs/WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-CONTRACT-RECONCILIATION.md` | `672487d9c99d499503f52610b57d664db31f2560` | Version-bound TaskRevision digest requirement confirmed; byte-level envelope and version mapping remain unresolved. |
| `docs/WP01-PR01-D-TASKREVISION-DURABLE-PERSISTENCE-BOUNDARY-AUDIT.md` | `2f4f53df213031c4183516db9abe23eee0f59e97` | Current Host TaskStore is not the designed immutable TaskRevision store; no concrete persistence/read adapter identified. |

## 3. Contract reconciliation

### 3.1 Exact revision identity

M2.9.2 defines `task_revisions` with:

- `task_id`;
- `request_revision`;
- `task_digest`;
- `canonical_payload_json`;
- `schema_version`;
- `source_type`;
- `created_at_utc`.

The primary key is `(task_id, request_revision)`. Revisions start at 1 and are immutable; a changed request creates a new revision rather than overwriting an existing one. This establishes the intended durable identity of a revision.

This does not by itself establish a callable read API or prove that the table exists in the current runtime.

### 3.2 Existing RO read surface is insufficient

M2.9.3 currently specifies:

`TaskReadRepository.get(task_id: TaskId) -> TaskRecord | None`

The corresponding RO-UoW exposes `tasks`, `results`, `projections`, and `legacy_results`. It does not expose a separately specified TaskRevision reader. Returning a TaskRecord is not equivalent to returning the immutable revision referenced by a predicate.

AUTH-31.2.7 §7.1 explicitly confirms that `TaskReadRepository.get(task_id)` alone does not prove the exact immutable TaskRevision or policy/binding facts have been read.

### 3.3 Existing exact-read semantic rule

AUTH-31.2.7 §7.1 requires a read-only capability sufficient to resolve the exact revision/binding references already defined by the Task and policy contracts. It expressly prohibits:

- guessing the revision from `current_revision`;
- inferring a binding from a projection;
- substituting a newer revision when the predicate refers to a specific revision.

The exact identity and relationship rules must come from the existing owning contracts. AUTH-31.2.7 does not add a TaskRevision field, new binding digest, or repository signature.

### 3.4 Ownership

AUTH-31.2.5 assigns G-06, exact Task revision/binding read capability, to the **M2.9.3 owner**. AUTH-31.2.7 reiterates that the M2.9.3 owner owns read-only capability exposure, including Task revision reads, and adapter evidence.

This identifies the accountable design-owner role, not a named individual or team identity. It is not evidence that the owner has supplied a final Protocol signature or implementation.

### 3.5 Snapshot requirement

AUTH-31.2.4 and AUTH-31.2.7 require all predicate-required records to be observed in one stable logical snapshot owned by one RO-UoW. The TaskRecord, exact TaskRevision, binding facts, Evidence, Attempt, event ledger, ledger head, transaction metadata and any required projections must not be assembled from independently opened connections or snapshots.

The exact revision read capability must therefore be enlisted in the same RO-UoW and use its connection/snapshot. It must not open its own connection, use a cached pre-UoW revision, or fetch a revision after leaving the UoW.

## 4. What is closed and what remains open

| Item | Status | Evidence / reason |
|---|---|---|
| Durable revision identity | SEMANTICALLY DEFINED | M2.9.2 composite key `(task_id, request_revision)`. |
| Revision immutability | DESIGN REQUIREMENT DEFINED | M2.9.2 no UPDATE/DELETE; new content creates new revision. |
| Exact revision required for the admitted read case | SEMANTICALLY DEFINED | AUTH-31.2.7 §7.1. |
| No inference from current revision/projection/newer revision | CLOSED AS A SEMANTIC RULE | AUTH-31.2.7 §7.1. |
| One-snapshot enlistment | CLOSED AS A SEMANTIC RULE | AUTH-31.2.4 and AUTH-31.2.7. |
| Accountable owner role | IDENTIFIED | M2.9.3 owner, per AUTH-31.2.5 and AUTH-31.2.7. |
| Concrete read-only Protocol name/signature | OPEN | AUTH-31.2.7 deliberately leaves exact name/signature to owner-authored contract revision. |
| Exact key input and returned immutable read representation | OPEN | Must be defined by owner against existing Task/policy identity relationships; no new fields inferred here. |
| Missing-revision vs invalid-reference vs incomplete-read disposition | OPEN | Must distinguish valid absence in a complete snapshot from read failure/incomplete data, consistent with AUTH-31.2.4. |
| Concrete adapter bound to RO-UoW connection/snapshot | NOT IDENTIFIED | No concrete persistence/read adapter found in reviewed Host tree. |
| Durable TaskRevision table and migration | NOT IMPLEMENTED IN REVIEWED HOST TREE | Current TaskStore has one row per task ID; prior durable-persistence audit. |
| Adapter integration evidence | NOT PROVIDED | No implementation tests executed or claimed in this documentation-only stage. |

## 5. Required owner-authored closure package

The M2.9.3 owner should revise the controlling M2.9.3 contract (or identify an already-approved authoritative revision) to close G-06. The revision must define, without changing existing Task/policy identity semantics:

1. The read-only capability exposed through RO-UoW that resolves the exact immutable TaskRevision required by the caller's already-approved reference.
2. The input identity and the returned immutable record/read representation, including how the returned revision identity is checked against the requested identity.
3. How the required policy/binding facts are resolved from their existing authoritative contracts, without inventing duplicate fields or relying on projections as authority.
4. How the reader is enlisted in the active RO-UoW and demonstrably uses its single connection and stable snapshot.
5. Distinct outcomes for a valid complete-snapshot absence, a contradictory/mismatched identity, an unsupported version, an incomplete read, and an unavailable/invalidated snapshot, using the existing error taxonomy and owner decisions.
6. How canonical payload, stored schema/canonicalization version, and digest metadata are returned together for later verification under the separately approved TaskRevision digest-envelope contract.
7. The integration evidence required to prove exact revision lookup, no substitution, immutability, and same-snapshot behavior.

This is a required deliverable checklist, not a proposed method signature or a new schema.

## 6. Dependency ordering

1. Obtain the M2.9.3 owner's exact-read contract closure for G-06.
2. Separately obtain the TaskRevision digest-envelope owner decision already requested in `WP01-PR01-D-TASK-REVISION-DIGEST-ENVELOPE-OWNER-DECISION-REQUEST.md`. The M2.9.3 read-port owner role must not be presumed to own the digest algorithm decision.
3. Reconcile both approved contracts so the exact revision read returns enough stored version metadata to verify the exact record under its own approved digest profile.
4. Only after implementation authorization, implement durable revision persistence, the exact read adapter and RO-UoW enlistment.
5. Prove with adapter-level integration tests: exact `(task_id, request_revision)` lookup; no fallback to current/newer revision; recomputation under the stored approved profile; stable same-snapshot read; immutable record constraints; and explicit absence/error behavior.
6. Re-run the durable-persistence boundary audit against the exact implementation commit.

## 7. Gate disposition

**G-06: SEMANTIC REQUIREMENT CLOSED; OWNER CONTRACT SIGNATURE AND IMPLEMENTATION EVIDENCE OPEN.**

**TaskRevision exact-read implementation gate: NOT PASSED.**

**TaskRevision digest-envelope gate: remains independently OPEN.**

These gates must not be conflated. A correct exact-read port cannot compensate for an undefined digest profile; an approved digest profile cannot prove that an immutable revision is durably stored and read through the authoritative store.

## 8. Explicit non-authorization

This reconciliation is documentation-only. It does not:

- invent a Python Protocol name, method signature, additional field, digest, or binding relationship;
- modify TaskRequest, TaskRevision, schema, migrations, Ports, repositories, adapters, or UoW;
- claim that SQLite TaskRevision persistence or exact revision reads are implemented;
- execute tests or CI, enable Executors, issue credentials, or change `execution_enabled=false`;
- authorize merging PR #102, closing it, or changing its Draft state.

**Final result:** the exact TaskRevision read semantics already exist in AUTH-31.2.7, and the M2.9.3 owner role is assigned. The remaining task is an owner-authored concrete read-port contract plus adapter proof—not another independently invented read architecture. All execution and credential safety boundaries remain unchanged.