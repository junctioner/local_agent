# C1 Semantic Fingerprint v1 — Independent Reproduction and Canonical Fixture Definition

- Status: DESIGN CONTRACT CLOSED; CANONICAL FIXTURE INPUTS AND INDEPENDENT OUTPUTS OPEN
- Date: 2026-12-16
- Profile: `C1-SEMANTIC-FINGERPRINT-V1`
- Scope: ordinal-1 pre-state and ordinal-2 post-state only
- Execution boundary: design-only; `execution_enabled=false`; all Executors and Production Credential Issuer disabled.

## 1. Purpose and authority

This document closes the reproduction protocol and defines the canonical fixture boundary. It does not claim that a complete canonical fixture or fixture-specific golden values exist.

Normative authorities, in precedence order:

1. `WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md` — byte grammar, inventory and digest semantics.
2. `WP01-PR01-C05-C1-ORDINAL-1-BOOTSTRAP-PHYSICAL-DESIGN.md` — ordinal-1 physical objects, source disposition and initial ledger.
3. `WP01-PR01-C05-C1-ORDINAL-2-CORE-SCHEMA-BASELINE-DESIGN.md` — ordinal-2 object inventory and amendments.
4. `WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md` — S001–S079 ordering and seed/ledger semantics; it is a statement catalog, not executable SQL.
5. `WP01-PR01-C05-C1-ORDINAL-2-BASELINE-FINGERPRINT-AND-FIXTURE-CONTRACT.md` — fixture custody, pre/post scope and evidence.
6. Primitive, component, schema, data/inventory and composite-envelope vector catalogues — codec references only.
7. This document — independent reproduction and fixture package protocol.

A conflict must be resolved in the authoritative source documents before fixture generation. A fixture generator must never silently choose one conflicting interpretation.

## 2. Independent oracle boundary

The oracle is a separately implemented reference path, not a wrapper around the production fingerprint implementation.

Mandatory separation:

- The oracle MUST NOT import, call, vendor, copy/paste, or share encoder/descriptor/inventory/digest implementation modules with the production implementation.
- The oracle MUST independently implement the byte grammar and JCS serialization from the normative specifications.
- Prefer a different implementation language and independent SHA-256/JCS libraries. If language diversity is impractical, require distinct source tree, dependency graph, implementation authoring path, and independently generated intermediate outputs.
- SQLite input MUST be read from the same immutable fixture bytes through a separately opened read-only connection using the exact accepted SQLite 3.37.0 runtime. The oracle may not consume production-generated inventory JSON as its source of truth.
- The expected primitive and synthetic vector constants are inputs to the oracle test; they must not be generated dynamically by the code under test.
- Agreement between two programs sharing an encoder, serializer, or digest helper is not independent reproduction.

The oracle is a test reference, not a second production implementation and not an approval role.

## 3. Reproduction package and machine-readable protocol

Each reproducible package is immutable and contains:

1. `vector-manifest.json`: profile/version, vector IDs, fixture state IDs, expected output paths, oracle identity, runtime constraints, and SHA-256 of every package input.
2. `fixture/ordinal-1-pre/`: immutable admitted ordinal-1 database image and provenance record.
3. `fixture/ordinal-2-post/`: immutable post-state database image derived from a disposable copy of the pre-state by the exact ordinal-2 artifact.
4. `oracle/`: independent source, dependency lock, and deterministic invocation entry point.
5. `expected/`: frozen primitive/synthetic expected values and fixture-derived component/envelope outputs.
6. `runs/<run-id>/`: machine-readable run record, stdout/stderr, actual intermediate bytes, test results and artifact hashes.

The manifest MUST identify each vector with:
- stable vector ID and profile;
- exact input artifact path and SHA-256;
- input encoding and byte length;
- expected output artifact path, byte length and SHA-256 or expected rejection classification;
- scope and fixture identity, if applicable;
- whether the vector is fixture-independent, synthetic codec-only, or canonical-fixture-derived.

The oracle command MUST be deterministic and non-interactive. It MUST fail nonzero on any mismatch, missing fixture, runtime mismatch, unrecognized object, partial inventory, unsupported storage class, or absent expected output. It MUST NOT write to either canonical fixture.

## 4. Required execution sequence

For every run:

1. Verify repository commit, clean/dirty state, oracle source revision, dependency-lock hash, manifest hash and all input artifact hashes.
2. Verify the linked SQLite library is exactly 3.37.0; record compile options, Python/runtime version (if used), OS and architecture.
3. Open the fixture read-only; verify database encoding is UTF-8 and snapshot identity remains stable for the complete inventory read.
4. Run `PRAGMA quick_check` and require exactly `ok`; run `PRAGMA foreign_key_check` and require zero rows.
5. Verify the exact ordinal scope, lineage identity, ledger chain, `PRAGMA user_version`, source disposition and source inventory before computing any digest.
6. Independently derive schema-object and parent-bound introspection streams; source, active and metadata inventories; ledger projection; all component digests; canonical 15-key JCS envelope; and final domain-separated digest.
7. Emit every intermediate canonical byte stream as lowercase hex plus decoded byte length, not only the final digest.
8. Compare every output byte-for-byte with the frozen expected artifacts. A digest match without matching intermediate bytes is insufficient.
9. Recompute raw fixture SHA-256 after the run and prove it is unchanged.
10. Emit a signed or otherwise integrity-protected run manifest linking all output and log hashes. Signature mechanism is an evidence packaging concern; it does not change the fingerprint profile.

No partial digest may be labeled accepted.

## 5. Canonical fixture identities and state boundaries

### 5.1 Ordinal-1 pre-state

The canonical pre-state is an immutable copy of a database that has completed C1 ordinal 1 and passed fresh read-only postflight. It is admissible only when all are true:

- exact source-controlled C1 lineage/manifest and ordinal-1 artifact identity/checksum;
- `PRAGMA user_version=1`;
- exactly one lineage-state row and one source-disposition row;
- exactly one ordinal-1 migration-ledger row, with the complete physical 11-column ledger representation;
- exactly five ordinal-1 C1 STRICT control tables;
- exact ordinal-1 trigger inventory;
- exact source inventory and source disposition `NO_LEGACY_SOURCE`;
- source inventory is empty only because the complete baseline inventory proved no recognized source objects; absence alone is not proof;
- no ordinal-2 active application tables, ordinal-2 objects, metadata seed rows or ledger row;
- active business inventory is the explicit zero-pair stream;
- UTF-8 encoding, `quick_check=ok`, and zero `foreign_key_check` rows.

A `LEGACY_IMPORT_DEFERRED`, unknown, mixed, partial, or unverified source state is not a canonical fixture. It is rejected before digest acceptance.

### 5.2 Ordinal-2 post-state

The post-state is derived only from a disposable byte-for-byte copy of the accepted pre-state by applying the exact immutable ordinal-2 artifact under the materialization acceptance contract. It is not hand-assembled and is not independently seeded.

It must contain:

- the same five ordinal-1 C1 STRICT control tables and unchanged source inventory/disposition;
- exactly 21 additional STRICT ordinal-2 tables, for 26 C1 tables total;
- exactly 13 explicit ordinal-2 indexes and 34 ordinal-2 triggers, in addition to the ordinal-1 trigger inventory and expected constraint-backed autoindexes;
- exactly nine installation/genesis metadata rows;
- exactly 20 active business tables, all empty; `installation_metadata` is fingerprinted in the metadata/control inventory, not counted as one of the 20 business-table inventory pairs;
- exactly six metadata/control inventory tables (the five ordinal-1 tables plus `installation_metadata`);
- ordinal-1 full ledger row plus ordinal-2 ledger row represented by the exact seven-field stable projection;
- `PRAGMA user_version=2`;
- exact contiguous lineage/ledger chain, UTF-8 encoding, `quick_check=ok`, and zero `foreign_key_check` rows.

The 21 ordinal-2 tables and their exact names/definitions are owned by the core-schema baseline design. The 20 business-table inventory and the separate installation metadata scope are owned by the byte grammar and conformance contract. No table count may be inferred from a synthetic vector.

## 6. Fixture construction and custody

The canonical pre-state MUST be produced from a successful ordinal-1 bootstrap run against the exact admitted `NO_LEGACY_SOURCE` baseline. Create an SQLite Online Backup to a new isolated path only after ordinal-1 fresh read-only postflight. Record:

- source database identity and admitted baseline ID;
- ordinal-1 manifest and artifact identities/checksums;
- source disposition and inventory digest;
- exact SQLite 3.37.0 runtime and compile options;
- backup API/method and UTC time;
- raw file SHA-256 and byte length;
- pre-state semantic fingerprint and all component outputs.

Mark that file immutable. Create the post-state only by copying the pre-state and applying the exact ordinal-2 artifact to the copy. Preserve the pre-state image. Record raw hashes independently of semantic fingerprints.

The actual ordinal-1 and ordinal-2 SQL artifacts, manifest bytes, checksums, and fixture-specific expected digests are not currently frozen in this design package. Until those artifacts exist and pass their own acceptance gates, fixture construction and fixture-specific vector generation are blocked. Do not synthesize substitute DDL or placeholder hashes.

## 7. Expected output catalogue

The final fixture-derived catalogue MUST freeze, for both scopes:

- complete schema-object stream and all parent-bound PRAGMA group streams;
- complete schema inventory payload, preimage and digest;
- complete source inventory pair stream, payload, preimage and digest;
- active inventory pair stream, payload, preimage and digest;
- all metadata table row streams, each Table Data digest and complete metadata inventory payload/preimage/digest;
- exact ledger projection ROW bytes, Table Data digest, and equality to the ledger metadata child;
- exact 15-key JCS envelope bytes, UTF-8 byte length, domain-separated preimage and final SHA-256;
- object/table/row counts and all independent admission predicate results.

No existing synthetic digest may be copied into these fixture-derived expected values. Existing synthetic values remain valid only for their declared codec-level purpose.

## 8. Negative, mutation and metamorphic fixture matrix

The oracle package must include disposable copies for these cases. Each mutation is applied to a copy, never the canonical fixture.

| Case | Mutation / condition | Required result |
|---|---|---|
| ORA-001 | Wrong SQLite runtime version | Reject input/runtime |
| ORA-002 | Database encoding not UTF-8 | Reject input |
| ORA-003 | `quick_check` not exactly `ok` | Reject integrity |
| ORA-004 | Non-empty `foreign_key_check` | Reject integrity |
| ORA-005 | Missing/extra/duplicate schema object | Reject schema |
| ORA-006 | PRAGMA result attached to wrong parent table/index | Reject schema |
| ORA-007 | Omit an empty introspection group | Reject schema |
| ORA-008 | Unknown SQLite internal/temp object | Reject schema |
| ORA-009 | Missing/extra/duplicate source object | Reject data/source |
| ORA-010 | Duplicate rows added or removed | Digest changes; duplicate multiplicity retained |
| ORA-011 | Reorder insertion while preserving row multiset | Semantic digest unchanged |
| ORA-012 | Change one SQLite storage class without preserving exact value type | Digest changes |
| ORA-013 | Change REAL +0.0 to -0.0 | Digest changes |
| ORA-014 | Empty table replaced by missing table | Reject scope/schema |
| ORA-015 | Change one of the 20 active business table identities | Reject scope |
| ORA-016 | Add/remove/change installation metadata seed row | Reject data |
| ORA-017 | Change ledger stable projection field | Digest changes or ledger predicate rejects |
| ORA-018 | Change one excluded ledger field | Projection unchanged, independent ledger predicate rejects |
| ORA-019 | Wrong ordinal/user_version/ledger chain | Reject scope |
| ORA-020 | Change source disposition to deferred/unknown | Reject fixture admission |
| ORA-021 | Change database page layout/VACUUM only | Semantic digest unchanged if all admission predicates still pass; raw hash may differ |
| ORA-022 | Online Backup/restore of same admitted logical state | Semantic digest unchanged; raw hash may differ |
| ORA-023 | Modify only SQL whitespace in a stored schema definition | Schema digest changes |
| ORA-024 | Duplicate/omit/reorder canonical descriptor pairs | Reject or produce the exact specified canonical ordering; multiplicity must not be lost |

Existing P/S/D/I/ENV/CENV cases remain mandatory; this matrix supplements, not replaces, them.

## 9. Failure classifications

Use the existing stable top-level outcomes in the conformance contract:

- `FINGERPRINT_INPUT_REJECTED`
- `FINGERPRINT_SCHEMA_REJECTED`
- `FINGERPRINT_DATA_REJECTED`
- `FINGERPRINT_INTEGRITY_REJECTED`
- `FINGERPRINT_SNAPSHOT_UNAVAILABLE`
- `FINGERPRINT_INTERNAL_FAILURE`

Only complete success across runtime, fixture, snapshot, scope, inventory, integrity, canonicalization and digest predicates may produce `FINGERPRINT_ACCEPTED`. Do not create a new public error taxonomy for oracle-only diagnostics; ORA case IDs are evidence identifiers.

## 10. Current blockers — explicit, not guessed

1. Exact ordinal-1 and ordinal-2 executable SQL bytes do not yet exist as accepted immutable artifacts. The ordinal-2 S001–S079 document is a statement catalog, not SQL text.
2. Exact C1 manifest bytes and frozen artifact checksums are absent; fixture lineage IDs and artifact checksums cannot be invented.
3. The complete ordinal-1 source-controlled baseline fixture identity and its actual schema/source inventory are not instantiated as an accepted database.
4. Exact ordinal-1 and ordinal-2 timestamps/installation ID are run-specific seed values. Their canonical formats and invariants are specified, but accepted fixture values do not yet exist.
5. The 21 ordinal-2 table definitions depend on M2.9.2 target column definitions plus C1 amendments. The physical schema design and statement catalog do not by themselves provide a complete executable artifact.
6. No independent oracle source, dependency lock, fixture-derived component outputs or final pre/post digest package exists.
7. No exact SQLite 3.37.0 fixture run or raw-file/semantic-fingerprint evidence exists.

These are materialization/evidence blockers, not open architecture choices. The independent reproduction protocol and fixture admission rules are closed.

## 11. Acceptance checklist

- [ ] Canonical ordinal-1 artifact and manifest bytes frozen and independently hashed.
- [ ] Canonical `NO_LEGACY_SOURCE` ordinal-1 fixture created and admitted.
- [ ] Exact ordinal-2 SQL artifact frozen; S001–S079 mapping proven.
- [ ] Ordinal-2 disposable copy materialized and postflight accepted.
- [ ] Independent oracle and dependency lock frozen.
- [ ] P/S/D/I/ENV/CENV and ORA vectors reproduced.
- [ ] Fixture-specific pre/post component and envelope outputs frozen byte-for-byte.
- [ ] Repeated clean runs reproduce all outputs exactly.
- [ ] Canonical fixtures remain byte-for-byte unchanged after all read-only runs.
- [ ] Cross-document consistency audit passes.

## 12. Execution boundary

This document closes design of the oracle protocol, fixture identity, expected-output package and failure matrix. It does not create SQL, manifests, fixtures, databases, code, tests, checksums, or fingerprints. No SQLite 3.37.0 runtime was invoked; no migration, test, backup/restore, or Windows execution was performed.
