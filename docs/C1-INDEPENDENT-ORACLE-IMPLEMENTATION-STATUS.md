# C1 independent database oracle — implementation status

Date: 2026-12-16
Branch: `impl/wp02-c1-migration-materialization`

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

The Python tests now exercise the inventory projections, ledger excluded-field invariance, metadata/ledger digest equality, explicit zero-pair pre-state active inventory, ordinal-specific schema admission rejection, fail-closed non-empty source inventory, envelope scope/digest-width checks, and exact envelope key count in addition to the primitive codec and read-only introspection. The exact SQLite 3.37.0 workflow discovers this test through its existing `test_c1_*.py` suite selector.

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
4. Implement the recognized non-empty source-inventory profile only if/when an admitted baseline requires it.
4. Replace the legacy production-backed exporter with a fixture-path invocation of the independent oracle.
5. Add immutable fixture raw-hash custody and the full negative/metamorphic test matrix.
6. Only after Ordinal 3 and the final three-artifact Manifest exist, freeze canonical fixture-specific expected outputs.

No canonical expected digest is generated or guessed in this stage. Production migration execution remains disabled.
