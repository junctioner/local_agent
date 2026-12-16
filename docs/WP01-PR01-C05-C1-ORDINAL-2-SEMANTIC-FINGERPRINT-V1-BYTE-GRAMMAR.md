# C1 Ordinal-2 Semantic Fingerprint v1 — Exact Byte Grammar

Status: DESIGN CLOSED — IMPLEMENTATION, GOLDEN-VECTOR REPRODUCTION AND RUNTIME EVIDENCE OPEN  
Date: 2026-12-16  
Applies to: C1 ordinal 1 pre-state and ordinal 2 post-state  
Normative parent: `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`

This document freezes the canonical envelope, typed value encoding, inventory hierarchy, sorting, and SHA-256 framing. It defines no SQL, migration, fixture bytes, executable code, or runtime result. It does not authorize implementation or migration execution.

## 1. Immutable profile identifiers

- Fingerprint profile: `clea-sqlite-semantic-fingerprint/1`
- Envelope schema: `clea-sqlite-semantic-fingerprint-envelope/1`
- Value/record codec: `clea-sqlite-value-record/1`
- Digest: SHA-256
- Integer and length byte order: unsigned/signed big-endian as specified below
- Database encoding admitted by this profile: exact SQLite encoding name `UTF-8` only
- JSON canonicalization: RFC 8785 JCS, UTF-8, no BOM, no trailing newline

Profile identifiers are exact, case-sensitive ASCII strings. Unknown identifiers fail closed. No alias, negotiation, normalization, or fallback is permitted.

## 2. Primitive byte functions

All lengths and counts in this profile are unsigned 64-bit big-endian integers (`U64BE`). A value outside `0..2^64-1` is invalid. No varint, platform-native integer, delimiter-only framing, or implicit terminator is allowed.

- `FRAME(x) = U64BE(byte_length(x)) || x`
- `COUNTED(items) = U64BE(item_count) || FRAME(item_1) || ... || FRAME(item_n)`
- `ASCII(s)` is the exact ASCII byte sequence of the stated literal.
- `UTF8(s)` is strict UTF-8 encoding of Unicode scalar values. Invalid scalar sequences are rejected; replacement characters MUST NOT be inserted.
- Hexadecimal digest strings in the JSON envelope are exactly 64 lowercase ASCII hexadecimal characters.

For each digest node, the input is exactly:
`ASCII(domain) || 0x00 || ASCII("v1") || 0x00 || U64BE(payload_length) || payload`.
The SHA-256 output is represented in descriptors as lowercase hexadecimal. Domain strings below are exact and case-sensitive.

## 3. SQLite value codec

Every SQLite value is encoded as:
`VALUE = one_byte_tag || U64BE(payload_length) || payload`.

| SQLite storage class | Tag | Payload |
|---|---:|---|
| NULL | `0x00` | empty |
| INTEGER | `0x01` | exactly 8-byte signed two's-complement big-endian |
| REAL | `0x02` | exactly 8-byte IEEE-754 binary64 big-endian bit pattern |
| TEXT | `0x03` | exact UTF-8 bytes returned for the SQLite TEXT value |
| BLOB | `0x04` | exact BLOB bytes |

INTEGER values outside signed 64-bit range are invalid. REAL values are not decimal-formatted, rounded, or converted through JSON numbers. Preserve the exact binary64 bit pattern, including signed zero. NaN and infinities are rejected by this profile unless a future profile explicitly defines them; they are not silently normalized. TEXT is accepted only when the UTF-8 database encoding is verified and the API yields exact UTF-8 bytes without replacement. Embedded NUL is preserved as a byte. BLOB is never decoded.

The empty payload still carries its tag and zero length. SQL NULL is never represented as empty TEXT or omitted JSON. A runtime unable to expose these exact representations blocks fingerprinting.

## 4. Record and row codec

A record is an ordered sequence of named fields. Its encoding is:

`RECORD = ASCII("CRD1") || U64BE(field_count) || FIELD_1 || ... || FIELD_n`

Each field is:

`FIELD = FRAME(UTF8(field_name)) || VALUE(sqlite_value)`

Field names are exact ASCII identifiers defined by the inventory mapping. Field order is fixed by the relevant mapping below, not alphabetic order. Duplicate field names, unknown fields, missing fields, and type mismatches are invalid.

A table data row is encoded as:

`ROW = ASCII("ROW1") || U64BE(column_count) || (U64BE(column_ordinal) || VALUE(value))...`

Column ordinals are zero-based and contiguous in the exact `table_xinfo` order. Hidden/generated columns are included exactly as reported; a table descriptor identifies each column's cid, name, declared type, not-null flag, default value, PK ordinal, and hidden code. The value count must equal the complete column inventory count. Rows are sorted by unsigned lexicographic comparison of the complete encoded ROW bytes. Equal rows are retained; multiplicity is significant.

## 5. Inventory construction and ordering

All textual SQLite metadata is obtained from the admitted UTF-8 database using the exact SQLite 3.37.0 target runtime. SQL text is the exact TEXT value returned by SQLite metadata; do not parse, pretty-print, normalize whitespace, rewrite quoting, or reconstruct it from source DDL.

### 5.1 Schema inventory

The schema inventory contains every application-object row returned by `sqlite_schema`, including tables, explicit indexes, autoindexes, triggers and views. The `sqlite_schema` record uses exactly these fields in this order: `type, name, tbl_name, sql`. The physical `rootpage` field is deliberately excluded because it is a page-allocation locator that may change under VACUUM, backup/restore or page reorganization without changing schema semantics. This is the only excluded `sqlite_schema` field.

The introspection result-column mappings are frozen to the SQLite 3.37.0 interfaces:
- `table_list`: `schema, name, type, ncol, wr, strict`;
- `table_xinfo`: `cid, name, type, notnull, dflt_value, pk, hidden`;
- `index_list`: `seq, name, unique, origin, partial`;
- `index_xinfo`: `seqno, cid, name, desc, coll, key`;
- `foreign_key_list`: `id, seq, table, from, to, on_update, on_delete, match`.

Each result row is encoded as a RECORD using exactly the listed field names and order. Every result row is included, including autoindexes and generated/hidden columns. For `table_list`, include exactly the rows in schema `main` whose names correspond to application tables/views inventoried in `sqlite_schema`; the SQLite pseudo-table rows `sqlite_schema` and `sqlite_temp_schema` are not application objects and are omitted. Any temp-schema object, virtual/shadow table, unexpected `sqlite_%` object (other than application autoindexes in `sqlite_schema`), or unpaired `table_list` row is a hard rejection. An autoindex row in `sqlite_schema` is included when its `tbl_name` identifies an inventoried application table; its SQL value may be NULL and must be encoded as NULL. No blanket `sqlite_%` exclusion is permitted: SQLite internal objects such as `sqlite_sequence` or `sqlite_stat*` are not expected for this schema and cause rejection if present. Autoindex names beginning `sqlite_autoindex_` are application-schema objects and are included. Any unexpected object is a hard rejection, not an exclusion.

Schema object ordering is unsigned lexicographic UTF-8 byte order by `type`, then `name`, then `tbl_name`. Within each object, introspection rows retain the documented sequence/ordinal order; where the API does not guarantee a unique order, sort by complete encoded RECORD bytes and retain duplicates. Object SQL NULL is encoded as NULL, not empty text.

### 5.2 Source inventory

Include every recognized source object, including empty objects. Each source object descriptor includes exact object identity, column inventory, row count as a canonical decimal string, and a row-multiset digest. Source objects sort by unsigned lexicographic UTF-8 bytes of exact object name. Source rows use the ROW codec and sort as specified in §4.

### 5.3 Active business inventory

For `ORDINAL_2_POST`, include each of the exact 20 active business tables with table identity, canonical decimal row count, column inventory and table-data digest; all 20 are required even when empty. The 21st ordinal-2 table, `installation_metadata`, belongs only to the metadata inventory. For `ORDINAL_1_PRE`, none of the 20 ordinal-2 active business tables exists yet, so the active business inventory is an explicit zero-pair `COUNTED([])` inventory with its fixed domain-separated empty digest. Do not synthesize future table descriptors into the pre-state.

### 5.4 Metadata and ledger inventory

Installation/genesis metadata rows are encoded as complete ordered records and sorted by exact UTF-8 key bytes. The C1 ledger projection is encoded in the exact field order:
`lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256`.
Ordinal numeric values use the INTEGER value codec. The four excluded ordinal-2 ledger fields remain independently checked and are not added to this projection:
`pre_fingerprint_sha256, post_fingerprint_sha256, manifest_digest_sha256, applied_at_utc`.
No other ledger field may be excluded. The envelope field `ledger_projection_sha256` is exactly the `CLEA-SQLITE-TABLE-DATA` digest of the `c1_migration_ledger` canonical ROW stream for the relevant scope. It is the same raw digest represented by the `c1_migration_ledger` metadata-inventory pair; it is not a separate digest node or domain. Both ordinal-1 and ordinal-2 ledger rows use the same seven-field stable identity projection. The remaining four physical fields are independently validated against the admitted pre-fingerprint, computed post-fingerprint, exact Manifest digest and operation timestamp; they are not hashed into the semantic fingerprint. This prevents the ordinal-1 post-fingerprint and Manifest digest from recursively hashing themselves.

### 5.5 Exact descriptor records

The table descriptor RECORD has exactly these fields in order:
`schema_name` (TEXT, exact `main`), `table_name` (TEXT, exact SQLite name), `strict` (INTEGER 0 or 1 from the matching `table_list.strict` value), `column_count` (INTEGER equal to `table_list.ncol` and the `table_xinfo` row count), and `column_inventory_sha256` (TEXT, lowercase hex SHA-256 digest of the COUNTED ordered `table_xinfo` RECORD stream). For this field only, compute `SHA256(COUNTED(ordered_table_xinfo_RECORD_bytes))` directly, with no domain prefix, no extra FRAME around the COUNTED stream, and no hexadecimal-text conversion of its input. This is a descriptor sub-digest, not a separately named digest node in §6; its exact raw-SHA-256 construction is fixed here to remove ambiguity. The ordered records use the `table_xinfo` field mapping and ordering already frozen in §5.1. Empty streams, if ever admitted by a future table shape, still hash the eight-byte zero-count COUNTED encoding; the current C1 application tables must have at least one column. The matching `table_list` row is included in the schema inventory and must identify the same schema/name/table type/column count/STRICT value; disagreement is a hard rejection. The table-data row count is the COUNTED child count and is not duplicated as a descriptor field.

Each source-object descriptor RECORD is the complete `c1_source_inventory` row in this exact physical column order:
`inventory_id` (INTEGER), `source_object_name` (TEXT exact name), `source_object_type` (TEXT exact enum `table|index|trigger|view`), `source_schema_sql_sha256` (TEXT lowercase 64-hex SHA-256 of the exact source SQL bytes), `row_count` (INTEGER for tables; NULL for non-table objects), `typed_content_digest_sha256` (TEXT lowercase 64-hex for tables; NULL for non-table objects), `inventory_format_version` (TEXT exact registered profile), and `inventory_digest_sha256` (TEXT lowercase 64-hex). These values are read from the corresponding `c1_source_inventory` row and cross-checked against the live source object inventory and row contents. The stored `typed_content_digest_sha256` is retained as an existing C1 source-inventory predicate; it is not assumed to equal the distinct v1 table-data digest unless the two profiles' independently specified byte codecs are proven identical. The manifest-recognized source inventory does not treat SQLite-generated autoindexes as source objects; autoindexes remain included in the schema inventory. For table objects, the paired raw 32-byte digest is the live table-data digest computed from canonical ROW bytes; for index/trigger/view objects, it is the source-schema digest defined in §6 over the exact non-NULL live `sqlite_schema.sql` UTF-8 bytes. A recognized source object with NULL SQL is invalid.

Each active-table descriptor RECORD has exactly:
`table_name` (TEXT), `column_count` (INTEGER), `column_inventory_sha256` (TEXT lowercase hex), and `row_count_decimal` (TEXT canonical nonnegative decimal). Its table-data digest is a separate raw 32-byte child. The 20 table descriptors are sorted by unsigned lexicographic UTF-8 table-name bytes.

The source-inventory payload is a COUNTED sequence of pairs sorted by source-object type then source-object name using unsigned lexicographic UTF-8 bytes. Each pair is `FRAME(source_descriptor_RECORD_bytes) || raw_32_byte_live_object_digest`; every recognized source object appears exactly once, including zero-row tables and non-table objects. For table objects, live_object_digest is the canonical table-data digest; for index/trigger/view objects it is the source-schema digest defined in §5.5. The active-inventory payload is scope-specific. `ORDINAL_1_PRE` has exactly zero active business table pairs and uses `COUNTED([])` as its payload. `ORDINAL_2_POST` has exactly 20 pairs sorted by active table-name bytes, each encoded as `FRAME(active_table_descriptor_RECORD_bytes) || raw_32_byte_table_data_digest`; all 20 ordinal-2 active tables are present, including zero-row tables. Any missing or extra post-state pair is rejection.

The metadata inventory payload is also scope-specific. `ORDINAL_1_PRE` has exactly five pairs for `c1_lineage_state`, `c1_migration_ledger`, `c1_source_disposition`, `c1_source_disposition_history`, and `c1_source_inventory`. `ORDINAL_2_POST` has exactly six pairs, adding `installation_metadata`. Each pair is `FRAME(UTF8(table_name)) || U64BE(row_count) || raw_32_byte_table_data_digest`, ordered by UTF-8 table-name bytes. A missing, extra, duplicated or wrong-scope table pair is rejection. The table-data digest is computed by §6 over each table's canonical projected rows. The exact projection for each C1 control table is defined in §15; no physical control-table row may be hashed wholesale when it contains an operational timestamp, random operation identifier, Manifest digest or self-referential fingerprint.

The metadata inventory digest covers the exact scope-specific table set: `c1_lineage_state`, `c1_migration_ledger`, `c1_source_inventory`, `c1_source_disposition`, and `c1_source_disposition_history` in ordinal-1 pre-state; those five plus `installation_metadata` in ordinal-2 post-state. For C1 control tables, fields are projected exactly as §15 specifies; projected ROW column ordinals are contiguous from zero. For `installation_metadata`, use the complete physical row in exact `table_xinfo` order. Rows sort by complete projected ROW bytes and retain duplicates. Table names sort by unsigned lexicographic UTF-8 bytes.

For `installation_metadata`, the row RECORD field order is exactly `key, value, updated_at_utc`, matching the authoritative C1 table definition. For `c1_migration_ledger`, use the seven-field stable identity projection for every row in both scopes, as defined in §5.4. All other C1 control-table projections are defined in §15. These record field orders are part of the profile and are not inferred from query planner output.

## 6. Hierarchical digest graph

Each component digest uses the domain framing in §2. Its payload is `COUNTED` over the exact child byte encodings, unless stated otherwise.

| Node | Domain | Child sequence |
|---|---|---|
| Row | `CLEA-SQLITE-ROW` | one complete ROW encoding |
| Source schema | `CLEA-SQLITE-SOURCE-SCHEMA` | exact UTF-8 bytes of non-NULL `sqlite_schema.sql` |
| Table data | `CLEA-SQLITE-TABLE-DATA` | raw 32-byte Row digests, ordered by the corresponding complete ROW bytes |
| Table descriptor | `CLEA-SQLITE-TABLE-DESCRIPTOR` | one complete table RECORD |
| Table | `CLEA-SQLITE-TABLE` | table descriptor bytes, table-data digest bytes |
| Schema inventory | `CLEA-SQLITE-SCHEMA-INVENTORY` | sorted schema-object RECORDs and introspection RECORDs |
| Source inventory | `CLEA-SQLITE-SOURCE-INVENTORY` | sorted source-object descriptor/data-digest pairs |
| Active inventory | `CLEA-SQLITE-ACTIVE-INVENTORY` | zero pairs for ordinal-1 pre-state; 20 sorted active-table descriptor/data-digest pairs for ordinal-2 post-state |
| Metadata inventory | `CLEA-SQLITE-METADATA-INVENTORY` | five C1 control-table pairs for ordinal-1 pre-state; six pairs including installation_metadata for ordinal-2 post-state, ordered by table-name bytes |
| Semantic envelope | `CLEA-SQLITE-SEMANTIC-FINGERPRINT` | canonical JCS envelope bytes |

For each row, first compute its Row digest over the complete ROW bytes (not a COUNTED list). Sort rows by their complete ROW bytes, then feed the corresponding raw 32-byte Row digests to the table-data node through COUNTED. This retains duplicate row digests and the exact row multiplicity. A table digest payload is `COUNTED([table_descriptor_bytes, raw_32_byte_table_data_digest])`. Inventory digests include child digests as raw 32-byte values, not their hexadecimal text, and include explicit zero-child counts. No digest is computed by concatenating variable-length values without FRAME/COUNTED framing.

The schema inventory payload is exactly `COUNTED([schema_object_stream, introspection_group_stream])`, where each stream is itself a complete COUNTED byte sequence. The schema-object stream is a COUNTED sequence of schema-object RECORDs in §5.1 order. The introspection-group stream is a COUNTED sequence of groups, ordered by parent table-name UTF-8 bytes and then group kind in this fixed order: `table_list`, `table_xinfo`, `index_list`, `index_xinfo`, `foreign_key_list`. Each group is encoded as `FRAME(ASCII(group_kind)) || FRAME(UTF8(schema_name)) || FRAME(UTF8(parent_object_name)) || COUNTED(ordered_group_RECORDs)`. For `index_xinfo`, parent_object_name is the exact index name; for the other groups it is the exact table name. The `table_list` group contains exactly one matching row. This binds each PRAGMA result set to its parent object and prevents identical result rows from different tables/indexes from becoming interchangeable. Each group and record is length-framed. The implementation must emit a machine-readable inventory manifest showing the group identity, stream order and record counts; this manifest is evidence, not an input that may override live introspection.

## 7. Exact canonical JSON envelope

The envelope is a JSON object with exactly these 15 keys; no additional or missing key is permitted:

| Key | JSON type | Rule |
|---|---|---|
| `active_inventory_sha256` | string | 64 lowercase hex |
| `database_encoding` | string | exact `UTF-8` |
| `envelope_version` | string | exact `clea-sqlite-semantic-fingerprint-envelope/1` |
| `integrity_results` | object | exactly `foreign_key_check` and `quick_check`; values `PASS` and `ok` |
| `ledger_projection_sha256` | string | 64 lowercase hex |
| `lineage_id` | string | exact admitted C1 lineage ID |
| `metadata_inventory_sha256` | string | 64 lowercase hex |
| `ordinal_decimal` | string | canonical base-10 nonnegative integer; no leading zero except `0` |
| `profile_id` | string | exact `clea-sqlite-semantic-fingerprint/1` |
| `schema_inventory_sha256` | string | 64 lowercase hex |
| `scope` | string | exactly `ORDINAL_1_PRE` or `ORDINAL_2_POST` |
| `source_disposition` | string | exact registered C1 disposition |
| `source_inventory_sha256` | string | 64 lowercase hex |
| `user_version_decimal` | string | canonical base-10 nonnegative integer |
| `active_business_table_count_decimal` | string | exact canonical decimal count; `0` for pre-state and `20` for ordinal-2 post-state |

The envelope does not contain raw file paths, raw file checksums, timestamps, runtime build strings, Manifest digest, SQL artifact checksum, or the pre/post fingerprint fields themselves. Those are separate evidence/predicate inputs. The `ledger_projection_sha256` envelope value MUST equal the `c1_migration_ledger` table-data digest used in the metadata inventory for the same scope. Its four excluded ordinal-2 fields are validated independently under the parent contract.

The JSON object is serialized using RFC 8785 JCS. All large or potentially 64-bit integer values are decimal strings; JSON numbers are prohibited in the envelope. No floats, negative zero, duplicate keys, non-finite values, BOM, or trailing newline are allowed. Arrays are not used in the envelope, avoiding an implicit ordering surface. The canonical UTF-8 envelope bytes are hashed as specified in §2.

## 8. Scope predicates

For `ORDINAL_1_PRE`, require exact ordinal 1, `user_version=1`, accepted ordinal-1 ledger/predecessor identity, admitted source inventory/disposition, and absence of all ordinal-2 objects and ordinal-2 ledger row.

For `ORDINAL_2_POST`, require exact ordinal 2, `user_version=2`, exact ordinal-1 and ordinal-2 contiguous ledger chain, the exact five STRICT C1-owned tables established by ordinal 1 plus the exact 21 STRICT active tables created by ordinal 2 (26 C1 application tables in total), the exact ordinal-1 trigger inventory plus the 34 ordinal-2 triggers, the exact 13 explicit indexes created by ordinal 2 plus any constraint-backed autoindexes, nine installation/genesis metadata rows, all 20 active business tables empty, and unchanged source inventory/disposition. The complete combined schema/trigger inventory must equal the union of the two immutable ordinal contracts; counts for the ordinal-2 artifact are not totals for the combined database. All scope predicates are evaluated independently before envelope construction; the envelope is not a substitute for predicate evaluation.

The parent contract's exact 7-field ledger projection and four independently validated exclusions are mandatory. No Manifest digest is fed back into the post-fingerprint.

## 9. Golden-vector obligations

Before implementation acceptance, publish:
1. primitive vectors for U64BE boundaries, FRAME, NULL/INTEGER/REAL/TEXT/BLOB, RECORD and ROW;
2. a schema-object vector with table, explicit index, autoindex, trigger, FK, CHECK and STRICT metadata;
3. a source inventory vector with empty table, duplicate rows, all five SQLite storage classes, embedded NUL TEXT, signed zero REAL, and integer boundaries;
4. complete ordinal-1 pre-envelope and ordinal-2 post-envelope canonical bytes, lengths and final digests;
5. negative vectors for changed bytes, changed row multiplicity, row reorder, object reorder, missing/extra field, wrong JSON type, invalid UTF-8, unknown profile, wrong scope, excluded-ledger-field mutation, and a non-UTF-8 database.

Golden vectors are specifications until reproduced by executable tests against exact SQLite 3.37.0 and the selected implementation runtime. Do not invent fixture-specific digests or report unexecuted vectors as verified.

## 10. Closure boundary

This document closes the design-level byte grammar and envelope field set. The executable mapping of every SQLite 3.37.0 PRAGMA result column, code implementation, golden-vector reproduction, canonical fixture/checksum, actual pre/post digests, failure injection, Online Backup/restore, and Windows runner acceptance remain implementation/evidence work.

No SQL/DDL, migration, database fixture, fingerprint implementation, or runtime test is generated or executed by this design. `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.


## 15. Pre-implementation correction — deterministic C1 control-row projections

This section is normative and supersedes the complete-row wording in §§5.4, 5.4 metadata inventory, and 5.4/5.5 ledger descriptions above wherever those statements conflict. It is a correction made before any C1 fixture, migration SQL execution, production implementation or accepted fingerprint exists. The profile identifier remains `clea-sqlite-semantic-fingerprint/1`; no prior accepted artifact is being reinterpreted.

The earlier complete-row rule is internally impossible for C1 bootstrap: the lineage row contains its own post-fingerprint and the Manifest digest; the ledger row repeats both; operational timestamps and random operation IDs differ between installations. Hashing those physical values would make the expected fingerprint self-referential or nondeterministic. Therefore each control table uses this exact stable semantic projection. All omitted physical values remain mandatory independent predicates and must match the Manifest, operation record or database constraints; exclusion never means ignoring validation.

| Table | Included fields, exact physical order | Excluded fields, independently validated |
|---|---|---|
| `c1_lineage_state` | `state_id, lineage_id, lineage_contract_version, manifest_format_version, bootstrap_artifact_id, baseline_id, status` | `manifest_digest_sha256, pre_bootstrap_fingerprint_sha256, post_bootstrap_fingerprint_sha256, created_at_utc` |
| `c1_migration_ledger` | `lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256` | `pre_fingerprint_sha256, post_fingerprint_sha256, applied_at_utc, manifest_digest_sha256` |
| `c1_source_inventory` | `inventory_id, source_object_name, source_object_type, source_schema_sql_sha256, row_count, typed_content_digest_sha256, inventory_format_version` | `inventory_digest_sha256` |
| `c1_source_disposition` | `state_id, disposition, inventory_digest_sha256, baseline_id, contract_version` | `classified_at_utc` |
| `c1_source_disposition_history` | `from_disposition, to_disposition, inventory_digest_sha256, contract_id` | `transition_id, operation_id, occurred_at_utc` |

For every projected row, the ROW field count and zero-based column ordinals correspond to the listed projection fields, not the physical `table_xinfo` cids. The projection definitions are exact and versioned. Table row counts remain physical row counts; projection does not remove or collapse rows. All projected rows are sorted by their complete projected ROW bytes and retain duplicates.

The four excluded ledger fields are checked as follows: the pre-fingerprint equals the admitted pre-state fingerprint; the post-fingerprint equals the independently computed post-state fingerprint; the Manifest digest equals the digest of the exact accepted canonical Manifest; and applied_at_utc equals the single canonical UTC operation timestamp. The excluded lineage-state fields are checked against the same exact Manifest, both fingerprints and operation timestamp. The source-inventory aggregate digest is independently recomputed from the complete canonical source inventory envelope and compared to every stored row's value. Disposition timestamp equals the operation timestamp. History UUIDs are valid UUIDv4 values, operation_id binds the operation, and occurred_at_utc equals the operation timestamp.

The seven-field ledger projection is used for ordinal-1 and ordinal-2 rows. The C1 control-table projections above apply in both `ORDINAL_1_PRE` and `ORDINAL_2_POST`. The `installation_metadata` table remains a complete-row inventory. The source inventory remains empty for the only admitted fresh baseline in the first C1 release; its projection is nevertheless frozen for a future separately admitted baseline.

This correction breaks the Manifest/fingerprint self-reference, makes the semantic fingerprint stable across operation-specific UUIDs/timestamps, and retains independent checks for every excluded physical value. Any future change to these projections requires a new fingerprint profile version and a new immutable migration artifact; the v1 profile is not edited after implementation acceptance.
