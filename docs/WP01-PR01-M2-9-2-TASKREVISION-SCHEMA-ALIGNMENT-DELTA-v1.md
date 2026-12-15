# WP01 PR01 — M2.9.2 TaskRevision Schema Alignment Delta v1

- Date: 2026-12-15
- Repository: `junctioner/local_agent`
- Branch: `design/clea-v1-b01-ddl`
- Status: **AUTHOR-SIDE ALIGNMENT PROPOSAL — NOT ADOPTED; NOT IMPLEMENTATION AUTHORIZATION**
- Scope: C-03 field-level alignment of M2.9.2 TaskRevision schema with current owner-adopted principles and the two candidate contracts.
- Baseline reviewed: `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`
- Related candidates: `docs/WP01-PR01-DIGEST-ENVELOPE-CANDIDATE-v1.md`; `docs/WP01-PR01-TASKREVISION-EXACT-READ-PROTOCOL-CANDIDATE-v1.md`.

## 1. Executive result

The existing M2.9.2 `task_revisions` table is a useful structural starting point, but it is **not yet aligned sufficiently to freeze**. Several column-level decisions can be retained, while two cross-contract blockers must be resolved before a normative DDL amendment:

1. The Digest Envelope Candidate v1 includes `request_revision` in the hash input, while the already-adopted F02 duplicate rule requires identical canonical payload under the same complete ContractVersion to resolve to the existing revision without allocating a new revision. If the digest includes the newly allocated revision, the same payload at a later revision produces a different digest and cannot itself identify the duplicate. The duplicate comparison key and digest semantics therefore conflict unless the command computes a separate pre-allocation identity or the digest formula changes. Neither is currently adopted.
2. M2.9.2 still contains legacy import, `legacy_migration` source type, and legacy snapshot/migration behavior. The current project direction is fresh-only/new schema with no historical-data import. Those clauses must be removed from the active target design or explicitly marked superseded; they must not leak into the new schema's active source vocabulary or migration sequence.

No DDL is changed by this document. The recommended outcome is to retain the existing composite primary key and core immutable payload fields, resolve the digest/duplicate conflict, then issue a clean fresh-install schema baseline rather than patching the old migration plan piecemeal.

## 2. Field-by-field alignment

| M2.9.2 field / constraint | Existing design | Alignment finding | Proposed disposition |
|---|---|---|---|
| `task_id` | TEXT NOT NULL; part of PK and FK to tasks | Matches exact-read key and TaskId value object boundary. | RETAIN; application adapter validates canonical TaskId representation. |
| `request_revision` | INTEGER NOT NULL CHECK > 0; part of PK | Matches exact-read key. SQLite INTEGER is signed 64-bit. | RETAIN; tighten semantic upper bound to 2^63-1 in application contract (already inherent in SQLite INTEGER); reject bool/non-int at Python boundary. |
| `task_digest` | TEXT NOT NULL; length 64 | Correct distinct field, but length-only check permits non-hex and uppercase values. Digest profile remains unadopted. | RETAIN field; after digest adoption require exactly 64 lowercase ASCII hex chars in both adapter and DDL CHECK. Do not freeze formula yet. |
| `canonical_payload_json` | TEXT NOT NULL | Matches exact-read candidate field, but TEXT alone does not prove canonical UTF-8 byte round trip. | RETAIN; require strict UTF-8 encode/decode round trip at persistence boundary; no normalization/re-serialization; add a bounded byte-size CHECK only after the authoritative payload-size limit is identified. |
| `schema_version` | TEXT NOT NULL | Owner-adopted composite ContractVersion selector; exact candidate value already documented elsewhere. | RETAIN column; normative CHECK/registry must enforce complete case-sensitive selector. Unknown selector fails closed. Do not add a separate digest-profile column. |
| `source_type` | `extension_request`, `host_import`, `legacy_migration` | `legacy_migration` is incompatible with fresh-only target scope. `host_import` is ambiguous without an approved import source contract. | Proposed active v1 vocabulary: `extension_request` only, unless a separately approved non-legacy source is defined. Remove legacy migration from the fresh schema. |
| `created_at_utc` | TEXT NOT NULL | Compatible with immutable record, but timestamp formatting must remain consistent with project-wide UTC RFC3339 rule. | RETAIN; validate exact UTC millisecond form at application boundary. |
| PK `(task_id, request_revision)` | Composite primary key | Exactly matches authoritative exact-read identity. | RETAIN. |
| UNIQUE `(task_id, task_digest)` | Per-task digest uniqueness | Potentially compatible only after digest semantics and duplicate detection are reconciled. A digest that includes revision cannot be the same-payload duplicate key across proposed revisions. | HOLD; do not remove or freeze until DIGEST/F02 reconciliation is explicit. |
| FK `task_id` → `tasks` | Deferred FK | Supports task anchor relation. | RETAIN only if the new fresh schema keeps task anchor + revision lifecycle atomic in one transaction. |
| immutable UPDATE/DELETE triggers | Required by prose, trigger definitions elsewhere | Prose requirement exists; actual exact trigger inventory and trigger SQL must be included in final DDL manifest. | RETAIN and make executable trigger inventory authoritative; test exact catalog and mutation rejection. |

## 3. Digest / duplicate semantic conflict — blocking

The candidate Digest Envelope v1 hashes:

`DOMAIN || ContractVersion || TaskId || request_revision || JCS payload bytes`

with fixed framing and SHA-256.

The owner-adopted F02 rule says:

- same canonical payload under the same complete ContractVersion is an idempotent duplicate;
- return the existing immutable revision;
- do not allocate a new revision;
- do not advance `current_revision`.

These statements are not automatically compatible if the candidate digest includes `request_revision`. For the same TaskId, ContractVersion, and payload, changing request_revision changes the envelope and therefore changes the digest.

Required resolution before DDL freeze:

**Preferred resolution to evaluate:** define duplicate identity before revision allocation using the tuple `(task_id, complete ContractVersion, exact canonical payload bytes)`; perform that authoritative comparison within the write UoW; if a match exists, return the existing revision and its stored task_digest. Only when no duplicate exists allocate the next request_revision and compute the revision-bound digest. The unique `(task_id, task_digest)` constraint then protects stored digest collisions/contradictions but is not the duplicate-detection mechanism.

This preferred approach still requires confirmation that:
- the write path has a deterministic, same-transaction duplicate query;
- the schema can efficiently support it without introducing an unapproved persisted digest-profile column or payload-derived lookup index;
- a digest match with different payload/ContractVersion facts remains an integrity contradiction;
- exact byte equality is defined by the adopted TEXT adapter contract.

Alternative: remove `request_revision` from the digest envelope so identical content and ContractVersion produce a stable digest. This is a different digest contract and must not be silently substituted for Candidate v1.

**Disposition:** C-01/DIG-04–DIG-06 and C-03 remain OPEN until this conflict is resolved in the controlling adoption record.

## 4. Fresh-only schema and migration boundary

The current M2.9.2 document still describes a historical upgrade path, legacy snapshots, `legacy_migration` source rows, legacy import tests, and version-2 task/conflict import.

That material is not part of the current target implementation scope. The new baseline must:

1. create a fresh database only;
2. apply the newly defined schema migration sequence to an empty database;
3. not inspect, rename, import, copy, reconcile, or reinterpret legacy TaskStore tables or historical rows;
4. not create `legacy_tasks`, `legacy_task_conflicts`, or `legacy_task_results` as part of the fresh schema;
5. not permit `legacy_migration` as a TaskRevision source type;
6. fail closed if the target database path already contains an unrecognized/non-empty database, rather than silently treating it as fresh or overwriting it.

A database with legacy tables is outside this fresh-install path. No historical-data migration is required by this project direction. This proposal does not specify a compatibility mode.

The fresh-only boundary must be applied consistently to the schema document, migration manifest, initialization state machine, tests, and Host admission policy. It is not sufficient to change only the TaskRevision CHECK constraint.

## 5. Tasks ↔ TaskRevision relationship

M2.9.2 currently defines a deferred composite FK from `tasks(task_id, current_revision)` to `task_revisions(task_id, request_revision)`, and a deferred FK from `task_revisions.task_id` back to `tasks.task_id`.

This is a cyclic deferred relationship. It can be satisfied within a single transaction by inserting the task anchor and its first revision before commit, but the contract must explicitly require that atomic lifecycle. No committed task anchor may exist without its current revision, and no revision may exist without its task anchor.

For the exact-read Protocol:

- the exact reader queries `task_revisions` by its composite PK only;
- it must not join to `tasks.current_revision` to select a revision;
- a join may be used only for a separate predicate that explicitly requires task-anchor facts, and then it must use the same RO-UoW snapshot;
- a valid exact-key absence is determined by the authoritative `task_revisions` lookup, not by the current pointer.

The current pointer remains a separate task-level convenience/aggregate invariant, not an exact-read selector.

## 6. Index and query alignment

The composite primary key `(task_id, request_revision)` already supports the exact-read lookup. An additional index on `(task_id, request_revision DESC)` duplicates the same leading key and is unlikely to add value for exact equality lookup.

Proposed disposition:
- retain the composite primary key as the exact-read access path;
- remove the redundant `idx_task_revisions(task_id, request_revision DESC)` unless a measured query plan for a distinct list/history query demonstrates a need;
- if a history query is required, define its ordering/limit contract separately and use EXPLAIN QUERY PLAN evidence before adding an index;
- retain `UNIQUE(task_id, task_digest)` only after the digest/duplicate conflict in §3 is resolved.

Do not add an index merely because it appears in a generic minimum-index checklist.

## 7. TEXT storage and byte-round-trip contract

The exact-read candidate returns `canonical_payload_json` as stored TEXT. The owner-adopted F05 acceptance criteria require exact equality between canonical UTF-8 bytes supplied at the persistence boundary and strict UTF-8 encoding of the text returned by the supported adapter.

The schema alone cannot prove this. The final persistence contract must require:
- input is already RFC 8785/JCS canonical UTF-8 bytes;
- decode to SQLite TEXT is strict UTF-8 and rejects invalid sequences;
- SQLite adapter returns text that strictly encodes back to the exact original bytes;
- no Unicode normalization, parse/reserialize, formatting, trimming, newline conversion, or BOM changes;
- evidence across same-connection, close/reopen, read-only, and approved backup/restore paths.

Do not use `CAST(canonical_payload_json AS BLOB)` as a universal proof of the original UTF-8 bytes; SQLite database encoding can differ. Do not claim F05 is satisfied merely because the column is declared TEXT.

## 8. Recommended clean TaskRevision DDL shape (conditional)

The following is a **shape recommendation only**, not normative SQL and not ready for migration execution:

```sql
CREATE TABLE task_revisions (
    task_id                 TEXT NOT NULL,
    request_revision        INTEGER NOT NULL
        CHECK (request_revision BETWEEN 1 AND 9223372036854775807),
    task_digest             TEXT NOT NULL
        CHECK (
            length(task_digest) = 64
            AND task_digest NOT GLOB '*[^0-9a-f]*'
        ),
    canonical_payload_json  TEXT NOT NULL,
    schema_version          TEXT NOT NULL,
    source_type             TEXT NOT NULL
        CHECK (source_type = 'extension_request'),
    created_at_utc          TEXT NOT NULL,
    PRIMARY KEY (task_id, request_revision),
    UNIQUE (task_id, task_digest),
    FOREIGN KEY (task_id) REFERENCES tasks(task_id)
        DEFERRABLE INITIALLY DEFERRED
) STRICT;
```

Important qualifications:
- The CHECK for digest syntax does not settle the digest algorithm or duplicate semantics.
- The source_type restriction assumes the fresh v1 TaskRevision can only originate from the Extension request path; if another source is required, it must be explicitly specified before DDL freeze.
- The schema_version exact registry is primarily an application contract; a finite SQL CHECK may be added only if the supported set is intentionally closed and migration evolution is specified.
- The DDL above does not include immutability triggers; those must be part of the authoritative migration and trigger inventory.
- The `tasks` cyclic deferred FK is omitted here only because this excerpt shows the TaskRevision table in isolation; it is not a proposal to remove the task anchor relation.

## 9. Open cross-document decisions

| ID | Decision needed | Current status |
|---|---|---|
| C03-01 | Resolve revision-bound digest versus F02 duplicate semantics | OPEN / BLOCKING |
| C03-02 | Confirm fresh-only TaskRevision source vocabulary | OPEN |
| C03-03 | Freeze task_digest lowercase-hex storage constraint after DIGEST adoption | OPEN |
| C03-04 | Freeze exact schema_version selector registry and fail-closed behavior | OPEN |
| C03-05 | Confirm task anchor + first revision atomic creation invariant | OPEN |
| C03-06 | Remove redundant exact-key index or justify distinct query | OPEN |
| C03-07 | Specify canonical payload maximum byte length from authoritative Task Protocol limit | OPEN |
| C03-08 | Complete immutable trigger DDL and exact trigger inventory | OPEN |
| C03-09 | Complete F05 adapter evidence; TEXT declaration alone insufficient | OPEN |
| C03-10 | Reconcile all active M2.9.2 legacy import/migration clauses with fresh-only scope | OPEN |

## 10. C-03 status and safety

- C-03: **ALIGNMENT AUDIT COMPLETE; NORMATIVE SCHEMA FREEZE BLOCKED** by C03-01 and remaining items in §9.
- M2.9.2: not modified by this proposal.
- Digest candidate: not adopted.
- Exact-read candidate: not adopted.
- DDL/migrations/runtime code/tests: unchanged and not authorized.
- WP01 E1: NOT PASSED.
- WP03: BLOCKED by WP01 E1.
- `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled.
