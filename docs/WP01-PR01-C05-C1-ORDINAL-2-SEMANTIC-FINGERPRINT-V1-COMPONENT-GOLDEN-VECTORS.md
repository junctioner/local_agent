# C1 Semantic Fingerprint v1 — Component Golden Vectors

Status: DESIGN VECTOR BASELINE — INDEPENDENT REPRODUCTION AND FIXTURE ACCEPTANCE OPEN  
Date: 2026-12-16  
Normative byte grammar: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md  
Primitive vectors: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-PRIMITIVE-GOLDEN-VECTORS.md

This document adds fixture-independent synthetic component vectors. It does not claim to describe a real C1 database, canonical fixture, actual source inventory, actual active schema, actual migration ledger, or accepted ordinal pre/post state. Synthetic digest-looking fields are fixed test inputs only. Full schema/source/active/metadata inventory acceptance requires the exact cardinalities and live SQLite introspection required by the normative profile.

## 1. Synthetic input contract

The synthetic example uses one illustrative table named \`main.demo\`, with two columns and one row. It exists only to exercise exact descriptor and digest framing.

- Table name: UTF-8 \`demo\`.
- Schema name: UTF-8 \`main\`.
- STRICT flag: INTEGER 1.
- Column count: INTEGER 2.
- Column inventory SHA-256 text: 64 zero characters (synthetic input).
- Example row: column 0 INTEGER 7; column 1 TEXT \`x\`.
- Row count decimal text: \`1\`.
- Source inventory identity: INTEGER 1.
- Source schema digest text: 64 \`1\` characters (synthetic input).
- Existing typed-content digest text: 64 \`2\` characters (synthetic input).
- Source inventory format: \`c1-source-inventory/1\`.
- Source inventory digest text: 64 \`3\` characters (synthetic input).

The synthetic hashes above are not assertions about any actual DDL, source SQL, C1 manifest, or source inventory row. No real fixture values are inferred.

## 2. Component C-001 — Row and table-data digest

Input row, in table_xinfo column order:
- ordinal 0: INTEGER 7;
- ordinal 1: TEXT \`x\`.

Complete ROW bytes (55 bytes):

\`524f5731000000000000000200000000000000000100000000000000080000000000000007000000000000000103000000000000000178\`

Row digest domain: \`CLEA-SQLITE-ROW\`.

Complete Row digest preimage (82 bytes):

\`434c45412d53514c4954452d524f57007631000000000000000037524f5731000000000000000200000000000000000100000000000000080000000000000007000000000000000103000000000000000178\`

Expected Row SHA-256:

\`f877b62f158d67f339f65082e400350ae11a6e20a1100a721e19906259ed8429\`

**Important table-data distinction:** the table-data node consumes a COUNTED sequence of raw 32-byte Row digests, after sorting source rows by complete ROW bytes. It does not consume the complete ROW byte strings directly. For this one-row example, table-data payload is COUNTED([raw Row digest]) (48 bytes):

\`00000000000000010000000000000020f877b62f158d67f339f65082e400350ae11a6e20a1100a721e19906259ed8429\`

Table-data domain: \`CLEA-SQLITE-TABLE-DATA\`.

Complete table-data digest preimage (105 bytes):

\`434c45412d53514c4954452d5441424c452d4441544100763100000000000000003000000000000000010000000000000020f877b62f158d67f339f65082e400350ae11a6e20a1100a721e19906259ed8429\`

Expected table-data SHA-256:

\`53d390ef708d210a412f0dec360b7ced6c54265979ffacabb823ada38180b312\`

This vector detects the common but incorrect implementation that feeds ROW bytes, rather than raw Row digest bytes, into the table-data COUNTED stream.

## 3. Component C-002 — Table descriptor RECORD

The table descriptor has exactly five fields, in normative order:
1. \`schema_name\` = TEXT \`main\`;
2. \`table_name\` = TEXT \`demo\`;
3. \`strict\` = INTEGER 1;
4. \`column_count\` = INTEGER 2;
5. \`column_inventory_sha256\` = TEXT of 64 zero characters.

Expected complete descriptor RECORD (247 bytes):

\`435244310000000000000005000000000000000b736368656d615f6e616d650300000000000000046d61696e000000000000000a7461626c655f6e616d6503000000000000000464656d6f00000000000000067374726963740100000000000000080000000000000001000000000000000c636f6c756d6e5f636f756e7401000000000000000800000000000000020000000000000017636f6c756d6e5f696e76656e746f72795f73686132353603000000000000004030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030\`

Table-descriptor domain: \`CLEA-SQLITE-TABLE-DESCRIPTOR\`.

Expected descriptor SHA-256:

\`3291e8649059aab598d21637781a37e3e8d9db3f843aa96ec1e63eb481a8b0d3\`

The table node payload is COUNTED([complete descriptor RECORD bytes, raw 32-byte table-data digest]) (303 bytes):

\`000000000000000200000000000000f7435244310000000000000005000000000000000b736368656d615f6e616d650300000000000000046d61696e000000000000000a7461626c655f6e616d6503000000000000000464656d6f00000000000000067374726963740100000000000000080000000000000001000000000000000c636f6c756d6e5f636f756e7401000000000000000800000000000000020000000000000017636f6c756d6e5f696e76656e746f72795f73686132353603000000000000004030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030000000000000002053d390ef708d210a412f0dec360b7ced6c54265979ffacabb823ada38180b312\`

Table domain: \`CLEA-SQLITE-TABLE\`.

Complete table digest preimage (332 bytes):

\`434c45412d53514c4954452d5441424c4500763100000000000000012f000000000000000200000000000000f7435244310000000000000005000000000000000b736368656d615f6e616d650300000000000000046d61696e000000000000000a7461626c655f6e616d6503000000000000000464656d6f00000000000000067374726963740100000000000000080000000000000001000000000000000c636f6c756d6e5f636f756e7401000000000000000800000000000000020000000000000017636f6c756d6e5f696e76656e746f72795f73686132353603000000000000004030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030000000000000002053d390ef708d210a412f0dec360b7ced6c54265979ffacabb823ada38180b312\`

Expected table SHA-256:

\`c863912f8527be2b3fc97739681b795e254ef6204ba64f3f9fbdbedf72545545\`

## 4. Component C-003 — Active-table descriptor and pair framing

The active-table descriptor has exactly four fields:
1. \`table_name\` = TEXT \`demo\`;
2. \`column_count\` = INTEGER 2;
3. \`column_inventory_sha256\` = TEXT of 64 zero characters;
4. \`row_count_decimal\` = TEXT \`1\`.

Expected complete descriptor RECORD (219 bytes):

\`435244310000000000000004000000000000000a7461626c655f6e616d6503000000000000000464656d6f000000000000000c636f6c756d6e5f636f756e7401000000000000000800000000000000020000000000000017636f6c756d6e5f696e76656e746f72795f736861323536030000000000000040303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030300000000000000011726f775f636f756e745f646563696d616c03000000000000000131\`

The active inventory pair is FRAME(descriptor RECORD) || raw 32-byte table-data digest. Expected pair length: 259 bytes.

The pair's initial 8-byte descriptor length is \`00000000000000db\`; the final 32 bytes are the raw digest \`53d390ef708d210a412f0dec360b7ced6c54265979ffacabb823ada38180b312\`.

This one-pair example is only a pair-codec vector. It is **not** a valid complete ordinal-2 post-state active inventory, which requires exactly 20 named table pairs including zero-row tables. The ordinal-1 pre-state active inventory has zero pairs because the 20 tables are created only by ordinal 2.

## 5. Component C-004 — Source-object descriptor and pair framing

The source descriptor follows the exact eight-column physical order of \`c1_source_inventory\`:
1. \`inventory_id\` = INTEGER 1;
2. \`source_object_name\` = TEXT \`demo\`;
3. \`source_object_type\` = TEXT \`table\`;
4. \`source_schema_sql_sha256\` = TEXT of 64 \`1\` characters;
5. \`row_count\` = INTEGER 1;
6. \`typed_content_digest_sha256\` = TEXT of 64 \`2\` characters;
7. \`inventory_format_version\` = TEXT \`c1-source-inventory/1\`;
8. \`inventory_digest_sha256\` = TEXT of 64 \`3\` characters.

Expected complete source descriptor RECORD (541 bytes):

\`435244310000000000000008000000000000000c696e76656e746f72795f696401000000000000000800000000000000010000000000000012736f757263655f6f626a6563745f6e616d6503000000000000000464656d6f0000000000000012736f757263655f6f626a6563745f747970650300000000000000057461626c650000000000000018736f757263655f736368656d615f73716c5f736861323536030000000000000040313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131313131310000000000000009726f775f636f756e740100000000000000080000000000000001000000000000001b74797065645f636f6e74656e745f6469676573745f736861323536030000000000000040323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232323232320000000000000018696e76656e746f72795f666f726d61745f76657273696f6e03000000000000001563312d736f757263652d696e76656e746f72792f310000000000000017696e76656e746f72795f6469676573745f73686132353603000000000000004033333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333\`

The source inventory pair is FRAME(descriptor RECORD) || raw 32-byte live-object digest. Expected pair length: 581 bytes. The final 32 bytes are the same raw table-data digest used above.

This one-pair example is only a pair-codec vector. It is **not** a valid complete source inventory: a real inventory must include every manifest-recognized source object exactly once, with all recognized tables, indexes, triggers and views, including empty tables. SQLite-generated autoindexes are included in schema inventory but are not promoted to source inventory objects.

The stored \`typed_content_digest_sha256\` is a synthetic independent field and is not substituted for the new live table-data digest.

## 6. Component C-005 — Metadata inventory pair framing

A metadata pair has this exact form:

\`FRAME(UTF8(table_name)) || U64BE(row_count) || raw_32_byte_table_data_digest\`

For synthetic table name \`installation_metadata\`, row count 1, and the example table-data digest, expected pair length is 69 bytes:

\`0000000000000015696e7374616c6c6174696f6e5f6d65746164617461000000000000000153d390ef708d210a412f0dec360b7ced6c54265979ffacabb823ada38180b312\`

This one-pair example tests pair framing only. A valid ordinal-1 pre-state metadata inventory contains exactly five C1 control-table pairs; ordinal-2 post-state contains exactly six pairs, adding `installation_metadata`. The ordinal-2 ledger row uses its seven-field projection and local ROW ordinals 0–6; all other metadata rows use their full table_xinfo cids.

## 7. Required negative and metamorphic checks

A conforming vector harness must additionally demonstrate:
- changing any field order in a descriptor changes its bytes and digest or is rejected;
- changing TEXT to BLOB with identical payload bytes changes VALUE bytes;
- changing INTEGER 7 to REAL 7.0 changes VALUE bytes;
- replacing raw 32-byte child digest with 64-byte hexadecimal ASCII is rejected;
- feeding ROW bytes rather than raw Row digest bytes into table-data COUNTED produces a different digest and fails the expected vector;
- omitting a descriptor FRAME or the row-count U64BE changes the pair bytes and fails;
- duplicate rows remain duplicated in the sorted Row-digest stream;
- one-pair active/source/metadata streams are rejected as complete inventories even though their pair codec is valid;
- any missing or extra active/source/metadata identity rejects the corresponding full inventory.

## 8. Independent reproduction and execution boundary

The values in this document are deterministic reference vectors derived from the stated synthetic inputs and byte grammar. They have not been run against the target application implementation, SQLite 3.37.0, or a canonical fixture. The vector-generation calculation is not the production encoder and does not constitute independent implementation acceptance.

A future acceptance package must reproduce all bytes and digests using an independent oracle, record its language/runtime and exact source revision, and then separately test the application implementation. Canonical fixture vectors must be generated only from accepted immutable ordinal-1 and ordinal-2 artifacts and the exact admitted database state.

This document changes design/vector documentation only. It does not authorize or perform SQL/DDL generation, migration materialization, database creation, fingerprint implementation, test execution, SQLite runtime probing, Windows execution, backup/restore, or production activation. \`execution_enabled=false\`; all Executors and Production Credential Issuer remain disabled.
