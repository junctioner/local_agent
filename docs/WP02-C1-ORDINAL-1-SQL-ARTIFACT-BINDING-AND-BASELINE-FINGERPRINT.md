# C1 Ordinal-1 SQL Artifact Binding and Fresh-Baseline Fingerprint

- Status: **FROZEN EXECUTION CONTRACT — FIXTURE/RUNTIME VERIFICATION OPEN**
- SQL artifact: `migrations/c1/0001_lineage_bootstrap_v1.sql`
- Artifact ID: `c1_0001_lineage_bootstrap_v1`
- Baseline ID: `c1-fresh-empty-sqlite-utf8-v1`

## 1. Exact SQL artifact identity

The committed SQL file is UTF-8, ASCII-only, LF line endings, no BOM, and has a final LF. Its exact byte length is 10,900 bytes.

- SHA-256: `1f63b94d5b428db4be67bb06140c5f0495f06bc72e124c05d93a96d211f43e0f`
- Git blob SHA (identity only; not the artifact checksum): `357b69a0f1be09229c4dfd19e029ff9b294c5c8f`

The SQL file contains 21 explicit statement sections, numbered consecutively:
- 1–5: five STRICT table definitions;
- 6–16: exact 11-trigger definitions;
- 17: lineage-state insert;
- 18: source-disposition insert;
- 19: initial source-disposition-history insert;
- 20: ordinal-1 ledger insert;
- 21: `PRAGMA user_version=1`.

The runner reads the marker-delimited sections and executes one complete SQLite statement per section in ascending order. It must not split on semicolons because trigger bodies contain semicolons. It must not call `executescript()`. It must reject missing, duplicate, reordered, unknown or extra sections. The SQL file's bytes are the artifact; marker comments are included in its checksum.

## 2. Exact bound parameters

The runtime supplies these named bindings. No value is interpolated into SQL.

| Parameter | Source / validation |
|---|---|
| `:lineage_id` | Exact `clea-c1-lineage-v1` |
| `:lineage_contract_version` | Exact `clea-migration-lineage/1` |
| `:manifest_format_version` | Exact `clea-migration-manifest-jcs/1` |
| `:manifest_digest_sha256` | SHA-256 of the complete canonical manifest using the frozen domain framing |
| `:bootstrap_artifact_id` | Exact `c1_0001_lineage_bootstrap_v1` |
| `:baseline_id` | Exact `c1-fresh-empty-sqlite-utf8-v1` |
| `:pre_bootstrap_fingerprint_sha256` | Exact expected fresh-empty baseline fingerprint in §3 |
| `:post_bootstrap_fingerprint_sha256` | Computed from the post-ordinal-1 database state by the ordinal-1 semantic descriptor and independently reproduced; no placeholder allowed |
| `:created_at_utc` | One canonical UTC timestamp captured for this operation |
| `:inventory_digest_sha256` | Domain-separated digest of the canonical empty source inventory |
| `:classified_at_utc` | Same operation timestamp |
| `:transition_id` | Fresh UUIDv4 generated for this bootstrap operation |
| `:operation_id` | Fresh UUIDv4 generated for this bootstrap operation |
| `:occurred_at_utc` | Same operation timestamp |
| `:artifact_id` | Exact `c1_0001_lineage_bootstrap_v1` |
| `:artifact_sha256` | Exact SQL artifact SHA-256 from §1 |
| `:pre_fingerprint_sha256` | Same exact fresh-empty fingerprint from §3 |
| `:post_fingerprint_sha256` | Same independently reproduced post-ordinal-1 fingerprint as above |
| `:applied_at_utc` | Same operation timestamp |

The manifest digest and artifact checksum are not embedded in the SQL file. This avoids a self-referential artifact checksum and permits the manifest to bind the already finalized SQL bytes.

## 3. Fresh-empty pre-bootstrap fingerprint

The ordinal-1 bootstrap pre-state is **not** the `ORDINAL_1_PRE` scope of the ordinal-2 semantic fingerprint profile. That profile describes the already bootstrapped five-table C1 state used as ordinal 2's pre-state. The fresh-empty bootstrap baseline therefore uses its own exact descriptor profile.

- Profile: `clea-c1-empty-baseline-fingerprint/1`
- Domain: ASCII `CLEA-C1-EMPTY-BASELINE`
- Canonicalization: RFC 8785 JCS, UTF-8, no BOM, no trailing newline.
- Digest input: ASCII domain, one NUL byte, ASCII `v1`, one NUL byte, U64BE canonical payload length, canonical payload.
- Exact canonical payload bytes:

```json
{"baseline_id":"c1-fresh-empty-sqlite-utf8-v1","database_encoding":"UTF-8","foreign_key_check":[],"format_version":"clea-c1-empty-baseline-fingerprint/1","pragma_application_id":0,"pragma_user_version":0,"quick_check":["ok"],"schema_objects":[]}
```

- Canonical payload length: 245 bytes.
- Expected SHA-256: `8238ae3fe9a93fdc835775a54f2a10a3246cd07848358a531eed253cbd93e2db`.

This is the expected digest of the exact declared baseline descriptor, not a claim that a real SQLite 3.37.0 fixture has already been created or inspected. The runtime must prove every descriptor predicate against a disposable fixture before accepting the baseline. Any extra schema object, non-UTF-8 encoding, nonzero application_id/user_version, non-ok quick_check or foreign-key violation rejects it.

## 4. Transaction protocol binding

Before opening the transaction:
1. Open only a newly created disposable fixture or a new production database path; never overwrite an existing path.
2. Set `PRAGMA foreign_keys=ON` on the migration connection and verify it reads back as 1.
3. Verify exact SQLite runtime/build acceptance and the §3 baseline descriptor.
4. Verify the SQL artifact byte checksum and manifest identity.

Then:
1. Execute `BEGIN IMMEDIATE`.
2. Re-read every mutable baseline predicate while holding the write reservation.
3. Execute statement sections 1 through 21 exactly once in order, binding all values.
4. Verify the exact five-table/11-trigger inventory, row counts, ledger identity, disposition, history, user_version, quick_check and foreign_key_check.
5. Compute the post-bootstrap semantic fingerprint using the frozen `ORDINAL_1_PRE` scope of the C1 semantic fingerprint v1 profile, and compare it to the independently generated expected value.
6. Commit once only after all in-transaction checks pass.
7. Close the migration connection and repeat the complete read-only postflight on a fresh connection. Any mismatch blocks admission.

The post-bootstrap fingerprint is still pending until the canonical ordinal-1 fixture and independent oracle produce the same concrete value. Control-table row projections follow §15 of the semantic fingerprint v1 byte grammar; self-referential digests, operation UUIDs and timestamps are independently validated but not included in the hashed projection. No SQL file or manifest may contain a placeholder hash.

## 5. Canonical fixture generator

The repository utility `scripts/migrations/create_c1_fresh_empty_fixture.py` creates a new fixture only when the Python SQLite binding reports exactly 3.37.0. It refuses to overwrite an existing path, verifies every fresh-empty predicate, records `sqlite_source_id()` and compile options, and emits the raw fixture SHA-256 and frozen baseline fingerprint. The script deliberately does not permit a newer SQLite runtime to produce accepted fixture evidence.

## 6. Verification status

Completed:
- Exact SQL artifact committed.
- 5 table and 11 trigger definitions extracted from the frozen decision.
- 21 ordered sections verified in the committed file.
- Artifact SHA-256 recorded above.

Not yet completed:
- Execute the SQL against a disposable SQLite fixture.
- Independently reproduce the pre/post fingerprints.
- Verify exact SQLite 3.37.0 runtime behavior.
- Generate final canonical manifest bytes and manifest digest.
- Run positive, negative, interruption and postflight acceptance tests.

No user database was opened, modified, backed up, migrated or replaced. No production executor or credential issuer was enabled.


## 7. Exact empty source-inventory envelope

For the only admitted baseline, the source inventory is the canonical empty inventory. Its exact JCS payload is:

```json
{"format_version":"clea-legacy-source-inventory-jcs/1","source_objects":[]}
```

- UTF-8 byte length: 75.
- Domain prefix: ASCII `CLEA-LEGACY-SOURCE-INVENTORY`, NUL, ASCII `v1`, NUL.
- Digest input: domain prefix concatenated directly with the 75 canonical payload bytes (this source-inventory format does not use the semantic-fingerprint U64BE payload-length frame).
- Exact SHA-256: `bb578787d292cc9e7fc6a5f0c6127273e11102997a8b0ec9edd74519bada7cce`.

The `source_objects` array is empty only after the runtime proves the exact fresh-empty baseline. Any recognized object, unknown object, SQLite internal object outside the explicitly accepted SQLite baseline, or inability to complete the inventory rejects the baseline; it must not be represented as an empty list. The database stores zero rows in `c1_source_inventory`, while `c1_source_disposition` and its initial history row bind the digest above.

This fixes the empty-inventory envelope shape and digest for C1 v1. A non-empty source inventory is outside the admitted baseline of this first release and requires a separately versioned baseline/manifest addition with its own exact object envelope and tests.
