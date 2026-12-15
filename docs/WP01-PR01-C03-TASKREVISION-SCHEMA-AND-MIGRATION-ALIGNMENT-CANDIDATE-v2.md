# WP01 PR01 C-03 — TaskRevision Schema Field Alignment and Migration Boundary Candidate v2

- Status: AUTHOR-SIDE CONSOLIDATED SCHEMA BASELINE; PROJECT-OWNER LOGICAL BASELINE RECORDED; M2.9.2 TECHNICAL-OWNER CLAUSE APPROVAL / PHYSICAL MIGRATION CLOSURE PENDING
- Branch: design/clea-v1-b01-ddl
- Supersedes: WP01-PR01-M2-9-2-TASKREVISION-SCHEMA-ALIGNMENT-CANDIDATE-V1.md as current consolidation candidate only.
- Inputs: C-01 normative digest contract v1; C-02 dual-UoW exact-read Port/UoW candidate v3; C-02 error/consumer closure candidate v3; readiness-closure C03 v1; C05-F01/F02/F03/F05/F06/F08/F15/F19/F20 records.
- No DDL, migration, runtime code, or tests are authorized by this document.

## 1. Executive disposition

The existing M2.9.2 TaskRevision logical table already has the seven required persisted facts and the immutable composite identity. The project-owner logical baseline retains these fields and the existing uniqueness/FK/immutability rules. C-01 now supplies the normative TaskRevision digest envelope and complete three-part ContractVersion.

This candidate consolidates the field-level alignment and resolves a cross-document omission found during review: the C-02 v3 read-record draft initially listed only five fields, while the adopted C05-F03 boundary and C03 v1 require all seven persisted TaskRevision facts. C-02 v3 has therefore been corrected to include source_type and created_at_utc as stored metadata, without adding either to the C-01 digest envelope.

C-03 is not yet closed. Technical-owner clause approval, digest format enforcement disposition, ContractVersion registry compatibility, F05 byte-round-trip evidence, and the Path C migration-lineage/physical-state solution remain outstanding.

## 2. Controlling logical table

The existing M2.9.2 §4.3 baseline is recorded as:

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

This is a logical-source transcription for reconciliation, not a newly approved or executable DDL artifact. The authoritative M2.9.2 owner must verify the exact source revision and migration artifact/checksum before implementation.

## 3. Seven-field alignment

| Persisted field | Required meaning | Digest-envelope member? | C-03 disposition |
|---|---|---:|---|
| task_id | Exact Task aggregate identity | No | RETAIN; validated TaskId; exact case/value; composite key member |
| request_revision | Immutable positive revision ordinal | No | RETAIN; exact integer 1..2^63-1 at application boundary; bool/coercion rejected |
| task_digest | Lowercase 64-hex SHA-256 TaskRevision envelope digest under complete ContractVersion | Yes, output field | RETAIN; C-01 recomputation/HexDigest validation required |
| canonical_payload_json | Exact RFC 8785/JCS canonical JSON text corresponding to payload bytes used in C-01 envelope | Yes, digest input | RETAIN; exact TEXT byte round-trip evidence required; no normalize/rewrite |
| schema_version | Exact opaque complete ContractVersion selector | Yes, envelope member | RETAIN; exact-match case-sensitive registry key; no aliases/default fallback |
| source_type | Existing controlled provenance/source classification | No | RETAIN; allowed values exactly extension_request, host_import, legacy_migration; not inferred or rewritten |
| created_at_utc | Existing immutable creation timestamp metadata | No | RETAIN; preserve exact stored value under existing timestamp contract; never canonicalize as digest input |

No eighth digest-profile column is added. The persisted schema_version is the exact three-part selector, not a loose parser hint.

## 4. Exact identity and constraints

1. Primary key remains (task_id, request_revision).
2. Existing UNIQUE(task_id, task_digest) remains in the logical baseline; C05-F02 project-owner semantics interpret same task + same digest + same canonical payload + same complete ContractVersion as an idempotent duplicate resolving to the existing immutable revision, not a new ordinal.
3. A matching digest with differing canonical payload or ContractVersion facts is an integrity contradiction, not a duplicate.
4. A request_revision identity collision with a different digest is rejected; existing immutable row is never overwritten.
5. TaskRevision rows remain immutable: no UPDATE/DELETE through ordinary repositories.
6. task_revisions.task_id retains the deferred FK to tasks(task_id).
7. tasks.current_revision remains non-NULL and must reference an existing exact TaskRevision under the existing deferred composite FK design. No active Task anchor may be committed without a valid TaskRevision.
8. STRICT remains part of the SQLite table contract; runtime floor remains SQLite 3.37.0.
9. Do not add a generic binding FK, binding table, TaskRevision association column, or inferred relationship under C05-F03.

## 5. C-01 digest and selector alignment

Normative source: docs/WP01-PR01-TASKREVISION-DIGEST-NORMATIVE-CONTRACT-v1.md.

Exact complete ContractVersion:

    task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1

Component mapping:

| Component | Exact value |
|---|---|
| Task Protocol schema | task-schema/1.0 |
| Canonicalization profile/version | rfc8785/1 |
| TaskRevision digest profile/version | clea-task-revision-jcs-sha256-v1 |

The complete selector is opaque and case-sensitive. It must resolve to exactly one supported tuple. Unknown, partial, ambiguous, malformed, case-mutated, or unsupported values fail closed. The historical illustrative value task-schema/1.0+canonical-json/1 is not an alias and must not be accepted as the current contract.

The C-01 envelope includes the normative fields and exact framing specified in DIG-04–DIG-06. The seven-field persistence model does not imply that source_type or created_at_utc enters the digest. PR01-D's payload-only SHA-256 is a distinct digest domain and must never be substituted for task_digest.

## 6. Digest format enforcement gap

The current SQL check length(task_digest) = 64 does not enforce lowercase hexadecimal characters and does not prove correct recomputation.

Required application/domain behavior:
- parse through the existing HexDigest value contract;
- accept exactly 64 lowercase ASCII hexadecimal characters;
- recompute the C-01 TaskRevision digest from the resolved ContractVersion and exact canonical payload bytes;
- compare exact digest value before any consumer treats the record as verified.

The physical schema owner must explicitly decide whether the fresh-only physical DDL also adds a deterministic lowercase-hex CHECK. This candidate does not silently alter the existing migration artifact. If a new CHECK is selected, it must be included in the approved fresh schema baseline or a separately versioned forward migration according to the resolved migration lineage. SQL shape validation never replaces application recomputation.

## 7. Canonical payload TEXT contract

canonical_payload_json remains SQLite TEXT, not BLOB and not a second serialized object.

Required invariant:

    canonical_utf8_bytes_supplied == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)

The adapter must:
- require SQLite TEXT storage class;
- return exact decoded text with no parse/reserialize, Unicode normalization, trim, pretty-print, BOM/newline substitution, or lossy decoding;
- establish exact UTF-8 re-encoding equality;
- fail closed if the adapter cannot prove the equality.

A directly observed non-TEXT storage class is a persisted invariant violation. An I/O/decode/truncation failure without proof of stored corruption is UNAVAILABLE/INCOMPLETE/UNVERIFIABLE, not automatically FAIL. F05 reproducible adapter evidence remains mandatory and is not yet available.

## 8. C-02 read-record alignment

The exact-read record must carry all seven persisted facts:

    @dataclass(frozen=True, slots=True)
    class TaskRevisionStoredRecord:
        task_id: TaskId
        request_revision: int
        task_digest: HexDigest
        canonical_payload_json: str
        schema_version: str
        source_type: str
        created_at_utc: str

The C-02 exact read uses only (task_id, request_revision); all seven columns are returned from the same row. The final two metadata fields do not become digest inputs or additional binding references.

The exact reader is exposed on both RO-UoW and Write UoW as a read-only capability sharing the active UoW's single connection. It does not create nested UoWs or second connections. See C-02 candidate v3 for full query, snapshot, consumer and outcome semantics.

## 9. F01/F02/F03/F05/F08 cross-dependencies

| Finding | Schema consequence | Current status |
|---|---|---|
| F01 persisted selector | Reuse schema_version; no profile column; exact three-part ContractVersion registry | Project-owner mapping adopted; M2.9.2/TR-DIGEST technical clause approval pending |
| F02 duplicate semantics | Retain UNIQUE(task_id, task_digest); same payload+complete contract returns existing revision | Project-owner semantics adopted; M2.9.2/M2.9.3 technical clause approval pending |
| F03 binding read-set | No new TaskRevision binding field/table/FK inferred; predicate-owned refs only | No-invention boundary adopted; complete owner-authored read-set map open |
| F05 TEXT byte round-trip | Keep TEXT field; adapter proves exact UTF-8 byte round-trip | Acceptance criteria adopted; supported adapter evidence and owner disposition pending |
| F08 Path C1 | Deferred legacy rows must not create active tasks/revisions/conflicts/events/projections | Decision package recommends C1; technical owners have not approved; physical lineage conflict unresolved |

## 10. Historical import and migration-lineage boundary

C05-F06/F08/F15/F19/F20 establish that Path C1 cannot be implemented by merely skipping the v2 import inserts while continuing the current contiguous migration chain.

Under the proposed C1 direction:
- preserve legacy source tables as immutable, non-authoritative snapshots;
- do not import unproven legacy TaskRevision digest/version values;
- do not create active Task anchors without TaskRevision rows;
- do not create target conflicts, task.received events or Task projections for deferred legacy tasks;
- keep TaskRevision exact reads, predicate RO-UoWs and business writes denied in legacy-present/deferred maintenance mode, unless a separately approved operating contract allows a narrower capability;
- distinguish positively verified fresh/no-legacy-source from legacy-present/deferred and unknown/partial/contradictory states;
- do not encode source disposition in schema_migrations or PRAGMA user_version.

Critical migration conflict:
- M2.9.2 migration ledger requires contiguous versions;
- v2 currently imports legacy tasks/revisions/conflicts;
- v5 currently emits task.received events and projections for imported legacy tasks;
- C1 requires no such active graph for deferred rows;
- a later v7 cannot simply skip a missing v2, and a fake v2 ledger row is prohibited.

F19 identifies two conditional routes:
1. pre-publication revision only if global non-publication of conflicting immutable artifacts is actually evidenced; repository absence alone is insufficient;
2. if immutable artifacts may exist or may have been applied, define a separately versioned lineage/compatibility bootstrap, preserve original ledger/checksums, fence old binaries from running v2, and reconcile pristine, v1-only, v2-applied, v5-applied and later states.

F20's lineage registry/bootstrap proposal is still design-only and must be reconciled with M2.9.2 owner rules, SQLite 3.37.0 constraints, existing migration runner ownership, backup/restore, and host admission. Do not choose a physical relation or migration number by inference. C1 physical migration chain is a separate blocking owner decision; it is not closed by the seven-field TaskRevision table alignment.

## 11. C-03 exit checklist

| Exit item | Disposition |
|---|---|
| Seven TaskRevision fields and exact meaning | Project-owner logical baseline adopted; this candidate reconciles all seven |
| Composite PK (task_id, request_revision) | Retain |
| UNIQUE(task_id, task_digest) | Retain; technical-owner F02 clause approval pending |
| Task-to-revision deferred FK / active graph completeness | Retain; technical-owner confirmation pending |
| Three-part ContractVersion in existing schema_version | Project-owner adopted; validator/registry compatibility proof pending |
| Digest lowercase/recomputation enforcement | Application requirement fixed; physical CHECK disposition pending |
| Canonical TEXT byte round-trip | Requirement fixed; F05 evidence pending |
| Exact-read record includes all seven fields | C-02 candidate v3 corrected in current branch; readback verification required |
| C1 physical deferred-state schema | Open |
| C1 migration-lineage/bootstrap compatibility | Open / blocking |
| M2.9.2 technical-owner clause approval | Pending |
| Formal independent review | Pending |

## 12. Status and non-authorization

- Logical TaskRevision field alignment: consolidated at project-owner baseline level.
- C-03 overall: OPEN pending owner clauses and physical migration-lineage resolution.
- No DDL or migration file is created or changed.
- No runtime code, adapters, Repository, UoW or application behavior is changed.
- No tests or CI runs are claimed.
- TaskRevision implementation authorization: NOT GRANTED.
- Schema/migration implementation authorization: NOT GRANTED.
- execution_enabled=false; all Executors disabled; Production Credential Issuer disabled.
