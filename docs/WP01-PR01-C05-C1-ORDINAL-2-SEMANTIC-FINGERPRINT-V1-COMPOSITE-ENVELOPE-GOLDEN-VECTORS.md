# C1 Semantic Fingerprint v1 — Composite Envelope Golden Vectors

Status: SYNTHETIC COMPONENT-COMPOSITION VECTORS — NOT FIXTURE ACCEPTANCE  
Date: 2026-12-16  
Normative source: `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`  
Inputs: Primitive, Schema Inventory, Data & Inventory, and Canonical Envelope Golden Vectors.

This catalogue connects the already-defined component digests to the exact 15-key canonical envelope and computes the final semantic-fingerprint digest. The two vectors prove deterministic composition and the ledger-child equality rule. They do **not** represent a real accepted C1 database: the schema-inventory child is the small `main.demo` codec vector, and the source-inventory child is the four-object synthetic codec vector. Those two component fixtures are not the actual pre/post C1 schema and admitted `NO_LEGACY_SOURCE` inventory. Accordingly, these envelopes are component-composition test vectors only; their admission predicates MUST reject them as canonical C1 fixture evidence.

## 1. Composition rules

The envelope contains exactly 15 keys and the nested `integrity_results` object contains exactly two keys, as specified by the Canonical Envelope Golden Vectors document. Every digest field is 64 lowercase hexadecimal characters. JCS serialization is one-line UTF-8, no BOM, no trailing newline. The final digest preimage is:

```text
ASCII(CLEA-SQLITE-SEMANTIC-FINGERPRINT)
|| 00
|| ASCII(v1)
|| 00
|| U64BE(canonical_utf8_byte_length)
|| canonical_utf8
```

The component binding rules for these vectors are:

| Envelope key | Pre-state input | Post-state input | Provenance / limitation |
|---|---|---|---|
| `active_inventory_sha256` | `953f9fdc92d73ffabb4485bd9b7f543b3b5faebb02958aebc135be02823ad0a9` | `33fbd95873f9f5be24c265a3cebd0c6decea6f69139a438cc712664665497447` | Exact zero-pair pre-state / synthetic 20-pair post-state from Data & Inventory vectors |
| `ledger_projection_sha256` | `a94c099ce8646dee80bc6eb19a2d1159390b83bcb2431220e69dbb10b460e79f` | `bd20728cd6416573a80b677d899990d77674ab066334177c9f7b2c39411f75d1` | Exact scoped ledger Table Data digests; each MUST equal the ledger child digest in metadata inventory |
| `metadata_inventory_sha256` | `79458d386b50b09b1d463b698a4c27a3e6e114dcc6c01a5a8458a613f28564de` | `ee7b1970be9f98c8aa2b3967de30a4d8b5330100c895b950b857016d8e6fee31` | Synthetic five-pair / six-pair metadata inventory vectors |
| `schema_inventory_sha256` | `970158c094331dad8565e37aed2bf3733b721c08242bb80b820288de658e5ba7` | Same | Small `main.demo` schema-introspection codec vector only; not either C1 schema state |
| `source_inventory_sha256` | `e42861a2dac0bc9cba275dba838a491efa5ddf6eab36026404a3373b152c3e12` | Same | Four-object synthetic source codec vector only; not an admitted `NO_LEGACY_SOURCE` fixture inventory |

The schema and source entries are deliberately unadmitted component inputs. Their use makes the final canonical bytes and digest reproducible while demonstrating that correct syntax and digest composition do not bypass source-disposition, manifest, schema-scope or fixture-admission predicates.

## 2. Vector CENV-001 — ordinal-1 pre-state composition

Envelope identity fields: synthetic lineage `synthetic-c1-lineage-0001`; disposition `NO_LEGACY_SOURCE`; scope `ORDINAL_1_PRE`; ordinal and user_version `1`; active business table count `0`; database encoding `UTF-8`; exact profile and envelope identifiers; integrity values `foreign_key_check=PASS` and `quick_check=ok`.

Canonical JCS JSON (876 UTF-8 bytes, no BOM/newline):

```json
{"active_business_table_count_decimal":"0","active_inventory_sha256":"953f9fdc92d73ffabb4485bd9b7f543b3b5faebb02958aebc135be02823ad0a9","database_encoding":"UTF-8","envelope_version":"clea-sqlite-semantic-fingerprint-envelope/1","integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"},"ledger_projection_sha256":"a94c099ce8646dee80bc6eb19a2d1159390b83bcb2431220e69dbb10b460e79f","lineage_id":"synthetic-c1-lineage-0001","metadata_inventory_sha256":"79458d386b50b09b1d463b698a4c27a3e6e114dcc6c01a5a8458a613f28564de","ordinal_decimal":"1","profile_id":"clea-sqlite-semantic-fingerprint/1","schema_inventory_sha256":"970158c094331dad8565e37aed2bf3733b721c08242bb80b820288de658e5ba7","scope":"ORDINAL_1_PRE","source_disposition":"NO_LEGACY_SOURCE","source_inventory_sha256":"e42861a2dac0bc9cba275dba838a491efa5ddf6eab36026404a3373b152c3e12","user_version_decimal":"1"}
```

- Canonical UTF-8 length: 876 bytes.
- Domain prefix plus U64BE length: `434c45412d53514c4954452d53454d414e5449432d46494e4745525052494e5400763100000000000000036c`.
- Complete preimage length: 920 bytes.
- Final SHA-256: `57f5f43737eb0975c71490012d3f9b9cf0fcf4213c76c2cd080ce125ab399f62`.

## 3. Vector CENV-002 — ordinal-2 post-state composition

Envelope identity fields: same synthetic lineage and disposition; scope `ORDINAL_2_POST`; ordinal and user_version `2`; active business table count `20`; database encoding `UTF-8`; exact profile and envelope identifiers; integrity values `foreign_key_check=PASS` and `quick_check=ok`.

Canonical JCS JSON (878 UTF-8 bytes, no BOM/newline):

```json
{"active_business_table_count_decimal":"20","active_inventory_sha256":"33fbd95873f9f5be24c265a3cebd0c6decea6f69139a438cc712664665497447","database_encoding":"UTF-8","envelope_version":"clea-sqlite-semantic-fingerprint-envelope/1","integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"},"ledger_projection_sha256":"bd20728cd6416573a80b677d899990d77674ab066334177c9f7b2c39411f75d1","lineage_id":"synthetic-c1-lineage-0001","metadata_inventory_sha256":"ee7b1970be9f98c8aa2b3967de30a4d8b5330100c895b950b857016d8e6fee31","ordinal_decimal":"2","profile_id":"clea-sqlite-semantic-fingerprint/1","schema_inventory_sha256":"970158c094331dad8565e37aed2bf3733b721c08242bb80b820288de658e5ba7","scope":"ORDINAL_2_POST","source_disposition":"NO_LEGACY_SOURCE","source_inventory_sha256":"e42861a2dac0bc9cba275dba838a491efa5ddf6eab36026404a3373b152c3e12","user_version_decimal":"2"}
```

- Canonical UTF-8 length: 878 bytes.
- Domain prefix plus U64BE length: `434c45412d53514c4954452d53454d414e5449432d46494e4745525052494e5400763100000000000000036e`.
- Complete preimage length: 922 bytes.
- Final SHA-256: `a72ddd83473109270f29d50a4ca84fb8d0c1377c6c0926c661b69e64d4a4945d`.

## 4. Ledger-to-metadata child equality proof

The metadata inventory construction is `COUNTED` over ordered pairs of `FRAME(UTF8(table_name)) || U64BE(row_count) || raw_32_byte_table_data_digest`. The synthetic metadata pair streams were independently reconstructed from the five/six table names, the one-row TEXT-name inputs, and the two ledger Table Data digests. The reconstructed payload lengths and aggregate digests reproduce the Data & Inventory vectors exactly:

| Scope | Pair count | Metadata payload bytes | Metadata digest | Ledger child digest |
|---|---:|---:|---|---|
| `ORDINAL_1_PRE` | 5 | 392 | `79458d386b50b09b1d463b698a4c27a3e6e114dcc6c01a5a8458a613f28564de` | `a94c099ce8646dee80bc6eb19a2d1159390b83bcb2431220e69dbb10b460e79f` |
| `ORDINAL_2_POST` | 6 | 469 | `ee7b1970be9f98c8aa2b3967de30a4d8b5330100c895b950b857016d8e6fee31` | `bd20728cd6416573a80b677d899990d77674ab066334177c9f7b2c39411f75d1` |

For both scopes, the exact ledger table-data digest used as the `c1_migration_ledger` metadata pair child is byte-for-byte the value placed in `ledger_projection_sha256`. The ordinal-1 ledger row uses all 11 physical columns. The ordinal-2 table stream contains that full row and the seven-field projected ordinal-2 row; only the latter uses local ROW ordinals 0–6. No separate ledger digest domain exists.

## 5. Composite acceptance and negative cases

| ID | Mutation / condition | Expected result |
|---|---|---|
| CENV-001 | Reproduce exact pre-state canonical JSON, length, preimage and digest | Exact CENV-001 bytes and SHA-256 |
| CENV-002 | Reproduce exact post-state canonical JSON, length, preimage and digest | Exact CENV-002 bytes and SHA-256 |
| CENV-003 | Envelope ledger digest differs from ledger metadata pair child | Reject component binding |
| CENV-004 | Pre-state active count is not 0 or active inventory is not the zero-pair digest | Reject scope predicate |
| CENV-005 | Post-state active count is not 20 or active inventory omits/adds a table | Reject scope predicate |
| CENV-006 | Metadata inventory has wrong scope cardinality or names | Reject metadata inventory |
| CENV-007 | Schema inventory digest is not derived from the exact admitted scope schema/introspection groups | Reject fixture/schema admission |
| CENV-008 | Source inventory is not exactly the manifest-recognized source set for the admitted disposition | Reject source admission; synthetic four-object vector is not positive fixture evidence |
| CENV-009 | Any digest field is syntactically valid but differs from its independently computed component | Reject component binding |
| CENV-010 | Reorder source JSON properties before JCS | Same canonical bytes and final digest |
| CENV-011 | Add, omit or duplicate any envelope key, including nested integrity keys | Reject envelope schema |
| CENV-012 | Change scope, ordinal, user_version, active count, or one included component digest | Reject scope predicate or produce a different final digest |
| CENV-013 | Change digest domain, separator, U64BE byte length, or use hexadecimal child text in a binary component payload | Reject byte-vector reproduction |
| CENV-014 | Claim CENV-001/002 as accepted C1 pre/post fingerprints | Reject; schema/source components are synthetic and fixture-unbound |

## 6. Independent oracle and execution boundary

The final envelope hashes above are deterministic SHA-256 results for the exact canonical strings and framing stated here. The metadata aggregate digests were also reconstructed from their complete synthetic pair streams and match the Data & Inventory catalogue. This is still not an independent implementation/oracle acceptance report.

Before implementation acceptance, an independent oracle must reproduce both canonical byte strings, lengths, final hashes, metadata pair streams, ledger-child equality, and CENV-003–CENV-014. A canonical C1 fixture must separately provide the exact ordinal-1 and ordinal-2 schema inventories, admitted source inventory, all real metadata rows, active table descriptors, and runtime integrity evidence.

No SQLite connection, SQL, migration, fixture database, production code, unit test, backup/restore, or Windows acceptance was executed. `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.
