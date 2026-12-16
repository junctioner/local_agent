# WP01 PR01 — M2.9.2 TaskRevision Schema Alignment Candidate v1

- Status: **PROJECT-OWNER DESIGN BASELINE — FIELD ALIGNMENT ADOPTED; NO DDL/IMPLEMENTATION AUTHORIZED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR: #102
- Intended decision holder: M2.9.2 Schema / Migration role (`bjw`, per project-owner role allocation)
- Inputs: TR-DIGEST candidate v1; TR-READ exact-revision Port candidate v1
- Independent review: **NOT COMPLETED**
- DDL / migration implementation: **NOT AUTHORIZED**

## 1. Purpose and boundary

This document checks whether the existing M2.9.2 `task_revisions` design can persist the proposed TaskRevision digest and exact-read representation without silently changing established identity or migration semantics.

This is the project-owner's design reconciliation of the selected TR-DIGEST and TR-READ directions. It records logical field semantics only; it does not amend physical DDL or authorize schema/migration implementation.

## 2. Controlling existing schema

M2.9.2 §4.3 currently defines:

```sql
CREATE TABLE task_revisions (
    task_id                 TEXT NOT NULL,
    request_revision        INTEGER NOT NULL CHECK (request_revision > 0),
    task_digest             TEXT NOT NULL CHECK (length(task_digest) = 64),
    canonical_payload_json  TEXT NOT NULL,
    schema_version          TEXT NOT NULL,
    source_type             TEXT NOT NULL CHECK (
        source_type IN ('extension_request', 'host_import', 'legacy_migration')
    ),
    created_at_utc          TEXT NOT NULL,
    PRIMARY KEY (task_id, request_revision),
    UNIQUE (task_id, task_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;
```

Existing invariants include immutable revisions (no UPDATE/DELETE), new content creates a new revision, and `task_digest` binds the canonicalization version. The database length check alone does not enforce lowercase hexadecimal characters or prove that the digest was correctly computed.

## 3. Candidate field-by-field alignment

| Existing field / rule | Candidate interpretation | Disposition |
|---|---|---|
| `task_id` | Task aggregate identity; not part of the proposed content-and-contract digest envelope | RETAIN |
| `request_revision` | Positive immutable revision ordinal; part of composite primary key; not part of proposed digest envelope | RETAIN |
| `task_digest` | 64-character lowercase hex SHA-256 of the approved version-bound JCS envelope | RETAIN COLUMN; application-level format and recomputation validation required |
| `canonical_payload_json` | Exact RFC 8785/JCS canonical payload JSON text; parse and re-canonicalize must reproduce the stored UTF-8 bytes exactly | RETAIN COLUMN; storage round-trip proof required |
| `schema_version` | Candidate composite value `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` | RETAIN COLUMN; exact-match three-part registry key |
| `source_type` | Existing controlled source classification | RETAIN; not part of digest envelope |
| `created_at_utc` | Existing creation metadata | RETAIN; not part of digest envelope |
| Composite primary key | `(task_id, request_revision)` | RETAIN |
| Unique `(task_id, task_digest)` | Within a task, equal content-and-contract digest remains a duplicate-content identity | RETAIN; project-owner idempotency semantics adopted |
| No UPDATE/DELETE | Existing revision rows are immutable | RETAIN |

No additional digest-profile column is required by this baseline; `schema_version` selects the full three-part contract tuple through an exact-match registry. The candidate uses the existing `task_digest` column for the version-bound TaskRevision digest. PR01-D's historical payload digest remains a distinct legacy/compatibility concept and must not be silently copied into or substituted for this field.

## 4. Digest and schema-version consistency

If and only if TR-DIGEST candidate v1 is approved without modification:

- Task Protocol schema version: `task-schema/1.0`;
- canonicalization profile: `rfc8785/1`;
- persisted composite `schema_version`: `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`;
- digest profile: `clea-task-revision-jcs-sha256-v1`;
- `task_digest`: lowercase 64-character hexadecimal SHA-256 result over the exact candidate envelope bytes.

The stored `schema_version` is the authoritative exact-match registry key for the complete tuple `(task_schema_version, canonicalization_version, digest_profile)`. The canonical tuple is `task-schema/1.0`, `rfc8785/1`, and `clea-task-revision-jcs-sha256-v1`, represented by the literal `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`. No additional digest-profile column is required for this baseline because the existing field selects all three values through a strict one-to-one registry. The value is opaque: implementations must not parse loosely, accept aliases, or substitute current defaults. Unknown values fail closed.

A version mapping must be deterministic and one-to-one for each supported contract. Unknown or ambiguous mappings fail closed.

## 5. Canonical payload storage requirements

The existing `TEXT NOT NULL` column can represent the canonical JSON document, but the SQL type declaration alone does not prove byte-exact round-trip behavior.

The adapter/storage contract must establish:

1. The application writes the exact UTF-8-decoded JCS serialization as the stored text value.
2. A read returns text that re-encodes to exactly the same UTF-8 bytes.
3. No normalization, pretty-printing, key reordering, newline insertion, or lossy conversion occurs between canonicalization and persistence.
4. A read-side verifier parses strictly and recomputes JCS; if the recomputed bytes differ from the stored text's UTF-8 bytes, the revision is rejected rather than repaired.
5. Malformed UTF-8 at the storage boundary, invalid JSON, duplicate keys, unsupported numeric values, and non-canonical payload text fail closed.
6. The adapter proves these behaviors with integration tests after implementation is separately authorized.

No database encoding assumption substitutes for this adapter evidence.

## 6. Exact-read compatibility

The TR-READ candidate proposes returning all existing M2.9.2 fields as one immutable read representation:

- `task_id`;
- `request_revision`;
- `task_digest`;
- `canonical_payload_json`;
- `schema_version`;
- `source_type`;
- `created_at_utc`.

The query must use the exact composite key. The returned identity must match the requested identity. A complete-snapshot absence may be represented as `None`; adapter failures, corrupt rows, unsupported versions, or incomplete reads must not be collapsed into absence.

The reader must be enlisted in the active RO-UoW and use its connection/snapshot. This does not establish that the current Host implements the table or reader.

## 7. Uniqueness and revision semantics

The existing `UNIQUE(task_id, task_digest)` constraint means a task cannot have two revision rows with the same digest. Under the candidate envelope, digest identity is content plus contract version, not row identity.

Adopted project-owner duplicate-content semantics:

1. Re-submitting identical canonical payload under the same Task Protocol and canonicalization/digest profile yields the same digest and is treated as duplicate content for that task.
2. The same logical payload under a different contract/profile version yields a different digest if that version difference is included in the approved envelope.
3. A changed payload yields a different digest under the same contract, subject to SHA-256 collision-resistance assumptions.
4. The schema does not permit storing two distinct revision ordinals for the same task with the same digest. This is consistent with the candidate's content-based duplicate interpretation but must be confirmed against the authoritative revision/idempotency rules.
5. `task_id` and `request_revision` remain the authoritative row identity even though they are not digest inputs.

Retain `UNIQUE(task_id, task_digest)`. The adopted project semantics are: identical canonical payload under the same complete three-part contract tuple is an idempotent duplicate and resolves to the existing immutable revision; it does not allocate another revision. A digest match with different payload or contract facts is an integrity contradiction and fails closed.

## 8. Historical data and migration constraints

1. Existing PR01-D payload digests retain their original meaning: SHA-256 over JCS canonical payload bytes.
2. Existing `payload_sha256` values in the legacy Host TaskStore must not be re-labelled as the new TaskRevision envelope digest.
3. Legacy task, conflict and result facts remain preserved; unverified result reports are not promoted to verified results.
4. Historical rows without authoritative schema/profile metadata must not be assigned `clea-task-revision-jcs-sha256-v1` by inference.
5. No historical digest rewrite or silent backfill is permitted.
6. Any historical transformation requires a separately specified mapping, source inventory, backup, migration ledger, row/content reconciliation, and fail-closed handling.
7. Existing immutable migration files/checksums are not edited; any future schema change is a new forward migration after separate authorization.

## 9. Candidate schema decisions required from owner

| Decision | Candidate recommendation | Status |
|---|---|---|
| Retain composite PK `(task_id, request_revision)` | Yes | PROJECT DESIGN BASELINE ADOPTED |
| Retain current seven persisted fields | Yes | PROJECT DESIGN BASELINE ADOPTED |
| Use `task_digest` for new version-bound digest | Yes | PROJECT DESIGN BASELINE ADOPTED |
| Use `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1` as composite schema_version | Yes; exact-match opaque registry key | PROJECT DESIGN BASELINE ADOPTED; validator compatibility must be checked before implementation |
| Persist digest profile separately | No; `schema_version` exact-maps the complete tuple | CLOSED FOR DESIGN; no extra column |
| Retain `UNIQUE(task_id, task_digest)` | Yes; identical payload+contract is idempotent | PROJECT DESIGN BASELINE ADOPTED |
| Enforce lowercase hex and digest recomputation | Application/domain/adapter contract; SQL check may be considered only in a separately reviewed schema revision | OPEN |
| Preserve canonical JSON byte round-trip | Mandatory adapter invariant | SEMANTIC REQUIREMENT; EVIDENCE PENDING |
| Preserve historical digests and records | Yes; no silent reinterpretation | Project-owner position adopted; procedure/review pending |

## 10. Dependencies and exit criteria

Design alignment is complete at the project-owner level for the existing seven fields, composite identity, three-part version selector, digest storage, exact-read row shape, duplicate-content semantics, and historical no-invention boundary. Remaining technical work is limited to checking the existing ContractVersion validator/registry compatibility, resolving the separate deferred-import Path C physical representation, and obtaining adapter evidence when implementation is separately authorized. These are technical dependencies, not approval or reviewer gates.

## 11. Explicit non-authorization

This document records the adopted logical design baseline but does not amend M2.9.2 physical DDL, alter constraints, create migrations, modify runtime code or adapters, generate golden vectors, execute tests/CI, authorize TaskRevision implementation, activate Executors, issue production credentials, enable process execution, merge PR #102, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled.


## 12. Superseding C-03 / F01 ContractVersion closure — 2026-12-16

The authoritative decision is `docs/WP01-PR01-C05-F01-C03-CONTRACTVERSION-REGISTRY-AND-COMPATIBILITY-CLOSURE.md`.

The seven-field M2.9.2 row remains unchanged. `schema_version` stores the exact opaque selector `task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1`; no additional digest-profile column is introduced. Its registry descriptor explicitly maps to `task-schema/1.0`, `rfc8785/1`, and `clea-task-revision-jcs-sha256-v1`. The key is resolved by exact lookup, never split, normalized, aliased or defaulted. The shared ContractVersion type is lexical-only; the TaskRevision registry is an immutable Application mapping.

**C-03/F01 design status: CLOSED.** Runtime ContractVersion implementation, registry integrity tests, C-01 golden vectors and adapter evidence remain unimplemented acceptance work. Historical and two-part values remain unmapped; no historical rewrite is authorized or implied.
