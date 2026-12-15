# WP01 PR01 C-06 — Current Contract Alignment and Remaining Technical Gaps

- Date: 2026-12-15
- Branch: `design/clea-v1-b01-ddl`
- Status: **ALIGNMENT REVIEW COMPLETE; NORMATIVE DIGEST ENVELOPE AND EXACT-READ CONTRACT STILL OPEN**
- Purpose: consolidate already-adopted project positions, identify stale examples and prevent implementation from silently choosing missing byte-level behavior.
- This is a technical design delta. It is not a claim of personal approval by any named technical role, independent review, or implementation authorization.

## 1. Controlling decisions and precedence

The current controlling adoption record is `docs/WP01-PR01-PROJECT-OWNER-TECHNICAL-DECISION-ADOPTION-RECORD.md`.

Where an older design example conflicts with the adopted record, the adopted record controls the current candidate direction. Historical source documents remain preserved; this delta does not rewrite their historical context.

## 2. Canonicalization and persisted ContractVersion alignment

The following positions are already adopted:

1. Task Protocol payload canonicalization uses RFC 8785 / JCS.
2. The existing PR01-D canonicalization identifier remains exactly `rfc8785/1`.
3. `canonical-json/1` is not an alias and must not be inferred as equivalent.
4. The existing PR01-D payload digest remains SHA-256 over JCS canonical payload bytes. Its historical meaning is preserved.
5. TaskRevision uses a distinct, version-bound `task_digest`; it is not the PR01-D payload digest.
6. The existing `task_revisions.schema_version` column remains the persisted selector; no separate digest-profile column is added in the adopted proposal.
7. The adopted candidate composite ContractVersion is exactly:

   `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`

8. The selector is case-sensitive and must map one-to-one to the Task Protocol schema, canonicalization profile/version, and TaskRevision digest profile/version. Unknown, partial, ambiguous, unsupported, or legacy-unmapped values fail closed.

### Stale example requiring supersession

M2.9.3 §4.3 currently gives `task-schema/1.0+canonical-json/1` as an example. That example predates the adopted CAN-02/CAN-03 and F01 positions. It must not be used as an accepted persisted value or compatibility alias. The current candidate value is the three-component string above.

## 3. Current TaskRevision persistence shape

M2.9.2 §4.3 currently defines:

- `task_id` and `request_revision` as the composite primary key;
- `task_digest` as a 64-character digest, unique within a task;
- `canonical_payload_json` as TEXT;
- `schema_version` as TEXT NOT NULL;
- `source_type` as a constrained source marker;
- immutable revision rows (no UPDATE/DELETE);
- `UNIQUE(task_id, task_digest)`.

The project-owner adopted duplicate semantics retain this uniqueness constraint:
- identical canonical payload under the same complete ContractVersion is an idempotent duplicate of the existing immutable revision;
- no new revision is allocated and the current-revision pointer is not advanced;
- changed payload or a different approved complete ContractVersion may produce a distinct revision;
- matching digest with contradictory payload bytes or contract facts is an integrity contradiction and fails closed.

No new digest-profile column is required by the adopted selector proposal.

## 4. Explicitly unresolved: TaskRevision digest envelope

DIG-04, DIG-05 and DIG-06 remain OPEN. No exact formula is adopted by this delta.

The missing normative content is:
- exact envelope field set and field order;
- exact field value grammar and UTF-8 encoding;
- exact serialization and framing, including length widths and byte order if length framing is used;
- exact domain-separation bytes, or explicit normative absence;
- exact hash input byte sequence;
- exact digest profile compatibility and rejection behavior;
- worked byte trace and golden vectors derived only after the complete formula is fixed.

The following must not be inferred:
- concatenation versus length-prefix framing;
- delimiters or separators;
- a domain-separation prefix;
- whether canonical payload bytes are embedded directly or represented by a digest;
- any equivalence to the Audit Event hash envelope;
- any alias between `canonical-json/1` and `rfc8785/1`.

The current PR01-D `SHA-256(canonical_payload_bytes)` remains the historical payload digest and is not a substitute for the new TaskRevision envelope.

## 5. Exact-read contract: adopted invariants versus missing interface

Adopted invariants:
- exact lookup key is `(task_id, request_revision)`;
- read occurs through the active read-only UoW and its single consistent snapshot/connection;
- returned identity must equal the requested identity;
- no substitution from `current_revision`, projections, or newer revisions;
- read failure, unsupported data, incomplete read, missing required reader, and snapshot invalidation cannot be converted to `None`, valid absence, or negative verification;
- valid absence is permitted only after a complete authoritative lookup in a valid stable snapshot and only where the owning predicate defines absence as meaningful;
- additional binding facts may be read only when required by an authoritative predicate and through their owning reader in the same snapshot.

Still required for C-02:
- exact Protocol name and method signature;
- immutable return record fields;
- complete predicate-to-reference/read-capability/association-check map;
- exact outcome-to-existing-Application-error mapping;
- retry eligibility, with any retry starting a new RO-UoW and repeating the complete read set.

No new ReasonCode, DomainError identifier, exception class, generic BindingRepository, binding table, or inferred relationship is introduced here.

## 6. Fresh-only schema scope and historical TaskStore

The active WP02 acceptance is for the fresh/empty profile only. The legacy TaskStore v0 profile is not runnable and has not been accepted for import.

The project direction for the current design is to use the new schema and not make historical table layouts or historical rows a prerequisite for the new implementation. Therefore:
- no legacy TaskStore data import is required to implement the fresh profile;
- no historical digest may be relabeled, inferred, or rewritten;
- legacy import/Path C design is not an implementation prerequisite for the fresh-profile WP01/WP02 contract;
- legacy-source handling remains excluded until separately reintroduced with an explicit product requirement and a complete contract.

This scope statement does not delete historical design records or change the accepted WP02 manifest. A later cleanup must reconcile stale legacy-import prose and source markers without changing the already-accepted fresh schema fingerprint silently.

## 7. C-03 schema alignment result

**Partially aligned; not closed.**

Already aligned at the current candidate level:
- composite TaskRevision identity;
- persisted selector uses existing `schema_version`;
- separate historical payload digest and version-bound TaskRevision digest;
- per-task digest uniqueness and duplicate semantics;
- immutable canonical payload text and revision rows.

Still blocked by:
1. DIG-04–DIG-06 envelope definition, which determines the exact `task_digest` value;
2. final exact-read return contract and binding requirements;
3. TEXT adapter byte-round-trip evidence, which can only be produced after the adapter exists under separate implementation authorization;
4. cross-document reconciliation of the stale `canonical-json/1` example and legacy-only source/migration clauses;
5. final DDL/manifest consistency check after the contract is frozen.

No DDL, migration SQL, manifest, schema fingerprint, runtime code, or test expectation is changed by this delta.

## 8. Ordered remaining work

1. Freeze the byte-exact TaskRevision digest envelope (DIG-04–DIG-06) without changing the existing PR01-D payload digest.
2. Complete the exact-read Protocol and outcome contract (C-02) using only existing authoritative outcome taxonomy; document any truly missing taxonomy as a blocker rather than inventing identifiers.
3. Reconcile M2.9.2 fields and source/migration clauses against the frozen contracts (C-03).
4. Produce the authorized implementation-readiness assessment for WP01 E1.
5. Only after WP01 E1 passes may WP03 implementation be reconsidered.

## 9. Safety and status

- WP00 E1: PASS / CLOSED.
- WP02 E1: PASS — fresh/empty profile only.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`.
- All Executors remain disabled.
- Production Credential Issuer remains disabled.
- No TaskRevision implementation, database migration, Executor activation, production credential issuance, or process execution is authorized by this document.
