# WP01 PR01-D — Post-Merge Integration Boundary Audit

- Status: **JCS IMPLEMENTATION AND CI VERIFIED; TASK-REVISION DIGEST ENVELOPE INTEGRATION GAP IDENTIFIED**
- Date: 2026-12-13
- Repository: `junctioner/local_agent`
- PR01-D: merged PR #101
- Merge commit: `ed73c4efcb8b5652ba4dd4de57c5b72bb85d006d`
- Review branch: `design/wp01-pr01-e-auth-08-authorization-schema-closure` (documentation-only record)
- Scope: post-merge contract reconciliation; no implementation or runtime changes
- Safety: `execution_enabled=false`; all Executors disabled; Production Credential Issuer disabled

## 1. Executive determination

PR01-D successfully supplies an RFC 8785/JCS canonicalizer, a SHA-256 digest provider, and a TaskRequestFactory adapter. The merged CI run #371 completed successfully on both Ubuntu and Windows Server 2022.

The implementation is **not yet demonstrated to satisfy the later TaskRevision digest-envelope contract**. PR01-D currently computes:

`SHA-256(canonical_payload_bytes)`

and stores `canonicalization_version` as a separate TaskRequest property. The later M2.9.2/M2.9.3 design requires the TaskRevision digest to be bound to its canonicalization version, with M2.9.3 explicitly stating that the version participates in the digest envelope. No version/domain envelope is included in the PR01-D digest input.

This is an integration-contract gap, not a finding that RFC 8785 itself is incorrect and not a reason to invalidate the successful PR01-D CI run. No code change is authorized by this audit.

## 2. Pinned evidence reviewed

| Artifact | Exact revision / Blob SHA | Relevant finding |
|---|---|---|
| PR #101 merge | `ed73c4efcb8b5652ba4dd4de57c5b72bb85d006d` | PR01-D merged; 14 files changed |
| PR01-D implementation contract | `docs/WP01-PR01-D-RFC8785-CANONICALIZATION-DIGEST-IMPLEMENTATION.md`, blob `9a11b2b3de2e3837943492cc442ef61f5d139043` | JCS bytes, SHA-256, version `rfc8785/1`; TaskRequestFactory integration |
| JCS adapter | `host/clea_host/infrastructure/jcs_canonicalizer.py`, blob `d3ed8b9188bce42da69ebebbdc31911586732652` | SHA-256 is computed directly over canonical bytes |
| TaskRequestFactory | `host/clea_host/application/task_request_factory.py`, blob `698e6217a720255cc280e31a446fd5fd47eed907` | Canonical bytes, digest and version are returned separately |
| Task domain entity | `host/clea_host/domain/task.py`, blob `d5b0f2f636d8959fa36d9e591236a9563d4628e6` | TaskRequest stores canonical bytes, TaskDigest and version |
| M2.9.2 physical schema design | `docs/M2.9.2-SQLITE-PHYSICAL-SCHEMA-AND-MIGRATIONS.md`, blob `31440375e405d1468b1ae852e7fb210ad26b4f09` | task_revisions includes task_digest, canonical_payload_json and schema_version; digest must bind canonicalization version |
| M2.9.3 interface contracts | `docs/M2.9.3-HOST-LAYERING-AND-INTERFACE-CONTRACTS.md`, blob `609df3545d13d8a7520f126a952f880d0e1c11e8` | TaskRevision schema_version is composite; canonicalization_version must participate in digest envelope |
| M2.9.6 event-store design | `docs/M2.9.6-AUDIT-EVENT-STORE-AND-TRANSACTION-COORDINATOR-DESIGN.md`, blob `830d6a50c7bcc0022e3da00036134b1967e182ab` | Audit-event JCS profile is separately versioned as `clea-event-jcs-v1` |
| AUTH-30.5 | `docs/PR01-E-AUTH-30-5-DIGEST-CONTENT-AVAILABILITY-AND-PRIVACY-BOUNDARY-CLOSURE-APPROVAL-PACKET.md`, blob `cd79cb1489b9c2c4f2482ac3749fc04dd9524edf` | JCS applies only to an exact owning JSON contract; digest domains remain distinct |
| AUTH-31.3.1 | `docs/PR01-E-AUTH-31-3-1-EVIDENCE-RECORD-VERSION-AUTHORITY-AND-HISTORICAL-COMPATIBILITY-MATRIX-CLOSURE.md`, blob `a66eb20ca8f6156d6e83ff51c14e559dcbd1260e` | No Evidence Record format/version authority or legacy decoder is established |
| AUTH-31.5 | `docs/PR01-E-AUTH-31-5-EVIDENCE-VERIFICATION-CONTRACT-INTEGRATION-AND-EXIT-GATE-REVIEW.md`, blob `e572b909c1a945c97dbc06a97f7a99669d6c48c0` | Task Revision authority is the exact immutable Host revision and its Host-computed digest; Evidence exit remains blocked |

## 3. Findings

### D-INT-01 — TaskRevision digest does not include a version envelope

**Disposition: OPEN — CONTRACT INTEGRATION GAP**

PR01-D's `DefaultTaskPayloadCanonicalizer` obtains canonical bytes from the canonicalizer and calls the digest provider on those bytes. The resulting `TaskRequest` separately carries `canonicalization_version`. The digest provider itself computes SHA-256 over the supplied byte string.

M2.9.2 states that `task_digest` must be bound to the canonicalization version. M2.9.3 states that the TaskRevision schema version is composite and that `canonicalization_version` must participate in the digest envelope, rather than relying only on the current Host default.

The current PR01-D digest therefore does not, by itself, demonstrate the later required version binding. A separately stored version property is not equivalent to inclusion in a digest envelope.

Required future resolution (not authorized here):
1. The owning TaskRevision contract must define the exact digest envelope and byte framing, including the version identifier and the exact task payload representation.
2. The owner must define whether the existing PR01-D digest remains a request-payload digest while a distinct version-bound TaskRevision digest is introduced, or whether a separately approved compatibility-breaking revision is required.
3. Golden vectors must cover the envelope, version changes, cross-language parity, and historical verification.
4. Existing digests must not be silently reinterpreted or rewritten.

No envelope format, prefix, field order, delimiter, domain separator or replacement digest formula is invented by this audit.

### D-INT-02 — Version identifier mapping is not closed

**Disposition: OPEN — NAMING / CONTRACT MAPPING REQUIRED**

PR01-D fixes `canonicalization_version=rfc8785/1`. M2.9.3 gives `task-schema/1.0+canonical-json/1` as an example of the composite persisted `schema_version`.

The example does not establish that `canonical-json/1` is an approved alias for `rfc8785/1`. A deterministic mapping is needed between:
- Task Protocol schema version;
- the PR01-D canonicalizer implementation/version identifier;
- the composite TaskRevision schema-version value;
- any version-bound digest envelope identifier.

Until the mapping is approved, implementations must not silently substitute one label for another or assume that the example string is normative.

### D-INT-03 — TaskRequest creation is not durable TaskRevision authority

**Disposition: DESIGN CAPABILITY ONLY — RUNTIME/PERSISTENCE NOT PROVEN**

PR01-D creates an immutable in-memory `TaskRequest`. Its implementation scope explicitly excludes TaskStore, SQLite, EventStore and UoW integration.

M2.9.2/M2.9.3 describe a future immutable `task_revisions` record with `(task_id, request_revision)`, canonical payload, digest and schema-version binding. The reviewed PR01-D code does not persist that record, assign an authoritative request revision, or provide a durable read-side lookup.

Consequently:
- PR01-D's `TaskDigest` is a Host-computed TaskRequest digest value;
- it is not, solely by virtue of PR01-D, proof that an immutable durable TaskRevision exists;
- AUTH-31.5's exact Task Revision authority still depends on the separately designed and later implemented persistence/read-side contract.

No runtime reader or repository capability is credited by this audit.

### D-INT-04 — Evidence digest boundary is consistent

**Disposition: RECONCILED — NO WIDENING**

AUTH-30.5 correctly treats PR01-D as a canonicalization capability, not as a universal Evidence digest rule. It preserves:
- AUTH-24 SHA-256 verification over exact Host-available bytes;
- the distinction between raw Result `payload_digest` and normalized Result `result_digest`;
- separation among Task, Policy, Evidence and Result digest domains;
- the rule that a digest string does not prove byte availability, provenance, trust or safety.

No EvidenceType receives implicit JCS admission from PR01-D. No Evidence bytes, storage, content-ingestion flow, new manifest field or digest equivalence is authorized.

### D-INT-05 — Audit-event JCS version is a separate domain

**Disposition: RECONCILED — KEEP SEPARATE**

M2.9.6 uses `clea-event-jcs-v1` for canonical Audit Event representation and binds it to its event hash profile. This is not the PR01-D TaskRequest canonicalization identifier `rfc8785/1`.

The two contracts have different domain objects and serialization envelopes. They must not be conflated, even if both use RFC 8785-compatible serialization internally.

### D-INT-06 — Historical Evidence Record versioning remains blocked

**Disposition: BLOCKED BY AUTHORITY, NOT SOLVABLE BY PR01-D**

AUTH-31.3.1 explicitly does not infer an Evidence Record format/version from event schema versions, digest fields or the PR01-D canonicalization capability. No positive legacy Evidence Record format/decoder authority is established. PR01-D does not close LV-01 or authorize historical Evidence reinterpretation.

## 4. Integration status matrix

| Area | Result | Evidence / remaining condition |
|---|---|---|
| RFC 8785 canonical byte generation | VERIFIED IN PR01-D SCOPE | Pinned adapter and shared vectors; CI #371 success |
| SHA-256 over PR01-D canonical bytes | VERIFIED IN PR01-D SCOPE | Adapter and fixed digest test |
| TaskRequest carries canonicalization version | VERIFIED IN PR01-D SCOPE | Domain object field |
| TaskRevision version-bound digest envelope | OPEN | M2.9.2/M2.9.3 requirement not implemented or demonstrated |
| Canonicalization identifier to composite schema-version mapping | OPEN | `rfc8785/1` versus illustrative `canonical-json/1` requires authoritative mapping |
| Durable immutable TaskRevision write/read | NOT IMPLEMENTED / NOT PROVEN BY PR01-D | Separate repository/UoW implementation and evidence required |
| Evidence-wide JCS use | NOT APPROVED | AUTH-30.5 expressly prohibits implicit generalization |
| Result raw-payload vs normalized-result digest distinction | RECONCILED | Preserve separate representations and fields |
| Audit Event JCS profile | SEPARATE CONTRACT | `clea-event-jcs-v1`, not TaskRequest `rfc8785/1` |
| Evidence Record historical format/version | BLOCKED | AUTH-31.3.1 owner authority absent |

## 5. Required next work

The next valid step is a bounded **TaskRevision Digest Envelope Contract Reconciliation** under the owning TaskRevision design authority. It must:
1. retrieve and pin the controlling M2.9.2/M2.9.3 digest requirements and any later approved decisions;
2. define the exact envelope and canonicalization-version mapping without changing existing historical digest meaning by implication;
3. decide whether PR01-D's existing digest is retained as a payload digest or superseded only through a separately approved versioned contract;
4. specify immutable revision persistence and read-side proof separately from the in-memory TaskRequest factory;
5. add deterministic cross-language golden vectors only after the contract is approved;
6. preserve separate Task, Policy, Evidence, Result and Audit Event digest domains.

If the owning contract cannot be reconciled from existing approved sources, the affected requirement remains OPEN and requires an explicit owner decision. No denominator, capability or implementation readiness is inferred.

## 6. Non-authorization and safety

This audit does not:
- modify PR01-D implementation, TaskRequestFactory, domain types, schema, migrations, Ports, repositories, EventStore or UoW;
- change any existing digest, canonicalization version, Task Protocol field or historical record;
- introduce a digest envelope formula, domain separator, version alias, new field or migration;
- authorize Evidence content ingestion, byte retention, Evidence Record versioning or legacy decoding;
- establish concrete TaskRevision persistence/read-side runtime capability;
- run tests or CI, activate an Executor, issue credentials, or trigger process execution;
- merge PR #102, close it, or change its Draft state.

`execution_enabled=false`; all Executors remain disabled.

**Final result:** PR01-D canonicalization and its CI are verified within their merged scope. The post-merge integration review identifies an unresolved TaskRevision digest-envelope/version-binding requirement. PR01-E's existing Evidence, owner, historical-format and verification gates remain unchanged.
