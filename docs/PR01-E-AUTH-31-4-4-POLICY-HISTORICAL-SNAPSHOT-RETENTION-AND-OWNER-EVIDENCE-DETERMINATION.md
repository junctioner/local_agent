# PR01-E AUTH-31.4.4 — Policy Historical Snapshot Retention and Owner Evidence Determination

- Workstream: WP01 / PR01-E
- Status: owner evidence not supplied; historical snapshot retention and byte-level verification remain BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parent: AUTH-31.4.1, AUTH-31.4.2, AUTH-31.4.3; AUTH-30.5
- Scope: owner evidence requirements and gate disposition for historical Policy Catalog and Settings snapshots
- Change class: documentation-only governance and evidence determination
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Determination

AUTH-31.4.3 established that the current design describes evaluation-time immutable Catalog/Settings inputs but does not establish a durable historical artifact archive, exact historical retrieval capability, retention/tombstone policy or byte-level recomputation path.

No owner-supplied implementation evidence or retention decision was present in the reviewed repository documents at this closure. This is a finding about the reviewed evidence set; it is not a claim that no such implementation exists outside the repository.

**Decision:**

1. Historical Policy Catalog and Settings byte availability is **NOT DEMONSTRATED**.
2. Byte-level verification of a historical `policy_digest` is **BLOCKED** until all required exact bytes, their provenance, their version/representation and the Host recomputation path are proven.
3. A digest, version label, event payload, package currently installed, current Settings file, backup assertion or owner statement without artifact-level evidence is insufficient.
4. No retention duration, archive format, storage backend, encryption scheme, backup schedule, deletion rule, or implementation owner identity is invented or selected by this document.
5. If an owning team formally declares that exact historical bytes are not retained or cannot be retrieved, the corresponding historical byte-level check is **UNSUPPORTED for that declared scope**. It must not be represented as a pending technical success or silently downgraded to a digest-string check.
6. This determination does not reopen or alter AUTH-31.4.2: all seven Policy Evidence source_type pairs remain rejected; no Evidence registration or evaluation association is admitted.

## 2. Evidence review boundary

The determination is based on the existing design record:

- M2.9.4: PolicyEvaluation and policy event authority, evaluation-time snapshot binding.
- M2.10.10 WP05: package-shipped read-only Policy Catalog; fixed-location Settings Provider; immutable per-evaluation Settings snapshot; digest validation.
- M2.9.2/M2.9.6: append-only Audit Event ledger and immutable Task Revision/transaction design.
- AUTH-30.5: digest syntax, metadata/reference comparison and actual-byte verification are distinct; a digest string does not prove bytes are available.
- AUTH-31.4.1: historical evaluation identity and snapshot binding; historical byte retrieval remains open.
- AUTH-31.4.2: no Policy Evidence producer/source pair or physical association admitted.
- AUTH-31.4.3: no Policy-specific exact read repository or historical Catalog/Settings byte archive/retention contract demonstrated.

The current documents are design contracts. They are not production deployment attestations, artifact inventories, retention reports, ACL inspection results, backup restore tests or adapter integration evidence.

## 3. Owner responsibility model

No individual or team is assigned by name because the reviewed record does not establish the actual organizational ownership. The following are **required functional owner roles**, not claims about existing assignments.

| Functional owner role | Required declaration/evidence | Cannot attest on behalf of |
|---|---|---|
| Host Policy Catalog owner | Catalog release identity, exact historical artifact bytes, schema/semantic version, digest input representation, artifact provenance and lifecycle | Host Settings owner or Evidence verifier |
| Host Settings/security owner | Settings snapshot creation, exact bytes, revision/schema, ACL/security boundary, historical retrieval and deletion lifecycle | Catalog release owner |
| Host storage/operations owner | Artifact storage identity, access controls, integrity controls, backup/restore, retention and deletion/tombstone evidence | Policy semantic correctness |
| Host Policy Evaluation owner | Evaluation-to-Catalog/Settings binding, authoritative event linkage, exact lookup and Host recomputation behavior | Artifact retention unless also accountable for storage |
| Infrastructure/RO-UoW owner | Single-connection/snapshot enlistment and adapter conformance evidence for all authoritative reads | Historical artifact availability |
| Privacy/security reviewer | Data classification, secret/PII exposure, access minimization, retention/deletion risk and approval | Functional correctness or artifact existence |
| Evidence contract owner | Whether any future Evidence check is metadata/reference-only or requires exact bytes; approved source/registration/association contract | Missing storage/owner evidence |

A single person may hold multiple roles only if that person's authority and evidence scope are explicit. No role can self-certify another domain's artifact existence or retention controls by implication.

## 4. Minimum owner evidence package

The following evidence is mandatory before a positive historical byte-availability claim can be accepted. A prose assertion alone is insufficient.

### 4.1 Catalog artifact evidence

The Catalog owner must provide:

1. Exact immutable artifact locator and content bytes for each historical version in the claimed support range.
2. `policy_version`, `catalog_schema_version`, release/build identity and the exact digest algorithm plus byte/canonical representation.
3. Host-generated digest recomputation from the retrieved bytes, with reproducible expected/actual values and test vectors.
4. Proof that the artifact is the exact Catalog used by the referenced evaluation, not merely a later package with the same display version.
5. Retrieval authorization and integrity controls, including behavior for missing, duplicate, corrupt, unsupported and conflicting artifacts.
6. Lifecycle statement covering retention, supersession, backup, restore, deletion, legal/security hold if applicable, and tombstone semantics.
7. A bounded support statement: which historical versions are actually retrievable and which are not.

### 4.2 Settings snapshot evidence

The Settings/security owner must provide:

1. Exact immutable Settings snapshot bytes for each evaluation/version in the claimed support range.
2. Settings schema version, revision, exact snapshot identity and digest input representation.
3. Proof that the snapshot bytes are the values loaded and bound to the historical evaluation, not the current file or a reconstructed approximation.
4. Host-generated digest recomputation from retrieved bytes and reproducible test vectors.
5. ACL/security boundary and access audit evidence for historical retrieval.
6. Lifecycle statement covering retention, backup/restore, deletion, tombstones, revocation and secret/PII handling.
7. A bounded support statement identifying versions whose exact bytes are available and versions that are unavailable.

### 4.3 Evaluation and read-side linkage evidence

The Policy Evaluation and Infrastructure owners must provide:

1. An authoritative exact lookup contract for `evaluation_id` and the corresponding `policy.evaluated@2` event.
2. Deterministic complete-set handling for missing, duplicate, ambiguous, unsupported and conflicting events; never select first/latest.
3. Exact linkage from the event to the Task Revision, Catalog artifact and Settings snapshot identities.
4. Proof that related decision events reference the same `evaluation_id` and are read within the same authoritative ledger boundary.
5. Concrete RO-UoW adapter conformance evidence: one connection, one stable logical snapshot, all authoritative readers enlisted, no out-of-band reads, invalidation detection and full-read retry.
6. Evidence that event/payload digest fields are interpreted under their exact owning schema/version and are not conflated with Evidence, Task or Result digests.

### 4.4 Operations and privacy evidence

The storage/operations and privacy/security owners must provide:

1. Artifact inventory and retrieval test results for the claimed historical support range.
2. Backup and restore test results that retrieve the exact original bytes and reproduce their digest.
3. Access-control and audit evidence demonstrating only approved Host components/operators can retrieve sensitive snapshots.
4. Deletion/tombstone behavior, including the expected verifier result after deletion, expiration or legal hold release.
5. Data classification and secret/PII assessment for Settings content, with approved retention and access purpose.
6. Evidence that logs, projections, diagnostics and error messages do not leak raw Settings, paths, credentials or policy input bytes.
7. Explicit scope limits and known gaps; no blanket “retained indefinitely” statement without supporting evidence.

## 5. Evidence acceptance rules

| Submitted item | Accepted as proof of exact historical bytes? | Reason |
|---|---|---|
| `policy_version` string | NO | Version label is not content |
| `policy_digest` string in event | NO | Recorded binding claim, not the bytes or recomputation |
| Current installed Host package | NO | Does not prove all prior artifacts remain available or exact historical binding |
| Current Settings file | NO | Does not reproduce an earlier immutable per-evaluation snapshot |
| Git tag/release URL without retrievable immutable bytes | NO | Locator alone is not byte availability |
| Backup existence assertion | NO | No exact restore/retrieval proof |
| Owner statement without artifact-level retrieval and digest test | NO | Assertion is not independently verifiable evidence |
| Exact historical artifact bytes plus provenance, retrieval, lifecycle and Host recomputation proof | POTENTIALLY, within declared scope | Still requires review against the owning contract and privacy/security gates |
| Successful RO-UoW test without Catalog/Settings artifact evidence | NO for snapshot bytes | Database snapshot consistency cannot prove external artifact retention |
| Successful artifact retrieval outside the approved Host boundary | NO by itself | Does not prove the Host's authorized retrieval path |

Acceptance is per artifact/version and per declared support range. One successful sample does not prove every historical version is available. Sampling may test controls but cannot replace an exact version inventory when a claim covers all evaluations in a range.

## 6. Retention and deletion decision rules

This closure does not choose a numeric retention duration. The owners must propose and justify one under applicable product, security, privacy, operational and legal requirements.

Until an approved lifecycle contract exists:

- Do not claim indefinite retention.
- Do not assume the Audit Event ledger's no-auto-delete policy applies to package resources or Settings files.
- Do not silently delete, overwrite or mutate a historical snapshot while claiming that its evaluation remains byte-verifiable.
- Do not treat a tombstone, version label, digest or manifest locator as a substitute for bytes.
- If an artifact is deleted, expired, corrupted, inaccessible or outside the declared support range, mark the historical byte check unavailable/unverified.
- A tombstone may establish that an artifact is known to be unavailable; it does not make the bytes available or verify their digest.
- If policy requires deletion of sensitive Settings bytes, the owner must explicitly accept the resulting loss of future byte-level verification for affected evaluations; no verifier may reconstruct them from current settings.
- Backup/replication counts only if restore returns the exact original bytes and preserves the required provenance and access controls.

No data retention, archive, export, backup, replication or deletion implementation is authorized by this document.

## 7. Verification capability tiers

The tiers below clarify the maximum claim supported by the evidence. They do not admit Policy Evidence or allocate Profile/Check IDs.

| Tier | Required facts | Permitted conclusion | Current disposition |
|---|---|---|---|
| T0 — recorded metadata | Exact event and recorded version/digest fields can be read | Historical event recorded these metadata claims | Event contract exists; exact policy reader remains blocked |
| T1 — authoritative reference binding | Exact evaluation, Task Revision and immutable artifact identities resolve consistently | References are internally bound; no byte claim | Not established end-to-end |
| T2 — historical byte availability | Exact Catalog and Settings bytes are retrievable with provenance and lifecycle evidence | Required historical inputs are available | BLOCKED |
| T3 — byte-level recomputation | Host recomputes each applicable digest from exact bytes under approved representation and matches authoritative expected values | Exact snapshot byte/digest consistency for the named evaluation | BLOCKED |
| T4 — Evidence check eligibility | All preceding gates plus approved source/producer, registration trigger, Evidence association/read contract, privacy and per-type check | A separately approved Policy Evidence check may be considered | NOT ADMITTED |

T0/T1 must not be described as byte integrity. T2 is availability, not correctness. T3 is digest consistency, not provenance, safety, policy correctness or authorization. T4 requires independent Evidence admission; no earlier tier implies it.

## 8. Fail-closed result matrix

| Condition | Required disposition |
|---|---|
| Owner not identified or evidence package not submitted | OWNER-EVIDENCE-PENDING; BLOCKED |
| Artifact exists but exact evaluation-to-artifact binding is absent | UNVERIFIABLE |
| Version label exists but bytes cannot be retrieved | HISTORICAL-BYTES-UNAVAILABLE |
| Digest exists but original bytes are absent | DIGEST-ONLY; no byte-level pass |
| Artifact retrieval returns multiple candidates | AMBIGUOUS; do not select first/latest |
| Artifact is missing, deleted, expired, corrupt or unsupported | UNVERIFIABLE; preserve event metadata |
| Restored backup differs from the original expected digest | INTEGRITY-MISMATCH; fail closed |
| Current Catalog/Settings differs from historical snapshot | Do not substitute current state; historical check remains dependent on exact old bytes |
| Historical Settings contains secrets or sensitive data without approved retrieval controls | PRIVACY-GATE-BLOCKED |
| RO-UoW reads cross connections/snapshots or cannot prove complete lookup | READ-SNAPSHOT-UNVERIFIABLE |
| Owner explicitly declares no historical byte retention | UNSUPPORTED for byte-level verification within that declared scope |
| All artifact and read-side evidence passes but Evidence source/association remains rejected | No Policy Evidence admission; stop before T4 |

No missing/unavailable condition is converted into a successful check. No current-policy reevaluation, projection fallback, reconstruction, caller-supplied digest, or heuristic selection is allowed.

## 9. Owner decision record template

The following fields are required for a future owner decision record. They are a documentation checklist, not a request for user input and not a prefilled approval.

| Field | Required content |
|---|---|
| Owner role and accountable authority | Named team/person and scope of authority |
| Artifact type | Catalog or Settings Snapshot |
| Supported historical range | Exact version/revision/build range |
| Artifact locator and immutable identity | Exact retrieval identity |
| Byte representation | Exact serialization/canonicalization and encoding |
| Digest contract | Algorithm, input bytes, expected digest authority |
| Retrieval boundary | Host component, access control and audit |
| Retention/deletion | Approved duration, deletion and tombstone semantics |
| Backup/restore | Restore test and exact digest result |
| Privacy/security | Classification, secret/PII handling and approval |
| Known exclusions | Explicit versions, periods or artifacts not supported |
| Evidence references | Reproducible test output, artifact hashes and review record |
| Decision | RETAINED-AND-VERIFIABLE / METADATA-ONLY / NOT-RETAINED / UNRESOLVED |
| Approval | Required owner and security/privacy approvals |

The status must not be marked RETAINED-AND-VERIFIABLE from a design document alone.

## 10. Explicit non-authorization

This determination does not:

- create an artifact archive, snapshot table, file format, backup, replication or retention service;
- define a numeric retention duration or a universal historical support window;
- define SQL, indexes, Ports, APIs, DTOs, adapters, locators or storage backends;
- add Policy Catalog/Settings bytes, raw parameters, paths, resource contents or credentials to Evidence or Audit Events;
- alter the three-field Evidence registration payload;
- admit any of the seven Policy Evidence source_type pairs;
- create an Evidence registration trigger or evaluation association tuple;
- allocate Evidence format, Profile, Check, verifier or compatibility identifiers;
- claim any owner has supplied evidence or approved retention;
- authorize runtime implementation, tests, migrations, file/network access, Executor activation, PR readiness change or merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 11. Gate result and next dependency

**Current gate: BLOCKED — OWNER EVIDENCE NOT PROVIDED.**

The repository design is insufficient to claim that historical Catalog and Settings bytes are retained and independently retrievable. Until the functional owners provide the evidence package in Sections 3–4 and it passes the acceptance rules in Sections 5–8, historical Policy snapshot byte-level verification is not eligible.

If the owners declare that exact historical bytes are not retained, record the scope as UNSUPPORTED for byte-level verification rather than leaving a misleading implied capability. If only a bounded range is retained, any future claim must be limited to that exact range; evaluations outside it remain unverified.

Even a successful retention determination does not admit Policy Evidence. AUTH-31.4.2's source/producer rejection and missing registration/association contract remain independent gates.

---

Documentation-only owner evidence and retention determination. No runtime or merge authorization is granted.
