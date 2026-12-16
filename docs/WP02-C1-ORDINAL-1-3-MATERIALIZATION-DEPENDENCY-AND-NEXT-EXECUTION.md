# WP02 C1 Ordinal 1–3 Materialization Dependency and Next Execution

- Date: 2026-12-16
- Status: EXECUTION ORDER DECIDED; ORDINAL 1 RELEASE ACCEPTANCE BLOCKED
- Branch: `impl/wp02-c1-migration-materialization`
- Current code baseline: `6747c5bf1d7775711d8b2f6273c2fc5eb44e02d2`
- Latest CLEA CI run: `49762650303` — success.
- Latest SQLite 3.37.0 Acceptance run: `49762650267` — success.
- Production execution: disabled. Disposable acceptance only.

## 1. Verified CI evidence

At commit `6747c5bf1d7775711d8b2f6273c2fc5eb44e02d2`, GitHub Actions completed successfully:

- Ordinary CLEA CI: Ubuntu and Windows jobs succeeded.
- Exact SQLite acceptance: Python binding and linked SQLite runtime both reported `3.37.0`.
- Runtime source ID: `2021-11-27 14:13:22 bd41822c7424d393a30e92ff6cb254d25c26769889c1499a18a0b9339f5d6c8a`.
- Exact SQLite transaction-semantics tests: 3 passed.
- Complete current C1 suite: passed, including Phase A/B, seven-field digest binding, admission-evidence provenance and independently supplied Manifest/timestamp rejection tests.
- Hash-pinned `rfc8785==0.1.4` installed successfully.

This establishes test execution on the exact runtime. It does not establish a successful complete ordinal-1 migration.

## 2. Confirmed materialization dependency

The frozen Manifest contract has exactly three ordered artifact entries:

1. `c1_0001_lineage_bootstrap_v1`
2. `c1_0002_core_schema_baseline_v1`
3. `c1_0003_process_creation_observation_v1`

Each entry requires a concrete artifact SHA-256, predecessor binding, pre-fingerprint, post-fingerprint and schema-object catalogue. The verifier rejects placeholders and validates the complete three-entry chain.

Repository inspection confirms that `migrations/c1/` contains:

- `0001_lineage_bootstrap_v1.sql` — materialized.
- `0002_core_schema_baseline_v1.sql` — materialized as 79 ordered statements; SHA-256 `26c09f7377a4a45c214ccc9a16af6e865e24b87149adcf35c12af47b3c17fd8a`.
- No ordinal-3 SQL artifact yet.

The final three-entry Manifest still cannot be truthfully instantiated until ordinal 3, its checksum and its independently reproduced fingerprint are materialized. Guessing ordinal-2/3 checksums or fingerprints to unblock ordinal 1 would permanently bind false artifact identities and is prohibited.

The ordinal-1 runner also correctly requires the final Manifest digest and final post-bootstrap fingerprint. The post-fingerprint is not a reason to invent a placeholder: first derive it from the exact ordinal-1 artifact and canonical disposable state, then bind the final Manifest and replay the complete acceptance from a fresh fixture using the final immutable bytes.

## 3. Independent-oracle gap

The existing JavaScript test named `C1 ordinal-1 full envelope and final digest — independent Node cross-check` launches the Python exporter `scripts/migrations/export_c1_fingerprint_oracle_vector.py` and then independently canonicalizes the already Python-produced envelope and recomputes the final digest.

That is a useful cross-language JCS/digest cross-check, but it is not the independent database oracle required by the normative reproduction contract: it does not independently open the immutable SQLite fixture and derive the schema, introspection, row, inventory and envelope streams from SQLite.

Do not label this existing test as complete independent fixture reproduction.

## 4. Required execution sequence

Proceed in this order without reopening the frozen schema design:

### A. Complete the independent database oracle and canonical fixtures

- Independently open immutable SQLite fixtures using exact SQLite 3.37.0.
- Derive schema, introspection, typed-row, inventory, ledger, envelope and digest streams without importing the production collector.
- Freeze ordinal-1-pre and ordinal-2-post fixture hashes and intermediate outputs.

### B. Materialize ordinal 3

- Translate the frozen LA-01 process-creation observation contract into one immutable SQL artifact.
- Bind it to the ordinal-2 predecessor and exact schema inventory.
- Add parser, byte-level, atomicity and postflight tests.
- Compute its exact raw artifact SHA-256 only after bytes are frozen.

### C. Instantiate the final three-artifact Manifest

- Use a separately authored implementation and dependency graph.
- Read immutable fixture bytes using an independent read-only SQLite 3.37.0 connection.
- Independently derive all schema-object, introspection, typed-row, inventory, ledger, envelope and digest byte streams.
- Emit every intermediate stream as hex plus exact byte length.
- Freeze canonical ordinal-1-pre and ordinal-2-post fixtures and expected outputs; verify raw fixture hashes are unchanged after every oracle run.

- Populate exact artifact checksums, predecessor links, schema-object catalogues and fixture-derived pre/post fingerprints for all three ordinals.
- Canonicalize to RFC 8785 JCS and compute the external domain-separated Manifest digest.
- Do not change any SQL artifact after the Manifest is frozen.

### D. Implement and replay the Ordinal-2 runner

- Admit the final Manifest and exact ordinal-2 artifact bytes/checksum.
- Execute S001–S079 individually in the required single transaction with all required connection PRAGMAs and in-transaction postconditions.
- Use the independently admitted ordinal-1 evidence, final Manifest digest and one operation timestamp for S078.
- Classify uncertain COMMIT by fresh read-only reconciliation; never auto-replay.

### E. Replay ordinal 1 and ordinal 2 from a clean disposable fixture

- Generate a new fixture with exact SQLite 3.37.0.
- Run the final Manifest and ordinal-1 / ordinal-2 SQL through their runners in disposable-acceptance mode.
- Verify in-transaction postconditions, commit outcome, fresh read-only postflight and independent oracle equality.
- Preserve the complete run record, runtime source ID, compile options, fixture hashes, artifact hashes, logs and intermediate fingerprint streams.

Only after E passes may ordinal 1 be described as accepted. Production initialization remains disabled until the separate release/installation gates are satisfied.

## 5. Explicit stop conditions

Stop and fail closed on any missing or ambiguous DDL, statement order, artifact identity, baseline predicate, fixture byte, runtime mismatch, fingerprint mismatch, unknown schema object, independent-oracle mismatch or incomplete ledger chain.

No old database compatibility path is introduced. No production database is opened, overwritten or initialized by this work.
