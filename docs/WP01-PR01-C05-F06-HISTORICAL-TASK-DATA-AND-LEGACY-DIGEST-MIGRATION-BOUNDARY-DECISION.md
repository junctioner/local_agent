# WP01 PR01 — C05-F06 Historical Task Data and Legacy Digest Migration Boundary Decision

- Status: **PROJECT-OWNER MIGRATION SAFETY BOUNDARY ADOPTED — HISTORICAL TASKREVISION IMPORT MAPPING BLOCKED / OWNER APPROVAL OPEN**
- Date: 2026-12-13
- PR: #102
- Decision authority: Project Owner, under standing instruction to proceed with recommended values
- Technical decision holders: TR-DIGEST and M2.9.2 Schema/Migration (`bjw`, per project-owner role allocation)
- Independent reviewer: NOT APPOINTED
- Migration / implementation authorization: NOT GRANTED

## 1. Executive finding

The existing legacy Host TaskStore stores one row per task with `payload_json`, `payload_sha256`, `status`, `created_at`, and `updated_at`; legacy conflict rows store `conflict_key`, `task_id`, `attempted_sha256`, and `detected_at`; legacy result rows store result content, identifier, digest, and recorded time.

The current Host implementation computes its legacy task payload using its own JSON serialization path and SHA-256 over the resulting UTF-8 bytes. This is a legacy payload digest, not proof of an approved TaskRevision digest envelope. The legacy schema contains no authoritative Task Protocol schema version, canonicalization profile selector, TaskRevision digest profile selector, or immutable request revision ordinal.

M2.9.2's migration design proposes importing each legacy task as revision 1 with `source_type='legacy_migration'`, while C-03 expressly prohibits relabeling old `payload_sha256` as the new version-bound `task_digest` and prohibits inferring a digest profile for historical rows. The reviewed materials do not yet supply an approved source-to-target mapping that resolves this tension.

**Conclusion:** the historical TaskRevision import path is not migration-ready. Preserve the source facts and migration backup, but do not create a TaskRevision row with a guessed, copied, placeholder, or inferred `task_digest` / `schema_version`. The v2 data-import migration must remain blocked until the authoritative owners approve a deterministic, testable historical mapping or explicitly revise the target migration design.

## 2. Project-owner adopted principles

1. **Preserve original evidence.** Keep the legacy source tables as read-only snapshots according to the M2.9.2 v1/v2 sequence. Preserve original task IDs, payload text, legacy payload digests, timestamps and their semantics, statuses, conflict facts, and result facts.
2. **Never relabel a digest.** A legacy `payload_sha256` remains a legacy payload digest. It is not a TaskRevision envelope digest and must not be copied into `task_digest`.
3. **No inferred historical version.** Do not assign a Task Protocol schema version, canonicalization profile, digest profile, or composite `schema_version` to historical rows unless authoritative source metadata or an explicitly approved deterministic mapping establishes it.
4. **No silent re-canonicalization.** Do not parse and reserialize historical payload JSON, normalize Unicode, reorder keys, alter number representations, change escaping/newlines, or replace stored text in order to make it appear to satisfy a newer canonicalization profile.
5. **No placeholder digest.** Do not use zero digests, the old payload digest, an unversioned hash, a generated migration marker, or another synthetic value to satisfy the NOT NULL column.
6. **Fail closed on unresolved rows.** If any row cannot be proven to meet the approved historical mapping, do not skip it, quarantine it implicitly, or partially import it. The migration transaction must fail as a whole unless a separately approved isolation design defines a different atomic disposition.
7. **Keep legacy results unverified.** Historical result rows remain in the read-only legacy snapshot and remain marked legacy/unverified with `execution_verified=false`; they are not promoted into the normative results table and do not acquire fabricated attempt bindings or result events.
8. **Keep migration deterministic and auditable.** Source inventory, pre-migration Online Backup, source/target row and key reconciliation, digest verification, migration ledger, checksum, and post-migration integrity checks are mandatory before business writes are enabled.

These are project-owner safety boundaries, not a claim of personal technical approval by `bjw`.

## 3. Source-to-target classification

| Legacy source | Preserved source fact | Permitted target treatment | Prohibited inference |
|---|---|---|---|
| `legacy_tasks.payload_json` | Exact stored payload text | Preserve unchanged in legacy snapshot; import as canonical payload only if approved historical profile proves exact canonicality | Parse/reserialize or silently rewrite |
| `legacy_tasks.payload_sha256` | Legacy payload digest and its original algorithm/meaning | Retain as legacy fact; verify against source bytes only under its established legacy rule | Copy into new `task_digest` |
| Legacy task identity/status/timestamps | Original ID and time/status semantics | Map only under approved M2.9.2 mapping; retain original timestamp meaning and explicit migration provenance | Invent original request ID, revision history, or authorization state |
| `legacy_task_conflicts` | Conflict key, task ID, attempted digest, detection time | Preserve exact source facts; map only where the target mapping is unambiguous and owner-approved | Treat legacy conflict key as a new request ID or change digest domain |
| `legacy_task_results` | Result text, result ID, legacy digest, recorded time | Retain read-only, legacy, unverified snapshot | Promote to normative result or fabricate execution-attempt binding |

The legacy TaskStore has one current row per task. It does not prove a historical sequence of edits or distinct prior request revisions. A migration may create a single imported revision only if the approved target contract explicitly authorizes that representation and all required digest/version fields can be populated from authoritative evidence.

## 4. Required resolution of the M2.9.2 / C-03 tension

Before the v2 import can be implemented, TR-DIGEST and M2.9.2 owners must jointly select and specify one of the following paths:

**Path A — Proven legacy profile mapping.** Establish from authoritative historical source facts and reproducible vectors that a defined subset of legacy rows was produced under a known protocol schema, canonicalization profile, and digest profile. Specify exact byte rules, row eligibility, verification, and how the new version-bound TaskRevision digest is computed without changing the original legacy digest fact. Rows outside that proven subset block the migration unless a separate isolation policy is approved.

**Path B — Explicit legacy-import contract.** Define a separately versioned, normative legacy-import TaskRevision contract and its digest profile. It must distinguish the imported representation from a contemporary extension/host request, specify whether original bytes are preserved verbatim or represented separately, and define how exact reads and verification interpret it. The contract must not falsely claim that old rows originally carried metadata they did not contain.

**Path C — Defer TaskRevision import.** Revise the migration design so the legacy snapshot and safe non-authoritative task metadata can be preserved without manufacturing a TaskRevision. The Host must remain in a migration-blocked/maintenance state for any operation requiring an authoritative TaskRevision until a separately approved migration or import path exists. This path requires explicit M2.9.2 schema/migration and application contract approval because it changes the existing migration sequence.

The project-owner recommendation is **Path C as the safe default until Path A or B is fully specified and approved**. This recommendation does not itself amend M2.9.2 or authorize implementation.

## 5. Migration transaction and recovery boundary

Retain the existing M2.9.2 staged migration safety model unless its owner approves a replacement:

- Read-only preflight identifies the exact legacy schema; partial/unknown schemas stop before renaming.
- Create and verify a SQLite Online Backup before any schema mutation.
- v1 renames the complete legacy tables to `legacy_*`, creates the target baseline schema and records ledger/user_version atomically.
- v2 performs source validation and import in its own `BEGIN IMMEDIATE` transaction.
- If any row fails structural, JSON, digest, reference, version-mapping, or target-invariant validation, v2 rolls back as a whole. v1 schema and legacy snapshots remain available; normal business writes stay blocked.
- Retrying v2 is permitted only after a reviewed correction and must be deterministic/idempotent under the migration ledger. It must not duplicate already committed imported rows.
- Source/target counts, key sets, exact payload preservation, approved digest checks, conflict mapping, and legacy result snapshot identity/digests must reconcile before v2 commits.
- Post-migration `quick_check`, `foreign_key_check`, schema ledger/user_version and business consistency checks must pass before business writes are enabled.
- No automatic rollback to the old Host schema, no dual-writer compatibility, no silent skip, and no automatic repair.

The exact behavior for a valid but unmappable row (including whether a future isolated holding table is allowed) is not specified here. No quarantine table or skip rule is authorized by this decision.

## 6. Required owner questions

### TR-DIGEST owner
- Identify the authoritative digest rule for any eligible historical import.
- State whether legacy payload bytes can be proven to belong to a known canonicalization profile; supply source evidence and golden vectors only after the digest contract is approved.
- Specify whether a new TaskRevision envelope digest can be calculated from preserved legacy facts without representing that digest as the old `payload_sha256`.

### M2.9.2 Schema/Migration owner
- Reconcile the mandatory non-NULL `task_digest` / `schema_version` fields with the absence of historical profile metadata.
- Choose and normatively specify Path A, B, or C, including row eligibility and all-or-nothing failure behavior.
- Confirm exact legacy snapshot retention, conflict mapping, result preservation, migration ledger and retry semantics.
- Confirm whether the current v1/v2 design must be revised through a new forward design/migration revision.

### Independent reviewer
- Review the approved mapping, source inventory, migration transaction plan, byte preservation, digest provenance, failure/retry behavior and reconciliation evidence independently.
- Reviewer must be independent of `bjw` and the material authors and must have an explicit appointment and conflict disclosure.

## 7. Gate disposition

| Gate | Status |
|---|---|
| Legacy source schema identified in reviewed Host | YES — legacy TaskStore only |
| Legacy payload digest distinguished from TaskRevision digest | PROJECT-OWNER BOUNDARY ADOPTED |
| Historical protocol/canonicalization/digest profile proven | NO |
| Historical source-to-target TaskRevision mapping approved | OPEN |
| M2.9.2 migration design reconciled with C-03 | BLOCKED / OWNER DECISION REQUIRED |
| Legacy conflict mapping fully approved | OPEN |
| Legacy result non-promotion boundary | ADOPTED |
| Migration backup/ledger/reconciliation design | DESIGN EXISTS; implementation/evidence unavailable |
| Migration executed | NO |
| Independent review | NOT PERFORMED |
| Migration / TaskRevision implementation authorization | NOT GRANTED |

## 8. Explicit non-authorization

This record does not claim `bjw` personal approval; does not modify M2.9.2, M2.10.7, source code, schema, DDL, migration files, database files, APIs, Ports, Repositories, UoW, or runtime; does not execute migration, generate a database, backfill digests, create golden vectors, quarantine or skip rows, or contact external people; does not authorize TaskRevision implementation, migration, production database access, Executor activation, credential issuance, or process execution; and does not change PR #102 state.

`execution_enabled=false`; all Executors remain disabled; Production Credential Issuer remains disabled. PR #102 remains Open / Draft / Unmerged.


## 9. C05-F14 — Historical TaskRevision trust boundary

Audit: `docs/WP01-PR01-C05-F14-HISTORICAL-TASKREVISION-DIGEST-EVENT-AND-PROJECTION-TRUST-AUDIT.md`.

F14 confirms that legacy `payload_sha256` is not the candidate TaskRevision envelope digest and must not be relabelled. The v5 migration event is migration provenance, not original request/receipt evidence. P3/P4 require row-level source/profile/digest reconciliation; P4 additionally requires complete event-ledger and transaction-group/hash-profile/head validation. Projections are derived and cannot replace authoritative records or ledger proof.

No database was accessed and no migration/test/digest backfill was performed. P3/P4 admission remains blocked pending owner decisions and independent review.
