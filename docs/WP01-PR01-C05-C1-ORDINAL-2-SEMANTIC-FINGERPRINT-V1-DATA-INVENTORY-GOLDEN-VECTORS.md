# C1 Semantic Fingerprint v1 — Data and Inventory Golden Vectors

Status: SYNTHETIC DATA / INVENTORY VECTORS — DESIGN REFERENCE ONLY  
Date: 2026-12-16  
Normative source: `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`  
Acceptance source: `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CONFORMANCE-ACCEPTANCE-CONTRACT.md`

This catalogue exercises multi-row table data, duplicate multiplicity, empty tables, all five SQLite storage classes, the 20-name post-state active inventory, source-object type ordering, both metadata cardinalities, and the ledger's ordinal-2 projected row. Every value is synthetic. It is not a SQLite database, not output from SQLite 3.37.0, not a source-controlled C1 fixture, and not an accepted pre/post fingerprint.

## 1. Scope cardinalities — normative correction

The physical migration design creates the 20 active business tables only in ordinal 2. It also creates `installation_metadata` only in ordinal 2. Therefore the fingerprint inventory cardinalities are:

| Inventory | ORDINAL_1_PRE | ORDINAL_2_POST |
|---|---:|---:|
| Active business inventory | 0 pairs; explicit `COUNTED([])` | Exactly 20 pairs; all 20 tables must be empty |
| Active business table count envelope field | `0` | `20` |
| C1 metadata inventory | Exactly 5 C1-owned control tables | Exactly 6 tables, adding `installation_metadata` |
| C1 migration ledger rows | Ordinal-1 row, all 11 physical columns | Ordinal-1 full row plus ordinal-2 seven-field projection |

It is invalid to represent the ordinal-1 pre-state as if the 20 ordinal-2 business tables or `installation_metadata` already existed. The ordinal-1 active inventory is not omitted: it is the domain-separated digest of the explicit zero-pair `COUNTED([])` payload. The ordinal-2 active inventory includes exactly the 20 names listed in §4.

The six metadata names in ordinal-2 post-state are exactly: `c1_lineage_state`, `c1_migration_ledger`, `c1_source_disposition`, `c1_source_disposition_history`, `c1_source_inventory`, and `installation_metadata`. Ordinal-1 pre-state includes the first five only.

## 2. Vector DATA-001 — all storage classes, duplicates and canonical row ordering

Synthetic five-column table `demo_rows`, columns ordered 0 through 4. Each row contains NULL, INTEGER, REAL, TEXT and BLOB values. The following two distinct rows are supplied as A, B, A (A is deliberately duplicated):

- A: NULL; INTEGER -1; REAL negative zero (binary64 bits `8000000000000000`); TEXT U+00E9 (`é`, UTF-8 `c3a9`); BLOB `00ff`.
- B: NULL; INTEGER 256; REAL positive zero (binary64 bits `0000000000000000`); TEXT embedded NUL followed by `A` (bytes `0041`); empty BLOB.

Complete ROW A (117 bytes):

```text
524f5731000000000000000500000000000000000000000000000000000000000000000001010000000000000008ffffffffffffffff000000000000000202000000000000000880000000000000000000000000000003030000000000000002c3a9000000000000000404000000000000000200ff
```

Complete ROW B (115 bytes):

```text
524f5731000000000000000500000000000000000000000000000000000000000000000001010000000000000008000000000000010000000000000000020200000000000000080000000000000000000000000000000303000000000000000200410000000000000004040000000000000000
```

Row-domain SHA-256 values:

- A: `2e8d94af960bd507f7f68a26f54966da3ae57e1a5b63631dd8a117ee7f618c8b`
- B: `4131c923c3e4179d05fce2d5126460abbb396867bc62a55a5baae04048a3abaf`

Unsigned lexicographic sorting by complete ROW bytes yields B, A, A. The duplicate A digest appears twice; it is not deduplicated.

Table-data payload is `COUNTED([raw RowDigest(B), raw RowDigest(A), raw RowDigest(A)])`, exactly 128 bytes:

```text
000000000000000300000000000000204131c923c3e4179d05fce2d5126460abbb396867bc62a55a5baae04048a3abaf00000000000000202e8d94af960bd507f7f68a26f54966da3ae57e1a5b63631dd8a117ee7f618c8b00000000000000202e8d94af960bd507f7f68a26f54966da3ae57e1a5b63631dd8a117ee7f618c8b
```

Complete table-data preimage length: 162 bytes. Table-data SHA-256:

`ddce03687918a3bd10582be59a5aed0b648b1abd9767aef3b539580be8c885d7`

This vector distinguishes REAL +0.0 from -0.0, TEXT from BLOB, embedded NUL from truncation, multi-byte UTF-8 byte length from character count, and duplicate row multiplicity.

## 3. Vector DATA-002 — empty table

The empty table's table-data payload is exactly `COUNTED([])`:

`0000000000000000`

The complete `CLEA-SQLITE-TABLE-DATA` preimage is 48 bytes. Empty-table data digest:

`f0ac59b883f9d4ecf9eba42839bcb029ee1377d60792a08b328b369e592e8dcb`

An empty table still has a descriptor and an explicit zero-row count. It is not omitted from an inventory whose scope requires that table.

## 4. Vector INV-ACTIVE-001 — exact 20-name ordinal-2 active inventory

The 20 names below are copied from the closed ordinal-2 core schema object inventory and sorted by unsigned UTF-8 name bytes:

1. `attempt_state_projection`
2. `audit_events`
3. `audit_transactions`
4. `authorization_requests`
5. `authorization_state_projection`
6. `capability_tokens`
7. `confirmation_views`
8. `evidence`
9. `evidence_state_projection`
10. `execution_attempts`
11. `idempotency_keys`
12. `recovery_observations`
13. `recovery_sessions`
14. `result_state_projection`
15. `results`
16. `risk_notice_snapshots`
17. `task_conflicts`
18. `task_revisions`
19. `task_state_projection`
20. `tasks`

Synthetic codec inputs for each of the 20 active descriptors: `column_count=1`, `column_inventory_sha256=64 zero characters`, `row_count_decimal="0"`; each raw table-data digest is the empty-table digest from DATA-002. These are intentionally synthetic descriptor fields, not claims about the actual table column definitions. Each active pair is `FRAME(active_descriptor_RECORD) || raw_32_byte_empty_table_data_digest`.

- Pair count: 20.
- Each synthetic descriptor RECORD: 239 bytes.
- Each pair: 279 bytes.
- Outer active-inventory COUNTED payload: 5,619 bytes.
- Complete `CLEA-SQLITE-ACTIVE-INVENTORY` preimage: 5,659 bytes.
- Synthetic post-state active-inventory digest:

`33fbd95873f9f5be24c265a3cebd0c6decea6f69139a438cc712664665497447`

Ordinal-1 active inventory is a different scope vector: zero pairs, payload `0000000000000000`, complete preimage length 48, digest:

`953f9fdc92d73ffabb4485bd9b7f543b3b5faebb02958aebc135be02823ad0a9`

The 20-pair vector is post-state only. The pre-state zero-pair vector is not interchangeable with 20 empty table pairs.

## 5. Vector INV-SOURCE-001 — mixed source object types

Four synthetic source objects exercise all permitted object types. The SQL strings below are exact synthetic UTF-8 inputs for this vector only; they were not executed:

| Type | Exact object name | Synthetic SQL text |
|---|---|---|
| table | `demo_rows` | `CREATE TABLE demo_rows(a,b,c,d,e)` |
| index | `idx_demo_rows_value` | `CREATE INDEX idx_demo_rows_value ON demo_rows(b)` |
| trigger | `trg_demo_rows_insert` | `CREATE TRIGGER trg_demo_rows_insert AFTER INSERT ON demo_rows BEGIN SELECT 1; END` |
| view | `v_demo_rows` | `CREATE VIEW v_demo_rows AS SELECT a FROM demo_rows` |

For each descriptor, use the exact eight-field physical order: `inventory_id`, `source_object_name`, `source_object_type`, `source_schema_sql_sha256`, `row_count`, `typed_content_digest_sha256`, `inventory_format_version`, `inventory_digest_sha256`. Synthetic `inventory_id` values are table=1, index=2, trigger=3, view=4; `inventory_format_version=c1-source-inventory/1`; `inventory_digest_sha256` is 64 ASCII `3` characters.

- Table descriptor: `row_count=3`; `typed_content_digest_sha256` is 64 ASCII `2` characters; live-object child is the DATA-001 table-data digest.
- Index/trigger/view descriptors: `row_count=NULL`; `typed_content_digest_sha256=NULL`; live-object child is the `CLEA-SQLITE-SOURCE-SCHEMA` digest of the exact SQL bytes.
- `source_schema_sql_sha256` in every descriptor is the raw SHA-256 of the exact SQL UTF-8 bytes, as distinct from the domain-separated source-schema child digest.
- Source pairs sort by object type bytes, then object-name bytes: index, table, trigger, view. Each pair is `FRAME(source_descriptor_RECORD) || raw_32_byte_live_object_digest`.

| Type/name | Raw SQL SHA-256 | Live-object digest | Pair bytes |
|---|---|---|---:|
| index / `idx_demo_rows_value` | `f816fd8e93561455bbdf7b540bc25419c36465ca4d073093fa9c81fb9c0ca3be` | `6b94da38886ca137f8d53a95e63145e4ff7afac7cbab47655c84ef45632872a3` | 524 |
| table / `demo_rows` | `f6148e0a61a6436a12cd89f6e555a8e1b7e3caf4a420483292da2698f63e5e7e` | `ddce03687918a3bd10582be59a5aed0b648b1abd9767aef3b539580be8c885d7` | 586 |
| trigger / `trg_demo_rows_insert` | `a29235a66abe5c3abbd153d7c37f265f9363127461613cd82f76bc126e5164f8` | `da0c5a2c06b8c086b1f5548ec0eee2ea2e602d99bb3e6b72e8d72960d9dec901` | 527 |
| view / `v_demo_rows` | `aa2bec2aa53765da2f1641c5dfef4a3782cb619665fafb049d40b34236d8ea15` | `fe2c888ab5b12c91ff96ba0d5d165c9d6540667136893570ce2944b7f2cc7cf0` | 515 |

Outer source COUNTED payload: 2,192 bytes. Complete `CLEA-SQLITE-SOURCE-INVENTORY` preimage: 2,232 bytes. Synthetic source-inventory digest:

`e42861a2dac0bc9cba275dba838a491efa5ddf6eab36026404a3373b152c3e12`

This is a four-object codec vector, not a claim that the C1 `NO_LEGACY_SOURCE` source inventory contains these objects. In the accepted no-legacy fixture, the source-object set must match the admitted manifest and disposition; this synthetic set must never be used as fixture evidence.

## 6. Vector INV-METADATA-001 — five-table pre-state and six-table post-state

For this synthetic pair-codec vector, each listed metadata table has one synthetic one-column row whose value is TEXT equal to its table name. The table-data digest is calculated normally: complete ROW bytes, Row-domain digest, then COUNTED raw Row digest bytes and the Table Data domain. The ledger table uses the separate ledger vectors in §7.

### Ordinal-1 pre-state — exactly five pairs

Names in UTF-8 order:
- `c1_lineage_state`
- `c1_migration_ledger`
- `c1_source_disposition`
- `c1_source_disposition_history`
- `c1_source_inventory`

Synthetic pair counts: one row for each table. The ledger row is the ordinal-1 full physical row from §7. Metadata COUNTED payload length: 392 bytes. Digest:

`79458d386b50b09b1d463b698a4c27a3e6e114dcc6c01a5a8458a613f28564de`

### Ordinal-2 post-state — exactly six pairs

The same five names plus `installation_metadata`, sorted by UTF-8 bytes. The ledger row count is two (ordinal 1 full row and ordinal 2 projected row); each other synthetic table has one row. Metadata COUNTED payload length: 469 bytes. Digest:

`ee7b1970be9f98c8aa2b3967de30a4d8b5330100c895b950b857016d8e6fee31`

These are synthetic metadata inventory digests. They are not actual C1 metadata rows, not the nine real installation/genesis metadata values, and not fixture fingerprints.

## 7. Vector INV-LEDGER-001 — full ordinal-1 row and ordinal-2 seven-field projection

The ordinal-1 synthetic ledger row uses all 11 physical columns in actual table_xinfo order:

1. `lineage_id` TEXT `synthetic-c1-lineage-0001`
2. `ordinal` INTEGER 1
3. `artifact_id` TEXT `c1_0001_lineage_bootstrap_v1`
4. `artifact_sha256` TEXT of 64 `c` characters
5. `predecessor_ordinal` NULL
6. `predecessor_artifact_id` NULL
7. `predecessor_artifact_sha256` NULL
8. `pre_fingerprint_sha256` TEXT of 64 `d` characters
9. `post_fingerprint_sha256` TEXT of 64 `e` characters
10. `applied_at_utc` TEXT `2026-12-16T00:00:00.000Z`
11. `manifest_digest_sha256` TEXT of 64 `f` characters

Its ROW has 11 columns and 540 bytes. Row SHA-256:

`e392b0d7ea08f39bfd7f3fb9cacdeea235f5ec97151effaa78e281d5db2ca460`

The ordinal-2 synthetic ledger row uses exactly the seven stable fields and local ROW ordinals 0–6 (not the original table_xinfo cids):

1. `lineage_id` TEXT `synthetic-c1-lineage-0001`
2. `ordinal` INTEGER 2
3. `artifact_id` TEXT `c1_0002_core_schema_baseline_v1`
4. `artifact_sha256` TEXT of 64 `a` characters
5. `predecessor_ordinal` INTEGER 1
6. `predecessor_artifact_id` TEXT `c1_0001_lineage_bootstrap_v1`
7. `predecessor_artifact_sha256` TEXT of 64 `c` characters

Its projected ROW has seven columns and 359 bytes. Row SHA-256:

`a09533ca43d06fc13def2a54f9ba7999ab07a54d49ad412b2442ba883a0e941d`

For ordinal-2 post-state, sorting complete ROW bytes yields the seven-column ordinal-2 projection before the 11-column ordinal-1 row. The table-data payload is COUNTED over the raw Row digests in that order:

`00000000000000020000000000000020a09533ca43d06fc13def2a54f9ba7999ab07a54d49ad412b2442ba883a0e941d0000000000000020e392b0d7ea08f39bfd7f3fb9cacdeea235f5ec97151effaa78e281d5db2ca460`

- Ordinal-1 ledger table-data digest (one full row): `a94c099ce8646dee80bc6eb19a2d1159390b83bcb2431220e69dbb10b460e79f`
- Ordinal-2 ledger table-data digest (two mixed-width rows): `bd20728cd6416573a80b677d899990d77674ab066334177c9f7b2c39411f75d1`

**Envelope binding:** `ledger_projection_sha256` is defined as this exact `CLEA-SQLITE-TABLE-DATA` digest of the ledger's canonical ROW stream. It MUST equal the `c1_migration_ledger` table-data digest used as that table's child in the metadata inventory. This reuses the existing Table Data domain; no additional ledger digest domain is introduced. The four excluded ordinal-2 fields remain independently validated as already specified.

## 8. Negative and metamorphic cases

| ID | Mutation | Expected result |
|---|---|---|
| D-023 | Supply rows in physical order A, B, A versus B, A, A | Same table-data digest after complete ROW sorting |
| D-024 | Remove one duplicate A row | Different table-data digest; multiplicity is significant |
| D-025 | Change REAL -0.0 to +0.0 | Different VALUE bytes and table-data digest |
| D-026 | Change TEXT U+00E9 to BLOB with bytes c3a9 | Different VALUE bytes and table-data digest |
| D-027 | Truncate TEXT at embedded NUL | Different VALUE bytes and table-data digest |
| D-028 | Use 20 active table pairs in ordinal-1 pre-state | Reject; pre-state active inventory must have zero pairs |
| D-029 | Omit or add any active table pair in ordinal-2 post-state | Reject; exactly 20 identities required |
| D-030 | Include installation_metadata in ordinal-1 metadata inventory | Reject; it is created only by ordinal 2 |
| D-031 | Omit installation_metadata from ordinal-2 metadata inventory | Reject; exactly six identities required |
| D-032 | Omit any one of the five ordinal-1 C1 control tables | Reject; exactly five identities required |
| D-033 | Use full 11-column ordinal-2 ledger row or project ordinal-1 row to seven fields | Reject; only ordinal-2 row uses seven-field projection |
| D-034 | Change projected ROW local ordinals 0–6 to underlying table_xinfo cids | Reject; projected row ordinals are local and contiguous |
| D-035 | Make envelope ledger_projection_sha256 differ from the c1_migration_ledger metadata child digest | Reject component-binding predicate |
| D-036 | Reorder metadata table names or source object pairs | Same digest after canonical ordering |
| D-037 | Promote a SQLite-generated autoindex to manifest source inventory | Reject; autoindexes belong to schema inventory only |
| D-038 | Use the synthetic four-object source set as a NO_LEGACY_SOURCE fixture | Reject; fixture source set must match admitted manifest/disposition |

## 9. Independent reproduction and execution boundary

The bytes and hashes above are deterministic synthetic references derived from the stated inputs and the frozen byte grammar. They are not an independent oracle report. Before implementation acceptance, an independent oracle must reproduce every printed ROW, row digest, table-data payload/digest, inventory pair, aggregate payload length/digest and negative case D-023–D-038.

No SQLite connection, SQL, migration, fixture database, runtime introspection, test execution, backup/restore or Windows acceptance was performed. The synthetic vectors do not close the real fixture's object/row inventory or establish actual ordinal-1/ordinal-2 fingerprints. `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.
