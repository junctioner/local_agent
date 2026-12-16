# C1 Ordinal-2 Semantic Fingerprint v1 — Implementation Conformance and Acceptance Contract

Status: DESIGN CLOSED — IMPLEMENTATION AND EVIDENCE OPEN  
Date: 2026-12-16  
Normative profile: `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`  
Normative fixture contract: `docs/WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md`

This contract defines the executable conformance suite, acceptance predicates, evidence package, and rejection behavior for Semantic Fingerprint v1. It does not implement the fingerprint, create fixtures, generate SQL, run a migration, or claim test results. All work remains design-only; `execution_enabled=false`, all Executors and Production Credential Issuer remain disabled.

## 1. Acceptance principles

1. The byte-grammar profile is normative. The implementation MUST match it byte-for-byte; it MUST NOT redefine the profile to fit an implementation.
2. A test passes only when the expected output is independently specified or independently derived from a separately implemented reference path. Reusing the production encoder to generate its own expected value is not an independent oracle.
3. Every negative test MUST assert both rejection and the stable failure classification. A crash, timeout, silent omission, partial output, or generic success-shaped fallback is not a pass.
4. Fingerprinting is read-only. The implementation MUST NOT write to the database, change `user_version`, alter pragmas persistently, create temporary application schema objects, repair rows, or normalize source data.
5. The target runtime is exactly SQLite 3.37.0. A different version, compile option set, database encoding, or unsupported storage-class representation blocks acceptance.
6. Raw database-file SHA-256 and semantic fingerprint SHA-256 are separate evidence values. Neither substitutes for the other.
7. All acceptance runs use immutable fixture copies. Tests MUST NOT mutate the canonical fixture.
8. A failure at any prerequisite blocks final fingerprint acceptance. No partial fingerprint may be published as accepted.

## 2. Runtime and input admission gates

| ID | Input / condition | Expected result | Required evidence |
|---|---|---|---|
| G-001 | SQLite runtime reports exact version 3.37.0 | Admit runtime | Runtime version string and library identity |
| G-002 | Runtime version differs, including patch/build variation not matching the approved identity | Reject | Exact observed runtime identity and rejection |
| G-003 | Database encoding is UTF-8 | Admit encoding | `PRAGMA encoding` result |
| G-004 | Database encoding is UTF-16LE or UTF-16BE | Reject; no transcoding | Exact encoding result |
| G-005 | Database opens read-only and immutable fixture identity is verified | Admit fixture | Open flags, fixture raw SHA-256, fixture provenance |
| G-006 | Fixture is writable, mutable, or provenance is unverified | Reject | Admission failure record |
| G-007 | Database has unexpected attached databases or non-main application schema | Reject | Schema/attachment inventory |
| G-008 | Fingerprint operation attempts any persistent write or changes database bytes | Fail conformance | Before/after raw hash and write-attempt trace |
| G-009 | Required introspection API/result columns cannot be obtained exactly | Reject | Exact API error and missing capability |
| G-010 | Database is corrupt, locked beyond the bounded read policy, or cannot provide a consistent read snapshot | Reject | Stable failure class; no partial digest |

The implementation MUST establish one consistent read snapshot before collecting any schema, metadata, or row data. Every inventory component MUST derive from that same snapshot. Opening a second independent snapshot for one component is nonconforming.

## 3. Primitive byte-grammar tests

Each test below MUST have an expected hexadecimal byte string and encoded length in the golden-vector corpus.

| ID | Input | Required assertion |
|---|---|---|
| P-001 | U64BE values 0, 1, 255, 256, 2^32, 2^64-1 | Exact 8-byte big-endian encoding |
| P-002 | Negative value or value greater than 2^64-1 passed to U64BE | Reject |
| P-003 | FRAME of empty byte string | Eight zero bytes only |
| P-004 | FRAME of one byte and multi-byte payload | Length prefix equals byte count, not character count |
| P-005 | COUNTED with zero children | Exact U64BE zero |
| P-006 | COUNTED with duplicate children | Count and both framed children retained |
| P-007 | NULL | Tag 00, zero length, no payload |
| P-008 | INTEGER 0, -1, signed 64-bit min/max | Exact signed two's-complement big-endian payload |
| P-009 | INTEGER outside signed 64-bit range | Reject |
| P-010 | REAL +0.0 and -0.0 | Distinct exact IEEE-754 bit patterns preserved |
| P-011 | REAL finite normal/subnormal values | Exact binary64 bits preserved |
| P-012 | REAL NaN or positive/negative infinity | Reject |
| P-013 | TEXT ASCII, multi-byte Unicode, empty TEXT | Exact UTF-8 payload and byte length |
| P-014 | TEXT with embedded NUL | NUL byte preserved; no truncation |
| P-015 | TEXT containing invalid scalar sequence or decoder replacement | Reject; never insert U+FFFD |
| P-016 | BLOB empty, zero byte, arbitrary binary | Exact bytes and length preserved |
| P-017 | Same visible text stored as TEXT and BLOB | Different encoded values |
| P-018 | RECORD field ordering, empty field payload, multiple fields | Exact names, order, framing and values |
| P-019 | RECORD with duplicate/unknown/missing field | Reject |
| P-020 | ROW with zero columns and representative multiple columns | Exact `ROW1`, count, ordinals and values |
| P-021 | ROW with duplicate, missing, noncontiguous, or out-of-order column ordinal | Reject |
| P-022 | Every length/count boundary | No overflow, truncation, native-endian dependence or varint substitution |

## 4. SQLite schema inventory tests

| ID | Input / mutation | Expected result |
|---|---|---|
| S-001 | Exact admitted ordinal-1 schema | Exact schema inventory digest |
| S-002 | Exact admitted ordinal-2 schema | Exact schema inventory digest |
| S-003 | Add/remove/rename application table | Reject scope predicate and change schema digest |
| S-004 | Add/remove/rename explicit index | Reject scope predicate and change schema digest |
| S-005 | Add/remove/alter trigger | Reject scope predicate and change schema digest |
| S-006 | Change view definition or add unexpected view | Reject/change digest |
| S-007 | Change column name, order, declared type, NOT NULL, default, PK ordinal or hidden code | Reject/change digest |
| S-008 | Change STRICT property | Reject/change table descriptor and schema digest |
| S-009 | Change WITHOUT ROWID property | Reject/change table-list record/digest |
| S-010 | Add/remove/change FK target, source/target column, update/delete action or match mode | Reject/change digest |
| S-011 | Change CHECK expression or other schema SQL text | Change exact `sqlite_schema.sql` bytes and digest |
| S-012 | Rebuild object with semantically similar but textually different SQL | Digest changes; no SQL normalization |
| S-013 | Change only `sqlite_schema.rootpage` | Fingerprint unchanged; rootpage is the sole excluded sqlite_schema field |
| S-014 | Application autoindex appears/disappears/changes | Change schema inventory; autoindex included |
| S-015 | Unexpected `sqlite_sequence`, `sqlite_stat*`, temp object, virtual/shadow object, or unpaired `table_list` row | Reject |
| S-016 | SQLite pseudo-schema rows in `table_list` | Omit only the exact pseudo-schema rows specified by profile |
| S-017 | PRAGMA result column missing, added, renamed, or reordered from frozen SQLite 3.37.0 mapping | Reject |
| S-018 | PRAGMA rows returned in different unspecified order | Canonical sort produces same digest |
| S-019 | PRAGMA rows differ in a semantically meaningful value | Digest changes or scope rejects |
| S-020 | Duplicate introspection rows | Multiplicity retained; digest changes if count changes |
| S-021 | Same PRAGMA result rows associated with different parent table/index | Group identity changes the schema digest; groups cannot be swapped |
| S-022 | Omit or duplicate a PRAGMA result-set group | Reject exact group inventory/cardinality |
| S-023 | `index_xinfo` groups for two indexes have identical row payloads | Distinct index-name group framing preserves parent identity |
| S-024 | Change only `sqlite_schema.rootpage` | Fingerprint unchanged; all other schema fields remain covered |
| S-025 | Recognized source index/trigger/view has NULL `sqlite_schema.sql` | Reject source-object digest construction |

The expected schema inventory includes all admitted application objects and every required introspection record. For C1 ordinal 2, the combined C1-owned table set is five STRICT tables established by ordinal 1 plus 21 STRICT active tables created by ordinal 2 (26 C1 application tables total). The 13 explicit indexes and 34 triggers are ordinal-2 additions, not totals for the combined schema; the ordinal-1 trigger inventory also remains present. The full inventory MUST equal the exact union of both immutable ordinal contracts, including all constraint-backed autoindexes. It is not acceptable to compare only a hand-maintained object count.

## 5. Row, table and inventory tests

| ID | Input / mutation | Expected result |
|---|---|---|
| D-001 | Rows supplied in a different physical/query order | Same table-data digest after canonical sorting |
| D-002 | Duplicate row added or removed | Digest changes; multiplicity retained |
| D-003 | One cell changed within same storage class | Digest changes |
| D-004 | One cell changes storage class while visible value appears equivalent | Digest changes |
| D-005 | Empty table | Explicit zero-row table descriptor and deterministic empty table-data digest |
| D-006 | Source object empty but recognized | Object remains in source inventory |
| D-007 | Source object missing or unexpected source object added | Reject source inventory/disposition predicate |
| D-008 | Source object row count changes | Digest and count change; reject unchanged-source predicate |
| D-009 | One of 20 active tables missing from ordinal-2 post-state inventory | Reject |
| D-010 | Any active business table contains a row in ordinal-2 post-state | Reject post-state predicate |
| D-011 | Reorder source-object enumeration | Same digest after canonical name sort |
| D-012 | Reorder active table enumeration | Same digest after canonical name sort |
| D-013 | Reorder metadata table enumeration | Same digest after canonical name sort |
| D-014 | Alter table descriptor field or column inventory | Digest changes |
| D-015 | Change one raw child digest while descriptor unchanged | Parent inventory digest changes |
| D-016 | Omit descriptor/data digest pair or swap pair members | Reject or digest mismatch |
| D-017 | Duplicate inventory pair | Reject exact inventory cardinality |
| D-018 | Row digest computed using production code as its own expected value | Test invalid; independent oracle required |
| D-019 | Recognized source object of type table/index/trigger/view | Exact source descriptor type/name/schema digest and nullable row fields match the C1 source inventory contract |
| D-020 | Recognized source index/trigger/view SQL bytes change | Source-schema digest and source inventory digest change |
| D-021 | SQLite-generated autoindex appears in schema inventory | Included in schema inventory, but not misclassified as a manifest-recognized source object |
| D-022 | Source object type/name pair order changes | Canonical type/name byte ordering yields the same digest |
| D-023 | Reorder the same row multiset, including one duplicate | Same table-data digest after ROW-byte sorting |
| D-024 | Remove one duplicate row | Digest changes; multiplicity is significant |
| D-025 | Change REAL -0.0 to +0.0 | Different VALUE bytes and table-data digest |
| D-026 | Change TEXT U+00E9 to BLOB with identical UTF-8 bytes | Different VALUE bytes and table-data digest |
| D-027 | Truncate TEXT at an embedded NUL | Different VALUE bytes and table-data digest |
| D-028 | Supply 20 active table pairs in ordinal-1 pre-state | Reject; pre-state active inventory has zero pairs |
| D-029 | Omit or add an active table pair in ordinal-2 post-state | Reject; exactly 20 identities required |
| D-030 | Include installation_metadata in ordinal-1 metadata inventory | Reject; table is created by ordinal 2 |
| D-031 | Omit installation_metadata from ordinal-2 metadata inventory | Reject; exactly six identities required |
| D-032 | Omit one of the five ordinal-1 C1 control tables | Reject; exactly five identities required |
| D-033 | Use full 11-column ordinal-2 ledger row or project ordinal-1 row to seven fields | Reject; projection applies only to ordinal-2 row |
| D-034 | Use underlying table_xinfo cids instead of local projection ordinals 0–6 | Reject |
| D-035 | Envelope ledger_projection_sha256 differs from the c1_migration_ledger metadata child digest | Reject component-binding predicate |
| D-036 | Reorder metadata table names or source object pairs | Same digest after canonical ordering |
| D-037 | Promote a SQLite-generated autoindex to manifest source inventory | Reject; autoindexes belong to schema inventory only |
| D-038 | Use synthetic source-object examples as a NO_LEGACY_SOURCE fixture | Reject; source set must match admitted manifest/disposition |

The active inventory MUST contain zero pairs in ordinal-1 pre-state because ordinal 2 has not created the 20 active business tables; it MUST contain exactly 20 pairs in ordinal-2 post-state, including zero-row tables. The metadata inventory MUST contain exactly five C1 control-table pairs in pre-state and six pairs in post-state after `installation_metadata` is created. The source inventory MUST include every manifest-recognized source object, including empty tables and recognized non-table objects. Autoindexes are derived SQLite schema objects: they are included in the schema inventory but are not reclassified as manifest-recognized source objects.

## 6. C1 metadata and ledger tests

| ID | Input / mutation | Expected result |
|---|---|---|
| M-001 | Exact scope-specific C1 metadata tables | Five control tables pre-state; six tables post-state including installation_metadata |
| M-002 | Missing or extra C1 control/metadata table | Reject |
| M-003 | Change any row in lineage state | Metadata digest changes |
| M-004 | Change any source inventory row | Metadata digest changes |
| M-005 | Change source disposition or disposition history | Metadata digest changes |
| M-006 | Change installation metadata key/value/timestamp | Metadata digest changes |
| M-007 | Change any ordinal-1 ledger field | Metadata digest changes |
| M-008 | Change one of seven stable ordinal-2 ledger projection fields | Metadata digest changes |
| M-009 | Change ordinal-2 `pre_fingerprint_sha256` | Semantic fingerprint projection unchanged; independent predicate MUST fail unless exact admitted pre-fingerprint |
| M-010 | Change ordinal-2 `post_fingerprint_sha256` | Semantic fingerprint projection unchanged; independent predicate MUST fail unless equal to computed post-fingerprint |
| M-011 | Change ordinal-2 `manifest_digest_sha256` | Semantic fingerprint projection unchanged; independent predicate MUST fail unless exact source-controlled Manifest digest |
| M-012 | Change ordinal-2 `applied_at_utc` | Semantic fingerprint projection unchanged; independent predicate MUST fail unless exact run timestamp |
| M-013 | Exclude any additional ledger field | Reject implementation |
| M-014 | Exclude one of the four specifically permitted fields from independent validation | Reject implementation |
| M-015 | Insert duplicate or extra ledger row / break ordinal chain | Reject lineage predicate |
| M-016 | Change ledger row multiplicity | Reject or digest change; no deduplication |

Tests M-009 through M-012 MUST prove both halves: excluded fields do not feed back into the post-fingerprint hash, and their independent predicates remain mandatory. A test that asserts only digest invariance is incomplete and fails acceptance.

## 7. Canonical envelope and final digest tests

| ID | Input / mutation | Expected result |
|---|---|---|
| E-001 | Exact 15-key envelope with valid field values | Exact RFC 8785 UTF-8 bytes and digest |
| E-002 | Missing key or extra key | Reject |
| E-003 | Duplicate JSON key | Reject before/while canonicalization |
| E-004 | Wrong JSON type for any field | Reject |
| E-005 | Uppercase, short, long or non-hex digest string | Reject |
| E-006 | Noncanonical decimal string (leading zero, sign, whitespace) | Reject |
| E-007 | JSON number used for ordinal/count | Reject |
| E-008 | Float, NaN, Infinity, negative zero JSON number | Reject |
| E-009 | BOM or trailing newline | Reject canonical byte output |
| E-010 | Unknown profile/envelope version | Reject |
| E-011 | Wrong scope or lineage identifier | Reject |
| E-012 | `integrity_results` missing/extra key or wrong value | Reject |
| E-013 | Wrong database encoding value | Reject |
| E-014 | Change any included inventory digest | Final digest changes |
| E-015 | Reorder JSON source properties before JCS | Same canonical bytes/digest |
| E-016 | Change scope from pre to post | Digest changes |
| E-017 | Feed Manifest digest, raw file checksum, timestamps or runtime strings into envelope | Reject implementation; these are separate evidence |
| E-018 | Recompute final digest with altered domain string, missing NUL, wrong version framing or text-hex child digests | Reject; byte vector mismatch |

Composite end-to-end vectors CENV-001 through CENV-014 are normative acceptance-vector obligations:

| CENV-001 | Exact ordinal-1 composite JCS envelope, canonical length and final digest | Reproduce exact pre-state bytes and SHA-256 |
| CENV-002 | Exact ordinal-2 composite JCS envelope, canonical length and final digest | Reproduce exact post-state bytes and SHA-256 |
| CENV-003 | Envelope ledger digest differs from the ledger metadata pair child | Reject component binding |
| CENV-004 | Pre-state active count/inventory differs from 0/zero-pair digest | Reject scope predicate |
| CENV-005 | Post-state active count/inventory differs from exact 20-table inventory | Reject scope predicate |
| CENV-006 | Metadata inventory has wrong scope cardinality or names | Reject metadata inventory |
| CENV-007 | Schema digest is not from the exact admitted scope schema/introspection groups | Reject fixture/schema admission |
| CENV-008 | Source digest is not the exact manifest-recognized source set for the admitted disposition | Reject source admission |
| CENV-009 | Syntactically valid component digest differs from independently computed component | Reject component binding |
| CENV-010 | Reorder source JSON properties before JCS | Same canonical bytes and final digest |
| CENV-011 | Add, omit or duplicate envelope/nested integrity keys | Reject envelope schema |
| CENV-012 | Change scope, ordinal, user_version, active count or included digest | Reject scope predicate or final digest differs |
| CENV-013 | Alter digest domain, separator, U64BE length or binary child framing | Reject byte-vector reproduction |
| CENV-014 | Claim fixture-unbound composite vectors as accepted C1 fingerprints | Reject fixture acceptance |

## 8. Metamorphic and invariance tests

These tests prove the intended distinction between semantic state and physical file identity.

| ID | Transformation | Semantic fingerprint | Raw file SHA-256 |
|---|---|---|---|
| I-001 | Reorder row insertion without changing row multiset | MUST remain equal | May differ |
| I-002 | Reorder enumeration where canonical sorting applies | MUST remain equal | May differ |
| I-003 | VACUUM or page reorganization without semantic change | MUST remain equal, including excluded rootpage locator | May differ |
| I-004 | Online Backup/restore of same admitted state | MUST remain equal | May differ |
| I-005 | Change any included schema/data/control value | MUST change or scope reject | Expected to change |
| I-006 | Change only one of four excluded ledger fields | Fingerprint projection unchanged; independent predicate rejects unless value remains correct | Expected to change |
| I-007 | Change raw file header/page layout without changing admitted logical state | MUST remain equal only if SQLite 3.37.0 can admit and decode it identically | May differ |
| I-008 | Change database encoding | Reject; no equivalence claim |
| I-009 | Reassign identical introspection result rows to different parent table/index groups | Fingerprint MUST change or scope reject |
| I-010 | Reorder complete introspection groups without changing group identities/contents | Fingerprint MUST remain equal after canonical group sorting | Changes |

A semantic fingerprint equality claim is valid only when both databases independently pass all admission and scope predicates. The implementation MUST NOT compare fingerprints from one admitted database and one rejected database as equivalent.

## 9. Ordinal scope acceptance matrix

### 9.1 Ordinal-1 pre-state

All must pass:
- exact accepted C1 ordinal-1 identity and predecessor chain;
- `user_version=1`;
- exact ordinal-1 ledger state;
- exact source disposition and source inventory;
- no ordinal-2 active business tables or rows exist; active inventory is the explicit zero-pair digest;
- exact admitted baseline schema and metadata;
- no ordinal-2 schema objects, metadata, or ledger row;
- UTF-8 database encoding;
- successful `foreign_key_check` and `quick_check`;
- exact 15-key envelope with scope `ORDINAL_1_PRE`.

Any violation rejects pre-fingerprint admission. Do not infer fresh/no-legacy status from missing source records alone.

### 9.2 Ordinal-2 post-state

All must pass:
- exact ordinal-1 to ordinal-2 contiguous C1 ledger chain;
- `user_version=2`;
- exact combined C1 table inventory: five STRICT ordinal-1 C1-owned tables plus 21 STRICT ordinal-2 active tables (26 total);
- exact 13 explicit indexes and 34 triggers created by ordinal 2, plus the unchanged ordinal-1 trigger inventory and all expected constraint-backed autoindexes;
- exact nine installation/genesis metadata rows;
- exactly 20 active business tables, all empty;
- source inventory and source disposition unchanged from admitted pre-state;
- six C1 metadata/control tables fully inventoried;
- ordinal-2 ledger projection contains exactly seven stable fields;
- the four excluded ledger fields independently equal the admitted/computed values;
- successful `foreign_key_check` and `quick_check`;
- exact 15-key envelope with scope `ORDINAL_2_POST`.

Any missing, extra, duplicate, unexpected or contradictory state rejects post-fingerprint acceptance.

## 10. Failure classification and output discipline

The implementation MUST return one of these stable top-level outcomes:
- `FINGERPRINT_ACCEPTED`: all runtime, fixture, snapshot, inventory, integrity, scope, canonicalization and digest predicates pass.
- `FINGERPRINT_INPUT_REJECTED`: input/runtime/encoding/profile/fixture admission is invalid.
- `FINGERPRINT_SCHEMA_REJECTED`: schema inventory, introspection mapping, or scope is invalid.
- `FINGERPRINT_DATA_REJECTED`: row/value/source/active/metadata/ledger inventory is invalid.
- `FINGERPRINT_INTEGRITY_REJECTED`: foreign-key or quick-check result is not exactly successful.
- `FINGERPRINT_SNAPSHOT_UNAVAILABLE`: one consistent read snapshot cannot be established or maintained.
- `FINGERPRINT_INTERNAL_FAILURE`: unexpected internal failure; never return a digest as accepted.

The result may include diagnostic detail in a protected test/evidence artifact, but public application boundaries MUST NOT expose raw SQL, database paths, payload values, stack traces, secrets, or unfiltered native exception text. A rejected run MUST NOT publish a partial digest as accepted.

## 11. Required independent golden-vector package

The implementation is not accepted until the repository contains:
1. A versioned vector manifest identifying profile, envelope schema, codec, test runtime and oracle implementation.
2. Primitive vectors P-001 through P-022 with exact input bytes, expected output bytes, length and digest where applicable.
3. Schema conformance cases S-001 through S-025, plus the deterministic synthetic byte catalogue SI-001 through SI-025 in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-SCHEMA-INVENTORY-GOLDEN-VECTORS.md`, including autoindex, STRICT, WITHOUT ROWID, FK, CHECK, trigger, view, exact parent binding, empty groups, ordering and unexpected-object cases.
4. Data/inventory vectors D-001 through D-038 in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-DATA-INVENTORY-GOLDEN-VECTORS.md`, covering all SQLite storage classes, duplicate multiplicity, empty tables, exact active/metadata scope cardinalities, source object types, and ledger projection binding.
5. Composite envelope vectors CENV-001 through CENV-014 in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-COMPOSITE-ENVELOPE-GOLDEN-VECTORS.md`, covering end-to-end component-field binding, ledger/metadata child equality, exact JCS serialization and final semantic-fingerprint digest. Fixture-unbound component examples MUST be rejected by admission predicates.
5. Metadata/ledger vectors M-001 through M-016, including paired digest-invariance and independent-predicate failures.
6. Envelope behavioral cases E-001 through E-018, plus exact synthetic JCS byte/digest vectors ENV-001 and ENV-002 and negative/metamorphic vectors ENV-003 through ENV-025 in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-CANONICAL-ENVELOPE-GOLDEN-VECTORS.md`.
7. Metamorphic vectors I-001 through I-008, with before/after semantic and raw hashes.
8. Complete ordinal-1 and ordinal-2 envelopes, canonical bytes, lengths, intermediate component digests and final digests from the canonical fixture.
9. An independent reference implementation or independently reviewed hand-computed vectors; no self-generated oracle.
10. Reproducible command, environment lock, SQLite runtime identity, test output, and artifact hashes.

All vectors MUST be deterministic, checked into version control, and tied to exact profile identifiers. Fixture-specific values MUST be produced from the accepted canonical fixture; no placeholder or invented digest is acceptable.

## 12. Execution and evidence record

Each acceptance run records:
- run ID and UTC start/end timestamps;
- repository commit and clean/dirty working-tree state;
- fingerprint implementation commit and dependency lock hash;
- OS and architecture;
- Python/runtime version if applicable;
- exact SQLite 3.37.0 library version and compile options;
- database encoding and read-only/immutable open mode;
- fixture provenance and raw SHA-256 before and after;
- pre/post semantic envelope bytes, lengths and final digests;
- all component digests and row/object counts;
- complete test count, pass/fail/error/skip totals;
- every failure classification and diagnostic artifact hash;
- backup/restore source and destination raw hashes and semantic comparison;
- confirmation that no database mutation occurred.

A summary without raw evidence artifacts and reproducible commands is insufficient.

## 13. Final acceptance gate

Implementation conformance is accepted only when all of the following are true:
1. G-001 through G-010 pass.
2. P-001 through P-022 pass.
3. S-001 through S-025 pass.
4. D-001 through D-038 pass.
5. CENV-001 through CENV-014 pass.
5. M-001 through M-016 pass.
6. E-001 through E-018 pass.
7. I-001 through I-010 pass.
8. Both ordinal scope matrices pass against the canonical fixture and migration output.
9. Golden-vector package is complete and independently reproducible.
10. Raw-file and semantic-fingerprint evidence is recorded separately.
11. No database mutation, migration side effect, unapproved exclusion, or partial acceptance occurred.
12. A separate cross-document audit finds no unresolved conflict in the profile, fixture, materialization, ledger, or queue documents.

A single failed, skipped, unexecuted, or unsubstantiated mandatory case blocks acceptance. A test may be marked not applicable only when the profile itself makes the condition impossible and the reason is documented; it may not be skipped for convenience.

## 14. Independent reproduction package binding

The independent reproduction and canonical fixture protocol is normative in `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-INDEPENDENT-REPRODUCTION-AND-CANONICAL-FIXTURE-SPEC.md`. Its machine-readable package, independent-oracle boundary, canonical ordinal-1/ordinal-2 fixture admission, ORA-001–ORA-024 matrix and exact intermediate-byte comparison are mandatory additions to this contract. The existing P/S/D/I/ENV/CENV cases remain mandatory. Fixture-derived expected values cannot be frozen until exact immutable SQL/Manifest artifacts and accepted pre/post fixtures exist.

## 15. Closure boundary

This contract closes the design of implementation conformance and evidence acceptance, including the independent reproduction package binding. It does not close implementation, executable tests, golden-vector reproduction, canonical fixture creation, actual pre/post fingerprints, migration execution, backup/restore execution, or Windows runtime acceptance.

No SQL/DDL, migration, database fixture, fingerprint implementation, or test result is produced by this document. `execution_enabled=false`; all Executors and Production Credential Issuer remain disabled.
