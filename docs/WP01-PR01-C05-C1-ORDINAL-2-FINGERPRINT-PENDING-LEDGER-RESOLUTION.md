# C1 Ordinal-2 Fingerprint Pending-Ledger Resolution

Status: IMPLEMENTATION BINDING — NO BYTE-GRAMMAR CHANGE
Date: 2026-12-16
Applies to: C1 ordinal-1 pre-state fingerprint and ordinal-2 post-state fingerprint

Normative dependencies:
- `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-BYTE-GRAMMAR.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-SEMANTIC-FINGERPRINT-V1-INDEPENDENT-REPRODUCTION-AND-CANONICAL-FIXTURE-SPEC.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-SQL-STATEMENT-MATERIALIZATION-SPEC.md`
- `docs/WP01-PR01-C05-C1-ORDINAL-2-MATERIALIZATION-ACCEPTANCE-CONTRACT.md`

## 1. Problem statement

Ordinal 2 has an intentional dependency cycle at the execution boundary:

- The post-fingerprint includes the two-row C1 migration-ledger projection, including the stable identity fields of ordinal 2.
- S078 inserts the ordinal-2 ledger row and requires the already-computed post-fingerprint as one of its eleven bound values.
- The ledger is append-only; the four excluded fields (including post-fingerprint) cannot be updated after insertion.
- S079 sets `PRAGMA user_version=2`, while the frozen statement order places S078 before S079.

A naïve implementation cannot first read the final two-row ledger and final user_version from SQLite, because neither exists until after the fingerprint has been computed. Inserting placeholders and updating them later is prohibited and would violate the immutable ledger contract.

## 2. Binding decision

Use a two-phase candidate-and-reproduction protocol. This is an execution-order resolution only; it does not alter the v1 envelope, byte grammar, projections, digest domains, ordering, schema artifact, or statement catalog.

### Phase A — candidate post-fingerprint inside the write transaction

After S001–S077 and all applicable in-transaction structural/data/integrity checks, but before S078:

1. Construct the candidate ordinal-2 ledger row from the exact eleven S078 bound parameters. The candidate stable projection consists of exactly:
   `lineage_id, ordinal, artifact_id, artifact_sha256, predecessor_ordinal, predecessor_artifact_id, predecessor_artifact_sha256`.
2. Build the metadata inventory's `c1_migration_ledger` row stream from the existing ordinal-1 row plus this candidate ordinal-2 projection. The four excluded operational fields are not encoded in either row.
3. Build the candidate post-state envelope with the frozen `ORDINAL_2_POST` values, including `ordinal_decimal="2"` and `user_version_decimal="2"`. The latter is the declared finalization value required by S079, not a read of the still-1 physical PRAGMA value.
4. Compute and retain candidate component digests, canonical envelope bytes and post-fingerprint.
5. Bind that exact post-fingerprint into S078. Execute S078 once, then S079 once. No update, replacement, retry or second ledger insert is permitted.

The candidate collector API MUST make this distinction explicit (for example, a named pending-ledger projection and an expected final user_version). It MUST NOT silently pretend that a pending row or future PRAGMA value was read from SQLite. Every other schema, table, metadata, source and integrity input is read from the live transaction connection.

### Phase B — independent reproduction from committed SQLite

After positive COMMIT acknowledgement, close the migration connection and open a fresh read-only connection. The independent post-state collector/oracle MUST:

1. Read the actual two ledger rows from SQLite.
2. Rebuild the stable seven-field projection from both physical rows.
3. Independently validate all excluded physical fields against the admitted ordinal-1 evidence, exact final Manifest digest, candidate post-fingerprint and the single ordinal-2 operation timestamp. The Phase-B API MUST receive the final Manifest digest as a separate value from the validated/admitted Manifest; it MUST reject a mismatch with the digest in the ordinal-2 operational evidence and physical ledger. It MUST NOT treat the ledger/evidence map as its own Manifest authority. The API MUST also receive the ordinal-1 Manifest digest and bootstrap operation timestamp separately from the successful ordinal-1 runner result, and reject mismatches with the ordinal-1 evidence and physical rows. It MUST receive the one ordinal-2 operation timestamp separately from the operation context and reject a mismatch with the operational evidence and physical ledger. Ordinal-1 operational evidence MUST be the immutable admission object returned by a successful strict `fingerprint_ordinal1_pre` postflight; a caller-constructed dictionary is not admitted evidence.
4. Read and require physical `PRAGMA user_version=2`.
5. Rebuild every schema, introspection, active-table and metadata stream from SQLite, with no pending-row or PRAGMA override.
6. Recompute the canonical envelope and final digest and require byte-for-byte equality with Phase A's candidate bytes/digest.

Only Phase B establishes that the candidate fingerprint corresponds to the committed database. A candidate computation, successful S078/S079 execution, or positive COMMIT acknowledgement alone is not acceptance.

## 3. Ordinal-1 post-fingerprint binding

The existing ordinal-1 pre-state collector computes the `ORDINAL_1_PRE` fingerprint for the state after ordinal 1 and before ordinal 2. Its ledger projection excludes the stored pre/post fingerprints, application timestamp and Manifest digest. Therefore it can compute the digest without circularity, but it MUST independently compare the computed digest to both:
- `c1_lineage_state.post_bootstrap_fingerprint_sha256`; and
- ordinal-1 `c1_migration_ledger.post_fingerprint_sha256`.

The ordinal-1 pre-bootstrap fingerprint remains a separate admitted baseline value and is checked against `c1_lineage_state.pre_bootstrap_fingerprint_sha256` and ordinal-1 ledger `pre_fingerprint_sha256`. It is not interchangeable with the computed `ORDINAL_1_PRE` fingerprint.

The ordinal-2 S078 `pre_fingerprint_sha256` MUST equal that computed `ORDINAL_1_PRE` fingerprint, not the pre-bootstrap baseline fingerprint.

## 4. Operational evidence is not part of the candidate digest

The candidate computation MUST still independently validate:
- ordinal-1 lineage and ledger excluded fields against the ordinal-1 Manifest, admitted pre-bootstrap fingerprint, computed ordinal-1 post-bootstrap fingerprint and bootstrap operation timestamp;
- ordinal-2 ledger excluded fields against the computed ordinal-1 pre-state fingerprint, candidate post-fingerprint, final Manifest digest and the one ordinal-2 operation timestamp;
- source disposition and history UUID/timestamp fields against the ordinal-1 operation evidence.

The exact expected evidence structure must distinguish bootstrap operation values from ordinal-2 migration operation values. A single generic timestamp or Manifest digest must not be reused for both operations.

## 5. Required tests

The implementation suite MUST prove:

1. Candidate Phase A and independent Phase B produce byte-identical envelopes and equal component/final digests.
2. Changing any one of the seven candidate ledger identity fields changes the metadata and final digest.
3. Changing any of the four excluded ordinal-2 ledger fields does not change the semantic digest but is rejected by independent operational-field validation.
4. Omitting the pending ledger projection or declaring an incorrect final user_version is rejected before S078.
5. After S078/S079, the independent collector rejects a missing/extra/altered ledger row and any physical user_version other than 2.
6. The ordinal-1 computed `ORDINAL_1_PRE` digest equals both stored ordinal-1 post-fingerprint fields; the pre-bootstrap baseline digest is checked separately.
7. No placeholder ledger value, UPDATE, second insert, statement reordering, or auto-retry is used.

This binding resolves the candidate/commit sequencing without modifying the immutable SQL artifact or the v1 semantic fingerprint byte profile.
