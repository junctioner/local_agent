# C1 Ordinal-2 Baseline Fingerprint and Fixture Contract

Status: DESIGN CLOSED — IMPLEMENTATION AND RUNTIME EVIDENCE OPEN  
Date: 2026-12-16  
Applies to: C1 ordinal 2 `c1_0002_core_schema_baseline_v1`

Normative dependencies:
- `docs/WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-MATERIALIZATION-ACCEPTANCE-CONTRACT.md`

This contract defines deterministic fixture identity, pre/post semantic fingerprints, canonical inventory construction, and evidence separation. It does not generate SQL, fixture databases, Manifest bytes, checksums or executable code. No migration or SQLite test is claimed.

## 1. Fundamental distinction

Two different identities MUST be recorded and MUST NOT be substituted for one another:

1. **Raw artifact identity**: SHA-256 over the exact bytes of a file, such as the SQL artifact, Manifest, source fixture, or Online Backup. It proves byte identity only.
2. **Semantic database fingerprint**: SHA-256 over a versioned canonical description of the logical database state. It proves equality only for the explicitly inventoried state and canonicalization profile.

A SQLite database file checksum is not a semantic fingerprint. WAL sidecars, page allocation, vacuuming, checkpointing, backup implementation, and SQLite build behavior can change file bytes without changing the intended logical state. Conversely, matching a file checksum does not replace schema, source-inventory, ledger, and runtime admission checks.

The evidence package MUST retain both raw file checksums and semantic fingerprints wherever a database fixture or backup is involved.

## 2. Fingerprint profile identity

The ordinal-2 manifest MUST name the exact fingerprint profile by immutable identifier and version. This design establishes the profile boundary; the final implementation must freeze the exact profile identifier and canonical byte grammar before artifact materialization.

The profile MUST define, as immutable inputs:
- fingerprint domain and version;
- canonical envelope schema/version;
- UTF-8 and JSON canonicalization rules;
- object enumeration and ordering;
- table/column/constraint/index/trigger extraction rules;
- row value encoding by SQLite storage class;
- exclusion list, with a reason for every excluded field;
- treatment of volatile runtime state and file-level metadata;
- SHA-256 domain separation and byte framing.

No unspecified normalization, locale-sensitive formatting, case folding, whitespace trimming, SQL rewriting, or best-effort decoding is permitted.

## 3. Two independent fingerprints

### 3.1 Pre-fingerprint: accepted ordinal-1 baseline

The pre-fingerprint describes the exact database state admitted for ordinal 2. It MUST include:

- C1 lineage identity and source disposition;
- exact ordinal-1 artifact ID, checksum, committed ledger identity and predecessor relation;
- exact `PRAGMA user_version=1`;
- exact ordinal-1 C1 object inventory and definitions;
- exact source object inventory, including empty source tables;
- exact source row counts and deterministic source-row inventory digests;
- exact source disposition and immutable snapshot descriptors;
- database encoding;
- required singleton counts and relevant metadata values;
- absence of ordinal-2 objects and ledger entry;
- absence of active ordinal-2 business tables/rows;
- the pre-migration schema/source fingerprint profile version.

The pre-fingerprint MUST be computed from a read-only connection before the migration transaction. The runner MUST revalidate all mutable admission predicates after acquiring `BEGIN IMMEDIATE` and before S001. If the state differs from the admitted pre-fingerprint, abort without executing S001.

### 3.2 Post-fingerprint: accepted ordinal-2 state

The post-fingerprint describes the complete ordinal-2 logical state and MUST include:

- exact C1 lineage and ordinal-1 predecessor identity/checksum;
- exact ordinal-2 artifact ID, raw SQL checksum and the stable identity/predecessor projection of its committed ledger row; the Manifest digest is independently verified and is not part of the post-fingerprint projection;
- exact `PRAGMA user_version=2`;
- exact 21 STRICT table definitions and column metadata;
- exact 13 explicit index definitions and expected autoindex inventory;
- exact 34 trigger definitions;
- exact FK, PK, UNIQUE, CHECK, and STRICT inventories;
- exact nine installation/genesis metadata rows;
- zero rows in all 20 active business tables;
- unchanged source inventory and source disposition from ordinal 1;
- database encoding;
- required integrity-check outcomes;
- the post-fingerprint profile version.

The post-fingerprint is calculated inside the migration transaction before COMMIT and independently recalculated using a fresh read-only connection after COMMIT. Both canonical descriptors and digest values MUST match exactly.

The ordinal-2 ledger row is represented in the post-fingerprint by a deliberately bounded projection. Include exactly: `lineage_id`, `ordinal`, `artifact_id`, `artifact_sha256`, `predecessor_ordinal`, `predecessor_artifact_id`, and `predecessor_artifact_sha256`. Exclude exactly: `pre_fingerprint_sha256`, `post_fingerprint_sha256`, `manifest_digest_sha256`, and `applied_at_utc`. The excluded fields are not ignored: validate the first three against the independently admitted pre-fingerprint, computed post-fingerprint, exact Manifest bytes/digest, and validate the timestamp against the run's recorded canonical UTC value. The ordinal-2 SQL statement uses fixed positional placeholders for all ledger values, so the SQL raw-byte checksum does not depend on its own value. This breaks both SQL-checksum and Manifest/fingerprint self-reference without weakening independent ledger validation. No other ordinal-2 ledger field may be excluded.

## 4. SQLite schema inventory

The canonical schema inventory MUST be derived from SQLite introspection APIs, not inferred from source SQL text alone.

For every schema object, record:
- object type;
- exact object name;
- owning table/index name where applicable;
- exact SQL text returned by SQLite schema metadata, preserving the stored text exactly as returned;
- object-specific introspection records.

Required introspection includes:
- `sqlite_schema` inventory, including tables, indexes, triggers and views;
- `PRAGMA table_xinfo` for every table;
- `PRAGMA index_list` and `PRAGMA index_xinfo` for every table/index;
- `PRAGMA foreign_key_list` for every table;
- explicit STRICT status and table options;
- expected generated autoindexes and their uniqueness/column metadata.

Object ordering MUST be deterministic by UTF-8 byte ordering of object type, name and owner. Introspection rows MUST be ordered by their documented sequence/ordinal fields, with a deterministic tie-breaker. The exact ordering grammar and SQLite result-column mapping must be frozen in the implementation profile.

No object is ignored merely because it is internal, generated, empty, or currently unused. Only the explicitly enumerated SQLite internal metadata that is outside the application schema inventory may be excluded, and every exclusion must be documented.

## 5. Source row inventory and SQLite value encoding

Ordinal-1 source inventory includes empty tables and every row in every recognized source object. It must be stable across process, locale and Python runtime.

For each row, encode each column with an explicit storage-class tag and unambiguous length framing. The canonical profile MUST distinguish:
- NULL;
- INTEGER, encoded as signed 64-bit two's-complement in a fixed byte order;
- REAL, encoded from the SQLite value's IEEE-754 binary64 representation, not locale-formatted decimal text;
- TEXT, encoded as the exact byte sequence and byte length returned by SQLite, without lossy Unicode replacement or implicit normalization;
- BLOB, encoded as exact bytes and byte length.

Each value encoding MUST be length-framed; concatenating unframed values is prohibited. The row encoding includes the exact column ordinal and storage-class tag. Row ordering is deterministic by the complete canonical row byte sequence, with duplicates retained as duplicate entries. This makes the digest a multiset digest while preserving duplicate multiplicity. Table identity, column order and row count are included in the table descriptor.

If the selected SQLite API/runtime cannot expose the exact required TEXT bytes or REAL representation reliably, the fixture is not fingerprintable under this profile and acceptance is blocked; do not substitute decoded/reformatted values. Any SQLite-specific edge case (including signed zero, non-finite REAL values, invalid UTF-8 TEXT, embedded NUL, and integer boundary values) must have an explicit golden test before implementation acceptance.

## 6. Canonical envelope and digest framing

The semantic fingerprint MUST be computed from a versioned canonical envelope. The envelope includes the profile identifier, scope (`ORDINAL_1_PRE` or `ORDINAL_2_POST`), database encoding, lineage/ordinal metadata, schema inventory digest, source inventory digest, active-row inventory digest, and all required predicate outcomes.

Canonical JSON uses RFC 8785 JCS, UTF-8, no BOM, no trailing newline. The exact envelope schema, key set, value types, nullability and array ordering are closed by the implementation profile; no unknown keys or omitted required keys are allowed.

Digest framing MUST use explicit domain separation and length framing, not raw concatenation of variable-length fields. The profile MUST freeze the exact domain prefix bytes and the exact envelope canonicalization version before any fingerprint is generated. SHA-256 is the selected digest algorithm. No placeholder or inferred digest is permitted.

The implementation MUST publish golden vectors containing:
- canonical envelope bytes;
- byte length;
- domain prefix bytes;
- final SHA-256;
- a decoded human-readable descriptor;
- negative vectors for changed field, reordered field/array, omitted value, wrong type, invalid UTF-8 and altered row multiplicity.

Golden vectors are design/implementation artifacts until independently reproduced by executable tests.

## 7. Exclusions and volatile values

A fingerprint may exclude a value only when it is explicitly classified as non-semantic and the exclusion is justified in the profile.

Permitted exclusions are limited to values that cannot affect admission, schema/data meaning or recovery classification, such as:
- physical database file path;
- WAL/SHM file names and transient checkpoint counters;
- connection-local values that are recorded separately as runtime evidence;
- nondeterministic timestamps in the migration ledger, only if the ledger timestamp is separately validated for presence/type and is not used as an admission or ordering fact.

The following MUST NOT be excluded:
- schema SQL or introspection metadata;
- C1 lineage, source disposition, ledger artifact/checksum/predecessor identities;
- `user_version`;
- source table names, columns, row counts, row contents or source digests;
- active business row counts/content;
- installation/genesis metadata values;
- FK, index, trigger, CHECK, UNIQUE and STRICT properties;
- database encoding;
- any field used by migration admission, Host admission, rollback, or recovery.

A timestamp may not be excluded merely because it is inconvenient to make deterministic. Its role and validation rule must be stated.

## 8. Fixture construction and custody

The canonical ordinal-2 acceptance fixture MUST be created only from a database that has completed ordinal 1 and passed fresh read-only ordinal-1 postflight with exact `NO_LEGACY_SOURCE`.

Fixture creation procedure:
1. Quiesce all Host and database writers.
2. Verify no active write transaction or open application UoW remains.
3. Create an SQLite Online Backup to a new isolated fixture path.
4. Close and flush the backup destination.
5. Open the backup read-only using the exact target SQLite runtime.
6. Verify ordinal-1 lineage, ledger, `user_version=1`, source inventory/disposition, schema inventory, `foreign_key_check`, `quick_check`, and the expected pre-fingerprint.
7. Record raw fixture SHA-256, byte length, backup method/runtime, creation time, source database identity, and pre-fingerprint.
8. Mark the fixture immutable; tests operate on disposable byte-for-byte copies, never on the canonical fixture.

The fixture MUST NOT be hand-created by copying selected tables, editing a database file, replaying partial SQL, or fabricating ledger/source rows. A fixture from `LEGACY_IMPORT_DEFERRED`, unknown source history, mixed lineage, or failed admission is not an ordinal-2 positive fixture.

A negative fixture may be derived from a disposable positive-fixture copy by a test harness that records the exact mutation and expected rejection. It must never replace or alter the canonical positive fixture.

## 9. Backup and restore fingerprint rules

An Online Backup or restored database may have a different raw file SHA-256 while retaining the same semantic fingerprint. This is acceptable only when:
- the backup/restore operation is independently verified;
- the restored database passes exact schema/source/data/ledger/user_version checks;
- its semantic fingerprint equals the expected source fingerprint;
- its raw file checksum is recorded separately.

A matching semantic fingerprint does not prove that a backup file is byte-identical or that the backup operation was performed correctly. A matching raw checksum does not prove semantic acceptance. Both evidence dimensions are required.

Restore acceptance MUST target an isolated path. No test or recovery operation may overwrite the source database as part of fingerprint verification.

## 10. Ordinal-2 acceptance integration

The acceptance runner MUST bind:
- admitted ordinal-1 pre-fingerprint;
- immutable SQL artifact raw checksum;
- immutable Manifest digest;
- expected ordinal-2 post-fingerprint;
- actual in-transaction post-fingerprint;
- actual fresh read-only postflight fingerprint;
- fixture and backup raw checksums;
- SQLite runtime/build identity.

All values must be concrete and cross-reference the exact run identity. The ordinal-2 C1 ledger stores the exact pre/post fingerprint values and Manifest/artifact identities specified by its schema contract. No fingerprint may be generated after the fact and inserted to make an observed database appear accepted.

Any mismatch, unsupported storage-class behavior, source drift, missing object, extra object, changed row multiplicity, unrecognized encoding, or unclassified excluded field blocks acceptance.

## 11. Semantic Fingerprint v1 byte-grammar binding

The exact profile is frozen in `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`. It normatively defines:
- profile/envelope/codec identifiers;
- U64BE, FRAME, COUNTED, typed SQLite value, RECORD and ROW encodings;
- exact UTF-8-only admission and lossless storage-class handling;
- exact SQLite 3.37.0 PRAGMA result-column mappings including `table_list` for STRICT status, and the sole `sqlite_schema.rootpage` physical-field exclusion; application autoindexes remain included and unexpected `sqlite_%` objects are rejected;
- complete six-table C1 control/metadata inventory (lineage state, ledger, source inventory/disposition/history, installation metadata), with only the ordinal-2 ledger row using its bounded seven-field projection;
- schema/source/active/metadata inventory composition and deterministic ordering;
- hierarchical SHA-256 domains and raw-digest-byte composition;
- the exact 15-key RFC 8785 envelope, with all potentially wide integers represented as canonical decimal strings;
- ordinal-1 pre and ordinal-2 post scope predicates and the ledger's exact 7-field included / 4-field independently validated excluded projection;
- mandatory primitive, schema, data, full-envelope and negative golden-vector obligations.

This closes the design-level canonical envelope schema and byte-framing constants previously listed as open. It does not close executable SQLite 3.37.0 PRAGMA column mapping, code, golden-vector reproduction, fixture generation, actual pre/post digests, backup/restore, failure-injection or Windows runtime evidence. No SQL or migration is generated or executed.

## 12. Closure and remaining evidence

This contract closes the design distinction between raw file identity and semantic state identity, defines the ordinal-1 fixture provenance, the pre/post inventory scopes, SQLite value preservation requirements, canonical envelope/digest boundary, exclusions, and backup/restore comparison rules.

Still open:
- implementation-level exact canonical envelope schema and byte-framing constants;
- executable fingerprint implementation and independently reproduced golden vectors;
- canonical ordinal-1 fixture creation and raw checksum;
- actual ordinal-1 pre-fingerprint and ordinal-2 expected post-fingerprint;
- exact SQLite 3.37.0 behavior for all storage classes and introspection APIs;
- statement-level failure-injection, backup/restore, and Windows runner evidence.

These are intentionally concrete artifacts/evidence and cannot be filled with placeholders or guesses. This document does not authorize generating SQL or executing a migration. `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.


## 13. Conformance acceptance binding

Executable acceptance is governed by `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CONFORMANCE-ACCEPTANCE-CONTRACT.md`. That contract defines the mandatory primitive, schema, data, metadata/ledger, envelope, metamorphic, scope and evidence tests. The combined C1 schema scope is five STRICT tables from ordinal 1 plus 21 STRICT tables created by ordinal 2; ordinal-2 index/trigger counts are additions to the ordinal-1 inventory. The semantic fingerprint profile binds every introspection group to its parent object and covers source object types table/index/trigger/view.


## 14. Fingerprint scope cardinality and ledger digest binding — 2026-12-16

The canonical fingerprint profile resolves the pre/post inventory cardinalities from the physical migration sequence:

- Ordinal-1 pre-state has no ordinal-2 active business tables and therefore has an explicit zero-pair active inventory (`COUNTED([])`) and `active_business_table_count_decimal="0"`.
- Ordinal-2 post-state has exactly 20 active business table pairs, including every zero-row table, and `active_business_table_count_decimal="20"`.
- Ordinal-1 metadata inventory has exactly the five ordinal-1 C1-owned control tables. Ordinal-2 metadata inventory has six pairs, adding `installation_metadata`, which ordinal 2 creates.
- `ledger_projection_sha256` is exactly the `CLEA-SQLITE-TABLE-DATA` digest of the scoped `c1_migration_ledger` canonical ROW stream, and equals the ledger table-data digest used in the metadata inventory. Ordinal-1 row uses all 11 physical columns; ordinal-2 row uses only the seven stable projection fields with local ROW ordinals 0–6. Excluded ordinal-2 fields remain independently validated.

This supersedes any reading that treats the 20 ordinal-2 business tables or `installation_metadata` as present in ordinal-1 pre-state. Synthetic reference vectors are in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-DATA-INVENTORY-GOLDEN-VECTORS.md`; they do not replace canonical fixture evidence.
