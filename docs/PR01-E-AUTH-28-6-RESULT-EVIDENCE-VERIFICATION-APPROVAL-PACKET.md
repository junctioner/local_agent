# PR01-E AUTH-28.6 — Result Evidence Verification Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: owner decisions A28.6-01 through A28.6-08 approved as B; no per-type profile or checks assigned
- Date: 2026-12-11
- Target: PR #102 draft branch
- EvidenceType: result
- Scope: Result reference semantics, Result/Evidence domain separation, lifecycle and association, digest relationship, provenance, content checks and verification status
- Implementation: documentation only; implementation is not authorized
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose

AUTH-28.6 turns AUTH-27's candidate requirements for EvidenceType result into an owner-decision packet.

The central unresolved question is what a result Evidence record means. It could describe a reference to an existing Result, a manifest about that Result, or the Result content itself. These are distinct contracts and must not be conflated. This packet requests owner decisions without assigning a profile, approving a source_type pair or association tuple, or authorizing content-bearing Evidence.

## 2. Normative baseline

1. **AUTH-24:** Evidence remains metadata-only; evidence.storage_ref=NULL; no binary Evidence store or ingestion. evidence.registered@1 payload remains exactly evidence_type, source_type, evidence_digest. Result Evidence metadata retention is coordinated with the associated Result lifecycle; the Result retention duration itself remains unresolved.
2. **AUTH-25:** Unapproved EvidenceType × source_type × association tuples fail closed. A supplied Result must exist and belong to the same task as the Evidence association. Event-envelope associations and Evidence-manifest associations remain independent unless an owning contract explicitly maps them. No wildcard or inferred association is allowed.
3. **AUTH-26:** Initial Evidence verification status is unverified; verified requires every approved per-type check to pass on authoritative inputs; failed requires a definitive check failure; missing/unavailable/ambiguous prerequisites remain unverified; not_applicable requires explicit per-type approval; revalidation is versioned and append-only.
4. **AUTH-27:** EvidenceType result must receive its own explicit meaning, inputs, checks, status semantics and fixtures. WP07 Result profiles/checks are not assigned to EvidenceType result.
5. **WP07 Result v2:** Result is an independent Host-managed object. It has a Host-generated result_id, required existing task_id, conditional execution_attempt_id, Result source_type, result_kind, payload_json, Host-computed payload_digest, and immutable payload semantics. Result receipt, normalization and verification are separate facts. Result verification success means only that its selected Result profile passed; it does not establish source trust, execution truth or task success.
6. **WP07 Evidence:** Evidence is a separate source record that may explain or verify a Result or lifecycle fact. Its result_id is an applicable reference, not a copied Result payload. WP07 does not store binary Evidence and keeps evidence.storage_ref NULL.
7. No new EvidenceType/source_type value, event, payload field, ReasonCode, schema, manifest field, DDL, migration, storage, verifier or runtime behavior is authorized here.

## 3. Domain separation: Result versus EvidenceType result

### 3.1 Result object (WP07 domain)

A Result is the Host-managed object with its own identity, task binding, source classification, kind, payload, digest, normalization and Result verification lifecycle.

WP07 Result source_type values are:
- host_internal
- mock
- executor_observation
- imported
- unknown

These are Result.source_type values. They are not Evidence source_type values, event-envelope source, or actor types.

WP07 source constraints include:
- task_id is required and must identify an existing Host Task.
- mock Results have no attempt and remain mock_only=true, execution_verified=false.
- executor_observation Results require an existing same-task attempt, but WP07 defines no production writer and keeps execution_verified=false.
- Other listed Result sources may omit attempt; if supplied, it must exist and belong to the same task.
- Extension/ChatGPT DOM cannot directly create a Host-authoritative Result; imported/unknown claims are not upgraded to Host observations by schema or digest success.

### 3.2 Evidence object

Evidence has its own evidence_id, EvidenceType, Evidence source_type, digest and optional task/attempt/Result references. It does not become the Result object merely because evidence_type=result.

Evidence source_type remains the distinct seven-value existing enum: native_host, firefox_extension, user_interaction, executor_observation, imported, mock, chatgpt_dom. AUTH-24's effective EvidenceCatalog admission matrix currently rejects every result × source_type pair. No pair is admitted by this packet.

### 3.3 Three candidate meanings requiring a decision

| Candidate meaning | What the Evidence record represents | What a check could establish | What it cannot establish |
|---|---|---|---|
| Reference-only | A metadata record pointing to one existing Result | The Result exists and permitted associations match | Result payload validity, Result profile success, provenance or execution truth |
| Manifest/reference verification | A metadata manifest about that Result, including only already-authorized identity/digest relationships | The manifest's approved metadata agrees with authoritative Result metadata | Result content correctness or independent source trust |
| Content-bearing verification | Evidence contains or independently carries Result content and validates it | Only content predicates expressly defined by a separate content contract | Not available under the current metadata-only boundary; no bytes/storage are authorized |

These meanings cannot be silently combined. The owner must choose the intended scope before exact checks or a profile can be specified.

## 4. Authoritative Result lifecycle facts

WP07 defines the Result lifecycle as distinct stages:

- Receipt creates an immutable Result row, records result.received@2, and initializes Result verification projection as unverified.
- Normalization reads the immutable Result, applies its fixed Result kind/schema normalizer, computes JCS result_digest, records result.normalized@2, and leaves verification state unverified.
- Result verification evaluates a selected Result-specific profile and records either result.verification_passed@2 or result.verification_failed@2; the Result projection becomes verified or rejected.
- Result verification state is not Evidence verification state. The two projections and their event histories are separate.
- Result payloads and Evidence records are immutable; conflict does not overwrite an existing Result/Evidence object.
- Result and Evidence retention are separate lifecycle decisions. Result Evidence metadata retention coordinates with its associated Result; Result duration remains unresolved.

The four Result v2 events are result.received@2, result.normalized@2, result.verification_passed@2 and result.verification_failed@2. The M2.7.3 catalog names the logical result events without version suffix; WP07 specifies v2 for current writes. AUTH-28.6 does not change those event contracts.

## 5. Candidate Evidence verification dimensions (not approved)

| Dimension | Candidate question | Required authority/input | Prohibited inference |
|---|---|---|---|
| Evidence meaning | Does this EvidenceType record a reference, a manifest or content? | Owner-approved exact per-type contract | The label result does not define its own semantics |
| Result reference integrity | Does the supplied result_id resolve to one existing immutable Result? | Host Result repository / authoritative Result identity | A caller-supplied ID or DOM claim is not proof of existence |
| Association integrity | Does the Result belong to the same task as the Evidence association, and are supplied attempts valid? | Authoritative Result/task/attempt records plus explicit owning tuple | No cross-task Result reference; no task inference from attempt-only |
| Manifest/digest relationship | Does a specifically approved Evidence digest refer to the correct authoritative Result representation? | Exact digest definition and authoritative Result digest field | payload_digest, result_digest and Evidence content_digest are not interchangeable |
| Result lifecycle | Is the referenced Result available in an eligible lifecycle state? | Approved Result lifecycle/retention contract | Existence does not prove it is retained indefinitely or immutable forever |
| Result verification relationship | Does an Evidence check observe a Result verification event/projection, or require a specific state? | Explicitly approved event/projection mapping | Result verified does not automatically make Evidence verified |
| Provenance | Who created the Result and who created the Evidence record? | Separate Result.source_type and Evidence.source_type authorities | One source classification does not authenticate the other |
| Content/schema | Is actual Result content checked by the Evidence profile? | A separate approved content contract and actual authorized content availability | WP07 Result profiles are not Evidence profiles |
| Status | Have all checks of the future Evidence-specific profile passed? | Versioned EvidenceType result profile and authoritative inputs | Result projection cannot directly set Evidence projection |

## 6. Digest semantics must remain distinct

WP07 distinguishes:
- payload_digest: Host-computed SHA-256 of the actual received UTF-8 Result payload bytes.
- result_digest: digest of the normalized Result representation using the approved JCS canonicalization.
- Evidence content_digest / registration evidence_digest: Evidence metadata digest under the Evidence contract.

They are not interchangeable by name or presumed byte representation. A future EvidenceType result check must name exactly which digest is compared, what bytes/representation it covers, and which authority computes it.

Under the current metadata-only Evidence boundary:
- no Result body bytes are duplicated into Evidence;
- no binary Evidence attachment, Base64 payload, hidden temporary file, remote fetch or caller path is authorized;
- a digest string alone is not byte-level verification;
- no evidence.digest_verified@1 fact or verified status may be claimed without actual bytes available to Host and Host recomputation;
- a Result's existing Host-computed digest may be read as an authoritative Result metadata fact only if a future Evidence contract explicitly names that field and its meaning. This does not mean Evidence independently reverified the underlying bytes.

The Result JSON 1 MiB limit is a Result payload limit. It must not be copied as an Evidence byte limit or content allowance.

## 7. Association and source admission boundaries

### 7.1 Result association

AUTH-25 A25-04 requires any Result reference to resolve to the corresponding Result and belong to the same task. A supplied attempt must exist and belong to that same task. The complete per-EvidenceType association tuple remains governed by the owning Evidence/domain contract.

The WP07 statement that Evidence may reference a Result does not create a general result Evidence permission. The event envelope's result_id does not automatically populate or authorize the Evidence manifest's result_id.

### 7.2 Current effective admission

AUTH-24's current EvidenceCatalog matrix rejects all seven Evidence source types for EvidenceType result. Therefore:
- no result + native_host pair is admitted;
- no result + imported pair is admitted;
- no other source pair is admitted;
- Result.source_type values do not substitute for Evidence.source_type;
- source admission requires a separately approved matrix revision with a source-backed producer contract.

### 7.3 Conflict and immutability

WP07 says conflicting Result/Evidence records are preserved; no last-write-wins. Same identifier with differing digest/task/source/attempt must not overwrite the original. A conflict fact may be recorded only under existing owning event contracts and exact admitted ReasonCodes. AUTH-28.6 does not add a conflict payload field, event, or ReasonCode.

## 8. Owner decisions requested

Each decision below is independent. Select A, B or C for each. Recommendations are conservative and are not effective until approved.

### A28.6-01 — Meaning of EvidenceType result
- **A:** Define it as reference-only Evidence: it records a reference to one existing Result and verifies only that reference and its approved association.
- **B (recommended):** Define the initial design scope as reference-only. Manifest-level checks or content checks require a separate future owner-approved extension; do not blend those meanings into this scope.
- **C:** Define it as a manifest about a Result and require both reference integrity and approved Result metadata/digest relationships in the initial scope.

### A28.6-02 — Result reference cardinality and association
- **A:** Allow one Evidence record to reference multiple Results or infer Result association from an event envelope.
- **B (recommended):** Consider only one explicitly supplied result_id reference per Evidence candidate; accept it only if the exact owning Evidence/domain contract authorizes the tuple, the Result exists, and task ownership matches. Do not infer or propagate associations. Until a tuple is approved, reject it.
- **C:** Permit task-only Result Evidence without a result_id, even where the Evidence meaning is a Result reference.

### A28.6-03 — Result lifecycle eligibility
- **A:** Any Result row that resolves is eligible, regardless of its lifecycle/retention state.
- **B (recommended):** Require an explicit owning Result lifecycle rule to define eligible states and retention/reference behavior. Until that rule is available, lifecycle eligibility is unresolved; do not infer deletion, expiry or permanent availability.
- **C:** Only Results whose Result verification projection is verified are eligible for reference.

### A28.6-04 — Digest relationship
- **A:** Compare Evidence content_digest directly with Result payload_digest by default.
- **B (recommended):** Do not assume equivalence. A future check must name the exact Result digest field, representation, algorithm and comparison predicate. Metadata equality may be checked only if expressly approved; byte-level digest verification still requires actual bytes and Host recomputation.
- **C:** Always compare Evidence content_digest with Result result_digest (normalized JCS digest).

### A28.6-05 — Result verification status relationship
- **A:** If the referenced Result is verified, mark the EvidenceType result record verified.
- **B (recommended):** Keep Result and Evidence verification independent. A Result verification event/projection may be an input only if a future Evidence-specific profile explicitly names the exact authoritative fact and predicate; it never automatically sets Evidence status.
- **C:** Require the Result to be verified as a mandatory precondition for any EvidenceType result verification, while still maintaining a separate Evidence status.

### A28.6-06 — Provenance and source trust
- **A:** Inherit Evidence trust from the referenced Result.source_type and Result verification state.
- **B (recommended):** Keep Result.source_type and Evidence.source_type distinct. Neither source label nor Result verification automatically authenticates the Evidence producer. Evidence source admission remains closed until its own source pair and producer contract are approved.
- **C:** Treat any Result row stored by Host as sufficient proof that the Evidence source is native_host.

### A28.6-07 — Content-bearing checks and storage
- **A:** Allow EvidenceType result to copy Result payload content into Evidence metadata or attachments for content verification.
- **B (recommended):** Keep the existing metadata-only boundary: no copied Result body, binary Evidence, Base64 workaround or storage_ref. Any future content-bearing verification requires a separate storage/content/privacy design and approval.
- **C:** Allow in-memory Result content checks in the Evidence profile without persistence, while retaining metadata-only storage.

### A28.6-08 — Profile, status and fixtures
- **A:** Assign evidence_v1 or a WP07 Result profile to EvidenceType result now.
- **B (recommended):** Assign no profile/check ID/version now. After the meaning and authoritative inputs are closed, separately approve exact Evidence-specific checks, unavailable-input/status behavior and positive/negative/boundary fixtures. Initial status remains unverified; only definitive mismatch may be failed; not_applicable requires explicit approval.
- **C:** Reuse WP07's Result checks as Evidence checks but maintain separate status projections.

## 9. Recommended decision posture

Recommend **B for A28.6-01 through A28.6-08**.

This keeps the initial EvidenceType result scope narrow and explicit, avoids mixing Result object verification with Evidence verification, prevents digest fields with different semantics from being treated as interchangeable, preserves same-task association and source fail-closed rules, and retains the metadata-only boundary.

These recommendations do not admit a source_type pair, approve an association tuple, assign a profile, define a digest predicate, authorize Result lifecycle states, or change Result/Evidence storage or runtime behavior.

## 10. Required fixtures after contract closure

Before any future implementation proposal, every approved source/event/association/profile combination requires positive, negative and boundary fixtures under AUTH-24 A24-12. Candidate cases include:

1. Existing Result referenced by Evidence under an explicitly approved same-task tuple.
2. Missing Result; malformed Result ID; Result reference to a different task.
3. Supplied attempt missing, nonexistent or belonging to another task.
4. Result event envelope contains result_id, but Evidence manifest tuple is not approved.
5. Multiple Result references where the future contract permits only one.
6. Result available versus unavailable/expired/cleanup candidate; lifecycle state unresolved until an owning contract exists.
7. Result payload_digest versus result_digest versus Evidence content_digest: equal strings with different representation; mismatches; missing digest; unavailable bytes.
8. Caller-supplied digest versus Host-authoritative Result digest.
9. Result projection verified, rejected, unverified or unavailable while Evidence status remains independently evaluated.
10. Result.source_type and Evidence.source_type intentionally differ; attempted source trust inheritance.
11. EvidenceType result paired with each currently rejected Evidence source_type; all must remain rejected until matrix approval.
12. Attempt to copy Result body into Evidence, use Base64, hidden temporary file, remote fetch or caller path.
13. Result JSON size at and above its 1 MiB limit, confirming that this Result limit is not applied as an Evidence attachment limit.
14. Same Evidence/Result identity with conflicting digest or association; original facts preserved, no last-write-wins.
15. Missing/unavailable/ambiguous authoritative inputs versus a definitive mismatch, to distinguish unverified from failed.
16. Attempt to assign WP07 Result profiles/checks or evidence_v1 without a separate EvidenceType-specific approval.

Fixture IDs, expected status transitions, event mappings and check identifiers are not assigned here; they depend on owner-approved contracts.

## 11. Open gates

The following remain mandatory and unresolved after this packet, regardless of the selected options:

- Exact semantic scope of EvidenceType result and whether later manifest/content extensions are required.
- EvidenceType result × Evidence source_type admission matrix and authoritative Evidence producer contract.
- Exact Evidence-manifest association tuple/cardinality and owning event/domain mapping.
- Result lifecycle eligibility, retention and reference behavior.
- Exact digest field/representation/algorithm and metadata-versus-byte predicate.
- Any mapping from Result verification facts into an Evidence-specific check.
- Exact Evidence-specific profile/check IDs, versions, authoritative inputs and status semantics.
- ReasonCode/event mapping only where an exact owning contract requires it; no ReasonCode is invented.
- Positive, negative and boundary fixtures for every approved combination.
- WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

## 12. Approval record

Owner decisions A28.6-01 through A28.6-08 were explicitly approved as option B. The decision register in §13 records the approved selections. Approval is limited by §12.1; all open gates in §11 remain in force.

### 12.1 Approval limits

Approval of this packet's options settles only the corresponding design direction. It does not admit a source_type pair or association tuple, assign a profile, define digest equivalence, approve lifecycle states, add content/storage, alter event payload/schema/manifest/ReasonCode/DDL/migration, or authorize runtime behavior.

All gates in §11 remain in force. PR #102 must remain Draft, Open and unmerged.

## 13. Owner decision register

| Decision | Owner selection | Notes |
|---|---|---|
| A28.6-01 | B | Owner approved recommended reference-only initial scope; manifest/content extensions require separate approval. |
| A28.6-02 | B | Owner approved one explicit Result reference candidate; exact owning tuple, existence and same-task checks required; no inference/propagation; unapproved tuple rejected. |
| A28.6-03 | B | Owner approved requiring an explicit Result lifecycle rule; eligibility remains unresolved until that rule exists. |
| A28.6-04 | B | Owner approved no assumed digest equivalence; exact field, representation, algorithm and predicate require separate approval. |
| A28.6-05 | B | Owner approved independent Result and Evidence verification; no automatic status inheritance. |
| A28.6-06 | B | Owner approved distinct Result.source_type and Evidence.source_type; no inherited source trust; Evidence admission remains closed. |
| A28.6-07 | B | Owner approved metadata-only boundary; no copied Result body, binary/Base64 Evidence or storage_ref. |
| A28.6-08 | B | Owner approved no profile/check ID/version now; future Evidence-specific checks, status behavior and fixtures require separate approval. |

---

Documentation-only approval packet. No code, tests, event catalog, payloads, enums, ReasonCodes, Schema JSON, Manifest, Registry, SQLite DDL, migrations, Evidence storage, verifier, export behavior or runtime behavior is changed. No historical assets are inspected. No process is launched, no Executor is activated, and no production credential is issued or consumed. execution_enabled=false; all executors remain disabled. PR #102 remains Draft, Open and unmerged.
