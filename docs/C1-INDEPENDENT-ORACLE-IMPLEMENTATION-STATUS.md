# C1 independent database oracle — implementation status

Date: 2026-12-17
Branch: `impl/wp02-c1-oracle-ordinal3-cli-tests`

## Current stage

The independent implementation has advanced to the inventory/projection slice:

- `scripts/migrations/c1_independent_oracle.py` is a standalone read-only SQLite introspection path.
- It imports no production CLEA fingerprint module.
- It opens the supplied database through a separate `mode=ro` connection, enables `query_only`, starts a read transaction, and checks the linked SQLite runtime, UTF-8 encoding, `quick_check`, and `foreign_key_check`.
- It independently encodes SQLite scalar values, RECORD values, U64BE, FRAME and COUNTED streams.
- It emits schema-object bytes and parent-labelled PRAGMA evidence, including a distinct `index_xinfo` group for each index.
- It hashes the database file before and after inspection and rejects any raw-byte change.
- It enforces separate exact Ordinal-1 and Ordinal-2 schema boundaries: five versus 26 application tables, zero versus 13 explicit indexes, 11 versus 45 combined triggers, STRICT table boundary, and the ordinal-2 empty active-table predicate. It rejects unpaired main-schema `table_list` rows.
- It validates scope-specific physical state against externally admitted complete evidence rows: lineage state, source disposition, disposition-history UUIDv4 and operation timestamp, contiguous ledger identity and all excluded physical ledger fields, plus the nine exact installation metadata rows for ordinal 2.
- It derives the source inventory's zero-pair stream for the currently admitted fresh `NO_LEGACY_SOURCE` baseline. Non-empty source inventories fail closed; their legacy typed-content digest profile is not yet independently reproduced.
- It derives all 20 active-table descriptors/data digests, the five/six-table metadata inventory, the seven-field ledger projection, and checks ledger/metadata child digest equality.
- It implements the schema-inventory digest framing and a fixed 15-key compact UTF-8 envelope serializer with a domain-separated semantic digest primitive.
- It now exposes exact domain-separated digest preimages for row, table-data, table-descriptor, table, schema-inventory, source-inventory, active-inventory and metadata-inventory nodes, alongside the corresponding digest values.
- Row-level preimages and table-data preimages are emitted in metadata, ledger and active-table evidence; active-table evidence also emits table-descriptor and table-node preimages.

- The inventory component builder now also emits a deterministic JSON-safe evidence tree. Each byte string is represented as a lossless lowercase hex value plus its exact byte length; nested lists, tuples and mappings are traversed without changing scalar values. Unsupported Python object types fail closed.
- Tests cover empty/non-empty byte strings, nested evidence, exact lengths, scalar preservation and rejection of unsupported values.
- The envelope JCS implementation is intentionally limited to the normative fixed ASCII-key/string-value envelope model. Independent tests now cover RFC 8785 string escaping, Unicode scalar handling and ASCII key sorting; this is not yet a claim of complete general-purpose RFC 8785 conformance.

The Python tests now exercise the inventory projections, ledger excluded-field invariance, metadata/ledger digest equality, explicit zero-pair pre-state active inventory, ordinal-specific schema admission rejection, fail-closed non-empty source inventory, envelope scope/digest-width checks, exact envelope key count, JCS string vectors, digest preimage framing, row-preimage identity and lossless JSON evidence encoding in addition to the primitive codec and read-only introspection. The exact SQLite 3.37.0 workflow discovers this test through its existing `test_c1_*.py` suite selector.

## Explicit limitations

This is a foundation stage, **not** an accepted independent C1 fingerprint oracle. In particular, it does not yet implement or claim:

1. end-to-end invocation of the new scope admission against a real migration-created ordinal-1 and ordinal-2 fixture using separately admitted Manifest and operation evidence;
2. full source-inventory semantic verification for non-empty recognized source objects (including the source profile's typed-content digest); the current first-release fresh baseline rejects such inventories;
3. the complete table and digest-node hierarchy with every normative intermediate stream emitted and independently compared;
4. end-to-end proof of RFC 8785 JCS behavior against published JCS vectors and a full envelope assembled only from admitted live database state;
5. fixture-derived pre/post expected streams, the full negative/mutation matrix, and canonical fixture custody;
6. a canonical fixture run on an immutable admitted database image.

The existing `export_c1_fingerprint_oracle_vector.py` and Node cross-runtime test remain a legacy codec cross-check: the exporter obtains its envelope from the production collector. They are explicitly not evidence of independent database reproduction. The Node test name now states this limitation.

## Next implementation sequence

1. Exercise scope admission against real migration-created fixtures with separately admitted Manifest and operation evidence.
2. Finish the table and digest-node hierarchy, and emit every intermediate byte stream with byte length.
3. Validate the envelope serializer against independent RFC 8785 vectors and assemble it from admitted live database state.
5. Implement the recognized non-empty source-inventory profile only if/when an admitted baseline requires it.
6. Replace the legacy production-backed exporter with a fixture-path invocation of the independent oracle.
7. Add immutable fixture raw-hash custody and the full negative/metamorphic test matrix.
8. Only after Ordinal 3 and the final three-artifact Manifest exist, freeze canonical fixture-specific expected outputs.

No canonical expected digest is generated or guessed in this stage. Production migration execution remains disabled.


## Latest incremental evidence
- The initial C1 ordinal-3 SQL artifact (`migrations/c1/0003_process_creation_observation_v1.sql`) is now materialized as nine individually executable statements. Exact SQLite 3.37.0 component acceptance executed all nine statements in one `BEGIN IMMEDIATE` transaction against synthetic parent tables; both SQLite Acceptance and Ubuntu/Windows CLEA CI passed at HEAD `517898983c7036903e0ee831f576d34b5c2acb7f`. This does not constitute canonical ordinal-2 fixture or final Manifest acceptance.


- Exact SQLite 3.37.0 component acceptance now exercises the LA-01 nullable `audit_transactions` FK-column DDL against STRICT scratch tables with `PRAGMA foreign_keys=ON` and an explicit `BEGIN IMMEDIATE` transaction. It verifies pre-existing transaction rows receive NULL, the ledger table remains STRICT, invalid references are rejected, valid references are accepted, and `foreign_key_check` is clean.
- This component test passed in the exact SQLite 3.37.0 workflow on 2026-12-16 (run `49772104994`); CLEA CI also passed on Ubuntu and Windows (run `49772104911`), both at HEAD `8a1febff4713372c16493e7827c8d72b89171d82`.
- The scratch-table result demonstrates that SQLite 3.37.0 supports the nullable `ALTER TABLE ... ADD COLUMN ... REFERENCES ...` path under these conditions. It does not yet freeze the ordinal-3 artifact path: canonical ordinal-2 fixture admission, exact full-schema interaction, final Manifest binding, and end-to-end migration postflight remain outstanding.


- The JCS envelope string serializer was extracted into standalone private helpers so its scalar escaping and fixed-object rules can be tested independently of envelope construction.
- The shared escaped-string vector semantics are now covered directly by tests; lone surrogates, non-ASCII property names and non-string values fail closed.
- Domain-separated digest preimages are now first-class evidence rather than implicit local variables. Tests assert the exact preimage framing and its SHA-256 result.
- Projected row evidence now emits the exact Row preimages as well as Row bytes/digests. Table-data preimages are emitted for active and metadata/control tables. Active-table digest evidence includes table descriptor and table-node preimages.
- These additions improve reproducibility, but they do not close fixture admission, non-empty source inventory, complete end-to-end oracle execution, or the full negative/mutation matrix.


## 2026-12-17 status reconciliation — three-stage acceptance

The code baseline exercised by the recorded acceptance runs is
`2a8a857068b3bbe8664f51cc3f3e8b3dd90c441e`
(`Fix ordinal-3 artifact evidence source`). The status-record update itself is
committed separately at `e927e4e3cd893d48e8ef4207179a7ff3c2dd01a4`.

The new test `tests/test_c1_three_stage_independent_oracle_acceptance.py`
replays Ordinal 1, Ordinal 2, and Ordinal 3 in a disposable database and
compares the independent read-only Oracle result with the Ordinal-3 post-state,
Phase-A candidate, and Phase-B result. It also verifies that the database file
SHA-256 is unchanged by Oracle inspection and that tampered external operation
evidence is rejected.

Exact SQLite 3.37.0 Acceptance passed at run `49802478946`. Its
`SQLite 3.37.0 runtime gate` completed successfully, including the complete
C1 migration contract suite. The run log reports **143 tests**, with no
failures or errors; one host-runtime guard test was skipped because the runner
already provided the exact required runtime.

CLEA CI passed at run `49802108968`; both `windows-2022` and
`ubuntu-latest` jobs succeeded, including syntax checks, Python compilation,
JavaScript tests, Native Host tests, extension build, and package verification.
A later duplicate CLEA CI run was cancelled; it is not the passing evidence
record.

This closes the three-stage disposable replay and its current Oracle equality
checks. It does **not** close canonical fixture custody or the full independent
oracle contract. In particular, expected evidence in the three-stage test is
assembled from the runner operation results and immutable artifact identities;
the canonical fixture-specific expected-output package, complete negative /
metamorphic mutation matrix, and independent reproduction for non-empty
recognized source inventories remain outstanding. Production migration
execution remains disabled.

### Next execution

1. Add immutable fixture custody: create and freeze canonical pre/post fixture
   images, record raw SHA-256 values, and prove every Oracle invocation leaves
   each image byte-for-byte unchanged.
2. Expand the independent Oracle negative and metamorphic matrix across schema
   objects, PRAGMA evidence, typed rows, inventory framing, ledger lineage,
   metadata, envelope serialization, and operation-evidence admission.
3. Replace any remaining production-backed expected-value path with evidence
   derived from separately admitted Manifest and operation records.
4. Re-run exact SQLite 3.37.0 Acceptance and both CLEA CI platforms; record the
   fixture hashes, artifact hashes, runtime source ID, test counts, and run IDs.
5. Only after those results are stable, freeze canonical fixture-specific
   expected outputs. Production migration execution remains disabled.


## 2026-12-17 acceptance refresh — HEAD d66af45

The latest code commit is `d66af45be4e516b4c4ad2b80e55a1cd8e1f20b66`
on `impl/wp02-c1-oracle-ordinal3-cli-tests`.

Recorded workflow evidence for this exact commit:

- CLEA CI run `49931872585`: Ubuntu and Windows jobs both completed
  successfully. The Windows job log reports 263 tests, with 26 skipped,
  followed by a successful Firefox extension build and package checks.
- Exact SQLite 3.37.0 Acceptance run `49931872579`: the runtime-gate job
  completed successfully. Its C1 migration contract suite reports 154 tests,
  zero failures/errors, and one skip.
- The 154-test suite includes the read-only Oracle fixture-custody mutation
  checks, including the new
  `process_creation_observation_state.last_sequence` mutation rejection.
  The exact SQLite runtime was 3.37.0.

This refresh confirms CI and the current migration-contract test suite at
`d66af45`. It does not upgrade the overall independent-oracle status to
accepted. In particular:

1. The current fixture-custody tests still create disposable replay-derived
   candidates; they are not committed immutable canonical ordinal-1/2/3
   fixture images.
2. There is no committed canonical-fixture raw-byte SHA-256 manifest and
   fixture-specific frozen expected-output package.
3. The independent oracle still rejects non-empty recognized source
   inventories rather than independently reproducing their typed-content
   digest profile.
4. The complete normative negative/metamorphic matrix and fully independent
   expected evidence derived solely from separately admitted Manifest and
   operation records remain open.
5. The current SQLite workflow still combines the exact runtime checks and
   the full C1 contract suite in one job; a dedicated independent-oracle
   workflow stage has not yet been established.

The exact SQLite 3.37.0 runtime and current migration-contract acceptance are
therefore green at this commit, while canonical fixture custody and full
independent-oracle acceptance remain open. Production migration execution
remains disabled.


## 2026-12-17 candidate fixture generation — HEAD 247144f

The candidate fixture generator and artifact upload were exercised successfully at
HEAD `247144f7ff50654c8eaf089974eaa79982ae23a4`.

- Exact SQLite 3.37.0 Acceptance run: `49932635497` — success.
- CLEA CI run: `49932635491` — Ubuntu and Windows jobs both succeeded.
- C1 migration contract suite: 154 tests, zero failures/errors, one skip.
- Candidate artifact: `c1-canonical-fixture-candidates`, artifact ID
  `17060607371`, 26,408 bytes, expires 2027-01-15.
- ZIP SHA-256:
  `fdff8cb1342cc4875eba79d7ce938b3f482ae823a979718334bfa23a2ac7f26f`.

The downloaded candidate package was independently inspected after upload. The
three database files matched their manifest raw SHA-256 values exactly:

| Fixture | Bytes | user_version | Raw SHA-256 |
|---|---:|---:|---|
| ordinal-1-post.sqlite | 53,248 | 1 | `bd9eddeb07613425b4bc896ee0212b7b2de03c98990a2520264980af0484a837` |
| ordinal-2-post.sqlite | 352,256 | 2 | `e1e8af5cead01f70ddd46e8220651eb1a2e8729a00b6abb34b3ae1584bad6f6c` |
| ordinal-3-post.sqlite | 380,928 | 3 | `1f8294b580473734dc19de057dfab929582a2812f2aa9835e8ae9a9417af5ea7` |

All three report SQLite source ID
`2021-11-27 14:13:22 bd41822c7424d393a30e92ff6cb254d25c26769889c1499a18a0b9339f5d6c8a`
(SQLite 3.37.0). Read-only inspection reported `quick_check=ok`, zero
foreign-key violations, and unchanged raw SHA-256 before/after inspection.
The local read-only inspection additionally confirmed the physical user_version
values; SQLite 3.37.0 runtime identity is established by the producing CI job.

This is candidate-custody evidence only. The package remains
`CANDIDATE_PENDING_INDEPENDENT_ORACLE_ADMISSION`; it is not yet a committed
canonical fixture set, and this inspection does not constitute full independent
Oracle admission or production migration authorization. Production migration
execution remains disabled.

## Implementation sequencing correction

The WP03 design exit review explicitly blocks WP03 code implementation until
WP00 E1, WP01 E1, and WP02 E1 are passed. Therefore implementation must proceed
through the prerequisite WP01 shared contracts and WP02 SQLite infrastructure
before EventStore/TransactionCoordinator/Hash Chain/Projection integration.
The recent candidate fixture acceptance does not waive those gates. WP00's
Windows 11 Enterprise local smoke item also remains separate from hosted
Windows CI evidence.
