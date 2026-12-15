# WP01 PR01 — F01/F02/F05/F08 Consolidated Technical Decision Packet v1

- Status: PROJECT-OWNER BASELINES CONSOLIDATED; TECHNICAL-OWNER CLAUSE DISPOSITIONS / F05 POLICY / F08 OPERATING CONTRACT PENDING
- Branch: design/clea-v1-b01-ddl
- Decision holders: M2.9.2 Schema/Migration and M2.9.3 Task aggregate/TR-READ roles (bjw per recorded project-owner assignment); independent reviewer not appointed.
- Purpose: present one internally consistent decision set for the four remaining TaskRevision schema/storage/migration decision clusters.
- No DDL, migration, runtime code, tests, or implementation are authorized.

## 1. Consolidated recommendation

| Cluster | Recommended normative decision | Project-owner position | Technical-owner status |
|---|---|---|---|
| F01 | Reuse schema_version as the exact three-component ContractVersion selector; no extra digest-profile column | Adopted | M2.9.2/TR-DIGEST clause approval pending |
| F02 | Retain UNIQUE(task_id, task_digest); same payload + same complete ContractVersion returns the existing immutable revision, not a new revision | Adopted | M2.9.2/M2.9.3 clause approval pending |
| F05 | Support newly created TaskRevision databases with UTF-8 database encoding only; still prove strict application-level TEXT round-trip on every supported adapter path | Acceptance criteria adopted; UTF-8-only policy recommended here | M2.9.2/TR-DIGEST policy disposition and reproducible adapter evidence pending |
| F08 | Fresh-only deployment: create/use a new database under the new schema baseline; do not import old TaskStore rows; preserve any old database untouched and outside the active Host data path | Consistent with project direction to use only the new schema and not require historical data | M2.9.2/M2.9.3/Host owner must adopt the operating contract and define exact database identity/path fencing |

This packet deliberately distinguishes project-owner design direction from the assigned technical owner's personal approval. No approval by bjw is claimed.

## 2. F01 — persisted ContractVersion

Adopted selector:

    task-schema/1.0+rfc8785/1+clea-task-revision-jcs-sha256-v1

Exact components:
- Task Protocol schema: task-schema/1.0
- Canonicalization profile/version: rfc8785/1
- TaskRevision digest profile/version: clea-task-revision-jcs-sha256-v1

Normative rules:
1. schema_version is an opaque, case-sensitive exact-match registry key.
2. The registry maps one complete selector to exactly one supported tuple and digest implementation.
3. Unknown, partial, ambiguous, malformed, case-mutated, or unsupported selectors fail closed.
4. No current-default fallback, alias, or inference from payload content.
5. The illustrative task-schema/1.0+canonical-json/1 value is not an alias.
6. No separate digest-profile column is added.

Owner clauses: F01-A through F01-E. The project-owner recommendation is adopted; technical-owner clause approval and independent review remain pending.

## 3. F02 — duplicate-content and revision semantics

Retain the existing task-scoped UNIQUE(task_id, task_digest) constraint.

The duplicate predicate is not digest-only. A candidate is an idempotent duplicate only when all of the following agree:
1. exact TaskId;
2. exact task_digest;
3. exact canonical payload UTF-8 bytes;
4. exact complete ContractVersion;
5. the stored row is a valid immutable TaskRevision under the adopted contract.

Outcomes:
- same task + same canonical bytes + same complete ContractVersion + same digest: return/reference the existing immutable revision; do not allocate a new revision;
- changed payload under same ContractVersion: allocate the next revision under the owning Task aggregate rules;
- same payload under a different supported ContractVersion: digest-significant contract change; a distinct revision may be allocated subject to owner-approved compatibility rules;
- same task + same digest but different payload or ContractVersion: integrity contradiction; fail closed, no overwrite;
- same composite revision identity with a different digest: reject; immutable identity is never replaced;
- same content across different TaskIds: allowed.

The exact Application error identifier for a proven contradiction is governed by the adopted C-02 Application taxonomy after M2.9.3 owner disposition; no ReasonCode is invented here.

Owner clauses: F02-A through F02-E. Project-owner semantics adopted; M2.9.2/M2.9.3 technical approval pending.

## 4. F05 — SQLite TEXT and database encoding policy

### 4.1 Proposed supported encoding policy

For the fresh-only new database baseline, recommend UTF-8 SQLite database encoding as the sole supported product configuration:
- the database is newly created under the approved creation procedure;
- the adapter records PRAGMA encoding and requires UTF-8;
- the application still validates typeof(canonical_payload_json) = 'text';
- non-UTF-8 database encoding is rejected as an unsupported database configuration, not silently coerced;
- changing the encoding of an existing database is not permitted.

This policy reduces the supported matrix but does not replace byte-round-trip proof. It is a recommendation for M2.9.2 owner adoption, not a claim that current adapters have been tested.

### 4.2 Required application invariant

    canonical_utf8_bytes_supplied
        == strict_utf8_encode(exact_text_returned_by_supported_TaskRevision_adapter)

Write boundary:
- canonical bytes are produced by the adopted C-01 implementation;
- strict UTF-8 decoding occurs exactly once to bind SQLite TEXT;
- invalid UTF-8 is rejected before persistence.

Read boundary:
- SQLite storage class must be TEXT;
- exact returned text is strict-UTF-8 encoded;
- resulting bytes must equal the original canonical bytes;
- no JSON parse/reserialize, Unicode normalization, trimming, pretty-printing, BOM/newline substitution, or lossy conversion is allowed.

Verification:
- strict JSON/JCS canonicality and C-01 digest recomputation are separate required checks;
- CAST(TEXT AS BLOB) is not a substitute for application-level UTF-8 equality;
- PRAGMA encoding is diagnostic/policy evidence, not the round-trip proof.

### 4.3 Reproducible evidence required after implementation authorization

On an isolated temporary database:
1. insert canonical JCS bytes through the supported adapter;
2. read back and compare strict UTF-8 bytes;
3. close/reopen and read using a fresh connection;
4. read through the RO-UoW path;
5. exercise approved backup/restore path and compare again;
6. verify TEXT storage class;
7. reject invalid UTF-8, BLOB, NULL, truncation, unsupported selector, malformed/noncanonical JSON and digest mismatch;
8. record adapter revision, SQLite runtime, Python runtime, schema/lineage, PRAGMA encoding and vector IDs.

No TaskRevision adapter evidence currently exists. No test is claimed. F05 acceptance criteria are adopted; UTF-8-only database policy remains proposed pending technical-owner disposition.

## 5. F08 — fresh-only new-schema deployment and historical data boundary

### 5.1 Project-aligned recommendation

The active product database is a newly created database using the new schema baseline. Historical TaskStore data is not imported or promoted into active TaskRevision tables.

If an older database file exists:
- preserve it untouched as a separate historical artifact;
- do not rename its tables, run the old v1/v2/v5 import path, rewrite its digests, or use it as the active database;
- do not expose its rows through TaskRevision exact-read APIs or active Task/Projection/EventStore repositories;
- do not silently fall back to it when new database initialization or validation fails;
- the Host must fail closed if the configured active database identity resolves to the historical file rather than the approved new database.

The exact new database identity, file/path selection, creation lock, and anti-fallback rule must be specified by the Host/M2.9.2 owners. This packet does not invent a filesystem path.

### 5.2 New database bootstrap

The approved fresh path must:
1. create a new database only at the explicitly configured new-schema identity;
2. verify it is pristine/empty and not a historical database by identity plus physical schema/data inspection;
3. apply the approved new-schema baseline and its own immutable migration manifest/ledger;
4. verify schema fingerprint, SQLite version/encoding, integrity, foreign keys, migration checksums and empty active graph;
5. admit business services only after all preflight checks pass.

A failed open or validation must never fall back to CREATE_NEW on an existing path, nor switch to a historical database. Database creation and database validation are distinct operations.

### 5.3 Migration-lineage implication

F19/F20 identify a conflict in the old migration chain: v2 imports historical tasks/revisions/conflicts and v5 creates task.received events/projections, while C1 requires no active graph for deferred legacy rows. The fresh-only recommendation avoids executing that historical import chain against an old database.

However, the owner must still decide how the new schema baseline is versioned relative to any already-published migration artifacts. Do not:
- edit or repurpose immutable old migration files;
- fake an old v2 ledger success;
- assume repository-visible absence proves global non-publication;
- create a new migration number that presumes an old contiguous ledger was skipped.

If the product must reopen/migrate an existing database, the F20 separately versioned lineage/compatibility-bootstrap design becomes mandatory and must be completed before implementation. The default recommendation here is not to reopen or migrate old databases.

### 5.4 Owner decisions required

- F08-01: approve fresh-only new database and no historical import.
- F08-02: confirm old database remains untouched and outside active data path.
- F08-03: define active database identity/path fencing and no-fallback behavior.
- F08-04: approve new baseline/lineage identity and immutable manifest strategy.
- F08-05: confirm no historical task/revision/conflict/event/projection graph is created.
- F08-06: define recovery/backup/restore handling for new database only.
- F08-07: decide whether a separate non-authoritative archive viewer is in scope; default is out of scope.
- F08-08: define conditions for any future import as a separately approved project, not current startup migration.

The project-owner fresh-only direction is the design recommendation. The M2.9.2/M2.9.3/Host technical owners must provide attributable clause dispositions. No technical-owner response is fabricated.

## 6. Cross-cluster invariants

1. The seven TaskRevision fields remain exactly those in C-03 candidate v2.
2. Only C-01 DIG-04–DIG-06 envelope fields enter TaskRevision digest computation.
3. schema_version resolves the complete three-part ContractVersion.
4. task_digest is the new version-bound digest; legacy payload_sha256 is never relabeled.
5. F02 duplicate predicate compares payload bytes and full ContractVersion, not digest alone.
6. F05 proves exact bytes at the supported adapter boundary.
7. F08 fresh-only bootstrap never manufactures historical TaskRevision metadata.
8. All exact reads use the active UoW connection/snapshot.
9. No business service, TaskRevision reader, or Executor is admitted before new-schema integrity and admission gates pass.
10. All migration, DDL and runtime behavior remain unimplemented until explicit authorization.

## 7. Required owner response and closure evidence

M2.9.2 and M2.9.3 technical owners must review the exact clauses above and respond with APPROVE / REJECT / NEEDS REVISION for F01-A..E, F02-A..E, F05 policy/adapter clauses, and F08-01..08. Responses must identify the technical role, exact document revision, rationale and date. The project-owner recommendation or PR authorship is not a substitute for attributable technical-owner approval.

Independent review must then inspect the exact adopted revisions and verify cross-document consistency. F05 runtime evidence is a later implementation acceptance artifact, not something a design document can claim.

## 8. Gate status

- F01 project-owner mapping: ADOPTED; technical-owner approval pending.
- F02 project-owner semantics: ADOPTED; technical-owner approval pending.
- F05 acceptance criteria: ADOPTED; UTF-8-only database policy proposed; adapter evidence not available.
- F08 fresh-only/no-import recommendation: proposed for technical-owner adoption; active database identity and new-lineage details open.
- C-02: OPEN pending owner contract, PolicyEvaluation reader and binding read-set.
- C-03: OPEN pending owner approval, validator compatibility, F05 evidence and new baseline/lineage resolution.
- Formal independent review: pending.
- DDL/migration/runtime implementation authorization: NOT GRANTED.
- TaskRevision implementation authorization: NOT GRANTED.
- execution_enabled=false; all Executors disabled; Production Credential Issuer disabled.

No DDL, migration, runtime code or tests were changed or executed.
