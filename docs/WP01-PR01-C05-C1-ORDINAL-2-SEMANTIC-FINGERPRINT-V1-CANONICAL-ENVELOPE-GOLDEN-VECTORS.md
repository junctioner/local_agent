# C1 Ordinal-2 Semantic Fingerprint v1 — Canonical Envelope Golden Vectors

Status: SYNTHETIC CANONICALIZATION / FINAL-DIGEST VECTORS — DESIGN REFERENCE ONLY
Date: 2026-12-16
Normative source: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md §§1, 2, 7, 8
Acceptance source: docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CONFORMANCE-ACCEPTANCE-CONTRACT.md §7

This catalogue fixes two deterministic synthetic 15-key envelope examples, one for each scope. It is not a canonical C1 fixture, does not assert real component digests or a deployed lineage ID, and does not prove SQLite 3.37.0 runtime behavior. Repeated hexadecimal digest values are recognizable syntactic sentinels; they are not derived inventory digests.

## 1. Exact envelope contract

The object contains exactly these 15 keys: active_business_table_count_decimal, active_inventory_sha256, database_encoding, envelope_version, integrity_results, ledger_projection_sha256, lineage_id, metadata_inventory_sha256, ordinal_decimal, profile_id, schema_inventory_sha256, scope, source_disposition, source_inventory_sha256, user_version_decimal. JCS determines serialized property order.

The nested integrity_results object contains exactly foreign_key_check = PASS and quick_check = ok. The envelope has no JSON numbers, arrays, timestamps, paths, runtime strings, Manifest digest or raw file checksum. All digest strings are exactly 64 lowercase hexadecimal characters. Decimal counters are canonical nonnegative decimal strings.

## 2. Vector ENV-001 — ordinal-1 pre-state

Synthetic values: lineage_id = synthetic-c1-lineage-0001; source_disposition = NO_LEGACY_SOURCE; scope = ORDINAL_1_PRE; ordinal_decimal = 1; user_version_decimal = 1; active_business_table_count_decimal = 0.

Canonical JCS JSON text (one line; no BOM and no trailing newline):
~~~json
{"active_business_table_count_decimal":"0","active_inventory_sha256":"0000000000000000000000000000000000000000000000000000000000000000","database_encoding":"UTF-8","envelope_version":"clea-sqlite-semantic-fingerprint-envelope/1","integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"},"ledger_projection_sha256":"1111111111111111111111111111111111111111111111111111111111111111","lineage_id":"synthetic-c1-lineage-0001","metadata_inventory_sha256":"2222222222222222222222222222222222222222222222222222222222222222","ordinal_decimal":"1","profile_id":"clea-sqlite-semantic-fingerprint/1","schema_inventory_sha256":"3333333333333333333333333333333333333333333333333333333333333333","scope":"ORDINAL_1_PRE","source_disposition":"NO_LEGACY_SOURCE","source_inventory_sha256":"4444444444444444444444444444444444444444444444444444444444444444","user_version_decimal":"1"}
~~~

- Top-level key count: 15; nested integrity key count: 2.
- Canonical UTF-8 byte length: 876.
- Digest preimage: ASCII(CLEA-SQLITE-SEMANTIC-FINGERPRINT) || 00 || ASCII(v1) || 00 || U64BE(876) || canonical_utf8.
- Prefix bytes before canonical JSON: 434c45412d53514c4954452d53454d414e5449432d46494e4745525052494e5400763100000000000000036c.
- Complete preimage byte length: 920.
- SHA-256: 6f38dc06847f79159bd163d3346f2a299ce9abf843d93c34b3f598aed9170b64.

## 3. Vector ENV-002 — ordinal-2 post-state

Synthetic values: same synthetic lineage ID and source disposition; scope = ORDINAL_2_POST; ordinal_decimal = 2; user_version_decimal = 2; active_business_table_count_decimal = 20.

Canonical JCS JSON text (one line; no BOM and no trailing newline):
~~~json
{"active_business_table_count_decimal":"20","active_inventory_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","database_encoding":"UTF-8","envelope_version":"clea-sqlite-semantic-fingerprint-envelope/1","integrity_results":{"foreign_key_check":"PASS","quick_check":"ok"},"ledger_projection_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","lineage_id":"synthetic-c1-lineage-0001","metadata_inventory_sha256":"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc","ordinal_decimal":"2","profile_id":"clea-sqlite-semantic-fingerprint/1","schema_inventory_sha256":"dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd","scope":"ORDINAL_2_POST","source_disposition":"NO_LEGACY_SOURCE","source_inventory_sha256":"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee","user_version_decimal":"2"}
~~~

- Top-level key count: 15; nested integrity key count: 2.
- Canonical UTF-8 byte length: 878.
- Digest preimage: ASCII(CLEA-SQLITE-SEMANTIC-FINGERPRINT) || 00 || ASCII(v1) || 00 || U64BE(878) || canonical_utf8.
- Prefix bytes before canonical JSON: 434c45412d53514c4954452d53454d414e5449432d46494e4745525052494e5400763100000000000000036e.
- Complete preimage byte length: 922.
- SHA-256: cbe4ed2b7a2dabf5fa462417184f49e8159d93477f51bc948767afdf21883717.

The two vectors demonstrate that changing scope, ordinal, user_version, active-table count and digest fields changes canonical bytes and final digest. They do not establish that any component digest is semantically correct for a real database.

## 4. Negative and metamorphic cases

| ID | Mutation | Expected result |
|---|---|---|
| ENV-001 | Exact 15-key valid synthetic pre-state envelope | Reproduce ENV-001 JCS bytes and digest |
| ENV-002 | Exact 15-key valid synthetic post-state envelope | Reproduce ENV-002 JCS bytes and digest |
| ENV-003 | Remove any required top-level key | Reject |
| ENV-004 | Add any extra top-level key | Reject |
| ENV-005 | Duplicate any JSON object key in source text | Reject before lossy map conversion |
| ENV-006 | Wrong JSON type for any field | Reject |
| ENV-007 | Uppercase, short, long or non-hex digest | Reject |
| ENV-008 | Decimal string with leading zero, sign, whitespace, decimal point, exponent or empty value | Reject |
| ENV-009 | Encode ordinal/count as JSON number | Reject |
| ENV-010 | Float, NaN, Infinity or negative-zero JSON number | Reject |
| ENV-011 | BOM or trailing newline in canonical byte output | Reject |
| ENV-012 | Unknown profile/envelope version, alias or case variant | Reject |
| ENV-013 | Inconsistent scope, ordinal, user_version or active-table count | Reject scope predicates |
| ENV-014 | Missing/extra integrity_results key or wrong exact value | Reject |
| ENV-015 | database_encoding other than exact UTF-8 | Reject |
| ENV-016 | Change any validly formatted inventory digest | Canonical bytes and final digest change |
| ENV-017 | Reorder source JSON properties before JCS | Same canonical bytes and final digest |
| ENV-018 | Add Manifest digest, raw checksum, timestamp, runtime string or path | Reject envelope schema |
| ENV-019 | Wrong digest domain, missing NUL, wrong version framing, hex-text child or missing U64BE length | Reject digest vector |
| ENV-020 | Unadmitted lineage ID or source disposition | Reject admission/scope predicate |
| ENV-021 | LEGACY_IMPORT_DEFERRED used as a positive migration fixture | Envelope syntax may encode a registered disposition, but positive ordinal-2 admission remains blocked by separate predicates |
| ENV-022 | Third key inside integrity_results or missing required key | Reject |
| ENV-023 | Duplicate nested integrity_results key | Reject |
| ENV-024 | Reorder nested integrity source properties before JCS | Same canonical bytes and digest |
| ENV-025 | Syntactically valid digest not equal to independently accepted component digest | Reject at component-binding verification |

## 5. Canonicalization and digest oracle obligations

The canonical strings above are ASCII-only JCS vectors. Their final SHA-256 values are deterministic reference values for the stated preimages, not independent implementation acceptance. Before implementation acceptance, an independent oracle must reproduce the exact key allowlists, canonical bytes and lengths, domain prefix/separators/U64BE framing, both final hashes and all negative cases ENV-003–ENV-025.

A production envelope must bind values to the admitted lineage manifest, exact source-disposition state, user_version, ledger projection and independently computed schema/source/active/metadata digests. Syntactically valid sentinel hashes do not satisfy those predicates.

## 6. Execution boundary

No implementation, canonical fixture, SQLite connection, SQL, migration, test run, independent oracle execution, backup/restore or Windows acceptance is produced by this document. These are synthetic byte-level references only. execution_enabled=false; all Executors and Production Credential Issuer remain disabled.

## 7. Composite component-binding vectors — 2026-12-16

The next-stage composition catalogue is `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-COMPOSITE-ENVELOPE-GOLDEN-VECTORS.md`. It provides CENV-001 / CENV-002 with the exact data/inventory active digests, five/six-table metadata digests, ledger Table Data digests, canonical 15-key JCS strings, byte lengths, final semantic-fingerprint SHA-256 values and CENV-003–CENV-014 rejection cases.

The composite vectors prove deterministic composition and ledger-to-metadata-child equality. They deliberately reuse a small `main.demo` schema-introspection vector and a four-object synthetic source inventory vector, neither of which is an admitted C1 pre/post fixture. Therefore the vectors are **not** accepted C1 fingerprints. Schema/source admission must independently reject these fixture-unbound child values even though the envelope strings and final SHA-256 values are syntactically reproducible.
