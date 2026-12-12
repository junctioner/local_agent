# PR01-E AUTH-28.7 — Mock Evidence Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: recommended owner decisions recorded; per-type profile and source/association admission remain closed
- Date: 2026-12-11
- Target: PR #102 draft branch
- EvidenceType: mock
- Scope: Mock Evidence meaning, Host Mock producer provenance, simulation identity, generator/scenario metadata, isolation from real execution, association, digest and retention
- Decision policy: the project owner directed that subsequent design questions use recommended values without stopping for manual confirmation; this packet records the recommended B option for each decision
- Implementation: documentation only; implementation is not authorized
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose

AUTH-28.7 defines the candidate verification requirements for EvidenceType mock and records the conservative recommended decisions.

The key distinction is between (a) a Mock Result, which is a Result object produced by the existing Mock Result path, and (b) Mock Evidence, which is a separate Evidence object with its own EvidenceType, Evidence source_type, identity, association and verification lifecycle. Mock Result rules do not automatically authorize Mock Evidence source/association tuples or make a Mock Evidence record verified.

This packet is a design-only decision record. It does not admit a source_type pair, authorize an association tuple, define a generator registry, assign a verification profile, or change runtime behavior.

## 2. Normative baseline

1. **AUTH-24:** Evidence remains metadata-only; evidence.storage_ref=NULL; no binary Evidence or content ingestion. evidence.registered@1 payload remains exactly evidence_type, source_type, evidence_digest. Mock Evidence metadata is retained for 30 days after its associated task reaches terminal state, then becomes eligible for cleanup review. Eligibility is not automatic deletion; audit/reference constraints may block cleanup.
2. **AUTH-25:** No generic association wildcard. Owning event/domain contracts determine required, optional and forbidden task/attempt/Result associations. A supplied attempt or Result must resolve and satisfy same-task constraints. Mock Result task-scoped/no-attempt semantics do not authorize all Mock Evidence tuples. Unapproved tuples fail closed.
3. **AUTH-26:** Initial Evidence verification status is unverified; verified requires every approved per-type check to pass on authoritative inputs; failed requires a definitive check failure; missing/unavailable/ambiguous prerequisites remain unverified; not_applicable requires explicit per-type approval; revalidation is versioned and append-only.
4. **AUTH-27:** Mock Evidence candidate dimensions include Mock metadata shape, Host Mock producer provenance, scenario/generator consistency only against an approved authoritative registry, real-execution isolation, and digest limits. Required inputs include Mock producer identity, scenario catalog, generator/version registry, immutable simulation record, allowed task association and Mock-only invariants. These were requirements to resolve, not active checks.
5. **M2.7.3:** Mock Result semantics are mock_only=true, execution_enabled=false, execution_verified=false; no real execution_attempt is created; Mock Result is task-scoped and execution_attempt_id must be omitted. Result verification can validate its selected Result profile but must not set execution_verified=true. UI must identify it as a simulated result, not execution success.
6. **M2.7.3 evidence taxonomy:** Mock Evidence is described by mock_only marker, simulated scenario and generator version; it only indicates that a simulation process produced a simulated result. This descriptive taxonomy does not itself define a schema or source/association allowlist.
7. **M2.7.3 trust model:** The approved Host Mock harness may be authoritative for the fact that it recorded a simulation. External files, caller labels, DOM content and self-asserted mock markers are not proof of Host Mock provenance. Mock, imported and real execution results must never share one success meaning.
8. Existing Evidence source_type enum remains separate from EvidenceType: native_host, firefox_extension, user_interaction, executor_observation, imported, mock, chatgpt_dom. The current matrix does not establish a general mock Evidence source pair. In particular, Result.source_type=mock does not grant Evidence source_type=mock or any other pair.
9. No new EvidenceType/source_type value, event, payload field, ReasonCode, schema, manifest field, DDL, migration, storage, verifier or runtime behavior is authorized here.

## 3. Domain separation: Mock Result versus Mock Evidence

### 3.1 Mock Result

A Mock Result is a Result-domain object:
- source_type=mock;
- task-scoped;
- mock_only=true;
- execution_verified=false;
- execution_enabled=false;
- execution_attempt_id is absent;
- no real execution attempt is created;
- Result receipt/normalization/verification events retain their own Result semantics;
- a passing Result profile does not change the Mock-only invariant or prove real execution.

The Result.source_type value mock is not an Evidence.source_type value and does not create an EvidenceCatalog permission.

### 3.2 Mock Evidence

Mock Evidence is a separate Evidence-domain object:
- it has its own evidence_id, evidence_type=mock and Evidence source_type;
- any metadata must describe a simulation, not claim real execution;
- the Host Mock producer provenance must be established by an approved Host-owned contract, not a caller-supplied label;
- its association tuple must be independently authorized by an owning Evidence/domain contract;
- its verification status is independent of any related Mock Result verification projection;
- its metadata retention follows the approved 30-day-after-terminal-task rule and subsequent cleanup review.

### 3.3 Non-inference invariants

The following must remain distinct:
- Mock simulation recorded != real execution launched.
- Mock Result verified != Evidence verified.
- Result.source_type=mock != Evidence.source_type=mock.
- mock_only=true != proof that an approved Host Mock harness generated the record.
- scenario/generator labels != authoritative registry membership.
- digest consistency != producer provenance or simulation truth.
- task association != authorization or execution permission.
- successful simulation != task execution success or external-world fact.

No transition may remove the Mock marker or reinterpret Mock evidence as real execution evidence.

## 4. Candidate Mock Evidence verification dimensions (not yet executable)

| Dimension | Candidate question | Authoritative input required | Prohibited inference |
|---|---|---|---|
| Type and metadata shape | Does the record explicitly represent Mock Evidence and carry only approved metadata? | Future exact Mock Evidence contract | A marker alone does not prove provenance |
| Producer provenance | Did the approved Host Mock harness record this simulation? | Host-authored immutable simulation record and exact producer contract | Caller, DOM, imported file or external self-label cannot establish Host provenance |
| Scenario identity | Is the scenario identifier/version known to the Host? | Approved immutable scenario catalog/registry | Free-form scenario name is not registry membership |
| Generator identity | Is the generator and version registered and permitted for this Mock record? | Approved generator/version registry and immutable record | Generator name/version supplied by caller is not proof |
| Simulation record integrity | Does the record resolve to the Host-created simulation fact? | Host-owned record identity and event mapping | A Result row or event envelope does not automatically create an Evidence association |
| Association | Does the Evidence association obey an explicitly approved Mock Evidence tuple? | Owning Evidence/domain contract and Host Task/Attempt/Result records | Mock Result no-attempt rule cannot be copied to Evidence |
| Mock-only isolation | Can any field or projection imply real execution? | Explicit invariants in the owning contract | No execution attempt, execution verification or task success may be inferred |
| Digest | Is the Evidence metadata digest consistent with its authorized representation? | Exact digest contract; actual bytes for byte-level verification | Digest does not establish source, simulation truth or real execution |
| Status | Have all approved Mock Evidence checks passed? | Future versioned Mock-specific profile and authoritative inputs | Mock Result verification does not set Evidence status |

## 5. Producer authority and registry boundary

A future Mock Evidence contract may treat a Host-authored record from the approved Mock harness as evidence that the Host Mock path recorded a simulation. It must specify the exact producer identity and event/record contract.

The following are non-authoritative by themselves:
- Evidence.source_type=mock supplied by an untrusted caller;
- a mock_only boolean or label supplied in a task/result payload;
- scenario name, generator name or version copied from an external file;
- ChatGPT/Firefox DOM, screenshots, transcripts or UI claims;
- imported records and their claimed original provenance;
- a digest supplied by the producer without Host recomputation/authoritative binding.

No scenario catalog or generator/version registry is currently approved by this packet. If such a registry is absent, unavailable, ambiguous or does not contain the requested identity, a future check must not silently accept the label. It must remain unverified unless an approved definitive mismatch rule applies.

This packet does not define a registry schema, registry identifier, generator allowlist, version policy, cryptographic signature, attestation mechanism or producer key.

## 6. Association and source admission

### 6.1 Association

AUTH-25's effective matrix says Mock Result is task-scoped/no-attempt, but this does not authorize all Mock Evidence tuples. For Mock Evidence:
- task_id permission remains governed by the owning Evidence/domain contract;
- execution_attempt_id has no general permission and must not be inferred from Mock Result semantics;
- result_id has no general permission and must not be inferred from a related Mock Result;
- any supplied references must resolve and obey same-task constraints where the owning contract permits them;
- event-envelope associations do not automatically populate Evidence manifest associations;
- unapproved tuples remain rejected.

### 6.2 Source admission

The existing seven Evidence source_type values remain unchanged. No general mock Evidence source pair is approved by AUTH-24/25. Therefore:
- source_type=mock is not admitted merely because evidence_type=mock;
- source_type=native_host is not automatically admitted merely because the Mock harness is Host-managed;
- executor_observation, imported, firefox_extension, user_interaction and chatgpt_dom do not gain permission;
- each future pair requires a source-backed producer contract and explicit matrix approval.

### 6.3 Conflict and immutability

A conflicting Mock Evidence record must not overwrite the original record or silently change its scenario, generator identity, task association, source or digest. Conflict handling may use only existing owning contracts and admitted event/ReasonCode mappings. This packet adds none.

## 7. Mock-only isolation rules

The following boundaries are binding for all future Mock Evidence design and tests:

1. A Mock record never establishes a real execution attempt.
2. A Mock record never establishes execution_verified=true.
3. A Mock Result remains mock_only=true, execution_enabled=false and execution_verified=false even when its Result-specific profile passes.
4. A Mock Evidence verification result must not change task state to RUNNING, SUCCEEDED, FAILED or any real execution terminal state.
5. No authorization or credential state is inferred from a Mock record.
6. No imported or caller-provided record can be promoted to Host Mock provenance by changing source labels or recomputing a digest.
7. A Mock record cannot be converted to real execution evidence by deleting mock_only, rewriting a database field, importing JSON or copying content.
8. The UI and exports, if later designed, must retain explicit simulated/mock wording and must not display simulation as execution success.

These are semantic guardrails, not permission to add fields, UI changes, event payloads or runtime logic in AUTH-28.7.

## 8. Digest and content boundaries

Evidence remains metadata-only under AUTH-24:
- evidence.storage_ref remains NULL;
- no binary Evidence, copied simulation output, Base64 attachment, temporary file, remote fetch or caller path is authorized;
- evidence.registered@1 retains exactly evidence_type, source_type and evidence_digest;
- a digest string alone does not establish Mock producer provenance or simulation correctness;
- byte-level digest verification requires the actual bytes to be available to Host and Host to recompute the digest under an approved contract;
- Result payload digests and Evidence digests are distinct and must not be treated as interchangeable.

No Mock output content, prompt, task body, sensitive path, credential or arbitrary generated artifact is introduced into Evidence by this design.

## 9. Retention boundary

AUTH-24's approved Mock Evidence metadata retention is:
- retain for 30 days after the associated task reaches a terminal state;
- after that period, the metadata becomes eligible for cleanup review;
- expiry/eligibility does not trigger automatic deletion;
- audit history remains append-only;
- references, audit requirements or other live dependencies may block cleanup.

This is a metadata retention rule, not a permission to retain Mock binary output. It also does not define behavior for taskless Mock Evidence; taskless/global association remains unapproved and fail-closed.

## 10. Recommended decisions recorded automatically

Per the project owner's instruction, the recommended B option is recorded for every decision below. These decisions settle design direction only and do not bypass the open gates in §12.

### A28.7-01 — Meaning of EvidenceType mock

- **A:** Treat Mock Evidence as a generic label for any record whose source_type says mock.
- **B (recommended; recorded):** Define it narrowly as metadata Evidence describing a simulation recorded by the approved Host Mock harness, without treating the record as a real execution observation.
- **C:** Treat Mock Evidence as a container for full simulated output content.

**Recorded selection: B.**

### A28.7-02 — Producer provenance

- **A:** Accept caller-supplied mock_only, scenario and generator labels as sufficient provenance.
- **B (recommended; recorded):** Require a Host-authored immutable simulation record from an explicitly approved Mock producer contract; external labels, DOM and imported claims are not authoritative.
- **C:** Require a cryptographic signature/attestation system before any Mock Evidence can be considered.

**Recorded selection: B.** No signature/attestation system or key infrastructure is introduced.

### A28.7-03 — Scenario and generator identity

- **A:** Accept arbitrary scenario and generator/version strings as descriptive metadata.
- **B (recommended; recorded):** Validate scenario and generator/version only against an authoritative registry if a separate registry contract is approved and available; until then these checks are unresolved and cannot pass by label alone.
- **C:** Create and approve a new scenario/generator registry as part of AUTH-28.7.

**Recorded selection: B.** No registry schema or catalog is created here.

### A28.7-04 — Association semantics

- **A:** Copy Mock Result's task-scoped/no-attempt association rules to Mock Evidence.
- **B (recommended; recorded):** Keep Mock Evidence associations independent. Require an exact owning Evidence/domain tuple; no attempt/Result inheritance or propagation; unapproved tuples fail closed.
- **C:** Permit task-only Mock Evidence and forbid all attempt/Result references as a new universal rule.

**Recorded selection: B.**

### A28.7-05 — Evidence source admission

- **A:** Automatically allow source_type=mock whenever evidence_type=mock.
- **B (recommended; recorded):** Keep all Mock Evidence source pairs closed until each pair has an approved producer contract and explicit EvidenceCatalog matrix entry; Result.source_type=mock grants no Evidence permission.
- **C:** Automatically allow source_type=native_host because the Mock harness is Host-managed.

**Recorded selection: B.**

### A28.7-06 — Mock-only isolation and status

- **A:** Permit a verified Mock Evidence record to contribute to real execution completion or task success.
- **B (recommended; recorded):** Preserve permanent separation: Mock Evidence/Mock Result cannot create an execution attempt, execution verification or real task-success fact; Evidence status remains its own projection.
- **C:** Allow Mock Result verification to mark related Mock Evidence verified automatically, while keeping task execution disabled.

**Recorded selection: B.**

### A28.7-07 — Digest and content

- **A:** Allow simulated output bytes to be embedded in Mock Evidence for content verification.
- **B (recommended; recorded):** Preserve metadata-only Evidence; no output bytes, Base64, binary storage or copied Result content. Digest consistency is not provenance or simulation truth; byte-level verification requires Host-held bytes and recomputation under an approved contract.
- **C:** Allow transient in-memory content verification without persistent Evidence storage.

**Recorded selection: B.**

### A28.7-08 — Profile, status, fixtures and retention

- **A:** Assign a shared Evidence profile and permit not_applicable for Mock by default.
- **B (recommended; recorded):** Assign no profile/check ID/version now. Initial status remains unverified; verified/failed follow AUTH-26 only after exact Mock checks are approved; not_applicable requires separate explicit approval. Retain metadata for 30 days after task terminal state, then cleanup review eligibility, not automatic deletion. Require positive, negative and boundary fixtures before implementation.
- **C:** Reuse Mock Result verification profile and status for Mock Evidence.

**Recorded selection: B.**

## 11. Required fixtures after contract closure

Before any future implementation proposal, every approved source/event/association/profile combination requires positive, negative and boundary fixtures under AUTH-24 A24-12. Candidate fixtures include:

1. Host-authored simulation record from an explicitly approved Mock producer; exact source pair and association tuple are approved.
2. Caller-supplied mock_only=true without a Host Mock record.
3. Imported file, DOM or screenshot claiming Mock provenance.
4. Unknown/unregistered scenario identifier and version.
5. Unknown/unregistered generator identity or version.
6. Registry unavailable, stale or ambiguous; ensure no pass by label alone.
7. Mock Result exists with task_id and no execution_attempt_id; attempted propagation to Mock Evidence association.
8. Mock Evidence with a supplied attempt or Result reference but no owning tuple approval.
9. Cross-task attempt/Result reference; missing referenced object; task inferred from attempt only.
10. Each of the seven Evidence source_type values paired with evidence_type=mock; all remain rejected until separately admitted.
11. Result.source_type=mock paired with an unrelated Evidence.source_type; ensure no trust inheritance.
12. Mock Result verification passes while execution_verified remains false and Mock Evidence status remains independently evaluated.
13. Attempt to create execution_attempt, mark execution started, or project task success from a Mock record.
14. Attempt to remove mock_only, rewrite the source label, import JSON or alter storage to promote Mock to real execution evidence.
15. Evidence digest matches metadata but provenance is absent; bytes unavailable; Host recomputation available versus unavailable.
16. Attempt to store output bytes, Base64, copied Result payload, temporary file or remote content in Evidence.
17. Task terminal time plus 30-day retention boundary; cleanup review eligibility without automatic deletion.
18. Task not terminal, taskless association, audit/reference dependency, or live reference blocks cleanup.
19. Duplicate/conflicting Mock Evidence identity with different scenario, generator version, source, digest or association; no last-write-wins.
20. Missing/unavailable/ambiguous authoritative input versus a definitive mismatch, distinguishing unverified from failed.

Fixture IDs, expected event mappings, profile/check identifiers and exact status transition records are not assigned here.

## 12. Open gates

The following remain unresolved and are not implicitly approved by the recorded B decisions:

- Exact Mock Evidence metadata contract and authoritative Host Mock producer/event mapping.
- EvidenceType mock × Evidence source_type admission matrix and per-pair producer contract.
- Exact task/attempt/Result association tuple and event-to-manifest mapping.
- Scenario catalog and generator/version registry existence, ownership, versioning and lifecycle.
- Exact metadata digest definition and any approved byte-level verification predicate.
- Mock-specific verification profile/check IDs, versions, authoritative inputs and definitive failure semantics.
- Exact event/ReasonCode mapping where an owning contract requires it; no new ReasonCode is created.
- Positive, negative and boundary fixtures for every approved combination.
- Taskless Mock Evidence remains unapproved; no retention clock can be inferred without an authorized task association.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 13. Approval record and limits

The project owner instructed that subsequent design questions use recommended values without manual confirmation. Accordingly, A28.7-01 through A28.7-08 are recorded as option B in §14.

These recorded choices settle only the design directions described in §10. They do not:
- admit any Evidence source_type pair;
- authorize task/attempt/Result association tuples;
- create a scenario or generator registry;
- assign a profile/check ID/version;
- define a new event, payload field, ReasonCode, Schema, Manifest, DDL or migration;
- authorize binary/content storage, verifier implementation or runtime behavior;
- change Mock Result contracts or enable real execution.

All open gates in §12 remain in force. PR #102 must remain Draft, Open and unmerged.

## 14. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A28.7-01 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-02 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-03 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-04 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-05 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-06 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-07 | B | Approved by standing instruction to use recommended values without manual confirmation. |
| A28.7-08 | B | Approved by standing instruction to use recommended values without manual confirmation. |

---

Documentation-only decision packet. No code, tests, event catalog, payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migrations, Evidence storage, verifier, export behavior, UI or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged.
