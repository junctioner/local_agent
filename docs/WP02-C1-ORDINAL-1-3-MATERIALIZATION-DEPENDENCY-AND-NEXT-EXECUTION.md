# WP02 C1 Ordinal 1–3 Materialization Dependency and Next Execution

- Date: 2026-12-16
- Status: EXECUTION ORDER DECIDED; ORDINAL 1 RELEASE ACCEPTANCE BLOCKED
- Branch: `impl/wp02-c1-migration-materialization`
- Current code baseline: `c5a9f037b01d1096b48163e61a77544aceee5792`
- Current workflow cleanup commit: `4731cddebd6b9a3381be117c6db69b8990d6a955`
- Production execution: disabled. Disposable acceptance only.

## 1. Verified CI evidence

At commit `c5a9f037b01d1096b48163e61a77544aceee5792`, GitHub Actions completed successfully:

- Ordinary CLEA CI: Ubuntu and Windows jobs succeeded.
- Exact SQLite acceptance: Python binding and linked SQLite runtime both reported `3.37.0`.
- Runtime source ID: `2021-11-27 14:13:22 bd41822c7424d393a30e92ff6cb254d25c26769889c1499a18a0b9339f5d6c8a`.
- Exact SQLite transaction-semantics tests: 3 passed.
- Complete `test_c1_*.py` suite: 39 tests, 0 failures, 0 errors, 1 expected skip.
- Hash-pinned `rfc8785==0.1.4` installed successfully.

This establishes test execution on the exact runtime. It does not establish a successful complete ordinal-1 migration.

## 2. Confirmed materialization dependency

The frozen Manifest contract has exactly three ordered artifact entries:

1. `c1_0001_lineage_bootstrap_v1`
2. `c1_0002_core_schema_baseline_v1`
3. `c1_0003_process_creation_observation_v1`

Each entry requires a concrete artifact SHA-256, predecessor binding, pre-fingerprint, post-fingerprint and schema-object catalogue. The verifier rejects placeholders and validates the complete three-entry chain.

Repository inspection on this branch confirms that `migrations/c1/` currently contains only:

- `0001_lineage_bootstrap_v1.sql`

There is no materialized ordinal-2 or ordinal-3 SQL artifact. Consequently, a released three-entry Manifest cannot yet be truthfully instantiated. Guessing ordinal-2/3 checksums or fingerprints to unblock ordinal 1 would permanently bind false artifact identities and is prohibited.

The ordinal-1 runner also correctly requires the final Manifest digest and final post-bootstrap fingerprint. The post-fingerprint is not a reason to invent a placeholder: first derive it from the exact ordinal-1 artifact and canonical disposable state, then bind the final Manifest and replay the complete acceptance from a fresh fixture using the final immutable bytes.

## 3. Independent-oracle gap

The existing JavaScript test named `C1 ordinal-1 full envelope and final digest — independent Node cross-check` launches the Python exporter `scripts/migrations/export_c1_fingerprint_oracle_vector.py` and then independently canonicalizes the already Python-produced envelope and recomputes the final digest.

That is a useful cross-language JCS/digest cross-check, but it is not the independent database oracle required by the normative reproduction contract: it does not independently open the immutable SQLite fixture and derive the schema, introspection, row, inventory and envelope streams from SQLite.

Do not label this existing test as complete independent fixture reproduction.

## 4. Required execution sequence

Proceed in this order without reopening the frozen schema design:

### A. Materialize ordinal 2

- Translate the frozen ordinal-2 physical design and S001–S079 statement catalogue into one immutable, marker-delimited SQL artifact.
- Preserve exact statement order, bound-parameter rules, STRICT/table/index/trigger inventory and transaction boundary.
- Add byte-level artifact tests, parser tests, exact inventory tests and negative mutation tests.
- Compute the exact raw artifact SHA-256 only after bytes are frozen.

### B. Materialize ordinal 3

- Translate the frozen LA-01 process-creation observation contract into one immutable SQL artifact.
- Bind it to the ordinal-2 predecessor and exact schema inventory.
- Add equivalent parser, byte-level, atomicity and postflight tests.
- Compute its exact raw artifact SHA-256 after bytes are frozen.

### C. Implement the genuinely independent fixture oracle

- Use a separately authored implementation and dependency graph.
- Read immutable fixture bytes using an independent read-only SQLite 3.37.0 connection.
- Independently derive all schema-object, introspection, typed-row, inventory, ledger, envelope and digest byte streams.
- Emit every intermediate stream as hex plus exact byte length.
- Freeze canonical ordinal-1-pre and ordinal-2-post fixtures and expected outputs; verify raw fixture hashes are unchanged after every oracle run.

### D. Instantiate the final three-artifact Manifest

- Populate exact artifact checksums, predecessor links, schema-object catalogues and fixture-derived pre/post fingerprints for all three ordinals.
- Canonicalize to RFC 8785 JCS and compute the external domain-separated Manifest digest.
- Do not change any SQL artifact after the Manifest is frozen.

### E. Replay ordinal 1 from a clean disposable fixture

- Generate a new fixture with exact SQLite 3.37.0.
- Run the final Manifest and final ordinal-1 SQL through the production runner in disposable-acceptance mode.
- Verify in-transaction postconditions, commit outcome, fresh read-only postflight and independent oracle equality.
- Preserve the complete run record, runtime source ID, compile options, fixture hashes, artifact hashes, logs and intermediate fingerprint streams.

Only after E passes may ordinal 1 be described as accepted. Production initialization remains disabled until the separate release/installation gates are satisfied.

## 5. Explicit stop conditions

Stop and fail closed on any missing or ambiguous DDL, statement order, artifact identity, baseline predicate, fixture byte, runtime mismatch, fingerprint mismatch, unknown schema object, independent-oracle mismatch or incomplete ledger chain.

No old database compatibility path is introduced. No production database is opened, overwritten or initialized by this work.
