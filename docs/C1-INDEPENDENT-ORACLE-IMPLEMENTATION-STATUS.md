# C1 independent database oracle — implementation status

Date: 2026-12-16
Branch: `impl/wp02-c1-migration-materialization`

## Current stage

The first independent implementation slice is now present:

- `scripts/migrations/c1_independent_oracle.py` is a standalone read-only SQLite introspection path.
- It imports no production CLEA fingerprint module.
- It opens the supplied database through a separate `mode=ro` connection, enables `query_only`, starts a read transaction, and checks the linked SQLite runtime, UTF-8 encoding, `quick_check`, and `foreign_key_check`.
- It independently encodes SQLite scalar values, RECORD values, U64BE, FRAME and COUNTED streams.
- It emits schema-object bytes and parent-labelled PRAGMA evidence, including a distinct `index_xinfo` group for each index.
- It hashes the database file before and after inspection and rejects any raw-byte change.

The Python tests exercise the independent primitive codec, runtime mismatch rejection, and read-only database introspection. The exact SQLite 3.37.0 workflow discovers this test through its existing `test_c1_*.py` suite selector.

## Explicit limitations

This is a foundation stage, **not** an accepted independent C1 fingerprint oracle. In particular, it does not yet implement or claim:

1. exact application-object allowlists and complete ordinal-specific admission predicates;
2. source inventory, active business inventory, metadata projections, or stable ledger projection;
3. all component digest nodes and their normative hierarchy;
4. the exact 15-key RFC 8785 JCS envelope and final semantic fingerprint;
5. fixture-derived pre/post expected streams, negative/mutation matrix, or canonical fixture custody;
6. a canonical fixture run on an immutable admitted database image.

The existing `export_c1_fingerprint_oracle_vector.py` and Node cross-runtime test remain a legacy codec cross-check: the exporter obtains its envelope from the production collector. They are explicitly not evidence of independent database reproduction. The Node test name now states this limitation.

## Next implementation sequence

1. Complete strict ordinal-1 / ordinal-2 schema admission and parent-bound introspection parity against the normative byte grammar.
2. Implement source, active, metadata and ledger inventories independently.
3. Implement all digest nodes and the canonical 15-key envelope; emit every intermediate byte stream with byte length.
4. Replace the legacy production-backed exporter with a fixture-path invocation of the independent oracle.
5. Add immutable fixture raw-hash custody and negative/metamorphic tests.
6. Only after Ordinal 3 and the final three-artifact Manifest exist, freeze canonical fixture-specific expected outputs.

No canonical expected digest is generated or guessed in this stage. Production migration execution remains disabled.
