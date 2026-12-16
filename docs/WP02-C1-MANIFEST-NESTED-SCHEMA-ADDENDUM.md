# WP02 C1 Manifest Nested-Schema Addendum

- Status: NORMATIVE — NESTED MANIFEST SHAPES FROZEN
- Applies to Manifest format: clea-migration-manifest-jcs/1.
- Parent: WP02-C1-DATABASE-BASELINE-AND-ORDINAL-1-CLOSURE-DECISION.md.
- Scope: freezes sqlite_compatibility and accepted_baselines member schemas. It does not create a released Manifest or runtime evidence.

## 1. Rationale

The parent decision admits exactly one baseline: a new, fresh, empty UTF-8 SQLite database, user_version=0, application_id=0, migration-connection foreign_keys=1, no user schema objects, quick_check exactly ["ok"], and an empty foreign_key_check. The pre-bootstrap fingerprint and empty source-inventory digest are independently frozen.

The parent decision requires exact SQLite 3.37.0 acceptance and recording of sqlite_version(), sqlite_source_id(), compile options, encoding, journal mode, foreign-key state and relevant PRAGMAs. Runtime evidence records the actual linked build facts. The Manifest declares the supported version and required admission pragma; it does not guess a source ID or compile-option list before execution on the canonical runtime.

## 2. sqlite_compatibility exact schema

The object MUST contain exactly these keys:

| Key | JSON type | Exact value |
|---|---|---|
| minimum_version | string | 3.37.0 |
| maximum_version | string | 3.37.0 |
| required_pragmas | object | Exactly {"foreign_keys":1} |

The version interval is intentionally closed to one tested SQLite release. A later SQLite version is not implicitly accepted. required_pragmas.foreign_keys is the integer 1, not a Boolean. Runtime acceptance separately records the actual source ID, compile options and effective PRAGMA values.

Unknown or missing keys, alternate version strings, Boolean/integer substitutions, and additional required-pragma entries are rejected. A future runtime expansion requires a separately versioned Manifest contract or explicit normative revision before release.

## 3. accepted_baselines exact schema

The value MUST be an array containing exactly one object. That object MUST contain exactly these keys:

| Key | JSON type | Exact value |
|---|---|---|
| baseline_id | string | c1-fresh-empty-sqlite-utf8-v1 |
| database_encoding | string | UTF-8 |
| user_version | integer | 0 |
| application_id | integer | 0 |
| required_foreign_keys | integer | 1 |
| schema_object_names | array | Empty array |
| quick_check | array | Exactly ["ok"] |
| foreign_key_check | array | Empty array |
| pre_fingerprint_sha256 | string | 8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db |
| source_inventory_sha256 | string | bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce |
| source_disposition | string | NO_LEGACY_SOURCE |

All values are exact. JSON Booleans are not accepted as integers. Array order and values are exact. No additional baseline entry, schema object, fallback marker, optional field, or alternate disposition is permitted.

The empty schema inventory means no user tables, indexes, triggers or views exist before ordinal 1. SQLite internal catalog metadata is not represented as a user schema object. The empty source inventory digest binds the canonical empty source-inventory envelope; it is not a digest of the database file.

## 4. Validation and evidence rules

1. Manifest validation MUST compare each nested object against the exact key set and exact frozen values above.
2. The runtime runner MUST independently inspect the live database and compare every baseline predicate before any mutating statement begins.
3. The runner MUST verify that the observed SQLite version is exactly 3.37.0 and record actual source ID and compile options. Manifest validation does not substitute for runtime evidence.
4. The baseline fingerprint MUST be recomputed from the disposable fixture using the frozen baseline fingerprint profile and independently reproduced.
5. No baseline is accepted by fuzzy matching, partial key matching, user_version alone, or fallback logic.
6. This addendum does not authorize production database initialization, migration execution, or release. Executors and production credential issuance remain disabled.

## 5. Change control

These nested schemas are part of Manifest format clea-migration-manifest-jcs/1. Their exact member names and semantics are frozen for this C1 release. A future additional baseline or SQLite runtime must be specified and versioned before admission; do not silently broaden this contract.
