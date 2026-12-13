# PR01-E AUTH-31.4.5 — Policy Evidence Historical Verification Readiness Consolidation

- Workstream: WP01 / PR01-E
- Status: CONSOLIDATED — historical Policy Evidence verification NOT READY / BLOCKED
- Date: 2026-12-12
- Target: PR #102 Draft branch
- Parents: AUTH-31.4.1 through AUTH-31.4.4; AUTH-30.2, AUTH-30.3, AUTH-30.4, AUTH-30.5, AUTH-30.6
- Scope: unified gate matrix and readiness disposition for task-evaluation-scoped Policy Evidence
- Change class: documentation-only consolidation; no new semantic approval
- Safety: `execution_enabled=false`; all Executors remain disabled

## 1. Executive determination

AUTH-31.4.1 through AUTH-31.4.4 establish a coherent **historical policy evaluation semantic model**, but do not establish an admissible Policy Evidence producer, registration trigger, physical association, exact policy read-side, or retrievable historical Catalog/Settings bytes.

**Final readiness disposition: NOT READY / BLOCKED.**

This is not a statement that Host policy evaluation itself is unavailable. The Host-authored policy evaluation event and its semantic bindings are defined. The blocked subject is the separate capability to register and later verify a Policy Evidence record against an exact historical evaluation and its historical inputs.

The following decisions remain binding:

1. The exact historical evaluation authority is the Host-generated opaque `evaluation_id` and exact Host-authored `policy.evaluated@2` event.
2. Its `task_id + request_revision` envelope binds it to one immutable Task Revision; the request digest must agree with the Host Task Revision digest under the owning contract.
3. `policy.denied@2` and `policy.candidate_eligible@2` are decision references to that same evaluation, not separate evaluations or Evidence records.
4. Historical verification must not rerun current policy, substitute current Catalog/Settings, or infer omitted historical fields.
5. All seven Evidence `source_type` values remain rejected for EvidenceType `policy`. No producer/source pair, registration trigger, Evidence association tuple, or event-to-manifest mapping is admitted.
6. The existing `evidence.registered@1` payload remains exactly `evidence_type`, `source_type`, `evidence_digest`; Evidence remains metadata-only with `storage_ref=NULL`.
7. No Evidence manifest/physical row fields, Evidence format version, Profile ID, Check ID, verifier ID or compatibility ID are allocated.

This consolidation does not promote any blocked gate by inference.

## 2. Consolidated gate matrix

| Gate | Established fact | Remaining evidence/contract | Final status |
|---|---|---|---|
| Evaluation identity | Host `evaluation_id` and exact `policy.evaluated@2` | Exact Evidence-facing lookup and uniqueness proof | SEMANTICS CLOSED; READ BLOCKED |
| Task/revision binding | Exact `task_id + request_revision`; immutable Task Revision and Task digest | Policy-verifier reader enlisted in one proven snapshot | DESIGN CLOSED; ADAPTER PROOF BLOCKED |
| Decision event consistency | Denied/eligible events refer to same `evaluation_id`; owning payload fields must agree | Policy-specific complete joined read and conflict handling | SEMANTICS CLOSED; READ BLOCKED |
| Policy snapshot binding | Exact evaluation binds policy identity/version and conditional digest | Exact historical Catalog and Settings bytes | SEMANTICS CLOSED; BYTES BLOCKED |
| Policy source/producer | Existing matrix has seven source types | Owner-backed producer provenance, registration trigger and explicit matrix revision | REJECTED / NOT ADMITTED |
| Evidence association | No physical tuple or event-to-manifest mapping admitted | Owner-approved association contract and exact cardinality/read semantics | NOT ADMITTED |
| Policy Evaluation reader | Audit event write contract exists | Exact lookup, candidate-set boundary, duplicate/ambiguity semantics and reader API/Port | BLOCKED |
| Physical uniqueness | Semantic evaluation ID uniqueness is stated | Physical/index/query proof or complete authoritative uniqueness scan | NOT PROVEN |
| RO-UoW consistency | Generic one-connection, one-stable-snapshot architecture contract | Concrete adapter conformance and Policy reader enlistment proof | CONTRACT EXISTS; RUNTIME PROOF BLOCKED |
| Audit ledger read | Append-only event/transaction design and generic complete-scan requirements | Actual adapter proof for captured head, sequence, transaction membership and hash profile | DESIGN CONTRACT; RUNTIME PROOF BLOCKED |
| Catalog retention | Versioned package resource used during evaluation | Historical immutable artifact inventory, exact retrieval, provenance, lifecycle and recomputation | BLOCKED |
| Settings retention | Immutable per-evaluation settings snapshot | Historical immutable bytes, exact retrieval, ACL, lifecycle and recomputation | BLOCKED |
| Digest verification | Domain-specific digest fields are distinct | Exact historical bytes and exact algorithm/representation for recomputation | BLOCKED |
| Resource/parameter byte checks | Event carries only minimal redacted metadata/digests | Owner-approved source-byte retention and privacy boundary, if such a check is required | NOT ESTABLISHED |
| Privacy/security | Policy event redaction boundary exists | Historical Settings access, secret/PII classification, retention and deletion approval | BLOCKED |
| Profile/Check definition | Candidate semantic predicates PL-SEM-1..3 exist | All preceding gates plus separate approval of executable checks/statuses | NOT ALLOCATED |
| Evidence verification readiness | No source, registration or association admission | Complete approval package and runtime evidence | NOT READY |

## 3. Evidence source matrix — unchanged rejection

The seven existing Evidence `source_type` values remain rejected for EvidenceType `policy`:

| source_type | Disposition | Reason |
|---|---|---|
| `native_host` | REJECT / NOT ADMITTED | Host event authority does not itself define an Evidence producer/registration contract |
| `native_extension` | REJECT / NOT ADMITTED | Extension is not the authoritative Host policy evaluator |
| `chatgpt_dom` | REJECT / NOT ADMITTED | DOM content is not Host-authored evaluation authority |
| `filesystem` | REJECT / NOT ADMITTED | A file source alone does not establish Host evaluation provenance or registration |
| `process_supervisor` | REJECT / NOT ADMITTED | Process observation is not a Policy Evaluation producer |
| `imported` | REJECT / NOT ADMITTED | Imported claims do not establish Host origin or historical authority |
| `other` | REJECT / NOT ADMITTED | Unspecified provenance cannot establish an approved producer |

No exception is inferred from the Launch Evidence special case. In particular, `native_host` is not admitted merely because the PolicyEvaluator is Host-owned.

Any future positive admission requires a separate owner-backed producer/registration contract and an explicit revision of the approved AUTH-30.2 matrix. It cannot be introduced by this consolidation.

## 4. Authoritative historical evaluation model

### 4.1 Identity and Task Revision

A task-evaluation-scoped candidate must resolve one exact Host evaluation:

- Host-generated opaque `evaluation_id`;
- exact Host-authored `policy.evaluated@2` event;
- exact event envelope `task_id + request_revision`;
- immutable Task Revision identified by that pair;
- `request_digest` matching the Task Revision's authoritative `task_digest`;
- exact policy identity/version and conditional snapshot digest as defined by the event's owning schema.

Policy ID, version label, digest, reason code, decision, timestamp, task projection or current policy result cannot independently identify the historical evaluation.

### 4.2 Decision events

Where the relevant event exists, `policy.denied@2` or `policy.candidate_eligible@2` must refer to the same `evaluation_id` and agree on fields required by their exact schema. Candidate eligibility is not authorization, permission to execute, or proof that execution occurred.

No event is joined by timestamp proximity, sequence adjacency alone, matching policy name or caller-supplied metadata.

### 4.3 Historical compatibility

Historical v1 policy events are interpreted only under their exact retained v1 validator and semantics. They are not upgraded in place, filled with v2 conditional fields, or treated as if they carried v2 snapshot bindings.

For a v2 event, a conditional field omitted because the source fact was unavailable remains omitted. No placeholder or inferred value is supplied.

Historical verification never reruns current policy to reconstruct an old outcome.

## 5. Read-side and snapshot requirements

### 5.1 Exact authoritative lookup

A future verifier must have a Policy Evaluation read contract that proves the complete candidate set for an exact `evaluation_id`, including missing, duplicate, ambiguous, unsupported and conflicting cases. The event schema's semantic uniqueness statement does not itself prove an implemented lookup or physical unique index over JSON payload fields.

No API, Port, repository, SQL, table, index, cursor or DTO is created here.

### 5.2 One stable read snapshot

The generic RO-UoW architecture contract is the minimum boundary:

1. one verification attempt;
2. one RO-UoW and one Infrastructure-owned read connection;
3. one stable logical database snapshot;
4. all authoritative readers enlisted in that snapshot;
5. no out-of-band reads, independent connections, projection fallback or cross-snapshot caches;
6. invalidation discards the entire read set; any retry starts a new UoW and repeats all reads.

The policy-specific reader and adapter conformance are not proven. The generic contract must not be represented as a completed runtime integration.

### 5.3 Historical Catalog and Settings bytes

A version label or digest is not the historical bytes. The current package and current Settings file are not substitutes for the exact inputs used in a prior evaluation.

A byte-level `policy_digest` verification requires:

- exact immutable historical Catalog bytes and provenance;
- exact immutable historical Settings snapshot bytes and provenance;
- exact evaluation-to-artifact binding;
- exact digest algorithm, encoding, canonical representation and included-field boundary;
- Host-side recomputation from the retrieved bytes;
- approved retention, deletion/tombstone, backup/restore, ACL and privacy controls.

AUTH-31.4.4 defines the owner evidence package and acceptance rules. No owner evidence has been established by the reviewed repository record.

### 5.4 Digest domains remain separate

`request_digest`, `policy_digest`, `policy_binding_digest`, `resource_digest`, `effective_parameters_digest`, Evidence `content_digest/evidence_digest`, and Result digests are separate domain values. Equality, substitution or inference across these domains is prohibited unless the exact owning contract explicitly defines the relation.

A digest-only record may support only an approved metadata/reference claim. It does not prove source bytes are retained, retrievable or recomputable.

## 6. Historical condition disposition

| Condition | Required disposition | May it pass a byte-level historical check? |
|---|---|---|
| Exact event and Task Revision resolve; exact Catalog and Settings bytes resolve and recompute | Evaluate only under separately approved contract | Potentially, for the exact supported evaluation and inputs |
| Catalog bytes unavailable/deleted/expired/corrupt | HISTORICAL-CATALOG-BYTES-UNAVAILABLE; no current substitution | NO |
| Settings bytes unavailable/deleted/expired/corrupt | HISTORICAL-SETTINGS-BYTES-UNAVAILABLE; no current substitution | NO |
| Digest or version label only | DIGEST-ONLY / SNAPSHOT-IDENTITY-INCOMPLETE | NO |
| Multiple evaluation/artifact candidates | DUPLICATE / AMBIGUOUS; never choose first/latest | NO |
| Event and decision event disagree on evaluation identity | CROSS-EVENT-CONFLICT | NO |
| Event scan incomplete or snapshot invalidated | INCOMPLETE-READ / SNAPSHOT-INVALIDATED; discard all reads | NO |
| Projection or current policy result only | PROJECTION-ONLY / CURRENT-ONLY | NO |
| Owner has not supplied evidence | OWNER-EVIDENCE-PENDING; BLOCKED | NO |
| Owner explicitly declares historical bytes not retained | UNSUPPORTED for declared scope | NO; permanently unsupported for that scope absent a separately approved new retention regime |
| Historical bytes available but privacy/access gate fails | PRIVACY-GATE-BLOCKED | NO |

An inability to complete a read is not valid absence. An unavailable artifact is not a mismatch. A mismatch may be called definitive only where the exact owning predicate defines that outcome.

## 7. Verification capability tiers

These tiers describe evidence strength, not an authorization ladder. Passing one tier does not automatically admit the next.

| Tier | Meaning | Current status |
|---|---|---|
| T0 — recorded metadata | Read the historical event's recorded metadata claims | Event schema defined; policy-specific exact read not established |
| T1 — authoritative reference binding | Resolve exact evaluation, Task Revision and immutable artifact identities | Not established end-to-end |
| T2 — historical byte availability | Retrieve exact historical Catalog and Settings bytes with provenance/lifecycle | BLOCKED |
| T3 — byte-level recomputation | Host recomputes exact historical digest(s) from retrieved bytes | BLOCKED |
| T4 — Evidence check eligibility | Source/producer, registration, association, privacy, read-side and per-type check all approved | NOT ADMITTED |

T0 is not content integrity. T1 is not byte availability. T2 is not digest correctness. T3 is not proof of policy correctness, authorization or execution. T4 requires separate Evidence admission.

## 8. Owner evidence and exit criteria

The following evidence must be supplied by accountable functional owners, not inferred from design prose:

| Owner role | Required exit evidence |
|---|---|
| Policy Catalog owner | Exact historical artifact inventory/bytes, version/schema, provenance, digest representation, retrieval tests and lifecycle |
| Settings/security owner | Exact immutable historical Settings bytes, revision/schema, evaluation binding, ACL, privacy and lifecycle |
| Storage/operations owner | Artifact retrieval, integrity, backup/restore, retention/deletion/tombstone tests |
| Policy Evaluation owner | Exact evaluation lookup and event linkage; Host recomputation behavior |
| Infrastructure/RO-UoW owner | Concrete one-connection/one-snapshot adapter proof, full reader enlistment and invalidation/retry proof |
| Privacy/security reviewer | Data classification, secrets/PII, access minimization, retention/deletion approval |
| Evidence contract owner | Producer identity, registration trigger, source matrix revision, association/cardinality/read contract and per-type check proposal |

Exit criteria are conjunctive, not alternatives:

1. Owner identities and authority scopes are explicit.
2. Exact historical Catalog and Settings support ranges are enumerated; every claimed version has retrievable immutable bytes and provenance.
3. Backup/restore returns exact bytes and reproduces the approved digest.
4. Evaluation-to-artifact binding is authoritative and deterministic.
5. Policy Evaluation exact lookup and duplicate/conflict handling are contractually defined.
6. Concrete RO-UoW adapter proof covers every authoritative reader in one snapshot.
7. Retention, deletion, tombstone and privacy/security rules are approved.
8. Host digest recomputation uses exact historical bytes and exact owning representation.
9. A separate producer/registration contract and AUTH-30.2 matrix revision explicitly admit a source pair, if positive admission is desired.
10. A separate physical/semantic association contract explicitly approves the Evidence-to-evaluation link and exact read semantics.
11. Only after those gates close may a separate approval allocate and define a Profile/Check and its verification status semantics.

If owners declare that historical bytes are not retained, the declared scope is UNSUPPORTED for byte-level verification. A future system may introduce a separately approved retention regime for future evaluations, but it cannot retroactively make unavailable historical bytes verifiable.

## 9. Explicit non-authorization

This consolidation does not:

- admit any Policy Evidence source_type or producer;
- create an Evidence registration trigger, event-to-manifest mapping or physical association tuple;
- change the three-field `evidence.registered@1` payload or `storage_ref=NULL`;
- add Evidence manifest fields or physical schema columns/indexes/triggers/migrations;
- define or implement a Policy Evaluation read API, repository, SQL, Port, DTO or adapter;
- archive or persist historical Catalog/Settings bytes or raw resource/parameter inputs;
- define numeric retention duration, archive technology, backup schedule or deletion implementation;
- allocate Evidence format version, Profile ID, Check ID, verifier ID, ReasonCode or compatibility identifier;
- authorize runtime implementation, tests, migrations, filesystem/network access, Executor activation, PR readiness change or merge.

`execution_enabled=false`; all Executors remain disabled. PR #102 remains Open, Draft and unmerged.

## 10. Final readiness decision

**Policy Evidence historical verification: NOT READY / BLOCKED.**

- Semantic evaluation authority and binding: CLOSED AT DESIGN LEVEL.
- Producer/source admission: CLOSED AS REJECTED.
- Evidence association: NOT ADMITTED.
- Exact policy read-side and uniqueness proof: BLOCKED.
- Policy-specific same-snapshot adapter proof: BLOCKED.
- Historical Catalog/Settings retention and byte availability: NOT DEMONSTRATED.
- Byte-level digest recomputation: BLOCKED.
- Privacy/retention owner approval: NOT DEMONSTRATED.
- Profile/Check allocation: NONE.

The only safe conclusion supported by the reviewed documents is that Host policy evaluation facts have defined semantics and event representation. The documents do not establish that those facts can currently be registered as Policy Evidence and later independently verified against complete historical inputs.

This consolidation is a readiness boundary, not an implementation authorization or merge recommendation.

---

Documentation-only consolidation of AUTH-31.4.1 through AUTH-31.4.4. No gate is promoted by inference.
