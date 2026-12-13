# PR01-E AUTH-30.5 — Digest, Content Availability and Privacy Boundary Closure Approval Packet

- Workstream: WP01 / PR01-E Schema Registry and Manifest
- Status: conservative design decisions recorded; no digest profile, content ingestion, source admission or runtime behavior authorized
- Date: 2026-12-11
- Target: PR #102 draft branch
- Inputs: AUTH-24 through AUTH-30.4; WP07 Result v2 contract; merged PR01-D RFC 8785/JCS implementation baseline
- Decision policy: the project owner's standing instruction applies; recommended conservative values are recorded without manual confirmation
- Safety: execution_enabled=false; all executors remain disabled

## 1. Purpose and outcome

AUTH-30.5 closes the design boundary for digest meaning, exact byte availability, canonical representation, metadata-only checks and privacy/content handling across the eight EvidenceTypes.

The principal outcome is that **a digest string is not proof that bytes were received, recomputed, preserved, trusted or safe**. Every digest comparison must identify the exact object, bytes or metadata representation, algorithm, canonicalization/version where applicable, expected-digest authority and comparison predicate. Different domain digests remain different even when their strings happen to match.

Current Evidence remains metadata-only:
- evidence.storage_ref remains NULL;
- evidence.registered@1 payload remains exactly evidence_type, source_type and evidence_digest;
- no binary Evidence, copied Result payload, Base64 workaround, arbitrary path, remote fetch or hidden temporary-file storage is introduced;
- no general Evidence byte limit or media-type allowlist is inferred;
- no content parser, scanner, malware verdict, redaction, secret detector, archive extractor or content rejection behavior is authorized.

AUTH-24 already defines a specific digest fact contract: evidence.digest_verified@1 records algorithm=sha256, expected_digest and actual_digest. It also requires Host to compute from actual bytes and prohibits that event/verified status when only a digest string exists and bytes are unavailable. AUTH-30.5 preserves that contract; it does not make the currently unavailable Evidence bytes available or admit any source pair.

## 2. Normative boundaries

The following constraints remain binding:

1. Evidence is metadata-only and storage_ref=NULL.
2. evidence.registered@1 keeps its exact three-field payload: evidence_type, source_type, evidence_digest.
3. evidence_digest, content_digest, task revision digest, policy snapshot digest, Result payload_digest, Result result_digest and externally supplied original digests are separate semantic objects.
4. AUTH-24's evidence.digest_verified@1 contract is SHA-256 with expected_digest and actual_digest, computed/compared against actual bytes available to Host. Digest-only syntax checks are not byte verification.
5. No byte-level digest check passes without the exact bytes being available to Host under an approved owning flow and Host recomputation.
6. The merged PR01-D RFC 8785/JCS implementation is a canonicalization capability, not a blanket declaration that every Evidence digest covers JCS bytes. JCS applies only where the owning object contract explicitly defines canonical JSON as the digest input and names its version/representation.
7. WP07 Result payload 1 MiB limit applies only to raw Result JSON UTF-8 payload bytes. It is not an Evidence attachment limit.
8. No per-type Evidence byte ceiling, media-type allowlist, charset, encoding or text/binary admission is defined by AUTH-24.
9. Caller-supplied digest, byte_length, MIME type, path, source label or canonicalization label is not Host authority.
10. A digest match proves only the exact byte/digest consistency predicate that was approved. It does not prove origin, signer identity, provenance, safety, truth, authorization, execution or task success.
11. Source provenance and verification status remain independent.
12. Missing, unavailable, unsupported, stale or ambiguous inputs remain unverified; they are not converted into a successful check or a definitive failure by assumption.
13. No new event, payload field, manifest field, enum, ReasonCode, schema, DDL, migration, parser, storage mechanism or runtime behavior is introduced.

## 3. Digest taxonomy — no implicit equivalence

| Digest concept | Domain object / representation | Authority and permitted interpretation |
|---|---|---|
| Evidence registration evidence_digest | Existing Evidence registration metadata | Its exact input object, byte representation and semantic purpose remain governed by the Evidence contract. The field name alone does not establish that Evidence content bytes exist. |
| Evidence content_digest | Candidate Evidence content digest terminology in the catalog/manifest design | Host-computed only from actual bytes received under an approved flow. It is not interchangeable with evidence_digest unless an exact owning contract explicitly binds them. |
| Task request-revision digest | Exact immutable task revision | Host-authoritative only when read from the exact task revision record. It does not establish Evidence byte verification and cannot be replaced by caller task_digest. |
| Policy snapshot digest | Exact immutable policy/catalog snapshot | Host-authoritative only when bound to the exact policy evaluation and snapshot version. It is not a request, Evidence or Result digest. |
| Result payload_digest | Raw received Result payload UTF-8 bytes | Host-computed SHA-256 under WP07 Result v2. It describes the raw payload representation, not normalized Result content. |
| Result result_digest | Normalized Result representation | Host-computed using the approved JCS normalization/canonicalization contract. It is not equal by definition to payload_digest or Evidence digest. |
| External/original digest | Value claimed by an external producer/imported object | Untrusted claim until compared with exact bytes under an approved flow. A syntactically valid string is not a verified digest. |
| Runtime/Mock/Authorization-related digest | Any domain-specific record or artifact | No digest input/representation is inferred. A future exact owning contract must define it before any comparison is meaningful. |

### 3.1 String equality is not semantic equivalence

Two digest strings being equal does not prove that they cover:
- the same object;
- the same byte sequence;
- the same UTF-8 encoding or canonical JSON representation;
- the same normalization stage;
- the same algorithm or digest version;
- the same trust boundary or producer.

A comparison is not approved merely because both fields are named digest, content_digest, result_digest or evidence_digest. The exact field pair, representation and predicate must be explicitly named by a future per-type check contract.

### 3.2 Digest syntax versus digest verification

- **Syntax validation:** checks only whether a supplied value conforms to a separately specified textual shape. It does not establish that the digest was computed, that bytes exist, or that it matches anything.
- **Metadata/reference comparison:** compares authoritative metadata values only where a future check explicitly identifies the fields and semantics. It does not establish byte-level integrity.
- **Byte-level verification:** requires exact bytes available to Host, Host recomputation using the approved algorithm and representation, an authoritative expected digest and an approved comparison predicate.
- **Provenance verification:** is a separate trust question. A successful byte-level digest check does not answer it.

AUTH-24's existing evidence.digest_verified@1 is reserved for its defined SHA-256 actual-byte consistency fact. It must not be emitted for syntax-only checks, two caller-supplied strings, two metadata fields without the required bytes, or an assumed digest equivalence.

## 4. Canonicalization and algorithm boundary

### 4.1 RFC 8785 / JCS

The merged PR01-D implementation establishes a project capability for RFC 8785 JSON Canonicalization Scheme and cross-language digest consistency. It does not automatically make JCS the representation for every EvidenceType.

JCS may be used only when all of the following are true:
1. The exact domain object is JSON and its owning contract defines the canonical JSON representation as the digest input.
2. The applicable RFC 8785/JCS version and implementation contract are identified.
3. The exact serialization boundary is known, including which fields are included/excluded and the relevant schema/version.
4. The Host computes the digest from the authoritative object, not from caller-provided canonical bytes or a claimed digest.
5. The check is approved for that EvidenceType and source/use case.

No generic “canonicalize all Evidence metadata” rule is introduced. The Evidence registration payload itself is not automatically the digest input for evidence_digest. No new JCS version field or manifest field is added.

### 4.2 Existing algorithm facts

- AUTH-24's evidence.digest_verified@1 contract names SHA-256 for actual-byte digest consistency.
- WP07 Result v2 distinguishes SHA-256 payload_digest over raw Result UTF-8 bytes from result_digest over the normalized JCS representation.
- These existing facts remain scoped to their owning objects and contracts.
- No new algorithm, algorithm negotiation, fallback algorithm, digest upgrade, migration or cross-domain equivalence rule is approved.

### 4.3 Unsupported or unknown representation

If algorithm, encoding, canonicalization version, schema version, included fields or normalization stage is unknown or unsupported, the check remains unverified. The verifier must not guess, silently normalize differently, choose a fallback or compare unlike representations.

## 5. Exact byte availability and content boundary

### 5.1 Availability classes

| Availability state | What is known | Permitted conclusion |
|---|---|---|
| Metadata-only digest string | A value was supplied or recorded | Syntax may be checked only under an exact syntax contract; no byte verification. |
| Authoritative metadata digest | A Host domain record contains a digest | The metadata fact may be referenced where authorized; it does not prove Evidence bytes were available or independently recomputed. |
| Exact bytes available to Host under an approved owning flow | Host can access the exact byte sequence at the point defined by that flow | A future approved byte-level check may recompute; no persistence or storage permission follows. |
| Bytes unavailable, deleted or outside the Host boundary | Host cannot access the exact byte sequence | Remain unverified; do not reconstruct from a path, URL, caller claim or external service. |
| Bytes partially available, truncated, transformed or representation-ambiguous | The checked bytes may not be the exact expected object | No byte-level pass; remain unverified until exact representation is defined. |
| Unsupported format/schema/version | Bytes may exist, but no approved interpretation exists | Do not parse using an invented validator; remain unverified. |

The current Evidence contract authorizes no binary Evidence ingestion or persistent content storage. A future transient byte-processing flow is not approved merely because it might avoid persistence; it requires a separate owning transport/content/privacy contract and owner approval.

### 5.2 No implicit content availability

The following do not establish that exact bytes are available to Host:
- a digest string, byte_length, filename, path or media_type;
- an Evidence manifest or evidence_id;
- a Result reference or Result digest;
- a DOM node, screenshot, transcript or Extension capture;
- an Executor-reported output path, size or checksum;
- an imported archive's embedded manifest;
- a URL or remote locator;
- an event that reports completion without a contract exposing the exact bytes.

No arbitrary path reads, remote fetch, URL dereference, temporary file, hidden cache, Base64 encoding or copying of another domain object's payload may be used to bypass the boundary.

### 5.3 No inferred size or media policy

- No numeric maximum byte count is approved for any EvidenceType.
- The Result JSON 1 MiB ceiling is not transferable to Evidence or arbitrary files.
- General event payload limits are not file-size limits.
- byte_length is not itself a limit.
- No media type, MIME wildcard, charset, encoding, binary/text classification or file extension is admitted by this packet.
- A future content contract must separately define exact format/version, media/encoding rules, size limits, transport, storage and cleanup behavior.

## 6. Privacy, secrets and content handling

### 6.1 Data minimization

Evidence metadata must remain limited to already authorized metadata. This packet does not approve storing request bodies, policy documents, authorization transcripts, credential material, runtime output, Result payloads, Mock fixtures or imported file contents inside Evidence.

Do not duplicate content from an authoritative domain object into Evidence simply to make verification easier. Prefer the existing authorized reference when the owning contract permits one; otherwise the missing content/association capability remains unresolved.

### 6.2 Secrets and sensitive material

- Authorization credential secrets, bearer tokens, private keys, passwords, session cookies and equivalent secret material are excluded.
- Non-secret credential lifecycle facts may be considered only under the exact Host-owned authorization contract.
- Runtime output may contain secrets or personal data; no output capture, summary schema, filtering or export is authorized by this packet.
- Imported content may contain secrets or personal data; no import parser, scanner, redactor or content retention is authorized.
- Caller-supplied labels such as “redacted”, “safe”, “sanitized” or “secret-free” are not proof that content handling occurred.
- No new secret detector, redaction algorithm, DLP rule, malware scanner or content safety verdict is created.

### 6.3 No implied scanning, redaction or rejection

This packet does not authorize:
- content scanning or malware verdicts;
- archive extraction or recursive traversal;
- macro, script or executable-content interpretation;
- remote resource resolution;
- content normalization beyond an exact existing owning contract;
- redaction, tokenization, secret scrubbing or DLP processing;
- content rejection, quarantine or deletion based on an invented validator;
- logging or exporting raw content for diagnostics.

A future content-handling proposal must specify the exact data classes, purpose, byte boundary, access controls, retention, audit semantics, failure behavior and owner approval. It cannot be smuggled in as a digest check.

## 7. Per-EvidenceType digest and content disposition

### 7.1 request

- Authoritative object: exact immutable Host task revision and its Host-computed revision digest.
- Digest use: reference to the exact revision digest may be considered only within the request revision contract. It is not automatically evidence_digest or content_digest.
- Byte-level check: not currently authorized; actual request bytes are not assumed available to the Evidence verifier. A Host-recorded revision digest alone remains metadata.
- Schema/protocol validation: only the existing Host-authored validation fact for the exact revision and approved protocol/schema version may be referenced. This packet does not create a parser or re-run validation.
- Caller task_digest, request body in DOM, screenshots, transcript and imported content are not authoritative.
- Missing bytes, unknown canonicalization/schema version or ambiguous revision remains unverified.
- No request body copy, raw request retention or new size/media rule is authorized.

### 7.2 policy

- Authoritative object: exact Host policy evaluation bound to its immutable policy/catalog snapshot.
- Digest use: policy snapshot digest may be referenced only if the Host evaluation record binds the exact snapshot and representation. It is not Evidence digest by default.
- Byte-level check: no policy document bytes are assumed available to the Evidence verifier. Re-evaluating current policy is not a substitute for the historical snapshot.
- Caller policy name/version/digest, allow/deny, reason and resource-scope claims are not authoritative.
- Missing historical snapshot, unavailable evaluation or unknown representation remains unverified.
- No policy document copy, parser or new content schema is authorized.

### 7.3 authorization

- Authoritative object: exact Host-owned workflow/challenge/confirmation and non-secret credential lifecycle facts.
- Digest use: no generic authorization digest input is defined. Secret credentials must never be hashed into Evidence as a workaround or copied into metadata.
- Byte-level check: authorization workflow facts are state/record semantics, not presumed content blobs.
- Extension UI, DOM, screenshot, transcript, caller assertion and imported history cannot establish authorization truth.
- Missing or ambiguous stage/challenge/credential lifecycle fact remains unverified; stages cannot be inferred from one another.
- No credential material, authorization transcript or user secret is stored or scanned.

### 7.4 launch

- Authoritative object: the exact Host-authored execution.start_failed@1 record under the existing contract.
- Digest use: no generic launch digest is defined or needed by this packet.
- Byte-level check: not applicable to the currently admitted launch failure fact; no process output or executable bytes are Evidence content.
- Only launch + native_host + execution.start_failed@1 remains admitted. No broader launch source/event is admitted.
- Caller/Extension/Executor PID, path, error or checksum claims do not replace the Host event.
- No binary launch artifact, executable inspection or process dump is authorized.

### 7.5 runtime

- Authoritative object: individually named Host runtime-observation record under an exact event contract, only after explicit event-to-Evidence mapping.
- Digest use: no universal runtime output digest, summary digest or process digest is defined. Each future event contract would have to name the exact object and representation.
- Byte-level check: raw output bytes/text are not currently authorized as Evidence content. Executor-reported checksum or output path is not a Host-recomputed digest.
- Progress, completion, exit, stop, task success and Result success remain distinct.
- No output capture, output-summary schema, content retention, secret filtering, redaction, scanner or digest profile is authorized.
- Missing or ambiguous observation remains unverified.

### 7.6 result

- EvidenceType result remains reference-only.
- Result payload_digest is SHA-256 over raw Result payload UTF-8 bytes; result_digest is over the normalized JCS Result representation. Neither is interchangeable with Evidence digest.
- A future Evidence check may reference a specific Result digest field only if it names the exact field, representation, owning version and metadata predicate. This packet approves no such comparison.
- A Result's Host-computed digest is an authoritative Result metadata fact, not proof that Evidence independently recomputed bytes.
- No Result payload bytes are copied into Evidence; no Base64, binary attachment, temporary file, remote fetch or caller path.
- Result JSON's 1 MiB limit is not an Evidence limit.
- Result verification and Evidence verification remain independent; Result verification cannot set Evidence status.

### 7.7 mock

- Authoritative object: exact Host-authored immutable simulation record under an approved Host Mock producer contract, which remains a prerequisite and is not admitted by this packet.
- Digest use: no generic Mock Evidence digest representation or scenario/generator digest is defined.
- Byte-level check: no Mock fixture, generated output or simulation payload is admitted as Evidence content.
- Scenario and generator identity may be checked only against a separately approved authoritative registry; no such registry is created here.
- Caller mock_only flag, scenario/generator labels and matching digest strings do not prove Host Mock provenance.
- Mock remains isolated from real execution, authorization, execution verification and real task success.

### 7.8 import

- Authoritative object: a future exact Host import receipt fact may prove only that the Host receipt boundary received an item under its approved contract. The receipt producer/transport contract remains unresolved and no source pair is admitted.
- External original digest: untrusted source claim; syntax does not establish byte verification.
- Host-recomputed digest: possible only if exact imported bytes are actually available under a separately approved import flow, with an explicit algorithm, representation, expected-digest authority and predicate. No such flow is authorized here.
- A matching Host digest proves only byte consistency; it does not authenticate original source, author, signature, path, truth or safety.
- External signature/certificate trust requires a separate approved trust-root, chain, revocation, timestamp, algorithm and signer policy. None is created here.
- No arbitrary parser, archive extraction, remote fetch, scanner, malware verdict, redaction, rejection, persistent imported content or binary Evidence storage.
- Import metadata retention remains 90 days after import followed by cleanup review eligibility, not automatic deletion; references may block cleanup.

## 8. Existing event and status semantics

AUTH-24's existing event contract remains unchanged:

- evidence.digest_verified@1: algorithm=sha256, expected_digest and actual_digest; represents an actual-byte digest consistency fact.
- A digest-only item with bytes unavailable cannot produce evidence.digest_verified@1.
- No new payload field, event version, reason code or status is added.
- The existing event contract does not independently admit any source_type pair or association tuple.
- The event must not be emitted merely because two metadata strings match.

Verification status remains governed by AUTH-26:
- initial status: unverified;
- verified: only after every check in a later approved per-type profile passes on authoritative inputs;
- failed: only after a definitive failure under an approved predicate;
- missing/unavailable/ambiguous/unsupported prerequisites: unverified;
- not_applicable: no EvidenceType is currently approved for this status.

A digest check passing, if ever authorized, does not promote provenance trust, authorization, execution truth or task success.

## 9. Retention, size and storage boundary

AUTH-24 retention remains unchanged:
- request, policy, authorization, launch and runtime metadata: at least as long as referencing audit event(s);
- result metadata: coordinated with Result lifecycle; Result duration unresolved;
- mock metadata: 30 days after associated task terminal state, then cleanup review eligibility;
- import metadata: 90 days after import, then cleanup review eligibility.

Expiry is not automatic deletion. Audit, Result and live references can block cleanup. Audit history remains append-only.

Storage and size:
- evidence.storage_ref=NULL; no binary Evidence storage.
- no general per-type Evidence byte limit is defined.
- no media type, charset or encoding allowlist is defined.
- Result raw JSON UTF-8 payload limit of 1 MiB remains scoped to Result only.
- no Base64, event-payload, Result JSON, hidden temporary-file or arbitrary path workaround is authorized.
- this packet does not create a file cleanup lifecycle because no Evidence binary storage is enabled.

## 10. Decision register — recommended values recorded

The project owner's standing instruction applies. Recommended conservative option B is recorded without manual confirmation.

### A30.5-01 — Digest domain separation
- A: Treat evidence_digest, content_digest, task digest, policy digest and Result digests as interchangeable SHA-256 strings.
- **B (recommended; recorded):** Keep each digest bound to its exact domain object and representation; no equivalence without an explicit owning contract and approved predicate.
- C: Rename or add fields to normalize digest terminology.
- **Recorded selection: B.**

### A30.5-02 — Algorithm and canonicalization
- A: Apply RFC 8785/JCS to every EvidenceType digest by default.
- **B (recommended; recorded):** Use RFC 8785/JCS only where the exact owning JSON object contract specifies it; preserve AUTH-24 SHA-256 byte-check semantics and WP07 Result raw-payload versus normalized-result distinction.
- C: Introduce a generic Evidence canonicalization version field.
- **Recorded selection: B.**

### A30.5-03 — Expected digest authority
- A: Accept caller/external expected digest as authoritative.
- **B (recommended; recorded):** Expected digest must come from the exact Host-authoritative owning record or an explicitly approved external trust contract; caller claims alone never qualify.
- C: Infer expected digest from whichever field is populated.
- **Recorded selection: B.**

### A30.5-04 — Byte availability
- A: Treat a digest string or path as sufficient evidence that bytes are available.
- **B (recommended; recorded):** Byte-level verification requires exact bytes available to Host under an approved owning flow and Host recomputation; digest-only/unavailable cases remain unverified.
- C: Add hidden temporary-file or remote-fetch fallback.
- **Recorded selection: B.**

### A30.5-05 — Metadata-only and content boundary
- A: Allow in-memory parsing or copying of content without persistent storage.
- **B (recommended; recorded):** Preserve current metadata-only boundary; no content-bearing check, transient byte-processing flow or storage workaround without a separate approved content/transport design.
- C: Add binary Evidence storage now.
- **Recorded selection: B.**

### A30.5-06 — Privacy and secret handling
- A: Permit raw authorization/runtime/import content with best-effort redaction.
- **B (recommended; recorded):** Exclude secrets and unapproved content; do not introduce scanning, redaction, DLP or content rejection behavior in this packet.
- C: Add a generic secret scanner and redaction pipeline.
- **Recorded selection: B.**

### A30.5-07 — Per-type digest application
- A: Require a common digest check for all eight EvidenceTypes.
- **B (recommended; recorded):** Keep digest applicability per type and exact object contract; do not invent digest inputs for authorization, launch, runtime or Mock; preserve Result reference-only and Import provenance separation.
- C: Assign a common digest profile to all types.
- **Recorded selection: B.**

### A30.5-08 — Limits, media and unsupported inputs
- A: Reuse Result 1 MiB limit and generic event limits as Evidence limits.
- **B (recommended; recorded):** Keep Evidence byte/media limits unresolved; Result 1 MiB remains Result-only; unsupported/unknown representation remains unverified; no implicit MIME or encoding allowlist.
- C: Introduce a universal Evidence size/media policy now.
- **Recorded selection: B.**

## 11. Owner decision register

| Decision | Owner selection | Record |
|---|---|---|
| A30.5-01 | B | Digest values remain bound to exact domain objects and representations. |
| A30.5-02 | B | JCS applies only under exact owning JSON contract; preserve existing SHA-256 and Result semantics. |
| A30.5-03 | B | Expected digest must be Host-authoritative or separately trusted by an approved contract. |
| A30.5-04 | B | Exact Host-available bytes and Host recomputation required for byte verification. |
| A30.5-05 | B | Metadata-only; no transient content flow or storage workaround is authorized. |
| A30.5-06 | B | Secrets/content handling remains closed; no scanner/redactor/DLP/rejection behavior. |
| A30.5-07 | B | Digest applicability remains per type and exact object; no universal digest profile. |
| A30.5-08 | B | Evidence size/media limits remain unresolved; Result 1 MiB is Result-only. |

## 12. Required fixtures for AUTH-30.7 traceability

The following are fixture requirements only; no tests or runtime implementation are created in this packet:

1. Same digest string used for two different domain objects; ensure no implicit equivalence.
2. evidence_digest versus content_digest versus task revision digest versus policy snapshot digest.
3. Result payload_digest versus result_digest versus Evidence digest, including same string with different representation.
4. RFC 8785/JCS applied to a domain object whose owning contract specifies JCS versus an object with no such contract.
5. Caller-supplied expected digest versus Host-authoritative expected digest.
6. Syntax-valid digest with no bytes; no evidence.digest_verified@1 and status remains unverified.
7. Exact bytes available under an approved future flow versus bytes unavailable, deleted, truncated or transformed.
8. Unsupported algorithm, encoding, canonicalization version, schema version or ambiguous byte boundary.
9. Host recomputation matches authoritative expected digest versus definitive mismatch where the future predicate is approved.
10. Matching digest but untrusted source; provenance remains independent.
11. Attempt to hash or persist credential secret material; prohibited.
12. Attempt to store raw runtime output, request body, policy document, Result payload or imported file in Evidence.
13. Attempt to use Result 1 MiB limit as Evidence byte limit.
14. Attempt to bypass storage boundary with Base64, event payload, Result JSON, arbitrary path, remote URL or hidden temporary file.
15. Attempt to invoke parser, scanner, malware verdict, archive extraction, redaction, DLP or content rejection without an approved contract.
16. Digest-only Import Evidence with claimed origin; imported provenance remains unverified.
17. Mock digest matches but Host Mock producer/registry authority is absent; no Host Mock provenance pass.
18. Missing/unavailable/ambiguous authoritative input versus an approved definitive mismatch; distinguish unverified from failed.

## 13. Remaining gates and handoff

AUTH-30.5 closes the conservative digest/content/privacy design direction. It does not supply missing per-type check contracts or authorize implementation.

Next:
- **AUTH-30.6 — Per-Type Check Predicates and Verification Status Semantics.** Define exact checks only where authoritative inputs and owning contracts exist; specify definitive failure versus unavailable/ambiguous behavior; do not assign profiles or IDs prematurely.
- AUTH-30.7 — positive/negative/boundary fixtures and traceability.
- AUTH-30.8 — profile/check identifier allocation readiness audit.
- AUTH-30.9 — PR01-E implementation readiness review, including the independent WP00 E1 Windows 11 + Python 3.12 local acceptance hard gate.

The following remain unresolved:
- per-type digest applicability and exact predicates;
- exact expected-digest source/field and representation for each future check;
- any transient byte-processing/transport/content contract;
- per-type byte limits and media/charset/encoding allowlists;
- import signature trust policy;
- runtime output privacy/content contract;
- any per-type profile/check IDs and versions.

## 14. Safety and non-authorization

This packet is documentation-only. It does not:
- admit any new Evidence source_type pair or association tuple;
- add or change evidence_digest, content_digest, payload_digest, result_digest or any manifest field;
- add an event, payload field, enum, ReasonCode, schema, DDL or migration;
- assign evidence_v1 or any per-type profile/check ID/version;
- authorize binary Evidence, Base64, copied content, arbitrary paths, remote fetch, hidden temporary files or transient byte-processing;
- authorize content parsing, schema validation beyond existing Host facts, scanning, malware verdicts, redaction, DLP, quarantine or rejection;
- authorize signature/certificate trust, trust roots or external identity claims;
- alter retention, event semantics, Result semantics or runtime behavior;
- inspect historical assets;
- launch processes, activate Executors or issue/consume production credentials.

execution_enabled=false; all executors remain disabled. PR #102 must remain Open, Draft and unmerged. WP00 E1 Windows 11 + Python 3.12 local acceptance remains a hard prerequisite to PR01-E implementation.

---

Documentation-only decision packet. No code or tests are changed.
